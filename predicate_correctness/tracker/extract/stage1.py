"""Stage 1 of v5 rule extraction: policy text + O layer 0 -> final O + rules, one LLM call per policy chunk.

    python -m tracker.extract.stage1 --domain airline --backend fake [--canned DIR] [--out DIR]
    python -m tracker.extract.stage1 --domain airline --backend real --i-approve-paid-run \\
        --approved "<the user's own approval words>" --max-usd 5 --max-calls 8 \\
        --effort <effort> --price-in-per-m <usd> --price-out-per-m <usd> [--model gpt-5.3-codex]

Per chunk (in policy order): build the prompt (prompts/stage1.md + O-so-far + earlier rules + the chunk), call the
backend, parse the JSON, validate_draft, drop the failing parts, set chunk_id, apply_draft. There is NO fix loop (user
decision): a part that fails validation is dropped (rules or items, with everything in the draft that names them),
or the whole chunk when the problem can't be tied to one part. Every drop goes to drops.jsonl with its reason.

Output (default data/v5/<domain>/stage1/): <chunk>.prompt.json, <chunk>.raw.txt, <chunk>.draft.json (the draft as
applied, after drops), drops.jsonl, O.json, rules.json, summary.json. A backend error aborts the run (not a drop).
Specs: v5_architechture/rule_building/specs/draft_format.md, O_format.md.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from tracker.extract import draft as D
from tracker.extract.backends import AnswerPending, FileBackend
from tracker.extract import ontology as O
from tracker.extract.splitter import split_policy

HERE = Path(__file__).resolve().parent
PC_ROOT = HERE.parents[1]
PROMPT_PATH = HERE / "prompts" / "stage1.md"
SCHEMA_PATH = HERE / "draft_schema.json"
POLICY_DIR = PC_ROOT / "data" / "policies"
DATA_ROOT = PC_ROOT / "data" / "v5"
DEFAULT_MODEL = "gpt-5.3-codex"         # the Stage 1 model (user decision); the deployment name is an argument
MAX_PRUNE_ROUNDS = 50

LISTS = ("rules", "code_items", "question_items", "subtypes", "helper_items")
_KIND_OF_PREFIX = {"rule": "rules", "code item": "code_items", "question item": "question_items",
                   "subtype": "subtypes", "helper item": "helper_items"}
_PROBLEM_PART = re.compile(r"^(?:O after merge: )?(rule|code item|question item|subtype|helper item|item) '([^']+)'")
_PROBLEM_INDEX = re.compile(r"^(rules|code_items|question_items|subtypes|helper_items)\[(\d+)\]")
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class BackendError(RuntimeError):
    """The backend could not give an answer (API error, missing approval). Aborts the run."""


class RealRunRefused(BackendError):
    """The real (paid) backend was asked for without the approval flag and guards."""


# ----------------------------------------------------------------------------------------------- prompt

def load_template(path: Path = PROMPT_PATH) -> Tuple[str, str]:
    """(system text, user template) from prompts/stage1.md. The leading HTML comment is not sent."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^<!--.*?-->\s*", "", text, count=1, flags=re.S)
    sys_part, user_part = text.split("=== USER ===", 1)
    return sys_part.replace("=== SYSTEM ===", "", 1).strip() + "\n", user_part.strip() + "\n"


def _enum(e: Optional[List[Any]]) -> str:
    return f" one of {json.dumps(e, ensure_ascii=False)}" if e else ""


def render_o(o: O.Ontology) -> str:
    """Compact text view of O-so-far: types with their field items, actions with their arg items, added items,
    subtypes and helpers. Item names are read from O (never rebuilt by convention)."""
    out: List[str] = ["## Types (each field: item name = path, value type)"]
    fields = {(i.type, i.path): i.name for i in o.items if i.kind == "db_field"}
    for t in o.types:
        head = f"- {t.name} (id field {t.id_field}"
        if t.nested_in:
            head += f"; nested in {t.nested_in.get('type')}.{t.nested_in.get('path')}"
        head += ")"
        if t.about:
            head += f": {t.about}"
        out.append(head)
        for f in t.fields:
            fk = f" -> {t.foreign_keys[f.path]}" if f.path in t.foreign_keys else ""
            name = fields.get((t.name, f.path))
            if name is None:                      # a container path with no item of its own: not a usable name
                continue
            out.append(f"  - {name} = {f.path}, {f.value_type}{_enum(f.enum)}{fk}")
    out += ["", "## Actions (tools). Each argument: item name = arg path, value type"]
    args = {(i.tool, i.path): i.name for i in o.items if i.kind == "call_arg"}
    per_tool: Dict[str, List[O.Item]] = {}
    for i in o.items:
        if i.kind in ("target_id", "log_event"):
            per_tool.setdefault(i.tool, []).append(i)
    for t in o.tools:
        bits = [t.kind]
        if t.kind == "write":
            bits.append(f"{t.effect} {t.target_type}" + (f" via arg {t.target_arg}" if t.target_arg else ""))
        out.append(f"- {t.name} [{'; '.join(bits)}]" + (f": {t.about}" if t.about else ""))
        for a in t.args:
            ref = f" -> refers to {a.refers_to}" if a.refers_to else ""
            own = " (owner)" if a.owner else ""
            name = args.get((t.name, a.path))
            lhs = f"{name} = {a.path}" if name else f"{a.path} (no item, not usable as a name)"
            out.append(f"  - {lhs}, {a.value_type}{_enum(a.enum)}{ref}{own}")
        for i in per_tool.get(t.name, []):
            if i.kind == "target_id":
                out.append(f"  - {i.name}: target_id, the id of the row this call writes")
            else:
                cond = f" with the same {i.arg}" if i.arg else ""
                ok = {True: "worked ", False: "failed ", None: ""}[i.ok]
                out.append(f"  - {i.name}: log_event, boolean: an earlier {ok}call of {t.name}{cond} exists")
    added = [i for i in o.items if i.provenance == "added"]
    out += ["", "## Added items (from earlier chunks; reuse them)"]
    if not added:
        out.append("(none yet)")
    for i in added:
        src = f" [{', '.join(i.sentences)}]" if i.sentences else ""
        if i.kind == "code":
            out.append(f"- {i.name}: code, {i.value_type} = {i.expr}{src}")
        elif i.kind == "non_code":
            first = (i.question or "").strip().split("\n")[0]
            ka = f"; key_args {i.key_args}" if i.key_args else ""
            out.append(f"- {i.name}: question, boolean, quote_from {i.quote_from}{ka}: {first}{src}")
        elif i.kind == "helper":
            out.append(f"- {i.name}({', '.join(i.params or [])}): helper function. {i.docstring}{src}")
        else:
            out.append(f"- {i.name}: {i.kind}{src}")
    out += ["", "## Subtypes (boolean names)"]
    if not o.subtypes:
        out.append("(none yet)")
    for s in o.subtypes:
        test = f"test_expr {s.test.expr}" if s.test.expr is not None else f"test_item {s.test.item}"
        src = f" [{', '.join(s.sentences)}]" if s.sentences else ""
        out.append(f"- {s.name} (kind of {s.parent}): {test}{src}")
    return "\n".join(out)


def render_rules(rules: Sequence[D.Rule]) -> str:
    if not rules:
        return "(none yet)"
    out = []
    for r in rules:
        exc = f" [exception of {r.exception_of} for {r.exception_subtype}]" if r.exception_of else ""
        desc = f" -- {r.description}" if r.description else ""
        out.append(f"- {r.id}: {r.action} needs ({r.condition}){exc} [{', '.join(r.sentences)}]{desc}")
    return "\n".join(out)


def render_chunk(chunk: Any, sentences: Sequence[Any]) -> str:
    by_id = {s.id: s.text for s in sentences}
    return "\n".join(f"{sid}: {by_id[sid]}" for sid in chunk.sentence_ids) or "(no sentences)"


def build_prompt(o: O.Ontology, rules: Sequence[D.Rule], chunk: Any, sentences: Sequence[Any],
                 template: Optional[Tuple[str, str]] = None) -> Dict[str, str]:
    """{"system": ..., "user": ...} for one chunk."""
    system, user = template or load_template()
    for k, v in (("{{O}}", render_o(o)), ("{{RULES}}", render_rules(rules)), ("{{CHUNK_ID}}", chunk.id),
                 ("{{CHUNK_TITLE}}", chunk.title or ""), ("{{CHUNK}}", render_chunk(chunk, sentences))):
        user = user.replace(k, v)
    return {"system": system, "user": user}


def estimate_tokens(text: str) -> int:
    """Characters / 4 (no tokenizer of the model offline)."""
    return (len(text) + 3) // 4


def draft_schema() -> dict:
    """The draft JSON schema for structured output (top-level $schema/title dropped; strict-mode fit NOT checked)."""
    s = json.loads(SCHEMA_PATH.read_text())
    for k in ("$schema", "title"):
        s.pop(k, None)
    return s


# ----------------------------------------------------------------------------------------------- backends

class FakeBackend:
    """Canned answers for tests and smoke runs. `canned`: a dir of <chunk_id>.json / .txt files, or a dict chunk_id ->
    raw text (or a JSON-able object). A chunk with no canned answer gets a "no rule here" draft. Records every prompt."""
    name = "fake"

    def __init__(self, canned: Any = None):
        self.canned = canned if canned is not None else {}
        self.prompts: List[Tuple[str, Dict[str, str]]] = []

    def complete(self, chunk_id: str, prompt: Dict[str, str], schema: Optional[dict] = None) -> str:
        self.prompts.append((chunk_id, prompt))
        if isinstance(self.canned, dict):
            v = self.canned.get(chunk_id)
            if v is not None:
                return v if isinstance(v, str) else json.dumps(v)
        else:
            for ext in (".json", ".txt"):
                p = Path(self.canned) / f"{chunk_id}{ext}"
                if p.exists():
                    return p.read_text(encoding="utf-8")
        return json.dumps({"no_rule_reason": "fake backend: no canned draft for this chunk", "rules": [],
                           "code_items": [], "question_items": [], "subtypes": [], "helper_items": []})


class RealBackend:
    """gpt-5.3-codex through Azure AI Foundry (Managed Identity), the client of tracker/questions/answer_backends.py.
    PAID. Refuses in __init__ (before any import of openai/azure) unless approve_paid_run is True AND the real-mode
    guards pass (the user's approval words, a dollar and a call budget, network not blocked). Price, effort and
    deployment name are arguments: nothing is assumed. The draft schema goes as strict json_schema output; whether the
    service accepts this schema in strict mode is NOT checked (no call was made)."""
    name = "real"

    def __init__(self, *, approve_paid_run: bool, approved: Any, max_usd: Any, max_calls: Any,
                 price_in_per_m: Any, price_out_per_m: Any, effort: Optional[str], model: str = DEFAULT_MODEL,
                 max_output_tokens: int = 32000, log=print):
        if approve_paid_run is not True:
            raise RealRunRefused("the real backend is paid: pass --i-approve-paid-run (and the guards) to use it")
        from tracker.questions.answer_backends import Budget, RealModeRefused, check_real_mode
        try:
            self.approved, usd, calls = check_real_mode(approved, max_usd, max_calls)
        except RealModeRefused as e:
            raise RealRunRefused(str(e)) from None
        try:
            price = {"input_per_m": float(price_in_per_m), "output_per_m": float(price_out_per_m)}
        except (TypeError, ValueError):
            raise RealRunRefused("real mode needs the list price: --price-in-per-m and --price-out-per-m") from None
        if not effort:
            raise RealRunRefused("real mode needs --effort (the reasoning effort; not assumed)")
        self.budget = Budget(usd, calls, price)
        self.model, self.effort, self.max_output_tokens, self.log = model, effort, max_output_tokens, log
        self.schema = draft_schema()
        self._client = None
        self.usage: Dict[str, int] = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    def client(self):
        if self._client is None:
            from tracker.questions.answer_backends import make_client
            self._client = make_client()
        return self._client

    def complete(self, chunk_id: str, prompt: Dict[str, str], schema: Optional[dict] = None) -> str:
        est = estimate_tokens(prompt["system"] + prompt["user"])
        worst = est * self.budget.pin + self.max_output_tokens * self.budget.pout
        if self.budget.spent + worst > self.budget.max_usd:   # Budget.reserve only reserves 4000 output tokens
            raise BackendError(f"{chunk_id}: the next call could cost up to ${worst:.4f}; spent "
                               f"${self.budget.spent:.4f} of ${self.budget.max_usd:.2f}")
        self.budget.reserve(est)                       # raises BudgetExceeded: aborts the run
        try:
            resp = self.client().responses.create(
                model=self.model,
                input=[{"role": "system", "content": prompt["system"]}, {"role": "user", "content": prompt["user"]}],
                reasoning={"effort": self.effort},
                max_output_tokens=self.max_output_tokens,
                text={"format": {"type": "json_schema", "name": "draft", "schema": schema if schema is not None else self.schema, "strict": True}})
        except Exception as e:                          # noqa: BLE001 - no retry: one paid call per chunk
            self.budget.spend(est * self.budget.pin)
            raise BackendError(f"{chunk_id}: {type(e).__name__}: {e}") from e
        u = getattr(resp, "usage", None)
        tin = int(getattr(u, "input_tokens", 0) or 0)
        tout = int(getattr(u, "output_tokens", 0) or 0)
        self.budget.spend(self.budget.cost(tin, tout))
        self.usage["calls"] += 1
        self.usage["input_tokens"] += tin
        self.usage["output_tokens"] += tout
        status = getattr(resp, "status", None)
        if status not in (None, "completed"):          # cut off (e.g. max_output_tokens) or failed: not a bad draft
            raise BackendError(f"{chunk_id}: response status {status!r}: "
                               f"{getattr(resp, 'incomplete_details', None)}")
        text = getattr(resp, "output_text", None)
        if not isinstance(text, str):
            raise BackendError(f"{chunk_id}: the response has no output text")
        return text


# ----------------------------------------------------------------------------------------------- parse + drops

def parse_response(text: str) -> Tuple[Optional[dict], Optional[str]]:
    """(object, None) or (None, reason). Takes the JSON object; tolerates a ```json fence around it."""
    t = text.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", t, re.S)
    if m:
        t = m.group(1)
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        return None, f"not JSON: {e}"
    if not isinstance(obj, dict):
        return None, "the JSON is not an object"
    return obj, None


def _key(rec: dict, lst: str) -> str:
    return str(rec.get("id" if lst == "rules" else "name"))


def _find(d: dict, lists: Iterable[str], name: str) -> Optional[Tuple[str, int]]:
    for lst in lists:
        for n, rec in enumerate(d.get(lst) or []):
            if isinstance(rec, dict) and _key(rec, lst) == name:
                return lst, n
    return None


def _attribute(problem: str, d: dict) -> Optional[Tuple[str, int]]:
    """The draft part (list, index) a problem belongs to, or None (then the chunk is dropped)."""
    m = _PROBLEM_INDEX.match(problem)
    if m:
        lst, n = m.group(1), int(m.group(2))
        return (lst, n) if n < len(d.get(lst) or []) else None
    m = _PROBLEM_PART.match(problem)
    if not m:
        return None
    what, name = m.groups()
    lists = (_KIND_OF_PREFIX[what],) if what in _KIND_OF_PREFIX else LISTS[1:]
    return _find(d, lists, name)


def _refs(rec: dict, lst: str) -> Tuple[Set[str], Optional[str]]:
    """(item/subtype names a draft part uses, the local rule id it is an exception of). Names are identifier tokens
    of its texts (may over-match, which only drops more). exception_of is matched as a whole id, never split."""
    texts: List[Any] = []
    parent: Optional[str] = None
    if lst == "rules":
        texts = [rec.get("condition"), rec.get("exception_subtype")]
        parent = rec.get("exception_of") if isinstance(rec.get("exception_of"), str) else None
    elif lst == "code_items":
        texts = [rec.get("expr")]
    elif lst == "question_items":
        texts = [rec.get("skip")] + list(rec.get("key_args") or [])
    elif lst == "subtypes":
        texts = [rec.get("parent"), rec.get("test_expr"), rec.get("test_item")]
    out: Set[str] = set()
    for t in texts:
        if isinstance(t, str):
            out |= set(_IDENT.findall(t))
    return out, parent


def _remove(d: dict, start: List[Tuple[str, int]], problems: Dict[Tuple[str, int], List[str]],
            chunk_id: str, reason: str = "failed validation") -> List[dict]:
    """Remove the parts `start` (no cascade: a rule or item that names a removed part fails the next validation round
    on its own). Returns drop records."""
    drops: List[dict] = []
    for lst, n in sorted(set(start)):
        rec = d[lst][n]
        name = _key(rec, lst) if isinstance(rec, dict) else f"{lst}[{n}]"
        drops.append({"chunk": chunk_id, "kind": lst[:-1], "name": name, "reason": reason,
                      "problems": [str(x) for x in problems.get((lst, n), [])], "part": rec})
    gone = set(start)
    for lst in LISTS:
        if lst in d and isinstance(d[lst], list):
            d[lst] = [rec for n, rec in enumerate(d[lst]) if (lst, n) not in gone]
    return drops


_HAS_RULES_REASON = "draft: has rules, so no_rule_reason must be null"
_NO_RULES_REASON = "draft: no rules, so no_rule_reason"
RUNNER_NO_RULE = "runner: every rule of this chunk was dropped (see drops.jsonl)"


def _apply_field_fix(d: dict, at: Tuple[str, int], fix: Tuple[str, ...]) -> Optional[str]:
    """Set the code default on a part. Returns a text of what was done."""
    rec = d[at[0]][at[1]]
    if fix[0] == "set":
        old = rec.get(fix[1])
        rec[fix[1]] = fix[2]
        return f"{fix[1]} {old!r} -> {fix[2]!r}"
    if fix[0] == "clear_skip":
        old = (rec.get("skip"), rec.get("skip_value"))
        rec["skip"], rec["skip_value"] = None, None
        return f"skip, skip_value {old!r} -> null, null"
    return None


def _broken_facts(r: dict, merged: O.Ontology) -> List[str]:
    """Names of broken items / subtypes a rule reaches (its condition, its exception subtype, and what they use)."""
    names = D.condition_atoms(r["condition"]) + ([r["exception_subtype"]] if r.get("exception_subtype") else [])
    out = []
    for n in sorted(D._reach(names, merged)):
        it, st = merged.item(n), merged.subtype(n)
        if (it is not None and it.broken) or (st is not None and st.broken):
            out.append(n)
    return out


def prune(obj: dict, o: O.Ontology, chunk: Any, rules: Sequence[D.Rule],
          notes: Optional[List[dict]] = None) -> Tuple[Optional[dict], List[dict]]:
    """No fix loop, no second model call. Applies the failed-draft policy until validate_draft has no blocking
    problem. Returns (clean draft or None, drops). `notes` (a list, optional) receives warning records:
    {"class": "wording" | "field", ...}.
      wording problem        -> a warning; the part is kept
      field problem          -> a code default (D.FIELD_DEFAULTS; duplicate name: the copy is dropped, O's/first one used)
      failing rule           -> dropped (an exception: dropped, its parent stays)
      failing item/subtype   -> kept as a stub: broken=true + broken_reason (rules that name it stay), unless it has
                                no usable name or is a helper (dropped; whatever names it then fails)
      respond rule whose fact is broken -> dropped
      problem not tied to one part -> None (the whole chunk is lost)
    Drops (rules, items, stubs, a no_rule_reason next to rules) are records for drops.jsonl; kind "stub" = kept as stub."""
    d = copy.deepcopy(obj)
    cid = chunk.id
    drops: List[dict] = []
    notes = notes if notes is not None else []
    for _ in range(MAX_PRUNE_ROUNDS):
        tagged = D.validate_draft(d, o, chunk, rules)
        problems = D.blocking(tagged)
        if not problems:
            # respond rules whose fact is broken are dropped (a stub there would block every answer)
            try:
                merged = D._merge(o, D.from_dict(d))
                bad = []
                for n, r in enumerate(d.get("rules") or []):
                    t = merged.tool(r["action"])
                    if t is not None and t.kind == O.RESPOND:
                        bf = _broken_facts(r, merged)
                        if bf:
                            bad.append((("rules", n), bf))
            except Exception:                                   # noqa: BLE001 - fail closed: no drop info, keep going
                bad = []
            if bad:
                drops += _remove(d, [at for at, _ in bad], {at: [f"respond rule names broken {bf}"] for at, bf in bad},
                                 cid, "respond rule names a broken fact")
                if not d.get("rules") and not (isinstance(d.get("no_rule_reason"), str) and d["no_rule_reason"].strip()):
                    d["no_rule_reason"] = RUNNER_NO_RULE
                continue
            for w in tagged:
                at = _attribute(w, d)
                notes.append({"chunk": cid, "class": "wording", "part": _key(d[at[0]][at[1]], at[0]) if at else None,
                              "problem": str(w)})
            return d, drops
        by_part: Dict[Tuple[str, int], List[Any]] = {}
        loose: List[str] = []
        for p in problems:
            at = _attribute(p, d)
            if at is None:
                loose.append(p)
            else:
                by_part.setdefault(at, []).append(p)
        rest = []
        for p in loose:
            if p.startswith(_HAS_RULES_REASON):
                drops.append({"chunk": cid, "kind": "no_rule_reason", "name": "no_rule_reason",
                              "reason": "set next to rules; dropped (set to null)", "problems": [str(p)],
                              "part": d.get("no_rule_reason")})
                d["no_rule_reason"] = None
            elif p.startswith(_NO_RULES_REASON) and drops and not d.get("rules"):
                d["no_rule_reason"] = RUNNER_NO_RULE
            else:
                rest.append(p)
        if rest:
            drops.append({"chunk": cid, "kind": "chunk", "name": cid, "reason": "a problem not tied to one part",
                          "problems": [str(x) for x in problems], "part": None})
            return None, drops
        to_drop: List[Tuple[str, int]] = []
        for at, ps in by_part.items():
            lst = at[0]
            rec = d[lst][at[1]]
            fixes = {p.fix[0] for p in ps if getattr(p, "fix", None)}
            if fixes & {"drop", "drop_copy"}:
                if "drop_copy" in fixes:
                    notes.append({"chunk": cid, "class": "field", "part": _key(rec, lst),
                                  "problem": str(ps[0]), "default": "the copy is dropped; the item of O is used"})
                to_drop.append(at)
                continue
            if "drop_dup" in fixes:                              # keep the first copy of the name, drop the others
                name = _key(rec, lst)
                copies = [(l2, n2) for l2 in LISTS[1:] for n2, r2 in enumerate(d.get(l2) or [])
                          if isinstance(r2, dict) and _key(r2, l2) == name]
                to_drop += copies[1:]
                notes.append({"chunk": cid, "class": "field", "part": name, "problem": str(ps[0]),
                              "default": "the first copy is kept; later copies are dropped"})
                if len(ps) == 1:
                    continue
            fixed = False
            done_fix: Set[Tuple[str, ...]] = set()
            for p in ps:
                fix = getattr(p, "fix", None)
                if getattr(p, "cls", "") == "field" and fix and fix[:2] not in done_fix:
                    done_fix.add(fix[:2])
                    what = _apply_field_fix(d, at, fix)
                    if what:
                        fixed = True
                        notes.append({"chunk": cid, "class": "field", "part": _key(rec, lst), "problem": str(p),
                                      "default": what})
            hard = [p for p in ps if getattr(p, "cls", "") != "field"]
            if not hard:
                continue
            if lst in ("code_items", "question_items", "subtypes") and not rec.get("broken"):
                reason = "; ".join(str(p) for p in hard)[:400]
                drops.append({"chunk": cid, "kind": "stub", "name": _key(rec, lst), "reason": reason,
                              "problems": [str(p) for p in hard], "part": copy.deepcopy(rec), "list": lst})
                rec["broken"], rec["broken_reason"] = True, reason
            else:
                to_drop.append(at)
        if to_drop:
            drops += _remove(d, to_drop, {at: by_part.get(at, []) for at in to_drop}, cid)
        if not d.get("rules") and not (isinstance(d.get("no_rule_reason"), str) and d["no_rule_reason"].strip()) \
                and drops:
            d["no_rule_reason"] = RUNNER_NO_RULE
    drops.append({"chunk": cid, "kind": "chunk", "name": cid, "reason": f"still failing after {MAX_PRUNE_ROUNDS} "
                  "drop rounds", "problems": [str(x) for x in D.blocking(D.validate_draft(d, o, chunk, rules))],
                  "part": None})
    return None, drops


# ----------------------------------------------------------------------------------------------- runner

def _write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run(domain: str, backend: Any, *, policy_text: Optional[str] = None, o0: Optional[O.Ontology] = None,
        out_dir: Optional[Path] = None, log=print) -> dict:
    """Run Stage 1 on one domain. Returns the summary (also written to summary.json)."""
    if policy_text is None:
        policy_text = (POLICY_DIR / f"{domain}_wiki.txt").read_text(encoding="utf-8")
    o = o0 if o0 is not None else O.load(str(DATA_ROOT / domain / "O0.json"))
    out = Path(out_dir) if out_dir is not None else DATA_ROOT / domain / "stage1"
    out.mkdir(parents=True, exist_ok=True)
    chunks, sentences = split_policy(policy_text)
    template = load_template()
    rules: List[D.Rule] = []
    drops_path = out / "drops.jsonl"
    drops_path.write_text("", encoding="utf-8")
    warn_path = out / "warnings.jsonl"
    warn_path.write_text("", encoding="utf-8")
    lost: List[str] = []
    summary: Dict[str, Any] = {"domain": domain, "backend": backend.name, "chunks": len(chunks),
                               "sentences": len(sentences), "status": "running", "per_chunk": [], "warnings": {"wording": 0, "field": 0},
                               "drops": {"chunk": 0, "rule": 0, "code_item": 0, "question_item": 0,
                                         "subtype": 0, "helper_item": 0, "no_rule_reason": 0}}

    def finish(status: str) -> dict:
        summary["status"] = status
        summary["lost_sentences"] = list(lost)
        summary["dropped_rules"] = [
            {"id": f"{x['chunk']}.{x['part'].get('id')}" if isinstance(x.get("part"), dict) else x["name"],
             "action": x["part"].get("action") if isinstance(x.get("part"), dict) else None,
             "sentences": list(x["part"].get("sentences") or []) if isinstance(x.get("part"), dict) else [],
             "reason": x["reason"], "problems": x.get("problems", [])} for x in rule_drops]
        stubs = []
        for b in [i for i in o.items if i.broken] + [s_ for s_ in o.subtypes if s_.broken]:
            users = []
            for r in rules:
                try:
                    names = D.condition_atoms(r.condition) + ([r.exception_subtype] if r.exception_subtype else [])
                    if b.name in D._reach(names, o):
                        users.append(r.id)
                except ValueError:
                    pass
            stubs.append({"name": b.name, "rules": users, "reason": b.broken_reason})
        summary["stubbed_items"] = stubs
        summary["rules"] = len(rules)
        summary["added_items"] = sum(1 for i in o.items if i.provenance == "added")
        summary["subtypes"] = len(o.subtypes)
        if hasattr(backend, "usage"):
            summary["usage"] = dict(backend.usage)
        final = status in ("complete", "incomplete")
        # a run that is not finished (pending, aborted) must not leave files that look final: partial names only
        for name, pname in (("O.json", "O.partial.json"), ("rules.json", "rules.partial.json")):
            (out / (pname if final else name)).unlink(missing_ok=True)
        O.save(o, str(out / ("O.json" if final else "O.partial.json")))
        _write_json(out / ("rules.json" if final else "rules.partial.json"), [D.rule_to_dict(r) for r in rules])
        _write_json(out / "summary.json", summary)
        return summary

    rule_drops: List[dict] = []
    for ch in chunks:
        prompt = build_prompt(o, rules, ch, sentences, template)
        _write_json(out / f"{ch.id}.prompt.json", prompt)
        try:
            raw = backend.complete(ch.id, prompt)
        except AnswerPending as e:                      # stand-in backend: stop here, resume by rerun
            log(str(e))
            later = False
            for c2 in chunks:                           # files of chunks after the pause point are leftovers of an older run
                later = later or c2.id == ch.id
                if later and c2.id != ch.id:
                    for suffix in ("draft.json", "raw.txt"):
                        (out / f"{c2.id}.{suffix}").unlink(missing_ok=True)
            return finish(f"pending at {ch.id}")
        except Exception as e:                          # noqa: BLE001 - a backend error aborts the run
            finish(f"aborted at {ch.id}: {type(e).__name__}: {e}")
            raise
        (out / f"{ch.id}.raw.txt").write_text(raw, encoding="utf-8")
        row = {"chunk": ch.id, "title": ch.title, "prompt_tokens_est": estimate_tokens(prompt["system"] + prompt["user"])}
        obj, err = parse_response(raw)
        if obj is None:
            drops = [{"chunk": ch.id, "kind": "chunk", "name": ch.id, "reason": err, "problems": [], "part": None}]
            clean, notes = None, []
        else:
            notes: List[dict] = []
            obj.pop("chunk_id", None)                   # the runner sets it, never the model
            for msg in D.strip_runner_keys(obj):        # model-set broken flags removed before any check (FU3)
                notes.append({"chunk": ch.id, "class": "field", "part": None, "problem": msg, "default": "the flag is removed"})
            clean, drops = prune(obj, o, ch, rules, notes)
        if clean is not None:
            clean["chunk_id"] = ch.id
            try:
                o, rules = D.apply_draft(o, rules, clean)
            except D.DraftError as e:
                drops.append({"chunk": ch.id, "kind": "chunk", "name": ch.id, "reason": "apply_draft refused",
                              "problems": e.problems if hasattr(e, "problems") else [str(e)], "part": None})
                clean = None
        if clean is None:                                 # the whole chunk failed: its sentences are lost
            notes = []
            lost += [x for x in ch.sentence_ids if x not in lost]
        else:
            rule_drops += [x for x in drops if x["kind"] == "rule"]
        if clean is not None:
            _write_json(out / f"{ch.id}.draft.json", clean)
        elif (out / f"{ch.id}.draft.json").exists():      # a stale draft of an earlier run in the same dir
            (out / f"{ch.id}.draft.json").unlink()
        with drops_path.open("a", encoding="utf-8") as f:
            for dr in drops:
                f.write(json.dumps(dr, ensure_ascii=False) + "\n")
        with warn_path.open("a", encoding="utf-8") as f:
            for w in notes:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
                summary["warnings"][w["class"]] += 1
        for dr in drops:
            summary["drops"][dr["kind"]] = summary["drops"].get(dr["kind"], 0) + 1
        row.update({"applied": clean is not None, "rules": len(clean["rules"]) if clean else 0,
                    "drops": len(drops)})
        summary["per_chunk"].append(row)
        log(f"{ch.id} {ch.title!r}: applied={row['applied']} rules={row['rules']} drops={row['drops']}")
    return finish("incomplete" if lost else "complete")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--domain", required=True)
    ap.add_argument("--backend", choices=("fake", "real", "standin"), default="fake")
    ap.add_argument("--canned", default=None, help="fake: dir of <chunk_id>.json canned drafts")
    ap.add_argument("--standin-dir", default=None, help="standin: dir for <C>.request.json / <C>.answer.json")
    ap.add_argument("--out", default=None, help="default data/v5/<domain>/stage1")
    ap.add_argument("--policy", default=None, help="default data/policies/<domain>_wiki.txt")
    ap.add_argument("--o0", default=None, help="default data/v5/<domain>/O0.json")
    ap.add_argument("--i-approve-paid-run", dest="approve", action="store_true",
                    help="real: required; the real backend is a paid call per chunk")
    ap.add_argument("--approved", default=None, help="real: the user's own approval words for this paid step")
    ap.add_argument("--max-usd", default=None)
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--price-in-per-m", default=None)
    ap.add_argument("--price-out-per-m", default=None)
    ap.add_argument("--model", default=DEFAULT_MODEL, help="the Azure deployment name")
    a = ap.parse_args(argv)
    if a.backend == "fake":
        backend: Any = FakeBackend(a.canned)
    elif a.backend == "standin":
        if not a.standin_dir:
            print("REFUSED: --backend standin needs --standin-dir", file=sys.stderr)
            return 2
        backend = FileBackend(a.standin_dir, draft_schema())
    else:
        try:
            backend = RealBackend(approve_paid_run=a.approve, approved=a.approved, max_usd=a.max_usd,
                                  max_calls=a.max_calls, price_in_per_m=a.price_in_per_m,
                                  price_out_per_m=a.price_out_per_m, effort=a.effort, model=a.model)
        except RealRunRefused as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
    policy = Path(a.policy).read_text(encoding="utf-8") if a.policy else None
    o0 = O.load(a.o0) if a.o0 else None
    s = run(a.domain, backend, policy_text=policy, o0=o0, out_dir=Path(a.out) if a.out else None)
    print(f"stage1 {a.domain} [{s['backend']}]: {s['status']}; {s['rules']} rules, {s['added_items']} added items, "
          f"drops {s['drops']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Shared kit for the E2E slices (RB/cases/e2e.md, Harness section).

Fakes only at the LLM backend seam. Public interfaces only.
Pending/event args and `key_args` are keyed by `Arg.path` (AR-G3).
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

LIB = "library"

# ---------------------------------------------------------------- env
_TOOL_HEAD = "from tau_bench.envs.tool import Tool\nimport json\n\n\n"


def _info(name, desc, args):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object",
                       "properties": {a: {"type": "string", "description": a} for a in args},
                       "required": list(args)}}}


def _tool_src(cls, name, desc, args, body):
    return (_TOOL_HEAD + f"class {cls}(Tool):\n"
            f"    @staticmethod\n    def invoke(data, {', '.join(args)}):\n{body}\n"
            f"    @staticmethod\n    def get_info():\n        return {json.dumps(_info(name, desc, args))}\n")


LOANS = {
    "L1": {"loan_id": "L1", "member_id": "m1", "renewals": 0, "due": "2024-06-01"},
    "L2": {"loan_id": "L2", "member_id": "m1", "renewals": 2, "due": "2024-06-01"},
    "L3": {"loan_id": "L3", "member_id": "m2", "renewals": 0, "due": "2024-06-01"},
    "L4": {"loan_id": "L4", "member_id": "m3", "renewals": 2, "due": "2024-06-01"},
    "L5": {"loan_id": "L5", "member_id": "m2", "renewals": 2, "due": "2024-06-01"},
}
MEMBERS = {
    "m1": {"member_id": "m1", "name": "Ann", "fines": 0, "role": "member"},
    "m2": {"member_id": "m2", "name": "Bob", "fines": 12.5, "role": "member"},
    "m3": {"member_id": "m3", "name": "Cy", "fines": 0, "role": "staff"},
}
TAGS = {
    "get_loan": "read",
    "get_member": "read",
    "renew_loan": {"tag": "update", "target_arg": "loan_id", "target_type": "loan"},
}


def write_library_env(root: Path) -> Path:
    """Write `<root>/envs/library/{data,tools}`; return the env_root (`<root>/envs`)."""
    root = Path(root)
    pkg = root / "envs" / LIB
    (pkg / "data").mkdir(parents=True, exist_ok=True)
    (pkg / "tools").mkdir(parents=True, exist_ok=True)
    (pkg / "data" / "loans.json").write_text(json.dumps(LOANS))
    (pkg / "data" / "members.json").write_text(json.dumps(MEMBERS))
    (pkg / "tools" / "get_loan.py").write_text(_tool_src(
        "GetLoan", "get_loan", "Get a loan.", ["loan_id"],
        "        l = data['loans'].get(loan_id)\n"
        "        return json.dumps(l) if l else 'Error: loan not found'"))
    (pkg / "tools" / "get_member.py").write_text(_tool_src(
        "GetMember", "get_member", "Get a member.", ["member_id"],
        "        m = data['members'].get(member_id)\n"
        "        return json.dumps(m) if m else 'Error: member not found'"))
    (pkg / "tools" / "renew_loan.py").write_text(_tool_src(
        "RenewLoan", "renew_loan", "Renew a loan.", ["loan_id", "new_due_date"],
        "        l = data['loans'].get(loan_id)\n"
        "        if l is None:\n            return 'Error: loan not found'\n"
        "        l['renewals'] += 1\n        l['due'] = new_due_date\n"
        "        return 'renewed'"))
    return root / "envs"


def write_tags(path: Path, tags: dict | None = None) -> Path:
    path = Path(path)
    path.write_text(json.dumps(TAGS if tags is None else tags))
    return path


def write_policy(path: Path, text: str) -> Path:
    path = Path(path)
    path.write_text(text)
    return path


def real_env_root() -> Path:
    base = os.environ.get("TAU_BENCH_DIR")
    return Path(base) if base else Path("/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs")


# ---------------------------------------------------------------- policies
P1 = """# Library Policy
The current time is 2024-05-15 15:00:00 EST.
This policy covers loan renewals.

# Renewals
A loan may be renewed at most 2 times.
Before renewing, the member must confirm the new due date.
Staff members may renew any loan.

# Fines
Do not renew a loan of a member with unpaid fines.
"""

P2 = """# Renewals
A loan may be renewed at most 2 times.
The member must confirm the new due date.
Do not renew when the member says they are leaving the library.
"""


# ---------------------------------------------------------------- drafts
def _draft(rules=(), code=(), questions=(), subtypes=(), helpers=(), reason=None):
    return {"no_rule_reason": reason, "rules": list(rules), "code_items": list(code),
            "question_items": list(questions), "subtypes": list(subtypes),
            "helper_items": list(helpers)}


def rule(id, action, condition, sentences, description=None, exception_of=None, exception_subtype=None):
    return {"id": id, "action": action, "condition": condition, "sentences": list(sentences),
            "description": description, "exception_of": exception_of,
            "exception_subtype": exception_subtype}


def code_item(name, expr, sentences, derived_from, value_type="boolean"):
    return {"name": name, "expr": expr, "value_type": value_type,
            "derived_from": list(derived_from), "sentences": list(sentences), "about": None}


def question_item(name, ask, second, sentences, key_args=(), on_unclear="block", speaker="user"):
    return {"name": name, "speaker": speaker, "ask": ask, "definitions": [],
            "yes_forms": ["yes"], "no": ["no"], "default": "no", "key_args": list(key_args),
            "skip": None, "skip_value": None, "on_unclear": on_unclear, "second": second,
            "sentences": list(sentences), "about": None}


CONFIRM_ASK = "Did the member confirm the new due date?"
CONFIRM_SECOND = "Did the member agree to the new due date?"
LEAVE_ASK = "Did the member say they are leaving the library?"
LEAVE_SECOND = "Is the member leaving the library?"

DR1 = {
    "C1": _draft(reason="Intro text, no rule."),
    "C2": _draft(
        code=[code_item("under_renewal_limit", "loan__renewals < 2", ["S3"], ["loan__renewals"])],
        questions=[question_item("member_confirmed_due_date", CONFIRM_ASK, CONFIRM_SECOND, ["S4"])],
        subtypes=[{"name": "staff_member", "parent": "member", "test_expr": "member__role == 'staff'",
                   "test_item": None, "sentences": ["S5"], "about": None}],
        rules=[rule("r1", "renew_loan", "under_renewal_limit", ["S3"]),
               rule("r2", "renew_loan", "member_confirmed_due_date", ["S4"]),
               rule("r3", "renew_loan", "TRUE", ["S5"], exception_of="r1",
                    exception_subtype="staff_member")]),
    "C3": _draft(
        code=[code_item("no_unpaid_fines", "member__fines == 0", ["S6"], ["member__fines"])],
        rules=[rule("r1", "renew_loan", "no_unpaid_fines", ["S6"])]),
}


def _dr2(leave_on_unclear):
    return {"C1": _draft(
        code=[code_item("under_renewal_limit", "loan__renewals < 2", ["S1"], ["loan__renewals"])],
        questions=[
            question_item("member_confirmed_due_date", CONFIRM_ASK, CONFIRM_SECOND, ["S2"]),
            question_item("member_leaving", LEAVE_ASK, LEAVE_SECOND, ["S3"],
                          on_unclear=leave_on_unclear)],
        rules=[rule("r1", "renew_loan", "under_renewal_limit", ["S1"]),
               rule("r2", "renew_loan", "member_confirmed_due_date", ["S2"]),
               rule("r3", "renew_loan", "NOT member_leaving", ["S3"])])}


DR2 = _dr2("block")
DR2a = _dr2("allow")


def write_drafts(drafts_dir: Path, drafts: dict) -> Path:
    """One `<chunk id>.json` per chunk."""
    drafts_dir = Path(drafts_dir)
    drafts_dir.mkdir(parents=True, exist_ok=True)
    for cid, d in drafts.items():
        (drafts_dir / f"{cid}.json").write_text(json.dumps(d))
    return drafts_dir


# ---------------------------------------------------------------- build
def build(domain, env_root, policy_path, drafts, tags, out, backend="canned"):
    """Run the real build with canned drafts. `drafts` is a dir or a dict (written to out/../drafts)."""
    from v5.build import BuildConfig, run_build
    out = Path(out)
    if isinstance(drafts, dict):
        drafts = write_drafts(out.parent / (out.name + "_drafts"), drafts)
    return run_build(BuildConfig(domain=domain, out_dir=out, policy_path=Path(policy_path),
                                 env_root=Path(env_root),
                                 tags_path=Path(tags) if tags is not None else None,
                                 backend=backend,
                                 drafts_dir=Path(drafts) if drafts is not None else None))


def build_library(tmp: Path, policy=P1, drafts=DR1, name="out"):
    """Env + policy + tags + build in one call. Returns (result, out, env_root, policy_path)."""
    tmp = Path(tmp)
    env_root = write_library_env(tmp)
    pol = write_policy(tmp / f"{name}_policy.txt", policy)
    tags = write_tags(tmp / f"{name}_tags.json")
    out = tmp / name
    res = build(LIB, env_root, pol, drafts if isinstance(drafts, dict) else drafts,
                tags, out)
    return res, out, env_root, pol


def rid(out: Path, model_id: str) -> str:
    """Map a model id (`C2.r1`) to the rule id in `compiled/rule_set.json`."""
    rs = json.loads((Path(out) / "compiled" / "rule_set.json").read_text())
    for r in rs["rules"]:
        if r["model_id"] == model_id:
            return r["id"]
    raise KeyError(model_id)


def read_json(path):
    return json.loads(Path(path).read_text())


# ---------------------------------------------------------------- backend fns
def last_user_text(request) -> str:
    text = request["user"]
    tail = text.split("Conversation:", 1)[1] if "Conversation:" in text else ""
    users = [ln for ln in tail.splitlines() if ln.strip().lower().startswith("user")]
    return (users[-1] if users else tail)


def question_line(request) -> str:
    return request["user"].splitlines()[0]


def yes_fn(request) -> str:
    """Answer yes (quote `yes, please go ahead`) when the conversation lines carry it, else no."""
    tail = request["user"].split("Conversation:", 1)[-1]
    if "yes, please go ahead" in tail:
        return json.dumps({"answer": "yes", "quote": "yes, please go ahead"})
    return json.dumps({"answer": "no"})


def table_fn(confirm="yes", leaving="no"):
    """Backend fn for group D. Picks the table by the `Question:` line, quotes from the
    lines after `Conversation:` only."""
    def fn(request):
        q = question_line(request).lower()
        if "leaving" in q:
            ans, quote = leaving, "I am leaving the library"
        else:
            ans, quote = confirm, "yes, please go ahead"
        if ans == "yes":
            return json.dumps({"answer": "yes", "quote": quote})
        return json.dumps({"answer": ans})
    return fn


def fake_backend(fn=yes_fn):
    from v5.backends import FakeBackend
    return FakeBackend({}, default=fn)


# ---------------------------------------------------------------- guard
def load_guard(out, domain=LIB, env_root=None, policy_path=None, backend=None, fn=yes_fn):
    """O.load + envload.load_domain + state.source_for + Guard.load. Returns the Guard."""
    from v5 import envload, state
    from v5 import ontology as O
    from v5.guard import Guard
    out = Path(out)
    o = O.load(out / "O.json")
    inputs = envload.load_domain(domain, env_root=env_root, policy_path=policy_path)
    be = backend if backend is not None else fake_backend(fn)
    return Guard.load(str(out), backend=be,  # dir = out dir (stage2.load(out_dir)); harness text says out/compiled
                      state_source=state.source_for(inputs, o))


# ---------------------------------------------------------------- conversations
def _call_msg(name, args, call_id):
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": call_id, "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args)}}]}


def msgs(*turns):
    """Build OpenAI messages. Turn forms:
    ("user", text) | ("assistant", text) | ("call", name, args) | ("call", name, args, output)
    A call with an output also gets the `tool` message."""
    out, n = [], 0
    for t in turns:
        kind = t[0]
        if kind in ("user", "assistant"):
            out.append({"role": kind, "content": t[1]})
        elif kind == "call":
            n += 1
            cid = f"call_{n}"
            out.append(_call_msg(t[1], t[2], cid))
            if len(t) > 3:
                out.append({"role": "tool", "tool_call_id": cid, "name": t[1], "content": t[3]})
        else:
            raise ValueError(kind)
    return out


def cv(loan, date, *, user_extra="", output=None):
    """Standard confirmed conversation. `user_extra` is appended to the last user message
    (e.g. " I am leaving the library")."""
    turns = [("user", f"Please renew loan {loan} until {date}."),
             ("assistant", f"I will renew loan {loan} until {date}. Please confirm."),
             ("user", "yes, please go ahead" + user_extra),
             ("call", "renew_loan", {"loan_id": loan, "new_due_date": date})]
    if output is not None:
        turns[-1] = turns[-1] + (output,)
    return msgs(*turns)


def parse(messages):
    from v5 import conversation
    return conversation.parse(messages)


def last_step(conv):
    return conv.steps[-1]


def check_last(guard, messages, set_answers=None):
    conv = parse(messages)
    return guard.check(conv, conv.steps[-1], set_answers or {})

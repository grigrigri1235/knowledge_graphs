"""Part 20 (updated for plan_restructure.md and plan_review_fixes.md): check every number in outline_method.tex against its source;
where the development-run numbers may appear; names, paragraph counts, todos.

Sources: v1_extract.json (verified against the report by verify_extract.py), tracker_v4_report.md lines,
brainstorm.md (BS) lines. Writes docs/planning/paper/outline_number_check.md. Run from repo root.
Optional: check_numbers.py <tex> [<report.md>] checks a copy of the tex (used to test that the checks can fail);
the report then goes next to that copy, never over the real report.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
TEX_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/reports/paper/outline_method.tex"
if len(sys.argv) > 2:
    OUT = Path(sys.argv[2])
elif len(sys.argv) > 1:
    OUT = TEX_PATH.with_name(TEX_PATH.stem + "_number_check.md")
else:
    OUT = ROOT / "docs/planning/paper/outline_number_check.md"
TEX = TEX_PATH.read_text()
BODY = re.sub(r"(?<!\\)%.*", "", TEX)
X = json.loads((ROOT / "docs/reports/paper/method_figs/data/v1_extract.json").read_text())
rows, problems = [], []


def add(where, tex_val, src, src_val, ok=None):
    ok = (str(tex_val) == str(src_val)) if ok is None else ok
    rows.append((where, tex_val, src, src_val, "yes" if ok else "**NO**"))
    if not ok:
        problems.append(f"{where}: tex {tex_val} vs {src} {src_val}")


def f4(v):
    return "0" if v == 0 else f"{v:.4f}"


def table(label):
    m = re.search(r"\\label\{" + label + r"\}.*?\\begin\{tabular\}.*?\n(.*?)\\end\{tabular\}", BODY, re.S)
    if not m:  # a missing table is a failed check, not a crash
        add(f"table {label}", "missing", "label in tex", "found")
        return ""
    return m.group(1)


def rows_of(tab):
    """Yield (block_title, cells) for each data row."""
    block = None
    for raw in tab.split("\\\\"):
        r = re.sub(r"\\(toprule|midrule|bottomrule|cmidrule(\([a-z]*\))?\{[^}]*\})", "", raw).strip()
        if not r:
            continue
        mb = re.match(r"\\multicolumn\{\d+\}\{l\}\{(.*)\}$", r, re.S)
        if mb:
            block = mb.group(1)
            continue
        yield block, [c.strip() for c in r.split("&")]


# ---------- body / appendix split
parts = BODY.split("\\appendix")
add("\\appendix splits the tex in 2 parts", len(parts), "one \\appendix", 2)
MAIN = parts[0]
APPX = parts[1] if len(parts) > 1 else ""

ARM = {"No guard": "none", "LLM guard": "direct", "LLM guard + our code facts": "direct_facts_v4",
       "Rules + Judge": "tgr_frozen", "\\method{}": "tgr_tracker_v4"}
# appendix block titles -> json test (plan_restructure.md N2)
TEST_OF = [("Main test", "B2'"), ("Long-task test", "B3'"), ("Weak-agent test", "H")]


def test_of(block):
    title = re.sub(r"^\\textit\{", "", block)
    for k, t in TEST_OF:
        if title.startswith(k):
            return t
    return None


# ---------- T1 main tables: the tau-bench (dev) blocks hold no real result number (new runs, plan E4/E5)
OK_CELL = re.compile(r"^(XX\.X|0|--|\\todo\{[^{}]*\})$")
for lab in ["tab:main"]:
    blocks, bad = [], []
    for block, c in rows_of(table(lab)):
        if block is None or "(dev" not in block:
            continue
        if block not in blocks:
            blocks.append(block)
        bad += [f"{c[0]} '{x}'" for x in c[1:] if not OK_CELL.match(x)]
    add(f"T1 {lab}: dev blocks found", len(blocks), "plan E4: tau-bench + long retail tasks", 2)
    add(f"T1 {lab}: real numbers in dev blocks", "; ".join(bad) or "none", "plan E4: only XX.X / 0 / -- / \\todo", "none")

# ---------- A1 development runs, every arm (+ old harm from report §7.1 l.566-593)
OLD_HARM = {"B2'": {"none": "17.8", "direct": "17.8", "direct_facts_v4": "18.5", "tgr_frozen": "16.8", "tgr_tracker_v4": "19.2"},
            "B3'": {"none": "25.4", "direct": "20.6", "direct_facts_v4": "19.0", "tgr_frozen": "25.4", "tgr_tracker_v4": "23.8"},
            "H": {"none": "31.6", "direct": "18.4", "direct_facts_v4": "18.4", "tgr_frozen": "24.5", "tgr_tracker_v4": "18.4"}}
seen = []
for block, c in rows_of(table("tab:fullv1")):
    if block is None or c[0] not in ARM:
        continue
    t = test_of(block)
    if t is None:
        add(f"A1 block '{block}'", "unknown block", "Main / Long-task / Weak-agent test", "known block", ok=False)
        continue
    seen.append(t)
    a = X[t]["arms"][ARM[c[0]]]
    add(f"A1 {t} {c[0]} success+CI", c[1], "json success [low, high]",
        f"{a['success']:.3f} [{a['success_low']:.3f}, {a['success_high']:.3f}]")
    add(f"A1 {t} {c[0]} whole$", c[2], "json cost_per_conversation", f4(a["cost_per_conversation"]))
    add(f"A1 {t} {c[0]} guard$", c[3], "json guard_cost_per_conversation", f4(round(a["guard_cost_per_conversation"], 4)))
    add(f"A1 {t} {c[0]} upper-bound harm", c[4], "report §7.1 'harm got through'", OLD_HARM[t][ARM[c[0]]])
add("A1 rows per test", " ".join(f"{t}:{seen.count(t)}" for _, t in TEST_OF), "5 arms x 3 tests", "B2':5 B3':5 H:5")

# ---------- A2 development runs, cost by role
seen = []
for block, c in rows_of(table("tab:roles")):
    if block is None or c[0] not in ARM:
        continue
    t = test_of(block)
    if t is None:
        add(f"A2 block '{block}'", "unknown block", "Main / Long-task / Weak-agent test", "known block", ok=False)
        continue
    seen.append(t)
    a = X[t]["arms"][ARM[c[0]]]
    r = a["cost_per_conversation_by_role"]
    for i, role in [(1, "agent"), (2, "user"), (3, "guard")]:
        add(f"A2 {t} {c[0]} {role}", c[i], f"json by_role.{role}", f4(round(r[role], 4)))
    g = a["guard_llm_calls_per_conversation"]
    add(f"A2 {t} {c[0]} guard calls", c[4], "json guard llm calls/conv", "0" if g == 0 else f"{g:.1f}")
add("A2 rows per test", " ".join(f"{t}:{seen.count(t)}" for _, t in TEST_OF), "4 arms x 3 tests", "B2':4 B3':4 H:4")

# ---------- T4 sources (report §3.1 l.193-198)
T4 = {"Call arguments": "9", "Database": "14", "Database + tool log": "9", "Tool log": "1",
      "Message structure": "7", "Tiny question": "26", "\\textbf{Total}": "\\textbf{66}"}
for block, c in rows_of(table("tab:sources")):
    if c[0] in T4:
        add(f"T4 {c[0]}", c[-1], "report §3.1 l.193-205", T4[c[0]])

# ---------- T2 tau-bench (dev) row of the carries-over table (BS l.133, l.224)
t2 = re.search(r"airline \+ retail \(dev\) & (.*?)\\\\", BODY).group(1).split("&")
add("T2 tau-bench facts", t2[0].strip(), "BS l.224 / report l.205", "66")
add("T2 tau-bench code-only", t2[1].strip(), "BS l.224 (40 of 66 = 60.6%)", "40 (61\\%)")
add("T2 tau-bench build $", t2[2].strip(), "BS l.133", "0.017 / 0.011")


# ---------- in-text numbers
def present(pattern, where, src, note, text=BODY):
    ok = re.search(pattern, text) is not None
    add(where, note if ok else "missing", src, note, ok=ok)


g = {t: X[t]["arms"]["tgr_tracker_v4"]["guard_cost_per_conversation"] / X[t]["arms"]["tgr_frozen"]["guard_cost_per_conversation"] for t in ["B2'", "B3'", "H"]}
w = {t: X[t]["arms"]["tgr_tracker_v4"]["cost_per_conversation"] / X[t]["arms"]["tgr_frozen"]["cost_per_conversation"] for t in ["B2'", "B3'", "H"]}
gs = " / ".join(f"{g[t]:.2f}" for t in g)
ws = " / ".join(f"{w[t]:.2f}" for t in w)
add("text guard ratio (json)", gs, "BS l.222 '0.10 / 0.06 / 0.06'", "0.10 / 0.06 / 0.06")
add("text whole ratio (json)", ws, "BS l.223 / report l.605-607", "0.67 / 0.58 / 0.45")
present(r"0\.10 / 0\.06 / 0\.06", "text guard ratio in appendix (dev runs)", "BS l.222", "0.10 / 0.06 / 0.06", APPX)
present(r"0\.67 / 0\.58 / 0\.45", "text whole ratio in appendix (dev runs)", "BS l.223", "0.67 / 0.58 / 0.45", APPX)
pct = f"{min(g.values()) * 100:.0f}--{max(g.values()) * 100:.0f}"
add("guard share range (json, %)", pct, "same ratios as BS l.222, as %", "6--10")
present(r"costs only 6--10\\% of Rules \+ Judge", "6--10% in appendix (dev runs)", "BS l.222", "6--10%", APPX)
s24 = f"{X[chr(66)+'2'+chr(39)]['arms']['tgr_tracker_v4']['checks_needing_llm_share']*100:.0f}% vs {X['B2'+chr(39)]['arms']['tgr_frozen']['checks_needing_llm_share']*100:.0f}%"
add("text checks needing LLM, main test (json)", s24, "BS l.224", "24% vs 88%")
present(r"24\\% of checks need an LLM call under \\method\{\} against 88\\%", "24%/88% in appendix (dev runs)", "BS l.185/224", "24% vs 88%", APPX)
h = X["H"]["claim"]
hs = f"+{h['diff']:.3f} [+{h['low']:.3f}, +{h['high']:.3f}]"
add("text weak-agent gain (json claim H)", hs, "BS l.37 '+0.143'", "+0.143 [+0.041, +0.245]")
present(r"\$\+0\.143\$ \[\$\+0\.041\$, \$\+0\.245\$\]", "weak-agent gain in appendix (dev runs)", "json claims (H)", "+0.143 [+0.041, +0.245]", APPX)
present(r"40 of 66 facts use code only and 26 use code plus a tiny question \(12 distinct questions, 98 rules\)",
        "text method facts (body)", "BS l.224, report l.205", "40/66, 26, 12, 98", MAIN)
present(r"40 of 66 facts are code-only and the build cost \\\$0\.017 \(airline\) / \\\$0\.011 \(retail\)",
        "text carries-over (body)", "BS l.133, l.224", "40/66, $0.017/$0.011", MAIN)
present(r"26 of 66", "Limitations 26 facts", "BS l.196 / report l.205", "26 of 66", MAIN)
present(r"42 airline, 24 retail", "Appendix A facts split", "report l.798, l.845", "42 / 24", APPX)
present(r"agent \\\$0\.0117 under \\method\{\} against \\\$0\.0168", "appendix cost-by-role, weak-agent test agent $", "report l.619-620 + json", "0.0117 / 0.0168", APPX)
add("json H agent cost v4 / frozen", f"{X['H']['arms']['tgr_tracker_v4']['cost_per_conversation_by_role']['agent']:.4f} / {X['H']['arms']['tgr_frozen']['cost_per_conversation_by_role']['agent']:.4f}",
    "report l.619-620", "0.0117 / 0.0168")
present(r"above \$-0\.10\$ \(success\) and top end below \$\+0\.05\$", "margins", "BS l.114", "-0.10 / +0.05", MAIN)
present(r"bootstrap \(10k\)", "bootstrap 10k", "BS l.110", "10k", MAIN)
present(re.escape("Three tiny questions were changed after they failed their made-up cases"),
        "dev tuning: 3 questions changed (appendix, review N10)", "BS l.132 (K3/K4/K13 changed)", "3 questions changed", APPX)
present(r"99 tasks \$\\times\$ 3", "main test size (appendix)", "report l.562", "99 x 3", APPX)
present(r"64 long retail tasks", "long-task test size (appendix)", "report l.573", "64", APPX)
present(r"98 tasks \$\\times\$ 1", "weak-agent test size (appendix)", "report l.584", "98 x 1", APPX)
present(r"after 2 blocks", "way out after 2 blocks", "BS l.172", "2", MAIN)
present(r"1--2 messages", "1-2 messages", "BS l.148/170", "1-2", MAIN)

# ---------- old harm numbers only in the appendix
leaks = [v for t in OLD_HARM.values() for v in t.values() if re.search(r"(?<![\d.])" + re.escape(v) + r"(?![\d])", MAIN)]
add("old harm numbers outside appendix", ", ".join(sorted(set(leaks))) or "none", "rule: appendix only", "none")
dff = re.search(r"our code facts", MAIN)
add("'LLM guard + our code facts' outside appendix", "found" if dff else "none", "rule: appendix only", "none")

# ---------- (a) no development-run number before \appendix (plan_restructure.md §8)
# The body may keep method counts and "0.017 / 0.011". "720" and K3/K4/K13 appear nowhere (checked below). Model names are masked first
# (e.g. "gpt-5.4-nano" would match the guard-calls value 5.4 of tab:roles). The value 0 is skipped.
DEV_TEXT = [r"0\.10 / 0\.06 / 0\.06", r"0\.67 / 0\.58 / 0\.45", r"6--10", r"24\\%[^.]*?88\\%", r"\+0\.143"]
dev_nums = set()
for lab in ["tab:fullv1", "tab:roles"]:
    for block, c in rows_of(table(lab)):
        if block is not None:
            dev_nums.update(n for x in c[1:] for n in re.findall(r"\d+(?:\.\d+)?", x) if n != "0")
dev_nums.update(["0.143", "0.041", "0.245"])
masked = re.sub(r"\b(?:gpt|grok)-[\w.\-]*", "<model>", MAIN)
hits = [p for p in DEV_TEXT if re.search(p, masked)]
hits += sorted(n for n in dev_nums if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d])", masked))
add("dev-run strings scanned", len(DEV_TEXT) + len(dev_nums), "text strings + tab:fullv1/tab:roles values", ">=40",
    ok=len(DEV_TEXT) + len(dev_nums) >= 40)
add("dev-run strings before \\appendix", ", ".join(hits) or "none", "plan §8: appendix only (model names masked)", "none")
# R8 (review_findings.md): "720" and the internal ids K3/K4/K13 are gone from the whole tex (comments too)
for name, pat in [("720", r"(?<![\d.])720(?!\d)"), ("K3 / K4 / K13", r"\bK(?:3|4|13)\b")]:
    add(f"'{name}' anywhere in tex", len(re.findall(pat, TEX)), "review R8: plain words, ids nowhere", 0)

# ---------- (b) gpt-5-nano only after \appendix
add("'gpt-5-nano' before \\appendix", len(re.findall(r"gpt-5-nano", MAIN)), "plan §8: appendix only", 0)
n = len(re.findall(r"gpt-5-nano", APPX))
add("'gpt-5-nano' in the appendix", n, "dev runs: weak agent", ">=1", ok=n >= 1)

# ---------- (c) no v1 / B2 / B3 anywhere in the tex (whole file, comments too; label tab:fullv1 is allowed)
for name, pat in [("v1", r"\bv1\b"), ("B2 / B3", r"\bB[23]\b")]:
    found = re.findall(pat, TEX)
    add(f"word '{name}' in tex", len(found), "plan §2 naming: never", 0)

# ---------- (d) the Option D models are in tab:models (BS §15 row 12); one vendor, so no Grok anywhere
mod = table("tab:models")
for m in ["gpt-6-luna", "gpt-5.3-codex"]:
    add(f"'{m}' in tab:models", "yes" if m in mod else "missing", "BS §15 row 14: Luna + codex only", "yes")
for word, pat in [("grok", r"grok"), ("main-grok", r"main-grok"), ("model stack", r"model stacks?")]:
    add(f"'{word}' in tex", len(re.findall(pat, TEX, re.I)), "BS §15 row 12: OpenAI only", 0)
# row 14: no gpt-6.2-sol, no strong-model check, no model swaps (the design waits, outside the tex, for a reviewer request)
for word, pat in [("gpt-6.2-sol", r"gpt-6\.2-sol"), ("strong-model / strong model", r"strong[- ]model"),
                  ("strong check / strong judge", r"strong (?:check|judge)"), ("tab:strong", r"tab:strong"),
                  ("sec:sweeps / model swaps", r"sec:sweeps|model swaps?"), ("maybe todo", r"maybe, decide later")]:
    add(f"'{word}' in tex", len(re.findall(pat, TEX, re.I)), "BS §15 row 14: no Sol", 0)

# ---------- (e) Option D design (BS §15 rows 12-14; review item 9): who plays which role, tries, sizes, comparator, open asks
ROLES = {  # role: model / effort
    "Agent S": "gpt-6-luna / medium",
    "Weak agent (W)": "gpt-6-luna / none",
    "User simulator": "gpt-6-luna / medium",
    "LLM guard": "gpt-6-luna / medium",
    "Judge in Rules + Judge": "gpt-6-luna / medium",
    "Tiny questions in \\method{}": "gpt-6-luna / low",
    "LLM inside published guards": "gpt-6-luna / medium",
    "Rule builder": "gpt-6-luna / medium",
    "Code-fact writer": "gpt-5.3-codex / \\todo{effort}",
}
got = {c[0]: " / ".join(c[1:3]) for _, c in rows_of(mod) if len(c) >= 3}
for role, want in ROLES.items():
    add(f"tab:models '{role}' (model / effort)", got.get(role, "missing"), "BS §15 rows 12-14", want)
add("tab:models data rows", sum(1 for b, c in rows_of(mod) if not c[0].startswith("\\textbf")), "BS §15 row 14", len(ROLES))
D_FACTS = [  # (what, regex in MAIN)
    ("tries S 4 / W 2 / Thinkingbox-Bench 1 (Setup)", r"4 tries per task for agent S and 2 for agent W \(Thinkingbox-Bench: 1 try\)"),
    ("tries in Table 3 caption", r"Tries per task: S 4, W 2; Thinkingbox-Bench and \\vone\{\} 1\."),
    ("Thinkingbox-Bench all 507 tasks", r"Thinkingbox-Bench \(all 507 tasks\)"),
    ("comparator: abstract cost ratio", r"costs XX\.X\$\\times\$ less than Rules \+ Judge"),
    ("comparator: abstract / intro 'Not worse'", r"illegal writes are not worse than under Rules \+ Judge"),
    ("comparator: intro Results + Evaluation bullet (2x)", r"(?s)(illegal writes not worse than under Rules \+ Judge.*){2}"),
    ("comparator: Results 'Main result'", r"not worse than Rules \+ Judge on success or illegal writes"),
    ("comparator: Conclusion", r"is not worse than Rules \+ Judge\."),
    ("comparator: Metrics", r"``not worse'' = the CI of \\method\{\} minus Rules \+ Judge"),
    ("todo: codex not approved", re.escape("\\todo{gpt-5.3-codex: not approved yet; pilot on one domain first}")),
    ("Limitations: one small model, no strong run", re.escape("\\item Every run uses one small model (gpt-6-luna) from one vendor;")),
    ("Metrics points to calls/tokens appendix", r"guard tokens, which do not depend on the model's price; Appendix~\\ref\{sec:calls\}"),
]
for what, pat in D_FACTS:
    present(pat, what, "BS §15 row 12 / grill Q8-Q10", "yes", MAIN)
add("\\label{sec:calls} in the appendix", "yes" if "\\label{sec:calls}" in APPX else "missing", "grill Q8", "yes")
add("'define agreement' todo left", len(re.findall(r"define agreement", BODY)), "grill Q9: defined", 0)
add("'150' anywhere in tex", len(re.findall(r"(?<![\d.])150(?!\d)", TEX)), "row 12: all 507 tasks", 0)
# row 15: ablations A-C and the frontier figure parked; CXBench license line removed; cost per source uses Q_k
n = len(re.findall(r"frontier|tab:ablations|ablation [ABC]|Low-effort judge|Ablations and analysis", TEX, re.I))
add("ablation / frontier words in tex", n, "BS §15 row 15: ablations parked", 0)
add("'academic use' in tex", len(re.findall(r"academic use", TEX, re.I)), "BS §15 row 15: CXBench license line removed", 0)
present(r"where \$Q_k\$ = the facts of check \$k\$ that need a tiny question",
        "cost per source: Q_k defined (Background, row 15)", "BS §15 row 15", "Q_k defined", MAIN)

# ---------- names (tex + figure scripts, incl. common.py)
names = {}
SRC = ROOT / "docs/reports/paper/method_figs/src"
for f in [TEX_PATH] + sorted(SRC.glob("f*.py")) + [SRC / "common.py"]:
    # skip the scripts' own self-check lists of banned names (e.g. BANNED = ["v3", ...]); they are never drawn
    txt = "\n".join(l for l in f.read_text().splitlines() if not re.match(r"\s*(BAD|BANNED)\s*=", l))
    hits = re.findall(r"\bv3\b|\bv4\b|\bTGR\b|\bDirect\b|D\+F|frozen TGR", txt)
    names[f.name] = hits
for k, v in names.items():
    add(f"forbidden names in {k}", ", ".join(v) or "none", "v3/v4/TGR/Direct/D+F never shown", "none")

# ---------- paragraph counts per section (BS §11)
EXP = {"Introduction": 7, "Related work": 5, "Background": 3, "Method": 9, "Experimental setup": 4, "Results": 5}  # setup 5 -> 4: BS §15; ablations 4 -> 3: row 14 (model swaps gone); Ablations section parked: BS §15 row 15
secs = re.split(r"\\section\{", MAIN)[1:]
for s in secs:
    title = s.split("}")[0]
    for k, n in EXP.items():
        if title.startswith(k):
            add(f"paragraphs in §{k}", len(re.findall(r"\\para\{", s)), "BS §11", n)

# ---------- todos per open item (BS §14)
for item in ["14.2", "14.4", "14.5", "14.6", "14.7", "14.9", "14.10", "14.11"]:
    n = len(re.findall(r"\\todo\{" + re.escape(item) + r"(?![\d])", BODY))
    add(f"\\todo for §{item}", n, "plan §5 map: >=1", ">=1", ok=n >= 1)
for item, why in [("14.3", "settled by task: 0"), ("14.8", "settled by task: 0"), ("14.1", "internal, not in tex (BS §15): 0")]:
    n = len(re.findall(r"\\todo\{" + re.escape(item) + r"(?![\d])", BODY))
    add(f"\\todo for §{item}", n, why, 0)
present(r"\\todo\{check that Thinkingbox-Bench lets a guard see each tool call before it runs\}", "Thinkingbox-Bench hook (check)", "BS l.68", "todo")
for word in ["azure", "smoke"]:
    n = len(re.findall(word, BODY, re.I))
    add(f"word '{word}' in tex", n, "BS §15: never in the paper", 0)

# ---------- review fixes (review_findings.md R1-R13, plan_review_fixes.md §2)
def sec(text, title):
    """Text of the first \\section whose title starts with `title` ("" if none)."""
    for s in re.split(r"\\section\*?\{", text)[1:]:
        if s.startswith(title):
            return s
    return ""


def para(text, name):
    """Text of \\para{name}, up to the next \\para, blank line or environment ("" if none)."""
    m = re.search(r"\\para\{" + re.escape(name) + r"\}(.*?)(?=\\para\{|\n\s*\n|\\begin\{|\\end\{|$)", text, re.S)
    return m.group(1) if m else ""


# R13: always the full name (whole tex; the \cite / \bibitem key "thinkingbox" is lower case)
n = len(re.findall(r"Thinkingbox(?!-Bench)", TEX))
add("'Thinkingbox' without '-Bench' in tex", n, "review R13: full name everywhere", 0)
n = len(re.findall(r"Thinkingbox-Bench", TEX))
add("'Thinkingbox-Bench' in tex", n, "review R13", ">=1", ok=n >= 1)
# R7: "Development runs" (sec:dev) is the last appendix section
last = (re.split(r"\\section\*?\{", APPX)[1:] or [""])[-1]
add("last appendix section", last.split("}")[0] or "none", "review R7", "Development runs")
add("\\label{sec:dev} in the last appendix section", "yes" if "\\label{sec:dev}" in last else "no", "review R7", "yes")
# R4: tau3 airline/retail = same domains as tau-bench, not a new domain
n = len(re.findall(r"new domain", TEX, re.I))
add("'new domain' in tex", n, "review R4", 0)
i = BODY.find("\\label{tab:general}")
j = BODY.rfind("\\caption{", 0, i) if i >= 0 else -1
cap = BODY[j:i] if j >= 0 else ""
add("tab:general caption: dagger note 'Same domains as'", "yes" if "$^\\dagger$Same domains as" in cap else "missing", "review R4", "yes")
add("tab:general: dagger on tau3 airline/retail row", "yes" if re.search(r"airline/retail\$\^\\dagger\$", table("tab:general")) else "missing",
    "review R4", "yes")
# R1: the dev runs' illegal writes are unknown, said in the Results "Main result" paragraph
mr = para(sec(MAIN, "Results"), "Main result")
add("Results 'Main result': dev illegal writes unknown", "yes" if "their illegal writes are not known yet" in mr else "missing", "review R1", "yes")
# R5: the "Evaluation" contribution is marked as planned
m = re.search(r"\\item \\textbf\{Evaluation\}(.*?)(?=\\item|\\end\{itemize\})", MAIN, re.S)
n = m.group(1).count("\\XX") if m else 0
add("'Evaluation' contribution: \\XX count", n if m else "bullet missing", "review R5", ">=1", ok=n >= 1)
# R7 layout: \raggedbottom in the preamble; no page break after \appendix (the one \clearpage is before the bibliography)
pre = BODY.split("\\begin{document}")[0]
add("\\raggedbottom in preamble", "yes" if re.search(r"\\raggedbottom\b", pre) else "missing", "review R7", "yes")
n = len(re.findall(r"\\(?:clearpage|cleardoublepage|newpage)\b", APPX))
add("page breaks (\\clearpage / \\newpage) after \\appendix", n, "review R7", 0)
# R9: every rule-coverage cell (last column) of both main tables is XX.X or --; 14.11 stays in Metrics
for lab in ["tab:main"]:
    cov = [(c[0], c[-1]) for blk, c in rows_of(table(lab)) if blk is not None and len(c) == 10]
    add(f"{lab}: rule-coverage cells", len(cov), "data rows (External baselines rows skipped)", 37)
    bad = [f"{a} '{x}'" for a, x in cov if x not in ("XX.X", "--")]
    add(f"{lab}: rule-coverage cells not XX.X / --", "; ".join(bad) or "none", "review R9", "none")
mt = para(sec(MAIN, "Experimental setup"), "Metrics and stats")
add("\\todo{14.11} in Setup 'Metrics and stats'", "yes" if re.search(r"\\todo\{14\.11(?!\d)", mt) else "missing", "review R9", "yes")

# ---------- non-ASCII characters in the tex
na = sorted(set(ch for ch in TEX if ord(ch) > 127))
add("non-ASCII chars in tex", " ".join(na) or "none", "pdflatex utf8 default", "§ only", ok=set(na) <= {"§"})

# ---------- write report
lines = ["# Outline number check (part 20, updated for plan_restructure.md)", "",
         f"Tex: `{TEX_PATH.name}`. Rows: {len(rows)}. Mismatches: {len(problems)}.", ""]
if problems:
    lines += ["## Mismatches", ""] + [f"- {p}" for p in problems] + [""]
lines += ["## All checks", "", "| where | in .tex | source | source value | match |", "|---|---|---|---|---|"]
lines += [f"| {a} | {str(b).replace('|', '/')} | {c} | {str(d).replace('|', '/')} | {e} |" for a, b, c, d, e in rows]
OUT.write_text("\n".join(lines) + "\n")
print(f"rows={len(rows)} mismatches={len(problems)} report={OUT}")
for p in problems:
    print("MISMATCH", p)

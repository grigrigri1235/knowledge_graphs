"""Static check of outline_method.tex (pdflatex may be missing).

Checks: \\begin/\\end balance and nesting, braces balance, every \\includegraphics file exists,
every \\ref has a \\label, every \\cite key has a \\bibitem, no leftover END-OF-BODY marker,
table rows have the declared number of columns (multicolumn-aware). Run from repo root.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
TEX = ROOT / "docs/reports/paper/outline_method.tex"
FIGS = ROOT / "docs/reports/paper/method_figs"
src = TEX.read_text()
body = re.sub(r"(?<!\\)%.*", "", src)  # drop comments
errors = []

# environments
stack = []
for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", body):
    kind, env = m.groups()
    line = body[:m.start()].count("\n") + 1
    if kind == "begin":
        stack.append((env, line))
    elif not stack or stack[-1][0] != env:
        errors.append(f"l.{line}: \\end{{{env}}} does not match {stack[-1] if stack else 'nothing'}")
    else:
        stack.pop()
if stack:
    errors.append(f"unclosed environments: {stack}")

# braces
depth = 0
for i, ch in enumerate(body):
    if ch == "{" and (i == 0 or body[i - 1] != "\\"):
        depth += 1
    elif ch == "}" and (i == 0 or body[i - 1] != "\\"):
        depth -= 1
        if depth < 0:
            errors.append(f"l.{body[:i].count(chr(10)) + 1}: unmatched }}")
            depth = 0
if depth:
    errors.append(f"{depth} unclosed {{")

# figures, refs, cites
for f in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", body):
    if not (FIGS / f).exists():
        errors.append(f"missing figure file: {f}")
labels = set(re.findall(r"\\label\{([^}]+)\}", body))
for r in re.findall(r"\\ref\{([^}]+)\}", body):
    if r not in labels:
        errors.append(f"\\ref{{{r}}} has no \\label")
bib = set(re.findall(r"\\bibitem\{([^}]+)\}", body))
for group in re.findall(r"\\cite\{([^}]+)\}", body):
    for k in group.split(","):
        if k.strip() not in bib:
            errors.append(f"\\cite{{{k.strip()}}} has no \\bibitem")
if "END-OF-BODY" in src:
    errors.append("leftover END-OF-BODY marker")

# table column counts
for m in re.finditer(r"\\begin\{tabular\}\{((?:[^{}]|\{[^{}]*\})*)\}(.*?)\\end\{tabular\}", body, re.S):
    spec = re.sub(r"[<>]\{[^}]*\}", "", m.group(1))  # array package >{...} / <{...} column prefixes
    spec = re.sub(r"p\{[^}]*\}", "p", spec).replace("|", "")
    ncol = len(re.findall(r"[lcrp]", spec))
    start_line = body[:m.start()].count("\n") + 1
    for row in m.group(2).split("\\\\"):
        row = re.sub(r"\\(toprule|midrule|bottomrule|cmidrule(\([a-z]*\))?\{[^}]*\})", "", row).strip()
        if not row:
            continue
        cells = row.split("&")
        n = 0
        for c in cells:
            mc = re.search(r"\\multicolumn\{(\d+)\}", c)
            n += int(mc.group(1)) if mc else 1
        if n != ncol:
            errors.append(f"table at l.{start_line}: row has {n} cols, spec has {ncol}: {row[:60]!r}")

n_refs = len(re.findall(r"\\ref\{", body))
n_figs = len(re.findall(r"\\includegraphics", body))
n_todos = len(re.findall(r"\\todo\{", body)) - 1  # minus the macro definition
print(f"labels={len(labels)} refs={n_refs} figs={n_figs} bibitems={len(bib)} todo uses={n_todos}")
print("\n".join(errors) if errors else "no errors")
sys.exit(1 if errors else 0)

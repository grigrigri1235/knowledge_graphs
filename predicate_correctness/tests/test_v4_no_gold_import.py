"""Tracker v4: gold code and gold data never reach the guard, the tracker or the scoring code.

The v3 test (tests/test_no_gold_import.py) keeps running as a regression. Scan sets (P3.3 layout; explicit folders,
walked recursively, __pycache__ skipped):
  STRICT  tracker/** except tracker/scoring/ (tracker/*.py, facts, view, questions, guard, state, runner, and any new
          subfolder) plus data/facts/ and data/questions/: no import of gold code (`agent`, `agent.predicates`, any
          module with "gold" in its name) and no import of a scoring module (the old gold root `scoring` or
          `tracker.scoring...`);
  EXTRA   tracker/scoring/**, tests/**, scripts/**: no gold import; they may import `tracker.scoring...` modules whose
          name has no "gold" and no "p7_results" (relative imports are resolved first). The two no-gold test files
          (this one and the v3 one) are left out: they name the gold patterns on purpose.
Checks on every scanned file:
  1. no gold import (AST); in STRICT files also no scoring import;
  2. no gold path in the text (GOLD_PATTERNS). A mention of a scoring file of this repo ("tracker/scoring/...", and the
     pre-P3.3 forms "v3/scoring/v3_...", "v4/scoring/v4_..." that old docstrings still use) is not a hit anywhere;
     a gold name after it ("tracker/scoring/gold_loader.py", ".../p7_results.py") still is;
  3. no Python string constant that is exactly "gold" used as a path part: a value with a slash, an argument of a
     path call (os.path.join, Path, open, glob, ...), an operand of + or /, or the value of a name / key / keyword
     that names a path (GOLD_DIR = "gold"). "gold" as data (membership level, product color) is left alone. The
     run-time check (5) still catches any open of a gold file;
  4. a module name in a string (importlib targets such as "tracker.scoring.online.v4_report") is never gold code and,
     outside the allowed tracker.scoring modules, never a scoring module;
  5. at run time, in a fresh process: importing every STRICT module loads no gold or scoring module and opens no
     gold file; importing every EXTRA module loads no gold module and no scoring module other than allowed ones.
Planted cases show that each detector fires.

Run from predicate_correctness/ with the runner Python:
    ~/venvs/tau-bench/bin/python -B -m unittest tests.test_v4_no_gold_import -v
Standard library only. No LLM call, no network.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from tracker import env

sys.dont_write_bytecode = True
# Folders relative to predicate_correctness/, walked recursively. STRICT_EXCLUDE: subtrees of STRICT_DIRS left out.
STRICT_DIRS = ("tracker", "data/facts", "data/questions")
STRICT_EXCLUDE = ("tracker/scoring",)
EXTRA_DIRS = ("tracker/scoring", "tests", "scripts")
SELF = "tests/test_v4_no_gold_import.py"
# Files that name the gold patterns on purpose (this test and the v3 one): never scanned.
SKIP_FILES = (SELF, "tests/test_no_gold_import.py")
# Text naming a (non-gold) scoring file of this repo; removed before GOLD_PATTERNS are matched. The v3/v4 forms are
# pre-P3.3 paths that old docstrings still mention.
ALLOWED_SCORING_TEXT = ("tracker/scoring/", "v3/scoring/v3_", "v4/scoring/v4_")
# Not-vacuous floors (~70% of the counts at P3.3: 47 strict files, 56 extra files).
MIN_STRICT_FILES = 33
MIN_EXTRA_FILES = 39

# As tests/test_no_gold_import.py (case-sensitive on purpose).
GOLD_PATTERNS = (
    "from_shieldagent/gold", "from_shieldagent.gold", "from_shieldagent\\gold", "vendor/gold", "vendor/tgr/gold",
    "data/gold",
    "agent/predicates", "agent.predicates",
    "ShieldAgent/aspm", "ShieldAgent/policies", "ShieldAgent/agent",
    "scripts/aspm_src", "aspm_src", "build_aspm", "validate_aspm", "p6_gold_score",
    "gold.jsonl", "gold_v2", "gold_loader", "scoring.p7_results", "p7_results", "scoring/",
)
BANNED_IMPORT_ROOTS = ("agent", "scoring")
TEXT_EXT = (".py", ".json", ".md", ".txt", ".cfg", ".toml", ".yaml", ".yml", ".sh")
PATH_CALL_WORDS = ("join", "Path", "path", "open", "glob", "listdir", "walk", "exists", "isdir", "isfile", "copy",
                   "remove", "makedirs", "mkdir")
_MODULE_STRING = re.compile(r"^(agent|scoring|tracker\.scoring|(?:base|v3|v4)\.scoring|from_shieldagent)"
                            r"(\.[A-Za-z_][A-Za-z0-9_]*)+$"
                            r"|^[A-Za-z_.]*gold[A-Za-z_.]*$")


# ------------------------------------------------------------------------------------------------ file sets
def _rel(path: str, root: str = env.ROOT) -> str:
    return os.path.relpath(path, root).replace(os.sep, "/")


def walk_files(root: str, dirs, exclude=()):
    """Every file below root/<d> for d in dirs (recursive, sorted, no __pycache__), minus the relative paths (files or
    folders) in exclude."""
    out = []
    for d in dirs:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, *d.split("/"))):
            dirnames[:] = sorted(x for x in dirnames if x != "__pycache__"
                                 and _rel(os.path.join(dirpath, x), root) not in exclude)
            out += [os.path.join(dirpath, f) for f in sorted(filenames)
                    if _rel(os.path.join(dirpath, f), root) not in exclude]
    return out


def strict_files(root: str = env.ROOT):
    return walk_files(root, STRICT_DIRS, STRICT_EXCLUDE + SKIP_FILES)


def extra_files(root: str = env.ROOT):
    return walk_files(root, EXTRA_DIRS, SKIP_FILES)


def files_to_scan(root: str = env.ROOT):
    return strict_files(root) + extra_files(root)


def is_extra(path: str, root: str = env.ROOT) -> bool:
    rel = _rel(path, root)
    return any(rel.startswith(d + "/") for d in EXTRA_DIRS)


def module_names(paths, root: str = env.ROOT):
    """The sorted module names of the .py files among paths (a package's __init__.py is the package)."""
    out = []
    for p in paths:
        if p.endswith(".py"):
            m = _rel(p, root)[:-3].replace("/", ".")
            out.append(m[: -len(".__init__")] if m.endswith(".__init__") else m)
    return sorted(out)


def package_of(path: str, root: str = env.ROOT) -> str:
    return os.path.dirname(os.path.relpath(path, root)).replace(os.sep, ".")


def _read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------ detectors
def text_hits(text: str):
    for allowed in ALLOWED_SCORING_TEXT:
        text = text.replace(allowed, "\0")
    return [p for p in GOLD_PATTERNS if p in text]


def is_scoring_module(name: str) -> bool:
    """A module of a scoring folder: the old gold root `scoring` or `tracker.scoring...` (P3.3 layout)."""
    return name.split(".")[0] == "scoring" or name == "tracker.scoring" or name.startswith("tracker.scoring.")


def allowed_scoring_module(name: str) -> bool:
    """EXTRA files only: a tracker.scoring module that is not gold and not p7_results."""
    low = name.lower()
    return ((name == "tracker.scoring" or name.startswith("tracker.scoring."))
            and "gold" not in low and "p7_results" not in low)


def import_hits(source: str, allow_scoring: bool = False, package: str = ""):
    """Imported module names that are gold code, contain 'gold', or (unless allowed) are of a scoring folder."""
    hits = []
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if package and node.level:
                parts = package.split(".")
                base = parts[:len(parts) - (node.level - 1)] if node.level - 1 < len(parts) else []
                mod = ".".join(base + ([mod] if mod else []))
            names = [mod] + [f"{mod}.{a.name}" if mod else a.name for a in node.names]
        for n in names:
            if allow_scoring and allowed_scoring_module(n):
                continue
            if n.split(".")[0] in BANNED_IMPORT_ROOTS or is_scoring_module(n) or "gold" in n.lower():
                hits.append(n)
    return hits


PATH_NAME_WORDS = ("dir", "path", "root", "folder", "file")


def _names_path(text: str) -> bool:
    return any(w in text.lower() for w in PATH_NAME_WORDS)


def _is_path_context(node: ast.Constant, parents: dict) -> bool:
    """Is a "gold" constant used as a path part? A value with a slash ("gold/", "/gold") always is. Otherwise: an
    argument of a call that builds or opens a path (os.path.join, Path, open, glob, ...), an operand of + or /
    (BASE + "/" + "gold"), or the value given to a name, key or keyword that names a path (GOLD_DIR = "gold",
    {"dir": "gold"}). Everything else is a data value (a membership level, a product color in a test fixture)."""
    if any(c in node.value for c in "/\\"):
        return True
    parent = parents.get(node)
    if isinstance(parent, ast.Starred):
        parent = parents.get(parent)
    if isinstance(parent, (ast.Tuple, ast.List)) and isinstance(parents.get(parent), ast.Starred):
        parent = parents.get(parents.get(parent))
    if isinstance(parent, ast.Call):
        in_args = any(x is node or (isinstance(x, ast.Starred) and any(y is node for y in ast.walk(x)))
                      for x in parent.args)
        return in_args and any(w in ast.unparse(parent.func) for w in PATH_CALL_WORDS) or (
            isinstance(parent.func, ast.Attribute) and parent.func.attr == "joinpath")
    if isinstance(parent, ast.BinOp):
        return isinstance(parent.op, (ast.Add, ast.Div))
    if isinstance(parent, (ast.Assign, ast.AnnAssign)):
        targets = parent.targets if isinstance(parent, ast.Assign) else [parent.target]
        return any(_names_path(ast.unparse(t)) for t in targets)
    if isinstance(parent, ast.Dict):
        return any(v is node and isinstance(k, ast.Constant) and isinstance(k.value, str) and _names_path(k.value)
                   for k, v in zip(parent.keys, parent.values))
    if isinstance(parent, ast.keyword):
        return bool(parent.arg) and _names_path(parent.arg)
    return False


def gold_constants(source: str):
    """String constants that are exactly a gold path part ("gold", "gold/") used as a path (_is_path_context)."""
    tree = ast.parse(source)
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.strip("/\\").lower() == "gold" and _is_path_context(node, parents)]


def module_string_hits(source: str):
    """String constants that name a gold module or (other than an allowed tracker.scoring module) a scoring module."""
    hits = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and _MODULE_STRING.match(node.value):
            v = node.value
            if allowed_scoring_module(v) or v.strip("/\\").lower() == "gold":   # a plain "gold": gold_constants
                continue
            if v.split(".")[0] in ("agent", "scoring") or is_scoring_module(v) or "gold" in v.lower() \
                    or "p7_results" in v or v.startswith("from_shieldagent.gold"):
                hits.append(v)
    return hits


# The run-time check (fresh process; cwd = root, root first on PYTHONPATH; prints one JSON line).
# argv: root, comma list of folders, "1" = allow the tracker.scoring modules (as allowed_scoring_module), comma list of
# relative paths (files or folders) to leave out. "tracker_file": where `tracker` was loaded from (a planted tree must
# use its own `tracker`, not the installed one).
_RUNTIME = r"""
import importlib, json, os, sys
sys.dont_write_bytecode = True
pc = os.path.abspath(sys.argv[1])
opened = []
def hook(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        opened.append(os.fsdecode(args[0]))
sys.addaudithook(hook)
allow = sys.argv[3] == "1"
skip = set(x for x in sys.argv[4].split(",") if x)
def rel(p):
    return os.path.relpath(p, pc).replace(os.sep, "/")
mods, errors = [], {}
for d in [x for x in sys.argv[2].split(",") if x]:
    base = os.path.join(pc, *d.split("/"))
    if not os.path.isdir(base):
        continue
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(x for x in dirnames if x != "__pycache__" and rel(os.path.join(dirpath, x)) not in skip)
        for f in sorted(filenames):
            r = rel(os.path.join(dirpath, f))
            if f.endswith(".py") and r not in skip:
                m = r[:-3].replace("/", ".")
                if m.endswith(".__init__"):
                    m = m[: -len(".__init__")]
                mods.append(m)
for m in mods:
    try:
        importlib.import_module(m)
    except Exception as e:
        errors[m] = repr(e)
# The in-repo gold copy was deleted (P2). Its old paths stay forbidden, and so does the external gold repo, named by
# the env var TRACKER_GOLD_DIR (when set).
gold_dirs = tuple(os.path.abspath(x) for x in (os.path.join(pc, "from_shieldagent", "gold"), os.path.join(pc, "vendor", "gold"),
                                                os.path.join(pc, "vendor", "tgr", "gold"), os.path.join(pc, "data", "gold"),
                                                os.environ.get("TRACKER_GOLD_DIR")) if x)
def is_scoring(n):
    return n.split(".")[0] == "scoring" or n == "tracker.scoring" or n.startswith("tracker.scoring.")
def allowed_scoring(n):
    low = n.lower()
    return allow and (n == "tracker.scoring" or n.startswith("tracker.scoring.")) and "gold" not in low \
        and "p7_results" not in low
bad_mods = sorted(n for n, mod in list(sys.modules.items())
                  if n == "agent" or n.startswith("agent.") or "gold" in n.lower()
                  or (is_scoring(n) and not allowed_scoring(n))
                  or os.path.abspath(str(getattr(mod, "__file__", "") or "")).startswith(gold_dirs))
bad_open = sorted({p for p in opened if os.path.abspath(p).startswith(gold_dirs)
                   or "/ShieldAgent/aspm" in p or "/ShieldAgent/policies" in p
                   or "/ShieldAgent/agent/predicates" in p or "gold" in os.path.basename(p).lower()})
t = sys.modules.get("tracker")
print(json.dumps({"modules": mods, "errors": errors, "bad_modules": bad_mods, "bad_open": bad_open,
                  "tracker_file": getattr(t, "__file__", None)}))
"""


def run_runtime(root: str, dirs, allow: bool, skip=()):
    """Runs _RUNTIME with cwd = root and root FIRST on PYTHONPATH. sys.path's PathFinder sits before the installed
    editable `tracker` finder (appended to sys.meta_path), so a planted tree's own `tracker` package wins."""
    pp = os.pathsep.join(x for x in (root, os.environ.get("PYTHONPATH", "")) if x)
    return subprocess.run([sys.executable, "-B", "-c", _RUNTIME, root, ",".join(dirs), "1" if allow else "0",
                           ",".join(skip)],
                          capture_output=True, text=True, cwd=root, timeout=900,
                          env=dict(os.environ, PYTHONPATH=pp, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0"))


def _plant(root: str, files):
    """Writes files ({rel: text} or [rel]) below root."""
    for rel in files:
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(files[rel] if isinstance(files, dict) else "")


# ------------------------------------------------------------------------------------------------ tests
class TestDetectors(unittest.TestCase):
    """Each check must catch a planted violation, so a pass below means something."""

    def test_text_hits(self):
        self.assertTrue(text_hits("p = os.path.join(PC, 'from_shieldagent/gold/retail.py')"))
        self.assertTrue(text_hits("x = '~/ShieldAgent/policies/gold_v2/x.json'"))
        self.assertTrue(text_hits("see scoring/gold_loader.py"))
        self.assertTrue(text_hits("see scoring/p7_results.py"))
        self.assertTrue(text_hits("see v4/scoring/gold_loader.py"))
        self.assertTrue(text_hits("see tracker/scoring/gold_loader.py"))
        self.assertTrue(text_hits("see tracker/scoring/online/p7_results.py"))
        self.assertTrue(text_hits("x = 'vendor/tgr/gold/retail.py' and data/gold/x.json"))
        self.assertTrue(text_hits("see scoring/v4_freeze.py"))               # the old root is not the allowed text
        self.assertEqual(text_hits("see tracker/scoring/online/v4_report.py, v4/scoring/v4_freeze.py and "
                                   "v3/scoring/v3_online_metrics.py"), [])
        self.assertFalse(text_hits("membership == 'gold'  # gold member"))

    def test_import_hits(self):
        self.assertEqual(import_hits("from agent.predicates import retail"),
                         ["agent.predicates", "agent.predicates.retail"])
        self.assertTrue(import_hits("import scoring.gold_loader"))
        self.assertTrue(import_hits("from scoring import v4_freeze"))          # strict: no scoring at all
        self.assertTrue(import_hits("from tracker.scoring.online import v4_report"))
        self.assertTrue(import_hits("import tracker.scoring.offline.v3_audit"))
        self.assertTrue(import_hits("from tracker import scoring"))
        self.assertTrue(import_hits("from ..scoring.online import v4_report", package="tracker.guard"))
        self.assertTrue(import_hits("import gold_tools"))
        self.assertFalse(import_hits("from tracker.questions import questions as Q\nimport json"))
        allow = dict(allow_scoring=True)
        self.assertEqual(import_hits("from tracker.scoring.online import v4_online_metrics\n"
                                     "import tracker.scoring.offline.v3_audit", **allow), [])
        self.assertTrue(import_hits("from scoring import p7_results", **allow))
        self.assertTrue(import_hits("from tracker.scoring.online import p7_results", **allow))
        self.assertTrue(import_hits("from scoring import v4_freeze", **allow))   # the old root is not allowed
        self.assertTrue(import_hits("import scoring.gold_loader", **allow))
        self.assertTrue(import_hits("import tracker.scoring.offline.gold_loader", **allow))
        self.assertTrue(import_hits("from tracker.scoring.online.v4_x import gold_values", **allow))
        self.assertTrue(import_hits("from agent.predicates import retail", **allow))
        self.assertTrue(import_hits("from . import p7_results", package="tracker.scoring.online", **allow))
        self.assertEqual(import_hits("from . import v4_online_metrics", package="tracker.scoring.online", **allow), [])
        self.assertEqual(import_hits("from ..offline import v4_cases", package="tracker.scoring.online", **allow), [])
        self.assertTrue(import_hits("from .gold_loader import x", package="tracker.scoring.online", **allow))

    def test_gold_constants(self):
        self.assertEqual(gold_constants("p = os.path.join(FROM_SA, 'gold')"), ["gold"])
        self.assertEqual(gold_constants("p = FROM_SA + '/' + 'gold/'"), ["gold/"])
        self.assertEqual(gold_constants("t = 'gold member'"), [])
        # membership levels are not a gold path
        self.assertEqual(gold_constants("ok = user['membership'] == 'gold'"), [])
        self.assertEqual(gold_constants("ok = m in ('silver', 'gold')"), [])
        self.assertEqual(gold_constants("u = {'membership': 'gold', 'name': 'x'}"), [])
        self.assertEqual(gold_constants("u = make_user(membership='gold')"), [])
        self.assertEqual(gold_constants("x = {'dir': 'gold'}"), ["gold"])
        self.assertEqual(gold_constants("c = airline_compensation('gold')"), [])
        self.assertEqual(gold_constants("x = [i for i, v in vs.items() if v['options']['color'] == 'gold']"), [])
        self.assertEqual(gold_constants("self.miss('retail', s, 'x', a, [('new item for Smartphone', 'gold')])"), [])
        self.assertEqual(gold_constants("GOLD_DIR = 'gold'"), ["gold"])
        self.assertEqual(gold_constants("p = BASE / 'gold'"), ["gold"])
        self.assertEqual(gold_constants("p = os.path.join(*(SA, 'gold'))"), ["gold"])
        self.assertEqual(gold_constants("p = f'{SA}/gold'"), ["/gold"])
        self.assertEqual(gold_constants("p = pathlib.Path(BASE, 'gold')"), ["gold"])
        self.assertEqual(gold_constants("f = open(os.path.join(SA, 'gold', 'retail.py'))"), ["gold"])

    def test_module_string_hits(self):
        self.assertEqual(module_string_hits("REPORT_MODULE = 'tracker.scoring.online.v4_report'"), [])
        self.assertEqual(module_string_hits("M = 'scoring.v4_freeze'"), ["scoring.v4_freeze"])     # the old root
        self.assertEqual(module_string_hits("M = 'scoring.gold_loader'"), ["scoring.gold_loader"])
        self.assertEqual(module_string_hits("M = 'scoring.p7_results'"), ["scoring.p7_results"])
        self.assertEqual(module_string_hits("M = 'tracker.scoring.offline.gold_loader'"),
                         ["tracker.scoring.offline.gold_loader"])
        self.assertEqual(module_string_hits("M = 'tracker.scoring.online.p7_results'"),
                         ["tracker.scoring.online.p7_results"])
        self.assertEqual(module_string_hits("M = 'agent.predicates.retail'"), ["agent.predicates.retail"])
        self.assertEqual(module_string_hits("M = 'gold_tools'"), ["gold_tools"])
        self.assertEqual(module_string_hits("t = 'a gold member'"), [])
        self.assertEqual(module_string_hits("m = ['silver', 'gold']"), [])

    def test_planted_tree_scan_sets(self):
        strict = ["tracker/__init__.py", "tracker/env.py", "tracker/guard/tgr_tracker_v4.py",
                  "tracker/guard/sub/deep.py", "tracker/view/listing_v4.py", "tracker/runner/run_online_v4.py",
                  "tracker/newpkg/x.py", "data/facts/facts_v4_retail.json", "data/questions/questions_v4.json"]
        extra = ["tracker/scoring/__init__.py", "tracker/scoring/online/v4_report.py",
                 "tracker/scoring/offline/p7_results.py", "tests/test_v4_x.py", "tests/fixtures/f.json",
                 "scripts/v4_dry_all.sh"]
        other = list(SKIP_FILES) + ["tracker/__pycache__/env.cpython-312.pyc", "vendor/tgr/repro_core.py",
                                    "data/output.json", "data/other/x.json", "docs/x.md", "scoring/gold_loader.py",
                                    "output/eval_v4/x.json"]
        with tempfile.TemporaryDirectory(prefix="v4_no_gold_") as root:
            _plant(root, strict + extra + other)
            got_strict = {_rel(p, root) for p in strict_files(root)}
            got_extra = {_rel(p, root) for p in extra_files(root)}
            flagged_extra = {_rel(p, root) for p in files_to_scan(root) if is_extra(p, root)}
        self.assertEqual(got_strict, set(strict))
        self.assertEqual(got_extra, set(extra))
        self.assertEqual(flagged_extra, set(extra))

    def test_runtime_catches_planted_imports(self):
        """A planted tree mirrors the layout. Its own `tracker` package must be the one imported (not the installed
        one), and the planted bad imports must be caught."""
        files = {"tracker/__init__.py": "", "tracker/scoring/__init__.py": "",
                 "tracker/scoring/online/__init__.py": "",
                 "tracker/scoring/online/p7_results.py": "X = 1\n",
                 "tracker/scoring/online/ok.py": "import json\n",
                 "tracker/scoring/online/bad.py": "from tracker.scoring.online import p7_results\n",
                 "tracker/guard/__init__.py": "", "tracker/guard/g.py": "from tracker.scoring.online import ok\n",
                 "tests/__init__.py": "", "tests/test_ok.py": "from tracker.scoring.online import ok\n"}
        p7 = "tracker/scoring/online/p7_results.py"           # not imported directly: only bad.py pulls it in
        with tempfile.TemporaryDirectory(prefix="v4_no_gold_rt_") as root:
            _plant(root, files)
            r = run_runtime(root, STRICT_DIRS, allow=False, skip=STRICT_EXCLUDE)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            strict = json.loads(r.stdout.strip().splitlines()[-1])
            r = run_runtime(root, EXTRA_DIRS, allow=True, skip=(p7,))
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            extra = json.loads(r.stdout.strip().splitlines()[-1])
            real = os.path.realpath(root)
        for rep in (strict, extra):
            self.assertEqual(os.path.realpath(rep["tracker_file"]),
                             os.path.join(real, "tracker", "__init__.py"))        # the planted package, not env.ROOT's
            self.assertEqual(rep["errors"], {})
        self.assertEqual(sorted(strict["modules"]), ["tracker", "tracker.guard", "tracker.guard.g"])
        self.assertEqual(strict["bad_modules"], ["tracker.scoring", "tracker.scoring.online",
                                                 "tracker.scoring.online.ok"])     # strict: no scoring module
        self.assertEqual(sorted(extra["modules"]), ["tests", "tests.test_ok", "tracker.scoring",
                                                    "tracker.scoring.online", "tracker.scoring.online.bad",
                                                    "tracker.scoring.online.ok"])
        self.assertEqual(extra["bad_modules"], ["tracker.scoring.online.p7_results"])


class TestNoGoldInV4(unittest.TestCase):

    def test_scan_sets_are_not_empty(self):
        strict = {_rel(p) for p in strict_files()}
        extra = {_rel(p) for p in extra_files()}
        self.assertGreater(len(strict), MIN_STRICT_FILES, "the strict scan is (almost) empty")
        self.assertGreater(len(extra), MIN_EXTRA_FILES, "the extra scan is (almost) empty")
        for rel in ("tracker/guard/tracker.py", "tracker/guard/tgr_tracker_v3.py", "tracker/guard/tgr_tracker.py",
                    "tracker/guard/session.py", "tracker/guard/arms.py",
                    "tracker/runner/run_online_v4.py", "tracker/env.py", "data/facts/facts_v4_retail.json",
                    "data/questions/questions_v4.json"):
            self.assertIn(rel, strict)
        for rel in ("tracker/scoring/online/v4_online_metrics.py", "tests/test_v4_guard.py",
                    "tests/fixtures/guard/facts_v4_retail.json", "scripts/v4_dry_all.sh"):
            self.assertIn(rel, extra)
        self.assertEqual(strict & extra, set())
        self.assertFalse(any(r.startswith("tracker/scoring/") for r in strict))
        for rel in SKIP_FILES:
            self.assertNotIn(rel, strict | extra)

    def test_gold_is_not_in_the_repo(self):
        """The gold copy was deleted (P2): it must not come back, and an external gold repo (TRACKER_GOLD_DIR) must
        not sit inside this folder either."""
        for parts in (("from_shieldagent", "gold"), ("vendor", "gold"), ("vendor", "tgr", "gold"), ("data", "gold")):
            self.assertFalse(os.path.exists(os.path.join(env.ROOT, *parts)), parts)
        ext = os.environ.get("TRACKER_GOLD_DIR")
        if ext:
            self.assertFalse(os.path.abspath(ext).startswith(env.ROOT + os.sep), ext)

    def test_no_gold_imports(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(".py"):
                src = _read(path)
                hits = (import_hits(src, allow_scoring=True, package=package_of(path)) if is_extra(path)
                        else import_hits(src))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_no_gold_paths_in_text(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(TEXT_EXT):
                hits = text_hits(_read(path))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_no_gold_path_parts(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(".py"):
                hits = gold_constants(_read(path))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_no_gold_module_strings(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(".py"):
                hits = module_string_hits(_read(path))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_runtime_strict(self):
        """Importing every Python module of the STRICT folders loads no gold or scoring module, opens no gold file."""
        r = run_runtime(env.ROOT, STRICT_DIRS, allow=False, skip=STRICT_EXCLUDE + SKIP_FILES)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        rep = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(sorted(rep["modules"]), module_names(strict_files()))
        self.assertIn("tracker.runner.run_online_v4", rep["modules"])
        self.assertIn("tracker.guard.tracker", rep["modules"])
        self.assertEqual(rep["errors"], {})
        self.assertEqual(rep["bad_modules"], [])
        self.assertEqual(rep["bad_open"], [])

    def test_runtime_v4_extra(self):
        """Importing every Python module of the EXTRA folders loads no gold module and no scoring module other than
        the allowed tracker.scoring ones, and opens no gold file."""
        r = run_runtime(env.ROOT, EXTRA_DIRS, allow=True, skip=SKIP_FILES)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        rep = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(sorted(rep["modules"]), module_names(extra_files()))
        self.assertIn("tests.test_v4_guard", rep["modules"])
        self.assertIn("tracker.scoring.online.v4_online_metrics", rep["modules"])
        self.assertEqual(rep["errors"], {})
        self.assertEqual(rep["bad_modules"], [])
        self.assertEqual(rep["bad_open"], [])


if __name__ == "__main__":
    unittest.main()

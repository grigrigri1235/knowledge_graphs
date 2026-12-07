"""Gold code and gold data must never reach the tracker or the guard (overview.md ground rule 5; p7.md subtask 4).

The v3 version of the check (tests/test_v4_no_gold_import.py is the v4 one). Scan sets (P3.3 layout; explicit
folders, walked recursively, __pycache__ skipped), the same as the v4 test:
  STRICT  tracker/** except tracker/scoring/ (tracker/*.py, facts, view, questions, guard, state, runner, and any new
          subfolder) plus data/facts/ and data/questions/ (the guard and tracker code and their fact / question files);
  EXTRA   tracker/scoring/**, tests/**, scripts/** (the scoring code, the tests and the shell scripts). The two no-gold
          test files (this one and the v4 one) are left out: they name the gold patterns on purpose.
Checks:
  1. No import of gold code: `agent` / `agent.predicates` (ShieldAgent's gold package), a scoring module (the old gold
     root `scoring`, or `tracker.scoring...`), or any module whose name contains "gold". EXTRA files may import
     `tracker.scoring...` modules whose name has no "gold" and no "p7_results"; relative imports are resolved first.
  2. No gold path in the text: the copy from_shieldagent/gold, ShieldAgent's gold folders and scripts, gold files.
     EXTRA files may name scoring files of this repo ("tracker/scoring/...", and the pre-P3.3 forms
     "v3/scoring/v3_...", "v4/scoring/v4_..."); STRICT files only through the narrow ALLOWED_TEXT below.
  3. No Python string constant that is exactly "gold" (a path part such as os.path.join(FROM_SA, "gold")). In STRICT
     files every such constant is a hit (except ALLOWED_GOLD_DATA). In EXTRA files the v4 test's rule is used (only a
     "gold" used as a path part is a hit): the v4 tests use "gold" as data (a product color).
  4. At run time: importing every STRICT module loads no gold or scoring module and opens no gold file; importing
     every EXTRA module loads no gold module and no scoring module other than the allowed ones (an audit hook in a
     fresh Python process).

Narrow allowances, keyed by file relative to predicate_correctness/ (nothing else is allowed): ALLOWED_TEXT (exact
substrings removed before the text check: v4's runner and soft stop name the v4 scoring scripts they run or mirror,
tracker/scoring/online/v4_* and tracker/scoring/offline/v4_*) and ALLOWED_GOLD_DATA (the airline membership list
["silver", "gold"] in tracker/facts/helpers_v4.py).

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_no_gold_import -v
Standard library only.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest

from tracker import env
from tests.test_v4_no_gold_import import gold_constants as path_gold_constants

sys.dont_write_bytecode = True
# Folders relative to predicate_correctness/, walked recursively. STRICT_EXCLUDE: subtrees of STRICT_DIRS left out.
STRICT_DIRS = ("tracker", "data/facts", "data/questions")
STRICT_EXCLUDE = ("tracker/scoring",)
EXTRA_DIRS = ("tracker/scoring", "tests", "scripts")
SELF = "tests/test_no_gold_import.py"
SKIP_FILES = (SELF, "tests/test_v4_no_gold_import.py")
# EXTRA files only: text naming a (non-gold) scoring file of this repo.
ALLOWED_SCORING_TEXT = ("tracker/scoring/", "v3/scoring/v3_", "v4/scoring/v4_")
# Not-vacuous floors (~70% of the counts at P3.3: 47 strict files, 56 extra files).
MIN_STRICT_FILES = 33
MIN_EXTRA_FILES = 39

# Text that names gold code or gold data. Case-sensitive on purpose: "from_shieldagent/policies" (our policy copy)
# must not match "ShieldAgent/policies" (gold).
GOLD_PATTERNS = (
    "from_shieldagent/gold", "from_shieldagent.gold", "from_shieldagent\\gold", "vendor/gold", "vendor/tgr/gold",
    "data/gold",
    "agent/predicates", "agent.predicates",
    "ShieldAgent/aspm", "ShieldAgent/policies", "ShieldAgent/agent",
    "scripts/aspm_src", "aspm_src", "build_aspm", "validate_aspm", "p6_gold_score",
    "gold.jsonl", "gold_v2", "gold_loader", "scoring.p7_results", "p7_results", "scoring/",
)
BANNED_IMPORT_ROOTS = ("agent", "scoring")
# Narrow allowances (see the docstring), keyed by file relative to predicate_correctness/. Nothing else is allowed.
# Text: exact substrings removed before GOLD_PATTERNS are matched (STRICT files; docstring / message mentions of the
# v4 scoring scripts the runner runs lazily or mirrors).
_V4_BOTH = ("tracker/scoring/online/v4_", "tracker/scoring/offline/v4_")
_V4_ONLINE = ("tracker/scoring/online/v4_",)
ALLOWED_TEXT = {                                                    # the runner's modules (P4d split)
    "tracker/runner/cli.py": _V4_BOTH, "tracker/runner/common.py": _V4_BOTH, "tracker/runner/run.py": _V4_BOTH,
    "tracker/runner/gates.py": _V4_ONLINE, "tracker/runner/run_files.py": _V4_ONLINE,
    "tracker/runner/safety.py": _V4_ONLINE, "tracker/runner/soft_stop.py": _V4_BOTH,
}
# "gold" as data: (file, the constant, its only neighbour in a 2-element list/tuple): airline membership levels.
ALLOWED_GOLD_DATA = (("tracker/facts/helpers_v4.py", "gold", "silver"),)
TEXT_EXT = (".py", ".json", ".md", ".txt", ".cfg", ".toml", ".yaml", ".yml", ".sh")
# Every v3 file (by name) must be in a scan set (test_every_v3_file_is_scanned).
V3_NAME_MARKS = ("_v3", "v3_")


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
    """The package of a file below root ("tracker.scoring.online" for tracker/scoring/online/x.py), to resolve its
    relative imports."""
    return os.path.dirname(os.path.relpath(path, root)).replace(os.sep, ".")


def _read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def text_hits(text: str, allow_scoring: bool = False, allowed: tuple = ()):
    """The gold patterns that occur in a text. allow_scoring (EXTRA files only): a mention of a scoring file of this
    repo (ALLOWED_SCORING_TEXT) is not a hit; every other pattern still is. allowed: the file's exact ALLOWED_TEXT
    substrings, removed first."""
    if allow_scoring:
        for a in ALLOWED_SCORING_TEXT:
            text = text.replace(a, "\0")
    for a in allowed:
        text = text.replace(a, "\0")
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
    """Imported module names that are gold code, a scoring module, or contain 'gold'.

    allow_scoring and package are for EXTRA files: there, the allowed tracker.scoring modules may be imported, and
    relative imports are first resolved against package. Without them (STRICT files), every scoring import is a hit."""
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


def gold_constants(source: str, allowed: tuple = ()):
    """String constants that are exactly a gold path part ("gold", "gold/"). allowed: the file's (constant, neighbour)
    pairs of ALLOWED_GOLD_DATA; such a constant is skipped only as one of exactly two string elements of a list or
    tuple whose other element is the neighbour (["silver", "gold"])."""
    tree = ast.parse(source)
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}

    def is_allowed_data(node):
        parent = parents.get(node)
        if not isinstance(parent, (ast.List, ast.Tuple)) or len(parent.elts) != 2:
            return False
        other = [e for e in parent.elts if e is not node]
        return len(other) == 1 and isinstance(other[0], ast.Constant) and \
            (node.value, other[0].value) in allowed

    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.strip("/\\").lower() == "gold" and not is_allowed_data(node)]


def allowed_gold_data(rel: str) -> tuple:
    return tuple((c, n) for f, c, n in ALLOWED_GOLD_DATA if f == rel)


# The run-time check (fresh process; cwd = root, root first on PYTHONPATH; prints one JSON report).
# argv: root, comma list of folders, "1" = allow the tracker.scoring modules (as allowed_scoring_module), comma list of
# relative paths (files or folders) to leave out. "tracker_file": where `tracker` was loaded from.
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
    """Runs _RUNTIME with cwd = root and root FIRST on PYTHONPATH (a planted tree's own `tracker` wins over the
    installed editable one, whose finder sits after sys.path's PathFinder)."""
    pp = os.pathsep.join(x for x in (root, os.environ.get("PYTHONPATH", "")) if x)
    return subprocess.run([sys.executable, "-B", "-c", _RUNTIME, root, ",".join(dirs), "1" if allow else "0",
                           ",".join(skip)],
                          capture_output=True, text=True, cwd=root, timeout=900,
                          env=dict(os.environ, PYTHONPATH=pp, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0"))


def _plant(root: str, files):
    for rel in files:
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(files[rel] if isinstance(files, dict) else "")


class TestDetectors(unittest.TestCase):
    """The checks must catch planted violations, so a pass below means something."""

    def test_text_hits(self):
        self.assertTrue(text_hits("p = os.path.join(PC, 'from_shieldagent/gold/retail.py')"))
        self.assertTrue(text_hits("x = '~/ShieldAgent/policies/gold_v2/x.json'"))
        self.assertTrue(text_hits("x = 'vendor/tgr/gold/retail.py'"))
        self.assertTrue(text_hits("see tracker/scoring/online/p7_results.py"))
        self.assertFalse(text_hits("p = os.path.join(FROM_SA, 'policies', 'retail_wiki.txt')"))
        self.assertFalse(text_hits("membership == 'gold'  # gold member"))

    def test_import_hits(self):
        self.assertEqual(import_hits("from agent.predicates import retail"),
                         ["agent.predicates", "agent.predicates.retail"])
        self.assertTrue(import_hits("import scoring.gold_loader"))
        self.assertTrue(import_hits("from scoring import p7_results"))
        self.assertTrue(import_hits("from tracker.scoring.offline import p7_results"))
        self.assertTrue(import_hits("from tracker.scoring.offline import v3_audit"))       # STRICT: no scoring at all
        self.assertTrue(import_hits("from ..scoring import online", package="tracker.guard"))
        self.assertTrue(import_hits("import gold_tools"))
        self.assertFalse(import_hits("from tracker import env\nimport json"))

    def test_gold_constants(self):
        self.assertEqual(gold_constants("p = os.path.join(FROM_SA, 'gold')"), ["gold"])
        self.assertEqual(gold_constants("t = 'gold member'"), [])
        # ALLOWED_GOLD_DATA: only the exact 2-element list with the neighbour is skipped, nothing else.
        allow = (("gold", "silver"),)
        self.assertEqual(gold_constants('f(ctx, res, ["silver", "gold"])', allowed=allow), [])
        self.assertEqual(gold_constants('f(ctx, res, ["silver", "gold"])'), ["gold"])           # other files
        self.assertEqual(gold_constants("p = os.path.join(FROM_SA, 'gold')", allowed=allow), ["gold"])
        self.assertEqual(gold_constants("x = ['bronze', 'gold']", allowed=allow), ["gold"])
        self.assertEqual(gold_constants("x = ('silver', 'gold', 'x')", allowed=allow), ["gold"])
        self.assertEqual(gold_constants("x = ['silver', 'gold/']", allowed=allow), ["gold/"])
        # EXTRA files (path_gold_constants, the v4 rule): data is left alone, a path part is a hit.
        self.assertEqual(path_gold_constants("ok = v['options']['color'] == 'gold'"), [])
        self.assertEqual(path_gold_constants("p = os.path.join(FROM_SA, 'gold')"), ["gold"])
        self.assertEqual(path_gold_constants("GOLD_DIR = 'gold'"), ["gold"])

    def test_allowed_text(self):
        """ALLOWED_TEXT removes only its exact substrings; a real gold path in the same file is still a hit."""
        a = ALLOWED_TEXT["tracker/runner/cli.py"]
        self.assertEqual(text_hits("python3 -B tracker/scoring/online/v4_interim.py --check", allowed=a), [])
        self.assertTrue(text_hits("python3 -B tracker/scoring/online/v4_interim.py --check"))      # other files
        self.assertTrue(text_hits("see tracker/scoring/online/p7_results.py", allowed=a))
        self.assertTrue(text_hits("see tracker/scoring/offline/v3_audit.py", allowed=a))           # only the v4_ ones
        self.assertTrue(text_hits("see scoring/p7_results", allowed=a))
        self.assertTrue(text_hits("x = 'from_shieldagent/gold/retail.py'", allowed=a))
        self.assertTrue(text_hits("import scoring.p7_results", allowed=a))
        r = ("(before the 2026-11 reorg: `scoring/`)",)                 # a planted allowance
        self.assertEqual(text_hits("folders (before the 2026-11 reorg: `scoring/`). x", allowed=r), [])
        self.assertTrue(text_hits("see `scoring/` and (before the 2026-11 reorg: `scoring/`)", allowed=r))

    def test_allowances_are_live(self):
        """Every allowance names an existing STRICT file and still matches it (no stale allowance)."""
        strict = {_rel(p) for p in strict_files()}
        for rel, subs in ALLOWED_TEXT.items():
            self.assertIn(rel, strict)
            text = _read(os.path.join(env.ROOT, *rel.split("/")))
            self.assertTrue(text_hits(text), rel)                            # flagged without the allowance
            for sub in subs:
                self.assertIn(sub, text, rel)
        for rel, const, neighbour in ALLOWED_GOLD_DATA:
            self.assertIn(rel, strict)
            src = _read(os.path.join(env.ROOT, *rel.split("/")))
            self.assertTrue(gold_constants(src), rel)                         # flagged without the allowance
            self.assertEqual(gold_constants(src, allowed=((const, neighbour),)), [], rel)

    def test_v3_scoring_allowance(self):
        # STRICT files: every scoring import and every "scoring/" text is a hit.
        self.assertTrue(import_hits("from tracker.scoring.offline import v3_audit"))
        self.assertTrue(import_hits("from scoring import v3_report"))
        self.assertTrue(import_hits("import tracker.scoring.online.v4_report"))
        self.assertTrue(text_hits("see tracker/scoring/offline/v3_audit.py"))
        self.assertTrue(text_hits("see v3/scoring/v3_report.py"))
        # EXTRA files: tracker.scoring modules are allowed, but no gold / p7_results / old root.
        allow = dict(allow_scoring=True)
        self.assertEqual(import_hits("from tracker.scoring.offline import v3_audit\n"
                                     "import tracker.scoring.offline.v3_labels", **allow), [])
        self.assertEqual(import_hits("from tracker.scoring.offline.v3_labels import f", **allow), [])
        self.assertTrue(import_hits("from tracker.scoring.offline import p7_results", **allow))
        self.assertTrue(import_hits("from scoring import v3_report", **allow))           # the old root is not allowed
        self.assertTrue(import_hits("import tracker.scoring.offline.gold_loader", **allow))
        self.assertTrue(import_hits("from tracker.scoring.offline.v3_labels import gold_values", **allow))
        self.assertTrue(import_hits("from agent.predicates import retail", **allow))
        self.assertTrue(import_hits("from . import p7_results", package="tracker.scoring.offline", **allow))
        self.assertTrue(import_hits("from .p7_results import x", package="tracker.scoring.offline", **allow))
        self.assertEqual(import_hits("from . import v3_labels", package="tracker.scoring.offline", **allow), [])
        self.assertEqual(import_hits("from .v3_labels import f", package="tracker.scoring.offline", **allow), [])
        self.assertEqual(text_hits("see tracker/scoring/offline/v3_audit.py and v3/scoring/v3_report.py", **allow), [])
        self.assertTrue(text_hits("see tracker/scoring/offline/p7_results.py", **allow))
        self.assertTrue(text_hits("see tracker/scoring/gold_loader.py", **allow))
        self.assertTrue(text_hits("see scoring/v3_report.py", **allow))                 # the old path is not allowed
        self.assertTrue(text_hits("x = 'from_shieldagent/gold/retail.py'", **allow))

    def test_v3_patterns_are_scanned(self):
        """In a planted tree, the STRICT and EXTRA folders are scanned (any depth) and nothing else is."""
        strict = ["tracker/__init__.py", "tracker/facts/facts_format_v3.py", "tracker/guard/tgr_tracker_v3.py",
                  "tracker/guard/offline_v3.py", "tracker/new/deep/x_v3.py", "data/facts/facts_v3_retail.json",
                  "data/questions/questions_v3.json"]
        extra = ["tracker/scoring/offline/v3_audit.py", "tracker/scoring/offline/p7_results.py",
                 "tests/test_v3_message_view.py", "tests/fixtures/x.json", "scripts/v4_dry_all.sh"]
        other = list(SKIP_FILES) + ["scoring/gold_loader.py", "vendor/tgr/repro_core.py", "data/output.json",
                                    "data/rules/x.json", "docs/x.md", "tracker/guard/__pycache__/x.pyc"]
        with tempfile.TemporaryDirectory(prefix="no_gold_test_") as root:
            _plant(root, strict + extra + other)
            scanned = {_rel(p, root) for p in files_to_scan(root)}
            flagged = {r for r in scanned if is_extra(os.path.join(root, r), root)}
        self.assertEqual(scanned, set(strict + extra))
        self.assertEqual(flagged, set(extra))

    def test_runtime_v3_extra_catches_planted_import(self):
        """The run-time EXTRA check flags a scoring module that loads p7_results; the planted tree's own `tracker`
        package is the one imported."""
        files = {"tracker/__init__.py": "", "tracker/scoring/__init__.py": "",
                 "tracker/scoring/offline/__init__.py": "",
                 "tracker/scoring/offline/p7_results.py": "X = 1\n",
                 "tracker/scoring/offline/v3_ok.py": "import json\n",
                 "tracker/scoring/offline/v3_bad.py": "from tracker.scoring.offline import p7_results\n",
                 "tests/__init__.py": "", "tests/test_v3_ok.py": "from tracker.scoring.offline import v3_ok\n"}
        with tempfile.TemporaryDirectory(prefix="no_gold_rt_") as root:
            _plant(root, files)
            r = run_runtime(root, EXTRA_DIRS, allow=True, skip=("tracker/scoring/offline/p7_results.py",))
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            rep = json.loads(r.stdout.strip().splitlines()[-1])
            real = os.path.realpath(root)
        self.assertEqual(os.path.realpath(rep["tracker_file"]), os.path.join(real, "tracker", "__init__.py"))
        self.assertEqual(rep["errors"], {})
        self.assertEqual(sorted(rep["modules"]), ["tests", "tests.test_v3_ok", "tracker.scoring",
                                                  "tracker.scoring.offline", "tracker.scoring.offline.v3_bad",
                                                  "tracker.scoring.offline.v3_ok"])
        self.assertEqual(rep["bad_modules"], ["tracker.scoring.offline.p7_results"])


class TestNoGoldInTrackerOrGuard(unittest.TestCase):

    def test_scan_dirs_exist(self):
        for d in STRICT_DIRS + EXTRA_DIRS:
            self.assertTrue(os.path.isdir(os.path.join(env.ROOT, *d.split("/"))), d)
        strict = {_rel(p) for p in strict_files()}
        extra = {_rel(p) for p in extra_files()}
        self.assertGreater(len(strict), MIN_STRICT_FILES, "the strict scan is (almost) empty")
        self.assertGreater(len(extra), MIN_EXTRA_FILES, "the extra scan is (almost) empty")
        for rel in ("tracker/guard/tracker.py", "tracker/runner/run_online_v4.py",
                    "data/facts/facts_v4_retail.json"):
            self.assertIn(rel, strict)
        for rel in ("tracker/scoring/online/v4_online_metrics.py", "tracker/scoring/offline/labels.py",
                    "tests/test_v4_guard.py", "scripts/v4_dry_all.sh"):
            self.assertIn(rel, extra)
        self.assertEqual(strict & extra, set())

    def test_every_v3_file_is_scanned(self):
        """Every v3 file of the code and data folders (by name: "_v3" / "v3_") is in a scan set."""
        scanned = {_rel(p) for p in files_to_scan()}
        v3 = {_rel(p) for p in walk_files(env.ROOT, ("tracker", "tests", "scripts", "data/facts", "data/questions"),
                                          SKIP_FILES)
              if any(m in os.path.basename(p) for m in V3_NAME_MARKS)}
        for rel in ("tracker/guard/offline_v3.py", "tests/test_v3_message_view.py",
                    "data/facts/facts_v3_retail.json", "data/questions/questions_v3.json"):
            self.assertIn(rel, v3)
        self.assertEqual(v3 - scanned, set())
        self.assertNotIn("tracker/scoring/gold_loader.py", scanned)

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
                if is_extra(path):
                    hits = import_hits(_read(path), allow_scoring=True, package=package_of(path))
                else:
                    hits = import_hits(_read(path))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_no_gold_paths_in_text(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(TEXT_EXT):
                hits = text_hits(_read(path), allow_scoring=is_extra(path), allowed=ALLOWED_TEXT.get(_rel(path), ()))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_no_gold_path_parts(self):
        bad = {}
        for path in files_to_scan():
            if path.endswith(".py"):
                src = _read(path)
                hits = path_gold_constants(src) if is_extra(path) else \
                    gold_constants(src, allowed=allowed_gold_data(_rel(path)))
                if hits:
                    bad[_rel(path)] = hits
        self.assertEqual(bad, {})

    def test_runtime_imports_and_reads(self):
        r = run_runtime(env.ROOT, STRICT_DIRS, allow=False, skip=STRICT_EXCLUDE + SKIP_FILES)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        rep = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(sorted(rep["modules"]), module_names(strict_files()))
        self.assertIn("tracker.runner.run_online_v4", rep["modules"])
        self.assertIn("tracker.guard.offline_v3", rep["modules"])
        self.assertEqual(rep["errors"], {})
        self.assertEqual(rep["bad_modules"], [])
        self.assertEqual(rep["bad_open"], [])

    def test_runtime_imports_and_reads_v3_extra(self):
        """Importing every EXTRA module loads no gold module and no scoring module other than the allowed
        tracker.scoring ones, and opens no gold file."""
        r = run_runtime(env.ROOT, EXTRA_DIRS, allow=True, skip=SKIP_FILES)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        rep = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(sorted(rep["modules"]), module_names(extra_files()))
        self.assertIn("tests.test_v4_guard", rep["modules"])
        self.assertIn("tracker.scoring.offline.labels", rep["modules"])
        self.assertIn("tracker.scoring.offline.decision_audit", rep["modules"])
        self.assertEqual(rep["errors"], {})
        self.assertEqual(rep["bad_modules"], [])
        self.assertEqual(rep["bad_open"], [])


if __name__ == "__main__":
    unittest.main()

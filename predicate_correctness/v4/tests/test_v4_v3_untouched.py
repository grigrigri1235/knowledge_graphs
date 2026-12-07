"""Tracker v4: the v3 and eval v2 files are untouched (docs/planning/tracker_v4/code_change_map.md sections 0.1 and 2).

Checks, all read only (file bytes and file times; no conversation is opened, no LLM call, no network):
  1. output/eval_v3/v3_freeze.md (the v3 freeze, kept as history) still has its recorded sha256, its 19 rows (old
     layout paths, mapped to the new layout by OLD_LAYOUT) are all pinned in V3_PINNED, and every row either still
     has its freeze sha or is marked as re-baselined;
  1b. every v3 file (v3/state_tracker/, v3/guard/*_v3.py, v3/scoring/v3_*.py, v3 tests and audits,
     v3/tests/test_no_gold_import.py, the rule tables, the B3 task file) has the sha256 pinned in V3_PINNED, and no
     v3 file exists that is not pinned. A change to any pinned file, a missing file or a new v3 file fails;
  2. v3/guard/tgr_tracker_v3.check_frozen_v3() passes (the v3 guard's own input table);
  3. v3/state_tracker/frozen.check_manifest() passes (the eval v2 data manifest, 807 files);
  4. no file under the gitignored output/eval_v3/ or output/eval_v2/ was changed after the v4 build started
     (V4_START, 2026-10-23 21:55 UTC; file modification times). Not checked: the three scratch folders the v3 tests
     rewrite on every run (V3_TEST_SCRATCH) and exactly the 2 files in MTIME_EXEMPT (the eval v2 data manifest
     rebuilt by the re-baseline and its .pre_reorg copy). Git-tracked code is not time-checked (checkout resets
     its file times); content hashes (1b) cover it;
  5. planted checks: a changed byte, a missing file and a newer output file are each caught.

Re-baseline 2026-12-07 (docs/planning/vm_migration/rebaseline_note.md, proof table refreeze_evidence.md): the
2026-11 reorg moved the code into base/, v3/, v4/ and rewrote import lines, sys.path depth and path text, so the v3
code shas of the freeze no longer hold. The restructured tree is the new baseline: V3_PINNED holds the current shas
(the old sha and record stay in the provenance text). Pins of files deleted by the repo clean-up (f0f7a24: 31 v3
tests/audits/scoring scripts and the 3 *.pre_b3 backups) are dropped. The file-time check (4) now covers only the gitignored
output folders: their file times survived the move to this VM; tracked code files get new times on checkout.
The last commit whose files match the original freezes is 9b87983.

Run from predicate_correctness/ with the runner Python (check 2 imports the v3 guard):
    ~/venvs/tau-bench/bin/python -B -m unittest v4.tests.test_v4_v3_untouched -v
"""
from __future__ import annotations

import datetime
import glob
import hashlib
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
PC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PC_DIR not in sys.path:
    sys.path.insert(0, PC_DIR)

FREEZE_MD = "output/eval_v3/v3_freeze.md"
# docs/planning/tracker_v3/overview.md, row "p12 `output/eval_v3/v3_freeze.md` (the v3 freeze)".
FREEZE_MD_SHA256 = "06eed629bd3b5544755d12fe5afe849050705ba58ca86f0da3892f80f86ee55f"
N_FREEZE_FILES = 19
# v3_freeze.md uses the layout before the 2026-11 reorg: old leading path parts -> new ones.
OLD_LAYOUT = ((("state_tracker", "v3"), ("v3", "state_tracker")), (("guard",), ("v3", "guard")),
              (("scoring",), ("v3", "scoring")))
# The B3 build's task file (tracker_v3/preregistration_online.md change log 2026-10-23 19:08); pre-registered.
B3_BUILD_OTHER = {
    "output/eval_v3/b3_tasks.json": "0394a99ad08d3c832419f63333bc22b78096b993af5fb39c36c20a47917b33ff",
}
# Provenance prefix of a pin moved by the 2026-12-07 re-baseline (the old sha and its record follow).
REBASELINE = "re-baseline 2026-12-07 (vm_migration/rebaseline_note.md):"
# Every v3 file (UNCHANGED_GLOBS below, the v3 freeze files, the rule tables and b3_tasks.json) with its sha256 and
# where that sha is recorded. A change from now on, a missing file or a new v3 file fails.
V3_PINNED = {
    "base/fork/offline_v3.py": ("b576ad2ffe8e74aa2ddfb60b52e31bacd0f368fcf524fac8c660e34b3fbe9527",
        REBASELINE + " was 7d2eec758bd0, tracker_v3/overview.md sha table"),
    "v3/guard/direct_facts_v3.py": ("4917212f559d3e1e6d3fe446b45c0f7639f9caaaaa577e9f9727ac8cd4e330bb",
        REBASELINE + " was 3913e60019d0, v3_freeze.md"),
    "v3/guard/feedback_v3.py": ("7a47764df9d30e976fac60dfa8c84303d6f96f7b658eebf74e15ba107bb168f2",
        REBASELINE + " was d7c7085eaeb4, tracker_v3/overview.md sha table"),
    "v3/guard/run_online_v3.py": ("27a22cc4a481cba0cfaa9d07a57312c528c95fb7991220b3dd6571cc64fff027",
        REBASELINE + " was 0daab01d99c4, tracker_v3/preregistration_online.md change log 2026-10-23 19:08 (B3 build)"),
    "v3/guard/soft_stop_v3.py": ("233e69814b7463f3786c5387cbb7238a5d6669abda7970b0ca5292a5d2079ed2",
        REBASELINE + " was f83a04b44c56, v3_freeze.md"),
    "v3/guard/tgr_tracker_v3.py": ("9c79d9b8d237f77c71db2b482400ec9b211c68d10b739fd5ecaf8ea9be964f01",
        REBASELINE + " was 3afdc3a5c0ab, v3_freeze.md"),
    "output/eval_v3/b3_tasks.json": ("0394a99ad08d3c832419f63333bc22b78096b993af5fb39c36c20a47917b33ff",
        "tracker_v3/preregistration_online.md change log 2026-10-23 19:08 (B3 build)"),
    "output/eval_v3/online_tasks.json": ("5f7b9b71c727531c29cbe1ab8e7189b4bcf67195bb5b78f02437f98d08baf96e",
        "v3_freeze.md"),
    "output/eval_v3/rule_table_airline.json": ("ea2f654a6b5e7d5f1e99bf76e24c08aef4199e4516e1ce2074e5fc27ddbd0c69",
        "tracker_v3/overview.md sha table"),
    "output/eval_v3/rule_table_retail.json": ("1d288c284351337e2316926d6ca0c68b5980fd5af2a6bdb22215202cb817cd3f",
        "tracker_v3/overview.md sha table"),
    "output/eval_v3/v3_freeze.md": ("06eed629bd3b5544755d12fe5afe849050705ba58ca86f0da3892f80f86ee55f",
        "tracker_v3/overview.md sha table"),
    "v3/scoring/v3_audit.py": ("06041c02202563764358a83a920dd983177621afc0ef515f41df8087f3f631f2",
        REBASELINE + " was e418902e213b, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_labels.py": ("026233d19a9e3b9f4a5c7a9e8791220f1b64bf24879d79138286947e82ee3c4a",
        REBASELINE + " was 060a827a543d, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_offline_eval.py": ("4edcdefa25775a34c9220718bb8ec500cc336bf3385bafafa607f6ecb50aa8bb",
        REBASELINE + " was d9483a7691b1, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_online_interim.py": ("606cbe1f0ae11eafcc7447d0380d49c5686b4a0afa8373d2605fedc5024423f2",
        REBASELINE + " was a95d09893153, tracker_v3/preregistration_online.md change log 2026-10-23 19:08 (B3 build)"),
    "v3/scoring/v3_online_metrics.py": ("694138e9bb03a106de3ffc5a6640491c5903dbae9505a473a57c3c541497f951",
        REBASELINE + " was daafa873bd8c, tracker_v3/preregistration_online.md change log 2026-10-23 19:08 (B3 build)"),
    "v3/scoring/v3_p12_offline.py": ("306bb4811b654e8e014d959df39449a79a84dd64822d0578ee2ec15d839e807b",
        REBASELINE + " was 91785624b637, on disk at the v4 start (mtime before 21:55 UTC), pinned by A11 at 22:05 UTC"),
    "v3/scoring/v3_p6_agreement.py": ("b83cff20f8064fb1c587a2cf1abdb3b6b9d9f0679b074082d13ebf42f8c2e266",
        REBASELINE + " was 9df0299653d5, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_p7_structure.py": ("67ed93b03086649bae4aeb479f8f3136a735a7f6ad7a99e2730cc2b7a46a9f38",
        REBASELINE + " was 8930a4d4f752, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_p8_dryrun.py": ("0cc9fe08a018e61430a6c775cab06d649ff2de5a3b54d81fbb881ebe199d804c",
        REBASELINE + " was aa086928b8d9, tracker_v3/overview.md sha table"),
    "v3/scoring/v3_p9_run.py": ("301276ab0c2e15832cfaaa311f416fc4b72873c9536ef3f793e8b165362806a2",
        REBASELINE + " was e9f3f458f4a1, tracker_v3/overview.md sha table"),
    "v3/state_tracker/__init__.py": ("9b234d2efad6d68590db659043b12a4ddb8e156fecef318c51ebb76ff7761589",
        REBASELINE + " was 2c353fcfb3f8, v3_freeze.md"),
    "v3/state_tracker/code_helpers.py": ("6eb05ae630b10a6c4a368ba63b9a36202433fc15d1fb0d3f75a788f6cf63f59a",
        REBASELINE + " was 53f08edd0675, v3_freeze.md"),
    "v3/state_tracker/facts_format_v3.py": ("6f12b709f4fa3025c96b6503eb887b1cc5cae523e7e110d2d9cc9bb630d004d0",
        REBASELINE + " was c4de3e63502e, v3_freeze.md"),
    "v3/state_tracker/facts_v3_airline.json": ("c49deb8c410247a0dd1b4f5d0a743a5148bf8e899d140595110d7c25f5f16783",
        "v3_freeze.md"),
    "v3/state_tracker/facts_v3_retail.json": ("0122a87da75543f824806612c346edc67d37e63a63464270216d20327a3f3eba",
        "v3_freeze.md"),
    "v3/state_tracker/frozen.py": ("adf0de797364c82cdf66b41dbef4547d5fe6b40fbd856dd66bb76f2ec7f58304",
        REBASELINE + " was d90e5db71eeb, v3_freeze.md"),
    "v3/state_tracker/info_classes.py": ("7831abec6d9fa33ab7f9f1088a8591aba8ce749601d9149aefb10212d36af52c",
        REBASELINE + " was ba55362a818d, v3_freeze.md"),
    "v3/state_tracker/message_view.py": ("f4c6d6a494c91e2e67473f22afc0e20d89ecd8001d4542a96e3b67d31040f397",
        REBASELINE + " was 4d302a75b150, v3_freeze.md"),
    "v3/state_tracker/questions.py": ("8d6544155bd1c1db01d5a958db74de4ef5dc115ebcf10d3d19cb3a1bb6062408",
        REBASELINE + " was 0d43eb128272, v3_freeze.md"),
    "v3/state_tracker/questions_v3.json": ("892b0ea5ace3084bedb950d9cb28300b5bae3ae6116b597c66456f45e4391ed0",
        "v3_freeze.md"),
    "v3/state_tracker/rule_table.py": ("25d180bd45ab916a113f07825e3a1bca17214a58993b8217d6bfd0dc765b7e5d",
        REBASELINE + " was 6593aa658c42, v3_freeze.md"),
    "v3/state_tracker/tool_check.py": ("f0d090bd1f3e41b5445ce6babaffc2dc1a89b262dc111e2a5ac50a18fe106dcf",
        REBASELINE + " was 493591328ad4, v3_freeze.md"),
    "v3/tests/test_no_gold_import.py": ("a17516b9a61371d6f88457ec670c7b862d2ed0372a40ac992a272ad3cbadf1ce",
        REBASELINE + " was b219333693d9, tracker_v3/overview.md sha table"),
    "v3/tests/test_v3_message_view.py": ("1ade450c47113d3f4a49954215dc13a4a026f36a02950e32ae98b9f864106e20",
        REBASELINE + " was 352a66cb95f8, tracker_v3/overview.md sha table"),
}
UNCHANGED_TREES = ("output/eval_v3", "output/eval_v2")
UNCHANGED_GLOBS = ("v3/state_tracker/*", "v3/guard/*_v3.py", "v3/guard/*.pre_b3", "v3/scoring/v3_*.py", "v3/scoring/v3_*.pre_b3",
                   "base/fork/offline_v3.py", "v3/tests/test_v3_*.py", "v3/tests/audit_v3_*.py", "v3/tests/test_no_gold_import.py")
# File-time check, scoped to the gitignored output folders only (UNCHANGED_TREES). Git checkout resets the mtimes
# of tracked source files, so code is checked by content hash (V3_PINNED) instead. The gitignored output files were
# carried over to this VM with their file times intact, so for them the old check still holds: nothing newer than
# the v4 start. The user approved the v4 plan at about 21:55 UTC (docs/planning/tracker_v4/progress.md); the last
# v3 write (output/eval_v3/progress.md) was at 20:57 UTC.
V4_START = datetime.datetime(2026, 10, 23, 21, 55, 0, tzinfo=datetime.timezone.utc).timestamp()
# Folders the v3 tests themselves rewrite on every run (fake runs, no LLM call); left out of the file-time check only.
V3_TEST_SCRATCH = ("output/eval_v3/dryrun/equality_check_test",   # v3/tests/test_v3_run_online.py TestEqualityCheck
                   "output/eval_v3/dryrun/p12tool/test",          # v3/tests/test_v3_p12.py TEST_DIR
                   "output/eval_v3/dryrun/p14report")             # v3/tests/test_v3_p14_report.py OUT
# Exempt from the file-time check: exactly these 2 files, rewritten by the 2026-12-07 re-baseline (the eval v2 data
# manifest rebuilt for the base/ move, and its saved copy). Their content is still checked: the manifest by
# frozen.MANIFEST_SHA256 (test_eval_v2_manifest). See docs/planning/vm_migration/rebaseline_note.md.
MTIME_EXEMPT = ("output/eval_v3/manifest_eval_v2_data.sha256",
                "output/eval_v3/manifest_eval_v2_data.sha256.pre_reorg")

_ROW = re.compile(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|\s*$")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_freeze_table(path: str) -> dict:
    """{relpath: sha256} from the table rows of v3_freeze.md."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = _ROW.match(line.rstrip("\n"))
            if m:
                out[m.group(1)] = m.group(2)
    return out


def new_path(rel: str) -> str:
    """A v3_freeze.md path (layout before the 2026-11 reorg) in the current layout."""
    parts = tuple(rel.split("/"))
    for old, new in OLD_LAYOUT:
        if parts[:len(old)] == old and len(parts) > len(old):
            return "/".join(new + parts[len(old):])
    return rel


def is_rebaselined(rel: str) -> bool:
    return V3_PINNED[rel][1].startswith(REBASELINE)


def freeze_problems(table: dict, root: str = PC_DIR) -> list:
    """Problems of a {relpath: sha256} table against the files under root (empty: fine)."""
    bad = []
    for rel, want in sorted(table.items()):
        p = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(p):
            bad.append(f"{rel}: missing")
            continue
        got = sha256_file(p)
        if got != want:
            bad.append(f"{rel}: sha256 {got} != pinned {want}")
    return bad


def unchanged_files(root: str = PC_DIR) -> list:
    out = set()
    for tree in UNCHANGED_TREES:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, *tree.split("/"))):
            out |= {os.path.join(dirpath, f) for f in filenames}
    for g in UNCHANGED_GLOBS:
        out |= {p for p in glob.glob(os.path.join(root, *g.split("/"))) if os.path.isfile(p)}
    return sorted(p for p in out if "__pycache__" not in p)


def output_tree_files(root: str = PC_DIR) -> list:
    """Files under the gitignored UNCHANGED_TREES, minus the v3 test scratch folders and MTIME_EXEMPT."""
    out = []
    for tree in UNCHANGED_TREES:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, *tree.split("/"))):
            out += [os.path.join(dirpath, f) for f in filenames]
    return sorted(p for p in out if "__pycache__" not in p and not in_v3_test_scratch(p, root)
                  and os.path.relpath(p, root).replace(os.sep, "/") not in MTIME_EXEMPT)


def changed_after(paths, since: float) -> list:
    return sorted(p for p in paths if os.path.getmtime(p) > since)


def in_v3_test_scratch(path: str, root: str = PC_DIR) -> bool:
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    return any(rel == d or rel.startswith(d + "/") for d in V3_TEST_SCRATCH)


class TestFreezeTable(unittest.TestCase):

    def test_freeze_md_itself(self):
        self.assertEqual(sha256_file(os.path.join(PC_DIR, *FREEZE_MD.split("/"))), FREEZE_MD_SHA256)

    def test_table_has_19_files(self):
        t = read_freeze_table(os.path.join(PC_DIR, *FREEZE_MD.split("/")))
        self.assertEqual(len(t), N_FREEZE_FILES, sorted(t))
        self.assertEqual(sorted(new_path(r) for r in t if new_path(r) not in V3_PINNED), [])

    def test_every_freeze_file_matches(self):
        """Every file of the v3 freeze exists and has its (re-baselined) pinned sha."""
        t = read_freeze_table(os.path.join(PC_DIR, *FREEZE_MD.split("/")))
        self.assertEqual(freeze_problems({new_path(r): V3_PINNED[new_path(r)][0] for r in t}), [])

    def test_b3_build_files(self):
        self.assertEqual(freeze_problems(B3_BUILD_OTHER), [])


class TestPinnedV3Files(unittest.TestCase):

    def test_every_pinned_file_matches(self):
        self.assertEqual(freeze_problems({rel: want for rel, (want, _src) in V3_PINNED.items()}), [])

    def test_no_unpinned_v3_file(self):
        rels = set()
        for g in UNCHANGED_GLOBS:
            rels |= {os.path.relpath(p, PC_DIR).replace(os.sep, "/") for p in glob.glob(os.path.join(PC_DIR, *g.split("/")))
                     if os.path.isfile(p) and "__pycache__" not in p}
        self.assertEqual(sorted(rels - set(V3_PINNED)), [])

    def test_pins_agree_with_the_records(self):
        """A freeze row keeps its freeze sha unless its pin is marked as re-baselined (then the sha moved)."""
        freeze = read_freeze_table(os.path.join(PC_DIR, *FREEZE_MD.split("/")))
        for old, want in freeze.items():
            rel = new_path(old)
            if is_rebaselined(rel):
                self.assertNotEqual(V3_PINNED[rel][0], want, rel)
            else:
                self.assertEqual(V3_PINNED[rel][0], want, rel)
        for rel, want in B3_BUILD_OTHER.items():
            self.assertEqual(V3_PINNED[rel][0], want, rel)
            self.assertFalse(is_rebaselined(rel), rel)
        self.assertEqual(V3_PINNED[FREEZE_MD][0], FREEZE_MD_SHA256)
        self.assertTrue(all(src for _, src in V3_PINNED.values()))

    def test_pre_registered_task_files_not_rebaselined(self):
        from v3.guard import run_online_v3 as R
        self.assertEqual(V3_PINNED["output/eval_v3/online_tasks.json"][0], R.TASKS_FILE_SHA256)
        self.assertEqual(V3_PINNED["output/eval_v3/b3_tasks.json"][0], R.B3_TASKS_FILE_SHA256)
        self.assertFalse(is_rebaselined("output/eval_v3/online_tasks.json"))


class TestV3GuardAndV2Manifest(unittest.TestCase):

    def test_check_frozen_v3(self):
        from v3.guard import tgr_tracker_v3 as V3
        r = V3.check_frozen_v3()
        self.assertEqual(r["unrecorded"], [])
        self.assertEqual(len(r["sha256"]), len(V3.FROZEN_SHA256))

    def test_eval_v2_manifest(self):
        from v3.state_tracker import frozen
        entries = frozen.check_manifest()
        self.assertGreater(len(entries), 800)
        self.assertEqual(frozen.sha256_file(frozen.MANIFEST_PATH), frozen.MANIFEST_SHA256)


class TestOutputFileTimes(unittest.TestCase):

    def test_no_output_file_newer_than_v4_start(self):
        files = output_tree_files()
        self.assertGreater(len(files), 500)
        self.assertEqual([os.path.relpath(p, PC_DIR) for p in changed_after(files, V4_START)], [])

    def test_exemptions_are_narrow(self):
        self.assertEqual(len(MTIME_EXEMPT), 2)
        rels = {os.path.relpath(p, PC_DIR).replace(os.sep, "/") for p in output_tree_files()}
        self.assertFalse(rels & set(MTIME_EXEMPT))
        self.assertIn("output/eval_v3/online_tasks.json", rels)
        self.assertIn("output/eval_v3/v3_freeze.md", rels)
        self.assertTrue(any(r.startswith("output/eval_v3/") and r.rsplit("/", 1)[-1].startswith("episodes")
                            and r.endswith(".jsonl") for r in rels))

    def test_scratch_skip_is_narrow(self):
        j = lambda rel: os.path.join(PC_DIR, *rel.split("/"))
        for rel in ("output/eval_v3/dryrun/equality_check_test/x.jsonl", "output/eval_v3/dryrun/p12tool/test/a.json",
                    "output/eval_v3/dryrun/p14report/r.md"):
            self.assertTrue(in_v3_test_scratch(j(rel)), rel)
        for rel in ("output/eval_v3/dryrun/p12tool/real.json", "output/eval_v3/online_tasks.json",
                    "output/eval_v3/dryrun/equality_check_testX/x"):
            self.assertFalse(in_v3_test_scratch(j(rel)), rel)


class TestCoverage(unittest.TestCase):

    def test_globs_cover_the_v3_code(self):
        rels = {os.path.relpath(p, PC_DIR).replace(os.sep, "/") for p in unchanged_files()}
        for rel in ("v3/state_tracker/questions.py", "v3/guard/tgr_tracker_v3.py", "v3/guard/run_online_v3.py",
                    "v3/scoring/v3_online_metrics.py", "v3/tests/test_v3_message_view.py",
                    "v3/tests/test_no_gold_import.py", "base/fork/offline_v3.py", "output/eval_v3/v3_freeze.md"):
            self.assertIn(rel, rels)

    def test_old_layout_mapping(self):
        self.assertEqual(new_path("state_tracker/v3/frozen.py"), "v3/state_tracker/frozen.py")
        self.assertEqual(new_path("guard/tgr_tracker_v3.py"), "v3/guard/tgr_tracker_v3.py")
        t = read_freeze_table(os.path.join(PC_DIR, *FREEZE_MD.split("/")))
        self.assertIn("v3/scoring/v3_online_metrics.py", {new_path(r) for r in t})
        self.assertEqual(sorted(new_path(r) for r in t if not new_path(r).startswith(("v3/", "output/eval_v3/"))), [])
        self.assertEqual(new_path("output/eval_v3/online_tasks.json"), "output/eval_v3/online_tasks.json")


class TestDetectorsCatchPlantedChanges(unittest.TestCase):
    """The checks above must fail on a planted change, so a pass means something."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="v4_untouched_")
        self.table = {"a/x.py": None, "v3/guard/run_online_v3.py": None}
        for rel in self.table:
            p = os.path.join(self.root, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(f"frozen {rel}\n")
            self.table[rel] = sha256_file(p)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_clean_tree_passes(self):
        self.assertEqual(freeze_problems(self.table, self.root), [])

    def test_changed_byte(self):
        with open(os.path.join(self.root, "a", "x.py"), "a", encoding="utf-8") as f:
            f.write(" ")
        self.assertEqual(len(freeze_problems(self.table, self.root)), 1)

    def test_changed_v3_file(self):
        with open(os.path.join(self.root, "v3", "guard", "run_online_v3.py"), "a", encoding="utf-8") as f:
            f.write("x")
        self.assertEqual(len(freeze_problems(self.table, self.root)), 1)

    def test_missing_file(self):
        os.remove(os.path.join(self.root, "a", "x.py"))
        self.assertEqual(freeze_problems(self.table, self.root), ["a/x.py: missing"])

    def test_newer_file_is_caught(self):
        p = os.path.join(self.root, "a", "x.py")
        os.utime(p, (V4_START + 60, V4_START + 60))
        self.assertEqual(changed_after([p], V4_START), [p])
        os.utime(p, (V4_START - 60, V4_START - 60))
        self.assertEqual(changed_after([p], V4_START), [])

    def test_newer_output_file_is_caught_exempt_one_is_not(self):
        d = os.path.join(self.root, "output", "eval_v3")
        os.makedirs(d)
        for name in ("episodes_b2.jsonl", "manifest_eval_v2_data.sha256"):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write("x\n")
            os.utime(os.path.join(d, name), (V4_START + 60, V4_START + 60))
        self.assertEqual([os.path.relpath(p, self.root) for p in changed_after(output_tree_files(self.root), V4_START)],
                         [os.path.join("output", "eval_v3", "episodes_b2.jsonl")])

    def test_table_parser(self):
        p = os.path.join(self.root, "f.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("| file | sha256 |\n|---|---|\n| `a/x.py` | `" + "0" * 64 + "` |\n| not a row |\n")
        self.assertEqual(read_freeze_table(p), {"a/x.py": "0" * 64})


if __name__ == "__main__":
    unittest.main()

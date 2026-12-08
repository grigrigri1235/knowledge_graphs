"""Readers take the arm set from each run's own run.json (reorg P4c): a NEW run (arms none, direct, tgr_frozen,
tgr_tracker_v4; no tgr_tracker_v3 / direct_facts_v4) is scored on its own arms and its complete groups are found; an
old run's run.json gives the old constant plan. Made-up lines in temporary folders only, no LLM, no network.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from tests.test_metrics import SPLITS, TASK_SHA, rec, tasks_of
from tracker.scoring.analysis import audit_online_recompute as R
from tracker.scoring.online import b1_summary as B
from tracker.scoring.online import interim as I
from tracker.scoring.online import metrics as M
from tracker.runner import gates as RG
from tracker.runner import plan as RP
from tracker.runner import soft_stop as SS
from tracker.runner import tasks as RT

NEW_ARMS = ("none", "direct", "tgr_frozen", "tgr_tracker_v4")          # the runner's ALL_ARMS after reorg Q12/Q22
OLD_IDENT_ARMS = list(M.ARMS)                                            # what old run.json files hold (6 arms)
V3_BASE_ARMS = ["none", "direct", "tgr_frozen", "tgr_tracker_v3"]       # the v3 baseline (still listed by new runs)


def _write(path, recs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")


def _run_json(run, ident_arms, live_arms, baseline=None, step="Hv4"):
    os.makedirs(run, exist_ok=True)
    rj = {"ident": {"step": step, "run_id": os.path.basename(run), "arms": list(ident_arms)},
          "live_arms": list(live_arms)}
    if baseline is not None:
        rj["baseline"] = baseline
    with open(os.path.join(run, "run.json"), "w") as f:
        json.dump(rj, f)


def _lines(run, recs):
    for r in recs:
        _write(os.path.join(run, r["arm"], "episodes_shard0of1.jsonl"), [r])


class NewArmSetRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_hv4_new_run_complete_groups(self):
        run = os.path.join(self.root, "Hv4_new")
        _run_json(run, NEW_ARMS, NEW_ARMS)
        tasks = [("retail", t) for t in tasks_of("retail", "val", 3)]
        recs = [rec(d, t, 0, a, step="Hv4") for d, t in tasks for a in NEW_ARMS
                if not (t == tasks[2][1] and a == "tgr_frozen")]           # the third group lacks tgr_frozen
        _lines(run, recs)
        self.assertEqual(M.run_arms([run], "Hv4"), NEW_ARMS)
        L = M.load_step([run])
        self.assertEqual(tuple(L["arms"]), NEW_ARMS)
        keep, info = M.complete_groups(L["latest"], L["arms"])
        self.assertEqual(info["complete_groups"], 2)                        # the old 6-arm plan would find 0
        self.assertEqual(len(keep), 2 * len(NEW_ARMS))
        self.assertEqual(M.complete_groups(L["latest"], M.STEP_ARMS["Hv4"])[1]["complete_groups"], 0)
        doc = M.run_doc([run])
        self.assertEqual(doc["arms"], list(NEW_ARMS))
        self.assertEqual(doc["complete_groups"]["complete_groups"], 2)
        self.assertEqual(R.scored_arms(run, "Hv4"), NEW_ARMS)                 # the independent recompute agrees
        self.assertEqual(M.group_arms([run], "Hv4"), NEW_ARMS)

    def test_b2v4_new_run_drops_the_v3_baseline_arm(self):
        plan = M.BASELINE_PLAN["B2v4"]
        run = os.path.join(self.root, "B2v4_new")
        base = os.path.join(self.root, "v3base", plan["run_id"])
        tasks = [("retail", t) for t in tasks_of("retail", "val", 2)]
        for a in V3_BASE_ARMS:                                              # the baseline holds the v3 arm too
            _write(os.path.join(base, a, "episodes_shard0of1.jsonl"),
                   [rec(d, t, 0, a, step="B2") for d, t in tasks])
        with open(os.path.join(base, "run.json"), "w") as f:
            json.dump({"ident": {"step": "B2", "run_id": plan["run_id"], "tasks_file_sha256": TASK_SHA["B2v4"]}}, f)
        _run_json(run, NEW_ARMS, ["tgr_tracker_v4"], step="B2v4",
                  baseline={"run_dir": base, "run_id": plan["run_id"], "arms": V3_BASE_ARMS,
                            "task_file_sha256": TASK_SHA["B2v4"], "missing_tasks": []})
        _lines(run, [rec(d, t, 0, "tgr_tracker_v4") for d, t in tasks])
        self.assertEqual(M.run_arms([run], "B2v4"), NEW_ARMS)
        self.assertEqual(M.group_arms([run], "B2v4"), ("tgr_tracker_v4",))
        L = M.load_step([run])
        self.assertNotIn("tgr_tracker_v3", {c["arm"] for c in L["raw"]})     # not read for a new run
        self.assertEqual(M.complete_groups(L["latest"], L["arms"])[1]["complete_groups"], 2)
        self.assertEqual(R.scored_arms(run, "B2v4"), NEW_ARMS)

    def test_b1_new_run(self):
        run = os.path.join(self.root, "B1v4_new")
        _run_json(run, NEW_ARMS, ["tgr_tracker_v4"], step="B1v4")
        self.assertEqual(M.run_arms([run], "B1v4"), ("tgr_tracker_v4",))
        self.assertEqual(B.run_arms(run), ("tgr_tracker_v4",))

    def test_old_run_json_gives_the_old_plan(self):
        for step, live, base, want_group in (
                ("B1v4", ["direct_facts_v4", "tgr_tracker_v4"], None, ("direct_facts_v4", "tgr_tracker_v4")),
                ("B2v4", ["direct_facts_v4", "tgr_tracker_v4"], V3_BASE_ARMS, M.LIVE_ARMS),
                ("B3v4", OLD_IDENT_ARMS, V3_BASE_ARMS, M.LIVE_ARMS),
                ("Hv4", OLD_IDENT_ARMS, None, M.ARMS)):
            run = os.path.join(self.root, "old_" + step)
            _run_json(run, OLD_IDENT_ARMS, live, step=step, baseline={"arms": base} if base else None)
            self.assertEqual(M.run_arms([run], step), M.STEP_ARMS[step], step)
            self.assertEqual(R.scored_arms(run, step), R.SCORED_ARMS[step], step)
            self.assertEqual(M.group_arms([run], step), tuple(want_group), step)

    def test_no_run_json_keys_falls_back(self):
        run = os.path.join(self.root, "bare")
        os.makedirs(run)
        self.assertEqual(M.run_arms([run], "Hv4"), M.STEP_ARMS["Hv4"])
        self.assertEqual(M.group_arms([run], "B2v4"), M.LIVE_ARMS)
        self.assertEqual(I.GROUP_ARMS, M.LIVE_ARMS)
        self.assertEqual(B.run_arms(run), B.ARMS)

    def test_runs_with_different_plans_refused(self):
        a, b = os.path.join(self.root, "a"), os.path.join(self.root, "b")
        _run_json(a, NEW_ARMS, NEW_ARMS)
        _run_json(b, OLD_IDENT_ARMS, OLD_IDENT_ARMS)
        with self.assertRaises(M.StepMixed):
            M.run_arms([a, b], "Hv4")


class RunnerAndScoringAgree(unittest.TestCase):
    """P7: the runner (soft_stop.plan_group_arms, gates.b1_check) and scoring (metrics.group_arms, b1_summary) read the
    same arm set off a NEW-arm-set run, built the way runner/run.py builds its plan and run.json."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_halfway_group_arms_match(self):
        for step in ("B1v4", "B2v4", "B3v4", "Hv4"):
            tasks = RT.select_tasks(RP.load_step_tasks(step), step, None)
            units = RT.plan_units(tasks, 1, 0, step)
            live = tuple(a for a in RT.ARMS if a in {u[3] for u in units})       # as run.py: live_arms
            base = RG.baseline_info(step)
            run = os.path.join(self.root, step + "_plan")
            _run_json(run, RT.ARMS, live, step=step, baseline={"arms": base["arms"]} if base else None)
            self.assertEqual(SS.plan_group_arms(units), M.group_arms([run], step), step)

    def test_b1_new_run_passes_both_checks(self):
        from tests.test_run_online import fake_b1_run
        rd = fake_b1_run(self.root)
        _run_json(rd, NEW_ARMS, ["tgr_tracker_v4"], step="B1v4")
        with open(os.path.join(rd, "run.json")) as f:
            rj = json.load(f)
        rj["ident"]["run_id"], rj["sandbox"] = os.path.basename(rd), True
        with open(os.path.join(rd, "run.json"), "w") as f:
            json.dump(rj, f)
        self.assertTrue(RG.b1_check(rd)["pass"])
        self.assertTrue(B.summarize(rd)["check"]["pass"])
        self.assertTrue(RG.b1_gate(self.root, real=False)["ok"])

    def test_b1_old_two_arm_run_is_refused_by_the_gate(self):
        """An old B1v4 run (live direct_facts_v4 + tgr_tracker_v4, 4 conversations): b1_summary scores it on its own
        arms (PASS), the runner's b1_check wants the new 1-arm plan (FAIL: arms, conversations); the gate needs both,
        so B2v4 / B3v4 / Hv4 wait for a new B1v4 run."""
        from tests.test_run_online import fake_b1_run
        rd = fake_b1_run(self.root)
        for d in ("retail", "airline"):
            _write(os.path.join(rd, "direct_facts_v4", "episodes_shard0of1.jsonl"), [{
                "env": d, "task_index": 4, "trial": 0, "guard": "direct_facts_v4", "arm": "direct_facts_v4",
                "error": None, "reward": 1.0, "cost": {"agent": 0.01, "user": 0.0, "guard": 0.0},
                "attempts": [{"guard": {}}], "step": "B1v4", "run_id": os.path.basename(rd)}])
        _run_json(rd, OLD_IDENT_ARMS, ["direct_facts_v4", "tgr_tracker_v4"], step="B1v4")
        rc = RG.b1_check(rd)
        self.assertFalse(rc["pass"])
        self.assertEqual(sorted(k for k, v in rc["checks"].items() if not v), ["arms", "conversations"])
        self.assertTrue(B.summarize(rd)["check"]["pass"])
        self.assertFalse(RG.b1_gate(self.root, real=False)["ok"])


if __name__ == "__main__":
    unittest.main()

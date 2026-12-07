"""Unit tests for tracker.env (stdlib unittest, no network)."""
import os
import subprocess
import sys
import unittest
from unittest import mock

from tracker import env


class PathsTest(unittest.TestCase):
    def test_root_is_project_dir(self):
        self.assertTrue(os.path.isfile(os.path.join(env.ROOT, "pyproject.toml")))
        self.assertEqual(os.path.basename(env.ROOT), "predicate_correctness")

    def test_constants_under_root(self):
        for p in (env.DATA, env.OUTPUT, env.VENDOR):
            self.assertEqual(os.path.dirname(p), env.ROOT)
        self.assertIsInstance(env.ROOT, str)

    def test_data_and_out(self):
        self.assertEqual(env.data("rules", "airline"), os.path.join(env.DATA, "rules", "airline"))
        self.assertEqual(env.out("eval_v4", "B2v4"), os.path.join(env.OUTPUT, "eval_v4", "B2v4"))
        self.assertEqual(env.out("logs"), os.path.join(env.OUTPUT, "logs"))

    def test_out_known_steps_exist_on_disk_or_are_known(self):
        for step in ("eval_v2", "eval_v3", "eval_v4", "logs", "online"):
            self.assertIn(step, env.OUT_STEPS)

    def test_out_rejects_unknown_step_and_escape(self):
        with self.assertRaises(ValueError):
            env.out("nope")
        with self.assertRaises(ValueError):
            env.out("logs", "..", "x")
        with self.assertRaises(ValueError):
            env.data("/etc/passwd")

    def test_tgr_root_is_single_constant_under_root(self):
        self.assertTrue(env.TGR_ROOT.startswith(env.ROOT + os.sep))


class SetupImportsTest(unittest.TestCase):
    def setUp(self):
        self._path = list(sys.path)
        self._bytecode = sys.dont_write_bytecode

    def tearDown(self):
        sys.path[:] = self._path
        sys.dont_write_bytecode = self._bytecode

    def test_tgr_idempotent_and_order(self):
        sys.path[:] = [p for p in sys.path if p not in (env.TGR_ROOT, env.ROOT)]
        env.setup_imports("tgr")
        after1 = list(sys.path)
        env.setup_imports("tgr")
        self.assertEqual(sys.path, after1)
        self.assertEqual(sys.path[0], env.TGR_ROOT)
        self.assertEqual(sys.path.count(env.TGR_ROOT), 1)
        self.assertEqual(sys.path.count(env.ROOT), 1)
        self.assertLess(sys.path.index(env.TGR_ROOT), sys.path.index(env.ROOT))
        self.assertTrue(sys.dont_write_bytecode)

    def test_tgr_keeps_existing_entry_where_it_is(self):
        sys.path[:] = ["/x", env.TGR_ROOT, env.ROOT]
        env.setup_imports("tgr")
        self.assertEqual(sys.path, ["/x", env.TGR_ROOT, env.ROOT])

    def test_tau_idempotent_and_leaves_front_alone(self):
        front = sys.path[0]
        env.setup_imports("tau")
        after1 = list(sys.path)
        env.setup_imports("tau")
        self.assertEqual(sys.path, after1)
        self.assertEqual(sys.path[0], front)

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            env.setup_imports("zzz")

    def test_litellm_default_not_overridden(self):
        with mock.patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "False"}):
            env.setup_imports("tgr")
            self.assertEqual(os.environ["LITELLM_LOCAL_MODEL_COST_MAP"], "False")
        with mock.patch.dict(os.environ):
            os.environ.pop("LITELLM_LOCAL_MODEL_COST_MAP", None)
            env.setup_imports("tgr")
            self.assertEqual(os.environ["LITELLM_LOCAL_MODEL_COST_MAP"], "True")
            os.environ.pop("LITELLM_LOCAL_MODEL_COST_MAP")


class PythonTest(unittest.TestCase):
    def test_default_and_override(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("TRACKER_PY", None)
            self.assertEqual(env.python("tau"), os.path.expanduser("~/venvs/tau-bench/bin/python"))
            os.environ["TRACKER_PY"] = "/opt/py/bin/python"
            self.assertEqual(env.python("tau"), "/opt/py/bin/python")
            self.assertEqual(env.python("tgr"), "/opt/py/bin/python")
            self.assertEqual(env.python("stdlib"), sys.executable)

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            env.python("conda")


class ChildEnvTest(unittest.TestCase):
    def test_child_env(self):
        with mock.patch.dict(os.environ, {"PYTHONPATH": "/prev"}):
            e = env.child_env(FOO="1")
        self.assertEqual(e["PYTHONHASHSEED"], "0")
        self.assertEqual(e["PYTHONPATH"].split(os.pathsep), [env.ROOT, "/prev"])
        self.assertEqual(e["FOO"], "1")

    def test_child_can_import_tracker(self):
        r = subprocess.run([sys.executable, "-c", "import tracker.env as e; print(e.ROOT)"], env=env.child_env(),
                           capture_output=True, text=True, cwd="/")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), env.ROOT)


if __name__ == "__main__":
    unittest.main()

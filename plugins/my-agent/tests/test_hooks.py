"""Behaviour tests for the stop-check runner hook."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PLUGIN_ROOT.parent.parent
RUNNER = PLUGIN_ROOT / "hooks/run-stop-checks.sh"
DEFAULT_CHECKS = REPO_ROOT / "core/.claude/stop-checks.sh"


class StopCheckRunnerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        (self.project / ".claude").mkdir(parents=True)
        self.state = Path(tmp.name) / "state"
        self.state.mkdir()

    def write_checks(self, body):
        (self.project / ".claude/stop-checks.sh").write_text(body, encoding="utf-8")

    def run_hook(self, session="s1"):
        payload = json.dumps({"session_id": session, "hook_event_name": "Stop", "stop_hook_active": False})
        return subprocess.run(
            ["sh", str(RUNNER)], input=payload, capture_output=True, text=True,
            env={"CLAUDE_PROJECT_DIR": str(self.project), "TMPDIR": str(self.state), "PATH": "/usr/bin:/bin"},
        )

    def test_no_checks_file_allows_stop(self):
        self.assertEqual(self.run_hook().returncode, 0)

    def test_passing_checks_allow_stop(self):
        self.write_checks("echo fine\n")
        done = self.run_hook()
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stderr, "")

    def test_failing_checks_block_with_output(self):
        self.write_checks("echo 'B4-R24 is not linked from the canvas'\nexit 1\n")
        done = self.run_hook()
        self.assertEqual(done.returncode, 2)
        self.assertIn("B4-R24 is not linked from the canvas", done.stderr)
        self.assertIn("stop-checks.sh", done.stderr)

    def test_checks_run_from_project_root(self):
        (self.project / "marker.txt").write_text("x", encoding="utf-8")
        self.write_checks("test -f marker.txt\n")
        self.assertEqual(self.run_hook().returncode, 0)

    def test_long_output_is_trimmed_to_the_tail(self):
        self.write_checks("i=1; while [ $i -le 200 ]; do echo line-$i; i=$((i+1)); done; exit 1\n")
        done = self.run_hook()
        self.assertIn("line-200", done.stderr)
        self.assertNotIn("line-100\n", done.stderr)

    def test_stops_blocking_after_three_consecutive_blocks(self):
        self.write_checks("exit 1\n")
        codes = [self.run_hook().returncode for _ in range(4)]
        self.assertEqual(codes[:3], [2, 2, 2])
        self.assertNotIn(codes[3], (0, 2))

    def test_blocks_again_after_giving_up(self):
        self.write_checks("exit 1\n")
        for _ in range(4):
            self.run_hook()
        self.assertEqual(self.run_hook().returncode, 2)

    def test_pass_resets_the_count(self):
        self.write_checks("exit 1\n")
        self.run_hook()
        self.run_hook()
        self.write_checks("exit 0\n")
        self.assertEqual(self.run_hook().returncode, 0)
        self.write_checks("exit 1\n")
        self.assertEqual([self.run_hook().returncode for _ in range(3)], [2, 2, 2])

    def test_sessions_are_counted_separately(self):
        self.write_checks("exit 1\n")
        for _ in range(3):
            self.run_hook("s1")
        self.assertEqual(self.run_hook("s2").returncode, 2)

    def test_default_checks_catch_a_secret(self):
        self.write_checks(DEFAULT_CHECKS.read_text(encoding="utf-8"))
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        (self.project / "config.py").write_text("KEY = '" + "AKIA" + "ABCDEFGHIJKLMNOP" + "'\n", encoding="utf-8")
        done = subprocess.run(
            ["sh", str(RUNNER)], input='{"session_id": "s9"}', capture_output=True, text=True,
            env={"CLAUDE_PROJECT_DIR": str(self.project), "TMPDIR": str(self.state),
                 "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT),
                 "PATH": "/usr/local/bin:/usr/bin:/bin"},
        )
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("config.py:1", done.stderr)

    def test_default_checks_file_passes(self):
        self.write_checks(DEFAULT_CHECKS.read_text(encoding="utf-8"))
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        done = subprocess.run(
            ["sh", str(RUNNER)], input='{"session_id": "s8"}', capture_output=True, text=True,
            env={"CLAUDE_PROJECT_DIR": str(self.project), "TMPDIR": str(self.state),
                 "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT),
                 "PATH": "/usr/local/bin:/usr/bin:/bin"},
        )
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_default_checks_skip_without_plugin_root(self):
        self.write_checks(DEFAULT_CHECKS.read_text(encoding="utf-8"))
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        (self.project / "config.py").write_text("KEY = '" + "AKIA" + "ABCDEFGHIJKLMNOP" + "'\n", encoding="utf-8")
        done = subprocess.run(
            ["sh", str(RUNNER)], input='{"session_id": "s9"}', capture_output=True, text=True,
            env={"CLAUDE_PROJECT_DIR": str(self.project), "TMPDIR": str(self.state),
                 "PATH": "/usr/local/bin:/usr/bin:/bin"},
        )
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()

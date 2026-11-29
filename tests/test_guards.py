"""Behaviour tests for the command guard hook and the secret check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "plugins/my-agent/hooks/guard-commands.py"
SECRETS = ROOT / "plugins/my-agent/hooks/check-secrets.py"

# Built at runtime so this repository never contains anything that looks like a real credential.
FAKE_AWS_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"
FAKE_PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"
FAKE_GITHUB_TOKEN = "ghp_" + "a" * 36


class CommandGuardTest(unittest.TestCase):
    def decide(self, command, tool="Bash"):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"command": command}}
        done = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        if not done.stdout.strip():
            return None, ""
        output = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        return output["permissionDecision"], output["permissionDecisionReason"]

    def assertAsks(self, command):
        decision, reason = self.decide(command)
        self.assertEqual(decision, "ask", command)
        self.assertTrue(reason, command)

    def assertSilent(self, command):
        self.assertEqual(self.decide(command)[0], None, command)

    def test_recursive_forced_delete(self):
        for command in ("rm -rf build", "rm -fr build", "rm -r -f build", "rm --recursive --force build",
                        "sudo rm -rf /var/x", "cd app && rm -Rf dist"):
            self.assertAsks(command)

    def test_plain_delete_is_allowed(self):
        for command in ("rm notes.txt", "rm -f notes.txt", "rm -r emptydir", "npm run format"):
            self.assertSilent(command)

    def test_force_push(self):
        for command in ("git push --force", "git push -f origin main", "git push origin main --force",
                        "git push --force-with-lease"):
            self.assertAsks(command)
        self.assertSilent("git push origin feat/login")

    def test_discarding_work(self):
        for command in ("git reset --hard", "git reset --hard HEAD~2", "git checkout .", "git checkout -- .",
                        "git restore .", "git clean -fd", "git branch -D feat/x"):
            self.assertAsks(command)
        for command in ("git reset HEAD file.txt", "git checkout main", "git restore --staged file.txt",
                        "git clean -n", "git branch -d merged"):
            self.assertSilent(command)

    def test_skipping_hooks(self):
        self.assertAsks("git commit --no-verify -m x")
        self.assertAsks("git push --no-verify")

    def test_destructive_sql(self):
        for command in ('psql -c "DROP TABLE users"', "mysql -e 'drop database app'", 'psql -c "TRUNCATE TABLE logs"'):
            self.assertAsks(command)
        self.assertSilent('psql -c "SELECT * FROM users"')

    def test_other_irreversible_commands(self):
        for command in ("chmod -R 777 .", "docker system prune -af", "kubectl delete pod web", "npm publish"):
            self.assertAsks(command)

    def test_reason_names_what_matched(self):
        _, reason = self.decide("git reset --hard && git push --force")
        self.assertIn("reset --hard", reason)
        self.assertIn("push", reason)

    def test_other_tools_are_ignored(self):
        self.assertEqual(self.decide("rm -rf build", tool="Read")[0], None)

    def test_malformed_input_does_not_block(self):
        done = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stdout.strip(), "")


class SecretCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("app.py", "print('hi')\n")
        self.write(".gitignore", ".env\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=self.repo, capture_output=True, text=True, check=True)

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, cwd=None):
        return subprocess.run([sys.executable, str(SECRETS)], cwd=cwd or self.repo, capture_output=True, text=True)

    def test_clean_tree_passes(self):
        self.assertEqual(self.check().returncode, 0)

    def test_ordinary_changes_pass(self):
        self.write("app.py", "API_URL = 'https://example.com'\npassword = input()\n")
        self.assertEqual(self.check().returncode, 0)

    def test_secret_in_modified_file_fails_without_printing_it(self):
        self.write("app.py", f"print('hi')\nKEY = '{FAKE_AWS_KEY}'\n")
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("app.py:2", done.stdout)
        self.assertNotIn(FAKE_AWS_KEY, done.stdout)

    def test_secret_in_staged_file_fails(self):
        self.write("config.py", f"TOKEN = '{FAKE_GITHUB_TOKEN}'\n")
        self.git("add", "config.py")
        self.assertEqual(self.check().returncode, 1)

    def test_secret_in_untracked_file_fails(self):
        self.write("keys/id_rsa", FAKE_PRIVATE_KEY + "\nabc\n")
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("keys/id_rsa:1", done.stdout)

    def test_gitignored_file_is_not_scanned(self):
        self.write(".env", f"AWS_KEY={FAKE_AWS_KEY}\n")
        self.assertEqual(self.check().returncode, 0)

    def test_already_committed_lines_are_not_reported(self):
        self.write("legacy.py", f"OLD = '{FAKE_AWS_KEY}'\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "legacy")
        self.write("legacy.py", f"OLD = '{FAKE_AWS_KEY}'\nNEW = 1\n")
        self.assertEqual(self.check().returncode, 0)

    def test_allow_marker_suppresses_a_line(self):
        self.write("app.py", f"EXAMPLE = '{FAKE_AWS_KEY}'  # secret-check: allow\n")
        self.assertEqual(self.check().returncode, 0)

    def test_outside_a_git_repository_passes(self):
        with tempfile.TemporaryDirectory() as plain:
            self.assertEqual(self.check(cwd=plain).returncode, 0)


if __name__ == "__main__":
    unittest.main()

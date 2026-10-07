"""Behaviour tests for the CI scripts shipped by the github-ci module."""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "stacks/github-ci/files/scripts/ci"


class GitRepoCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "base\n")
        self.write("migrations/001_init.sql", "CREATE TABLE users (id int);\n")
        self.base = self.commit("base")

    def git(self, *args):
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
            cwd=self.repo, capture_output=True, text=True, check=True,
        )
        return done.stdout.strip()

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_script(self, name, base="use-base"):
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin"}
        if base == "use-base":
            env["BASE_SHA"] = self.base
        elif base:
            env["BASE_SHA"] = base
        return subprocess.run(["sh", str(SCRIPTS / name)], cwd=self.repo, capture_output=True, text=True, env=env)

    def flags(self, **kwargs):
        done = self.run_script("changed.sh", **kwargs)
        self.assertEqual(done.returncode, 0, done.stderr)
        return dict(line.split("=", 1) for line in done.stdout.split())


class ChangedTest(GitRepoCase):
    def test_only_the_touched_area_is_flagged(self):
        self.write("web/src/app.ts", "x\n")
        self.commit("web change")
        self.assertEqual(self.flags(), {"backend": "false", "web": "true", "schema": "false"})

    def test_docs_only_change_flags_nothing(self):
        self.write("docs/specs/features/login.md", "x\n")
        self.commit("docs")
        self.assertEqual(self.flags(), {"backend": "false", "web": "false", "schema": "false"})

    def test_schema_and_backend_together(self):
        self.write("backend/app.py", "x\n")
        self.write("migrations/002_add.sql", "ALTER TABLE users ADD name text;\n")
        self.commit("both")
        self.assertEqual(self.flags(), {"backend": "true", "web": "false", "schema": "true"})

    def test_prefix_must_match_from_the_start_of_the_path(self):
        self.write("docs/web/notes.md", "x\n")
        self.commit("not web")
        self.assertEqual(self.flags()["web"], "false")

    def test_ci_change_runs_everything(self):
        self.write("scripts/ci/web.sh", "x\n")
        self.commit("ci")
        self.assertEqual(self.flags(), {"backend": "true", "web": "true", "schema": "true"})

    def test_no_base_runs_everything(self):
        self.assertEqual(self.flags(base=None), {"backend": "true", "web": "true", "schema": "true"})


class SchemaTest(GitRepoCase):
    def test_new_migration_passes(self):
        self.write("migrations/002_add.sql", "ALTER TABLE users ADD name text;\n")
        self.commit("add")
        done = self.run_script("schema.sh")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn("::warning", done.stdout)

    def test_editing_an_existing_migration_fails(self):
        self.write("migrations/001_init.sql", "CREATE TABLE users (id bigint);\n")
        self.commit("edit")
        done = self.run_script("schema.sh")
        self.assertEqual(done.returncode, 1)
        self.assertIn("migrations/001_init.sql", done.stdout)

    def test_deleting_an_existing_migration_fails(self):
        (self.repo / "migrations/001_init.sql").unlink()
        self.commit("delete")
        self.assertEqual(self.run_script("schema.sh").returncode, 1)

    def test_destructive_change_warns_but_passes(self):
        self.write("migrations/002_drop.sql", "ALTER TABLE users DROP COLUMN id;\n")
        self.commit("drop")
        done = self.run_script("schema.sh")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("::warning", done.stdout)
        self.assertIn("002_drop.sql", done.stdout)

    def test_changes_outside_migrations_are_ignored(self):
        self.write("README.md", "DROP TABLE users;\n")
        self.commit("readme")
        done = self.run_script("schema.sh")
        self.assertEqual(done.returncode, 0)
        self.assertNotIn("::warning", done.stdout)

    def test_no_base_skips_the_diff_checks(self):
        self.write("migrations/001_init.sql", "changed\n")
        self.commit("edit")
        self.assertEqual(self.run_script("schema.sh", base=None).returncode, 0)


class PlaceholderScriptTest(GitRepoCase):
    def test_unfilled_scripts_pass_with_a_visible_warning(self):
        for name in ("backend.sh", "web.sh"):
            done = self.run_script(name)
            self.assertEqual(done.returncode, 0, name)
            self.assertIn("::warning", done.stdout, name)

    def test_specs_script_passes_without_specs(self):
        self.assertEqual(self.run_script("specs.sh").returncode, 0)


if __name__ == "__main__":
    unittest.main()

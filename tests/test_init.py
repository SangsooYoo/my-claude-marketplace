"""Behaviour tests for bin/init.py."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location("init", ROOT / "bin" / "init.py")
init = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(init)

CORE_FILES = [
    "CLAUDE.md",
    "PROJECT.md",
    ".claude/settings.json",
    ".claude/rules/workflow.md",
    ".claude/rules/spec-driven.md",
    ".claude/rules/spec-structure.md",
    ".claude/rules/design-fidelity.md",
    ".claude/agents/design-checker.md",
    ".claude/agents/spec-reviewer.md",
    ".claude/skills/change/SKILL.md",
    "docs/specs/_templates/change.md",
    ".claude/hooks/check-spec-ids.py",
    ".claude/hooks/guard-commands.py",
    ".claude/hooks/check-secrets.py",
    ".claude/hooks/run-stop-checks.sh",
    ".claude/stop-checks.sh",
    "docs/specs/_templates/feature.md",
    "docs/specs/_templates/screen.md",
    ".claude/rules/tdd.md",
    ".claude/rules/scope.md",
    ".claude/rules/git.md",
    ".claude/rules/communication.md",
    ".claude/skills/project-setup/SKILL.md",
    ".claude/skills/commit/SKILL.md",
    ".claude/skills/pr/SKILL.md",
    ".claude/skills/wrap-up/SKILL.md",
    ".claude/agents/spec-checker.md",
]


def tree(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def read(path):
    return path.read_text(encoding="utf-8")


class TempDirCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.target = self.tmp / "project"
        self.target.mkdir()

    def make_template(self, core_settings, fragment_text):
        """A minimal template with one stack called `demo`."""
        core = self.tmp / "core"
        stacks = self.tmp / "stacks"
        (core / ".claude").mkdir(parents=True)
        (core / "CLAUDE.md").write_text("claude\n", encoding="utf-8")
        (core / "PROJECT.md").write_text("project\n", encoding="utf-8")
        (core / ".claude/settings.json").write_text(json.dumps(core_settings), encoding="utf-8")
        (stacks / "demo/rules").mkdir(parents=True)
        (stacks / "demo/rules/demo.md").write_text("rule\n", encoding="utf-8")
        (stacks / "demo/settings.json").write_text(fragment_text, encoding="utf-8")
        return core, stacks


class ParseStacksTest(unittest.TestCase):
    def test_parse_stacks(self):
        self.assertEqual(init.parse_stacks(None), [])
        self.assertEqual(init.parse_stacks(""), [])
        self.assertEqual(init.parse_stacks("web, backend"), ["web", "backend"])
        self.assertEqual(init.parse_stacks("web,"), ["web"])
        self.assertEqual(init.parse_stacks("web,web"), ["web"])


class MergeSettingsTest(unittest.TestCase):
    def test_merge_unions_permission_lists(self):
        base = {"permissions": {"allow": ["a", "b"], "deny": ["x"]}}
        fragment = {"permissions": {"allow": ["b", "c"], "ask": ["q"]}}
        merged = init.merge_settings(base, fragment, "frag")
        self.assertEqual(merged["permissions"]["allow"], ["a", "b", "c"])
        self.assertEqual(merged["permissions"]["deny"], ["x"])
        self.assertEqual(merged["permissions"]["ask"], ["q"])

    def test_merge_does_not_mutate_base(self):
        base = {"permissions": {"allow": ["a"]}}
        init.merge_settings(base, {"permissions": {"allow": ["b"]}}, "frag")
        self.assertEqual(base, {"permissions": {"allow": ["a"]}})

    def test_merge_adds_new_keys(self):
        merged = init.merge_settings({"a": 1}, {"b": 2}, "frag")
        self.assertEqual(merged, {"a": 1, "b": 2})

    def test_merge_same_value_is_not_a_conflict(self):
        merged = init.merge_settings({"model": "x"}, {"model": "x"}, "frag")
        self.assertEqual(merged, {"model": "x"})

    def test_merge_conflict_raises(self):
        with self.assertRaises(init.InitError) as ctx:
            init.merge_settings({"model": "x"}, {"model": "y"}, "stacks/demo/settings.json")
        self.assertIn("stacks/demo/settings.json", str(ctx.exception))
        self.assertIn("model", str(ctx.exception))

    def test_merge_conflict_inside_permissions_raises(self):
        base = {"permissions": {"defaultMode": "default"}}
        fragment = {"permissions": {"defaultMode": "plan"}}
        with self.assertRaises(init.InitError):
            init.merge_settings(base, fragment, "frag")


class InstallTest(TempDirCase):
    def test_core_only_install(self):
        result = init.run(self.target, [])
        self.assertEqual(tree(self.target), sorted(CORE_FILES))
        self.assertEqual(sorted(result.written), sorted(CORE_FILES))
        self.assertEqual(result.skipped, [])
        self.assertEqual(read(self.target / "CLAUDE.md"), read(ROOT / "core/CLAUDE.md"))

    def test_stack_install(self):
        init.run(self.target, ["python-data"])
        self.assertEqual(
            read(self.target / ".claude/rules/python-data.md"),
            read(ROOT / "stacks/python-data/rules/python-data.md"),
        )
        project = read(self.target / "PROJECT.md")
        self.assertTrue(project.startswith(read(ROOT / "core/PROJECT.md")))
        self.assertIn("\n\n## Python 데이터/ML\n", project)
        allow = json.loads(read(self.target / ".claude/settings.json"))["permissions"]["allow"]
        self.assertIn("Bash(git status:*)", allow)
        self.assertIn("Bash(pytest:*)", allow)

    def test_stack_without_settings_fragment(self):
        init.run(self.target, ["backend"])
        self.assertEqual(
            json.loads(read(self.target / ".claude/settings.json")),
            json.loads(read(ROOT / "core/.claude/settings.json")),
        )
        self.assertTrue((self.target / ".claude/rules/backend.md").is_file())

    def test_multiple_stacks_no_duplicate_permissions(self):
        init.run(self.target, ["python-data", "web", "backend", "mobile"])
        permissions = json.loads(read(self.target / ".claude/settings.json"))["permissions"]
        for key, values in permissions.items():
            self.assertEqual(len(values), len(set(values)), key)
        self.assertIn("Bash(npm test:*)", permissions["allow"])
        project = read(self.target / "PROJECT.md")
        self.assertLess(project.index("## Python 데이터/ML"), project.index("## 웹"))

    def test_duplicate_stack_installed_once(self):
        init.run(self.target, init.parse_stacks("web,web"))
        self.assertEqual(read(self.target / "PROJECT.md").count("## 웹"), 1)

    def test_existing_files_untouched(self):
        (self.target / ".claude").mkdir()
        mine = {"CLAUDE.md": "mine\n", "PROJECT.md": "my project\n", ".claude/settings.json": "{}\n"}
        for rel, text in mine.items():
            (self.target / rel).write_text(text, encoding="utf-8")
        result = init.run(self.target, ["web"])
        for rel, text in mine.items():
            self.assertEqual(read(self.target / rel), text, rel)
        self.assertEqual(sorted(result.skipped), sorted(mine))
        self.assertIn(".claude/rules/web.md", result.written)
        self.assertIn("Bash(npm test:*)", json.loads(result.pending_settings)["permissions"]["allow"])

    def test_no_pending_settings_when_written(self):
        self.assertIsNone(init.run(self.target, ["web"]).pending_settings)

    def test_second_run_skips_everything(self):
        init.run(self.target, ["web"])
        before = {rel: read(self.target / rel) for rel in tree(self.target)}
        result = init.run(self.target, ["web"])
        self.assertEqual(result.written, [])
        self.assertEqual(sorted(result.skipped), sorted(before))
        self.assertEqual({rel: read(self.target / rel) for rel in tree(self.target)}, before)

    def test_dry_run_writes_nothing(self):
        result = init.run(self.target, ["web"], dry_run=True)
        self.assertEqual(tree(self.target), [])
        self.assertIn("CLAUDE.md", result.written)
        self.assertIn(".claude/rules/web.md", result.written)

    def test_module_files_are_installed(self):
        result = init.run(self.target, ["github-ci"])
        for rel in (".github/workflows/ci.yml", "scripts/ci/changed.sh", "scripts/ci/schema.sh"):
            self.assertEqual(read(self.target / rel), read(ROOT / "stacks/github-ci/files" / rel), rel)
            self.assertIn(rel, result.written)
        self.assertIn("## CI", read(self.target / "PROJECT.md"))

    def test_module_files_never_overwrite(self):
        (self.target / "scripts/ci").mkdir(parents=True)
        (self.target / "scripts/ci/web.sh").write_text("npm test\n", encoding="utf-8")
        result = init.run(self.target, ["github-ci"])
        self.assertEqual(read(self.target / "scripts/ci/web.sh"), "npm test\n")
        self.assertIn("scripts/ci/web.sh", result.skipped)

    def test_update_leaves_module_files_alone(self):
        init.run(self.target, ["github-ci"])
        (self.target / "scripts/ci/web.sh").write_text("npm test\n", encoding="utf-8")
        init.run(self.target, ["github-ci"], update=True)
        self.assertEqual(read(self.target / "scripts/ci/web.sh"), "npm test\n")

    def test_backend_notice(self):
        self.assertTrue(init.run(self.target, ["backend"]).notices)
        self.assertEqual(init.run(self.tmp / "project", ["web"]).notices, [])


class FailureTest(TempDirCase):
    def test_unknown_stack_fails_cleanly(self):
        with self.assertRaises(init.InitError) as ctx:
            init.run(self.target, ["web", "nope"])
        self.assertIn("nope", str(ctx.exception))
        self.assertIn("python-data", str(ctx.exception))
        self.assertEqual(tree(self.target), [])

    def test_missing_target_fails(self):
        with self.assertRaises(init.InitError):
            init.run(self.tmp / "missing", [])
        self.assertFalse((self.tmp / "missing").exists())

    def test_target_is_file_fails(self):
        target = self.tmp / "afile"
        target.write_text("x", encoding="utf-8")
        with self.assertRaises(init.InitError):
            init.run(target, [])

    def test_blocked_parent_fails_cleanly(self):
        (self.target / ".claude").write_text("a file, not a directory", encoding="utf-8")
        with self.assertRaises(init.InitError) as ctx:
            init.run(self.target, [])
        self.assertIn(".claude", str(ctx.exception))
        self.assertEqual(tree(self.target), [".claude"])

    def test_invalid_fragment_json_fails_cleanly(self):
        core, stacks = self.make_template({"permissions": {"allow": ["a"]}}, "{not json")
        with self.assertRaises(init.InitError) as ctx:
            init.run(self.target, ["demo"], core_dir=core, stacks_dir=stacks)
        self.assertIn("settings.json", str(ctx.exception))
        self.assertEqual(tree(self.target), [])

    def test_non_object_fragment_fails_cleanly(self):
        core, stacks = self.make_template({"permissions": {"allow": ["a"]}}, "[1, 2]")
        with self.assertRaises(init.InitError):
            init.run(self.target, ["demo"], core_dir=core, stacks_dir=stacks)
        self.assertEqual(tree(self.target), [])

    def test_two_modules_providing_the_same_file_fails_cleanly(self):
        core, stacks = self.make_template({"permissions": {"allow": ["a"]}}, "{}")
        for name, text in (("demo", "one\n"), ("other", "two\n")):
            (stacks / name / "files").mkdir(parents=True, exist_ok=True)
            (stacks / name / "files/shared.txt").write_text(text, encoding="utf-8")
        with self.assertRaises(init.InitError) as ctx:
            init.run(self.target, ["demo", "other"], core_dir=core, stacks_dir=stacks)
        self.assertIn("shared.txt", str(ctx.exception))
        self.assertEqual(tree(self.target), [])

    def test_merge_conflict_fails_cleanly(self):
        core, stacks = self.make_template({"model": "x"}, json.dumps({"model": "y"}))
        with self.assertRaises(init.InitError):
            init.run(self.target, ["demo"], core_dir=core, stacks_dir=stacks)
        self.assertEqual(tree(self.target), [])


class UpdateTest(TempDirCase):
    def test_update_replaces_managed_files(self):
        init.run(self.target, ["web"])
        for rel in ("CLAUDE.md", ".claude/rules/workflow.md", ".claude/rules/web.md"):
            (self.target / rel).write_text("stale\n", encoding="utf-8")
        result = init.run(self.target, ["web"], update=True)
        self.assertEqual(read(self.target / "CLAUDE.md"), read(ROOT / "core/CLAUDE.md"))
        self.assertEqual(
            read(self.target / ".claude/rules/workflow.md"), read(ROOT / "core/.claude/rules/workflow.md")
        )
        self.assertEqual(read(self.target / ".claude/rules/web.md"), read(ROOT / "stacks/web/rules/web.md"))
        self.assertEqual(
            sorted(result.replaced), [".claude/rules/web.md", ".claude/rules/workflow.md", "CLAUDE.md"]
        )
        self.assertEqual(result.written, [])

    def test_update_reports_unchanged_files_as_skipped(self):
        init.run(self.target, [])
        result = init.run(self.target, [], update=True)
        self.assertEqual(result.replaced, [])
        self.assertIn("CLAUDE.md", result.skipped)

    def test_update_keeps_project_files(self):
        init.run(self.target, ["web"])
        (self.target / "PROJECT.md").write_text("my project\n", encoding="utf-8")
        (self.target / ".claude/settings.json").write_text('{"mine": true}\n', encoding="utf-8")
        result = init.run(self.target, ["web"], update=True)
        self.assertEqual(read(self.target / "PROJECT.md"), "my project\n")
        self.assertEqual(read(self.target / ".claude/settings.json"), '{"mine": true}\n')
        self.assertNotIn("PROJECT.md", result.replaced + result.written + result.skipped)
        self.assertIsNone(result.pending_settings)

    def test_update_keeps_foreign_rules(self):
        init.run(self.target, [])
        (self.target / ".claude/rules/custom.md").write_text("custom\n", encoding="utf-8")
        init.run(self.target, [], update=True)
        self.assertEqual(read(self.target / ".claude/rules/custom.md"), "custom\n")

    def test_update_replaces_template_skills_and_agents(self):
        init.run(self.target, [])
        managed = [".claude/skills/commit/SKILL.md", ".claude/agents/spec-checker.md"]
        for rel in managed:
            (self.target / rel).write_text("stale\n", encoding="utf-8")
        result = init.run(self.target, [], update=True)
        for rel in managed:
            self.assertEqual(read(self.target / rel), read(ROOT / "core" / rel), rel)
        self.assertEqual(sorted(result.replaced), sorted(managed))

    def test_update_replaces_runner_but_keeps_project_checks(self):
        init.run(self.target, [])
        (self.target / ".claude/hooks/run-stop-checks.sh").write_text("stale\n", encoding="utf-8")
        (self.target / ".claude/stop-checks.sh").write_text("npm test\n", encoding="utf-8")
        result = init.run(self.target, [], update=True)
        self.assertEqual(result.replaced, [".claude/hooks/run-stop-checks.sh"])
        self.assertEqual(read(self.target / ".claude/stop-checks.sh"), "npm test\n")

    def test_update_keeps_foreign_skills_and_agents(self):
        init.run(self.target, [])
        foreign = [".claude/skills/mine/SKILL.md", ".claude/agents/mine.md"]
        for rel in foreign:
            (self.target / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.target / rel).write_text("mine\n", encoding="utf-8")
        init.run(self.target, [], update=True)
        for rel in foreign:
            self.assertEqual(read(self.target / rel), "mine\n", rel)

    def test_update_without_stacks_leaves_stack_rules(self):
        init.run(self.target, ["web"])
        (self.target / ".claude/rules/web.md").write_text("edited\n", encoding="utf-8")
        init.run(self.target, [], update=True)
        self.assertEqual(read(self.target / ".claude/rules/web.md"), "edited\n")

    def test_update_on_fresh_project(self):
        result = init.run(self.target, [], update=True)
        managed = sorted(rel for rel in CORE_FILES if rel == "CLAUDE.md" or rel.startswith(".claude/"))
        managed.remove(".claude/settings.json")
        managed.remove(".claude/stop-checks.sh")
        self.assertEqual(tree(self.target), managed)
        self.assertEqual(sorted(result.written), managed)

    def test_update_dry_run(self):
        init.run(self.target, [])
        (self.target / "CLAUDE.md").write_text("stale\n", encoding="utf-8")
        result = init.run(self.target, [], update=True, dry_run=True)
        self.assertEqual(read(self.target / "CLAUDE.md"), "stale\n")
        self.assertEqual(result.replaced, ["CLAUDE.md"])

    def test_update_refuses_directory_in_place_of_file(self):
        (self.target / "CLAUDE.md").mkdir()
        with self.assertRaises(init.InitError):
            init.run(self.target, [], update=True)
        self.assertEqual(tree(self.target), [])

    def test_main_update(self):
        init.run(self.target, [])
        (self.target / "CLAUDE.md").write_text("stale\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = init.main([str(self.target), "--update"])
        self.assertEqual(code, 0)
        self.assertIn("교체: CLAUDE.md", out.getvalue())
        self.assertEqual(read(self.target / "CLAUDE.md"), read(ROOT / "core/CLAUDE.md"))


class MainTest(TempDirCase):
    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = init.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_main_success(self):
        code, out, _ = self.call(str(self.target), "--stacks", "web, backend")
        self.assertEqual(code, 0)
        self.assertIn("CLAUDE.md", out)
        self.assertTrue((self.target / ".claude/rules/backend.md").is_file())

    def test_main_unknown_stack(self):
        code, _, err = self.call(str(self.target), "--stacks", "nope")
        self.assertEqual(code, 1)
        self.assertIn("nope", err)
        self.assertEqual(tree(self.target), [])

    def test_main_dry_run(self):
        code, out, _ = self.call(str(self.target), "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("dry-run", out)
        self.assertEqual(tree(self.target), [])

    def test_main_prints_pending_settings(self):
        (self.target / ".claude").mkdir()
        (self.target / ".claude/settings.json").write_text("{}\n", encoding="utf-8")
        code, out, _ = self.call(str(self.target), "--stacks", "web")
        self.assertEqual(code, 0)
        self.assertIn("Bash(npm test:*)", out)


if __name__ == "__main__":
    unittest.main()

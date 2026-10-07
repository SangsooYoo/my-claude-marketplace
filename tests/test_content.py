"""Format checks for the template content under core/ and stacks/."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
STACKS = ROOT / "stacks"

CORE_RULES = ["workflow", "spec-driven", "spec-structure", "tdd", "scope", "git", "communication"]
SCOPED_CORE_RULES = ["design-fidelity"]
STACK_NAMES = ["backend", "github-ci", "mobile", "python-data", "web"]
STACKS_WITHOUT_RULES = ["github-ci"]


class CoreContentTest(unittest.TestCase):
    def test_core_files_exist(self):
        expected = ["CLAUDE.md", "PROJECT.md", ".claude/settings.json"]
        expected += ["docs/specs/_templates/feature.md", "docs/specs/_templates/screen.md"]
        expected += ["docs/specs/_templates/change.md", ".claude/hooks/check-spec-ids.py"]
        expected += [".claude/hooks/guard-commands.py", ".claude/hooks/check-secrets.py"]
        expected += [f".claude/rules/{name}.md" for name in CORE_RULES]
        for rel in expected:
            self.assertTrue((CORE / rel).is_file(), rel)

    def test_no_unexpected_core_rules(self):
        found = sorted(p.stem for p in (CORE / ".claude/rules").glob("*.md"))
        self.assertEqual(found, sorted(CORE_RULES + SCOPED_CORE_RULES))

    def test_scoped_core_rules_have_paths(self):
        for name in SCOPED_CORE_RULES:
            lines = (CORE / f".claude/rules/{name}.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[:2], ["---", "paths:"], name)
            self.assertIn("---", lines[2:], name)

    def test_claude_md_imports_project(self):
        lines = (CORE / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("@PROJECT.md", lines)

    def test_core_settings_valid(self):
        settings = json.loads((CORE / ".claude/settings.json").read_text(encoding="utf-8"))
        stop = settings["hooks"]["Stop"]
        self.assertEqual(sorted(settings["hooks"]), ["PreToolUse", "Stop"])
        guard = settings["hooks"]["PreToolUse"]
        self.assertEqual([entry["matcher"] for entry in guard], ["Bash"])
        self.assertIn(".claude/hooks/guard-commands.py", guard[0]["hooks"][0]["command"])
        deny = settings["permissions"]["deny"]
        self.assertIn("Read(./**/.env)", deny)
        self.assertIn("Read(./**/.env.*)", deny)
        self.assertFalse([rule for rule in deny if rule.startswith("Bash(rm")], "rm -rf is handled by the guard hook")
        self.assertEqual(len(stop), 1)
        command = stop[0]["hooks"][0]
        self.assertEqual(command["type"], "command")
        self.assertIn(".claude/hooks/run-stop-checks.sh", command["command"])
        self.assertEqual(command["timeout"], 120)
        self.assertTrue((CORE / ".claude/hooks/run-stop-checks.sh").is_file())
        for key in ("allow", "ask", "deny"):
            self.assertIsInstance(settings["permissions"][key], list, key)
            self.assertTrue(settings["permissions"][key], key)

    def test_core_rules_always_load(self):
        for name in CORE_RULES:
            text = (CORE / f".claude/rules/{name}.md").read_text(encoding="utf-8")
            self.assertFalse(text.startswith("---"), name)

    def test_core_rules_length(self):
        for name in CORE_RULES + SCOPED_CORE_RULES:
            text = (CORE / f".claude/rules/{name}.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 40, name)

    def test_project_template_sections(self):
        text = (CORE / "PROJECT.md").read_text(encoding="utf-8")
        for heading in ("## 개요", "## 명령어", "## 구조", "## 규약", "## 디자인 왕복", "## 주의사항"):
            self.assertIn(heading, text.splitlines(), heading)


class SpecTemplateTest(unittest.TestCase):
    TEMPLATES = CORE / "docs/specs/_templates"

    def test_feature_template_sections(self):
        lines = (self.TEMPLATES / "feature.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("## 규칙", lines)
        self.assertIn("## 변경 이력", lines)
        self.assertLess(lines.index("## 규칙"), lines.index("## 변경 이력"))
        self.assertIn("## 설명", lines)
        self.assertIn("## 수용 기준", lines)
        self.assertFalse(any(line.startswith("상태:") for line in lines))
        self.assertTrue(any(line.startswith("- [ ] ") for line in lines))
        self.assertTrue(any(line.startswith("ID 접두사:") for line in lines))

    def test_change_template_lists_every_step_in_order(self):
        text = (CORE / "docs/specs/_templates/change.md").read_text(encoding="utf-8")
        steps = ["1. 사양", "2. 리뷰", "3. 문서 정리", "4. 디자인", "4-1. 올리기", "4-2. 디자인 작업",
                 "4-3. 내려받기", "5. 구현", "6. 검증", "7. 문서 상태", "8. 커밋 정리"]
        positions = [text.find(f"- [ ] {step}") for step in steps]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))
        for heading in ("## 리뷰 의견과 결정", "## 구현 체크리스트", "## 디자인 수정 요청", "## 검증 결과"):
            self.assertIn(heading, text.splitlines(), heading)

    def test_screen_template_has_no_rules(self):
        lines = (self.TEMPLATES / "screen.md").read_text(encoding="utf-8").splitlines()
        self.assertNotIn("## 규칙", lines)
        self.assertIn("## 이 화면이 따르는 기능 사양", lines)
        self.assertIn("## 디자인 반영 대기", lines)


class StackContentTest(unittest.TestCase):
    def test_expected_stacks(self):
        found = sorted(p.name for p in STACKS.iterdir() if p.is_dir())
        self.assertEqual(found, STACK_NAMES)

    def test_stack_rule_named_after_stack(self):
        for name in STACK_NAMES:
            expected = name not in STACKS_WITHOUT_RULES
            self.assertEqual((STACKS / name / "rules" / f"{name}.md").is_file(), expected, name)

    def test_github_ci_module_files(self):
        files = STACKS / "github-ci/files"
        found = sorted(p.relative_to(files).as_posix() for p in files.rglob("*") if p.is_file())
        self.assertEqual(found, [
            ".github/workflows/ci.yml",
            "scripts/ci/backend.sh",
            "scripts/ci/changed.sh",
            "scripts/ci/schema.sh",
            "scripts/ci/specs.sh",
            "scripts/ci/web.sh",
        ])
        workflow = (files / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        for needle in ("pull_request:", "workflow_dispatch:", "cancel-in-progress", "draft == false",
                       "timeout-minutes", "ubuntu-latest", "scripts/ci/changed.sh", "contents: read"):
            self.assertIn(needle, workflow, needle)
        self.assertNotIn("macos", workflow)
        self.assertNotIn("push:", workflow)

    def test_stack_rules_have_paths(self):
        rules = sorted(STACKS.glob("*/rules/*.md"))
        self.assertTrue(rules)
        for rule in rules:
            lines = rule.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[:2], ["---", "paths:"], rule)
            self.assertIn("---", lines[2:], rule)
            self.assertTrue(lines[2].startswith('  - "'), rule)

    def test_stack_settings_valid(self):
        fragments = sorted(STACKS.glob("*/settings.json"))
        self.assertTrue(fragments)
        for fragment in fragments:
            settings = json.loads(fragment.read_text(encoding="utf-8"))
            self.assertEqual(list(settings), ["permissions"], fragment)
            self.assertEqual(list(settings["permissions"]), ["allow"], fragment)
            self.assertTrue(settings["permissions"]["allow"], fragment)

    def test_stack_sections_start_with_heading(self):
        sections = sorted(STACKS.glob("*/PROJECT.section.md"))
        self.assertEqual(len(sections), len(STACK_NAMES))
        for section in sections:
            self.assertTrue(section.read_text(encoding="utf-8").startswith("## "), section)


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise AssertionError(f"{path} does not start with frontmatter")
    fields = {}
    for line in lines[1 : lines.index("---", 1)]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


class SkillContentTest(unittest.TestCase):
    SKILLS = ["change", "commit", "pr", "project-setup", "wrap-up"]
    USER_ONLY = ["commit", "pr"]

    def test_expected_skills(self):
        found = sorted(p.name for p in (CORE / ".claude/skills").iterdir() if p.is_dir())
        self.assertEqual(found, self.SKILLS)

    def test_skill_frontmatter(self):
        for name in self.SKILLS:
            fields = frontmatter(CORE / ".claude/skills" / name / "SKILL.md")
            self.assertEqual(fields.get("name"), name)
            self.assertTrue(fields.get("description"), name)

    def test_commit_and_pr_are_user_invoked_only(self):
        for name in self.SKILLS:
            fields = frontmatter(CORE / ".claude/skills" / name / "SKILL.md")
            expected = "true" if name in self.USER_ONLY else None
            self.assertEqual(fields.get("disable-model-invocation"), expected, name)


class AgentContentTest(unittest.TestCase):
    def test_expected_agents(self):
        found = sorted(p.name for p in (CORE / ".claude/agents").iterdir())
        self.assertEqual(found, ["design-checker.md", "spec-checker.md", "spec-reviewer.md"])

    def test_design_checker_reports_an_overall_verdict(self):
        text = (CORE / ".claude/agents/design-checker.md").read_text(encoding="utf-8")
        for verdict in ("일치", "차이 있음", "판단 불가"):
            self.assertIn(f"**{verdict}**", text, verdict)
        self.assertIn("전체 판정: ", text)

    def test_spec_reviewer_cannot_edit_or_run(self):
        fields = frontmatter(CORE / ".claude/agents/spec-reviewer.md")
        self.assertEqual(fields.get("name"), "spec-reviewer")
        self.assertTrue(fields.get("description"))
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Glob", "Grep", "Read"])

    def test_design_checker_is_read_only(self):
        fields = frontmatter(CORE / ".claude/agents/design-checker.md")
        self.assertEqual(fields.get("name"), "design-checker")
        self.assertTrue(fields.get("description"))
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Bash", "Glob", "Grep", "Read"])

    def test_spec_checker_is_read_only(self):
        fields = frontmatter(CORE / ".claude/agents/spec-checker.md")
        self.assertEqual(fields.get("name"), "spec-checker")
        self.assertTrue(fields.get("description"))
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Bash", "Glob", "Grep", "Read"])


if __name__ == "__main__":
    unittest.main()

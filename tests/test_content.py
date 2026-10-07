"""Format checks for the template content under core/ and stacks/."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
STACKS = ROOT / "stacks"

CORE_RULES = ["workflow", "spec-driven", "tdd", "scope", "git", "communication"]
STACK_NAMES = ["backend", "mobile", "python-data", "web"]


class CoreContentTest(unittest.TestCase):
    def test_core_files_exist(self):
        expected = ["CLAUDE.md", "PROJECT.md", ".claude/settings.json"]
        expected += [f".claude/rules/{name}.md" for name in CORE_RULES]
        for rel in expected:
            self.assertTrue((CORE / rel).is_file(), rel)

    def test_no_unexpected_core_rules(self):
        found = sorted(p.stem for p in (CORE / ".claude/rules").glob("*.md"))
        self.assertEqual(found, sorted(CORE_RULES))

    def test_claude_md_imports_project(self):
        lines = (CORE / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("@PROJECT.md", lines)

    def test_core_settings_valid(self):
        settings = json.loads((CORE / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("hooks", settings)
        for key in ("allow", "ask", "deny"):
            self.assertIsInstance(settings["permissions"][key], list, key)
            self.assertTrue(settings["permissions"][key], key)

    def test_core_rules_always_load(self):
        for name in CORE_RULES:
            text = (CORE / f".claude/rules/{name}.md").read_text(encoding="utf-8")
            self.assertFalse(text.startswith("---"), name)

    def test_core_rules_length(self):
        for name in CORE_RULES:
            text = (CORE / f".claude/rules/{name}.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 40, name)

    def test_project_template_sections(self):
        text = (CORE / "PROJECT.md").read_text(encoding="utf-8")
        for heading in ("## 개요", "## 명령어", "## 구조", "## 규약", "## 주의사항"):
            self.assertIn(heading, text.splitlines(), heading)


class StackContentTest(unittest.TestCase):
    def test_expected_stacks(self):
        found = sorted(p.name for p in STACKS.iterdir() if p.is_dir())
        self.assertEqual(found, STACK_NAMES)

    def test_stack_rule_named_after_stack(self):
        for name in STACK_NAMES:
            self.assertTrue((STACKS / name / "rules" / f"{name}.md").is_file(), name)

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
    SKILLS = ["commit", "pr", "project-setup", "wrap-up"]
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
        self.assertEqual(found, ["spec-checker.md"])

    def test_spec_checker_is_read_only(self):
        fields = frontmatter(CORE / ".claude/agents/spec-checker.md")
        self.assertEqual(fields.get("name"), "spec-checker")
        self.assertTrue(fields.get("description"))
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Bash", "Glob", "Grep", "Read"])


if __name__ == "__main__":
    unittest.main()

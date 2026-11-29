"""Structural checks for the plugins published by the my-claude-marketplace marketplace."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ROOT / "plugins"


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise AssertionError(f"{path} does not start with frontmatter")
    fields = {}
    for line in lines[1 : lines.index("---", 1)]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


class MyAgentSkillTest(unittest.TestCase):
    SKILLS_DIR = PLUGINS / "my-agent/skills"
    # change and wrap-up are moved in a later task; this list grows then.
    SKILLS = ["commit", "pr", "project-setup"]
    USER_ONLY = ["commit", "pr"]

    def test_expected_skills(self):
        found = sorted(p.name for p in self.SKILLS_DIR.iterdir())
        self.assertEqual(found, self.SKILLS)

    def test_skill_frontmatter(self):
        for name in self.SKILLS:
            fields = frontmatter(self.SKILLS_DIR / name / "SKILL.md")
            self.assertEqual(fields.get("name"), name)
            self.assertTrue(fields.get("description"), name)

    def test_commit_and_pr_are_user_invoked_only(self):
        for name in self.SKILLS:
            fields = frontmatter(self.SKILLS_DIR / name / "SKILL.md")
            expected = "true" if name in self.USER_ONLY else None
            self.assertEqual(fields.get("disable-model-invocation"), expected, name)

    def test_no_unprefixed_invocation_names(self):
        bad = ["`/change`", "`/commit`", "`/pr`", "`/project-setup`", "`/wrap-up`",
               "`spec-reviewer`", "`spec-checker`", "`design-checker`"]
        for path in self.SKILLS_DIR.rglob("SKILL.md"):
            text = path.read_text(encoding="utf-8")
            for needle in bad:
                self.assertNotIn(needle, text, f"{path}: {needle}")


class MyAgentDesignTest(unittest.TestCase):
    ROOT_DIR = PLUGINS / "my-agent-design"

    def test_design_fidelity_skill_frontmatter(self):
        fields = frontmatter(self.ROOT_DIR / "skills/design-fidelity/SKILL.md")
        self.assertEqual(fields.get("name"), "design-fidelity")
        self.assertTrue(fields.get("description"))

    def test_design_checker_reports_an_overall_verdict(self):
        text = (self.ROOT_DIR / "agents/design-checker.md").read_text(encoding="utf-8")
        for verdict in ("일치", "차이 있음", "판단 불가"):
            self.assertIn(f"**{verdict}**", text, verdict)
        self.assertIn("전체 판정: ", text)

    def test_design_checker_is_read_only(self):
        fields = frontmatter(self.ROOT_DIR / "agents/design-checker.md")
        self.assertEqual(fields.get("name"), "design-checker")
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Bash", "Glob", "Grep", "Read"])


class MyAgentAgentTest(unittest.TestCase):
    AGENTS_DIR = PLUGINS / "my-agent/agents"

    def test_expected_agents(self):
        found = sorted(p.name for p in self.AGENTS_DIR.iterdir())
        self.assertEqual(found, ["spec-checker.md", "spec-reviewer.md"])

    def test_spec_reviewer_cannot_edit_or_run(self):
        fields = frontmatter(self.AGENTS_DIR / "spec-reviewer.md")
        self.assertEqual(fields.get("name"), "spec-reviewer")
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Glob", "Grep", "Read"])

    def test_spec_checker_is_read_only(self):
        fields = frontmatter(self.AGENTS_DIR / "spec-checker.md")
        self.assertEqual(fields.get("name"), "spec-checker")
        tools = [tool.strip() for tool in fields["tools"].split(",")]
        self.assertEqual(sorted(tools), ["Bash", "Glob", "Grep", "Read"])


if __name__ == "__main__":
    unittest.main()

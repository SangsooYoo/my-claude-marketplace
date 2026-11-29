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
    SKILLS = ["change", "commit", "pr", "project-setup", "wrap-up"]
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


class NoUnprefixedNamesTest(unittest.TestCase):
    BAD = ["`/change`", "`/commit`", "`/pr`", "`/project-setup`", "`/wrap-up`",
           "`spec-reviewer`", "`spec-checker`", "`design-checker`"]
    FILES = [
        ROOT / "core/CLAUDE.md",
        ROOT / "core/.claude/rules/workflow.md",
        ROOT / "core/.claude/rules/spec-driven.md",
        ROOT / "core/.claude/rules/spec-structure.md",
    ]

    def test_no_bad_names_in_core_docs(self):
        for path in self.FILES:
            text = path.read_text(encoding="utf-8")
            for needle in self.BAD:
                self.assertNotIn(needle, text, f"{path}: {needle}")


class MarketplaceTest(unittest.TestCase):
    PLUGIN_NAMES = [
        "my-agent", "my-agent-design", "my-agent-web",
        "my-agent-backend", "my-agent-mobile", "my-agent-python-data",
    ]

    def test_marketplace_lists_every_plugin(self):
        manifest = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "my-claude-marketplace")
        names = sorted(p["name"] for p in manifest["plugins"])
        self.assertEqual(names, sorted(self.PLUGIN_NAMES))
        for entry in manifest["plugins"]:
            self.assertEqual(entry["source"], f"./plugins/{entry['name']}")

    def test_every_plugin_source_exists(self):
        for name in self.PLUGIN_NAMES:
            self.assertTrue((PLUGINS / name / ".claude-plugin/plugin.json").is_file(), name)

    def test_no_plugin_declares_a_version(self):
        for name in self.PLUGIN_NAMES:
            manifest = json.loads((PLUGINS / name / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertNotIn("version", manifest, name)


class StackPluginTest(unittest.TestCase):
    STACKS = ["web", "backend", "mobile", "python-data"]

    def test_plugin_json_and_skill_exist(self):
        for name in self.STACKS:
            plugin_dir = PLUGINS / f"my-agent-{name}"
            manifest = json.loads((plugin_dir / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], f"my-agent-{name}")
            self.assertNotIn("version", manifest)
            fields = frontmatter(plugin_dir / f"skills/{name}/SKILL.md")
            self.assertEqual(fields.get("name"), name)
            self.assertTrue(fields.get("description"), name)


class DesignRoundtripTest(unittest.TestCase):
    PATH = PLUGINS / "my-agent-design/skills/design-roundtrip/SKILL.md"

    def test_frontmatter(self):
        fields = frontmatter(self.PATH)
        self.assertEqual(fields.get("name"), "design-roundtrip")
        self.assertTrue(fields.get("description"))

    def test_covers_the_three_substeps(self):
        text = self.PATH.read_text(encoding="utf-8")
        for heading in ("올리기", "디자인 작업", "내려받기"):
            self.assertIn(heading, text, heading)


class ChangeSkillDesignFallbackTest(unittest.TestCase):
    def test_mentions_skipping_without_the_design_plugin(self):
        text = (PLUGINS / "my-agent/skills/change/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("디자인 플러그인", text)
        self.assertIn("건너뜀", text)


class WrapUpDesignFallbackTest(unittest.TestCase):
    def test_mentions_skipping_without_the_design_plugin(self):
        text = (PLUGINS / "my-agent/skills/wrap-up/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("my-agent-design", text)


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

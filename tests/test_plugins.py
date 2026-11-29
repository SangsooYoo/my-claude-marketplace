"""Structural checks for the plugins published by the my-claude-marketplace marketplace."""
import json
import re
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
    """Scans every shipped .md/.sh file under core/ and plugins/, not a fixed file list,
    and doesn't depend on backticks around the name (a plain-prose mention is just as broken)."""

    # "project-setup" must precede "pr" in this list: regex alternation tries alternatives
    # left to right and takes the first match, so "pr" would otherwise shadow it.
    SLASH_NAMES = ["project-setup", "wrap-up", "change", "commit", "pr"]
    BARE_NAMES = ["spec-reviewer", "spec-checker", "design-checker", "design-roundtrip", "design-fidelity"]
    SCAN_DIRS = [ROOT / "core", PLUGINS]
    SCAN_SUFFIXES = {".md", ".sh"}

    @classmethod
    def _scanned_files(cls):
        for base in cls.SCAN_DIRS:
            for path in sorted(base.rglob("*")):
                if path.is_file() and path.suffix in cls.SCAN_SUFFIXES:
                    yield path

    def test_no_unprefixed_slash_names(self):
        # No trailing \b: Korean particles often attach directly to an English word with no
        # space ("/wrap-up를"), and Python's Unicode-aware \b treats Hangul as a word
        # character, so a trailing \b would silently fail to match right there.
        pattern = re.compile(
            r"/(" + "|".join(re.escape(n) for n in self.SLASH_NAMES) + r")(?![a-zA-Z0-9_-])(?!\.md)"
        )
        for path in self._scanned_files():
            text = path.read_text(encoding="utf-8")
            for match in pattern.finditer(text):
                prefix = text[max(0, match.start() - 10) : match.start()]
                self.assertIn("my-agent:", prefix, f"{path}: unprefixed /{match.group(1)}")

    def test_no_unprefixed_bare_names(self):
        pattern = re.compile(r"\b(" + "|".join(re.escape(n) for n in self.BARE_NAMES) + r")(?![a-zA-Z0-9_-])")
        for path in self._scanned_files():
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip().startswith("name:"):
                    continue  # the component's own frontmatter self-identification, not a cross-reference
                for match in pattern.finditer(line):
                    prefix = line[max(0, match.start() - 20) : match.start()]
                    self.assertTrue(
                        "my-agent:" in prefix or "my-agent-design:" in prefix,
                        f"{path}:{lineno}: unprefixed {match.group(1)}",
                    )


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


class MyAgentHooksTest(unittest.TestCase):
    HOOKS_DIR = PLUGINS / "my-agent/hooks"

    def test_hooks_json_commands_reference_existing_scripts(self):
        """claude plugin validate only checks that hooks.json parses and the file exists —
        it does not check that a command's ${CLAUDE_PLUGIN_ROOT}-relative path resolves to a
        real file, so a renamed or typo'd script would pass validation and fail silently at
        runtime instead (the Stop hook would exit 127, a non-blocking error)."""
        manifest = json.loads((self.HOOKS_DIR / "hooks.json").read_text(encoding="utf-8"))
        found_any = False
        for entries in manifest["hooks"].values():
            for entry in entries:
                for hook in entry["hooks"]:
                    command = hook["command"]
                    for match in re.finditer(r'"\$\{CLAUDE_PLUGIN_ROOT\}(/hooks/[^"\s]+)"', command):
                        found_any = True
                        rel = match.group(1).lstrip("/")
                        self.assertTrue(
                            (PLUGINS / "my-agent" / rel).is_file(), f"{command}: missing {rel}"
                        )
        self.assertTrue(found_any, "no ${CLAUDE_PLUGIN_ROOT}/hooks/... reference found to check")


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

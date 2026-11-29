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

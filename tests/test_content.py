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


if __name__ == "__main__":
    unittest.main()

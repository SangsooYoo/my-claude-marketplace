"""Behaviour tests for the spec ID checker shipped with the template."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PLUGIN_ROOT.parent.parent
CHECKER = PLUGIN_ROOT / "hooks/check-spec-ids.py"

LOGIN = """# 로그인

ID 접두사: 페스타온-방문자-로그인

## 규칙

- **페스타온-방문자-로그인-이메일로그인**: 이메일과 비밀번호로 로그인한다.
- **페스타온-방문자-로그인-로그인에러**: 비밀번호가 틀리면 오류 문구를 보여준다.

## 수용 기준

- [ ] 페스타온-방문자-로그인-이메일로그인: 올바른 계정으로 로그인하면 홈으로 이동한다.
- [x] 페스타온-방문자-로그인-로그인에러: 틀린 비밀번호를 넣으면 오류 문구가 보인다.
- [ ] 페스타온-방문자-로그인-로그인에러: 오류 뒤에도 입력한 이메일이 남아 있다.

## 변경 이력

- 2026-10-07 신설
"""


class SpecIdCheckerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.features = self.project / "docs/specs/features"

    def write(self, name, text):
        path = self.features / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self):
        return subprocess.run([sys.executable, str(CHECKER)], cwd=self.project, capture_output=True, text=True)

    def test_no_specs_directory_passes(self):
        self.assertEqual(self.check().returncode, 0)

    def test_valid_spec_passes(self):
        self.write("로그인.md", LOGIN)
        done = self.check()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_nested_directories_are_checked(self):
        self.write("방문자/로그인.md", LOGIN.replace("- [x] 페스타온-방문자-로그인-로그인에러", "- [x] 페스타온-방문자-로그인-없는규칙"))
        self.assertEqual(self.check().returncode, 1)

    def test_rule_outside_prefix_fails(self):
        self.write("로그인.md", LOGIN.replace("**페스타온-방문자-로그인-이메일로그인**", "**페스타온-스태프-이메일로그인**"))
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("페스타온-스태프-이메일로그인", done.stdout)
        self.assertIn("로그인.md:7", done.stdout)

    def test_missing_prefix_line_fails(self):
        self.write("로그인.md", LOGIN.replace("ID 접두사: 페스타온-방문자-로그인\n", ""))
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("ID 접두사", done.stdout)

    def test_duplicate_id_across_files_fails(self):
        self.write("로그인.md", LOGIN)
        self.write("로그인2.md", LOGIN)
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("로그인.md", done.stdout)
        self.assertIn("로그인2.md", done.stdout)

    def test_rule_without_criterion_fails(self):
        self.write("로그인.md", LOGIN.replace("- [ ] 페스타온-방문자-로그인-이메일로그인: 올바른 계정으로 로그인하면 홈으로 이동한다.\n", ""))
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("페스타온-방문자-로그인-이메일로그인", done.stdout)

    def test_criterion_for_unknown_rule_fails(self):
        self.write("로그인.md", LOGIN + "")
        self.write("결제.md", LOGIN.replace("로그인", "결제").replace("- [ ] 페스타온-방문자-결제-결제에러", "- [ ] 페스타온-방문자-결제-환불"))
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("페스타온-방문자-결제-환불", done.stdout)

    def test_numbered_id_fails(self):
        self.write("로그인.md", LOGIN.replace("페스타온-방문자-로그인-로그인에러", "페스타온-방문자-로그인-R3"))
        done = self.check()
        self.assertEqual(done.returncode, 1)
        self.assertIn("R3", done.stdout)

    def test_rule_line_without_id_fails(self):
        self.write("로그인.md", LOGIN.replace("- **페스타온-방문자-로그인-이메일로그인**: 이메일", "- 이메일"))
        done = self.check()
        self.assertEqual(done.returncode, 1)

    def test_templates_directory_is_ignored(self):
        template = (REPO_ROOT / "core/docs/specs/_templates/feature.md").read_text(encoding="utf-8")
        (self.project / "docs/specs/_templates").mkdir(parents=True)
        (self.project / "docs/specs/_templates/feature.md").write_text(template, encoding="utf-8")
        self.write("로그인.md", LOGIN)
        self.assertEqual(self.check().returncode, 0)

    def test_filled_in_template_passes(self):
        template = (REPO_ROOT / "core/docs/specs/_templates/feature.md").read_text(encoding="utf-8")
        filled = template.replace("<제품>-<영역>-<기능>", "앱-방문자-로그인").replace("<항목>", "이메일로그인")
        self.write("로그인.md", filled)
        done = self.check()
        self.assertEqual(done.returncode, 0, done.stdout + filled)


if __name__ == "__main__":
    unittest.main()

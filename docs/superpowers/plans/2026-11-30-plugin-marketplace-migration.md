# 플러그인 마켓플레이스 이전 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `core/.claude/{skills,agents,hooks}`와 `stacks/*/rules/`를 여섯 개의 Claude Code 플러그인으로 뽑아내고, 저장소 전체를 새 마켓플레이스 전용 저장소 `SangsooYoo/my-claude-marketplace`로 이전한다.

**Architecture:** 저장소 루트의 `.claude-plugin/marketplace.json`이 `plugins/{my-agent,my-agent-design,my-agent-web,my-agent-backend,my-agent-mobile,my-agent-python-data}`를 상대 경로로 가리킨다. `paths:` 조건부 규칙(design-fidelity, 스택 규칙)은 설명 기반 트리거 스킬로 바뀐다. `core/`, `stacks/*/settings.json`, `bin/init.py`는 플러그인이 다룰 수 없는 부분(CLAUDE.md, 규칙, 권한, 프로젝트 전용 파일)을 계속 설치한다.

**Tech Stack:** Python 3.10+ stdlib only (`bin/init.py`, `tests/`), POSIX sh (훅 실행기), `claude` CLI(`plugin validate`)로 수동 검증.

**Spec:** [docs/specs/2026-11-19-plugin-marketplace-design.md](../../specs/2026-11-19-plugin-marketplace-design.md)

## Global Constraints

- `plugin.json`에 `version` 필드를 쓰지 않는다 (결정 8). `claude plugin validate`의 버전/저자 경고는 의도된 것이므로 통과 기준에서 제외한다.
- 호출 이름은 모두 접두어를 쓴다: `/my-agent:<skill>`, `my-agent:<agent>`, `my-agent-design:<skill|agent>`.
- 마켓플레이스/저장소 이름은 `my-claude-marketplace`, GitHub 경로는 `SangsooYoo/my-claude-marketplace`.
- 스택 플러그인 이름은 `my-agent-web`, `my-agent-backend`, `my-agent-mobile`, `my-agent-python-data`.
- 권한(`permissions`)은 여전히 `bin/init.py`가 프로젝트 `settings.json`에 병합한다. 플러그인은 권한을 옮기지 않는다.
- `github-ci` 모듈은 플러그인으로 바꾸지 않는다(결정 9). 건드리지 않는다.
- 기존 설치된 다른 프로젝트의 이전은 다루지 않는다(결정 10). 기존 `SangsooYoo/my-agent` GitHub 저장소 삭제는 다루지 않는다(결정 11) — 사용자가 직접 한다.
- 커밋 메시지는 영어 Conventional Commits, 각 태스크 끝에 한 커밋.

## Review Focus

- **접두어 없는 호출 이름 잔존**: 텍스트를 옮기면서 `/change`, `spec-checker` 같은 옛 이름이 한 곳이라도 남으면 그 스킬/에이전트는 플러그인 환경에서 깨진 참조가 된다 → Task 8에 전체 스캔 테스트로 고정.
- **`enabledPlugins`/`extraKnownMarketplaces` 병합 충돌**: `merge_settings`가 이 두 키를 기존처럼 "다른 값이면 충돌"로 처리하면 core와 스택 모듈을 함께 설치할 수 없다 → Task 6에서 키 단위 병합으로 바꾸고 충돌 케이스를 테스트한다.
- **스택 설치가 더 이상 규칙 파일을 쓰지 않는 것**: `assemble()`이 여전히 `stacks/<name>/rules/*.md`를 복사하려 하면 디렉터리가 없어 조용히 빈 리스트를 돌려주고 넘어가므로, 삭제를 빠뜨려도 테스트가 통과해 버릴 수 있다 → Task 6에서 해당 스택의 `rules/` 디렉터리가 실제로 없는지 asserting.
- **`design-checker`/`design-roundtrip`가 플러그인 없이 호출되는 경로**: `change`와 `wrap-up`이 "플러그인이 없으면 건너뜀"을 프롬프트로만 적어 두고 실제로 그 문구가 빠지면, 디자인 플러그인 없는 프로젝트에서 멈추게 된다 → Task 5에서 두 스킬 본문에 그 문장이 들어 있는지 테스트로 확인.
- **저장소 이전 중 커밋 이력 손실**: 새 원격에 푸시할 때 `--force`나 얕은 클론을 쓰면 이력이 깎인다 → Task 9에서 이전 전후 `git log --oneline | wc -l`을 직접 비교.

---

## File Structure

```
.claude-plugin/marketplace.json
plugins/
├── my-agent/
│   ├── .claude-plugin/plugin.json
│   ├── skills/{change,commit,pr,project-setup,wrap-up}/SKILL.md
│   ├── agents/{spec-reviewer,spec-checker}.md
│   └── hooks/{hooks.json,guard-commands.py,check-secrets.py,check-spec-ids.py,run-stop-checks.sh}
├── my-agent-design/
│   ├── .claude-plugin/plugin.json
│   ├── skills/{design-fidelity,design-roundtrip}/SKILL.md
│   └── agents/design-checker.md
├── my-agent-web/.claude-plugin/plugin.json, skills/web/SKILL.md
├── my-agent-backend/.claude-plugin/plugin.json, skills/backend/SKILL.md
├── my-agent-mobile/.claude-plugin/plugin.json, skills/mobile/SKILL.md
└── my-agent-python-data/.claude-plugin/plugin.json, skills/python-data/SKILL.md
core/.claude/            # skills, agents, hooks 디렉터리 없음. rules, settings.json, stop-checks.sh만 남음
stacks/<스택>/settings.json  # permissions + enabledPlugins. rules/ 디렉터리 없음
tests/test_plugins.py   # 신설: 플러그인 매니페스트와 스킬/에이전트 형식 검사
```

---

### Task 1: my-agent 플러그인 — 훅 이동 + 매니페스트

**Files:**
- Create: `plugins/my-agent/hooks/hooks.json`
- Create (move, 내용 동일): `plugins/my-agent/hooks/guard-commands.py`, `plugins/my-agent/hooks/check-secrets.py`, `plugins/my-agent/hooks/check-spec-ids.py`, `plugins/my-agent/hooks/run-stop-checks.sh`
- Create: `plugins/my-agent/.claude-plugin/plugin.json`
- Modify: `tests/test_hooks.py` (`RUNNER`, `DEFAULT_CHECKS` 경로), `tests/test_guards.py` (`GUARD`, `SECRETS` 경로), `tests/test_spec_ids.py` (`CHECKER` 경로)
- Delete: `core/.claude/hooks/` 전체

**Interfaces:**
- Produces: `plugins/my-agent/hooks/hooks.json`가 `${CLAUDE_PLUGIN_ROOT}/hooks/guard-commands.py`와 `${CLAUDE_PLUGIN_ROOT}/hooks/run-stop-checks.sh`를 가리킨다. 이후 태스크는 이 두 경로 문자열을 그대로 쓴다.

- [ ] **Step 1: 테스트 파일의 경로 상수를 새 위치로 바꾼다**

`tests/test_hooks.py`:
```python
RUNNER = ROOT / "plugins/my-agent/hooks/run-stop-checks.sh"
DEFAULT_CHECKS = ROOT / "core/.claude/stop-checks.sh"  # 변경 없음: 프로젝트 소유 파일
```
`test_default_checks_catch_a_secret`의 `ROOT / "core/.claude/hooks"`도 `ROOT / "plugins/my-agent/hooks"`로 바꾼다.

`tests/test_guards.py`:
```python
GUARD = ROOT / "plugins/my-agent/hooks/guard-commands.py"
SECRETS = ROOT / "plugins/my-agent/hooks/check-secrets.py"
```

`tests/test_spec_ids.py`:
```python
CHECKER = ROOT / "plugins/my-agent/hooks/check-spec-ids.py"
```

- [ ] **Step 2: 테스트가 새 경로가 없어 실패하는지 확인한다**

Run: `python3 -m unittest tests.test_hooks tests.test_guards tests.test_spec_ids -v`
Expected: FAIL (FileNotFoundError 또는 `[Errno 2]`, 새 경로의 파일이 없음)

- [ ] **Step 3: 훅 파일을 옮긴다 (내용 변경 없음)**

```bash
mkdir -p plugins/my-agent/hooks
git mv core/.claude/hooks/guard-commands.py plugins/my-agent/hooks/guard-commands.py
git mv core/.claude/hooks/check-secrets.py plugins/my-agent/hooks/check-secrets.py
git mv core/.claude/hooks/check-spec-ids.py plugins/my-agent/hooks/check-spec-ids.py
git mv core/.claude/hooks/run-stop-checks.sh plugins/my-agent/hooks/run-stop-checks.sh
```

- [ ] **Step 4: `plugins/my-agent/hooks/hooks.json`를 만든다**

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "command -v python3 >/dev/null 2>&1 || exit 0; exec python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/guard-commands.py\"",
            "timeout": 10
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "sh \"${CLAUDE_PLUGIN_ROOT}/hooks/run-stop-checks.sh\"",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 5: `plugins/my-agent/.claude-plugin/plugin.json`를 만든다**

```json
{
  "name": "my-agent",
  "description": "사양 변경부터 커밋 정리까지의 공통 작업 절차 스킬, 스펙 검토/대조 에이전트, 위험한 명령 확인과 종료 검사 훅.",
  "hooks": "./hooks/hooks.json"
}
```

- [ ] **Step 6: 테스트가 통과하는지 확인한다**

Run: `python3 -m unittest tests.test_hooks tests.test_guards tests.test_spec_ids -v`
Expected: PASS (기존 테스트 전부, 경로만 바뀜)

- [ ] **Step 7: 커밋**

```bash
git add plugins/my-agent/hooks plugins/my-agent/.claude-plugin tests/test_hooks.py tests/test_guards.py tests/test_spec_ids.py
git commit -m "feat: move hooks into the my-agent plugin"
```

---

### Task 2: my-agent 플러그인 — 에이전트 이동

**Files:**
- Create (move): `plugins/my-agent/agents/spec-reviewer.md`, `plugins/my-agent/agents/spec-checker.md`
- Create: `tests/test_plugins.py`
- Delete: `core/.claude/agents/spec-reviewer.md`, `core/.claude/agents/spec-checker.md`

**Interfaces:**
- Consumes: 없음 (내용 변경 없이 위치만 이동, 두 파일 모두 다른 스킬/에이전트 이름을 참조하지 않는다는 것을 Task 준비 중 grep으로 확인함).
- Produces: `tests/test_plugins.py`의 `frontmatter(path)` 헬퍼와 `PLUGINS_ROOT = ROOT / "plugins"` 상수. 이후 태스크가 같은 헬퍼를 재사용한다.

- [ ] **Step 1: `tests/test_plugins.py`를 만들고 실패하는 테스트를 쓴다**

```python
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
```

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: FAIL (`plugins/my-agent/agents` 디렉터리 없음)

- [ ] **Step 3: 에이전트를 옮긴다**

```bash
mkdir -p plugins/my-agent/agents
git mv core/.claude/agents/spec-reviewer.md plugins/my-agent/agents/spec-reviewer.md
git mv core/.claude/agents/spec-checker.md plugins/my-agent/agents/spec-checker.md
```

- [ ] **Step 4: 통과를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: PASS

- [ ] **Step 5: `tests/test_content.py`의 `AgentContentTest`에서 옮겨간 에이전트 검사를 지운다**

`test_expected_agents`를 `["design-checker.md"]`를 기대하지 않도록(디자인 에이전트는 Task 4에서 옮김) 우선 지우고, `test_spec_reviewer_cannot_edit_or_run`과 `test_spec_checker_is_read_only`를 삭제한다. `test_design_checker_*` 세 개는 Task 4까지 그대로 둔다(아직 `core/.claude/agents/design-checker.md`가 있음).

Run: `python3 -m unittest tests.test_content -v`
Expected: PASS (design-checker 관련 테스트만 남아 통과)

- [ ] **Step 6: 커밋**

```bash
git add plugins/my-agent/agents tests/test_plugins.py tests/test_content.py
git commit -m "feat: move spec agents into the my-agent plugin"
```

---

### Task 3: my-agent 플러그인 — 단순 스킬 이동 (commit, pr, project-setup)

**Files:**
- Create (move + 수정): `plugins/my-agent/skills/commit/SKILL.md`, `plugins/my-agent/skills/pr/SKILL.md`
- Create (move, 수정 없음): `plugins/my-agent/skills/project-setup/SKILL.md`
- Modify: `tests/test_plugins.py`
- Delete: `core/.claude/skills/commit/`, `core/.claude/skills/pr/`, `core/.claude/skills/project-setup/`

**Interfaces:**
- Produces: `/my-agent:commit`, `/my-agent:pr`, `/my-agent:project-setup` 호출 이름. Task 5가 `/my-agent:commit`을 참조한다.

- [ ] **Step 1: `tests/test_plugins.py`에 실패하는 스킬 테스트를 추가한다**

```python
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
        bad = {"`/change`", "`/commit`", "`/pr`", "`/project-setup`", "`/wrap-up`",
               "`spec-reviewer`", "`spec-checker`", "`design-checker`"}
        for path in self.SKILLS_DIR.rglob("SKILL.md"):
            text = path.read_text(encoding="utf-8")
            for needle in bad:
                self.assertNotIn(needle, text, f"{path}: {needle}")
```

`change`와 `wrap-up`은 아직 옮기지 않았으므로 `test_expected_skills`는 이번 단계에서 실패해야 정상이다(5개 중 2개 없음).

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_plugins.MyAgentSkillTest -v`
Expected: FAIL (`commit`, `pr`, `project-setup`, `change`, `wrap-up` 디렉터리 없음)

- [ ] **Step 3: 세 스킬을 옮기고 참조를 고친다**

```bash
mkdir -p plugins/my-agent/skills
git mv core/.claude/skills/commit plugins/my-agent/skills/commit
git mv core/.claude/skills/pr plugins/my-agent/skills/pr
git mv core/.claude/skills/project-setup plugins/my-agent/skills/project-setup
```

`plugins/my-agent/skills/commit/SKILL.md`:
- 20번째 줄 "형식이 분명한 비밀값은 종료 검사(`.claude/hooks/check-secrets.py`)가 잡지만"에서 괄호 안 경로를 지운다 → "형식이 분명한 비밀값은 종료 검사가 잡지만"
- 33번째 줄 `` `/pr` `` → `` `/my-agent:pr` ``

`plugins/my-agent/skills/pr/SKILL.md`:
- 16번째 줄 `` `/commit` `` → `` `/my-agent:commit` ``

`plugins/my-agent/skills/project-setup/SKILL.md`: 내용 변경 없음.

- [ ] **Step 4: `change`와 `wrap-up`은 아직 안 옮겼으므로 테스트가 일부만 통과하는지 확인한다**

Run: `python3 -m unittest tests.test_plugins.MyAgentSkillTest.test_no_unprefixed_invocation_names -v`
Expected: PASS (옮긴 세 파일에는 금지된 문자열이 없음)

이 태스크의 범위는 `test_expected_skills`/`test_skill_frontmatter`/`test_commit_and_pr_are_user_invoked_only`를 아직 통과시키지 않는다(`change`, `wrap-up`이 Task 5에서 옮겨감). `MyAgentSkillTest`를 `change`/`wrap-up` 기대치 없이 임시로 돌리려면 `SKILLS` 리스트에서 그 둘을 빼고 이번 단계에서만 검증한 뒤, Task 5에서 다시 다섯 개로 채운다.

- [ ] **Step 5: `tests/test_content.py`의 `SkillContentTest`에서 옮겨간 세 스킬 검사를 지운다**

`SKILLS` 리스트를 `["change", "wrap-up"]`로 줄인다(아직 core에 남아 있는 것만).

Run: `python3 -m unittest tests.test_content tests.test_plugins -v`
Expected: PASS

- [ ] **Step 6: 커밋**

```bash
git add plugins/my-agent/skills tests/test_plugins.py tests/test_content.py
git commit -m "feat: move commit, pr, project-setup skills into the my-agent plugin"
```

---

### Task 4: my-agent-design 플러그인 — design-fidelity 스킬 + design-checker 에이전트

**Files:**
- Create: `plugins/my-agent-design/skills/design-fidelity/SKILL.md` (내용은 `core/.claude/rules/design-fidelity.md` 본문 기반)
- Create (move): `plugins/my-agent-design/agents/design-checker.md`
- Create: `plugins/my-agent-design/.claude-plugin/plugin.json`
- Modify: `tests/test_plugins.py`, `tests/test_content.py` (`CoreContentTest`에서 `SCOPED_CORE_RULES` 제거)
- Delete: `core/.claude/rules/design-fidelity.md`, `core/.claude/agents/design-checker.md`

**Interfaces:**
- Produces: `my-agent-design:design-checker`, `my-agent-design:design-fidelity` 호출 이름. Task 5(`change`, `wrap-up`)와 Task 3에서 이미 추가한 `test_no_unprefixed_invocation_names`가 이 이름들을 전제로 한다.

- [ ] **Step 1: `tests/test_content.py`를 먼저 고쳐 실패를 만든다**

`CoreContentTest`에서 `SCOPED_CORE_RULES = ["design-fidelity"]` 줄을 지우고 `SCOPED_CORE_RULES = []`로 바꾼다. `test_scoped_core_rules_have_paths` 메서드를 삭제한다(검사할 스코프 규칙이 더 없음). `test_no_unexpected_core_rules`는 `CORE_RULES`만 기대하도록 그대로 둔다(이미 `CORE_RULES + SCOPED_CORE_RULES`라 자동으로 맞음). `test_core_rules_length`도 `CORE_RULES + SCOPED_CORE_RULES` 그대로 둔다.

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_content.CoreContentTest -v`
Expected: FAIL (`found`에 아직 `design-fidelity`가 남아 있어 `CORE_RULES`와 안 맞음)

- [ ] **Step 3: `tests/test_plugins.py`에 my-agent-design 테스트를 추가한다**

```python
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
```

Run: `python3 -m unittest tests.test_plugins.MyAgentDesignTest -v`
Expected: FAIL (파일 없음)

- [ ] **Step 4: 에이전트를 옮기고, 규칙을 스킬로 바꾼다**

```bash
mkdir -p plugins/my-agent-design/agents plugins/my-agent-design/skills/design-fidelity
git mv core/.claude/agents/design-checker.md plugins/my-agent-design/agents/design-checker.md
git rm core/.claude/rules/design-fidelity.md
```

`plugins/my-agent-design/skills/design-fidelity/SKILL.md`을 새로 쓴다. frontmatter를 `paths:` 대신 `name:`/`description:`으로 바꾸고, 본문은 기존 규칙 그대로 옮기되 `design-checker` 참조에 접두어를 붙인다:

```markdown
---
name: design-fidelity
description: 디자인 원본(프로토타입, 캔버스, 디자인 파일)을 기준으로 화면을 구현하거나 고칠 때 적용한다. 디자인 원본이 없는 작업에는 쓰지 않는다.
---

# 디자인 충실도

(기존 core/.claude/rules/design-fidelity.md의 글머리 다섯 항목을 그대로 옮긴다)

- **완료를 보고하기 전에 `my-agent-design:design-checker` 에이전트로 대조한다.** 화면을 띄울 수 있으면 디자인과 나란히 비교한다.
  이유: 구현한 쪽은 자기 결과물의 빠진 부분을 보지 못한다.

(나머지 항목은 그대로)
```

- [ ] **Step 5: `plugins/my-agent-design/.claude-plugin/plugin.json`을 만든다**

```json
{
  "name": "my-agent-design",
  "description": "디자인 원본(프로토타입, 캔버스, 디자인 파일) 기반 작업의 충실도 스킬과 디자인 왕복 스킬, 화면 대조 에이전트."
}
```

- [ ] **Step 6: 통과를 확인한다**

Run: `python3 -m unittest tests.test_content tests.test_plugins -v`
Expected: PASS

- [ ] **Step 7: 커밋**

```bash
git add plugins/my-agent-design tests/test_plugins.py tests/test_content.py
git commit -m "feat: extract design-fidelity rule and design-checker agent into the my-agent-design plugin"
```

---

### Task 5: change/wrap-up 스킬 이동 + design-roundtrip 스킬 추출

**Files:**
- Create (move + 대폭 수정): `plugins/my-agent/skills/change/SKILL.md`
- Create (move + 수정): `plugins/my-agent/skills/wrap-up/SKILL.md`
- Create: `plugins/my-agent-design/skills/design-roundtrip/SKILL.md`
- Modify: `tests/test_plugins.py` (`MyAgentSkillTest.SKILLS`를 다섯 개로 복원), `tests/test_content.py` (`SkillContentTest` 전체 삭제, 더 이상 core에 스킬 없음)
- Delete: `core/.claude/skills/change/`, `core/.claude/skills/wrap-up/`

**Interfaces:**
- Consumes: `plugins/my-agent-design/skills/design-fidelity/SKILL.md`(Task 4), `plugins/my-agent-design/agents/design-checker.md`(Task 4), `/my-agent:commit`(Task 3)
- Produces: `my-agent-design:design-roundtrip` 호출 이름, `/my-agent:change` 호출 이름.

- [ ] **Step 1: `tests/test_plugins.py`의 `MyAgentSkillTest.SKILLS`를 다섯 개로 되돌리고, design-roundtrip 테스트를 추가한다**

```python
class MyAgentSkillTest(unittest.TestCase):
    SKILLS_DIR = PLUGINS / "my-agent/skills"
    SKILLS = ["change", "commit", "pr", "project-setup", "wrap-up"]
    USER_ONLY = ["commit", "pr"]
    # ... (Task 3에서 쓴 메서드 그대로)


class DesignRoundtripTest(unittest.TestCase):
    def test_frontmatter(self):
        fields = frontmatter(PLUGINS / "my-agent-design/skills/design-roundtrip/SKILL.md")
        self.assertEqual(fields.get("name"), "design-roundtrip")
        self.assertTrue(fields.get("description"))

    def test_covers_the_three_substeps(self):
        text = (PLUGINS / "my-agent-design/skills/design-roundtrip/SKILL.md").read_text(encoding="utf-8")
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
```

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: FAIL (`change`, `wrap-up`, `design-roundtrip` 경로 없음)

- [ ] **Step 3: 두 스킬을 옮긴다**

```bash
mkdir -p plugins/my-agent/skills plugins/my-agent-design/skills/design-roundtrip
git mv core/.claude/skills/change plugins/my-agent/skills/change
git mv core/.claude/skills/wrap-up plugins/my-agent/skills/wrap-up
```

- [ ] **Step 4: `design-roundtrip` 스킬을 새로 쓴다**

`plugins/my-agent-design/skills/design-roundtrip/SKILL.md`에 기존 `change/SKILL.md`의 4-1~4-3 본문(올리기/디자인 작업/내려받기 세 항목, 멈추는 지점 포함)을 그대로 옮긴다. 호출한 쪽을 모른다는 전제로 "변경 문서"를 "호출한 쪽의 진행 문서"로 일반화한다:

```markdown
---
name: design-roundtrip
description: 화면에 영향이 있는 변경에서 디자인 도구로 수정 요청을 올리고, 디렉터가 작업한 뒤 결과를 내려받아 반영한다. my-agent:change의 4단계에서 호출된다.
---

# 디자인 왕복

디자인 도구 사용법은 `PROJECT.md`의 "디자인 왕복" 항목을 따른다. 그 항목이 비어 있으면 추측하지 말고 묻는다.

## 올리기

(기존 4-1 본문, "변경 문서"는 "호출한 쪽의 진행 문서"로)

## 디자인 작업

(기존 4-2 본문)

## 내려받기

(기존 4-3 본문)

사용자가 건너뛰기로 하면 세 항목에 "건너뜀"과 이유를 호출한 쪽의 진행 문서에 적고, 화면 문서의 "디자인 반영 대기"에 차이를 기록한다. 스스로 건너뛰지 않는다.
```

- [ ] **Step 5: `change/SKILL.md`를 고친다**

4단계를 다음으로 줄인다(하위 체크리스트는 `docs/specs/_templates/change.md`에 그대로 남아 있으므로 지우지 않는다):

```markdown
### 4. 디자인 (화면에 영향이 있을 때만)

화면에 영향이 없으면 4단계와 세 하위 단계를 모두 체크하고 "해당 없음"이라고 적은 뒤 5단계로 간다. 화면에 영향이 있으면 `my-agent-design:design-roundtrip`을 따른다. **디자인 플러그인이 없으면** 세 하위 단계에 "건너뜀: 디자인 플러그인 없음"이라고 적고 5단계로 간다.
```

나머지 참조를 고친다:
- 26번째 줄 `` `spec-reviewer` `` → `` `my-agent:spec-reviewer` ``
- 50번째 줄 "`design-fidelity.md`를 따른다" → "디자인 플러그인이 있으면 `my-agent-design:design-fidelity` 스킬을 따른다"
- 54번째 줄 `` `spec-checker` `` → `` `my-agent:spec-checker` ``, `` `design-checker` `` → `` `my-agent-design:design-checker`(플러그인이 있을 때만) ``
- 62번째 줄 `` `/commit` `` → `` `/my-agent:commit` ``

- [ ] **Step 6: `wrap-up/SKILL.md`를 고친다**

- 14번째 줄 `` `spec-checker` `` → `` `my-agent:spec-checker` ``
- 16번째 줄을 "화면을 바꿨으면 디자인과 대조한다. `my-agent-design` 플러그인이 있고 디자인 원본이 있는 화면을 구현하거나 고쳤으면 `my-agent-design:design-checker` 에이전트에 디자인 원본과 구현 경로를 넘겨 대조시킨다. 플러그인이 없거나 디자인 원본이 없으면 건너뛴다."로 바꾼다.
- 27번째 줄 `` `/commit` `` → `` `/my-agent:commit` ``

- [ ] **Step 7: 통과를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: PASS

- [ ] **Step 8: `tests/test_content.py`의 `SkillContentTest` 전체를 지운다**

core에는 더 이상 스킬이 없으므로 클래스 전체(3개 메서드)를 삭제한다.

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS (전체 스위트)

- [ ] **Step 9: 커밋**

```bash
git add plugins core/.claude/skills tests/test_plugins.py tests/test_content.py
git commit -m "feat: extract design-roundtrip and move change/wrap-up into plugins"
```

---

### Task 6: 스택 플러그인 4종 (web, backend, mobile, python-data)

**Files:**
- Create: `plugins/my-agent-{web,backend,mobile,python-data}/.claude-plugin/plugin.json`
- Create: `plugins/my-agent-{web,backend,mobile,python-data}/skills/{web,backend,mobile,python-data}/SKILL.md`
- Modify: `stacks/{web,backend,mobile,python-data}/settings.json` (enabledPlugins 추가)
- Modify: `tests/test_content.py` (`StackContentTest`: 규칙 관련 테스트 삭제, settings 검사 갱신), `tests/test_plugins.py` (스택 플러그인 테스트 추가)
- Delete: `stacks/{web,backend,mobile,python-data}/rules/`

**Interfaces:**
- Produces: `my-agent-web@my-claude-marketplace`, `my-agent-backend@my-claude-marketplace`, `my-agent-mobile@my-claude-marketplace`, `my-agent-python-data@my-claude-marketplace` 키. Task 7(마켓플레이스)과 Task 10(init.py 테스트)이 이 키 이름을 그대로 쓴다.

- [ ] **Step 1: `tests/test_content.py`의 `StackContentTest`를 먼저 고쳐 실패를 만든다**

`test_stack_rule_named_after_stack`과 `test_stack_rules_have_paths`를 삭제한다(규칙 파일이 더 이상 없음). `test_stack_settings_valid`를 다음으로 바꾼다:

```python
def test_stack_settings_valid(self):
    fragments = sorted(STACKS.glob("*/settings.json"))
    self.assertTrue(fragments)
    for fragment in fragments:
        name = fragment.parent.name
        settings = json.loads(fragment.read_text(encoding="utf-8"))
        if name == "github-ci":
            self.assertEqual(list(settings), ["permissions"], fragment)
            continue
        self.assertEqual(set(settings), {"permissions", "enabledPlugins"}, fragment)
        self.assertEqual(list(settings["permissions"]), ["allow"], fragment)
        self.assertTrue(settings["permissions"]["allow"], fragment)
        self.assertEqual(
            list(settings["enabledPlugins"]), [f"my-agent-{name}@my-claude-marketplace"], fragment
        )
        self.assertEqual(settings["enabledPlugins"][f"my-agent-{name}@my-claude-marketplace"], True, fragment)
```

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_content.StackContentTest -v`
Expected: FAIL (`enabledPlugins` 키가 아직 없음)

- [ ] **Step 3: `tests/test_plugins.py`에 스택 플러그인 테스트를 추가한다**

```python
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
```

Run: `python3 -m unittest tests.test_plugins.StackPluginTest -v`
Expected: FAIL (플러그인 디렉터리 없음)

- [ ] **Step 4: 각 스택의 규칙을 스킬로 옮긴다**

```bash
for name in web backend mobile python-data; do
  mkdir -p "plugins/my-agent-$name/skills/$name"
done
```

각 `plugins/my-agent-<스택>/skills/<스택>/SKILL.md`는 기존 `stacks/<스택>/rules/<스택>.md`의 글머리 본문(헤더 제외)을 그대로 옮기고, frontmatter를 `paths:` 대신 `name:`/`description:`으로 바꾼다. 설명은 설계 문서의 "스택 분리" 절 문구를 그대로 쓴다:

- `my-agent-web/skills/web/SKILL.md` description: "웹 프론트엔드 코드(`.ts`, `.tsx`, `.js`, `.jsx`, `.css`, `.vue`, `.svelte`)를 다루거나 고칠 때 적용되는 규칙"
- `my-agent-backend/skills/backend/SKILL.md` description: "백엔드, API, 서버, 마이그레이션, `.sql` 파일을 다루거나 고칠 때 적용되는 규칙"
- `my-agent-mobile/skills/mobile/SKILL.md` description: "iOS/Android 네이티브 코드(`.swift`, `.kt`, `.dart`, `ios/`, `android/`)를 다루거나 고칠 때 적용되는 규칙"
- `my-agent-python-data/skills/python-data/SKILL.md` description: "Python 데이터/ML 코드(`.py`, `.ipynb`)를 다루거나 고칠 때 적용되는 규칙"

```bash
git rm -r stacks/web/rules stacks/backend/rules stacks/mobile/rules stacks/python-data/rules
```

- [ ] **Step 5: 각 `plugins/my-agent-<스택>/.claude-plugin/plugin.json`을 만든다**

```json
{
  "name": "my-agent-web",
  "description": "웹 프론트엔드 코드를 다룰 때 적용되는 규칙 스킬."
}
```

(backend/mobile/python-data도 이름과 설명만 바꿔 동일하게)

- [ ] **Step 6: 각 `stacks/<스택>/settings.json`에 `enabledPlugins`를 추가한다**

예시 (`stacks/web/settings.json`):
```json
{
  "permissions": {
    "allow": [
      "Bash(npm run:*)",
      "Bash(npm test:*)",
      "Bash(npx tsc:*)"
    ]
  },
  "enabledPlugins": {
    "my-agent-web@my-claude-marketplace": true
  }
}
```
(backend/mobile/python-data도 각자의 `permissions`는 그대로 두고 `enabledPlugins`만 `my-agent-<스택>@my-claude-marketplace` 키로 추가)

- [ ] **Step 7: 통과를 확인한다**

Run: `python3 -m unittest tests.test_content tests.test_plugins -v`
Expected: PASS

(참고: `bin/init.py`는 아직 `enabledPlugins` 키를 키 단위로 합치지 못하므로, 이 테스트는 정적 파일 내용만 보고 `init.py` 실행은 거치지 않는다. `init.py` 쪽은 Task 10에서 고친다.)

- [ ] **Step 8: 커밋**

```bash
git add plugins/my-agent-web plugins/my-agent-backend plugins/my-agent-mobile plugins/my-agent-python-data stacks tests/test_content.py tests/test_plugins.py
git commit -m "feat: extract stack rules into per-stack plugins"
```

---

### Task 7: 마켓플레이스 매니페스트

**Files:**
- Create: `.claude-plugin/marketplace.json`
- Modify: `tests/test_plugins.py`

**Interfaces:**
- Consumes: 여섯 플러그인 디렉터리(Task 1-6에서 모두 생성됨)

- [ ] **Step 1: 실패하는 테스트를 추가한다**

```python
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
```

Run: `python3 -m unittest tests.test_plugins.MarketplaceTest -v`
Expected: FAIL (`marketplace.json` 없음)

- [ ] **Step 2: `.claude-plugin/marketplace.json`을 만든다**

```json
{
  "name": "my-claude-marketplace",
  "description": "SangsooYoo의 개인 Claude Code 작업 절차·디자인 충실도·스택별 규칙 플러그인 모음.",
  "owner": {
    "name": "SangsooYoo"
  },
  "plugins": [
    {
      "name": "my-agent",
      "description": "사양 변경부터 커밋 정리까지의 공통 작업 절차 스킬, 스펙 검토/대조 에이전트, 위험한 명령 확인과 종료 검사 훅.",
      "source": "./plugins/my-agent"
    },
    {
      "name": "my-agent-design",
      "description": "디자인 원본(프로토타입, 캔버스, 디자인 파일) 기반 작업의 충실도 스킬과 디자인 왕복 스킬, 화면 대조 에이전트.",
      "source": "./plugins/my-agent-design"
    },
    {
      "name": "my-agent-web",
      "description": "웹 프론트엔드 코드를 다룰 때 적용되는 규칙 스킬.",
      "source": "./plugins/my-agent-web"
    },
    {
      "name": "my-agent-backend",
      "description": "백엔드/API 코드를 다룰 때 적용되는 규칙 스킬.",
      "source": "./plugins/my-agent-backend"
    },
    {
      "name": "my-agent-mobile",
      "description": "iOS/Android 네이티브 코드를 다룰 때 적용되는 규칙 스킬.",
      "source": "./plugins/my-agent-mobile"
    },
    {
      "name": "my-agent-python-data",
      "description": "Python 데이터/ML 코드를 다룰 때 적용되는 규칙 스킬.",
      "source": "./plugins/my-agent-python-data"
    }
  ]
}
```

- [ ] **Step 3: 통과를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: PASS

- [ ] **Step 4: `claude plugin validate`로 직접 검증한다**

Run:
```bash
claude plugin validate .
for d in plugins/*/; do claude plugin validate "$d"; done
```
Expected: 모든 호출이 "Validation passed"로 끝난다(버전/저자 경고는 무시). 오류가 있으면 그 플러그인의 `plugin.json`이나 참조 경로를 고친다.

- [ ] **Step 5: 커밋**

```bash
git add .claude-plugin tests/test_plugins.py
git commit -m "feat: add the my-claude-marketplace marketplace manifest"
```

---

### Task 8: 접두어 전체 스캔 + 남은 core 문서 고치기

**Files:**
- Modify: `core/CLAUDE.md`, `core/.claude/rules/workflow.md`, `core/.claude/rules/spec-driven.md`, `core/.claude/rules/spec-structure.md`
- Modify: `tests/test_plugins.py` (전체 스캔 테스트 확장)

**Interfaces:**
- 없음 (문서 전용 태스크)

- [ ] **Step 1: 전체 저장소를 스캔하는 테스트를 추가한다**

`tests/test_plugins.py`에 추가:

```python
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
```

Run: `python3 -m unittest tests.test_plugins.NoUnprefixedNamesTest -v`
Expected: FAIL (`core/CLAUDE.md` 등에 접두어 없는 이름이 남아 있음)

- [ ] **Step 2: 네 파일을 고친다**

`core/.claude/rules/spec-driven.md:3`, `core/.claude/rules/workflow.md:9`, `core/.claude/rules/spec-structure.md:7`: `` `/change` `` → `` `/my-agent:change` ``.

`core/CLAUDE.md`:
- 7번째 줄은 그대로 둔다(규칙은 여전히 `.claude/rules/`에 설치됨).
- 8번째 줄을 다음으로 바꾼다:
  ```
  - 반복 작업은 `my-agent` 플러그인의 스킬을 쓴다: `/my-agent:change`(사양 변경부터 커밋 정리까지), `/my-agent:project-setup`(PROJECT.md 채우기), `/my-agent:commit`, `/my-agent:pr`, `/my-agent:wrap-up`(작업 마무리). 사양을 구현 전에 검토할 때는 `my-agent:spec-reviewer`, 구현을 스펙과 대조할 때는 `my-agent:spec-checker` 에이전트를 쓴다. 화면을 디자인 원본과 대조할 때는 `my-agent-design:design-checker` 에이전트를 쓴다(플러그인이 있을 때만).
  ```
- 9번째 줄은 그대로 둔다(`stop-checks.sh`는 여전히 프로젝트 파일).
- 10번째 줄을 다음으로 바꾼다:
  ```
  - 이 파일과 `.claude/rules/`의 템플릿 규칙은 템플릿 저장소가 관리하며 갱신 시 교체된다. 스킬, 에이전트, 훅은 `my-agent`와 `my-agent-design` 플러그인이 관리하며 플러그인 갱신으로 받는다. 프로젝트 고유 내용은 `PROJECT.md`에 쓴다.
  ```

- [ ] **Step 3: 통과를 확인한다**

Run: `python3 -m unittest tests.test_plugins -v`
Expected: PASS

- [ ] **Step 4: 커밋**

```bash
git add core/CLAUDE.md core/.claude/rules/workflow.md core/.claude/rules/spec-driven.md core/.claude/rules/spec-structure.md tests/test_plugins.py
git commit -m "docs: use plugin-prefixed invocation names in core docs"
```

---

### Task 9: `core/.claude/settings.json` — 훅 제거, 마켓플레이스/플러그인 활성화 추가

**Files:**
- Modify: `core/.claude/settings.json`
- Modify: `tests/test_content.py` (`test_core_settings_valid`)

**Interfaces:**
- Produces: `extraKnownMarketplaces.my-claude-marketplace`, `enabledPlugins["my-agent@my-claude-marketplace"]`. Task 10(`init.py` 테스트)이 이 값을 베이스 설정으로 가정한다.

- [ ] **Step 1: 테스트를 먼저 고쳐 실패를 만든다**

`tests/test_content.py`의 `test_core_settings_valid`를 다음으로 바꾼다:

```python
def test_core_settings_valid(self):
    settings = json.loads((CORE / ".claude/settings.json").read_text(encoding="utf-8"))
    self.assertNotIn("hooks", settings)
    self.assertEqual(
        settings["extraKnownMarketplaces"]["my-claude-marketplace"]["source"],
        {"source": "github", "repo": "SangsooYoo/my-claude-marketplace"},
    )
    self.assertEqual(settings["enabledPlugins"], {"my-agent@my-claude-marketplace": True})
    deny = settings["permissions"]["deny"]
    self.assertIn("Read(./**/.env)", deny)
    self.assertIn("Read(./**/.env.*)", deny)
    self.assertFalse([rule for rule in deny if rule.startswith("Bash(rm")], "rm -rf is handled by the guard hook")
    for key in ("allow", "ask", "deny"):
        self.assertIsInstance(settings["permissions"][key], list, key)
        self.assertTrue(settings["permissions"][key], key)
```

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_content.CoreContentTest.test_core_settings_valid -v`
Expected: FAIL (`hooks` 키가 아직 있고 `extraKnownMarketplaces`가 없음)

- [ ] **Step 3: `core/.claude/settings.json`을 고친다**

```json
{
  "permissions": {
    "allow": [
      "Bash(git status:*)",
      "Bash(git diff:*)",
      "Bash(git log:*)",
      "Bash(git branch)",
      "Bash(git branch -a)",
      "Bash(git branch --show-current)"
    ],
    "ask": [
      "Bash(git commit:*)",
      "Bash(git push:*)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./**/.env)",
      "Read(./**/.env.*)",
      "Read(./secrets/**)",
      "Read(./**/secrets/**)"
    ]
  },
  "extraKnownMarketplaces": {
    "my-claude-marketplace": {
      "source": {
        "source": "github",
        "repo": "SangsooYoo/my-claude-marketplace"
      }
    }
  },
  "enabledPlugins": {
    "my-agent@my-claude-marketplace": true
  }
}
```

- [ ] **Step 4: 통과를 확인한다**

Run: `python3 -m unittest tests.test_content -v`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add core/.claude/settings.json tests/test_content.py
git commit -m "feat: enable the my-agent plugin from the project settings template"
```

---

### Task 10: `bin/init.py` — 플러그인 키 병합, 스택 규칙 복사 제거, NOTICES 삭제

**Files:**
- Modify: `bin/init.py`
- Modify: `tests/test_init.py` (대폭)

**Interfaces:**
- Consumes: `core/.claude/settings.json`(Task 9), `stacks/<스택>/settings.json`의 `enabledPlugins`(Task 6)
- Produces: `merge_settings(base, fragment, source)` — 기존 시그니처 그대로, `enabledPlugins`/`extraKnownMarketplaces`도 키 단위로 병합하도록 동작만 바뀜.

- [ ] **Step 1: `MergeSettingsTest`에 실패하는 테스트를 추가한다**

```python
def test_merge_unions_enabled_plugins_by_key(self):
    base = {"enabledPlugins": {"my-agent@my-claude-marketplace": True}}
    fragment = {"enabledPlugins": {"my-agent-web@my-claude-marketplace": True}}
    merged = init.merge_settings(base, fragment, "frag")
    self.assertEqual(merged["enabledPlugins"], {
        "my-agent@my-claude-marketplace": True,
        "my-agent-web@my-claude-marketplace": True,
    })

def test_merge_enabled_plugins_same_key_same_value_is_not_a_conflict(self):
    base = {"enabledPlugins": {"my-agent@my-claude-marketplace": True}}
    merged = init.merge_settings(base, {"enabledPlugins": {"my-agent@my-claude-marketplace": True}}, "frag")
    self.assertEqual(merged["enabledPlugins"], {"my-agent@my-claude-marketplace": True})

def test_merge_enabled_plugins_conflict_raises(self):
    base = {"enabledPlugins": {"my-agent@my-claude-marketplace": True}}
    fragment = {"enabledPlugins": {"my-agent@my-claude-marketplace": False}}
    with self.assertRaises(init.InitError):
        init.merge_settings(base, fragment, "frag")

def test_merge_unions_extra_known_marketplaces_by_key(self):
    base = {"extraKnownMarketplaces": {"a": {"source": {"source": "github", "repo": "x/a"}}}}
    fragment = {"extraKnownMarketplaces": {"b": {"source": {"source": "github", "repo": "x/b"}}}}
    merged = init.merge_settings(base, fragment, "frag")
    self.assertEqual(sorted(merged["extraKnownMarketplaces"]), ["a", "b"])
```

- [ ] **Step 2: 실패를 확인한다**

Run: `python3 -m unittest tests.test_init.MergeSettingsTest -v`
Expected: FAIL (`test_merge_unions_enabled_plugins_by_key` 등 3개가 현재 "다른 값이면 충돌" 로직 때문에 `InitError`를 던지거나 잘못된 결과를 냄)

- [ ] **Step 3: `bin/init.py`의 `merge_settings`를 고친다**

`merge_settings` 안, `permissions` 분기 다음에 새 분기를 추가한다 (`bin/init.py:71-88` 범위):

```python
def merge_settings(base, fragment, source):
    merged = copy.deepcopy(base)
    for key, value in fragment.items():
        if key == "permissions" and isinstance(value, dict) and isinstance(merged.get(key, {}), dict):
            permissions = merged.setdefault(key, {})
            for name, entry in value.items():
                current = permissions.get(name, [])
                if name in PERMISSION_LISTS and isinstance(entry, list) and isinstance(current, list):
                    permissions[name] = current
                    for item in entry:
                        if item not in current:
                            current.append(item)
                elif name in permissions and permissions[name] != entry:
                    raise InitError(f"{source}: 'permissions.{name}' 값이 기존 설정과 충돌합니다.")
                else:
                    permissions[name] = copy.deepcopy(entry)
        elif key in KEYED_MERGE_KEYS and isinstance(value, dict) and isinstance(merged.get(key, {}), dict):
            target = merged.setdefault(key, {})
            for name, entry in value.items():
                if name in target and target[name] != entry:
                    raise InitError(f"{source}: '{key}.{name}' 값이 기존 설정과 충돌합니다.")
                target[name] = copy.deepcopy(entry)
        elif key in merged and merged[key] != value:
            raise InitError(f"{source}: '{key}' 값이 기존 설정과 충돌합니다.")
        else:
            merged[key] = copy.deepcopy(value)
    return merged
```

파일 상단 `PERMISSION_LISTS = ("allow", "deny", "ask")` 다음 줄에 상수를 추가한다:
```python
KEYED_MERGE_KEYS = ("enabledPlugins", "extraKnownMarketplaces")
```

- [ ] **Step 4: 통과를 확인한다**

Run: `python3 -m unittest tests.test_init.MergeSettingsTest -v`
Expected: PASS

- [ ] **Step 5: 스택 규칙 복사 제거와 `MANAGED_DIRS` 축소에 대해 실패하는 테스트를 추가/수정한다**

`tests/test_init.py`를 다음과 같이 고친다.

`CORE_FILES` 리스트에서 지운다: `".claude/rules/design-fidelity.md"`, `".claude/agents/design-checker.md"`, `".claude/agents/spec-reviewer.md"`, `".claude/skills/change/SKILL.md"`, `".claude/hooks/check-spec-ids.py"`, `".claude/hooks/guard-commands.py"`, `".claude/hooks/check-secrets.py"`, `".claude/hooks/run-stop-checks.sh"`, `".claude/skills/project-setup/SKILL.md"`, `".claude/skills/commit/SKILL.md"`, `".claude/skills/pr/SKILL.md"`, `".claude/skills/wrap-up/SKILL.md"`, `".claude/agents/spec-checker.md"`. `.claude/stop-checks.sh`는 남긴다.

`TempDirCase.make_template`의 데모 스택에서 `rules/demo.md` 생성 부분을 지운다(스택은 이제 `settings.json`만 둔다):
```python
def make_template(self, core_settings, fragment_text):
    core = self.tmp / "core"
    stacks = self.tmp / "stacks"
    (core / ".claude").mkdir(parents=True)
    (core / "CLAUDE.md").write_text("claude\n", encoding="utf-8")
    (core / "PROJECT.md").write_text("project\n", encoding="utf-8")
    (core / ".claude/settings.json").write_text(json.dumps(core_settings), encoding="utf-8")
    (stacks / "demo").mkdir(parents=True)
    (stacks / "demo/settings.json").write_text(fragment_text, encoding="utf-8")
    return core, stacks
```

`InstallTest.test_stack_install`을 규칙 파일이 아니라 설정 병합만 보도록 고친다:
```python
def test_stack_install(self):
    init.run(self.target, ["python-data"])
    self.assertFalse((self.target / ".claude/rules/python-data.md").exists())
    project = read(self.target / "PROJECT.md")
    self.assertTrue(project.startswith(read(ROOT / "core/PROJECT.md")))
    self.assertIn("\n\n## Python 데이터/ML\n", project)
    settings = json.loads(read(self.target / ".claude/settings.json"))
    self.assertIn("Bash(git status:*)", settings["permissions"]["allow"])
    self.assertIn("Bash(pytest:*)", settings["permissions"]["allow"])
    self.assertEqual(
        settings["enabledPlugins"],
        {"my-agent@my-claude-marketplace": True, "my-agent-python-data@my-claude-marketplace": True},
    )
```

`test_stack_without_settings_fragment`를 `backend`가 이제 `settings.json`(과 `enabledPlugins`)을 갖고 있으므로 고친다(기존엔 backend가 settings 조각이 없다고 가정했으나 지금은 `enabledPlugins`가 있음 — 이 테스트가 전제하던 "조각 없는 스택"이 더 이상 없으므로 삭제하고, 대신 `test_multiple_stacks_no_duplicate_permissions`로 다중 스택 설치를 커버한다). `.claude/rules/backend.md` 존재 단언도 지운다.

`test_multiple_stacks_no_duplicate_permissions`에 `enabledPlugins` 검사를 추가:
```python
def test_multiple_stacks_no_duplicate_permissions(self):
    init.run(self.target, ["python-data", "web", "backend", "mobile"])
    settings = json.loads(read(self.target / ".claude/settings.json"))
    permissions = settings["permissions"]
    for key, values in permissions.items():
        self.assertEqual(len(values), len(set(values)), key)
    self.assertIn("Bash(npm test:*)", permissions["allow"])
    self.assertEqual(set(settings["enabledPlugins"]), {
        "my-agent@my-claude-marketplace",
        "my-agent-python-data@my-claude-marketplace",
        "my-agent-web@my-claude-marketplace",
        "my-agent-backend@my-claude-marketplace",
        "my-agent-mobile@my-claude-marketplace",
    })
    project = read(self.target / "PROJECT.md")
    self.assertLess(project.index("## Python 데이터/ML"), project.index("## 웹"))
```

`test_existing_files_untouched`에서 `.claude/rules/web.md` 관련 단언을 지운다(더 이상 쓰이지 않음). `test_second_run_skips_everything`, `test_dry_run_writes_nothing`에서 `.claude/rules/web.md` 참조를 지운다.

`UpdateTest.test_update_replaces_managed_files`에서 `.claude/rules/web.md` 관련 부분을 지운다(웹 스택 규칙 파일이 더 이상 생성되지 않으므로). `test_update_replaces_template_skills_and_agents`, `test_update_keeps_foreign_skills_and_agents`, `test_update_without_stacks_leaves_stack_rules`는 통째로 삭제한다(검사 대상 파일 종류 자체가 없어짐). `test_update_on_fresh_project`는 `managed` 계산이 새 `CORE_FILES`를 따르므로 자동으로 맞는지 확인만 한다.

`InstallTest.test_backend_notice`를 삭제한다(아래 Step 7에서 `NOTICES` 메커니즘 자체를 지움).

- [ ] **Step 6: 실패를 확인한다**

Run: `python3 -m unittest tests.test_init -v`
Expected: FAIL (`assemble()`이 여전히 스택 `rules/*.md`를 복사하려 하고, `NOTICES`가 아직 있음)

- [ ] **Step 7: `bin/init.py`를 고친다**

`MANAGED_DIRS`를 줄인다 (`bin/init.py:24`):
```python
MANAGED_DIRS = (RULES_DIR,)
```

`NOTICES` 상수와 `Result.notices` 필드, `_report`의 notices 출력 루프, `run()`의 `notices=[NOTICES[name] for name in stacks if name in NOTICES]`를 모두 지운다. `Result`는 다음으로 줄어든다:
```python
@dataclass
class Result:
    written: list = field(default_factory=list)
    replaced: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    pending_settings: str | None = None
```

`assemble()`에서 스택 규칙 복사 블록을 지운다 (`bin/init.py:110-113`):
```python
for name in stacks:
    stack = stacks_dir / name
    for path in sorted((stack / "files").rglob("*")):
        ...
```
(즉 `for rule in sorted((stack / "rules").glob("*.md")): ...` 세 줄만 삭제하고 나머지는 그대로 둔다)

- [ ] **Step 8: 통과를 확인한다**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS (전체 스위트)

- [ ] **Step 9: 커밋**

```bash
git add bin/init.py tests/test_init.py
git commit -m "feat: merge plugin keys by name and stop installing stack rule files"
```

---

### Task 11: README 갱신

**Files:**
- Modify: `README.md`

**Interfaces:** 없음 (문서 전용)

- [ ] **Step 1: 설치 파일 목록, 스킬/에이전트 표, 저장소 구조를 고친다**

- "설치되는 파일" 트리에서 `.claude/skills/`, `.claude/agents/`, `.claude/hooks/` 블록을 지운다. 대신 "마켓플레이스 `my-claude-marketplace`가 프로젝트를 처음 열 때 신뢰 확인과 함께 `my-agent` 플러그인(및 고른 스택 플러그인)을 설치합니다"라는 문장을 추가한다.
- "스킬과 에이전트" 표의 이름을 `/my-agent:change` 등 접두어가 붙은 이름으로 바꾸고, `design-checker` 행에 "(my-agent-design 플러그인이 있을 때만)"을 덧붙인다.
- "위험한 명령 확인", "종료 검사" 절의 `.claude/hooks/...` 경로 언급을 "my-agent 플러그인의 훅"으로 바꾼다.
- 맨 아래 "저장소 구조" 절에 `plugins/`와 `.claude-plugin/marketplace.json`을 추가하고, `core/`의 설명에서 "skills, agents, hooks 디렉터리는 없어진다"를 덧붙인다.
- "스택 추가" 절에 "규칙은 이제 플러그인의 스킬로 넣는다(`plugins/my-agent-<이름>/skills/<이름>/SKILL.md`). `paths:` frontmatter 대신 `name:`/`description:`을 쓴다."는 문장을 추가한다.

이 태스크는 산문 전용이라 새 자동 테스트는 없다. 검증은 Step 2에서 눈으로 한다.

- [ ] **Step 2: 전체 테스트가 여전히 통과하는지 확인한다**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS

- [ ] **Step 3: 커밋**

```bash
git add README.md
git commit -m "docs: describe the plugin-based install in the README"
```

---

### Task 12: 설계 문서 수용 기준 체크 + 전체 검증

**Files:**
- Modify: `docs/specs/2026-11-19-plugin-marketplace-design.md` (수용 기준 체크박스)

- [ ] **Step 1: 전체 테스트 스위트를 실행한다**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS, 전체 테스트 수가 이전보다 줄지 않음(지운 만큼 `test_plugins.py`에 늘어남)

- [ ] **Step 2: 실제 설치를 한 번 돌려 본다**

```bash
python3 -m venv /tmp/mkt-check 2>/dev/null; true
mkdir -p /tmp/mkt-target
python3 bin/init.py /tmp/mkt-target --stacks web,backend,mobile,python-data,design
cat /tmp/mkt-target/.claude/settings.json
```
Expected: `enabledPlugins`에 `my-agent`, `my-agent-web`, `my-agent-backend`, `my-agent-mobile`, `my-agent-python-data`, `my-agent-design`까지 여섯 키가 모두 있고 충돌 오류가 없다. (`design`은 아직 `stacks/design/`이 없으므로 — 설계 문서의 결정 7 범위 밖, `my-agent-design`은 `--stacks`가 아니라 별도 안내로 켠다는 점을 재확인: 이 명령은 `design`이 알 수 없는 스택이라는 오류를 내야 정상이다. 대신 `--stacks web,backend,mobile,python-data`로 돌려 다섯 개 스택 없는 `my-agent`만 확인한다.)

- [ ] **Step 3: `claude plugin validate`를 다시 돌려 최종 확인한다**

Run:
```bash
claude plugin validate .
for d in plugins/*/; do claude plugin validate "$d"; done
```
Expected: 모두 "Validation passed"

- [ ] **Step 4: 설계 문서의 수용 기준 체크박스를 확인된 것만 체크한다**

`docs/specs/2026-11-19-plugin-marketplace-design.md`의 "수용 기준" 목록에서, 테스트와 수동 확인으로 실제로 확인한 항목만 `- [x]`로 바꾼다. Task 13(저장소 이전) 전이라 "`git remote -v`의 `origin`이 `my-claude-marketplace`를 가리킨다"와 "실제 프로젝트에 설치해 Claude Code를 열었을 때 보인다(수동 확인)" 두 항목은 체크하지 않고 남겨 둔다.

- [ ] **Step 5: 커밋**

```bash
git add docs/specs/2026-11-19-plugin-marketplace-design.md
git commit -m "docs: check off verified plugin marketplace acceptance criteria"
```

---

### Task 13: 저장소 이전 (git 원격, 이력 보존)

이 태스크는 자동화된 유닛 테스트가 없다. 되돌리기 어려운 원격 작업이므로 각 단계 결과를 그대로 사용자에게 보여준다.

**Files:** 없음 (git 메타데이터만 바뀜)

- [ ] **Step 1: 이전 전 커밋 수를 기록한다**

Run: `git log --oneline | wc -l` 그리고 `git log --oneline -1`
결과를 적어 둔다(이후 비교용).

- [ ] **Step 2: 새 원격을 임시 이름으로 추가하고 현재 브랜치를 그대로 푸시한다**

```bash
git remote add new-origin https://github.com/SangsooYoo/my-claude-marketplace.git
git push new-origin main
```
Expected: 거부나 에러 없이 끝남(저장소가 비어 있음을 이미 확인함).

- [ ] **Step 3: 새 원격에서 이력이 그대로인지 확인한다**

```bash
git fetch new-origin
git log --oneline new-origin/main | wc -l
```
Expected: Step 1의 커밋 수와 같다.

- [ ] **Step 4: `origin`을 새 저장소로 바꾼다**

```bash
git remote remove origin
git remote rename new-origin origin
git branch --set-upstream-to=origin/main main
```

- [ ] **Step 5: 확인하고 사용자에게 보고한다**

```bash
git remote -v
```
`origin`이 `SangsooYoo/my-claude-marketplace`를 가리키는지 확인한다. 설계 문서의 두 남은 수용 기준 중 "`git remote -v`의 `origin`" 항목을 체크한다.

마지막 수동 확인 항목("실제 프로젝트에 설치해 Claude Code를 열었을 때 `/my-agent:change`, `/my-agent-design:design-roundtrip`이 보이고 guard 훅이 동작한다")과 기존 `SangsooYoo/my-agent` GitHub 저장소 삭제(결정 11, 범위 밖)는 사용자에게 안내만 하고 Claude가 실행하지 않는다.

- [ ] **Step 6: 커밋 없음 — git 설정 변경이므로 코드 커밋 대상이 아니다.**

---

## 실행 순서 요약

Task 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13. Task 6은 Task 1-5와 내용상 독립이라 먼저 해도 되지만, `test_no_unprefixed_invocation_names`가 Task 3에서 만들어지므로 번호 순서를 따르는 쪽이 안전하다. Task 13은 Task 1-12가 모두 커밋된 뒤에만 한다.

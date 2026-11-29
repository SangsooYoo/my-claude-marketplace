# 플러그인 마켓플레이스 설계

작성일: 2026-11-19
선행 문서: `2026-10-07-claude-template-design.md`, `2026-10-07-skills-and-agents-design.md`, `2026-10-07-design-fidelity-design.md`

## 목적

스킬, 에이전트, 훅, 스택별 규칙을 프로젝트마다 복사하지 않고 플러그인으로 배포해, 갱신을 `--update` 대신 플러그인 업데이트로 받는다. 이 작업을 계기로 저장소 자체를 개인 플러그인 마켓플레이스 전용 저장소 `SangsooYoo/my-claude-marketplace`로 옮기고, 기존 `SangsooYoo/my-agent`는 이전이 끝나면 쓰지 않는다. 플러그인으로 배포할 수 없는 것(`CLAUDE.md`, 권한, 프로젝트가 채우는 파일)은 계속 `bin/init.py`가 설치한다.

## 결정 사항

1. **플러그인은 여섯 개다.** 공통 작업 절차의 `my-agent`, 디자인 원본 기반 작업의 `my-agent-design`, 그리고 스택마다 하나씩인 `my-agent-web`, `my-agent-backend`, `my-agent-mobile`, `my-agent-python-data`.
2. **이름 접두어를 받아들인다.** `/change`는 `/my-agent:change`, `spec-checker`는 `my-agent:spec-checker`가 된다. 규칙, `CLAUDE.md`, 스킬 본문의 호출 이름을 모두 새 이름으로 바꾼다.
3. **검사 스크립트도 플러그인에 넣는다.** 프로젝트에 복사되는 스크립트는 없다. 프로젝트의 `stop-checks.sh`는 `$CLAUDE_PLUGIN_ROOT`로 플러그인의 검사 스크립트를 부른다. 이 값은 Stop 훅 프로세스에 주어지고, 실행기가 부르는 `stop-checks.sh`가 물려받는다.
4. **디자인 충실도 규칙은 스킬이 된다.** 규칙은 플러그인에 넣을 수 없으므로 `my-agent-design`의 스킬로 바꿔 플러그인 하나로 완결되게 한다. 경로 기반 자동 로드 대신 Claude가 설명을 보고 로드하므로 보장이 약해지는 것을 받아들인다. 완료 시 `design-checker` 대조가 이를 보완한다.
5. **스택 규칙도 같은 이유로 스킬이 된다.** `paths:` 조건부 규칙(`stacks/<스택>/rules/<스택>.md`)은 플러그인에 넣을 수 없는 형식이라, 각 `my-agent-<스택>` 플러그인의 스킬로 바꾼다. 트리거는 "이 경로나 파일 종류를 다룰 때 적용"이라는 설명이며, 경로 자동 매칭보다 보장이 약해지는 것을 디자인 충실도와 같은 이유로 받아들인다. 권한(`settings.json` 조각)은 플러그인이 프로젝트 설정에 쓸 수 있는 영역이 아니므로 스킬로 옮기지 않고, 지금처럼 저장소의 `stacks/<스택>/settings.json`으로 남아 `bin/init.py`가 프로젝트 설정에 합친다.
6. **디자인·스택 플러그인이 없어도 core는 동작한다.** `change`와 `wrap-up`은 디자인 스킬과 에이전트가 있을 때만 쓰고, 없으면 "건너뜀"과 이유를 남긴다. 스택 플러그인은 설치 여부와 무관하게 core 동작에 영향을 주지 않는다.
7. **플러그인은 프로젝트 범위로 켠다.** `init.py`가 프로젝트 `settings.json`에 마켓플레이스와 `enabledPlugins`를 쓴다. `--stacks`로 고른 스택마다 해당 `my-agent-<스택>` 플러그인도 함께 켠다. 사용자 범위로 켜면 템플릿을 쓰지 않는 프로젝트에서도 훅이 동작하기 때문이다.
8. **버전 필드를 두지 않는다.** `plugin.json`에 `version`을 쓰지 않아 저장소의 커밋을 따라 갱신된다. 버전을 올리는 수작업과 올리지 않아 갱신이 멈추는 실수를 없앤다.
9. **CI는 범위 밖이다.** `stacks/github-ci`의 `specs.sh`는 `.claude/hooks/check-spec-ids.py`가 없어 이 검사를 건너뛰게 된다. 고치지 않는다. `github-ci`는 워크플로·스크립트 파일을 프로젝트에 직접 설치하는 모듈이라 플러그인으로 바꿀 수 없으므로 그대로 `bin/init.py`가 설치한다.
10. **기존 프로젝트 이전은 다루지 않는다.** 이미 `bin/init.py`로 설치된 다른 프로젝트들을 플러그인 체계로 옮기는 작업은 하지 않는다. 템플릿은 새 프로젝트용이다.
11. **이 저장소를 `SangsooYoo/my-claude-marketplace`로 옮긴다.** 커밋 이력을 보존해 새 원격 저장소로 푸시하고(스쿼시하지 않음), `origin`을 그 저장소로 바꾼다. 마켓플레이스 이름, `README.md`, `core/CLAUDE.md`, `settings.json`의 `extraKnownMarketplaces` 등 저장소를 가리키는 모든 참조를 `my-agent` → `my-claude-marketplace`로 바꾼다. 기존 `SangsooYoo/my-agent` GitHub 저장소를 삭제하는 것은 이 변경에 포함하지 않는다. 되돌릴 수 없는 공유 자원 삭제이므로, 이전과 동작 확인이 끝난 뒤 사용자가 직접 한다.

## 저장소 구조

```
.claude-plugin/marketplace.json   # 마켓플레이스 "my-claude-marketplace", 플러그인 여섯 개
plugins/
├── my-agent/
│   ├── .claude-plugin/plugin.json
│   ├── skills/{change,commit,pr,project-setup,wrap-up}/SKILL.md
│   ├── agents/{spec-reviewer,spec-checker}.md
│   └── hooks/
│       ├── hooks.json            # PreToolUse(Bash) guard, Stop 실행기
│       ├── guard-commands.py
│       ├── run-stop-checks.sh
│       ├── check-secrets.py
│       └── check-spec-ids.py
├── my-agent-design/
│   ├── .claude-plugin/plugin.json
│   ├── skills/
│   │   ├── design-fidelity/SKILL.md   # 기존 rules/design-fidelity.md
│   │   └── design-roundtrip/SKILL.md  # 기존 change 4-1 ~ 4-3
│   └── agents/design-checker.md
├── my-agent-web/
│   ├── .claude-plugin/plugin.json
│   └── skills/web/SKILL.md            # 기존 stacks/web/rules/web.md
├── my-agent-backend/
│   ├── .claude-plugin/plugin.json
│   └── skills/backend/SKILL.md        # 기존 stacks/backend/rules/backend.md
├── my-agent-mobile/
│   ├── .claude-plugin/plugin.json
│   └── skills/mobile/SKILL.md         # 기존 stacks/mobile/rules/mobile.md
└── my-agent-python-data/
    ├── .claude-plugin/plugin.json
    └── skills/python-data/SKILL.md    # 기존 stacks/python-data/rules/python-data.md
core/                              # init.py가 설치. skills, agents, hooks 디렉터리는 없어진다
stacks/
├── web/settings.json              # 권한 조각만 남는다. rules/ 는 없어진다
├── backend/settings.json
├── mobile/settings.json
├── python-data/settings.json
└── github-ci/                     # 변경 없음. 플러그인이 아니라 설치 모듈
```

## 변경 내용

### 마켓플레이스와 설정

- `marketplace.json`은 이름이 `my-claude-marketplace`이고, 여섯 플러그인을 상대 경로(`./plugins/...`)로 가리킨다.
- `core/.claude/settings.json`에서 `hooks`를 지우고 다음을 넣는다.
  - `extraKnownMarketplaces.my-claude-marketplace`: GitHub 저장소 `SangsooYoo/my-claude-marketplace`
  - `enabledPlugins`: `"my-agent@my-claude-marketplace": true`
- 스택 모듈의 `settings.json` 조각은 권한 외에 `enabledPlugins`에 `"my-agent-<스택>@my-claude-marketplace": true`를 추가로 둔다. `--stacks web,backend`를 고르면 두 플러그인이 함께 켜진다.
- `hooks.json`의 명령은 `"${CLAUDE_PLUGIN_ROOT}"/hooks/...` 형식이다. 현재 settings의 python3 부재 처리와 timeout을 유지한다.

### `init.py`

- `merge_settings`가 `enabledPlugins`와 `extraKnownMarketplaces`를 키 단위로 합친다. 지금은 최상위 키가 다르면 충돌로 처리하므로 core, design, 스택 모듈을 함께 고를 수 있어야 한다. 같은 키에 다른 값이면 여전히 충돌이다.
- `MANAGED_DIRS`에서 `.claude/skills`, `.claude/agents`, `.claude/hooks`를 뺀다.
- 스택 설치 시 `rules/<스택>.md` 복사가 없어지고 `settings.json` 병합(권한 + `enabledPlugins`)만 남는다.
- 설치 후 안내에 플러그인이 프로젝트를 처음 열 때 신뢰 확인과 함께 설치된다는 것을 덧붙인다.

### 종료 검사

- `core/.claude/stop-checks.sh`의 두 검사는 `"$CLAUDE_PLUGIN_ROOT/hooks/check-secrets.py"`와 `check-spec-ids.py`를 부른다. `CLAUDE_PLUGIN_ROOT`가 비어 있으면 건너뛴다.
- `run-stop-checks.sh`는 바꾸지 않는다. 프로젝트 경로는 이미 `CLAUDE_PROJECT_DIR`에서 읽는다.

### 이름 바꾸기

호출 이름을 쓰는 곳: `core/CLAUDE.md`, `rules/workflow.md`, `rules/spec-driven.md`, `rules/spec-structure.md`, 스킬 `change`, `wrap-up`, `commit`, `pr`. `CLAUDE.md`의 "`.claude/skills/`의 스킬" 같은 위치 설명은 플러그인 이름으로 바꾸고, "템플릿 저장소가 관리하며 갱신 시 교체된다"는 문장은 규칙과 `CLAUDE.md`에만 해당하도록 고친다.

### 디자인 분리

- `design-fidelity` 스킬: 기존 규칙의 본문을 옮긴다. 설명은 "디자인 원본(프로토타입, 캔버스, 디자인 파일)을 기준으로 화면을 구현하거나 고칠 때"를 조건으로 한다. 마지막 항목의 에이전트 이름은 `my-agent-design:design-checker`다.
- `design-roundtrip` 스킬: `change` 4-1 ~ 4-3의 본문과 멈추는 지점을 그대로 옮긴다. 진행 상태는 호출한 쪽의 변경 문서에 적는다.
- `change` 4단계: "화면에 영향이 있으면 `my-agent-design:design-roundtrip`을 따른다. 플러그인이 없으면 세 하위 단계에 '건너뜀: 디자인 플러그인 없음'을 적는다."로 줄인다. 하위 단계 체크리스트는 변경 문서 양식에 남긴다.
- `change` 6단계(검증)와 `wrap-up` 3단계: `design-checker`가 있을 때만 대조하고, 없으면 보고에 건너뛰었다고 적는다.
- `core/.claude/rules/design-fidelity.md`를 지운다.
- 그대로 두는 것: 화면 문서(`screen.md`, `docs/specs/screens/`), `PROJECT.md`의 "디자인 왕복" 절, `web.md`의 디자인 토큰 규칙. 사양 구조와 일반 UI 규칙이라 디자인 원본 작업과 무관하다.

### 스택 분리

- 각 `my-agent-<스택>` 플러그인의 스킬은 기존 `stacks/<스택>/rules/<스택>.md`의 본문(헤더 제외)을 그대로 옮긴다. `paths:` frontmatter는 스킬의 설명으로 바뀐다.
  - `my-agent-web`: "웹 프론트엔드 코드(`.ts`, `.tsx`, `.js`, `.jsx`, `.css`, `.vue`, `.svelte`)를 다루거나 고칠 때 적용되는 규칙"
  - `my-agent-backend`: "백엔드, API, 서버, 마이그레이션, `.sql` 파일을 다루거나 고칠 때 적용되는 규칙"
  - `my-agent-mobile`: "iOS/Android 네이티브 코드(`.swift`, `.kt`, `.dart`, `ios/`, `android/`)를 다루거나 고칠 때 적용되는 규칙"
  - `my-agent-python-data`: "Python 데이터/ML 코드(`.py`, `.ipynb`)를 다루거나 고칠 때 적용되는 규칙"
- `stacks/<스택>/rules/` 디렉터리를 지운다. `stacks/<스택>/settings.json`(권한 + `enabledPlugins`)과 `PROJECT.section.md`는 남는다.
- `tests/test_content.py`의 스택 내용 검사 중 `rules/<스택>.md` 존재 확인은 지우고, 해당 플러그인 스킬 파일 존재 확인으로 옮긴다.
- `README.md`의 설치 파일 목록에서 스택 규칙이 `.claude/rules/<스택>.md`가 아니라 플러그인으로 온다는 것을 반영한다.

### 저장소 이전

- 현재 `origin`(`https://github.com/SangsooYoo/my-agent.git`)은 유지한 채로 이 변경을 커밋한다.
- GitHub에 이미 만들어져 있는 빈 저장소 `SangsooYoo/my-claude-marketplace`를 새 원격(`new-origin` 등 임시 이름)으로 추가하고 현재 브랜치와 이력을 그대로 푸시한다.
- 푸시와 설치 확인(수용 기준의 수동 확인 항목)이 끝나면 `origin`을 새 저장소 URL로 바꾸고 임시 원격을 지운다.
- 기존 `SangsooYoo/my-agent` 저장소 삭제는 다루지 않는다(결정 11).

## 수용 기준

- [x] 저장소 루트에서 `claude plugin validate .`과 여섯 플러그인 디렉터리 각각의 `claude plugin validate`가 오류 없이 통과한다("Validation passed"). 버전·저자 필드 누락 경고는 결정 8에 따른 의도된 것이므로 제외한다.
- [x] `init.py <대상>`이 `.claude/skills`, `.claude/agents`, `.claude/hooks`를 만들지 않는다.
- [x] `init.py <대상>`의 `settings.json`에 마켓플레이스 `my-claude-marketplace`와 `my-agent@my-claude-marketplace`가 있고 `hooks`가 없다.
- [x] `init.py <대상> --stacks web,backend,mobile,python-data`가 충돌 없이 `my-agent` + 스택 네 개 플러그인을 모두 켠다(`my-agent-design`은 `--stacks`로 켜는 대상이 아니라 결정 7에 따라 `enabledPlugins`에 직접 추가하는 대상이라, 여섯 번째 플러그인은 이 명령에 포함되지 않는다).
- [x] `--stacks design`이 없으면 `my-agent-design`은 켜지지 않고, 고르지 않은 스택의 플러그인도 켜지지 않는다.
- [x] `hooks.json`의 guard가 기존과 같은 명령에 "ask"를 내고, Stop 실행기가 실패한 검사로 종료를 막는다(기존 훅 테스트를 플러그인 경로로 옮겨 확인).
- [x] `stop-checks.sh`가 `CLAUDE_PLUGIN_ROOT`가 주어지면 플러그인의 두 검사를 실행하고, 비어 있으면 건너뛴다.
- [x] core의 규칙, `CLAUDE.md`, 스킬 본문에 접두어 없는 `/change`, `/commit`, `/pr`, `/wrap-up`, `/project-setup`과 접두어 없는 에이전트 이름이 남아 있지 않다.
- [x] `my-agent` 플러그인의 어떤 파일도 `design-checker`를 접두어 없이 부르지 않고, 부르는 곳은 플러그인이 없을 때의 처리를 함께 적는다.
- [x] `stacks/<스택>/rules/` 디렉터리가 어디에도 남아 있지 않고, 각 스택 규칙 본문은 해당 플러그인 스킬에만 있다.
- [x] 전체 테스트(`python3 -m unittest discover -s tests`)가 통과한다.
- [ ] 실제 프로젝트에 설치해 Claude Code를 열었을 때 `/my-agent:change`, `/my-agent-design:design-roundtrip`이 보이고 guard 훅이 동작한다(수동 확인).
- [x] `git remote -v`의 `origin`이 `SangsooYoo/my-claude-marketplace`를 가리키고, `git log --oneline`의 커밋 수와 최상단 커밋이 이전 전후로 같다(이력 보존 확인).
- [x] `README.md`, `core/CLAUDE.md`, `settings.json`의 저장소 참조에 `my-agent`(저장소 이름으로서)가 남아 있지 않다.

## 범위 밖

- GitHub CI의 사양 ID 검사 복구
- 기존 설치 프로젝트의 이전
- 기존 `SangsooYoo/my-agent` GitHub 저장소 삭제(사용자가 직접 수행)
</content>

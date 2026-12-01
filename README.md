# my-claude-marketplace

SangsooYoo의 개인 Claude Code 마켓플레이스 겸 공용 환경 템플릿 저장소입니다. 스킬, 에이전트, 훅은 플러그인으로 배포하고(`.claude-plugin/marketplace.json` + `plugins/`), 플러그인으로 배포할 수 없는 것(`CLAUDE.md`, 규칙, 권한, 프로젝트가 채우는 파일)은 `bin/init.py`로 설치합니다.

## 플러그인

마켓플레이스 `my-claude-marketplace`가 여섯 플러그인을 제공합니다.

| 플러그인 | 내용 |
|---|---|
| `my-agent` | 공통 작업 절차 스킬(`/my-agent:change`, `/my-agent:project-setup`, `/my-agent:commit`, `/my-agent:pr`, `/my-agent:wrap-up`), 스펙 검토/대조 에이전트(`my-agent:spec-reviewer`, `my-agent:spec-checker`), 위험한 명령 확인과 종료 검사 훅 |
| `my-agent-design` | 디자인 원본(프로토타입, 캔버스, 디자인 파일) 기반 작업의 충실도 스킬(`my-agent-design:design-fidelity`)과 디자인 왕복 스킬(`my-agent-design:design-roundtrip`), 화면 대조 에이전트(`my-agent-design:design-checker`) |
| `my-agent-web` | 웹 프론트엔드 코드를 다룰 때 적용되는 규칙 스킬 |
| `my-agent-backend` | 백엔드/API 코드를 다룰 때 적용되는 규칙 스킬 |
| `my-agent-mobile` | iOS/Android 네이티브 코드를 다룰 때 적용되는 규칙 스킬 |
| `my-agent-python-data` | Python 데이터/ML 코드를 다룰 때 적용되는 규칙 스킬 |

규칙 스킬은 `paths:` 조건부 자동 로드가 아니라 설명을 보고 Claude가 판단해 불러옵니다(플러그인은 경로 기반 자동 로드를 지원하지 않습니다). `my-agent-design`과 네 스택 플러그인은 선택이며, 없으면 `my-agent`의 스킬이 "건너뜀"과 이유를 남기고 계속 진행합니다.

`/my-agent:commit`과 `/my-agent:pr`은 직접 실행할 때만 동작합니다. Claude가 스스로 실행하지 않습니다.

`my-agent` 플러그인의 스킬은 `bin/init.py`가 설치하는 파일(`docs/specs/_templates/`, `.claude/rules/git.md`, `.claude/rules/tdd.md` 등)을 전제로 쓰여 있습니다. 두 부분은 독립적으로 배포되지만 독립적으로 동작하지는 않으므로, `init.py`로 설치하지 않은 프로젝트에서 `my-agent` 플러그인만 켜면 `/my-agent:change`의 1단계 같은 곳에서 그 파일들이 없다는 것을 보고하며 멈춥니다.

## 설치

Python 3.10 이상이 필요합니다. 외부 패키지는 쓰지 않습니다.

```bash
python3 bin/init.py <프로젝트 경로> --stacks web,backend
```

설치 후 프로젝트에 생긴 `PROJECT.md`의 각 항목을 채우면 됩니다. 프로젝트에서 Claude Code를 열면 `.claude/settings.json`의 `extraKnownMarketplaces`와 `enabledPlugins`를 보고 신뢰 확인과 함께 `my-agent` 플러그인(및 고른 스택 플러그인)이 설치됩니다. `/my-agent:project-setup`을 실행하면 코드베이스를 읽어 `PROJECT.md` 초안을 채워 줍니다. 프로젝트 고유 내용은 모두 `PROJECT.md`에 쓰고, `CLAUDE.md`는 고치지 않습니다.

| 옵션 | 동작 |
|---|---|
| `--stacks a,b` | 설치할 스택. 생략하면 공통 부분만 설치합니다. |
| `--dry-run` | 파일을 쓰지 않고 수행할 동작만 출력합니다. |
| `--update` | `CLAUDE.md`와 템플릿의 규칙 파일만 최신으로 교체합니다. 스킬, 에이전트, 훅은 플러그인 갱신으로 받습니다. |

사용 가능한 스택은 `python-data`, `web`, `backend`, `mobile`입니다. `github-ci`는 스택이 아니라 GitHub Actions 검사를 설치하는 선택 모듈이며 같은 옵션으로 지정합니다. 디자인 플러그인(`my-agent-design`)은 `--stacks`가 아니라 프로젝트 `.claude/settings.json`의 `enabledPlugins`에 다음 키를 직접 추가해서 켭니다:

```json
"enabledPlugins": {
  "my-agent-design@my-claude-marketplace": true
}
```

## 설치되는 파일

```
<프로젝트>/
├── CLAUDE.md                  # 공용 지침. PROJECT.md를 불러옵니다.
├── PROJECT.md                 # 프로젝트 정보. 직접 채웁니다.
└── .claude/
    ├── settings.json          # 권한 설정, 마켓플레이스와 enabledPlugins
    ├── rules/
    │   ├── workflow.md        # 작업 절차
    │   ├── spec-driven.md     # 스펙 주도 개발
    │   ├── spec-structure.md  # 사양서 구조
    │   ├── tdd.md             # 테스트 주도 개발
    │   ├── scope.md           # 변경 범위 통제
    │   ├── git.md             # Git과 커밋
    │   └── communication.md   # 소통 방식
    └── stop-checks.sh         # 종료 전에 통과해야 하는 검사. 직접 채웁니다.
docs/specs/_templates/         # 기능 사양, 화면 문서, 변경 문서 양식
```

`core/`에는 더 이상 `skills/`, `agents/`, `hooks/` 디렉터리가 없습니다. 그 내용은 모두 플러그인(`plugins/my-agent`, `plugins/my-agent-design`)이 대신합니다.

## 사양서 구조

| 종류 | 위치 | 성격 |
|---|---|---|
| 기능 사양 | `docs/specs/features/<기능>.md` | 현재 동작을 설명합니다. 동작 규칙의 기준입니다. |
| 화면 문서 | `docs/specs/screens/<화면>.md` | 디자인 원본과 그 화면이 따르는 기능 사양을 가리킵니다. 동작 규칙은 적지 않습니다. |
| 변경 문서 | `docs/specs/changes/<날짜>-<주제>.md` | 진행 중인 변경의 단계와 체크리스트입니다. 끝나면 삭제합니다. |

규칙마다 큰 범위에서 작은 범위로 이어지는 읽을 수 있는 ID를 붙입니다(`페스타온-방문자-로그인-로그인에러`). 종료 검사가 중복 ID, 접두사 불일치, 번호 ID, 수용 기준이 없는 규칙을 잡습니다.

규칙은 한 문서에만 적고, 기능 사양은 직접 고쳐 현재 상태로 유지하며 문서 끝에 변경 이력을 남깁니다. 이 구조를 정한 근거와 실험 결과는 `docs/specs/2026-10-07-spec-structure-design.md`에 있습니다.

## 변경 워크플로우

`/my-agent:change <요청>`으로 시작합니다. 진행 상태는 `docs/specs/changes/<날짜>-<주제>.md`에 남고, 사람이 해야 하는 지점에서 멈춥니다.

| 단계 | 내용 | 멈추는 지점 |
|---|---|---|
| 1. 사양 | 기능 사양을 만들거나 고칩니다 | |
| 2. 리뷰 | `my-agent:spec-reviewer`가 의견을 내고 디렉터가 방향을 정합니다 | 디렉터 결정 |
| 3. 문서 정리 | 사양에 설명, ID가 붙은 규칙, 수용 기준을 갖추고 구현 체크리스트를 만듭니다 | |
| 4. 디자인 | 화면에 영향이 있을 때만. `my-agent-design:design-roundtrip`을 따릅니다. 플러그인이 없으면 건너뜁니다 | 올리기 전 확인, 디렉터 작업 |
| 5. 구현 | TDD로 구현합니다. 화면과 무관한 부분은 디자인을 기다리지 않습니다 | |
| 6. 검증 | 테스트, `my-agent:spec-checker`, `my-agent-design:design-checker`(있을 때만) | 미충족이 있으면 |
| 7. 문서 상태 | 검증된 수용 기준만 체크하고 변경 이력을 남깁니다 | |
| 8. 커밋 정리 | 커밋 단위를 제안합니다. 커밋은 `/my-agent:commit`으로 합니다 | 사용자 |

디자인 도구를 쓰는 프로젝트는 `PROJECT.md`의 "디자인 왕복" 항목에 올리고 내려받는 방법을 적어 둡니다. 오타나 한 줄 수정에는 이 흐름을 쓰지 않습니다.

## GitHub CI (선택 모듈)

`--stacks`에 `github-ci`를 넣으면 PR 검사 워크플로와 검사 스크립트가 설치됩니다.

```
.github/workflows/ci.yml   # PR에서만 실행, 드래프트 제외, 이전 실행 취소, 리눅스 러너
scripts/ci/changed.sh      # 바뀐 영역 감지. 경로를 프로젝트에 맞게 고칩니다.
scripts/ci/specs.sh        # 사양 검사. 가장 먼저 실행되고 실패하면 나머지는 시작하지 않습니다.
scripts/ci/backend.sh      # 백엔드 검사. 명령을 직접 채웁니다.
scripts/ci/web.sh          # 웹 검사. 명령을 직접 채웁니다.
scripts/ci/schema.sh       # DB 스키마 검사
```

- 바뀐 영역의 검사만 실행합니다. 문서만 바뀐 PR은 사양 검사만 돕니다.
- 스키마 검사는 이미 병합된 마이그레이션을 고치거나 지우면 실패하고, 컬럼이나 테이블 삭제는 PR에 경고로 표시합니다. 빈 DB 적용과 모델 대조는 도구에 따라 명령이 달라 직접 채웁니다.
- `backend.sh`와 `web.sh`는 명령을 채우기 전까지 경고를 내며 통과합니다. 검사되지 않는 영역이 조용히 통과하는 것을 막기 위해서입니다.
- 모바일 검사와 배포는 들어 있지 않습니다. 설치된 파일은 프로젝트 소유이며 `--update`로 바뀌지 않습니다.
- 플러그인으로 바꿀 수 없습니다(워크플로·스크립트 파일을 프로젝트에 직접 설치하는 모듈이라). `bin/init.py`가 계속 설치합니다.

## 위험한 명령 확인

`my-agent` 플러그인의 훅이 Claude가 셸 명령을 실행하기 전에 명령을 검사하고, 되돌리기 어려운 명령이면 사용자 확인을 요구합니다. 지시로 "하지 마라"고 적는 대신 실행 전에 가로챕니다.

- 대상: `rm -rf`, `git push --force`, `git reset --hard`, `git checkout .`, `git clean -f`, `git branch -D`, `--no-verify`, `DROP TABLE`, `chmod 777`, `docker system prune`, `kubectl delete`, `npm publish`
- 막지 않고 묻습니다. 승인하면 실행됩니다. 사람이 없는 비대화형 실행에서는 승인할 수 없으므로 실행되지 않습니다.
- 명령 문자열을 정규식으로 보기 때문에 완전하지 않습니다. 스크립트 안에 숨은 명령이나 다른 도구로 같은 일을 하는 경우는 잡지 못합니다.

## 종료 검사

지시로는 지켜지지 않는 규칙을 검사로 강제하는 장치입니다. Claude가 작업을 끝내려 할 때마다 `.claude/stop-checks.sh`가 실행되고, 실패하면 Claude는 끝내지 못하고 실패 내용을 받아 고치러 돌아갑니다. 실행기(`run-stop-checks.sh`)와 기본 두 검사(`check-secrets.py`, `check-spec-ids.py`)는 `my-agent` 플러그인이 제공합니다.

- 기본으로 두 가지가 켜져 있습니다. 비밀값 검사는 커밋되지 않은 변경에 개인키나 API 키 형식(AWS, GitHub, Slack, Google, Stripe, Anthropic, OpenAI)의 값이 있으면 실패합니다. 규칙 ID 검사는 사양의 ID 규칙을 확인합니다.
- 나머지는 예시가 주석으로 들어 있습니다. 프로젝트에 맞는 검사 명령을 직접 적습니다.
- 비밀값 검사는 형식이 분명한 것만 잡습니다. CI에서는 gitleaks 같은 전용 도구를 함께 쓰는 것이 좋습니다.
- 턴이 끝날 때마다 실행되므로 몇 초 안에 끝나는 검사만 넣습니다.
- 같은 세션에서 연속 3회 실패하면 더 막지 않고 알립니다.

## 기존 파일이 있을 때

- 같은 경로에 파일이 이미 있으면 덮어쓰지 않고 건너뜁니다.
- `.claude/settings.json`이 이미 있으면 병합하지 않고, 넣으려던 내용을 출력합니다. 필요한 항목을 직접 옮기세요.
- `PROJECT.md`가 이미 있으면 스택 항목도 덧붙이지 않습니다.
- 스택 이름이 틀렸거나 설정이 충돌하면 아무것도 쓰지 않고 종료합니다.

## 템플릿 갱신

이 저장소의 규칙을 고친 뒤 프로젝트에 반영하려면 `--update`를 씁니다.

```bash
python3 bin/init.py <프로젝트 경로> --update --stacks web,backend
```

- `CLAUDE.md`와 `.claude/rules/` 아래 템플릿 규칙 파일을 교체합니다. 이 파일들을 프로젝트에서 직접 고쳤다면 그 내용은 사라집니다.
- 스킬, 에이전트, 훅은 `--update`의 대상이 아닙니다. 플러그인 갱신으로 받습니다.
- `PROJECT.md`, `.claude/settings.json`, `.claude/stop-checks.sh`, 프로젝트에서 직접 추가한 규칙 파일은 건드리지 않습니다.

## 저장소 구조

```
.claude-plugin/marketplace.json   # 마켓플레이스 "my-claude-marketplace"
plugins/
├── my-agent/
│   ├── .claude-plugin/plugin.json
│   ├── skills/{change,commit,pr,project-setup,wrap-up}/SKILL.md
│   ├── agents/{spec-reviewer,spec-checker}.md
│   ├── hooks/
│   └── tests/          훅 스크립트 동작 테스트
├── my-agent-design/
│   ├── .claude-plugin/plugin.json
│   ├── skills/{design-fidelity,design-roundtrip}/SKILL.md
│   └── agents/design-checker.md
└── my-agent-{web,backend,mobile,python-data}/
    ├── .claude-plugin/plugin.json
    └── skills/<스택>/SKILL.md
core/                공통 부분. 대상 프로젝트에 그대로 복사됩니다. skills, agents, hooks 디렉터리는 없습니다.
stacks/<스택>/
  files/             대상 프로젝트에 그대로 복사할 파일 (선택, github-ci 모듈이 사용)
  settings.json      권한 조각과 해당 스택 플러그인을 켜는 enabledPlugins (선택)
  PROJECT.section.md PROJECT.md에 덧붙일 항목 (선택)
bin/init.py          조립 스크립트
tests/               core, stacks, 마켓플레이스 전체를 가로질러 보는 내용물 형식 테스트
docs/specs/          이 저장소의 설계 문서
experiments/         구조를 정할 때 쓴 실험 코드
```

## 스택 추가

1. `stacks/<이름>/` 디렉터리에 `settings.json`(선택, `permissions.allow`와 `enabledPlugins`)과 `PROJECT.section.md`를 넣습니다.
2. `plugins/my-agent-<이름>/`에 `.claude-plugin/plugin.json`과 `skills/<이름>/SKILL.md`(규칙 본문, `name:`/`description:` frontmatter)를 만들고 `.claude-plugin/marketplace.json`의 `plugins` 목록에 추가합니다.
3. `settings.json` 조각에는 `permissions.allow`와 `enabledPlugins`만 넣습니다. 권한 목록은 공통 설정과 중복 없이 합쳐지고, `enabledPlugins`는 키 단위로 합쳐집니다. 그 밖의 키가 공통 설정과 다른 값이면 설치가 오류로 멈춥니다.
4. `tests/test_content.py`의 `STACK_NAMES`에 이름을 추가합니다.

## 테스트

`core/`, `stacks/`, 마켓플레이스 전체를 가로질러 보는 테스트는 `tests/`에 있다. `my-agent` 플러그인의 훅 스크립트만 보는 테스트는 그 플러그인 자신의 `plugins/my-agent/tests/`에 있다(다른 플러그인은 아직 구조 확인 테스트뿐이라 `tests/test_plugins.py`에 함께 둔다).

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s plugins/my-agent/tests -v
```

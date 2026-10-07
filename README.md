# my-agent

여러 프로젝트에서 Claude Code가 같은 작업 규칙을 따르도록 하는 공통 환경 템플릿입니다. 공용 `CLAUDE.md`, 작업 규칙, 권한 설정을 이 저장소에서 관리하고 `bin/init.py`로 각 프로젝트에 설치합니다.

## 설치

Python 3.10 이상이 필요합니다. 외부 패키지는 쓰지 않습니다.

```bash
python3 bin/init.py <프로젝트 경로> --stacks web,backend
```

설치 후 프로젝트에 생긴 `PROJECT.md`의 각 항목을 채우면 됩니다. 프로젝트에서 Claude Code를 열고 `/project-setup`을 실행하면 코드베이스를 읽어 초안을 채워 줍니다. 프로젝트 고유 내용은 모두 `PROJECT.md`에 쓰고, `CLAUDE.md`는 고치지 않습니다.

| 옵션 | 동작 |
|---|---|
| `--stacks a,b` | 설치할 스택. 생략하면 공통 부분만 설치합니다. |
| `--dry-run` | 파일을 쓰지 않고 수행할 동작만 출력합니다. |
| `--update` | `CLAUDE.md`와 템플릿의 규칙, 스킬, 에이전트, 훅 파일만 최신으로 교체합니다. |

사용 가능한 스택은 `python-data`, `web`, `backend`, `mobile`입니다.

## 설치되는 파일

```
<프로젝트>/
├── CLAUDE.md                  # 공용 지침. PROJECT.md를 불러옵니다.
├── PROJECT.md                 # 프로젝트 정보. 직접 채웁니다.
└── .claude/
    ├── settings.json          # 권한 설정
    ├── rules/
    │   ├── workflow.md        # 작업 절차
    │   ├── spec-driven.md     # 스펙 주도 개발
    │   ├── spec-structure.md  # 사양서 구조
    │   ├── design-fidelity.md # 디자인 충실도. UI와 디자인 파일을 다룰 때만 로드됩니다.
    │   ├── tdd.md             # 테스트 주도 개발
    │   ├── scope.md           # 변경 범위 통제
    │   ├── git.md             # Git과 커밋
    │   ├── communication.md   # 소통 방식
    │   └── <스택>.md           # 해당 경로의 파일을 다룰 때만 로드됩니다.
    ├── skills/
    │   ├── change/            # /change
    │   ├── project-setup/     # /project-setup
    │   ├── commit/            # /commit
    │   ├── pr/                # /pr
    │   └── wrap-up/           # /wrap-up
    ├── agents/
    │   ├── spec-reviewer.md   # 사양 리뷰 에이전트
    │   ├── spec-checker.md    # 스펙 대조 에이전트
    │   └── design-checker.md  # 디자인 대조 에이전트
    ├── hooks/
    │   └── run-stop-checks.sh # 종료 검사 실행기
    └── stop-checks.sh         # 종료 전에 통과해야 하는 검사. 직접 채웁니다.
docs/specs/_templates/         # 기능 사양과 화면 문서 양식
docs/changes/_template.md      # 변경 문서 양식
```

## 사양서 구조

| 종류 | 위치 | 성격 |
|---|---|---|
| 기능 사양 | `docs/specs/features/<기능>.md` | 현재 동작을 설명합니다. 동작 규칙의 기준입니다. |
| 화면 문서 | `docs/specs/screens/<화면>.md` | 디자인 원본과 그 화면이 따르는 기능 사양을 가리킵니다. 동작 규칙은 적지 않습니다. |
| 변경 설계 | `docs/superpowers/specs/` | 한 번의 변경에 대한 설계 기록입니다. |

규칙은 한 문서에만 적고, 기능 사양은 직접 고쳐 현재 상태로 유지하며 문서 끝에 변경 이력을 남깁니다. 이 구조를 정한 근거와 실험 결과는 `docs/superpowers/specs/2026-10-07-spec-structure-design.md`에 있습니다.

## 스킬과 에이전트

| 이름 | 하는 일 |
|---|---|
| `/change` | 사양 변경부터 커밋 정리까지를 8단계로 진행합니다. 인자 없이 실행하면 멈춘 단계부터 이어갑니다. |
| `/project-setup` | 코드베이스를 읽고 `PROJECT.md`의 빈 항목을 채웁니다. 확인하지 못한 항목은 질문으로 남깁니다. |
| `/commit` | 변경을 확인하고 영어 Conventional Commits 메시지로 커밋합니다. 푸시하지 않습니다. |
| `/pr` | 브랜치를 푸시하고 PR을 만듭니다. 제목은 영어, 본문은 한국어이며 생성 전에 확인받습니다. |
| `/wrap-up` | 전체 테스트 실행, 스펙 대조, 완료된 계획 문서 삭제, 완료 보고를 한 번에 처리합니다. |
| `spec-checker` | 구현을 스펙의 기준과 하나씩 대조해 충족, 미충족, 확인 불가를 근거와 함께 보고합니다. 파일을 수정하지 않습니다. |

| `spec-reviewer` | 구현 전에 사양 초안을 검토해 충돌, 검증할 수 없는 기준, 빠진 경우, 디렉터가 정할 질문을 보고합니다. |
| `design-checker` | 구현된 화면을 디자인 원본과 항목별로 대조해 불일치, 누락, 구현에만 있는 값을 보고합니다. 파일을 수정하지 않습니다. |

`/commit`과 `/pr`은 직접 실행할 때만 동작합니다. Claude가 스스로 실행하지 않습니다.

## 변경 워크플로우

`/change <요청>`으로 시작합니다. 진행 상태는 `docs/changes/<날짜>-<주제>.md`에 남고, 사람이 해야 하는 지점에서 멈춥니다.

| 단계 | 내용 | 멈추는 지점 |
|---|---|---|
| 1. 사양 | 기능 사양을 만들거나 고칩니다 | |
| 2. 리뷰 | `spec-reviewer`가 의견을 내고 디렉터가 방향을 정합니다 | 디렉터 결정 |
| 3. 문서 정리 | 사양에 설명, 수용 기준, 상태를 갖추고 구현 체크리스트를 만듭니다 | |
| 4. 디자인 | 화면에 영향이 있을 때만. 수정 요청을 만들어 올리고, 디렉터가 디자인 도구에서 작업한 뒤 내려받습니다 | 올리기 전 확인, 디렉터 작업 |
| 5. 구현 | TDD로 구현합니다. 화면과 무관한 부분은 디자인을 기다리지 않습니다 | |
| 6. 검증 | 테스트, `spec-checker`, `design-checker` | 미충족이 있으면 |
| 7. 문서 상태 | 검증된 수용 기준만 체크하고 사양 상태를 바꿉니다 | |
| 8. 커밋 정리 | 커밋 단위를 제안합니다. 커밋은 `/commit`으로 합니다 | 사용자 |

디자인 도구를 쓰는 프로젝트는 `PROJECT.md`의 "디자인 왕복" 항목에 올리고 내려받는 방법을 적어 둡니다. 오타나 한 줄 수정에는 이 흐름을 쓰지 않습니다.

## 종료 검사

지시로는 지켜지지 않는 규칙을 검사로 강제하는 장치입니다. Claude가 작업을 끝내려 할 때마다 `.claude/stop-checks.sh`가 실행되고, 실패하면 Claude는 끝내지 못하고 실패 내용을 받아 고치러 돌아갑니다.

- 설치 직후에는 예시가 주석으로만 들어 있어 아무 일도 하지 않습니다. 프로젝트에 맞는 검사 명령을 직접 적습니다.
- 턴이 끝날 때마다 실행되므로 몇 초 안에 끝나는 검사만 넣습니다.
- 같은 세션에서 연속 3회 실패하면 더 막지 않고 알립니다.
- `.claude/settings.json`이 이미 있던 프로젝트에는 훅 설정이 자동으로 들어가지 않습니다. 설치 때 출력되는 내용에서 `hooks` 부분을 직접 옮기세요.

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

- `CLAUDE.md`와 `.claude/` 아래 템플릿의 규칙, 스킬, 에이전트, 훅 파일을 교체합니다. 이 파일들을 프로젝트에서 직접 고쳤다면 그 내용은 사라집니다.
- 스택 규칙은 `--stacks`로 지정한 것만 갱신합니다. 설치된 스택을 자동으로 찾지 않습니다.
- `PROJECT.md`, `.claude/settings.json`, `.claude/stop-checks.sh`, 프로젝트에서 직접 추가한 규칙, 스킬, 에이전트 파일은 건드리지 않습니다.

## 저장소 구조

```
core/                공통 부분. 대상 프로젝트에 그대로 복사됩니다.
stacks/<스택>/
  rules/<스택>.md      paths 조건이 있는 스택 규칙
  settings.json      권한 조각 (선택)
  PROJECT.section.md PROJECT.md에 덧붙일 항목 (선택)
bin/init.py          조립 스크립트
tests/               내용물 형식과 스크립트 동작 테스트
docs/superpowers/specs/  설계 문서
experiments/         구조를 정할 때 쓴 실험 코드
```

## 스택 추가

`stacks/<이름>/` 디렉터리를 만들고 위 세 종류의 파일을 넣으면 `--stacks <이름>`으로 쓸 수 있습니다.

- 규칙 파일은 `paths:` frontmatter로 시작해야 합니다.
- `settings.json` 조각에는 `permissions.allow`만 넣습니다. 권한 목록은 공통 설정과 중복 없이 합쳐지고, 그 밖의 키가 공통 설정과 다른 값이면 설치가 오류로 멈춥니다.
- `tests/test_content.py`의 `STACK_NAMES`에 이름을 추가합니다.

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

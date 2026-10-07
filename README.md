# my-agent

여러 프로젝트에서 Claude Code가 같은 작업 규칙을 따르도록 하는 공통 환경 템플릿입니다. 공용 `CLAUDE.md`, 작업 규칙, 권한 설정을 이 저장소에서 관리하고 `bin/init.py`로 각 프로젝트에 설치합니다.

## 설치

Python 3.10 이상이 필요합니다. 외부 패키지는 쓰지 않습니다.

```bash
python3 bin/init.py <프로젝트 경로> --stacks web,backend
```

설치 후 프로젝트에 생긴 `PROJECT.md`의 각 항목을 채우면 됩니다. 프로젝트 고유 내용은 모두 `PROJECT.md`에 쓰고, `CLAUDE.md`는 고치지 않습니다.

| 옵션 | 동작 |
|---|---|
| `--stacks a,b` | 설치할 스택. 생략하면 공통 부분만 설치합니다. |
| `--dry-run` | 파일을 쓰지 않고 수행할 동작만 출력합니다. |
| `--update` | `CLAUDE.md`와 템플릿 규칙 파일만 최신으로 교체합니다. |

사용 가능한 스택은 `python-data`, `web`, `backend`, `mobile`입니다.

## 설치되는 파일

```
<프로젝트>/
├── CLAUDE.md                  # 공용 지침. PROJECT.md를 불러옵니다.
├── PROJECT.md                 # 프로젝트 정보. 직접 채웁니다.
└── .claude/
    ├── settings.json          # 권한 설정
    └── rules/
        ├── workflow.md        # 작업 절차
        ├── spec-driven.md     # 스펙 주도 개발
        ├── tdd.md             # 테스트 주도 개발
        ├── scope.md           # 변경 범위 통제
        ├── git.md             # Git과 커밋
        ├── communication.md   # 소통 방식
        └── <스택>.md           # 해당 경로의 파일을 다룰 때만 로드됩니다.
```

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

- `CLAUDE.md`와 `.claude/rules/`의 템플릿 규칙 파일을 교체합니다. 이 파일들을 프로젝트에서 직접 고쳤다면 그 내용은 사라집니다.
- 스택 규칙은 `--stacks`로 지정한 것만 갱신합니다. 설치된 스택을 자동으로 찾지 않습니다.
- `PROJECT.md`, `.claude/settings.json`, 프로젝트에서 직접 추가한 규칙 파일은 건드리지 않습니다.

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

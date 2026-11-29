# 공통 작업 지침

@PROJECT.md

- 프로젝트 정보(개요, 명령어, 구조, 규약)는 `PROJECT.md`가 기준이다. 코드와 다르면 임의로 한쪽에 맞추지 말고 사용자에게 알린다.
- `PROJECT.md`의 항목이 비어 있으면 추측하지 않는다. 코드에서 확인하거나 사용자에게 묻고, 확인한 내용을 `PROJECT.md`에 채우자고 제안한다.
- 세부 작업 규칙은 `.claude/rules/`에 있다. 작업 절차, 스펙 주도 개발, 사양서 구조, TDD, 변경 범위, Git, 소통 방식을 다룬다.
- 반복 작업은 `my-agent` 플러그인의 스킬을 쓴다: `/my-agent:change`(사양 변경부터 커밋 정리까지), `/my-agent:project-setup`(PROJECT.md 채우기), `/my-agent:commit`, `/my-agent:pr`, `/my-agent:wrap-up`(작업 마무리). 사양을 구현 전에 검토할 때는 `my-agent:spec-reviewer`, 구현을 스펙과 대조할 때는 `my-agent:spec-checker` 에이전트를 쓴다. 화면을 디자인 원본과 대조할 때는 `my-agent-design:design-checker` 에이전트를 쓴다(플러그인이 있을 때만).
- 작업을 끝낼 때 `.claude/stop-checks.sh`의 검사가 자동으로 실행되고, 실패하면 끝낼 수 없다. 반복해서 지켜지지 않는 규칙은 지시를 늘리지 말고 이 파일에 검사로 추가하자고 제안한다.
- 이 파일과 `.claude/rules/`의 템플릿 규칙은 템플릿 저장소가 관리하며 갱신 시 교체된다. 스킬, 에이전트, 훅은 `my-agent`와 `my-agent-design` 플러그인이 관리하며 플러그인 갱신으로 받는다. 프로젝트 고유 내용은 `PROJECT.md`에 쓴다.

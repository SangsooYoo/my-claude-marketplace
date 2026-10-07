#!/bin/sh
# 사양 검사. 모든 PR에서 가장 먼저 실행되고, 실패하면 다른 검사는 시작하지 않습니다.
# 몇 초 안에 끝나는 검사만 넣습니다. 종료 검사(.claude/stop-checks.sh)와 같은 검사를 두면
# 로컬에서 먼저 잡히고 CI는 마지막 확인이 됩니다.
set -e

# 사양의 규칙 ID: 중복, 접두사 불일치, 번호 ID, 수용 기준이 없는 규칙
if [ -f .claude/hooks/check-spec-ids.py ]; then
  python3 .claude/hooks/check-spec-ids.py
fi

# 프로젝트의 문서·디자인 검사를 여기에 추가합니다. 예:
# python3 scripts/build_design.py --check

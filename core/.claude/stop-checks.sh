#!/bin/sh
# Claude가 작업을 끝내려 할 때마다 실행되는 검사입니다.
# 여기 적은 명령이 하나라도 실패하면 Claude는 끝내지 못하고, 실패 내용을 받아 고치러 돌아갑니다.
# 같은 세션에서 연속 3회 실패하면 더 막지 않고 사용자에게 알립니다.
#
# 지시로는 지켜지지 않던 것을 검사로 바꿔 적는 자리입니다.
# - 턴이 끝날 때마다 실행되므로 몇 초 안에 끝나는 검사만 넣습니다. 전체 테스트는 /my-agent:wrap-up 에서 돌립니다.
# - 통과와 실패가 분명한 명령이어야 합니다. 실패할 때 무엇을 고쳐야 하는지 출력하게 만드세요.
# - 프로젝트 루트에서 실행됩니다.
#
# 이 파일은 프로젝트 소유입니다. 템플릿을 갱신해도 바뀌지 않습니다.
set -e

# 비밀값: 커밋되지 않은 변경에 개인키나 API 키 형식의 값이 들어갔는지 봅니다.
if [ -n "$CLAUDE_PLUGIN_ROOT" ] && command -v python3 >/dev/null 2>&1 \
   && [ -f "$CLAUDE_PLUGIN_ROOT/hooks/check-secrets.py" ]; then
  python3 "$CLAUDE_PLUGIN_ROOT/hooks/check-secrets.py"
fi

# 사양의 규칙 ID: 중복, 접두사 불일치, 번호 ID, 수용 기준이 없는 규칙을 잡습니다.
if [ -n "$CLAUDE_PLUGIN_ROOT" ] && [ -d docs/specs/features ] && command -v python3 >/dev/null 2>&1 \
   && [ -f "$CLAUDE_PLUGIN_ROOT/hooks/check-spec-ids.py" ]; then
  python3 "$CLAUDE_PLUGIN_ROOT/hooks/check-spec-ids.py"
fi

# 예: 사양과 디자인 산출물이 어긋나지 않았는지
# python3 scripts/build_design.py --check

# 예: 사양의 규칙 ID가 모두 디자인에 연결되어 있는지
# python3 scripts/check_requirement_links.py

# 예: 디자인 토큰에 없는 색을 코드에 직접 적었는지. 토큰 파일과 소스 경로는 프로젝트에 맞게 고칩니다.
# 주요 값만 지키고 나머지를 임의로 채우는 구현을 잡습니다. 간격과 글꼴 크기에도 같은 방식을 쓸 수 있습니다.
# stray=$(grep -rnoE '#[0-9a-fA-F]{6}\b' src --include='*.tsx' --include='*.css' | grep -v 'styles/tokens.css' || true)
# [ -z "$stray" ] || { echo "토큰에 없는 색을 직접 썼습니다. 토큰 변수를 쓰세요:"; echo "$stray"; exit 1; }

# 예: 타입 검사
# npx tsc --noEmit

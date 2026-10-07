#!/bin/sh
# 웹 검사. 웹 경로가 바뀐 PR에서만 실행됩니다(scripts/ci/changed.sh).
# 빠른 것부터 적습니다: 린트, 타입 검사, 단위 테스트, 빌드 순서.
# 로컬에서도 같은 명령으로 실행할 수 있습니다: sh scripts/ci/web.sh
set -e

# 아래 경고 두 줄을 지우고 검사 명령을 적으세요. 예:
# npm ci && npx tsc --noEmit && npm run lint && npm test && npm run build
echo "::warning::scripts/ci/web.sh 에 검사 명령이 없습니다. 이 영역은 검사되지 않고 있습니다."
exit 0

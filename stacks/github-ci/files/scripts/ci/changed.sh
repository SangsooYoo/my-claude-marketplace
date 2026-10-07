#!/bin/sh
# 바뀐 파일을 보고 어느 영역의 검사를 돌릴지 정합니다.
# 출력: backend=true|false, web=true|false, schema=true|false (한 줄에 하나)
# BASE_SHA 가 없으면(수동 실행) 모든 영역을 돌립니다.
#
# 아래 경로를 프로젝트 구조에 맞게 고치세요. 공백으로 구분하고, 경로의 앞부분과 비교합니다.
BACKEND_PATHS="backend/ server/ api/"
WEB_PATHS="web/ frontend/"
SCHEMA_PATHS="migrations/ db/ prisma/"
# 여기가 바뀌면 검사 자체가 바뀐 것이므로 모든 영역을 돌립니다.
ALWAYS_PATHS=".github/workflows/ scripts/ci/"

all() {
  echo "backend=$1"
  echo "web=$1"
  echo "schema=$1"
}

if [ -z "$BASE_SHA" ]; then
  all true
  exit 0
fi

files=$(git diff --name-only "$BASE_SHA"...HEAD) || { all true; exit 0; }

touched() {
  for prefix in $1; do
    if printf '%s\n' "$files" | grep -q "^$prefix"; then
      return 0
    fi
  done
  return 1
}

if touched "$ALWAYS_PATHS"; then
  all true
  exit 0
fi

flag() {
  if touched "$2"; then echo "$1=true"; else echo "$1=false"; fi
}

flag backend "$BACKEND_PATHS"
flag web "$WEB_PATHS"
flag schema "$SCHEMA_PATHS"

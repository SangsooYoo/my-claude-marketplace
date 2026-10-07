#!/bin/sh
# DB 스키마 검사. 마이그레이션이나 스키마 파일이 바뀐 PR에서만 실행됩니다.
#   1. 이미 병합된 마이그레이션을 고치거나 지우지 않았는가 (실패)
#   2. 컬럼·테이블 삭제 같은 파괴적 변경이 있는가 (경고만, 사람이 확인)
#   3. 빈 DB에 마이그레이션 전체가 적용되는가 (프로젝트가 채움)
#   4. 모델 정의와 마이그레이션이 어긋나지 않는가 (프로젝트가 채움)
#
# 마이그레이션 디렉터리를 프로젝트에 맞게 고치세요. 공백으로 구분합니다.
MIGRATION_PATHS="migrations/"

set -e

if [ -n "$BASE_SHA" ]; then
  # 1. 적용된 마이그레이션은 환경마다 이미 실행됐으므로, 고치면 환경별로 스키마가 달라집니다.
  # shellcheck disable=SC2086
  rewritten=$(git diff --name-status --diff-filter=MDR "$BASE_SHA"...HEAD -- $MIGRATION_PATHS)
  if [ -n "$rewritten" ]; then
    echo "이미 있는 마이그레이션 파일을 고치거나 지웠습니다. 새 마이그레이션을 추가하세요."
    printf '%s\n' "$rewritten"
    exit 1
  fi

  # 2. 막지는 않습니다. 되돌릴 수 없는 변경이라 PR에 표시해 사람이 확인하게 합니다.
  # shellcheck disable=SC2086
  for file in $(git diff --name-only --diff-filter=A "$BASE_SHA"...HEAD -- $MIGRATION_PATHS); do
    hits=$(grep -inE 'drop[ _](table|column)|truncate|remove_column|drop_index' "$file" || true)
    if [ -n "$hits" ]; then
      echo "::warning file=$file::파괴적 변경이 있습니다. 데이터 손실 여부를 확인하세요: $(printf '%s' "$hits" | head -n 3 | tr '\n' ' ')"
    fi
  done
else
  echo "BASE_SHA 가 없어 변경 비교 검사(1, 2)를 건너뜁니다."
fi

# 3. 빈 DB에 처음부터 적용. 워크플로의 services 주석을 풀고 명령을 적습니다. 예:
# DATABASE_URL=postgres://postgres:postgres@localhost:5432/postgres alembic upgrade head

# 4. 모델과 마이그레이션의 차이. 예:
# alembic check
# npx prisma migrate diff --from-migrations prisma/migrations --to-schema-datamodel prisma/schema.prisma --exit-code

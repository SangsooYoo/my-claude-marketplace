#!/bin/sh
# Stop hook: runs the project's checks when Claude is about to finish.
# A failing check blocks the stop (exit 2) and its output goes back to Claude.
# The checks themselves live in .claude/stop-checks.sh, which the project owns.

MAX_BLOCKS=3

project="${CLAUDE_PROJECT_DIR:-.}"
checks="$project/.claude/stop-checks.sh"
[ -f "$checks" ] || exit 0

# The counter is per session so that an unfixable check cannot hold a session open forever.
input=$(cat)
session=$(printf '%s' "$input" | sed -n 's/.*"session_id"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | tr -cd 'A-Za-z0-9_-')
state="${TMPDIR:-/tmp}/claude-stop-checks"
mkdir -p "$state"
counter="$state/${session:-unknown}"

output=$(cd "$project" && sh .claude/stop-checks.sh 2>&1)
status=$?

if [ "$status" -eq 0 ]; then
  rm -f "$counter"
  exit 0
fi

count=$(cat "$counter" 2>/dev/null || echo 0)
count=$((count + 1))

if [ "$count" -gt "$MAX_BLOCKS" ]; then
  rm -f "$counter"
  echo ".claude/stop-checks.sh 가 연속 ${MAX_BLOCKS}회 실패해 더 막지 않습니다. 검사는 여전히 실패 상태입니다." >&2
  printf '%s\n' "$output" | tail -n 20 >&2
  exit 1
fi

echo "$count" > "$counter"
{
  echo "작업을 끝내기 전에 통과해야 하는 검사가 실패했습니다 (.claude/stop-checks.sh, ${count}/${MAX_BLOCKS})."
  echo "원인을 고치세요. 고칠 수 없으면 이유를 사용자에게 보고하세요. 검사를 약하게 고쳐서 통과시키지 마세요."
  echo
  printf '%s\n' "$output" | tail -n 60
} >&2
exit 2

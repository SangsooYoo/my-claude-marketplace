#!/usr/bin/env python3
"""PreToolUse hook: ask the user before a destructive or irreversible shell command runs.

Reads the hook input on stdin. For a Bash command that matches one of the patterns
below it answers "ask", so the user confirms instead of the command running on its own.
It never blocks outright and never fails the tool call: on any error it stays silent.
"""
import json
import re
import sys

SEGMENT = r"[^|;&\n]*"

PATTERNS = [
    (rf"\bgit\b{SEGMENT}\bpush\b{SEGMENT}(\s--force\b|\s--force-with-lease\b|\s-f\b)", "git push --force: 원격 기록을 덮어씁니다"),
    (rf"\bgit\b{SEGMENT}\breset\b{SEGMENT}\s--hard\b", "git reset --hard: 커밋하지 않은 변경이 사라집니다"),
    (rf"\bgit\b{SEGMENT}\b(checkout|restore)\s+(--\s+)?\.(\s|$)", "git checkout/restore . : 작업 중인 변경을 모두 버립니다"),
    (rf"\bgit\b{SEGMENT}\bclean\b{SEGMENT}\s-[a-zA-Z]*f", "git clean -f: 추적하지 않는 파일을 지웁니다"),
    (rf"\bgit\b{SEGMENT}\bbranch\b{SEGMENT}\s-D\b", "git branch -D: 병합되지 않은 브랜치를 지웁니다"),
    (rf"\bgit\b{SEGMENT}\bfilter-(branch|repo)\b", "git filter-branch/filter-repo: 기록을 다시 씁니다"),
    (rf"\bgit\b{SEGMENT}\s--no-verify\b", "--no-verify: 커밋·푸시 훅을 건너뜁니다"),
    (r"(?i)\b(drop\s+(table|database|schema)|truncate\s+table)\b", "DROP/TRUNCATE: 데이터를 되돌릴 수 없이 지웁니다"),
    (r"\bchmod\b[^|;&\n]*\b777\b", "chmod 777: 모든 사용자에게 쓰기 권한을 줍니다"),
    (r"\bdocker\s+system\s+prune\b", "docker system prune: 이미지와 볼륨을 지웁니다"),
    (r"\bkubectl\s+delete\b", "kubectl delete: 클러스터의 리소스를 지웁니다"),
    (r"\bnpm\s+publish\b", "npm publish: 패키지를 공개 저장소에 올립니다"),
]

RM = re.compile(rf"\brm\b({SEGMENT})")
FLAG = re.compile(r"(?<!\S)(-{1,2})([A-Za-z-]+)")


def recursive_forced_rm(command):
    """True when an `rm` call carries both a recursive and a force flag, in any spelling."""
    for match in RM.finditer(command):
        recursive = force = False
        for dashes, name in FLAG.findall(match.group(1)):
            if dashes == "--":
                recursive |= name == "recursive"
                force |= name == "force"
            else:
                recursive |= "r" in name or "R" in name
                force |= "f" in name
        if recursive and force:
            return True
    return False


def reasons(command):
    found = []
    if recursive_forced_rm(command):
        found.append("rm -rf: 디렉터리를 확인 없이 통째로 지웁니다")
    for pattern, reason in PATTERNS:
        if re.search(pattern, command):
            found.append(reason)
    return found


def main():
    try:
        event = json.load(sys.stdin)
        if event.get("tool_name") != "Bash":
            return
        found = reasons(event.get("tool_input", {}).get("command") or "")
    except Exception:
        return
    if found:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": "되돌리기 어려운 명령입니다. " + " / ".join(found),
            }
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()

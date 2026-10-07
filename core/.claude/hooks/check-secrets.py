#!/usr/bin/env python3
"""Fail when uncommitted changes add something that looks like a credential.

Run from the project root. Scans lines added since HEAD (staged and unstaged) and
untracked files that are not gitignored. Only high-confidence formats are matched,
so a hit is worth stopping for. The matched text is never printed.

To accept a line on purpose (documentation, a fake value), end it with:
    secret-check: allow
"""
import re
import subprocess
import sys

ALLOW = "secret-check: allow"
PATTERNS = [
    ("개인키", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS 액세스 키", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub 토큰", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("Slack 토큰", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Google API 키", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe 비밀 키", re.compile(r"\bsk_live_[0-9A-Za-z]{20,}")),
    ("Anthropic API 키", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API 키", re.compile(r"\bsk-(proj-)?[A-Za-z0-9_-]{40,}")),
]
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")


def kinds(line):
    if ALLOW in line:
        return []
    return [name for name, pattern in PATTERNS if pattern.search(line)]


def added_lines():
    """Yield (path, line number, text) for every line added relative to HEAD."""
    diff = git("diff", "HEAD", "--unified=0", "--no-color", "--no-ext-diff")
    if diff.returncode != 0:  # no commits yet: everything staged is new
        diff = git("diff", "--cached", "--unified=0", "--no-color", "--no-ext-diff")
    path, number = None, 0
    for line in diff.stdout.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            match = HUNK.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path:
            yield path, number, line[1:]
            number += 1


def untracked_lines():
    listing = git("ls-files", "--others", "--exclude-standard", "-z")
    for path in filter(None, listing.stdout.split("\0")):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                for number, line in enumerate(handle, 1):
                    yield path, number, line
        except OSError:
            continue


def main():
    if git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        return 0
    problems = []
    for source in (added_lines(), untracked_lines()):
        for path, number, line in source:
            for kind in kinds(line):
                problems.append(f"{path}:{number}: {kind} 형식의 값이 있습니다.")
    if problems:
        print("비밀값 검사 실패: 커밋되지 않은 변경에 자격 증명으로 보이는 값이 있습니다.")
        print("\n".join(sorted(set(problems))))
        print(f"코드에서 지우고 환경 변수로 옮기세요. 가짜 값이면 그 줄 끝에 `{ALLOW}` 를 붙이세요.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

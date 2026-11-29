#!/usr/bin/env python3
"""Check requirement IDs in docs/specs/features.

Run from the project root. Exits 1 and prints `file:line: message` for each problem:
an ID outside its document's prefix, a duplicate ID, a numbered ID, a rule with no
acceptance criterion, or a criterion that points at a rule that does not exist.
"""
import re
import sys
from pathlib import Path

FEATURES = Path("docs/specs/features")
PREFIX = re.compile(r"^ID 접두사:\s*(\S+)\s*$")
RULE = re.compile(r"^- \*\*([^\s*:]+)\*\*:")
CRITERION = re.compile(r"^- \[[ xX]\] ([^\s:]+):")
NUMBERED = re.compile(r"^[A-Za-z]{0,2}\d+$")


def visible_lines(text):
    """Yield (line number, line) outside HTML comments."""
    in_comment = False
    for number, line in enumerate(text.splitlines(), 1):
        if in_comment:
            in_comment = "-->" not in line
            continue
        if "<!--" in line:
            in_comment = "-->" not in line.split("<!--", 1)[1]
            continue
        yield number, line


def check_file(path, seen, problems):
    prefix, section = None, None
    rules, criteria = {}, {}
    for number, line in visible_lines(path.read_text(encoding="utf-8")):
        where = f"{path}:{number}"
        match = PREFIX.match(line)
        if match:
            prefix = match.group(1)
        elif line.startswith("## "):
            section = line[3:].strip()
        elif section == "규칙" and line.startswith("- "):
            match = RULE.match(line)
            if not match:
                problems.append(f"{where}: 규칙에 ID가 없습니다. `- **<ID>**: <규칙>` 형식으로 쓰세요.")
                continue
            rule = match.group(1)
            rules[rule] = number
            if prefix is None:
                problems.append(f"{where}: 규칙보다 앞에 `ID 접두사: <접두사>` 줄이 있어야 합니다.")
            elif not rule.startswith(prefix + "-"):
                problems.append(f"{where}: {rule} 는 이 문서의 접두사 {prefix}- 로 시작해야 합니다.")
            if NUMBERED.match(rule.rsplit("-", 1)[-1]):
                problems.append(f"{where}: {rule} 의 마지막 부분이 번호입니다. 읽으면 뜻을 알 수 있는 이름을 쓰세요.")
            if rule in seen:
                problems.append(f"{where}: {rule} 는 {seen[rule]} 에 이미 있습니다. ID는 전체에서 하나여야 합니다.")
            else:
                seen[rule] = where
        elif section == "수용 기준" and line.startswith("- ["):
            match = CRITERION.match(line)
            if not match:
                problems.append(f"{where}: 수용 기준에 ID가 없습니다. `- [ ] <ID>: <기준>` 형식으로 쓰세요.")
                continue
            criteria.setdefault(match.group(1), number)
    for rule, number in rules.items():
        if rule not in criteria:
            problems.append(f"{path}:{number}: {rule} 에 대응하는 수용 기준이 없습니다.")
    for rule, number in criteria.items():
        if rule not in rules:
            problems.append(f"{path}:{number}: 수용 기준이 가리키는 {rule} 규칙이 이 문서에 없습니다.")


def main():
    if not FEATURES.is_dir():
        return 0
    seen, problems = {}, []
    for path in sorted(FEATURES.rglob("*.md")):
        check_file(path, seen, problems)
    if problems:
        print("사양 ID 검사 실패:")
        print("\n".join(problems))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

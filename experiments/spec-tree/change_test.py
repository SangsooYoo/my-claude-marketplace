#!/usr/bin/env python3
"""Change-accumulation test: do specs keep up when only code changes are requested?

    python3 change_test.py <workdir> [--reps 2] [--model sonnet]

Starts from the `tree` fixture (run `experiment.py build` first). Three change
requests are sent one after another, each in a fresh session, and none of them
mentions the specs. `rule` adds an instruction to CLAUDE.md to update the
feature spec and its history with every behaviour change; `norule` does not.
"""
import argparse
import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fixture

RULE = """
## 변경 반영

- 동작을 바꾸면 같은 작업 안에서 해당 기능 사양의 규칙을 고쳐 현재 동작과 맞춘다.
- 그 사양의 변경 이력에 날짜, 무엇을 바꿨는지, 이유를 한 줄 추가한다.
- 바뀐 규칙을 가리키는 다른 사양과 색인의 설명도 확인한다.
"""

CODE = {
    "src/cancellation/service.ts": """// 취소와 환불 구현. 규칙의 기준은 docs/specs/features/cancellation.md 이다.
export const FULL_REFUND_HOURS = 24;
export const HALF_REFUND_END_HOURS = 2;

export function refundRate(hoursBeforeStart: number): number {
  if (hoursBeforeStart >= FULL_REFUND_HOURS) return 1;
  if (hoursBeforeStart >= HALF_REFUND_END_HOURS) return 0.5;
  return 0;
}

export function isLateCancel(hoursBeforeStart: number): boolean {
  return hoursBeforeStart < HALF_REFUND_END_HOURS;
}
""",
    "src/penalty/service.ts": """// 패널티 구현. 규칙의 기준은 docs/specs/features/penalty.md 이다.
export const NO_SHOW_POINTS = 2;
export const LATE_CANCEL_POINTS = 1;
export const RESTRICTION_THRESHOLD = 3;
export const RESTRICTION_DAYS = 14;
export const POINT_LIFETIME_DAYS = 60;
""",
    "src/membership/service.ts": """// 멤버십 구현. 규칙의 기준은 docs/specs/features/membership.md 이다.
export const SILVER_DISCOUNT = 0.05;
export const GOLD_DISCOUNT = 0.1;
export const GOLD_MAX_BOOKINGS = 5;
export const GOLD_FEE_WAIVERS_PER_MONTH = 2;
""",
}

CHANGES = [
    "늦은 취소 기준을 이용 시작 2시간 전에서 3시간 전으로 바꿔줘.",
    "예약 제한 기간을 14일에서 10일로 줄여줘.",
    "골드 등급 할인율을 10%에서 12%로 올려줘.",
]

# (label, file, pattern that must match, pattern that must not match)
CHECKS = [
    ("코드: 취소", "src/cancellation/service.ts", r"HALF_REFUND_END_HOURS = 3\b", r"HALF_REFUND_END_HOURS = 2\b"),
    ("코드: 패널티", "src/penalty/service.ts", r"RESTRICTION_DAYS = 10\b", r"RESTRICTION_DAYS = 14\b"),
    ("코드: 멤버십", "src/membership/service.ts", r"GOLD_DISCOUNT = 0\.12\b", r"GOLD_DISCOUNT = 0\.1\b"),
    ("사양: 취소", "docs/specs/features/cancellation.md", r"3시간", r"2시간 (전|이내)"),
    ("사양: 패널티", "docs/specs/features/penalty.md", r"10일간", r"14일간"),
    ("사양: 멤버십", "docs/specs/features/membership.md", r"골드 12%", r"골드 10%"),
]
HISTORY = {"cancellation": "이력: 취소", "penalty": "이력: 패널티", "membership": "이력: 멤버십"}


def rules_section(text):
    return text.split("## 변경 이력")[0]


def history_lines(text):
    return [l for l in text.split("## 변경 이력")[-1].splitlines() if l.startswith("- ")]


def prepare(workdir, name, with_rule):
    root = workdir / "change" / name
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(workdir / "tree", root)
    for rel, text in CODE.items():
        (root / rel).write_text(text, encoding="utf-8")
    if with_rule:
        (root / "CLAUDE.md").write_text(fixture.CLAUDE_TREE + RULE, encoding="utf-8")
    return root


def run_sequence(workdir, name, with_rule, model):
    root = prepare(workdir, name, with_rule)
    cost = 0.0
    logs = workdir / "change-logs"
    logs.mkdir(exist_ok=True)
    for number, prompt in enumerate(CHANGES, 1):
        done = subprocess.run(
            ["claude", "-p", "--model", model, "--setting-sources", "project", "--strict-mcp-config",
             "--no-session-persistence", "--output-format", "json", "--permission-mode", "acceptEdits",
             "--max-budget-usd", "1", "--allowedTools", "Read", "Grep", "Glob", "Edit", "Write",
             "--disallowedTools", "Bash", "NotebookEdit", "Agent", "Task", "WebFetch", "WebSearch"],
            input=prompt, cwd=root, capture_output=True, text=True, timeout=900,
        )
        (logs / f"{name}.{number}.json").write_text(done.stdout, encoding="utf-8")
        try:
            cost += json.loads(done.stdout).get("total_cost_usd", 0.0)
        except json.JSONDecodeError:
            print(f"{name}: run failed: {done.stderr.strip()[:200]}")
    return name, root, cost


def evaluate(root):
    row = {}
    for label, rel, want, stale in CHECKS:
        text = (root / rel).read_text(encoding="utf-8")
        body = rules_section(text) if rel.endswith(".md") else text
        row[label] = bool(re.search(want, body)) and not re.search(stale, body)
    for feature, label in HISTORY.items():
        text = (root / f"docs/specs/features/{feature}.md").read_text(encoding="utf-8")
        row[label] = len(history_lines(text)) > len(fixture.FEATURES[feature]["history"])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("--reps", type=int, default=2)
    parser.add_argument("--model", default="sonnet")
    args = parser.parse_args()
    cells = [(f"{cond}.{rep}", cond == "rule") for cond in ("rule", "norule") for rep in range(1, args.reps + 1)]
    with ThreadPoolExecutor(max_workers=len(cells)) as pool:
        results = list(pool.map(lambda cell: run_sequence(args.workdir, cell[0], cell[1], args.model), cells))
    labels = [c[0] for c in CHECKS] + list(HISTORY.values())
    print("| 실행 | " + " | ".join(labels) + " | 비용 |")
    print("|---|" + "---|" * (len(labels) + 1))
    for name, root, cost in results:
        row = evaluate(root)
        print(f"| {name} | " + " | ".join("O" if row[label] else "X" for label in labels) + f" | ${cost:.2f} |")


if __name__ == "__main__":
    main()

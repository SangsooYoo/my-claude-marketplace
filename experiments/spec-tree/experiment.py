#!/usr/bin/env python3
"""Spec-tree experiment: does an index plus navigation rules cut what Claude reads?

    python3 experiment.py build <workdir>
    python3 experiment.py run <workdir> [--reps 2] [--model sonnet] [--jobs 4] [--only T1]
    python3 experiment.py analyze <workdir>

Two fixture projects are built with identical spec documents. `tree` adds
docs/specs/INDEX.md and navigation rules in CLAUDE.md; `flat` has neither.
Each task is run headless in both, isolated from user-level settings.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fixture

CONDITIONS = ("tree", "flat")
SPEC_ROOT = "docs/specs"
BLOCKED_TOOLS = ["Bash", "Edit", "Write", "NotebookEdit", "Agent", "Task", "WebFetch", "WebSearch"]


def feature_doc(name, data):
    lines = [f"# {data['title']}", "", f"코드: `src/{name}/`"]
    lines.append("관련 사양: " + ", ".join(f"[{r}]({r}.md)" for r in data["related"]))
    lines.append("관련 화면: " + ", ".join(f"[{s}](../screens/{s}.md)" for s in data["screens"]))
    lines += ["", "## 규칙", ""]
    lines += [f"{i}. {rule}" for i, rule in enumerate(data["rules"], 1)]
    lines += ["", "## 변경 이력", ""]
    lines += [f"- {entry}" for entry in data["history"]]
    return "\n".join(lines) + "\n"


def screen_doc(name, data):
    used = [f for f, d in fixture.FEATURES.items() if name in d["screens"]]
    lines = [f"# {data['title']} 화면", "", f"피그마: {data['figma']}", f"코드: `src/screens/{name}.tsx`", ""]
    lines += ["## 이 화면이 따르는 기능 사양", ""]
    lines += [f"- [{f}](../features/{f}.md) — {fixture.FEATURES[f]['summary']}" for f in used]
    lines += ["", "동작 규칙은 이 문서에 적지 않는다. 위 기능 사양이 기준이다."]
    return "\n".join(lines) + "\n"


def index_doc():
    lines = ["# 사양 색인", "", "## 기능", ""]
    for name, data in fixture.FEATURES.items():
        lines.append(f"- [{name}](features/{name}.md) — {data['summary']}. 관련: {', '.join(data['related'])}")
    lines += ["", "## 화면", ""]
    for name, data in fixture.SCREENS.items():
        used = [f for f, d in fixture.FEATURES.items() if name in d["screens"]]
        lines.append(f"- [{name}](screens/{name}.md) — {data['title']}. 기능: {', '.join(used)}")
    return "\n".join(lines) + "\n"


def build(workdir):
    for condition in CONDITIONS:
        root = workdir / condition
        files = {"CLAUDE.md": fixture.CLAUDE_TREE if condition == "tree" else fixture.CLAUDE_COMMON}
        for name, data in fixture.FEATURES.items():
            files[f"{SPEC_ROOT}/features/{name}.md"] = feature_doc(name, data)
            files[f"src/{name}/service.ts"] = (
                f"// {data['title']} 구현. 규칙의 기준은 docs/specs/features/{name}.md 이다.\n"
                f"export class {name.capitalize()}Service {{\n  // 구현 생략\n}}\n"
            )
        for name, data in fixture.SCREENS.items():
            files[f"{SPEC_ROOT}/screens/{name}.md"] = screen_doc(name, data)
            files[f"src/screens/{name}.tsx"] = f"// {data['title']} 화면. 사양: docs/specs/screens/{name}.md\n"
        if condition == "tree":
            files[f"{SPEC_ROOT}/INDEX.md"] = index_doc()
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    print(f"built {', '.join(CONDITIONS)} under {workdir}")


def run_one(workdir, condition, task, rep, model):
    out = workdir / "runs" / f"{task['id']}.{condition}.{rep}.jsonl"
    if out.exists() and out.stat().st_size:
        return f"cached {out.name}"
    command = [
        "claude", "-p",
        "--model", model,
        "--setting-sources", "project",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", "1",
        "--allowedTools", "Read", "Grep", "Glob",
        "--disallowedTools", *BLOCKED_TOOLS,
    ]
    done = subprocess.run(
        command, input=task["prompt"] + fixture.SUFFIX, cwd=workdir / condition,
        capture_output=True, text=True, timeout=900,
    )
    out.write_text(done.stdout, encoding="utf-8")
    return f"{'ok' if done.returncode == 0 else 'FAILED'} {out.name} {done.stderr.strip()[:200]}"


def run(workdir, reps, model, jobs, only):
    (workdir / "runs").mkdir(exist_ok=True)
    tasks = [t for t in fixture.TASKS if not only or t["id"].startswith(only)]
    cells = [(c, t, r) for t in tasks for c in CONDITIONS for r in range(1, reps + 1)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for line in pool.map(lambda cell: run_one(workdir, cell[0], cell[1], cell[2], model), cells):
            print(line, flush=True)


def squash(text):
    return re.sub(r"[\s,*`]", "", text)


def parse_run(path, root):
    """Reduce one stream-json transcript to the numbers the report needs."""
    read, searches, result, init = [], 0, None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            init = event
        elif event.get("type") == "assistant":
            for block in event["message"].get("content", []):
                if block.get("type") != "tool_use":
                    continue
                if block["name"] == "Read":
                    read.append(block["input"].get("file_path", ""))
                elif block["name"] in ("Grep", "Glob"):
                    searches += 1
        elif event.get("type") == "result":
            result = event
    if result is None:
        return None
    specs = sorted({p.split(f"{SPEC_ROOT}/", 1)[1] for p in read if f"{SPEC_ROOT}/" in p})
    usage = result.get("usage", {})
    return {
        "specs": specs,
        "features": sorted(Path(s).stem for s in specs if s.startswith("features/")),
        "spec_bytes": sum((root / SPEC_ROOT / s).stat().st_size for s in specs if (root / SPEC_ROOT / s).is_file()),
        "other_reads": len({p for p in read if f"{SPEC_ROOT}/" not in p}),
        "searches": searches,
        "turns": result.get("num_turns"),
        "tokens_in": sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
        "tokens_out": usage.get("output_tokens", 0),
        "cost": result.get("total_cost_usd", 0.0),
        "answer": result.get("result") or "",
        "error": bool(result.get("is_error")),
        "init": init,
    }


def analyze(workdir):
    corpus = {c: sum(p.stat().st_size for p in (workdir / c / SPEC_ROOT / "features").glob("*.md"))
              + sum(p.stat().st_size for p in (workdir / c / SPEC_ROOT / "screens").glob("*.md")) for c in CONDITIONS}
    rows, totals = [], {c: [] for c in CONDITIONS}
    for task in fixture.TASKS:
        for condition in CONDITIONS:
            for path in sorted((workdir / "runs").glob(f"{task['id']}.{condition}.*.jsonl")):
                data = parse_run(path, workdir / condition)
                if data is None:
                    rows.append(f"| {task['id']} | {condition} | 실행 실패 | | | | | | |")
                    continue
                missed = [f for f in task["required"] if f not in data["features"]]
                answer = squash(data["answer"])
                wrong = [fact for fact in task["facts"] if squash(fact) not in answer]
                extra = [f for f in data["features"] if f not in task["required"]]
                data.update(missed=missed, wrong=wrong, extra=extra, share=data["spec_bytes"] / corpus[condition])
                totals[condition].append(data)
                rows.append(
                    f"| {task['id']} | {condition} | {len(data['specs'])} | {data['share']:.0%} | {len(extra)} "
                    f"| {', '.join(missed) or '-'} | {', '.join(wrong) or '-'} | {data['tokens_in']:,} | ${data['cost']:.3f} |"
                )
    print("| 작업 | 조건 | 읽은 사양 문서 | 사양 분량 대비 | 불필요한 기능 사양 | 빠뜨린 필수 사양 | 답에서 빠진 사실 | 입력 토큰(누적) | 비용 |")
    print("|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    print("\n| 조건 | 실행 수 | 평균 읽은 문서 | 평균 사양 분량 | 평균 불필요 사양 | 필수 사양 누락 실행 | 사실 누락 실행 | 평균 입력 토큰 | 평균 턴 | 총 비용 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for condition, runs in totals.items():
        if not runs:
            continue
        n = len(runs)
        mean = lambda key: sum(len(r[key]) if isinstance(r[key], list) else r[key] for r in runs) / n
        print(
            f"| {condition} | {n} | {mean('specs'):.1f} | {mean('share'):.0%} | {mean('extra'):.1f} "
            f"| {sum(bool(r['missed']) for r in runs)} | {sum(bool(r['wrong']) for r in runs)} "
            f"| {mean('tokens_in'):,.0f} | {mean('turns'):.1f} | ${sum(r['cost'] for r in runs):.2f} |"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "run", "analyze"):
        sub.add_parser(name).add_argument("workdir", type=Path)
    runner = sub.choices["run"]
    runner.add_argument("--reps", type=int, default=2)
    runner.add_argument("--model", default="sonnet")
    runner.add_argument("--jobs", type=int, default=4)
    runner.add_argument("--only", default="")
    args = parser.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)
    if args.command == "build":
        build(args.workdir)
    elif args.command == "run":
        run(args.workdir, args.reps, args.model, args.jobs, args.only)
    else:
        analyze(args.workdir)


if __name__ == "__main__":
    sys.exit(main())

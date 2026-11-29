#!/usr/bin/env python3
"""Install the shared Claude environment template into a project.

    python3 bin/init.py <target> [--stacks a,b] [--update] [--dry-run]

Everything to install is assembled and validated in memory first, so a failure
never leaves a half-installed target behind.
"""
import argparse
import copy
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
STACKS = ROOT / "stacks"

CLAUDE = "CLAUDE.md"
SETTINGS = ".claude/settings.json"
PROJECT = "PROJECT.md"
RULES_DIR = ".claude/rules"
MANAGED_DIRS = (RULES_DIR, ".claude/skills", ".claude/agents", ".claude/hooks")
PERMISSION_LISTS = ("allow", "deny", "ask")
KEYED_MERGE_KEYS = ("enabledPlugins", "extraKnownMarketplaces")
IGNORED_NAMES = {".DS_Store"}

NOTICES = {
    "backend": (
        "backend 규칙은 backend/, api/, server/, migrations/ 경로와 .sql 파일에서만 로드됩니다. "
        "프로젝트 구조가 다르면 .claude/rules/backend.md의 paths를 고치세요."
    ),
}


class InitError(Exception):
    """A problem the user can fix; nothing has been written when it is raised."""


@dataclass
class Result:
    written: list = field(default_factory=list)
    replaced: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    pending_settings: str | None = None
    notices: list = field(default_factory=list)


def available_stacks(stacks_dir):
    if not stacks_dir.is_dir():
        return []
    return sorted(p.name for p in stacks_dir.iterdir() if p.is_dir() and not p.name.startswith("."))


def parse_stacks(raw):
    names = []
    for part in (raw or "").split(","):
        name = part.strip()
        if name and name not in names:
            names.append(name)
    return names


def merge_settings(base, fragment, source):
    """Return base with fragment merged in.

    Permission lists are unioned in order. `enabledPlugins` and `extraKnownMarketplaces`
    are merged key by key, conflicting only when the same key holds a different value.
    Any other key that is already set to a different value is a conflict, because
    there is no safe way to pick one.
    """
    merged = copy.deepcopy(base)
    for key, value in fragment.items():
        if key == "permissions" and isinstance(value, dict) and isinstance(merged.get(key, {}), dict):
            permissions = merged.setdefault(key, {})
            for name, entry in value.items():
                current = permissions.get(name, [])
                if name in PERMISSION_LISTS and isinstance(entry, list) and isinstance(current, list):
                    permissions[name] = current
                    for item in entry:
                        if item not in current:
                            current.append(item)
                elif name in permissions and permissions[name] != entry:
                    raise InitError(f"{source}: 'permissions.{name}' 값이 기존 설정과 충돌합니다.")
                else:
                    permissions[name] = copy.deepcopy(entry)
        elif key in KEYED_MERGE_KEYS and isinstance(value, dict) and isinstance(merged.get(key, {}), dict):
            target = merged.setdefault(key, {})
            for name, entry in value.items():
                if name in target and target[name] != entry:
                    raise InitError(f"{source}: '{key}.{name}' 값이 기존 설정과 충돌합니다.")
                target[name] = copy.deepcopy(entry)
        elif key in merged and merged[key] != value:
            raise InitError(f"{source}: '{key}' 값이 기존 설정과 충돌합니다.")
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _load_settings(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise InitError(f"{path}: 올바른 JSON이 아닙니다 ({error}).") from error
    if not isinstance(data, dict):
        raise InitError(f"{path}: 최상위 값이 객체여야 합니다.")
    return data


def assemble(stacks, core_dir, stacks_dir):
    """Return {relative path: content} for everything the template would install."""
    files = {}
    for path in sorted(core_dir.rglob("*")):
        if path.is_file() and path.name not in IGNORED_NAMES:
            files[path.relative_to(core_dir).as_posix()] = path.read_text(encoding="utf-8")

    settings = _load_settings(core_dir / SETTINGS) if SETTINGS in files else {}
    for name in stacks:
        stack = stacks_dir / name
        for rule in sorted((stack / "rules").glob("*.md")):
            files[f"{RULES_DIR}/{rule.name}"] = rule.read_text(encoding="utf-8")
        for path in sorted((stack / "files").rglob("*")):
            if not path.is_file() or path.name in IGNORED_NAMES:
                continue
            rel = path.relative_to(stack / "files").as_posix()
            text = path.read_text(encoding="utf-8")
            if files.get(rel, text) != text:
                raise InitError(f"stacks/{name}/files/{rel}: 다른 모듈이나 코어가 같은 경로에 다른 내용을 설치합니다.")
            files[rel] = text
        section = stack / "PROJECT.section.md"
        if section.is_file():
            body = files.get(PROJECT, "").rstrip("\n")
            addition = section.read_text(encoding="utf-8").strip("\n")
            files[PROJECT] = (body + "\n\n" if body else "") + addition + "\n"
        fragment = stack / "settings.json"
        if fragment.is_file():
            settings = merge_settings(settings, _load_settings(fragment), f"stacks/{name}/settings.json")

    if settings or SETTINGS in files:
        files[SETTINGS] = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    return files


def _check_parents(target, rel):
    for parent in Path(rel).parents:
        path = target / parent
        if (path.exists() or path.is_symlink()) and not path.is_dir():
            raise InitError(f"{path}: 디렉터리가 있어야 할 자리에 파일이 있습니다.")


def _is_managed(rel):
    """Files the template owns outright, which --update may replace."""
    return rel == CLAUDE or rel.startswith(tuple(f"{directory}/" for directory in MANAGED_DIRS))


def run(target, stacks, *, update=False, dry_run=False, core_dir=CORE, stacks_dir=STACKS):
    target = Path(target)
    if not target.is_dir():
        raise InitError(f"대상 경로가 없거나 디렉터리가 아닙니다: {target}")
    stacks = list(dict.fromkeys(stacks))
    known = available_stacks(stacks_dir)
    unknown = [name for name in stacks if name not in known]
    if unknown:
        raise InitError(f"알 수 없는 스택: {', '.join(unknown)}. 사용 가능한 스택: {', '.join(known)}")

    files = assemble(stacks, core_dir, stacks_dir)
    if update:
        files = {rel: text for rel, text in files.items() if _is_managed(rel)}
    result = Result(notices=[NOTICES[name] for name in stacks if name in NOTICES])
    to_write = []
    for rel, text in files.items():
        _check_parents(target, rel)
        dest = target / rel
        if update and dest.is_file():
            if dest.read_text(encoding="utf-8") == text:
                result.skipped.append(rel)
            else:
                result.replaced.append(rel)
                to_write.append((dest, text))
        elif update and dest.exists():
            raise InitError(f"{dest}: 파일이 있어야 할 자리에 디렉터리가 있습니다.")
        elif dest.exists() or dest.is_symlink():
            result.skipped.append(rel)
            if rel == SETTINGS and (not dest.is_file() or dest.read_text(encoding="utf-8") != text):
                result.pending_settings = text
        else:
            result.written.append(rel)
            to_write.append((dest, text))

    if not dry_run:
        for dest, text in to_write:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
    return result


def _report(result, update, dry_run):
    if dry_run:
        print("[dry-run] 파일을 쓰지 않고 수행할 동작만 보여줍니다.")
    for rel in result.written:
        print(f"작성: {rel}")
    for rel in result.replaced:
        print(f"교체: {rel}")
    for rel in result.skipped:
        print(f"건너뜀({'변경 없음' if update else '이미 있음'}): {rel}")
    if result.pending_settings is not None:
        print(f"\n{SETTINGS}이 이미 있어 병합하지 않았습니다. 필요한 항목을 직접 반영하세요:")
        print(result.pending_settings, end="")
    for notice in result.notices:
        print(f"\n안내: {notice}")
    if PROJECT in result.written:
        print(f"\n다음 단계: {PROJECT}의 각 항목을 채우세요.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Claude 공통 환경 템플릿을 프로젝트에 설치합니다.")
    parser.add_argument("target", help="설치할 프로젝트 디렉터리")
    parser.add_argument("--stacks", help=f"쉼표로 구분한 스택 이름 ({', '.join(available_stacks(STACKS))})")
    parser.add_argument(
        "--update",
        action="store_true",
        help=f"{CLAUDE}와 템플릿의 규칙, 스킬, 에이전트, 훅 파일만 최신으로 교체 (스택 규칙은 --stacks로 지정)",
    )
    parser.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 수행할 동작만 출력")
    args = parser.parse_args(argv)
    try:
        result = run(
            Path(args.target).expanduser(),
            parse_stacks(args.stacks),
            update=args.update,
            dry_run=args.dry_run,
        )
    except InitError as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    _report(result, args.update, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""NanoMemory Markdown-backed memory CLI."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import re
import sys
from typing import Sequence


SECTIONS = ("working", "episodic", "semantic")
INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

LIMIT_WORKING = 20
LIMIT_LONG_TERM = 50
ENTRY_CHAR_LIMIT = 200


def date_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def memory_root(args: argparse.Namespace) -> Path:
    root = Path(args.memory_root).expanduser() if args.memory_root else Path.cwd() / "memory"
    return root.resolve()


def safe_name(value: str | None, field: str) -> str:
    if value is None:
        raise ValueError(f"--{field} is required")
    name = value.strip()
    if not name:
        raise ValueError(f"--{field} cannot be empty")
    if name in {".", ".."} or INVALID_NAME.search(name):
        raise ValueError(
            f"--{field} must be a simple file name without path separators or reserved characters"
        )
    return name


def ensure_layout(root: Path) -> None:
    for section in SECTIONS:
        (root / section).mkdir(parents=True, exist_ok=True)
    long_term_path(root, "episodic").touch(exist_ok=True)
    long_term_path(root, "semantic").touch(exist_ok=True)


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def append_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def content_from_args(args: argparse.Namespace, allow_empty: bool = False) -> str:
    has_text = args.text is not None
    has_file = args.from_file is not None
    if has_text == has_file:
        raise ValueError("provide exactly one of --text or --from-file")

    if has_file:
        if args.from_file == "-":
            content = sys.stdin.read()
        else:
            content = Path(args.from_file).expanduser().read_text(encoding="utf-8")
    else:
        content = args.text

    content = content.strip()
    if not content and not allow_empty:
        raise ValueError("content cannot be empty")
    return content


def working_path(root: Path, project: str) -> Path:
    return root / "working" / project / "working.md"


def long_term_path(root: Path, section: str) -> Path:
    return root / section / f"{section}.md"


def resolve_store_path(root: Path, store: str, project: str | None) -> Path:
    if store == "working":
        if not project:
            raise ValueError("--project is required when --store is 'working'")
        return working_path(root, safe_name(project, "project"))
    return long_term_path(root, store)


def memory_line(body: str) -> str:
    normalized = " ".join(body.split())
    return f"{date_stamp()}: {normalized}\n"


def read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8").splitlines(keepends=True)


def entry_lines(lines: list[str]) -> list[str]:
    return [l for l in lines if l.strip()]


def check_entry_length(body: str) -> None:
    normalized = " ".join(body.split())
    if len(normalized) > ENTRY_CHAR_LIMIT:
        raise ValueError(
            f"entry is too long ({len(normalized)} chars). "
            f"Keep entries under {ENTRY_CHAR_LIMIT} characters "
            f"(~100 CJK characters or ~200 English words)."
        )


def warn_if_over_limit(path: Path, label: str, limit: int) -> None:
    count = len(entry_lines(read_lines(path)))
    if count > limit:
        print(
            f"warning: {label} has {count} entries (limit {limit}). "
            f"Use 'delete' to remove stale entries or consolidate before writing more.",
            file=sys.stderr,
        )


def command_init(args: argparse.Namespace) -> int:
    root = memory_root(args)
    ensure_layout(root)
    print(f"Initialized NanoMemory at {root}")
    for section in SECTIONS:
        print(f"- {section}: {root / section}")
    return 0


def command_read(args: argparse.Namespace) -> int:
    root = memory_root(args)
    store = args.store
    if store == "working":
        project = safe_name(args.project, "project")
        path = working_path(root, project)
        label = f"working memory for '{project}'"
    else:
        path = long_term_path(root, store)
        label = f"{store} memory"

    if not path.exists():
        print(f"No {label} found.")
        return 0
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        print(f"No {label} found.")
        return 0
    print(text, end="")
    return 0


def command_write(args: argparse.Namespace) -> int:
    root = memory_root(args)
    ensure_layout(root)
    store = args.store
    path = resolve_store_path(root, store, args.project)
    body = content_from_args(args)
    check_entry_length(body)
    append_file(path, memory_line(body))
    limit = LIMIT_WORKING if store == "working" else LIMIT_LONG_TERM
    label = f"working memory for '{args.project}'" if store == "working" else f"{store} memory"
    warn_if_over_limit(path, label, limit)
    print(f"Wrote to {label}: {path}")
    return 0


def command_delete(args: argparse.Namespace) -> int:
    root = memory_root(args)
    store = args.store
    path = resolve_store_path(root, store, args.project)
    label = f"working memory for '{args.project}'" if store == "working" else f"{store} memory"

    lines = read_lines(path)
    if not lines:
        print(f"No {label} found.")
        return 0

    timestamps: list[str] = args.timestamp
    to_delete: set[int] = set()
    for ts in timestamps:
        prefix = f"{ts}: "
        matched = [i for i, line in enumerate(lines) if line.startswith(prefix)]
        if not matched:
            print(f"warning: no entry found with timestamp '{ts}'", file=sys.stderr)
        else:
            to_delete.update(matched)

    if not to_delete:
        return 0

    # Delete from highest index to lowest to avoid index shift
    for i in sorted(to_delete, reverse=True):
        del lines[i]

    write_file(path, "".join(lines))
    print(f"Deleted {len(to_delete)} entry/entries from {label}.")
    return 0



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage NanoMemory Markdown memory files.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--memory-root",
        help="Memory root directory. Defaults to ./memory in the current working directory.",
    )

    content = argparse.ArgumentParser(add_help=False)
    content.add_argument("--text", help="Memory body text.")
    content.add_argument("--from-file", help="Read memory body from a UTF-8 file, or '-' for stdin.")

    store_arg = argparse.ArgumentParser(add_help=False)
    store_arg.add_argument(
        "--store", required=True, choices=["working", "episodic", "semantic"],
        help="Memory store to target.",
    )
    store_arg.add_argument("--project", help="Project name (required when --store is 'working').")

    init_parser = subparsers.add_parser("init", parents=[common], help="Create memory directories.")
    init_parser.set_defaults(func=command_init)

    read_parser = subparsers.add_parser(
        "read", parents=[common, store_arg], help="Read a memory store."
    )
    read_parser.set_defaults(func=command_read)

    write_parser = subparsers.add_parser(
        "write", parents=[common, store_arg, content],
        help="Append an entry to a memory store.",
    )
    write_parser.set_defaults(func=command_write)

    delete_parser = subparsers.add_parser(
        "delete", parents=[common, store_arg],
        help="Delete entries from a memory store by timestamp.",
    )
    delete_parser.add_argument(
        "--timestamp", action="append", required=True, metavar="YYYY-MM-DD HH:MM:SS",
        help="Timestamp of the entry to delete. Repeat to delete multiple entries.",
    )
    delete_parser.set_defaults(func=command_delete)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

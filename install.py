#!/usr/bin/env python3
"""Install or update the PRD agents and the prd-pipeline skill.

    python3 install.py                    into ~/.claude (all projects)
    python3 install.py --project <dir>    into <dir>/.claude (that project only)
    python3 install.py --check            show what differs, change nothing (exit 1 when something does)
    python3 install.py --force            also replace files that were edited in the installed copy

This repository is the source. The installed copy is output: edit here, then run this again.
The installer records what it wrote, so it can tell an old version from a local edit, and
removes files that the repository no longer has. It touches no other file in the target.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

# What gets installed. A new component type (hooks, commands, another skill) is added here.
SOURCES = ("agents/prd-*.md", "skills/prd-pipeline/**/*")
IGNORED_NAMES = {"__pycache__", ".DS_Store"}
MANIFEST = "skills/prd-pipeline/.installed"
VALIDATOR = "skills/prd-pipeline/scripts/validate-prd-pipeline.py"


def source_files(source: Path) -> list[str]:
    """Return every file to install, relative to the repository."""
    return sorted(
        path.relative_to(source).as_posix()
        for pattern in SOURCES
        for path in source.glob(pattern)
        if path.is_file() and path.name != Path(MANIFEST).name and not IGNORED_NAMES & set(path.parts)
    )


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(target: Path) -> dict[str, str]:
    """Return path -> digest of the last install. Paths outside the installed folders are ignored."""
    path = target / MANIFEST
    if not path.is_file():
        return {}
    entries = (line.split("  ", 1) for line in path.read_text(encoding="utf-8").splitlines() if "  " in line)
    return {
        name: value
        for value, name in entries
        if name.startswith(("agents/prd-", "skills/prd-pipeline/")) and ".." not in Path(name).parts
    }


def compare(source: Path, target: Path) -> dict[str, list[str]]:
    """Sort files into new, changed, removed (dropped here) and edited (changed in the installed copy)."""
    files = source_files(source)
    recorded = read_manifest(target)
    result: dict[str, list[str]] = {"new": [], "changed": [], "removed": [], "edited": []}
    for name in files:
        installed = target / name
        if not installed.is_file():
            result["new"].append(name)
        elif digest(installed) != digest(source / name):
            result["changed" if digest(installed) == recorded.get(name) else "edited"].append(name)
    for name in sorted(recorded.keys() - set(files)):
        if (target / name).is_file():
            result["removed" if digest(target / name) == recorded[name] else "edited"].append(name)
    return result


def apply(source: Path, target: Path, changes: dict[str, list[str]]) -> None:
    files = source_files(source)
    for name in changes["new"] + changes["changed"] + changes["removed"] + changes["edited"]:
        if name in files:
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / name, target / name)
        else:
            (target / name).unlink()
    (target / MANIFEST).parent.mkdir(parents=True, exist_ok=True)
    (target / MANIFEST).write_text("".join(f"{digest(source / name)}  {name}\n" for name in files), encoding="utf-8")


def main(argv: list[str] | None = None, *, source: Path = Path(__file__).resolve().parent, home: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install or update the PRD agents and the prd-pipeline skill.")
    parser.add_argument("--project", type=Path, metavar="DIR", help="install into DIR/.claude instead of ~/.claude")
    parser.add_argument("--check", action="store_true", help="show what differs and change nothing")
    parser.add_argument("--force", action="store_true", help="also replace files edited in the installed copy")
    args = parser.parse_args(argv)

    if args.project is not None and not args.project.is_dir():
        print(f"{args.project} is not a directory.", file=sys.stderr)
        return 2
    target = (args.project.resolve() if args.project is not None else home or Path.home()) / ".claude"
    changes = compare(source, target)
    total = sum(map(len, changes.values()))

    for kind, names in changes.items():
        for name in names:
            print(f"  {kind:<8} {name}")
    if args.check:
        print(f"{target}: {'up to date' if not total else f'{total} file(s) differ'}")
        return 1 if total else 0
    if changes["edited"] and not args.force:
        print(
            f"\nNothing was installed. The files marked 'edited' in {target} differ from the last install,\n"
            "or were copied there by hand. Bring edits you want to keep into this repository first.\n"
            "Then run again with --force to replace them.",
            file=sys.stderr,
        )
        return 1

    apply(source, target, changes)
    check = subprocess.run(
        [sys.executable, "-B", str(target / VALIDATOR), "package", "--skill-root", str(target / "skills/prd-pipeline")],
        capture_output=True,
        text=True,
    )
    if check.returncode != 0:
        print(f"Installed, but the package validator failed:\n{check.stdout}{check.stderr}", file=sys.stderr)
        return 1
    print(f"{target}: {f'{total} file(s) updated' if total else 'already up to date'}, package valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

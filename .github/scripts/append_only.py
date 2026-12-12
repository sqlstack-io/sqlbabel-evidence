"""Check that a change only adds to recorded evidence, never deletes or rewrites it.

usage: append_only.py BASE   (in the evidence checkout, with full history)

Recorded evidence is every file under a results, repeats or receipts folder, and every withdrawn.jsonl
or inputs.jsonl. Between BASE and HEAD such a file may be added, or grow: its new bytes must start with
its bytes at BASE, or with its recorded bytes, the longest chain of its versions each of which only
appends to the one before. That lets a change restore a file an earlier commit rewrote, and nothing
else. A deleted, renamed or rewritten file fails. SQLBabel's pin check applies the
same rule when a pin moves, so a rewrite that passed here would block every later pin move.
"""

import subprocess
import sys
from pathlib import PurePosixPath

FOLDERS = {"receipts", "repeats", "results"}
NAMES = {"withdrawn.jsonl", "inputs.jsonl"}


def git(*arguments: str) -> bytes:
    return subprocess.run(["git", *arguments], check=True, capture_output=True).stdout


def recorded(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return parts[-1] in NAMES or not FOLDERS.isdisjoint(parts[:-1])


def recorded_bytes(path: str) -> bytes:
    """The file's recorded bytes: its history's longest append-only chain, skipping rewrites."""
    recorded = b""
    for commit in reversed(git("log", "--format=%H", "--", path).split()):
        try:
            version = git("show", f"{commit.decode()}:{path}")
        except subprocess.CalledProcessError:
            continue
        if version.startswith(recorded):
            recorded = version
    return recorded


def problems(base: str) -> list[str]:
    fields = git("diff", "--no-renames", "--name-status", "-z", base, "HEAD").split(b"\0")
    found = []
    for status, raw in zip(fields[0:-1:2], fields[1::2]):
        path = raw.decode()
        if not recorded(path) or status == b"A":
            continue
        if status != b"M":
            found.append(f"{path}: recorded evidence is append-only, but it was deleted")
            continue
        after = git("show", f"HEAD:{path}")
        if after.startswith(git("show", f"{base}:{path}")) or after.startswith(recorded_bytes(path)):
            continue
        found.append(
            f"{path}: recorded evidence is append-only, but it was rewritten; "
            "a re-record gets a new case or repeat file"
        )
    return found


def main() -> None:
    found = problems(sys.argv[1])
    for problem in found:
        print(problem)
    if found:
        sys.exit(f"append-only: {len(found)} recorded files deleted or rewritten")
    print("append-only: every recorded file was only added to")


if __name__ == "__main__":
    main()

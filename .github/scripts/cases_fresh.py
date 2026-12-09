"""Check that every syntax cases file a pull request touches is what SQLBabel's builder writes from its receipts.

usage: cases_fresh.py plan   (in the evidence checkout; writes dialects= and builder= to GITHUB_OUTPUT)
       cases_fresh.py check  (in the SQLBabel checkout; reads DIALECTS and EVIDENCE)

plan lists the dialects whose syntax/<dialect>/ the pull request changes and resolves the SQLBabel
commit to build with: the full SHA of a `Builder: <sha>` line in the pull request body, or else the head
of SQLBabel's main. check requires a SQLBabel branch to contain that commit, then runs its builder for
each dialect with --check against the pull request's evidence. The dialects and the Snowflake families come from SQLBabel's Makefile.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

SQLBABEL = "https://github.com/sqlstack-io/sqlbabel"
BUILDER_LINE = re.compile(r"^Builder:\s*(\S+)\s*$", re.MULTILINE)
FULL_SHA = re.compile(r"[0-9a-f]{40}")


def run(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def plan() -> None:
    base = os.environ["BASE_SHA"]
    changed = run("git", "diff", "--name-only", f"{base}...HEAD").splitlines()
    dialects = sorted({path.split("/")[1] for path in changed if path.startswith("syntax/") and path.count("/") >= 2})
    write_plan("cases-fresh", dialects)


def write_plan(check: str, dialects: list[str]) -> None:
    """Write `dialects` and the SQLBabel commit to build with to GITHUB_OUTPUT: a `Builder: <sha>` line's full SHA, or main's head."""
    named = BUILDER_LINE.findall(os.environ.get("PR_BODY") or "")
    if len(named) > 1:
        sys.exit(f"{check}: the body names {len(named)} Builder lines; name one")
    if named and not FULL_SHA.fullmatch(named[0]):
        sys.exit(f"{check}: Builder must be a full 40-character SQLBabel commit SHA, not {named[0]!r}")
    builder = named[0] if named else run("git", "ls-remote", SQLBABEL, "refs/heads/main").split()[0]
    source = "the Builder line" if named else "SQLBabel main's head"
    print(f"{check}: dialects touched: {' '.join(dialects) or 'none'}", file=sys.stderr)
    print(f"{check}: builder {builder}, from {source}", file=sys.stderr)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"dialects={' '.join(dialects)}\nbuilder={builder}\n")


def makefile_words(makefile: str, name: str) -> list[str]:
    found = re.search(rf"^{name}\s*\??=\s*(.+)$", makefile, re.MULTILINE)
    if found is None:
        sys.exit(f"cases-fresh: SQLBabel's Makefile defines no {name}")
    return found.group(1).split()


def on_branch(builder: str, check: str = "cases-fresh") -> None:
    """Exit unless a branch of SQLBabel contains `builder`: a SHA reachable only through a pull request ref is unreviewed."""
    listed = subprocess.run(["git", "branch", "-r", "--contains", builder], capture_output=True, text=True)
    branches = [line.strip() for line in listed.stdout.splitlines() if "->" not in line]
    if listed.returncode != 0 or not branches:
        sys.exit(f"{check}: builder {builder} is on no SQLBabel branch; name a commit on main or on the paired pull request's branch")
    shown = "origin/main" if "origin/main" in branches else branches[0]
    print(f"{check}: builder {builder} is on {shown} and {len(branches) - 1} other branches", flush=True)


def check() -> None:
    on_branch(os.environ["BUILDER"])
    evidence = Path(os.environ["EVIDENCE"]) / "syntax"
    makefile = Path("Makefile").read_text(encoding="utf-8")
    builders = makefile_words(makefile, "DIALECT_CASE_DIALECTS")
    failed: list[str] = []
    for dialect in os.environ["DIALECTS"].split():
        tree = evidence / dialect
        if dialect == "snowflake":
            families = makefile_words(makefile, "SYNTAX_FAMILIES")
            arguments = ["scripts.build_syntax_cases", "--check", "--evidence", str(tree),
                         "--receipts", str(tree / "receipts"), "--held", "coverage/syntax/held.jsonl", *families]
        elif dialect in builders:
            arguments = [f"scripts.build_syntax_obligations_{dialect}", "--check", "--evidence", str(tree)]
        else:
            sys.exit(f"cases-fresh: SQLBabel has no cases builder for syntax/{dialect}/; add one before recording it")
        print(f"cases-fresh: {dialect}: python -m {' '.join(arguments)}", flush=True)
        if subprocess.run(["uv", "run", "--no-project", "python", "-m", *arguments]).returncode != 0:
            failed.append(dialect)
    if failed:
        sys.exit(f"cases-fresh: stale cases in {' '.join(failed)}: rebuild them with the receipts present and push")
    print("cases-fresh: every touched cases file is what the builder writes")


if __name__ == "__main__":
    {"plan": plan, "check": check}[sys.argv[1]]()

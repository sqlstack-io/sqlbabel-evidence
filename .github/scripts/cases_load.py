"""Check that SQLBabel loads every translation cases folder a pull request touches.

usage: cases_load.py plan   (in the evidence checkout; writes dialects= and builder= to GITHUB_OUTPUT)
       cases_load.py check  (in the SQLBabel checkout; reads DIALECTS, BUILDER, EVIDENCE and CLI)

plan lists the dialects whose convert/<dialect>/cases/ the change touches and resolves the SQLBabel
commit to build with as cases_fresh.py does: a `Builder: <sha>` line in the pull request body, or else
the head of SQLBabel's main. check requires a SQLBabel branch to contain that commit, then runs the
command line built there, `sqlbabel pending`, over each dialect's cases and results under that
dialect's policy. A case file the loader rejects, such as one missing a required input or expecting a
divergence the policy does not declare, fails the check; cases without a result are only reported.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from cases_fresh import on_branch, run, write_plan


def plan() -> None:
    base = os.environ["BASE_SHA"]
    changed = run("git", "diff", "--name-only", f"{base}...HEAD").splitlines()
    parts = [path.split("/") for path in changed]
    dialects = sorted({p[1] for p in parts if len(p) > 3 and p[0] == "convert" and p[2] == "cases"})
    write_plan("cases-load", dialects)


def check() -> None:
    on_branch(os.environ["BUILDER"], "cases-load")
    evidence = Path(os.environ["EVIDENCE"]) / "convert"
    cli = Path(os.environ["CLI"])
    environment = {**os.environ, "LD_LIBRARY_PATH": str(cli)}
    failed: list[str] = []
    for dialect in os.environ["DIALECTS"].split():
        policy = Path("crates/sqlbabel-policy") / ("policy.toml" if dialect == "snowflake" else f"policy-{dialect}.toml")
        if not policy.is_file():
            sys.exit(f"cases-load: SQLBabel has no policy for convert/{dialect}/ at {policy}; add one before recording it")
        with tempfile.TemporaryDirectory() as pending:
            arguments = [str(cli / "sqlbabel"), "pending", "--evidence", str(policy),
                         "--cases", str(evidence / dialect / "cases"), "--results", str(evidence / dialect / "results"),
                         "--out", pending]
            print(f"cases-load: {dialect}: {' '.join(arguments[1:-2])}", flush=True)
            if subprocess.run(arguments, env=environment).returncode != 0:
                failed.append(dialect)
    if failed:
        sys.exit(f"cases-load: SQLBabel cannot load the cases of {' '.join(failed)}, which may include cases already on main; fix them, or name the paired SQLBabel commit in a Builder line")
    print("cases-load: SQLBabel loads every touched cases folder")


if __name__ == "__main__":
    {"plan": plan, "check": check}[sys.argv[1]]()

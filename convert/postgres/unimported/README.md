# Unimported PostgreSQL recordings

Raw recorder journals that SQLBabel's import never turns into results, kept so a reviewer can check them.

- `builtin-collation-ownership.jsonl`: PostgreSQL 18.6, recorded 2026-12-03. The effect cases
  `translation/ddl/alter-collation.rename-to.hand.toml#h001` (`ALTER COLLATION "C" RENAME`) and
  `translation/ddl/drop-collation.hand.toml#h001` (`DROP COLLATION "POSIX"`) run as the recorder's case role.
  Each statement fails with SQLSTATE 42501, "must be owner of collation", and the probes before and after
  read the same state. So a case can't reach a built-in collation. `import-postgres` leaves 42501 as no case
  outcome, so neither case is in `cases/` and neither has a result.

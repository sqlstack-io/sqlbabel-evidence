# Unimported ClickHouse recordings

Raw recorder journal lines that SQLBabel's import does not turn into results, kept so a reviewer can check them. Their cases stay in `cases/` with no result, so `sqlbabel verify` counts them as pending and the measure counts their forms as refused.

- `ch-t1-session.jsonl`: ClickHouse 26.1.12.23, recorded 2026-12-11. There are 27 statements:
  - 23 ended `NOT_UTF8`. `bitSlice`, `char`, `unhex`, `unbin`, `reinterpretAsString` and `reinterpretAsFixedString` return bytes that are not UTF-8 text, and the import reads only UTF-8 cells.
  - 2 return `UInt128` values of 39 digits (`toUInt128` of negative numbers, wrapped), and the import reads a `UInt128` only within a 38-digit decimal.
  - 1 returns `Decimal(9, 0)` values of ten digits (`toDecimal32` of the `Int32` bounds), which ClickHouse keeps unchecked and the import rejects as outside the type.
  - 1 raised `CANNOT_PARSE_UUID` (`toUUID`), which is not a case outcome.

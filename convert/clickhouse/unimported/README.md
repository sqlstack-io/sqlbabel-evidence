# Unimported ClickHouse recordings

Keep the raw journal lines for review. Of the 27 statements, 25 have no imported result and `sqlbabel verify` counts them as pending. The two `UInt128` statements have paired results in `results/` and `repeats/`.

- `ch-t1-session.jsonl`: ClickHouse 26.1.12.23, recorded 2026-12-11. There are 27 statements:
  - 23 ended `NOT_UTF8`. `bitSlice`, `char`, `unhex`, `unbin`, `reinterpretAsString` and `reinterpretAsFixedString` return bytes that are not UTF-8 text, and the import reads only UTF-8 cells.
  - 2 return `UInt128` values of 39 digits (`toUInt128` of negative numbers, wrapped). Both recordings preserve all 39 digits and agree with this journal.
  - 1 returns `Decimal(9, 0)` values of ten digits (`toDecimal32` of the `Int32` bounds), which ClickHouse keeps unchecked and the import rejects as outside the type.
  - 1 raised `CANNOT_PARSE_UUID` (`toUUID`), which is not a case outcome.

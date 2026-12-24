# SQLQuack evidence

Recorded database answers that back SQLQuack's syntax and translation checks.

- `syntax/<dialect>/` holds the SQL that was run (`cases/`) and whether the database accepted it (`receipts/`, with re-runs in `repeats/`).
- `convert/<dialect>/` holds translation cases (`cases/`) and the rows the source database returned (`results/`, named by case hash), with later re-recordings in `repeats/`.
- `convert/duckdb/` is the other way round: its cases are DuckDB SQL, and `results/` holds the rows BigQuery returned for each case's BigQuery conversion, named by the SHA-256 of `sqlbabel-reverse/1`, the case reference and the converted SQL, so a changed conversion is unrecorded.
- `referee/<dialect>/` holds type and signature checks (`cases/`, `results/`, `functions/`).

Files are only ever added or appended to. SQLQuack pins one commit of this repository in its `evidence.toml`, with the SHA-256 of its files, and its make targets fetch and verify that commit. No credentials, account names or raw query logs are stored here.

## BigQuery and DuckDB translation results

| Source → target | Silent wrong answers observed | Works by default | Works with known differences allowed |
|---|---:|---:|---:|
| DuckDB → BigQuery | 0 | 677/742 (91.2%) | 705/742 (95.0%) |
| BigQuery → DuckDB | 0 | 483/533 (90.6%) | 485/533 (91.0%) |

Exact detail: DuckDB → BigQuery **479/742** exact plus 198 guarded. BigQuery → DuckDB **457/533** exact plus 26 guarded.

These are eligible SQL forms in [SQLBabel 0.92.0](https://github.com/sqlstack-io/sqlbabel/tree/v0.92.0/coverage) with [these recordings](https://github.com/sqlstack-io/sqlbabel-evidence/tree/2d720136e7c20dabb703715c94d056bd29bac85c), not percentages of queries in a workload. The two directions exclude 252 and 374 reviewed forms respectively. Guarded forms match the required cases and explicitly refuse or raise on reviewed exceptions. A silent wrong answer is a different result without an error or notice. Either direction fails if we observe even one. The replay covered 4,485 and 3,356 cases respectively. Zero observed does not guarantee every input is safe.

**Works with known differences allowed** adds only **refused** forms where a named setting clears every remaining blocker. For each added form, we checked the blocked SQL with the default settings, the named `[allow]` setting, all differences allowed and `--strict`. The named setting produced the same conversion as allowing all differences. Strict mode still refused it. This tests whether SQL converts, not whether the changed answer is equivalent. Tolerance-only and unmeasured forms earn no extra credit, even when a setting exists.

For example, to let BigQuery use ordinary `SUM` for DuckDB `fsum`, set this in `sqlbabel.toml`:

```toml
[allow]
uncompensated_sum = true
```

Small terms can disappear when larger values cancel. Prefer the specific setting to `--allow-differences`, which permits every known difference.

### DuckDB → BigQuery: 28 of 48 refused forms convert with a named setting

The tables use [DuckDB form IDs](https://github.com/sqlstack-io/sqlbabel/blob/v0.92.0/coverage/translation-duckdb/results-baseline.json) shortened to their last component unless ambiguous. See the [DuckDB policy](https://github.com/sqlstack-io/sqlbabel/blob/v0.92.0/crates/sqlbabel-policy/policy-duckdb.toml) for the conditions on each setting.

| Setting | Added | Forms | What can change |
|---|---:|---|---|
| `float_sum_any_order` | 13 | `corr`, `covar-pop`, `covar-samp`, `regr-intercept`, `regr-r2`, `regr-slope`, `regr-sxx`, `regr-sxy`, `regr-syy`, `stddev-pop`, `stddev-samp`, `var-pop`, `var-samp` | Changing accumulation order can change the result or flip a comparison. |
| `statistic_rounding` | 8 | `entropy`, `geometric-mean`, `kurtosis`, `kurtosis-pop`, `mad`, `product`, `sem`, `skewness` | Intermediate products and rounding can differ. |
| `uncompensated_sum` | 2 | `favg`, `fsum` | Ordinary `AVG` and `SUM` lose compensation. |
| `list_any_order` | 2 | `list-distinct`, `list-intersect` | Element order can change. NULL guards still apply. |
| `time_with_offset_as_text` | 2 | `time-literal`, `time-types` | Direct results preserve the offset as text. |
| `bit_as_text` | 1 | `bit-string` | Direct results preserve leading zeros as text. |

| Outside both scores | Difference or remaining limit | Forms |
|---|---|---|
| Refused | `statistic_rounding` covers only some inputs. Other interpolation cases still refuse. | `quantile-cont` |
| Refused | `null_element_raise` guards NULLs but cannot represent nested arrays. | `list-literal` |
| Refused | No setting covers the aggregate or reduction. | `histogram-values`, `lttb`, `lambda.list-reduce`, `list.list-reduce`, `list-entropy`, `list-kurtosis`, `list-kurtosis-pop`, `list-product`, `list-sem`, `list-skewness`, `list-stddev-pop`, `list-stddev-samp`, `list-var-pop`, `list-var-samp` |
| Refused | No setting supplies DuckDB's SQL or plan representation. | `json-deserialize-sql`, `json-execute-serialized-sql`, `json-serialize-plan`, `json-serialize-sql` |
| Tolerance only | `math_last_digits`, up to 16 units in the last place | `cbrt`, `log2` |
| Tolerance only | `gamma_rounding`, same bound | `gamma`, `lgamma` |
| Unmeasured | `sample_different_rows` allows a different sample. | `sample` |
| Unmeasured | `array_agg_any_order` allows another order. `null_element_raise` still blocks NULL elements in the result. | `aggregates.list` |
| Unmeasured | No setting covers the required state, local input or result relation. | `add-primary-key`, `alter-view`, `constraints`, `returning`, `replacement-scan`, `data-modifying`, `using-key-aggregates`, `call` |
| Unmet | No setting supplies enforced keys. | `insert` |
| No required checks | Linked results alone do not establish coverage. | `bitstring.bit-count`, `getvariable` |

### BigQuery → DuckDB: 2 of 8 refused forms convert with a named setting

The same counting rule applies to the [BigQuery form IDs](https://github.com/sqlstack-io/sqlbabel/blob/v0.92.0/coverage/translation-bigquery/results-baseline.json) and [BigQuery policy](https://github.com/sqlstack-io/sqlbabel/blob/v0.92.0/crates/sqlbabel-policy/policy-bigquery.toml).

| Setting | Added | Forms | What can change |
|---|---:|---|---|
| `float_format` | 1 | `format` | Floating-point rounding and spelling can differ. |
| `geography_as_text` | 1 | `st-geogpoint` | The final result is well-known text, not a spatial value. |

| Outside both scores | Difference or remaining limit | Forms |
|---|---|---|
| Refused | `float_sum_any_order` relaxes `float_sum_order` for floating inputs but cannot convert the `NUMERIC` case. | `avg` |
| Refused | `float_sum_any_order` cannot remove the `sum_range` integer overflow guard. | `sum` |
| Refused | No setting covers all blocked references, bounds, text analysis or query features. | `insert`, `range`, `text-analysis.tf-idf`, `select` |
| Tolerance only | `float_aggregate_order` allows up to 16 units in the last place. `float_sum_any_order` relaxes the bound. | `corr`, `covar-pop`, `covar-samp`, `stddev`, `stddev-pop`, `stddev-samp`, `var-pop`, `var-samp`, `variance` |
| Unmeasured | `estimate` uses all rows instead of BigQuery sketches. Values and group membership can differ. | `approx-count-distinct`, `approx-quantiles`, `approx-top-count`, `approx-top-sum` |
| Unmeasured | No setting preserves these object definitions or effects. | `alter-column-drop-generated`, `alter-column-set-generated`, `alter-materialized-view-set-options`, `alter-schema-set-default-collate`, `alter-schema-set-options`, `alter-table-set-default-collate`, `returns-language-as`, `returns-language-options-as`, `create-materialized-view`, `alter-column-set-generated-default-mode`, `alter-column-set-options-append`, `drop-materialized-view` |
| Unmeasured | No setting provides the missing bindings, session, privacy enforcement or graph and pipe behavior. | `named-query-parameters`, `positional-parameter`, `set-system-variable`, `aggregation-threshold`, `agg`, `call-pipe` |
| Unmeasured | No setting covers these feature or model operations. | `ml-correlation`, `ml-entity-features-at-time`, `ml-features-at-time`, `ml-hash-bucketize`, `ml-metrics`, `ml-standard-scaler`, `ml-tf-idf` |
| Unmeasured | No rounding allowance in this direction. | `cbrt` |
| Unmet | No setting resolves the missing references or invalid bounds. | `create-table-function`, `create-view`, `range-literals` |

## Snowflake and DuckDB translation results

| Source → target | Silent wrong answers observed | Works by default | Works with known differences allowed |
|---|---:|---:|---:|
| Snowflake → DuckDB | 0 | 184/1,183 (15.6%) | 193/1,183 (16.3%) |
| DuckDB → Snowflake | No target runs | 0 verified | 0 verified |

These counts use [SQLBabel 7739dbf](https://github.com/sqlstack-io/sqlbabel/tree/7739dbfffe95d12694ebd2d1ba914f0b13dccb80/coverage/translation) and the [Snowflake recordings](https://github.com/sqlstack-io/sqlbabel-evidence/tree/f81d227798c8dc56f70e8044b482770868f0c8d8/convert/snowflake). Of 3,353 forms, 2,170 have reviewed exclusions. The default count includes 181 exact and 3 guarded forms. Of 12,306 recorded cases, 11,304 returned rows in Snowflake and 8,345 matched in DuckDB. Cases and forms have different denominators. The checker compares floats exactly. The default refusal of `CBRT` prevents a rounding difference from changing equality tests.

The reverse direction has no Snowflake target yet. The DuckDB inventory contains 994 forms and 4,485 source cases. The BigQuery recordings cannot establish Snowflake results or exclusions, so the reverse percentages are unknown.

### Nine forms work with an explicit choice

For each added form, the named `[allow]` setting and `--allow-differences` produced the same SQL and returned rows for every blocked statement. The default refused or raised and `--strict` refused. The extra nine count conversions, not equivalent values.

| Setting | What can change | Forms |
|---|---|---|
| `float_sum_any_order` | Cancellation and accumulation order can change a statistic and which rows pass a cutoff. | `covar-pop.covar-pop`, `covar-samp.covar-samp`, `stddev.stddev`, `var-pop.var-pop`, `variance.variance` |
| `array_undefined_as_null` | SQL NULL elements become JSON null. Flattening can return extra rows. | `array-distinct`, `array-intersection`, `arrays-overlap` |
| `hash` | Equal inputs hash consistently within one run. The hash values differ from Snowflake's. | `hash-agg.hash-agg-over` |

### The other 29 candidates still have blockers

Of the 488 refused forms, 450 have a missing rule, type restriction or unresolved name. The remaining 38 include the nine above and these 29. A guard that still raises with all differences allowed earns no extra credit.

| Remaining blocker | Forms |
|---|---|
| `text_number_scale` does not cover these comparisons | `between`, `greatest`, `greatest-ignore-nulls`, `least`, `least-ignore-nulls` |
| `hash` does not support the required star argument | `hash-agg.hash-agg-over.syntax` |
| JSON fidelity or another required input | `data-types-semistructured.subscript-dot`, `array-append`, `array-construct-compact`, `array-contains`, `array-except`, `array-position`, `equal-null`, `filter`, `is-distinct-from`, `to-decimal.to-decimal`, `to-decimal.to-number` |
| Typed values in VARIANT | `is-date-value.is-date`, `is-timestamp.is-timestamp-ltz`, `is-timestamp.is-timestamp-ntz` |
| Number range or Python value conversion | `operators-arithmetic.divide`, `exp`, `data-types-numeric.float` |
| Pattern syntax or text similarity | `regexp`, `rlike.rlike.syntax`, `jarowinkler-similarity` |
| Ties or empty groups | `mode.mode` |
| Timestamp range, date spelling or precision | `timestamp-from-parts.timestamp-ntz-from-parts`, `try-to-time` |

### What the recordings cannot establish

The other 511 gaps are 64 forms with unmet requirements, 4 without requirements despite linked statements, and 443 unmeasured forms. For the last group, joining the required cases to their recorded outcomes gives the following breakdown. A syntax check alone cannot prove a result or a change to a table.

| Unmeasured forms | Missing evidence or blocker |
|---:|---|
| 237 | Read-back of effects: 204 DDL, 16 DML, 12 session or transaction, 4 utility and 1 administration. |
| 152 | System data metric functions without recorded translation cases. |
| 9 | Other forms without required cases. |
| 7 | Held requirements. |
| 31 | All cited cases refused. |
| 4 | Some cited cases matched and others refused. |
| 2 | Structured ARRAY and unquoted identifiers have matching cases but lack qualifying links. |
| 1 | `CBRT` has four reviewed refusals. `cbrt_rounding` does not cover the required DECFLOAT input. |

## Databricks and DuckDB translation results

| Source → target | Silent wrong answers observed | Works by default | Works with known differences allowed |
|---|---:|---:|---:|
| Databricks → DuckDB | 0 | 718/798 (90.0%) | 718/798 (90.0%) |
| DuckDB → Databricks | No target runs | Unmeasured | Unmeasured |

[SQLBabel 0.93.0](https://github.com/sqlstack-io/sqlbabel/tree/v0.93.0/coverage/translation-databricks) counts 672 exact and 46 guarded forms after 422 reviewed exclusions. Of 7,048 [recorded cases](https://github.com/sqlstack-io/sqlbabel-evidence/tree/e0e0c2e0039d2656f13e117b9b59c4572f0b7dc7/convert/databricks), 3,496 matched results or effects. Matching a rejection, as in nine `WINDOW` cases, does not count as a successful translation.

### Allowing differences adds no forms

All 33 named differences already default to allow. None clears the remaining blockers on the 18 refused forms.

| Forms | What still blocks them |
|---|---|
| `insert-overwrite-directory`, `insert-overwrite-directory-hive`, `connector-get`, `connector-put-into`, `list`, `show-create-table`, `show-table` | The recorded operations require statement conversions that SQLBabel refuses. |
| `collations`, `current-path`, `histogram-numeric`, `list-files`, `read-files`, `vector-avg` | SQLBabel lacks a conversion for at least one required call. |
| `array-sort` | The comparator over doubles with NaN and nulls still fails the type check. |
| `schema-of-csv`, `timestamp-nanos`, `unix-nanos` | Required inputs remain unproven. Allowing all differences still leaves unsupported calls or types. |
| `from-json` | DuckDB raises on repeated keys when reading a map. The default, `[allow] json_fidelity = true` and `--allow-differences` produce the same guard. `--strict` refuses the conversion. |

The other 62 gaps are 33 forms within floating-point tolerances, 4 within estimate tolerances, 16 with syntax evidence only and 9 unmeasured. Neither score includes them. The reverse direction has no Databricks target in this release. BigQuery results for DuckDB inputs cannot establish either score for Databricks.

## Cases must match their receipts

Every pull request runs the `Cases match their receipts` check. For each `syntax/<dialect>/` the pull request changes, it rebuilds the cases with SQLBabel's builder against the pull request's receipts and fails when a cases file differs, such as one built before its receipts were recorded. Rebuild the cases with the receipts present, then push.

The builder is SQLBabel main's head unless the pull request body names one SQLBabel commit by its full SHA on a line of its own:

```
Builder: 0123456789abcdef0123456789abcdef01234567
```

Name the head of the SQLBabel pull request that pins this evidence when its builder change has not reached main yet. The commit must be on a SQLBabel branch; one reachable only through a pull request ref fails. A pull request that changes no `syntax/` directory passes at once.

## Step proofs

`steps/<writer>/<step>/` holds the proof that a writer's lowering of a named step gives DuckDB's results. `receipt.json` records the settings the writer's queries ran under and hashes every file beside it: the inputs, the step's DuckDB lowering, the writer's lowering and its results on the warehouse, each pinned DuckDB version's results, and at least three mutations of the lowering whose results differ. `steps/<writer>/refusals.toml` names each step a writer refuses instead. SQLBabel's `sqlbabel step-proofs prove` and `seal` write a proof, and `sqlbabel step-proofs --evidence` checks every proof against each writer's current lowering and settings and the step's current DuckDB lowering.

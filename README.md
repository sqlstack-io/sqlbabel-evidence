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

## Cases must match their receipts

Every pull request runs the `Cases match their receipts` check. For each `syntax/<dialect>/` the pull request changes, it rebuilds the cases with SQLBabel's builder against the pull request's receipts and fails when a cases file differs, such as one built before its receipts were recorded. Rebuild the cases with the receipts present, then push.

The builder is SQLBabel main's head unless the pull request body names one SQLBabel commit by its full SHA on a line of its own:

```
Builder: 0123456789abcdef0123456789abcdef01234567
```

Name the head of the SQLBabel pull request that pins this evidence when its builder change has not reached main yet. The commit must be on a SQLBabel branch; one reachable only through a pull request ref fails. A pull request that changes no `syntax/` directory passes at once.

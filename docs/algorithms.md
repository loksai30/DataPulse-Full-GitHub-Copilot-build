# Algorithms and definitions

## Null percentage

For `N > 0` rows and `K` nulls in a column:
`null_pct = 100 * K / N`. An empty dataset has a zero null percentage because
there are no observed null rows; users should also inspect the row count.

## Distinct count

PostgreSQL computes `COUNT(DISTINCT column)` excluding null. It is exact and can
be expensive on wide or large tables. No source values are persisted.

## Duplicate groups

For selected columns, group by their safely quoted identifiers and count groups
with `COUNT(*) > 1`. The returned number is duplicate groups, not duplicate
rows. Null keys group together under PostgreSQL grouping semantics.

## Freshness

Expected calculation: age in minutes is `(scan_time - max(timestamp_column)) /
60 seconds`; fail when age exceeds the configured maximum. The first release
profiles temporal min/max, but freshness rule evaluation is deferred and does
not claim a pass.

## Median and MAD volume baseline

Given successful previous counts `x1..xn`, baseline `m = median(x)` and
`MAD = median(|xi-m|)`. Scale MAD by `1.4826` to estimate standard deviation
for approximately normal observations. Mark a change only when the absolute
deviation exceeds `max(k * 1.4826 * MAD, fallback)` and the relative deviation
meets its configured threshold. The implementation defaults to `k=6` and a
50% relative change threshold; with zero MAD, fallback is the larger of 50% of
the baseline and one row. A zero baseline yields infinite relative change for
a nonzero observation. Fewer than three observations yields `LEARNING`.

Example: history `[100, 102, 98, 101, 99]` has median 100 and MAD 1. A current
count of 20 differs by 80 rows / 80%; it exceeds the robust and relative
thresholds and is anomalous.

## Quality score

`100 * passed / (passed + failed)`. Warnings, errors, and skipped rules are
excluded. If no applicable checks exist, score is `None` rather than a made-up
value. The score is a transparent local indicator, not a universal measure.

## Alert fingerprint

SHA-256 of dataset ID and a stable check-category key. Existing non-resolved
alerts with the same fingerprint are updated. A passing check resolves that
fingerprint while preserving its historical alert record.

## Deferred distribution drift

PSI is commonly computed as `sum((actual_i - expected_i) * ln(actual_i /
expected_i))` across aligned histogram bins. This implementation does not
calculate PSI or categorical distribution drift; no dashboard result implies
otherwise.

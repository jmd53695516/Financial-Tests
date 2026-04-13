---
status: partial
phase: 03-snowpark-udf-data-pipeline
source: [03-VERIFICATION.md]
started: 2026-04-12
updated: 2026-04-12
---

## Current Test

[awaiting human testing]

## Tests

### 1. Deploy UDF to Snowflake and Smoke Test
expected: Run deploy.sql DDL in a Snowflake worksheet, then execute the smoke test SELECT. UDF registers and returns ~0.15 for the test case.
result: [pending]

### 2. Run Reference Query Against Real Tables
expected: Execute reference_query.sql with a known fund_id against production TRANSACTIONS and HIERARCHY tables. Plausible XIRR float returned.
result: [pending]

### 3. Pin scipy/numpy Versions
expected: Run the INFORMATION_SCHEMA.PACKAGES query and update the PACKAGES clause in deploy.sql with pinned versions (completing SNOW-04).
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps

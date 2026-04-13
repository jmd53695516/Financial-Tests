---
phase: 03-snowpark-udf-data-pipeline
verified: 2026-04-12T22:00:00Z
status: human_needed
score: 9/10 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Deploy CALCULATE_XIRR UDF to Snowflake and run smoke test query"
    expected: "SELECT CALCULATE_XIRR(ARRAY_CONSTRUCT('2020-01-01','2021-01-01'), ARRAY_CONSTRUCT(-100000.0, 115000.0)) returns approximately 0.15"
    why_human: "Cannot verify deployment to Snowflake without live instance access"
  - test: "Run reference_query.sql against real TRANSACTIONS and HIERARCHY tables"
    expected: "Query returns a plausible XIRR float for a known fund_id"
    why_human: "No local database to test SQL query against — requires live Snowflake tables"
  - test: "Verify scipy/numpy availability and pin versions in deploy.sql PACKAGES clause"
    expected: "INFORMATION_SCHEMA.PACKAGES query returns available versions; PACKAGES clause updated with pinned versions"
    why_human: "Exact package versions only discoverable from a live Snowflake instance"
---

# Phase 3: Snowpark UDF & Data Pipeline Verification Report

**Phase Goal:** A deployable Snowpark Python UDF accepts pre-aggregated cash flow arrays (dates and amounts), computes XIRR using the Phase 1 solver, and returns a scalar float or NULL. A reference SQL query demonstrates the full data pipeline (join, filter, aggregate, call UDF).
**Verified:** 2026-04-12T22:00:00Z
**Status:** human_needed
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The UDF, called with date and amount arrays, returns the correct XIRR rate using the Phase 1 solver | VERIFIED | `calculate_xirr()` delegates to `xirr()` from `xirr_calculator`; 10/10 unit tests pass including value match within 1e-6 of reference |
| 2 | Cash flow aggregation happens in SQL (reference query) before the UDF runs -- the UDF receives pre-aggregated arrays | VERIFIED | `reference_query.sql` uses CTEs with `GROUP BY t.effective_date` and `SUM(t.amount * h.weight)` to aggregate before calling `CALCULATE_XIRR(ARRAY_AGG(...), ARRAY_AGG(...))`. UDF handler accepts arrays only -- no session or table access. |
| 3 | The UDF returns NULL (SQL NULL) for inputs with no qualifying cash flows | VERIFIED | Tests prove: empty arrays -> None, single element -> None, all-positive (no sign change) -> None, unrecognized date types -> None. Top-level `try/except` maps all exceptions to None. Python None maps to SQL NULL. |
| 4 | The UDF deploys successfully as a permanent Snowpark Python UDF with scipy and numpy versions pinned to the Snowflake Anaconda channel | PARTIAL | `deploy.sql` has valid DDL with `CREATE OR REPLACE FUNCTION`, `LANGUAGE PYTHON`, `PACKAGES = ('scipy', 'numpy')`. However, versions are NOT pinned (no `==X.Y.Z`). Guidance comments provided but actual pinning requires live Snowflake access. Human verified DDL structure during Plan 02 checkpoint. |
| 5 | CALCULATE_XIRR handler converts ARRAY date strings and ARRAY floats to Python lists and calls xirr() | VERIFIED | `udf_handler.py` lines 46-59: iterates dates dispatching on type (str/datetime/date), converts amounts via `float(a)`, calls `xirr(parsed_dates, parsed_amounts)` |
| 6 | Handler returns float when solver finds a root, or None when solver returns None | VERIFIED | Line 63: `return float(result) if result is not None else None`. Tested in `test_valid_case_returns_float` and `test_all_positive_returns_none` |
| 7 | Date conversion handles both ISO string and datetime.date inputs safely | VERIFIED | Lines 47-54: isinstance dispatch with datetime checked before date (subclass ordering). Tests: `test_date_objects_same_result_as_strings`, `test_datetime_objects_are_converted` |
| 8 | Unit tests prove handler correctness without Snowflake connection | VERIFIED | 10 tests in `tests/test_udf_handler.py` all pass. No Snowflake imports or mock sessions needed -- handler is a pure function. |
| 9 | deploy.sql creates a Python UDF named CALCULATE_XIRR accepting (dates ARRAY, amounts ARRAY) returning FLOAT | VERIFIED | `deploy.sql` line 15: `CREATE OR REPLACE FUNCTION CALCULATE_XIRR(dates ARRAY, amounts ARRAY)` with `RETURNS FLOAT`, `LANGUAGE PYTHON`, `HANDLER = 'udf_handler.calculate_xirr'` |
| 10 | reference_query.sql demonstrates full pipeline: join, filter, aggregate, NAV append, call UDF | VERIFIED | CTEs: `irr_flows` (JOIN + filter + GROUP BY), `nav_terminal` (hierarchy_id=97, as_of_date), `combined` (UNION ALL), final SELECT calls `CALCULATE_XIRR(ARRAY_AGG(...), ARRAY_AGG(...))`. All 15 CONTEXT.md decisions traced via inline comments. |

**Score:** 9/10 truths verified (Truth 4 is PARTIAL -- version pinning requires live Snowflake)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `snowpark/udf_handler.py` | Python UDF handler function for CALCULATE_XIRR | VERIFIED | 67 lines, exports `calculate_xirr`, imports from `xirr_calculator`, full exception guard |
| `snowpark/__init__.py` | Package marker for snowpark module | VERIFIED | 1 line, exists as package marker |
| `tests/test_udf_handler.py` | Unit tests for UDF handler (min 40 lines) | VERIFIED | 145 lines, 10 test functions, all pass |
| `snowpark/deploy.sql` | DDL for deploying CALCULATE_XIRR Python UDF to Snowflake | VERIFIED | 46 lines, valid CREATE OR REPLACE FUNCTION DDL |
| `snowpark/reference_query.sql` | Reference SQL query demonstrating full data pipeline | VERIFIED | 56 lines, CTE-based pipeline with all decision references |
| `snowpark/deploy_secure.sql` | (Bonus) Inline secure variant for Secure Data Sharing | VERIFIED | 168 lines, all solver code inlined, SECURE keyword. Not in original plan but additive. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `snowpark/udf_handler.py` | `xirr_calculator.xirr` | `from xirr_calculator import xirr` | WIRED | Line 19: `from xirr_calculator import xirr`; line 62: `result = xirr(parsed_dates, parsed_amounts)` |
| `tests/test_udf_handler.py` | `snowpark/udf_handler.py` | `from snowpark.udf_handler import calculate_xirr` | WIRED | Line 48: import; used in all 10 test functions |
| `snowpark/deploy.sql` | `snowpark/udf_handler.py` | HANDLER references calculate_xirr | WIRED | Line 21: `HANDLER = 'udf_handler.calculate_xirr'` |
| `snowpark/reference_query.sql` | `snowpark/deploy.sql` | Calls the UDF deployed by deploy.sql | WIRED | Line 52: `SELECT CALCULATE_XIRR(` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `snowpark/udf_handler.py` | `parsed_dates`, `parsed_amounts` | Function parameters (ARRAY inputs from SQL) | Yes -- converts and delegates to solver | FLOWING |
| `snowpark/reference_query.sql` | `irr_flows`, `nav_terminal` | TRANSACTIONS + HIERARCHY tables | Cannot verify without live DB | SKIP (needs human) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| UDF handler importable | `python -c "from snowpark.udf_handler import calculate_xirr; print(type(calculate_xirr))"` | `<class 'function'>` | PASS |
| UDF handler tests pass | `python -m pytest tests/test_udf_handler.py -v` | 10/10 passed | PASS |
| Full suite no regressions | `python -m pytest tests/ -v` | 36/36 passed | PASS |
| deploy.sql has CREATE OR REPLACE FUNCTION | grep check | Found on line 15 | PASS |
| reference_query.sql has hierarchy_id 121 and 97 | grep check | Both found | PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| SNOW-01 | 03-01 | UDF returns scalar float (NULL for no-solution) | SATISFIED | `calculate_xirr` returns `float` or `None`; DDL declares `RETURNS FLOAT` |
| SNOW-02 | 03-02 | UDF deployable as permanent Snowpark Python UDF with scipy/numpy | SATISFIED | `deploy.sql` has full DDL with `PACKAGES = ('scipy', 'numpy')` |
| SNOW-03 | 03-01 | UDF uses Snowpark session for table access within UDF execution context | SATISFIED (architecture change) | Per D-06/D-07 and user decision: architecture changed to pure UDF + reference SQL. UDF does NOT use session (Python UDFs cannot). Data access moved to calling SQL layer. User approved this in CONTEXT.md. |
| SNOW-04 | 03-02 | scipy/numpy versions pinned to match Snowflake Anaconda channel | PARTIAL | Versions not pinned in DDL -- `PACKAGES = ('scipy', 'numpy')` without `==X.Y.Z`. INFORMATION_SCHEMA.PACKAGES query provided as guidance. Requires live Snowflake to complete. |
| DATA-01 | 03-02 | UDF uses Snowpark session to query hierarchy and transactions tables directly | SATISFIED (architecture change) | Data access implemented in `reference_query.sql` calling SQL layer, not inside UDF. User decision D-06: "data access happens in the calling SQL." |
| DATA-02 | 03-02 | UDF joins transactions to hierarchy table | SATISFIED | `reference_query.sql` lines 19-20: `JOIN HIERARCHY h ON t.transaction_type_id = h.transaction_type_id` |
| DATA-03 | 03-02 | UDF applies hierarchy weight to compute signed amounts | SATISFIED | `reference_query.sql` line 17: `SUM(t.amount * h.weight) AS signed_amount` |
| DATA-04 | 03-02 | UDF filters transactions where GL posted date is after as-of date | SATISFIED | `reference_query.sql` line 22: `AND t.gl_date <= :as_of_date` |
| DATA-05 | 03-02 | UDF aggregates cash flows via DataFrames/SQL before XIRR computation | SATISFIED | `reference_query.sql` line 24: `GROUP BY t.effective_date` with `SUM()` in CTEs before UDF call |
| DATA-06 | 03-02 | UDF computes NAV/market value via hierarchy join on separate ID | SATISFIED | `reference_query.sql` lines 27-41: `nav_terminal` CTE with `h.hierarchy_id = 97`, SUM, HAVING guards |

**Note on DATA-01 and SNOW-03:** These requirements as literally written assume the UDF internally queries tables via a Snowpark session. The RESEARCH.md found this is impossible for Python UDFs (only stored procedures get sessions). The user chose to keep the pure UDF architecture (D-06, D-07) and move data access to the calling SQL layer. The reference_query.sql implements all data pipeline behaviors. The system as a whole satisfies the intent of these requirements, though the UDF itself does not query tables.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none found) | - | - | - | No TODOs, FIXMEs, placeholders, or stub patterns detected in any phase artifact |

### Human Verification Required

### 1. Deploy UDF to Snowflake and Smoke Test

**Test:** Run the staging commands (PUT) and `CREATE OR REPLACE FUNCTION` DDL from `deploy.sql` in a Snowflake worksheet. Then execute the commented-out smoke test query.
**Expected:** UDF registers successfully. `SELECT CALCULATE_XIRR(ARRAY_CONSTRUCT('2020-01-01','2021-01-01'), ARRAY_CONSTRUCT(-100000.0, 115000.0))` returns approximately 0.15.
**Why human:** No Snowflake instance available to the verifier. Deployment success depends on stage permissions, runtime version availability, and package resolution.

### 2. Run Reference Query Against Real Tables

**Test:** Execute `reference_query.sql` with a known `:fund_id` and `:as_of_date` against production TRANSACTIONS and HIERARCHY tables.
**Expected:** Query returns a plausible XIRR float for a fund with known cash flow history, or NULL for a fund with no qualifying flows.
**Why human:** Requires access to actual Snowflake tables with real data. Table names, column names, and hierarchy_id values (121/97) were confirmed by user during Plan 02 human checkpoint but verifier cannot execute the query.

### 3. Pin scipy/numpy Versions

**Test:** Run the `INFORMATION_SCHEMA.PACKAGES` query from `deploy.sql` comments. Update `PACKAGES` clause with pinned versions.
**Expected:** Query returns available scipy and numpy versions. PACKAGES clause updated to e.g. `('scipy==1.11.4', 'numpy==1.26.4')`.
**Why human:** Package versions are instance-specific and only discoverable from a live Snowflake account.

### Gaps Summary

No blocking gaps found. All artifacts exist, are substantive, and are properly wired. All 10 unit tests pass with zero regressions on the existing 26-test suite (36 total).

The one partial item (SNOW-04: version pinning) is inherently uncompletable without live Snowflake access. The DDL includes clear guidance for completing the pinning at deployment time. This is not a code gap but an environment-dependent configuration step.

The architectural change from session-based stored procedure to pure UDF + reference SQL was a deliberate user decision documented in CONTEXT.md (D-06, D-07) and confirmed during the Plan 02 human verification checkpoint. This change means DATA-01 and SNOW-03 are satisfied by the system as a whole rather than by the UDF in isolation.

---

_Verified: 2026-04-12T22:00:00Z_
_Verifier: Claude (gsd-verifier)_

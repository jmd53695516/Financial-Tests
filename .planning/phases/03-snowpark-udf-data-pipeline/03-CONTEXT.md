# Phase 3: Snowpark UDF & Data Pipeline - Context

**Gathered:** 2026-04-12
**Status:** Ready for planning

<domain>
## Phase Boundary

Build a deployable Snowpark Python UDF that accepts pre-aggregated cash flow arrays (dates and amounts), computes XIRR using the existing solver from Phase 1, and returns a scalar float or NULL. Data access (joining HIERARCHY and TRANSACTIONS, filtering, aggregation) happens in the calling SQL layer, not inside the UDF. The UDF is a pure calculator deployed via DDL. A reference SQL query demonstrates the full pipeline (join, filter, aggregate, call UDF).

</domain>

<decisions>
## Implementation Decisions

### Data Model & Table Structure
- **D-01:** Transactions table: `TRANSACTIONS` with columns `client_id`, `fund_id`, `transaction_id`, `transaction_type_id`, `amount`, `effective_date`, `gl_date`
- **D-02:** Hierarchy table: `HIERARCHY` with columns `transaction_type_id`, `hierarchy_id`, `weight`
- **D-03:** Join key: `TRANSACTIONS.transaction_type_id = HIERARCHY.transaction_type_id`
- **D-04:** IRR cash flows selected by `hierarchy_id = 121`; NAV/market value selected by `hierarchy_id = 97`
- **D-05:** `HIERARCHY.weight` column controls the sign (+/-) applied to `TRANSACTIONS.amount` — the product `amount * weight` gives the signed cash flow

### UDF Interface & Deployment
- **D-06:** UDF signature: `CALCULATE_XIRR(dates ARRAY, amounts ARRAY)` → returns `FLOAT` (NULL for no-solution). The UDF is a pure calculator — it receives pre-aggregated arrays, not raw table references. Data access happens in the calling SQL.
- **D-07:** UDF deployed via `CREATE OR REPLACE FUNCTION` DDL statement (Python UDF, not stored procedure)
- **D-08:** scipy and numpy versions pinned to Snowflake Anaconda channel availability

### As-of Date Filtering & NAV Logic
- **D-09:** As-of filter: include transactions where `gl_date <= as_of_date` (inclusive)
- **D-10:** XIRR day fractions computed from `effective_date` (not gl_date) per INP-02
- **D-11:** NAV terminal cash flow: SUM of weighted rows with `hierarchy_id = 97`, filtered by same as-of date rule
- **D-12:** NAV cash flow assigned the `as_of_date` as its effective date for XIRR calculation (not the row's original effective_date)

### SQL Aggregation (calling layer, not inside UDF)
- **D-13:** Aggregation formula: `GROUP BY effective_date, SUM(amount * weight)` — one signed cash flow per date
- **D-14:** IRR and NAV aggregations are separate queries (different hierarchy_id filters), combined in SQL before passing arrays to UDF
- **D-15:** Phase delivers a reference SQL query demonstrating the full pipeline: join HIERARCHY to TRANSACTIONS, filter by fund_id and gl_date <= as_of_date, aggregate by effective_date, append NAV with as_of_date, call CALCULATE_XIRR with the resulting arrays

### Claude's Discretion
- Internal code organization (module structure, helper functions)
- How to convert ARRAY inputs to Python lists inside the UDF handler
- Reference SQL structure (CTE vs subquery vs view)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing Solver (Phase 1)
- `xirr_calculator/solver.py` — XIRR solver using Brent's method with bracket subdivision; public API is `xirr(dates, amounts, guess)`
- `xirr_calculator/validation.py` — Input validation and same-day aggregation; `validate_inputs()` returns None for degenerate inputs
- `xirr_calculator/__init__.py` — Public API exports `xirr` only

### Test Suite (Phase 2)
- `tests/test_acceptance.py` — 12 acceptance tests validating solver correctness; reference data for expected XIRR values
- `tests/test_solver.py` — 14 smoke tests for solver behavior contracts

### Project Context
- `.planning/PROJECT.md` — Core value, constraints, key decisions (Snowpark UDF, Brent's method, SQL aggregation)
- `.planning/REQUIREMENTS.md` — Full requirement definitions for DATA-01 through DATA-06, SNOW-01 through SNOW-04

No external specs — requirements fully captured in decisions above.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `xirr_calculator.xirr(dates, amounts, guess)` — Phase 1 solver accepts `list[date]` and `list[float]`, returns `float | None`. UDF handler converts ARRAY inputs and delegates to this.
- `xirr_calculator.validation.validate_inputs()` — Already handles same-day aggregation, sign change check, minimum 2 flows. UDF does NOT need to re-implement these guards.

### Established Patterns
- Pure Python with numpy/scipy — no other external dependencies
- NULL (None) sentinel for all no-solution cases — UDF maps `None` to SQL `NULL`
- ACT/365 day-count basis built into `xnpv()` function

### Integration Points
- UDF receives ARRAY inputs from calling SQL, converts to Python lists, calls `xirr(dates, amounts)`
- Calling SQL handles join, filter, aggregation — UDF is a pure calculator
- `effective_date` values arrive as ARRAY elements; UDF converts to `datetime.date` objects for the solver

</code_context>

<specifics>
## Specific Ideas

- hierarchy_id constants (121 for IRR, 97 for NAV) are fixed known values — not parameters
- NAV is summed from potentially multiple rows, not a single row lookup
- The as-of date is reused as the NAV effective date (represents "value as of this date")

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-snowpark-udf-data-pipeline*
*Context gathered: 2026-04-12*

# Phase 3: Snowpark UDF & Data Pipeline - Context

**Gathered:** 2026-04-12
**Status:** Ready for planning

<domain>
## Phase Boundary

Build a deployable Snowpark Python UDF that queries the HIERARCHY and TRANSACTIONS tables via DataFrames, joins and aggregates cash flows in SQL, computes XIRR using the existing solver from Phase 1, and returns a scalar float or NULL. The UDF accepts a fund_id and as_of_date, handles all data access internally, and is deployed via DDL.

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
- **D-06:** UDF signature: `fund_id INT, as_of_date DATE` → returns `FLOAT` (NULL for no-solution)
- **D-07:** UDF deployed via `CREATE OR REPLACE FUNCTION` DDL statement (not programmatic registration)
- **D-08:** scipy and numpy versions pinned to Snowflake Anaconda channel availability

### As-of Date Filtering & NAV Logic
- **D-09:** As-of filter: include transactions where `gl_date <= as_of_date` (inclusive)
- **D-10:** XIRR day fractions computed from `effective_date` (not gl_date) per INP-02
- **D-11:** NAV terminal cash flow: SUM of weighted rows with `hierarchy_id = 97`, filtered by same as-of date rule
- **D-12:** NAV cash flow assigned the `as_of_date` as its effective date for XIRR calculation (not the row's original effective_date)

### SQL Aggregation
- **D-13:** Aggregation formula: `GROUP BY effective_date, SUM(amount * weight)` — one signed cash flow per date
- **D-14:** IRR and NAV aggregations are separate queries (different hierarchy_id filters), combined before passing to solver

### Claude's Discretion
- SQL vs Python aggregation strategy — Claude decides based on performance considerations (SQL-level via DataFrames recommended for 2M+ row funds)
- Table schema qualification (whether to use schema prefix like `schema.TRANSACTIONS`)
- Internal code organization (module structure, helper functions)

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
- `xirr_calculator.xirr(dates, amounts, guess)` — Phase 1 solver accepts `list[date]` and `list[float]`, returns `float | None`. UDF wraps this after SQL aggregation.
- `xirr_calculator.validation.validate_inputs()` — Already handles same-day aggregation, sign change check, minimum 2 flows. UDF does NOT need to re-implement these guards.

### Established Patterns
- Pure Python with numpy/scipy — no other external dependencies
- NULL (None) sentinel for all no-solution cases — UDF maps `None` to SQL `NULL`
- ACT/365 day-count basis built into `xnpv()` function

### Integration Points
- UDF calls `xirr(dates, amounts)` after converting DataFrame results to Python lists
- `effective_date` from SQL becomes `datetime.date` objects for the solver
- Signed amounts (`amount * weight`) from SQL become the `amounts` list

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

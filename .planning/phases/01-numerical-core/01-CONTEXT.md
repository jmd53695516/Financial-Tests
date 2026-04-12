# Phase 1: Numerical Core - Context

**Gathered:** 2026-04-12
**Status:** Ready for planning

<domain>
## Phase Boundary

A locally runnable Python module that correctly computes XIRR for arbitrary cash flows using Brent's method, validates inputs, and returns NULL for all degenerate cases. No Snowflake dependency — pure numerical computation with scipy and numpy.

</domain>

<decisions>
## Implementation Decisions

### Function Interface
- **D-01:** Function signature is `xirr(dates: list[date], amounts: list[float], guess: float = 0.1) -> float | None` — separate lists, not tuples or arrays
- **D-02:** Numpy conversion happens internally — callers pass plain Python lists
- **D-03:** Tolerance (~1e-7) and max iterations (100) are hardcoded to match Excel XIRR defaults — not exposed as parameters (deferred to v2 per DIAG-02)

### Same-Day Flow Handling
- **D-04:** Same-day cash flows are aggregated to a net amount per date before solving — sum all flows sharing an effective date into one entry

### Multiple Root Search Strategy
- **D-05:** Bracket subdivision approach: split the main bracket (-0.9999, 10.0) into sub-intervals, evaluate NPV sign at each boundary, run `scipy.optimize.brentq` on every sub-interval with a sign change, collect all roots, return the smallest positive root
- **D-06:** If no positive root found after subdivision, return NULL

### Claude's Discretion
- **D-07:** Module/file layout — Claude decides whether to use a flat package (e.g., `xirr_calculator/solver.py`, `validation.py`) or a single file, based on implementation complexity

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements fully captured in decisions above and in:

### Project Requirements
- `.planning/REQUIREMENTS.md` — NUM-01 through NUM-06, INP-01 through INP-04, EDGE-01 through EDGE-04 define the full numerical core contract
- `.planning/PROJECT.md` — Key decisions table (Brent's method confirmed, ACT/365 day-count, NULL sentinel for no-solution)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code

### Established Patterns
- None — this phase sets the initial patterns for the project

### Integration Points
- Phase 2 (Test Suite) will import the solver function directly
- Phase 3 (Snowpark UDF) will extract Snowpark DataFrame columns to Python lists and call `xirr(dates, amounts)`

</code_context>

<specifics>
## Specific Ideas

- Excel XIRR behavior is the reference implementation — results must match Excel for standard cases
- User explicitly considered pandas/polars but confirmed plain lists are correct for the solver boundary (Snowpark DataFrames handle the data layer in Phase 3)
- Aggregation of same-day flows chosen over keeping separate — user prefers net amount per date

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-numerical-core*
*Context gathered: 2026-04-12*

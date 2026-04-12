# Phase 2: Test Suite - Context

**Gathered:** 2026-04-12
**Status:** Ready for planning

<domain>
## Phase Boundary

A pytest suite that validates the numerical core against Excel-verified known answers and documents the NULL contract for every degenerate input pattern. This phase adds comprehensive test coverage on top of Phase 1's 14 smoke tests — it does NOT modify the solver implementation.

</domain>

<decisions>
## Implementation Decisions

### Leap Year Handling
- **D-01:** Leap years are not a special case for XIRR. The ACT/365 day-count always divides by 365.0 regardless of whether a leap year is involved. The "spanning leap years" requirement in TEST-01 just means test date ranges should cross leap year boundaries naturally — no special Feb 29 testing needed.

### Test Data Strategy
- **D-02:** Claude's Discretion — Claude generates synthetic test cases with independently computed expected XIRR values. Cases should cover diverse patterns (short/long durations, high/low returns, multiple cash flows).

### As-Of Date Testing (TEST-04)
- **D-03:** Claude's Discretion — TEST-04 tests as-of date filtering concept at the solver level by providing different subsets of the same fund's cash flows (simulating what as-of filtering would produce) and verifying different XIRR results. The actual filtering logic is Phase 3.

### Test Organization
- **D-04:** Claude's Discretion — Claude decides whether to extend the existing test_solver.py or create separate test modules based on test count and logical grouping.

### Claude's Discretion
- Test data generation approach, Excel reference value computation method, and test file organization are all at Claude's discretion. The key constraint is that results must be independently verifiable against Excel XIRR.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Requirements
- `.planning/REQUIREMENTS.md` — TEST-01 through TEST-04 define the full test suite contract
- `.planning/PROJECT.md` — Key decisions table and validated requirements from Phase 1

### Phase 1 Artifacts
- `.planning/phases/01-numerical-core/01-CONTEXT.md` — Solver design decisions (D-01 through D-07)
- `.planning/phases/01-numerical-core/01-RESEARCH.md` — Numerical pitfalls and patterns
- `xirr_calculator/solver.py` — Implementation under test
- `xirr_calculator/validation.py` — Validation layer under test
- `tests/test_solver.py` — Existing 14 smoke tests from Phase 1 (do not duplicate)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `tests/test_solver.py` — 14 existing smoke tests covering all Phase 1 requirements. Phase 2 tests should complement, not duplicate these.
- `xirr_calculator.solver.xnpv` — Exposed for direct testing of NPV computation
- `xirr_calculator.solver.xirr` — Main public API: `xirr(dates, amounts, guess=0.1) -> float | None`
- `xirr_calculator.validation.aggregate_same_day` — Can be tested independently for edge cases
- `xirr_calculator.validation.validate_inputs` — Can be tested independently for guard conditions

### Established Patterns
- pytest as test runner (configured in pyproject.toml with `testpaths = ["tests"]`)
- Test functions use inline data (no fixtures or conftest)
- Docstrings map to requirement IDs (e.g., `"""NUM-01: ...."""`)
- Direct import: `from xirr_calculator import xirr`

### Integration Points
- Phase 2 tests import from `xirr_calculator` package — no mocking needed
- Phase 3 will add Snowpark integration tests that call the same solver

</code_context>

<specifics>
## Specific Ideas

- ACT/365 means leap years are a non-issue — `days / 365.0` is the formula regardless of calendar
- Excel XIRR is the reference standard — test cases should be verifiable by pasting into Excel
- NULL contract is critical — every degenerate case must return None, never raise, never return 0.0 or NaN

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-test-suite*
*Context gathered: 2026-04-12*

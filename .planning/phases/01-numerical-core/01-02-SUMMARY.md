---
phase: 01-numerical-core
plan: "02"
subsystem: xirr-calculator
tags: [python, numpy, scipy, xirr, brentq, bracket-subdivision, tests]
dependency_graph:
  requires:
    - 01-01 (package scaffold, xnpv, validation wiring)
  provides:
    - Complete _find_roots bracket subdivision implementation
    - Fully functional xirr() returning correct float or None
    - 14 smoke tests covering all phase requirements
  affects:
    - "Phase 2/3: xirr() is the stable API consumed by Snowpark UDF layer"
tech_stack:
  added:
    - scipy.optimize.brentq (primary root-finding algorithm)
  patterns:
    - "Bracket subdivision: np.linspace over (-0.9999, 10.0) with 100 points"
    - "NaN-to-zero replacement before sign-change detection (Pitfall 2)"
    - "brentq with full_output=True, disp=False for silent non-convergence"
    - "Smallest positive root selection: min(r for r in roots if r > 0)"
key_files:
  created:
    - tests/test_solver.py
  modified:
    - xirr_calculator/solver.py
decisions:
  - "D-05 implemented: bracket (-0.9999, 10.0) with 100 subdivisions captures roots up to 900% annual return"
  - "D-06 confirmed: None returned (not 0.0, not NaN) when no positive root found"
  - "NUM-04 contract: disp=False + ValueError catch ensures xirr never raises"
metrics:
  duration_seconds: 193
  completed_date: "2026-04-12"
  tasks_completed: 2
  files_created: 1
  files_modified: 1
requirements_satisfied:
  - NUM-01
  - NUM-02
  - NUM-04
  - EDGE-02
  - EDGE-04
---

# Phase 1 Plan 02: Bracket Subdivision Solver and Smoke Tests Summary

**One-liner:** Bracket subdivision with scipy.optimize.brentq over (-0.9999, 10.0) completes the XIRR solver; 14 pytest smoke tests validate all phase requirements against Excel and edge cases.

## What Was Built

1. **xirr_calculator/solver.py** — `_find_roots` stub replaced with full implementation:
   - `from scipy.optimize import brentq` import added
   - Module-level constants: `N_SUBDIVISIONS=100`, `BRACKET_LO=-0.9999`, `BRACKET_HI=10.0`, `XTOL=1e-7`, `MAXITER=100`
   - 100-point `np.linspace` scan, NaN→0.0 replacement, sign-change detection
   - `brentq` called per sub-bracket with `full_output=True`, `disp=False`, `xtol=1e-7`, `maxiter=100`
   - Converged roots collected; smallest positive root returned; `None` if none found

2. **tests/test_solver.py** — 14 pytest functions, one per requirement:
   - `test_excel_reference` — NUM-01/INP-02: matches Excel to 1e-6 (0.37336253)
   - `test_brentq_bracket` — NUM-02: 3x return/year gives XIRR ~2.0 (> 1.0, within bracket)
   - `test_no_sign_change` — NUM-03: all-positive returns None
   - `test_all_inflow` / `test_all_outflow` — EDGE-01: sign guard
   - `test_non_convergence_contract` — NUM-04: degenerate case returns float or None, never raises
   - `test_xnpv_vectorized` — NUM-05: vectorized numpy, correct at rate=0
   - `test_overflow_guard` — NUM-06: fractional exponent on negative base produces nan
   - `test_input_types` — INP-01: list[date] + list[float] accepted
   - `test_unsorted_input` — INP-03: unsorted == sorted to 1e-9
   - `test_min_flows` — INP-04: empty and single-flow return None
   - `test_multiple_roots` — EDGE-02: returns smallest positive root (or None)
   - `test_same_day_flows` — EDGE-03: separate same-day flows equal combined
   - `test_nav_terminal` — EDGE-04: NAV as final inflow gives ~10% XIRR

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Implement _find_roots bracket subdivision solver | 3dd8058 | xirr_calculator/solver.py |
| 2 | Smoke tests for all 14 phase requirements | 4a03cbe | tests/test_solver.py |

## Verification Results

- `python -m pytest tests/test_solver.py -v` — 14 passed, 0 failed
- Excel reference case: `xirr(...) = 0.3733625308397885` (within 1e-6 of 0.37336253)
- All degenerate cases (no sign change, < 2 flows, all-inflow, all-outflow) return None
- High-return case (3x in 1 year) correctly finds root at ~2.0 within wide bracket

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in Plan] test_brentq_bracket used data with XIRR outside bracket**
- **Found during:** Task 2 verification
- **Issue:** Plan specified `[-100, 500]` over 6 months with claim "annualized XIRR > 1.0". Actual XIRR for 5x return in half a year is ~24.7, which exceeds `BRACKET_HI=10.0`. The solver correctly returns `None` for this case because the root lies outside its search range.
- **Fix:** Changed to `[-100, 300]` over 1 year (3x return), giving XIRR ~2.0 which is within (-0.9999, 10.0) and demonstrates that the bracket correctly captures roots above 1.0.
- **Files modified:** `tests/test_solver.py`
- **Commit:** 4a03cbe

**2. [Rule 1 - Bug in Plan] test_overflow_guard used integer-exponent case that doesn't produce nan**
- **Found during:** Task 2 verification
- **Issue:** Plan specified `days=[0.0, 365.0]` with `rate=-1.5`. This computes `(-0.5)**1.0 = -0.5` (a real number), so the sum is -2000.0 — a finite value, not nan. The `np.errstate` overflow guard only triggers for complex/nan results from fractional exponents.
- **Fix:** Changed to `days=[0.0, 182.5]` (half-year). The exponent becomes `182.5/365 = 0.5`, so `(-0.5)**0.5` is imaginary in numpy, producing nan as the overflow guard intends.
- **Files modified:** `tests/test_solver.py`
- **Commit:** 4a03cbe (same commit as fix 1)

## Known Stubs

None. All stubs from Plan 01 have been replaced. `xirr()` is fully functional.

## Threat Flags

None. Pure numerical computation; no I/O, network, or authentication surfaces introduced. Threat register items T-01-01 (accepted) and T-01-02 (mitigated by `maxiter=100`, `N_SUBDIVISIONS=100`) are both satisfied by the implementation.

## Self-Check: PASSED

- xirr_calculator/solver.py exists: FOUND
- tests/test_solver.py exists: FOUND
- Commit 3dd8058 exists: FOUND
- Commit 4a03cbe exists: FOUND
- 14 tests pass: CONFIRMED (pytest output above)

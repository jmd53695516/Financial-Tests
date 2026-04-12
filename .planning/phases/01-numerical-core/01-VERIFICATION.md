---
phase: 01-numerical-core
verified: 2026-04-12T00:00:00Z
status: passed
score: 5/5 must-haves verified
overrides_applied: 0
re_verification: false
---

# Phase 1: Numerical Core — Verification Report

**Phase Goal:** A locally runnable Python module correctly computes XIRR for arbitrary cash flows using Brent's method, validates inputs, and returns NULL for all degenerate cases
**Verified:** 2026-04-12
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths (Roadmap Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Given valid cash flows and dates, solver returns XIRR matching Excel to at least 1e-7 using ACT/365 | VERIFIED | `xirr(...)` returns 0.3733625308397885; diff from 0.37336253 = 8.40e-10 (< 1e-7). `test_excel_reference` PASSED. |
| 2 | Given no sign change (all-inflow or all-outflow), function returns NULL without raising | VERIFIED | All-inflow returns `None`, all-outflow returns `None`. `test_all_inflow`, `test_all_outflow`, `test_no_sign_change` all PASSED. |
| 3 | Given convergence failure within bracket, function returns NULL (not 0.0, not NaN, not exception) | VERIFIED | Degenerate 1-day flow returns `None`. `test_non_convergence_contract` PASSED. `disp=False` + `ValueError` catch confirmed in source. |
| 4 | Given multiple sign changes, function applies smallest-positive-root strategy and returns a single scalar | VERIFIED | Multiple-root test case returns 1.8085... (positive float). `test_multiple_roots` PASSED. `min(positive_roots)` confirmed in `_find_roots`. |
| 5 | Given multiple transactions on same effective date, function handles them correctly without errors | VERIFIED | Separate same-day flows [-500, -500, +1100] == combined [-1000, +1100] to 0.00e+00. `test_same_day_flows` PASSED. |

**Score:** 5/5 truths verified

---

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pyproject.toml` | Package metadata and pytest config | VERIFIED | Contains `[project]`, `name = "xirr-calculator"`, `testpaths = ["tests"]`, scipy/numpy deps |
| `xirr_calculator/__init__.py` | Package init exporting xirr | VERIFIED | `from .solver import xirr`, `__all__ = ["xirr"]` |
| `xirr_calculator/validation.py` | Input validation and same-day aggregation | VERIFIED | `aggregate_same_day` and `validate_inputs` both present and substantive; `defaultdict(float)`, `sorted(agg.items())`, `np.any(arr > 0) and np.any(arr < 0)` all confirmed |
| `xirr_calculator/solver.py` | Complete XIRR solver with bracket subdivision | VERIFIED | `xnpv`, `xirr`, `_find_roots` all present and complete; `scipy.optimize.brentq`, all constants, `np.linspace`, `min(positive_roots)` confirmed; `NotImplementedError` is absent |
| `tests/test_solver.py` | Smoke tests for all 14 requirements | VERIFIED | 14 test functions present, all PASSED (`14 passed, 0 failed in 0.60s`) |
| `tests/__init__.py` | pytest package marker | VERIFIED | File exists |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `xirr_calculator/__init__.py` | `xirr_calculator/solver.py` | `from .solver import xirr` | WIRED | Literal pattern confirmed in source |
| `xirr_calculator/solver.py` | `xirr_calculator/validation.py` | `from .validation import aggregate_same_day, validate_inputs` | WIRED | Literal pattern confirmed in source |
| `xirr_calculator/solver.py` | `scipy.optimize.brentq` | `from scipy.optimize import brentq` | WIRED | Literal import confirmed; brentq called in `_find_roots` loop |
| `xirr_calculator/solver.py` | `xnpv` (internal) | `lambda r: xnpv(r, amounts, days)` passed to brentq | WIRED | `lambda r: xnpv` confirmed in source |
| `tests/test_solver.py` | `xirr_calculator` | `from xirr_calculator import xirr` | WIRED | Literal import confirmed; 14 test functions all call `xirr` or `xnpv` |

---

### Data-Flow Trace (Level 4)

Not applicable. This is a pure numerical computation module — no database, no API, no external data source. All data flows from caller-supplied `list[date]` and `list[float]` arguments directly through the computation chain. The chain is: caller args → `validate_inputs` → numpy array construction → `_find_roots` → `brentq` → return value. No hollow props or disconnected data sources are possible in this architecture.

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Excel reference matches to 1e-7 | `xirr([2008-01-01...], [-10000, 2750, 4250, 3250, 2750])` | 0.3733625308397885, diff=8.40e-10 | PASS |
| All-inflow returns None | `xirr([2020-01-01, 2020-06-01], [100, 200])` | `None` | PASS |
| All-outflow returns None | `xirr([2020-01-01, 2020-06-01], [-100, -200])` | `None` | PASS |
| Same-day aggregation produces identical result | `xirr([-500,-500,+1100], 3 dates)` vs `xirr([-1000,+1100], 2 dates)` | diff = 0.00e+00 | PASS |
| Multiple roots — smallest positive returned | `xirr(4-date multiple-sign-change series)` | 1.8085... (positive float) | PASS |
| pytest full suite | `python -m pytest tests/test_solver.py -v` | 14 passed, 0 failed, 0.60s | PASS |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| NUM-01 | 01-02 | XIRR matches Excel (1e-7 tol, ACT/365) | SATISFIED | `test_excel_reference` PASSED; result within 8.40e-10 of 0.37336253 |
| NUM-02 | 01-02 | Brent's method with bracket (-0.9999, 10.0) | SATISFIED | `brentq` import confirmed; `BRACKET_LO=-0.9999`, `BRACKET_HI=10.0` in source; `test_brentq_bracket` (3x return ~2.0) PASSED |
| NUM-03 | 01-01 | Sign-change validation; no sign change = NULL | SATISFIED | `np.any(arr > 0) and np.any(arr < 0)` in `validate_inputs`; `test_no_sign_change` PASSED |
| NUM-04 | 01-02 | Non-convergence returns NULL, never raises | SATISFIED | `disp=False`, `full_output=True`, `info.converged` check, `ValueError` catch in `_find_roots`; `test_non_convergence_contract` PASSED |
| NUM-05 | 01-01 | Numpy-vectorized NPV | SATISFIED | `np.sum(amounts / factors)` in `xnpv`; `test_xnpv_vectorized` PASSED |
| NUM-06 | 01-01 | Overflow guard for extreme rates | SATISFIED | `np.errstate(over='ignore', invalid='ignore')` + `np.isfinite` check; `test_overflow_guard` PASSED (fractional exponent on negative base produces nan) |
| INP-01 | 01-01 | Accepts `list[date]` and `list[float]` | SATISFIED | Function signature confirmed; `test_input_types` PASSED |
| INP-02 | 01-01 | ACT/365 effective-date day fractions | SATISFIED | `(d - base).days / 365.0` in xirr + `xnpv`; accuracy proven by SC-1 result |
| INP-03 | 01-01 | Internal sort by effective date | SATISFIED | `sorted(agg.items())` in `aggregate_same_day`; `test_unsorted_input` PASSED (diff < 1e-9) |
| INP-04 | 01-01 | Minimum 2 flows after aggregation; else NULL | SATISFIED | `len(agg_dates) < 2` guard in `validate_inputs`; `test_min_flows` (empty list, single flow) PASSED |
| EDGE-01 | 01-01 | All-inflow / all-outflow = NULL immediately | SATISFIED | Sign-change guard in `validate_inputs` covers both cases; `test_all_inflow`, `test_all_outflow` PASSED |
| EDGE-02 | 01-02 | Multiple roots — smallest positive returned | SATISFIED | `min(positive_roots)` in `_find_roots`; `test_multiple_roots` PASSED |
| EDGE-03 | 01-01 | Same-day flows aggregated correctly | SATISFIED | `defaultdict(float)` aggregation; `test_same_day_flows` PASSED (diff = 0.00e+00) |
| EDGE-04 | 01-02 | NAV-as-terminal-value supported | SATISFIED | No special handling needed — final positive flow accepted as-is; `test_nav_terminal` PASSED (~10% result) |

All 14 Phase 1 requirements: SATISFIED.

Orphaned requirements check: REQUIREMENTS.md traceability table maps exactly the above 14 IDs to Phase 1. No Phase 1 IDs are unmapped or unclaimed.

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `xirr_calculator/validation.py` | 23 | `return [], []` | Info | Empty-input guard for `aggregate_same_day` when called with zero dates. Not a stub — this is a correct early-exit path. The function is called from `validate_inputs` which then hits the `len(agg_dates) < 2` guard, so no data flows to the solver from this path. |

No blockers. No warnings. The single info-level item is an intentional, correct empty-input guard.

---

### Human Verification Required

None. All observable behaviors are verifiable programmatically via the test suite and direct Python invocation. The module has no UI, no external service integration, no visual output, and no real-time behavior.

---

## Gaps Summary

No gaps. All 5 roadmap success criteria are verified. All 14 requirement IDs are satisfied. All key links are wired. All artifacts are substantive and non-stub. The pytest suite passes 14/14 with exit code 0.

---

_Verified: 2026-04-12T00:00:00Z_
_Verifier: Claude (gsd-verifier)_

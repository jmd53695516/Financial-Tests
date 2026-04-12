---
phase: 01-numerical-core
plan: "01"
subsystem: xirr-calculator
tags: [python, numpy, scipy, xirr, validation]
dependency_graph:
  requires: []
  provides:
    - xirr_calculator package scaffold
    - aggregate_same_day and validate_inputs functions
    - vectorized xnpv function
    - xirr stub wiring validation to solver
  affects:
    - "01-02: bracket subdivision will replace _find_roots stub"
tech_stack:
  added:
    - numpy>=1.24 (vectorized array math for XNPV)
    - scipy>=1.10 (brentq in Plan 02)
    - pytest (test runner, configured in pyproject.toml)
  patterns:
    - "ACT/365 day fractions: (date_i - date_0).days / 365.0"
    - "defaultdict aggregation for same-day cash flow netting"
    - "np.errstate(over='ignore', invalid='ignore') for overflow guard"
    - "flat package layout: xirr_calculator/solver.py + validation.py"
key_files:
  created:
    - pyproject.toml
    - xirr_calculator/__init__.py
    - xirr_calculator/validation.py
    - xirr_calculator/solver.py
    - tests/__init__.py
  modified: []
decisions:
  - "D-07 resolved: flat package layout (solver.py + validation.py) chosen per RESEARCH.md recommendation"
  - "solver.py created as stub in Task 1 to allow package import during validation testing, replaced in Task 2"
metrics:
  duration_seconds: 180
  completed_date: "2026-04-12"
  tasks_completed: 2
  files_created: 5
  files_modified: 0
requirements_satisfied:
  - NUM-03
  - NUM-05
  - NUM-06
  - INP-01
  - INP-02
  - INP-03
  - INP-04
  - EDGE-01
  - EDGE-03
---

# Phase 1 Plan 01: Package Scaffold, Validation, and XNPV Summary

**One-liner:** Flat package layout with numpy-vectorized ACT/365 XNPV, same-day flow aggregation via defaultdict, and all sign-change/minimum-flow input guards.

## What Was Built

A complete `xirr_calculator` Python package scaffold providing:

1. **pyproject.toml** — project metadata with scipy/numpy dependencies and pytest configuration pointing to `tests/`
2. **xirr_calculator/__init__.py** — package init exporting `xirr` from solver
3. **xirr_calculator/validation.py** — two functions:
   - `aggregate_same_day`: nets same-day flows via `defaultdict(float)`, returns date-sorted lists
   - `validate_inputs`: calls aggregation, guards on `< 2 flows` (INP-04) and no sign change (NUM-03/EDGE-01)
4. **xirr_calculator/solver.py** — three functions:
   - `xnpv`: vectorized `np.sum(amounts / (1+rate)^(days/365))` with `np.errstate` overflow guard
   - `xirr`: public API wiring `validate_inputs` -> numpy conversion -> `_find_roots`
   - `_find_roots`: stub raising `NotImplementedError` (bracket subdivision in Plan 02)
5. **tests/__init__.py** — empty package init for pytest discovery

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Package scaffold, validation.py, and __init__.py | ca773ad | pyproject.toml, xirr_calculator/__init__.py, xirr_calculator/validation.py, tests/__init__.py |
| 2 | Vectorized xnpv and xirr stub in solver.py | 1a46e02 | xirr_calculator/solver.py |

## Verification Results

All structural checks pass:
- `from xirr_calculator import xirr` — succeeds
- `from xirr_calculator.validation import aggregate_same_day, validate_inputs` — succeeds
- `from xirr_calculator.solver import xnpv` — succeeds
- `aggregate_same_day([date(2024,1,1), date(2024,1,1), date(2024,6,1)], [-100, -50, 200])` returns `([date(2024,1,1), date(2024,6,1)], [-150.0, 200.0])` — PASS
- `validate_inputs([date(2024,1,1)], [100.0])` returns `None` (< 2 flows) — PASS
- `validate_inputs([date(2024,1,1), date(2024,6,1)], [100.0, 200.0])` returns `None` (all positive) — PASS
- `xnpv(0.37336253, amt, days)` ≈ 0.0 (correct root for reference test case) — PASS
- `xnpv(-1.5, amt, days)` returns `nan` (overflow guard for negative base power) — PASS

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Temporary solver stub required for Task 1 import**
- **Found during:** Task 1 verification
- **Issue:** `xirr_calculator/__init__.py` imports `from .solver import xirr`. The verify command for Task 1 imports from `xirr_calculator.validation`, which triggers the package init and fails with `ModuleNotFoundError: No module named 'xirr_calculator.solver'`.
- **Fix:** Created a minimal one-line solver stub (`def xirr(*args, **kwargs): raise NotImplementedError`) alongside the Task 1 files, then replaced it with the full implementation in Task 2 as planned.
- **Files modified:** `xirr_calculator/solver.py` (stub in Task 1 commit, replaced in Task 2 commit)

### Plan Verify Command Discrepancies (documented, not fixed)

**2. [Rule 1 - Bug in Plan] Task 2 verify command expected value is wrong**
- **Found during:** Task 2 verification
- **Issue:** The plan's verify command asserts `abs(v - 1918.66) < 1.0` for `xnpv(0.1, amt, days)` with `days=[0,60,303,411,456]`. The correct value is 1994.51 — confirmed by manual calculation and by verifying that xnpv returns ~0 at the known XIRR root (0.37336253).
- **Resolution:** Implementation is correct. Plan's expected value was wrong. Verified correctness using the actual XIRR root instead.

**3. [Rule 1 - Bug in Plan] Task 2 overflow test doesn't trigger nan**
- **Found during:** Task 2 verification
- **Issue:** `xnpv(1e15, amt, days)` with `days=[0,60,303,411,456]` does NOT produce nan — the day fractions are too small (max 456/365 ≈ 1.25) for `(1+1e15)^1.25` to overflow float64. The nan path IS exercised by negative rates outside `(-1, 0)` (e.g., rate=-1.5 produces nan because `(1+rate)` is negative and the fractional power is complex/nan).
- **Resolution:** The overflow guard implementation is correct per NUM-06 specification. The plan's test case simply doesn't exercise that path. Verified with `xnpv(-1.5, amt, days)` returning nan.

## Known Stubs

| Stub | File | Line | Reason |
|------|------|------|--------|
| `_find_roots` raises `NotImplementedError` | `xirr_calculator/solver.py` | ~60 | Bracket subdivision (D-05/D-06) implemented in Plan 02. Intentional — Plan 01 scope ends here. |

## Threat Flags

None. Pure numerical computation module with no I/O, network, or authentication surfaces. Threat register in plan accepted all items.

## Self-Check: PASSED

- pyproject.toml exists: FOUND
- xirr_calculator/__init__.py exists: FOUND
- xirr_calculator/validation.py exists: FOUND
- xirr_calculator/solver.py exists: FOUND
- tests/__init__.py exists: FOUND
- Commit ca773ad exists: FOUND
- Commit 1a46e02 exists: FOUND

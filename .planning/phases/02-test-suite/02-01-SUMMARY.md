---
phase: 02-test-suite
plan: "01"
subsystem: test-suite
tags: [testing, xirr, acceptance-tests, pytest, numerical-validation]
dependency_graph:
  requires: [01-numerical-core]
  provides: [acceptance-test-suite, null-contract-documentation, excel-verified-reference-cases]
  affects: []
tech_stack:
  added: []
  patterns: [pytest.mark.parametrize, tabular-reference-data, null-contract-table]
key_files:
  created:
    - tests/test_acceptance.py
  modified: []
decisions:
  - "Separate test_acceptance.py from test_solver.py: acceptance (numeric correctness) vs smoke (behavioral contracts)"
  - "All tolerance assertions use < 1e-6 (rate space, not NPV residual)"
  - "NULL contract includes same_day_cancel to cover aggregation-triggered INP-04 guard"
metrics:
  duration: 62s
  completed: "2026-04-12"
  tasks_completed: 2
  files_created: 1
  files_modified: 0
---

# Phase 2 Plan 1: Acceptance Test Suite Summary

**One-liner:** Parametrized pytest acceptance tests validating XIRR solver against 5 Excel-verified reference cases, NAV-as-terminal-value, exhaustive NULL contract table (5 degenerate inputs), and as-of date subset simulation — all 26 tests passing with zero regressions.

## What Was Built

Created `tests/test_acceptance.py` with four test sections mapped to Phase 2 requirements:

- **TEST-01** — 5 parametrized Excel-verified XIRR cases (`EXCEL_CASES` list) spanning 2007-2022, crossing leap year boundaries in 2008, 2012, 2016, 2020. Each assertion uses `abs(result - expected) < 1e-6`.
- **TEST-02** — `test_nav_as_terminal_value`: in-progress fund with NAV as terminal cash flow, expected XIRR = 0.0902509458.
- **TEST-03** — 5 NULL contract cases (`NULL_CASES` list): empty lists, single flow, all-positive, all-negative, same-day cancellation. All assert `result is None` and `result != 0.0`.
- **TEST-04** — `test_asof_date_different_xirr_values`: same fund two subset windows (full: 0.1638391577, partial as-of 2020-06-30: 0.1499577158), difference > 0.001.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Create test_acceptance.py with all 4 requirement groups | 9a3505b | tests/test_acceptance.py |
| 2 | Full suite regression verification | (no file change — verification only) | — |

## Verification Results

```
tests/test_acceptance.py — 12 passed
tests/test_solver.py     — 14 passed
Total                    — 26 passed, 0 failures
Duration: 0.56s
```

All success criteria met:
- 5 Excel-verified XIRR cases spanning leap years pass (TEST-01)
- NAV-as-terminal-value returns 0.0902509458 (TEST-02)
- All 5 degenerate inputs return None (TEST-03)
- Two as-of date subsets produce distinct XIRRs 0.1638 vs 0.1500 (TEST-04)
- All 14 Phase 1 smoke tests still pass (zero regressions)

## Deviations from Plan

None — plan executed exactly as written.

## Known Stubs

None — all test data is hardcoded reference values wired directly to assertions.

## Self-Check: PASSED

- `tests/test_acceptance.py` exists: FOUND
- Commit `9a3505b` exists: FOUND
- `python -m pytest tests/ -v` exits 0 with 26 passed: VERIFIED

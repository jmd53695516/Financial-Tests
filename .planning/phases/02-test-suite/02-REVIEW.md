---
phase: 02-test-suite
reviewed: 2026-04-12T00:00:00Z
depth: standard
files_reviewed: 1
files_reviewed_list:
  - tests/test_acceptance.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
status: issues_found
---

# Phase 02: Code Review Report

**Reviewed:** 2026-04-12
**Depth:** standard
**Files Reviewed:** 1
**Status:** issues_found

## Summary

Reviewed `tests/test_acceptance.py`, which implements four acceptance test groups (TEST-01 through TEST-04) for the XIRR calculator. The test suite is well-structured: parametrized cases with clear IDs, verified reference values, and good coverage of both happy-path and degenerate-input scenarios. Cross-referencing the `xirr_calculator` module confirms the test expectations align with the implementation's NULL contract and solver behavior.

One warning-level issue was found: a dead assertion in the NULL contract tests that can never fail.

## Warnings

### WR-01: Dead assertion after `is None` check in `test_null_contract`

**File:** `tests/test_acceptance.py:104`
**Issue:** Line 101 asserts `result is None`. Line 104 then asserts `result != 0.0`. Since `None != 0.0` is always `True` in Python, the second assertion can never fail. The intent is to verify the function never returns `0.0` as a sentinel, but this check is unreachable after the `is None` guard. If the function were to return `0.0` (violating the contract), the test would already fail at line 101 with a less descriptive message ("Expected None, got 0.0") rather than the specific sentinel message on line 104.
**Fix:** Either remove the redundant assertion or restructure to test both properties independently:
```python
def test_null_contract(case_id, dates, amounts, description):
    """TEST-03: Degenerate inputs return None -- never raise, never return 0.0 or NaN."""
    result = xirr(dates, amounts)
    assert result is None, (
        f"{case_id} ({description}): Expected None, got {result!r}"
    )
```
Alternatively, if the intent is defense-in-depth against `0.0` sentinel values, split into two test functions: one asserting `is None`, another asserting `!= 0.0`, so both failure modes produce clear diagnostics.

---

_Reviewed: 2026-04-12_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_

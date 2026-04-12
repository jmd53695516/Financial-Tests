---
phase: 01-numerical-core
reviewed: 2026-04-12T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - pyproject.toml
  - xirr_calculator/__init__.py
  - xirr_calculator/validation.py
  - xirr_calculator/solver.py
  - tests/test_solver.py
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-04-12
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

The numerical core is well-structured: clean separation between validation and solving, solid numpy/scipy usage, thorough test coverage mapping to 14 requirements. No security or critical issues found. Two warnings relate to functional correctness edge cases in the root-finding logic that could produce unexpected results for certain cash flow patterns.

## Warnings

### WR-01: Negative XIRR results silently discarded

**File:** `xirr_calculator/solver.py:109`
**Issue:** `_find_roots` filters to only positive roots and returns None if none are positive. A losing investment (e.g., invest -1000, receive 900 back after 1 year) has a true XIRR of approximately -0.10, but this function returns None instead. The docstring and D-06 spec indicate this is intentional, but callers cannot distinguish "no mathematical solution exists" from "solution exists but is negative," which may confuse downstream consumers. If this is truly by design, the `xirr` function's docstring should explicitly state that negative-return investments produce None.
**Fix:** If negative XIRR should be supported (common in financial software), change the filter:
```python
# Return smallest-magnitude root (closest to zero), preferring positive
if not roots:
    return None
positive_roots = [r for r in roots if r > 0]
return min(positive_roots) if positive_roots else min(roots, key=abs)
```
If negative XIRR is intentionally excluded, update the `xirr` docstring:
```python
Returns:
    XIRR as a decimal (e.g., 0.15 for 15%), or None if no positive solution
    exists. Investments with negative returns will return None.
```

### WR-02: NaN-to-zero replacement can create false sign-change brackets

**File:** `xirr_calculator/solver.py:85`
**Issue:** Replacing NaN y-values with 0.0 before sign-change detection can create spurious bracket candidates. Since `np.sign(0.0) == 0`, which differs from both `np.sign(positive)` and `np.sign(negative)`, a single NaN point adjacent to any non-zero point will register as a sign change. While the `try/except ValueError` on line 104 catches cases where brentq fails on these false brackets, it also means legitimate ValueError conditions inside the bracket are silently swallowed. A more robust approach would filter NaN points out of sign-change detection entirely.
**Fix:**
```python
# Replace nan-to-zero replacement with explicit nan-aware sign detection
valid = ~np.isnan(y_pts)
sign_changes = []
for i in range(len(y_pts) - 1):
    if valid[i] and valid[i + 1] and np.sign(y_pts[i]) != np.sign(y_pts[i + 1]):
        sign_changes.append(i)
```

## Info

### IN-01: Unused `guess` parameter

**File:** `xirr_calculator/solver.py:37`
**Issue:** The `guess` parameter is accepted by `xirr()` but never passed to the solver. The docstring notes it is "Reserved for future use," which is acceptable, but unused parameters add noise to the API surface.
**Fix:** No action needed if this is planned for a future phase. If not, consider removing it until actually needed (YAGNI).

### IN-02: `import math` inside test function

**File:** `tests/test_solver.py:112`
**Issue:** `import math` is placed inside `test_overflow_guard` rather than at module level with the other imports. This is functional but inconsistent with the rest of the file.
**Fix:** Move `import math` to the top of the file alongside the other imports.

---

_Reviewed: 2026-04-12_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_

---
phase: 03-snowpark-udf-data-pipeline
reviewed: 2026-04-12T00:00:00Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - snowpark/__init__.py
  - snowpark/udf_handler.py
  - tests/test_udf_handler.py
  - snowpark/deploy.sql
  - snowpark/deploy_secure.sql
  - snowpark/reference_query.sql
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-04-12
**Depth:** standard
**Files Reviewed:** 6
**Status:** issues_found

## Summary

The Snowpark UDF handler (`udf_handler.py`) is well-written: the `datetime`-before-`date` isinstance ordering is correct, input validation is thorough, and the blanket exception handler is intentional per security requirements (T-03-03). The test suite covers valid cases, edge cases, type coercion, and exception safety.

The primary concern is the full duplication of the XIRR solver logic inside `deploy_secure.sql`. This inline copy mirrors the Phase 1 solver exactly today but will silently drift if the solver is updated. Two warnings and two informational items follow.

## Warnings

### WR-01: Full solver duplication in deploy_secure.sql risks silent drift

**File:** `snowpark/deploy_secure.sql:14-137`
**Issue:** The entire XIRR solver (validation, aggregation, bracket subdivision, Brent's method) is copy-pasted inline for the secure UDF variant. If `xirr_calculator/solver.py` or `xirr_calculator/validation.py` is updated (bug fix, constant change, algorithm improvement), the inline copy in `deploy_secure.sql` will not be updated automatically. This creates a risk of the two code paths producing different results for the same inputs.
**Fix:** Add a header comment in `deploy_secure.sql` noting the source commit hash and the files it was derived from, so future maintainers know to re-sync. For example:

```sql
-- GENERATED FROM: xirr_calculator/solver.py + xirr_calculator/validation.py
-- SOURCE COMMIT: <hash>
-- If solver logic changes, regenerate this inline UDF.
```

Alternatively, consider a build script that generates `deploy_secure.sql` from the Python source to prevent manual drift.

### WR-02: Mismatched array lengths not explicitly validated

**File:** `snowpark/udf_handler.py:38-63`
**Issue:** If `dates_array` and `amounts_array` have different lengths, the handler passes them through to `xirr()` without explicit validation. The downstream `zip()` in `_aggregate_same_day` silently truncates to the shorter list, which could produce incorrect results without any error signal. The same issue exists in `deploy_secure.sql:23-31`.
**Fix:** Add a length check before processing:

```python
if len(dates_array) != len(amounts_array):
    return None
```

## Info

### IN-01: Duplicate test cases for valid input

**File:** `tests/test_udf_handler.py:56-67`
**Issue:** `test_valid_case_returns_float` (line 56) and `test_valid_case_value_matches_solver` (line 63) perform the same call with the same data and assert nearly identical conditions (both check the return value against `EXPECTED_XIRR` within `1e-6`). The only difference is `test_valid_case_returns_float` also asserts `isinstance(result, float)`, but this is also covered by `test_return_type_is_float_or_none` (line 115).
**Fix:** Merge the two tests into one, or differentiate them by testing distinct behavior (e.g., one tests the string-date path, the other tests the date-object path).

### IN-02: Unpinned package versions in deploy SQL

**File:** `snowpark/deploy.sql:19`
**Issue:** `PACKAGES = ('scipy', 'numpy')` uses unpinned versions. The file already contains a comment (lines 39-46) recommending version pinning, so this is tracked. Noting here for completeness -- unpinned packages mean Snowflake picks the latest available version at deploy time, which could introduce breaking changes.
**Fix:** Pin versions before production deployment per the existing TODO comment:

```sql
PACKAGES = ('scipy==1.X.Y', 'numpy==1.X.Y')
```

---

_Reviewed: 2026-04-12_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_

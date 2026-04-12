# Architecture Research — XIRR Calculator

**Project:** XIRR Calculator / Snowpark UDF
**Mode:** Ecosystem / Architecture dimension
**Confidence:** MEDIUM

## Key Findings

- Four natural layers: UDF Wrapper, Input Validation, Numerical Core (NPV + root finder), Error Reporting
- UDF wrapper must be thin adapter — all numerical logic in plain Python modules testable without Snowflake
- Snowflake passes dates in ARRAY arguments as strings (not Python date objects); UDF must parse them
- Brent's method (`scipy.optimize.brentq`) on bracket (-0.9999, 10.0) is the correct primary solver
- Day fractions (ACT/365) must be computed once at input boundary, not inside NPV loop
- Build order (bottom-up): `errors.py` → `validation.py` → `core.py` → `udf.py`

## Component Boundaries

| Component | Responsibility | File |
|-----------|----------------|------|
| UDF Wrapper | Snowflake type translation, exception boundary, registration | `xirr/udf.py` |
| Input Validator | Type coercion, sign-change check, date normalization | `xirr/validation.py` |
| NPV Objective Function | Computes NPV at given rate using day-count fractions | `xirr/core.py` |
| Root Finder | `scipy.optimize.brentq` primary, `newton` fallback | `xirr/core.py` |
| Error Hierarchy | `XIRRError`, `ConvergenceError`, `ValidationError` | `xirr/errors.py` |

## Data Flow

```
Snowflake Table (dates col, amounts col)
    │
    │  Stored procedure: ARRAY_AGG(date), ARRAY_AGG(amount) WITHIN GROUP (ORDER BY date)
    ▼
SELECT xirr_udf(dates_array, amounts_array)
    │
    │  Snowflake passes list[str] for dates, list[float] for amounts
    ▼
udf_xirr(dates: list, amounts: list)  [udf.py]
    │
    │  str → datetime.date, Decimal → float
    ▼
validate_inputs()  [validation.py]
    │
    │  Returns (cashflows: list[float], day_fractions: list[float])
    │  OR raises ValidationError → UDF returns None → Snowflake NULL
    ▼
xirr_solve(cashflows, day_fractions)  [core.py]
    │
    │  scipy.optimize.brentq on npv() with bracket (-0.9999, 10.0)
    ▼
float rate  (e.g. 0.1542)
    ▼
Snowflake FLOAT column result
```

## Build Order

1. `errors.py` — no dependencies; define exception hierarchy
2. `validation.py` — depends only on errors + stdlib; fully testable locally
3. `core.py` — depends on errors + scipy; testable locally with scipy installed
4. `udf.py` — depends on all above; only file requiring Snowflake access

## Snowpark Registration (verify against current docs)

```python
session.udf.register(
    func=udf_xirr,
    name="XIRR_UDF",
    return_type=FloatType(),
    input_types=[ArrayType(StringType()), ArrayType(DoubleType())],
    is_permanent=True,
    stage_location="@my_stage",
    replace=True,
    packages=["scipy", "numpy"]
)
```

## SQL Calling Convention

```sql
SELECT fund_id,
       XIRR_UDF(
           ARRAY_AGG(cash_flow_date::STRING) WITHIN GROUP (ORDER BY cash_flow_date),
           ARRAY_AGG(cash_flow_amount)       WITHIN GROUP (ORDER BY cash_flow_date)
       ) AS xirr_rate
FROM cash_flows
GROUP BY fund_id;
```

`WITHIN GROUP (ORDER BY cash_flow_date)` required on both aggregations to keep arrays parallel.

## Open Questions

- Confirm `ArrayType(StringType())` is correct Snowpark type for DATE arrays
- NULL-vs-sentinel return strategy for non-convergence
- Exact Snowflake Anaconda channel scipy version

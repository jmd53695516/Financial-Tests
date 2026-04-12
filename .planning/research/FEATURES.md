# Features Research — XIRR Calculator

**Project:** XIRR Calculator / Snowpark Python UDF
**Mode:** Ecosystem / Features dimension
**Confidence:** MEDIUM

## Key Findings

1. **Excel compatibility is the non-negotiable baseline.** Excel XIRR uses Newton-Raphson with a hardcoded 0.1 initial guess, 365-day year basis, ~1e-7 tolerance, ~100 max iterations.
2. **The PE J-curve is the critical edge case.** Early capital calls followed by later distributions cause Newton-Raphson to diverge. Brent's method fallback is essential.
3. **Non-convergence must return NULL, never raise an exception.** Unhandled exceptions in Snowpark UDFs surface as cryptic SQL errors.
4. **Multiple IRR is real in PE.** Cash flows with more than one sign change can have multiple positive real roots. Need deterministic selection strategy.
5. **Input validation before computation is high-leverage.** Sign change detection, length matching, and minimum-count checks are O(n) and cheap.

## Table Stakes (must have or results are wrong/unreliable)

| Feature | Why Expected | Complexity |
|---------|--------------|------------|
| Excel XIRR-compatible output (0.1 start, 1e-7 tol, 100 iter, 365-day basis) | Ground truth for every PE analyst | MEDIUM |
| Accepts parallel float-amounts + date arrays | Universal XIRR function contract | LOW |
| Sign convention: outflows negative, inflows positive | Universal in finance | LOW |
| Sign change validation before computing | No sign change = no real IRR; detect fast, return NULL | LOW |
| Non-convergence returns NULL (not exception, not NaN) | Snowpark UDFs must never raise unhandled exceptions | LOW |
| Length validation: amounts and dates arrays must match | Silent mismatch produces wrong results | LOW |
| Minimum cash flow count (>=2) | Single flow has no IRR | LOW |
| Internal date sorting — callers need not pre-sort | Excel doesn't require sorted input | LOW |
| Scalar float return | Snowpark UDF contract; NULL for no-solution | LOW |
| Test suite vs Excel-verified known cases | Unvalidated function is untrustworthy | MEDIUM |

## Differentiators (competitive advantage over basic implementations)

| Feature | Value Proposition | Complexity |
|---------|-------------------|------------|
| Brent's method fallback when Newton-Raphson diverges | PE J-curve cash flows cause Newton divergence; Brent's guarantees convergence when bracketed | MEDIUM |
| All-inflow/all-outflow detection before iterating | Fast guard saving wasted computation; returns NULL immediately | LOW |
| Zero-amount cash flow filtering | Prevents divide-by-zero in derivative; noise-tolerant | LOW |
| numpy-vectorized NPV/derivative evaluation | At scale (thousands of funds), vectorization matters | MEDIUM |
| Documented NULL-means contract | SQL callers need to distinguish "no IRR" from "bad input" | LOW |
| Multiple root: documented selection strategy | Deterministic behavior callers can rely on | LOW |
| Same-day cash flow handling | Multiple capital calls/distributions on same date are common in PE | LOW |
| NAV-as-terminal-value test case | PE fund in-progress analysis pattern | LOW |

## Anti-Features (deliberately not building)

| Feature | Why Problematic | Alternative |
|---------|-----------------|-------------|
| Return all roots from multiple-IRR cases | UDFs return a scalar; breaks contract | Document selection strategy |
| MOIC / DPI / RVPI in same function | Scope creep; ratio metrics, not rate-of-return | Separate SQL expressions or UDFs |
| Annualized vs period return toggle | XIRR is defined as annual; changing convention breaks Excel comparisons | Post-process outside UDF |
| FX / currency conversion | Data pipeline concern, not numerical methods | Handle in stored procedure |
| Monte Carlo sensitivity / confidence intervals | Wrong layer for a UDF | External analytical layer |
| Excel file I/O | Out of scope per PROJECT.md | pandas if needed |
| Modified IRR (MIRR) | Different algorithm, different use case | Separate UDF |

## Feature Dependencies

```
[Input validation (length match, count >= 2, sign change check)]
    └──gates──> [All computation]

[Date parsing + day-fraction calculation (365-day basis)]
    └──requires──> [NPV function]
                       └──requires──> [Newton-Raphson root finding]
                                          └──fallback──> [Brent's method]

[numpy vectorization]
    └──enhances──> [NPV function]

[Sign change count > 1]
    └──triggers──> [Multiple root selection strategy]
```

## MVP Definition

**v1 (Launch with):**
- Input validation (lengths, count, sign check)
- Date parsing + 365-day day-fraction calculation
- numpy-vectorized NPV + derivative
- Newton-Raphson (Excel-compatible: 0.1 start, 1e-7 tol, 100 iter)
- Brent's method fallback on Newton failure
- NULL return for all no-solution/non-convergence cases
- Test suite: Excel-verified cases

**v1.x (After validation):**
- Same-day cash flow aggregation
- Configurable tolerance/max_iter
- Zero-amount filtering

**v2+ (Defer):**
- Multiple root diagnostic reporting
- Performance benchmarking harness
- NAV-as-terminal-value explicit test coverage

## Open Questions

1. Verify scipy.optimize.brentq available in current Snowflake Anaconda channel
2. Confirm Excel day-count basis (actual days / 365, not 365.25)
3. Validate multiple root selection policy with PE domain experts
4. NULL vs exception for input errors — keep primary UDF simple

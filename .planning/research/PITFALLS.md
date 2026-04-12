# Pitfalls Research — XIRR Calculator

**Project:** XIRR Calculator / Snowpark UDF
**Mode:** Pitfalls (domain-specific)
**Confidence:** HIGH — numerical analysis pitfalls are established literature

## Key Findings

1. **Brent's method over pure Newton-Raphson is non-negotiable.** Newton-Raphson overshoots on PE-style cash flow curves.
2. **Silence is the most dangerous failure mode.** Returning `0.0` when no IRR exists corrupts financial reporting silently. Return `None` (SQL NULL).
3. **Excel's XIRR uses 365 exactly — not 365.25.** Wrong divisors drift on multi-year PE funds.
4. **Snowflake's Anaconda channel pins old scipy versions.** Verify exact version before writing solver code.
5. **Per-row scalar UDFs at fund scale will timeout.** Must `ARRAY_AGG` before calling UDF — one call per fund.

## Critical Pitfalls

### Pitfall 1: Newton-Raphson Divergence
**What:** Near regions where f'(r) approaches zero, Newton-Raphson overshoots catastrophically — rates like -99.99 or +1000.0.
**Prevention:** Use `scipy.optimize.brentq` as primary solver. Guaranteed convergence when bracket exists.
**Phase:** Phase 1 — Core solver

### Pitfall 2: Silent Wrong Answer on No-Solution
**What:** Catching brentq ValueError with `return 0.0` — a valid IRR meaning "break even," not a safe sentinel.
**Prevention:** Return `None` (SQL NULL) for all non-convergence cases. Document the contract.
**Phase:** Phase 1 — convergence handling

### Pitfall 3: Multiple IRR — Arbitrary Root Selection
**What:** Cash flows with >1 sign change have multiple valid roots. Solver finds whichever its starting point lands near.
**Prevention:** Count sign changes before solving. Match Excel's convention (0.1 initial guess, first converging root). Document explicitly.
**Phase:** Phase 1 (core solver) + Phase 2 (test suite)

### Pitfall 4: Wrong Year Fraction Divisor
**What:** Using 365.25 or 360 instead of 365 diverges from Excel over multi-year PE funds.
**Prevention:** Use `(date_i - date_0).days / 365` — exact integer 365. Define as named constant. Validate against Excel reference cases spanning leap years.
**Phase:** Phase 1

### Pitfall 5: Degenerate Inputs Reach Solver
**What:** All-negative cash flows (young PE funds), single cash flow, all-zero amounts, unsorted dates.
**Prevention:** Validate before solver: >=2 cash flows, at least one positive and one negative, sort internally, reject NULLs.
**Phase:** Phase 1

### Pitfall 6: Snowpark UDF Non-Picklable Closure
**What:** Snowpark serializes UDF function at registration. Class methods or captured state cause `PicklingError`.
**Prevention:** Pure top-level function. Import scipy/numpy inside function body, not module level.
**Phase:** Phase 2 — Snowpark integration

### Pitfall 7: scipy Version Lock
**What:** Snowflake pins scipy version that lags latest. Newer APIs may be unavailable.
**Prevention:** Query `information_schema.packages` first. Use `scipy.optimize.brentq` directly (stable since scipy 0.10).
**Phase:** Phase 2 — first step of deployment

### Pitfall 8: Per-Row UDF Performance Collapse
**What:** Scalar UDF called once per fund row without ARRAY_AGG. 1000 funds takes 20+ minutes.
**Prevention:** Stored procedure must ARRAY_AGG before calling UDF. Benchmark with 1000+ funds.
**Phase:** Phase 3 — performance testing

### Pitfall 9: Overflow in Power Computation
**What:** `(1 + r)^t` with extreme rates overflows float64. NumPy returns inf silently.
**Prevention:** Set upper bracket to economically sufficient bound (e.g., 100.0). Add overflow guards in NPV function.
**Phase:** Phase 1

### Pitfall 10: Date Type Mismatch
**What:** Snowflake sends DATE as datetime.date; TIMESTAMP sends datetime.datetime with timezone. Mixing breaks arithmetic.
**Prevention:** Register as DateType(). Normalize at UDF top. Test with actual Snowflake DATE columns.
**Phase:** Phase 2

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Newton-Raphson divergence | Phase 1 | Known-divergent cash flow returns NULL |
| Silent wrong answer | Phase 1 | All-positive flows return NULL |
| Multiple IRR | Phase 1 + 2 | Multi-sign-change case asserts documented convention |
| Date divisor wrong | Phase 1 | Excel match >=4 decimal places, 5+ cases |
| Input validation omitted | Phase 1 | Single flow, all-zero, unsorted → NULL cleanly |
| UDF serialization failure | Phase 2 | register() succeeds without error |
| scipy version lock | Phase 2 | information_schema query; local env pinned |
| Per-row UDF performance | Phase 3 | 1000 funds in <60 seconds |
| Overflow in power | Phase 1 | NPV with r=99.0, t=20 years no error |
| Date type mismatch | Phase 2 | UDF called with actual DATE column |

## "Looks Done But Isn't" Checklist

- [ ] Tests for cash flows with NO valid IRR — verify NULL returned, not 0.0
- [ ] At least 3 Excel reference cases with known XIRR — match to 4+ decimal places
- [ ] Test case with 3+ sign changes; chosen root behavior documented
- [ ] Test with same-day cash flows, single-day fund, 20-year fund
- [ ] UDF invoked via session.sql() with actual DATE columns
- [ ] NULL input handling in arrays
- [ ] Snowflake scipy version queried and local env matches

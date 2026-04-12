# Research Summary — XIRR Calculator

## Executive Summary

This project is a Snowpark Python UDF that computes XIRR for irregular cash flows, primarily for PE fund performance reporting. Excel XIRR is the universal benchmark. The recommended approach is `scipy.optimize.brentq` as the primary solver over Newton-Raphson — Brent's method guarantees convergence, critical for PE J-curve cash flows. Both scipy and numpy are available in Snowflake's Anaconda channel. Day-count basis must be ACT/365 (integer 365, not 365.25), and non-convergence must return SQL NULL.

## Key Findings

**Stack:**
- Python 3.11, scipy (`brentq`), numpy, stdlib `datetime`
- No third-party XIRR packages needed — hand-written NPV + `brentq` is simpler and fully controllable
- pytest with parametrize for known-answer fixtures cross-verified against Excel
- CRITICAL: Exact scipy/numpy channel versions must be queried in target Snowflake account

**Features:**
- Table stakes: Excel-compatible output (0.1 start, 1e-7 tol, 100 iter, 365-day basis), sign-change validation, NULL on non-convergence, length validation, internal date sorting, test suite vs Excel
- Differentiators: Brent's fallback, numpy-vectorized NPV, documented NULL contract, deterministic multiple-root selection
- Defer: same-day aggregation, configurable tolerance, multiple root diagnostic reporting

**Architecture:**
- Four layers, strict build order: `errors.py` → `validation.py` → `core.py` → `udf.py`
- Only `udf.py` requires Snowflake; all other modules are locally testable
- Snowflake passes dates as strings in ARRAY args; parse at UDF boundary
- SQL callers must `ARRAY_AGG(...) WITHIN GROUP (ORDER BY date)` — one UDF call per fund

**Top Pitfalls:**
1. Newton-Raphson divergence — use `brentq` as primary
2. Returning 0.0 on non-convergence — 0.0 is a valid IRR; NULL is the only safe sentinel
3. Wrong year-fraction divisor (365.25 or 360) — Excel uses exactly 365
4. Degenerate inputs reaching solver — validate first: >=2 flows, at least one positive + one negative
5. Per-row UDF invocation — ARRAY_AGG before calling is mandatory

## Roadmap Implications

**Suggested: 3 phases (bottom-up build order)**

**Phase 1: Numerical Core and Input Validation (local, no Snowflake)**
- Build `errors.py` → `validation.py` → `core.py` with full test coverage
- Excel-verified known-answer test cases
- Addresses all table-stakes features and pitfalls 1, 2, 4, 5, 9

**Phase 2: Snowpark Integration and Deployment**
- Thin `udf.py` wrapper after numerical core is proven
- Query `information_schema.packages` first; verify type mapping
- Addresses pitfalls 6 (serialization), 7 (version lock), 10 (date types)

**Phase 3: Performance Validation and Hardening**
- Benchmark: 1,000 funds in <60 seconds
- Full edge-case coverage (multiple sign changes, same-day flows, 20-year funds, NULL elements)
- Addresses pitfall 8 (per-row performance)

## Research Flags

- **Needs live verification (Phase 2):** Snowflake Anaconda channel versions, `ArrayType(StringType())` for DATE arrays, function pickling behavior
- **Standard patterns (no research needed):** Phase 1 numerical methods, Phase 3 benchmarking

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | scipy/numpy confirmed mid-2025; exact versions need live check |
| Features | MEDIUM | Excel XIRR requirements well-established |
| Architecture | MEDIUM | Four-layer pattern sound; DATE type mapping unverified |
| Pitfalls | HIGH | Established numerical analysis literature |

**Overall: MEDIUM** — strong on numerical methods, needs Snowflake-specific verification at deployment time.

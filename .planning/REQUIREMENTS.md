# Requirements: XIRR Calculator

**Defined:** 2026-04-12
**Core Value:** Accurate XIRR calculation that handles PE edge cases reliably at scale inside Snowflake.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Data Access

- [ ] **DATA-01**: UDF uses Snowpark session to query hierarchy and transactions tables directly
- [ ] **DATA-02**: UDF joins transactions to hierarchy table to determine cash flow types (market value vs IRR cash flows)
- [ ] **DATA-03**: UDF applies hierarchy weight column to compute signed amounts (weight controls +/- sign)
- [ ] **DATA-04**: UDF filters transactions where GL posted date is after the as-of date parameter
- [ ] **DATA-05**: UDF aggregates cash flows via DataFrames in SQL before XIRR computation (critical for 2M+ row funds)
- [ ] **DATA-06**: UDF computes NAV/market value via hierarchy join on separate ID for terminal cash flow

### Input Handling

- [ ] **INP-01**: UDF accepts fund identifier and scalar as-of date parameter
- [ ] **INP-02**: UDF uses effective dates (not GL dates) for XIRR day-fraction calculation
- [ ] **INP-03**: UDF sorts aggregated cash flows internally by effective date
- [ ] **INP-04**: UDF requires minimum 2 cash flows after as-of filtering; returns NULL otherwise

### Numerical Core

- [ ] **NUM-01**: XIRR calculation matches Excel XIRR behavior (0.1 initial guess, ~1e-7 tolerance, 100 max iterations, ACT/365 day-count basis)
- [ ] **NUM-02**: Brent's method (`scipy.optimize.brentq`) used as primary solver with bracket (-0.9999, 10.0)
- [ ] **NUM-03**: Sign change validation before computing — no sign change returns NULL
- [ ] **NUM-04**: Non-convergence returns NULL (not exception, not 0.0, not NaN)
- [ ] **NUM-05**: numpy-vectorized NPV and derivative evaluation for performance
- [ ] **NUM-06**: Overflow guards for extreme rate values in power computation

### Edge Case Handling

- [ ] **EDGE-01**: All-inflow or all-outflow cash flows detected and return NULL immediately
- [ ] **EDGE-02**: Multiple root detection — when sign changes > 1, uses documented deterministic selection strategy (smallest positive root)
- [ ] **EDGE-03**: Same-day cash flows handled correctly (multiple transactions on same effective date)
- [ ] **EDGE-04**: NAV-as-terminal-value pattern supported — market value included as final positive cash flow for in-progress fund IRR

### Testing & Validation

- [ ] **TEST-01**: Test suite validated against Excel-verified known XIRR results (minimum 5 cases spanning leap years)
- [ ] **TEST-02**: NAV-as-terminal-value test case — in-progress fund with market value as final cash flow
- [ ] **TEST-03**: Tests cover degenerate inputs: single flow, all-positive, all-negative, empty after filtering
- [ ] **TEST-04**: Tests cover as-of date filtering — same fund returns different XIRR for different as-of dates

### Snowpark Integration

- [ ] **SNOW-01**: UDF returns scalar float (NULL for no-solution) compatible with Snowpark UDF constraints
- [ ] **SNOW-02**: UDF deployable as permanent Snowpark Python UDF with scipy and numpy dependencies
- [ ] **SNOW-03**: UDF uses Snowpark session for table access within UDF execution context
- [ ] **SNOW-04**: scipy/numpy versions pinned to match Snowflake Anaconda channel

## v2 Requirements

### Enhanced Diagnostics

- **DIAG-01**: Multiple root diagnostic reporting (which roots were found, which was selected)
- **DIAG-02**: Configurable tolerance and max iterations parameters
- **DIAG-03**: Performance benchmarking harness for large fund portfolios

### Data Robustness

- **DATA-01**: Zero-amount cash flow filtering before computation
- **DATA-02**: NULL element handling within input arrays

## Out of Scope

| Feature | Reason |
|---------|--------|
| Table DDL (hierarchy, transactions) | Tables already exist; UDF queries them directly |
| MOIC / DPI / RVPI metrics | Different calculations, not rate-of-return; separate UDFs if needed |
| Modified IRR (MIRR) | Different algorithm and use case |
| FX / currency conversion | Data pipeline concern handled upstream |
| Monte Carlo / confidence intervals | Wrong layer for a scalar UDF |
| Excel file I/O | Data comes from Snowflake tables |
| Return all roots for multiple-IRR | UDF returns scalar; breaks contract |
| Annualized vs period return toggle | XIRR is annual by definition; post-process outside UDF |
| UI or CLI interface | Library/function only |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| NUM-01 | Phase 1 | Pending |
| NUM-02 | Phase 1 | Pending |
| NUM-03 | Phase 1 | Pending |
| NUM-04 | Phase 1 | Pending |
| NUM-05 | Phase 1 | Pending |
| NUM-06 | Phase 1 | Pending |
| INP-01 | Phase 1 | Pending |
| INP-02 | Phase 1 | Pending |
| INP-03 | Phase 1 | Pending |
| INP-04 | Phase 1 | Pending |
| EDGE-01 | Phase 1 | Pending |
| EDGE-02 | Phase 1 | Pending |
| EDGE-03 | Phase 1 | Pending |
| EDGE-04 | Phase 1 | Pending |
| TEST-01 | Phase 2 | Pending |
| TEST-02 | Phase 2 | Pending |
| TEST-03 | Phase 2 | Pending |
| TEST-04 | Phase 2 | Pending |
| DATA-01 | Phase 3 | Pending |
| DATA-02 | Phase 3 | Pending |
| DATA-03 | Phase 3 | Pending |
| DATA-04 | Phase 3 | Pending |
| DATA-05 | Phase 3 | Pending |
| DATA-06 | Phase 3 | Pending |
| SNOW-01 | Phase 3 | Pending |
| SNOW-02 | Phase 3 | Pending |
| SNOW-03 | Phase 3 | Pending |
| SNOW-04 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 24 total
- Mapped to phases: 24
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-12*
*Last updated: 2026-04-12 — traceability populated after roadmap creation*

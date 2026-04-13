# Roadmap: XIRR Calculator

## Overview

Build a Snowpark Python UDF that computes XIRR for PE fund cash flows inside Snowflake. The work proceeds bottom-up: first prove the numerical core is correct locally, then validate it against Excel-known results, then wrap it in the Snowpark UDF with a full SQL-level data pipeline. Each phase delivers a independently verifiable capability before the next builds on it.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Numerical Core** - XIRR solver engine with input validation and edge case handling (local, no Snowflake required)
- [ ] **Phase 2: Test Suite** - Excel-verified test coverage proving the solver is correct across all known cash flow patterns
- [ ] **Phase 3: Snowpark UDF & Data Pipeline** - Full UDF wrapping the proven core with Snowpark data access, SQL aggregation, and deployment configuration

## Phase Details

### Phase 1: Numerical Core
**Goal**: A locally runnable Python module correctly computes XIRR for arbitrary cash flows using Brent's method, validates inputs, and returns NULL for all degenerate cases
**Depends on**: Nothing (first phase)
**Requirements**: NUM-01, NUM-02, NUM-03, NUM-04, NUM-05, NUM-06, INP-01, INP-02, INP-03, INP-04, EDGE-01, EDGE-02, EDGE-03, EDGE-04
**Success Criteria** (what must be TRUE):
  1. Given a valid list of cash flows and dates, the solver returns an XIRR rate matching Excel's output to at least 1e-7 tolerance using ACT/365 day-count
  2. Given cash flows with no sign change (all-inflow or all-outflow), the function returns NULL without raising an exception
  3. Given a convergence failure within the bracket, the function returns NULL (not 0.0, not NaN, not an exception)
  4. Given multiple sign changes in the cash flow series, the function applies the documented deterministic selection strategy (smallest positive root) and returns a single scalar
  5. Given multiple transactions on the same effective date, the function handles them correctly without errors
**Plans:** 2 plans
Plans:
- [x] 01-01-PLAN.md -- Package scaffold, validation layer, and vectorized XNPV formula
- [x] 01-02-PLAN.md -- Bracket subdivision solver and smoke tests for all 14 requirements

### Phase 2: Test Suite
**Goal**: A pytest suite validates the numerical core against Excel-verified known answers and documents the NULL contract for every degenerate input pattern
**Depends on**: Phase 1
**Requirements**: TEST-01, TEST-02, TEST-03, TEST-04
**Success Criteria** (what must be TRUE):
  1. Running `pytest` passes with no failures across at least 5 Excel-verified XIRR cases spanning leap years
  2. A test case for NAV-as-terminal-value (in-progress fund with market value as final cash flow) passes and produces the expected rate
  3. Tests for single flow, all-positive, all-negative, and empty-after-filtering all return NULL and pass
  4. Tests for the same fund with two different as-of dates produce two different XIRR values, both matching expected results
**Plans:** 1 plan
Plans:
- [x] 02-01-PLAN.md -- Acceptance tests: 5 Excel-verified XIRR cases, NAV terminal value, NULL contract, as-of date filtering

### Phase 3: Snowpark UDF & Data Pipeline
**Goal**: A deployable Snowpark Python UDF accepts pre-aggregated cash flow arrays (dates and amounts), computes XIRR using the Phase 1 solver, and returns a scalar float or NULL. A reference SQL query demonstrates the full data pipeline (join, filter, aggregate, call UDF).
**Depends on**: Phase 2
**Requirements**: DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06, SNOW-01, SNOW-02, SNOW-03, SNOW-04
**Success Criteria** (what must be TRUE):
  1. The UDF, called with date and amount arrays, returns the correct XIRR rate using the Phase 1 solver
  2. Cash flow aggregation happens in SQL (reference query) before the UDF runs — the UDF receives pre-aggregated arrays
  3. The UDF returns NULL (SQL NULL) for inputs with no qualifying cash flows
  4. The UDF deploys successfully as a permanent Snowpark Python UDF with scipy and numpy versions pinned to the Snowflake Anaconda channel
**Plans:** 2 plans
Plans:
- [x] 03-01-PLAN.md -- UDF handler module wrapping Phase 1 solver with array-to-list conversion and unit tests
- [x] 03-02-PLAN.md -- Deployment DDL and reference SQL query demonstrating full data pipeline

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Numerical Core | 0/2 | Planning complete | - |
| 2. Test Suite | 0/1 | Planning complete | - |
| 3. Snowpark UDF & Data Pipeline | 0/2 | Planning complete | - |

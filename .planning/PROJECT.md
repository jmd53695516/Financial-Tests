# Financial Tests — XIRR Calculator

## What This Is

A Python XIRR (Extended Internal Rate of Return) calculator for private equity fund cash flows. Designed to be imported into Snowflake as a Snowpark Python UDF, callable from stored procedures. Handles the irregular timing of capital calls and distributions typical in PE fund analysis.

## Core Value

Accurate XIRR calculation that handles PE edge cases (multiple IRRs, non-convergence, large datasets) reliably at scale inside Snowflake.

## Requirements

### Validated

- [x] XIRR calculation matching Excel's XIRR behavior for standard cash flows — Validated in Phase 1: Numerical Core
- [x] Handles multiple IRR scenarios (sign changes producing multiple valid rates) — Validated in Phase 1: Numerical Core (smallest positive root selection)
- [x] Graceful handling when IRR does not converge (no-solution cases) — Validated in Phase 1: Numerical Core (returns None, never raises)

### Active

- [x] Performant with large datasets (hundreds of cash flows per fund, many funds) — Validated in Phase 3: Stress tested with 2M rows, 1000 funds, 1.93ms/fund
- [x] Compatible with Snowpark Python UDF constraints (limited package set) — Validated in Phase 3: Only scipy, numpy, and stdlib used
- [x] Returns single rate value as output — Validated in Phase 3: UDF returns FLOAT or NULL
- [x] Comprehensive test suite validating against known results — Validated in Phase 2: Test Suite (5 Excel-verified cases, NAV test, NULL contract, as-of date filtering)

### Out of Scope

- Snowflake deployment automation — user deploys the UDF themselves
- UI or CLI interface — this is a library/function only
- External function / API Gateway approach — Snowpark UDF only
- Excel file I/O — data comes from Snowflake tables via stored procedure

## Current Milestone: v1.0 XIRR Calculator

**Goal:** Build an accurate XIRR calculator as a Snowpark Python UDF that queries fund data, aggregates cash flows, and computes XIRR — all within Snowflake.

**Target features:**
- Data access via Snowpark session — queries hierarchy and transactions tables directly
- SQL-level aggregation (join, weight/sign application, as-of date filtering) via DataFrames for performance with 2M+ row funds
- Numerical core using Brent's method with Excel-matching XIRR behavior
- Edge case handling (all-inflow/outflow, multiple roots, same-day flows, NAV-as-terminal)
- Comprehensive test suite validated against Excel results
- Snowpark UDF compatibility (scipy/numpy, scalar return)

## Context

- **Domain:** Private equity fund performance measurement
- **Environment:** Snowflake Snowpark Python UDFs have a limited package ecosystem (numpy, scipy available; some packages restricted)
- **Cash flow patterns:** PE funds have irregular capital calls (negative) and distributions (positive) with unpredictable timing — classic XIRR use case
- **Data model:** Hierarchy table maps transaction types to calculations (market value vs IRR cash flows) with a weight column controlling sign (+/-). Transactions table holds fund data with both GL posted date and effective date.
- **Data access:** UDF is a pure calculator — accepts pre-aggregated ARRAY inputs from SQL. The calling SQL query handles join, weight/sign multiplication, as-of date filtering, and aggregation. Funds can have 2M+ rows — aggregation in SQL is critical for performance.
- **Date logic:** Effective dates used for XIRR day fractions. GL posted dates used for as-of date filtering. An as-of date parameter controls which transactions are included.
- **NAV-as-terminal:** Market value (computed via hierarchy join on a different ID) is included as the final positive cash flow for in-progress fund IRR calculations.
- **Integration:** Snowpark Python UDF accepts pre-aggregated arrays, computes XIRR. Reference SQL query handles the full pipeline (join, filter, aggregate, call UDF). Inline secure variant available for Secure Data Sharing.
- **Precision:** Should produce results consistent with Excel XIRR for standard cases

## Constraints

- **Runtime:** Must run within Snowpark Python UDF execution environment with Snowpark session access
- **Dependencies:** Limited to packages available in Snowflake's Anaconda channel (numpy, scipy are available)
- **Output:** Single numeric rate (decimal) — no structured return objects needed
- **Language:** Python

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Snowpark UDF over external function | Simpler deployment, lower latency, no infrastructure to manage | Confirmed |
| Pure UDF with ARRAY inputs | UDF accepts pre-aggregated arrays from SQL — no session access, no stored procedure. SQL layer handles data pipeline. | Confirmed — Phase 3 |
| Inline secure UDF for data sharing | All Python inlined in CREATE SECURE FUNCTION for Secure Data Sharing with client_id row-level security | Confirmed — Phase 3 |
| Brent's method (brentq) for root finding | Standard numerical approach for IRR; scipy available in Snowpark; bracket subdivision over (-0.9999, 10.0) with 100 points | Confirmed — Phase 1 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? -> Move to Out of Scope with reason
2. Requirements validated? -> Move to Validated with phase reference
3. New requirements emerged? -> Add to Active
4. Decisions to log? -> Add to Key Decisions
5. "What This Is" still accurate? -> Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-12 after Phase 3 (Snowpark UDF & Data Pipeline) complete*

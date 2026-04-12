# Financial Tests — XIRR Calculator

## What This Is

A Python XIRR (Extended Internal Rate of Return) calculator for private equity fund cash flows. Designed to be imported into Snowflake as a Snowpark Python UDF, callable from stored procedures. Handles the irregular timing of capital calls and distributions typical in PE fund analysis.

## Core Value

Accurate XIRR calculation that handles PE edge cases (multiple IRRs, non-convergence, large datasets) reliably at scale inside Snowflake.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] XIRR calculation matching Excel's XIRR behavior for standard cash flows
- [ ] Handles multiple IRR scenarios (sign changes producing multiple valid rates)
- [ ] Graceful handling when IRR does not converge (no-solution cases)
- [ ] Performant with large datasets (hundreds of cash flows per fund, many funds)
- [ ] Compatible with Snowpark Python UDF constraints (limited package set)
- [ ] Returns single rate value as output
- [ ] Comprehensive test suite validating against known results

### Out of Scope

- Snowflake deployment automation — user deploys the UDF themselves
- UI or CLI interface — this is a library/function only
- External function / API Gateway approach — Snowpark UDF only
- Excel file I/O — data comes from Snowflake tables via stored procedure

## Context

- **Domain:** Private equity fund performance measurement
- **Environment:** Snowflake Snowpark Python UDFs have a limited package ecosystem (numpy, scipy available; some packages restricted)
- **Cash flow patterns:** PE funds have irregular capital calls (negative) and distributions (positive) with unpredictable timing — classic XIRR use case
- **Data model:** Hierarchy table maps transaction types to calculations (market value vs IRR cash flows) with a weight column controlling sign (+/-). Transactions table holds fund data with both GL posted date and effective date. The hierarchy join + weight multiplication happens upstream in the stored procedure.
- **Date logic:** UDF receives both effective dates (used for XIRR day fractions) and GL posted dates (used for as-of date filtering). An as-of date parameter controls which transactions are included.
- **NAV-as-terminal:** Market value (computed via hierarchy join on a different ID) is included as the final positive cash flow for in-progress fund IRR calculations.
- **Integration:** Function will be called by a Snowflake stored procedure that passes pre-computed signed cash flows, effective dates, GL dates, and an as-of date
- **Precision:** Should produce results consistent with Excel XIRR for standard cases

## Constraints

- **Runtime:** Must run within Snowpark Python UDF execution environment
- **Dependencies:** Limited to packages available in Snowflake's Anaconda channel (numpy, scipy are available)
- **Output:** Single numeric rate (decimal) — no structured return objects needed
- **Language:** Python

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Snowpark UDF over external function | Simpler deployment, lower latency, no infrastructure to manage | -- Pending |
| Newton-Raphson / Brent's method for root finding | Standard numerical approach for IRR; scipy available in Snowpark | -- Pending |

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
*Last updated: 2026-04-12 after initialization*

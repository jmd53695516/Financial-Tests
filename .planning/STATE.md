# Project State: XIRR Calculator

## Project Reference

**Core Value:** Accurate XIRR calculation that handles PE edge cases reliably at scale inside Snowflake.
**Current Focus:** Milestone v1.0 started — defining requirements and creating roadmap.

## Current Position

- **Milestone:** v1.0 XIRR Calculator
- **Phase:** Not started (defining requirements)
- **Plan:** —
- **Status:** Defining requirements
- **Last activity:** 2026-04-12 — Milestone v1.0 started

## Progress

[░░░░░░░░░░] 0%

## Recent Decisions

| Decision | Context |
|----------|---------|
| Snowpark UDF approach | Confirmed — simpler deployment, lower latency |
| UDF queries tables directly | UDF uses Snowpark session to access hierarchy/transactions, aggregate via DataFrames |
| Brent's method primary solver | scipy available in Snowpark, robust for XIRR |
| ACT/365 day-count basis | Match Excel XIRR behavior |
| NULL for no-solution | Not exception, not 0.0, not NaN |
| SQL-level aggregation | Critical for 2M+ row funds — aggregate in DataFrames before XIRR math |

## Pending Todos

(None)

## Blockers / Concerns

(None)

## Session Continuity

Last session: 2026-04-12
Stopped at: Milestone v1.0 started, updating requirements before roadmap creation
Resume file: N/A

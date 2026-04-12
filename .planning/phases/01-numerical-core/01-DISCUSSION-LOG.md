# Phase 1: Numerical Core - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-12
**Phase:** 01-numerical-core
**Areas discussed:** Function interface, Same-day flow handling, Multiple root search strategy, Project/module layout

---

## Function Interface

### Cash flow data format

| Option | Description | Selected |
|--------|-------------|----------|
| Separate lists (Recommended) | `xirr(dates, amounts, guess=0.1)` — mirrors scipy conventions, easy from DataFrame columns | |
| List of tuples | `xirr(cash_flows: list[tuple[date, float]])` — paired but requires unpacking | |
| Parallel numpy arrays | `xirr(dates: np.ndarray, amounts: np.ndarray)` — zero conversion overhead | |

**User's choice:** User asked "What about pandas and polars?" — after discussion confirmed that plain lists are correct for the solver boundary since Snowpark DataFrames handle data in Phase 3. Selected separate lists.
**Notes:** User considered DataFrame-native inputs but agreed the solver should be dependency-light.

### Parameter exposure

| Option | Description | Selected |
|--------|-------------|----------|
| Hardcoded Excel defaults (Recommended) | Simpler interface, matches NUM-01, v2 adds configurability | ✓ |
| Optional overrides now | `tol=1e-7, max_iter=100` as optional params | |

**User's choice:** Hardcoded Excel defaults
**Notes:** None

---

## Same-Day Flow Handling

| Option | Description | Selected |
|--------|-------------|----------|
| Keep separate (Recommended) | Pass all flows individually, mathematically equivalent | |
| Aggregate to net amount | Sum same-day flows before solving, reduces array size | ✓ |
| You decide | Claude picks | |

**User's choice:** Aggregate to net amount
**Notes:** User preferred aggregation despite recommendation to keep separate.

---

## Multiple Root Search Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Subdivide bracket (Recommended) | Split (-0.9999, 10.0) into sub-intervals, Brent's on each sign change, smallest positive root | ✓ |
| Single bracket only | One Brent's run on full bracket, may miss roots | |
| Multiple initial guesses | Newton-Raphson from several starting points, less deterministic | |

**User's choice:** Subdivide bracket
**Notes:** None

---

## Project/Module Layout

| Option | Description | Selected |
|--------|-------------|----------|
| Flat package (Recommended) | `xirr_calculator/` with solver.py, validation.py | |
| Single file | One xirr.py with everything | |
| You decide | Claude picks based on complexity | ✓ |

**User's choice:** You decide (Claude's discretion)
**Notes:** None

---

## Claude's Discretion

- Module/file layout — Claude will decide based on implementation complexity

## Deferred Ideas

None — discussion stayed within phase scope

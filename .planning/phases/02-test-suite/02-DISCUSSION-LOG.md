# Phase 2: Test Suite - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-12
**Phase:** 02-test-suite
**Areas discussed:** Leap year precision

---

## Area Selection

| Area | Description | Selected |
|------|-------------|----------|
| Excel reference data | Where do the 5+ Excel-verified XIRR cases come from? | |
| As-of date testing (TEST-04) | How to test as-of filtering at solver level | |
| Test organization | Extend existing file or create new modules | |
| Leap year precision | How precise should leap year testing be? | ✓ |

---

## Leap Year Precision

| Option | Description | Selected |
|--------|-------------|----------|
| Include Feb 29 dates (Recommended) | Create test cases with cash flows on Feb 29 of leap years | |
| Day-count edge cases | Test day fractions across leap year boundaries | |
| Minimal — just span the boundary | Ensure at least one case crosses a Feb 29 | |

**User's choice:** "Leap year really doesn't matter, the calculation gets annualized over 365 days"
**Notes:** User clarified that ACT/365 day-count divides by 365.0 always — leap years don't create a special case. The "spanning leap years" requirement just means test date ranges should naturally cross them.

---

## Claude's Discretion

- Excel reference data sourcing (Claude generates synthetic cases)
- As-of date test strategy (simulate filtering by providing subsets)
- Test organization (Claude decides file structure)

## Deferred Ideas

None

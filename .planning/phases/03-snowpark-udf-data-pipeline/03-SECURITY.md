---
phase: 03-snowpark-udf-data-pipeline
audited: 2026-04-12
asvs_level: 1
threats_total: 6
threats_closed: 6
threats_open: 0
block_on: open
status: SECURED
---

# Phase 03 Security Audit

**Phase:** 03 — snowpark-udf-data-pipeline
**Audited:** 2026-04-12
**ASVS Level:** 1
**Threats Closed:** 6/6
**Threats Open:** 0/6

---

## Threat Verification

| Threat ID | Category | Disposition | Status | Evidence |
|-----------|----------|-------------|--------|----------|
| T-03-01 | Tampering | mitigate | CLOSED | `snowpark/udf_handler.py` lines 46-56: per-element type dispatch with `else: return None` for unrecognized types |
| T-03-02 | Denial of Service | accept | CLOSED | Documented in Accepted Risks log below |
| T-03-03 | Information Disclosure | mitigate | CLOSED | `snowpark/udf_handler.py` lines 38, 65-66: `try/except Exception: return None` wraps entire function body; also present in `snowpark/deploy_secure.sql` lines 116-137 |
| T-03-04 | Tampering | mitigate | CLOSED | `snowpark/reference_query.sql` lines 21, 32, 37, 38: bind parameters `:fund_id` and `:as_of_date` used throughout; no string interpolation present |
| T-03-05 | Elevation of Privilege | accept | CLOSED | Documented in Accepted Risks log below |
| T-03-06 | Information Disclosure | mitigate | CLOSED | `snowpark/deploy.sql` line 20: `@MY_STAGE` placeholder requires user substitution; instructions in lines 7-12 direct user to supply their own secured stage |

---

## Accepted Risks Log

### T-03-02 — Denial of Service: calculate_xirr with huge arrays

- **Category:** Denial of Service
- **Component:** `snowpark/udf_handler.py` — `calculate_xirr` function
- **Risk:** A SQL caller could construct an extremely large ARRAY and pass it to the UDF, potentially consuming excessive memory or CPU per invocation.
- **Acceptance Rationale:** Snowflake Python UDFs execute in an isolated, memory-bounded sandbox enforced by the Snowflake platform. Per-UDF memory limits are controlled by Snowflake's runtime, not application code. Additionally, the XIRR solver (Phase 1) caps Newton iterations at `maxiter=100` and Brent subdivisions at `_N_SUBDIVISIONS=100`, bounding CPU cost per call. No application-level array size cap is warranted given platform enforcement.
- **Owner:** Snowflake platform (runtime memory enforcement)
- **Review Trigger:** Re-evaluate if Snowflake removes or raises UDF memory limits, or if production profiling shows unbounded execution time on real datasets.

---

### T-03-05 — Elevation of Privilege: UDF execution context

- **Category:** Elevation of Privilege
- **Component:** `snowpark/deploy.sql`, `snowpark/deploy_secure.sql` — Python UDF runtime context
- **Risk:** A malicious or buggy UDF handler could attempt to access caller session privileges, query other tables, or escalate beyond its intended computation role.
- **Acceptance Rationale:** Snowflake Python UDFs execute in a sandboxed Python runtime with no access to the caller's session, connection credentials, or Snowflake SQL context. The UDF is a pure function: it receives two arrays and returns a float. It imports only `datetime` (stdlib), `scipy`, `numpy`, and `xirr_calculator` (the local solver). No `snowflake.snowpark` session object is instantiated or accessible within the handler. Privilege escalation via a Python UDF is not possible within Snowflake's architecture.
- **Owner:** Snowflake platform (sandboxed UDF execution model)
- **Review Trigger:** Re-evaluate if Snowflake introduces session-aware UDF capabilities, or if the handler is modified to accept a session parameter.

---

## Unregistered Threat Flags

**03-01-SUMMARY.md:** "No new security surface introduced beyond what the plan's threat model covers." — No unregistered flags.

**03-02-SUMMARY.md:** No `## Threat Flags` section present. The additive artifact `deploy_secure.sql` was reviewed: it inlines the same handler logic as `udf_handler.py` (identical type dispatch and `except Exception: return None` guard), removes the staged-file dependency entirely, and adds the `SECURE` keyword which hides implementation from shared consumers. This is a security improvement over the staged variant, not new attack surface.

No unregistered threat flags requiring escalation.

---

## Artifacts Audited

| File | Role |
|------|------|
| `snowpark/udf_handler.py` | Python UDF handler — primary implementation |
| `snowpark/deploy.sql` | Stage-based UDF DDL |
| `snowpark/deploy_secure.sql` | Inline secure UDF DDL for Secure Data Sharing |
| `snowpark/reference_query.sql` | Reference SQL pipeline query |

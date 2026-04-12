---
phase: 01
slug: numerical-core
status: verified
threats_open: 0
asvs_level: 1
created: 2026-04-12
---

# Phase 01 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Caller -> xirr() | Python function call with list[date] and list[float] | Numerical data only — no secrets, PII, or credentials |

---

## Threat Register

| Threat ID | Category | Component | Disposition | Mitigation | Status |
|-----------|----------|-----------|-------------|------------|--------|
| T-01-01 | Tampering | xnpv rate parameter | accept | Pure numerical function with no persistence; invalid rates produce nan handled by caller | closed |
| T-01-02 | Denial of Service | Large input arrays | accept | Phase 1 is local-only; Phase 3 handles data volume via SQL aggregation before calling solver | closed |
| T-01-03 | Information Disclosure | None | accept | No secrets, credentials, or PII in scope; pure math library | closed |
| T-01-04 | Tampering | _find_roots input arrays | accept | Arrays constructed internally from validated inputs; no external mutation path | closed |
| T-01-05 | Denial of Service | brentq iteration count | mitigate | maxiter=100 caps computation; N_SUBDIVISIONS=100 caps scan; bounded by design | closed |

*Status: open · closed*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-01-01 | Pure math — no state, no persistence, invalid input produces nan not exception | plan author | 2026-04-12 |
| AR-02 | T-01-02 | Local-only phase; SQL aggregation in Phase 3 bounds input size | plan author | 2026-04-12 |
| AR-03 | T-01-03 | No secrets or PII anywhere in scope | plan author | 2026-04-12 |
| AR-04 | T-01-04 | Internal arrays from validated inputs; no external mutation | plan author | 2026-04-12 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-04-12 | 5 | 5 | 0 | gsd-secure-phase orchestrator |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-04-12

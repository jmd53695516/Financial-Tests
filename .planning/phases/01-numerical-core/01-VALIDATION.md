---
phase: 1
slug: numerical-core
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-12
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x |
| **Config file** | none — Wave 0 installs |
| **Quick run command** | `python -m pytest tests/ -x -q` |
| **Full suite command** | `python -m pytest tests/ -v` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -v`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 1 | NUM-01 | — | N/A | unit | `python -m pytest tests/ -k "test_xirr_excel_match"` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 1 | NUM-02 | — | N/A | unit | `python -m pytest tests/ -k "test_brentq"` | ❌ W0 | ⬜ pending |
| 1-01-03 | 01 | 1 | NUM-03 | — | N/A | unit | `python -m pytest tests/ -k "test_sign_change"` | ❌ W0 | ⬜ pending |
| 1-01-04 | 01 | 1 | NUM-04 | — | N/A | unit | `python -m pytest tests/ -k "test_non_convergence"` | ❌ W0 | ⬜ pending |
| 1-01-05 | 01 | 1 | NUM-05 | — | N/A | unit | `python -m pytest tests/ -k "test_vectorized_npv"` | ❌ W0 | ⬜ pending |
| 1-01-06 | 01 | 1 | NUM-06 | — | N/A | unit | `python -m pytest tests/ -k "test_overflow_guard"` | ❌ W0 | ⬜ pending |
| 1-01-07 | 01 | 1 | INP-01 | — | N/A | unit | `python -m pytest tests/ -k "test_input_params"` | ❌ W0 | ⬜ pending |
| 1-01-08 | 01 | 1 | INP-02 | — | N/A | unit | `python -m pytest tests/ -k "test_effective_dates"` | ❌ W0 | ⬜ pending |
| 1-01-09 | 01 | 1 | INP-03 | — | N/A | unit | `python -m pytest tests/ -k "test_sort_by_date"` | ❌ W0 | ⬜ pending |
| 1-01-10 | 01 | 1 | INP-04 | — | N/A | unit | `python -m pytest tests/ -k "test_minimum_flows"` | ❌ W0 | ⬜ pending |
| 1-01-11 | 01 | 1 | EDGE-01 | — | N/A | unit | `python -m pytest tests/ -k "test_all_inflow_outflow"` | ❌ W0 | ⬜ pending |
| 1-01-12 | 01 | 1 | EDGE-02 | — | N/A | unit | `python -m pytest tests/ -k "test_multiple_roots"` | ❌ W0 | ⬜ pending |
| 1-01-13 | 01 | 1 | EDGE-03 | — | N/A | unit | `python -m pytest tests/ -k "test_same_day_flows"` | ❌ W0 | ⬜ pending |
| 1-01-14 | 01 | 1 | EDGE-04 | — | N/A | unit | `python -m pytest tests/ -k "test_nav_terminal"` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_xirr.py` — stubs for all NUM, INP, EDGE requirements
- [ ] `tests/conftest.py` — shared fixtures (sample cash flows, dates)
- [ ] `pip install pytest scipy numpy` — if no framework detected

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

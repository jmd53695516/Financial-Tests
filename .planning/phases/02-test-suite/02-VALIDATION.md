---
phase: 02
slug: test-suite
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-12
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 |
| **Config file** | pyproject.toml (`[tool.pytest.ini_options]`) |
| **Quick run command** | `python -m pytest tests/test_acceptance.py -v --tb=short` |
| **Full suite command** | `python -m pytest tests/ -v` |
| **Estimated runtime** | ~2 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/test_acceptance.py -v --tb=short`
- **After every plan wave:** Run `python -m pytest tests/ -v`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | TEST-01 | — | N/A | acceptance | `python -m pytest tests/test_acceptance.py::test_excel_* -v` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 1 | TEST-02 | — | N/A | acceptance | `python -m pytest tests/test_acceptance.py::test_nav_* -v` | ❌ W0 | ⬜ pending |
| 02-01-03 | 01 | 1 | TEST-03 | — | N/A | acceptance | `python -m pytest tests/test_acceptance.py::test_null_* -v` | ❌ W0 | ⬜ pending |
| 02-01-04 | 01 | 1 | TEST-04 | — | N/A | acceptance | `python -m pytest tests/test_acceptance.py::test_asof_* -v` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

*Existing infrastructure covers all phase requirements.* pytest is installed, pyproject.toml is configured, and existing tests in test_solver.py confirm the test runner works.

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

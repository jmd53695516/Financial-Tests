---
phase: 03
slug: snowpark-udf-data-pipeline
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-12
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (established in Phase 2) |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` testpaths = ["tests"] |
| **Quick run command** | `pytest tests/test_udf_handler.py -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime** | ~2 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_udf_handler.py -x`
- **After every plan wave:** Run `pytest tests/ -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-T1 | 01 | 1 | SNOW-01, SNOW-03 | unit | `pytest tests/test_udf_handler.py -v -x` | ❌ W0 | ⬜ pending |
| 03-02-T1 | 02 | 2 | DATA-01 thru DATA-06, SNOW-02, SNOW-04 | grep | `grep -c 'CREATE OR REPLACE FUNCTION' snowpark/deploy.sql` | ❌ W0 | ⬜ pending |
| 03-02-T2 | 02 | 2 | SNOW-02, SNOW-04 | manual | DDL review + deployment verification | — | ⬜ pending |

---

## Wave 0 Requirements

- [ ] `tests/test_udf_handler.py` — UDF handler tests with array inputs, None/NULL contract, date conversion
- [ ] Existing `tests/test_solver.py` and `tests/test_acceptance.py` cover solver correctness (no new stubs needed for solver)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| UDF deploys to Snowflake | SNOW-02 | Requires live Snowflake account | Run DDL, verify function exists in SHOW FUNCTIONS |
| scipy/numpy versions pinned | SNOW-04 | Requires querying INFORMATION_SCHEMA.PACKAGES | Query live Snowflake, confirm versions match DDL |
| Reference SQL returns correct XIRR | DATA-01 thru DATA-06 | Requires live tables with test data | Execute reference query against known fund, compare result |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

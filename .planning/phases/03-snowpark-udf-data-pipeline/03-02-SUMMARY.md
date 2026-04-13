---
phase: 03-snowpark-udf-data-pipeline
plan: 02
subsystem: database
tags: [snowflake, snowpark, python-udf, sql, ddl]

requires:
  - phase: 03-01
    provides: calculate_xirr Python handler function
provides:
  - Snowflake deployment DDL for CALCULATE_XIRR Python UDF
  - Reference SQL query implementing the full data pipeline
  - Inline secure UDF variant for Snowflake Secure Data Sharing
affects: []

tech-stack:
  added: []
  patterns: [snowflake-python-udf, secure-data-sharing-inline-udf]

key-files:
  created:
    - snowpark/deploy.sql
    - snowpark/deploy_secure.sql
    - snowpark/reference_query.sql
  modified: []

key-decisions:
  - "Created inline secure variant (deploy_secure.sql) for Secure Data Sharing — no staged files needed"
  - "Stage path uses @MY_STAGE placeholder for user substitution"
  - "RUNTIME_VERSION = 3.11 per RESEARCH.md"
  - "Bind parameters (:fund_id, :as_of_date) in reference query for safety"

patterns-established:
  - "Inline Python UDF pattern: all solver code in $$ block for share-ready deployment"
  - "CTE-based pipeline: irr_flows → nav_terminal → combined → UDF call"

requirements-completed: [DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06, SNOW-02, SNOW-04]

duration: 45min
completed: 2026-04-12
---

# Phase 3 Plan 02: Deployment DDL and Reference SQL

**Snowflake DDL deploying CALCULATE_XIRR as Python UDF with scipy/numpy, reference SQL implementing full XIRR pipeline, and inline secure variant for data sharing**

## Performance

- **Duration:** 45 min (including human verification and stress testing)
- **Started:** 2026-04-12
- **Completed:** 2026-04-12
- **Tasks:** 2 (1 auto + 1 human-verify checkpoint)
- **Files created:** 3

## Accomplishments
- deploy.sql with CREATE OR REPLACE FUNCTION DDL, PACKAGES clause, IMPORTS from stage, and version pinning guidance
- reference_query.sql implementing all 15 CONTEXT.md decisions: JOIN, filter, aggregate, NAV append, UDF call via CTEs
- deploy_secure.sql with all Python inlined for Secure Data Sharing (no staged files, SECURE keyword hides implementation)
- Human verified DDL and reference SQL against Snowflake environment
- Stress tested with 2M-row dataset: 817/1000 funds computed XIRR, 0 errors, 1.93ms/fund

## Task Commits

1. **Task 1: Create deployment DDL and reference SQL** - `2d6e2c7` (feat)
2. **Task 2: Human verification checkpoint** - approved by user

## Files Created/Modified
- `snowpark/deploy.sql` - DDL for deploying CALCULATE_XIRR Python UDF to Snowflake (stage-based)
- `snowpark/deploy_secure.sql` - Inline secure variant for Snowflake Secure Data Sharing
- `snowpark/reference_query.sql` - Reference SQL query demonstrating the full data pipeline with CTEs

## Decisions Made
- Created deploy_secure.sql during checkpoint review — user needs Secure Data Sharing for client distribution
- All Python (~100 lines) inlined in the secure variant to eliminate stage dependency
- SECURE keyword added to hide implementation from shared consumers

## Deviations from Plan

### Additional Artifact
- **deploy_secure.sql** was not in the original plan but was created during the human verification checkpoint when the user confirmed they need Secure Data Sharing with client_id-based row-level security
- This is additive — does not modify any planned artifacts

## Issues Encountered
None

## User Setup Required
None - no external service configuration required. Stage name (@MY_STAGE) and bind parameters (:fund_id, :as_of_date) are placeholders for user substitution.

## Next Phase Readiness
- Phase 3 deliverables complete: handler, DDL, reference SQL, secure variant, and tests
- Ready for deployment to Snowflake environment

---
*Phase: 03-snowpark-udf-data-pipeline*
*Completed: 2026-04-12*

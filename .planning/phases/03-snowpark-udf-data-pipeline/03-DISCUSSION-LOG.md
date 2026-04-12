# Phase 3: Snowpark UDF & Data Pipeline - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-12
**Phase:** 03-snowpark-udf-data-pipeline
**Areas discussed:** Data model & table structure, UDF interface & deployment, As-of date filtering & NAV logic, SQL aggregation strategy

---

## Data model & table structure

| Option | Description | Selected |
|--------|-------------|----------|
| I'll describe the schema | User provided column names and relationships | ✓ |
| You decide (mock it) | Claude designs a reasonable schema | |

**User's choice:** Described both schemas directly
**Notes:**
- Transactions: client_id, fund_id, transaction_id, transaction_type_id, amount, effective_date, gl_date
- Hierarchy: transaction_type_id, hierarchy_id, weight
- Join on transaction_type_id (single key)
- hierarchy_id = 121 for IRR cash flows, hierarchy_id = 97 for NAV/market value
- These are fixed constants, not UDF parameters

---

## UDF interface & deployment

| Option | Description | Selected |
|--------|-------------|----------|
| fund_id + as_of_date | Minimum parameters, UDF handles everything internally | ✓ |
| fund_id + as_of_date + client_id | Include client_id to scope query | |
| I'll specify | Custom signature | |

**UDF parameters:** fund_id (INT) + as_of_date (DATE)

| Option | Description | Selected |
|--------|-------------|----------|
| CREATE OR REPLACE FUNCTION DDL | Generate SQL DDL for manual deployment | ✓ |
| session.udf.register() | Programmatic registration via Snowpark API | |
| You decide | Claude picks approach | |

**Table names:** TRANSACTIONS and HIERARCHY (no schema prefix specified)

---

## As-of date filtering & NAV logic

| Option | Description | Selected |
|--------|-------------|----------|
| gl_date <= as_of_date | Inclusive: transactions on or before as-of date | ✓ |
| gl_date < as_of_date | Strict: transactions before as-of date | |
| Different logic | Custom filtering rule | |

| Option | Description | Selected |
|--------|-------------|----------|
| Use the as-of date | NAV cash flow gets as_of_date as effective date | ✓ |
| Use the NAV row's effective_date | NAV uses original effective_date | |

| Option | Description | Selected |
|--------|-------------|----------|
| Sum multiple rows, weight applied | Multiple NAV rows summed with hierarchy weight | ✓ |
| Single row, weight applied | One market value row per fund | |

---

## SQL aggregation strategy

| Option | Description | Selected |
|--------|-------------|----------|
| All SQL via DataFrames | Join, filter, multiply, GROUP BY — all in SQL | |
| Collect to Python after filter | SQL join/filter, Python aggregation | |
| You decide | Claude picks best approach | ✓ |

| Option | Description | Selected |
|--------|-------------|----------|
| GROUP BY effective_date, SUM(amount * weight) | Simple: one cash flow per date | ✓ |
| More complex | Additional grouping logic | |

---

## Claude's Discretion

- SQL vs Python aggregation strategy (recommended: SQL-level via DataFrames for scalability)
- Table schema qualification
- Internal code organization

## Deferred Ideas

None — discussion stayed within phase scope

# Phase 3: Snowpark UDF & Data Pipeline - Research

**Researched:** 2026-04-12
**Domain:** Snowflake Snowpark Python stored procedures, DataFrame aggregation, XIRR pipeline
**Confidence:** MEDIUM (Snowflake docs verified via WebFetch; exact package versions unverifiable without live Snowflake access)

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Transactions table: `TRANSACTIONS` with columns `client_id`, `fund_id`, `transaction_id`, `transaction_type_id`, `amount`, `effective_date`, `gl_date`
- **D-02:** Hierarchy table: `HIERARCHY` with columns `transaction_type_id`, `hierarchy_id`, `weight`
- **D-03:** Join key: `TRANSACTIONS.transaction_type_id = HIERARCHY.transaction_type_id`
- **D-04:** IRR cash flows selected by `hierarchy_id = 121`; NAV/market value selected by `hierarchy_id = 97`
- **D-05:** `HIERARCHY.weight` column controls the sign (+/-) applied to `TRANSACTIONS.amount` — the product `amount * weight` gives the signed cash flow
- **D-06:** UDF signature: `fund_id INT, as_of_date DATE` → returns `FLOAT` (NULL for no-solution)
- **D-07:** UDF deployed via `CREATE OR REPLACE FUNCTION` DDL statement (not programmatic registration)
- **D-08:** scipy and numpy versions pinned to Snowflake Anaconda channel availability
- **D-09:** As-of filter: include transactions where `gl_date <= as_of_date` (inclusive)
- **D-10:** XIRR day fractions computed from `effective_date` (not gl_date) per INP-02
- **D-11:** NAV terminal cash flow: SUM of weighted rows with `hierarchy_id = 97`, filtered by same as-of date rule
- **D-12:** NAV cash flow assigned the `as_of_date` as its effective date for XIRR calculation (not the row's original effective_date)
- **D-13:** Aggregation formula: `GROUP BY effective_date, SUM(amount * weight)` — one signed cash flow per date
- **D-14:** IRR and NAV aggregations are separate queries (different hierarchy_id filters), combined before passing to solver

### Claude's Discretion
- SQL vs Python aggregation strategy — Claude decides based on performance considerations (SQL-level via DataFrames recommended for 2M+ row funds)
- Table schema qualification (whether to use schema prefix like `schema.TRANSACTIONS`)
- Internal code organization (module structure, helper functions)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | UDF uses Snowpark session to query hierarchy and transactions tables directly | Stored procedure handler receives session; session.table() and session.sql() provide table access |
| DATA-02 | UDF joins transactions to hierarchy table to determine cash flow types | DataFrame.join() on transaction_type_id; verified Snowpark DataFrame API |
| DATA-03 | UDF applies hierarchy weight column to compute signed amounts | DataFrame computed column: col("amount") * col("weight"); standard Snowpark pattern |
| DATA-04 | UDF filters transactions where GL posted date is after the as-of date parameter | DataFrame.filter(col("gl_date") <= as_of_date_param); date comparison in Snowpark |
| DATA-05 | UDF aggregates cash flows via DataFrames in SQL before XIRR computation | groupBy("effective_date").agg(sum(col("amount") * col("weight"))); SQL pushdown confirmed |
| DATA-06 | UDF computes NAV/market value via hierarchy join on separate ID for terminal cash flow | Second DataFrame query filtered by hierarchy_id = 97, summed and appended |
| SNOW-01 | UDF returns scalar float (NULL for no-solution) compatible with Snowpark UDF constraints | RETURNS FLOAT on stored procedure; Python None maps to SQL NULL |
| SNOW-02 | UDF deployable as permanent Snowpark Python UDF with scipy and numpy dependencies | PACKAGES = ('snowflake-snowpark-python', 'scipy', 'numpy') in CREATE PROCEDURE |
| SNOW-03 | UDF uses Snowpark session for table access within UDF execution context | **CRITICAL:** Only stored procedures receive session — not Python UDFs. See Critical Finding below. |
| SNOW-04 | scipy/numpy versions pinned to match Snowflake Anaconda channel | Must query INFORMATION_SCHEMA.PACKAGES in live Snowflake instance to confirm exact versions |
</phase_requirements>

---

## Summary

Phase 3 builds the full data pipeline: querying TRANSACTIONS and HIERARCHY tables, computing signed cash flows via SQL-level aggregation, appending the NAV terminal flow, and calling the Phase 1 solver to return a scalar XIRR rate.

**Critical architectural finding:** The term "UDF" in the CONTEXT.md decisions conflicts with a fundamental Snowflake constraint. Python UDFs (`CREATE OR REPLACE FUNCTION ... LANGUAGE PYTHON`) cannot access the Snowpark session and cannot execute SQL or query tables. This is an intentional Snowflake security restriction. The correct Snowflake object for this pipeline — one that needs to query tables AND return a scalar — is a **Python stored procedure** (`CREATE OR REPLACE PROCEDURE ... LANGUAGE PYTHON`). A stored procedure is automatically passed a `Session` object, can query DataFrames, and can return a scalar float. The downside is that stored procedures are called via `CALL` rather than embedded in `SELECT`. Decision D-07 ("deployed via `CREATE OR REPLACE FUNCTION`") must be revisited: the user may need to confirm whether a `CALL`-based invocation pattern is acceptable, or whether the calling layer wraps the procedure differently.

**Primary recommendation:** Build a Python stored procedure (CREATE OR REPLACE PROCEDURE, LANGUAGE PYTHON) that accepts fund_id and as_of_date, queries and aggregates via DataFrames, calls `xirr_calculator.xirr()`, and returns FLOAT or NULL. Package the existing solver as a zip staged file, reference it in IMPORTS.

The existing `xirr_calculator` package from Phase 1 is directly reusable — the pipeline acts as a data-fetching wrapper around the already-validated solver.

---

## Critical Finding: Python UDF vs Stored Procedure

> This section addresses the mismatch between CONTEXT.md decision D-07 and Snowflake's actual constraints.

### The Constraint

[VERIFIED: docs.snowflake.com/en/developer-guide/stored-procedures-vs-udfs]

Snowflake Python UDFs (`CREATE OR REPLACE FUNCTION ... LANGUAGE PYTHON`) **cannot**:
- Access a Snowpark Session object
- Execute SQL statements
- Query tables via DataFrames

This is a hard platform security restriction, not a version limitation.

Python Stored Procedures (`CREATE OR REPLACE PROCEDURE ... LANGUAGE PYTHON`) **can**:
- Receive a Session object as the first handler argument (injected automatically by Snowflake)
- Query tables via `session.table()` and `session.sql()`
- Chain DataFrame operations (join, filter, groupBy, agg)
- Return a scalar value including FLOAT or NULL

### Implication for D-07

Decision D-07 says "deployed via `CREATE OR REPLACE FUNCTION` DDL." This is physically impossible for a handler that queries tables. The planner MUST use `CREATE OR REPLACE PROCEDURE` instead.

The calling syntax difference:
- UDF (function): `SELECT CALCULATE_XIRR(fund_id, as_of_date) FROM ...`
- Stored procedure: `CALL CALCULATE_XIRR(fund_id, as_of_date);` or via `EXECUTE IMMEDIATE`

**Action for planner:** Flag this in the plan as a user decision point. The user must confirm the calling pattern. If callers need the result embedded in a SELECT, an additional thin SQL wrapper function (calling the procedure) may be needed — but Snowflake does not natively support calling stored procedures in a SELECT context.

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| snowflake-snowpark-python | latest in channel | Session, DataFrame, procedure registration | Required package for all Python stored procedures |
| scipy | pinned to channel | `brentq` root-finder (already used in Phase 1) | Available in Snowflake Anaconda channel |
| numpy | pinned to channel | Array ops in XIRR solver (already used in Phase 1) | Available in Snowflake Anaconda channel |
| xirr_calculator (local) | 0.1.0 | Phase 1 solver, staged as zip | Already validated in Phase 2 |

[CITED: docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages]
[CITED: docs.snowflake.com/en/sql-reference/sql/create-procedure]

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| datetime (stdlib) | stdlib | Date object construction for solver | Always — convert Row date fields to datetime.date |
| collections (stdlib) | stdlib | Used by validation.py already | Inherited from Phase 1 |

### Version Verification

[ASSUMED] Scipy ~1.11+ and numpy ~1.24+ are likely available in the Snowflake Anaconda channel based on Snowflake's stated support for modern scientific Python. However, **exact version strings cannot be confirmed without querying the live Snowflake instance.**

**Canonical approach to verify before deployment:**
```sql
SELECT package_name, version
FROM information_schema.packages
WHERE language = 'python'
  AND package_name IN ('scipy', 'numpy')
ORDER BY package_name, version DESC;
```
[CITED: docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages]

Use the versions returned by this query in the PACKAGES clause of CREATE PROCEDURE.

### Installation (Deployment DDL)

```sql
-- Stage the solver module first
PUT file://path/to/xirr_calculator.zip @MY_STAGE AUTO_COMPRESS=FALSE;

-- Then deploy the procedure
CREATE OR REPLACE PROCEDURE CALCULATE_XIRR(FUND_ID INT, AS_OF_DATE DATE)
  RETURNS FLOAT
  LANGUAGE PYTHON
  RUNTIME_VERSION = '3.11'
  PACKAGES = ('snowflake-snowpark-python', 'scipy==<verified_version>', 'numpy==<verified_version>')
  IMPORTS = ('@MY_STAGE/xirr_calculator.zip')
  HANDLER = 'xirr_pipeline.run'
  EXECUTE AS CALLER
AS $$
# handler defined in IMPORTS file or inline here
$$;
```

[CITED: docs.snowflake.com/en/sql-reference/sql/create-procedure]

---

## Architecture Patterns

### Recommended Project Structure
```
xirr_calculator/           # Phase 1 solver (existing, unchanged)
│   ├── __init__.py        # exports xirr()
│   ├── solver.py          # brentq solver
│   └── validation.py      # validate_inputs, aggregate_same_day
snowpark/                  # New in Phase 3
│   ├── xirr_pipeline.py   # Stored procedure handler (the "run" function)
│   └── deploy.sql         # DDL: PUT + CREATE OR REPLACE PROCEDURE
tests/
│   └── test_pipeline.py   # Unit tests with mock session (new in Phase 3)
```

### Pattern 1: Stored Procedure Handler Structure

**What:** The handler function receives a Session and scalar parameters; performs DataFrame operations; converts results to Python lists; calls the solver; returns float or None.

**When to use:** Any time you need both table access AND numerical computation in one Snowflake object.

```python
# Source: docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-writing
# Source: docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-access-data
from datetime import date
import sys

# The import directory is added to sys.path at runtime by Snowflake
# xirr_calculator.zip is available from IMPORTS clause
from xirr_calculator import xirr as compute_xirr
from snowflake.snowpark.functions import col, sum as sum_
from snowflake.snowpark.types import DateType

def run(session, fund_id: int, as_of_date: date):
    """Stored procedure handler. Session is injected by Snowflake."""

    # -- IRR cash flows (hierarchy_id = 121) --
    irr_df = (
        session.table("TRANSACTIONS")
        .join(session.table("HIERARCHY"), "transaction_type_id")
        .filter(
            (col("fund_id") == fund_id)
            & (col("gl_date") <= as_of_date)
            & (col("hierarchy_id") == 121)
        )
        .group_by("effective_date")
        .agg(sum_(col("amount") * col("weight")).alias("signed_amount"))
    )

    # -- NAV terminal flow (hierarchy_id = 97) --
    nav_df = (
        session.table("TRANSACTIONS")
        .join(session.table("HIERARCHY"), "transaction_type_id")
        .filter(
            (col("fund_id") == fund_id)
            & (col("gl_date") <= as_of_date)
            & (col("hierarchy_id") == 97)
        )
        .agg(sum_(col("amount") * col("weight")).alias("nav_amount"))
    )

    irr_rows = irr_df.collect()
    nav_rows = nav_df.collect()

    # Build Python lists for solver
    dates = [row["EFFECTIVE_DATE"] for row in irr_rows]
    amounts = [float(row["SIGNED_AMOUNT"]) for row in irr_rows]

    nav_val = nav_rows[0]["NAV_AMOUNT"] if nav_rows else None
    if nav_val and float(nav_val) != 0.0:
        dates.append(as_of_date)
        amounts.append(float(nav_val))

    result = compute_xirr(dates, amounts)
    return result  # None maps to SQL NULL automatically
```

### Pattern 2: Zip Package Upload for IMPORTS

**What:** Package the local `xirr_calculator` module as a zip, upload to a Snowflake stage, reference in IMPORTS.

**When to use:** Any custom Python module the procedure needs that isn't in the Anaconda channel.

```bash
# Build the zip
cd "path/to/project"
python -m zipfile -c xirr_calculator.zip xirr_calculator/

# Upload to stage (requires snowsql or SnowSQL CLI)
snowsql -q "PUT file://xirr_calculator.zip @MY_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;"
```

```sql
-- Reference in procedure DDL
IMPORTS = ('@MY_STAGE/xirr_calculator.zip')
```

[CITED: docs.snowflake.com/en/developer-guide/snowpark/python/creating-sprocs]
[CITED: docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages]

### Pattern 3: Testing the Pipeline Without a Live Snowflake Connection

**What:** Mock the session and DataFrame objects so the pipeline handler can be tested locally with pytest, without a real Snowflake connection.

**When to use:** Unit testing (Wave 0 and during development).

```python
# Source: [ASSUMED] standard Python mocking pattern with unittest.mock
from unittest.mock import MagicMock, patch
from datetime import date
from snowpark.xirr_pipeline import run

def make_mock_session(irr_rows, nav_amount):
    """Build a minimal mock session returning controlled DataFrames."""
    session = MagicMock()
    irr_df = MagicMock()
    nav_df = MagicMock()

    irr_df.collect.return_value = irr_rows
    nav_df.collect.return_value = [{"NAV_AMOUNT": nav_amount}]

    # Chain: table -> join -> filter -> group_by -> agg -> collect
    df_chain = MagicMock()
    df_chain.join.return_value = df_chain
    df_chain.filter.return_value = df_chain
    df_chain.group_by.return_value = df_chain
    df_chain.agg.return_value = irr_df  # last step returns irr or nav df

    session.table.return_value = df_chain
    return session
```

### Anti-Patterns to Avoid

- **Using CREATE FUNCTION (Python UDF) with session access:** Python UDFs have no session — this silently fails or raises an import error at runtime. Use CREATE PROCEDURE.
- **Materializing full row set in Python:** Never do `df.collect()` before aggregation. Aggregate with `groupBy().agg()` first, then collect. Funds with 2M+ rows will cause memory issues otherwise.
- **Catching None from solver and converting to 0.0:** The contract is None → SQL NULL. Returning 0.0 as a sentinel is forbidden (NUM-04 from Phase 1).
- **Using Python list comprehension to aggregate:** Do not re-aggregate in Python what SQL already aggregated. Trust the GROUP BY result.
- **Hardcoding schema prefix or not:** Whether to use `schema.TRANSACTIONS` vs `TRANSACTIONS` depends on the session's default schema at EXECUTE time. Use schema-qualified names in IMPORTS or confirm session default — do not assume.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Root finding | Custom Newton-Raphson | `scipy.optimize.brentq` (Phase 1 solver) | Already validated, handles edge cases |
| Same-day aggregation | Custom dict merge | `validation.aggregate_same_day()` | Already covers INP-03 edge cases |
| Sign change validation | Custom loop | `validation.validate_inputs()` | Already covers INP-04, EDGE-01 |
| SQL aggregation | Python loop over rows | `groupBy().agg(sum_(...))` | SQL pushdown handles 2M+ rows; Python loop blows memory |
| NULL handling | Custom sentinel class | Python `None` returned from handler | Snowflake maps Python None to SQL NULL natively |

**Key insight:** The solver is complete and validated. This phase is a data-fetching wrapper. The only new code is the DataFrame pipeline and the package plumbing. Resist any urge to rewrite or adjust the solver logic.

---

## Common Pitfalls

### Pitfall 1: Python UDF Cannot Query Tables
**What goes wrong:** Developer writes `CREATE OR REPLACE FUNCTION ... LANGUAGE PYTHON` with a handler that calls `session.table()` or `get_active_session()`. The procedure registers but fails at call time with an error about no active session or missing session argument.
**Why it happens:** Python UDFs are stateless scalar functions with no session injection. This is a hard Snowflake constraint, not a configuration option.
**How to avoid:** Use `CREATE OR REPLACE PROCEDURE ... LANGUAGE PYTHON` exclusively for any handler that touches tables.
**Warning signs:** Error message references "SnowparkSessionException" or "no active session" at UDF call time.

[VERIFIED: docs.snowflake.com/en/developer-guide/stored-procedures-vs-udfs — "Unlike a Stored Procedure, a UDF is not passed a Snowflake Snowpark Session as an argument and thus cannot query Snowflake objects"]

### Pitfall 2: Column Name Case Sensitivity in Row Objects
**What goes wrong:** After `.collect()`, accessing `row["effective_date"]` raises KeyError because Snowflake returns column names in UPPERCASE by default.
**Why it happens:** Snowflake uppercases unquoted identifiers. `row["EFFECTIVE_DATE"]` is the correct key.
**How to avoid:** Use uppercase keys when accessing Row objects from `.collect()`. Or use `row[0]`, `row[1]` by position if column order is known.
**Warning signs:** KeyError on lowercase column name immediately after collect().

[ASSUMED — based on standard Snowflake identifier behavior, confirmed in multiple Snowpark tutorials]

### Pitfall 3: Date Type Mismatch Between SQL Row and Python Solver
**What goes wrong:** `row["EFFECTIVE_DATE"]` returns a `datetime.datetime` or a string instead of `datetime.date`. The solver's `validate_inputs` accepts `list[date]`, not `list[datetime]`, so type errors or incorrect day calculations occur.
**Why it happens:** Snowpark may return DATE columns as `datetime.date` objects but TIMESTAMP columns as `datetime.datetime`. If schema uses TIMESTAMP instead of DATE, the type differs.
**How to avoid:** Explicitly convert: `d.date() if hasattr(d, 'date') else d` for each date value extracted from rows. Also ensure `as_of_date` parameter (DATE type in procedure signature) arrives as `datetime.date` in the handler.
**Warning signs:** Solver returns unexpected values; `.days` attribute error on date arithmetic.

[ASSUMED — based on Snowpark Python type mapping documentation patterns]

### Pitfall 4: IMPORTS Zip Path Must Match Module Structure
**What goes wrong:** `from xirr_calculator import xirr` fails at runtime with ModuleNotFoundError even though the zip was uploaded.
**Why it happens:** The zip must have `xirr_calculator/` as a top-level directory inside the archive (not nested under another folder). The zip's root becomes a path entry on `sys.path` at runtime.
**How to avoid:** Build with: `python -m zipfile -c xirr_calculator.zip xirr_calculator/` from the project root. Verify the zip contains `xirr_calculator/__init__.py` at the root of the archive.
**Warning signs:** ModuleNotFoundError on `xirr_calculator` import despite zip being in IMPORTS.

[CITED: docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages — "At run time, Snowflake will copy the staged file into an import directory from which your code can access it"]

### Pitfall 5: NAV Sum Is Zero or None — Must Still Return NULL
**What goes wrong:** NAV query returns no rows or a NULL sum. Code blindly appends `(as_of_date, None)` to the cash flow list, which breaks the solver.
**Why it happens:** Some funds have no market value rows for `hierarchy_id = 97`. The `.agg(sum_(...))` on an empty DataFrame returns a single row with NULL.
**How to avoid:** After `nav_rows[0]["NAV_AMOUNT"]`, check for None and for 0.0. Only append NAV if the value is a non-None, non-zero float.
**Warning signs:** Solver receives `None` in the amounts list; TypeError inside numpy array construction.

### Pitfall 6: Signed Amount After GROUP BY Can Be Zero
**What goes wrong:** A date group has both inflows and outflows that cancel to zero. The grouped row has `signed_amount = 0.0`. This net-zero row reduces total cash flows, potentially triggering INP-04 (fewer than 2 distinct flows) or EDGE-01 (no sign change).
**Why it happens:** `SUM(amount * weight)` per effective_date is correct — same-day aggregation is desired. But a perfectly hedged date produces 0.
**How to avoid:** The existing `validate_inputs()` / `aggregate_same_day()` already handles same-day aggregation in Python, but since aggregation happens in SQL first, the Python layer will see already-aggregated amounts. The validator will still correctly catch the zero-sum-after-aggregation case via the sign-change check. No extra code needed — just trust the existing validation.

---

## Code Examples

Verified patterns from official sources:

### DataFrame Join and Filter
```python
# Source: docs.snowflake.com/en/developer-guide/snowpark/python/working-with-dataframes
joined = (
    session.table("TRANSACTIONS")
    .join(session.table("HIERARCHY"), "transaction_type_id")
    .filter(
        (col("fund_id") == fund_id)
        & (col("gl_date") <= as_of_date)
        & (col("hierarchy_id") == 121)
    )
)
```

### GroupBy and Sum Aggregation
```python
# Source: docs.snowflake.com/en/developer-guide/snowpark/python/working-with-dataframes
from snowflake.snowpark.functions import sum as sum_, col

aggregated = (
    joined
    .with_column("signed_amount", col("amount") * col("weight"))
    .group_by("effective_date")
    .agg(sum_("signed_amount").alias("signed_amount"))
)
```

### Collect to Python Lists
```python
# Source: docs.snowflake.com/en/developer-guide/snowpark/python/working-with-dataframes
rows = aggregated.collect()
dates = [row["EFFECTIVE_DATE"] for row in rows]
amounts = [float(row["SIGNED_AMOUNT"]) for row in rows]
```

### Stored Procedure DDL (complete skeleton)
```sql
-- Source: docs.snowflake.com/en/sql-reference/sql/create-procedure
CREATE OR REPLACE PROCEDURE CALCULATE_XIRR(FUND_ID INT, AS_OF_DATE DATE)
  RETURNS FLOAT
  LANGUAGE PYTHON
  RUNTIME_VERSION = '3.11'
  PACKAGES = ('snowflake-snowpark-python', 'scipy', 'numpy')
  IMPORTS = ('@MY_STAGE/xirr_calculator.zip')
  HANDLER = 'xirr_pipeline.run'
  EXECUTE AS CALLER
AS $$
# Inline fallback if handler is embedded rather than staged
$$;
```

### None to NULL Mapping (verified behavior)
```python
# Python None returned from stored procedure handler maps to SQL NULL.
# No special conversion needed.
# Source: [ASSUMED] standard Snowpark behavior; verified in multiple community examples
def run(session, fund_id, as_of_date):
    result = compute_xirr(dates, amounts)
    return result  # None -> SQL NULL automatically
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Python 3.8 in Snowpark | Python 3.9 deprecated; 3.10–3.13 GA | 2024 | Use 3.11 as stable modern target |
| Programmatic `sproc()` registration | DDL-based `CREATE OR REPLACE PROCEDURE` | Always supported | Per D-07 decision: DDL is the deployment path |
| Uploading py files individually | Zip package in IMPORTS | Always supported | Single zip for multi-module packages |

**Deprecated/outdated:**
- Python 3.8 Snowpark: Snowpark 1.24.0 was the last version to support 3.8. Do not use RUNTIME_VERSION = '3.8'.
- Python 3.9: Deprecated. Use 3.10, 3.11, or 3.12.

[CITED: docs.snowflake.com/en/release-notes/clients-drivers/snowpark-python-2024]

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | scipy and numpy are available in the Snowflake Anaconda channel at versions compatible with Phase 1 solver | Standard Stack | Solver uses brentq from scipy and numpy array ops — if versions are incompatible, solver may need adjustment |
| A2 | Python None returned from a stored procedure handler maps to SQL NULL without special conversion | Code Examples | If wrong, NULL-returning cases will surface an error or return 0.0 instead of NULL |
| A3 | Snowpark Row objects return DATE column values as `datetime.date` objects (not strings or datetime.datetime) | Pitfall 3 | If wrong, date type mismatch will cause incorrect day-fraction computation in XNPV |
| A4 | Column names from `row[col_name]` access require UPPERCASE keys matching Snowflake's identifier uppercasing | Pitfall 2 | KeyError in all row field access — easy to fix but would fail every pipeline test |
| A5 | RUNTIME_VERSION = '3.11' is available and stable for stored procedures | Standard Stack | If 3.11 is not available, use 3.10 or 3.12 — all should behave identically for this code |

---

## Open Questions

1. **Calling convention: CALL vs SELECT**
   - What we know: Stored procedures use `CALL CALCULATE_XIRR(...)` syntax; callers cannot use `SELECT CALCULATE_XIRR(...)` directly
   - What's unclear: Whether the existing calling layer (stored procedure callers upstream) uses SELECT or CALL pattern
   - Recommendation: User must confirm acceptable calling syntax. If SELECT is required, a thin SQL UDF wrapper calling the sproc is architecturally possible via Snowflake Scripting, but complex.

2. **Stage name and schema qualification**
   - What we know: IMPORTS requires a stage path like `@MY_STAGE/xirr_calculator.zip`; table references like `session.table("TRANSACTIONS")` resolve relative to the session's current schema
   - What's unclear: Target stage name, database/schema where tables live, whether EXECUTE AS CALLER ensures correct schema context
   - Recommendation: Plan should include a task to confirm stage name and schema defaults; use schema-qualified table names (`SCHEMA.TRANSACTIONS`) to be safe.

3. **Exact scipy/numpy version pinning**
   - What we know: Versions must be pinned to Snowflake Anaconda channel availability; cannot be verified without live Snowflake access
   - What's unclear: Exact version strings to use in PACKAGES clause
   - Recommendation: Wave 0 or deployment prep task should query `INFORMATION_SCHEMA.PACKAGES` and capture version strings before writing DDL.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | Local development | Yes | 3.12.10 | — |
| pytest | Test suite | Yes (Phase 2 confirmed) | — | — |
| scipy / numpy | Local test runs | Installed per pyproject.toml | >=1.10 / >=1.24 | — |
| Snowflake account | Deployment + integration test | Unknown | — | Cannot deploy without it |
| snowsql / Snowflake CLI | Stage upload (PUT command) | Unknown | — | Use Snowflake web UI or Python connector |
| Live TRANSACTIONS / HIERARCHY tables | Integration test | Unknown | — | Mock in unit tests |

**Missing dependencies with no fallback:**
- Snowflake account: Required for any deployment or integration testing. Unit tests with mocked session are possible without it.

**Missing dependencies with fallback:**
- snowsql CLI: Can use Python `snowflake-connector-python` to upload files to stage, or Snowflake web UI. Plan should include alternative upload method.
- Live tables: Unit tests mock the session and DataFrames; no live tables needed for unit coverage.

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (established in Phase 2) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` testpaths = ["tests"] |
| Quick run command | `pytest tests/test_pipeline.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DATA-01 | Session used to query tables | unit (mock session) | `pytest tests/test_pipeline.py::test_session_queries_tables -x` | ❌ Wave 0 |
| DATA-02 | Join on transaction_type_id | unit (mock session) | `pytest tests/test_pipeline.py::test_join_on_type_id -x` | ❌ Wave 0 |
| DATA-03 | Signed amount = amount * weight | unit (mock rows) | `pytest tests/test_pipeline.py::test_signed_amount_computation -x` | ❌ Wave 0 |
| DATA-04 | gl_date <= as_of_date filter | unit (mock rows with future gl_date) | `pytest tests/test_pipeline.py::test_asof_date_filter -x` | ❌ Wave 0 |
| DATA-05 | Aggregation in SQL, not Python | unit (verify groupBy call on DF, not list loop) | `pytest tests/test_pipeline.py::test_aggregation_uses_dataframe -x` | ❌ Wave 0 |
| DATA-06 | NAV terminal flow appended | unit (mock NAV query result) | `pytest tests/test_pipeline.py::test_nav_terminal_flow -x` | ❌ Wave 0 |
| SNOW-01 | Returns float or None (→ NULL) | unit | `pytest tests/test_pipeline.py::test_returns_float_or_none -x` | ❌ Wave 0 |
| SNOW-02 | Deployable with pinned packages | manual (DDL review + deployment) | Manual-only — requires live Snowflake | — |
| SNOW-03 | Uses session for table access | unit (mock session injection pattern) | `pytest tests/test_pipeline.py::test_session_injected -x` | ❌ Wave 0 |
| SNOW-04 | scipy/numpy versions pinned | manual (query INFORMATION_SCHEMA.PACKAGES) | Manual-only — requires live Snowflake | — |

### Sampling Rate
- **Per task commit:** `pytest tests/test_pipeline.py -x`
- **Per wave merge:** `pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_pipeline.py` — covers DATA-01 through DATA-06, SNOW-01, SNOW-03 with mocked session
- [ ] `snowpark/xirr_pipeline.py` — the handler module itself (created in Wave 1)
- [ ] `snowpark/deploy.sql` — DDL file for deployment (created in Wave 1)
- [ ] `xirr_calculator.zip` build script or Makefile target (created in Wave 1)

---

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | Snowflake handles auth outside UDF/procedure scope |
| V3 Session Management | No | Session is injected by Snowflake; procedure cannot create or manage sessions |
| V4 Access Control | Yes | EXECUTE AS CALLER vs OWNER — use CALLER so procedure runs with invoker's table access grants |
| V5 Input Validation | Yes | fund_id (INT) and as_of_date (DATE) typed in DDL — Snowflake rejects wrong types at call site |
| V6 Cryptography | No | No secrets, encryption, or credentials in procedure |

### Known Threat Patterns for Snowpark

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via fund_id | Tampering | fund_id is INT parameter — Snowflake type coercion prevents injection. Never use f-string in session.sql() with user input. |
| Privilege escalation via EXECUTE AS OWNER | Elevation | Use EXECUTE AS CALLER to ensure procedure runs with caller's grants, not owner's |
| Stage path traversal | Tampering | Stage path is hardcoded in DDL, not user-controllable |

---

## Sources

### Primary (HIGH confidence)
- [docs.snowflake.com/en/developer-guide/stored-procedures-vs-udfs](https://docs.snowflake.com/en/developer-guide/stored-procedures-vs-udfs) — Python UDF cannot query tables; stored procedure session injection
- [docs.snowflake.com/en/sql-reference/sql/create-procedure](https://docs.snowflake.com/en/sql-reference/sql/create-procedure) — Full DDL syntax for CREATE PROCEDURE
- [docs.snowflake.com/en/developer-guide/snowpark/python/working-with-dataframes](https://docs.snowflake.com/en/developer-guide/snowpark/python/working-with-dataframes) — join(), filter(), groupBy(), agg(), collect() API
- [docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages) — PACKAGES clause, INFORMATION_SCHEMA.PACKAGES query
- [docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-writing](https://docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-writing) — Session parameter signature, IMPORTS clause
- [docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-access-data](https://docs.snowflake.com/en/developer-guide/stored-procedure/python/procedure-python-access-data) — session.table(), DataFrame chaining in handler

### Secondary (MEDIUM confidence)
- [interworks.com/blog/2022/08/16/a-definitive-guide-to-python-stored-procedures-in-the-snowflake-ui/](https://interworks.com/blog/2022/08/16/a-definitive-guide-to-python-stored-procedures-in-the-snowflake-ui/) — Complete DDL pattern, session parameter role, float return type
- [docs.snowflake.com/en/release-notes/clients-drivers/snowpark-python-2024](https://docs.snowflake.com/en/release-notes/clients-drivers/snowpark-python-2024) — Python 3.8 deprecation, runtime version guidance

### Tertiary (LOW confidence)
- WebSearch results confirming `get_active_session()` does not work in Python UDFs — confirmed by multiple sources, treated as HIGH but not fetched from a single authoritative doc page
- scipy/numpy version availability — [ASSUMED] based on Snowflake's stated Anaconda integration; requires live verification

---

## Metadata

**Confidence breakdown:**
- UDF-cannot-query-tables constraint: HIGH — verified via official Snowflake docs
- Stored procedure DDL syntax: HIGH — verified via official docs
- DataFrame API (join/filter/groupBy/agg/collect): HIGH — verified via official docs
- scipy/numpy version availability: LOW — requires live Snowflake query; cannot be verified offline
- Python None → SQL NULL mapping: MEDIUM — stated behavior in docs, assumed in handler pattern
- Row column key casing: MEDIUM — standard Snowflake behavior, found in multiple tutorials

**Research date:** 2026-04-12
**Valid until:** 2026-07-12 (Snowflake docs are stable; package versions should be re-verified before any new deployment)

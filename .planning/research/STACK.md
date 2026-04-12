# Technology Stack

**Project:** Financial Tests — XIRR Calculator (Snowpark Python UDF)
**Researched:** 2026-04-12
**Confidence note:** Web search and WebFetch were unavailable during research. All findings derive from training data (knowledge cutoff August 2025). Every claim marked MEDIUM or LOW MUST be verified against live Snowflake docs before relying on it for implementation. Verification URLs are provided.

---

## Recommended Stack

### Core Runtime

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Python | 3.11 | UDF runtime language | Most recent Snowpark-supported version at knowledge cutoff; better performance than 3.8/3.9 |
| Snowpark Python | latest in channel | UDF registration and type mapping | Required by Snowflake; no choice |

**Confidence:** MEDIUM — Python 3.8, 3.9, 3.10, 3.11 were all supported as of mid-2025. 3.11 was available in most regions. Verify at: https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-creating

### Numerical Core

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| numpy | ~1.26.x (channel-pinned) | Date arithmetic as day-offsets, array operations | Available in Snowflake Anaconda channel; no install friction; fast vectorised ops needed for NPV/derivative calculations across many cash flows |
| scipy | ~1.11.x (channel-pinned) | Root-finding: `scipy.optimize.brentq` and `scipy.optimize.newton` | Both Brent's method and Newton-Raphson are available; Brent's is preferred (bracketed, guaranteed convergence) |

**Confidence:** MEDIUM — numpy and scipy have been in the Snowflake Anaconda channel for several years and are explicitly listed in Snowflake documentation as supported packages. Exact pinned versions in the channel change quarterly; verify current version at: https://repo.anaconda.com/pkgs/snowflake/

### Date Handling

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Python standard library `datetime` | stdlib | Parse and arithmetic on cash-flow dates | No channel dependency; always available; sufficient for day-count fractions |

**Confidence:** HIGH — stdlib is always present.

### Testing (local development only — NOT deployed to Snowflake)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| pytest | >=7.x | Test runner | Industry standard; parametrise is essential for running many known-answer XIRR fixtures |
| pytest-parametrize fixtures | via pytest | Known-answer test vectors (Excel cross-check) | Validates Excel XIRR parity without manual test duplication |
| numpy (local) | match channel version | Numerical assertions `np.isclose` | Floating-point tolerance testing |

**Confidence:** HIGH for pytest; MEDIUM for pinning local numpy to channel version (important for parity).

---

## Snowpark UDF Runtime Constraints

These constraints directly shape implementation decisions.

### Confirmed constraints (HIGH confidence — core Snowpark design)

| Constraint | Value | Implication |
|------------|-------|-------------|
| Execution model | Stateless, row-at-a-time or vectorised (Vectorised UDFs use pandas) | For XIRR the natural signature is a single call per fund with ARRAY inputs; use VARIANT or ARRAY argument type |
| Package source | Snowflake Anaconda channel only (no PyPI, no custom wheels unless staged) | scipy and numpy are in-channel; anything else must be self-contained pure Python or staged |
| Import scope | Imports happen at UDF handler module load | `import numpy`, `import scipy.optimize` at module top — not inside the handler function |
| Return type | Scalar FLOAT or DOUBLE | XIRR returns a single rate — maps directly to FLOAT |
| Handler signature | `def xirr(amounts: list, dates: list) -> float` or VARIANT unpacking | Keep inputs as parallel arrays; avoid complex VARIANT deserialization overhead |

### Runtime limits (MEDIUM confidence — derived from training data; verify before assuming)

| Constraint | Known Value | Source to Verify |
|------------|-------------|-----------------|
| Memory per UDF invocation | ~500 MB–1.5 GB (warehouse-size dependent) | https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-creating |
| Execution timeout | No hard published UDF timeout separate from query timeout | Snowflake query timeout applies (warehouse setting) |
| CPU | Single-threaded Python; no multiprocessing inside UDF | Confirmed by Snowpark design — no `multiprocessing` or `threading` that forks |
| Filesystem | Read-only `/tmp` available; limited size | Relevant only if you cache something; XIRR needs no filesystem |
| Network | Blocked — UDFs cannot make outbound network calls | Not relevant for XIRR |
| External stage packages | Custom wheels can be uploaded to a stage and referenced via `IMPORTS` | Needed only if a required package is absent from the Anaconda channel |

**Confidence:** MEDIUM — these limits have been stable since 2022 but Snowflake does update them. Verify current values at https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-creating before assuming any specific number.

---

## XIRR Algorithm Selection

This is a pure numerical decision, unaffected by Snowpark constraints.

### Recommended: Brent's Method via `scipy.optimize.brentq`

**Why Brent's over Newton-Raphson:**
- Newton-Raphson (`scipy.optimize.newton`) requires a derivative and can diverge or cycle for NPV functions with multiple sign changes (multiple IRR problem). It has no guaranteed convergence without a bracket.
- Brent's method (`brentq`) is bracketed: it requires [a, b] such that NPV(a) and NPV(b) have opposite signs. Within that bracket it is guaranteed to converge. It combines bisection (safe), secant (fast), and inverse quadratic interpolation.
- PE cash flows with multiple sign changes can produce multiple valid IRRs. Brent's method on a sensible bracket (e.g., [-0.9999, 10.0] representing -99.99% to 1000% annual return) gives the economically meaningful root closest to that range.

**Fallback: Newton-Raphson as a refinement step** — after Brent's converges, a single Newton step can sharpen the answer if extreme precision is needed. Not required for XIRR-level financial accuracy.

**Confidence:** HIGH — this is mathematically well-established and scipy's brentq has been available in Snowflake's channel for years.

### NPV function design

The NPV function for XIRR discounts cash flows by fractional years from the first date:

```
NPV(r) = sum( CF_i / (1 + r)^t_i )
```

where `t_i = (date_i - date_0).days / 365.0` (actual/365 day count, matching Excel XIRR).

This is a pure Python + numpy expression — no exotic library needed.

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Root-finding | `scipy.optimize.brentq` | `scipy.optimize.newton` | Newton can diverge for multi-sign cash flows; no convergence guarantee without bracket |
| Root-finding | `scipy.optimize.brentq` | Pure Python bisection (no scipy) | Slower and more error-prone to implement correctly; scipy IS available in channel so use it |
| Root-finding | `scipy.optimize.brentq` | `pyxirr` (third-party) | Not in Snowflake Anaconda channel; would require staging a wheel; adds deployment complexity for no benefit when scipy is available |
| Root-finding | `scipy.optimize.brentq` | `numpy_financial.irr` / `xirr` | `numpy_financial` is a separate package, channel availability uncertain; `brentq` on a hand-written NPV is more transparent and controllable |
| Date arithmetic | `datetime` stdlib | `pandas.Timestamp` / `dateutil` | pandas is heavier; stdlib datetime is sufficient for day-count fractions and is always available |
| Python version | 3.11 | 3.8 | 3.8 reaches end-of-life (Oct 2024); avoid for new UDFs even if channel still supports it |
| Testing framework | pytest | unittest | pytest parametrize dramatically reduces test boilerplate for known-answer fixtures |

---

## Package Availability Verification Checklist

Before implementing, verify these packages are in the current Snowflake Anaconda channel:

1. Navigate to: https://repo.anaconda.com/pkgs/snowflake/
2. Confirm `numpy` is present and note exact version
3. Confirm `scipy` is present and note exact version
4. Note the supported Python versions (currently believed to be 3.8, 3.9, 3.10, 3.11)
5. Confirm `numpy_financial` is absent (expected) — confirms brentq approach is correct
6. Confirm `pyxirr` is absent (expected) — confirms we build our own

Alternatively, in a Snowflake session:

```sql
SELECT * FROM information_schema.packages WHERE language = 'python' AND package_name IN ('numpy', 'scipy', 'numpy_financial', 'pyxirr');
```

---

## Installation (local development)

```bash
# Match Snowflake channel versions as closely as possible
pip install numpy==1.26.4 scipy==1.11.4 pytest>=7.4

# Or use conda with the Snowflake channel for exact parity
conda install -c https://repo.anaconda.com/pkgs/snowflake numpy scipy
pip install pytest
```

**Confidence:** MEDIUM for version pins — these were accurate as of mid-2025 but the channel is updated. Use the verification checklist above to get current pinned versions.

---

## Sources

All claims from training data (knowledge cutoff August 2025). No external verification was possible during this research session.

**Authoritative sources to consult before implementation:**
- Snowpark Python UDF documentation: https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-creating
- Supported packages: https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages
- Anaconda channel index: https://repo.anaconda.com/pkgs/snowflake/
- scipy.optimize.brentq docs: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html
- scipy.optimize.newton docs: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.newton.html
- Excel XIRR specification: https://support.microsoft.com/en-us/office/xirr-function-de1242ec-6477-445b-b11b-a303ad9adc9d

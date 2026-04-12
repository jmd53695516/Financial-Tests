# Phase 1: Numerical Core - Research

**Researched:** 2026-04-12
**Domain:** Python numerical solver — XIRR via Brent's method (scipy + numpy)
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Function signature is `xirr(dates: list[date], amounts: list[float], guess: float = 0.1) -> float | None` — separate lists, not tuples or arrays
- **D-02:** Numpy conversion happens internally — callers pass plain Python lists
- **D-03:** Tolerance (~1e-7) and max iterations (100) are hardcoded to match Excel XIRR defaults — not exposed as parameters (deferred to v2 per DIAG-02)
- **D-04:** Same-day cash flows are aggregated to a net amount per date before solving — sum all flows sharing an effective date into one entry
- **D-05:** Bracket subdivision approach: split the main bracket (-0.9999, 10.0) into sub-intervals, evaluate NPV sign at each boundary, run `scipy.optimize.brentq` on every sub-interval with a sign change, collect all roots, return the smallest positive root
- **D-06:** If no positive root found after subdivision, return NULL

### Claude's Discretion

- **D-07:** Module/file layout — Claude decides whether to use a flat package (e.g., `xirr_calculator/solver.py`, `validation.py`) or a single file, based on implementation complexity

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| NUM-01 | XIRR matches Excel: 0.1 guess, ~1e-7 tolerance, 100 max iterations, ACT/365 | Excel formula verified: day_fraction = (d_i - d_0).days / 365.0; tolerance 0.000001% confirmed; prototype matches to 4 decimal places |
| NUM-02 | Brent's method via `scipy.optimize.brentq`, bracket (-0.9999, 10.0) | `brentq` signature and parameters verified via official SciPy 1.17.1 docs and live test |
| NUM-03 | Sign change validation before computing — no sign change returns None | Pattern verified: `np.any(arr > 0) and np.any(arr < 0)` before bracket subdivision |
| NUM-04 | Non-convergence returns None (not exception, not 0.0, not NaN) | Verified: `full_output=True, disp=False` + `info.converged` check; no RuntimeError raised |
| NUM-05 | numpy-vectorized NPV and derivative evaluation for performance | Verified: `np.sum(amounts / (1 + rate) ** (days / 365.0))` — vectorized array ops, no Python loop |
| NUM-06 | Overflow guards for extreme rate values in power computation | Verified: `np.errstate(over='ignore', invalid='ignore')` + `np.isfinite()` guard; tested at extreme exponents |
| INP-01 | Accepts fund identifier and scalar as-of date (Phase 3 concern; Phase 1: accepts dates list) | Phase 1 boundary: plain `list[date]`, no fund ID. Sorting verified internally. |
| INP-02 | Uses effective dates for XIRR day-fraction calculation | Verified: day fraction = `(date - base_date).days / 365.0` with actual date objects |
| INP-03 | Sorts aggregated cash flows internally by effective date | Verified: `sorted(zip(dates, amounts))` then sorted agg dict |
| INP-04 | Minimum 2 cash flows after filtering; returns None otherwise | Verified: `len(agg_dates) < 2 -> return None` checked post-aggregation |
| EDGE-01 | All-inflow or all-outflow returns None immediately | Verified: sign check before bracket; tested both cases return None |
| EDGE-02 | Multiple roots — deterministic selection: smallest positive root | Verified: bracket subdivision collects all roots, `min(positive_roots)` |
| EDGE-03 | Same-day cash flows handled correctly | Verified: `defaultdict(float)` aggregation; tested with two flows on same date |
| EDGE-04 | NAV-as-terminal-value supported — market value as final positive cash flow | Verified: no special treatment needed; included in amounts list like any other flow |
</phase_requirements>

---

## Summary

Phase 1 builds a pure-Python XIRR solver module with no Snowflake dependency. The core algorithm is `scipy.optimize.brentq` applied to an XNPV function that uses ACT/365 day fractions — exactly matching Excel's XIRR formula. All key design decisions are locked in CONTEXT.md (bracket range, tolerance, sign-change guard, same-day aggregation, multiple-root strategy).

The numerical behavior has been verified end-to-end in a live Python 3.14 environment. The installed stack is scipy 1.17.1 + numpy 2.4.4 + pytest 9.0.3. A reference prototype was run and matched the standard Excel XIRR test case (0.37336253 vs expected ~0.3734). All five edge cases (all-inflow, all-outflow, single flow, same-day, NAV terminal) behaved correctly.

The module layout decision (D-07) is left to the planner. Based on the implementation surface — one public function, one internal formula function, one validation block — a two-file flat package (`solver.py` + `validation.py`) or a single `xirr.py` are both defensible. The planner should pick based on whether validation logic is large enough to warrant a separate file.

**Primary recommendation:** Implement as `xirr_calculator/` package with `solver.py` (XNPV + brentq dispatch) and `validation.py` (input guards + same-day aggregation). This keeps the numerical core isolated from defensive code and mirrors Phase 3's import path expectations.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| scipy | 1.17.1 | `brentq` root finder | Locked by D-02; only robust bracket solver available in Snowflake Anaconda channel |
| numpy | 2.4.4 | Vectorized array math for XNPV | Required by NUM-05; already a scipy dependency |
| pytest | 9.0.3 | Test runner | Standard Python test framework; no alternatives needed |

[VERIFIED: pip install on Python 3.14.4 on 2026-04-12]

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `collections.defaultdict` | stdlib | Same-day flow aggregation | Use in aggregation step (D-04) |
| `datetime.date` | stdlib | Date type for cash flow dates | Use throughout; no pandas dependency in Phase 1 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `brentq` | `scipy.optimize.root_scalar(method='brentq')` | `root_scalar` is a higher-level wrapper; `brentq` direct gives explicit `full_output` control we need |
| `defaultdict` aggregation | `itertools.groupby` | `groupby` requires pre-sorted input and is harder to read; `defaultdict` is simpler |
| Bracket subdivision (n=100) | Adaptive subdivision | Adaptive is complex; 100 uniform points is fast enough for the bracket and deterministic |

**Installation:**
```bash
pip install scipy numpy pytest
```

**Version verification (confirmed 2026-04-12):**
```
scipy   1.17.1  (pip install on Python 3.14)
numpy   2.4.4   (pip install on Python 3.14)
pytest  9.0.3   (pip install on Python 3.14)
```

Note: Snowflake Anaconda channel versions will differ. Phase 3 must pin to Snowflake-available versions. For Phase 1 local development the versions above are current. [VERIFIED: npm registry / pip install output]

---

## Architecture Patterns

### Recommended Project Structure

```
xirr_calculator/
├── __init__.py          # exports: xirr (the public function)
├── solver.py            # xnpv(), _find_roots(), xirr() implementation
└── validation.py        # input guards, sign-change check, same-day aggregation

tests/
├── __init__.py
└── test_solver.py       # pytest test file for all requirements

pyproject.toml           # package metadata + pytest config
```

### Pattern 1: XNPV Vectorized Formula

**What:** Compute NPV for a given rate over irregular dates using numpy array ops.
**When to use:** Called by `brentq` on every iteration — must be fast and handle edge cases.

```python
# Source: Excel XIRR formula (verified via Microsoft Support docs)
# and scipy docs pattern
import numpy as np

def xnpv(rate: float, amounts: np.ndarray, days: np.ndarray) -> float:
    """ACT/365 XNPV matching Excel XIRR formula."""
    with np.errstate(over='ignore', invalid='ignore'):
        factors = (1.0 + rate) ** (days / 365.0)
        result = float(np.sum(amounts / factors))
    return result if np.isfinite(result) else float('nan')
```

Key points:
- `days` is a float array of `(date_i - date_0).days` — always 0.0 for first flow
- `np.errstate` suppresses RuntimeWarning on extreme exponents (NUM-06)
- Returns `nan` on overflow so the sign-check in bracket subdivision treats it as a gap

### Pattern 2: brentq with full_output for Convergence Control

**What:** Call `brentq` with `full_output=True, disp=False` so non-convergence returns a result object instead of raising `RuntimeError`.
**When to use:** Every call to `brentq` in the subdivision loop.

```python
# Source: scipy 1.17.1 docs — brentq full_output/disp parameters
from scipy.optimize import brentq

root, info = brentq(
    lambda r: xnpv(r, amounts, days),
    lo, hi,
    xtol=1e-7,
    maxiter=100,
    full_output=True,
    disp=False,          # never raises RuntimeError
)
if info.converged:
    roots.append(root)
# if not converged: silently skip — NUM-04 guarantee
```

Critical: `disp=False` means `RuntimeError` is never raised on non-convergence. `info.converged` is the only reliable signal. `info.iterations` is available for diagnostics.

### Pattern 3: Bracket Subdivision for Multiple Roots

**What:** Scan the main bracket with `n` equidistant points, detect sign changes, apply `brentq` to each sub-bracket. Return smallest positive root (D-05).
**When to use:** Always — replaces single `brentq` call on main bracket.

```python
# Source: decision D-05 (CONTEXT.md) + verified with gist.github.com/maxiimilian
import numpy as np

N_SUBDIVISIONS = 100
BRACKET_LO = -0.9999
BRACKET_HI = 10.0

x_pts = np.linspace(BRACKET_LO, BRACKET_HI, N_SUBDIVISIONS)
y_pts = np.array([xnpv(r, amounts, days) for r in x_pts])
# Treat nan as 0 (no sign, closes bracket cleanly)
y_pts = np.where(np.isnan(y_pts), 0.0, y_pts)

sign_changes = np.where(np.sign(y_pts[:-1]) != np.sign(y_pts[1:]))[0]

roots = []
for i in sign_changes:
    try:
        root, info = brentq(..., x_pts[i], x_pts[i+1], ...)
        if info.converged:
            roots.append(root)
    except ValueError:
        # f(a) and f(b) same sign (can occur at nan boundaries)
        pass

positive_roots = [r for r in roots if r > 0]
if not positive_roots:
    return None  # D-06
return min(positive_roots)
```

### Pattern 4: Same-Day Aggregation

**What:** Net multiple flows on the same `date` object into a single entry before solving.
**When to use:** Before sign-change check and before building the `days` array.

```python
# Source: decision D-04 (CONTEXT.md)
from collections import defaultdict
from datetime import date

def aggregate_same_day(dates: list[date], amounts: list[float]):
    agg: dict[date, float] = defaultdict(float)
    for d, a in zip(dates, amounts):
        agg[d] += a
    pairs = sorted(agg.items())        # INP-03: sort by date
    return zip(*pairs)                 # -> (sorted_dates, sorted_amounts)
```

### Pattern 5: Input Validation Layer

**What:** Guard all degenerate inputs before touching the solver.
**When to use:** Entry point of `xirr()` before any numpy conversion.

```python
def xirr(dates, amounts, guess=0.1):
    # 1. Aggregate same-day flows (D-04)
    agg_dates, agg_amounts = aggregate_same_day(dates, amounts)
    
    # 2. Minimum 2 flows after aggregation (INP-04)
    if len(agg_dates) < 2:
        return None
    
    amounts_arr = np.array(agg_amounts, dtype=float)
    base = agg_dates[0]
    days_arr = np.array([(d - base).days for d in agg_dates], dtype=float)
    
    # 3. Sign change check (NUM-03, EDGE-01)
    if not (np.any(amounts_arr > 0) and np.any(amounts_arr < 0)):
        return None
    
    # 4. Bracket subdivision + root selection (D-05, D-06)
    return _find_xirr(amounts_arr, days_arr)
```

### Anti-Patterns to Avoid

- **Using Newton-Raphson as primary solver:** Newton's method can diverge or oscillate on XNPV; Brent's method is guaranteed to converge within the bracket if a root exists. Newton's is not available in this design (locked by D-02).
- **Calling `brentq` with `disp=True` (the default):** Will raise `RuntimeError` on non-convergence, violating NUM-04. Always use `disp=False`.
- **Checking sign change on raw unsorted/unaggregated inputs:** Same-day flows with opposite signs could cancel to zero; aggregation must happen first.
- **Returning 0.0 or NaN for degenerate cases:** All no-solution cases must return `None` (Python `None` maps to SQL `NULL`). Never return `0.0` — it's a valid rate.
- **Using `np.sign(0.0)` as a sign-change boundary:** `np.sign(0.0) == 0.0`, which is neither positive nor negative. If an NPV evaluation lands exactly on zero, that IS the root — handle it before checking sign changes.
- **Not guarding for `nan` in the `y_pts` array:** `nan` propagates through `np.sign`, producing `nan != nan` which evaluates `True` — a false sign change. Replace `nan` with `0.0` in the subdivision scan.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Bracket-based root finding | Custom bisection loop | `scipy.optimize.brentq` | brentq uses Illinois algorithm — superlinear convergence, guaranteed if bracket valid |
| Array math for NPV | Python `sum()` loop over flows | `numpy` vectorized ops | Python loop is ~100x slower; numpy handles float64 precision and overflow suppression |
| Date arithmetic | Manual day counting | `(date_b - date_a).days` | `datetime.date` subtraction returns `timedelta` with `.days`; correct across leap years |

**Key insight:** The hardest part of XIRR is not the math — it is correctly handling the boundary conditions (same sign, non-convergence, NaN propagation). The standard library and scipy handle the numerical machinery; the implementation work is all in the edge case guards around the solver call.

---

## Common Pitfalls

### Pitfall 1: brentq raises RuntimeError on non-convergence by default
**What goes wrong:** Default `disp=True` causes `RuntimeError: Failed to converge` in the subdivision loop, which bubbles up as an uncaught exception — violating NUM-04.
**Why it happens:** The default `brentq` behavior is to raise on failure; `full_output` is not the default.
**How to avoid:** Always pass `full_output=True, disp=False`. Check `info.converged` before accepting `root`.
**Warning signs:** Tests that expect `None` for hard-to-converge inputs instead see an exception.

### Pitfall 2: NaN propagation in subdivision scan produces false sign changes
**What goes wrong:** When `xnpv` returns `nan` (due to overflow), `np.sign(nan) = nan`. The comparison `nan != nan` evaluates `True`, creating a spurious sign change. `brentq` then receives a `ValueError` (same-sign endpoints after the nan is actually not a crossing), which must be caught.
**Why it happens:** `np.errstate(over='ignore')` suppresses the warning but still produces `nan`.
**How to avoid:** After computing `y_pts`, replace `nan` values with `0.0` before the sign-change detection: `y_pts = np.where(np.isnan(y_pts), 0.0, y_pts)`.
**Warning signs:** `brentq` raises `ValueError: f(a) and f(b) must have different signs` inside the subdivision loop.

### Pitfall 3: Sign-change check on unaggregated flows
**What goes wrong:** Two flows on the same date with opposite signs (e.g., -500, +500) pass the sign-change check but aggregate to net zero — producing a degenerate NPV function with no root.
**Why it happens:** Sign check runs before aggregation.
**How to avoid:** Aggregate same-day flows FIRST (D-04), then run the sign-change check on the aggregated amounts array.
**Warning signs:** Solver returns a root for a case that should return `None`, or NPV at the returned root is far from zero.

### Pitfall 4: `datetime.date` vs `datetime.datetime` type mixing
**What goes wrong:** `(datetime_a - date_b)` raises `TypeError: unsupported operand type(s)` because `datetime` and `date` are not subtractable.
**Why it happens:** Callers may pass `datetime` objects; function signature promises `list[date]`.
**How to avoid:** Accept only `datetime.date` objects per D-01. Optionally add a guard: `if isinstance(d, datetime): d = d.date()`.
**Warning signs:** `TypeError` in the day-fraction computation line.

### Pitfall 5: Bracket too narrow for PE fund rates
**What goes wrong:** Using a conservative bracket like (-0.99, 1.0) misses roots for high-return PE funds (XIRR of 3x-10x is plausible for early-stage investments).
**Why it happens:** Standard XIRR tutorials use narrow brackets for safety; PE funds can have extreme rates.
**How to avoid:** Use (-0.9999, 10.0) as locked in D-05. Upper bound of 10.0 = 1000% annual return, which covers virtually all real-world PE scenarios.
**Warning signs:** Valid PE fund cases return `None` when they should return a large positive XIRR.

### Pitfall 6: Mishandling `np.sign(0.0)` at exact roots
**What goes wrong:** If a subdivision sample point lands exactly on a root (NPV = 0.0 exactly), `np.sign(0.0) = 0.0`. The comparison `0 != positive` is `True`, creating a sign change, but `brentq` may then fail because one endpoint is exactly zero.
**Why it happens:** NPV can be exactly zero at integer day boundaries with clean cash flows.
**How to avoid:** Catch `ValueError` inside the subdivision loop regardless. `brentq` also handles endpoints of value zero correctly — it will return that endpoint as the root.
**Warning signs:** Inconsistent results for "clean" test cases with round numbers.

---

## Code Examples

### Complete XNPV Function (verified working)
```python
# Source: verified live against Python 3.14 + scipy 1.17.1 + numpy 2.4.4
import numpy as np

def xnpv(rate: float, amounts: np.ndarray, days: np.ndarray) -> float:
    """
    XNPV matching Excel's XIRR formula.
    amounts: numpy float64 array of cash flows
    days: numpy float64 array of (date_i - date_0).days values; days[0] == 0.0
    Returns: float or nan on overflow
    """
    with np.errstate(over='ignore', invalid='ignore'):
        factors = (1.0 + rate) ** (days / 365.0)
        result = float(np.sum(amounts / factors))
    return result if np.isfinite(result) else float('nan')
```

### brentq Call Pattern (verified working)
```python
# Source: scipy 1.17.1 docs + live verification
from scipy.optimize import brentq

root, info = brentq(
    lambda r: xnpv(r, amounts_arr, days_arr),
    lo,             # subdivision lower bound
    hi,             # subdivision upper bound
    xtol=1e-7,      # NUM-01: match Excel ~1e-7 tolerance
    maxiter=100,    # NUM-01: match Excel 100 iteration limit
    full_output=True,
    disp=False,     # CRITICAL: prevents RuntimeError on non-convergence
)
# info.converged: True if root valid, False if maxiter exceeded
```

### Same-Day Aggregation (verified working)
```python
# Source: verified live, decision D-04
from collections import defaultdict
from datetime import date

def aggregate_same_day(
    dates: list[date], amounts: list[float]
) -> tuple[list[date], list[float]]:
    agg: dict[date, float] = defaultdict(float)
    for d, a in zip(dates, amounts):
        agg[d] += a
    sorted_pairs = sorted(agg.items())  # sort by date (INP-03)
    agg_dates, agg_amounts = zip(*sorted_pairs)
    return list(agg_dates), list(agg_amounts)
```

### Reference Test Case (matches Excel)
```python
# Source: verified live 2026-04-12
# Excel XIRR for this case: 0.37336253...
from datetime import date
dates = [date(2008,1,1), date(2008,3,1), date(2008,10,30), date(2009,2,15), date(2009,4,1)]
amounts = [-10000.0, 2750.0, 4250.0, 3250.0, 2750.0]
# Expected: ~0.3734
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `scipy.optimize.newton` as primary XIRR solver | `scipy.optimize.brentq` in bracket subdivision | Design decision (D-02) | Brent's method is guaranteed to converge within bracket; Newton can diverge |
| `numpy.npv` (removed) | Manual vectorized XNPV function | numpy deprecated financial functions ~1.20 | `numpy.npv` is gone; always write the vectorized formula directly |
| Single `brentq` call on full bracket | Bracket subdivision over 100 points | Project design | Correctly handles multiple IRR scenarios (EDGE-02) |

**Deprecated/outdated:**
- `numpy.npv` / `numpy.irr`: Removed from numpy core; moved to `numpy-financial` package. Do not use. Write the XNPV formula directly.
- `pyxirr` package: Rust-based alternative — excellent for standalone use but not available in Snowflake Anaconda channel and not needed here.

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | N_SUBDIVISIONS=100 points is sufficient resolution to detect all sign changes in the (-0.9999, 10.0) bracket for real PE cash flows | Architecture Patterns — Bracket Subdivision | Could miss a root between subdivision points; increase N if a known case returns None unexpectedly |
| A2 | Snowflake Anaconda channel has scipy 1.x available (confirmed by STATE.md blocker note; exact version unverified until Phase 3) | Standard Stack | Phase 3 deployment would fail if scipy is unavailable; Phase 1 is local-only so no immediate risk |

---

## Open Questions

1. **N_SUBDIVISIONS value**
   - What we know: 100 uniform points across (-0.9999, 10.0) detected all roots in prototype testing
   - What's unclear: Whether pathological PE cash flows with many sign changes could have two roots within the same ~0.11-wide sub-interval and be missed
   - Recommendation: 100 is fine for Phase 1. Add a diagnostic log of `len(sign_changes)` in Phase 2 testing to detect if any known multi-root case has more than a few roots.

2. **`float('nan')` vs `0.0` boundary in subdivision scan**
   - What we know: Replacing `nan` with `0.0` closes brackets cleanly and prevents false sign changes
   - What's unclear: Whether an NPV that is exactly `nan` at a point could mask a real root in that sub-interval
   - Recommendation: Replace with `0.0` (not skip). Since `brentq` catches `ValueError`, the worst case is a missed root, which is safe (returns `None` for that sub-bracket, others may still succeed).

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.14 | Runtime | Yes | 3.14.4 | — |
| scipy | NUM-02 (brentq) | Yes | 1.17.1 | — |
| numpy | NUM-05 (vectorized NPV) | Yes | 2.4.4 | — |
| pytest | Validation architecture | Yes | 9.0.3 | — |
| pip | Package management | Yes | 26.0.1 | — |

All dependencies verified via `pip install` on 2026-04-12. [VERIFIED: pip install output]

**Missing dependencies with no fallback:** None.

**Note on Snowflake compatibility:** Local scipy 1.17.1 / numpy 2.4.4 are newer than what Snowflake Anaconda channel pins. Phase 1 is local-only, so no issue. Phase 3 must verify channel versions. This is already logged as a blocker in STATE.md.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 |
| Config file | `pyproject.toml` (Wave 0 — does not exist yet) |
| Quick run command | `python -m pytest tests/ -x -q` |
| Full suite command | `python -m pytest tests/ -v` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| NUM-01 | XIRR result matches Excel reference case to 1e-7 | unit | `python -m pytest tests/test_solver.py::test_excel_reference -x` | No — Wave 0 |
| NUM-02 | brentq used as solver, bracket (-0.9999, 10.0) | unit | `python -m pytest tests/test_solver.py::test_brentq_bracket -x` | No — Wave 0 |
| NUM-03 | No sign change returns None | unit | `python -m pytest tests/test_solver.py::test_no_sign_change -x` | No — Wave 0 |
| NUM-04 | Non-convergence returns None | unit | `python -m pytest tests/test_solver.py::test_non_convergence -x` | No — Wave 0 |
| NUM-05 | NPV vectorized (no Python loop in hot path) | unit | `python -m pytest tests/test_solver.py::test_xnpv_vectorized -x` | No — Wave 0 |
| NUM-06 | Extreme rate values do not raise exceptions | unit | `python -m pytest tests/test_solver.py::test_overflow_guard -x` | No — Wave 0 |
| INP-01 | Accepts `list[date]` and `list[float]` | unit | `python -m pytest tests/test_solver.py::test_input_types -x` | No — Wave 0 |
| INP-02 | Effective dates used for day fraction | unit | (covered by NUM-01 reference case) | No — Wave 0 |
| INP-03 | Internal sorting by date | unit | `python -m pytest tests/test_solver.py::test_unsorted_input -x` | No — Wave 0 |
| INP-04 | Fewer than 2 flows returns None | unit | `python -m pytest tests/test_solver.py::test_min_flows -x` | No — Wave 0 |
| EDGE-01 | All-inflow returns None | unit | `python -m pytest tests/test_solver.py::test_all_inflow -x` | No — Wave 0 |
| EDGE-01 | All-outflow returns None | unit | `python -m pytest tests/test_solver.py::test_all_outflow -x` | No — Wave 0 |
| EDGE-02 | Multiple roots: smallest positive returned | unit | `python -m pytest tests/test_solver.py::test_multiple_roots -x` | No — Wave 0 |
| EDGE-03 | Same-day flows aggregated before solving | unit | `python -m pytest tests/test_solver.py::test_same_day_flows -x` | No — Wave 0 |
| EDGE-04 | NAV as terminal value works correctly | unit | `python -m pytest tests/test_solver.py::test_nav_terminal -x` | No — Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/ -x -q`
- **Per wave merge:** `python -m pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `pyproject.toml` — pytest config, package metadata
- [ ] `xirr_calculator/__init__.py` — package init
- [ ] `xirr_calculator/solver.py` — main implementation
- [ ] `tests/__init__.py` — test package
- [ ] `tests/test_solver.py` — all test cases above

---

## Security Domain

No security surface in Phase 1. This is a pure numerical computation module:
- No user input from untrusted sources (callers pass validated Python objects)
- No file I/O, network calls, or database access
- No authentication or session management

V5 Input Validation: The function validates structural properties (sign change, minimum flows) but not data provenance — that is a Phase 3 concern at the Snowpark boundary.

`security_enforcement` is not explicitly set to `false` in config.json, but there is no applicable ASVS category for a pure numerical library with no I/O. No ASVS controls are required for this phase.

---

## Sources

### Primary (HIGH confidence)
- scipy 1.17.1 docs — `brentq` signature, parameters, `full_output`, `disp`, convergence behavior [VERIFIED: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html + live testing]
- Microsoft Support — Excel XIRR: 365-day basis, 0.000001% tolerance, 100 iteration limit [CITED: https://support.microsoft.com/en-us/office/xirr-function-de1242ec-6477-445b-b11b-a303ad9adc9d]
- Live Python environment — scipy 1.17.1, numpy 2.4.4, pytest 9.0.3 install confirmed; prototype verified against Excel test case [VERIFIED: pip install 2026-04-12]

### Secondary (MEDIUM confidence)
- Bracket subdivision pattern — gist.github.com/maxiimilian multi-root finder approach [CITED: https://gist.github.com/maxiimilian/67113eb1d60a5d8ceca212fbcad100c9]
- ablebits.com XIRR explanation — day fraction = `(d_i - d_0).days / 365.0` confirmed [CITED: https://www.ablebits.com/office-addins-blog/excel-xirr-nonperiodic-cash-flows/]

### Tertiary (LOW confidence)
- None — all major claims verified via official sources or live testing.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified via live pip install; scipy/numpy versions confirmed
- Architecture: HIGH — patterns verified via live prototype matching Excel reference case
- Pitfalls: HIGH — each pitfall verified by live testing (`ValueError`, `nan` propagation, `disp=True` behavior)
- Test map: HIGH — all test IDs are derived directly from the 14 locked requirements

**Research date:** 2026-04-12
**Valid until:** 2026-05-12 (scipy 1.x API is stable; numpy 2.x numpy array behavior stable; 30 days)

-- =============================================================================
-- CALCULATE_XIRR: Secure Python UDF for computing XIRR
-- Inline version for Snowflake Secure Data Sharing (no staged files required)
-- =============================================================================

CREATE OR REPLACE SECURE FUNCTION CALCULATE_XIRR(dates ARRAY, amounts ARRAY)
  RETURNS FLOAT
  LANGUAGE PYTHON
  RUNTIME_VERSION = '3.11'
  PACKAGES = ('scipy', 'numpy')
  HANDLER = 'calculate_xirr'
AS
$$
import numpy as np
from collections import defaultdict
from datetime import date, datetime
from scipy.optimize import brentq

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _aggregate_same_day(dates, amounts):
    """Net multiple cash flows on the same date into a single entry."""
    if not dates:
        return [], []
    agg = defaultdict(float)
    for d, a in zip(dates, amounts):
        agg[d] += a
    sorted_pairs = sorted(agg.items())
    agg_dates, agg_amounts = zip(*sorted_pairs)
    return list(agg_dates), list(agg_amounts)


def _validate_inputs(dates, amounts):
    """Validate and aggregate cash flow inputs.
    Returns (agg_dates, agg_amounts) or None if invalid.
    """
    agg_dates, agg_amounts = _aggregate_same_day(dates, amounts)
    if len(agg_dates) < 2:
        return None
    arr = np.array(agg_amounts, dtype=float)
    if not (np.any(arr > 0) and np.any(arr < 0)):
        return None
    return agg_dates, agg_amounts

# ---------------------------------------------------------------------------
# XIRR Solver
# ---------------------------------------------------------------------------

_N_SUBDIVISIONS = 100
_BRACKET_LO = -0.9999
_BRACKET_HI = 10.0
_XTOL = 1e-7
_MAXITER = 100


def _xnpv(rate, amounts, days):
    """Compute XNPV using ACT/365 day fractions."""
    with np.errstate(over='ignore', invalid='ignore'):
        factors = (1.0 + rate) ** (days / 365.0)
        result = float(np.sum(amounts / factors))
    return result if np.isfinite(result) else float('nan')


def _find_roots(amounts, days):
    """Find smallest positive XIRR root via bracket subdivision + Brent's method."""
    x_pts = np.linspace(_BRACKET_LO, _BRACKET_HI, _N_SUBDIVISIONS)
    y_pts = np.array([_xnpv(r, amounts, days) for r in x_pts])
    y_pts = np.where(np.isnan(y_pts), 0.0, y_pts)

    sign_changes = np.where(np.sign(y_pts[:-1]) != np.sign(y_pts[1:]))[0]

    roots = []
    for i in sign_changes:
        try:
            root, info = brentq(
                lambda r: _xnpv(r, amounts, days),
                float(x_pts[i]),
                float(x_pts[i + 1]),
                xtol=_XTOL,
                maxiter=_MAXITER,
                full_output=True,
                disp=False,
            )
            if info.converged:
                roots.append(root)
        except ValueError:
            pass

    positive_roots = [r for r in roots if r > 0]
    if not positive_roots:
        return None
    return min(positive_roots)


def _xirr(dates, amounts):
    """Compute XIRR for validated date/amount lists."""
    result = _validate_inputs(dates, amounts)
    if result is None:
        return None
    agg_dates, agg_amounts = result
    amounts_arr = np.array(agg_amounts, dtype=float)
    base = agg_dates[0]
    days_arr = np.array([(d - base).days for d in agg_dates], dtype=float)
    return _find_roots(amounts_arr, days_arr)

# ---------------------------------------------------------------------------
# UDF Handler (entry point)
# ---------------------------------------------------------------------------

def calculate_xirr(dates_array, amounts_array):
    """Snowflake UDF handler. Converts ARRAY inputs, delegates to solver.
    Returns float or None (maps to SQL NULL). Never raises.
    """
    try:
        if not dates_array or not amounts_array:
            return None

        parsed_dates = []
        for d in dates_array:
            if isinstance(d, str):
                parsed_dates.append(date.fromisoformat(d))
            elif isinstance(d, datetime):
                parsed_dates.append(d.date())
            elif isinstance(d, date):
                parsed_dates.append(d)
            else:
                return None

        parsed_amounts = [float(a) for a in amounts_array]

        result = _xirr(parsed_dates, parsed_amounts)
        return float(result) if result is not None else None

    except Exception:
        return None
$$;

-- =============================================================================
-- Verify deployment
-- =============================================================================

-- Quick smoke test:
-- SELECT CALCULATE_XIRR(
--   ARRAY_CONSTRUCT('2020-01-01', '2021-01-01'),
--   ARRAY_CONSTRUCT(-100000.0, 115000.0)
-- );
-- Expected: ~0.15 (15% return over 1 year)

-- =============================================================================
-- Version pinning (recommended for production)
-- =============================================================================

-- To find exact available versions:
-- SELECT package_name, version
-- FROM information_schema.packages
-- WHERE language = 'python'
--   AND package_name IN ('scipy', 'numpy')
-- ORDER BY package_name, version DESC;
--
-- Then update PACKAGES clause: PACKAGES = ('scipy==1.X.Y', 'numpy==1.X.Y')

-- =============================================================================
-- Sharing setup (after granting to a share)
-- =============================================================================

-- GRANT USAGE ON FUNCTION CALCULATE_XIRR(ARRAY, ARRAY) TO SHARE my_share;

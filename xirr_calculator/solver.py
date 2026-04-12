import numpy as np
from datetime import date
from scipy.optimize import brentq

from .validation import aggregate_same_day, validate_inputs

# Bracket subdivision constants (D-05, NUM-01, NUM-02, NUM-04)
N_SUBDIVISIONS = 100
BRACKET_LO = -0.9999
BRACKET_HI = 10.0
XTOL = 1e-7
MAXITER = 100


def xnpv(rate: float, amounts: np.ndarray, days: np.ndarray) -> float:
    """Compute XNPV matching Excel's XIRR formula.

    Uses ACT/365 day fractions per INP-02. Suppresses overflow RuntimeWarning
    per NUM-06 and returns nan (not an exception) for extreme rate values so
    the bracket subdivision treats that point as a gap.

    Args:
        rate: Annual rate of return.
        amounts: numpy float64 array of cash flow values.
        days: numpy float64 array of (date_i - date_0).days values; days[0] == 0.0.

    Returns:
        Net present value as float, or nan if overflow occurs.
    """
    with np.errstate(over='ignore', invalid='ignore'):
        factors = (1.0 + rate) ** (days / 365.0)
        result = float(np.sum(amounts / factors))
    return result if np.isfinite(result) else float('nan')


def xirr(
    dates: list[date], amounts: list[float], guess: float = 0.1
) -> float | None:
    """Compute the Extended Internal Rate of Return (XIRR) for a series of cash flows.

    Per D-01: Accepts separate lists of dates and amounts with an optional guess.
    Validates inputs via validate_inputs (aggregates same-day flows, checks sign change,
    checks minimum 2 flows), converts to numpy arrays, then delegates to _find_roots.

    Args:
        dates: List of cash flow dates (datetime.date objects).
        amounts: List of cash flow amounts (positive = inflow, negative = outflow).
        guess: Initial guess for the rate (default 0.1). Reserved for future use.

    Returns:
        XIRR as a decimal (e.g., 0.15 for 15%), or None if no solution exists.
    """
    result = validate_inputs(dates, amounts)
    if result is None:
        return None

    agg_dates, agg_amounts = result
    amounts_arr = np.array(agg_amounts, dtype=float)
    base = agg_dates[0]
    days_arr = np.array([(d - base).days for d in agg_dates], dtype=float)

    return _find_roots(amounts_arr, days_arr)


def _find_roots(amounts: np.ndarray, days: np.ndarray) -> float | None:
    """Find the XIRR root using bracket subdivision and scipy.optimize.brentq.

    Per D-05: Splits the main bracket (-0.9999, 10.0) into N_SUBDIVISIONS points,
    evaluates NPV sign at each boundary, runs brentq on every sub-interval
    with a sign change, collects all converged roots, and returns the smallest
    positive root.
    Per D-06: Returns None if no positive root is found.

    Args:
        amounts: numpy float64 array of cash flow values.
        days: numpy float64 array of (date_i - date_0).days values; days[0] == 0.0.

    Returns:
        Smallest positive XIRR root as float, or None if no positive root found.
    """
    # Per D-05: bracket subdivision over N_SUBDIVISIONS points
    x_pts = np.linspace(BRACKET_LO, BRACKET_HI, N_SUBDIVISIONS)
    y_pts = np.array([xnpv(r, amounts, days) for r in x_pts])
    # Replace nan with 0.0 to prevent false sign changes (Pitfall 2 from RESEARCH.md)
    y_pts = np.where(np.isnan(y_pts), 0.0, y_pts)

    sign_changes = np.where(np.sign(y_pts[:-1]) != np.sign(y_pts[1:]))[0]

    roots = []
    for i in sign_changes:
        try:
            root, info = brentq(
                lambda r: xnpv(r, amounts, days),
                float(x_pts[i]),
                float(x_pts[i + 1]),
                xtol=XTOL,        # NUM-01: ~1e-7 tolerance matching Excel
                maxiter=MAXITER,   # NUM-01: 100 max iterations matching Excel
                full_output=True,
                disp=False,        # NUM-04: never raise RuntimeError
            )
            if info.converged:
                roots.append(root)
            # NUM-04: non-converged sub-brackets silently skipped
        except ValueError:
            # f(a) and f(b) same sign at nan/zero boundaries -- skip
            pass

    # Per D-05: return smallest positive root
    positive_roots = [r for r in roots if r > 0]
    if not positive_roots:
        return None  # Per D-06: no positive root -> NULL
    return min(positive_roots)

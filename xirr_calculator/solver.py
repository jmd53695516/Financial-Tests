import numpy as np
from datetime import date

from .validation import aggregate_same_day, validate_inputs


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

    Per D-05: Splits the main bracket (-0.9999, 10.0) into sub-intervals,
    evaluates NPV sign at each boundary, runs brentq on every sub-interval
    with a sign change, collects all roots, and returns the smallest positive root.
    Per D-06: Returns None if no positive root is found.

    Note: Bracket subdivision implementation in Plan 02.
    """
    # Bracket subdivision implementation in Plan 02
    raise NotImplementedError("_find_roots: bracket subdivision not yet implemented")

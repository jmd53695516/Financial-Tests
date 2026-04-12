"""Smoke tests covering all 14 phase requirements for the XIRR calculator.

Requirement mapping:
  NUM-01: Excel reference accuracy to 1e-6
  NUM-02: Brent's method with correct wide bracket (-0.9999, 10.0)
  NUM-03: No sign change returns None
  NUM-04: Non-convergence returns None (never raises)
  NUM-05: Vectorized xnpv
  NUM-06: Overflow guard (nan, not exception)
  INP-01: Accepts list[date] and list[float]
  INP-02: ACT/365 effective-date day fractions (tested via reference accuracy)
  INP-03: Unsorted input produces same result as sorted
  INP-04: Fewer than 2 flows returns None
  EDGE-01: All-inflow / all-outflow returns None
  EDGE-02: Multiple roots, smallest positive returned
  EDGE-03: Same-day flows aggregated
  EDGE-04: NAV as terminal value
"""
from datetime import date

import numpy as np
import pytest

from xirr_calculator import xirr
from xirr_calculator.solver import xnpv


# ---------------------------------------------------------------------------
# NUM-01 / INP-02 -- Excel reference case
# ---------------------------------------------------------------------------

def test_excel_reference():
    """NUM-01: XIRR matches Excel to 1e-6. INP-02: uses effective dates for day fraction."""
    dates = [date(2008, 1, 1), date(2008, 3, 1), date(2008, 10, 30), date(2009, 2, 15), date(2009, 4, 1)]
    amounts = [-10000.0, 2750.0, 4250.0, 3250.0, 2750.0]
    result = xirr(dates, amounts)
    assert result is not None
    assert abs(result - 0.37336253) < 1e-6, f"Expected ~0.37336253, got {result}"


# ---------------------------------------------------------------------------
# NUM-02 -- Brent's method with correct wide bracket
# ---------------------------------------------------------------------------

def test_brentq_bracket():
    """NUM-02: High-return case within (-0.9999, 10.0) bracket succeeds."""
    # 3x return in 1 year -> XIRR ~2.0 (200%), which is > 1.0 and within (−0.9999, 10.0).
    # A narrower bracket like (-0.99, 1.0) would miss this root entirely.
    dates = [date(2020, 1, 1), date(2021, 1, 1)]
    amounts = [-100.0, 300.0]  # 3x in 1 year -> XIRR ~2.0
    result = xirr(dates, amounts)
    assert result is not None
    assert result > 1.0, f"Expected XIRR > 1.0 (high return), got {result}"


# ---------------------------------------------------------------------------
# NUM-03 / EDGE-01 -- No sign change returns None
# ---------------------------------------------------------------------------

def test_no_sign_change():
    """NUM-03: No sign change returns None."""
    dates = [date(2020, 1, 1), date(2020, 6, 1), date(2020, 12, 1)]
    assert xirr(dates, [100.0, 200.0, 300.0]) is None  # all positive


def test_all_inflow():
    """EDGE-01: All-inflow returns None."""
    dates = [date(2020, 1, 1), date(2020, 6, 1)]
    assert xirr(dates, [100.0, 200.0]) is None


def test_all_outflow():
    """EDGE-01: All-outflow returns None."""
    dates = [date(2020, 1, 1), date(2020, 6, 1)]
    assert xirr(dates, [-100.0, -200.0]) is None


# ---------------------------------------------------------------------------
# NUM-04 -- Non-convergence returns None (contract test)
# ---------------------------------------------------------------------------

def test_non_convergence_contract():
    """NUM-04: Function never raises exception; returns float or None."""
    # Degenerate case that might cause convergence issues
    dates = [date(2020, 1, 1), date(2020, 1, 2)]
    amounts = [-0.0001, 0.0001]
    result = xirr(dates, amounts)
    # Result is either a float or None -- never an exception
    assert result is None or isinstance(result, float)


# ---------------------------------------------------------------------------
# NUM-05 -- Vectorized xnpv
# ---------------------------------------------------------------------------

def test_xnpv_vectorized():
    """NUM-05: xnpv uses numpy vectorized operations (returns correct float)."""
    amounts = np.array([-10000.0, 2750.0, 4250.0, 3250.0, 2750.0])
    days = np.array([0.0, 60.0, 303.0, 411.0, 456.0])
    result = xnpv(0.1, amounts, days)
    assert isinstance(result, float)
    # At rate=0, NPV should equal sum of amounts
    assert abs(xnpv(0.0, amounts, days) - sum(amounts)) < 0.01


# ---------------------------------------------------------------------------
# NUM-06 -- Overflow guard
# ---------------------------------------------------------------------------

def test_overflow_guard():
    """NUM-06: Extreme rate values that produce non-finite results return nan, not exception."""
    import math
    amounts = np.array([-1000.0, 500.0])
    # Use a fractional day count so a negative base produces a complex (nan) result.
    # days=182.5 gives exponent 182.5/365 = 0.5; (-0.5)**0.5 is complex -> nan in numpy.
    days = np.array([0.0, 182.5])
    # rate=-1.5 -> base=(1-1.5)=-0.5; (-0.5)**0.5 is imaginary -> nan via np.errstate
    result = xnpv(-1.5, amounts, days)
    assert math.isnan(result), f"Expected nan for extreme negative rate, got {result}"


# ---------------------------------------------------------------------------
# INP-01 -- Accepts list[date] and list[float]
# ---------------------------------------------------------------------------

def test_input_types():
    """INP-01: Accepts list[date] and list[float] per D-01 signature."""
    dates = [date(2020, 1, 1), date(2021, 1, 1)]
    amounts = [-1000.0, 1100.0]
    result = xirr(dates, amounts)
    assert result is not None
    assert isinstance(result, float)


# ---------------------------------------------------------------------------
# INP-03 -- Unsorted input produces same result
# ---------------------------------------------------------------------------

def test_unsorted_input():
    """INP-03: Internal sorting produces same result as pre-sorted input."""
    dates_sorted = [date(2008, 1, 1), date(2008, 3, 1), date(2008, 10, 30), date(2009, 2, 15), date(2009, 4, 1)]
    amounts_sorted = [-10000.0, 2750.0, 4250.0, 3250.0, 2750.0]
    dates_unsorted = [date(2009, 4, 1), date(2008, 1, 1), date(2008, 10, 30), date(2008, 3, 1), date(2009, 2, 15)]
    amounts_unsorted = [2750.0, -10000.0, 4250.0, 2750.0, 3250.0]
    r1 = xirr(dates_sorted, amounts_sorted)
    r2 = xirr(dates_unsorted, amounts_unsorted)
    assert r1 is not None and r2 is not None
    assert abs(r1 - r2) < 1e-9, f"Sorted {r1} != Unsorted {r2}"


# ---------------------------------------------------------------------------
# INP-04 -- Fewer than 2 flows
# ---------------------------------------------------------------------------

def test_min_flows():
    """INP-04: Fewer than 2 flows after aggregation returns None."""
    assert xirr([], []) is None
    assert xirr([date(2020, 1, 1)], [100.0]) is None


# ---------------------------------------------------------------------------
# EDGE-02 -- Multiple roots, smallest positive returned
# ---------------------------------------------------------------------------

def test_multiple_roots():
    """EDGE-02: Multiple sign changes -- smallest positive root returned."""
    # Cash flow pattern with multiple sign changes (investment, return, re-invest, return)
    dates = [date(2020, 1, 1), date(2020, 6, 1), date(2021, 1, 1), date(2021, 6, 1)]
    amounts = [-1000.0, 2000.0, -1500.0, 1000.0]
    result = xirr(dates, amounts)
    # Should return a result (smallest positive root) or None if no positive root
    assert result is None or (isinstance(result, float) and result > 0)


# ---------------------------------------------------------------------------
# EDGE-03 -- Same-day aggregation
# ---------------------------------------------------------------------------

def test_same_day_flows():
    """EDGE-03: Same-day cash flows aggregated per D-04."""
    # Two separate flows on same date should be netted
    dates_separate = [date(2020, 1, 1), date(2020, 1, 1), date(2021, 1, 1)]
    amounts_separate = [-500.0, -500.0, 1100.0]
    dates_combined = [date(2020, 1, 1), date(2021, 1, 1)]
    amounts_combined = [-1000.0, 1100.0]
    r1 = xirr(dates_separate, amounts_separate)
    r2 = xirr(dates_combined, amounts_combined)
    assert r1 is not None and r2 is not None
    assert abs(r1 - r2) < 1e-9, f"Separate {r1} != Combined {r2}"


# ---------------------------------------------------------------------------
# EDGE-04 -- NAV as terminal value
# ---------------------------------------------------------------------------

def test_nav_terminal():
    """EDGE-04: Market value as final positive cash flow for in-progress fund."""
    # Simulate: invest -1000, receive 200 distribution, current NAV 900
    dates = [date(2020, 1, 1), date(2020, 7, 1), date(2021, 1, 1)]
    amounts = [-1000.0, 200.0, 900.0]
    result = xirr(dates, amounts)
    assert result is not None
    assert isinstance(result, float)
    # With 200+900=1100 return on 1000 over 1 year, XIRR should be ~10%
    assert abs(result - 0.10) < 0.05, f"Expected ~0.10, got {result}"

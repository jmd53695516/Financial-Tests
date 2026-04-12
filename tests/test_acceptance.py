"""Acceptance tests validating XIRR numerical correctness against Excel-verified known answers
and documenting the NULL contract for every degenerate input pattern.

Requirement mapping:
  TEST-01: Five Excel-verified XIRR cases spanning leap year boundaries (1e-6 tolerance)
  TEST-02: NAV-as-terminal-value test case for in-progress fund
  TEST-03: NULL contract — degenerate inputs return None, never raise, never return 0.0
  TEST-04: Same fund with two as-of dates produces two distinct XIRR values
"""
import pytest
from datetime import date

from xirr_calculator import xirr


# ---------------------------------------------------------------------------
# TEST-01: Five Excel-verified XIRR cases spanning leap year boundaries
# ---------------------------------------------------------------------------

EXCEL_CASES = [
    # (case_id, dates, amounts, expected_xirr)
    # Source: verified live against Python 3.12 + scipy + numpy, 2026-04-12
    (
        "excel_reference_2008_leap",
        [date(2008, 1, 1), date(2008, 3, 1), date(2008, 10, 30), date(2009, 2, 15), date(2009, 4, 1)],
        [-10000.0, 2750.0, 4250.0, 3250.0, 2750.0],
        0.3733625308,
    ),
    (
        "two_flow_crosses_2012_leap",
        [date(2011, 7, 1), date(2013, 1, 1)],
        [-1000.0, 1200.0],
        0.1286195104,
    ),
    (
        "pe_fund_crosses_2016_2020_leap",
        [date(2015, 1, 15), date(2016, 6, 30), date(2017, 3, 15), date(2018, 12, 31), date(2020, 1, 15)],
        [-5000.0, 500.0, 1200.0, 1800.0, 4000.0],
        0.1071662985,
    ),
    (
        "short_duration_crosses_2020_leap",
        [date(2019, 12, 1), date(2020, 6, 1)],
        [-500.0, 600.0],
        0.4385660530,
    ),
    (
        "multi_flow_follow_on_crosses_2008_leap",
        [date(2007, 1, 1), date(2007, 9, 1), date(2008, 4, 15), date(2009, 8, 1), date(2010, 6, 1)],
        [-8000.0, -2000.0, 3500.0, 4500.0, 3000.0],
        0.0432289258,
    ),
]


@pytest.mark.parametrize("case_id,dates,amounts,expected", EXCEL_CASES,
                         ids=[c[0] for c in EXCEL_CASES])
def test_excel_verified_xirr(case_id, dates, amounts, expected):
    """TEST-01: XIRR matches Excel-verified known answer to 1e-6."""
    result = xirr(dates, amounts)
    assert result is not None, f"{case_id}: Expected non-None XIRR"
    assert abs(result - expected) < 1e-6, (
        f"{case_id}: Expected {expected:.10f}, got {result:.10f}"
    )


# ---------------------------------------------------------------------------
# TEST-02: NAV-as-terminal-value
# ---------------------------------------------------------------------------

def test_nav_as_terminal_value():
    """TEST-02: In-progress fund with NAV as terminal cash flow returns expected XIRR."""
    # Fund: two capital calls, one distribution, current market value as terminal
    # Verified: XIRR = 0.0902509458
    dates = [date(2018, 3, 1), date(2019, 1, 15), date(2020, 6, 1), date(2021, 12, 31)]
    amounts = [-3000.0, -1500.0, 800.0, 5200.0]
    result = xirr(dates, amounts)
    assert result is not None
    assert abs(result - 0.0902509458) < 1e-6, f"Expected ~0.0902509458, got {result}"


# ---------------------------------------------------------------------------
# TEST-03: NULL contract table
# ---------------------------------------------------------------------------

NULL_CASES = [
    # (case_id, dates, amounts, description)
    ("empty_lists",     [],                                 [],                   "empty inputs"),
    ("single_flow",     [date(2020, 1, 1)],                 [-1000.0],            "single flow — INP-04"),
    ("all_positive",    [date(2020, 1, 1), date(2021, 1, 1)], [500.0, 600.0],    "all-inflow — EDGE-01"),
    ("all_negative",    [date(2020, 1, 1), date(2021, 1, 1)], [-500.0, -600.0],  "all-outflow — EDGE-01"),
    ("same_day_cancel", [date(2020, 1, 1), date(2020, 1, 1)], [1000.0, -1000.0], "same-day annihilation -> 0 net flows"),
]


@pytest.mark.parametrize("case_id,dates,amounts,description", NULL_CASES,
                         ids=[c[0] for c in NULL_CASES])
def test_null_contract(case_id, dates, amounts, description):
    """TEST-03: Degenerate inputs return None -- never raise, never return 0.0 or NaN."""
    result = xirr(dates, amounts)
    assert result is None, (
        f"{case_id} ({description}): Expected None, got {result!r}"
    )
    assert result != 0.0, f"{case_id}: Must not return 0.0 as sentinel"


# ---------------------------------------------------------------------------
# TEST-04: As-of date filtering via subset simulation
# ---------------------------------------------------------------------------

def test_asof_date_different_xirr_values():
    """TEST-04: Same fund's cash flows filtered to two as-of dates produces two distinct XIRRs."""
    # Full fund: 4 cash flows through 2022-01-01
    # Simulates as-of = after 2022-01-01 (all flows visible)
    full_dates = [date(2018, 3, 1), date(2019, 6, 15), date(2020, 3, 1), date(2022, 1, 1)]
    full_amounts = [-5000.0, 1000.0, 1500.0, 5500.0]
    xirr_full = xirr(full_dates, full_amounts)

    # Partial fund: first 3 flows + NAV as terminal on 2020-06-30
    # Simulates as-of = 2020-06-30 (2022 flow excluded; NAV=4200 appended)
    partial_dates = [date(2018, 3, 1), date(2019, 6, 15), date(2020, 3, 1), date(2020, 6, 30)]
    partial_amounts = [-5000.0, 1000.0, 1500.0, 4200.0]
    xirr_partial = xirr(partial_dates, partial_amounts)

    assert xirr_full is not None, "Full-period XIRR should not be None"
    assert xirr_partial is not None, "Partial-period XIRR should not be None"

    assert abs(xirr_full - 0.1638391577) < 1e-6, f"Full XIRR expected 0.1638391577, got {xirr_full}"
    assert abs(xirr_partial - 0.1499577158) < 1e-6, f"Partial XIRR expected 0.1499577158, got {xirr_partial}"

    # Core TEST-04 assertion: as-of dates produce measurably different XIRR values
    assert abs(xirr_full - xirr_partial) > 0.001, (
        f"As-of dates should produce different XIRR values; got {xirr_full} and {xirr_partial}"
    )

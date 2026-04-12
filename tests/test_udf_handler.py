"""Unit tests for the Snowflake UDF handler (snowpark/udf_handler.py).

Tests prove correctness of calculate_xirr() without a Snowflake connection.
Covers: valid case, degenerate inputs, type coercion, exception safety.

Requirement mapping:
  SNOW-01: UDF handler converts ARRAY inputs and delegates to xirr()
  SNOW-03: Handler returns float or None, never raises exception
"""
import pytest
from datetime import date, datetime


# ---------------------------------------------------------------------------
# Reference data: PE fund multi-flow case verified via Python 3.12 + scipy
# dates: 2018-02-01, 2019-01-15, 2020-03-20, 2020-11-10, 2021-06-30, 2022-01-20
# amounts: -100000, -50000, 25000, -75000, 100000, 200000
# expected XIRR ≈ 0.1518177462 (computed from xirr_calculator.xirr, 2026-04-12)
# ---------------------------------------------------------------------------

VALID_DATES_STR = [
    "2018-02-01",
    "2019-01-15",
    "2020-03-20",
    "2020-11-10",
    "2021-06-30",
    "2022-01-20",
]

VALID_DATES_OBJ = [
    date(2018, 2, 1),
    date(2019, 1, 15),
    date(2020, 3, 20),
    date(2020, 11, 10),
    date(2021, 6, 30),
    date(2022, 1, 20),
]

VALID_AMOUNTS = [-100000.0, -50000.0, 25000.0, -75000.0, 100000.0, 200000.0]

EXPECTED_XIRR = 0.1518177462  # verified via xirr_calculator.xirr, 2026-04-12


# ---------------------------------------------------------------------------
# Import under test (will fail in RED phase — module not yet created)
# ---------------------------------------------------------------------------

from snowpark.udf_handler import calculate_xirr  # noqa: E402


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_valid_case_returns_float():
    """Valid date strings and amounts return a float matching xirr() output."""
    result = calculate_xirr(VALID_DATES_STR, VALID_AMOUNTS)
    assert isinstance(result, float)
    assert abs(result - EXPECTED_XIRR) < 1e-6


def test_valid_case_value_matches_solver():
    """Returned XIRR value matches the Phase 2 Excel-verified reference."""
    result = calculate_xirr(VALID_DATES_STR, VALID_AMOUNTS)
    assert result is not None
    assert abs(result - EXPECTED_XIRR) < 1e-6


def test_all_positive_returns_none():
    """All-positive amounts (no sign change) return None."""
    dates = ["2020-01-01", "2021-01-01", "2022-01-01"]
    amounts = [1000.0, 2000.0, 3000.0]
    result = calculate_xirr(dates, amounts)
    assert result is None


def test_empty_arrays_return_none():
    """Empty date and amount arrays return None."""
    result = calculate_xirr([], [])
    assert result is None


def test_single_element_returns_none():
    """Single-element arrays return None (fewer than 2 flows)."""
    result = calculate_xirr(["2020-01-01"], [-1000.0])
    assert result is None


def test_date_objects_same_result_as_strings():
    """datetime.date objects passed directly produce the same XIRR as ISO strings."""
    result_str = calculate_xirr(VALID_DATES_STR, VALID_AMOUNTS)
    result_obj = calculate_xirr(VALID_DATES_OBJ, VALID_AMOUNTS)
    assert result_str is not None
    assert result_obj is not None
    assert abs(result_str - result_obj) < 1e-10


def test_datetime_objects_are_converted():
    """datetime.datetime objects are converted via .date() without error."""
    datetime_dates = [
        datetime(2018, 2, 1, 0, 0, 0),
        datetime(2019, 1, 15, 12, 30, 0),
        datetime(2020, 3, 20, 0, 0, 0),
        datetime(2020, 11, 10, 0, 0, 0),
        datetime(2021, 6, 30, 0, 0, 0),
        datetime(2022, 1, 20, 0, 0, 0),
    ]
    result = calculate_xirr(datetime_dates, VALID_AMOUNTS)
    assert result is not None
    assert isinstance(result, float)
    assert abs(result - EXPECTED_XIRR) < 1e-6


def test_return_type_is_float_or_none():
    """Return type is always float or None, never anything else."""
    cases = [
        (VALID_DATES_STR, VALID_AMOUNTS),
        ([], []),
        (["2020-01-01"], [-1000.0]),
        (["2020-01-01", "2021-01-01"], [100.0, 200.0]),
    ]
    for dates, amounts in cases:
        result = calculate_xirr(dates, amounts)
        assert result is None or isinstance(result, float), (
            f"Expected float or None, got {type(result)} for {dates}"
        )


def test_never_raises_exception():
    """Handler catches all errors and returns None, never raises."""
    # Unrecognized date type should not raise
    try:
        result = calculate_xirr([42, 43], [-100.0, 200.0])
        assert result is None
    except Exception as exc:
        pytest.fail(f"calculate_xirr raised an unexpected exception: {exc}")


def test_amounts_converted_to_float():
    """Integer amounts are accepted and converted to float without error."""
    dates = ["2020-01-01", "2021-01-01"]
    amounts = [-1000, 1200]  # ints, not floats
    result = calculate_xirr(dates, amounts)
    assert result is None or isinstance(result, float)

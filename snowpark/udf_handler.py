"""Snowflake Python UDF handler for CALCULATE_XIRR(dates ARRAY, amounts ARRAY).

This module is the bridge between Snowflake's ARRAY inputs and the XIRR solver
from Phase 1. It converts date strings and float arrays to Python types, delegates
to the validated xirr() function, and returns float or None (which Snowflake maps
to SQL NULL).

Per D-06 in 03-CONTEXT.md: UDF signature is CALCULATE_XIRR(dates ARRAY, amounts ARRAY)
returning FLOAT. The UDF is a pure calculator — data access and aggregation happen in
the calling SQL layer.

Security (T-03-01, T-03-03): Each date element type is checked before parsing;
unrecognized types return None. All exceptions are caught and mapped to None so
no stack traces leak to the SQL caller.
"""

from datetime import date, datetime

from xirr_calculator import xirr


def calculate_xirr(dates_array, amounts_array):
    """Snowflake Python UDF handler for CALCULATE_XIRR(dates ARRAY, amounts ARRAY).

    Converts Snowflake ARRAY inputs to Python lists and delegates to the
    validated xirr() solver from Phase 1. Per D-06 in CONTEXT.md.

    Args:
        dates_array: List/array of date values (ISO strings "YYYY-MM-DD" or
                     datetime.date / datetime.datetime objects).
        amounts_array: List/array of float amounts (signed cash flows, already
                       aggregated by calling SQL).

    Returns:
        float: XIRR rate as decimal (e.g. 0.15 for 15%), or None for no-solution
               (maps to SQL NULL). Never raises — all errors return None.
    """
    try:
        # Guard: empty inputs -> None (T-03-01: validate before processing)
        if not dates_array or not amounts_array:
            return None

        # Convert dates: handle both ISO strings and datetime.date/datetime objects
        # T-03-01: validate each element type; return None for unrecognized types
        parsed_dates = []
        for d in dates_array:
            if isinstance(d, str):
                parsed_dates.append(date.fromisoformat(d))
            elif isinstance(d, datetime):
                # datetime is a subclass of date — check datetime FIRST
                parsed_dates.append(d.date())
            elif isinstance(d, date):
                parsed_dates.append(d)
            else:
                # Unrecognized date type -> NULL (T-03-01)
                return None

        # Convert amounts to float (accepts int or numeric strings from Snowflake)
        parsed_amounts = [float(a) for a in amounts_array]

        # Delegate to the validated Phase 1 solver
        result = xirr(parsed_dates, parsed_amounts)
        return float(result) if result is not None else None

    except Exception:
        # T-03-03: no stack traces leak to SQL caller — all exceptions return None
        return None

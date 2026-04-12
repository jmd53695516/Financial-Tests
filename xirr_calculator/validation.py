from collections import defaultdict
from datetime import date

import numpy as np


def aggregate_same_day(
    dates: list[date], amounts: list[float]
) -> tuple[list[date], list[float]]:
    """Net multiple cash flows on the same date into a single entry, sorted by date.

    Per D-04: Uses defaultdict(float) to sum amounts sharing the same date.
    Per INP-03: Returns entries sorted by date.

    Args:
        dates: List of cash flow dates.
        amounts: List of cash flow amounts corresponding to each date.

    Returns:
        A tuple of (sorted_dates, sorted_amounts) with same-day flows aggregated.
    """
    if not dates:
        return [], []

    agg: dict[date, float] = defaultdict(float)
    for d, a in zip(dates, amounts):
        agg[d] += a

    sorted_pairs = sorted(agg.items())  # sort by date (INP-03)
    agg_dates, agg_amounts = zip(*sorted_pairs)
    return list(agg_dates), list(agg_amounts)


def validate_inputs(
    dates: list[date], amounts: list[float]
) -> tuple[list[date], list[float]] | None:
    """Validate and aggregate cash flow inputs.

    Performs same-day aggregation first, then applies all input guards:
    - Per INP-04: Returns None if fewer than 2 flows after aggregation.
    - Per NUM-03 / EDGE-01: Returns None if no sign change (all-positive or all-negative).

    Args:
        dates: List of cash flow dates.
        amounts: List of cash flow amounts corresponding to each date.

    Returns:
        (agg_dates, agg_amounts) tuple if inputs are valid, None otherwise.
    """
    agg_dates, agg_amounts = aggregate_same_day(dates, amounts)

    # INP-04: Minimum 2 cash flows after aggregation
    if len(agg_dates) < 2:
        return None

    # NUM-03 / EDGE-01: Must have both positive and negative cash flows
    arr = np.array(agg_amounts, dtype=float)
    if not (np.any(arr > 0) and np.any(arr < 0)):
        return None

    return agg_dates, agg_amounts

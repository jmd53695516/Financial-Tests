-- =============================================================================
-- Reference SQL: Full XIRR pipeline for a single fund
-- Demonstrates: join, filter, aggregate, NAV append, UDF call
-- Substitute :fund_id and :as_of_date with actual values
-- =============================================================================

-- Per D-01/D-02/D-03: Join TRANSACTIONS to HIERARCHY on transaction_type_id
-- Per D-04/D-09: Filter by fund_id and gl_date <= as_of_date
-- Per D-05/D-13: Aggregate by effective_date with SUM(amount * weight)
-- Per D-06/D-11/D-14: Separate IRR (hierarchy_id=121) and NAV (hierarchy_id=97)
-- Per D-12: NAV assigned as_of_date as its effective_date

WITH irr_flows AS (
    -- IRR cash flows: hierarchy_id = 121 per D-04
    SELECT
        t.effective_date,
        SUM(t.amount * h.weight) AS signed_amount
    FROM TRANSACTIONS t
    JOIN HIERARCHY h
        ON t.transaction_type_id = h.transaction_type_id
    WHERE t.fund_id = :fund_id              -- D-01
      AND t.gl_date <= :as_of_date          -- D-09: inclusive as-of filter
      AND h.hierarchy_id = 121              -- D-04: IRR cash flows
    GROUP BY t.effective_date               -- D-13: one signed amount per date
),

nav_terminal AS (
    -- NAV/market value: hierarchy_id = 97 per D-04
    -- Per D-11: SUM of weighted rows (NAV may span multiple rows)
    -- Per D-12: assigned as_of_date as effective_date
    SELECT
        :as_of_date AS effective_date,
        SUM(t.amount * h.weight) AS signed_amount
    FROM TRANSACTIONS t
    JOIN HIERARCHY h
        ON t.transaction_type_id = h.transaction_type_id
    WHERE t.fund_id = :fund_id
      AND t.gl_date <= :as_of_date          -- D-09
      AND h.hierarchy_id = 97               -- D-04: NAV rows
    HAVING SUM(t.amount * h.weight) IS NOT NULL
       AND SUM(t.amount * h.weight) != 0    -- Skip zero/null NAV
),

combined AS (
    -- Per D-14: IRR and NAV combined before passing to UDF
    SELECT effective_date, signed_amount FROM irr_flows
    UNION ALL
    SELECT effective_date, signed_amount FROM nav_terminal
)

-- Per D-06: Call CALCULATE_XIRR with date and amount arrays
SELECT CALCULATE_XIRR(
    ARRAY_AGG(effective_date::VARCHAR ORDER BY effective_date),
    ARRAY_AGG(signed_amount ORDER BY effective_date)
) AS xirr_result
FROM combined;

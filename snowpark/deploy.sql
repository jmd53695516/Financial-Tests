-- =============================================================================
-- CALCULATE_XIRR: Python UDF for computing XIRR from pre-aggregated cash flows
-- Deployed per D-07: CREATE OR REPLACE FUNCTION (Python UDF)
-- =============================================================================

-- Step 1: Stage the xirr_calculator package
-- Build zip first: python -m zipfile -c xirr_calculator.zip xirr_calculator/
-- Then upload:
-- PUT file://xirr_calculator.zip @MY_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Step 2: Stage the UDF handler
-- PUT file://snowpark/udf_handler.py @MY_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Step 3: Create the UDF
CREATE OR REPLACE FUNCTION CALCULATE_XIRR(dates ARRAY, amounts ARRAY)
  RETURNS FLOAT
  LANGUAGE PYTHON
  RUNTIME_VERSION = '3.11'
  PACKAGES = ('scipy', 'numpy')
  IMPORTS = ('@MY_STAGE/xirr_calculator.zip', '@MY_STAGE/udf_handler.py')
  HANDLER = 'udf_handler.calculate_xirr'
AS
$$
# Handler is in the staged udf_handler.py file.
# Snowflake loads it from IMPORTS at runtime.
$$;

-- Verify deployment:
-- SELECT CALCULATE_XIRR(
--   ARRAY_CONSTRUCT('2020-01-01', '2021-01-01'),
--   ARRAY_CONSTRUCT(-100000.0, 115000.0)
-- );
-- Expected: ~0.15 (15% return over 1 year)

-- =============================================================================
-- Version pinning (recommended for production deployments)
-- =============================================================================

-- To find exact available versions for pinning:
-- SELECT package_name, version
-- FROM information_schema.packages
-- WHERE language = 'python'
--   AND package_name IN ('scipy', 'numpy')
-- ORDER BY package_name, version DESC;
--
-- Then update PACKAGES clause: PACKAGES = ('scipy==1.X.Y', 'numpy==1.X.Y')

-- HELIOS cohort flow table: patients left after each exclusion step (docs/protocol.md, section 2).
--
-- Input: the view `long` over data/processed/helios_long.parquet
--        (one row per patient per timestamp, built by src/cohort.py).
-- The age limit (18) and early window (6 h) must match MIN_AGE and LANDMARKS[0] in
-- src/config.py; tests/test_cohort.py checks that this query and the pandas version agree.

WITH patients AS (
    SELECT
        RecordID,
        any_value(Age) AS age,
        any_value("out-In-hospital_death") AS death,
        -- True if any vital sign or lab was recorded in the first 6 hours.
        bool_or(
            hours <= 6
            AND COALESCE(
                "GCS", "HR", "NIDiasABP", "NIMAP", "NISysABP", "DiasABP", "MAP", "SysABP",
                "RespRate", "Temp", "Urine", "Weight_ts", "FiO2", "MechVent", "SaO2",
                "HCT", "BUN", "Creatinine", "Glucose", "HCO3", "Mg", "Platelets", "K", "Na",
                "WBC", "pH", "PaCO2", "PaO2", "Albumin", "ALP", "ALT", "AST", "Bilirubin",
                "Lactate", "Cholesterol", "TroponinI", "TroponinT"
            ) IS NOT NULL
        ) AS has_early_data
    FROM long
    GROUP BY RecordID
),

steps AS (
    SELECT 1 AS step, 'All ICU stays (sets a, b, c)' AS description, count(*) AS n
    FROM patients
    UNION ALL
    SELECT 2, 'Outcome known', count(*) FILTER (WHERE death IS NOT NULL)
    FROM patients
    UNION ALL
    SELECT 3, 'Age known and >= 18', count(*) FILTER (WHERE death IS NOT NULL AND age >= 18)
    FROM patients
    UNION ALL
    SELECT
        4,
        'At least one measurement in hours 0-6',
        count(*) FILTER (WHERE death IS NOT NULL AND age >= 18 AND has_early_data)
    FROM patients
)

SELECT
    step,
    description,
    n AS n_remaining,
    coalesce(lag(n) OVER (ORDER BY step) - n, 0) AS n_excluded
FROM steps
ORDER BY step;

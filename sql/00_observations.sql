-- Tidy view of every measurement: one row per patient, time and variable (NULLs dropped).
-- Input: the view `long` over data/processed/helios_long.parquet.
-- Used by 02_first_values.sql and 03_windows.sql; src/sql_views.py creates it on connect.

CREATE OR REPLACE VIEW observations AS
UNPIVOT (
    SELECT * EXCLUDE (
        "set", "time", Age, Gender, Height, ICUType, Weight,
        "out-SAPS-I", "out-SOFA", "out-Length_of_stay", "out-Survival", "out-In-hospital_death"
    )
    FROM long
)
ON COLUMNS(* EXCLUDE (RecordID, hours))
INTO NAME variable VALUE value;

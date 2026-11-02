-- M1 admission snapshot: the first value of each variable recorded in hours 0-2.
-- One row per patient and variable; a variable not measured in hours 0-2 has no row.
-- The 2-hour limit must match FIRST_VALUE_HOURS in src/config.py
-- (tests/test_sql_views.py checks this query against src/eda.first_values).

SELECT
    RecordID,
    variable,
    arg_min(value, hours) AS first_value,
    min(hours) AS first_hours
FROM observations
WHERE hours <= 2
GROUP BY RecordID, variable
ORDER BY RecordID, variable;

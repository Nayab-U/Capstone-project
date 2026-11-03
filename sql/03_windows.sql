-- Window summaries at each landmark (6, 12 and 24 h): everything recorded at or before hour T.
-- One row per landmark, patient and variable. No row uses data after its landmark.
-- The landmarks must match LANDMARKS in src/config.py
-- (tests/test_sql_views.py checks this query against the pandas feature engine).

WITH landmarks(landmark) AS (VALUES (6), (12), (24))

SELECT
    l.landmark,
    o.RecordID,
    o.variable,
    count(*) AS n_measurements,
    arg_min(o.value, o.hours) AS first_value,
    arg_max(o.value, o.hours) AS last_value,
    l.landmark - max(o.hours) AS hours_since_last,
    min(o.value) AS min_value,
    max(o.value) AS max_value,
    avg(o.value) AS mean_value,
    stddev_samp(o.value) AS sd_value
FROM observations AS o
JOIN landmarks AS l ON o.hours <= l.landmark
GROUP BY l.landmark, o.RecordID, o.variable
ORDER BY l.landmark, o.RecordID, o.variable;

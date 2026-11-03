# HELIOS feature definitions

Built by `src/feature_engine.py` (`uv run python -m src.feature_engine`), one table per landmark in
`data/processed/features/features_<T>h.parquet`, one row per patient in the cohort.

**The landmark rule:** every feature for landmark T (6, 12 or 24 h) uses only measurements recorded
at or before hour T. `tests/test_feature_engine.py` checks this by scrambling, and then deleting, all
data after hour T and asserting that no feature changes.

Column names are `<variable>__<feature>`, for the 37 time-series variables in
`docs/data_dictionary.md`. "Window" below means hours 0 to T.

## Families and models

| Family | Columns | In models | Count |
|---|---|---|---:|
| Static | `Age`, `Gender`, `Height`, `Weight`, `ICU_Coronary_Care`, `ICU_Cardiac_Surgery_Recovery`, `ICU_Medical`, `ICU_Surgical` | M1, M2, M3 | 8 |
| Admission snapshot | `__admit` | M1, M2, M3 | 37 |
| Latest state | `__last`, `__hours_since_last` | M2, M3 | 74 |
| Trajectory | `__change`, `__pct_change`, `__slope`, `__sd`, `__range`, `__cv`, `__n_turns`, `__min`, `__max`, `__hours_outside` | M3 | 363 |
| Measurement pattern | `__n`, `__mean_gap` | M3 (not M3-nofreq) | 74 |

Totals: **M1 45, M2 119, M3 556, M3-nofreq 482** features.

## Definitions

| Feature | Definition | Missing when |
|---|---|---|
| `__admit` | First value recorded in hours 0-2 (0-4 in the sensitivity check) | not measured in hours 0-2 |
| `__last` | Most recent value at or before hour T | not measured in the window |
| `__hours_since_last` | T minus the time of the most recent value | not measured |
| `__change` | Last value minus first value in the window | not measured |
| `__pct_change` | 100 × change / \|first value\| | not measured, or first value is 0 |
| `__slope` | Least-squares slope of value against time, in units per hour | fewer than 2 time points |
| `__sd` | Standard deviation of the values in the window | fewer than 2 values |
| `__range` | Maximum minus minimum | not measured |
| `__cv` | Coefficient of variation: SD / \|mean\| | fewer than 2 values, or mean is 0 |
| `__n_turns` | Number of switches between rising and falling; equal neighbours are skipped | not measured |
| `__min`, `__max` | Lowest and highest value in the window | not measured |
| `__hours_outside` | Hours spent outside the reference range. Each value holds until the next value of that variable or hour T; time before the first value is not counted. Only for the 30 variables with a reference range (`REFERENCE_RANGES` in `src/config.py`). | not measured |
| `__n` | Number of measurements in the window | never: 0 if not measured |
| `__mean_gap` | Average hours between consecutive measurements | fewer than 2 values |

## How missing values are handled

- **Both algorithms:** a column with fewer than 10 values in the training data is dropped
  (`DropSparseColumns`, learned on training folds only). At 6 h this removes four cholesterol
  columns that exist for a single patient.
- **Gradient boosting:** missing values stay missing; the trees learn which side to send them.
- **Logistic regression:** median imputation plus a 0/1 "was missing" indicator for every column
  with missing values, then standardisation. Both are fitted inside the scikit-learn Pipeline on
  the training folds only.

## Things to know

- `MechVent` is only charted while a patient is ventilated, and always as 1. Its `__last` works as
  a "ventilated by hour T" flag, and its `__n` as "how long ventilation was charted".
- `Urine` values are volumes since the previous measurement, so `Urine__last` is the latest
  output, not a running total.
- M1 uses the same columns at every landmark: its features end at hour 2.
- `__n` and `__mean_gap` describe how often clinicians measured, not the patient's body (guide 3.6).
  M3-nofreq leaves them out, so the two effects can be compared.

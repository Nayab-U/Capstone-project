"""Feature engine tests: a hand-made toy patient, the leakage audit, and agreement with SQL."""

import numpy as np
import pandas as pd
import pytest

from src.config import COHORT_PATH, ID, LABS, LONG_PATH, OUTCOMES, STATIC, VITALS
from src.feature_engine import STATIC_FEATURES, build_feature_table, model_columns
from src.sql_views import run_sql

TIME_VARYING = VITALS + LABS


def toy_patients() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Patient 1: HR 80, 90, 85 at hours 1, 3, 5 and 100 at hour 7; GCS 15 at 0.5 h, 10 at 4 h.
    Patient 2: only HR 70 at hour 2.
    """
    rows = [
        (1, 0.5, np.nan, 15),
        (1, 1.0, 80, np.nan),
        (1, 3.0, 90, np.nan),
        (1, 4.0, np.nan, 10),
        (1, 5.0, 85, np.nan),
        (1, 7.0, 100, np.nan),
        (2, 2.0, 70, np.nan),
    ]
    long = pd.DataFrame(rows, columns=[ID, "hours", "HR", "GCS"])
    for col in STATIC + TIME_VARYING + OUTCOMES:
        if col not in long:
            long[col] = np.nan
    cohort = pd.DataFrame(
        {ID: [1, 2], "Age": [60, 70], "Gender": [1, 0], "Height": [170, np.nan],
         "Weight": [80, 60], "ICUType": [3, 2]}
    )  # fmt: skip
    return long, cohort


def test_hand_calculated_features_at_6h():
    long, cohort = toy_patients()
    f = build_feature_table(long, cohort, landmark=6).loc[1]
    # HR in hours 0-6: 80, 90, 85 at hours 1, 3, 5. Hour 7 is after the landmark.
    assert f["HR__admit"] == 80  # first value in hours 0-2
    assert f["HR__last"] == 85
    assert f["HR__hours_since_last"] == 1
    assert f["HR__n"] == 3
    assert f["HR__mean_gap"] == 2
    assert f["HR__change"] == 5
    assert f["HR__pct_change"] == pytest.approx(6.25)
    assert f["HR__min"] == 80 and f["HR__max"] == 90 and f["HR__range"] == 10
    assert f["HR__sd"] == pytest.approx(5)
    assert f["HR__cv"] == pytest.approx(5 / 85)
    assert f["HR__slope"] == pytest.approx(1.25)  # cov(t, v) / var(t) = 10 / 8
    assert f["HR__n_turns"] == 1  # up (80 -> 90), then down (90 -> 85)
    assert f["HR__hours_outside"] == 0  # all within 60-100
    # GCS 15 until hour 4, then 10 (outside the 15-15 range) until the landmark: 2 hours.
    assert f["GCS__hours_outside"] == 2
    assert f["ICU_Medical"] == 1 and f["ICU_Surgical"] == 0


def test_unmeasured_variable_has_zero_count_and_missing_values():
    long, cohort = toy_patients()
    f = build_feature_table(long, cohort, landmark=6).loc[2]
    assert f["GCS__n"] == 0
    assert np.isnan(f["GCS__last"]) and np.isnan(f["GCS__admit"])
    assert np.isnan(f["HR__slope"]) and np.isnan(f["HR__sd"])  # one value: no trend, no spread


def test_value_after_landmark_changes_nothing():
    long, cohort = toy_patients()
    changed = long.copy()
    changed.loc[changed["hours"] > 6, "HR"] = 999
    pd.testing.assert_frame_equal(
        build_feature_table(long, cohort, 6), build_feature_table(changed, cohort, 6)
    )
    assert build_feature_table(long, cohort, 12).loc[1, "HR__last"] == 100


def test_model_feature_sets_are_nested():
    long, cohort = toy_patients()
    sets = model_columns(list(build_feature_table(long, cohort, 6).columns))
    assert set(STATIC_FEATURES) <= set(sets["M1"])
    assert set(sets["M1"]) < set(sets["M2"]) < set(sets["M3"])
    assert set(sets["M3_nofreq"]) == set(sets["M3"]) - {
        c for c in sets["M3"] if c.endswith(("__n", "__mean_gap"))
    }
    assert not any(c.endswith("__last") for c in sets["M1"])
    assert not any(c.endswith("__slope") for c in sets["M2"])


# ---- Real data: leakage audit and SQL agreement ---------------------------------------------

real_data = pytest.mark.skipif(
    not (LONG_PATH.exists() and COHORT_PATH.exists()),
    reason="run `uv run python -m src.cohort` first",
)


@pytest.fixture(scope="module")
def sample():
    long = pd.read_parquet(LONG_PATH)
    cohort = pd.read_parquet(COHORT_PATH).query("included").head(300)
    return long[long[ID].isin(cohort[ID])], cohort


@real_data
@pytest.mark.parametrize("landmark", [6, 12, 24])
def test_leakage_audit_on_real_patients(sample, landmark):
    """Scramble every measurement after hour T, or delete it: the features must not move."""
    long, cohort = sample
    expected = build_feature_table(long, cohort, landmark)

    scrambled = long.copy()
    after = scrambled["hours"] > landmark
    rng = np.random.default_rng(0)
    scrambled.loc[after, TIME_VARYING] = rng.normal(size=(after.sum(), len(TIME_VARYING)))
    pd.testing.assert_frame_equal(expected, build_feature_table(scrambled, cohort, landmark))
    pd.testing.assert_frame_equal(expected, build_feature_table(long[~after], cohort, landmark))


@real_data
@pytest.mark.parametrize("landmark", [6, 24])
def test_feature_engine_matches_sql_windows(sample, landmark):
    long, cohort = sample
    features = build_feature_table(long, cohort, landmark)
    sql = run_sql("03_windows.sql")
    sql = sql[(sql["landmark"] == landmark) & sql[ID].isin(cohort[ID])]
    pairs = {
        "last": "last_value",
        "n": "n_measurements",
        "min": "min_value",
        "max": "max_value",
        "sd": "sd_value",
        "hours_since_last": "hours_since_last",
    }
    for feat, sql_col in pairs.items():
        cols = [f"{v}__{feat}" for v in TIME_VARYING]
        ours = features[cols].rename(columns=lambda c: c.split("__")[0]).stack().dropna()
        ours = ours[ours != 0] if feat == "n" else ours
        theirs = sql.set_index([ID, "variable"])[sql_col].dropna()
        ours.index.names = [ID, "variable"]
        pd.testing.assert_series_equal(
            ours.sort_index(), theirs.sort_index(), check_names=False, check_dtype=False
        )

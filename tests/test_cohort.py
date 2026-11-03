"""Tests for the HELIOS cohort, the train/test lock and the hour-T window rule.

Run them all with:  uv run pytest   (or: make test)
"""

import numpy as np
import pandas as pd
import pytest

from src.cohort import build_cohort, sql_cohort_flow
from src.config import COHORT_FLOW_PATH, COHORT_PATH, ID, LABS, LONG_PATH, OUTCOMES, STATIC, VITALS
from src.eda import first_values, last_values, measurement_counts, trajectory_bands


def toy_long() -> pd.DataFrame:
    """Six hand-made patients, one per rule.

    1 adult, data at hour 1, survived, stayed 30 days  -> included, train, prolonged stay
    2 adult, data at hour 1, died                      -> included, train
    3 aged 16                                          -> excluded by age
    4 adult, first data at hour 10                     -> excluded, no data in hours 0-6
    5 adult, data at hour 1, survived, stayed 3 days   -> included, test (set c)
    6 adult, data at hour 2, survived, stayed 4 days   -> included, train
    """
    rows = [
        # set, id, hours, age, HR, LOS, death
        ("a", 1, 0.0, 60, np.nan, 30, 0),
        ("a", 1, 1.0, 60, 80, 30, 0),
        ("a", 1, 30.0, 60, 90, 30, 0),
        ("b", 2, 1.0, 70, 120, 5, 1),
        ("b", 2, 20.0, 70, 130, 5, 1),
        ("a", 3, 1.0, 16, 100, 4, 0),
        ("b", 4, 10.0, 50, 70, 4, 0),
        ("c", 5, 1.0, 40, 75, 3, 0),
        ("a", 6, 2.0, 45, 85, 4, 0),
    ]
    df = pd.DataFrame(rows, columns=["set", ID, "hours", "Age", "HR", "out-Length_of_stay", "y"])
    df["out-In-hospital_death"] = df.pop("y")
    for col in STATIC + VITALS + LABS + OUTCOMES:
        if col not in df:
            df[col] = np.nan
    return df


def test_exclusion_rules_on_toy_patients():
    patients, flow, _ = build_cohort(toy_long())
    included = set(patients.loc[patients["included"], ID])
    assert included == {1, 2, 5, 6}
    assert flow["n_remaining"].tolist() == [6, 6, 5, 4]
    assert flow["n_excluded"].tolist() == [0, 0, 1, 1]


def test_set_c_is_the_test_set_and_no_patient_is_in_both():
    patients, _, _ = build_cohort(toy_long())
    split = patients.set_index(ID)["split"]
    assert split[5] == "test"
    assert split[[1, 2, 3, 4, 6]].eq("train").all()
    assert patients[ID].is_unique


def test_prolonged_stay_only_defined_for_survivors():
    patients, _, threshold = build_cohort(toy_long())
    patients = patients.set_index(ID)
    # Training survivors stayed 30 and 4 days; set c (patient 5) must not shift the threshold.
    assert threshold == pytest.approx(4 + 0.75 * (30 - 4))
    assert np.isnan(patients.loc[2, "prolonged_stay"])  # died
    assert patients.loc[1, "prolonged_stay"] == 1
    assert patients.loc[5, "prolonged_stay"] == 0
    assert patients.loc[6, "prolonged_stay"] == 0


def test_seven_day_outcomes():
    long = toy_long()
    long["out-Survival"] = long[ID].map({1: np.nan, 2: 4, 3: np.nan, 4: np.nan, 5: 0, 6: np.nan})
    patients, _, _ = build_cohort(long)
    patients = patients.set_index(ID)
    assert patients.loc[2, "death_7d"] == 1  # died on day 4
    assert patients.loc[5, "death_7d"] == 0  # survival 0 is a recording error
    assert patients.loc[1, "stay_over_7d"] == 1  # survivor, 30 days
    assert patients.loc[6, "stay_over_7d"] == 0  # survivor, 4 days
    assert np.isnan(patients.loc[2, "stay_over_7d"])  # died


def test_windows_never_use_data_after_hour_t():
    long = toy_long()
    # Patient 1 has HR 80 at hour 1 and HR 90 at hour 30: at hour 24 only the first exists.
    assert last_values(long, 24).loc[1, "HR"] == 80
    assert first_values(long, 2).loc[1, "HR"] == 80
    assert measurement_counts(long, 6).loc[4, "HR"] == 0
    assert measurement_counts(long, 24).loc[1, "HR"] == 1
    outcome = long.groupby(ID)["out-In-hospital_death"].first()
    bands = trajectory_bands(long, outcome, ["HR"], max_hours=24)
    assert bands["hour_start"].max() < 24
    assert 90 not in bands["median"].tolist()


@pytest.mark.skipif(not LONG_PATH.exists(), reason="run `uv run python -m src.cohort` first")
def test_sql_and_pandas_cohort_flow_agree():
    pandas_flow = pd.read_csv(COHORT_FLOW_PATH)
    sql_flow = sql_cohort_flow(LONG_PATH)
    assert sql_flow["n_remaining"].tolist() == pandas_flow["n_remaining"].tolist()
    assert sql_flow["n_excluded"].tolist() == pandas_flow["n_excluded"].tolist()


@pytest.mark.skipif(not COHORT_PATH.exists(), reason="run `uv run python -m src.cohort` first")
def test_real_cohort_split_is_sets_ab_vs_c():
    cohort = pd.read_parquet(COHORT_PATH).query("included")
    assert cohort[ID].is_unique
    assert set(cohort.loc[cohort["split"] == "test", "set"]) == {"c"}
    assert set(cohort.loc[cohort["split"] == "train", "set"]) == {"a", "b"}

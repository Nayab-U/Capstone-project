"""Build the HELIOS cohort: who is in the study, why others are out, and the locked test set.

Outputs (in data/processed/):
    helios_long.parquet     cleaned long table, one row per patient per timestamp, all 12,000 stays
    helios_cohort.parquet   one row per patient: descriptors, outcomes, exclusion reason, split
    helios_cohort_flow.csv  number of patients left after each exclusion step

Both tables are checked with the pandera schemas in src/validate.py before they are saved.
The flow table is built twice, in pandas and in DuckDB SQL (sql/01_cohort.sql), and the two
must agree; tests/test_cohort.py checks this.

Run it with:  uv run python -m src.cohort
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    COHORT_FLOW_PATH,
    COHORT_PATH,
    DEATH_7D,
    FIRST_VALUE_HOURS,
    ID,
    LABS,
    LANDMARKS,
    LONG_PATH,
    MIN_AGE,
    OUTCOMES,
    PROCESSED_DIR,
    PROLONGED_STAY_QUANTILE,
    SECONDARY_TARGET,
    STATIC,
    STAY_7D,
    TARGET,
    TEST_SETS,
    TRAIN_SETS,
    VITALS,
)
from src.preprocess import clean, load_raw
from src.sql_views import run_sql
from src.validate import validate_cohort, validate_long

logger = logging.getLogger(__name__)

TIME_VARYING = VITALS + LABS
LOS = "out-Length_of_stay"
EARLY_HOURS = LANDMARKS[0]

# Exclusion steps in the order they are applied. Each step keeps the rows where the test is True.
STEPS = [
    ("All ICU stays (sets a, b, c)", lambda p: pd.Series(True, index=p.index)),
    ("Outcome known", lambda p: p[TARGET].notna()),
    (f"Age known and >= {MIN_AGE}", lambda p: p["Age"] >= MIN_AGE),
    (f"At least one measurement in hours 0-{EARLY_HOURS}", lambda p: p["has_early_data"]),
]


def patient_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per patient with descriptors, outcomes and when the first measurement was taken."""
    g = df.groupby(ID)
    patients = g[["set"] + STATIC + OUTCOMES].first()
    measured = df[TIME_VARYING].notna().any(axis=1)
    patients["first_obs_hours"] = df[measured].groupby(ID)["hours"].min()
    patients["has_early_data"] = patients["first_obs_hours"] <= EARLY_HOURS
    patients["has_first_value"] = patients["first_obs_hours"] <= FIRST_VALUE_HOURS
    return patients.reset_index()


def apply_exclusions(patients: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply the exclusion steps in order.

    Returns the patient table with an `excluded_by` column (empty for included patients) and
    the cohort flow table.
    """
    patients = patients.copy()
    patients["excluded_by"] = ""
    remaining = pd.Series(True, index=patients.index)
    rows = []
    for step, (description, keep) in enumerate(STEPS, start=1):
        dropped = remaining & ~keep(patients).fillna(False).astype(bool)
        patients.loc[dropped, "excluded_by"] = description
        remaining &= ~dropped
        rows.append(
            {
                "step": step,
                "description": description,
                "n_remaining": int(remaining.sum()),
                "n_excluded": int(dropped.sum()),
            }
        )
    patients["included"] = remaining
    return patients, pd.DataFrame(rows)


def add_split(patients: pd.DataFrame) -> pd.DataFrame:
    """Label each patient `train` (sets a + b) or `test` (set c)."""
    patients = patients.copy()
    patients["split"] = np.select(
        [patients["set"].isin(TRAIN_SETS), patients["set"].isin(TEST_SETS)], ["train", "test"], ""
    )
    return patients


def prolonged_stay_threshold(patients: pd.DataFrame) -> float:
    """Length of stay (days) that counts as prolonged.

    Fixed on training survivors of the cohort only, so the test set does not influence it.
    """
    pool = patients[patients["included"] & (patients["split"] == "train") & (patients[TARGET] == 0)]
    return float(pool[LOS].quantile(PROLONGED_STAY_QUANTILE))


def add_prolonged_stay(patients: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Secondary outcome: 1 if a survivor stayed longer than `threshold` days, else 0.

    Missing (NaN) for patients who died, since death competes with a long stay, and for
    survivors with an unknown length of stay.
    """
    patients = patients.copy()
    eligible = (patients[TARGET] == 0) & patients[LOS].notna()
    patients[SECONDARY_TARGET] = np.where(
        eligible, (patients[LOS] > threshold).astype(float), np.nan
    )
    return patients


def add_seven_day_outcomes(patients: pd.DataFrame) -> pd.DataFrame:
    """Week 3 timeline outcomes.

    death_7d      1 if the patient died within 7 days of ICU admission (Survival 1-7 days),
                  else 0. Survival is in whole days; values of 0 or below (6 survivors) are
                  recording errors and count as no early death.
    stay_over_7d  1 if a survivor stayed in the ICU more than 7 days, else 0; missing for
                  deaths and unknown stays, like prolonged_stay.
    """
    patients = patients.copy()
    survival = patients["out-Survival"]
    patients[DEATH_7D] = survival.between(1, 7).astype(int)
    eligible = (patients[TARGET] == 0) & patients[LOS].notna()
    patients[STAY_7D] = np.where(eligible, (patients[LOS] > 7).astype(float), np.nan)
    return patients


def build_cohort(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    """Run every cohort step on the cleaned long table.

    Returns the patient table, the cohort flow table and the prolonged-stay threshold.
    """
    patients, flow = apply_exclusions(patient_table(df))
    patients = add_split(patients)
    threshold = prolonged_stay_threshold(patients)
    patients = add_seven_day_outcomes(add_prolonged_stay(patients, threshold))
    return patients, flow, threshold


def sql_cohort_flow(long_path: Path = LONG_PATH) -> pd.DataFrame:
    """Build the cohort flow table in DuckDB from the long Parquet file."""
    return run_sql("01_cohort.sql", long_path)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    df = validate_long(clean(load_raw()))
    df.to_parquet(LONG_PATH, index=False)
    logger.info("Long table: %d rows, %d patients -> %s", len(df), df[ID].nunique(), LONG_PATH)

    patients, flow, threshold = build_cohort(df)
    validate_cohort(patients)
    logger.info("Validation passed: long table and cohort follow every rule in src/validate.py")
    patients.to_parquet(COHORT_PATH, index=False)
    flow.to_csv(COHORT_FLOW_PATH, index=False)
    logger.info("Cohort flow:\n%s", flow.to_string(index=False))
    logger.info("Prolonged stay threshold: > %.1f days (training survivors)", threshold)

    cohort = patients[patients["included"]]
    for split, group in cohort.groupby("split"):
        logger.info(
            "%s: %d patients, %d deaths (%.1f%%)",
            split,
            len(group),
            group[TARGET].sum(),
            100 * group[TARGET].mean(),
        )

    sql_flow = sql_cohort_flow()
    if not sql_flow["n_remaining"].tolist() == flow["n_remaining"].tolist():
        raise RuntimeError(f"SQL and pandas cohort flow disagree:\n{sql_flow}\n{flow}")
    logger.info("SQL cohort flow matches pandas.")


if __name__ == "__main__":
    main()

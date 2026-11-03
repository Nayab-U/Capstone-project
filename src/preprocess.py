"""Turn the three raw PhysioNet ICU files into analysis-ready tables.

Steps (each writes one file to data/processed/):
    1. Load and clean the three sets, combine them into one long table sorted by patient and time.
    2. Summarise each patient on one row: static info, outcomes, and how much was measured.
    3. Keep only patients whose ICU stay was 48 hours or longer.
    4. Resample those patients onto a fixed 2-hour grid (24 rows per patient).

Run it with:  uv run python -m src.preprocess
"""

import logging

import numpy as np
import pandas as pd

from src.config import (
    BIN_HOURS,
    BINNED_2H_PATH,
    COMBINED_PATH,
    ID,
    LABS,
    MIN_STAY_DAYS,
    OUTCOMES,
    PATIENTS_PATH,
    PLAUSIBLE_RANGES,
    PROCESSED_DIR,
    RAW_FILES,
    STATIC,
    STAY_48H_PATH,
    VITALS,
)

logger = logging.getLogger(__name__)

TIME_VARYING = VITALS + LABS


def load_raw() -> pd.DataFrame:
    """Read the three raw files and stack them, adding a `set` column (a, b or c)."""
    frames = []
    for name, path in RAW_FILES.items():
        df = pd.read_csv(path)
        df.insert(0, "set", name)
        frames.append(df)
        logger.info("Loaded set %s: %d rows, %d patients", name, len(df), df[ID].nunique())
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Convert time to hours, turn missing-value codes and impossible values into NaN."""
    df = df.copy()
    hh, mm = df["time"].str.split(":", expand=True).astype(int).T.values
    df.insert(1, "hours", hh + mm / 60)

    # -1 is the dataset's code for "unknown" in Gender and the outcome scores.
    for col in ["Gender", "out-SAPS-I", "out-SOFA", "out-Length_of_stay"]:
        df[col] = df[col].replace(-1, np.nan)

    for col, (low, high) in PLAUSIBLE_RANGES.items():
        bad = df[col].notna() & ~df[col].between(low, high)
        if bad.any():
            logger.info("%s: %d values outside [%s, %s] set to NaN", col, bad.sum(), low, high)
        df.loc[bad, col] = np.nan

    # Static values are repeated on every row; make sure every row of a patient agrees
    # (Height/Weight may have been blanked above on some rows only).
    df[STATIC] = df.groupby(ID)[STATIC].transform("first")

    ordered = ["set", ID, "time", "hours"] + STATIC + TIME_VARYING + OUTCOMES
    return df[ordered].sort_values([ID, "hours"]).reset_index(drop=True)


def patient_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per patient: static info, outcomes, number of observations, and data coverage."""
    g = df.groupby(ID)
    summary = g[["set"] + STATIC + OUTCOMES].first()
    summary["n_rows"] = g.size()
    summary["last_obs_hours"] = g["hours"].max()
    # How many of the 37 time-varying variables were measured at least once.
    summary["n_vars_measured"] = g[TIME_VARYING].count().gt(0).sum(axis=1)
    counts = g[TIME_VARYING].count().add_prefix("n_")
    summary["stay_48h_plus"] = summary["out-Length_of_stay"] >= MIN_STAY_DAYS
    return summary.join(counts).reset_index()


def filter_stay_48h(df: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    """Keep patients with an ICU length of stay of at least 48 hours.

    The recordings themselves always stop at hour 48, so the stay length comes from the
    `out-Length_of_stay` outcome (days). Patients with an unknown stay are dropped.
    """
    keep = summary.loc[summary["stay_48h_plus"], ID]
    return df[df[ID].isin(keep)].reset_index(drop=True)


def resample_2h(df: pd.DataFrame) -> pd.DataFrame:
    """Put every patient on the same 2-hour grid: bin 0 = hours [0, 2), ..., bin 23 = [46, 48].

    Within a bin, measurements are averaged, Urine is summed (it is a volume collected over
    time) and MechVent becomes 1 if the patient was ventilated at any point. Bins with no
    measurement stay NaN, so missingness is still visible for later imputation.
    """
    n_bins = int(48 / BIN_HOURS)
    df = df.copy()
    # Hour 48:00 exactly belongs to the last bin, not to a 25th one.
    df["bin"] = (df["hours"] // BIN_HOURS).clip(upper=n_bins - 1).astype(int)

    agg = {col: "mean" for col in TIME_VARYING}
    agg["Urine"] = lambda s: s.sum(min_count=1)
    agg["MechVent"] = "max"
    binned = df.groupby([ID, "bin"]).agg(agg)

    # Add the bins where nothing was recorded, so every patient has exactly 24 rows.
    full_index = pd.MultiIndex.from_product([df[ID].unique(), range(n_bins)], names=[ID, "bin"])
    binned = binned.reindex(full_index).reset_index()
    binned.insert(2, "hour_start", binned["bin"] * BIN_HOURS)

    per_patient = df.groupby(ID)[["set"] + STATIC + OUTCOMES].first().reset_index()
    binned = binned.merge(per_patient, on=ID, how="left")
    ordered = ["set", ID, "bin", "hour_start"] + STATIC + TIME_VARYING + OUTCOMES
    return binned[ordered]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    df = clean(load_raw())
    df.to_csv(COMBINED_PATH, index=False)
    logger.info("Step 1: %d rows, %d patients -> %s", len(df), df[ID].nunique(), COMBINED_PATH)

    summary = patient_summary(df)
    summary.to_csv(PATIENTS_PATH, index=False)
    logger.info("Step 2: %d patients -> %s", len(summary), PATIENTS_PATH)

    stay = filter_stay_48h(df, summary)
    stay.to_csv(STAY_48H_PATH, index=False)
    logger.info(
        "Step 3: %d of %d patients stayed >= 48h (%d unknown stay) -> %s",
        stay[ID].nunique(),
        len(summary),
        summary["out-Length_of_stay"].isna().sum(),
        STAY_48H_PATH,
    )

    binned = resample_2h(stay)
    binned.to_csv(BINNED_2H_PATH, index=False)
    logger.info(
        "Step 4: %d rows (%d patients x 24 bins) -> %s",
        len(binned),
        binned[ID].nunique(),
        BINNED_2H_PATH,
    )


if __name__ == "__main__":
    main()

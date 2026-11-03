"""HELIOS feature engine: one feature table per landmark (6, 12, 24 h), one row per patient.

Every feature for landmark T uses only measurements recorded at or before hour T
(tests/test_feature_engine.py checks this by changing everything after T).

Column names are `<variable>__<feature>`, e.g. `HR__last`, `GCS__slope`. The feature families
and the models that use them (docs/protocol.md section 4, docs/features.md):

    static      Age, Gender, Height, Weight, ICU type (one-hot)         M1 M2 M3
    admission   __admit: first value in hours 0-2                       M1 M2 M3
    latest      __last, __hours_since_last                                 M2 M3
    trajectory  __change, __pct_change, __slope, __sd, __range, __cv,
                __n_turns, __min, __max, __hours_outside                      M3
    pattern     __n, __mean_gap  (measurement behaviour, see guide 3.6)       M3

Run it with:  uv run python -m src.feature_engine   (writes data/processed/features/)
"""

import logging

import numpy as np
import pandas as pd

from src.config import (
    COHORT_PATH,
    FEATURES_DIR,
    FIRST_VALUE_HOURS,
    ICU_TYPES,
    ID,
    LABS,
    LANDMARKS,
    LONG_PATH,
    REFERENCE_RANGES,
    TIMELINE_LANDMARKS,
    VITALS,
)

logger = logging.getLogger(__name__)

TIME_VARYING = VITALS + LABS
STATIC_FEATURES = ["Age", "Gender", "Height", "Weight"] + [
    f"ICU_{name.replace(' ', '_')}" for name in ICU_TYPES.values()
]
FAMILIES = {
    "admission": ["admit"],
    "latest": ["last", "hours_since_last"],
    "trajectory": [
        "change",
        "pct_change",
        "slope",
        "sd",
        "range",
        "cv",
        "n_turns",
        "min",
        "max",
        "hours_outside",
    ],
    "pattern": ["n", "mean_gap"],
}
MODEL_FAMILIES = {
    "M1": ["static", "admission"],
    "M2": ["static", "admission", "latest"],
    "M3": ["static", "admission", "latest", "trajectory", "pattern"],
    "M3_nofreq": ["static", "admission", "latest", "trajectory"],
}


def observations(long: pd.DataFrame, hours: float) -> pd.DataFrame:
    """Tidy table of every measurement up to `hours`: patient, variable, hours, value.

    Sorted by patient, variable and time, which every feature below relies on.
    """
    window = long[long["hours"] <= hours]
    parts = [
        window.loc[window[v].notna(), [ID, "hours", v]]
        .rename(columns={v: "value"})
        .assign(variable=v)
        for v in TIME_VARYING
    ]
    obs = pd.concat(parts, ignore_index=True)
    obs["variable"] = pd.Categorical(obs["variable"], categories=TIME_VARYING)
    return obs.sort_values([ID, "variable", "hours"], kind="stable").reset_index(drop=True)


def static_features(cohort: pd.DataFrame) -> pd.DataFrame:
    """Admission descriptors, with ICU type one-hot encoded."""
    static = cohort.set_index(ID)[["Age", "Gender", "Height", "Weight"]].copy()
    for code, name in ICU_TYPES.items():
        static[f"ICU_{name.replace(' ', '_')}"] = (cohort.set_index(ID)["ICUType"] == code).astype(
            float
        )
    return static


def window_summaries(obs: pd.DataFrame, hours: float) -> pd.DataFrame:
    """Per patient and variable: the latest-state, trajectory and pattern features at `hours`."""
    keys = [ID, "variable"]
    g = obs.groupby(keys, observed=True, sort=True)
    s = g.agg(
        n=("value", "size"),
        first=("value", "first"),
        last=("value", "last"),
        t_first=("hours", "first"),
        t_last=("hours", "last"),
        mean=("value", "mean"),
        sd=("value", "std"),
        min=("value", "min"),
        max=("value", "max"),
    )

    s["hours_since_last"] = hours - s["t_last"]
    s["change"] = s["last"] - s["first"]
    s["pct_change"] = 100 * s["change"] / s["first"].abs().replace(0, np.nan)
    s["range"] = s["max"] - s["min"]
    s["cv"] = s["sd"] / s["mean"].abs().replace(0, np.nan)
    s["mean_gap"] = (s["t_last"] - s["t_first"]) / (s["n"] - 1).replace(0, np.nan)

    # Least-squares slope of value against time (units per hour), from running sums.
    t, v = obs["hours"], obs["value"]
    sums = (
        obs.assign(tv=t * v, tt=t * t)
        .groupby(keys, observed=True)[["hours", "value", "tv", "tt"]]
        .sum()
    )
    var_t = sums["tt"] - sums["hours"] ** 2 / s["n"]
    cov_tv = sums["tv"] - sums["hours"] * sums["value"] / s["n"]
    s["slope"] = cov_tv / var_t.where(var_t > 1e-9)

    # Direction changes: how often the series switches between going up and going down.
    step = g["value"].diff()
    moves = obs.loc[step.ne(0) & step.notna(), keys].assign(sign=np.sign(step))
    previous = moves.groupby(keys, observed=True)["sign"].shift()
    moves["turn"] = previous.notna() & moves["sign"].ne(previous)
    turns = moves.groupby(keys, observed=True)["turn"].sum()
    s["n_turns"] = turns.reindex(s.index, fill_value=0).astype(float)

    # Hours outside the reference range: each value holds until the next one (or hour T).
    duration = g["hours"].shift(-1).fillna(hours) - obs["hours"]
    low = obs["variable"].map({k: r[0] for k, r in REFERENCE_RANGES.items()}).astype(float)
    high = obs["variable"].map({k: r[1] for k, r in REFERENCE_RANGES.items()}).astype(float)
    outside = ((obs["value"] < low) | (obs["value"] > high)).astype(float)
    hours_outside = (
        (duration * outside)
        .where(low.notna())
        .groupby([obs[ID], obs["variable"]], observed=True)
        .sum(min_count=1)
    )
    s["hours_outside"] = hours_outside.reindex(s.index)
    return s


def to_wide(summaries: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Patient x variable summaries -> one row per patient with `<variable>__<feature>` columns."""
    wide = summaries[features].unstack("variable")
    wide.columns = [f"{var}__{feat}" for feat, var in wide.columns]
    columns = [
        f"{var}__{feat}"
        for feat in features
        for var in TIME_VARYING
        if feat != "hours_outside" or var in REFERENCE_RANGES
    ]
    return wide.reindex(columns=columns)


def build_feature_table(
    long: pd.DataFrame,
    cohort: pd.DataFrame,
    landmark: float,
    first_value_hours: float = FIRST_VALUE_HOURS,
) -> pd.DataFrame:
    """All features at `landmark` for the patients in `cohort`, indexed by patient."""
    admit = (
        observations(long, first_value_hours)
        .groupby([ID, "variable"], observed=True)["value"]
        .first()
    )
    admission = to_wide(admit.to_frame("admit"), ["admit"])

    summaries = window_summaries(observations(long, landmark), landmark)
    window_feats = FAMILIES["latest"] + FAMILIES["trajectory"] + FAMILIES["pattern"]
    window = to_wide(summaries, window_feats)

    table = static_features(cohort).join(admission).join(window).reindex(cohort[ID])
    # A variable never measured has 0 measurements (a fact), not an unknown count.
    n_cols = [f"{v}__n" for v in TIME_VARYING]
    table[n_cols] = table[n_cols].fillna(0)
    return table.astype(float)


def feature_family(column: str) -> str:
    if column in STATIC_FEATURES:
        return "static"
    suffix = column.split("__")[1]
    return next(family for family, feats in FAMILIES.items() if suffix in feats)


def model_columns(columns: list[str]) -> dict[str, list[str]]:
    """Which feature columns each model (M1, M2, M3, M3_nofreq) may use."""
    return {
        model: [c for c in columns if feature_family(c) in families]
        for model, families in MODEL_FAMILIES.items()
    }


def feature_path(landmark: float, first_value_hours: float = FIRST_VALUE_HOURS):
    suffix = "" if first_value_hours == FIRST_VALUE_HOURS else f"_admit{first_value_hours:g}h"
    return FEATURES_DIR / f"features_{landmark:g}h{suffix}.parquet"


def load_features(landmark: float, first_value_hours: float = FIRST_VALUE_HOURS):
    return pd.read_parquet(feature_path(landmark, first_value_hours))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    FEATURES_DIR.mkdir(parents=True, exist_ok=True)
    long = pd.read_parquet(LONG_PATH)
    cohort = pd.read_parquet(COHORT_PATH).query("included")

    # Main tables for every timeline checkpoint (2-48 h), plus the 0-4 h admission snapshot at
    # the protocol landmarks for the sensitivity check (protocol 8).
    jobs = [(T, FIRST_VALUE_HOURS) for T in TIMELINE_LANDMARKS] + [(T, 4) for T in LANDMARKS]
    for landmark, first_hours in jobs:
        table = build_feature_table(long, cohort, landmark, first_hours)
        path = feature_path(landmark, first_hours)
        table.to_parquet(path)
        sizes = {m: len(c) for m, c in model_columns(list(table.columns)).items()}
        logger.info("%s: %d patients x %d features %s", path.name, *table.shape, sizes)


if __name__ == "__main__":
    main()

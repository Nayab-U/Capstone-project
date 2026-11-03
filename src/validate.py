"""Data validation with pandera: the rules the cleaned data must follow before anything uses it.

Two schemas:
    LONG_SCHEMA    the cleaned long table (one row per patient per timestamp)
    COHORT_SCHEMA  the cohort table (one row per patient)

`validate_long` and `validate_cohort` raise `pandera.errors.SchemaErrors` listing every broken
rule at once. src/cohort.py calls both before it writes any file.
"""

import pandas as pd
import pandera.pandas as pa

from src.config import (
    DEATH_7D,
    ID,
    LABS,
    PLAUSIBLE_RANGES,
    SECONDARY_TARGET,
    STATIC,
    STAY_7D,
    TARGET,
    VITALS,
)

TIME_VARYING = VITALS + LABS


def _range_column(col: str) -> pa.Column:
    """A nullable float column whose values must lie in the plausible range (inclusive)."""
    low, high = PLAUSIBLE_RANGES[col]
    return pa.Column(float, pa.Check.in_range(low, high), nullable=True, coerce=True)


def _sorted_within_patient(df: pd.DataFrame) -> bool:
    """Timestamps go forward within each patient, and patients are not interleaved."""
    same_patient = df[ID].eq(df[ID].shift())
    return bool((df["hours"].diff()[same_patient] > 0).all() and df[ID].is_monotonic_increasing)


def _static_constant_within_patient(df: pd.DataFrame) -> bool:
    """Age, sex, height, weight and ICU type have one value per patient."""
    return bool((df.groupby(ID)[STATIC].nunique(dropna=False) <= 1).all().all())


LONG_SCHEMA = pa.DataFrameSchema(
    {
        "set": pa.Column(str, pa.Check.isin(["a", "b", "c"])),
        ID: pa.Column(int, pa.Check.gt(0)),
        "time": pa.Column(str, pa.Check.str_matches(r"^\d{2}:\d{2}$")),
        "hours": pa.Column(float, pa.Check.in_range(0, 48)),
        "Gender": pa.Column(float, pa.Check.isin([0, 1]), nullable=True),
        "ICUType": pa.Column(float, pa.Check.isin([1, 2, 3, 4])),
        **{col: _range_column(col) for col in ["Age", "Height", "Weight"]},
        **{col: _range_column(col) for col in TIME_VARYING},
        TARGET: pa.Column(int, pa.Check.isin([0, 1])),
        "out-SAPS-I": pa.Column(float, pa.Check.ge(0), nullable=True),
        "out-SOFA": pa.Column(float, pa.Check.ge(0), nullable=True),
        "out-Length_of_stay": pa.Column(float, pa.Check.ge(0), nullable=True),
    },
    checks=[
        pa.Check(_sorted_within_patient, error="rows not sorted by patient and time"),
        pa.Check(_static_constant_within_patient, error="static value changes within a patient"),
    ],
    unique=[ID, "time"],
    strict=False,
)

COHORT_SCHEMA = pa.DataFrameSchema(
    {
        ID: pa.Column(int, unique=True),
        "set": pa.Column(str, pa.Check.isin(["a", "b", "c"])),
        "included": pa.Column(bool),
        "split": pa.Column(str, pa.Check.isin(["train", "test"])),
        TARGET: pa.Column(int, pa.Check.isin([0, 1])),
        SECONDARY_TARGET: pa.Column(float, pa.Check.isin([0, 1]), nullable=True),
        DEATH_7D: pa.Column(int, pa.Check.isin([0, 1])),
        STAY_7D: pa.Column(float, pa.Check.isin([0, 1]), nullable=True),
    },
    checks=[
        # Set c is the locked test set, sets a + b are the training set.
        pa.Check(
            lambda df: ((df["set"] == "c") == (df["split"] == "test")).all(),
            error="split does not match set (c = test)",
        ),
        # The secondary outcome only exists for survivors.
        pa.Check(
            lambda df: df.loc[df[TARGET] == 1, SECONDARY_TARGET].isna().all(),
            error="prolonged_stay defined for a patient who died",
        ),
        # An early death is an in-hospital death or a death soon after discharge, never a
        # long ICU stay.
        pa.Check(
            lambda df: df.loc[df[DEATH_7D] == 1, STAY_7D].ne(1).all(),
            error="death within 7 days but ICU stay over 7 days",
        ),
        # Excluded patients carry a reason, included ones do not.
        pa.Check(
            lambda df: ((df["excluded_by"] == "") == df["included"]).all(),
            error="exclusion reason does not match the included flag",
        ),
    ],
    strict=False,
)


def validate_long(df: pd.DataFrame) -> pd.DataFrame:
    return LONG_SCHEMA.validate(df, lazy=True)


def validate_cohort(df: pd.DataFrame) -> pd.DataFrame:
    return COHORT_SCHEMA.validate(df, lazy=True)

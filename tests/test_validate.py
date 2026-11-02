"""The validation layer must accept the real cleaned data and reject each kind of broken data."""

import pandas as pd
import pytest
from pandera.errors import SchemaErrors

from src.config import COHORT_PATH, ID, LONG_PATH
from src.validate import validate_cohort, validate_long

pytestmark = pytest.mark.skipif(
    not (LONG_PATH.exists() and COHORT_PATH.exists()),
    reason="run `uv run python -m src.cohort` first",
)


@pytest.fixture(scope="module")
def long_sample() -> pd.DataFrame:
    """The first 20 patients of the cleaned long table."""
    long = pd.read_parquet(LONG_PATH)
    return long[long[ID].isin(long[ID].unique()[:20])].reset_index(drop=True)


@pytest.fixture(scope="module")
def cohort() -> pd.DataFrame:
    return pd.read_parquet(COHORT_PATH)


def test_real_data_passes(long_sample, cohort):
    validate_long(long_sample)
    validate_cohort(cohort)


def test_impossible_value_is_rejected(long_sample):
    bad = long_sample.copy()
    bad.loc[bad["pH"].first_valid_index(), "pH"] = 735  # pH written without the decimal point
    with pytest.raises(SchemaErrors, match="pH"):
        validate_long(bad)


def test_minus_one_code_is_rejected(long_sample):
    bad = long_sample.copy()
    bad.loc[0, "Gender"] = -1
    with pytest.raises(SchemaErrors, match="Gender"):
        validate_long(bad)


def test_duplicate_timestamp_is_rejected(long_sample):
    bad = pd.concat([long_sample, long_sample.iloc[[5]]]).sort_values([ID, "hours"])
    with pytest.raises(SchemaErrors):
        validate_long(bad.reset_index(drop=True))


def test_unsorted_rows_are_rejected(long_sample):
    with pytest.raises(SchemaErrors, match="not sorted"):
        validate_long(long_sample.iloc[::-1].reset_index(drop=True))


def test_test_set_leak_is_rejected(cohort):
    bad = cohort.copy()
    bad.loc[bad["set"] == "c", "split"] = "train"
    with pytest.raises(SchemaErrors, match="split does not match set"):
        validate_cohort(bad)


def test_prolonged_stay_for_a_death_is_rejected(cohort):
    bad = cohort.copy()
    bad.loc[bad["out-In-hospital_death"] == 1, "prolonged_stay"] = 1.0
    with pytest.raises(SchemaErrors, match="prolonged_stay"):
        validate_cohort(bad)

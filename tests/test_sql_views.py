"""The DuckDB SQL views must give the same numbers as the pandas code (Week 1 'done' check)."""

import numpy as np
import pandas as pd
import pytest

from src.config import FIRST_VALUE_HOURS, ID, LONG_PATH
from src.eda import first_values, last_values, measurement_counts
from src.sql_views import run_sql

pytestmark = pytest.mark.skipif(
    not LONG_PATH.exists(), reason="run `uv run python -m src.cohort` first"
)


@pytest.fixture(scope="module")
def long() -> pd.DataFrame:
    return pd.read_parquet(LONG_PATH)


@pytest.fixture(scope="module")
def windows() -> pd.DataFrame:
    return run_sql("03_windows.sql")


def tidy(wide: pd.DataFrame, name: str) -> pd.Series:
    """Wide patient x variable table -> Series indexed by (patient, variable), NaNs dropped."""
    return wide.stack().dropna().rename(name).rename_axis([ID, "variable"]).sort_index()


def test_first_values_match_pandas(long):
    sql = run_sql("02_first_values.sql").set_index([ID, "variable"])["first_value"].sort_index()
    pandas = tidy(first_values(long, FIRST_VALUE_HOURS), "first_value")
    pd.testing.assert_series_equal(sql, pandas, check_dtype=False)


@pytest.mark.parametrize("landmark", [6, 12, 24])
def test_window_last_values_and_counts_match_pandas(long, windows, landmark):
    w = windows[windows["landmark"] == landmark].set_index([ID, "variable"]).sort_index()
    pandas_last = tidy(last_values(long, landmark), "last_value")
    pd.testing.assert_series_equal(w["last_value"], pandas_last, check_dtype=False)

    counts = tidy(measurement_counts(long, landmark).replace(0, np.nan), "n_measurements")
    pd.testing.assert_series_equal(w["n_measurements"], counts, check_dtype=False)


def test_windows_never_reach_past_the_landmark(windows):
    assert (windows["hours_since_last"] >= 0).all()

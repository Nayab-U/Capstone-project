"""Run the DuckDB SQL files in sql/ against the cleaned long Parquet table.

con = connect()                       # views `long` and `observations` are ready
run_sql("03_windows.sql")             # any query file, returned as a DataFrame
"""

from pathlib import Path

import duckdb
import pandas as pd

from src.config import LONG_PATH, SQL_DIR


def connect(long_path: Path = LONG_PATH) -> duckdb.DuckDBPyConnection:
    """An in-memory DuckDB with the views `long` (wide) and `observations` (tidy)."""
    con = duckdb.connect()
    con.read_parquet(str(long_path)).create_view("long")
    con.execute((SQL_DIR / "00_observations.sql").read_text())
    return con


def run_sql(name: str, long_path: Path = LONG_PATH) -> pd.DataFrame:
    """Run one query file from sql/ and return the result."""
    return connect(long_path).execute((SQL_DIR / name).read_text()).df()

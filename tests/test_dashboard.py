"""Smoke tests for the dashboard: every page runs without an error, and the calculator responds.

Uses Streamlit's AppTest, which runs a page script the way the browser would. Skipped until the
dashboard data exists (`uv run python -m src.dashboard_data`).
"""

import sys
from pathlib import Path

import pytest

from src.config import RESULTS_DIR

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))

pytestmark = pytest.mark.skipif(
    not (RESULTS_DIR / "dashboard" / "meta.json").exists(), reason="dashboard data not built"
)
PAGES = [
    "overview",
    "calculator",
    "ward",
    "drivers",
    "evidence",
    "trajectories",
    "subgroups",
    "data",
]


def run(page: str):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(APP / "views" / f"{page}.py"), default_timeout=120)
    return at.run()


@pytest.mark.parametrize("page", PAGES)
def test_page_runs_without_error(page):
    at = run(page)
    assert not at.exception, at.exception


@pytest.mark.skipif(
    not (RESULTS_DIR / "timeline_test_metrics.csv").exists(), reason="run notebook 06 first"
)
def test_timeline_page_runs():
    assert not run("timeline").exception


def test_calculator_risk_rises_for_a_sicker_patient():
    at = run("calculator")
    typical = [h.proto.body for h in at.get("html") if "hl-risk" in h.proto.body]
    at.button[1].click().run()  # "Typical non-survivor"
    sicker = [h.proto.body for h in at.get("html") if "hl-risk" in h.proto.body]
    assert not at.exception

    def pct(cards):
        return [int(c.split('class="pct"')[1].split(">")[1].split("%")[0]) for c in cards]

    # In-hospital death is the second card.
    assert pct(sicker)[1] > pct(typical)[1]

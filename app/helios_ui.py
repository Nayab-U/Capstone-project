"""Shared building blocks for the HELIOS dashboard: data loading, theme, and UI components.

All data comes from models/helios/ (built by notebooks 03-06 and `python -m src.dashboard_data`).
The app never trains a model and never reads patient-level records except the test predictions.
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import RESULTS_DIR  # noqa: E402

DASH = RESULTS_DIR / "dashboard"

# ---- Palette -----------------------------------------------------------------------------------
INK = "#0F172A"
MUTED = "#64748B"
GRID = "#E8EDF4"
TEAL = "#0E7C7B"
MODEL_COLORS = {"M1": "#94A3B8", "M2": "#3B82F6", "M3": "#0E7C7B", "M3_nofreq": "#8B5CF6"}
OUTCOME_COLORS = {
    "death_7d": "#E11D48",
    "out-In-hospital_death": "#9F1239",
    "stay_over_7d": "#2563EB",
    "prolonged_stay": "#1E3A8A",
}
SURVIVED, DIED = "#3B82F6", "#E11D48"
UP, DOWN = "#E11D48", "#0E7C7B"  # pushes risk up / down

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select, textarea {
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
}
.block-container { padding-top: 4.2rem; padding-bottom: 3rem; max-width: 1280px; }
h1, h2, h3 { letter-spacing: -0.02em; color: #0F172A; }
h1 { font-weight: 800 !important; }

.hl-hero {
  background: radial-gradient(1200px 400px at 10% -20%, rgba(14,124,123,.35), transparent 60%),
              linear-gradient(135deg, #0B1324 0%, #0F2A3D 55%, #0E4D52 100%);
  color: #F8FAFC; border-radius: 20px; padding: 2.1rem 2.3rem; margin-bottom: 1.2rem;
  box-shadow: 0 18px 40px -22px rgba(15,23,42,.55);
}
.hl-hero .eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: .72rem;
  font-weight: 700; color: #5EEAD4; }
.hl-hero h1 { color: #F8FAFC !important; font-size: 2.2rem; margin: .35rem 0 .5rem 0; }
.hl-hero p { color: #CBD5E1; font-size: 1.02rem; max-width: 820px; margin: 0; line-height: 1.55; }

.hl-banner { display:flex; gap:.6rem; align-items:center; background:#FFF7ED; color:#9A3412;
  border:1px solid #FED7AA; border-radius:12px; padding:.55rem .9rem; font-size:.86rem;
  margin-bottom: 1rem; }

.hl-card { background:#FFFFFF; border:1px solid #E3E8F0; border-radius:16px; padding:1.1rem 1.2rem;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 8px 24px -18px rgba(15,23,42,.25); height:100%; }
.hl-kpi .label { color:#64748B; font-size:.78rem; font-weight:600; text-transform:uppercase;
  letter-spacing:.06em; }
.hl-kpi .value { font-size:1.9rem; font-weight:800; color:#0F172A; line-height:1.15;
  margin-top:.25rem; }
.hl-kpi .sub { color:#64748B; font-size:.82rem; margin-top:.2rem; }

.hl-risk { position:relative; overflow:hidden; }
.hl-risk .name { font-weight:700; color:#0F172A; font-size:.95rem; }
.hl-risk .who { color:#94A3B8; font-size:.75rem; }
.hl-risk .pct { font-size:2.5rem; font-weight:800; letter-spacing:-.03em; margin:.2rem 0 .1rem 0; }
.hl-risk .bar { position:relative; height:8px; background:#EEF2F7; border-radius:99px;
  margin:.6rem 0 .35rem 0; }
.hl-risk .fill { position:absolute; left:0; top:0; bottom:0; border-radius:99px; }
.hl-risk .avg { position:absolute; top:-4px; width:2px; height:16px; background:#0F172A;
  opacity:.55; }
.hl-risk .foot { display:flex; justify-content:space-between; color:#64748B; font-size:.76rem; }
.hl-pill { display:inline-block; padding:.18rem .6rem; border-radius:99px; font-size:.72rem;
  font-weight:700; letter-spacing:.02em; }

.hl-answer { border-left: 4px solid #0E7C7B; background:#F0FDFA; border-radius: 12px;
  padding: 1rem 1.2rem; color:#134E4A; }
.hl-answer b { color:#0F172A; }
.hl-step { font-size:.74rem; font-weight:700; color:#0E7C7B; text-transform:uppercase;
  letter-spacing:.08em; }
.hl-muted { color:#64748B; font-size:.86rem; }
div[data-testid="stExpander"] details { border-radius: 14px; }

.hl-legend { display:flex; flex-wrap:wrap; gap:.4rem .9rem; font-size:.8rem; color:#475569;
  margin:.2rem 0 .8rem 0; }
.hl-chip { display:inline-flex; align-items:center; gap:.35rem; }
.hl-chip i { width:.8rem; height:.8rem; border-radius:3px; display:inline-block; }
.hl-status { display:flex; align-items:center; gap:.7rem; border:1.5px solid; border-radius:14px;
  padding:.75rem 1rem; margin-bottom:.9rem; font-size:.95rem; }
.hl-status .dot { width:.85rem; height:.85rem; border-radius:99px; flex:none;
  box-shadow:0 0 0 4px rgba(255,255,255,.7); }
.hl-status .txt { color:#334155; }
.hl-status b { white-space:nowrap; }

.hl-ward { display:grid; grid-template-columns:repeat(auto-fill, minmax(118px, 1fr)); gap:.55rem; }
.hl-bed { border-radius:12px; padding:.55rem .65rem; border:1px solid rgba(15,23,42,.06);
  position:relative; }
.hl-bed .bed { font-size:.7rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase;
  opacity:.75; }
.hl-bed .risk { font-size:1.35rem; font-weight:800; line-height:1.15; }
.hl-bed .meta { font-size:.7rem; color:#475569; }
.hl-bed .died { position:absolute; top:.45rem; right:.55rem; font-size:.8rem; }
</style>
"""


def setup_page() -> None:
    st.html(CSS)


def banner() -> None:
    st.html(
        '<div class="hl-banner">⚠️ <span><b>Research prototype, not for clinical use.</b> '
        "Retrospective analysis of de-identified PhysioNet 2012 data (adult ICU patients still in "
        "the ICU at 48 h). Predictions show associations, not causes.</span></div>"
    )


def hero(eyebrow: str, title: str, text: str) -> None:
    st.html(
        f'<div class="hl-hero"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1>'
        f"<p>{text}</p></div>"
    )


def kpi(label: str, value: str, sub: str = "") -> str:
    return (
        f'<div class="hl-card hl-kpi"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div></div>'
    )


def kpi_row(items: list[tuple[str, str, str]]) -> None:
    for col, (label, value, sub) in zip(st.columns(len(items)), items, strict=True):
        col.html(kpi(label, value, sub))


# ---- Risk display ------------------------------------------------------------------------------

# Traffic-light bands, relative to the average patient's risk for that outcome, so the same colour
# means the same thing for a rare outcome (7-day death, 7%) and a common one (stay > 7 days, 66%).
RISK_LEVELS = [  # (upper bound of risk / average, label, meaning, colour, tint)
    (0.67, "Low", "below 2/3 of average", "#15803D", "#DCFCE7"),
    (1.5, "Average", "2/3 to 1.5x average", "#A16207", "#FEF9C3"),
    (3.0, "Elevated", "1.5x to 3x average", "#C2410C", "#FFEDD5"),
    (np.inf, "High", "3x average or more", "#B91C1C", "#FEE2E2"),
]
BAND_NAMES = [level[1] for level in RISK_LEVELS]
BAND_COLORS = {level[1]: level[3] for level in RISK_LEVELS}
BAND_TINTS = {level[1]: level[4] for level in RISK_LEVELS}


def risk_level(risk: float, average: float) -> tuple[str, str, str]:
    """(label, colour, tint) of the traffic-light band for a risk."""
    ratio = risk / average if average else 1
    return next((lab, fg, bg) for bound, lab, _, fg, bg in RISK_LEVELS if ratio < bound)


def band_of(risk, average):
    """Band label for a risk (scalar) or a pandas Series of risks."""
    ratio = risk / average
    bins = [-np.inf] + [level[0] for level in RISK_LEVELS]
    return pd.cut(ratio, bins=bins, labels=BAND_NAMES, right=False)


def risk_legend() -> None:
    chips = "".join(
        f'<span class="hl-chip"><i style="background:{fg}"></i><b>{label}</b> {meaning}</span>'
        for _, label, meaning, fg, _ in RISK_LEVELS
    )
    st.html(f'<div class="hl-legend">{chips}</div>')


def risk_card(name: str, who: str, risk: float, average: float, auroc: float) -> str:
    label, fg, bg = risk_level(risk, average)
    scale = max(0.5, min(1.0, 2.5 * max(risk, average)))  # bar range adapts to the outcome
    fill = min(100, 100 * risk / scale)
    avg = min(100, 100 * average / scale)
    return (
        f'<div class="hl-card hl-risk" style="border-top:5px solid {fg};'
        f'background:linear-gradient(180deg,{bg} 0%,#FFFFFF 55%)">'
        f'<div class="name">{name}</div><div class="who">{who}</div>'
        f'<div class="pct" style="color:{fg}">{100 * risk:.0f}%</div>'
        f'<span class="hl-pill" style="color:#FFFFFF;background:{fg}">{label} risk</span>'
        f'<div class="bar"><div class="fill" style="width:{fill:.1f}%;background:{fg}"></div>'
        f'<div class="avg" style="left:{avg:.1f}%"></div></div>'
        f'<div class="foot"><span>Average patient: {100 * average:.0f}%</span>'
        f"<span>Model AUROC {auroc:.2f}</span></div></div>"
    )


def status_banner(label: str, text: str) -> None:
    """A full-width coloured status line for one patient."""
    fg, bg = BAND_COLORS[label], BAND_TINTS[label]
    st.html(
        f'<div class="hl-status" style="border-color:{fg};background:{bg};color:{fg}">'
        f'<span class="dot" style="background:{fg}"></span><b>{label} risk patient</b>'
        f'<span class="txt">{text}</span></div>'
    )


# ---- Plotly theme ------------------------------------------------------------------------------


def style(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        template="plotly_white",
        margin=dict(l=10, r=10, t=86, b=10),
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(font_family="Inter", bgcolor="white"),
        showlegend=legend,
        # Title on the first line at the top, legend on its own line just under it.
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title=None),
        title=dict(font=dict(size=15, color=INK), x=0, xanchor="left", y=0.985, yanchor="top"),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def chart(fig: go.Figure, height: int = 380, legend: bool = True, **layout) -> None:
    """Show a styled Plotly chart; `layout` overrides the house style for this chart.

    Streamlit's own chart theme is off so our layout is kept.
    """
    fig = style(fig, height, legend).update_layout(**layout)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def hex_to_rgba(color: str, alpha: float) -> str:
    color = color.lstrip("#")
    r, g, b = (int(color[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ---- Data --------------------------------------------------------------------------------------


@st.cache_data
def meta() -> dict:
    return json.loads((DASH / "meta.json").read_text())


@st.cache_resource
def calculators() -> dict:
    return joblib.load(DASH / "calculator.joblib")


@st.cache_data
def table(name: str) -> pd.DataFrame:
    """A table from the dashboard folder or the results folder (csv or parquet)."""
    for folder in (DASH, RESULTS_DIR):
        for ext in (".csv", ".parquet"):
            path = folder / f"{name}{ext}"
            if path.exists():
                return pd.read_csv(path) if ext == ".csv" else pd.read_parquet(path)
    raise FileNotFoundError(name)


def data_ready() -> bool:
    if (DASH / "meta.json").exists():
        return True
    st.error(
        "Dashboard data not found. Run the notebooks 03-06, then "
        "`uv run python -m src.dashboard_data`."
    )
    return False


def outcome_label(outcome: str) -> str:
    return meta()["outcomes"].get(outcome, outcome)

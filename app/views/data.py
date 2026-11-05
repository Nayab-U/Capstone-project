"""Data & method: cohort, design safeguards, limitations."""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

k = ui.meta()["kpis"]
ui.hero(
    "Data & method",
    "Where the numbers come from, and what they cannot tell you",
    "PhysioNet/CinC Challenge 2012: 12,000 de-identified adult ICU stays from one hospital system "
    "(derived from MIMIC-II), with up to 37 measurements over the first 48 hours.",
)
ui.banner()

left, right = st.columns([6, 5], gap="large")
with left:
    flow = ui.table("cohort_flow")
    fig = go.Figure(
        go.Funnel(
            y=flow["description"],
            x=flow["n_remaining"],
            textinfo="value",
            marker=dict(color=["#CBD5E1", "#94A3B8", "#5EAAA8", ui.TEAL]),
            hovertemplate="%{y}: %{x:,} patients<extra></extra>",
        )
    )
    fig.update_layout(title="Cohort flow")
    ui.chart(fig, 340, legend=False)
    ui.kpi_row(
        [
            ("Training", f"{k['train']:,}", "sets a + b: building and tuning"),
            ("Test (locked)", f"{k['test']:,}", "set c: scored once, Day 10"),
        ]
    )

with right:
    st.markdown("#### Safeguards built in")
    for title, text in [
        (
            "Pre-registered protocol",
            "Outcomes, metrics and the decision rule were frozen before any model was trained.",
        ),
        ("Locked test set", "Set c was never used for any choice. It was opened once."),
        (
            "No look into the future",
            "A model for hour T only sees data up to hour T, enforced by "
            "an automated leakage test.",
        ),
        (
            "Validated data",
            "pandera rules check ranges, duplicates and order; impossible values become missing.",
        ),
        (
            "SQL = Python",
            "The cohort and window tables are built twice (DuckDB and pandas) and must match.",
        ),
    ]:
        st.html(
            f'<div class="hl-card" style="margin-bottom:.5rem"><b>{title}</b>'
            f'<div class="hl-muted">{text}</div></div>'
        )

st.divider()
st.markdown("#### Limitations")
st.markdown(
    """
- **Who it applies to:** adults still in the ICU at 48 hours; patients who left or died
  earlier were never in the data. A real early-warning tool would also see them.
- **One hospital system, older data** (MIMIC-II era). Practice and populations have changed.
- **Association, not causation.** Treatments are not recorded, and they shape every
  trajectory. A driver of risk is not a target for treatment.
- **Clinician behaviour is in the data:** how often something is measured reflects worry,
  not only the patient's body.
- **Do-not-resuscitate decisions** were not excluded, so some deaths reflect care choices.
- The **prediction timeline (2 h and 48 h checkpoints, 7-day outcomes)** and the
  **calculator** are exploratory additions made after the main verdict.
"""
)
st.caption("Data: Silva et al., PhysioNet/CinC Challenge 2012. Use under the PhysioNet licence.")

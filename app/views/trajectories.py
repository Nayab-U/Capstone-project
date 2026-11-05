"""Trajectory explorer: how measurements evolve over the first 48 hours, by outcome."""

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

meta = ui.meta()
bands = ui.table("trajectories")
labels = {v: meta["inputs"][v]["label"] for v in meta["inputs"]}

ui.hero(
    "Trajectories",
    "How do survivors and non-survivors differ, hour by hour?",
    "Median (line) and middle half of patients (band) for each measurement over the first 48 "
    "hours, "
    "training patients only. Hours 24–48 are shaded: the protocol models never use them.",
)
ui.banner()

c1, c2 = st.columns([3, 2])
outcome_name = c2.segmented_control(
    "Compare by",
    ["In-hospital death", "ICU stay > 17 days"],
    default="In-hospital death",
    required=True,
)
variables = c1.multiselect(
    "Measurements",
    list(meta["inputs"]),
    default=meta["main"][:6],
    format_func=labels.get,
    max_selections=9,
)
if not variables:
    st.info("Pick at least one measurement.")
    st.stop()

group_names = (
    {0: "Survived", 1: "Died"}
    if outcome_name == "In-hospital death"
    else {0: "Stay ≤ 17 days", 1: "Stay > 17 days"}
)
colors = {0: ui.SURVIVED, 1: ui.DIED}
ncols = 3 if len(variables) > 4 else 2
nrows = -(-len(variables) // ncols)
fig = make_subplots(
    rows=nrows,
    cols=ncols,
    subplot_titles=[labels[v] for v in variables],
    horizontal_spacing=0.07,
    vertical_spacing=0.14,
)
d_all = bands[bands["outcome_name"] == outcome_name]
for i, v in enumerate(variables):
    row, col = i // ncols + 1, i % ncols + 1
    for outcome, name in group_names.items():
        d = d_all[(d_all["variable"] == v) & (d_all["outcome"] == outcome)].sort_values("hour_mid")
        color = colors[outcome]
        fig.add_trace(
            go.Scatter(
                x=list(d["hour_mid"]) + list(d["hour_mid"])[::-1],
                y=list(d["q75"]) + list(d["q25"])[::-1],
                fill="toself",
                mode="lines",
                fillcolor=ui.hex_to_rgba(color, 0.14),
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            ),
            row=row,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=d["hour_mid"],
                y=d["median"],
                name=name,
                legendgroup=name,
                showlegend=i == 0,
                line=dict(color=color, width=2.6),
                customdata=d["n_patients"],
                hovertemplate="hour %{x:.0f}: median %{y:.3g} (%{customdata} patients)<extra>"
                + name
                + "</extra>",
            ),
            row=row,
            col=col,
        )
    fig.add_vrect(x0=24, x1=48, fillcolor="#94A3B8", opacity=0.10, line_width=0, row=row, col=col)
    for h in [6, 12, 24]:
        fig.add_vline(x=h, line_dash="dot", line_color="#94A3B8", line_width=1, row=row, col=col)
fig.update_xaxes(range=[0, 48], dtick=12)
ui.chart(
    fig,
    300 * nrows + 80,
    legend_x=1,
    legend_xanchor="right",
    margin=dict(l=10, r=10, t=60, b=10),
)
st.caption(
    "Each patient is averaged within each 2-hour window first, so frequently measured patients do "
    "not count more. Urine is summed per window. Dotted lines mark the 6, 12 and 24 h landmarks."
)

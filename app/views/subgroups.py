"""Subgroups: does the model work equally well for different groups of patients?"""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

sub = ui.table("subgroups")
ui.hero(
    "Subgroups",
    "Does the model work equally well for everyone?",
    "Test-set AUROC with 95% bootstrap confidence intervals per ICU type, age band and sex, for "
    "the "
    "admission snapshot (M1) and the full trajectory model (M3) at 24 h.",
)
ui.banner()

model = st.segmented_control(
    "Model",
    ["M3", "M1"],
    default="M3",
    required=True,
    format_func={"M3": "M3 · 24 h", "M1": "M1 · admission"}.get,
)
d = sub[sub["model"] == model].copy()
d["label"] = d["subgroup"] + " · " + d["group"]
d = d.iloc[::-1]
overall = (
    ui.table("test_metrics_mortality")
    .query("algorithm == 'hgb' and landmark == 24 and model == @model")["auroc"]
    .iloc[0]
)

left, right = st.columns([7, 5], gap="large")
with left:
    small = d["deaths"] < 100
    fig = go.Figure(
        go.Scatter(
            x=d["auroc"],
            y=d["label"],
            mode="markers",
            marker=dict(size=11, color=[("#F59E0B" if s else ui.TEAL) for s in small]),
            error_x=dict(
                type="data",
                symmetric=False,
                array=d["ci_high"] - d["auroc"],
                arrayminus=d["auroc"] - d["ci_low"],
                thickness=2,
                width=0,
                color="#94A3B8",
            ),
            customdata=d[["patients", "deaths"]],
            hovertemplate="%{y}<br>AUROC %{x:.3f}<br>%{customdata[0]} patients, "
            "%{customdata[1]} deaths<extra></extra>",
        )
    )
    fig.add_vline(
        x=overall, line_dash="dot", line_color=ui.INK, annotation_text=f"all patients {overall:.3f}"
    )
    fig.update_layout(title="AUROC by subgroup (test set, 95% CI)")
    fig.update_xaxes(title="AUROC")
    ui.chart(fig, 470, legend=False)
    st.caption("Orange: fewer than 100 deaths in the test group, so treat it as exploratory.")
with right:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=d["label"],
            x=d["observed_%"],
            name="Observed",
            orientation="h",
            marker_color="#CBD5E1",
        )
    )
    fig.add_trace(
        go.Bar(
            y=d["label"],
            x=d["predicted_%"],
            name="Predicted",
            orientation="h",
            marker_color=ui.TEAL,
        )
    )
    fig.update_layout(title="Death rate: predicted vs observed", barmode="group")
    fig.update_xaxes(title="%")
    ui.chart(fig, 470)
    st.caption("Close bars mean the model is right on average for that group.")

st.dataframe(
    d.iloc[::-1][
        [
            "subgroup",
            "group",
            "patients",
            "deaths",
            "auroc",
            "ci_low",
            "ci_high",
            "observed_%",
            "predicted_%",
        ]
    ],
    hide_index=True,
    column_config={
        "subgroup": "Subgroup",
        "group": "Group",
        "patients": "Patients",
        "deaths": "Deaths",
        "auroc": st.column_config.NumberColumn("AUROC", format="%.3f"),
        "ci_low": st.column_config.NumberColumn("95% CI low", format="%.3f"),
        "ci_high": st.column_config.NumberColumn("95% CI high", format="%.3f"),
        "observed_%": st.column_config.NumberColumn("Observed deaths %", format="%.1f"),
        "predicted_%": st.column_config.NumberColumn("Predicted %", format="%.1f"),
    },
)
gap = (d["observed_%"] - d["predicted_%"]).agg(["min", "max"])
st.caption(
    f"The model predicts {gap['min']:.1f} to {gap['max']:.1f} percentage points fewer deaths than "
    "observed in each group: a small, uniform under-estimate (as in the calibration plot), not a "
    "group-specific gap."
)
st.caption(
    "Similar AUROC across groups is reassuring but does not prove fairness. Small groups give wide "
    "intervals, and differences between groups can reflect case mix rather than bias."
)

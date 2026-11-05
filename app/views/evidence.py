"""Model evidence: test-set performance, the decision rule, calibration and usefulness."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

ALGOS = {"hgb": "Gradient boosting", "logreg": "Logistic regression"}
ui.hero(
    "Model evidence",
    "How good are the models, and can their risks be trusted?",
    "Everything on this page comes from the locked test set (set c, 3,967 patients), scored once "
    "on "
    "Day 10 with settings frozen beforehand.",
)
ui.banner()

algo = st.segmented_control(
    "Algorithm", list(ALGOS), default="hgb", format_func=ALGOS.get, required=True
)
metrics = ui.table("test_metrics_mortality").query("algorithm == @algo")
k = ui.meta()["kpis"]

left, right = st.columns(2, gap="large")
with left:
    fig = go.Figure()
    for model in ["M1", "M2", "M3", "M3_nofreq"]:
        d = metrics[metrics["model"] == model].sort_values("landmark")
        fig.add_trace(
            go.Scatter(
                x=d["landmark"],
                y=d["auroc"],
                name=model,
                mode="lines+markers",
                line=dict(
                    color=ui.MODEL_COLORS[model],
                    width=3,
                    dash="dot" if model == "M3_nofreq" else "solid",
                ),
                marker=dict(size=9),
            )
        )
    fig.add_hline(
        y=k["saps_auroc"],
        line_dash="dash",
        line_color="#F59E0B",
        annotation_text=f"SAPS-I {k['saps_auroc']:.3f}",
    )
    fig.update_layout(title="AUROC on the test set (in-hospital death)")
    fig.update_xaxes(title="Landmark (hours)", tickvals=[6, 12, 24])
    fig.update_yaxes(title="AUROC")
    ui.chart(fig, 400)

with right:
    st.markdown("#### Pre-registered decision rule (M3 − M2)")
    deltas = ui.table("test_deltas_mortality").query(
        "algorithm == @algo and comparison == 'M3 − M2'"
    )
    m = metrics.set_index(["landmark", "model"])
    rows = []
    for r in deltas.itertuples():
        m3, m2 = m.loc[(r.landmark, "M3")], m.loc[(r.landmark, "M2")]
        checks = [
            r.ci_low > 0,
            r.delta_auroc >= 0.01,
            m3["brier"] <= m2["brier"] + 0.001,
            abs(m3["cal_slope"] - 1) <= abs(m2["cal_slope"] - 1) + 0.05,
        ]
        rows.append(
            {
                "Landmark": f"{r.landmark} h",
                "ΔAUROC": f"{r.delta_auroc:+.4f}",
                "95% CI": f"[{r.ci_low:+.4f}, {r.ci_high:+.4f}]",
                "CI > 0": "✅" if checks[0] else "❌",
                "≥ 0.01": "✅" if checks[1] else "❌",
                "Brier": "✅" if checks[2] else "❌",
                "Calibration": "✅" if checks[3] else "❌",
                "Verdict": "Met" if all(checks) else "Not met",
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(
        "All four checks must pass. The rule was frozen on 2026-10-29, before the test set was "
        "opened, so it cannot be bent to fit the results."
    )

st.divider()
a, b = st.columns(2, gap="large")
with a:
    calib = ui.table("calibration")
    fig = go.Figure()
    top = max(calib["predicted"].max(), calib["observed"].max()) * 1.05
    fig.add_trace(
        go.Scatter(
            x=[0, top],
            y=[0, top],
            mode="lines",
            line=dict(color="#CBD5E1", dash="dash"),
            name="Perfect",
            hoverinfo="skip",
        )
    )
    for model, d in calib.groupby("model"):
        fig.add_trace(
            go.Scatter(
                x=d["predicted"],
                y=d["observed"],
                name=model,
                mode="lines+markers",
                line=dict(color=ui.MODEL_COLORS[model], width=3),
            )
        )
    fig.update_layout(title="Calibration at 24 h (gradient boosting)")
    fig.update_xaxes(title="Predicted risk", tickformat=".0%")
    fig.update_yaxes(title="Observed death rate", tickformat=".0%")
    ui.chart(fig, 400)
    st.caption(
        "Each dot is one tenth of the test patients. On the diagonal: risks mean what they say."
    )
with b:
    dc = ui.table("decision_curve")
    fig = go.Figure()
    for col, color, dash in [
        ("M1", ui.MODEL_COLORS["M1"], "solid"),
        ("M2", ui.MODEL_COLORS["M2"], "solid"),
        ("M3", ui.MODEL_COLORS["M3"], "solid"),
        ("Alert everyone", "#94A3B8", "dash"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=dc["threshold"],
                y=dc[col],
                name=col,
                line=dict(color=color, width=3 if col != "Alert everyone" else 1.5, dash=dash),
            )
        )
    fig.add_hline(y=0, line_color=ui.INK, line_width=1)
    fig.update_layout(title="Decision curve at 24 h: is an alert worth it?")
    fig.update_xaxes(title="Risk threshold for an alert", tickformat=".0%")
    fig.update_yaxes(title="Net benefit", range=[-0.01, 0.16])
    ui.chart(fig, 400)
    st.caption("Higher is better. A model helps where its line is above 'alert everyone' and zero.")

with st.expander("All test-set metrics", icon=":material/table:"):
    st.dataframe(metrics.drop(columns="algorithm").round(3), hide_index=True)

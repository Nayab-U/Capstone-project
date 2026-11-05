"""Overview: the question, the answer, and the headline numbers."""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

k = ui.meta()["kpis"]
ui.hero(
    "Health RWE Patient Journey Intelligence Platform · PhysioNet 2012 · 11,888 ICU stays",
    "Do early ICU trajectories add information beyond admission data?",
    "We compared three nested models at 6, 12 and 24 hours: what is known on arrival (M1), plus "
    "the "
    "latest value of every measurement (M2), plus the full trajectory: trends, variability and "
    "extremes (M3). The test set (3,967 patients) stayed locked until every choice was frozen.",
)
ui.banner()

ui.kpi_row(
    [
        ("Patients studied", f"{k['cohort']:,}", f"{k['train']:,} train · {k['test']:,} test"),
        ("In-hospital deaths", f"{k['deaths_pct']:.1f}%", "about 1 in 7 patients"),
        ("Best model AUROC", f"{k['best_auroc']:.3f}", "M3 at 24 h, test set"),
        ("SAPS-I benchmark", f"{k['saps_auroc']:.3f}", "established ICU severity score"),
    ]
)
st.space("small")

left, right = st.columns([5, 7], gap="large")
with left:
    st.markdown("#### The answer")
    st.html(
        '<div class="hl-answer"><b>Keeping the latest values up to date matters far more than '
        "modelling the whole curve.</b><br><br>Newer numbers (M2 over M1) add <b>+0.02 to "
        "+0.07</b> "
        "AUROC, more with every hour. The trajectory itself (M3 over M2) adds at most "
        "<b>+0.013</b>. By the pre-registered decision rule, that is <b>no meaningful added value "
        "at 6, 12 or 24 h</b>. At 12 h, the gain was reliable but failed the calibration "
        "condition.</div>"
    )
    st.space("small")
    st.markdown("#### The three models")
    for name, text in [
        (
            "M1 · Admission snapshot",
            "Age, sex, size, ICU type and the first value of every measurement.",
        ),
        ("M2 · Latest state", "M1 plus the most recent value of every measurement at hour T."),
        (
            "M3 · Trajectory",
            "M2 plus slopes, changes, variability, extremes and measurement counts.",
        ),
    ]:
        st.html(
            f'<div class="hl-card" style="margin-bottom:.6rem"><b>{name}</b>'
            f'<div class="hl-muted">{text}</div></div>'
        )

with right:
    deltas = ui.table("test_deltas_mortality").query("algorithm == 'hgb'")
    colors = {"M2 − M1": "#3B82F6", "M3 − M2": "#0E7C7B", "M3 − M3_nofreq": "#8B5CF6"}
    names = {
        "M2 − M1": "Newer values (M2 − M1)",
        "M3 − M2": "Trajectory (M3 − M2)",
        "M3 − M3_nofreq": "Measurement counts",
    }
    fig = go.Figure()
    for i, (comp, d) in enumerate(deltas.groupby("comparison", sort=False)):
        x = d["landmark"] + (i - 1) * 0.6
        fig.add_trace(
            go.Scatter(
                x=x,
                y=d["delta_auroc"],
                mode="lines+markers",
                name=names[comp],
                line=dict(color=colors[comp], width=3),
                marker=dict(size=9),
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=d["ci_high"] - d["delta_auroc"],
                    arrayminus=d["delta_auroc"] - d["ci_low"],
                    thickness=1.6,
                    width=0,
                ),
                hovertemplate="%{y:+.3f} AUROC<extra>" + names[comp] + "</extra>",
            )
        )
    fig.add_hline(
        y=0.01,
        line_dash="dot",
        line_color=ui.MUTED,
        annotation_text="pre-registered minimum (0.01)",
        annotation_position="top left",
    )
    fig.add_hline(y=0, line_color=ui.INK, line_width=1)
    fig.update_layout(title="Information gain on the test set (gradient boosting, 95% CI)")
    fig.update_xaxes(title="Hours since ICU admission", tickvals=[6, 12, 24])
    fig.update_yaxes(title="ΔAUROC")
    ui.chart(fig, 420)
    st.caption(
        "Each point is the difference in AUROC between two models on the same 3,967 test patients, "
        "with a 95% bootstrap confidence interval. Points above the dotted line, with intervals "
        "above zero, would count as meaningful."
    )

st.divider()
c1, c2, c3 = st.columns(3, gap="large")
c1.markdown("##### 🧠 What drives risk")
c1.markdown(
    "GCS (alertness), kidney markers (BUN, urine), breathing and age dominate. See **Key drivers**."
)
c2.markdown(
    "Every extra hour of data helps: in-hospital death AUROC rises from 0.76 at 2 h to 0.88 at "
    "48 h. See **Prediction timeline**."
)
c3.markdown("##### 🩺 Try it")
c3.markdown(
    "Enter 7 key measurements and see four risks with their reasons. See **Risk calculator**."
)

"""Prediction timeline: how well each outcome can be predicted after 2, 6, 12, 24 and 48 hours."""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

meta = ui.meta()
test = ui.table("timeline_test_metrics")

ui.hero(
    "Prediction timeline",
    "How long do we need to watch, and what can we predict?",
    "Four outcomes predicted at five checkpoints. Each model sees only the data collected up to "
    "its "
    "checkpoint, and every number comes from the 3,967 locked test patients. This timeline is an "
    "exploratory extension made after the main verdict.",
)
ui.banner()

c1, c2 = st.columns([3, 2])
chosen = c1.pills(
    "Outcomes",
    list(meta["outcomes"]),
    selection_mode="multi",
    default=list(meta["outcomes"]),
    format_func=meta["outcomes"].get,
)
model = c2.segmented_control(
    "Model",
    ["M3", "M2"],
    default="M3",
    required=True,
    format_func={"M3": "M3 · trajectory", "M2": "M2 · latest values"}.get,
)

fig = go.Figure()
for outcome in chosen:
    d = test.query("outcome == @outcome and model == @model").sort_values("landmark")
    color = ui.OUTCOME_COLORS[outcome]
    fig.add_trace(
        go.Scatter(
            x=list(d["landmark"]) + list(d["landmark"])[::-1],
            y=list(d["ci_high"]) + list(d["ci_low"])[::-1],
            fill="toself",
            mode="lines",
            fillcolor=ui.hex_to_rgba(color, 0.12),
            line=dict(width=0),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=d["landmark"],
            y=d["auroc"],
            mode="lines+markers",
            name=meta["outcomes"][outcome],
            line=dict(color=color, width=3),
            marker=dict(size=9),
            customdata=d[["ci_low", "ci_high", "prevalence"]],
            hovertemplate="%{x} h: AUROC %{y:.3f} [%{customdata[0]:.3f}, %{customdata[1]:.3f}]"
            "<br>event rate %{customdata[2]:.1%}<extra>%{fullData.name}</extra>",
        )
    )
    m1 = test.query("outcome == @outcome and model == 'M1'")
    if len(m1):
        fig.add_hline(y=float(m1["auroc"].iloc[0]), line_dash="dot", line_color=color, opacity=0.6)
fig.update_xaxes(title="Hours of data collected since ICU admission", tickvals=meta["landmarks"])
fig.update_yaxes(title="AUROC (test set)")
fig.update_layout(title="Discrimination over time, 95% CI (dotted: admission snapshot M1)")
ui.chart(fig, 460)

st.markdown("#### At a glance")
heat = test.query("model == @model").pivot(index="outcome", columns="landmark", values="auroc")
heat = heat.loc[list(meta["outcomes"])]
hm = go.Figure(
    go.Heatmap(
        z=heat.values,
        x=[f"{h} h" for h in heat.columns],
        y=[meta["outcomes"][o] for o in heat.index],
        colorscale=[[0, "#FEE2E2"], [0.5, "#FEF9C3"], [1, "#CCFBF1"]],
        zmin=0.65,
        zmax=0.9,
        text=heat.round(3).values,
        texttemplate="%{text}",
        showscale=False,
        hovertemplate="%{y} at %{x}: AUROC %{z:.3f}<extra></extra>",
    )
)
hm.update_yaxes(autorange="reversed")
ui.chart(hm, 230, legend=False, margin=dict(l=10, r=10, t=10, b=10))

with st.expander("Full table", icon=":material/table:"):
    show = test.assign(outcome=test["outcome"].map(meta["outcomes"]))
    st.dataframe(
        show[
            [
                "outcome",
                "landmark",
                "model",
                "prevalence",
                "auroc",
                "ci_low",
                "ci_high",
                "auprc",
                "brier",
                "cal_slope",
            ]
        ].round(3),
        hide_index=True,
    )
st.caption(
    "AUROC: the chance that a patient with the outcome gets a higher risk than one without (0.5 is "
    "a coin flip). Stay outcomes are for survivors only. Hyperparameters at 2 h and 48 h borrow "
    "the "
    "tuned settings of 6 h and 24 h."
)

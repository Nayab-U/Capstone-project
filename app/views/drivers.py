"""Key drivers: which variables matter, and what happens when we take them away."""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

OUTCOMES = {
    "In-hospital death": "out-In-hospital_death",
    "Prolonged stay (> 17 days)": "prolonged_stay",
}
LABELS = {k: v["label"] for k, v in ui.meta()["inputs"].items()} | {
    "Age": "Age",
    "ICUType": "ICU type",
    "Weight": "Weight",
    "Height": "Height",
    "Gender": "Sex",
}

ui.hero(
    "Key drivers",
    "What moves the risk, and what if it were missing?",
    "SHAP splits each prediction into one contribution per variable, like splitting a bill fairly. "
    "Then we remove the strongest variable, retrain, see what takes its place, and repeat. "
    "Model: gradient boosting M3 at 24 h, cross-validated on the training set.",
)
ui.banner()

name = st.segmented_control("Outcome", list(OUTCOMES), default="In-hospital death", required=True)
col = OUTCOMES[name]
shares = ui.table("importance").set_index("variable")[name].sort_values(ascending=False)

left, right = st.columns([5, 6], gap="large")
with left:
    n = st.slider("Variables shown", 6, 25, 12)
    top = shares.head(n)[::-1]
    key = shares.index[shares >= 3][:10]
    fig = go.Figure(
        go.Bar(
            x=top.values,
            y=[LABELS.get(v, v) for v in top.index],
            orientation="h",
            marker_color=[ui.TEAL if v in key else "#CBD5E1" for v in top.index],
            text=[f"{x:.1f}%" for x in top.values],
            textposition="outside",
            hovertemplate="%{y}: %{x:.1f}% of total importance<extra></extra>",
        )
    )
    fig.update_layout(title="Share of total importance (mean |SHAP|)")
    fig.update_xaxes(title="%", range=[0, top.max() * 1.25])
    ui.chart(fig, 30 * n + 120, legend=False)
    st.caption(f"Teal: the {len(key)} key variables (≥ 3% of importance each).")

with right:
    greedy = ui.table(f"remove_greedy_{col}")
    ticks = ["all"] + [f"−{v}" for v in greedy["removed"][1:]]
    fig = go.Figure(
        go.Scatter(
            x=ticks,
            y=greedy["auroc"],
            mode="lines+markers",
            line=dict(color=ui.TEAL, width=3),
            marker=dict(size=10),
            customdata=greedy[["new_top", "new_top_share"]],
            hovertemplate="AUROC %{y:.3f}<br>new top variable: %{customdata[0]} "
            "(%{customdata[1]:.1f}%)<extra></extra>",
        )
    )
    fig.update_layout(title="Remove the top variable, re-rank, remove the next")
    fig.update_xaxes(title="Variables removed (cumulative)", tickangle=-35)
    fig.update_yaxes(title="CV AUROC")
    ui.chart(fig, 420, legend=False)
    g = greedy.set_index("step")
    st.html(
        f'<div class="hl-answer">Without <b>{LABELS.get(g.loc[1, "removed"], g.loc[1, "removed"])}'
        f"</b>, AUROC goes from <b>{g.loc[0, 'auroc']:.3f}</b> to <b>{g.loc[1, 'auroc']:.3f}</b> "
        f"(−{g.loc[0, 'auroc'] - g.loc[1, 'auroc']:.3f}), and <b>{g.loc[1, 'new_top']}</b> takes "
        f"first place. After removing ten variables, AUROC is still <b>{g['auroc'].iloc[-1]:.3f}"
        "</b>: the remaining measurements carry overlapping information.</div>"
    )

st.divider()
a, b = st.columns(2, gap="large")
with a:
    each = ui.table(f"remove_each_{col}").sort_values("auroc_loss")
    fig = go.Figure(
        go.Bar(
            x=each["auroc_loss"],
            y=[LABELS.get(v, v) for v in each["variable"]],
            orientation="h",
            marker_color="#F59E0B",
            hovertemplate="%{y}: −%{x:.4f} AUROC<extra></extra>",
        )
    )
    fig.update_layout(title="Remove one at a time: what is unique to each")
    fig.update_xaxes(title="AUROC lost")
    ui.chart(fig, 380, legend=False)
with b:
    keep = ui.table(f"keep_top_{col}")
    full = greedy.loc[0, "auroc"]
    fig = go.Figure()
    for kind, color in [("all features", ui.TEAL), ("latest value only", "#3B82F6")]:
        d = keep[keep["inputs"] == kind]
        fig.add_trace(
            go.Scatter(
                x=d["k"],
                y=d["auroc"],
                name=kind,
                mode="lines+markers",
                line=dict(color=color, width=3),
            )
        )
    fig.add_hline(y=full, line_dash="dot", line_color=ui.INK, annotation_text=f"full M3 {full:.3f}")
    fig.update_layout(title="How few variables are enough?")
    fig.update_xaxes(title="Measurements kept (k)")
    fig.update_yaxes(title="CV AUROC")
    ui.chart(fig, 380)
st.caption(
    "Importance is about what the model uses, not about causes. Redundant variables (for example "
    "the "
    "three blood pressures) can each look unimportant alone while still carrying signal together."
)

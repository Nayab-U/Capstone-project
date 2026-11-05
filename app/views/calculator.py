"""Risk calculator: four risks for one patient, from 7 key measurements (more on request)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import shap
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

meta = ui.meta()
inputs = meta["inputs"]
models = ui.calculators()
calc_metrics = ui.table("calculator_metrics")
ICU = {int(k): v for k, v in meta["icu_types"].items()}
WHO = {
    "death_7d": "All patients",
    "out-In-hospital_death": "All patients",
    "stay_over_7d": "If the patient survives",
    "prolonged_stay": "If the patient survives",
}


# ---- Example patients (fill the form) ----------------------------------------------------------


def load_example(kind: str) -> None:
    for v in meta["main"]:
        key = {"survivor": "survivor_median", "death": "death_median"}.get(kind, "median")
        st.session_state[f"in_{v}"] = round(inputs[v][key], 1)
    for v in meta["extra"]:
        st.session_state[f"in_{v}"] = None
    st.session_state["age"] = {"survivor": 62, "death": 76}.get(kind, 65)
    st.session_state["vent"] = kind == "death"


def clear_form() -> None:
    for v in meta["main"] + meta["extra"]:
        st.session_state[f"in_{v}"] = None


if "age" not in st.session_state:
    load_example("typical")

ui.hero(
    "Risk calculator",
    "Four risks for one patient, with the reasons",
    "Choose how many hours of data the patient has, enter the latest value of each measurement, "
    "and the models estimate the risk of dying (within 7 days, and in hospital) and of a long ICU "
    "stay. Leave a field empty if it was not measured.",
)
ui.banner()


def number(v: str, container) -> float | None:
    info = inputs[v]
    normal = info["normal"]
    normal_txt = f"Normal: {normal[0]:g}–{normal[1]:g} {info['unit']}. " if normal else ""
    step = 0.1 if info["max"] <= 20 else 1.0
    fmt = "%.1f" if step < 1 else "%.0f"
    return container.number_input(
        f"{info['label']} ({info['unit']})" if info["unit"] else info["label"],
        min_value=float(info["min"]),
        max_value=float(info["max"]),
        step=step,
        format=fmt,
        key=f"in_{v}",
        placeholder="not measured",
        help=f"{info['meaning']}. {normal_txt}Measured in {info['measured_pct']:.0f}% of patients "
        "by 24 h.",
    )


form, results = st.columns([5, 7], gap="large")

with form:
    with st.container(border=True):
        st.html('<div class="hl-step">Step 1 · Timing</div>')
        hours = st.segmented_control(
            "Hours of data since ICU admission",
            options=meta["landmarks"],
            default=24,
            format_func=lambda h: f"{h} h",
            required=True,
            help="Enter the most recent value of each measurement up to this hour. Later "
            "checkpoints use models trained on more hours of data.",
        )
        st.html('<div class="hl-step" style="margin-top:.6rem">Step 2 · Patient</div>')
        c1, c2 = st.columns(2)
        age = c1.number_input("Age (years)", 18, 90, key="age")
        sex = c2.segmented_control("Sex", ["Female", "Male"], default="Male", required=True)
        icu = st.selectbox("ICU type", list(ICU), index=2, format_func=ICU.get)
        c3, c4 = st.columns(2)
        height = c3.number_input("Height (cm)", 100.0, 250.0, value=None, placeholder="unknown")
        weight = c4.number_input("Weight (kg)", 20.0, 300.0, value=None, placeholder="unknown")

    with st.container(border=True):
        st.html('<div class="hl-step">Step 3 · Key measurements (latest values)</div>')
        b1, b2, b3 = st.columns(3)
        b1.button(
            "Low risk",
            icon=":material/sentiment_satisfied:",
            on_click=load_example,
            args=("survivor",),
            width="stretch",
        )
        b2.button(
            "High risk",
            icon=":material/warning:",
            on_click=load_example,
            args=("death",),
            width="stretch",
        )
        b3.button("Clear", on_click=clear_form, width="stretch", type="tertiary")
        values = {}
        cols = st.columns(2)
        for i, v in enumerate(meta["main"]):
            values[v] = number(v, cols[i % 2])
        vent = st.toggle(
            "On mechanical ventilation",
            key="vent",
            help="Ventilated patients usually have no respiratory rate charted.",
        )

    with st.expander("More measurements for a detailed prediction", icon=":material/tune:"):
        st.caption(
            "Optional. Filling in any of these switches to the detailed model, which uses all 37 "
            "measurements. Empty fields count as not measured."
        )
        groups = {}
        for v in meta["extra"]:
            groups.setdefault(inputs[v]["group"], []).append(v)
        tabs = st.tabs(list(groups))
        for tab, (group, variables) in zip(tabs, groups.items(), strict=True):
            cols = tab.columns(2)
            for i, v in enumerate(variables):
                values[v] = number(v, cols[i % 2])

detailed = any(values.get(v) is not None for v in meta["extra"])
kind = "detailed" if detailed else "quick"


def patient_row(columns: list[str]) -> pd.DataFrame:
    row = dict.fromkeys(columns, np.nan)
    row.update(
        {
            "Age": age,
            "Gender": 1.0 if sex == "Male" else 0.0,
            "Height": height if height is not None else np.nan,
            "Weight": weight if weight is not None else np.nan,
        }
    )
    for code, name in ICU.items():
        row[f"ICU_{name.replace(' ', '_')}"] = float(code == icu)
    for v, value in values.items():
        if f"{v}__last" in row and value is not None:
            row[f"{v}__last"] = float(value)
    if "MechVent__last" in row:
        row["MechVent__last"] = 1.0 if vent else np.nan
    return pd.DataFrame([row], columns=columns)


@st.cache_resource
def explainer(key: tuple):
    return shap.TreeExplainer(models[key]["pipeline"].named_steps["model"])


def explain(key: tuple, X: pd.DataFrame) -> pd.Series:
    pipe = models[key]["pipeline"]
    keep = pipe.named_steps["drop_sparse"].keep_
    values = explainer(key).shap_values(pipe.named_steps["drop_sparse"].transform(X))[0]
    contrib = pd.Series(values, index=X.columns[keep])
    icu_cols = [c for c in contrib.index if c.startswith("ICU_")]
    contrib["ICUType"] = contrib[icu_cols].sum()
    return contrib.drop(icu_cols)


def readable(feature: str, X: pd.DataFrame) -> str:
    if feature == "ICUType":
        return f"ICU: {ICU[icu]}"
    if feature == "Gender":
        return f"Sex: {sex}"
    var = feature.split("__")[0]
    value = X[feature].iloc[0]
    label = inputs.get(var, {}).get("label", var)
    if feature == "MechVent__last":
        return "Ventilated" if value == 1 else "Not ventilated"
    if pd.isna(value):
        return f"{label}: not measured"
    unit = inputs.get(var, {}).get("unit", "")
    unit = "" if any(ch.isdigit() for ch in unit) else unit  # e.g. GCS "3-15" is a scale
    return f"{label} = {value:g} {unit}".strip()


with results:
    st.html(
        f'<div class="hl-step">Results · {hours} h checkpoint · '
        f"{'detailed model (all measurements)' if detailed else 'quick model (7 key measurements)'}"
        "</div>"
    )
    risks, averages, aurocs = {}, {}, {}
    for outcome in meta["outcomes"]:
        key = (hours, outcome, kind)
        X = patient_row(models[key]["columns"])
        risks[outcome] = (float(models[key]["pipeline"].predict_proba(X)[0, 1]), X)
        m = calc_metrics.query("landmark == @hours and outcome == @outcome and kind == @kind")
        averages[outcome], aurocs[outcome] = m["prevalence"].iloc[0], m["auroc"].iloc[0]

    # Overall colour of the patient: the worse of the two death risks.
    deaths = ["out-In-hospital_death", "death_7d"]
    worst = max(deaths, key=lambda o: risks[o][0] / averages[o])
    label, _, _ = ui.risk_level(risks[worst][0], averages[worst])
    ratio = risks[worst][0] / averages[worst]
    ui.status_banner(
        label,
        f"{meta['outcomes'][worst]}: {risks[worst][0]:.0%}, {ratio:.1f}x the average patient "
        f"({averages[worst]:.0%}).",
    )
    ui.risk_legend()

    cards = st.columns(2)
    for i, outcome in enumerate(meta["outcomes"]):
        risk = risks[outcome][0]
        cards[i % 2].html(
            ui.risk_card(
                meta["outcomes"][outcome], WHO[outcome], risk, averages[outcome], aurocs[outcome]
            )
        )

    st.space("small")
    with st.container(border=True):
        target = st.segmented_control(
            "Why this risk?",
            options=list(meta["outcomes"]),
            default="out-In-hospital_death",
            format_func=meta["outcomes"].get,
            required=True,
        )
        risk, X = risks[target]
        contrib = explain((hours, target, kind), X)
        top = contrib.reindex(contrib.abs().sort_values(ascending=False).index).head(9)[::-1]
        labels = [readable(f, X) for f in top.index]
        fig = go.Figure(
            go.Bar(
                x=top.values,
                y=labels,
                orientation="h",
                marker_color=[ui.UP if v > 0 else ui.DOWN for v in top.values],
                hovertemplate="%{y}<br>effect %{x:+.2f} (log-odds)<extra></extra>",
            )
        )
        fig.add_vline(x=0, line_color=ui.INK, line_width=1)
        fig.update_xaxes(title="← lowers risk      ·      raises risk →")
        ui.chart(fig, 360, legend=False)
        st.caption(
            "SHAP contributions on the log-odds scale: how far each input moves this patient's "
            "risk away from the average patient. Red raises the risk, teal lowers it. "
            "These are associations learned from data, not causes."
        )

    q = calc_metrics.query("landmark == @hours and kind == @kind")
    with st.expander("How accurate is this calculator?", icon=":material/verified:"):
        show = q.assign(outcome=q["outcome"].map(meta["outcomes"]))[
            ["outcome", "auroc", "ci_low", "ci_high", "brier", "cal_slope"]
        ]
        st.dataframe(
            show,
            hide_index=True,
            column_config={
                "outcome": "Outcome",
                "auroc": st.column_config.NumberColumn("AUROC (test)", format="%.3f"),
                "ci_low": st.column_config.NumberColumn("95% CI low", format="%.3f"),
                "ci_high": st.column_config.NumberColumn("95% CI high", format="%.3f"),
                "brier": st.column_config.NumberColumn("Brier", format="%.3f"),
                "cal_slope": st.column_config.NumberColumn("Calibration slope", format="%.2f"),
            },
        )
        st.caption(
            "Scored once on the 3,967 test patients (set c), never used for training. "
            "The calculator uses only the latest values; this project found that trends add little."
        )

"""Ward view: test patients colour-coded by predicted risk, and how the colours change over time."""

import plotly.graph_objects as go
import streamlit as st

import dashboard_ui as ui

if not ui.data_ready():
    st.stop()

meta = ui.meta()
ward = ui.table("ward")
averages = (
    ui.table("calculator_metrics")
    .query("kind == 'quick'")
    .set_index(["landmark", "outcome"])["prevalence"]
)

ui.hero(
    "Ward view",
    "Every patient, colour-coded by risk",
    "The quick calculator (7 key measurements) applied to the 3,967 locked test patients. "
    "Each tile is one patient with an anonymous bed number. Colours compare each risk with the "
    "average patient. Switch on 'Reveal outcomes' to check the colours against the real "
    "outcomes.",
)
ui.banner()

c1, c2, c3, c4 = st.columns([3, 3, 2.6, 2.4], vertical_alignment="bottom")
hours = c1.segmented_control("Checkpoint", meta["landmarks"], default=24, required=True,
                             format_func=lambda h: f"{h} h")  # fmt: skip
outcome = c2.selectbox("Outcome", list(meta["outcomes"]), index=1,
                       format_func=meta["outcomes"].get)  # fmt: skip
icu = c3.multiselect("ICU type", sorted(ward["icu"].unique()), placeholder="All ICU types")
reveal = c4.toggle("Reveal outcomes", help="Mark patients who actually had the outcome.")

avg = averages[(hours, outcome)]
d = ward.query("landmark == @hours and outcome == @outcome").copy()
if icu:
    d = d[d["icu"].isin(icu)]
d["band"] = ui.band_of(d["risk"], avg)

# ---- How well do the colours work? -------------------------------------------------------------
st.markdown(f"#### {meta['outcomes'][outcome]} at {hours} h: {len(d):,} patients")
ui.risk_legend()
summary = d.groupby("band", observed=False).agg(patients=("bed", "size"), rate=("actual", "mean"))
cols = st.columns(4)
for col, band in zip(cols, ui.BAND_NAMES, strict=True):
    n, rate = summary.loc[band, "patients"], summary.loc[band, "rate"]
    color = ui.BAND_COLORS[band]
    col.html(
        f'<div class="hl-card hl-kpi" style="border-top:5px solid {color}">'
        f'<div class="label" style="color:{color}">{band} risk</div>'
        f'<div class="value">{n:,}</div>'
        f'<div class="sub">patients · actual rate <b>{rate:.0%}</b></div></div>'
        if n
        else f'<div class="hl-card hl-kpi"><div class="label">{band} risk</div>'
        '<div class="value">0</div><div class="sub">patients</div></div>'
    )
st.caption(
    f"Average patient: {avg:.0%}. 'Actual rate' is the share of patients in each colour who really "
    "had the outcome. It should rise from green to red, and it does."
)

# ---- The ward ----------------------------------------------------------------------------------
st.markdown("#### The ward")
s1, s2 = st.columns([3, 2], vertical_alignment="bottom")
order = s1.segmented_control("Show", ["Highest risk first", "Random sample"],
                             default="Highest risk first", required=True)  # fmt: skip
n_show = s2.slider("Number of beds", 24, 120, 60, step=12)
show = (
    d.sort_values("risk", ascending=False)
    if order == "Highest risk first"
    else d.sample(frac=1, random_state=1)
).head(n_show)

tiles = []
for r in show.itertuples():
    fg, bg = ui.BAND_COLORS[r.band], ui.BAND_TINTS[r.band]
    mark = '<span class="died" title="Had the outcome">●</span>' if reveal and r.actual == 1 else ""
    tiles.append(
        f'<div class="hl-bed" style="background:{bg};color:{fg};border-left:5px solid {fg}">'
        f'{mark}<div class="bed">Bed {r.bed}</div><div class="risk">{r.risk:.0%}</div>'
        f'<div class="meta">{r.icu.replace(" Recovery", "")} · {r.age:.0f} y</div></div>'
    )
st.html(f'<div class="hl-ward">{"".join(tiles)}</div>')
if reveal:
    st.caption("● marks patients who actually had the outcome.")

# ---- Time lapse: the whole ward and one patient ------------------------------------------------
st.divider()
left, right = st.columns(2, gap="large")
with left:
    all_t = ward.query("outcome == @outcome")
    if icu:
        all_t = all_t[all_t["icu"].isin(icu)]
    avg_t = all_t["landmark"].map({t: averages[(t, outcome)] for t in meta["landmarks"]})
    all_t = all_t.assign(band=ui.band_of(all_t["risk"], avg_t))
    share = all_t.groupby(["landmark", "band"], observed=False).size().unstack().fillna(0)
    share = 100 * share.div(share.sum(axis=1), axis=0)
    fig = go.Figure()
    for band in ui.BAND_NAMES:
        fig.add_trace(go.Bar(x=[f"{h} h" for h in share.index], y=share[band], name=band,
                             marker_color=ui.BAND_COLORS[band],
                             hovertemplate="%{x}: %{y:.0f}% of patients<extra>" + band
                             + "</extra>"))  # fmt: skip
    fig.update_layout(barmode="stack", title="Time lapse: the ward's colours by checkpoint")
    fig.update_yaxes(title="% of patients", range=[0, 100])
    ui.chart(fig, 380)
    st.caption("With more hours of data, more patients move into clear green or red groups.")

with right:
    bed = st.number_input("Follow one patient: bed number", 1, int(ward["bed"].max()),
                          int(show["bed"].iloc[0]))  # fmt: skip
    path = ward.query("bed == @bed").sort_values("landmark")
    info = path.iloc[0]
    fig = go.Figure()
    for o in meta["outcomes"]:
        p = path[path["outcome"] == o]
        fig.add_trace(go.Scatter(x=p["landmark"], y=p["risk"], mode="lines+markers",
                                 name=meta["outcomes"][o], line=dict(width=3,
                                 color=ui.OUTCOME_COLORS[o]), marker=dict(size=9)))  # fmt: skip
    fig.update_layout(title=f"Bed {bed} · {info['icu']} · {info['age']:.0f} years")
    fig.update_xaxes(title="Hours since ICU admission", tickvals=meta["landmarks"])
    fig.update_yaxes(title="Predicted risk", tickformat=".0%")
    ui.chart(fig, 380)
    outcomes = path.drop_duplicates("outcome").set_index("outcome")["actual"]
    happened = [meta["outcomes"][o] for o, v in outcomes.items() if v == 1]
    if reveal:
        st.caption("What happened: " + (", ".join(happened) if happened else "none of the four."))
    else:
        st.caption("Switch on 'Reveal outcomes' to see this patient's real outcome.")

st.caption(
    "Bed numbers are random labels, not record IDs. Stay outcomes are predicted for everyone "
    "but only defined for survivors. Research prototype: not for decisions about real patients."
)

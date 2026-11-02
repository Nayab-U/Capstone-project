"""Helpers for the HELIOS Week 1 EDA (notebooks/02-HELIOS.ipynb).

Every function that looks at time-series data takes an hour limit and only uses rows recorded
up to that hour, the same rule the models will follow at each landmark.
"""

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.config import ICU_TYPES, ID, LABS, TARGET, VITALS

TIME_VARYING = VITALS + LABS
OUTCOME_LABELS = {0: "Survived", 1: "Died"}
OUTCOME_COLORS = {0: "#4C72B0", 1: "#DD8452"}  # same colours as 01-EDA


def up_to_hour(long: pd.DataFrame, hours: float) -> pd.DataFrame:
    """Rows recorded at or before `hours`. Nothing later may be used for that landmark."""
    return long[long["hours"] <= hours]


def measurement_counts(long: pd.DataFrame, hours: float, variables=TIME_VARYING) -> pd.DataFrame:
    """Number of measurements of each variable per patient in hours 0 to `hours`.

    Patients with no measurement at all in the window get 0, not NaN.
    """
    counts = up_to_hour(long, hours).groupby(ID)[variables].count()
    return counts.reindex(long[ID].unique(), fill_value=0)


def coverage_by_window(long: pd.DataFrame, windows: list[float], variables=TIME_VARYING):
    """Share of patients (%) with at least one measurement of each variable, per window."""
    return pd.DataFrame(
        {f"0-{w} h": 100 * measurement_counts(long, w, variables).gt(0).mean() for w in windows}
    )


def measurement_frequency_by_outcome(
    long: pd.DataFrame, outcome: pd.Series, windows: list[float], variables=TIME_VARYING
) -> pd.DataFrame:
    """Mean number of measurements per patient for survivors and non-survivors, per window.

    A ratio above 1 means non-survivors were measured more often than survivors.
    """
    tables = []
    for w in windows:
        counts = measurement_counts(long, w, variables)
        means = counts.groupby(outcome.reindex(counts.index)).mean().T
        tables.append(
            pd.DataFrame(
                {"window": f"0-{w} h", "survived": means[0], "died": means[1]}
            ).rename_axis("variable")
        )
    freq = pd.concat(tables).reset_index()
    freq["ratio"] = freq["died"] / freq["survived"]
    return freq


def first_values(long: pd.DataFrame, hours: float, variables=TIME_VARYING) -> pd.DataFrame:
    """First recorded value of each variable in hours 0 to `hours` (the M1 snapshot)."""
    return up_to_hour(long, hours).groupby(ID)[variables].first()


def last_values(long: pd.DataFrame, hours: float, variables=TIME_VARYING) -> pd.DataFrame:
    """Most recent value of each variable at hour `hours` (the M2 latest state)."""
    return up_to_hour(long, hours).groupby(ID)[variables].last()


def univariable_auroc(values: pd.DataFrame, y: pd.Series) -> pd.Series:
    """AUROC of each column on its own, among patients where it is not missing.

    Direction is ignored (0.4 becomes 0.6), so the number only says how well the variable
    separates the two groups, not which way.
    """
    result = {}
    for col in values.columns:
        known = values[col].notna()
        target = y.reindex(values.index)[known]
        if target.nunique() < 2:
            continue
        auc = roc_auc_score(target, values.loc[known, col])
        result[col] = max(auc, 1 - auc)
    return pd.Series(result).sort_values(ascending=False)


def trajectory_bands(
    long: pd.DataFrame,
    outcome: pd.Series,
    variables: list[str],
    max_hours: float = 24,
    bin_hours: float = 2,
) -> pd.DataFrame:
    """Median and interquartile range of each variable over time, by outcome group.

    Each patient is first summarised per time bin (mean; Urine is summed because it is a
    volume), so patients with many measurements do not count more than others. Returns one row
    per variable, outcome and bin, with columns hour_mid, q25, median, q75 and n_patients.
    """
    window = up_to_hour(long, max_hours).copy()
    n_bins = int(max_hours / bin_hours)
    # A measurement at exactly max_hours belongs to the last bin.
    window["hour_start"] = (window["hours"] // bin_hours).clip(upper=n_bins - 1) * bin_hours

    agg = {v: "mean" for v in variables}
    if "Urine" in agg:
        agg["Urine"] = lambda s: s.sum(min_count=1)
    per_patient = window.groupby([ID, "hour_start"]).agg(agg).reset_index()
    per_patient["outcome"] = per_patient[ID].map(outcome)

    tidy = per_patient.melt(
        id_vars=[ID, "hour_start", "outcome"], value_vars=variables, var_name="variable"
    ).dropna(subset=["value"])
    g = tidy.groupby(["variable", "outcome", "hour_start"])["value"]
    bands = pd.DataFrame(
        {
            "q25": g.quantile(0.25),
            "median": g.median(),
            "q75": g.quantile(0.75),
            "n_patients": g.size(),
        }
    ).reset_index()
    bands.insert(3, "hour_mid", bands["hour_start"] + bin_hours / 2)
    return bands


def plot_trajectories(
    bands: pd.DataFrame,
    variables: list[str],
    ncols: int = 3,
    title: str = "",
    landmarks: list[float] = (),
    shade_from: float | None = None,
):
    """Small multiples: median line and IQR band for survivors and non-survivors.

    `landmarks` draws a dashed line at each prediction hour; `shade_from` greys out the hours
    from that point on (used to mark data the models never see).
    """
    nrows = -(-len(variables) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(5 * ncols, 3.2 * nrows), squeeze=False)
    for ax, var in zip(axes.flat, variables, strict=False):
        for outcome, label in OUTCOME_LABELS.items():
            d = bands[(bands["variable"] == var) & (bands["outcome"] == outcome)]
            color = OUTCOME_COLORS[outcome]
            ax.plot(d["hour_mid"], d["median"], color=color, label=label, lw=2)
            ax.fill_between(d["hour_mid"], d["q25"], d["q75"], color=color, alpha=0.2, lw=0)
        for hour in landmarks:
            ax.axvline(hour, color="grey", ls="--", lw=1)
        if shade_from is not None:
            ax.axvspan(shade_from, ax.get_xlim()[1], color="grey", alpha=0.12, lw=0)
        ax.set_title(var)
        ax.set_xlabel("Hours since ICU admission")
        ax.grid(alpha=0.3)
    for ax in axes.flat[len(variables) :]:
        ax.set_visible(False)
    # One legend for the whole figure, above the panels, so it never hides a line.
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="upper right", ncol=2)
    if title:
        fig.suptitle(title, x=0.02, ha="left", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    return fig


def age_band(age: pd.Series) -> pd.Series:
    """Age bands used for the subgroup analysis: under 65, 65-79, 80 and over."""
    return pd.cut(age, bins=[0, 65, 80, 200], right=False, labels=["<65", "65-79", "80+"])


def subgroup_events(patients: pd.DataFrame, groups: dict[str, pd.Series]) -> pd.DataFrame:
    """Patients, deaths and death rate per subgroup. The guide wants >= ~100 deaths per group."""
    tables = []
    for name, values in groups.items():
        t = patients.groupby(values, observed=True)[TARGET].agg(patients="size", deaths="sum")
        t["death_rate_%"] = (100 * t["deaths"] / t["patients"]).round(1)
        t["enough_events"] = t["deaths"] >= 100
        tables.append(t.rename_axis("group").reset_index().assign(subgroup=name))
    cols = ["subgroup", "group", "patients", "deaths", "death_rate_%", "enough_events"]
    return pd.concat(tables, ignore_index=True)[cols]


def table_one(patients: pd.DataFrame) -> pd.DataFrame:
    """Table 1 of the report: descriptors for all patients and by outcome, median [IQR] or %."""

    def med_iqr(s: pd.Series) -> str:
        q = s.quantile([0.25, 0.5, 0.75])
        return f"{q[0.5]:.0f} [{q[0.25]:.0f}-{q[0.75]:.0f}]"

    def pct(mask: pd.Series) -> str:
        return f"{100 * mask.mean():.1f}"

    groups = [("All", patients)] + [(OUTCOME_LABELS[k], g) for k, g in patients.groupby(TARGET)]
    table = {}
    for label, g in groups:
        table[label] = {
            "Patients": f"{len(g):,}",
            "Age, years": med_iqr(g["Age"]),
            "Female, %": pct(g["Gender"].dropna().eq(0)),
            "Height, cm": med_iqr(g["Height"]),
            "Weight, kg": med_iqr(g["Weight"]),
            **{f"ICU: {name}, %": pct(g["ICUType"].eq(code)) for code, name in ICU_TYPES.items()},
            "Any measurement in hours 0-2, %": pct(g["has_first_value"]),
            "SAPS-I (benchmark only)": med_iqr(g["out-SAPS-I"]),
            "Length of stay, days": med_iqr(g["out-Length_of_stay"]),
        }
    return pd.DataFrame(table)

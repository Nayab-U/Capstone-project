"""Shared figures for the HELIOS model notebooks (03 cross-validation, 04 test set)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.evaluate import calibration_table, net_benefit

ALGO_NAMES = {"logreg": "Logistic regression", "hgb": "Gradient boosting", "dummy": "No skill"}
MODEL_COLORS = {
    "M0": "#9E9E9E",
    "M1": "#4C72B0",
    "M2": "#55A868",
    "M3": "#C44E52",
    "M3_nofreq": "#8172B2",
}
COMPARISON_COLORS = {"M2 − M1": "#55A868", "M3 − M2": "#C44E52", "M3 − M3_nofreq": "#8172B2"}


def auroc_by_landmark(table: pd.DataFrame, title: str = "", ylim=(0.65, 0.9)):
    """One panel per algorithm: AUROC of each model at 6, 12 and 24 h.

    `table` needs columns landmark, model, algorithm, auroc, and optionally ci_low / ci_high.
    """
    algorithms = list(dict.fromkeys(table["algorithm"]))
    fig, axes = plt.subplots(1, len(algorithms), figsize=(6 * len(algorithms), 4), sharey=True)
    for ax, algo in zip(np.atleast_1d(axes), algorithms, strict=True):
        for model, d in table[table["algorithm"] == algo].groupby("model", sort=False):
            d = d.sort_values("landmark")
            color = MODEL_COLORS.get(model)
            ax.plot(d["landmark"], d["auroc"], "o-", label=model, color=color, lw=2)
            if {"ci_low", "ci_high"} <= set(d.columns):
                ax.fill_between(d["landmark"], d["ci_low"], d["ci_high"], color=color, alpha=0.15)
        ax.set(title=ALGO_NAMES.get(algo, algo), xlabel="Landmark (hours)", xticks=[6, 12, 24],
               ylim=ylim)  # fmt: skip
        ax.grid(alpha=0.3)
    np.atleast_1d(axes)[0].set_ylabel("AUROC")
    np.atleast_1d(axes)[-1].legend(loc="lower right")
    if title:
        fig.suptitle(title, x=0.02, ha="left", fontsize=13)
    fig.tight_layout()
    return fig


def information_gain(deltas: pd.DataFrame, title: str = "", min_effect: float = 0.01):
    """The information-gain curve: ΔAUROC with its interval at each landmark, per comparison.

    `deltas` needs columns landmark, comparison, algorithm, delta_auroc, ci_low, ci_high.
    The dotted line marks the pre-registered minimum effect (0.01).
    """
    algorithms = list(dict.fromkeys(deltas["algorithm"]))
    fig, axes = plt.subplots(1, len(algorithms), figsize=(6 * len(algorithms), 4), sharey=True)
    for ax, algo in zip(np.atleast_1d(axes), algorithms, strict=True):
        d_algo = deltas[deltas["algorithm"] == algo]
        comparisons = list(dict.fromkeys(d_algo["comparison"]))
        for i, (comp, d) in enumerate(d_algo.groupby("comparison", sort=False)):
            d = d.sort_values("landmark")
            x = d["landmark"] + (i - (len(comparisons) - 1) / 2) * 0.5  # small offset per line
            color = COMPARISON_COLORS.get(comp)
            ax.plot(x, d["delta_auroc"], "o-", color=color, label=comp, lw=2)
            ax.vlines(x, d["ci_low"], d["ci_high"], color=color, lw=2, alpha=0.6)
        ax.axhline(0, color="black", lw=1)
        ax.axhline(min_effect, color="grey", ls=":", lw=1.5, label=f"Minimum effect ({min_effect})")
        ax.set(title=ALGO_NAMES.get(algo, algo), xlabel="Landmark (hours)", xticks=[6, 12, 24])
        ax.grid(alpha=0.3)
    np.atleast_1d(axes)[0].set_ylabel("ΔAUROC")
    np.atleast_1d(axes)[-1].legend(loc="upper left", fontsize=9)
    if title:
        fig.suptitle(title, x=0.02, ha="left", fontsize=13)
    fig.tight_layout()
    return fig


def calibration(y, predictions: dict[str, np.ndarray], title: str = "", n_bins: int = 10):
    """Predicted vs observed risk in 10 equal-size groups; the diagonal is perfect calibration."""
    fig, ax = plt.subplots(figsize=(5, 5))
    top = 0
    for name, p in predictions.items():
        t = calibration_table(y, p, n_bins)
        ax.plot(t["predicted"], t["observed"], "o-", label=name, color=MODEL_COLORS.get(name))
        top = max(top, t["predicted"].max(), t["observed"].max())
    ax.plot([0, top], [0, top], color="grey", ls="--", lw=1)
    ax.set(xlabel="Predicted risk", ylabel="Observed death rate", title=title)
    ax.legend()
    ax.grid(alpha=0.3)
    return fig


def decision_curve(y, predictions: dict[str, np.ndarray], title: str = "", max_threshold=0.5):
    """Net benefit of alerting at each risk threshold, vs 'alert everyone' and 'alert nobody'."""
    thresholds = np.linspace(0.02, max_threshold, 49)
    y = np.asarray(y)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for name, p in predictions.items():
        ax.plot(thresholds, net_benefit(y, p, thresholds), label=name, lw=2,
                color=MODEL_COLORS.get(name))  # fmt: skip
    ax.plot(thresholds, net_benefit(y, np.ones_like(y, dtype=float), thresholds), color="grey",
            ls="--", label="Alert everyone")  # fmt: skip
    ax.axhline(0, color="black", lw=1, label="Alert nobody")
    ax.set(xlabel="Risk threshold for an alert", ylabel="Net benefit", title=title,
           ylim=(-0.01, y.mean() * 1.05))  # fmt: skip
    ax.legend()
    ax.grid(alpha=0.3)
    return fig


def importance_bars(shares: pd.Series, title: str = "", top: int = 20, selected: int = 0):
    """Horizontal bars of variable importance (% of total |SHAP|); the first `selected` are
    highlighted as the chosen key variables."""
    s = shares.head(top)[::-1]
    colors = ["#C44E52" if i >= len(s) - selected else "#9E9E9E" for i in range(len(s))]
    fig, ax = plt.subplots(figsize=(7, 0.32 * len(s) + 1))
    ax.barh(s.index, s.values, color=colors)
    for y, v in enumerate(s.values):
        ax.text(v + 0.2, y, f"{v:.1f}%", va="center", fontsize=9)
    ax.set(xlabel="Share of total importance (mean |SHAP|, %)", title=title)
    ax.grid(axis="y", alpha=0)
    fig.tight_layout()
    return fig


def removal_curve(greedy: dict[str, pd.DataFrame], title: str = ""):
    """AUROC as the most important variable is removed, then the next, and so on."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for (name, table), color in zip(greedy.items(), ["#C44E52", "#4C72B0"], strict=False):
        ax.plot(table["step"], table["auroc"], "o-", color=color, lw=2, label=name)
        for r in table.itertuples():
            if r.step > 0:
                ax.annotate(
                    f"−{r.removed}", (r.step, r.auroc), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=8, color=color, rotation=30,
                )  # fmt: skip
    ax.set(xlabel="Variables removed (cumulative)", ylabel="CV AUROC", title=title,
           xticks=range(0, int(max(t["step"].max() for t in greedy.values())) + 1))  # fmt: skip
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    return fig


OUTCOME_COLORS = {
    "death_7d": "#C44E52",
    "out-In-hospital_death": "#8C1C13",
    "stay_over_7d": "#4C72B0",
    "prolonged_stay": "#1B3A6B",
}


def timeline(table: pd.DataFrame, labels: dict[str, str], title: str = "", model: str = "M3"):
    """AUROC of `model` at each checkpoint, one line per outcome, with CI bands if present.

    The dashed line per outcome is M1 (admission snapshot at 2 h), the starting point.
    """
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for outcome, label in labels.items():
        d = table[(table["outcome"] == outcome) & (table["model"] == model)].sort_values("landmark")
        color = OUTCOME_COLORS.get(outcome)
        ax.plot(d["landmark"], d["auroc"], "o-", color=color, lw=2.2, label=label)
        if {"ci_low", "ci_high"} <= set(d.columns):
            ax.fill_between(d["landmark"], d["ci_low"], d["ci_high"], color=color, alpha=0.12)
        m1 = table[(table["outcome"] == outcome) & (table["model"] == "M1")]
        if len(m1):
            ax.axhline(m1["auroc"].iloc[0], color=color, ls=":", lw=1.2)
    ax.set(xlabel="Hours of data collected since ICU admission", ylabel="AUROC", title=title,
           xticks=sorted(table["landmark"].unique()))  # fmt: skip
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    return fig

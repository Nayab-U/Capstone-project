"""Which variables drive the models, and what happens when we take them away.

Importance is measured with SHAP on gradient boosting: for every patient, SHAP splits the
predicted risk (in log-odds) into one contribution per feature. A variable's importance is the
mean absolute contribution of all its features together (GCS__last, GCS__min, GCS__slope, ...),
so a variable with many features is not split into many small pieces.

Three experiments, all with cross-validation on the training set (sets a + b):
    remove_greedy   drop the most important variable, re-rank, drop the next, ... (cumulative)
    remove_each     drop each top variable on its own (what is unique to it?)
    keep_top        keep only the top k variables (how few are enough?)
"""

import numpy as np
import pandas as pd
import shap

from src.evaluate import cross_val_predictions, summarize_cv
from src.feature_engine import STATIC_FEATURES
from src.models import make_model

ICU_COLUMNS = [c for c in STATIC_FEATURES if c.startswith("ICU_")]


def variable_of(column: str) -> str:
    """'GCS__slope' -> 'GCS'; the four ICU dummies -> 'ICUType'; static columns stay as they are."""
    if column in ICU_COLUMNS:
        return "ICUType"
    return column.split("__")[0]


def columns_of(variables: list[str], columns: list[str]) -> list[str]:
    """All feature columns that belong to any of `variables`."""
    wanted = set(variables)
    return [c for c in columns if variable_of(c) in wanted]


def shap_values(pipeline, X: pd.DataFrame, n_sample: int = 2000, seed: int = 0) -> pd.DataFrame:
    """SHAP values (log-odds) of a fitted gradient-boosting pipeline for a sample of patients.

    Returns a patients x features table; columns dropped by the pipeline get 0.
    """
    X = X.sample(min(n_sample, len(X)), random_state=seed)
    model = pipeline.named_steps["model"]
    keep = pipeline.named_steps["drop_sparse"].keep_
    kept_cols = X.columns[keep]
    values = shap.TreeExplainer(model).shap_values(X[kept_cols].to_numpy(dtype=float))
    return pd.DataFrame(values, index=X.index, columns=kept_cols).reindex(
        columns=X.columns, fill_value=0.0
    )


def variable_importance(shap_table: pd.DataFrame) -> pd.Series:
    """Mean |SHAP| per variable, summed over its features first, as a share of the total (%)."""
    per_variable = shap_table.T.groupby(variable_of).sum().T.abs().mean()
    return (100 * per_variable / per_variable.sum()).sort_values(ascending=False)


def _fit_and_rank(X, y, params) -> pd.Series:
    pipeline = make_model("hgb", params).fit(X, y)
    return variable_importance(shap_values(pipeline, X))


def _cv_auroc(X, y, params) -> dict:
    return summarize_cv(y, cross_val_predictions(make_model("hgb", params), X, y))


def remove_greedy(X: pd.DataFrame, y: pd.Series, params: dict, steps: int = 10) -> pd.DataFrame:
    """Remove the top variable, re-rank what is left, remove the new top, and so on.

    Each row: which variable was removed at that step, CV AUROC/Brier without it (and without
    everything removed before), and which variable took over first place.
    """
    removed, rows = [], []
    ranking = _fit_and_rank(X, y, params)
    full = _cv_auroc(X, y, params)
    rows.append({"step": 0, "removed": "(none)", "auroc": full["auroc"], "brier": full["brier"],
                 "new_top": ranking.index[0], "new_top_share": ranking.iloc[0]})  # fmt: skip
    for step in range(1, steps + 1):
        removed.append(ranking.index[0])
        keep = [c for c in X.columns if variable_of(c) not in removed]
        result = _cv_auroc(X[keep], y, params)
        ranking = _fit_and_rank(X[keep], y, params)
        rows.append(
            {
                "step": step,
                "removed": removed[-1],
                "auroc": result["auroc"],
                "brier": result["brier"],
                "new_top": ranking.index[0],
                "new_top_share": ranking.iloc[0],
            }
        )
    out = pd.DataFrame(rows)
    out["auroc_loss"] = out["auroc"].iloc[0] - out["auroc"]
    return out


def remove_each(X: pd.DataFrame, y: pd.Series, params: dict, variables: list[str]) -> pd.DataFrame:
    """Remove one variable at a time (all others kept): the information unique to it."""
    full = _cv_auroc(X, y, params)["auroc"]
    rows = []
    for var in variables:
        keep = [c for c in X.columns if variable_of(c) != var]
        rows.append({"variable": var, "auroc_without": _cv_auroc(X[keep], y, params)["auroc"]})
    out = pd.DataFrame(rows)
    out["auroc_loss"] = full - out["auroc_without"]
    return out


def keep_top(
    X: pd.DataFrame, y: pd.Series, params: dict, ranking: list[str], ks: list[int]
) -> pd.DataFrame:
    """Models that use only the k most important variables.

    `ranking` lists time-varying variables. Both versions always include the admission
    descriptors (age, sex, height, weight, ICU type), plus either every feature of the top k
    variables or only their latest value (`__last`): the inputs a bedside calculator needs.
    """
    rows = []
    for k in ks:
        top = ranking[:k]
        top_cols = columns_of(top, list(X.columns))
        all_feats = list(dict.fromkeys(STATIC_FEATURES + top_cols))
        latest = STATIC_FEATURES + [c for c in top_cols if c.endswith("__last")]
        for kind, cols in [("all features", all_feats), ("latest value only", latest)]:
            rows.append({"k": k, "inputs": kind, "n_features": len(cols),
                         **_cv_auroc(X[cols], y, params)})  # fmt: skip
    return pd.DataFrame(rows)


def top_features(shap_table: pd.DataFrame, n: int = 15) -> pd.Series:
    """Individual feature columns with the largest mean |SHAP|."""
    return shap_table.abs().mean().sort_values(ascending=False).head(n)


def direction(shap_table: pd.DataFrame, X: pd.DataFrame, columns: list[str]) -> pd.Series:
    """Correlation of a feature's value with its SHAP value: + means higher value, higher risk."""
    X = X.loc[shap_table.index]
    return pd.Series(
        {c: np.corrcoef(X[c].fillna(X[c].median()), shap_table[c])[0, 1] for c in columns}
    )

"""Evaluation harness: cross-validation, metrics, calibration, bootstrap, decision curves.

Metrics (docs/protocol.md section 6):
    auroc      ranks higher-risk patients above lower-risk ones (0.5 = coin flip)
    auprc      usefulness of alerts for a rare outcome; compare with prevalence, not 0.5
    brier      mean squared error of the predicted probabilities (lower is better)
    cal_slope  1 = well calibrated; < 1 = predictions too extreme; > 1 = too timid
    cal_large  mean predicted risk minus observed rate (0 = right on average)
"""

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import chi2
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

from src.config import RANDOM_SEED

N_SPLITS, N_REPEATS = 5, 3


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def calibration_slope(y, p) -> float:
    """Slope of a logistic regression of the outcome on the logit of the prediction."""
    fit = LogisticRegression(C=np.inf).fit(_logit(np.asarray(p)).reshape(-1, 1), y)
    return float(fit.coef_[0, 0])


def metrics(y, p) -> dict:
    y, p = np.asarray(y), np.asarray(p)
    return {
        "auroc": roc_auc_score(y, p),
        "auprc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "cal_slope": calibration_slope(y, p),
        "cal_large": float(p.mean() - y.mean()),
    }


def _fit_predict(model, X, y, train_idx, test_idx):
    fitted = clone(model).fit(X.iloc[train_idx], y.iloc[train_idx])
    return test_idx, fitted.predict_proba(X.iloc[test_idx])[:, 1]


def cross_val_predictions(
    model, X: pd.DataFrame, y: pd.Series, seed: int = RANDOM_SEED, n_jobs: int = -1
) -> np.ndarray:
    """Out-of-fold predicted risks from stratified 5-fold CV repeated 3 times.

    Returns an array of shape (3, n_patients): row r holds every patient's prediction from
    repeat r, made by a model that never saw that patient. The same `seed` gives the same folds
    for every model, so models can be compared fold by fold (paired).
    """
    cv = RepeatedStratifiedKFold(n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=seed)
    folds = list(cv.split(X, y))
    results = Parallel(n_jobs=n_jobs)(
        delayed(_fit_predict)(model, X, y, tr, te) for tr, te in folds
    )
    oof = np.full((N_REPEATS, len(y)), np.nan)
    for i, (test_idx, pred) in enumerate(results):
        oof[i // N_SPLITS, test_idx] = pred
    return oof


def cv_metrics(y, oof: np.ndarray) -> pd.DataFrame:
    """Metrics per CV repeat (one row per repeat)."""
    return pd.DataFrame([metrics(y, p) for p in oof])


def summarize_cv(y, oof: np.ndarray) -> dict:
    """Mean of each metric over repeats, plus the spread of AUROC across repeats."""
    per_repeat = cv_metrics(y, oof)
    summary = per_repeat.mean().to_dict()
    summary["auroc_sd"] = per_repeat["auroc"].std()
    return summary


def bootstrap_auroc(
    y, predictions: dict[str, np.ndarray], n_boot: int = 1000, seed: int = RANDOM_SEED
) -> pd.DataFrame:
    """AUROC of each model on `n_boot` bootstrap resamples of the patients.

    All models are scored on the same resamples (paired), so differences between columns give
    valid confidence intervals for ΔAUROC. Returns an (n_boot x models) table.
    """
    y = np.asarray(y)
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue
        rows.append(
            {name: roc_auc_score(y[idx], np.asarray(p)[idx]) for name, p in predictions.items()}
        )
    return pd.DataFrame(rows)


def delta_with_ci(y, p_new, p_old, boot: pd.Series) -> dict:
    """Point estimate of AUROC(new) − AUROC(old) with a 95% percentile bootstrap CI.

    `boot` is the matching column difference from `bootstrap_auroc`.
    """
    return {
        "delta_auroc": roc_auc_score(y, p_new) - roc_auc_score(y, p_old),
        "ci_low": float(np.percentile(boot, 2.5)),
        "ci_high": float(np.percentile(boot, 97.5)),
    }


def log_likelihood(y, p) -> float:
    y, p = np.asarray(y), np.clip(np.asarray(p), 1e-12, 1 - 1e-12)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def likelihood_ratio_test(y, p_small, p_big, extra_params: int) -> dict:
    """Likelihood-ratio test for nested logistic regressions fitted on the same patients.

    Approximate here, because the models are L2-penalised; reported alongside the bootstrap.
    """
    stat = 2 * (log_likelihood(y, p_big) - log_likelihood(y, p_small))
    return {"lr_stat": stat, "df": extra_params, "p_value": float(chi2.sf(stat, extra_params))}


def net_benefit(y, p, thresholds: np.ndarray) -> np.ndarray:
    """Decision-curve net benefit: true positives minus weighted false positives, per patient.

    At threshold t, a false alarm is worth t / (1 − t) of a caught death.
    """
    y, p = np.asarray(y), np.asarray(p)
    n = len(y)
    out = []
    for t in thresholds:
        alert = p >= t
        tp = np.sum(alert & (y == 1))
        fp = np.sum(alert & (y == 0))
        out.append(tp / n - fp / n * t / (1 - t))
    return np.array(out)


def calibration_table(y, p, n_bins: int = 10) -> pd.DataFrame:
    """Mean predicted vs observed risk in `n_bins` groups of equal size."""
    df = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(p)})
    df["bin"] = pd.qcut(df["p"], n_bins, labels=False, duplicates="drop")
    return df.groupby("bin").agg(predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size"))

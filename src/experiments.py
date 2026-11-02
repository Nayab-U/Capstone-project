"""Run HELIOS experiments: load data per landmark, tune, cross-validate, cache results.

Results are cached in models/helios/<name>.joblib, so notebooks re-run in seconds. Delete
that folder to recompute everything from scratch.
"""

from collections.abc import Callable

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold

from src.config import COHORT_PATH, FIRST_VALUE_HOURS, ID, RANDOM_SEED, RESULTS_DIR, TARGET
from src.evaluate import bootstrap_auroc, cross_val_predictions, delta_with_ci, summarize_cv
from src.feature_engine import STATIC_FEATURES, load_features, model_columns
from src.models import SEARCH_SPACES, make_model, strip_prefix


def load_dataset(
    landmark: float,
    outcome: str = TARGET,
    split: str = "train",
    first_value_hours: float = FIRST_VALUE_HOURS,
) -> tuple[pd.DataFrame, pd.Series]:
    """Features and outcome for one landmark and split.

    Patients without the outcome are dropped: for prolonged stay that leaves survivors with a
    known length of stay only.
    """
    cohort = pd.read_parquet(COHORT_PATH).query("included and split == @split").set_index(ID)
    y = cohort[outcome].dropna().astype(int)
    X = load_features(landmark, first_value_hours).loc[y.index]
    return X, y


def columns_for(model: str, X: pd.DataFrame) -> list[str]:
    """Feature columns of a model. "M0" (descriptors only) is a learning step only."""
    if model == "M0":
        return STATIC_FEATURES
    return model_columns(list(X.columns))[model]


def cached(name: str, compute: Callable):
    """Return the saved result called `name`, or compute it and save it."""
    path = RESULTS_DIR / f"{name}.joblib"
    if path.exists():
        return joblib.load(path)
    result = compute()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(result, path)
    return result


def tune(algorithm: str, X: pd.DataFrame, y: pd.Series, n_iter: int = 20) -> dict:
    """Pick hyperparameters by 5-fold CV AUROC on the training set.

    Logistic regression tries every C; gradient boosting tries `n_iter` random combinations.
    The tuning folds use a different seed from the evaluation folds.
    """
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED + 1)
    model, space = make_model(algorithm), SEARCH_SPACES[algorithm]
    if algorithm == "logreg":
        search = GridSearchCV(model, space, scoring="roc_auc", cv=cv, n_jobs=-1)
    else:
        search = RandomizedSearchCV(
            model, space, n_iter=n_iter, scoring="roc_auc", cv=cv, n_jobs=-1,
            random_state=RANDOM_SEED,
        )  # fmt: skip
    search.fit(X, y)
    return {"params": strip_prefix(search.best_params_), "tuning_auroc": search.best_score_}


def run_cv(
    experiments: list[dict], outcome: str = TARGET, first_value_hours: float = FIRST_VALUE_HOURS
) -> tuple[pd.DataFrame, dict]:
    """Cross-validate a list of experiments on the training set.

    Each experiment is a dict with keys landmark, model, algorithm and optionally params and
    impute. Returns a summary table (one row per experiment) and the out-of-fold predictions,
    keyed by (landmark, model, algorithm).
    """
    rows, oof = [], {}
    data = {}
    for exp in experiments:
        T = exp["landmark"]
        if T not in data:
            data[T] = load_dataset(T, outcome, "train", first_value_hours)
        X, y = data[T]
        cols = columns_for(exp["model"], X)
        model = make_model(exp["algorithm"], exp.get("params"), exp.get("impute", False))
        preds = cross_val_predictions(model, X[cols], y)
        oof[(T, exp["model"], exp["algorithm"])] = preds
        rows.append(
            {
                "landmark": T,
                "model": exp["model"],
                "algorithm": exp["algorithm"],
                "n_features": len(cols),
                **summarize_cv(y, preds),
            }
        )
    return pd.DataFrame(rows), oof


def paired_cv_delta(y: pd.Series, oof_new: np.ndarray, oof_old: np.ndarray) -> dict:
    """AUROC difference between two models on the same CV folds, per repeat and on average."""
    deltas = [
        roc_auc_score(y, a) - roc_auc_score(y, b) for a, b in zip(oof_new, oof_old, strict=True)
    ]
    return {"delta_auroc": float(np.mean(deltas)), "min": min(deltas), "max": max(deltas)}


COMPARISONS = [("M2", "M1"), ("M3", "M2"), ("M3", "M3_nofreq")]


def tune_all(landmarks: list[float], models: list[str], algorithms: list[str]) -> pd.DataFrame:
    """Tune every algorithm for every model and landmark (protocol 6, step 3)."""
    rows = []
    for T in landmarks:
        X, y = load_dataset(T)
        for model in models:
            for algorithm in algorithms:
                result = tune(algorithm, X[columns_for(model, X)], y)
                rows.append({"landmark": T, "model": model, "algorithm": algorithm, **result})
    return pd.DataFrame(rows)


def tuned_experiments(tuning: pd.DataFrame) -> list[dict]:
    """Turn the tuning table into run_cv experiments with the chosen hyperparameters."""
    return tuning[["landmark", "model", "algorithm", "params"]].to_dict("records")


def cv_deltas(oof: dict, y: pd.Series, comparisons=COMPARISONS) -> pd.DataFrame:
    """Paired CV ΔAUROC for each comparison, landmark and algorithm found in `oof`.

    `ci_low` / `ci_high` are the smallest and largest difference over the CV repeats: a rough
    stability range, not a confidence interval (that comes from the test-set bootstrap).
    """
    rows = []
    for T, model, algorithm in oof:
        for new, old in comparisons:
            if model == new and (T, old, algorithm) in oof:
                d = paired_cv_delta(y, oof[(T, new, algorithm)], oof[(T, old, algorithm)])
                rows.append(
                    {
                        "landmark": T,
                        "algorithm": algorithm,
                        "comparison": f"{new} − {old}",
                        "delta_auroc": d["delta_auroc"],
                        "ci_low": d["min"],
                        "ci_high": d["max"],
                    }
                )
    return pd.DataFrame(rows)


# ---- Day 10: the locked test set ------------------------------------------------------------


def fit_final_models(specs: list[dict], outcome: str = TARGET) -> dict:
    """Train every final model once on all training patients and predict the test set (set c).

    Returns {"y_train", "y_test", "models"}; models maps (landmark, model, algorithm) to the
    fitted pipeline, its test predictions and its in-sample training predictions.
    """
    result = {"models": {}}
    for spec in specs:
        T, name, algorithm = spec["landmark"], spec["model"], spec["algorithm"]
        X_train, y_train = load_dataset(T, outcome, "train")
        X_test, y_test = load_dataset(T, outcome, "test")
        cols = columns_for(name, X_train)
        fitted = make_model(algorithm, spec["params"]).fit(X_train[cols], y_train)
        result["models"][(T, name, algorithm)] = {
            "pipeline": fitted,
            "test_pred": fitted.predict_proba(X_test[cols])[:, 1],
            "train_pred": fitted.predict_proba(X_train[cols])[:, 1],
        }
        result["y_train"], result["y_test"] = y_train, y_test
    return result


def test_comparisons(
    y: pd.Series, preds: dict, comparisons=COMPARISONS, n_boot: int = 1000
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Paired bootstrap on the test set, per landmark and algorithm.

    Returns (auroc table with 95% CIs per model, ΔAUROC table with 95% CIs per comparison).
    """
    auroc_rows, delta_rows = [], []
    groups = sorted({(T, a) for T, _, a in preds})
    for T, algorithm in groups:
        models = {m: p for (t, m, a), p in preds.items() if (t, a) == (T, algorithm)}
        boot = bootstrap_auroc(y, models, n_boot=n_boot, seed=RANDOM_SEED)
        for m, p in models.items():
            auroc_rows.append(
                {
                    "landmark": T,
                    "model": m,
                    "algorithm": algorithm,
                    "auroc": roc_auc_score(y, p),
                    "ci_low": boot[m].quantile(0.025),
                    "ci_high": boot[m].quantile(0.975),
                }
            )
        for new, old in comparisons:
            if new in models and old in models:
                d = delta_with_ci(y, models[new], models[old], boot[new] - boot[old])
                delta_rows.append(
                    {"landmark": T, "algorithm": algorithm, "comparison": f"{new} − {old}", **d}
                )
    return pd.DataFrame(auroc_rows), pd.DataFrame(delta_rows)


def decision_rule(deltas: pd.DataFrame, test_metrics: pd.DataFrame) -> pd.DataFrame:
    """Apply the pre-registered rule (protocol 7) to M3 − M2 at each landmark and algorithm."""
    m = test_metrics.set_index(["landmark", "model", "algorithm"])
    rows = []
    for r in deltas[deltas["comparison"] == "M3 − M2"].itertuples():
        m3, m2 = m.loc[(r.landmark, "M3", r.algorithm)], m.loc[(r.landmark, "M2", r.algorithm)]
        checks = {
            "CI excludes 0": r.ci_low > 0,
            "ΔAUROC ≥ 0.01": r.delta_auroc >= 0.01,
            "Brier not worse": m3["brier"] <= m2["brier"] + 0.001,
            "calibration not worse": abs(m3["cal_slope"] - 1) <= abs(m2["cal_slope"] - 1) + 0.05,
        }
        rows.append(
            {
                "landmark": r.landmark,
                "algorithm": r.algorithm,
                "delta_auroc": r.delta_auroc,
                "ci_low": r.ci_low,
                "ci_high": r.ci_high,
                **checks,
                "verdict": "meaningful added value"
                if all(checks.values())
                else "no meaningful added value detected",
            }
        )
    return pd.DataFrame(rows)

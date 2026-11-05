"""The model pipelines the study compares (docs/protocol.md section 4).

Every model is a scikit-learn Pipeline, so imputation and scaling are fitted on training folds
only. The same two algorithms are used for M1, M2 and M3, so differences between the models
reflect information, not algorithm choice.

    dummy    predicts the training death rate for everyone (the no-skill floor)
    logreg   L2 logistic regression: median imputation + missing indicators, standardised
    hgb      histogram gradient boosting: handles missing values natively
"""

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import RANDOM_SEED

ALGORITHMS = ["logreg", "hgb"]

# Starting points before any tuning: scikit-learn defaults, plus early stopping for boosting.
DEFAULT_PARAMS = {"logreg": {"C": 1.0}, "hgb": {}}

# Hyperparameters searched with inner cross-validation on the training set (protocol 6).
SEARCH_SPACES = {
    "logreg": {"model__C": [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]},
    "hgb": {
        "model__learning_rate": [0.02, 0.05, 0.1],
        "model__max_leaf_nodes": [7, 15, 31],
        "model__min_samples_leaf": [20, 50, 100],
        "model__l2_regularization": [0.0, 1.0, 10.0],
        "model__max_features": [0.3, 0.6, 1.0],
    },
}


class DropSparseColumns(TransformerMixin, BaseEstimator):
    """Drop columns with fewer than `min_count` non-missing values in the training data.

    Such columns carry almost no information (e.g. a cholesterol slope that exists for one
    patient at 6 h), and gradient boosting cannot bin a column that is empty in a fold. Which
    columns to keep is learned in `fit`, so on training folds only.
    """

    def __init__(self, min_count: int = 10):
        self.min_count = min_count

    def fit(self, X, y=None):
        self.keep_ = np.asarray(~np.isnan(np.asarray(X, dtype=float))).sum(axis=0) >= self.min_count
        return self

    def transform(self, X):
        return np.asarray(X, dtype=float)[:, self.keep_]


def make_model(algorithm: str, params: dict | None = None, impute: bool = False) -> Pipeline:
    """Build an unfitted pipeline.

    `params` are passed to the final estimator. `impute=True` adds median imputation with
    missing indicators in front of gradient boosting (sensitivity check; logreg always has it).
    """
    params = {**DEFAULT_PARAMS.get(algorithm, {}), **(params or {})}
    if algorithm == "dummy":
        return Pipeline([("model", DummyClassifier(strategy="prior"))])
    if algorithm == "logreg":
        return Pipeline(
            [
                ("drop_sparse", DropSparseColumns()),
                ("impute", _imputer()),
                ("scale", StandardScaler()),
                ("model", LogisticRegression(max_iter=5000, **params)),
            ]
        )
    if algorithm == "hgb":
        steps = [("drop_sparse", DropSparseColumns())]
        steps += [("impute", _imputer())] if impute else []
        model = HistGradientBoostingClassifier(
            max_iter=500,
            early_stopping=True,  # stop adding trees when a 10% validation split stops improving
            validation_fraction=0.1,
            n_iter_no_change=20,
            random_state=RANDOM_SEED,
            **params,
        )
        return Pipeline([*steps, ("model", model)])
    raise ValueError(f"unknown algorithm {algorithm!r}")


def _imputer() -> SimpleImputer:
    return SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)


def strip_prefix(params: dict) -> dict:
    """{'model__C': 0.1} -> {'C': 0.1}, to pass search results back to make_model."""
    return {k.removeprefix("model__"): v for k, v in params.items()}

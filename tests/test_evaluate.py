"""Checks on the evaluation harness, with small synthetic data where the answer is known."""

import numpy as np
import pandas as pd
import pytest

from src.evaluate import (
    bootstrap_auroc,
    calibration_slope,
    cross_val_predictions,
    delta_with_ci,
    metrics,
    net_benefit,
)
from src.models import make_model


def synthetic(n=600, seed=0):
    rng = np.random.default_rng(seed)
    X = pd.DataFrame({"signal": rng.normal(size=n), "noise": rng.normal(size=n)})
    y = pd.Series(rng.binomial(1, 1 / (1 + np.exp(-(2 * X["signal"] - 2)))))
    return X, y


def test_perfectly_calibrated_predictions_have_slope_near_one():
    rng = np.random.default_rng(1)
    p = rng.uniform(0.01, 0.99, 20000)
    y = rng.binomial(1, p)
    assert calibration_slope(y, p) == pytest.approx(1, abs=0.05)
    assert metrics(y, p)["cal_large"] == pytest.approx(0, abs=0.01)


def test_no_skill_model_scores_half():
    X, y = synthetic()
    oof = cross_val_predictions(make_model("dummy"), X, y, n_jobs=1)
    assert oof.shape == (3, len(y))
    assert not np.isnan(oof).any()  # every patient predicted once per repeat
    # Each fold predicts its own training death rate, so pooled AUROC is near, not exactly, 0.5.
    assert metrics(y, oof[0])["auroc"] == pytest.approx(0.5, abs=0.05)


def test_cross_validation_beats_chance_with_a_real_signal():
    X, y = synthetic()
    oof = cross_val_predictions(make_model("logreg"), X, y, n_jobs=1)
    assert metrics(y, oof[0])["auroc"] > 0.75


def test_bootstrap_delta_is_zero_for_identical_models_and_positive_for_better():
    X, y = synthetic()
    good, bad = X["signal"].to_numpy(), X["noise"].to_numpy()
    boot = bootstrap_auroc(y, {"good": good, "same": good, "bad": bad}, n_boot=200)
    same = delta_with_ci(y, good, good, boot["same"] - boot["good"])
    assert same["delta_auroc"] == 0 and same["ci_low"] == 0 and same["ci_high"] == 0
    better = delta_with_ci(y, good, bad, boot["good"] - boot["bad"])
    assert better["ci_low"] > 0


def test_net_benefit_by_hand():
    y = np.array([1, 1, 0, 0])
    p = np.array([0.9, 0.2, 0.6, 0.1])
    # Threshold 0.5: alerts for patients 1 and 3 -> 1 true and 1 false positive.
    assert net_benefit(y, p, [0.5])[0] == pytest.approx(1 / 4 - 1 / 4 * 1)


def test_decision_rule_needs_all_four_conditions():
    from src.experiments import decision_rule

    deltas = pd.DataFrame(
        {"landmark": [6, 24], "algorithm": ["hgb", "hgb"], "comparison": ["M3 − M2"] * 2,
         "delta_auroc": [0.02, 0.005], "ci_low": [0.01, -0.002], "ci_high": [0.03, 0.012]}
    )  # fmt: skip
    test_metrics = pd.DataFrame(
        {"landmark": [6, 6, 24, 24], "model": ["M2", "M3"] * 2, "algorithm": ["hgb"] * 4,
         "brier": [0.100, 0.099, 0.100, 0.099], "cal_slope": [1.0, 1.02, 1.0, 1.0]}
    )  # fmt: skip
    verdicts = decision_rule(deltas, test_metrics).set_index("landmark")["verdict"]
    assert verdicts[6] == "meaningful added value"
    assert verdicts[24] == "no meaningful added value detected"  # CI includes 0, below 0.01

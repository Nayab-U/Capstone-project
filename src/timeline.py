"""Week 3 prediction timeline: four outcomes predicted at five checkpoints (2, 6, 12, 24, 48 h).

An exploratory extension made after the Day 10 verdict, so it does not change that verdict
(docs/protocol.md, "Deviations"). It uses the same tuned gradient boosting as the main analysis.
Checkpoints that were not tuned borrow the settings of the nearest protocol landmark
(2 h uses 6 h, 48 h uses 24 h). M1 ends at hour 2, so it is fitted once per outcome, at 2 h.
"""

import pandas as pd

from src.config import LANDMARKS, TIMELINE_LANDMARKS, TIMELINE_OUTCOMES
from src.evaluate import bootstrap_auroc, metrics
from src.experiments import fit_final_models, run_cv

MODELS = ["M1", "M2", "M3"]


def params_for(landmark: float, model: str, specs: list[dict]) -> dict:
    """Tuned gradient-boosting settings from the nearest protocol landmark."""
    nearest = min(LANDMARKS, key=lambda T: abs(T - landmark))
    return next(
        s["params"]
        for s in specs
        if (s["landmark"], s["model"], s["algorithm"]) == (nearest, model, "hgb")
    )


def timeline_specs(specs: list[dict]) -> list[dict]:
    """One gradient-boosting experiment per checkpoint and model (M1 only at the first)."""
    return [
        {"landmark": T, "model": m, "algorithm": "hgb", "params": params_for(T, m, specs)}
        for T in TIMELINE_LANDMARKS
        for m in MODELS
        if m != "M1" or T == TIMELINE_LANDMARKS[0]
    ]


def timeline_cv(specs: list[dict]) -> pd.DataFrame:
    """Cross-validated metrics on the training set for every outcome, checkpoint and model."""
    tables = []
    for outcome in TIMELINE_OUTCOMES:
        summary, _ = run_cv(timeline_specs(specs), outcome=outcome)
        tables.append(summary.assign(outcome=outcome))
    return pd.concat(tables, ignore_index=True)


def timeline_test(specs: list[dict], n_boot: int = 1000) -> pd.DataFrame:
    """Test-set (set c) metrics with a 95% bootstrap CI for AUROC.

    Each model is trained once on the training set; nothing is tuned on set c.
    """
    rows = []
    for outcome in TIMELINE_OUTCOMES:
        final = fit_final_models(timeline_specs(specs), outcome)
        y = final["y_test"]
        preds = {key: v["test_pred"] for key, v in final["models"].items()}
        boot = bootstrap_auroc(y, {str(k): p for k, p in preds.items()}, n_boot=n_boot)
        for key, p in preds.items():
            T, model, _ = key
            rows.append(
                {
                    "outcome": outcome,
                    "landmark": T,
                    "model": model,
                    "n_test": len(y),
                    "prevalence": float(y.mean()),
                    **metrics(y, p),
                    "ci_low": boot[str(key)].quantile(0.025),
                    "ci_high": boot[str(key)].quantile(0.975),
                }
            )
    return pd.DataFrame(rows)

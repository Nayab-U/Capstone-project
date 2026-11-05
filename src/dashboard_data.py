"""Prepare everything the Streamlit dashboard shows, so the app only loads files.

Writes models/results/dashboard/:
    calculator.joblib      risk-calculator models: (checkpoint, outcome, quick|detailed) -> pipeline
    meta.json              calculator inputs (labels, units, ranges, defaults, examples), KPIs
    *.parquet / *.csv      tables for the charts (timeline, importance, evidence, subgroups, ...)

The calculator models use what a person can type in: age, sex, height, weight, ICU type, and the
latest value of each measurement. "quick" uses the 7 key measurements, "detailed" all 37.
They are trained on sets a + b and scored on set c.

Run it with:  uv run python -m src.dashboard_data   (after notebooks 03-06)
              uv run python -m src.dashboard_data --ward-only   (only the ward table)
"""

import json
import logging
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.config import (
    COHORT_FLOW_PATH,
    COHORT_PATH,
    ICU_TYPES,
    ID,
    LABS,
    LONG_PATH,
    PLAUSIBLE_RANGES,
    REFERENCE_RANGES,
    RESULTS_DIR,
    SECONDARY_TARGET,
    TARGET,
    TIMELINE_LANDMARKS,
    TIMELINE_OUTCOMES,
    VITALS,
)
from src.data_dictionary import VARIABLES
from src.eda import age_band, trajectory_bands
from src.evaluate import bootstrap_auroc, calibration_table, metrics, net_benefit
from src.experiments import load_dataset
from src.feature_engine import STATIC_FEATURES
from src.models import make_model
from src.timeline import params_for

logger = logging.getLogger(__name__)

DASH_DIR = RESULTS_DIR / "dashboard"
TIME_VARYING = VITALS + LABS
N_MAIN = 7
SHORT_NAMES = {
    "GCS": "Glasgow Coma Score",
    "RespRate": "Respiratory rate",
    "BUN": "Blood urea nitrogen",
    "PaO2": "Arterial oxygen (PaO2)",
    "HR": "Heart rate",
    "Urine": "Urine output (last)",
    "Temp": "Temperature",
    "FiO2": "Inspired oxygen (FiO2)",
    "MechVent": "Mechanical ventilation",
}


def calculator_variables(shap_results: dict) -> tuple[list[str], list[str]]:
    """Rank time-varying variables by their mean SHAP share over both outcomes.

    The top N_MAIN (excluding MechVent, which is a yes/no switch in the app) are the main inputs;
    the rest are the "more measurements" inputs, in the same order.
    """
    shares = pd.DataFrame({name: s for name, (s, _) in shap_results.items()}).fillna(0)
    ranked = shares.mean(axis=1).sort_values(ascending=False)
    ranked = [v for v in ranked.index if v in TIME_VARYING and v != "MechVent"]
    return ranked[:N_MAIN], ranked[N_MAIN:]


def feature_columns(variables: list[str]) -> list[str]:
    return STATIC_FEATURES + [f"{v}__last" for v in variables]


def train_calculators(main: list[str], specs: list[dict]) -> tuple[dict, pd.DataFrame]:
    """Fit quick and detailed calculator models at every checkpoint and outcome."""
    kinds = {"quick": main + ["MechVent"], "detailed": TIME_VARYING}
    models, rows = {}, []
    for T in TIMELINE_LANDMARKS:
        for outcome in TIMELINE_OUTCOMES:
            X_train, y_train = load_dataset(T, outcome, "train")
            X_test, y_test = load_dataset(T, outcome, "test")
            for kind, variables in kinds.items():
                cols = feature_columns(variables)
                pipe = make_model("hgb", params_for(T, "M2", specs)).fit(X_train[cols], y_train)
                p = pipe.predict_proba(X_test[cols])[:, 1]
                boot = bootstrap_auroc(y_test, {"m": p}, n_boot=300)["m"]
                models[(T, outcome, kind)] = {"pipeline": pipe, "columns": cols}
                rows.append(
                    {
                        "landmark": T,
                        "outcome": outcome,
                        "kind": kind,
                        "n_inputs": len(variables) + 5,
                        "prevalence": float(y_train.mean()),
                        **metrics(y_test, p),
                        "ci_low": boot.quantile(0.025),
                        "ci_high": boot.quantile(0.975),
                    }
                )
    return models, pd.DataFrame(rows)


def input_meta(main: list[str], extra: list[str]) -> dict:
    """Labels, units, ranges and defaults for every calculator input (training data, 24 h)."""
    X, y = load_dataset(24, TARGET, "train")
    meta = {}
    for v in ["MechVent"] + main + extra:
        group, unit, meaning = VARIABLES[v]
        values = X[f"{v}__last"].dropna()
        low, high = PLAUSIBLE_RANGES.get(v, (float(values.min()), float(values.max())))
        meta[v] = {
            "label": SHORT_NAMES.get(v, meaning.split(" (")[0].split(":")[0]),
            "meaning": meaning,
            "group": group,
            "unit": unit,
            "normal": REFERENCE_RANGES.get(v),
            "min": float(max(low, values.quantile(0.001))),
            "max": float(min(high, values.quantile(0.999))),
            "median": float(values.median()),
            "survivor_median": float(X.loc[y == 0, f"{v}__last"].median()),
            "death_median": float(X.loc[y == 1, f"{v}__last"].median()),
            "measured_pct": float(100 * X[f"{v}__last"].notna().mean()),
        }
    return meta


def subgroup_table(final: dict, n_boot: int = 500) -> pd.DataFrame:
    """Test-set AUROC (95% CI) and calibration-in-the-large per subgroup, M1 and M3 at 24 h."""
    y = final["y_test"]
    cohort = pd.read_parquet(COHORT_PATH).set_index(ID).loc[y.index]
    groups = {
        "ICU type": cohort["ICUType"].map(ICU_TYPES),
        "Age band": age_band(cohort["Age"]).astype(str),
        "Sex": cohort["Gender"].map({0: "Female", 1: "Male"}),
    }
    preds = {m: final["models"][(24, m, "hgb")]["test_pred"] for m in ["M1", "M3"]}
    rows = []
    for subgroup, values in groups.items():
        for group in values.dropna().unique():
            mask = (values == group).to_numpy()
            y_g = y[mask]
            boot = bootstrap_auroc(y_g, {m: p[mask] for m, p in preds.items()}, n_boot=n_boot)
            for m, p in preds.items():
                rows.append(
                    {
                        "subgroup": subgroup,
                        "group": group,
                        "model": m,
                        "patients": int(mask.sum()),
                        "deaths": int(y_g.sum()),
                        "auroc": roc_auc_score(y_g, p[mask]),
                        "ci_low": boot[m].quantile(0.025),
                        "ci_high": boot[m].quantile(0.975),
                        "predicted_%": 100 * p[mask].mean(),
                        "observed_%": 100 * y_g.mean(),
                    }
                )
    return pd.DataFrame(rows)


def evidence_tables(final: dict) -> dict[str, pd.DataFrame]:
    """Calibration and decision-curve data on the test set at 24 h (M1, M2, M3)."""
    y = final["y_test"]
    preds = {m: final["models"][(24, m, "hgb")]["test_pred"] for m in ["M1", "M2", "M3"]}
    calib = pd.concat(
        [calibration_table(y, p).reset_index().assign(model=m) for m, p in preds.items()]
    )
    thresholds = np.linspace(0.02, 0.5, 49)
    curves = {
        "threshold": thresholds,
        **{m: net_benefit(y, p, thresholds) for m, p in preds.items()},
    }
    curves["Alert everyone"] = net_benefit(y, np.ones(len(y)), thresholds)
    return {"calibration": calib, "decision_curve": pd.DataFrame(curves)}


def trajectory_table() -> pd.DataFrame:
    """Median and IQR of every variable, hours 0-48 in 2-hour bins, training set, by outcome."""
    long = pd.read_parquet(LONG_PATH)
    cohort = pd.read_parquet(COHORT_PATH).query("included and split == 'train'").set_index(ID)
    long = long[long[ID].isin(cohort.index)]
    tables = []
    for outcome, label in [(TARGET, "In-hospital death"), (SECONDARY_TARGET, "ICU stay > 17 days")]:
        y = cohort[outcome].dropna()
        bands = trajectory_bands(long[long[ID].isin(y.index)], y, TIME_VARYING, 48, 2)
        tables.append(bands.assign(outcome_name=label))
    return pd.concat(tables, ignore_index=True)


def ward_table(models: dict) -> pd.DataFrame:
    """Quick-calculator risks for every test patient, at every checkpoint and for every outcome.

    Patients get an anonymous bed number (random order, fixed seed) instead of their RecordID.
    `actual` is what really happened (missing for stay outcomes when the patient died).
    """
    cohort = pd.read_parquet(COHORT_PATH).query("included and split == 'test'").set_index(ID)
    rng = np.random.default_rng(7)
    beds = pd.Series(rng.permutation(len(cohort)) + 1, index=cohort.index, name="bed")
    rows = []
    for T in TIMELINE_LANDMARKS:
        X, _ = load_dataset(T, TARGET, "test")  # every test patient
        for outcome in TIMELINE_OUTCOMES:
            m = models[(T, outcome, "quick")]
            risk = m["pipeline"].predict_proba(X[m["columns"]])[:, 1]
            rows.append(
                pd.DataFrame(
                    {
                        "bed": beds.loc[X.index].to_numpy(),
                        "landmark": T,
                        "outcome": outcome,
                        "risk": risk,
                        "actual": cohort.loc[X.index, outcome].to_numpy(),
                    }
                )
            )
    ward = pd.concat(rows, ignore_index=True)
    info = pd.DataFrame(
        {
            "bed": beds.to_numpy(),
            "icu": cohort["ICUType"].map(ICU_TYPES).to_numpy(),
            "age": cohort["Age"].to_numpy(),
        }
    )
    return ward.merge(info, on="bed")


def kpis() -> dict:
    cohort = pd.read_parquet(COHORT_PATH)
    included = cohort[cohort["included"]]
    test = pd.read_csv(RESULTS_DIR / "test_metrics_mortality.csv")
    best = test.query("landmark == 24 and model == 'M3' and algorithm == 'hgb'").iloc[0]
    y_test = included[included["split"] == "test"]
    saps = y_test["out-SAPS-I"]
    return {
        "stays": len(cohort),
        "cohort": len(included),
        "train": int((included["split"] == "train").sum()),
        "test": int((included["split"] == "test").sum()),
        "deaths_pct": float(100 * included[TARGET].mean()),
        "best_auroc": float(best["auroc"]),
        "saps_auroc": float(roc_auc_score(y_test.loc[saps.notna(), TARGET], saps.dropna())),
        "features_m3": 556,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    if "--ward-only" in sys.argv:  # reuse the trained calculators, rebuild the ward table only
        ward_table(joblib.load(DASH_DIR / "calculator.joblib")).to_parquet(
            DASH_DIR / "ward.parquet", index=False
        )
        logger.info("Ward table written")
        return
    specs = json.loads((RESULTS_DIR / "final_specs.json").read_text())["models"]
    shap_results = joblib.load(RESULTS_DIR / "shap_24h.joblib")
    final = joblib.load(RESULTS_DIR / "final_primary.joblib")

    main_vars, extra_vars = calculator_variables(shap_results)
    logger.info("Calculator main inputs: %s", main_vars)
    models, calc_metrics = train_calculators(main_vars, specs)
    joblib.dump(models, DASH_DIR / "calculator.joblib")
    ward_table(models).to_parquet(DASH_DIR / "ward.parquet", index=False)
    calc_metrics.to_csv(DASH_DIR / "calculator_metrics.csv", index=False)

    meta = {
        "main": main_vars,
        "extra": extra_vars,
        "inputs": input_meta(main_vars, extra_vars),
        "landmarks": TIMELINE_LANDMARKS,
        "outcomes": TIMELINE_OUTCOMES,
        "icu_types": {str(k): v for k, v in ICU_TYPES.items()},
        "kpis": kpis(),
    }
    (DASH_DIR / "meta.json").write_text(json.dumps(meta, indent=2))

    shares = pd.DataFrame({name: s for name, (s, _) in shap_results.items()}).fillna(0)
    shares.rename_axis("variable").reset_index().to_csv(DASH_DIR / "importance.csv", index=False)
    for name in ["remove_greedy", "remove_each", "keep_top"]:
        for outcome in [TARGET, SECONDARY_TARGET]:
            joblib.load(RESULTS_DIR / f"{name}_{outcome}.joblib").to_csv(
                DASH_DIR / f"{name}_{outcome}.csv", index=False
            )

    subgroup_table(final).to_csv(DASH_DIR / "subgroups.csv", index=False)
    for name, table in evidence_tables(final).items():
        table.to_csv(DASH_DIR / f"{name}.csv", index=False)
    trajectory_table().to_parquet(DASH_DIR / "trajectories.parquet", index=False)
    pd.read_csv(COHORT_FLOW_PATH).to_csv(DASH_DIR / "cohort_flow.csv", index=False)
    logger.info("Dashboard data written to %s", DASH_DIR)


if __name__ == "__main__":
    main()

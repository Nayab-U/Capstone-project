# Analysis protocol (pre-registered)

*Health Real-World Evidence (RWE) Based AI-Powered Patient Journey Intelligence Platform*

| | |
|---|---|
| Version | v1.0, drafted 2026-10-22, frozen 2026-10-29 |
| Status | **Frozen 2026-10-29, before model development.** Only a run-time check had been made (default M1 and M3 at 24 h, training-set CV), and it changed no rule here. Both team members should still read and sign off on it. |
| Rule | After the freeze, nothing above the "Deviations" section changes. Every change is added there with a date and a reason. |

## 1. Question and hypotheses

**Question.** Do early ICU trajectories (vital signs and lab values in the first 6, 12 and 24 hours) add
meaningful information about in-hospital mortality beyond what is known at admission and the most
recent values?

- **H0:** once the admission data and the latest values at hour T are known, the trajectory shape adds no
  predictive information.
- **H1:** trajectory features (trends, variability, extremes, measurement patterns) add information that
  is statistically reliable and large enough to matter (decision rule, section 7).

Both results will be reported. A well-supported null result is a valid finding.

## 2. Data and cohort

- **Data:** PhysioNet/CinC Challenge 2012 (de-identified, derived from MIMIC-II), sets a, b and c,
  12,000 ICU stays. Outcomes are available for all three sets. Every released stay lasted at least 48 h.
- **Inclusion:** every stay with a known in-hospital death outcome.
- **Exclusions, applied in this order:** (1) missing outcome; (2) age under 18 or missing;
  (3) no vital sign or lab value recorded in hours 0-6.
- **Cohort flow** (`src/cohort.py`, checked against `sql/01_cohort.sql`):

| Step | Remaining | Excluded |
|---|---:|---:|
| All ICU stays (sets a, b, c) | 12,000 | 0 |
| Outcome known | 12,000 | 0 |
| Age known and >= 18 | 11,981 | 19 |
| At least one measurement in hours 0-6 | **11,888** | 93 |

- **Cleaning:** `-1` codes in Gender, SAPS-I, SOFA and length of stay become missing. Values outside the
  plausible ranges in `src/config.py` (`PLAUSIBLE_RANGES`, one range per variable) become missing.
  `src/validate.py` (pandera) checks every rule before any file is saved.
- **Scope statement for every result:** findings apply to adult patients still in the ICU at 48 hours,
  not to all ICU admissions.

## 3. Outcomes

| | Primary | Secondary |
|---|---|---|
| Name | In-hospital mortality | Prolonged stay |
| Definition | `In-hospital_death = 1` | Length of stay **> 17 days** |
| Population | Whole cohort | Survivors with a known length of stay |
| Threshold source | n/a | 75th percentile of length of stay among **training** survivors (fixed 2026-10-22) |
| Training prevalence | 1,112 / 7,921 (14.0%) | 1,550 / 6,707 (23.1%) |

Patients who died are left out of the secondary outcome, because death competes with a long stay.
102 training survivors with an unknown length of stay are left out of the secondary outcome only.

## 4. Landmarks and models

Predictions are made at **T = 6, 12 and 24 hours** using only observations with a timestamp at or before
hour T. Hour 48 is excluded, because every patient is alive at 48 h by construction.

| Model | Features | Comparison it isolates |
|---|---|---|
| **M1** admission snapshot | Age, sex, height, weight, ICU type; first value of each variable in hours 0-2, plus a missing indicator | Baseline |
| **M2** latest state | M1 + last value of each variable at or before T, time since that value | M2 − M1: value of newer numbers |
| **M3** trajectory | M2 + last − first, linear slope, % change, SD, range, coefficient of variation, number of direction changes, min, max, time outside the reference range, number of measurements, mean gap between measurements | M3 − M2: value of the trajectory (the hypothesis) |
| **M3-nofreq** | M3 without number of measurements and mean gap | Physiology versus clinician behaviour |

Reference ranges for "hours outside range" are in `src/config.py` (`REFERENCE_RANGES`). Each value is
assumed to hold until the next measurement of the same variable or hour T. Exact feature definitions:
`docs/features.md`. Feature tables: `src/feature_engine.py`.

**Algorithms**, the same for every model so differences reflect information and not algorithm choice:
- L2-regularised logistic regression (standardised features, median imputation and missing indicators).
- `HistGradientBoostingClassifier` (native missing-value handling).

## 5. Leakage rules

1. SAPS-I and SOFA are never features. SAPS-I is used only as a benchmark score.
2. Length of stay and Survival are never features.
3. No observation after hour T enters a model for landmark T. This is enforced by a unit test
   (`tests/test_cohort.py` now; a dedicated leakage test on the feature tables in Week 2).
4. All preprocessing (scaling, imputation) is fitted inside a scikit-learn `Pipeline` on training folds only.
5. Feature choices are made only from the training set.

## 6. Splits and evaluation

- **Test set:** set c (3,967 patients, 578 deaths, 14.6%). It is **locked until Day 10**: nobody looks at its
  features, plots or metrics before then. This replaces the guide's 20% random hold-out with its suggested
  alternative (guide 4.1), a cleaner external-style check, since outcomes exist for all three sets.
- **Training set:** sets a + b (7,921 patients, 1,112 deaths, 14.0%). Model selection uses stratified 5-fold
  cross-validation, repeated 3 times, random seed 42.
- One row per patient; a test asserts that no patient is in both sets.
- **Model development, from simple to tuned** (training set only):
  1. No-skill floor (training death rate for everyone) and SAPS-I alone.
  2. Each algorithm with default settings (logistic regression C = 1; gradient boosting with
     scikit-learn defaults and early stopping).
  3. **Hyperparameter tuning** by 5-fold CV AUROC (seed 43, different from the evaluation folds),
     separately for each algorithm, model (M1, M2, M3, M3-nofreq) and landmark, so no model is
     favoured. Logistic regression: C in {0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1}. Gradient boosting:
     20 random combinations of learning rate, leaf nodes, minimum leaf size, L2 penalty and feature share
     (`src/models.py`).
  4. Tuned models are re-evaluated with the repeated CV above. The **final model** of each kind is the
     tuned version; the main algorithm for the headline figure is the one with the higher mean CV AUROC
     for M3 at 24 h (ties within 0.005: the one with the lower Brier score). Both algorithms are reported.
- **Secondary outcome:** same features, same tuned hyperparameters as for mortality (no separate tuning).
- **Metrics:** AUROC (headline), AUPRC (compared with prevalence), Brier score, calibration curve and slope,
  decision-curve analysis over plausible alert thresholds, SAPS-I AUROC on the same test set as benchmark.
- **Comparison:** ΔAUROC for M2 − M1 and M3 − M2 on the test set, with a 95% CI from 1,000 paired bootstrap
  resamples (seed 42); likelihood-ratio test for the nested logistic regressions; information-gain curve
  (ΔAUROC with CI at 6, 12 and 24 h) for both outcomes.

## 7. Decision rule (primary outcome, per landmark)

Trajectories **add meaningful information** at landmark T if all three hold for M3 − M2:

1. the 95% bootstrap CI of ΔAUROC excludes 0;
2. the point estimate of ΔAUROC is **≥ 0.01**;
3. calibration and Brier score of M3 are not worse than M2, defined as: Brier(M3) ≤ Brier(M2) + 0.001,
   and |calibration slope(M3) − 1| ≤ |calibration slope(M2) − 1| + 0.05, on the test set.

Otherwise the result is reported as **"no meaningful added value detected"**. The rule is applied to
gradient boosting and logistic regression separately; if they disagree, both are reported, and the
headline uses the main algorithm chosen in section 6.

## 8. Sensitivity and subgroup analyses

- Imputation: gradient boosting with native missing handling versus median plus indicator.
- Admission snapshot window: hours 0-2 versus 0-4.
- M3 with and without measurement-pattern features (section 4).
- Subgroups: ICU type, age band (<65, 65-79, 80+), sex. AUROC and calibration with 95% CI per group.
  Training-set deaths: all groups have ≥ 100 except **Cardiac Surgery Recovery (76 deaths)**, which is
  reported as exploratory, with a small-sample warning.

## 9. Limitations stated in every output

Retrospective, single hospital system (MIMIC-II era); only stays of 48 h or longer; association, not
causation; treatments are unrecorded and shape the trajectories; measurement frequency reflects clinician
concern; do-not-resuscitate patients are not excluded. This is a research prototype, not for clinical use.

## Deviations

| Date | Change | Reason |
|---|---|---|
| 2026-10-29 | Both pipelines drop columns with fewer than 10 values in the training data (`DropSparseColumns`, fitted per fold). | Gradient boosting crashed on columns that are empty in a fold (four 6 h cholesterol columns with one value each). Added after the freeze but **before any cross-validation or test result was seen**; it only removes near-empty columns. |
| 2026-11-02 | **Exploratory Week 3 additions, made after the Day 10 verdict** (they do not change it): (1) SHAP importance and variable-removal experiments (notebook 05); (2) a prediction timeline at 2, 6, 12, 24 and 48 h, with two new outcomes: death within 7 days of ICU admission and ICU stay > 7 days among survivors (notebook 06); (3) "calculator" models using only the latest values, for the dashboard. | Requested to map how early and how far ahead the data can predict, and to build a usable dashboard. 2 h and 48 h borrow the tuned settings of 6 h and 24 h. All of these were scored on set c after the verdict was frozen, so they are reported as exploratory. |

# Health Real-World Evidence (RWE) Based AI-Powered Patient Journey Intelligence Platform

Do the first hours of an ICU stay tell us more about a patient's outcome than what we know at admission? An end-to-end study of 11,888 ICU stays from PhysioNet 2012.

> ⚠️ **Research prototype** built on retrospective, de-identified data. **Not for clinical use.**

## Summary

| | |
|---|---|
| **Question** | Do the first 6, 12 and 24 hours of vital signs and lab values (the *trajectory*) predict in-hospital death better than admission data plus the latest values? |
| **Answer** | **No meaningful added value** by the pre-registered decision rule, at any time point. The trajectory adds at most +0.013 AUROC. |
| **What matters** | **Up-to-date values.** The latest measurements add +0.02 to +0.07 AUROC over the admission snapshot. |
| **Best model** | Gradient boosting at 24 h: **AUROC 0.844** on the locked test set, against 0.657 for the SAPS-I clinical score. |
| **Key signals** | Glasgow Coma Score (alertness), kidney markers (BUN, urine), age, breathing. |
| **Deliverable** | A 9-page Streamlit dashboard with a risk calculator and ward view. |

## Contents

1. [Data](#1-data)
2. [Exploratory data analysis](#2-exploratory-data-analysis)
3. [Study design: three nested models](#3-study-design-three-nested-models)
4. [Trying models and selecting the best](#4-trying-models-and-selecting-the-best)
5. [Training the final models](#5-training-the-final-models)
6. [Test set results](#6-test-set-results)
7. [Removing features: which ones weigh most](#7-removing-features-which-ones-weigh-most)
8. [Prediction timeline](#8-prediction-timeline)
9. [Dashboard](#9-dashboard)
10. [Limitations](#10-limitations)
11. [How to run it](#11-how-to-run-it)

---

## 1. Data

**Source.** [PhysioNet/Computing in Cardiology Challenge 2012](https://physionet.org/content/challenge-2012/1.0.0/): 12,000 de-identified adult ICU stays (sets a, b and c), derived from MIMIC-II. Each stay has 5 admission descriptors (age, sex, height, weight, ICU type), up to 37 vital signs and lab values recorded at irregular times over the first 48 hours, and outcomes (in-hospital death, length of stay, SAPS-I, SOFA). Only stays of 48 hours or longer were released.

### Cleaning and validation

- **Hidden missing values:** `-1` meant "unknown" for sex and the scores; recoded as missing.
- **Impossible values** (pH 735, potassium 22.9, temperature −17.8 and similar) set to missing, using a documented plausible range for each of 42 variables.
- **Automatic checks:** a pandera schema checks ranges, codes, duplicates and time order. Nothing is saved if a rule fails.
- **Double implementation:** the cohort and time windows are built in both pandas and DuckDB SQL; tests confirm they match.

### Cohort

| Step | Patients | Excluded |
|---|---:|---:|
| All ICU stays (sets a, b, c) | 12,000 | |
| Outcome known | 12,000 | 0 |
| Age known and ≥ 18 | 11,981 | 19 |
| At least one measurement in hours 0–6 | **11,888** | 93 |

### Train / test split

**Training:** sets a + b, 7,921 patients (14.0% died). **Test:** set c, 3,967 patients (14.6% died). The test set stayed **locked** until every modelling choice was frozen, then it was opened once.

### Outcomes

| Outcome | Definition | Rate |
|---|---|---:|
| **In-hospital death** (primary) | died in hospital | 14.2% |
| Prolonged stay (secondary) | survivor with ICU stay > 17 days (75th percentile of training survivors) | 23% of survivors |
| Death within 7 days (dashboard) | died within 7 days of ICU admission | 7.6% |
| ICU stay > 7 days (dashboard) | survivor still in the ICU after a week | 66% of survivors |

## 2. Exploratory data analysis

All exploration used the **training set only**, so the test set could not influence any choice.

![Median and spread of key measurements over the first 24 hours, survivors vs non-survivors](reports/figures/eda_trajectories_0_24h.png)

*Median and spread of key measurements over the first 24 hours, survivors vs non-survivors.*

- **Non-survivors are older and sicker on arrival:** median age 74 vs 66; 50% vs 34% come from the medical ICU.
- **GCS is the clearest trajectory:** survivors dip after surgery (sedation) then recover to 14–15; non-survivors stay around 9.
- **Most other variables start apart and run in parallel** (BUN, creatinine, heart rate, urine): their information is there early and does not need a trend.
- **Which tests are ordered carries signal:** patients with a lactate test died 18.5% of the time vs 9.7% without one.
- **Sparse labs:** by 24 h lactate is measured in 49% of patients, albumin in 33%. Missingness itself is informative.

## 3. Study design: three nested models

Predictions are made at **6, 12 and 24 hours**, using only data recorded up to that hour. Each model adds one layer of information to the previous one, so the difference between two models measures exactly what that layer adds.

| Model | Knows | Features | Comparison |
|---|---|---:|---|
| **M1** admission snapshot | age, sex, height, weight, ICU type + first value of each variable (0–2 h) | 45 | baseline |
| **M2** latest state | M1 + most recent value of each variable and how old it is | 119 | M2 − M1: value of newer numbers |
| **M3** trajectory | M2 + slope, change, variability, min/max, hours out of range, measurement counts | 556 | **M3 − M2: value of the trajectory** |
| M3-nofreq | M3 without measurement counts | 482 | physiology vs clinician behaviour |

**Pre-registered decision rule** (frozen before training). Trajectories add meaningful information only if, for M3 − M2 on the test set, **all four** hold:

1. the 95% bootstrap CI of ΔAUROC excludes 0;
2. ΔAUROC ≥ 0.01;
3. the Brier score is not worse;
4. calibration is not worse.

**Leakage safeguards:** SAPS-I, SOFA, length of stay and survival are never features; a unit test scrambles all data after hour T and checks no feature changes; imputation and scaling sit inside scikit-learn pipelines; the test set is used once.

## 4. Trying models and selecting the best

Models were built from simplest to most complex and compared with cross-validation on the training set (5 folds × 3 repeats, identical folds for every model so comparisons are paired). Two algorithms were tried throughout: **L2 logistic regression** (simple, interpretable) and **histogram gradient boosting** (non-linear, handles missing values natively).

| Step | Model | CV AUROC (24 h) | What we learned |
|---:|---|---:|---|
| 0 | Coin flip / SAPS-I score | 0.50 / 0.66 | the bar to beat |
| 1 | Descriptors only (age, sex, size, ICU) | 0.69 | already beats SAPS-I |
| 2 | M1, gradient boosting | 0.76 | first values help a lot |
| 2 | M3, logistic regression, default settings | 0.79 | over-fits (calibration slope 0.43) |
| 3 | M3, logistic regression, tuned (C = 0.003) | 0.825 | strong regularisation fixes it |
| 3 | **M3, gradient boosting, tuned** | **0.841** | **best: chosen as main algorithm** |

![Tuned models, cross-validated AUROC on the training set](reports/figures/cv_auroc_tuned.png)

*Tuned models, cross-validated AUROC on the training set. M2 and M3 almost overlap: the early sign that trajectories add little.*

**Why gradient boosting:** highest AUROC at every landmark, no imputation needed, and it captures non-linear effects (e.g. both very low and very high heart rate are risky).

## 5. Training the final models

- **Hyperparameter tuning:** each model (M1, M2, M3, M3-nofreq) × landmark (6, 12, 24 h) × algorithm got its own search with inner 5-fold CV, so no model is disadvantaged by poor settings.
- **Sensitivity checks:** a different imputation method and a 0–4 h admission window changed nothing important.
- **Freezing:** the chosen settings were written to `final_specs.json` and the protocol was frozen (v1.0) before the test set was touched.
- **Final fit:** each frozen model was refit on all 7,921 training patients, then scored once on the 3,967 test patients.

## 6. Test set results

| Gradient boosting, in-hospital death | 6 h | 12 h | 24 h |
|---|---|---|---|
| AUROC M1 / M2 / M3 | 0.770 / 0.793 / 0.800 | 0.770 / 0.819 / 0.831 | 0.770 / 0.836 / **0.844** |
| **M2 − M1** (newer values) | +0.024 [0.011, 0.037] | +0.049 [0.035, 0.064] | +0.066 [0.050, 0.082] |
| **M3 − M2** (trajectory) | +0.006 [−0.000, 0.012] | +0.013 [0.005, 0.020] | +0.008 [0.001, 0.016] |
| Decision rule | ✗ fails: CI, size | ✗ fails: calibration | ✗ fails: size |

![Information gain on the test set with 95% bootstrap intervals](reports/figures/information_gain_mortality.png)

*Information gain on the test set with 95% bootstrap intervals.*

- **Verdict: no meaningful added value from trajectories** at any landmark. Logistic regression found no reliable gain either.
- **Near miss at 12 h:** the gain was real and ≥ 0.01, but M3's calibration (slope 1.10 vs 0.995) failed the frozen rule. It is reported as is.
- **Newer values matter a lot:** M2 beats M1 clearly, more with every hour.
- **Against SAPS-I:** the 24 h model wins by +0.19 AUROC [0.165, 0.211]. AUPRC 0.493 vs a 0.146 base rate.
- **Calibration:** the model slightly under-predicts death (about 2 percentage points); logistic regression is closer to calibrated.
- **Prolonged stay:** same pattern, no trajectory gain (−0.006 to +0.002).
- **Subgroups:** men 0.844, women 0.842; age < 65 0.856, 80+ 0.817; medical ICU lowest (0.795).

## 7. Removing features: which ones weigh most

SHAP values (summed per variable) ranked the inputs of the main model. Then variables were **removed one after another**, re-training and re-ranking after each removal, to see how much each one really carries.

| Rank | In-hospital death (share of importance) | ICU stay > 17 days |
|---|---|---|
| 1 | GCS 15% | respiratory rate 16% |
| 2 | BUN 10% | GCS 11% |
| 3 | Age 8% | PaO2 8% |
| next | respiratory rate, urine, heart rate (5–6% each) | ICU type, BUN, heart rate |

| Removed (cumulative) | none | GCS | + BUN | + Age | + Resp. rate | + Urine | 10 removed |
|---|---:|---:|---:|---:|---:|---:|---:|
| CV AUROC | 0.841 | **0.818** | 0.817 | 0.801 | 0.796 | 0.790 | 0.771 |

![AUROC as the most important remaining variable is removed, one at a time](reports/figures/feature_removal_curve.png)

*AUROC as the most important remaining variable is removed, one at a time.*

- **GCS carries unique information:** removing it costs −0.023, the largest single loss.
- **After GCS, information is redundant:** removing BUN costs only 0.001, because creatinine and urine carry similar kidney signals.
- **Even with the 10 strongest variables gone,** AUROC is 0.771, still above SAPS-I.
- **Few variables are enough:** the latest values of 7 measurements (GCS, respiratory rate, BUN, PaO2, heart rate, urine, temperature) reach about 0.81. This justified the dashboard's 7-input calculator (0.821 on the test set).
- **This explains the main finding:** information is spread over many overlapping measurements, so trends add little once the latest values are known.

## 8. Prediction timeline

An exploratory extension after the main verdict: how accuracy grows the longer a patient is observed, for four outcomes (test AUROC, M3).

| Outcome | 2 h | 6 h | 12 h | 24 h | 48 h |
|---|---:|---:|---:|---:|---:|
| Death within 7 days | 0.73 | 0.78 | 0.81 | 0.84 | **0.88** |
| In-hospital death | 0.76 | 0.80 | 0.83 | 0.84 | **0.88** |
| ICU stay > 7 days | 0.69 | 0.73 | 0.74 | 0.76 | **0.80** |
| ICU stay > 17 days | 0.73 | 0.75 | 0.78 | 0.79 | **0.81** |

Every extra hour helps; useful early warning (AUROC ≥ 0.80 for death) starts around 6–12 h. Death is easier to predict than length of stay, which also depends on discharge planning.

## 9. Dashboard

A 9-page Streamlit app for a clinical-manager audience, launched with `make app`.

| Page | What it shows |
|---|---|
| Overview | the question, the answer and the information-gain curve |
| Risk calculator | four risks for one patient from 7 key values (more in a dropdown), traffic-light colours and SHAP reasons |
| Ward view | all test patients as colour-coded tiles; reveal outcomes; time lapse 2 → 48 h |
| Prediction timeline | AUROC of the 4 outcomes at 5 checkpoints |
| Key drivers | importance, removal one after another, how few variables are enough |
| Model evidence | test AUROC, the decision rule, calibration and decision curve |
| Trajectories | median and spread over 48 h for any variable |
| Subgroups | forest plot and calibration by ICU type, age band and sex |
| Data & method | cohort funnel, safeguards and limitations |

**The colours are checked against real outcomes:** at 24 h, test patients coloured green died 4% of the time, yellow 16%, orange 37% and red 49%.

| Risk calculator | Ward view |
|---|---|
| ![Risk calculator page](reports/figures/dashboard/calculator.png) | ![Ward view page](reports/figures/dashboard/ward.png) |

## 10. Limitations

- Covers only adults **still in the ICU at 48 h**; a real early-warning tool would also see patients who leave or die sooner.
- One hospital system from the MIMIC-II era; practice has changed since.
- **Association, not causation:** treatments are not recorded; a driver is not a treatment target.
- Measurement frequency reflects clinician concern; do-not-resuscitate decisions are not excluded.
- The model slightly under-predicts death and would need local recalibration before any use.
- The timeline, 7-day outcomes, calculator and ward view were added after the main verdict (exploratory).

## 11. How to run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups      # install dependencies
# put clean_wide_outcomes_a.csv, _b.csv, _c.csv in data/raw/
make reproduce            # data -> cohort -> features -> notebooks -> dashboard
make app                  # open the dashboard
make test                 # 48 automated tests
```

| Folder | Contents |
|---|---|
| `src/`, `sql/` | pipeline: cleaning, validation, cohort, features, models, evaluation, dashboard data |
| `notebooks/` | 02 EDA · 03 models (CV) · 04 test set · 05 drivers · 06 timeline |
| `app/` | Streamlit dashboard |
| `docs/` | protocol, data dictionary, feature definitions, model card, data card |
| `tests/` | validation, leakage, SQL = pandas, evaluation, dashboard |

Data is not included in the repository; obtain it from PhysioNet under its licence.

## Citation

- Silva I, Moody G, Scott DJ, Celi LA, Mark RG. *Predicting In-Hospital Mortality of ICU Patients: The PhysioNet/Computing in Cardiology Challenge 2012.* Computing in Cardiology 2012;39:245–248.
- Goldberger AL et al. *PhysioBank, PhysioToolkit, and PhysioNet.* Circulation 2000;101(23):e215–e220.

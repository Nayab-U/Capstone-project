# Model card: ICU risk models

*Health Real-World Evidence (RWE) Based AI-Powered Patient Journey Intelligence Platform*

| | |
|---|---|
| **Models** | (1) Research models M1, M2, M3 and M3-nofreq: histogram gradient boosting (main) and L2 logistic regression, at 6, 12 and 24 h. (2) Dashboard calculators: gradient boosting on the latest values, at 2, 6, 12, 24 and 48 h. |
| **Version** | v1.0, 2026-11-02. Specs frozen 2026-10-29 (`models/results/final_specs.json`). |
| **Developed by** | Capstone team (two-person data science capstone), October–November 2026 |
| **Code** | `src/models.py`, `src/experiments.py`, `src/dashboard_data.py` (scikit-learn 1.9) |
| **Status** | **Research prototype. Not validated for clinical use.** |

## Intended use

- **Primary:** to answer a research question: do early ICU trajectories add predictive information
  beyond admission data and the latest values? The models are instruments of that comparison.
- **Secondary:** to demonstrate, in a dashboard, how risk estimates and their reasons could be
  presented to a clinical manager.
- **Out of scope:** any decision about a real patient. That includes triage, treatment, resource
  allocation and limiting care. The models were not prospectively validated, are not calibrated for
  any current hospital, and only cover patients still in the ICU at 48 hours.

## Inputs

| Model | Inputs (all recorded at or before hour T) | Features |
|---|---|---:|
| M1 | age, sex, height, weight, ICU type; first value of 37 measurements in hours 0–2 | 45 |
| M2 | M1 + latest value and its age, per measurement | 119 |
| M3 | M2 + slope, change, % change, SD, range, CV, direction changes, min, max, hours outside the reference range, number of measurements, mean gap | 556 |
| Calculator (quick) | age, sex, height, weight, ICU type, ventilation, latest GCS, respiratory rate, BUN, PaO2, heart rate, urine, temperature | 13 |
| Calculator (detailed) | as quick, plus the latest value of all 37 measurements | 42 |

Missing values: gradient boosting handles them natively. Logistic regression uses median imputation
plus missing indicators, fitted inside the pipeline. Never used as inputs: SAPS-I, SOFA, length of
stay, survival.

## Outputs

The probability of the outcome:
- in-hospital death (primary);
- ICU stay > 17 days, among survivors (secondary);
- death within 7 days of ICU admission (dashboard);
- ICU stay > 7 days, among survivors (dashboard).

The dashboard also shows SHAP contributions per input, on the log-odds scale.

## Training and evaluation data

- **Data:** PhysioNet/CinC Challenge 2012 (see [data_card.md](data_card.md)).
- **Training:** sets a + b, 7,921 patients, 1,112 deaths (14.0%).
- **Test:** set c, 3,967 patients, 578 deaths (14.6%). Locked until every choice was frozen, then used
  once (Day 10).
- **Development:** stratified 5-fold cross-validation × 3 repeats on the training set. Hyperparameters
  were tuned per model and landmark (inner 5-fold CV).

## Performance (test set, in-hospital death)

| Landmark | M1 | M2 | M3 (gradient boosting) | M3 95% CI | Brier | Calibration slope |
|---|---|---|---|---|---|---|
| 6 h | 0.770 | 0.793 | 0.800 | | 0.106 | 1.10 |
| 12 h | 0.770 | 0.819 | 0.831 | | 0.100 | 1.10 |
| 24 h | 0.770 | 0.836 | **0.844** | [0.828, 0.860] | 0.096 | 1.02 |
| 48 h *(timeline)* | | 0.874 | 0.882 | [0.867, 0.897] | | |

- **Benchmark:** SAPS-I alone scores AUROC 0.657. The 24 h M3 beats it by +0.187 [0.165, 0.211].
- **AUPRC at 24 h:** 0.493, against a prevalence of 0.146.
- **Research verdict:** trajectories (M3 − M2) added **no meaningful value** by the pre-registered rule
  at 6, 12 or 24 h; the largest gain was +0.013 at 12 h. See [protocol.md](protocol.md) and notebook 04.
- **Dashboard calculator, quick model:** in-hospital death AUROC 0.749 (2 h), 0.774 (6 h), 0.793 (12 h),
  0.821 (24 h), 0.854 (48 h).
- **Other outcomes, M3 at 24 h:** death within 7 days 0.835, ICU stay > 7 days 0.758, ICU stay > 17
  days 0.786.

## Calibration

- **Gradient boosting slightly under-predicts death:** on average 2.2 percentage points below the
  observed rate at 24 h, with calibration slopes of 1.02–1.10 (somewhat too cautious).
- **Logistic regression is closer to calibrated** (slopes 0.84–0.98).
- **Any real use would need recalibration** on local data.

## Subgroup performance (test set, M3, 24 h)

| Group | Patients | Deaths | AUROC [95% CI] | Observed vs predicted death % |
|---|---:|---:|---|---|
| Male | 2,213 | 296 | 0.844 [0.817, 0.865] | 13.4 vs 11.4 |
| Female | 1,751 | 282 | 0.842 [0.819, 0.864] | 16.1 vs 13.6 |
| Age < 65 | 1,812 | 195 | 0.856 [0.826, 0.882] | 10.8 vs 9.6 |
| Age 65–79 | 1,300 | 195 | 0.824 [0.791, 0.851] | 15.0 vs 12.9 |
| Age 80+ | 855 | 188 | 0.817 [0.783, 0.847] | 22.0 vs 17.5 |
| Medical ICU | 1,367 | 290 | **0.795** [0.768, 0.823] | 21.2 vs 17.7 |
| Surgical ICU | 1,143 | 175 | 0.850 [0.821, 0.878] | 15.3 vs 12.5 |
| Coronary care | 589 | 69 | 0.824 [0.773, 0.871] ⚠ | 11.7 vs 11.4 |
| Cardiac surgery recovery | 868 | 44 | 0.860 [0.799, 0.915] ⚠ | 5.1 vs 4.4 |

⚠ = fewer than 100 deaths; treat as exploratory.

**Reliability gaps:**
- The medical ICU and patients aged 80+ have lower AUROC.
- Under-prediction is largest where death rates are highest (80+, medical ICU).
- Sexes perform equally.

## Most important inputs

By mean |SHAP|, gradient boosting M3 at 24 h:

| Rank | In-hospital death | ICU stay > 17 days |
|---:|---|---|
| 1 | GCS 15% | respiratory rate 16% |
| 2 | BUN 10% | GCS 11% |
| 3 | age 8% | PaO2 8% |
| next | respiratory rate, urine, heart rate | ICU type, BUN, heart rate |

Removing GCS costs −0.023 AUROC. Most other variables are redundant (notebook 05). **These are
associations, not causes**, and are not treatment targets.

## Limitations and risks

- **Selection:** only stays of 48 hours or more. Patients who die or leave earlier are missing, so a
  deployed early-warning model would face a different population.
- **Era and site:** one hospital system (MIMIC-II era). Practice, devices and documentation have
  changed since.
- **Clinician behaviour is in the data:** how often something is measured reflects concern, and
  untreated physiology is never observed.
- **Do-not-resuscitate decisions** were not excluded, so some predicted "deaths" reflect care choices.
- **Exploratory additions:** the 2 h and 48 h checkpoints, the 7-day outcomes and the calculator were
  added after the main verdict. The 2 h and 48 h checkpoints reuse the tuned settings of 6 h and 24 h.
- **Calculator blanks:** an empty field is read as "not measured", which the model treats as
  information. It is not the same as "normal".

## Ethical considerations

- **Data handling:** de-identified data under the PhysioNet licence. No re-identification attempts, and
  no patient-level data in the repository; the dashboard shows anonymous bed numbers only.
- **Fairness:** subgroup results can reveal gaps but cannot prove fairness. Small groups give wide
  intervals.
- **Presentation:** risk scores can anchor decisions. The dashboard shows a "not for clinical use"
  banner, the reasons behind every risk, and the model's accuracy next to each estimate.

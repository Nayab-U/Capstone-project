# Health Real-World Evidence (RWE) Based AI-Powered Patient Journey Intelligence Platform

**Research question:** do early ICU trajectories add information beyond admission data?

**An end-to-end, pre-registered study of 11,888 ICU stays (PhysioNet 2012).** It runs from raw files
to a validated pipeline, a statistically careful comparison of nested models, and an interactive
clinical evidence dashboard.

> ⚠️ Research prototype built on retrospective, de-identified data. **Not for clinical use.**

![Dashboard: overview](reports/figures/dashboard/overview.png)

## The answer in 30 seconds

| | |
|---|---|
| **Question** | Do the first 6, 12 and 24 hours of vital signs and lab values (their *trajectory*) predict in-hospital death better than what is known at admission plus the latest values? |
| **Answer** | **No meaningful added value** by the pre-registered decision rule, at any time point. The trend adds at most **+0.013 AUROC**. |
| **What does matter** | **Up-to-date values**: the latest measurements add **+0.02 to +0.07 AUROC** over the admission snapshot, more with every hour. |
| **Best model** | Gradient boosting, 24 h: **AUROC 0.844** on the locked test set, against **0.657** for the SAPS-I clinical score. |
| **Most important signals** | Glasgow Coma Score (alertness), kidney markers (BUN, urine), age, breathing. |
| **Practical message** | A hospital gets most of the value by keeping the latest values current; complex trajectory modelling buys little extra. |

---

## Contents

1. [Business question and goal](#1-business-question-and-goal)
2. [Hypotheses](#2-hypotheses)
3. [Data](#3-data)
4. [Workflow](#4-workflow)
5. [Data cleaning and validation](#5-data-cleaning-and-validation)
6. [Exploratory data analysis](#6-exploratory-data-analysis)
7. [Study design: three nested models](#7-study-design-three-nested-models)
8. [Modelling: from simple to tuned](#8-modelling-from-simple-to-tuned)
9. [Results: the six business questions](#9-results-the-six-business-questions)
10. [Key drivers, and what happens when we remove them](#10-key-drivers-and-what-happens-when-we-remove-them)
11. [Prediction timeline](#11-prediction-timeline-how-long-to-watch-what-to-predict)
12. [Dashboard](#12-dashboard)
13. [Challenges and how we solved them](#13-challenges-and-how-we-solved-them)
14. [Limitations and ethics](#14-limitations-and-ethics)
15. [Reproduce it](#15-reproduce-it)
16. [Repository map and documentation](#16-repository-map-and-documentation)

---

## 1. Business question and goal

ICU teams watch patients' numbers change hour by hour. Many prediction projects compare an
"admission" model with a "24-hour" model and conclude that time-series data helps. That comparison
is flawed: the 24-hour model wins partly because it simply sees *newer* numbers.

**This project separates the two effects.** The goal is not the best possible mortality predictor. It is
to answer one well-defined question honestly:

> **Do early patient trajectories add meaningful information about adverse outcomes beyond what is
> known at admission and from the most recent values?**

Six business questions follow from it. Section 9 answers each one.

| # | Question |
|---|---|
| 1 | Which early clinical patterns are associated with later adverse outcomes? |
| 2 ★ | Do trajectory features add value beyond admission-time data? |
| 3 | Which measurements and trends contribute most? |
| 4 | How does missing or irregular data affect the findings? |
| 5 | Do results vary across patient subgroups? |
| 6 | Can the process be reproduced efficiently? |

## 2. Hypotheses

- **H0:** once admission data and the latest values are known, the trajectory adds no predictive
  information about in-hospital mortality.
- **H1:** trajectory features (trends, variability, extremes, measurement patterns) add information
  that is statistically reliable and large enough to matter.

**Pre-registered decision rule**, frozen in [docs/protocol.md](docs/protocol.md) before any model was
trained. Trajectories add meaningful information at a landmark only if **all four** hold for M3 − M2
on the test set:

1. the 95% bootstrap CI of ΔAUROC excludes 0;
2. ΔAUROC ≥ 0.01;
3. the Brier score is not worse;
4. calibration is not worse.

## 3. Data

**PhysioNet/CinC Challenge 2012** ([physionet.org/content/challenge-2012](https://physionet.org/content/challenge-2012/1.0.0/)):
12,000 de-identified adult ICU stays (sets a, b, c), derived from MIMIC-II. Each stay has
5 descriptors at admission and up to 37 vital signs and lab values recorded at irregular times over
the first 48 hours, plus outcomes (in-hospital death, length of stay, survival, SAPS-I, SOFA).
PhysioNet only released stays of **48 hours or longer**.

**Cohort** (pandas and DuckDB SQL give identical counts):

| Step | Patients | Excluded |
|---|---:|---:|
| All ICU stays (sets a, b, c) | 12,000 | |
| Outcome known | 12,000 | 0 |
| Age known and ≥ 18 | 11,981 | 19 |
| At least one measurement in hours 0–6 | **11,888** | 93 |

**Split:** train on **sets a + b** (7,921 patients, 14.0% died); test on **set c** (3,967 patients,
14.6% died). The test set was **locked until every model choice was frozen**, then opened once.

**Outcomes**

| Outcome | Definition | Rate |
|---|---|---:|
| **In-hospital death** (primary) | died in hospital | 14.2% |
| **Prolonged stay** (secondary) | survivor with ICU stay > 17 days (75th percentile of training survivors) | 23% of survivors |
| Death within 7 days *(Week 3)* | died within 7 days of ICU admission | 7.6% |
| ICU stay > 7 days *(Week 3)* | survivor still in the ICU after a week | 66% of survivors |

Details: [docs/data_dictionary.md](docs/data_dictionary.md) · [docs/data_card.md](docs/data_card.md)

## 4. Workflow

```mermaid
flowchart LR
    A[3 raw CSVs<br/>12,000 stays] --> B[Clean + validate<br/>pandera rules]
    B --> C[Cohort + locked split<br/>pandas = DuckDB SQL]
    C --> D[EDA<br/>training set only]
    C --> E[Feature engine<br/>6 / 12 / 24 h<br/>leakage-tested]
    E --> F[Models M1 · M2 · M3<br/>simple → tuned, 5×3 CV]
    F --> G[Day 10: open test set<br/>bootstrap + decision rule]
    G --> H[Drivers · timeline<br/>subgroups]
    H --> I[Streamlit dashboard]
```

| Step | Code | Notebook |
|---|---|---|
| Clean, validate, cohort, split | [src/preprocess.py](src/preprocess.py), [src/validate.py](src/validate.py), [src/cohort.py](src/cohort.py), [sql/](sql/) | [02-cohort-eda](notebooks/02-cohort-eda.ipynb) |
| Features | [src/feature_engine.py](src/feature_engine.py) | |
| Models and evaluation | [src/models.py](src/models.py), [src/evaluate.py](src/evaluate.py), [src/experiments.py](src/experiments.py) | [03-models](notebooks/03-models.ipynb) |
| Test-set verdict | | [04-test-results](notebooks/04-test-results.ipynb) |
| Drivers and removal | [src/importance.py](src/importance.py) | [05-drivers](notebooks/05-drivers.ipynb) |
| Prediction timeline | [src/timeline.py](src/timeline.py) | [06-timeline](notebooks/06-timeline.ipynb) |
| Dashboard | [src/dashboard_data.py](src/dashboard_data.py), [app/](app/) | |

## 5. Data cleaning and validation

- **Hidden missing values:** `-1` meant "unknown" in sex and the outcome scores, so it is recoded as
  missing.
- **Impossible values** (pH 735, potassium 22.9, white cells 6,251, PaCO2 0, temperature −17.8) are set
  to missing. Every variable has a documented plausible range or a list of allowed codes.
- **Automatic checks:** a [pandera](src/validate.py) schema checks ranges, codes, duplicates, time
  order, one value per patient for descriptors, and that set c is always the test set. Nothing is
  saved if a rule fails.
- **Two independent implementations:** the cohort, first values and time windows are built in pandas
  and in DuckDB SQL, and tests assert they match.

## 6. Exploratory data analysis

All EDA uses the training set only ([notebook 02](notebooks/02-cohort-eda.ipynb)).

![Trajectories by outcome, 0–24 h](reports/figures/eda_trajectories_0_24h.png)

- **Non-survivors are older and sicker on arrival:** median age 74 vs 66, and 50% vs 34% come from the
  medical ICU.
- **GCS is the clearest "trajectory":** survivors dip after surgery (sedation), then recover to 14–15;
  non-survivors stay around 9. The gap grows from 0.25 to 1.20 IQRs between 6 h and 24 h.
- **Most other variables start apart and run in parallel** (BUN, creatinine, heart rate, urine). Their
  information is present early and does not need a trend.
- **Which tests are ordered says something.** Patients with a lactate test died 18.5% of the time,
  against 9.7% without one. The total number of tests barely separates the groups (AUROC 0.54).
- **Sparse labs:** lactate is measured in 49% of patients by 24 h, albumin in 33%. Missing values
  carry information.

## 7. Study design: three nested models

Predictions are made at **6, 12 and 24 hours**, using only data recorded up to that hour.

| Model | Knows | Features | Comparison it isolates |
|---|---|---:|---|
| **M1** admission snapshot | age, sex, height, weight, ICU type + first value of each variable (hours 0–2) | 45 | baseline |
| **M2** latest state | M1 + most recent value of each variable and its age | 119 | M2 − M1: value of newer numbers |
| **M3** trajectory | M2 + slope, change, variability, min/max, hours outside normal range, measurement counts | 556 | **M3 − M2: value of the trajectory** |
| **M3-nofreq** | M3 without measurement counts | 482 | physiology vs clinician behaviour |

**Leakage safeguards**
- SAPS-I, SOFA, length of stay and survival are never features.
- A unit test scrambles, and then deletes, all data after hour T and checks that no feature changes.
- Imputation and scaling sit inside scikit-learn Pipelines.
- The test set is used once.

Feature definitions: [docs/features.md](docs/features.md)

## 8. Modelling: from simple to tuned

Every model is cross-validated on the training set (5-fold × 3 repeats, the same folds for every
model so comparisons are paired). [Notebook 03](notebooks/03-models.ipynb).

| Step | Model | CV AUROC (24 h) | Lesson |
|---|---|---:|---|
| 0 | Coin flip / **SAPS-I score** | 0.50 / **0.66** | the bar to beat |
| 1 | Descriptors only (age, sex, size, ICU) | 0.69 | already beats SAPS-I |
| 2 | M1, gradient boosting | 0.76 | first values help a lot |
| 2 | M3, logistic regression, **default** | 0.79 | **over-fits**: calibration slope 0.43, *worse* than M2 |
| 3 | M3, logistic regression, **tuned** (C = 0.003) | 0.825 | strong regularisation fixes it (slope 0.93) |
| 3 | **M3, gradient boosting, tuned** | **0.841** | **best: chosen as main algorithm** |

- **Algorithms:** L2 logistic regression (interpretable reference) and histogram gradient boosting
  (handles missing values, non-linear). The same two were used for every model, so differences
  reflect information, not the algorithm.
- **Tuning:** each model and landmark got its own hyperparameter search (inner CV).
- **Sensitivity checks:** the imputation method and a 0–4 h admission window change nothing important.

## 9. Results: the six business questions

### Q2 ★ Do trajectories add value? **No meaningful added value.**

![Information gain on the test set](reports/figures/information_gain_mortality.png)

| Test set, gradient boosting | 6 h | 12 h | 24 h |
|---|---|---|---|
| AUROC M1 / M2 / M3 | 0.770 / 0.793 / 0.800 | 0.770 / 0.819 / 0.831 | 0.770 / 0.836 / 0.844 |
| **M2 − M1** (newer values) | +0.024 [0.011, 0.037] | +0.049 [0.035, 0.064] | +0.066 [0.050, 0.082] |
| **M3 − M2** (trajectory) | +0.006 [−0.000, 0.012] | **+0.013 [0.005, 0.020]** | +0.008 [0.001, 0.016] |
| Decision rule | ✗ CI, size | ✗ calibration | ✗ size |

- **The honest near miss:** at 12 h the trajectory gain was real and ≥ 0.01, but M3's calibration
  (slope 1.10 against 0.995) failed the frozen rule. We report it as is, rather than moving the goalposts.
- **Logistic regression** found no reliable gain at any landmark.
- **Prolonged stay** shows the same pattern: no trajectory gain at any landmark (−0.006 to +0.002).

### Q1 Which early patterns are associated with death?
Low or falling **GCS**, high **BUN**, low **urine output**, older **age**, a fast **heart rate**, a high
**oxygen need (FiO2)** and **lactate**. GCS diverges most clearly *over time*; most of the others
differ from the start (section 6).

### Q3 What contributes most?
GCS (15% of model importance), BUN (10%), age (8%), respiratory rate, urine and heart rate (about 5–6%
each). For a long stay, breathing dominates (respiratory rate 16%, PaO2 8%). Section 10 shows what
happens when they are removed.

### Q4 How does missing or irregular data affect the findings?
Measurement frequency reflects clinicians' concern: sicker patients get more tests. But the
measurement-count features add only **0 to +0.004 AUROC** (M3 − M3-nofreq), so the small trajectory
signal is mostly physiology. Imputation choices did not change the results.

### Q5 Do results vary across subgroups?
Test AUROC (M3, 24 h): **men 0.844, women 0.842**; age <65 0.856, 65–79 0.824, 80+ 0.817; ICU types
0.795 (medical) to 0.860 (cardiac surgery, small group with 44 deaths).
- **Reliability gaps:** the medical ICU and patients aged 80+ are predicted less well.
- **Calibration:** the model **under-predicts death by 0.3 to 4.5 percentage points** in every group. It
  is a uniform calibration offset, not a group-specific one.

### Q6 Can it be reproduced?
Yes, from three raw CSVs with **`make reproduce`**. There are 48 automated tests (validation, leakage,
SQL = pandas, decision rule, dashboard pages). Seeds are fixed, and heavy results are cached.

**Against SAPS-I:** the 24 h model beats the established ICU score by **+0.19 AUROC**
[0.165, 0.211]. Even the 2-hour snapshot (M1) beats it by +0.10 to +0.11.

## 10. Key drivers, and what happens when we remove them

![Removing the top variable, one after another](reports/figures/feature_removal_curve.png)

[Notebook 05](notebooks/05-drivers.ipynb) uses SHAP (summed per variable) on the main
model, then removes variables **one after another**, re-ranking after each removal.

| Removed (cumulative) | none | GCS | + BUN | + Age | + Resp. rate | + Urine | … 10 removed |
|---|---|---|---|---|---|---|---|
| CV AUROC | 0.841 | **0.818** | 0.817 | 0.801 | 0.796 | 0.790 | 0.771 |

- **GCS carries unique information:** removing it costs −0.023, the largest single loss. BUN then
  takes first place.
- **After GCS, the information is redundant.** Removing BUN costs only 0.001, most likely because
  creatinine and urine carry similar kidney signals.
- **Even with the 10 strongest variables removed,** AUROC is still 0.771, above SAPS-I and above M1.
- **Few variables are enough:** the latest values of just the **7 most important measurements** reach
  about 0.81 CV AUROC. The dashboard's 7-input calculator scores 0.821 on the test set.

**This explains the main finding:** information is spread across many overlapping measurements, so a
model that already has the latest values gains little from their trends.

## 11. Prediction timeline: how long to watch, what to predict

*Exploratory extension after the main verdict.* [Notebook 06](notebooks/06-timeline.ipynb)

![Prediction timeline](reports/figures/prediction_timeline.png)

| Test AUROC (M3) | 2 h | 6 h | 12 h | 24 h | 48 h |
|---|---|---|---|---|---|
| Death within 7 days | 0.73 | 0.78 | 0.81 | 0.84 | **0.88** |
| In-hospital death | 0.76 | 0.80 | 0.83 | 0.84 | **0.88** |
| ICU stay > 7 days | 0.69 | 0.73 | 0.74 | 0.76 | **0.80** |
| ICU stay > 17 days | 0.73 | 0.75 | 0.78 | 0.79 | **0.81** |

- **Every extra hour helps,** and the curves are still rising at 48 h.
- **Useful early warning starts around 6–12 h** (AUROC ≥ 0.80 for death).
- **Death is easier to predict than length of stay,** which also depends on discharge planning and
  bed availability.
- **Trends stay a small add-on at every checkpoint** (≤ +0.015).

## 12. Dashboard

A 9-page Streamlit app for a clinical manager audience. Run it with `make app`.

| Page | What it shows |
|---|---|
| **Overview** | the question, the answer, the information-gain curve |
| **Risk calculator** | four risks for one patient from 7 key values (more in a dropdown), traffic-light colours, SHAP reasons |
| **Ward view** | all test patients as colour-coded tiles; "reveal outcomes"; time lapse 2 → 48 h; follow one patient |
| **Prediction timeline** | AUROC of 4 outcomes at 5 checkpoints |
| **Key drivers** | importance, removal one after another, "how few are enough" |
| **Model evidence** | test-set AUROC, the decision rule, calibration, decision curve |
| **Trajectories** | median and IQR over 48 h, any variable |
| **Subgroups** | forest plot and calibration by ICU type, age band and sex |
| **Data & method** | cohort funnel, safeguards, limitations |

**The colours are validated on real patients.** At 24 h, test patients coloured green died **4%** of the
time, yellow **16%**, orange **37%** and red **49%**.

| Risk calculator | Ward view |
|---|---|
| ![Calculator](reports/figures/dashboard/calculator.png) | ![Ward](reports/figures/dashboard/ward.png) |

## 13. Challenges and how we solved them

| Challenge | Solution |
|---|---|
| Recordings stop at 48 h for every patient, so "stayed ≥ 48 h" cannot come from timestamps; an early filter wrongly dropped 172 patients | Rebuilt the cohort to the protocol's rules, with a documented flow table |
| Missing values hidden as `-1` and physically impossible values | 42 plausible ranges plus a pandera validation layer that blocks bad data |
| Easy to leak the future (SAPS-I, length of stay, data after hour T) | Leakage unit tests, a locked test set, a pre-registered protocol |
| Irregular, sparse labs (lactate 49%, cholesterol rare) | Tidy feature engine, missing indicators, a sparse-column filter (gradient boosting crashed on an empty column) |
| 556 features made logistic regression over-confident (slope 0.43) | Per-model hyperparameter tuning; regularisation fixed calibration |
| Measurement frequency mixes physiology with clinician behaviour | M3 with and without count features |
| A borderline result at 12 h was tempting to call a "yes" | The frozen decision rule was applied as written |
| Tuning takes about an hour | Every result is cached; notebooks re-run in seconds |
| A 556-feature model is unusable at the bedside | A 7-input calculator, justified by the removal experiments |

## 14. Limitations and ethics

- **Who it applies to:** adults **still in the ICU at 48 h**. A deployed early-warning tool would also
  see patients who leave or die sooner.
- **Data source:** one hospital system, from the MIMIC-II era.
- **Association, not causation:** treatments are unrecorded and shape the trajectories. A driver is not
  a treatment target.
- **Data quirks:** do-not-resuscitate decisions are not excluded. Measurement frequency reflects
  clinician concern.
- **Calibration:** the model slightly under-predicts death (about 2 percentage points overall). It would
  need recalibration before any real use.
- **Exploratory additions:** the timeline, the 7-day outcomes, the calculator and the ward view were
  added after the verdict.
- **Data handling:** data is never committed (`data/` and `models/` are git-ignored). The PhysioNet
  licence and citation apply.

Model card: [docs/model_card.md](docs/model_card.md)

## 15. Reproduce it

You need [uv](https://docs.astral.sh/uv/) (see [TOOLS.md](TOOLS.md)).

```bash
uv sync --all-groups                 # install Python and every dependency
# put clean_wide_outcomes_a.csv, _b.csv, _c.csv in data/raw/
make reproduce                       # data → cohort → features → notebooks → dashboard (~2-3 h)
make app                             # open the dashboard
make test                            # 48 tests
```

The raw files are a wide CSV export of the PhysioNet 2012 sets a, b and c: one row per patient
per timestamp, with outcomes joined.

Step by step: `make cohort` → `make features` → run notebooks 02–06 → `make dashboard-data` →
`make app`.

## 16. Repository map and documentation

```
├── app/                  Streamlit dashboard (streamlit_app.py + views/)
├── docs/                 protocol, data dictionary, features, model card, data card
├── notebooks/            02 EDA · 03 models (CV) · 04 test set · 05 drivers · 06 timeline
├── reports/figures/      figures and dashboard screenshots
├── sql/                  DuckDB views: cohort, first values, time windows
├── src/                  pipeline code (cleaning → features → models → evaluation → dashboard data)
├── tests/                validation, leakage, SQL = pandas, evaluation, dashboard
└── Makefile              one-line commands (make help)
```

| Document | Purpose |
|---|---|
| [docs/protocol.md](docs/protocol.md) | pre-registered analysis plan, decision rule, dated deviations |
| [docs/data_dictionary.md](docs/data_dictionary.md) | every variable: meaning, unit, ranges, coverage |
| [docs/features.md](docs/features.md) | exact feature definitions |
| [docs/data_card.md](docs/data_card.md) | dataset summary, provenance, known issues |
| [docs/model_card.md](docs/model_card.md) | intended use, performance, subgroups, limits |
| [Project explained (PDF)](reports/Patient_Journey_Intelligence_project_explained.pdf) | plain-language guide to every step, for non-specialists |
| [Slides (PDF)](reports/Patient_Journey_Intelligence_slides.pdf) · [Slides (PowerPoint)](reports/Patient_Journey_Intelligence_slides.pptx) | 15-slide presentation; the PowerPoint includes speaker notes |

**Citation:** Silva I, Moody G, Scott DJ, Celi LA, Mark RG. *Predicting In-Hospital Mortality of ICU
Patients: The PhysioNet/Computing in Cardiology Challenge 2012.* Computing in Cardiology 2012;39:245–248.
Goldberger AL et al. *PhysioBank, PhysioToolkit, and PhysioNet.* Circulation 2000;101(23):e215–e220.

# Data card: PhysioNet/CinC Challenge 2012 as used in this project

| | |
|---|---|
| **Dataset** | PhysioNet/Computing in Cardiology Challenge 2012: *Predicting mortality of ICU patients* |
| **Source** | https://physionet.org/content/challenge-2012/1.0.0/ (open access) |
| **Origin** | MIMIC-II, Beth Israel Deaconess Medical Center (Boston, USA); adult ICU stays |
| **De-identification** | Done by PhysioNet. Records carry an arbitrary RecordID; ages over 89 are recorded as 90. |
| **Licence and citation** | PhysioNet open-access terms; cite Silva et al. 2012 and Goldberger et al. 2000 (see README) |
| **Files used** | `data/raw/clean_wide_outcomes_{a,b,c}.csv`: a wide export of sets a, b and c, one row per patient per timestamp, with the outcome file joined. Never committed to git. |

## What is in it

- **12,000 ICU stays,** 4,000 per set. All three sets have outcomes.
- **898,352 rows,** about 5.2 million non-missing measurements.
- **5 descriptors at admission:** age, sex, height, weight, ICU type (coronary care, cardiac surgery
  recovery, medical, surgical).
- **37 time-series variables** at irregular times over the **first 48 hours:**
  - vital signs (heart rate, blood pressures, respiratory rate, temperature, GCS, urine, weight);
  - blood gases and ventilation (pH, PaO2, PaCO2, FiO2, SaO2, HCO3, lactate, mechanical ventilation);
  - chemistry (BUN, creatinine, glucose, sodium, potassium, magnesium, albumin, cholesterol);
  - liver and cardiac markers (ALP, ALT, AST, bilirubin, troponin I and T);
  - haematology (haematocrit, platelets, white cells).
- **Outcomes:** in-hospital death, length of stay (days), survival (days to death), SAPS-I, SOFA.

Variable-by-variable details (units, ranges, coverage): [data_dictionary.md](data_dictionary.md).

## Built-in selection: read this first

**PhysioNet released only stays of 48 hours or longer.** Every patient in this dataset was still in
the ICU at 48 hours. Results apply to that group, not to all ICU admissions.

## Study cohort

| Step | Patients |
|---|---:|
| All stays | 12,000 |
| Age known and ≥ 18 (19 excluded) | 11,981 |
| At least one measurement in hours 0–6 (93 excluded) | **11,888** |

| | Training (sets a + b) | Test (set c, locked) |
|---|---:|---:|
| Patients | 7,921 | 3,967 |
| In-hospital deaths | 1,112 (14.0%) | 578 (14.6%) |
| Death within 7 days | 574 (7.2%) | 334 (8.4%) |
| Survivors with ICU stay > 17 days | 1,550 / 6,707 (23.1%) | 736 / 3,342 (22.0%) |
| Survivors with ICU stay > 7 days | 4,442 / 6,707 (66.2%) | 2,220 / 3,342 (66.4%) |

**Cohort profile:**
- Median age 67.
- 44% female; sex unknown for 10 patients.
- ICU type: medical 36%, surgical 28%, cardiac surgery recovery 21%, coronary care 15%.
- Median length of stay 10 days.

## Known data issues and how they were handled

| Issue | Example | Handling |
|---|---|---|
| `-1` used as "unknown" | sex, SAPS-I, SOFA, length of stay | recoded to missing |
| Physically impossible values | pH 735, potassium 22.9, WBC 6,251, PaCO2 0, temperature −17.8 | a plausible range for every variable; values outside it become missing (`src/config.py`) |
| Highly irregular sampling | heart rate about 30 times in 24 h; lactate in only 49% of patients | features built from raw timestamps; missing indicators; native missing handling |
| Rare variables | troponin I (4% of patients by 24 h), cholesterol (7%) | kept; columns with < 10 training values are dropped inside the model pipeline |
| Mechanical ventilation charted only as "1" | no explicit "0" | treated as "ventilated by hour T" |
| Respiratory rate mostly missing for ventilated patients | 28% coverage by 24 h | its presence partly acts as a "not ventilated" flag (noted when interpreting) |
| Survival of 0 or below for 6 survivors | −23 days | treated as a recording error (no early death) |
| Unknown length of stay | 149 patients | kept for mortality; left out of the stay outcomes only |
| Outcome information that leaks | SAPS-I and SOFA use first-day data; length of stay and survival are known only afterwards | never used as features; SAPS-I only as a benchmark |

Every rule is enforced by the pandera schemas in `src/validate.py`, and nothing is saved if one fails.

## Known biases and limitations

- **Single health system and era** (MIMIC-II). Generalisation to other hospitals or to
  current practice is untested.
- **Measurement frequency reflects clinician concern,** not only physiology. Sicker patients are
  tested more.
- **Treatments are not recorded,** and they shape every trajectory.
- **Do-not-resuscitate status is not available,** so some deaths reflect care decisions.
- **Small subgroups:** the cardiac surgery and coronary care units have fewer than 100 test-set deaths.

## Handling and privacy

- Raw and processed data live in `data/` and model files in `models/`; both are git-ignored.
- The dashboard shows aggregate statistics and anonymous bed numbers, never RecordIDs.
- No attempt was made to re-identify anyone, and no records were uploaded to third-party services.

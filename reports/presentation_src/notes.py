"""Speaker script, v2 (light deck, story version).

One entry per slide: what to say, the key point, the transition, and a detailed technical background.
Used for the PowerPoint notes and for the PDF speaker script.
"""

S1, S2 = "Speaker 1", "Speaker 2"

CHAPTERS = ["The question", "Data and plan", "Learning", "The answer", "Optimising", "The tool",
            "What it means"]

SLIDES = [
    # ------------------------------------------------------------------ SPEAKER 1
    dict(key="title", n=1, ch=0, title="Title", speaker=S1, time="0:25",
         say=["Good afternoon, everyone. I'm Hafiza Nayab, and together with [Partner name] I'd like to tell you "
              "a story about the first hours of intensive care, and about what the data from those hours can and "
              "can't tell us.",
              "Our project is called PJIP, the Patient Journey Intelligence Platform. In the next fifteen "
              "minutes we'll go from one simple question, through twelve thousand real patient records, to a "
              "tool you'll see running live on this laptop."],
         punch="Smile, slow down and look at the room before the first sentence. Don't read the three numbers "
               "on the right; the talk will earn them one by one.",
         transition="Let me start with one patient.",
         tech=["PJIP = Patient Journey Intelligence Platform. The framing is health real-world evidence (RWE): "
               "evidence produced from routinely collected clinical data, not from a controlled trial.",
               "Data: PhysioNet / Computing in Cardiology Challenge 2012 (Silva et al., 2012). 12,000 "
               "de-identified adult ICU stays derived from the MIMIC-II database (Beth Israel Deaconess Medical "
               "Center, Boston).",
               "11,888 = final study cohort after exclusions (age < 18 or unknown: 19; no measurement in hours "
               "0 to 6: 93).",
               "0.844 = test-set AUROC of the tuned histogram gradient boosting model M3 at the 24-hour "
               "landmark, primary outcome in-hospital death. 95% bootstrap CI 0.828 to 0.860.",
               "+0.19 = AUROC difference against the SAPS-I score shipped with the dataset (0.657). 95% CI "
               "+0.165 to +0.211.",
               "If someone asks 'is it AI?': it is machine learning (gradient-boosted decision trees) inside a "
               "validated data pipeline, with SHAP explanations. No generative AI is involved in the predictions."]),

    dict(key="rose", n=2, ch=0, title="Meet Mrs. Rose", speaker=S1, time="0:40",
         say=["Meet Mrs. Rose. She's seventy, and she's just been brought into intensive care with pneumonia. "
              "When she arrives she's awake, her heart rate is 80, and she's breathing normally.",
              "A few hours later her breathing speeds up to 30 breaths a minute and she has a fever. By the "
              "evening she's on a ventilator and sedated. By the next morning her kidneys are slowing down.",
              "Every one of those moments gets written down. A heart rate here, a blood test there. By hour 24 "
              "the team has a long list of numbers about her. And the question every ICU team lives with is "
              "simple: which of these numbers actually tell us whether she'll be okay?",
              "I should say: Mrs. Rose isn't a real person. We built her from typical values in our data. But "
              "thousands of patients in our dataset had a day a lot like hers."],
         punch="This is the emotional anchor of the talk. Mrs. Rose comes back in the dashboard part and at "
               "the very end. Let the last question hang for a second before you move on.",
         transition="That question is exactly why we started this project.",
         tech=["Mrs. Rose's values are the inputs of the dashboard demo case (7-input risk calculator, "
               "24-hour checkpoint, age 70, female, medical ICU). The percentages are what the real models return:",
               "Arrival: GCS 15, BUN 15 mg/dL, heart rate 80/min, temperature 37.0 °C, respiratory rate 16/min, "
               "PaO2 95 mmHg, urine 150 mL, not ventilated. In-hospital death risk 2%.",
               "Breathing worse: respiratory rate 30, PaO2 65, heart rate 115, temperature 38.8. Risk 18%.",
               "Ventilated and sedated: respiratory rate left empty (not charted on a ventilator), PaO2 80, "
               "GCS 10, heart rate 105, ventilation on. Risk 26%.",
               "Kidneys slow down: urine 20 mL, BUN 55. Risk 36%. Less responsive: GCS 5. Risk 68%. Recovery "
               "(off ventilator, GCS 14, RR 18, PaO2 95, HR 85, temp 37.2, urine 120, BUN 30): risk 6%.",
               "The PhysioNet records hold up to 37 time-stamped variables per stay, measured at irregular "
               "times. Frequent vitals (heart rate, blood pressure) appear many times per day; many lab values "
               "only once or twice."]),

    dict(key="goal", n=3, ch=0, title="Why we built this", speaker=S1, time="0:40",
         say=["Here's what we set out to do. Every early-warning system in a hospital rests on one belief: if "
              "you watch a patient over time, you'll know more than from a single look. It sounds obvious. But "
              "we found very few studies that really tested it.",
              "So our goal was two things. First, test that belief honestly. Second, don't stop at a notebook: "
              "build something a hospital could actually use.",
              "And it isn't only for doctors. Doctors and nurses get an early warning. Bed managers see who's "
              "likely to stay long. Hospital leaders can plan staff and budget. And pharma companies and "
              "researchers get a way to pull evidence out of data they already own, without running a new "
              "trial."],
         punch="The business message: the data already exists and has already been paid for. The value is in "
               "using it well.",
         transition="So, what data did we use?",
         tech=["Early-warning scores used on wards and in ICUs (for example NEWS, MEWS, SAPS, APACHE) are built "
               "from vital signs and lab values. Many machine-learning papers add time-series models (recurrent "
               "networks, trend features) on the assumption that the trajectory carries extra information.",
               "Our contribution is methodological: a nested design that separates two effects that are usually "
               "mixed, the recency of the information (newer values) and the dynamics (the trajectory).",
               "Business value by stakeholder: clinical (risk-based escalation and triage), operational (length "
               "of stay > 7 and > 17 days for bed and staff planning), strategic (which data streams are worth "
               "investing in), pharma and research (risk stratification, trial enrichment, real-world evidence).",
               "Regulators increasingly accept real-world evidence; in the US the 21st Century Cures Act (2016) "
               "led the FDA to publish a real-world evidence framework in 2018."]),

    dict(key="data", n=4, ch=1, title="The data", speaker=S1, time="0:45",
         say=["Our data comes from PhysioNet, a public research library. It's twelve thousand real ICU stays "
              "from a large hospital in Boston, fully anonymised. For each patient there are up to 37 "
              "measurements, vital signs and blood tests, over their first 48 hours. About one in seven died in "
              "hospital.",
              "And real data is messy. We found a blood pH of 735, which is just a typo. A body temperature of "
              "minus 17.8 degrees. Patients measured at completely different times. And even the gaps tell a "
              "story, because doctors order more tests for the patients they're worried about.",
              "After cleaning we kept 11,888 patients. Then we did something important. We took a third of "
              "them, almost four thousand, and locked them away, like a sealed envelope. We didn't open it until "
              "the very end."],
         punch="Point at the sealed envelope. It's the hook for the second half of the talk.",
         transition="Now, here's the problem that made this project interesting.",
         tech=["Source: PhysioNet/CinC Challenge 2012, sets a, b and c (4,000 stays each), derived from MIMIC-II. "
               "Only stays of at least 48 hours were released.",
               "Per stay: 5 descriptors (age, sex, height, weight, ICU type) and up to 37 time-series variables "
               "(GCS, heart rate, blood pressures, temperature, respiratory rate, urine, BUN, creatinine, lactate, "
               "pH, PaO2, FiO2, platelets, WBC and others). Outcomes: in-hospital death, length of stay, "
               "survival, SAPS-I and SOFA.",
               "Cleaning: -1 recoded as missing for sex and scores; physiologically impossible values set to "
               "missing using documented plausible ranges for 42 variables (pH 735, potassium 22.9, temperature "
               "-17.8 °C). A pandera schema checks ranges, codes, duplicates and time order; nothing is saved if "
               "a rule fails.",
               "The cohort and the time windows are built twice, in pandas and in DuckDB SQL, and automated tests "
               "confirm both give identical results.",
               "Cohort: 12,000 → 11,981 (age known and ≥ 18) → 11,888 (at least one measurement in hours 0 to 6).",
               "Split by the original sets: training a + b, 7,921 patients (14.0% died); test c, 3,967 patients "
               "(14.6% died). Overall in-hospital mortality 14.2%.",
               "Sparsity: by 24 hours lactate is measured in 49% of patients and albumin in 33%. Missingness is "
               "informative (it reflects clinical concern)."]),

    dict(key="problem", n=5, ch=1, title="The problem", speaker=S1, time="0:50",
         say=["Most studies in this field do something like this. They build one model with what's known at "
              "admission, and one with the first 24 hours of data. The 24-hour model wins, in our case 0.770 "
              "against 0.844. And the conclusion is: see, watching the trend helps.",
              "But wait. The 24-hour model also simply has newer numbers. Think of the weather. If I want to "
              "know whether it'll rain tomorrow, today's reading is far more useful than last Monday's. Not "
              "because I studied the trend. Just because it's fresh.",
              "So that gain is really two things mixed together: fresher numbers, and the trend itself. And "
              "almost nobody separates them. That's what we did."],
         punch="Pause on the two question marks. The audience should want the answer; Speaker 2 gives it on "
               "slide 12.",
         transition="Before we looked at a single result, we wrote down our rules.",
         tech=["Formally: gain(24 h vs admission) = [M2 − M1] + [M3 − M2], where M2 − M1 is the value of the "
               "updated state (recency) and M3 − M2 is the value of the trajectory beyond the latest state.",
               "Test AUROC M1 = 0.770 and M3 = 0.844 at 24 h, so the total gain is +0.074.",
               "Landmarking: a prediction at time T uses only data with a timestamp ≤ T. All models are "
               "landmark models at 6, 12 and 24 hours.",
               "AUROC (area under the ROC curve) = the probability that a randomly chosen patient who died gets a "
               "higher predicted risk than a randomly chosen survivor. 0.5 = chance, 1.0 = perfect ranking. It "
               "does not depend on a threshold and is not distorted by the 14% event rate the way accuracy is."]),

    dict(key="hypothesis", n=6, ch=1, title="Hypothesis", speaker=S1, time="0:35",
         say=["In science you're supposed to set the rules before the game, not after it. So that's what we "
              "did. Our starting assumption, the null hypothesis, was: once you know the admission data and the "
              "latest values, the trend adds nothing.",
              "And we decided in advance what it would take to prove that wrong. Four conditions, all of them. "
              "The gain has to be real, not luck. It has to be big enough to matter. And the model can't get "
              "worse at accuracy, or at giving honest probabilities.",
              "We dated that document and froze it. So whatever happened later, we couldn't move the "
              "goalposts."],
         punch="This is your credibility moment with the data scientists and coaches. Say 'we couldn't move the "
               "goalposts' clearly.",
         transition="So how do you actually pull fresh numbers and the trend apart?",
         tech=["H0: given admission data and the latest values (M2), trajectory features add no predictive "
               "information for in-hospital death. H1: they add information that is statistically reliable and "
               "large enough to matter.",
               "Pre-registered decision rule, evaluated on the test set for M3 − M2. All four must hold:",
               "1. The 95% paired bootstrap confidence interval of ΔAUROC excludes 0 (both models scored on the "
               "same resampled patients).",
               "2. ΔAUROC ≥ 0.01, the pre-specified smallest meaningful difference.",
               "3. Brier score not worse. Brier = mean squared difference between predicted probability and "
               "outcome (0 or 1); lower is better.",
               "4. Calibration not worse. Calibration slope 1 = ideal; < 1 means predictions too extreme "
               "(over-confident); > 1 means too timid.",
               "The protocol (v1.0) was frozen before the test set was touched; every later deviation is dated "
               "and logged. This mirrors clinical-trial pre-registration and protects against 'HARKing' "
               "(hypothesising after the results are known) and p-hacking."]),

    dict(key="design", n=7, ch=1, title="Study design", speaker=S1, time="0:40",
         say=["We built three models, like a staircase. Each step adds exactly one thing.",
              "Step one, M1, only knows what you see when the patient arrives: age, sex, type of ICU, and the "
              "first value of each measurement. Step two, M2, adds the latest value of every measurement. Step "
              "three, M3, adds the whole story: is it going up or down, how fast, how much it jumps around, how "
              "low it got. That's 556 pieces of information, or features, as we call them.",
              "Because every step adds only one layer, we can measure each layer on its own. M2 minus M1 is the "
              "value of fresh numbers. M3 minus M2 is the value of the trend. And we did this at 6, 12 and 24 "
              "hours."],
         punch="Climb the staircase with your hand. M3 minus M2 is the whole question of the project.",
         transition="But first, we just looked at the data.",
         tech=["M1, admission snapshot (45 features): age, sex, height, weight, ICU type (one-hot) and the first "
               "value of each variable within hours 0 to 2.",
               "M2, latest state (119 features): M1 plus the last observed value of each variable up to the "
               "landmark T, and the time since that observation ('age' of the value).",
               "M3, trajectory (556 features): M2 plus, per variable, slope (linear trend), change (last − first), "
               "variability (standard deviation), minimum, maximum, hours outside the normal range and number of "
               "measurements.",
               "M3-nofreq (482 features): M3 without the measurement counts, to separate physiology from "
               "clinician behaviour (how often staff chose to measure).",
               "Landmarks T = 6, 12 and 24 hours. Strictly only observations with a timestamp ≤ T. Same "
               "algorithms and same cross-validation folds for every model; each model tuned separately so none "
               "is disadvantaged."]),

    dict(key="eda", n=8, ch=2, title="Exploratory analysis", speaker=S1, time="0:35",
         say=["Before building any model, we simply looked. On the left is the Glasgow Coma Score, which "
              "measures how awake someone is. Fifteen is fully awake. Survivors, in blue, dip after surgery "
              "because they're sedated, then climb back up. Patients who died, in red, stay low, around 9. "
              "That's a real trend.",
              "In the middle is BUN, a kidney value. Here the lines don't change shape at all. The patients who "
              "died just start higher and stay higher. And that's what most measurements looked like: two "
              "parallel lines. The difference is there from hour one.",
              "Two more things surprised us. The patients who died were older, 74 against 66. And when a doctor "
              "ordered a lactate test, the death rate almost doubled. The doctor's worry is information too."],
         punch="Plant the seed: 'most lines run in parallel'. It quietly predicts the final answer.",
         transition="Then we started building models, simple ones first.",
         tech=["All exploration on the training set only, so the test set could not influence any choice.",
               "Charts: medians per 2-hour bin, hours 0 to 24, survivors vs non-survivors. The full figure "
               "(reports/figures/eda_trajectories_0_24h.png) also shows the interquartile range for 12 variables.",
               "GCS medians: survivors 14 → 11 (hours 2 to 9, post-operative sedation) → 14 from hour 15; "
               "non-survivors 11 → 8 to 9 and flat.",
               "BUN medians: survivors 17 to 20 mg/dL; non-survivors 27 to 32 mg/dL. Parallel throughout. "
               "Urine output is also lower in non-survivors at every hour.",
               "Median age 74 (died) vs 66 (survived). Medical ICU: 50% of non-survivors vs 34% of survivors.",
               "Patients with a lactate test died 18.5% of the time, without one 9.7%: informative "
               "missingness, i.e. ordering a test reflects clinical concern.",
               "Implication: most prognostic information is in the level of a value, not in the shape of its "
               "curve. This anticipates the small M3 − M2 gain."]),

    dict(key="models", n=9, ch=2, title="Models we tried", speaker=S1, time="0:40",
         say=["To compare models we used one score, AUROC. Here's the idea. Take one patient who died and one "
              "who survived. AUROC is how often the model gives the higher risk to the right one. 0.5 is a coin "
              "flip, 1 is perfect.",
              "We climbed step by step. The score ICUs actually use, SAPS-I, gets 0.66. Just age, sex and type "
              "of ICU already get 0.69. Add the first measurements: 0.76.",
              "Then we learned something the hard way. Our first simple model, logistic regression, became far "
              "too sure of itself with so many features. Tuning fixed that. But the winner was gradient "
              "boosting, at 0.841. It copes with missing values on its own, and it understands that a heart rate "
              "can be dangerous both when it's too low and when it's too high."],
         punch="Show judgement, not a leaderboard: say why the losing models were dropped.",
         transition="And we trained everything as carefully as a clinical trial.",
         tech=["Model selection by cross-validation on the training set: 5 folds × 3 repeats, identical folds for "
               "every model, so all comparisons are paired.",
               "Two algorithms throughout: L2-regularised logistic regression (median imputation + missing "
               "indicators + standard scaling, inside a scikit-learn Pipeline) and scikit-learn's "
               "HistGradientBoostingClassifier (handles missing values natively, no imputation).",
               "CV AUROC at 24 h: coin flip 0.50; SAPS-I 0.66; descriptors only 0.69; M1 gradient boosting 0.76; "
               "M3 logistic regression with default settings 0.79, calibration slope 0.43 (badly over-fitted, "
               "predictions far too extreme); M3 logistic tuned (C = 0.003, strong regularisation) 0.825; M3 "
               "gradient boosting tuned 0.841.",
               "Gradient boosting = an ensemble of shallow decision trees built one after another, each "
               "correcting the errors of the previous ones. It captures non-linear and U-shaped effects and "
               "interactions without manual feature engineering.",
               "Chosen as primary algorithm: highest AUROC at every landmark. Logistic regression kept as the "
               "secondary algorithm and cross-check.",
               "Why not deep learning (LSTM, transformers): about 7,900 training patients of tabular data, where "
               "boosted trees are typically the strongest and most stable; interpretability; and the question is "
               "about information content, not architecture."]),

    dict(key="rigor", n=10, ch=2, title="Training with rigour", speaker=S1, time="0:30",
         say=["Six habits kept us honest. The envelope stayed sealed. The rules were frozen before training. An "
              "automatic test checks that no model can peek into the future. Every model was compared on exactly "
              "the same data splits. Every one of our 24 models got its own tuning. And 48 automatic tests mean "
              "anyone can rebuild everything with one command.",
              "At that point every decision was made. The only thing left was to open the envelope. "
              "[Partner name], over to you."],
         punch="End your half on the envelope. Hand over by name and look at your partner.",
         transition="HAND-OVER to Speaker 2.",
         tech=["1. Locked test set: set c (3,967 patients), scored exactly once after all choices were frozen.",
               "2. Pre-registration: protocol v1.0 frozen before training on the final specification; deviations "
               "logged with dates.",
               "3. Leakage control: SAPS-I, SOFA, length of stay and survival are never features. A unit test "
               "scrambles every observation after hour T and asserts that no feature changes. All preprocessing "
               "is fitted inside scikit-learn pipelines on training folds only.",
               "4. Paired cross-validation: 5 folds × 3 repeats with identical folds for every model.",
               "5. Tuning: 4 feature sets (M1, M2, M3, M3-nofreq) × 3 landmarks × 2 algorithms = 24 models, each "
               "with its own hyperparameter search using inner 5-fold cross-validation (nested CV).",
               "6. Reproducibility: 48 pytest tests (validation rules, leakage, pandas = SQL, evaluation, "
               "dashboard). 'make reproduce' rebuilds everything from the raw CSV files (about 2 to 3 hours).",
               "Sensitivity analyses: a different imputation method and a 0 to 4 hour admission window changed "
               "nothing important. Frozen settings stored in final_specs.json; final models refit on all 7,921 "
               "training patients."]),

    # ------------------------------------------------------------------ SPEAKER 2
    dict(key="test", n=11, ch=3, title="Opening the envelope", speaker=S2, time="0:40",
         say=["Thank you. So, we opened the envelope: 3,967 patients the models had never seen.",
              "Our best model, at 24 hours, scored 0.844. In plain words: give it one patient who died and one "
              "who survived, and 84 times out of 100 it points to the right one. SAPS-I, the score ICUs use, "
              "managed 0.657. That's a gap of 0.19, and the uncertainty range around it is nowhere near zero. "
              "It isn't luck.",
              "But look at the bars. From grey to blue is a big jump. From blue to teal, tiny. Remember the two "
              "question marks?"],
         punch="Say 0.844 and '84 out of 100' slowly. Then point at the small step from blue to teal.",
         transition="Here's the answer.",
         tech=["Test AUROC, gradient boosting, in-hospital death, M1 / M2 / M3: 6 h 0.770 / 0.793 / 0.800; "
               "12 h 0.770 / 0.819 / 0.831; 24 h 0.770 / 0.836 / 0.844. M1 is constant because it only uses "
               "admission data.",
               "Best model 0.844, 95% bootstrap CI 0.828 to 0.860. Against SAPS-I (0.657): +0.19, CI +0.165 to "
               "+0.211. Even the 2-hour model (about 0.76) beats SAPS-I.",
               "AUPRC (precision-recall, more informative with rare events) 0.493 against a base rate of 0.146.",
               "Calibration: the model slightly under-predicts death, by about 2 percentage points on average; "
               "logistic regression is closer to calibrated. Local recalibration would be needed before use.",
               "Fair caveat: SAPS-I dates from 1984 and is simple. Newer scores (SAPS-II/III, APACHE IV) usually "
               "do better. Our model also has a 'home advantage': it was trained on the same population. The fair "
               "claim is that learning from the data clearly beats a fixed rulebook."]),

    dict(key="reveal", n=12, ch=3, title="The reveal", speaker=S2, time="0:55",
         say=["Of everything we gained between admission and hour 24, 89 percent came from simply having fresher "
              "numbers. Only 11 percent came from the trend.",
              "The chart shows the same thing at every time point. The blue line, fresh numbers, keeps climbing. "
              "The teal line, the trend, stays down near the dashed red line, the smallest gain we'd agreed "
              "would matter.",
              "So by our own rules, the trend didn't make it. Not at 6, not at 12, not at 24 hours. At 12 hours "
              "it came really close: the gain was real and big enough, but the probabilities became less honest, "
              "and that was one of our four rules. Could we have bent the rule? Sure. We didn't.",
              "And honestly, for a hospital that's good news. Keeping the latest values up to date is cheap. "
              "Building complex trend models is expensive. Now we know where the value is."],
         punch="This is the turning point of the talk. A 'no' that saves hospitals money is a finding, not a "
               "failure. Say 'we didn't' with confidence, then pause.",
         transition="Then we asked two practical questions. First: how long do you need to watch a patient?",
         tech=["M2 − M1 (newer values), test set with 95% CI: 6 h +0.024 [0.011, 0.037]; 12 h +0.049 "
               "[0.035, 0.064]; 24 h +0.066 [0.050, 0.082].",
               "M3 − M2 (trajectory): 6 h +0.006 [−0.000, 0.012], fails rule 1 (CI touches 0) and rule 2 "
               "(< 0.01); 12 h +0.013 [0.005, 0.020], passes rules 1 and 2 but fails rule 4: calibration slope "
               "1.10 for M3 vs 0.995 for M2; 24 h +0.008 [0.001, 0.016], fails rule 2 (< 0.01).",
               "Decomposition at 24 h: total +0.074; 0.066 / 0.074 = 89% from newer values; 0.008 / 0.074 = 11% "
               "from the trajectory.",
               "Logistic regression (secondary algorithm): no reliable trajectory gain either. Secondary outcome "
               "prolonged stay: same pattern (−0.006 to +0.002).",
               "M3 vs M3-nofreq differ by 0 to 0.004: the small trajectory signal is mostly physiology, not "
               "clinician measurement behaviour.",
               "Interpretation: in this cohort, prognostic information sits mainly in the current physiological "
               "state. That matches the EDA (parallel medians) and the removal experiment (redundancy)."]),

    dict(key="timeline", n=13, ch=4, title="Optimisation 1: time points", speaker=S2, time="0:35",
         say=["We re-ran everything at five checkpoints, from 2 hours to 48, for four questions: dying in "
              "hospital, dying within a week, and staying longer than 7 or 17 days.",
              "Every extra hour helps. For death in hospital we're at 0.80 after just 6 hours, so a useful "
              "warning within the first shift. At 48 hours it's 0.88.",
              "Length of stay is harder. Which makes sense: whether someone leaves the ICU also depends on free "
              "beds, paperwork, even weekends. Not only on the patient."],
         punch="Translate AUROC into hospital time: 'within the first shift'.",
         transition="Second question: what if we take away the strongest clues?",
         tech=["Exploratory extension added after the main verdict (declared as such). M3 gradient boosting, "
               "test AUROC at 2 / 6 / 12 / 24 / 48 h:",
               "In-hospital death 0.76 / 0.80 / 0.83 / 0.84 / 0.88. Death within 7 days of admission (7.6% of "
               "patients) 0.73 / 0.78 / 0.81 / 0.84 / 0.88.",
               "ICU stay > 7 days (survivors; 66% of survivors) 0.69 / 0.73 / 0.74 / 0.76 / 0.80. ICU stay > 17 "
               "days (survivors; 75th percentile of training survivors; 23% of survivors) 0.73 / 0.75 / 0.78 / "
               "0.79 / 0.81.",
               "Note: every patient in this cohort was alive and in the ICU at 48 h by design, so the 48-hour "
               "models describe patients who reached that point."]),

    dict(key="removal", n=14, ch=4, title="Optimisation 2: removing the top 10", speaker=S2, time="0:45",
         say=["Think of a detective with a list of clues. We took away the best clue, let the model learn again, "
              "then took away the next best one. Ten times.",
              "The most important clue is how awake the patient is, the coma score. Removing it costs the most, "
              "and nothing fully replaces it. But after that the drops are small. Take away BUN, a kidney value, "
              "and you lose almost nothing, because creatinine and urine tell the same kidney story.",
              "With the top ten clues gone, the model still scores 0.771. Still well above the ICU score. And it "
              "explains our main result: the information is spread over many measurements that overlap, so the "
              "trend adds little once you have the latest values.",
              "It also gave us a practical decision. Seven up-to-date measurements are enough. That's why our "
              "calculator only asks for seven numbers."],
         punch="Link the experiment to the product: robust model, seven inputs, the calculator they'll see next.",
         transition="So what does the platform give you in the end?",
         tech=["Importance: TreeSHAP values, mean absolute SHAP summed over all features of a variable, shown "
               "as a share. In-hospital death: GCS 15%, BUN 10%, age 8%, then respiratory rate, urine and heart "
               "rate at 5 to 6% each. Prolonged stay: respiratory rate 16%, GCS 11%, PaO2 8%.",
               "Greedy backward elimination: remove the top variable (all its features), retrain with the frozen "
               "settings, recompute the SHAP ranking, repeat. CV AUROC: all 0.841; −GCS 0.818; −BUN 0.817; "
               "−age 0.801; −respiratory rate 0.796; −urine 0.790; −creatinine 0.789; −FiO2 0.784; −mechanical "
               "ventilation 0.778; −temperature 0.773; −PaCO2 0.771.",
               "GCS carries unique information (−0.023). BUN is redundant (−0.001) because creatinine and urine "
               "carry overlapping kidney signal (correlated predictors).",
               "Keep-top-k: the latest values of 7 measurements (GCS, respiratory rate, BUN, PaO2, heart rate, "
               "urine, temperature) reach about 0.81 in CV. The 7-input dashboard calculator scores 0.821 on the "
               "test set at 24 h.",
               "SHAP explains associations learned by the model, not causal effects. A driver is not a treatment "
               "target."]),

    dict(key="outcomes", n=15, ch=4, title="What the models deliver", speaker=S2, time="0:30",
         say=["For every patient the platform gives four answers: the risk of dying in hospital, of dying within "
              "a week, and of staying more than 7 or more than 17 days. That last part matters a lot for "
              "planning beds.",
              "And it works across different groups. Men and women score almost the same, 0.844 and 0.842. It's "
              "a little weaker for patients over 80 and in the medical ICU, and we show that openly. A tool "
              "worth trusting tells you where it's weaker."],
         punch="Honesty about blind spots builds trust right before the product.",
         transition="Now let me show you the product itself.",
         tech=["Test AUROC at 24 h / 48 h: in-hospital death 0.844 / 0.882; death within 7 days 0.835 / 0.877; "
               "ICU stay > 17 days 0.786 / 0.81; ICU stay > 7 days 0.758 / 0.80.",
               "Subgroups (M3, 24 h, test set): men 0.844, women 0.842; age < 65 0.856, 65 to 79 0.824, 80+ "
               "0.817; surgical ICU 0.850, coronary care 0.824, medical ICU 0.795.",
               "Groups with fewer than 100 deaths are flagged as exploratory; their confidence intervals are "
               "wide. Calibration by subgroup is shown on the dashboard's Subgroups page."]),

    dict(key="dashboard", n=16, ch=5, title="The product: dashboard", speaker=S2, time="2:15 (incl. live demo)",
         say=["Everything you've seen lives in a dashboard with nine pages. We built it for a hospital manager, "
              "not for a data scientist. Every risk comes with the reasons behind it, and with how accurate the "
              "model is.",
              "And it runs right here, on this laptop, without internet. Let me show you.",
              "[LIVE DEMO, about 2 minutes. Follow the Live Demo Guide. If anything goes wrong, say 'Let me show "
              "you the screenshots' and go to the next two slides.]"],
         punch="Switch to the browser with confidence. This is the selling point; rehearse it at least three "
               "times.",
         transition="(After the demo) To recap what you just saw...",
         tech=["Streamlit app with 9 pages, running locally ('make app' or the Desktop launcher), fully offline.",
               "Pages: Overview, Risk calculator, Ward view, Prediction timeline, Key drivers, Model evidence, "
               "Trajectories, Subgroups, Data & method.",
               "Calculator: separate gradient boosting models per checkpoint (2, 6, 12, 24, 48 h) and outcome, "
               "using age, sex, ICU type, height, weight, ventilation and the latest values of 7 key measurements "
               "(more optional). Explanations: SHAP contributions on the log-odds scale.",
               "Colour bands compare a patient's risk with the average patient: low < 2/3 of average, average "
               "2/3 to 1.5×, elevated 1.5× to 3×, high ≥ 3×.",
               "Every page carries the banner 'Research prototype, not for clinical use'."]),

    dict(key="calculator", n=17, ch=5, title="Mrs. Rose's day", speaker=S2,
         time="0:15 after demo / 0:50 as backup",
         say=["Remember Mrs. Rose? This is her day, as the calculator sees it. When she arrived, her risk of "
              "dying in hospital was 2 percent. Her breathing got worse: 18. On the ventilator: 26. Her kidneys "
              "slowed down: 36. And when she became much less responsive, it jumped to 68 percent. Red. That's "
              "the moment the team needs to look at her.",
              "And then the treatment worked. She woke up, came off the ventilator, her kidneys recovered. Six "
              "percent. The model followed her story in both directions."],
         punch="This is the payoff of the story you opened with. Point at the peak, then at the drop.",
         transition="And for the whole ward...",
         tech=["Same inputs as on slide 2, 24-hour checkpoint, 7-input calculator. In-hospital death: 2%, 18%, "
               "26%, 36%, 68%, 6%. Death within 7 days: 1%, 7%, 4%, 13%, 53%, 3%. Average patient: 14% "
               "in-hospital, 7% within 7 days.",
               "The banner colour uses the worse of the two death risks relative to the average patient. At step "
               "5 the 7-day risk is 7.3× average, so the patient is 'high risk' (red).",
               "Same values at other checkpoints (step 5): 6 h 40%, 48 h 80% in-hospital death. Staying this "
               "sick for longer means higher risk.",
               "Top SHAP drivers: arrival, GCS 15 and respiratory rate 16 lower the risk; step 4, BUN 55 and "
               "urine 20 raise it; step 5, GCS 5 dominates (+1.43 on the log-odds scale).",
               "If asked why the 7-day risk dips at step 3 (7% → 4%) while in-hospital risk rises: each outcome "
               "has its own model; the pattern is a learned association (ventilated, sedated patients are "
               "stabilised short term but face a longer, riskier stay), not a causal effect.",
               "Mrs. Rose is invented, and the slide says so."]),

    dict(key="ward", n=18, ch=5, title="Ward view", speaker=S2, time="0:15 after demo / 0:50 as backup",
         say=["Here's the whole ward. Every patient from our sealed envelope, coloured by risk at 24 hours. A bed "
              "manager sees in seconds where to go first.",
              "Then we checked the colours against what really happened. Each grid is a hundred patients, and "
              "a coloured dot is someone who died. Out of every hundred green patients, four died. Out of every "
              "hundred red patients, forty-nine.",
              "But fifty-one of those hundred red patients went home. Red is a warning, not a verdict."],
         punch="Say it in people, not percentages. Point at the dots.",
         transition="And this goes well beyond one ICU.",
         tech=["The 7-input calculator applied to all 3,967 test patients at the 24-hour checkpoint, outcome "
               "in-hospital death.",
               "Patients per colour and observed death rate: green 2,268 (4%), yellow 831 (16%), orange 605 "
               "(37%), red 263 (49%). Red vs green ≈ 12×. Observed rates rise monotonically: the colours are "
               "well ordered, a practical check of discrimination and calibration.",
               "Of the 60 highest-risk beds at 24 h, 57% died.",
               "The ward view also shows a time lapse (2 to 48 h) and lets you follow one bed over time, e.g. bed "
               "363 (13% → 88%, died) or bed 2873 (43% → 2%, survived)."]),

    dict(key="bigpicture", n=19, ch=6, title="The bigger picture", speaker=S2, time="0:45",
         say=["Hospitals, insurers, pharma companies and health agencies are sitting on years of records like "
              "these. Most of it is never looked at again.",
              "What we built is a path anyone can repeat: take the records you already have, clean and check "
              "them properly, test your ideas honestly, and turn the answer into decisions.",
              "A hospital can plan beds and staff. A pharma company can find the right patients for a trial "
              "from data that already exists. A health agency can see ICU pressure coming across a region. The "
              "ICU was our test case. The method works on any health data with a time stamp."],
         punch="Talk about the opportunity, not the model. Look at the audience, not at the screen.",
         transition="So, what do we take home?",
         tech=["Real-world evidence uses: risk stratification, trial enrichment (selecting higher-risk patients "
               "raises event rates and statistical power), external control arms, outcome and length-of-stay "
               "forecasting, health-economic modelling.",
               "Reusable building blocks: pandera validation rules, a landmark feature engine with leakage tests, "
               "a pre-registered evaluation framework, and a dashboard data layer.",
               "Requirements for reuse elsewhere: data governance (GDPR in Europe, HIPAA in the US), "
               "de-identification, local validation and recalibration, and monitoring for data drift."]),

    dict(key="conclusion", n=20, ch=6, title="Conclusion", speaker=S2, time="0:35",
         say=["Four things. Our model beats the score ICUs use by a wide margin, on patients it had never seen. "
              "We showed that 89 percent of the early gain comes from fresh numbers, not from trends. We proved "
              "seven measurements are enough. And we built a tool whose colours match what really happened.",
              "If you remember one line, make it this one: fresh numbers beat fancy trends. And now we can prove "
              "it."],
         punch="Say the one-liner, then stop and smile.",
         transition="Of course, there's a lot this doesn't prove yet.",
         tech=["0.844 test AUROC, +0.19 over SAPS-I (CI +0.165 to +0.211).",
               "89% / 11% decomposition of the 24-hour gain; trajectory fails the pre-registered rule at 6, 12 "
               "and 24 h.",
               "Removal experiment: 0.771 after removing ten variables; 7-input calculator 0.821 on the test set.",
               "Ward colours: observed death 4%, 16%, 37%, 49%.",
               "48 automated tests; full rebuild with one command."]),

    dict(key="limits", n=21, ch=6, title="Limitations and next steps", speaker=S2, time="0:30",
         say=["We want to be honest about the limits. Our data only includes patients who stayed in the ICU for "
              "at least two days. It comes from one hospital system, and from some years ago. It shows "
              "connections, not causes, because we don't know which treatments patients got. And the model "
              "slightly underestimates risk, so a hospital would need to adjust it to its own patients first.",
              "So the next steps are clear: test it on newer data, adjust it locally, and run a small pilot "
              "with real clinicians."],
         punch="Limitations said by you sound like expertise. Said by the audience, they sound like a flaw.",
         transition="Thank you.",
         tech=["Selection: only stays ≥ 48 hours were released, so early deaths and early discharges are missing. "
               "A real early-warning tool would see them and must be validated on that population.",
               "Era and site: MIMIC-II, one Boston hospital system, data from the 2000s. Practice has changed.",
               "Association, not causation: treatments, medications and do-not-resuscitate decisions are not "
               "recorded. Measurement frequency reflects clinician concern.",
               "Calibration: about 2 percentage points of under-prediction; recalibration (e.g. Platt scaling or "
               "isotonic regression) on local data is needed.",
               "The timeline, 7-day outcome, calculator and ward view were added after the main verdict and are "
               "exploratory.",
               "Next steps: external validation on MIMIC-IV and eICU-CRD, local recalibration, comparison with "
               "sequence models, adding treatment data, and a prospective 'silent' pilot (predictions logged, "
               "not shown to clinicians) before any use."]),

    dict(key="qa", n=22, ch=None, title="Questions", speaker="Both", time="0:10 + Q&A",
         say=["Thank you for listening. Mrs. Rose was invented, but the twelve thousand patients behind her were "
              "real, and so is what they taught us. We're happy to take your questions."],
         punch="Stand together. Agree in advance who takes which kind of question.",
         transition="",
         tech=["Who answers: Speaker 1 takes data, cleaning, EDA, model choice, leakage and rigour. Speaker 2 "
               "takes results, the decision rule, optimisation, the dashboard and business use.",
               "Use the Q&A preparation pages at the end of the speaker script. Keep each answer under 30 seconds "
               "and end with a number or a concrete next step."]),
]

TOTAL = len(SLIDES)


def _note(d):
    parts = ["WHAT TO SAY", ""] + d["say"]
    parts += ["", "KEY POINT: " + d["punch"]]
    if d["transition"]:
        parts += ["", "TRANSITION: " + d["transition"]]
    parts += ["", f"[{d['speaker']} · {d['time']}]", "", "────────────────────",
              "TECHNICAL BACKGROUND (for you and for Q&A)", ""]
    parts += ["• " + t for t in d["tech"]]
    return "\n".join(parts)


NOTES = {d["key"]: _note(d) for d in SLIDES}

DEMO = [
    ("Overview (10 s)", "Point at the number cards: 11,888 patients, AUROC 0.844 vs SAPS-I 0.657. Click Risk "
     "calculator."),
    ("Risk calculator (60 s)", "24 h is selected. Click 'High risk': 76 y, ventilated, GCS 9. Point at the orange "
     "banner and 'In-hospital death 23%' (average 14%). Scroll to 'Why this risk?': GCS = 9 is the longest red bar. "
     "What-if: type GCS 15 + Tab (23% to 8%, green), then GCS 5 + Tab (banner turns red: 7-day death 30%, 4.1x). "
     "Click 'High risk' to reset. Alternative: Mrs. Rose's case (slide 17 values)."),
    ("Ward view (50 s)", "24 h, In-hospital death. Point at the four boxes (2,268 green ... 263 red). Switch ON "
     "'Reveal outcomes': 4 of 100 green died vs 49 of 100 red; dots appear on more than half of the top beds. "
     "Optional: follow bed 363 (13% at 2 h to 88% at 48 h, died) and bed 2873 (43% to 2%, survived)."),
    ("Key drivers (15 s)", "Removal curve: without GCS 0.841 to 0.818; after ten removals still 0.771."),
    ("Back to slides", "Cmd + Tab. Say 'To recap what you just saw' and move to slide 17. Full guide: "
     "PJIP_Live_Demo_Guide.pdf."),
]

QA = [
    ("Your main hypothesis failed. Isn't that a negative result?",
     "It's a clear result, not a failed project. We set the rule in advance, so the answer can be trusted. And "
     "it's useful: a hospital gets most of the value by keeping the latest values current, which is cheap, "
     "instead of investing in complex trend modelling. Most published work never separates these two effects; "
     "that's the new part."),
    ("Why AUROC and not accuracy?",
     "Only 14% died. A model that says 'everyone survives' is 86% accurate and completely useless. AUROC measures "
     "how well the model ranks patients, at every threshold. We also report AUPRC (0.49 against a 0.15 base rate), "
     "the Brier score, calibration and decision curves."),
    ("How do you know there's no data leakage?",
     "Four safeguards. SAPS-I, SOFA, length of stay and survival are never used as inputs. A unit test scrambles "
     "all data after hour T and checks that no feature changes. All preprocessing sits inside scikit-learn "
     "pipelines. And the test set was opened once."),
    ("Why gradient boosting and not deep learning?",
     "With about 8,000 training patients and tabular data, gradient boosting is usually the strongest and most "
     "stable choice. More importantly, our question was about information, not algorithms, so we used the same "
     "two algorithms everywhere. A sequence model is a good next step, but the removal test shows the information "
     "overlaps heavily, so we wouldn't expect a big jump."),
    ("At 12 hours the trend gained 0.013 and it was significant. Why not call it a win?",
     "Because our frozen rule also required calibration not to get worse, and it did (slope 1.10 against 0.995). "
     "Changing the rule after seeing the result is exactly what pre-registration prevents. We report it openly as "
     "a near miss."),
    ("The model underestimates death. Is it usable?",
     "By about 2 percentage points on average. The ranking is strong, and recalibrating on local data is a "
     "standard step before any deployment. It's a research prototype and it's labelled that way."),
    ("Isn't MIMIC-II too old?",
     "Practice has changed, which is why external validation on MIMIC-IV or eICU is our first next step. The "
     "pipeline is built to be reused, so that's mostly re-running, not rebuilding."),
    ("Only patients who stayed 48 hours. Doesn't that bias it?",
     "Yes, that's the main limitation. PhysioNet only released those stays. A real early-warning tool would also "
     "see patients who leave or die earlier, so it must be validated on that population."),
    ("Measurement frequency reflects doctors' worry. Isn't the model just learning the doctors?",
     "Partly, and we tested it. M3 with and without measurement counts differ by 0 to 0.004 AUROC, so the small "
     "trend signal is mostly physiology, not clinician behaviour."),
    ("How did you handle missing values?",
     "Gradient boosting handles them natively. Logistic regression uses median imputation plus missing "
     "indicators, fitted inside the pipeline. A sensitivity analysis with another imputation method changed "
     "nothing important."),
    ("Is it fair across groups?",
     "Men 0.844, women 0.842. Weaker in the medical ICU (0.795) and for patients over 80 (0.817), and we show "
     "that on the dashboard's Subgroups page rather than hiding it. Small groups have wide confidence intervals."),
    ("How would a hospital actually use this?",
     "At three levels. Clinical: an early warning for one patient. Operational: the ward view and length-of-stay "
     "predictions for beds and staff. Strategic: deciding which data is worth investing in. Before real use: "
     "local validation, recalibration and a pilot with clinicians."),
    ("Why should pharma or insurers care?",
     "They hold large archives of real-world data. PJIP is a reusable, leak-proof, pre-registered way to turn "
     "those archives into evidence: risk stratification, trial enrichment, outcome and cost forecasting."),
    ("Who is Mrs. Rose?",
     "An invented patient. We typed typical values from our data into the calculator to show how the risk "
     "changes. The percentages are what the real models return for those values."),
    ("What would you do with more time?",
     "External validation, recalibration, sequence models as a comparison, adding treatments and medications, "
     "and a prospective pilot."),
]

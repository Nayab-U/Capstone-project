"""Central place for paths and settings used across the project.

Change the values here instead of hard-coding them in the scripts and notebooks.
"""

from pathlib import Path

# Project folders. PROJECT_ROOT is the folder that holds this repo.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"

# Where train.py writes its outputs and predict.py reads them from.
MODEL_PATH = MODELS_DIR / "model.joblib"
X_TEST_PATH = DATA_DIR / "X_test.csv"
Y_TEST_PATH = DATA_DIR / "y_test.csv"

RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# The three PhysioNet 2012 ICU files (sets a, b, c), 4000 patients each.
RAW_FILES = {s: RAW_DIR / f"clean_wide_outcomes_{s}.csv" for s in "abc"}

# Outputs of src/preprocess.py, one per pipeline step.
COMBINED_PATH = PROCESSED_DIR / "01_all_patients_long.csv"
PATIENTS_PATH = PROCESSED_DIR / "02_patient_summary.csv"
STAY_48H_PATH = PROCESSED_DIR / "03_stay_48h_long.csv"
BINNED_2H_PATH = PROCESSED_DIR / "04_stay_48h_2h_bins.csv"

# Column groups.
ID = "RecordID"
STATIC = ["Age", "Gender", "Height", "ICUType", "Weight"]
VITALS = [
    "GCS",
    "HR",
    "NIDiasABP",
    "NIMAP",
    "NISysABP",
    "DiasABP",
    "MAP",
    "SysABP",
    "RespRate",
    "Temp",
    "Urine",
    "Weight_ts",
    "FiO2",
    "MechVent",
    "SaO2",
]
LABS = [
    "HCT",
    "BUN",
    "Creatinine",
    "Glucose",
    "HCO3",
    "Mg",
    "Platelets",
    "K",
    "Na",
    "WBC",
    "pH",
    "PaCO2",
    "PaO2",
    "Albumin",
    "ALP",
    "ALT",
    "AST",
    "Bilirubin",
    "Lactate",
    "Cholesterol",
    "TroponinI",
    "TroponinT",
]
OUTCOMES = [
    "out-SAPS-I",
    "out-SOFA",
    "out-Length_of_stay",
    "out-Survival",
    "out-In-hospital_death",
]
ICU_TYPES = {1: "Coronary Care", 2: "Cardiac Surgery Recovery", 3: "Medical", 4: "Surgical"}

# Values outside these ranges are recording errors (e.g. pH 735, Temp -17.8, HR 0)
# and are set to missing. Bounds are inclusive.
PLAUSIBLE_RANGES = {
    "Height": (100, 250),
    "Weight": (20, 300),
    "Weight_ts": (20, 300),
    "HR": (1, 300),
    "NIDiasABP": (1, 250),
    "NIMAP": (1, 300),
    "NISysABP": (1, 300),
    "DiasABP": (1, 250),
    "MAP": (1, 300),
    "SysABP": (1, 300),
    "RespRate": (1, 100),
    "Temp": (25, 45),
    "Urine": (0, 11000),
    "pH": (6.5, 8.0),
    "PaO2": (1, 700),
    "BUN": (1, 300),
    "SaO2": (20, 100),
    # Added 2026-10-29 (Week 1 validation): bounds for every remaining variable.
    "Age": (0, 120),
    "GCS": (3, 15),
    "FiO2": (0.21, 1),
    "MechVent": (0, 1),
    "HCT": (10, 70),
    "Creatinine": (0.1, 30),
    "Glucose": (10, 2000),
    "HCO3": (2, 60),
    "Mg": (0.1, 10),
    "Platelets": (1, 3000),
    "K": (1.5, 12),
    "Na": (90, 200),
    "WBC": (0.1, 500),
    "PaCO2": (5, 150),
    "Albumin": (0.5, 7),
    "ALP": (1, 10000),
    "ALT": (1, 50000),
    "AST": (1, 50000),
    "Bilirubin": (0, 100),
    "Lactate": (0.1, 40),
    "Cholesterol": (20, 1000),
    "TroponinI": (0, 100),
    "TroponinT": (0, 50),
}

# Normal adult reference ranges, used only for the "hours outside range" trajectory feature.
# Variables without a meaningful single range (Urine, FiO2, MechVent, weights, troponins,
# cholesterol) get no such feature. Fixed before any feature table was built (protocol 4).
REFERENCE_RANGES = {
    "GCS": (15, 15),
    "HR": (60, 100),
    "SysABP": (90, 140),
    "DiasABP": (60, 90),
    "MAP": (65, 105),
    "NISysABP": (90, 140),
    "NIDiasABP": (60, 90),
    "NIMAP": (65, 105),
    "RespRate": (12, 20),
    "Temp": (36, 38),
    "SaO2": (94, 100),
    "pH": (7.35, 7.45),
    "PaCO2": (35, 45),
    "PaO2": (75, 100),
    "HCO3": (22, 28),
    "Lactate": (0.5, 2),
    "BUN": (7, 20),
    "Creatinine": (0.6, 1.2),
    "Glucose": (70, 180),
    "K": (3.5, 5),
    "Na": (135, 145),
    "Mg": (1.5, 2.5),
    "HCT": (36, 50),
    "Platelets": (150, 400),
    "WBC": (4, 11),
    "Albumin": (3.5, 5),
    "Bilirubin": (0.1, 1.2),
    "ALT": (7, 56),
    "AST": (10, 40),
    "ALP": (44, 147),
}

# ICU stay threshold in days (48 hours), and the resampling step in hours.
MIN_STAY_DAYS = 2
BIN_HOURS = 2

# HELIOS design (frozen in docs/protocol.md; change it there first, as a dated deviation).
SQL_DIR = PROJECT_ROOT / "sql"
LONG_PATH = PROCESSED_DIR / "helios_long.parquet"
COHORT_PATH = PROCESSED_DIR / "helios_cohort.parquet"
COHORT_FLOW_PATH = PROCESSED_DIR / "helios_cohort_flow.csv"
# Feature tables (one per landmark) and model results.
FEATURES_DIR = PROCESSED_DIR / "features"
RESULTS_DIR = MODELS_DIR / "helios"

# Prediction time points in hours. Hour 48 is left out on purpose: everyone is alive at 48 h.
LANDMARKS = [6, 12, 24]
# The admission snapshot (M1) uses the first value recorded in hours 0-2.
FIRST_VALUE_HOURS = 2
MIN_AGE = 18
# Train on sets a + b, test on set c. The test set stays locked until Day 10.
TRAIN_SETS = ["a", "b"]
TEST_SETS = ["c"]
# Secondary outcome: survivors whose stay is above this quantile of training survivors' stays.
PROLONGED_STAY_QUANTILE = 0.75
SECONDARY_TARGET = "prolonged_stay"

# Week 3 prediction timeline (exploratory extension, added 2026-11-02 after the Day 10 verdict;
# see docs/protocol.md "Deviations"). Checkpoints in hours and the outcomes predicted at each.
TIMELINE_LANDMARKS = [2, 6, 12, 24, 48]
DEATH_7D = "death_7d"  # died within 7 days of ICU admission
STAY_7D = "stay_over_7d"  # survivor still in the ICU after 7 days
TIMELINE_OUTCOMES = {
    DEATH_7D: "Death within 7 days",
    "out-In-hospital_death": "In-hospital death",
    STAY_7D: "ICU stay > 7 days",
    "prolonged_stay": "ICU stay > 17 days",
}

# Name of the column you want to predict.
TARGET = "out-In-hospital_death"

# Fraction of the data held out for testing, and the seed that makes the split
# reproducible. Keep the seed fixed so everyone on the team gets the same split.
TEST_SIZE = 0.2
RANDOM_SEED = 42

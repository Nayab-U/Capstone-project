"""Write docs/data_dictionary.md: every variable with its meaning, unit, rules and coverage.

Statistics use the training set (sets a + b) only, so the locked test set stays unseen.
Units follow the PhysioNet/CinC Challenge 2012 documentation.

Run it with:  uv run python -m src.data_dictionary
"""

import pandas as pd

from src.config import (
    COHORT_PATH,
    ICU_TYPES,
    ID,
    LABS,
    LONG_PATH,
    PLAUSIBLE_RANGES,
    PROJECT_ROOT,
    REFERENCE_RANGES,
    VITALS,
)

OUTPUT = PROJECT_ROOT / "docs" / "data_dictionary.md"

# name: (group, unit, meaning)
VARIABLES = {
    "Age": ("Descriptor", "years", "Age at ICU admission (ages above 89 are recorded as 90)"),
    "Gender": ("Descriptor", "0 / 1", "0 = female, 1 = male"),
    "Height": ("Descriptor", "cm", "Height at admission"),
    "ICUType": ("Descriptor", "1-4", ", ".join(f"{k} = {v}" for k, v in ICU_TYPES.items())),
    "Weight": ("Descriptor", "kg", "Weight at admission"),
    "GCS": (
        "Vital sign",
        "3-15",
        "Glasgow Coma Score: how awake and responsive (15 = fully alert)",
    ),
    "HR": ("Vital sign", "beats/min", "Heart rate"),
    "NIDiasABP": ("Vital sign", "mmHg", "Diastolic blood pressure, cuff (non-invasive)"),
    "NIMAP": ("Vital sign", "mmHg", "Mean arterial pressure, cuff (non-invasive)"),
    "NISysABP": ("Vital sign", "mmHg", "Systolic blood pressure, cuff (non-invasive)"),
    "DiasABP": ("Vital sign", "mmHg", "Diastolic blood pressure, arterial line (invasive)"),
    "MAP": ("Vital sign", "mmHg", "Mean arterial pressure, arterial line (invasive)"),
    "SysABP": ("Vital sign", "mmHg", "Systolic blood pressure, arterial line (invasive)"),
    "RespRate": (
        "Vital sign",
        "breaths/min",
        "Respiration rate (mostly charted when not ventilated)",
    ),
    "Temp": ("Vital sign", "°C", "Body temperature"),
    "Urine": ("Vital sign", "mL", "Urine output since the previous measurement"),
    "Weight_ts": ("Vital sign", "kg", "Weight measured during the stay"),
    "FiO2": ("Ventilation", "0-1", "Fraction of inspired oxygen (0.21 = room air)"),
    "MechVent": (
        "Ventilation",
        "1",
        "Mechanical ventilation; only recorded (as 1) while ventilated",
    ),
    "SaO2": ("Blood gas", "%", "Arterial oxygen saturation"),
    "pH": ("Blood gas", "", "Arterial pH (acidity)"),
    "PaCO2": ("Blood gas", "mmHg", "Arterial partial pressure of CO2"),
    "PaO2": ("Blood gas", "mmHg", "Arterial partial pressure of O2"),
    "HCO3": ("Blood gas", "mmol/L", "Serum bicarbonate"),
    "Lactate": ("Blood gas", "mmol/L", "Lactate: rises when tissues lack oxygen"),
    "HCT": ("Haematology", "%", "Haematocrit: share of blood volume made of red cells"),
    "Platelets": ("Haematology", "cells/nL", "Platelet count"),
    "WBC": ("Haematology", "cells/nL", "White blood cell count"),
    "BUN": ("Chemistry", "mg/dL", "Blood urea nitrogen (kidney function)"),
    "Creatinine": ("Chemistry", "mg/dL", "Serum creatinine (kidney function)"),
    "Glucose": ("Chemistry", "mg/dL", "Blood glucose"),
    "K": ("Chemistry", "mEq/L", "Potassium"),
    "Na": ("Chemistry", "mEq/L", "Sodium"),
    "Mg": ("Chemistry", "mmol/L", "Magnesium"),
    "Albumin": ("Chemistry", "g/dL", "Albumin (nutrition and liver function)"),
    "Cholesterol": ("Chemistry", "mg/dL", "Cholesterol"),
    "ALP": ("Liver", "IU/L", "Alkaline phosphatase"),
    "ALT": ("Liver", "IU/L", "Alanine transaminase"),
    "AST": ("Liver", "IU/L", "Aspartate transaminase"),
    "Bilirubin": ("Liver", "mg/dL", "Bilirubin"),
    "TroponinI": ("Cardiac", "µg/L", "Troponin-I (heart muscle damage)"),
    "TroponinT": ("Cardiac", "µg/L", "Troponin-T (heart muscle damage)"),
}

OUTCOMES = {
    "out-In-hospital_death": "**Primary outcome.** 1 = died in hospital. Target, never a feature.",
    "prolonged_stay": "**Secondary outcome.** 1 = survivor with length of stay > 17 days; "
    "empty for deaths and unknown stays. Target, never a feature.",
    "out-SAPS-I": "SAPS-I severity score from first-day data. **Benchmark only, never a feature.**",
    "out-SOFA": "SOFA organ-failure score from first-day data. Not used.",
    "out-Length_of_stay": "Days from ICU admission to discharge. Known only afterwards: "
    "**never a feature**; defines prolonged_stay.",
    "out-Survival": "Days from ICU admission to death (empty if alive). **Never a feature.**",
}


def to_markdown(df: pd.DataFrame) -> str:
    """A plain Markdown table (avoids the optional `tabulate` dependency)."""
    rows = [list(df.columns), ["---"] * len(df.columns), *df.astype(str).values.tolist()]
    return "\n".join("| " + " | ".join(row) + " |" for row in rows)


def fmt_range(r) -> str:
    return "" if r is None else f"{r[0]:g}-{r[1]:g}"


def variable_table(long: pd.DataFrame, n_patients: int) -> pd.DataFrame:
    first24 = long[long["hours"] <= 24]
    rows = []
    for name, (group, unit, meaning) in VARIABLES.items():
        values = long.groupby(ID)[name].first() if group == "Descriptor" else long[name]
        q = values.quantile([0.25, 0.5, 0.75])
        rows.append(
            {
                "Variable": f"`{name}`",
                "Group": group,
                "Unit": unit,
                "Meaning": meaning,
                "Patients with a value by 24 h, %": round(
                    100 * first24.groupby(ID)[name].count().gt(0).sum() / n_patients
                ),
                "Median [IQR]": f"{q[0.5]:.3g} [{q[0.25]:.3g}-{q[0.75]:.3g}]",
                "Plausible range": fmt_range(PLAUSIBLE_RANGES.get(name)),
                "Reference range": fmt_range(REFERENCE_RANGES.get(name)),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    cohort = pd.read_parquet(COHORT_PATH).query("included and split == 'train'")
    long = pd.read_parquet(LONG_PATH)
    long = long[long[ID].isin(cohort[ID])]
    table = variable_table(long, len(cohort))
    assert set(VARIABLES) == set(["Age", "Gender", "Height", "ICUType", "Weight"] + VITALS + LABS)

    lines = [
        "# HELIOS data dictionary",
        "",
        "Generated by `uv run python -m src.data_dictionary`; do not edit by hand.",
        "",
        "**Source:** PhysioNet/CinC Challenge 2012 (de-identified, derived from MIMIC-II), "
        "sets a, b and c. Each stay has 5 descriptors recorded at admission and up to 37 "
        "time-series variables from the first 48 hours, at irregular times.",
        "",
        f"**Statistics below:** training set only (sets a + b, {len(cohort):,} patients). "
        "Medians of time-series variables are over all measurements.",
        "",
        "**Plausible range:** values outside it are recording errors and are set to missing "
        "(`src/preprocess.py`), and `src/validate.py` checks the rule. **Reference range:** "
        "normal adult values, used only for the 'hours outside range' trajectory feature. "
        "`-1` in Gender and the outcome columns means unknown and is set to missing.",
        "",
        "## Descriptors and time-series variables",
        "",
        to_markdown(table),
        "",
        "## Outcomes (from the PhysioNet outcomes files)",
        "",
        "| Column | Meaning and use |",
        "|---|---|",
        *[f"| `{k}` | {v} |" for k, v in OUTCOMES.items()],
        "",
        "## Columns added by the pipeline",
        "",
        "| Column | Table | Meaning |",
        "|---|---|---|",
        "| `set` | long, cohort | Source file: a, b or c |",
        "| `hours` | long | Time since ICU admission in hours (from `time`, HH:MM) |",
        "| `first_obs_hours` | cohort | Hour of the first vital sign or lab |",
        "| `has_early_data` | cohort | Any measurement in hours 0-6 (inclusion rule) |",
        "| `has_first_value` | cohort | Any measurement in hours 0-2 |",
        "| `excluded_by` | cohort | Exclusion step that removed the patient (empty if included) |",
        "| `included` | cohort | In the study cohort |",
        "| `split` | cohort | `train` (sets a + b) or `test` (set c, locked until Day 10) |",
        "",
        "Feature columns built from these variables are described in `docs/features.md`.",
        "",
    ]
    OUTPUT.write_text("\n".join(lines))
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()

"""Build the public README as a PDF."""
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)
from reportlab.lib.utils import ImageReader

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
HERE = Path(__file__).parent
FIG = REPO / "reports/figures"

F = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("Arial", F + "Arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", F + "Arial Bold.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Italic", F + "Arial Italic.ttf"))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", F + "Arial Bold Italic.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold",
                              italic="Arial-Italic", boldItalic="Arial-BoldItalic")

INK = colors.HexColor("#1b2430")
TEAL = colors.HexColor("#0f5e5c")
MUTED = colors.HexColor("#5b6675")
LINE = colors.HexColor("#d5dbe2")
TINT = colors.HexColor("#eef5f4")
WARN = colors.HexColor("#fff4e5")

body = ParagraphStyle("body", fontName="Arial", fontSize=9.6, leading=13.6, textColor=INK,
                      spaceAfter=5, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8.4, leading=11.2, textColor=MUTED)
cell = ParagraphStyle("cell", parent=body, fontSize=8.5, leading=11, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Arial-Bold", textColor=colors.white)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="Arial-Bold", fontSize=15, leading=19, textColor=TEAL,
                    spaceBefore=10, spaceAfter=6, keepWithNext=1)
h2 = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11, leading=14, textColor=INK,
                    spaceBefore=6, spaceAfter=4, keepWithNext=1)
title = ParagraphStyle("title", fontName="Arial-Bold", fontSize=21, leading=26, textColor=INK,
                       spaceAfter=6)
sub = ParagraphStyle("sub", parent=body, fontSize=11, leading=15, textColor=MUTED, spaceAfter=10)
caption = ParagraphStyle("cap", parent=small, spaceBefore=2, spaceAfter=8)

W = A4[0] - 36 * mm  # usable width


def P(t, s=body):
    return Paragraph(t, s)


def bullets(items):
    return [Paragraph(t, bullet, bulletText="•") for t in items]


def table(rows, widths, header=True, bold_last=False, align_right=()):
    data = []
    for i, r in enumerate(rows):
        st = cellb if (header and i == 0) else cell
        data.append([Paragraph(str(c), st) for c in r])
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1 if header else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), TEAL))
        style += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8fa"))
                  for i in range(2, len(rows), 2)]
    if bold_last:
        style.append(("BACKGROUND", (0, len(rows) - 1), (-1, len(rows) - 1), TINT))
    t.setStyle(TableStyle(style))
    return [KeepTogether([t, Spacer(1, 7)])]


def box(content, bg=TINT, border=TEAL):
    t = Table([[content]], colWidths=[W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return [t, Spacer(1, 8)]


def fig(path, width_frac=1.0, cap=None, max_h=None):
    ir = ImageReader(str(path))
    iw, ih = ir.getSize()
    w = W * width_frac
    h = w * ih / iw
    if max_h and h > max_h:
        h = max_h
        w = h * iw / ih
    out = [Image(str(path), width=w, height=h)]
    if cap:
        out.append(P(cap, caption))
    else:
        out.append(Spacer(1, 6))
    return KeepTogether(out)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Arial", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm,
                      "Patient Journey Intelligence Platform  ·  README  ·  research prototype, not for clinical use")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{doc.page}")
    canvas.restoreState()


s = []

# ---------------------------------------------------------------- title
s += [
    P("Health Real-World Evidence (RWE) Based AI-Powered Patient Journey Intelligence Platform", title),
    P("Do the first hours of an ICU stay tell us more about a patient's outcome than what we know at "
      "admission? An end-to-end study of 11,888 ICU stays from PhysioNet 2012.", sub),
]
s += box(P("<b>Research prototype</b> built on retrospective, de-identified data. "
           "<b>Not for clinical use.</b>"), bg=WARN, border=colors.HexColor("#d9822b"))

s.append(P("Summary", h2))
s += table([
    ["", ""],
    ["<b>Question</b>", "Do the first 6, 12 and 24 hours of vital signs and lab values (the <i>trajectory</i>) "
     "predict in-hospital death better than admission data plus the latest values?"],
    ["<b>Answer</b>", "<b>No meaningful added value</b> by the pre-registered decision rule, at any time "
     "point. The trajectory adds at most +0.013 AUROC."],
    ["<b>What matters</b>", "<b>Up-to-date values.</b> The latest measurements add +0.02 to +0.07 AUROC "
     "over the admission snapshot."],
    ["<b>Best model</b>", "Gradient boosting at 24 h: <b>AUROC 0.844</b> on the locked test set, "
     "against 0.657 for the SAPS-I clinical score."],
    ["<b>Key signals</b>", "Glasgow Coma Score (alertness), kidney markers (BUN, urine), age, breathing."],
    ["<b>Deliverable</b>", "A 9-page Streamlit dashboard with a risk calculator and ward view."],
], [0.2, 0.8], header=False)

s.append(P("Contents", h2))
s += bullets([
    "1  Data  ·  2  Exploratory data analysis  ·  3  Study design",
    "4  Trying models and selecting the best  ·  5  Training the final models",
    "6  Test set results  ·  7  Removing features: which ones weigh most",
    "8  Prediction timeline  ·  9  Dashboard  ·  10  Limitations  ·  11  How to run it",
])

# ---------------------------------------------------------------- 1 data
s += [PageBreak(), P("1. Data", h1)]
s.append(P("<b>Source.</b> PhysioNet/Computing in Cardiology Challenge 2012: 12,000 de-identified adult "
           "ICU stays (sets a, b and c), derived from MIMIC-II. Each stay has 5 admission descriptors "
           "(age, sex, height, weight, ICU type), up to 37 vital signs and lab values recorded at "
           "irregular times over the first 48 hours, and outcomes (in-hospital death, length of stay, "
           "SAPS-I, SOFA). Only stays of 48 hours or longer were released."))
s.append(P("Cleaning and validation", h2))
s += bullets([
    "<b>Hidden missing values:</b> <i>-1</i> meant \"unknown\" for sex and the scores; recoded as missing.",
    "<b>Impossible values</b> (pH 735, potassium 22.9, temperature −17.8 and similar) set to missing, "
    "using a documented plausible range for each of 42 variables.",
    "<b>Automatic checks:</b> a pandera schema checks ranges, codes, duplicates and time order. "
    "Nothing is saved if a rule fails.",
    "<b>Double implementation:</b> the cohort and time windows are built in both pandas and DuckDB SQL; "
    "tests confirm they match.",
])
s.append(P("Cohort", h2))
s += table([
    ["Step", "Patients", "Excluded"],
    ["All ICU stays (sets a, b, c)", "12,000", ""],
    ["Outcome known", "12,000", "0"],
    ["Age known and ≥ 18", "11,981", "19"],
    ["At least one measurement in hours 0–6", "<b>11,888</b>", "93"],
], [0.6, 0.2, 0.2])
s.append(P("Train / test split", h2))
s.append(P("<b>Training:</b> sets a + b, 7,921 patients (14.0% died). <b>Test:</b> set c, 3,967 patients "
           "(14.6% died). The test set stayed <b>locked</b> until every modelling choice was frozen, then "
           "it was opened once."))
s.append(P("Outcomes", h2))
s += table([
    ["Outcome", "Definition", "Rate"],
    ["<b>In-hospital death</b> (primary)", "died in hospital", "14.2%"],
    ["Prolonged stay (secondary)", "survivor with ICU stay > 17 days (75th percentile of training survivors)",
     "23% of survivors"],
    ["Death within 7 days (dashboard)", "died within 7 days of ICU admission", "7.6%"],
    ["ICU stay > 7 days (dashboard)", "survivor still in the ICU after a week", "66% of survivors"],
], [0.3, 0.5, 0.2])

# ---------------------------------------------------------------- 2 EDA
s.append(P("2. Exploratory data analysis", h1))
s.append(P("All exploration used the <b>training set only</b>, so the test set could not influence any choice."))
s.append(fig(FIG / "eda_trajectories_0_24h.png", 0.78,
             "Median and spread of key measurements over the first 24 hours, survivors vs non-survivors.",
             max_h=105 * mm))
s += bullets([
    "<b>Non-survivors are older and sicker on arrival:</b> median age 74 vs 66; 50% vs 34% come from the "
    "medical ICU.",
    "<b>GCS is the clearest trajectory:</b> survivors dip after surgery (sedation) then recover to 14–15; "
    "non-survivors stay around 9.",
    "<b>Most other variables start apart and run in parallel</b> (BUN, creatinine, heart rate, urine): "
    "their information is there early and does not need a trend.",
    "<b>Which tests are ordered carries signal:</b> patients with a lactate test died 18.5% of the time vs "
    "9.7% without one.",
    "<b>Sparse labs:</b> by 24 h lactate is measured in 49% of patients, albumin in 33%. Missingness itself "
    "is informative.",
])

# ---------------------------------------------------------------- 3 design
s.append(P("3. Study design: three nested models", h1))
s.append(P("Predictions are made at <b>6, 12 and 24 hours</b>, using only data recorded up to that hour. "
           "Each model adds one layer of information to the previous one, so the difference between two "
           "models measures exactly what that layer adds."))
s += table([
    ["Model", "Knows", "Features", "Comparison"],
    ["<b>M1</b> admission snapshot", "age, sex, height, weight, ICU type + first value of each variable (0–2 h)",
     "45", "baseline"],
    ["<b>M2</b> latest state", "M1 + most recent value of each variable and how old it is", "119",
     "M2 − M1: value of newer numbers"],
    ["<b>M3</b> trajectory", "M2 + slope, change, variability, min/max, hours out of range, measurement counts",
     "556", "<b>M3 − M2: value of the trajectory</b>"],
    ["M3-nofreq", "M3 without measurement counts", "482", "physiology vs clinician behaviour"],
], [0.2, 0.45, 0.1, 0.25])
s.append(P("<b>Pre-registered decision rule</b> (frozen before training). Trajectories add meaningful "
           "information only if, for M3 − M2 on the test set, <b>all four</b> hold: the 95% bootstrap CI of "
           "ΔAUROC excludes 0; ΔAUROC ≥ 0.01; the Brier score is not worse; calibration is not worse."))
s.append(P("<b>Leakage safeguards:</b> SAPS-I, SOFA, length of stay and survival are never features; a unit "
           "test scrambles all data after hour T and checks no feature changes; imputation and scaling sit "
           "inside scikit-learn pipelines; the test set is used once."))

# ---------------------------------------------------------------- 4 model selection
s.append(P("4. Trying models and selecting the best", h1))
s.append(P("Models were built from simplest to most complex and compared with cross-validation on the "
           "training set (5 folds × 3 repeats, identical folds for every model so comparisons are paired). "
           "Two algorithms were tried throughout: <b>L2 logistic regression</b> (simple, interpretable) and "
           "<b>histogram gradient boosting</b> (non-linear, handles missing values natively)."))
s += table([
    ["Step", "Model", "CV AUROC (24 h)", "What we learned"],
    ["0", "Coin flip / SAPS-I score", "0.50 / 0.66", "the bar to beat"],
    ["1", "Descriptors only (age, sex, size, ICU)", "0.69", "already beats SAPS-I"],
    ["2", "M1, gradient boosting", "0.76", "first values help a lot"],
    ["2", "M3, logistic regression, default settings", "0.79", "over-fits (calibration slope 0.43)"],
    ["3", "M3, logistic regression, tuned (C = 0.003)", "0.825", "strong regularisation fixes it"],
    ["3", "<b>M3, gradient boosting, tuned</b>", "<b>0.841</b>", "<b>best: chosen as main algorithm</b>"],
], [0.07, 0.4, 0.17, 0.36], bold_last=True)
s.append(fig(FIG / "cv_auroc_tuned.png", 1.0,
             "Tuned models, cross-validated AUROC on the training set. M2 and M3 almost overlap: "
             "the early sign that trajectories add little."))
s.append(P("<b>Why gradient boosting:</b> highest AUROC at every landmark, no imputation needed, and it "
           "captures non-linear effects (e.g. both very low and very high heart rate are risky)."))

# ---------------------------------------------------------------- 5 training
s.append(P("5. Training the final models", h1))
s += bullets([
    "<b>Hyperparameter tuning:</b> each model (M1, M2, M3, M3-nofreq) × landmark (6, 12, 24 h) × algorithm got "
    "its own search with inner 5-fold CV, so no model is disadvantaged by poor settings.",
    "<b>Sensitivity checks:</b> a different imputation method and a 0–4 h admission window changed nothing "
    "important.",
    "<b>Freezing:</b> the chosen settings were written to <i>final_specs.json</i> and the protocol was "
    "frozen (v1.0) before the test set was touched.",
    "<b>Final fit:</b> each frozen model was refit on all 7,921 training patients, then scored once on the "
    "3,967 test patients.",
])

# ---------------------------------------------------------------- 6 test
s.append(CondPageBreak(70 * mm))
s.append(P("6. Test set results", h1))
s += table([
    ["Gradient boosting, in-hospital death", "6 h", "12 h", "24 h"],
    ["AUROC M1 / M2 / M3", "0.770 / 0.793 / 0.800", "0.770 / 0.819 / 0.831", "0.770 / 0.836 / <b>0.844</b>"],
    ["<b>M2 − M1</b> (newer values)", "+0.024 [0.011, 0.037]", "+0.049 [0.035, 0.064]", "+0.066 [0.050, 0.082]"],
    ["<b>M3 − M2</b> (trajectory)", "+0.006 [−0.000, 0.012]", "+0.013 [0.005, 0.020]", "+0.008 [0.001, 0.016]"],
    ["Decision rule", "fails: CI, size", "fails: calibration", "fails: size"],
], [0.31, 0.23, 0.23, 0.23])
s.append(fig(FIG / "information_gain_mortality.png", 1.0,
             "Information gain on the test set with 95% bootstrap intervals."))
s += bullets([
    "<b>Verdict: no meaningful added value from trajectories</b> at any landmark. Logistic regression "
    "found no reliable gain either.",
    "<b>Near miss at 12 h:</b> the gain was real and ≥ 0.01, but M3's calibration (slope 1.10 vs 0.995) "
    "failed the frozen rule. It is reported as is.",
    "<b>Newer values matter a lot:</b> M2 beats M1 clearly, more with every hour.",
    "<b>Against SAPS-I:</b> the 24 h model wins by +0.19 AUROC [0.165, 0.211]. AUPRC 0.493 vs a 0.146 base rate.",
    "<b>Calibration:</b> the model slightly under-predicts death (about 2 percentage points); "
    "logistic regression is closer to calibrated.",
    "<b>Prolonged stay:</b> same pattern, no trajectory gain (−0.006 to +0.002).",
    "<b>Subgroups:</b> men 0.844, women 0.842; age &lt;65 0.856, 80+ 0.817; medical ICU lowest (0.795).",
])

# ---------------------------------------------------------------- 7 removal
s.append(P("7. Removing features: which ones weigh most", h1))
s.append(P("SHAP values (summed per variable) ranked the inputs of the main model. Then variables were "
           "<b>removed one after another</b>, re-training and re-ranking after each removal, to see how much "
           "each one really carries."))
s += table([
    ["Rank", "In-hospital death (share of importance)", "ICU stay > 17 days"],
    ["1", "GCS 15%", "respiratory rate 16%"],
    ["2", "BUN 10%", "GCS 11%"],
    ["3", "Age 8%", "PaO2 8%"],
    ["next", "respiratory rate, urine, heart rate (5–6% each)", "ICU type, BUN, heart rate"],
], [0.1, 0.5, 0.4])
s += table([
    ["Removed (cumulative)", "none", "GCS", "+ BUN", "+ Age", "+ Resp. rate", "+ Urine", "10 removed"],
    ["CV AUROC", "0.841", "<b>0.818</b>", "0.817", "0.801", "0.796", "0.790", "0.771"],
], [0.2, 0.1, 0.1, 0.1, 0.1, 0.14, 0.12, 0.14])
s.append(fig(FIG / "feature_removal_curve.png", 0.8,
             "AUROC as the most important remaining variable is removed, one at a time."))
s += bullets([
    "<b>GCS carries unique information:</b> removing it costs −0.023, the largest single loss.",
    "<b>After GCS, information is redundant:</b> removing BUN costs only 0.001, because creatinine and "
    "urine carry similar kidney signals.",
    "<b>Even with the 10 strongest variables gone,</b> AUROC is 0.771, still above SAPS-I.",
    "<b>Few variables are enough:</b> the latest values of 7 measurements (GCS, respiratory rate, BUN, PaO2, "
    "heart rate, urine, temperature) reach about 0.81. This justified the dashboard's 7-input calculator "
    "(0.821 on the test set).",
    "<b>This explains the main finding:</b> information is spread over many overlapping measurements, so "
    "trends add little once the latest values are known.",
])

# ---------------------------------------------------------------- 8 timeline
s.append(P("8. Prediction timeline", h1))
s.append(P("An exploratory extension after the main verdict: how accuracy grows the longer a patient is "
           "observed, for four outcomes (test AUROC, M3)."))
s += table([
    ["Outcome", "2 h", "6 h", "12 h", "24 h", "48 h"],
    ["Death within 7 days", "0.73", "0.78", "0.81", "0.84", "<b>0.88</b>"],
    ["In-hospital death", "0.76", "0.80", "0.83", "0.84", "<b>0.88</b>"],
    ["ICU stay > 7 days", "0.69", "0.73", "0.74", "0.76", "<b>0.80</b>"],
    ["ICU stay > 17 days", "0.73", "0.75", "0.78", "0.79", "<b>0.81</b>"],
], [0.35, 0.13, 0.13, 0.13, 0.13, 0.13])
s.append(P("Every extra hour helps; useful early warning (AUROC ≥ 0.80 for death) starts around 6–12 h. "
           "Death is easier to predict than length of stay, which also depends on discharge planning."))

# ---------------------------------------------------------------- 9 dashboard
s.append(P("9. Dashboard", h1))
s.append(P("A 9-page Streamlit app for a clinical-manager audience, launched with <i>make app</i>."))
s += table([
    ["Page", "What it shows"],
    ["Overview", "the question, the answer and the information-gain curve"],
    ["Risk calculator", "four risks for one patient from 7 key values (more in a dropdown), traffic-light "
     "colours and SHAP reasons"],
    ["Ward view", "all test patients as colour-coded tiles; reveal outcomes; time lapse 2 → 48 h"],
    ["Prediction timeline", "AUROC of the 4 outcomes at 5 checkpoints"],
    ["Key drivers", "importance, removal one after another, how few variables are enough"],
    ["Model evidence", "test AUROC, the decision rule, calibration and decision curve"],
    ["Trajectories", "median and spread over 48 h for any variable"],
    ["Subgroups", "forest plot and calibration by ICU type, age band and sex"],
    ["Data & method", "cohort funnel, safeguards and limitations"],
], [0.25, 0.75])
s.append(P("<b>The colours are checked against real outcomes:</b> at 24 h, test patients coloured green died "
           "4% of the time, yellow 16%, orange 37% and red 49%."))
s.append(fig(HERE / "calculator_crop.jpg", 0.85, "Risk calculator page.", max_h=115 * mm))
s.append(fig(HERE / "ward_crop.jpg", 0.85, "Ward view page.", max_h=115 * mm))

# ---------------------------------------------------------------- 10 limits
s.append(P("10. Limitations", h1))
s += bullets([
    "Covers only adults <b>still in the ICU at 48 h</b>; a real early-warning tool would also see patients who "
    "leave or die sooner.",
    "One hospital system from the MIMIC-II era; practice has changed since.",
    "<b>Association, not causation:</b> treatments are not recorded; a driver is not a treatment target.",
    "Measurement frequency reflects clinician concern; do-not-resuscitate decisions are not excluded.",
    "The model slightly under-predicts death and would need local recalibration before any use.",
    "The timeline, 7-day outcomes, calculator and ward view were added after the main verdict (exploratory).",
])

# ---------------------------------------------------------------- 11 run
s.append(P("11. How to run it", h1))
code = ParagraphStyle("code", parent=body, fontName="Courier", fontSize=8.6, leading=12)
s += box(P("uv sync --all-groups&nbsp;&nbsp;&nbsp;&nbsp;# install dependencies<br/>"
           "# put clean_wide_outcomes_a.csv, _b.csv, _c.csv in data/raw/<br/>"
           "make reproduce&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# data -&gt; cohort -&gt; features -&gt; notebooks -&gt; dashboard<br/>"
           "make app&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# open the dashboard<br/>"
           "make test&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# 48 automated tests", code),
           bg=colors.HexColor("#f3f5f7"), border=MUTED)
s += table([
    ["Folder", "Contents"],
    ["src/, sql/", "pipeline: cleaning, validation, cohort, features, models, evaluation, dashboard data"],
    ["notebooks/", "02 EDA · 03 models (CV) · 04 test set · 05 drivers · 06 timeline"],
    ["app/", "Streamlit dashboard"],
    ["docs/", "protocol, data dictionary, feature definitions, model card, data card"],
    ["tests/", "validation, leakage, SQL = pandas, evaluation, dashboard"],
], [0.2, 0.8])
s.append(P("Data is not included in the repository; obtain it from PhysioNet under its licence.", small))
s.append(P("<b>Citation.</b> Silva I, Moody G, Scott DJ, Celi LA, Mark RG. Predicting In-Hospital Mortality of "
           "ICU Patients: The PhysioNet/Computing in Cardiology Challenge 2012. <i>Computing in Cardiology</i> "
           "2012;39:245–248. Goldberger AL et al. PhysioBank, PhysioToolkit, and PhysioNet. <i>Circulation</i> "
           "2000;101(23):e215–e220.", small))

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                        topMargin=16 * mm, bottomMargin=18 * mm,
                        title="Patient Journey Intelligence Platform - README",
                        author="Capstone team")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)

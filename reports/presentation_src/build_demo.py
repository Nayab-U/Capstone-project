"""PJIP live demo guide (PDF)."""
import sys
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
HERE = Path(__file__).parent
DASH = REPO / "reports/figures/dashboard"
F = "/System/Library/Fonts/Supplemental/"
for n, f in [("Arial", "Arial.ttf"), ("Arial-Bold", "Arial Bold.ttf"), ("Arial-Italic", "Arial Italic.ttf"),
             ("Arial-BoldItalic", "Arial Bold Italic.ttf")]:
    pdfmetrics.registerFont(TTFont(n, F + f))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic",
                              boldItalic="Arial-BoldItalic")

INK = colors.HexColor("#1b2430")
TEAL = colors.HexColor("#0f766e")
MUTED = colors.HexColor("#5b6675")
LINE = colors.HexColor("#d5dbe2")
TINT = colors.HexColor("#eaf6f4")
AMBER = colors.HexColor("#fff5df")
ROSE = colors.HexColor("#fdecec")
VIOLET = colors.HexColor("#7c3aed")

body = ParagraphStyle("b", fontName="Arial", fontSize=10.5, leading=15, textColor=INK, spaceAfter=5)
small = ParagraphStyle("s", parent=body, fontSize=9, leading=12, textColor=MUTED, spaceAfter=3)
cell = ParagraphStyle("c", parent=body, fontSize=9.5, leading=12.5, spaceAfter=0)
cellh = ParagraphStyle("ch", parent=cell, fontName="Arial-Bold", textColor=colors.white)
h1 = ParagraphStyle("h1", fontName="Arial-Bold", fontSize=20, leading=25, textColor=INK, spaceAfter=6)
h2 = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=13.5, leading=17, textColor=TEAL, spaceBefore=10,
                    spaceAfter=5, keepWithNext=1)
h3 = ParagraphStyle("h3", fontName="Arial-Bold", fontSize=11.5, leading=15, textColor=INK, spaceBefore=6,
                    spaceAfter=3, keepWithNext=1)
lab = ParagraphStyle("l", fontName="Arial-Bold", fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=2)
W = A4[0] - 36 * mm


def P(t, s=body):
    return Paragraph(t, s)


def bullets(items, style=body):
    return [Paragraph(t, style, bulletText="•") for t in items]


def numbered(items, style=body):
    return [Paragraph(t, style, bulletText=f"{i}.") for i, t in enumerate(items, 1)]


def panel(flows, bg, pad=7):
    t = Table([[flows]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LEFTPADDING", (0, 0), (-1, -1), pad + 3),
                           ("RIGHTPADDING", (0, 0), (-1, -1), pad + 3), ("TOPPADDING", (0, 0), (-1, -1), pad),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]))
    return t


def grid(rows, widths, head=TEAL):
    data = [[P(str(c), cellh if i == 0 else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, LINE), ("BACKGROUND", (0, 0), (-1, 0), head),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def shot(name, box, width_frac=1.0, out=None):
    out = HERE / f"demo_{out or name}.jpg"
    im = PILImage.open(DASH / f"{name}.png").convert("RGB").crop(box)
    im.thumbnail((1800, 3000))
    im.save(out, quality=88)
    w = W * width_frac
    img = Image(str(out), width=w, height=w * im.height / im.width)
    frame = Table([[img]], colWidths=[w + 6])
    frame.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 3),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return frame


def step(title, time, do, say, point=None, wow=None):
    """One demo step: DO (clicks), SAY (words), optional POINT AT and WOW moment."""
    flows = [P(f"{title} <font color='#5b6675' size='9.5'>· {time}</font>", h3)]
    tbl = [[P("<b>DO</b>", lab), [Paragraph(t, cell, bulletText="•") for t in do]],
           [P("<b>SAY</b>", lab), [P(f"<i>“{t}”</i>", cell) for t in say]]]
    if point:
        tbl.append([P("<b>POINT AT</b>", lab), P(point, cell)])
    t = Table(tbl, colWidths=[W * 0.14, W * 0.86])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
    flows.append(t)
    if wow:
        flows += [Spacer(1, 4), panel(P(f"<b>WOW MOMENT.</b> {wow}", cell), AMBER)]
    flows.append(Spacer(1, 6))
    return KeepTogether(flows)


def footer(c, d):
    c.saveState()
    c.setFont("Arial", 8)
    c.setFillColor(MUTED)
    c.drawString(18 * mm, 10 * mm, "PJIP · live demo guide")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(d.page))
    c.restoreState()


s = []
# ------------------------------------------------------------------ cover
s.append(P("PJIP: live demo guide", h1))
s.append(P("Patient Journey Intelligence Platform · how to present the dashboard step by step", small))
s.append(Spacer(1, 6))
s.append(panel([P("<b>The one idea the demo must prove</b>", cell), Spacer(1, 3),
                P("This is not a notebook. It is a working tool: a clinician enters a patient and gets "
                  "risks <i>with reasons</i>; a manager sees the whole ward; and every colour has been "
                  "checked against what really happened to 3,967 unseen patients.", cell)], TINT))
s.append(P("The core demo at a glance (about 2.5 minutes)", h2))
s.append(grid([["#", "Page", "What the audience sees", "Time"],
               ["0", "Slides → browser", "“Let me show you the real thing.”", "5 s"],
               ["1", "Overview", "the question, the answer, 0.844 vs SAPS-I 0.657", "10 s"],
               ["2", "Risk calculator", "one patient, four risks, the reasons, and a live what-if", "60 s"],
               ["3", "Ward view", "3,967 patients in colour, checked against real outcomes, one patient over "
                "time", "50 s"],
               ["4", "Key drivers", "remove the top 10 variables: the model does not break", "15 s"],
               ["5", "Browser → slides", "“To recap what you just saw…”", "5 s"]],
              [0.05, 0.2, 0.62, 0.13]))
s.append(Spacer(1, 4))
s.append(P("In the 15-minute talk the demo replaces slides 17 and 18. If time is short, drop step 4 and the "
           "'follow one patient' part of step 3. The full tour of all nine pages (section 4) is for Q&amp;A "
           "or for a longer session.", small))
s.append(P("Who does what", h2))
s += bullets([
    "<b>Speaker 2 presents the demo</b> (it belongs to the second half: results, product and vision).",
    "<b>Even better, if you rehearse it:</b> Speaker 1 drives the mouse and Speaker 2 talks and points at the "
    "screen. The talker never has to look down, and the audience watches the screen, not the keyboard.",
    "Agree a quiet signal for 'next', for example a nod. Never say 'click there… no, there'."])

# ------------------------------------------------------------------ setup
s.append(PageBreak())
s.append(P("1. Set up: no surprises", h1))
s.append(P("The day before", h2))
s += numbered([
    "Switch <b>Wi-Fi off</b>. Double-click <b>PJIP Dashboard.command</b> on your Desktop. The dashboard must "
    "open in your browser at <b>localhost:8501</b>. This proves it works offline.",
    "Run the whole core demo twice with a timer. Then once more, with your partner, exactly as on the day.",
    "Print this guide and the speaker script. Paper never crashes.",
    "Charge the laptop. Pack the charger and a USB-C to HDMI adapter."])
s.append(P("30 minutes before the talk", h2))
s += numbered([
    "Plug in the charger and connect to the projector. Choose <b>mirror displays</b> (System Settings → "
    "Displays), so you see exactly what the audience sees. Use the printed script instead of Presenter View.",
    "Turn on <b>Do Not Disturb</b> (Control Centre → Focus). Quit Mail, WhatsApp, Slack, Teams and any "
    "app that can pop up.",
    "Double-click <b>PJIP Dashboard.command</b>. Leave the Terminal window open (minimise it, never close it).",
    "In the browser, close every other tab. Set the zoom to <b>125%</b> (Cmd and +). Optionally go full screen "
    "(Ctrl + Cmd + F).",
    "<b>Warm-up click-through:</b> open every page once (Calculator, Ward view, Key drivers…). The first visit "
    "loads the models and takes a few seconds; on the day, every page will then open instantly.",
    "Go back to the <b>Overview</b> page and leave it there.",
    "Open the slides and go to slide 16 (Dashboard). Now <b>Cmd + Tab</b> switches between slides and "
    "dashboard. Test it once.",
    "Optional: make the mouse pointer bigger so the room can follow it (System Settings → Accessibility → "
    "Display → Pointer size)."])
s.append(panel(P("<b>Check before you start:</b> the dashboard is on Overview · zoom 125% · Do Not Disturb on · "
                 "Terminal window open · Cmd + Tab switches between slides and browser.", cell), AMBER))

# ------------------------------------------------------------------ core demo
s.append(PageBreak())
s.append(P("2. The core demo, step by step", h1))
s.append(P("Each step says what to <b>do</b>, what to <b>say</b> (in your own words is fine), and where to "
           "<b>point</b>. All numbers below were checked on the real dashboard.", small))
s.append(step("Step 0 · From slides to the dashboard", "5 s",
              ["On slide 16, press <b>Cmd + Tab</b> to switch to the browser."],
              ["Enough slides. Let me show you the real thing: this runs on this laptop, without internet."]))
s.append(step("Step 1 · Overview", "10 s",
              ["Stay on the top of the page. Do not scroll."],
              ["11,888 ICU patients. Our best model reaches an AUROC of 0.844 on patients it had never seen; "
               "the SAPS-I clinical score reaches 0.657. Now let's use it."],
              point="the four number cards at the top (Patients studied, Best model AUROC, SAPS-I benchmark).",))
s.append(P("Then click <b>Risk calculator</b> in the menu at the top.", body))

s.append(CondPageBreak(120 * mm))
s.append(P("Step 2 · Risk calculator (60 s)", h2))
s.append(shot("calculator", (150, 820, 2730, 2250), 0.92, "calc"))
s.append(Spacer(1, 6))
s.append(step("2a · Load a patient", "15 s",
              ["Check that <b>24 h</b> is selected under 'Hours of data since ICU admission' (it is the "
               "default).",
               "Click <b>High risk</b> (under 'Step 3 · Key measurements'). The form fills itself: age 76, "
               "Glasgow Coma Score 9, BUN 28, urine 50 mL, on a ventilator."],
              ["Meet a patient: 76 years old, on a ventilator, 24 hours into the ICU. A nurse enters 7 bedside "
               "values: nothing more."]))
s.append(step("2b · Read the four risks", "15 s",
              ["Point, don't click."],
              ["Four risks at once, each compared with the average patient. In-hospital death: 23%, against an "
               "average of 14%, so the dashboard flags this patient as <b>elevated risk</b>, in orange."],
              point="the orange banner 'Elevated risk patient', then the card 'In-hospital death 23%' with its "
                    "small 'Average patient: 14%' line."))
s.append(CondPageBreak(95 * mm))
s.append(shot("calculator", (1300, 2300, 2600, 3420), 0.62, "shap"))
s.append(Spacer(1, 6))
s.append(step("2c · Why this risk?", "10 s",
              ["Scroll down a little to the <b>Why this risk?</b> chart ('In-hospital death' is already "
               "selected)."],
              ["A risk without a reason is useless to a doctor. Here, the longest red bar is the Glasgow Coma "
               "Score of 9: low consciousness is what drives this patient's risk."],
              point="the long red bar 'Glasgow Coma Score = 9'. Red raises the risk, teal lowers it."))
s.append(step("2d · Live what-if", "20 s",
              ["Scroll back up. In <b>Glasgow Coma Score</b>, type <b>15</b> and press <b>Tab</b>.",
               "Pause. Let the audience see it change.",
               "Now type <b>5</b> and press <b>Tab</b>."],
              ["What if the patient wakes up? GCS 15: in-hospital death drops from 23% to 8% and turns green.",
               "And if consciousness gets worse, GCS 5: the patient becomes <b>high risk</b>: 30% risk of "
               "dying within 7 days, four times the average. Same patient, one value changed."],
              point="the In-hospital death card (23% → 8%, green), then the banner turning red: 'High risk "
                    "patient · Death within 7 days 30%, 4.1x the average'.",
              wow="This is the moment the room realises it is a live tool, not a picture. Stop talking for "
                  "two seconds after the change."))
s.append(P("Click <b>High risk</b> again to reset the form (it is ready for the next demo). Then click "
           "<b>Ward view</b> in the top menu.", body))

s.append(CondPageBreak(110 * mm))
s.append(P("Step 3 · Ward view (50 s)", h2))
s.append(shot("ward", (300, 820, 2580, 1580), 1.0, "wardtop"))
s.append(Spacer(1, 6))
s.append(step("3a · The whole ward", "15 s",
              ["Check: Checkpoint <b>24 h</b>, Outcome <b>In-hospital death</b> (both are the defaults)."],
              ["Now the manager's view: all 3,967 test patients, each one coloured by risk. 2,268 are green, "
               "263 are red."],
              point="the four coloured boxes: Low 2,268 · Average 831 · Elevated 605 · High 263."))
s.append(step("3b · Reveal outcomes", "20 s",
              ["Switch on <b>Reveal outcomes</b> (top right).",
               "Scroll down slowly to the bed tiles ('Highest risk first'). Small ● dots appear on beds whose "
               "patient really died."],
              ["Do the colours mean anything? We checked them against reality. In green, 4 out of every 100 "
               "patients died. In red, 49 out of every 100. That is twelve times more. And look: more than half of the "
               "top beds have a dot."],
              point="the 'actual rate' line in each coloured box (4%, 16%, 37%, 49%), then the ● dots on the "
                    "red tiles.",
              wow="Say it in people, not percentages: '4 out of 100' versus '49 out of 100'."))
s.append(CondPageBreak(95 * mm))
s.append(shot("ward", (300, 3590, 2580, 4620), 1.0, "wardbottom"))
s.append(Spacer(1, 6))
s.append(step("3c · Follow one patient over time", "15 s (optional)",
              ["Scroll to the bottom. In <b>Follow one patient: bed number</b>, type <b>363</b> and press "
               "Enter.",
               "If there is time: type <b>2873</b> and press Enter."],
              ["Bed 363, 73 years old. At 2 hours, in-hospital death risk is 13%. At 24 hours, 47%. At 48 "
               "hours, 88%. And underneath: what really happened: this patient died.",
               "And the opposite story, bed 2873: 43% at 2 hours, down to 2% at 48 hours. This patient "
               "survived. The model updates as the patient's story unfolds."],
              point="the dark-red 'In-hospital death' line climbing, and the caption 'What happened: …'."))
s.append(P("Click <b>Key drivers</b> in the top menu.", body))

s.append(step("Step 4 · Key drivers", "15 s",
              ["Point at the line chart on the right: <b>Remove the top variable, re-rank, remove the next</b>."],
              ["The stress test from our slides, live. Remove the Glasgow Coma Score: AUROC only goes from 0.841 "
               "to 0.818. Remove ten variables, one after another: still 0.771. The model never depends on one "
               "single number."],
              point="the first and the last point of the line (0.841 → 0.771)."))
s.append(step("Step 5 · Back to the slides", "5 s",
              ["Press <b>Cmd + Tab</b>. Move to the next slide."],
              ["To recap what you just saw: a calculator that explains itself, a ward view checked against "
               "reality, and a model that does not break."]))

# ------------------------------------------------------------------ full tour
s.append(PageBreak())
s.append(P("3. The words that make it impressive", h1))
s += bullets([
    "<b>Announce, then click.</b> Say what you are about to show before you click ('Let's take a 76-year-old "
    "on a ventilator'). The audience then knows what to look for.",
    "<b>One number per screen.</b> 23%, 49 out of 100, 0.771. Never read a table aloud.",
    "<b>Point with the mouse,</b> slowly, and keep it still while you talk. Scroll slowly.",
    "<b>Pause after every change</b> on the screen. Silence feels long to you, not to the audience.",
    "<b>Say 'patients', not 'rows'.</b> Say 'risk', not 'probability output'.",
    "<b>Mention the warning banner yourself:</b> 'It is a research prototype, not for clinical decisions.' It "
    "makes you look careful, and it pre-empts the obvious question.",
    "<b>End with the business value:</b> 'A bed manager can see in ten seconds where staff and beds are "
    "needed.'"])
s.append(P("Phrases to have ready", h2))
s.append(grid([["Moment", "Say"],
               ["Switching to the dashboard", "“Let me show you the real thing. It runs offline, on this laptop.”"],
               ["A page takes a second", "“It's loading the models, the same ones you saw on the slides.”"],
               ["After the what-if", "“Same patient, one value changed.”"],
               ["After Reveal outcomes", "“The colours are not a design choice; they are checked against "
                "reality.”"],
               ["If you make a typo", "Click High risk to reset. “Let me reset the patient.” Nobody minds."],
               ["Leaving the demo", "“To recap what you just saw…”"]], [0.32, 0.68]))

s.append(P("4. The full tour: all nine pages", h1))
s.append(P("For Q&amp;A, or if you get a longer slot. Each page answers one type of question.", small))
s.append(grid([
    ["Page", "What to show", "Line to say", "Use it when someone asks…"],
    ["Overview", "the answer box and the gain chart", "“Fresh values matter far more than the whole curve.”",
     "“What did you actually find?”"],
    ["Risk calculator", "High risk preset, what-if on GCS; 'How accurate is this calculator?'",
     "“Four risks, with the reasons.”", "“How would a doctor use it?”"],
    ["Ward view", "Reveal outcomes, time lapse, follow bed 363", "“4 in 100 green, 49 in 100 red.”",
     "“Can a hospital manager use it?”"],
    ["Prediction timeline", "the in-hospital death line rising from 2 h to 48 h; switch M3 / M2",
     "“0.76 at 2 hours, 0.88 at 48 hours. M2 and M3 almost overlap.”",
     "“How early can you predict?”"],
    ["Key drivers", "importance bars and the removal curve", "“GCS, kidneys, breathing and age dominate.”",
     "“Which variables matter?”"],
    ["Model evidence", "the deltas chart and the calibration plot",
     "“When the model says 30%, about 30% die.”", "“Can we trust the percentages?”"],
    ["Trajectories", "GCS: survivors recover, non-survivors stay low",
     "“The curves differ, but mostly in level, not in shape.”", "“Why don't trends help?”"],
    ["Subgroups", "AUROC by ICU type, age band and sex", "“It works across groups; orange bars are small "
     "groups.”", "“Is it fair for older patients, women…?”"],
    ["Data & method", "cohort flow and safeguards", "“Test set locked, rules frozen before training.”",
     "“How did you avoid leakage?”"]],
    [0.16, 0.3, 0.3, 0.24]))

# ------------------------------------------------------------------ troubleshooting
s.append(CondPageBreak(90 * mm))
s.append(P("5. If something goes wrong", h1))
s.append(grid([
    ["Problem", "What to do (keep talking while you fix it)"],
    ["The page is blank or spinning", "Wait 3 seconds: the first visit loads the models. Still stuck: press "
     "Cmd + R to reload."],
    ["Browser says 'Can't connect' / 'refused'", "The Terminal window was closed. Double-click PJIP Dashboard"
     ".command again (about 10 seconds). Meanwhile, explain what the audience is about to see."],
    ["You typed a wrong value", "Click High risk to reset the patient."],
    ["The numbers differ from this guide", "You changed the checkpoint or outcome. Set 24 h and In-hospital "
     "death again."],
    ["Someone asks why 'Weight: not measured' has a bar", "“Whether a value was measured is itself "
     "information: sicker patients are measured differently, and the model learned that.”"],
    ["Nothing works", "Calmly say “Let me show you the screenshots” and go to slides 17 and 18. They show the "
     "same screens. Nobody will remember the switch; they will remember a calm presenter."]],
    [0.33, 0.67], head=colors.HexColor("#b45309")))
s.append(P("6. Rehearsal plan", h2))
s += numbered([
    "<b>Run 1:</b> click through alone, reading this guide. Learn where every button is.",
    "<b>Run 2:</b> with a timer, saying the words out loud. Aim for 2.5 minutes.",
    "<b>Run 3:</b> with your partner, exactly as on the day (who clicks, who talks, the switch from and to the "
    "slides).",
    "<b>Run 4 (the day before):</b> Wi-Fi off, projector or second screen if possible."])

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                        bottomMargin=18 * mm, title="PJIP – live demo guide", author="Hafiza Nayab")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)

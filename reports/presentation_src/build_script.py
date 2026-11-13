"""Speaker script PDF for the PJIP deck."""
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from notes import CHAPTERS, DEMO, QA, SLIDES

OUT = Path(sys.argv[1])
HERE = Path(__file__).parent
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
S1C = colors.HexColor("#0f766e")
S2C = colors.HexColor("#7c3aed")

body = ParagraphStyle("b", fontName="Arial", fontSize=10.5, leading=15.5, textColor=INK, spaceAfter=7)
small = ParagraphStyle("s", parent=body, fontSize=9, leading=12, textColor=MUTED, spaceAfter=3)
cell = ParagraphStyle("c", parent=body, fontSize=9.5, leading=12, spaceAfter=0)
cellh = ParagraphStyle("ch", parent=cell, fontName="Arial-Bold", textColor=colors.white)
h1 = ParagraphStyle("h1", fontName="Arial-Bold", fontSize=20, leading=25, textColor=INK, spaceAfter=6)
h2 = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8,
                    spaceAfter=4)
tech = ParagraphStyle("t", fontName="Arial", fontSize=9, leading=12.5, textColor=colors.HexColor("#33404d"), spaceAfter=3, leftIndent=10, bulletIndent=0)
lab = ParagraphStyle("l", fontName="Arial-Bold", fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=2)
W = A4[0] - 36 * mm


def P(t, s=body):
    return Paragraph(t, s)


def panel(flow, bg, pad=8):
    t = Table([[flow]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LEFTPADDING", (0, 0), (-1, -1), pad + 2),
                           ("RIGHTPADDING", (0, 0), (-1, -1), pad + 2), ("TOPPADDING", (0, 0), (-1, -1), pad),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]))
    return t


def grid(rows, widths):
    data = [[P(str(c), cellh if i == 0 else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("BACKGROUND", (0, 0), (-1, 0), TEAL),
          ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    t.setStyle(TableStyle(st))
    return t


def footer(c, d):
    c.saveState()
    c.setFont("Arial", 8)
    c.setFillColor(MUTED)
    c.drawString(18 * mm, 10 * mm, "PJIP · graduation day speaker script")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(d.page))
    c.restoreState()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


s = []
s.append(P("PJIP: speaker script", h1))
s.append(P("Patient Journey Intelligence Platform · Data Science Capstone · Graduation Day", small))
s.append(Spacer(1, 8))
s.append(P("How to use this script", h2))
for t in ["One page per slide: what to say, the key point to land, and the line that leads to the next slide.",
          "Don't read it word for word. Learn the <b>key point</b> and the <b>transition</b> of each slide; "
          "say the rest in your own words.",
          "<b>Speaker 1</b> tells the setup: Mrs. Rose, the question, the data and the method (slides 1–10). "
          "<b>Speaker 2</b> delivers the payoff: the answer, the tool and what it means (slides 11–22).",
          "The story in one line: <i>Mrs. Rose's day raises the question; we showed the value is in fresh "
          "numbers, not trends; we built a tool around it; and we checked it against what really happened.</i>",
          "Each page ends with a <b>technical background</b> section. You don't say it on stage; it is there so "
          "you understand every number and can answer questions.",
          "Lines in [square brackets] are placeholders or stage directions. Change any sentence that doesn't "
          "sound like you: the talk should be in your own voice.",
          "The same text is in the PowerPoint speaker notes (Presenter View)."]:
    s.append(Paragraph(t, body, bulletText="•"))
s.append(P("Timing plan (15 minutes)", h2))
rows = [["#", "Slide", "Speaker", "Time"]]
for d in SLIDES:
    rows.append([d["n"], esc(d["title"]), d["speaker"], esc(d["time"])])
s.append(P("Speaker 1 about 6 min 20 s · Speaker 2 about 8 min 10 s including a 2-minute live demo · about 30 s "
           "spare. If the demo is skipped, use slides 17 and 18 for about 50 seconds each.", small))
s.append(grid(rows, [0.07, 0.48, 0.18, 0.27]))

for d in SLIDES:
    s.append(PageBreak())
    chap = f"Chapter {d['ch'] + 1} · {CHAPTERS[d['ch']]}" if d["ch"] is not None else ""
    col = S1C if d["speaker"] == "Speaker 1" else S2C if d["speaker"] == "Speaker 2" else MUTED
    head = Table([[P(f"Slide {d['n']} · {esc(d['title'])}", ParagraphStyle("x", parent=h1, fontSize=16,
                                                                            leading=20, spaceAfter=0)),
                   P(f"<b>{d['speaker']}</b><br/>{esc(d['time'])}<br/>{chap}",
                     ParagraphStyle("y", parent=small, alignment=2, textColor=col, fontSize=9.5))]],
                 colWidths=[W * 0.72, W * 0.28])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    s.append(head)
    s.append(Spacer(1, 6))
    img = HERE / f"thumbs2/s{d['n']:02d}.jpg"
    iw = W * 0.72
    s.append(Image(str(img), width=iw, height=iw * 7.5 / 13.333))
    s.append(Spacer(1, 8))
    s.append(P("WHAT TO SAY", lab))
    for para in d["say"]:
        s.append(P(esc(para)))
    s.append(panel(P(f"<b>Key point.</b> {esc(d['punch'])}", cell), TINT))
    if d["transition"]:
        s.append(Spacer(1, 6))
        s.append(panel(P(f"<b>Transition →</b> <i>{esc(d['transition'])}</i>", cell), AMBER))
    s.append(Spacer(1, 10))
    s.append(KeepTogether([P("TECHNICAL BACKGROUND (not said on stage)", lab),
                           Paragraph(esc(d["tech"][0]), tech, bulletText="•")]))
    for t in d["tech"][1:]:
        s.append(Paragraph(esc(t), tech, bulletText="•"))

s.append(PageBreak())
s.append(P("Live demo click path (about 2 minutes)", h1))
s.append(P("Before the talk: run <b>make app</b>, open the dashboard in a browser tab, set the zoom to 125%, close "
           "other tabs and notifications. Keep the deck open on slide 16. If anything fails, say \"Let me show you "
           "the screenshots\" and continue with slides 17 and 18.", body))
s.append(grid([["Step", "What to do and say"]] + [[a, esc(b)] for a, b in DEMO], [0.25, 0.75]))
s.append(Spacer(1, 10))
s.append(P("Who answers in Q&amp;A", h2))
s.append(P("<b>Speaker 1:</b> data, cleaning, EDA, model choice, leakage, rigour. "
           "<b>Speaker 2:</b> results, decision rule, optimisation, dashboard, business use. If unsure, the "
           "other speaker adds one sentence; never contradict each other.", body))

s.append(PageBreak())
s.append(P("Q&amp;A preparation", h1))
s.append(P("Likely questions from coaches and data scientists, with strong, honest answers. Keep each answer "
           "under 30 seconds; end with a number or a concrete next step.", small))
s.append(Spacer(1, 4))
for i, (q, a) in enumerate(QA, 1):
    s.append(KeepTogether([P(f"<b>Q{i}. {esc(q)}</b>", ParagraphStyle("q", parent=body, textColor=TEAL,
                                                                        spaceAfter=2)),
                           P(esc(a)), Spacer(1, 2)]))

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                        bottomMargin=18 * mm, title="PJIP – speaker script", author="Hafiza Nayab")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)

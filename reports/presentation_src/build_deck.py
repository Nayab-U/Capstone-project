"""Build the PJIP graduation-day deck, v2: light theme, story structure (python-pptx, native charts)."""
import sys
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from notes import CHAPTERS, NOTES, SLIDES, TOTAL

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
HERE = Path(__file__).parent
FIG = REPO / "reports/figures"
DASH = FIG / "dashboard"
INFO = {d["key"]: d for d in SLIDES}

# ------------------------------------------------------------------ palette (light, warm paper)
BG = "F7F4EE"
CARD = "FFFFFF"
EDGE = "E2DCD0"
INK = "1F2933"
MUTED = "5E6B78"
SOFT = "8A96A3"
TEAL = "0F766E"
TEAL_L = "E2F0ED"
BLUE = "2F6FB0"
BLUE_L = "E5EEF8"
GREY_L = "ECEEF0"
CORAL = "C8473F"
CORAL_L = "F8E6E3"
AMBER = "B7791F"
PURPLE = "6D4BB5"
GREEN = "2E9E6A"
YELLOW = "E0A800"
ORANGE = "E07B2B"
RED = "D64545"
STICKY = "FFF0B3"
STICKY_EDGE = "E9D27C"
GRID = "E6E1D8"
HEAD = "Cambria"
BODY = "Calibri"


def rgb(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ helpers
def txt(slide, x, y, w, h, content, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, italic=False, spacing=None, name=None):
    """content: str, or list of paragraphs; a paragraph is str or list of (text, opts) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        runs = para if isinstance(para, list) else [(para, {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def box(slide, x, y, w, h, fill=CARD, line=EDGE, radius=0.06, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=1.0,
        name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(lw)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def circle(slide, x, y, d, fill, label="", size=14, color="FFFFFF", line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1.5)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if label:
        tf = s.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        r.font.size = Pt(size)
        r.font.bold = True
        r.font.name = BODY
        r.font.color.rgb = rgb(color)
    return s


def line(slide, x1, y1, x2, y2, color=EDGE, width=1.5, dash=None):
    ln = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = rgb(color)
    ln.line.width = Pt(width)
    if dash:
        ln.line.dash_style = dash
    return ln


def pulse(slide, x, y, w, h, color=TEAL, width=2.0):
    """ECG-style pulse line: the deck's motif."""
    pts = [(0, .5), (.30, .5), (.38, .2), (.46, .85), (.54, 0), (.62, .7), (.68, .5), (1, .5)]
    fb = slide.shapes.build_freeform(Inches(x), Inches(y + pts[0][1] * h))
    fb.add_line_segments([(Inches(x + px * w), Inches(y + py * h)) for px, py in pts[1:]], close=False)
    s = fb.convert_to_shape()
    s.fill.background()
    s.line.color.rgb = rgb(color)
    s.line.width = Pt(width)
    s.shadow.inherit = False
    return s


def sticky(slide, x, y, w, h, text, rot=-2.0, size=14):
    """A hand-placed note: the deck's human touch."""
    s = box(slide, x, y, w, h, fill=STICKY, line=STICKY_EDGE, radius=0.03, name="Sticky note")
    s.rotation = rot
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.15)
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.italic = True
    r.font.name = BODY
    r.font.color.rgb = rgb("5B4A12")
    return s


def plain(slide, x, y, w, h, text, label="IN PLAIN WORDS", size=13):
    box(slide, x, y, w, h, fill=TEAL_L, line=None, radius=0.08)
    txt(slide, x + 0.2, y + 0.12, w - 0.4, 0.25, label, size=10.5, bold=True, color=TEAL)
    txt(slide, x + 0.2, y + 0.4, w - 0.4, h - 0.48, text, size=size, color=INK)


def picture(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


def fit_picture(slide, path, x, y, w, h):
    """Picture centred inside a white framed box."""
    box(slide, x, y, w, h, fill=CARD, line=EDGE, radius=0.03)
    pic = picture(slide, path, x + 0.08, y + 0.08, w=w - 0.16)
    if pic.height > Inches(h - 0.16):
        r = Inches(h - 0.16) / pic.height
        pic.height = Inches(h - 0.16)
        pic.width = int(pic.width * r)
        pic.left = Inches(x) + int((Inches(w) - pic.width) / 2)
    return pic


def tracker(slide, ch):
    """Seven small chapter dots, top right: where we are in the story."""
    n = len(CHAPTERS)
    x0 = 13.333 - 0.6 - n * 0.32 + 0.1
    for i in range(n):
        done = ch is not None and i <= ch
        circle(slide, x0 + i * 0.32, 0.47, 0.17 if i != ch else 0.2, TEAL if done else "D9D3C7")


def new_slide(key, title, title_size=30):
    d = INFO[key]
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(BG)
    ch = d["ch"]
    if ch is not None and title:
        pulse(s, 0.6, 0.42, 0.42, 0.24)
        txt(s, 1.12, 0.42, 8, 0.3, f"CHAPTER {ch + 1}  ·  {CHAPTERS[ch].upper()}", size=12, color=TEAL,
            bold=True)
        tracker(s, ch)
    if title:
        txt(s, 0.6, 0.82, 12.1, 0.8, title, size=title_size, bold=True, font=HEAD, name="Title")
        txt(s, 0.6, 7.05, 7, 0.25, "Hafiza Nayab & [Partner name]  ·  PJIP", size=10, color=SOFT)
        txt(s, 10.75, 7.05, 2.0, 0.25, f"{d['n']} / {TOTAL}", size=10, color=SOFT, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = NOTES[key]
    return s


def style_chart(chart, legend=True, size=12, legend_pos=XL_LEGEND_POSITION.TOP):
    chart.font.size = Pt(size)
    chart.font.name = BODY
    chart.font.color.rgb = rgb(MUTED)
    chart.has_legend = legend
    if legend:
        chart.legend.position = legend_pos
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(size)
        chart.legend.font.color.rgb = rgb(INK)
    try:
        va = chart.value_axis
        va.has_major_gridlines = True
        va.major_gridlines.format.line.color.rgb = rgb(GRID)
        va.major_gridlines.format.line.width = Pt(0.75)
        va.format.line.fill.background()
        va.tick_labels.font.color.rgb = rgb(MUTED)
        va.tick_labels.font.size = Pt(size)
        ca = chart.category_axis
        ca.format.line.color.rgb = rgb("C9C2B4")
        ca.tick_labels.font.color.rgb = rgb(INK)
        ca.tick_labels.font.size = Pt(size)
        ca.has_major_gridlines = False
    except (ValueError, AttributeError):
        pass


def chart_title(chart, text, size=14):
    chart.has_title = True
    chart.chart_title.text_frame.text = text
    r = chart.chart_title.text_frame.paragraphs[0].runs[0]
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = rgb(INK)
    r.font.name = BODY


def color_series(series, hexcolor, line_=False, width=2.75, dash=None, marker=True, msize=8):
    if line_:
        series.format.line.color.rgb = rgb(hexcolor)
        series.format.line.width = Pt(width)
        if dash:
            series.format.line.dash_style = dash
        series.smooth = False
        if marker:
            series.marker.style = XL_MARKER_STYLE.CIRCLE
            series.marker.size = msize
            series.marker.format.fill.solid()
            series.marker.format.fill.fore_color.rgb = rgb(hexcolor)
            series.marker.format.line.color.rgb = rgb(hexcolor)
        else:
            series.marker.style = XL_MARKER_STYLE.NONE
    else:
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = rgb(hexcolor)


def labels(series, fmt="0.000", color=INK, size=12, pos=None, bold=True):
    dl = series.data_labels
    dl.show_value = True
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.font.size = Pt(size)
    dl.font.bold = bold
    dl.font.color.rgb = rgb(color)
    if pos is not None:
        dl.position = pos


def point_label(series, i, text, pos=XL_LABEL_POSITION.ABOVE, size=12, color=INK):
    """A label with explicit text (PowerPoint ignores per-point number formats)."""
    dl = series.points[i].data_label
    tf = dl.text_frame
    tf.text = text
    for r in tf.paragraphs[0].runs:
        r.font.size = Pt(size)
        r.font.bold = True
        r.font.color.rgb = rgb(color)
    dl.position = pos


def axis(chart, lo, hi, step, fmt):
    va = chart.value_axis
    va.minimum_scale = lo
    va.maximum_scale = hi
    va.major_unit = step
    va.tick_labels.number_format = fmt
    va.tick_labels.number_format_is_linked = False


def crop(src, box_, out, maxw=1800):
    im = PILImage.open(src).convert("RGB").crop(box_)
    im.thumbnail((maxw, 3000))
    im.save(out, quality=90)
    return out


CALC = crop(DASH / "calculator.png", (300, 820, 2580, 2150), HERE / "s_calc.jpg")
WARD = crop(DASH / "ward.png", (300, 1862, 2580, 2925), HERE / "s_ward.jpg")

# ================================================================== 1 TITLE
s = new_slide("title", None)
pulse(s, 0.6, 0.75, 12.15, 0.9, color=TEAL, width=2.25)
txt(s, 0.6, 2.0, 8, 0.35, "PJIP  ·  PATIENT JOURNEY INTELLIGENCE PLATFORM", size=14, bold=True, color=TEAL)
txt(s, 0.6, 2.45, 8.1, 2.1, "What the first hours in intensive care really tell us", size=44, bold=True,
    font=HEAD, name="Title")
txt(s, 0.6, 4.55, 8.1, 0.5, "A data science capstone on 11,888 real ICU stays", size=20, color=MUTED, italic=True)
txt(s, 0.6, 5.85, 8, 0.45, "Hafiza Nayab  &  [Partner name]", size=20, bold=True)
txt(s, 0.6, 6.3, 8, 0.4, "Data Science Capstone  ·  Graduation Day  ·  November 2026", size=14, color=MUTED)
for i, (n, l) in enumerate([("11,888", "real ICU stays, anonymised"),
                            ("0.844", "accuracy score (AUROC) on patients the model never saw"),
                            ("+0.19", "above the score ICUs use today")]):
    y = 2.05 + i * 1.45
    box(s, 9.25, y, 3.5, 1.25)
    txt(s, 9.5, y + 0.12, 3.1, 0.6, n, size=30, bold=True, font=HEAD, color=TEAL)
    txt(s, 9.5, y + 0.72, 3.1, 0.5, l, size=12.5, color=MUTED)
s.notes_slide.notes_text_frame.text = NOTES["title"]

# ================================================================== 2 MRS ROSE
s = new_slide("rose", "Meet Mrs. Rose, 70, admitted with pneumonia")
circle(s, 0.6, 1.8, 0.95, CORAL, "R", size=28)
txt(s, 1.75, 1.85, 6.5, 0.4, "Mrs. Rose  ·  70 years  ·  medical ICU", size=18, bold=True)
txt(s, 1.75, 2.27, 7.5, 0.4, "An invented patient, built from typical values in our data.", size=13, color=MUTED,
    italic=True)
line(s, 0.95, 3.55, 12.4, 3.55, color="CFC7B8", width=2.5)
moments = [("Arrival", GREEN, ["Awake (coma score 15)", "Heart rate 80", "Breathing 16 / min"]),
           ("A few hours later", YELLOW, ["Breathing 30 / min", "Fever 38.8 °C", "Heart rate 115"]),
           ("That evening", ORANGE, ["On a ventilator", "Sedated (coma score 10)", "Oxygen improving"]),
           ("Next morning", RED, ["Urine almost stops", "Kidney value BUN 55", "Still sedated"])]
for i, (t, c, rows) in enumerate(moments):
    x = 0.6 + i * 3.1
    txt(s, x, 2.95, 2.9, 0.35, t, size=15, bold=True, color=c, align=PP_ALIGN.CENTER)
    circle(s, x + 1.3, 3.4, 0.3, c, line="FFFFFF")
    box(s, x, 3.95, 2.9, 1.55)
    txt(s, x + 0.25, 4.1, 2.5, 1.3, rows, size=14.5, spacing=4)
box(s, 0.6, 5.85, 12.15, 0.95, fill=TEAL_L, line=None, radius=0.08)
txt(s, 0.9, 5.85, 11.6, 0.95,
    [[("A new number every few minutes. ", {"color": MUTED}),
      ("Which of them really tell us if she'll be okay?", {"bold": True, "color": TEAL})]],
    size=21, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================== 3 GOAL
s = new_slide("goal", "Why we built this, and who it helps")
box(s, 0.6, 1.85, 5.75, 4.95)
txt(s, 0.9, 2.05, 5.2, 0.3, "THE GOAL", size=12, bold=True, color=TEAL)
txt(s, 0.9, 2.4, 5.2, 0.6, "Test a belief that every early-warning system is built on:", size=16, color=MUTED)
txt(s, 0.9, 3.0, 5.2, 1.0, "“Watching a patient over time tells you more than one look.”", size=21,
    italic=True, font=HEAD, color=INK)
txt(s, 0.9, 4.05, 5.2, 0.6, "Then turn the answer into a tool a hospital can really use.", size=16, color=INK)
line(s, 0.9, 4.85, 6.05, 4.85, color=EDGE, width=1)
txt(s, 0.9, 5.0, 5.2, 0.3, "THE BUSINESS VALUE", size=12, bold=True, color=AMBER)
txt(s, 0.9, 5.35, 5.2, 1.4, "Hospitals already own this data, and have already paid for it. The value is in "
    "using it well: fewer surprises, better use of beds and staff.", size=15, color=INK)
txt(s, 6.75, 1.85, 6, 0.3, "WHO IT HELPS", size=12, bold=True, color=TEAL)
who = [("D", "Doctors & nurses", "an early warning, with the reasons behind it", TEAL),
       ("B", "Bed managers", "who is likely to stay more than a week", BLUE),
       ("H", "Hospital leaders", "plan staff, beds and budget ahead", AMBER),
       ("P", "Pharma & researchers", "evidence from data they already own, without a new trial", PURPLE)]
for i, (k, h, b, c) in enumerate(who):
    y = 2.25 + i * 1.15
    box(s, 6.75, y, 6.0, 1.0)
    circle(s, 6.95, y + 0.2, 0.6, c, k, size=16)
    txt(s, 7.8, y + 0.12, 4.8, 0.4, h, size=17, bold=True)
    txt(s, 7.8, y + 0.52, 4.8, 0.45, b, size=14, color=MUTED)

# ================================================================== 4 DATA
s = new_slide("data", "Our patients: 12,000 real ICU stays from Boston")
big = [("12,000", "ICU stays, anonymised (PhysioNet 2012)", TEAL), ("37", "vital signs and blood tests", BLUE),
       ("48 h", "of measurements per patient", AMBER), ("1 in 7", "died in hospital (14.2%)", CORAL)]
for i, (n, l, c) in enumerate(big):
    x = 0.6 + i * 3.08
    box(s, x, 1.85, 2.85, 1.45)
    txt(s, x + 0.25, 1.95, 2.5, 0.7, n, size=34, bold=True, font=HEAD, color=c)
    txt(s, x + 0.25, 2.7, 2.5, 0.55, l, size=13.5, color=MUTED)
txt(s, 0.6, 3.6, 6, 0.4, "Real data is messy", size=19, bold=True, font=HEAD)
issues = [("Typos", "a blood pH of 735 (normal is about 7.4)"),
          ("Impossible values", "a body temperature of −17.8 °C"),
          ("Irregular", "every patient measured on their own schedule"),
          ("Telling gaps", "doctors order more tests when they're worried")]
for i, (h, b) in enumerate(issues):
    y = 4.15 + i * 0.62
    circle(s, 0.6, y + 0.08, 0.22, CORAL)
    txt(s, 1.0, y, 5.7, 0.5, [[(h + ":  ", {"bold": True}), (b, {"color": MUTED})]], size=15.5)
txt(s, 7.2, 3.6, 5.6, 0.4, "From 12,000 stays to our study group", size=19, bold=True, font=HEAD)
fun = [("All ICU stays", "12,000", 5.55, SOFT), ("Adults (18 or older)", "11,981", 5.0, BLUE),
       ("Measured in the first 6 hours", "11,888", 4.45, TEAL)]
for i, (l, n, w, c) in enumerate(fun):
    y = 4.15 + i * 0.52
    x = 7.2 + (5.55 - w) / 2
    box(s, x, y, w, 0.42, fill=CARD, line=c, radius=0.4)
    txt(s, x, y, w, 0.42, [[(l + "   ", {}), (n, {"bold": True, "color": c})]], size=13.5, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE)
box(s, 7.2, 5.85, 2.65, 0.95, fill=GREY_L, line=None)
txt(s, 7.2, 5.92, 2.65, 0.85, [[("7,921", {"bold": True, "size": 20})], [("to learn from", {"color": MUTED})]],
    size=13, align=PP_ALIGN.CENTER)
box(s, 10.1, 5.85, 2.65, 0.95, fill=STICKY, line=STICKY_EDGE)
txt(s, 10.1, 5.92, 2.65, 0.85, [[("3,967", {"bold": True, "size": 20, "color": AMBER})],
                                [("sealed until the very end", {"color": "5B4A12"})]], size=13,
    align=PP_ALIGN.CENTER)

# ================================================================== 5 PROBLEM
s = new_slide("problem", "The question almost nobody separates")
txt(s, 0.6, 1.9, 5.9, 2.4,
    [[("Most studies compare a model built ", {}), ("at admission", {"bold": True, "color": SOFT}),
      (" with one built ", {}), ("after 24 hours", {"bold": True, "color": TEAL}),
      (". The 24-hour model wins, and the credit goes to the trend.", {})],
     [("But the 24-hour model also simply has ", {}), ("newer numbers", {"bold": True, "color": BLUE}), (".", {})],
     [("Two effects end up mixed in one number. ", {}), ("We pulled them apart.", {"bold": True})]],
    size=18, spacing=12)
box(s, 0.6, 4.6, 5.9, 2.2, fill=CARD)
txt(s, 0.9, 4.78, 5.3, 0.3, "THINK OF THE WEATHER", size=12, bold=True, color=AMBER)
txt(s, 0.9, 5.15, 5.3, 1.6, "To guess whether it rains tomorrow, today's reading beats last Monday's. "
    "Not because you studied the trend. Just because it's fresh.", size=17, italic=True, font=HEAD)
box(s, 6.85, 1.9, 5.9, 3.55)
txt(s, 7.15, 2.05, 5.3, 0.35, "How well each model predicts death (AUROC)", size=14, color=MUTED)
base, scale = 0.70, 4.2 / 0.16
for i, (lab_, v, c) in enumerate([("At admission", 0.770, SOFT), ("After 24 hours", 0.844, TEAL)]):
    y = 2.55 + i * 0.95
    txt(s, 7.15, y, 3, 0.3, lab_, size=14, bold=True)
    box(s, 7.15, y + 0.33, (v - base) * scale, 0.45, fill=c, line=None, radius=0.2)
    txt(s, 7.25 + (v - base) * scale, y + 0.33, 1, 0.45, f"{v:.3f}", size=16, bold=True,
        anchor=MSO_ANCHOR.MIDDLE)
txt(s, 7.15, 4.45, 5.3, 0.35, "+0.074. But where does it come from?", size=15, bold=True, color=AMBER)
box(s, 7.15, 4.85, 2.55, 0.5, fill=BLUE_L, line=BLUE)
txt(s, 7.15, 4.85, 2.55, 0.5, "fresher numbers  ?", size=15, bold=True, color=BLUE, align=PP_ALIGN.CENTER,
    anchor=MSO_ANCHOR.MIDDLE)
box(s, 9.9, 4.85, 2.55, 0.5, fill=TEAL_L, line=TEAL)
txt(s, 9.9, 4.85, 2.55, 0.5, "the trend  ?", size=15, bold=True, color=TEAL, align=PP_ALIGN.CENTER,
    anchor=MSO_ANCHOR.MIDDLE)
plain(s, 6.85, 5.65, 5.9, 1.15, "AUROC: how often the model ranks a patient who died above one who survived. "
      "0.5 is a coin flip, 1.0 is perfect.", size=13.5)

# ================================================================== 6 HYPOTHESIS
s = new_slide("hypothesis", "We wrote the rules down before seeing any results")
box(s, 0.6, 1.85, 5.75, 1.9)
txt(s, 0.9, 2.0, 5.2, 0.3, "OUR STARTING ASSUMPTION  ·  null hypothesis (H0)", size=12, bold=True, color=SOFT)
txt(s, 0.9, 2.4, 5.2, 1.3, "Once we know the admission data and the latest values, the trend adds nothing.",
    size=18, font=HEAD)
box(s, 0.6, 3.95, 5.75, 1.9, line=TEAL, lw=1.5)
txt(s, 0.9, 4.1, 5.2, 0.3, "WHAT WOULD PROVE IT WRONG  ·  alternative (H1)", size=12, bold=True, color=TEAL)
txt(s, 0.9, 4.5, 5.2, 1.3, "The trend adds information that is real, and big enough to matter.", size=18,
    font=HEAD)
sticky(s, 0.85, 6.1, 5.0, 0.62, "Like agreeing the rules of a match before kick-off.", rot=-1.5)
txt(s, 6.75, 1.85, 6, 0.4, "The trend only wins if all four hold", size=19, bold=True, font=HEAD)
rules = [("It's real, not luck", "95% confidence interval of the gain excludes zero"),
         ("It's big enough to matter", "AUROC gain of at least 0.01"),
         ("Accuracy doesn't get worse", "Brier score"),
         ("Probabilities stay honest", "calibration: when it says 30%, about 30% happen")]
for i, (r, tech) in enumerate(rules):
    y = 2.45 + i * 1.07
    box(s, 6.75, y, 6.0, 0.92)
    circle(s, 6.95, y + 0.19, 0.55, TEAL, str(i + 1), size=16)
    txt(s, 7.7, y + 0.1, 4.9, 0.4, r, size=17, bold=True)
    txt(s, 7.7, y + 0.5, 4.9, 0.38, tech, size=13, color=MUTED, italic=True)

# ================================================================== 7 DESIGN
s = new_slide("design", "Three models, built like a staircase")
stairs = [("M1", "What we know at arrival", "age, sex, ICU type, first value of each measurement", "45", SOFT,
           GREY_L),
          ("M2", "+ the latest values", "the most recent value of every measurement", "119", BLUE, BLUE_L),
          ("M3", "+ the whole trend", "up or down, how fast, how jumpy, how low it got", "556", TEAL, TEAL_L)]
for i, (m, h, b, n, c, fill) in enumerate(stairs):
    x = 0.6 + i * 4.12
    top = 4.15 - i * 1.0
    box(s, x, top, 3.9, 5.75 - top, fill=fill, line=c, lw=1.5, radius=0.04)
    circle(s, x + 0.2, top + 0.2, 0.62, c, m, size=16)
    txt(s, x + 1.0, top + 0.17, 2.75, 0.4, h, size=17, bold=True)
    txt(s, x + 1.0, top + 0.58, 2.75, 0.7, b, size=13, color=MUTED)
    txt(s, x + 0.2, 5.75 - 0.62, 3.5, 0.5, [[(n, {"bold": True, "size": 22, "color": c, "font": HEAD}),
                                             ("  features", {"color": MUTED})]], size=13)
plain(s, 0.6, 1.85, 3.9, 1.95, "A feature is one piece of information the model sees, like 'latest heart "
      "rate' or 'how fast blood pressure is falling'.", size=13.5)
for i, (k, v, c, fill) in enumerate([("M2 − M1", "the value of fresh numbers", BLUE, BLUE_L),
                                     ("M3 − M2", "the value of the trend", TEAL, TEAL_L)]):
    x = 0.6 + i * 3.15
    box(s, x, 5.95, 2.95, 0.85, fill=fill, line=c)
    txt(s, x + 0.2, 6.0, 2.6, 0.4, k, size=17, bold=True, color=c)
    txt(s, x + 0.2, 6.38, 2.6, 0.35, v, size=13.5)
box(s, 6.9, 5.95, 5.85, 0.85)
txt(s, 7.15, 5.95, 5.4, 0.85, [[("Predictions at ", {}), ("6, 12 and 24 hours", {"bold": True, "color": AMBER}),
                               (", each using only the data recorded up to that hour.", {})]], size=15,
    anchor=MSO_ANCHOR.MIDDLE)

# ================================================================== 8 EDA
s = new_slide("eda", "Before any model, we simply looked at the data")
HOURS = [str(h) for h in range(1, 24, 2)]
GCS_S = [14, 11, 11, 11, 11, 13, 13, 14, 14, 14, 14, 14]
GCS_D = [11, 9, 9, 8, 9, 9, 9, 9, 9, 9, 9, 8]
BUN_S = [19, 18, 18, 18, 18, 19, 19, 18, 17, 18, 20, 19]
BUN_D = [28, 29.5, 28, 29, 28.5, 29, 30, 27, 29, 32, 32, 28]
for j, (ttl, sv, dv, lo, hi, stp, cap) in enumerate([
        ("Alertness (coma score, 15 = fully awake)", GCS_S, GCS_D, 6, 16, 2,
         "Survivors dip under sedation, then recover. The others stay low. A real trend."),
        ("Kidney value (BUN, mg/dL)", BUN_S, BUN_D, 10, 35, 5,
         "The lines never change shape. The gap is there from hour one. Most measurements looked like this.")]):
    x = 0.6 + j * 4.75
    box(s, x, 1.85, 4.55, 4.95)
    cd = CategoryChartData()
    cd.categories = HOURS
    cd.add_series("Survived", sv)
    cd.add_series("Died", dv)
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x + 0.1), Inches(1.95), Inches(4.35),
                            Inches(3.6), cd)
    ch = gf.chart
    style_chart(ch, legend=True, size=11)
    chart_title(ch, ttl, 13)
    axis(ch, lo, hi, stp, "0")
    color_series(ch.plots[0].series[0], BLUE, line_=True, msize=5)
    color_series(ch.plots[0].series[1], CORAL, line_=True, msize=5)
    ch.category_axis.has_title = True
    ch.category_axis.axis_title.text_frame.text = "hours since ICU admission"
    at = ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0]
    at.font.size = Pt(10)
    at.font.bold = False
    at.font.color.rgb = rgb(MUTED)
    txt(s, x + 0.25, 5.65, 4.05, 1.1, cap, size=13.5, color=INK)
for i, (n, l, c) in enumerate([("74 vs 66", "median age: died vs survived", CORAL),
                               ("18.5% vs 9.7%", "death rate when a lactate test was ordered vs not", AMBER)]):
    y = 1.85 + i * 1.75
    box(s, 10.1, y, 2.65, 1.55)
    txt(s, 10.3, y + 0.12, 2.3, 0.5, n, size=22, bold=True, font=HEAD, color=c)
    txt(s, 10.3, y + 0.68, 2.3, 0.8, l, size=13, color=MUTED)
sticky(s, 10.2, 5.55, 2.5, 1.0, "The doctor's worry is information too.", rot=2.0)

# ================================================================== 9 MODELS
s = new_slide("models", "We started simple and made each model earn its place")
cats = ["Coin flip", "SAPS-I (today's ICU score)", "Age, sex, ICU type only", "First measurements (M1)",
        "Everything, simple model, untuned", "Everything, simple model, tuned", "Everything, gradient boosting"]
vals = [0.50, 0.66, 0.69, 0.76, 0.79, 0.825, 0.841]
cd = CategoryChartData()
cd.categories = list(reversed(cats))
cd.add_series("AUROC", list(reversed(vals)))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.85), Inches(7.4), Inches(4.65), cd)
ch = gf.chart
style_chart(ch, legend=False, size=13)
ch.has_title = False
axis(ch, 0.4, 0.9, 0.1, "0.0")
ch.plots[0].gap_width = 45
ser = ch.plots[0].series[0]
for i, c in enumerate(reversed([SOFT, CORAL, SOFT, BLUE, ORANGE, PURPLE, TEAL])):
    ser.points[i].format.fill.solid()
    ser.points[i].format.fill.fore_color.rgb = rgb(c)
labels(ser, fmt="0.000", pos=XL_LABEL_POSITION.OUTSIDE_END, size=13)
txt(s, 0.6, 6.55, 7.4, 0.3, "Cross-validated AUROC at 24 hours, training patients only", size=12, color=MUTED,
    italic=True)
box(s, 8.3, 1.85, 4.45, 2.15, line=TEAL, lw=1.5)
txt(s, 8.55, 2.0, 4.0, 0.4, "Winner: gradient boosting", size=17, bold=True, color=TEAL)
txt(s, 8.55, 2.42, 4.0, 1.55, "Many small decision trees, each fixing the last one's mistakes. It copes with "
    "missing values and with risks that rise at both ends, like a heart rate too low or too high.", size=13.5,
    color=INK)
box(s, 8.3, 4.15, 4.45, 1.6)
txt(s, 8.55, 4.3, 4.0, 0.4, "Dropped: the untuned simple model", size=17, bold=True, color=ORANGE)
txt(s, 8.55, 4.72, 4.0, 1.0, "Logistic regression with 556 features was far too sure of itself. Tuning fixed "
    "it, but it still came second.", size=13.5, color=INK)
sticky(s, 8.5, 5.98, 4.1, 0.68, "Lesson learned: more features can make a simple model overconfident.",
       rot=-1.5, size=13)

# ================================================================== 10 RIGOR
s = new_slide("rigor", "How we kept ourselves honest")
tiles = [("A sealed envelope", "3,967 test patients, opened exactly once", "locked test set", AMBER),
         ("Rules before results", "the plan was frozen and dated before training", "pre-registration", TEAL),
         ("No peeking into the future", "an automatic test proves no model sees data after its hour",
          "leakage test", CORAL),
         ("Fair comparisons", "every model tested on exactly the same splits", "paired 5 × 3 cross-validation",
          BLUE),
         ("Every model at its best", "24 models, each tuned on its own", "nested hyperparameter search", PURPLE),
         ("Anyone can repeat it", "48 automatic tests, one command rebuilds everything", "reproducible pipeline",
          GREEN)]
for i, (h, b, tech, c) in enumerate(tiles):
    col, row = i % 3, i // 3
    x = 0.6 + col * 4.1
    y = 1.9 + row * 2.5
    box(s, x, y, 3.85, 2.25)
    circle(s, x + 0.28, y + 0.28, 0.52, c, str(i + 1), size=15)
    txt(s, x + 0.95, y + 0.3, 2.8, 0.5, h, size=17, bold=True)
    txt(s, x + 0.28, y + 0.98, 3.3, 0.8, b, size=14.5, color=INK)
    txt(s, x + 0.28, y + 1.78, 3.3, 0.35, tech, size=12, color=MUTED, italic=True)

# ================================================================== 11 TEST
s = new_slide("test", "Opening the sealed envelope")
cd = CategoryChartData()
cd.categories = ["6 hours", "12 hours", "24 hours"]
cd.add_series("M1 · at arrival", (0.770, 0.770, 0.770))
cd.add_series("M2 · + fresh numbers", (0.793, 0.819, 0.836))
cd.add_series("M3 · + the trend", (0.800, 0.831, 0.844))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.85), Inches(7.6), Inches(4.6), cd)
ch = gf.chart
style_chart(ch, legend=True, size=13)
axis(ch, 0.70, 0.87, 0.05, "0.00")
ch.plots[0].gap_width = 60
ch.plots[0].overlap = -8
for ser, c in zip(ch.plots[0].series, [SOFT, BLUE, TEAL]):
    color_series(ser, c)
    labels(ser, fmt="0.000", pos=XL_LABEL_POSITION.OUTSIDE_END, size=11)
txt(s, 0.6, 6.5, 7.6, 0.3, "AUROC for death in hospital, on 3,967 patients the models had never seen", size=12,
    color=MUTED, italic=True)
box(s, 8.5, 1.85, 4.25, 2.4, line=TEAL, lw=1.5)
txt(s, 8.8, 2.0, 3.8, 0.3, "OUR BEST MODEL, 24 HOURS", size=12, bold=True, color=TEAL)
txt(s, 8.8, 2.3, 3.8, 0.9, "0.844", size=50, bold=True, color=TEAL, font=HEAD)
txt(s, 8.8, 3.25, 3.8, 0.95, "Picks the right patient 84 times out of 100. Likely range: 0.828 to 0.860.",
    size=13.5)
box(s, 8.5, 4.45, 4.25, 2.35, line=CORAL, lw=1.5)
txt(s, 8.8, 4.6, 3.8, 0.3, "COMPARED WITH SAPS-I", size=12, bold=True, color=CORAL)
txt(s, 8.8, 4.9, 3.8, 0.9, "+0.19", size=50, bold=True, color=CORAL, font=HEAD)
txt(s, 8.8, 5.85, 3.8, 0.9, "SAPS-I, the score ICUs use, reaches 0.657. The gap is far from zero: not luck.",
    size=13.5)

# ================================================================== 12 REVEAL
s = new_slide("reveal", "89% of the gain comes from fresh numbers, not the trend")
txt(s, 0.6, 1.8, 12, 0.35, "Where the +0.074 gain from admission to 24 hours comes from (test set)", size=15,
    color=MUTED)
W_ = 12.15
box(s, 0.6, 2.25, W_ * 0.892, 0.8, fill=BLUE, line=None, radius=0.12)
txt(s, 0.85, 2.25, 9, 0.8, [[("89%  ", {"bold": True, "size": 26}),
                             ("fresher numbers (M2 − M1, +0.066)", {"size": 17})]], color="FFFFFF",
    anchor=MSO_ANCHOR.MIDDLE)
box(s, 0.6 + W_ * 0.892 + 0.05, 2.25, W_ * 0.108 - 0.05, 0.8, fill=TEAL, line=None, radius=0.12)
txt(s, 0.6 + W_ * 0.892 + 0.05, 2.25, W_ * 0.108 - 0.05, 0.8, "11%", size=18, bold=True, color="FFFFFF",
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
txt(s, 8.3, 3.1, 4.45, 0.3, "the trend (M3 − M2, +0.008)", size=13, color=TEAL, bold=True, align=PP_ALIGN.RIGHT)
cd = CategoryChartData()
cd.categories = ["6 hours", "12 hours", "24 hours"]
cd.add_series("Fresh numbers (M2 − M1)", (0.024, 0.049, 0.066))
cd.add_series("The trend (M3 − M2)", (0.006, 0.013, 0.008))
cd.add_series("Smallest gain that matters", (0.01, 0.01, 0.01))
box(s, 0.6, 3.55, 6.9, 3.3)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.7), Inches(3.6), Inches(6.7), Inches(3.2), cd)
ch = gf.chart
style_chart(ch, legend=True, size=12)
axis(ch, 0, 0.08, 0.02, "0.00")
sers = ch.plots[0].series
color_series(sers[0], BLUE, line_=True)
color_series(sers[1], TEAL, line_=True)
color_series(sers[2], CORAL, line_=True, width=1.5, dash=MSO_LINE_DASH_STYLE.DASH, marker=False)
labels(sers[0], fmt="+0.000", pos=XL_LABEL_POSITION.ABOVE, size=11, color=BLUE)
labels(sers[1], fmt="+0.000", pos=XL_LABEL_POSITION.ABOVE, size=11, color=TEAL)
txt(s, 7.85, 3.55, 4.9, 0.4, "Did the trend pass our four rules?", size=17, bold=True, font=HEAD)
verd = [("6 h", "+0.006", "might be zero, and too small"), ("12 h", "+0.013", "real, but probabilities less honest"),
        ("24 h", "+0.008", "real, but too small")]
for i, (t, g, why) in enumerate(verd):
    y = 4.05 + i * 0.72
    box(s, 7.85, y, 4.9, 0.62)
    txt(s, 8.05, y, 0.7, 0.62, t, size=15, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 8.75, y, 1.0, 0.62, g, size=15, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 9.75, y, 2.3, 0.62, why, size=12.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    circle(s, 12.15, y + 0.11, 0.4, CORAL, "No", size=10)
sticky(s, 7.95, 6.3, 4.7, 0.55, "For a hospital: keep the latest values up to date.", rot=-1.2, size=13.5)

# ================================================================== 13 TIMELINE
s = new_slide("timeline", "The longer we watch, the better we predict")
cd = CategoryChartData()
cd.categories = ["2 h", "6 h", "12 h", "24 h", "48 h"]
series = [("Death in hospital", (0.761, 0.800, 0.831, 0.844, 0.882), TEAL),
          ("Death within 7 days", (0.729, 0.779, 0.811, 0.835, 0.877), CORAL),
          ("ICU stay > 17 days", (0.73, 0.75, 0.78, 0.79, 0.81), AMBER),
          ("ICU stay > 7 days", (0.694, 0.729, 0.744, 0.758, 0.80), BLUE)]
for n, v, _ in series:
    cd.add_series(n, v)
box(s, 0.6, 1.85, 7.6, 4.95)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.7), Inches(1.95), Inches(7.4), Inches(4.75), cd)
ch = gf.chart
style_chart(ch, legend=True, size=12)
axis(ch, 0.65, 0.90, 0.05, "0.00")
for ser, (_, _, c) in zip(ch.plots[0].series, series):
    color_series(ser, c, line_=True)
point_label(ch.plots[0].series[0], 1, "0.80")
point_label(ch.plots[0].series[0], 4, "0.88")
pts = [("Why we did it", TEAL, "A hospital needs to know when a prediction can be trusted. We re-ran "
        "everything at 5 checkpoints for 4 questions."),
       ("6 hours: a useful warning", CORAL, "Death in hospital already reaches 0.80 after 6 hours, within the "
        "first shift."),
       ("Length of stay is harder", AMBER, "Leaving the ICU also depends on free beds, paperwork and "
        "weekends, not only on the patient.")]
for i, (h, c, b) in enumerate(pts):
    y = 1.85 + i * 1.7
    box(s, 8.5, y, 4.25, 1.55)
    txt(s, 8.75, y + 0.12, 3.8, 0.4, h, size=16, bold=True, color=c)
    txt(s, 8.75, y + 0.52, 3.8, 1.0, b, size=13.5)

# ================================================================== 14 REMOVAL
s = new_slide("removal", "We took away the strongest clues, one by one")
steps_ = ["All", "−GCS", "−BUN", "−Age", "−Resp", "−Urine", "−Creat", "−FiO2", "−Vent", "−Temp", "−PaCO2"]
aur = [0.841, 0.818, 0.817, 0.801, 0.796, 0.790, 0.789, 0.784, 0.778, 0.773, 0.771]
cd = CategoryChartData()
cd.categories = steps_
cd.add_series("Our model after each removal", aur)
cd.add_series("SAPS-I, today's ICU score", [0.657] * 11)
box(s, 0.6, 1.85, 7.9, 4.95)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.7), Inches(1.95), Inches(7.7), Inches(4.4), cd)
ch = gf.chart
style_chart(ch, legend=True, size=12)
axis(ch, 0.60, 0.86, 0.05, "0.00")
s0, s1 = ch.plots[0].series
color_series(s0, TEAL, line_=True)
color_series(s1, CORAL, line_=True, width=1.75, dash=MSO_LINE_DASH_STYLE.DASH, marker=False)
for i in (0, 1, 3, 10):
    point_label(s0, i, f"{aur[i]:.3f}")
txt(s, 0.85, 6.35, 7.5, 0.4, "Cumulative: each point removes one more variable, then the model learns again.",
    size=12, color=MUTED, italic=True)
pts = [("Alertness is unique", TEAL, "Removing the coma score (GCS) costs the most. Nothing replaces it."),
       ("The rest overlap", BLUE, "Remove BUN: almost no loss. Creatinine and urine tell the same kidney story."),
       ("Ten gone: still 0.771", CORAL, "Still far above the ICU score. Robust, not fragile."),
       ("So 7 numbers are enough", AMBER, "Seven up-to-date values reach about 0.82. Hence a 7-number "
        "calculator.")]
for i, (h, c, b) in enumerate(pts):
    y = 1.85 + i * 1.27
    box(s, 8.8, y, 3.95, 1.14)
    txt(s, 9.0, y + 0.08, 3.6, 0.35, h, size=15, bold=True, color=c)
    txt(s, 9.0, y + 0.43, 3.6, 0.7, b, size=12.5)

# ================================================================== 15 OUTCOMES
s = new_slide("outcomes", "Four answers for every patient, across every group")
outs = [("Death in hospital", "0.844", "0.88", TEAL), ("Death within 7 days", "0.835", "0.88", CORAL),
        ("ICU stay > 17 days", "0.786", "0.81", AMBER), ("ICU stay > 7 days", "0.758", "0.80", BLUE)]
for i, (h, a24, a48, c) in enumerate(outs):
    x = 0.6 + i * 3.08
    box(s, x, 1.85, 2.85, 2.45, line=c, lw=1.5)
    txt(s, x + 0.25, 2.0, 2.4, 0.4, h, size=15, bold=True)
    txt(s, x + 0.25, 2.42, 2.4, 0.8, a24, size=38, bold=True, font=HEAD, color=c)
    txt(s, x + 0.25, 3.25, 2.4, 0.3, "AUROC after 24 hours", size=12, color=MUTED)
    txt(s, x + 0.25, 3.65, 2.4, 0.4, [[("→ " + a48, {"bold": True}), ("  after 48 hours", {"color": MUTED})]],
        size=14)
cd = CategoryChartData()
cd.categories = ["Men", "Women", "Under 65", "65–79", "80+", "Surgical ICU", "Coronary care", "Medical ICU"]
cd.add_series("AUROC (24 h)", (0.844, 0.842, 0.856, 0.824, 0.817, 0.850, 0.824, 0.795))
box(s, 0.6, 4.5, 8.4, 2.35)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.7), Inches(4.55), Inches(8.2), Inches(2.25), cd)
ch = gf.chart
style_chart(ch, legend=False, size=11)
axis(ch, 0.70, 0.90, 0.1, "0.0")
ch.plots[0].gap_width = 70
ser = ch.plots[0].series[0]
for i, c in enumerate([TEAL, TEAL, BLUE, BLUE, BLUE, PURPLE, PURPLE, ORANGE]):
    ser.points[i].format.fill.solid()
    ser.points[i].format.fill.fore_color.rgb = rgb(c)
labels(ser, fmt="0.000", pos=XL_LABEL_POSITION.OUTSIDE_END, size=11)
box(s, 9.25, 4.5, 3.5, 2.35)
txt(s, 9.45, 4.65, 3.15, 2.1,
    [[("Fair by sex: ", {"bold": True}), ("0.844 vs 0.842.", {"color": MUTED})],
     [("Honest gap: ", {"bold": True, "color": ORANGE}),
      ("patients over 80 and the medical ICU are harder to predict. We show it, not hide it.",
       {"color": MUTED})]], size=13.5, spacing=8)

# ================================================================== 16 DASHBOARD
s = new_slide("dashboard", "From research to a tool anyone can use")
pages = [("Overview", "the question, the answer, the evidence"),
         ("Risk calculator", "4 risks for one patient from 7 values"),
         ("Ward view", "every patient as a colour-coded bed"),
         ("Prediction timeline", "how accuracy grows from 2 to 48 h"),
         ("Key drivers", "what drives risk, and the removal test"),
         ("Model evidence", "the rules, calibration, usefulness"),
         ("Trajectories", "any measurement over 48 h, by outcome"),
         ("Subgroups", "fairness by sex, age and ICU type"),
         ("Data & method", "cohort, safeguards, limitations")]
hl = {1, 2}
for i, (h, b) in enumerate(pages):
    col, row = i % 3, i // 3
    x = 0.6 + col * 2.75
    y = 1.85 + row * 1.65
    on = i in hl
    box(s, x, y, 2.55, 1.45, fill=TEAL_L if on else CARD, line=TEAL if on else EDGE, lw=1.5 if on else 1)
    circle(s, x + 0.2, y + 0.2, 0.42, TEAL if on else "C9C2B4", str(i + 1), size=13)
    txt(s, x + 0.75, y + 0.22, 1.75, 0.4, h, size=14, bold=True)
    txt(s, x + 0.2, y + 0.75, 2.2, 0.62, b, size=12, color=MUTED)
box(s, 8.95, 1.85, 3.8, 4.75, line=TEAL, lw=1.5)
circle(s, 9.25, 2.15, 0.3, RED)
txt(s, 9.7, 2.1, 2.9, 0.4, "LIVE DEMO", size=18, bold=True)
txt(s, 9.25, 2.75, 3.3, 2.5,
    [[("Built for a hospital manager, ", {"bold": True}), ("not a data scientist.", {"color": MUTED})],
     [("Every risk shows ", {"color": MUTED}), ("its reasons", {"bold": True, "color": TEAL}),
      (" and ", {"color": MUTED}), ("the model's accuracy", {"bold": True, "color": TEAL}),
      (" next to it.", {"color": MUTED})],
     [("Runs on this laptop, ", {"color": MUTED}), ("no internet needed.", {"bold": True})]],
    size=15, spacing=12)
txt(s, 9.25, 5.3, 3.3, 0.3, "DEMO PATH", size=12, bold=True, color=AMBER)
txt(s, 9.25, 5.65, 3.3, 0.8, "Calculator  →  Ward view  →  Reveal outcomes  →  Drivers", size=14)

# ================================================================== 17 MRS ROSE'S DAY
s = new_slide("calculator", "Mrs. Rose's day, seen through the calculator")
cd = CategoryChartData()
cd.categories = ["Arrival", "Breathing worse", "Ventilator", "Kidneys slow", "Less responsive", "Recovery"]
cd.add_series("Mrs. Rose: risk of dying in hospital", (0.02, 0.18, 0.26, 0.36, 0.68, 0.06))
cd.add_series("Average ICU patient (14%)", (0.14,) * 6)
box(s, 0.6, 1.85, 7.9, 4.95)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.7), Inches(1.95), Inches(7.7), Inches(4.75), cd)
ch = gf.chart
style_chart(ch, legend=True, size=12)
axis(ch, 0, 0.8, 0.2, "0%")
r0, r1 = ch.plots[0].series
color_series(r0, INK, line_=True, width=2.25, msize=13)
color_series(r1, SOFT, line_=True, width=1.5, dash=MSO_LINE_DASH_STYLE.DASH, marker=False)
for i, c in enumerate([GREEN, YELLOW, ORANGE, ORANGE, RED, GREEN]):
    pt = r0.points[i]
    pt.marker.style = XL_MARKER_STYLE.CIRCLE
    pt.marker.size = 14
    pt.marker.format.fill.solid()
    pt.marker.format.fill.fore_color.rgb = rgb(c)
    pt.marker.format.line.color.rgb = rgb("FFFFFF")
    point_label(r0, i, f"{[2, 18, 26, 36, 68, 6][i]}%", pos=XL_LABEL_POSITION.ABOVE if i != 5 else XL_LABEL_POSITION.RIGHT, size=13,
                color=c if c not in (YELLOW,) else AMBER)
fit_picture(s, CALC, 8.8, 1.85, 3.95, 2.4)
txt(s, 8.8, 4.4, 3.95, 1.3, "The same 7 bedside values a nurse would enter. Every change updates four risks "
    "and the reasons behind them.", size=13.5)
sticky(s, 8.95, 5.85, 3.7, 0.8, "Same patient. Her numbers changed, and so did her risk.", rot=1.5, size=13.5)

# ================================================================== 18 WARD
s = new_slide("ward", "Of 100 red patients, 49 died. Of 100 green, only 4")
fit_picture(s, WARD, 0.6, 1.85, 6.4, 3.05)
txt(s, 0.6, 5.1, 6.4, 1.8,
    [[("3,967 patients from the sealed envelope, ", {"bold": True}),
      ("each tile one bed, coloured by risk at 24 hours. Then we checked who really died.", {"color": MUTED})],
     [("How to read the grids: ", {"bold": True}), ("each grid is 100 patients of one colour. ", {"color": MUTED}),
      ("Coloured dot = died", {"bold": True}), (", grey dot = survived.", {"color": MUTED})],
     [("Red is a warning, not a verdict: ", {"bold": True, "color": CORAL}),
      ("51 of every 100 red patients went home.", {"color": MUTED})]], size=14, spacing=8)
bands = [("GREEN", "low risk", 2268, 4, GREEN), ("YELLOW", "average risk", 831, 16, YELLOW),
         ("ORANGE", "elevated risk", 605, 37, ORANGE), ("RED", "high risk", 263, 49, RED)]
CW, CH_, GAP = 2.6, 2.4, 0.25
for i, (nm, lvl, n, died, c) in enumerate(bands):
    x = 7.3 + (i % 2) * (CW + GAP)
    y = 1.85 + (i // 2) * (CH_ + 0.15)
    box(s, x, y, CW, CH_, line=c, lw=1.5, name=f"Card {nm}")
    circle(s, x + 0.18, y + 0.2, 0.2, c)
    txt(s, x + 0.48, y + 0.13, 2.0, 0.3, nm, size=14, bold=True, color=c if c != YELLOW else AMBER)
    txt(s, x + 0.48, y + 0.42, 2.0, 0.3, f"{lvl} · {n:,} patients", size=11, color=MUTED)
    gx, gy, pitch, d = x + 0.18, y + 0.88, 0.132, 0.1
    for k in range(100):
        dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(gx + (k % 10) * pitch), Inches(gy + (k // 10) * pitch),
                                 Inches(d), Inches(d))
        dot.fill.solid()
        dot.fill.fore_color.rgb = rgb(c if k < died else "DCD6CB")
        dot.line.fill.background()
        dot.shadow.inherit = False
    txt(s, x + 1.6, y + 0.85, 0.95, 0.6, str(died), size=34, bold=True, color=c if c != YELLOW else AMBER,
        font=HEAD)
    txt(s, x + 1.6, y + 1.45, 0.95, 0.3, "of 100 died", size=12, bold=True)
    txt(s, x + 1.6, y + 1.8, 0.95, 0.3, f"{100 - died} survived", size=11, color=MUTED)

# ================================================================== 19 BIG PICTURE
s = new_slide("bigpicture", "Old data, new value: one method, many industries")
flow = [("Records you already have", "data hospitals own and rarely reuse", SOFT),
        ("Clean and check them", "validated, leak-proof, repeatable", BLUE),
        ("Test ideas honestly", "rules first, test once, explain", TEAL),
        ("Make decisions", "clinical, operational, strategic", AMBER)]
for i, (h, b, c) in enumerate(flow):
    x = 0.6 + i * 3.1
    box(s, x, 1.85, 2.75, 1.3, line=c, lw=1.5)
    txt(s, x + 0.2, 1.95, 2.4, 0.4, h, size=15.5, bold=True, color=c if c != SOFT else MUTED)
    txt(s, x + 0.2, 2.4, 2.4, 0.7, b, size=12.5, color=MUTED)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.8), Inches(2.34), Inches(0.26), Inches(0.32))
        a.fill.solid()
        a.fill.fore_color.rgb = rgb("C9C2B4")
        a.line.fill.background()
uses = [("Hospitals", "plan beds and staff from predicted long stays; discharge planning", TEAL),
        ("Pharma", "find the right patients for trials using data that already exists", PURPLE),
        ("Researchers", "a reusable, rules-first template for honest evidence", BLUE),
        ("Public health", "see ICU pressure coming across a region", AMBER),
        ("Insurers", "anticipate length of stay and cost", CORAL)]
for i, (h, b, c) in enumerate(uses):
    x = 0.6 + i * 2.46
    box(s, x, 3.45, 2.3, 2.55)
    circle(s, x + 0.2, 3.65, 0.42, c, h[0], size=13)
    txt(s, x + 0.2, 4.2, 1.95, 0.4, h, size=15.5, bold=True)
    txt(s, x + 0.2, 4.62, 1.95, 1.35, b, size=13, color=MUTED)
box(s, 0.6, 6.2, 12.15, 0.65, fill=TEAL_L, line=None)
txt(s, 0.85, 6.2, 11.7, 0.65,
    [[("The ICU was our test case. ", {"bold": True, "color": TEAL}),
      ("The method works on any health data with a time stamp: wards, emergency rooms, cancer care, chronic "
       "care.", {})]], size=15, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================== 20 CONCLUSION
s = new_slide("conclusion", "What we take home")
ach = [("0.844", "Our model beats the score ICUs use (0.657) on patients it had never seen.", TEAL),
       ("89%", "of the early gain comes from fresh numbers, not from the trend.", BLUE),
       ("7", "up-to-date measurements are enough, even after removing the top 10 clues.", AMBER),
       ("12×", "more deaths in red beds than in green: colours that match reality.", CORAL)]
for i, (n, b, c) in enumerate(ach):
    y = 1.85 + i * 1.02
    box(s, 0.6, y, 12.15, 0.88)
    txt(s, 0.9, y, 1.9, 0.88, n, size=32, bold=True, color=c, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 2.9, y, 9.6, 0.88, b, size=18, anchor=MSO_ANCHOR.MIDDLE)
box(s, 0.6, 6.0, 12.15, 0.85, fill=TEAL, line=None, radius=0.1)
txt(s, 0.6, 6.0, 12.15, 0.85, "Fresh numbers beat fancy trends. And now we can prove it.", size=24, bold=True,
    italic=True, font=HEAD, color="FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================== 21 LIMITATIONS
s = new_slide("limits", "What this doesn't prove yet")
lims = [("Only patients who stayed 2+ days", "early deaths and early discharges are missing"),
        ("One hospital system, some years ago", "practice has changed since then"),
        ("Connections, not causes", "we don't know which treatments patients got"),
        ("Slightly underestimates risk", "a hospital must adjust it to its own patients first")]
txt(s, 0.6, 1.85, 6.5, 0.4, "Limitations", size=19, bold=True, font=HEAD, color=ORANGE)
for i, (h, b) in enumerate(lims):
    y = 2.4 + i * 1.08
    box(s, 0.6, y, 6.9, 0.92)
    circle(s, 0.8, y + 0.27, 0.38, ORANGE, "!", size=13)
    txt(s, 1.4, y + 0.1, 5.9, 0.4, h, size=16.5, bold=True)
    txt(s, 1.4, y + 0.5, 5.9, 0.38, b, size=13.5, color=MUTED)
txt(s, 7.9, 1.85, 4.8, 0.4, "Next steps", size=19, bold=True, font=HEAD, color=TEAL)
nxt = [("Test on newer data", "MIMIC-IV and eICU, other hospitals"),
       ("Adjust it locally", "recalibrate on each hospital's own patients"),
       ("A quiet pilot with clinicians", "predictions logged, not yet shown, then compared")]
for i, (h, b) in enumerate(nxt):
    y = 2.4 + i * 1.08
    box(s, 7.9, y, 4.85, 0.92, line=TEAL)
    circle(s, 8.1, y + 0.24, 0.44, TEAL, str(i + 1), size=14)
    txt(s, 8.75, y + 0.1, 3.9, 0.4, h, size=16.5, bold=True)
    txt(s, 8.75, y + 0.5, 3.9, 0.38, b, size=13.5, color=MUTED)
sticky(s, 8.1, 5.85, 4.5, 0.75, "A research prototype, not for clinical decisions. Yet.", rot=-1.5, size=14)

# ================================================================== 22 QUESTIONS
s = new_slide("qa", None)
pulse(s, 0.6, 1.0, 12.15, 0.9, color=TEAL, width=2.25)
txt(s, 0.6, 2.15, 12.15, 0.9, "Thank you", size=28, color=MUTED, font=HEAD, italic=True, align=PP_ALIGN.CENTER)
txt(s, 0.6, 2.85, 12.15, 1.2, "Questions?", size=66, bold=True, font=HEAD, color=TEAL, align=PP_ALIGN.CENTER,
    name="Title")
txt(s, 0.9, 4.25, 11.55, 0.9, "Mrs. Rose was invented. The 12,000 patients behind her were real, and so is "
    "what they taught us.", size=18, italic=True, align=PP_ALIGN.CENTER, color=INK)
for i, (n, l) in enumerate([("11,888", "ICU stays"), ("0.844", "test AUROC"), ("+0.19", "vs SAPS-I"),
                            ("12×", "red vs green")]):
    x = 1.6 + i * 2.6
    txt(s, x, 5.3, 2.4, 0.6, n, size=28, bold=True, font=HEAD, color=TEAL, align=PP_ALIGN.CENTER)
    txt(s, x, 5.88, 2.4, 0.4, l, size=14, color=MUTED, align=PP_ALIGN.CENTER)
txt(s, 0.6, 6.65, 12.15, 0.35, "Hafiza Nayab & [Partner name]  ·  github.com/Nayab-U/Capstone-project", size=13,
    color=SOFT, align=PP_ALIGN.CENTER)

assert len(prs.slides) == TOTAL, len(prs.slides)
prs.core_properties.title = "PJIP: what the first hours in intensive care really tell us"
prs.core_properties.author = "Hafiza Nayab"
prs.save(OUT)
print("saved", OUT)

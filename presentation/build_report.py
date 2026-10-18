"""Builds ToxicShield_Report.pdf - a record of the work done on 18 October 2026.

Run: ..\\.venv\\Scripts\\python.exe build_report.py   (from the presentation folder)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

HERE = Path(__file__).parent
BUILD = HERE / "_build"
BUILD.mkdir(exist_ok=True)
OUT = HERE / "ToxicShield_Report.pdf"

# ---------- fonts & palette ----------
FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "calibri.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", str(FONTS / "calibrib.ttf")))
pdfmetrics.registerFont(TTFont("Body-Italic", str(FONTS / "calibrii.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic")

NAVY = colors.HexColor("#1E2050")
VIOLET = colors.HexColor("#6C5CE7")
VIOLET_LIGHT = colors.HexColor("#EEEBFD")
INK = colors.HexColor("#22243A")
MUTED = colors.HexColor("#5E6178")
LINE = colors.HexColor("#DADCE8")
ZEBRA = colors.HexColor("#F6F6FB")
GREEN = colors.HexColor("#2BA36B")
RED = colors.HexColor("#D64545")
ORANGE = colors.HexColor("#E08A1E")

LABEL_COLORS = {
    "Death Threat": "#D64545", "Vulgar Language": "#E08A1E", "Religious Attack": "#8E5BD9",
    "Ethnicity Discrimination": "#2F80ED", "body_shaming": "#D6458E", "Non-Toxic": "#2BA36B",
}

# ---------- styles ----------
S = {
    "h1": ParagraphStyle("h1", fontName="Body-Bold", fontSize=20, leading=24, textColor=NAVY,
                         spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Body-Bold", fontSize=13.5, leading=17, textColor=VIOLET,
                         spaceBefore=10, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK,
                           spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK,
                             leftIndent=12, bulletIndent=2, spaceAfter=2),
    "small": ParagraphStyle("small", fontName="Body", fontSize=9, leading=12, textColor=MUTED),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=9.5, leading=12, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Body-Bold", fontSize=9.5, leading=12, textColor=INK),
    "head": ParagraphStyle("head", fontName="Body-Bold", fontSize=9.5, leading=12, textColor=colors.white),
    "stat": ParagraphStyle("stat", fontName="Body-Bold", fontSize=22, leading=26, textColor=VIOLET,
                           alignment=TA_CENTER),
    "statlabel": ParagraphStyle("statlabel", fontName="Body", fontSize=9, leading=11.5,
                                textColor=MUTED, alignment=TA_CENTER),
    "callout": ParagraphStyle("callout", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="\u2022") for t in items]


def table(rows, widths, bold_first_col=False, align_right_cols=()):
    data = [[Paragraph(c, S["head"]) for c in rows[0]]]
    for r in rows[1:]:
        data.append([Paragraph(str(c), S["cellb" if (bold_first_col and i == 0) else "cell"])
                     for i, c in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ZEBRA))
    for c in align_right_cols:
        style.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def callout(text, tint=VIOLET_LIGHT):
    t = Table([[Paragraph(text, S["callout"])]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), tint),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def stats_row(items):
    cells = [[Paragraph(v, S["stat"]), Paragraph(l, S["statlabel"])] for v, l in items]
    inner = [Table([[c[0]], [c[1]]], colWidths=[40 * mm]) for c in cells]
    t = Table([inner], colWidths=[42.5 * mm] * len(items))
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ZEBRA),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("LINEAFTER", (0, 0), (-2, -1), 4, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


# ---------- charts (matplotlib) ----------
plt.rcParams.update({"font.family": "Calibri", "font.size": 10, "axes.edgecolor": "#B8BBCC",
                     "axes.labelcolor": "#5E6178", "xtick.color": "#5E6178", "ytick.color": "#5E6178"})


def chart_memory():
    fig, ax = plt.subplots(figsize=(6.4, 2.6), dpi=200)
    groups = ["Model file", "RAM after startup", "Peak RAM (worst case)"]
    orig, small = [268, 634, 1882], [68, 174, 293]
    x = range(len(groups))
    b1 = ax.bar([i - 0.19 for i in x], orig, 0.36, color="#B8BBCC", label="Original (PyTorch)")
    b2 = ax.bar([i + 0.19 for i in x], small, 0.36, color="#6C5CE7", label="Compressed (ONNX int8)")
    ax.axhline(512, color="#D64545", lw=1, ls="--")
    ax.text(-0.42, 560, "512 MB free-tier limit", color="#D64545", ha="left", fontsize=8.5)
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 25, f"{int(b.get_height()):,} MB",
                    ha="center", fontsize=8.5, color="#22243A")
    ax.set_xticks(list(x), groups)
    ax.set_ylim(0, 2100)
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0, 1.02))
    fig.tight_layout()
    path = BUILD / "chart_memory.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_eval():
    fig, ax = plt.subplots(figsize=(6.4, 2.5), dpi=200)
    groups = ["Clean comments\n(lower is better)", "Identity-hate\ncomments", "Obscene + insult\ncomments"]
    orig, small = [3.9, 77.2, 96.8], [2.9, 75.6, 97.4]
    x = range(len(groups))
    b1 = ax.bar([i - 0.19 for i in x], orig, 0.36, color="#B8BBCC", label="Original model")
    b2 = ax.bar([i + 0.19 for i in x], small, 0.36, color="#6C5CE7", label="Compressed model")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{b.get_height():.1f}%",
                    ha="center", fontsize=8.5, color="#22243A")
    ax.set_xticks(list(x), groups)
    ax.set_ylim(0, 112)
    ax.set_yticks([])
    ax.set_title("Share of comments the model would hide (threshold 0.80)", fontsize=10, color="#22243A")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.tight_layout()
    path = BUILD / "chart_eval.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_identity():
    labels = ["Vulgar Language", "Non-Toxic", "Ethnicity Discrimination", "Death Threat", "Religious Attack"]
    vals = [69, 14, 9, 6, 2]
    fig, ax = plt.subplots(figsize=(6.4, 1.9), dpi=200)
    ax.barh(labels[::-1], vals[::-1], color=[LABEL_COLORS[l] for l in labels[::-1]], height=0.6)
    for i, v in enumerate(vals[::-1]):
        ax.text(v + 1, i, f"{v}%", va="center", fontsize=8.5, color="#22243A")
    ax.set_xlim(0, 80)
    ax.set_xticks([])
    ax.set_title("Labels given to 500 unseen identity-hate comments (original model)", fontsize=10,
                 color="#22243A")
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    path = BUILD / "chart_identity.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------- architecture diagram (vector) ----------
def box(d, x, y, w, h, title, sub, fill, fg=colors.white):
    d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=None))
    d.add(String(x + w / 2, y + h - 15, title, fontName="Body-Bold", fontSize=10, fillColor=fg,
                 textAnchor="middle"))
    for i, line in enumerate(sub):
        d.add(String(x + w / 2, y + h - 29 - i * 11, line, fontName="Body", fontSize=8.3, fillColor=fg,
                     textAnchor="middle"))


def arrow(d, x1, y1, x2, y2, label=""):
    d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=1.1))
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    s = 6
    d.add(Polygon([x2, y2, x2 - s * math.cos(a - 0.4), y2 - s * math.sin(a - 0.4),
                   x2 - s * math.cos(a + 0.4), y2 - s * math.sin(a + 0.4)],
                  fillColor=MUTED, strokeColor=None))
    if label:
        d.add(String((x1 + x2) / 2, (y1 + y2) / 2 + 5, label, fontName="Body", fontSize=8,
                     fillColor=MUTED, textAnchor="middle"))


def architecture():
    W, H = 480, 205
    d = Drawing(W, H)
    blue, indigo = colors.HexColor("#2F80ED"), colors.HexColor("#4A5BBF")
    box(d, 0, 125, 110, 70, "Facebook Page", ["Someone posts", "a comment"], blue)
    box(d, 145, 125, 120, 70, "Meta Webhooks", ["Signed POST", "(X-Hub-Signature-256)"], indigo)
    box(d, 300, 95, 180, 110, "ToxicShield API", ["FastAPI on Render (Docker)", "1. verify signature",
                                                    "2. classify the comment", "3. hide it if toxic"], NAVY)
    box(d, 300, 0, 85, 65, "Model", ["DistilBERT", "ONNX int8"], VIOLET)
    box(d, 395, 0, 85, 65, "Graph API", ["is_hidden = true", "on the Page"], indigo)
    box(d, 0, 0, 130, 65, "GitHub (private)", ["code + small model"], colors.HexColor("#5E6178"))
    arrow(d, 110, 160, 145, 160)
    arrow(d, 265, 160, 300, 160)
    arrow(d, 342, 95, 342, 65)
    arrow(d, 437, 95, 437, 65)
    arrow(d, 130, 40, 300, 100)
    d.add(String(232, 50, "push = auto-deploy", fontName="Body", fontSize=8, fillColor=MUTED,
                 textAnchor="middle"))
    return d


# ---------- page decoration ----------
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, 12 * mm, "ToxicShield - work log, 18 October 2026")
    canvas.drawRightString(190 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)
    # shield mark
    cx, top = w / 2, h - 70 * mm
    canvas.setFillColor(VIOLET)
    p = canvas.beginPath()
    p.moveTo(cx, top + 22 * mm)
    p.lineTo(cx + 18 * mm, top + 15 * mm)
    p.lineTo(cx + 18 * mm, top)
    p.curveTo(cx + 18 * mm, top - 14 * mm, cx + 6 * mm, top - 20 * mm, cx, top - 24 * mm)
    p.curveTo(cx - 6 * mm, top - 20 * mm, cx - 18 * mm, top - 14 * mm, cx - 18 * mm, top)
    p.lineTo(cx - 18 * mm, top + 15 * mm)
    p.close()
    canvas.drawPath(p, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Body-Bold", 30)
    canvas.drawCentredString(cx, top - 4 * mm, "T")
    canvas.setFont("Body-Bold", 34)
    canvas.drawCentredString(cx, top - 45 * mm, "ToxicShield")
    canvas.setFont("Body", 15)
    canvas.setFillColor(colors.HexColor("#CFCBF7"))
    canvas.drawCentredString(cx, top - 56 * mm, "From a trained hate-speech model to live Facebook moderation")
    canvas.setFont("Body", 11.5)
    canvas.setFillColor(colors.HexColor("#AEB2D6"))
    canvas.drawCentredString(cx, top - 72 * mm, "Project work log  \u2022  18 October 2026")
    lines = ["Model setup  \u2022  REST API  \u2022  Model compression  \u2022  Cloud deployment",
             "Facebook webhook integration  \u2022  Dataset audit  \u2022  Evaluation  \u2022  Next steps"]
    canvas.setFont("Body", 10.5)
    for i, ln in enumerate(lines):
        canvas.drawCentredString(cx, 40 * mm - i * 6 * mm, ln)
    canvas.restoreState()


# ---------- content ----------
def build():
    mem, ev, ident = chart_memory(), chart_eval(), chart_identity()
    story = [PageBreak()]

    # 1. Summary
    story += [P("1. Summary", "h1"),
              P("In one working day the trained ToxicShield classifier went from a folder of model files to a "
                "public cloud service that watches a real Facebook Page and hides abusive comments within "
                "seconds. Every step below was built, tested and verified live."),
              stats_row([("6", "comment categories<br/>detected"), ("68 MB", "deployed model<br/>(from 268 MB)"),
                         ("293 MB", "peak memory<br/>(limit 512 MB)"), ("19 / 19", "automated tests<br/>passing")]),
              Spacer(1, 8),
              P("What was delivered", "h2")]
    story += bullets([
        "<b>Local environment</b> - Python 3.13 virtual environment with CPU PyTorch; the model loads and predicts.",
        "<b>REST API</b> - FastAPI service with single and batch prediction, health check and API-key protection.",
        "<b>Facebook webhook</b> - receives new Page comments, verifies Meta's signature, classifies, hides toxic ones.",
        "<b>Model compression</b> - converted to ONNX and quantized to int8: 4x smaller, up to 4x faster, same hide decisions 94-99% of the time.",
        "<b>Free cloud hosting</b> - Docker image on Render's free tier, auto-deployed from a private GitHub repo.",
        "<b>Meta app</b> - Facebook app with Page permissions, never-expiring Page token, webhook, Live mode.",
        "<b>Dataset audit and evaluation</b> - quality problems found in the training data; model tested on unseen comments.",
        "<b>Plan</b> - step-by-step plan for the next phase: a Flutter app that lets any Page owner connect.",
    ])
    story += [Spacer(1, 6), callout(
        "<b>Live result:</b> a comment <i>\"I will find you and hurt you\"</i> was classified as <b>Death Threat "
        "(99.9%)</b> and hidden automatically; a second person's comment <i>\"You are a stupid and idiot!\"</i> "
        "was hidden as <b>Vulgar Language (99.9%)</b>, while <i>\"Nice page!\"</i> was left visible (Non-Toxic, 99.8%).")]

    # 2. Problem
    story += [PageBreak(), P("2. Problem and goal", "h1"),
              P("Pages run by creators, businesses, news outlets and communities receive threats, insults and "
                "identity-based abuse every day. Moderating by hand is slow, harms moderators' mental health, and "
                "comments left visible make the space unsafe for everyone else. Built-in platform filters mostly "
                "block fixed word lists and cannot tell <i>what kind</i> of abuse a comment is."),
              P("Goal", "h2"),
              P("Use a fine-tuned language model to <b>understand</b> each new comment on a Facebook Page, "
                "<b>categorise</b> it, and <b>hide</b> it automatically when it is abusive - while keeping humans "
                "in control (safe mode, threshold, unhide)."),
              P("The model", "h2"),
              table([["Item", "Detail"],
                     ["Architecture", "DistilBERT (6 layers, 768 hidden, 12 heads), sequence classification"],
                     ["Training framework", "Hugging Face Transformers 5.0, saved as safetensors (268 MB)"],
                     ["Input", "Comment text, lower-cased, up to 512 tokens"],
                     ["Output", "One of 6 labels with a probability for each"]],
                    [45 * mm, 125 * mm], bold_first_col=True),
              Spacer(1, 8),
              table([["Label", "Meaning", "Example (model output)"],
                     ["Death Threat", "Threats to kill or harm", "\"I will kill you\" - 99.9%"],
                     ["Vulgar Language", "Insults, profanity", "\"Shut up you stupid idiot\" - 100%"],
                     ["Religious Attack", "Hate against a religion", "\"All people of that religion are terrorists\" - 100%"],
                     ["Ethnicity Discrimination", "Hate against a race or ethnicity", "\"People of that race are all criminals\" - 99%"],
                     ["body_shaming", "Mocking someone's body", "\"Lose some weight, you whale\" - 95%"],
                     ["Non-Toxic", "Normal comment", "\"Have a wonderful day!\" - 99%"]],
                    [42 * mm, 50 * mm, 78 * mm], bold_first_col=True)]

    # 3. Architecture
    story += [PageBreak(), P("3. System architecture", "h1"),
              P("The deployed system is a single FastAPI service. Facebook pushes every new comment to it; the "
                "service checks that the request really came from Meta, runs the compressed model, and calls the "
                "Graph API to hide the comment if needed."),
              Spacer(1, 4), architecture(), Spacer(1, 10),
              P("API endpoints", "h2"),
              table([["Method", "Path", "Purpose", "Protection"],
                     ["GET", "/health", "Status, labels, safe-mode flag", "Public"],
                     ["POST", "/predict, /predict/batch", "Classify one or up to 64 texts", "API key"],
                     ["GET / POST", "/webhook", "Meta verification handshake / comment events", "Verify token / HMAC signature"],
                     ["GET", "/moderation/log", "Recent moderation decisions", "API key"],
                     ["GET", "/facebook/check, /facebook/status", "Token, secret and webhook diagnostics", "API key"],
                     ["POST", "/facebook/setup, /facebook/subscribe", "Register webhook, subscribe the Page", "API key"],
                     ["GET", "/privacy, /data-deletion", "Pages Meta requires for Live mode", "Public"]],
                    [22 * mm, 52 * mm, 60 * mm, 36 * mm], bold_first_col=True),
              P("Security measures", "h2")]
    story += bullets([
        "Every webhook call is verified with <b>HMAC-SHA256</b> using the App Secret; forged requests are rejected (403).",
        "Diagnostics use <b>appsecret_proof</b>, so a wrong secret or expired token is detected without revealing either.",
        "Secrets live only in Render's environment and a local <b>.env</b> file that is excluded from Git.",
        "<b>Safe mode</b> (DRY_RUN) was on by default; real hiding was switched on only after a successful live test.",
        "Comments made by the Page itself are ignored; only comments at or above the <b>0.80</b> confidence threshold are hidden.",
    ])

    # 4. Compression
    story += [PageBreak(), P("4. Making the model fit free hosting", "h1"),
              P("Free hosting tiers give 512 MB of memory. The original PyTorch model needed about 1.9 GB at peak, "
                "so it was converted to <b>ONNX</b> and <b>dynamically quantized to int8</b>, and the service was "
                "changed to run without PyTorch (onnxruntime + tokenizers only)."),
              Image(str(mem), width=170 * mm, height=69 * mm),
              table([["Measure", "Original (PyTorch)", "Compressed (ONNX int8)"],
                     ["Model file", "268 MB", "68 MB"],
                     ["Memory after startup", "634 MB", "174 MB"],
                     ["Peak memory, 64 long comments at once", "1,882 MB", "293 MB"],
                     ["Time for 64 long comments", "32.2 s", "26.5 s"],
                     ["One short comment (incl. HTTP)", "498 ms", "291 ms"]],
                    [80 * mm, 45 * mm, 45 * mm], bold_first_col=True, align_right_cols=(1, 2)),
              P("Two fixes were needed to reach 293 MB", "h2")]
    story += bullets([
        "The first compressed version still peaked at 1,061 MB: ONNX Runtime keeps a growing memory pool. "
        "Turning off the memory arena and memory patterns removed it.",
        "Attention memory grows with batch size x length<super>2</super>, so batches are processed in chunks of 2 texts. "
        "Speed did not change.",
    ])

    # 5. Evaluation
    story += [PageBreak(), P("5. Evaluation on unseen comments", "h1"),
              P("Comments from the Jigsaw Toxic Comment dataset that are <b>not</b> in the training file were used "
                "to compare the original and compressed models (2,500 comments)."),
              Image(str(ev), width=170 * mm, height=66 * mm),
              table([["Comment group", "Original hides", "Compressed hides", "Same hide decision"],
                     ["1,500 clean comments", "3.9% (false alarms)", "2.9%", "98.7%"],
                     ["500 identity-hate comments", "77.2%", "75.6%", "94.4%"],
                     ["500 obscene + insult comments", "96.8%", "97.4%", "98.2%"]],
                    [62 * mm, 36 * mm, 36 * mm, 36 * mm], bold_first_col=True, align_right_cols=(1, 2, 3)),
              Spacer(1, 8),
              Image(str(ident), width=170 * mm, height=50 * mm),
              P("Findings", "h2")]
    story += bullets([
        "The compressed model makes the <b>same hide decision 94-99%</b> of the time and is used in production.",
        "Vulgar insults are caught very well (97%).",
        "Identity hate is usually hidden (77%) but often given the <b>wrong category</b> (Vulgar Language), "
        "and about 14% is missed.",
        "Some false alarms are unusual - song lyrics were marked Death Threat - showing over-reliance on specific words.",
        "Death Threat could not be tested fairly: 477 of Jigsaw's 478 threat comments are already in the training data.",
        "On a different processor (the cloud server) int8 results shifted slightly on borderline comments.",
    ])

    # 6. Data audit
    story += [PageBreak(), P("6. Training data audit", "h1"),
              table([["File", "Rows", "Contents"],
                     ["merged_toxicity_dataset.csv", "12,000", "3,000 each: Death Threat, Religious Attack, "
                      "Ethnicity Discrimination, Vulgar Language. No empty rows or duplicates."],
                     ["train.csv (Jigsaw Toxic Comment)", "159,571", "Wikipedia comments, 89.8% clean, multi-label "
                      "(toxic, obscene, threat, insult, identity_hate). 3,468 rows also appear in the merged file."]],
                    [52 * mm, 20 * mm, 98 * mm], bold_first_col=True, align_right_cols=(1,)),
              P("Where each label came from", "h2"),
              table([["Label", "Main source", "Second source"],
                     ["Death Threat", "Jigsaw Unintended Bias, threat score (2,313)", "Jigsaw Toxic Comment (687)"],
                     ["Religious Attack", "HateXplain, target = religion (2,665)", "Jigsaw Unintended Bias (335)"],
                     ["Ethnicity Discrimination", "HateXplain, target = ethnicity (2,085)", "Jigsaw Unintended Bias (915)"],
                     ["Vulgar Language", "Jigsaw Toxic Comment (2,992)", "Jigsaw Unintended Bias (8)"]],
                    [45 * mm, 70 * mm, 55 * mm], bold_first_col=True),
              P("Quality problems found", "h2"),
              table([["Problem", "Example"],
                     ["Non-Toxic and body_shaming are not in this file", "The model has 6 labels; this file has 4"],
                     ["Many \"Death Threat\" rows are not threats (threat score 0.60-0.75)",
                      "\"He should get the death penalty if convicted.\""],
                     ["Wrong category", "\"Never Trust a Muslim!\" labelled Ethnicity instead of Religious"],
                     ["Text that criticises racism labelled as racist", "\"This article is racist against both blacks and whites\""],
                     ["Broken characters (encoding)", "Letters replaced by an unknown-character symbol, e.g. in \"FROM\" and \"ARAB\""],
                     ["867 rows contain placeholders", "&lt;number&gt;, &lt;user&gt; - never present in real comments"]],
                    [80 * mm, 90 * mm], bold_first_col=True),
              P("Recommended improvements", "h2")]
    story += bullets([
        "Remove or manually check Death Threat rows with a threat score below 0.8.",
        "Fix Religious / Ethnicity mix-ups and remove text that <i>criticises</i> hate.",
        "Add hard Non-Toxic examples: normal comments containing one mild word, quotes and song lyrics.",
        "Keep a separate test set that is never used for training, to report true accuracy and F1.",
        "Long-term: add Bangla and Banglish data - the biggest gap in existing platform filters.",
    ])

    # 7. Deployment & Facebook
    story += [PageBreak(), P("7. Deployment and Facebook integration", "h1"),
              P("Hosting decision", "h2"),
              table([["Option", "Outcome"],
                     ["Hugging Face Spaces (Docker)", "Rejected: Docker Spaces now require a paid PRO plan"],
                     ["Google Cloud Run", "Possible, but needs a bank card"],
                     ["Azure for Students", "Needs a university email"],
                     ["Render free tier (512 MB)", "<b>Chosen</b> - possible after compressing the model"]],
                    [62 * mm, 108 * mm], bold_first_col=True),
              P("Facebook setup steps", "h2"),
              table([["#", "Step", "Result"],
                     ["1", "Created Meta app (Business, \"Manage everything on your Page\")", "Done"],
                     ["2", "Created test Page and added 5 Page permissions", "Done"],
                     ["3", "Generated a long-lived user token, then a Page token", "Never expires"],
                     ["4", "Stored App Secret and Page token in Render (not in code)", "Verified via appsecret_proof"],
                     ["5", "Registered webhook (page / feed) and subscribed the Page through the Graph API", "Active"],
                     ["6", "Added privacy policy and data deletion pages; switched app to Live", "Webhooks delivered"],
                     ["7", "Turned off safe mode after a successful dry run", "Real hiding on"]],
                    [10 * mm, 112 * mm, 48 * mm], align_right_cols=()),
              P("Live tests", "h2"),
              table([["Test", "Result"],
                     ["Server online, model labels for 6 test sentences", "Pass"],
                     ["Own comment, safe mode on", "Pass - logged as would_hide"],
                     ["Own toxic comment, safe mode off", "Pass - hidden (Death Threat, 99.9%)"],
                     ["Another person's comments (not an app tester)", "Pass - toxic one hidden, normal one kept"],
                     ["Hide immediately after a cold start", "First attempt failed; fixed with automatic retries"]],
                    [95 * mm, 75 * mm], bold_first_col=True)]

    # 8. Challenges
    story += [PageBreak(), P("8. Challenges and how they were solved", "h1"),
              table([["Challenge", "Cause", "Solution"],
                     ["Hugging Face upload refused (402)", "Docker Spaces became paid", "Moved to Render's free tier"],
                     ["Model too big for 512 MB", "PyTorch + float32 weights", "ONNX int8, no PyTorch, chunked batches"],
                     ["Memory still 1 GB after compression", "ONNX Runtime memory pool", "Arena and memory patterns turned off"],
                     ["Quantizer crashed", "Exporter shape annotations", "Removed value_info before quantizing"],
                     ["Explorer: \"no configuration\"", "Business apps need Login for Business config", "Created a login configuration"],
                     ["Webhooks menu missing", "New Meta dashboard layout", "Registered webhook through the Graph API"],
                     ["No comments received", "Development-mode apps get test events only", "Privacy pages + switched app to Live"],
                     ["Page token expiring in 1 hour", "Page token made from a short user token", "Re-made from the extended token"],
                     ["Safe mode would not turn off", "Blueprint overwrote dashboard value", "render.yaml no longer sets it"],
                     ["First hide failed silently", "Timeout during cold start", "3 retries with back-off, readable errors"]],
                    [50 * mm, 55 * mm, 65 * mm], bold_first_col=True),
              P("Known limitations", "h2")]
    story += bullets([
        "Free hosting sleeps after 15 minutes idle; the first comment afterwards is handled up to about a minute later.",
        "The moderation log lives in memory and is cleared on restart (a database is planned).",
        "Without Meta App Review only Pages managed by people with a role on the app can be connected.",
        "Facebook's hide keeps the comment visible to its author and their friends - by design.",
        "The model is English-only and inherits the label noise described in section 6.",
    ])

    # 9. Next steps
    story += [PageBreak(), P("9. Next phase: Flutter app", "h1"),
              P("The next phase turns the single-Page service into an app where a Page owner logs in with Facebook, "
                "connects Pages automatically and reviews flagged comments - for a teacher demo, without App Review."),
              table([["Phase", "Main work", "Outcome"],
                     ["0. Preparation", "Supabase project, Flutter + Android Studio", "Tools ready"],
                     ["1. Backend foundation", "Restructure code, database tables, encryption keys", "Data survives restarts"],
                     ["2. Facebook login", "Server-side login, encrypted Page tokens, auto-subscribe", "Pages connect with one tap"],
                     ["3. Multi-Page moderation", "Per-Page token and settings, Hide / Unhide / Delete", "Any connected Page moderated"],
                     ["4. API for the app", "/me, /pages, /comments, /stats, /scan", "Documented and tested"],
                     ["5. Flutter app", "8 screens from the design, real data, APK", "Installable app"],
                     ["6. Testing and demo", "Test checklist, demo script, backup video", "Ready to present"]],
                    [42 * mm, 78 * mm, 50 * mm], bold_first_col=True),
              Spacer(1, 10),
              callout("<b>Tech stack.</b> Python 3.13 \u2022 FastAPI \u2022 Hugging Face Transformers \u2022 ONNX Runtime "
                      "\u2022 Docker \u2022 Render \u2022 GitHub \u2022 Meta Graph API and Webhooks \u2022 pytest. "
                      "Planned: Supabase PostgreSQL \u2022 Flutter.")]

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=20 * mm,
                            title="ToxicShield - work log, 18 October 2026",
                            subject="Hate speech classifier: API, deployment and Facebook moderation")
    doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)
    print("written", OUT)


if __name__ == "__main__":
    build()

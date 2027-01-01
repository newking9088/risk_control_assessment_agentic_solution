"""
The PDF report of an assessment, drawn with ReportLab.

Text in a ReportLab paragraph is markup, and an image tag in it would make the server
open a file or an address. All text from people, documents, or a model goes through
`_safe` first.
"""

import io
from datetime import date
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Rect, String, Wedge
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.inherent_risk import INHERENT_MATRIX, LIKELIHOOD_LABELS
from app.services.residual_risk import RESIDUAL_MATRIX
from app.services.summary import IMPACTS, LEVELS

INK = colors.HexColor("#0f172a")
MUTED = colors.HexColor("#64748b")
LINE = colors.HexColor("#e2e8f0")
PANEL = colors.HexColor("#f8fafc")
# The fill and the text color of each rating.
TONES = {
    "Low": ("#dcfce7", "#166534"),
    "Medium": ("#fef3c7", "#92400e"),
    "High": ("#ffedd5", "#9a3412"),
    "Very High": ("#fee2e2", "#991b1b"),
    "Effective": ("#dcfce7", "#166534"),
    "Moderately Effective": ("#fef3c7", "#92400e"),
    "Ineffective": ("#fee2e2", "#991b1b"),
}
NO_TONE = ("#f1f5f9", "#475569")
# The chart colors of each rating.
FILLS = {
    "Low": "#16a34a",
    "Medium": "#d97706",
    "High": "#ea580c",
    "Very High": "#dc2626",
    "Preventive": "#2563eb",
    "Detective": "#7c3aed",
    "Corrective": "#0891b2",
    "Directive": "#475569",
}

WIDTH = A4[0] - 36 * mm
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=10.5)
NOTE = ParagraphStyle("note", parent=SMALL, textColor=MUTED)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Helvetica-Bold", fontSize=21, leading=25)
KICKER = ParagraphStyle("kicker", parent=NOTE, fontName="Helvetica-Bold", fontSize=9)
H2 = ParagraphStyle(
    "h2", parent=BODY, fontName="Helvetica-Bold", fontSize=13, leading=17, spaceBefore=12,
    spaceAfter=6, keepWithNext=True,
)  # fmt: skip
H3 = ParagraphStyle(
    "h3", parent=BODY, fontName="Helvetica-Bold", fontSize=10, leading=13, spaceBefore=8,
    spaceAfter=3, keepWithNext=True,
)  # fmt: skip

RATING = ParagraphStyle("rating", parent=BODY, fontName="Helvetica-Bold", fontSize=15, leading=20)

# One paragraph or cell must fit on a page.
LONGEST = 900


def _safe(value: object) -> str:
    text = str(value if value is not None else "")
    if len(text) > LONGEST:
        text = text[:LONGEST].rstrip() + " [shortened]"
    return escape(text)


def _p(value: object, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(_safe(value), style)


def _tone(rating: str | None) -> tuple[colors.Color, str]:
    fill, ink = TONES.get(rating or "", NO_TONE)
    return colors.HexColor(fill), ink


def _badge(rating: str | None, missing: str = "Not Rated") -> Paragraph:
    _, ink = _tone(rating)
    return Paragraph(f'<font color="{ink}"><b>{_safe(rating or missing)}</b></font>', SMALL)


def _table(
    data: list, widths: list[float], extra: list[tuple] | None = None, head: bool = True
) -> Table:
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if head:
        style.append(("BACKGROUND", (0, 0), (-1, 0), PANEL))
    table = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    table.setStyle(TableStyle(style + (extra or [])))
    return table


def _header(texts: list[str]) -> list[Paragraph]:
    return [Paragraph(f"<b>{_safe(text)}</b>", NOTE) for text in texts]


# ── Charts ────────────────────────────────────────────────────


def _donut(title: str, spread: list[dict], width: float) -> Drawing:
    """A donut with its total in the middle and a named line for each section."""
    total = sum(part["value"] for part in spread)
    height = 120 + 12 * max(len(spread), 1)
    drawing = Drawing(width, height)
    drawing.add(
        String(0, height - 9, title, fontName="Helvetica-Bold", fontSize=8.5, fillColor=INK)
    )
    cx, cy, outer, inner = width / 2, height - 65, 45, 29
    angle = 90.0
    for part in spread:
        sweep = 360 * part["value"] / total
        drawing.add(
            Wedge(
                cx, cy, outer, angle - sweep, angle,
                fillColor=colors.HexColor(FILLS.get(part["name"], "#94a3b8")),
                strokeColor=colors.white, strokeWidth=1,
            )  # fmt: skip
        )
        angle -= sweep
    drawing.add(Circle(cx, cy, inner, fillColor=colors.white, strokeColor=None))
    drawing.add(
        String(
            cx, cy - 5, str(total), textAnchor="middle", fontName="Helvetica-Bold",
            fontSize=16, fillColor=INK,
        )  # fmt: skip
    )
    y = height - 125
    for part in spread:
        fill = colors.HexColor(FILLS.get(part["name"], "#94a3b8"))
        drawing.add(Rect(4, y, 7, 7, fillColor=fill, strokeColor=None))
        drawing.add(
            String(15, y + 0.5, part["name"], fontName="Helvetica", fontSize=8, fillColor=INK)
        )
        share = round(100 * part["value"] / total)
        drawing.add(
            String(
                width - 8, y + 0.5, f"{part['value']}  ({share}%)", textAnchor="end",
                fontName="Helvetica", fontSize=8, fillColor=MUTED,
            )  # fmt: skip
        )
        y -= 12
    return drawing


def _heat_map(rows: list[dict]) -> Table:
    """Where each risk sits by likelihood and worst impact, before controls."""
    cells: dict[tuple[str, str], list[str]] = {}
    for number, row in enumerate(rows, 1):
        if row["inherent"]:
            cells.setdefault((row["impact"], row["likelihood"]), []).append(
                row["code"] or str(number)
            )
    data: list[list] = []
    style: list[tuple] = []
    for y, impact in enumerate(reversed(LEVELS)):
        line = [Paragraph(f"<b>{impact}</b> impact", NOTE)]
        for x, likelihood in enumerate(LIKELIHOOD_LABELS):
            rating = INHERENT_MATRIX[LEVELS.index(impact)][x]
            line.append(_p(", ".join(cells.get((impact, likelihood), [])), SMALL))
            style.append(("BACKGROUND", (x + 1, y), (x + 1, y), _tone(rating)[0]))
        data.append(line)
    data.append(["", *_header(LIKELIHOOD_LABELS)])
    style.append(("GRID", (1, 0), (-1, -2), 1.5, colors.white))
    return _table(data, [28 * mm] + [(WIDTH - 28 * mm) / 4] * 4, style, head=False)


# ── Sections ──────────────────────────────────────────────────


def _cover(assessment: dict, summary: dict, demo: bool, today: date) -> list:
    story: list = [
        _p("FRAUD RISK AND CONTROL ASSESSMENT", KICKER),
        _p(assessment["title"], TITLE),
        Spacer(1, 8),
    ]
    facts = [
        ("Business unit", assessment.get("business_unit")),
        ("Unit ID", assessment.get("unit_id")),
        ("Owner", assessment.get("owner")),
        ("Assessment date", assessment.get("assessment_date")),
        ("Status", str(assessment.get("status", "")).replace("_", " ").capitalize()),
        ("Report date", today),
    ]
    pairs = [[_p(name, NOTE), _p(value or "Not given", SMALL)] for name, value in facts]
    half = len(pairs) // 2
    story.append(
        _table(
            [pairs[i] + pairs[i + half] for i in range(half)],
            [30 * mm, WIDTH / 2 - 30 * mm] * 2,
            head=False,
        )
    )
    if demo:
        story += [
            Spacer(1, 6),
            _p(
                "Demo report. Fixed rules answered in place of a language model. "
                "The sample organization and its data are made up.",
                NOTE,
            ),
        ]
    if assessment.get("status") != "complete":
        story += [Spacer(1, 4), _p("Draft: this assessment is not complete.", H3)]

    story.append(_p("Overall ratings", H2))
    names = ("inherent", "control", "residual")
    titles = ["Inherent risk", "Control effectiveness", "Residual risk"]
    ratings: list[Paragraph] = []
    style: list[tuple] = [("GRID", (0, 0), (-1, -1), 3, colors.white)]
    for x, name in enumerate(names):
        rating = summary[name]["rating"]
        fill, ink = _tone(rating)
        ratings.append(
            Paragraph(f'<font color="{ink}">{_safe(rating or "Not Rated")}</font>', RATING)
        )
        style.append(("BACKGROUND", (x, 0), (x, -1), fill))
    story.append(
        _table(
            [_header(titles), ratings, [_p(summary[n]["headline"], SMALL) for n in names]],
            [WIDTH / 3] * 3,
            style,
            head=False,
        )
    )

    story.append(_p("What decides each rating", H2))
    for title, name in zip(titles, names, strict=True):
        card = summary[name]
        story.append(_p(f"{title}: {card['rating'] or 'Not Rated'}", H3))
        story.append(_p(card["rule"], NOTE))
        for driver in card["drivers"]:
            story.append(
                Paragraph(
                    f"<b>{_safe(driver['title'])}</b> &ndash; {_safe(driver['detail'])}",
                    SMALL,
                    bulletText="•",
                )
            )
    return story


def _profile(summary: dict) -> list:
    third = WIDTH / 3
    charts = [
        _donut("Risks before controls", summary["inherent"]["spread"], third - 8),
        _donut("Controls by type", summary["control_types"], third - 8),
        _donut("Risks after controls", summary["residual"]["spread"], third - 8),
    ]
    return [
        PageBreak(),
        _p("Risk profile", H2),
        _table([charts], [third] * 3, [("LINEBELOW", (0, 0), (-1, -1), 0, colors.white)], False),
        KeepTogether(
            [
                _p("Heat map before controls", H3),
                _p("Each risk by how likely it is and its worst impact.", NOTE),
                Spacer(1, 5),
                _heat_map(summary["rows"]),
            ]
        ),
    ]


def _register(rows: list[dict]) -> list:
    data = [_header(["Risk", "Category", "Before controls", "Controls", "After controls"])]
    for row in rows:
        data.append(
            [
                _p(row["name"], SMALL),
                _p(f"{row['l1']}: {row['category']}", SMALL),
                _badge(row["inherent"]),
                _badge(row["control"], "Not Assessed"),
                _badge(row["residual"]),
            ]
        )
    widths = [WIDTH - 118 * mm, 40 * mm, 26 * mm, 26 * mm, 26 * mm]
    return [CondPageBreak(60 * mm), _p("Risk register", H2), _table(data, widths)]


def _detail(rows: list[dict]) -> list:
    story: list = [PageBreak(), _p("Risk by risk", H2)]
    for row in rows:
        story.append(KeepTogether(_one_risk(row)))
    return story


def _one_risk(row: dict) -> list:
    story: list = [_p(row["name"], H3)]
    story.append(_p(row["statement"] or row["description"], SMALL))
    story.append(Spacer(1, 4))
    ratings = [row["inherent"], row["control"], row["residual"]]
    story.append(
        _table(
            [
                _header(["Before controls", "Controls", "After controls"]),
                [_badge(ratings[0]), _badge(ratings[1], "Not Assessed"), _badge(ratings[2])],
            ],
            [WIDTH / 3] * 3,
        )
    )
    why = [
        _header(["Measure", "Rating", "Reason"]),
        [
            _p("Likelihood", SMALL),
            _p(row["likelihood"] or "Not Rated", SMALL),
            _p(row["likelihood_reason"], SMALL),
        ],
    ]
    for name in IMPACTS:
        impact = row["impacts"][name]
        why.append(
            [
                _p(f"{name.capitalize()} impact", SMALL),
                _badge(impact["level"]),
                _p(impact["reason"], SMALL),
            ]
        )
    story += [Spacer(1, 4), _table(why, [33 * mm, 24 * mm, WIDTH - 57 * mm]), Spacer(1, 4)]
    if not row["controls"]:
        story.append(_p("No control is linked to this risk.", NOTE))
        return story
    controls = [_header(["Control", "Rating", "Reason"])]
    for control in row["controls"]:
        kind = f"{control['type']}, key control" if control["is_key"] else control["type"]
        controls.append(
            [
                [_p(control["name"], SMALL), _p(kind, NOTE)],
                _badge(control["rating"], "Not Assessed"),
                _p(control["reason"], SMALL),
            ]
        )
    story.append(_table(controls, [62 * mm, 28 * mm, WIDTH - 90 * mm]))
    return story


def _questions(questions: dict) -> list:
    """The answers that nothing in the documents settled, for a person to check."""
    story: list = [CondPageBreak(60 * mm), _p("Questionnaire", H2)]
    if not questions["total"]:
        return story + [_p("The questionnaire has no answers yet.", NOTE)]
    story.append(
        _p(
            f"{questions['total']} questions answered: {questions['yes']} yes and "
            f"{questions['no']} no. {len(questions['to_check'])} answers are assumed, "
            "because the documents did not settle them."
        )
    )
    if questions["to_check"]:
        data = [_header(["Assumed answer to check", "Answer"])]
        data += [
            [_p(text, SMALL), _p(answer.capitalize(), SMALL)]
            for text, answer in questions["to_check"]
        ]
        story += [Spacer(1, 4), _table(data, [WIDTH - 22 * mm, 22 * mm])]
    return story


def _method() -> list:
    matrix = [_header(["Controls \\ Before controls", *LEVELS])]
    style: list[tuple] = []
    for y, (control, results) in enumerate(reversed(RESIDUAL_MATRIX.items()), 1):
        matrix.append([_p(control, SMALL), *[_badge(value) for value in results]])
        style += [
            ("BACKGROUND", (x, y), (x, y), _tone(value)[0]) for x, value in enumerate(results, 1)
        ]
    signature = [
        _header(["Role", "Name", "Signature", "Date"]),
        *[[_p(role, SMALL), "", "", ""] for role in ("Assessor", "Risk owner", "Reviewer")],
    ]
    return [
        CondPageBreak(110 * mm),
        _p("How the ratings work", H2),
        _p(
            "A model drafts the labels and their reasons, and a person reviews them. Code "
            "computes every rating: the worst impact and the likelihood give the rating "
            "before controls (the heat map), and the weakest control gives the rating of "
            "the controls. A risk without a rated control counts as Moderately Effective."
        ),
        Spacer(1, 6),
        _p("Rating after controls", H3),
        _table(matrix, [46 * mm] + [(WIDTH - 46 * mm) / 4] * 4, style),
        _p("Sign-off", H2),
        _table(signature, [35 * mm, 55 * mm, WIDTH - 120 * mm, 30 * mm], head=True),
    ]


def build_report(
    assessment: dict, summary: dict, questions: dict, demo: bool = False, today: date | None = None
) -> bytes:
    """Return the report as the bytes of a PDF file."""
    today = today or date.today()
    title = str(assessment["title"])

    def footer(canvas, doc) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 10 * mm, f"Confidential. {title[:80]}")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    story = _cover(assessment, summary, demo, today)
    if summary["rows"]:
        story += _profile(summary) + _register(summary["rows"]) + _detail(summary["rows"])
    story += _questions(questions) + _method()

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title=f"Fraud risk and control assessment: {title}",
        author="Risk and Control Assessment Platform",
    )
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()

"""Draw the SVG diagrams in docs/diagrams. No packages needed: python docs/scripts/draw_diagrams.py

Every diagram is 880 units wide, which is about the width of a page on GitHub, so text
shows at its real size. Each has its own light background, so it also reads in dark mode.
"""

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "diagrams"
WIDTH = 880
INK, SOFT, LINE = "#1f2328", "#59636e", "#6e7781"
# fill, border: the same meaning in every diagram
COLORS = {
    "code": ("#ddf4ff", "#0969da"),
    "model": ("#fbefff", "#8250df"),
    "person": ("#dafbe1", "#1a7f37"),
    "data": ("#fff8c5", "#9a6700"),
    "plain": ("#f6f8fa", "#818b98"),
}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"


class Drawing:
    def __init__(self, name, height, title, description):
        self.name, self.height = name, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
            f'width="{WIDTH}" height="{height}" role="img" aria-labelledby="t d" '
            f'font-family="{FONT}">',
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
            f'markerHeight="8" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{LINE}"/>'
            "</marker></defs>",
            f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="#ffffff" '
            'stroke="#d1d9e0"/>',
        ]

    def text(self, x, y, words, size=14, color=INK, weight=400, anchor="start", room=None):
        """`room` is the space the words must fit in. Widths are estimates, on the wide side."""
        width = len(words) * size * (0.56 if weight > 400 else 0.52)
        if room and width > room:
            raise ValueError(f"{self.name}: {words!r} needs {width:.0f}, has {room:.0f}")
        self.parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(words)}</text>'
        )

    def rect(self, x, y, w, h, kind, dashed=False):
        fill, border = COLORS[kind]
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
            f'stroke="{border}" stroke-width="1.5"{dash}/>'
        )

    def box(self, x, y, w, h, title, lines=(), kind="code", dashed=False):
        """A box with a bold title and smaller lines, centered as one block."""
        self.rect(x, y, w, h, kind, dashed)
        top = y + (h - 16 - 19 * len(lines)) / 2 + 13
        self.text(x + w / 2, top, title, 16, INK, 600, "middle", w - 12)
        for number, line in enumerate(lines, 1):
            self.text(x + w / 2, top + 20 * number, line, 14, SOFT, 400, "middle", w - 12)

    def arrow(self, *points, dashed=False):
        path = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="{LINE}" stroke-width="1.5" '
            f'marker-end="url(#arrow)"{dash}/>'
        )

    def key(self, y, items):
        x = 40
        for kind, words in items:
            self.rect(x, y - 12, 16, 14, kind)
            self.text(x + 24, y, words, 13, SOFT)
            x += 46 + len(words) * 7

    def save(self):
        OUT.mkdir(exist_ok=True)
        text = "\n".join([*self.parts, "</svg>"]) + "\n"
        (OUT / f"{self.name}.svg").write_text(text, encoding="utf-8", newline="\n")


def architecture():
    d = Drawing(
        "architecture",
        590,
        "Architecture",
        "The browser talks to nginx, which serves the app and routes API calls to the backend and "
        "the sign-in service. The backend uses PostgreSQL, Redis, and a language model.",
    )
    d.box(300, 24, 280, 62, "Browser", ["React app"], "person")
    d.arrow((440, 86), (440, 130))
    d.box(300, 132, 280, 62, "nginx", ["serves the app, routes API calls"])
    d.arrow((360, 194), (360, 226), (170, 226), (170, 262))
    d.text(186, 218, "/api/auth", 14, SOFT)
    d.arrow((520, 194), (520, 226), (620, 226), (620, 262))
    d.text(536, 218, "/api", 14, SOFT)
    d.box(40, 264, 260, 84, "Sign-in service", ["Better Auth", "sessions and passwords"])
    d.box(420, 264, 420, 84, "Backend", ["FastAPI", "workflow, roles, scoring, and calls to the model"])
    d.arrow((420, 306), (302, 306))
    d.text(361, 297, "checks session", 14, SOFT, anchor="middle", room=116)
    d.arrow((120, 348), (120, 430))
    d.arrow((460, 348), (460, 388), (220, 388), (220, 430))
    d.text(236, 380, "one tenant at a time", 14, SOFT, room=222)
    d.arrow((530, 348), (530, 430))
    d.arrow((735, 348), (735, 430))
    d.text(725, 394, "labels and text", 14, SOFT, anchor="end")
    d.box(40, 432, 260, 84, "PostgreSQL", ["assessments and ratings,", "with row-level security"], "data")
    d.box(420, 432, 200, 84, "Redis", ["live updates to", "open screens"], "data")
    d.box(640, 432, 200, 84, "Language model", ["any service with an", "OpenAI-style API"], "model", True)
    d.key(558, [("person", "what a person uses"), ("code", "application"), ("data", "stored data"), ("model", "language model, outside the system")])
    d.save()


def pipeline():
    rows = [
        ("1", "Preparation", ["Summarizes the document: overview,", "fraud exposure, and profile"],
         ["Checks the file, extracts text,", "and picks passages by category"]),
        ("2", "Questionnaire", ["Answers up to 96 questions,", "with evidence for each"],
         ["Asks 31 first. A yes decides which", "of the other 65 to ask"]),
        ("3", "Identify risks", ["Decides if each risk applies,", "then writes the risk statement"],
         ["Scores confidence, and flags a no", "that the answers contradict"]),
        ("4", "Inherent risk", ["Labels the likelihood and", "five kinds of impact"],
         ["Takes the worst impact, then", "looks up the rating in a matrix"]),
        ("5", "Evaluate controls", ["Scores the design and operation", "of each control"],
         ["Uses the weakest control as the", "score for the risk"]),
        ("6", "Residual risk", [], ["Looks up the rating in a second", "matrix. No model is used"]),
        ("7", "Summary", [], ["Builds the risk register", "and the report"]),
    ]
    step, top = 84, 64
    bottom = top + step * len(rows)
    d = Drawing(
        "assessment-steps",
        bottom + 92,
        "What the model does and what code does in each step",
        "Seven steps. The model summarizes, answers, and labels in steps 1 to 5. Code computes "
        "every rating. An analyst reviews each step.",
    )
    for x, words in ((40, "Step"), (264, "The model reads and labels"), (560, "Code checks and computes")):
        d.text(x, 42, words, 16, INK, 600)
    for number, (digit, name, model, code) in enumerate(rows):
        y = top + number * step
        d.box(40, y, 196, 62, f"{digit}. {name}", kind="plain")
        if model:
            d.rect(264, y, 284, 62, "model")
            for i, line in enumerate(model):
                d.text(276, y + 26 + 20 * i, line, 15, room=268)
        d.rect(560, y, 280, 62, "code")
        for i, line in enumerate(code):
            d.text(574, y + 26 + 20 * i, line, 15, room=270)
        if model:
            d.arrow((236, y + 31), (262, y + 31))
        else:
            d.arrow((236, y + 31), (558, y + 31))
        if number < len(rows) - 1:
            d.arrow((138, y + 62), (138, y + step - 2))
    d.box(40, bottom + 6, 800, 62, "An analyst reviews every step",
          ["and can change any answer, risk, control, or rating before moving on"], "person")
    d.save()


def data_model():
    d = Drawing(
        "data-model",
        560,
        "Main tables",
        "A tenant owns assessments, a taxonomy, and a control catalog. An assessment has a "
        "snapshot, documents, risks, and questionnaire answers. Documents have chunks, and risks "
        "have controls.",
    )
    d.box(320, 24, 240, 62, "tenants", ["one organization"], "data")
    d.box(40, 150, 220, 82, "taxonomy_schemas", ["the risks to consider,", "by version"], "data")
    d.box(320, 150, 240, 82, "assessments", ["one business unit: status,", "step, and overall ratings"], "data")
    d.box(620, 150, 220, 82, "control_catalog", ["controls to choose from"], "data")
    d.arrow((440, 86), (440, 148))
    d.arrow((360, 86), (360, 118), (150, 118), (150, 148))
    d.arrow((520, 86), (520, 118), (730, 118), (730, 148))
    children = [
        (35, "ao_snapshots", ["summary and", "profile of the unit"]),
        (242, "assessment_documents", ["file name, type,", "and size"]),
        (449, "assessment_risks", ["labels, reasons,", "and review flag"]),
        (656, "qa_profiles", ["answers and", "evidence"]),
    ]
    for x, name, lines in children:
        d.box(x, 300, 192, 82, name, lines, "data")
    d.parts.append(f'<path d="M440 232V266M131 266H752" stroke="{LINE}" stroke-width="1.5" fill="none"/>')
    for x, _, _ in children:
        d.arrow((x + 96, 266), (x + 96, 298))
    d.box(242, 430, 192, 62, "document_chunks", ["text, by category"], "data")
    d.box(449, 430, 192, 62, "assessment_controls", ["scores and reasons"], "data")
    d.arrow((338, 382), (338, 428))
    d.arrow((545, 382), (545, 428))
    d.text(40, 530, "Arrows mean one to many. ao_snapshots and qa_profiles have one row for each assessment.", 14, SOFT, room=800)
    d.save()


def delivery():
    d = Drawing(
        "delivery",
        330,
        "From a change to a running version",
        "A pull request runs tests, image builds, and scans. A merge to main publishes three "
        "images. If a GitOps repository is set, its image tag is updated and Argo CD deploys it.",
    )
    d.box(40, 32, 220, 84, "Pull request", ["one issue,", "one change"], "person")
    d.box(330, 32, 220, 84, "CI", ["tests, type checks,", "image builds, scans"])
    d.box(620, 32, 220, 84, "Merge to main", ["after CI passes", "and a review"], "person")
    d.arrow((260, 74), (328, 74))
    d.arrow((550, 74), (618, 74))
    d.arrow((730, 116), (730, 186))
    d.box(620, 188, 220, 84, "Image registry", ["three images, tagged", "with the commit"], "data")
    d.box(330, 188, 220, 84, "GitOps repository", ["the new tag for the", "dev environment"], "data", True)
    d.box(40, 188, 220, 84, "Argo CD", ["brings the cluster", "to that state"], "code", True)
    d.arrow((620, 230), (552, 230), dashed=True)
    d.arrow((330, 230), (262, 230), dashed=True)
    d.text(40, 306, "Dashed: only where a GitOps repository and a cluster are set up. They are not set up here.", 14, SOFT, room=800)
    d.save()


def sequence(name, title, description, people, messages):
    """`messages` are (from, to, words), or (who, None, words) for work done in one place."""
    gap, top, step = 800 / len(people), 104, 50
    height = top + step * len(messages) + 22
    d = Drawing(name, height, title, description)
    center = [40 + gap * (i + 0.5) for i in range(len(people))]
    for x in center:
        d.parts.append(f'<path d="M{x} 74V{height - 22}" stroke="#d1d9e0" stroke-width="2"/>')
    for x, (person, kind) in zip(center, people):
        d.box(x - 88, 24, 176, 50, person, kind=kind)
    for number, (start, end, words) in enumerate(messages):
        y = top + step * number + 22
        if end is None:
            width = len(words) * 7.6 + 28
            left = min(max(center[start] - width / 2, 20), WIDTH - 20 - width)
            d.rect(left, y - 20, width, 32, people[start][1])
            d.text(left + width / 2, y + 1, words, 14, INK, 400, "middle", width - 8)
            continue
        side = 1 if end > start else -1
        d.arrow((center[start] + 3 * side, y), (center[end] - 3 * side, y))
        middle, width = (center[start] + center[end]) / 2, len(words) * 7.3 + 10
        if width > abs(center[end] - center[start]) + 60:
            raise ValueError(f"{name}: {words!r} is too long")
        d.parts.append(f'<rect x="{middle - width / 2}" y="{y - 24}" width="{width}" height="19" fill="#ffffff"/>')
        d.text(middle, y - 9, words, 14, INK, 400, "middle")
    d.save()


def sequences():
    browser, backend = ("Browser", "person"), ("Backend", "code")
    sign_in, database = ("Sign-in service", "code"), ("PostgreSQL", "data")
    model = ("Language model", "model")
    sequence(
        "tenant-isolation",
        "How one tenant's data stays apart",
        "The backend takes the tenant from the session, switches to a limited role, and sets the "
        "tenant. PostgreSQL then returns only that tenant's rows.",
        [browser, sign_in, backend, database],
        [
            (0, 2, "request with a session cookie"),
            (2, 1, "check the session"),
            (1, 2, "user, role, tenant"),
            (2, 3, "switch to rca_app"),
            (2, 3, "set the tenant"),
            (2, 3, "query"),
            (3, None, "keeps only rows of this tenant"),
            (3, 2, "rows"),
            (2, 0, "response"),
        ],
    )
    sequence(
        "upload",
        "Uploading a document",
        "The backend checks the file, saves it, extracts and splits the text, and stores the parts.",
        [browser, backend, database],
        [
            (0, 1, "upload a file"),
            (1, None, "check the type, first bytes, and size (50 MB)"),
            (1, None, "save the file in the upload folder"),
            (1, 2, "record the document"),
            (1, None, "extract the text, split it into parts"),
            (1, 2, "save the parts, with a category"),
            (1, 0, "number of parts saved"),
        ],
    )
    sequence(
        "risk-decision",
        "Deciding whether a risk applies",
        "For each risk, the model decides and gives evidence. Code compares that with the "
        "questionnaire and flags a contradiction. The analyst makes the final change.",
        [browser, backend, model, database],
        [
            (0, 1, "find the risks that apply"),
            (1, 3, "load the profile, answers, and risks"),
            (1, 2, "does this risk apply?"),
            (2, 1, "yes or no, evidence"),
            (1, None, "flag a no if two or more answers say yes"),
            (1, 2, "write the statement"),
            (2, 1, "risk statement"),
            (1, None, "check the wording, score the confidence"),
            (1, 3, "save the result"),
            (1, 0, "risks, with flags"),
            (0, 1, "analyst's changes"),
        ],
    )
    sequence(
        "chat",
        "Answering a chat question",
        "The backend adds the summary and the risks, passes the model's answer to the browser as it arrives, then saves both messages.",
        [browser, backend, model, database],
        [
            (0, 1, "question"),
            (1, 3, "load the summary and the risks"),
            (1, 2, "question, with both"),
            (2, 1, "answer, in pieces"),
            (1, 0, "each piece, as it arrives"),
            (1, 3, "save the question and the answer"),
        ],
    )


if __name__ == "__main__":
    for draw in (architecture, pipeline, data_model, delivery, sequences):
        draw()

"""Answer in place of a language model, so the demo runs offline, for free, and the same each time.

This is not a model. It finds sentences in the uploaded document by keyword and fills in
fixed text. It speaks the part of the OpenAI chat API that the backend uses, and returns
the same JSON shapes, so every other part of the platform is the real one.

It knows the three sample packs in docs/samples. For another document it still answers,
but the answers say little. Use `uv run demo.py --live` for a real model.
"""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CHAT = (
    "This demo runs without a language model, so I can't answer questions. "
    "Start it with `uv run demo.py --live` and your own key to chat with a real model."
)

# ── Reading the document ──────────────────────────────────────────────────────

HEADINGS = (
    "Overview", "Customers and Products", "Channels", "Key Activities",
    "Systems", "Third Parties", "Existing Controls (summary)", "Known Issues",
)  # fmt: skip


def join(chunks: str) -> str:
    """Put back together the overlapping pieces that the backend cut the document into."""
    text = ""
    for piece in re.split(r"\n\n-{3,}\n\n", chunks):
        shared = next(
            (n for n in range(min(len(text), len(piece)), 20, -1) if text.endswith(piece[:n])), 0
        )
        text += piece[shared:] if shared else "\n" + piece
    return text.replace("&amp;", "&").strip()


def sections(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    name = ""
    for line in text.splitlines():
        if line.strip() in HEADINGS:
            name = line.strip()
        elif name:
            found[name] = f"{found.get(name, '')} {line.strip()}".strip()
    return found


def phrases(text: str) -> list[str]:
    text = re.sub(r" ?\([^)]*\)|(Products include|Customers may hold) ", "", text)
    parts = re.split(r"[;.](?:\s+|$)|,\s+(?:and\s+)?", text)
    return [p.removeprefix("and ").strip() for p in map(str.strip, parts) if 2 < len(p) < 90]


# Where to look for what the unit does, best place first.
WORK = (
    "Key Activities",
    "Channels",
    "Customers and Products",
    "Systems",
    "Third Parties",
    "Overview",
)


def sentence(text: str, pattern: str) -> str:
    """Return the first sentence or list item about the unit's work that matches."""
    found = sections(text)
    for source in [found.get(name, "") for name in WORK] if found else [text]:
        for part in re.split(r"(?<=[.;])\s+", source):
            if re.search(pattern, part, re.IGNORECASE):
                part = part.strip().rstrip(";.").removeprefix("and ")
                return f"{part[:1].upper()}{part[1:]}."
    return ""


# ── Steps 1 and 2 ─────────────────────────────────────────────────────────────


def overview(text: str) -> dict:
    part = sections(text)
    return {
        "summary": part.get("Overview", text[:300]),
        "in_scope_activities": phrases(part.get("Key Activities", "")),
        "out_of_scope_activities": [s for s in (sentence(text, r"^no |separate team"),) if s],
        "channels": phrases(part.get("Channels", "")),
        "systems_or_tools": phrases(part.get("Systems", "")),
        "populations_served": phrases(part.get("Customers and Products", "").split(".")[0]),
        "products_handled": phrases(part.get("Customers and Products", "").partition(".")[2]),
        "org_partners": phrases(part.get("Third Parties", "")),
        "regulatory_environment": [],
    }


def profile(text: str) -> dict:
    view = overview(text)
    return {
        "operations_performed": view["in_scope_activities"],
        "operations_not_performed": view["out_of_scope_activities"],
        "systems": view["systems_or_tools"],
        "channels": view["channels"],
        "employee_capabilities": [
            p
            for p in view["in_scope_activities"]
            if re.search(r"review|author|issu|assign|chang", p)
        ],
        "populations_served": view["populations_served"],
        "products_handled": view["products_handled"],
        "data_types_processed": ["customer contact details", "account or order history"],
        "third_party_involvement": view["org_partners"],
        "regulatory_environment": [],
    }


def fraud_surface(text: str) -> dict:
    part = sections(text)
    return {
        "exposure_vectors": phrases(part.get("Known Issues", "")),
        "enablers": [p for p in phrases(part.get("Third Parties", "")) if "outsourc" in p.lower()],
        "authorities": profile(text)["employee_capabilities"],
        "data_assets": ["customer contact details", "account or order history"],
    }


# What to look for, by words in the question. The first match is used.
TOPICS = (
    (r"insurance", r"polic(y|ies)|claims intake"),
    (r"loan|credit decision|underwrit|lending|credit limit|credit or loans", r"loan|underwrit"),
    (r"income, employment", r"loan|underwrit"),
    (r"credit products", r"credit card|loan"),
    (r"debit or prepaid|issue cards|card activation|card replacement", r"debit card|card (act|emb)"),
    (r"card transactions|card-not-present", r"card payments|payment authorization with|card act"),
    (r"stored-value|deposit-style", r"store credit|savings accounts"),
    (r"investment", r"brokerage|mutual fund"),
    (r"check or other|checks\?|check deposits", r"\bchecks?\b(?! out)"),
    (r"in-person", r"branch|showroom"),
    (r"ATM", r"\bATM\b|kiosk"),
    (r"call center|phone-based|callbacks", r"phone"),
    (r"web application|digital channels", r"website|web portal|online banking"),
    (r"mobile app|multiple devices|session management", r"mobile app"),
    (r"API|batch, scripted", r"\bAPI\b"),
    (r"mail", r"shipped|mailing|email"),
    (r"third-party|vendors|agent channels", r"third-party|outsourced|independent agents|vendor"),
    (r"business or commercial", r"seller marketplace|repair shops|business customers"),
    (r"high-value or premium", r"high-net-worth|VIP"),
    (r"elderly", r"elderly"),
    (r"individual consumers|existing customers", r"individual"),
    (r"onboarding|account opening|opening,", r"registration|onboarding|first notice"),
    (r"password|credential reset|security settings|login|authenticat", r"login|authenticat|identity"),
    (r"contact information|account updates|modify customer account", r"address changes|destination|account"),
    (r"payments?|transfers?|transactions?|funds|recipients", r"payment|payout|transfer"),
    (r"supporting documents", r"document|photo"),
    (r"dispute|claim|chargeback|unauthorized|refund|adjustments", r"refund|dispute|claims"),
    (r"international|real-time|provisional", r"international|instant payment|provisional credit"),
    (r"PII|financial data|access to customer", r"customer support|claims data|access to customer"),
    (r"override|bypass|maker-checker|approve", r"within authority|thresholds|supervisor approval"),
    (r"outside normal business hours", r"after-hours"),
    (r"deceived|coached|misrepresent|false claims|default", r"claims|social-engineering|redeemed"),
)  # fmt: skip

# These questions ask about a list that the document gives in full. If an item is not in
# the list, the unit doesn't have it.
LISTED = (
    r"channel|involve (insurance|investment|credit|debit|stored|check)|API|ATM|premium|loan|credit"
)


def answer(question: dict, text: str) -> dict:
    words = question["text"]
    wanted = next((look for ask, look in TOPICS if re.search(ask, words, re.IGNORECASE)), None)
    found = sentence(text, wanted) if wanted else ""
    if found and re.match(r"no |.*separate team", found, re.IGNORECASE):
        return {
            "answer": "no",
            "assumed": False,
            "evidence": found,
            "reason": "Stated as out of scope.",
        }
    if found:
        return {
            "answer": "yes",
            "assumed": False,
            "evidence": found,
            "reason": "Stated in the document.",
        }
    if re.search(LISTED, words, re.IGNORECASE):
        return {
            "answer": "no",
            "assumed": True,
            "evidence": "The document lists the products and channels. This is not one of them.",
            "reason": "Not in the list that the document gives.",
        }
    return {
        "answer": "yes",
        "assumed": True,
        "evidence": "No evidence found. Counted as yes until a person checks it.",
        "reason": "No evidence found; conservative default for RCSA",
    }


def questionnaire(user: str) -> dict:
    text = join(between(user, "BUSINESS PROCESS DOCUMENT:", "QUESTIONS TO ANSWER:"))
    asked = re.findall(r"Question ID: (\S+)\nQuestion:\s+(.+)", user)
    return {
        "answers": [{"question_id": qid, **answer({"text": words}, text)} for qid, words in asked]
    }


# ── Steps 3 to 5 ──────────────────────────────────────────────────────────────

# Words in the risk name, words that show the unit is exposed, likelihood, then the
# financial, regulatory, legal, customer, and reputational impact, and how it happens.
# The first rule that matches the name is used.
L, M, H, V = "Low", "Medium", "High", "Very High"
RISKS = (
    (r"gift card", r"gift card", "Likely", (M, M, L, M, L),
     "Gift cards turn into goods or cash at once, and the money is hard to recover."),
    (r"chargeback misuse", r"chargeback|payment authorization", "Almost Certain", (M, L, L, L, L),
     "Delivery is easy to deny, and the card network sets the burden of proof on the retailer."),
    (r"triangulation", r"seller marketplace|third-party seller", "Possible", (M, M, L, M, M),
     "A marketplace listing lets a fraudster place real orders with stolen cards."),
    (r"payout|collusion", r"payout", "Unlikely", (H, M, M, M, H),
     "It needs an employee with access to seller bank details, and one change can move a large sum."),
    (r"stolen card|card-not-present", r"payment authorization", "Likely", (H, M, L, M, M),
     "Bots test stolen card numbers at checkout, and goods ship before the chargeback arrives."),
    (r"takeover", r"login|authenticat", "Likely", (M, M, M, H, H),
     "Passwords leaked elsewhere are tried against accounts that hold cards and store credit."),
    (r"promotion", r"promotion", "Almost Certain", (M, L, L, L, L),
     "One person can open many accounts to claim a one-time offer again."),
    (r"refund and return", r"refund", "Almost Certain", (V, L, L, M, M),
     "A claim that a parcel never arrived is cheap to make and hard to disprove."),
    (r"seller", r"seller", "Possible", (M, M, M, H, H),
     "A new seller can list goods it does not have and disappear with the payments."),
    (r"employee|agent commission|handler", r"refund|authority limits|agents", "Possible", (M, H, M, H, H),
     "Staff and outsourced agents can issue refunds and read customer records."),
    (r"staged|exaggerated", r"first notice of loss", "Likely", (H, M, M, M, M),
     "A claim is paid on evidence that the claimant supplies."),
    (r"provider", r"repair", "Likely", (H, M, M, M, L),
     "A provider can bill for work that was not done."),
    (r"misrepresentation", r"loan applic|coverage verification|application intake", "Possible", (M, M, M, L, L),
     "The decision relies on facts that the applicant states."),
    (r"payroll", r"payroll|commercial polic", "Unlikely", (M, L, L, L, L),
     "A lower payroll figure means a lower premium."),
    (r"synthetic|identity polic", r"policy opening|new polic", "Possible", (M, M, L, M, M),
     "An identity made of real and invented facts can pass a single check."),
    (r"kiting|counterfeit|altered", r"\bchecks? (dep|clear|pro)", "Unlikely", (M, M, L, L, L),
     "Funds can be drawn before a bad item returns."),
    (r"bust-out", r"underwrit|credit decision", "Possible", (H, L, L, L, L),
     "Good payment history is built first, then the whole limit is drawn."),
)  # fmt: skip
OTHER = (r".", r".", "Possible", (M, M, L, M, M), "The unit does work that this risk targets.")

# Why each kind of impact has its level.
WHY = {
    "financial": {
        L: "Each case is small and is often recovered.",
        M: "Each loss is modest, and cases repeat.",
        H: "Goods or money are lost directly, and at volume.",
        V: "Losses reach every sales channel and grow with each sales season.",
    },
    "regulatory": {
        L: "No rule is likely to be broken.",
        M: "A pattern of cases could bring questions about how customers are protected.",
        H: "Customer data or money is exposed, which a regulator can act on.",
        V: "A case could breach a duty that carries fines.",
    },
    "legal": {
        L: "Single cases rarely reach a court.",
        M: "A dispute with a customer, seller, or partner is possible.",
        H: "Claims against the company are likely.",
        V: "Legal action is expected.",
    },
    "customer": {
        L: "Honest customers hardly notice.",
        M: "Some customers wait longer or face more checks until a case is put right.",
        H: "Customers lose money or access to their accounts.",
        V: "Many customers are harmed at once.",
    },
    "reputational": {
        L: "Unlikely to be noticed outside the company.",
        M: "Repeated cases show up in reviews and complaints.",
        H: "Public reports would damage trust in the store and its sellers.",
        V: "Lasting damage to the brand is likely.",
    },
}


def rule(name: str) -> tuple:
    return next((r for r in RISKS if re.search(r[0], name, re.IGNORECASE)), OTHER)


def plain(name: str) -> str:
    """Drop the code from a name such as "R001E - Kiting"."""
    return re.sub(r"^R\d+\w* - ", "", name).strip()


def applicable(user: str) -> dict:
    name = field(user, "Name")
    found = sentence(
        join(between(user, "BUSINESS PROCESS DOCUMENT:", "RELEVANT QA")), rule(name)[1]
    )
    if found:
        return {"applicable": True, "evidence": found, "reason": "The unit does this work."}
    return {
        "applicable": False,
        "evidence": "The document describes no activity of this kind.",
        "reason": "No exposure found.",
    }


def statement(user: str) -> dict:
    description = field(user, "RISK DESCRIPTION").removeprefix("Risk that ").rstrip(".")
    event = re.split(r",? (?:causing|to obtain|and misuse|and disappear|before)", description)[0]
    evidence = field(user, "APPLICABILITY EVIDENCE").rstrip(".")
    return {
        "statement": f"Risk that {event}, through {field(user, 'ASSESSMENT UNIT')}, given that its "
        f"work includes {evidence[:1].lower()}{evidence[1:]}, resulting in financial loss, "
        "customer harm, and extra work to investigate, in the absence of controls."
    }


def inherent(user: str) -> dict:
    name = plain(field(user, "RISK NAME"))
    _, _, likelihood, impacts, how = rule(name)
    kinds = ("financial", "regulatory", "legal", "customer", "reputational")
    reply = {"likelihood": likelihood, "likelihood_rationale": how}
    for kind, level in zip(kinds, impacts, strict=True):
        reply[f"{kind}_impact"] = level
        reply[f"{kind}_rationale"] = WHY[kind][level]
    reply["inherent_risk_rating_rationale"] = f"{likelihood}. {how}"
    return reply


# Words in a control's name, and what to say about it in place of the general reason.
CONTROL_NOTES = (
    (r"device fingerprinting", "Scores every session before payment, so bots are stopped early."),
    (r"3-d secure", "Asks the card holder to confirm risky payments, and moves the liability."),
    (r"address and velocity", "Rules run on every order and flag bursts for one card or address."),
    (r"rate limiting", "Blocks repeated attempts and known leaked passwords at sign-in."),
    (r"multi-factor", "A stolen password alone can't change where money or mail goes."),
    (r"promotion eligibility", "Links accounts by device, payment, and address at the time of use."),
    (r"referral reward", "Runs weekly, so a reward is often spent before anyone looks."),
    (r"return authorization", "Covers returned parcels, but is by sample when volume peaks."),
    (r"chargeback monitoring", "Shows the loss after the event, and nobody is named to act on it."),
    (r"identity verification", "A new seller is not paid until identity checks and a hold have passed."),
    (r"refund approval", "A large refund needs a second person, and every refund is logged."),
    (r"access logging", "Records who read what, but reviews are periodic and by sample."),
    (r"gift card velocity", "Stops rapid buying and balance guessing before value leaves."),
    (r"representment", "Wins back some disputes, by hand and against a deadline."),
    (r"price-mismatch", "Catches the clearest cases by hand, after the order is placed."),
    (r"segregation of duties", "No one person can change a bank account and release the payout."),
    (r"recertification", "Removes old access, but only every quarter."),
)


def control(user: str) -> dict:
    name = field(user, "CONTROL NAME")
    about = f"{name} {field(user, 'CONTROL DESCRIPTION')}".lower()
    strong = re.search(
        r"dual control|segregation|multi-factor|out-of-band|payout holds|3-d secure|rate limiting|velocity|device",
        about,
    )
    weak = re.search(r"manual|dashboard|periodic|inspection", about)
    design = "Effective" if strong or not weak else "Moderately Effective"
    operating = (
        "Effective" if strong else "Ineffective" if "dashboard" in about else "Moderately Effective"
    )
    general = {
        "Effective": "It stops the event before money moves, and a person can't skip it.",
        "Moderately Effective": "It covers the main case, but a busy period leaves gaps.",
        "Ineffective": "It shows the loss after the event, and nobody is named to act on it.",
    }
    note = next((say for look, say in CONTROL_NOTES if re.search(look, name.lower())), None)
    return {
        "design_effectiveness": design,
        "operating_effectiveness": operating,
        "rationale": note or general[operating],
    }


# ── The API ───────────────────────────────────────────────────────────────────


def field(text: str, name: str) -> str:
    match = re.search(rf"^{re.escape(name)}: *(.*)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def between(text: str, start: str, end: str) -> str:
    return text.partition(start)[2].partition(end)[0].strip()


def document(user: str) -> str:
    return join(between(user, "(single source of truth):", "RESPONSE FORMAT") or user)


# A phrase from each system prompt in backend/app/services, and who answers it.
PROMPTS = (
    ("audit-ready business analyst", lambda user: overview(document(user))),
    ("insider/internal fraud exposure", lambda user: fraud_surface(document(user))),
    ("structured operational profile", lambda user: profile(document(user))),
    ("fact-extraction agent", lambda user: profile(document(user))),
    ("Answer diagnostic yes/no questions", questionnaire),
    ("whether a specific fraud risk applies", applicable),
    ("AU-level risk statements", statement),
    ("performing inherent risk assessment", inherent),
    ("effectiveness of a fraud control", control),
)


def reply_to(messages: list[dict]) -> str:
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    user = messages[-1]["content"]
    for phrase, respond in PROMPTS:
        if phrase in system:
            return json.dumps(respond(user))
    return CHAT


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = reply_to(body["messages"])
        base = {"id": "demo", "created": 0, "model": "demo-rules"}
        self.send_response(200)
        if not body.get("stream"):
            choice = {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": text},
            }
            data = json.dumps({**base, "object": "chat.completion", "choices": [choice]}).encode()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for word in re.findall(r"\S+\s*", text):
            choice = {"index": 0, "delta": {"content": word}, "finish_reason": None}
            event = {**base, "object": "chat.completion.chunk", "choices": [choice]}
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()

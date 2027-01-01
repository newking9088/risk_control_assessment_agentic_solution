"""
Step 7 – The summary of an assessment, and the reasons for each overall rating.

The summary page and the PDF report both show what this returns, so they can't disagree.
Nothing here calls a model: the ratings come from the same rules as the earlier steps.
"""

from psycopg.rows import dict_row

from app.errors import NotFoundError
from app.infra.db import get_tenant_cursor
from app.services.controls_effectiveness import EFFECTIVENESS_LABELS, aggregate_risk_ce
from app.services.inherent_risk import IMPACT_LABELS, SCORE_COLUMNS, rate
from app.services.residual_risk import compute_residual_risk

LEVELS = IMPACT_LABELS
NOT_RATED = "Not Rated"
NOT_ASSESSED = "Not Assessed"
# The rating that residual risk assumes for a risk without a rated control.
ASSUMED_CONTROL = "Moderately Effective"
SOURCES = {"EXT": "External Fraud", "INT": "Internal Fraud"}
IMPACTS = ("financial", "regulatory", "legal", "customer", "reputational")


def risk_label(risk: dict) -> str:
    """The code and the name of a risk. Many taxonomies already put the code in the name."""
    code, name = risk.get("taxonomy_risk_id"), risk["name"]
    return name if not code or name.startswith(code) else f"{code} - {name}"


def _many(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def _spread(values: list[str | None], order: list[str], missing: str) -> list[dict]:
    """How many values there are of each kind, without the kinds that have none."""
    names = [value or missing for value in values]
    return [
        {"name": name, "value": names.count(name)}
        for name in [*order, missing]
        if names.count(name)
    ]


def _row(risk: dict, controls: list[dict]) -> dict:
    rated = rate(risk)
    likelihood, inherent = rated if rated else (None, None)
    control = aggregate_risk_ce(controls)
    residual = compute_residual_risk(inherent, control or ASSUMED_CONTROL) if inherent else None
    impacts = {}
    for name, column in zip(IMPACTS, SCORE_COLUMNS[1:], strict=True):
        score = risk.get(column)
        impacts[name] = {
            "level": LEVELS[score - 1] if score else None,
            "reason": risk.get(f"{name}_rationale") or "",
        }
    known = [risk[column] for column in SCORE_COLUMNS[1:] if risk.get(column)]
    return {
        "id": str(risk["id"]),
        "name": risk_label(risk),
        "code": risk.get("taxonomy_risk_id") or "",
        "l1": SOURCES.get(risk["source"], risk["source"]),
        "category": risk["category"],
        "description": risk.get("description") or "",
        "statement": risk.get("rationale") or "",
        "likelihood": likelihood,
        "likelihood_reason": risk.get("likelihood_rationale") or "",
        "impact": LEVELS[max(known) - 1] if known else None,
        "impacts": impacts,
        "inherent": inherent,
        "control": control,
        "residual": residual,
        "controls": [
            {
                "name": c["name"],
                "type": c.get("type") or "Other",
                "is_key": bool(c.get("is_key")),
                "rating": c.get("overall_effectiveness"),
                "reason": c.get("rationale") or "",
            }
            for c in controls
        ],
    }


def _rank(level: str | None) -> int:
    return LEVELS.index(level) if level else -1


def _worst(rows: list[dict], field: str) -> str | None:
    found = [row[field] for row in rows if row[field]]
    return max(found, key=LEVELS.index) if found else None


def _largest_impacts(row: dict) -> str:
    names = [name for name in IMPACTS if row["impacts"][name]["level"] == row["impact"]]
    return ", ".join(names)


def _inherent_card(rows: list[dict]) -> dict:
    rating = _worst(rows, "inherent")
    high = sum(row["inherent"] in ("High", "Very High") for row in rows)
    drivers = [
        {
            "title": row["name"],
            "detail": f"{row['likelihood']}, with {row['impact']} "
            f"{_largest_impacts(row)} impact",
        }
        for row in rows
        if rating and row["inherent"] == rating
    ]
    headline = (
        f"{high} of {_many(len(rows), 'risk')} {'is' if high == 1 else 'are'} "
        "rated High or Very High before controls."
        if rating
        else "No risk has a rating yet. Rate the risks in step 4."
    )
    return {
        "rating": rating,
        "headline": headline,
        "rule": "The highest rating among the risks that apply.",
        "drivers_label": f"Rated {rating}" if rating else "",
        "drivers": drivers,
        "spread": _spread([row["inherent"] for row in rows], LEVELS, NOT_RATED),
    }


def _control_card(rows: list[dict]) -> dict:
    controls = [(c, row) for row in rows for c in row["controls"]]
    # A control that covers several risks counts once for each risk.
    ratings = [c["rating"] for c, _ in controls]
    rating = aggregate_risk_ce([{"overall_effectiveness": value} for value in ratings])
    drivers: dict[str, dict] = {}
    for control, row in controls:
        if rating and rating != "Effective" and control["rating"] == rating:
            found = drivers.setdefault(
                control["name"],
                {"title": control["name"], "reason": control["reason"], "risks": []},
            )
            found["risks"].append(row["code"] or row["name"])
    weak = sum(value is not None and value != "Effective" for value in ratings)
    uncovered = [row for row in rows if row["control"] is None]
    if rating:
        headline = (
            f"{weak} of {_many(len(ratings), 'control')} "
            f"{'falls' if weak == 1 else 'fall'} short of Effective."
            if weak
            else f"All {_many(len(ratings), 'control')} "
            f"{'is' if len(ratings) == 1 else 'are'} rated Effective."
        )
    else:
        headline = "No control has a rating yet. Link and rate controls in step 5."
    if rating and uncovered:
        headline += f" {_many(len(uncovered), 'risk')} without a rated control."
    return {
        "rating": rating,
        "headline": headline,
        "rule": "The weakest rated control.",
        "drivers_label": f"Rated {rating}" if drivers else "",
        "drivers": [
            {
                "title": d["title"],
                "detail": f"{d['reason']} Covers {', '.join(d['risks'])}.".strip(),
            }
            for d in drivers.values()
        ],
        "spread": _spread(ratings, list(reversed(EFFECTIVENESS_LABELS)), NOT_ASSESSED),
    }


def _residual_card(rows: list[dict]) -> dict:
    rating = _worst(rows, "residual")
    lower = sum(
        bool(row["residual"]) and LEVELS.index(row["residual"]) < LEVELS.index(row["inherent"])
        for row in rows
    )
    high = sum(row["residual"] in ("High", "Very High") for row in rows)
    drivers = [
        {
            "title": row["name"],
            "detail": f"{row['inherent']} before controls, controls "
            + (row["control"] or f"not rated (assumed {ASSUMED_CONTROL})"),
        }
        for row in rows
        if rating and row["residual"] == rating
    ]
    headline = (
        f"Controls lower {lower} of {_many(len(rows), 'risk')}. "
        f"{high} {'stays' if high == 1 else 'stay'} High or Very High."
        if rating
        else "Residual risk needs the ratings from step 4."
    )
    return {
        "rating": rating,
        "headline": headline,
        "rule": "The highest rating left among the risks that apply.",
        "drivers_label": f"Rated {rating}" if rating else "",
        "drivers": drivers,
        "spread": _spread([row["residual"] for row in rows], LEVELS, NOT_RATED),
    }


def build_summary(risks: list[dict], controls: list[dict]) -> dict:
    """Summarize the risks that apply, with their controls."""
    linked: dict[str, list[dict]] = {}
    for control in controls:
        linked.setdefault(str(control["risk_id"]), []).append(control)
    rows = [_row(r, linked.get(str(r["id"]), [])) for r in risks if r["applicable"]]
    # The worst first: by what is left after controls, then before them.
    rows.sort(key=lambda row: (-_rank(row["residual"]), -_rank(row["inherent"]), row["name"]))
    used = [c for row in rows for c in row["controls"]]
    types = [c["type"] for c in used]
    return {
        "inherent": _inherent_card(rows),
        "control": _control_card(rows),
        "residual": _residual_card(rows),
        "control_types": _spread(types, sorted(set(types) - {"Other"}), "Other"),
        "counts": {
            "risks": len(rows),
            "controls": len(used),
            "high_inherent": sum(row["inherent"] in ("High", "Very High") for row in rows),
            "weak_control_risks": sum(row["control"] not in (None, "Effective") for row in rows),
        },
        "rows": rows,
    }


async def load_summary(assessment_id: str, tenant_id: str) -> tuple[dict, dict]:
    """Return one assessment and its summary, from this tenant's rows only."""
    async with get_tenant_cursor(tenant_id, row_factory=dict_row) as cur:
        await cur.execute("SELECT * FROM app.assessments WHERE id = %s", (assessment_id,))
        assessment = await cur.fetchone()
        if not assessment:
            raise NotFoundError("assessment")
        await cur.execute(
            "SELECT * FROM app.assessment_risks WHERE assessment_id = %s", (assessment_id,)
        )
        risks = await cur.fetchall()
        await cur.execute(
            "SELECT * FROM app.assessment_controls WHERE assessment_id = %s ORDER BY created_at",
            (assessment_id,),
        )
        controls = await cur.fetchall()
    return assessment, build_summary(risks, controls)

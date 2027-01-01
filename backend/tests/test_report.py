"""The summary that step 7 shows, and the PDF report of it."""

import io

import pdfplumber

from app.services.report_pdf import build_report
from app.services.summary import build_summary


def risk(id, name="Refund abuse", likelihood=3, impact=3, applicable=True, source="EXT"):
    return {
        "id": id,
        "name": name,
        "category": "Refunds",
        "source": source,
        "applicable": applicable,
        "taxonomy_risk_id": None,
        "likelihood_score": likelihood,
        "financial_impact": impact,
        "regulatory_impact": 1,
        "legal_impact": 1,
        "customer_impact": 1,
        "reputational_impact": 1,
    }


def control(risk_id, rating, name="Review", type="Detective"):
    return {
        "risk_id": risk_id,
        "name": name,
        "type": type,
        "overall_effectiveness": rating,
        "rationale": "Nobody is named to act on it.",
    }


RISKS = [
    risk("a", "Card fraud", 4, 4),  # Very High before controls
    risk("b", "Promotion abuse", 2, 2),  # Medium before controls
    risk("c", "Ruled out", applicable=False),
]
CONTROLS = [
    control("a", "Effective", "3-D Secure", "Preventive"),
    control("a", "Ineffective", "Dashboard"),
    control("b", "Effective", "Rules engine", "Preventive"),
    control("c", "Ineffective", "Belongs to a ruled-out risk"),
]
QUESTIONS = {"total": 2, "yes": 1, "no": 1, "to_check": [("Do you sell gift cards?", "yes")]}
ASSESSMENT = {"title": "Online Checkout", "status": "complete", "business_unit": "Commerce"}


def text_of(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as document:
        return "\n".join(page.extract_text() for page in document.pages)


def test_the_summary_names_what_decides_each_rating():
    summary = build_summary(RISKS, CONTROLS)
    assert summary["inherent"]["rating"] == "Very High"
    assert [d["title"] for d in summary["inherent"]["drivers"]] == ["Card fraud"]
    assert summary["control"]["rating"] == "Ineffective"
    assert [d["title"] for d in summary["control"]["drivers"]] == ["Dashboard"]
    assert summary["control"]["headline"] == "1 of 3 controls falls short of Effective."
    assert summary["residual"]["rating"] == "Very High"
    assert summary["residual"]["headline"] == (
        "Controls lower 1 of 2 risks. 1 stays High or Very High."
    )
    assert summary["control_types"] == [
        {"name": "Detective", "value": 1},
        {"name": "Preventive", "value": 2},
    ]
    assert summary["counts"] == {
        "risks": 2,
        "controls": 3,
        "high_inherent": 1,
        "weak_control_risks": 1,
    }


def test_an_assessment_without_ratings_says_which_step_is_missing():
    summary = build_summary([risk("a", likelihood=None)], [])
    assert summary["inherent"]["rating"] is None
    assert "step 4" in summary["inherent"]["headline"]
    assert "step 5" in summary["control"]["headline"]
    assert summary["residual"]["spread"] == [{"name": "Not Rated", "value": 1}]
    assert build_report(ASSESSMENT, summary, QUESTIONS).startswith(b"%PDF")


def test_a_risk_without_a_control_is_reported_as_such():
    summary = build_summary([risk("a"), risk("b", "Other")], [control("a", "Effective")])
    assert summary["control"]["headline"] == (
        "All 1 control is rated Effective. 1 risk without a rated control."
    )


def test_a_control_without_a_type_is_counted_once():
    controls = [control("a", "Effective", type=None)]
    summary = build_summary([risk("a")], controls)
    assert summary["control_types"] == [{"name": "Other", "value": 1}]


def test_the_report_holds_the_ratings_and_their_reasons():
    text = text_of(build_report(ASSESSMENT, build_summary(RISKS, CONTROLS), QUESTIONS, demo=True))
    for expected in (
        "Online Checkout",
        "Card fraud",
        "Dashboard",
        "Nobody is named to act on it.",
        "Do you sell gift cards?",
        "Demo report",
        "Sign-off",
    ):
        assert expected in text
    assert "Ruled out" not in text
    assert "Draft" not in text


def test_text_from_people_is_not_read_as_markup():
    """An image tag in a paragraph would make the server open a file or an address."""
    hostile = '<img src="http://example.invalid/x.png"/> <b>not bold'
    risks = [{**risk("a", hostile), "rationale": hostile, "likelihood_rationale": hostile}]
    summary = build_summary(risks, [control("a", "Ineffective", hostile)])
    text = text_of(build_report({**ASSESSMENT, "title": hostile}, summary, QUESTIONS))
    assert "<img src=" in text


def test_very_long_text_still_fits_on_the_pages():
    long = "word " * 5000
    risks = [{**risk("a", long), "rationale": long, "financial_rationale": long}]
    summary = build_summary(risks, [{**control("a", "Ineffective", long), "rationale": long}])
    assert build_report({**ASSESSMENT, "title": long}, summary, QUESTIONS).startswith(b"%PDF")


def test_the_routes_give_the_summary_and_the_report(test_client):
    created = test_client.post("/api/v1/assessments", json={"title": "Réport: a/b"}).json()["id"]
    path = f"/api/v1/assessments/{created}"

    summary = test_client.get(f"{path}/summary")
    assert summary.status_code == 200
    assert summary.json()["counts"]["risks"] == 0

    report = test_client.get(f"{path}/report.pdf")
    assert report.status_code == 200
    assert report.headers["content-type"] == "application/pdf"
    assert report.headers["content-disposition"] == 'attachment; filename="r-port-a-b-report.pdf"'
    assert "Draft" in text_of(report.content)


def test_an_unknown_assessment_has_no_report(test_client):
    path = "/api/v1/assessments/00000000-0000-0000-0000-00000000dead"
    assert test_client.get(f"{path}/summary").status_code == 404
    assert test_client.get(f"{path}/report.pdf").status_code == 404

"""Who may do what, what the audit log records, and where files go. Uses the database."""

import io
import uuid
from types import SimpleNamespace

import openpyxl
import pytest
from limits import parse

from app import limits
from app.main import app
from app.middleware.auth import get_current_user
from app.routes import chat
from tests.conftest import MOCK_AUTH_USER

SCORES = ("financial", "regulatory", "legal", "customer", "reputational")


@pytest.fixture
def sign_in(test_client):
    def switch(**changes):
        app.dependency_overrides[get_current_user] = lambda: {**MOCK_AUTH_USER, **changes}

    return switch


@pytest.fixture
def assessment(test_client):
    return test_client.post("/api/v1/assessments", json={"title": "Audit"}).json()["id"]


def _taxonomy(client, *rows):
    """Upload a taxonomy with these rows. A random description makes each file a new one."""
    new = client.post("/api/v1/taxonomy", json={"name": f"T {uuid.uuid4()}"}).json()["id"]
    book = openpyxl.Workbook()
    book.active.append(["L1 Risk", "L2 Risk", "L3 Risk", "L3 Risk Description", "Source"])
    for l1, l2, name, source in rows:
        book.active.append([l1, l2, name, str(uuid.uuid4()), source])
    data = io.BytesIO()
    book.save(data)
    reply = client.post(
        f"/api/v1/taxonomy/{new}/upload", files={"file": ("t.xlsx", data.getvalue())}
    )
    assert reply.json()["risks"] == len(rows), reply.text
    return new


def _events(client, entity_id):
    found = client.get("/api/v1/admin/audit-logs?limit=200").json()["events"]
    return [e for e in found if entity_id in (e["entity_id"], e["detail"].get("assessment_id"))]


@pytest.mark.parametrize("tenant", [None, ""])
def test_a_person_without_a_tenant_is_refused(test_client, sign_in, tenant):
    sign_in(tenantId=tenant)
    assert test_client.get("/api/v1/assessments").status_code == 403


def test_a_viewer_can_read_but_not_change(test_client, sign_in, assessment):
    sign_in(role="viewer")
    url = f"/api/v1/assessments/{assessment}"
    assert test_client.get(url).status_code == 200
    assert test_client.patch(url, json={"title": "x"}).status_code == 403
    assert test_client.delete(url).status_code == 403
    assert test_client.post("/api/v1/assessments", json={"title": "x"}).status_code == 403
    assert test_client.post("/api/v1/settings", json={"settings": {}}).status_code == 403


def test_a_change_is_logged_and_a_read_is_not(test_client, assessment):
    url = f"/api/v1/assessments/{assessment}"
    test_client.get(url)
    test_client.patch(url, json={"title": "New"})
    test_client.patch(url, json={"title": 5})  # refused, so not logged
    events = _events(test_client, assessment)
    assert [e["event_type"] for e in events] == ["assessment_saved"]
    assert events[0]["actor_id"] == MOCK_AUTH_USER["id"]


def test_a_changed_score_updates_the_rating_and_is_logged(test_client, assessment):
    url = f"/api/v1/assessments/{assessment}/risks"
    body = {"name": "R", "category": "C", "source": "EXT"}
    risk = test_client.post(url, json=body).json()["id"]
    scores = {"likelihood_score": 3, **{f"{name}_impact": 4 for name in SCORES}}
    test_client.patch(f"{url}/{risk}", json=scores)
    assert test_client.get(url).json()[0]["inherent_impact"] == "Very High"
    assert not [e for e in _events(test_client, risk) if e["event_type"].startswith("risk_")]

    test_client.patch(f"{url}/{risk}", json={f"{name}_impact": 1 for name in SCORES})
    assert test_client.get(url).json()[0]["inherent_impact"] == "Medium"
    event = next(e for e in _events(test_client, risk) if e["event_type"] == "risk_downgrade")
    assert event["detail"]["inherent_impact"] == ["Very High", "Medium"]
    assert event["detail"]["financial_impact"] == [4, 1]


def test_the_application_can_not_change_the_audit_log(test_client, assessment):
    import psycopg

    from tests.conftest import TEST_DB_URL

    with psycopg.connect(TEST_DB_URL) as conn:
        conn.execute("SET ROLE rca_app")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM app.audit_logs")


def test_an_uploaded_file_can_be_downloaded_then_deleted(test_client, assessment):
    content = b"%PDF-1.4 a small file"
    name = "../../plan é.pdf"
    reply = test_client.post(
        f"/api/v1/upload?assessment_id={assessment}",
        files={"file": (name, content, "application/pdf")},
    )
    url = f"/api/v1/assessments/{assessment}/documents/{reply.json()['document_id']}"
    assert test_client.get(f"{url}/file").content == content
    assert test_client.delete(url).status_code == 204
    assert test_client.get(f"{url}/file").status_code == 404


def test_a_sample_file_with_external_and_insider_risks_is_imported(test_client, assessment):
    taxonomy = _taxonomy(
        test_client,
        ["External Fraud", "Payment", "R1 - Card", "SHOP"],
        ["Internal Fraud", "Misconduct", "R2 - Refunds", "SHOP"],
    )
    url = f"/api/v1/assessments/{assessment}/risks"
    test_client.post(f"{url}/import-from-taxonomy")
    assert {(r["category"], r["source"]) for r in test_client.get(url).json()} == {
        ("Payment", "EXT"),
        ("Misconduct", "INT"),
    }
    test_client.delete(f"/api/v1/taxonomy/{taxonomy}")


def test_a_step_before_its_turn_is_refused_with_a_reason(test_client, assessment):
    reply = test_client.post(
        "/api/v1/agent/inherent-risk-ratings", json={"assessment_id": assessment}
    )
    assert reply.status_code == 422
    assert "overview" in reply.json()["detail"].lower()


def test_an_approval_can_be_requested(test_client, assessment):
    body = {"type": "override", "reason": "r", "assessment_id": assessment}
    assert test_client.post("/api/v1/admin/approvals", json=body).status_code == 201


@pytest.mark.parametrize(
    ("name", "url"),
    [("ALL_REQUESTS", "/api/v1/settings"), ("MODEL_REQUESTS", "/api/v1/agent/risk-applicability")],
)
def test_too_many_requests_are_refused(test_client, monkeypatch, name, url):
    monkeypatch.setattr(limits, name, parse("3/minute"))
    headers = {"Cookie": f"rca.session_token={uuid.uuid4()}"}
    codes = [test_client.post(url, headers=headers, json={}).status_code for _ in range(4)]
    assert 429 not in codes[:3]
    assert codes[3] == 429


def test_risks_come_from_the_taxonomy_chosen_in_step_1(test_client, assessment):
    chosen = _taxonomy(test_client, ["External Fraud", "Payment", "R1 - Chosen", "SHOP"])
    newest = _taxonomy(test_client, ["External Fraud", "Payment", "R2 - Newest", "SHOP"])
    path = f"/api/v1/assessments/{assessment}"
    test_client.patch(path, json={"risk_sources": [chosen]})
    test_client.post(f"{path}/risks/import-from-taxonomy")
    names = [risk["name"] for risk in test_client.get(f"{path}/risks").json()]
    for made in (chosen, newest):
        test_client.delete(f"/api/v1/taxonomy/{made}")
    assert names == ["R1 - Chosen"]


def test_the_chat_knows_the_assessment(test_client, assessment, monkeypatch):
    asked = []

    def create(messages, **_):
        asked.extend(messages)
        return iter(())

    model = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(chat, "get_client", lambda: model)
    body = {"session_id": "s", "message": "Which risks?", "assessment_id": assessment}
    test_client.post("/api/v1/chat", json=body)
    assert "ASSESSMENT: Audit" in asked[0]["content"]

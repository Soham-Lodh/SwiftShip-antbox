from tests.test_pipeline import fixture, calc, sample
from app.data.ingest import ASOF, stage, DATA
from app.domain.finance import BILL
from uuid import uuid4
import pytest, os, json


def test_evidence_uncertainty():
    rows = [(s, v) for s, v in fixture() if s != "tracking"]
    assert calc(rows)[0]["eligible"] == 0
    rows = [(s, v) for s, v in fixture() if v.get("status") != "Delivered"]
    order = next(x for s, x in rows if s == "erp")
    order.update(
        promised_delivery_at="2027-01-03T00:00:00+00:00", order_status="Confirmed"
    )
    assert calc(rows)[0]["not_due"] == 1 and calc(rows)[0]["eligible"] == 0


def test_shared_shipment():
    rows = fixture()
    order = next(x for s, x in rows if s == "erp")
    rows.append(
        (
            "erp",
            dict(
                order,
                order_id="second",
                shipment_id=order.get("shipment_id", order["order_id"]),
            ),
        )
    )
    assert calc(rows)[0]["billing"] == "0.00"
    assert calc(rows)[0]["eligible"] == 0


@pytest.mark.parametrize(
    "change", [dict(charge_type="Fuel"), dict(invoice_date="2025-01-01T00:00:00+00:00")]
)
def test_fee_review(change):
    rows = fixture()
    bill = next(x for s, x in rows if s == "billing")
    rows.append(("billing", dict(bill, invoice_id="other", **change)))
    report, cases = calc(rows)
    assert report["billing"] == "60.00" and any(
        x["invoice"] == "other" and x["impact"] is None for x in cases
    )


def test_receipt_metadata():
    event = json.loads(sample()["tracking"][1])[0]
    erp = json.loads(sample()["erp"][1])[0]
    _, bad, stats, _ = stage(
        [
            (0, "erp", erp),
            (1, "tracking", event),
            (2, "tracking", dict(event, received_at="2027-01-20T00:00:00Z")),
        ],
        ASOF,
    )
    assert not bad and stats["tracking"]["duplicates"] == 1


def test_general_copilot_guardrails():
    from app.ai.general import general_answer, guardrail

    answer = general_answer("What is SLA?")
    assert answer and "Service Level Agreement" in answer["answer"]
    assert guardrail("What is SLA?") is None
    assert guardrail("Tell me a joke about football")["source"] == "Safety · Scope"
    assert guardrail("This is f***u***c***k bad")["source"] == "Safety · Professional language"


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="local PostgreSQL")
def test_ledger_and_files(monkeypatch):
    from app.api.main import app
    from fastapi.testclient import TestClient

    monkeypatch.setenv("AI_ENABLED", "false")
    c = TestClient(app)
    c.headers["X-Workspace"] = c.post("/api/workspaces").json()["workspace"]
    assert (
        c.post(
            "/api/import?revision=0", files={**sample(), "erp": ("bad.json", b"{")}
        ).status_code
        == 422
    )
    failed = c.get("/api/failed").json()[0]
    assert c.get("/api/failed/" + str(failed["id"])).content == b"{"
    assert c.post("/api/sample?revision=0").is_success

    def view():
        return c.get("/api/dashboard").json()

    data = view()
    assert data["report"]["total"] == "9933.73"
    assert any(
        x["reason"] for x in c.get("/api/evidence?revision=1&order=SS-0007").json()
    )
    bill = next(x for x in data["cases"] if x["type"] == BILL)
    url = "/api/finance/" + bill["id"] + "?revision=1"
    assert c.post(
        url, json=dict(kind="Payment verified", proof="statement 001")
    ).is_success
    entry = dict(kind="Recovered", amount="20.00", proof="credit 020")
    headers = {"Idempotency-Key": str(uuid4())}
    for i in range(2):
        assert c.post(url, json=entry, headers=headers).is_success
    assert c.post(url, json=entry).status_code == 422
    assert (
        c.post(
            url, json={**entry, "amount": bill["impact"], "proof": "above cap"}
        ).status_code
        == 422
    )
    assert view()["report"]["recovery"]["remaining"] == "9913.73"

    def ask(q):
        return c.post("/api/chat?revision=1", json={"question": q}).json()["answer"]

    assert "USD 20.00" in ask("get recovery status")
    assert "eligible" in ask("worst Enterprise SLA performance")
    assert "1169.62" in ask("reduce SLA by 30%")
    event = json.loads(sample()["tracking"][1])[0]
    event.update(order_id="NEW", event_id="new-scan")
    assert c.post("/api/webhook?revision=1", json=event).json()["revision"] == 2
    assert c.post("/api/webhook?revision=2", json=event).json()["revision"] == 2
    assert (
        c.post(
            "/api/append/tracking?revision=2",
            files={"file": ("feed.json", json.dumps([dict(event, event_id="new2")]))},
        ).json()["revision"]
        == 3
    )
    assert c.post(url, json=entry).status_code == 409

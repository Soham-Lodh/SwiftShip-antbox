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
    from app.ai.general import general_answer, guardrail, profane
    from app.ai.assistant import answer as copilot

    answer = general_answer("What is SLA?")
    assert answer and "Service Level Agreement" in answer["answer"]
    assert "Service Level Agreement" in general_answer("what is this sla actually explain that term")["answer"]
    assert general_answer("What is our SLA breach rate?") is None
    assert general_answer("Explain SS-0007 billing overcharge") is None
    assert general_answer("What are the current overcharges?") is None
    assert general_answer("What is the final analysis?") is None
    assert general_answer("What do the orphan records say?") is None
    assert copilot(None, 0, "Who are you?")["mode"] == "SwiftShip"
    assert copilot(None, 0, "What is SLA?")["mode"] == "Guide"
    assert guardrail("What is SLA?") is None
    assert guardrail("Tell me a joke about football")["source"] == "Safety · Scope"
    assert guardrail("This is f***u***c***k bad")["source"] == "Safety · Professional language"
    assert profane("b!tch") and not profane("assignment")


def test_recovery_accounting_helpers():
    from decimal import Decimal as D
    from app.domain.ledger import (
        csv_cell,
        effective_recovery,
        metrics,
        remaining_balance,
        validate_source,
    )

    case = {"impact": "60.00", "credit": "40.00", "credit_ids": ["CN-1"]}
    assert remaining_balance(case, []) == "60.00"
    unlinked = [
        {"kind": "Recovered", "amount": "40.00", "verification": "Operator recorded"}
    ]
    # Unlinked operator recovery is not assumed to overlap the carrier credit.
    assert remaining_balance(case, unlinked) == "20.00"
    assert effective_recovery(case, unlinked) == "80.00"
    linked = [dict(unlinked[0], source_id="CN-1")]
    assert remaining_balance(case, linked) == "60.00"
    assert effective_recovery(case, linked) == "40.00"
    assert remaining_balance(
        case,
        [{"kind": "Recovered", "amount": "40.00", "verification": "Source confirmed", "source_id": "CN-1"}],
    ) == "60.00"
    assert remaining_balance(
        case, [{"kind": "Prevented", "amount": "10.00"}]
    ) == "50.00"
    row = {
        "impact": "20.00",
        "credit": "80.00",
        "gross_impact": "100.00",
        "recovered": "80.00",
        "operator_recovered": "0.00",
        "source_confirmed_recovery": "80.00",
        "prevented": "0.00",
        "remaining": "0.00",
        "unlinked_operator": "0.00",
        "needs_reconciliation": False,
        "approved": False,
        "payment": "Paid",
        "type": BILL,
    }
    assert metrics([row])["rate"] == "80.00"
    assert metrics([row])["gross_identified"] == "100.00"
    settled = dict(row, impact="0.00", recovered="100.00", remaining="0.00")
    assert metrics([settled])["rate"] == "100.00"
    assert csv_cell("=SUM(A1)") == "'=SUM(A1)"
    assert csv_cell("-1") == "'-1"
    assert csv_cell("normal") == "normal"
    credit = {
        "invoice_id": "CN-1",
        "related_invoice_id": "INV-1",
        "transaction_type": "CarrierCredit",
        "payment_status": "Credited",
        "usd": "40.00",
    }
    assert validate_source({"invoice": "INV-1"}, "Recovered", D("40.00"), "CN-1", credit)
    for bad in [
        lambda: validate_source({"invoice": "INV-2"}, "Recovered", D("40.00"), "CN-1", credit),
        lambda: validate_source({"invoice": "INV-1"}, "Recovered", D("30.00"), "CN-1", credit),
        lambda: validate_source({"invoice": "INV-1"}, "Recovered", D("40.00"), "CN-1", credit, D("40.00")),
        lambda: validate_source({"invoice": "INV-1"}, "Recovered", D("40.00"), "CN-1", dict(credit, transaction_type="CarrierCharge")),
        lambda: validate_source({"invoice": "INV-1"}, "Prevented", D("10.00"), "INV-1", dict(credit, transaction_type="CarrierCharge", payment_status="Unpaid")),
    ]:
        with pytest.raises(ValueError):
            bad()


def test_fully_credited_overcharge_is_preserved():
    rows = fixture()
    bill = next(x for s, x in rows if s == "billing")
    rows.append(
        (
            "billing",
            dict(
                bill,
                invoice_id="CN-G",
                transaction_type="CarrierCredit",
                payment_status="Credited",
                related_invoice_id=bill["invoice_id"],
                usd="60.00",
            ),
        )
    )
    report, cases = calc(rows)
    settled = [
        x for x in cases if x["type"] == BILL and x["invoice"] == bill["invoice_id"]
    ]
    assert len(settled) == 1
    assert settled[0]["impact"] == "0.00"
    assert settled[0]["credit"] == "60.00" and settled[0]["gross_impact"] == "60.00"
    assert report["billing"] == "0.00" and report["total"] == "100.00"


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


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="local PostgreSQL")
def test_credit_isolation_and_time_recalculation(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    c = TestClient(app)
    c.headers["X-Workspace"] = c.post("/api/workspaces").json()["workspace"]
    erp = [
        dict(
            order_id="A", customer_name="Alpha", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-10T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        ),
        dict(
            order_id="C", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-31T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        ),
    ]
    tracking = [
        dict(order_id="A", carrier_code="Northstar", event_id="A-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="A", carrier_code="Northstar", event_id="A-E1", status="Delivered", event_timestamp="2026-12-09T04:00:00Z"),
        dict(order_id="C", carrier_code="Northstar", event_id="C-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="C", carrier_code="Northstar", event_id="C-E1", status="InTransit", event_timestamp="2026-12-29T00:00:00Z"),
    ]
    billing = [
        dict(order_id="A", carrier_code="Northstar", invoice_id="INV-A", amount="250", currency="USD", invoice_date="2026-12-11T00:00:00Z", transaction_type="CarrierCharge", payment_status="Paid"),
        dict(order_id="A", carrier_code="Northstar", invoice_id="CN-A", amount="40", currency="USD", invoice_date="2026-12-12T00:00:00Z", transaction_type="CarrierCredit", payment_status="Credited", related_invoice_id="INV-A"),
    ]
    files = {
        "erp": ("erp.json", json.dumps(erp).encode()),
        "tracking": ("tracking.json", json.dumps(tracking).encode()),
        "billing": ("billing.json", json.dumps(billing).encode()),
    }
    assert c.post("/api/import?revision=0&confirm=true", files=files).is_success
    data = c.get("/api/dashboard").json()
    assert not any(x["order"] == "C" for x in data["cases"])
    bill = next(x for x in data["cases"] if x["order"] == "A" and x["type"] == BILL)
    assert bill["impact"] == "60.00" and bill["credit"] == "40.00"
    exported = c.get("/api/export/cases.csv?revision=1")
    assert exported.status_code == 200 and exported.text.startswith("order,type,")
    assert "A,Billing overcharge" in exported.text
    url = "/api/finance/" + bill["id"] + "?revision=1"
    assert c.post(url, json=dict(kind="Payment verified", proof="statement A")).is_success
    assert c.post(url, json=dict(kind="Recovered", amount="40.00", proof="operator A")).is_success
    recovery = c.get("/api/dashboard").json()["report"]["recovery"]
    # The operator amount is not linked to CN-A, so it stays distinct and is
    # flagged for reconciliation rather than merged into the carrier credit.
    assert recovery["remaining"] == "20.00"
    assert (
        recovery["recovered"] == "80.00"
        and recovery["operator_recorded"] == "40.00"
        and recovery["source_confirmed"] == "40.00"
    )
    assert recovery["gross_identified"] == "100.00" and recovery["rate"] == "80.00"
    assert recovery["needs_reconciliation"] == 1
    assert c.post(url, json=dict(kind="Recovered", amount="30.00", proof="bad credit", verification="Source confirmed", source_id="CN-A")).status_code == 422
    assert c.post(url, json=dict(kind="Recovered", amount="40.00", proof="source A", verification="Source confirmed", source_id="CN-A")).is_success
    recovery = c.get("/api/dashboard").json()["report"]["recovery"]
    assert recovery["remaining"] == "20.00"
    assert recovery["recovered"] == "80.00" and recovery["source_confirmed"] == "40.00"
    assert c.post("/api/actions/" + bill["id"] + "?revision=1", json=dict(action="Escalated", note="review")).is_success
    assert c.get("/api/dashboard").json()["audit"]

    assert c.post("/api/reevaluate?revision=1&as_of=2027-01-02T00:00:00Z").json()["revision"] == 2
    moved = c.get("/api/dashboard").json()
    assert any(x["order"] == "C" and x["type"] == "SLA breach" for x in moved["cases"])
    assert any(x["order"] == "C" and x["type"] == "Stalled shipment" for x in moved["cases"])
    assert moved["audit"] and moved["report"]["recovery"]["recovered"] == "80.00"

    assert c.post(
        "/api/import?revision=2&confirm=true",
        files=sample("golden"),
        data={"as_of": "2027-01-02T00:00:00Z"},
    ).is_success
    replaced = c.get("/api/dashboard").json()
    assert replaced["report"]["total"] == "160.00"
    assert replaced["report"]["recovery"]["recovered"] == "0.00"
    assert replaced["report"]["recovery"]["remaining"] == "160.00"
    assert not replaced["audit"]


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="local PostgreSQL")
def test_fully_credited_case_and_csv_guards(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    c = TestClient(app)
    c.headers["X-Workspace"] = c.post("/api/workspaces").json()["workspace"]
    erp = [
        dict(
            order_id="A", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-10T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        )
    ]
    tracking = [
        dict(order_id="A", carrier_code="Northstar", event_id="A-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="A", carrier_code="Northstar", event_id="A-E1", status="Delivered", event_timestamp="2026-12-09T04:00:00Z"),
    ]
    billing = [
        dict(order_id="A", carrier_code="Northstar", invoice_id="INV-A", amount="250", currency="USD", invoice_date="2026-12-11T00:00:00Z", transaction_type="CarrierCharge", payment_status="Paid"),
        dict(order_id="A", carrier_code="Northstar", invoice_id="CN-A", amount="100", currency="USD", invoice_date="2026-12-12T00:00:00Z", transaction_type="CarrierCredit", payment_status="Credited", related_invoice_id="INV-A"),
    ]
    files = {
        "erp": ("erp.json", json.dumps(erp).encode()),
        "tracking": ("tracking.json", json.dumps(tracking).encode()),
        "billing": ("billing.json", json.dumps(billing).encode()),
    }
    assert c.post("/api/import?revision=0&confirm=true", files=files).is_success
    data = c.get("/api/dashboard").json()
    bill = next(x for x in data["cases"] if x["order"] == "A" and x["type"] == BILL)
    assert bill["impact"] == "0.00" and bill["credit"] == "100.00"
    assert bill["financial_status"]=="Fully credited"
    assert data["report"]["charges"]==0 and data["report"]["recovery"]["credited_count"]==1
    assert not data["report"]["top"]
    assert bill["gross_impact"] == "100.00" and bill["recovered"] == "100.00"
    recovery = data["report"]["recovery"]
    assert recovery["gross_identified"] == "100.00"
    assert recovery["recovered"] == "100.00" and recovery["rate"] == "100.00"
    assert recovery["remaining"] == "0.00" and recovery["source_confirmed"] == "100.00"
    assert data["report"]["total"] == "0.00"
    url = "/api/finance/" + bill["id"] + "?revision=1"
    assert c.post(url, json=dict(kind="Recovered", amount="10.00", proof="settled")).status_code == 422

    empty = TestClient(app)
    empty.headers["X-Workspace"] = empty.post("/api/workspaces").json()["workspace"]
    response = empty.get("/api/export/cases.csv?revision=0")
    assert response.status_code == 409 and "Import records" in response.json()["detail"]
    assert c.get("/api/export/cases.csv?revision=0").status_code == 409
    assert c.get("/api/export/cases.csv?revision=1").status_code == 200


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="local PostgreSQL")
def test_duplicate_append_cutoff_and_historical_replacement(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    c = TestClient(app)
    c.headers["X-Workspace"] = c.post("/api/workspaces").json()["workspace"]
    erp = [
        dict(
            order_id="C", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2027-01-01T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        )
    ]
    tracking = [
        dict(order_id="C", carrier_code="Northstar", event_id="C-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="C", carrier_code="Northstar", event_id="C-E1", status="InTransit", event_timestamp="2026-12-29T00:00:00Z"),
    ]
    files = {
        "erp": ("erp.json", json.dumps(erp).encode()),
        "tracking": ("tracking.json", json.dumps(tracking).encode()),
        "billing": ("billing.json", b"[]"),
    }
    assert c.post("/api/import?revision=0&confirm=true", files=files).is_success
    generic = c.get("/api/dashboard").json()
    assert not any(x["order"] == "C" for x in generic["cases"])
    batch = [dict(order_id="C", carrier_code="Northstar", event_id="C-E2", status="InTransit", event_timestamp="2026-12-29T12:00:00Z")]
    feed = {"file": ("feed.json", json.dumps(batch).encode())}
    first = c.post("/api/append/tracking?revision=1", files=feed)
    assert first.status_code == 200 and first.json()["revision"] == 2
    assert not any(x["order"] == "C" for x in c.get("/api/dashboard").json()["cases"])
    second = c.post(
        "/api/append/tracking?revision=2&as_of=2027-01-03T00:00:00Z", files=feed
    )
    assert second.status_code == 200 and second.json()["revision"] == 3
    moved = c.get("/api/dashboard").json()
    assert any(x["order"] == "C" and x["type"] == "SLA breach" for x in moved["cases"])
    assert any(x["order"] == "C" and x["type"] == "Stalled shipment" for x in moved["cases"])
    replaced = c.post(
        "/api/import?revision=3&confirm=true",
        files=sample("golden"),
        data={"as_of": "2026-12-10T00:00:00Z"},
    )
    assert replaced.status_code == 200 and replaced.json()["revision"] == 4
    final = c.get("/api/dashboard").json()
    assert final["report"]["total"] == "160.00"
    assert final["asof"].startswith("2026-12-10T00:00:00")


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="local PostgreSQL")
def test_prevented_and_csv_guards(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    c = TestClient(app)
    c.headers["X-Workspace"] = c.post("/api/workspaces").json()["workspace"]
    erp = [
        dict(
            order_id="E", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-10T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        ),
        dict(
            order_id="-X", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-10T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        ),
        dict(
            order_id="F", customer_name="Gamma", customer_tier="Standard",
            carrier_code="Northstar", created_at="2026-12-01T00:00:00Z",
            promised_delivery_at="2026-12-10T00:00:00Z", order_status="Confirmed",
            currency="USD", order_value="1000", contracted_shipping_rate="150",
        ),
    ]
    tracking = [
        dict(order_id="E", carrier_code="Northstar", event_id="E-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="E", carrier_code="Northstar", event_id="E-E1", status="Delivered", event_timestamp="2026-12-09T04:00:00Z"),
        dict(order_id="F", carrier_code="Northstar", event_id="F-E0", status="PickedUp", event_timestamp="2026-12-01T04:00:00Z"),
        dict(order_id="F", carrier_code="Northstar", event_id="F-E1", status="Delivered", event_timestamp="2026-12-09T04:00:00Z"),
    ]
    billing = [
        dict(order_id="E", carrier_code="Northstar", invoice_id="E-B", amount="250", currency="USD", invoice_date="2026-12-11T00:00:00Z", transaction_type="CarrierCharge", payment_status="Unpaid"),
        dict(order_id="F", carrier_code="Northstar", invoice_id="F-B", amount="250", currency="USD", invoice_date="2026-12-11T00:00:00Z", transaction_type="CarrierCharge", payment_status="Paid"),
        dict(order_id="F", carrier_code="Northstar", invoice_id="CN-F", amount="40", currency="USD", invoice_date="2026-12-12T00:00:00Z", transaction_type="CarrierCredit", payment_status="Credited", related_invoice_id="F-B"),
    ]
    files = {
        "erp": ("erp.json", json.dumps(erp).encode()),
        "tracking": ("tracking.json", json.dumps(tracking).encode()),
        "billing": ("billing.json", json.dumps(billing).encode()),
    }
    assert c.post("/api/import?revision=0&confirm=true", files=files).is_success
    data = c.get("/api/dashboard").json()
    bill = next(x for x in data["cases"] if x["order"] == "E" and x["type"] == BILL)
    assert bill["payment"] == "Unpaid" and bill["impact"] == "100.00"
    url = "/api/finance/" + bill["id"] + "?revision=1"
    assert c.post(url, json=dict(kind="Unpaid verified", proof="statement E")).is_success
    blocked = c.post(url, json=dict(kind="Prevented", amount="20.00", proof="unpaid is not prevented"))
    assert blocked.status_code == 422 and "not a prevented expense" in blocked.json()["detail"]
    refreshed = c.get("/api/dashboard").json()
    assert next(x for x in refreshed["cases"] if x["id"] == bill["id"])["prevented"] == "0.00"
    linked_bill = next(x for x in refreshed["cases"] if x["order"] == "F" and x["type"] == BILL)
    linked_url = "/api/finance/" + linked_bill["id"] + "?revision=1"
    assert c.post(linked_url, json=dict(kind="Payment verified", proof="statement F")).is_success
    assert c.post(
        linked_url,
        json=dict(kind="Recovered", amount="40.00", proof="linked operator F", source_id="CN-F"),
    ).is_success
    linked = next(
        x
        for x in c.get("/api/dashboard").json()["cases"]
        if x["id"] == linked_bill["id"]
    )
    assert linked["remaining"] == "60.00" and linked["recovered"] == "40.00"
    assert linked["operator_recovered"] == "0.00"
    assert linked["source_confirmed_recovery"] == "40.00"
    assert linked["needs_reconciliation"] is False
    exported = c.get("/api/export/cases.csv?revision=1")
    assert exported.status_code == 200 and exported.text.startswith("order,type,")
    assert "'-X,Orphan or conflict" in exported.text
    assert c.get("/api/export/cases.csv?revision=0").status_code == 409
    empty = TestClient(app)
    empty.headers["X-Workspace"] = empty.post("/api/workspaces").json()["workspace"]
    assert empty.get("/api/export/cases.csv?revision=0").status_code == 409

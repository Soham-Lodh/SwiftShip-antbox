import os, pytest, httpx
from datetime import timedelta
from app.data.ingest import *
from app.domain.finance import *
from unittest.mock import patch


def sample(name="golden", ext="json"):
    return {
        s: (s + "." + ext, (DATA / "samples" / name / (s + "." + ext)).read_bytes())
        for s in schema
    }


def process(files):
    rows = [(s, r) for s, (name, b) in files.items() for r in parse(s, name, b)]
    return stage([(i, *v) for i, v in enumerate(rows)], ASOF)


@pytest.mark.parametrize(
    "name", ["golden", "clean", "dirty", "replacement", "schema_drift"]
)
def test_formats(name):
    a, b = process(sample(name)), process(sample(name, "csv"))
    assert a[-1] == b[-1]
    if name != "golden":
        for s, n in zip(schema, [150, 450, 180]):
            assert a[2][s]["accepted"] >= n


@pytest.mark.parametrize(
    "content", [b"{", b'[{"a":1,"a":2}]', b"[{}]", b'{"records":"x"}']
)
def test_bad_json(content):
    with pytest.raises(ValueError):
        parse("erp", "t.json", content)


def test_headers():
    with pytest.raises(ValueError):
        parse("erp", "x.csv", b"orderId,order_id\n1,2")
    assert money("1.005", "USD", "value") == "1.01"
    assert money("120", "GBP", "value") == "150.00"
    with pytest.raises(ValueError):
        stamp("01/02/2025")


def fixture():
    return [(x["s"], json.loads(x["p"])) for x in process(sample())[0]]


def calc(rows):
    cases, orders = reconcile(rows, ASOF, set())
    return summary(cases, orders, {}), cases


def test_golden():
    r, c = calc(fixture())
    assert r["total"] == "160.00" and r["billing"] == "60.00" and r["breaches"] == 1
    assert len([x for x in c if x["email"]]) == 2


def test_boundary():
    rows = fixture()
    order = next(x for s, x in rows if s == "erp")
    for s, x in rows:
        if s == "billing":
            x["usd"] = "151"
        if x.get("status") == "Delivered":
            x["event_timestamp"] = order["promised_delivery_at"]
    assert calc(rows)[0]["total"] == "0.00"
    rows = [(s, x) for s, x in rows if x.get("status") != "Delivered"]
    active = next(x for s, x in rows if x.get("status") == "InTransit")
    active["event_timestamp"] = "2026-12-28T00:00:00+00:00"
    assert len(calc(rows)[1]) == 1
    active["event_timestamp"] = "2026-12-27T23:59:59+00:00"
    assert len(calc(rows)[1]) == 2 and calc(rows)[0]["total"] == "100.00"


def test_duplicate_refund_credit():
    rows = fixture()
    b = next(x for s, x in rows if s == "billing")
    rows.extend(
        [
            ("billing", dict(b, invoice_id="Z")),
            ("billing", dict(b, transaction_type="CustomerRefundClaim", usd="120")),
            (
                "billing",
                dict(
                    b,
                    transaction_type="CarrierCredit",
                    usd="15",
                    payment_status="Credited",
                    related_invoice_id="Z",
                ),
            ),
        ]
    )
    assert calc(rows)[0]["total"] == "375.00"
    next(x for s, x in rows if s == "erp")["order_status"] = "Cancelled"
    assert calc(rows)[0]["total"] == "405.00"


@pytest.mark.parametrize(
    "codes,expected",
    [
        ([500, 502, 200], 3),
        ([429], 1),
        ([403, 200], 2),
        ([404, 200], 2),
        ([400], 1),
        ([500, 500, 500, 200], 4),
    ],
)
def test_provider(monkeypatch, codes, expected):
    import app.ai.assistant as ai

    for k, v in dict(
        AI_ENABLED="true", GEMINI_API_KEYS="alpha,beta", GEMINI_MODELS="first,second"
    ).items():
        monkeypatch.setenv(k, v)
    ai.cool.clear()
    with patch.object(
        ai.httpx,
        "post",
        side_effect=[httpx.Response(x, json={"ok": True}) for x in codes],
    ) as post, patch.object(ai.time, "sleep"):
        result = ai.Provider().call("generateContent", {}, ["first", "second"])
        assert post.call_count == expected and bool(result) == (200 in codes)
        if codes[0] == 429:
            assert ai.Provider().call("generateContent", {}, ["first"]) is None
    ai.cool.clear()


def test_grounding():
    from app.ai.assistant import select

    class Fake:
        def call(self, *args):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": "read_evidence",
                                        "args": {"ids": ["USD 900"]},
                                    }
                                }
                            ]
                        }
                    }
                ]
            }

    assert select(Fake(), "total", {"summary": "USD 5"}) == []


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="Use isolated PostgreSQL")
def test_api(monkeypatch):
    from app.api.main import app
    from fastapi.testclient import TestClient
    import app.ai.assistant as ai

    monkeypatch.setenv("AI_ENABLED", "false")
    a = TestClient(app)
    assert a.get("/api/ready").status_code == 200
    w = a.post("/api/workspaces").json()["workspace"]
    w2 = a.post("/api/workspaces").json()["workspace"]
    a.headers.update({"X-Workspace": w})

    def view():
        return a.get("/api/dashboard").json()

    def upload(name, rev=1):
        return a.post(
            "/api/import?confirm=true&revision=" + str(rev), files=sample(name)
        )

    assert view() == dict(revision=0, report=None)
    assert a.post("/api/chat?revision=0", json={"question": "total"}).status_code == 422
    assert a.post("/api/simulate?revision=0").status_code == 422
    assert a.post("/api/import?revision=0", files=sample("dirty")).status_code == 200
    assert view()["report"] is None
    stages = [
        json.loads(x)
        for x in a.post(
            "/api/import?revision=0&stream=true&confirm=true", files=sample("dirty")
        ).text.splitlines()
    ]
    assert len(stages) == 8 and stages[-1]["result"]["revision"] == 1
    assert view()["report"]["total"] == "9933.73"
    follow = a.post(
        "/api/chat?revision=1",
        json={
            "question": "What about Atlas?",
            "history": [{"question": "total at risk", "answer": "untrusted USD 200"}],
        },
    )
    assert "2190.76" in follow.json()["answer"]
    assert upload("dirty").json()["revision"] == 1
    assert upload("fatal_invalid").status_code == 422 and view()["revision"] == 1
    assert a.get("/api/dashboard?carrier=ATLAS").json()["report"]["total"] == "2190.76"
    assert a.get("/api/report.pdf?revision=1").content.startswith(b"%PDF")
    x = view()["cases"][0]
    action = "/api/actions/" + x["id"] + "?revision=1"
    assert a.post(action, json=dict(action="Escalated", note="test")).status_code == 200
    assert a.post("/api/simulate?revision=1").status_code == 200
    assert a.post(action, json=dict(action="Resolved", note="test")).status_code == 409
    assert (
        next(t for t in view()["cases"] if t["id"] == x["id"])["state"] == "Escalated"
    )
    row = view()["errors"][-1]
    path = "/api/replay/" + str(row["n"]) + "?revision=2"
    assert a.post(path, json=row["payload"]).status_code == 422
    assert a.post(path, json=dict(row["payload"], order_value="12")).status_code == 200
    assert a.post(path, json=row["payload"]).status_code == 409
    assert upload("golden", 3).status_code == 200
    assert view()["report"]["total"] == "160.00" and not view()["audit"]
    assert a.get("/api/dashboard", headers={"X-Workspace": w2}).json()["report"] is None
    assert (
        "160.00"
        in a.post("/api/chat?revision=4", json={"question": "total"}).json()["answer"]
    )
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEYS", "fake")
    monkeypatch.setenv("GEMINI_MODELS", "mock")
    monkeypatch.setenv("GEMINI_EMBEDDING_MODEL", "mock")

    def call(self, method, body, models):
        if method == "batchEmbedContents":
            return {"embeddings": [{"values": [1] * 768} for _ in body["requests"]]}
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "functionCall": {
                                    "name": "read_evidence",
                                    "args": {"ids": ["summary"]},
                                }
                            }
                        ]
                    }
                }
            ]
        }

    with patch.object(ai.Provider, "call", call):
        assert (
            "vector"
            in a.post("/api/chat?revision=4", json={"question": "total"}).json()["mode"]
        )


def test_diagnosis_guard(monkeypatch):
    import app.ai.assistant as ai
    from contextlib import nullcontext

    monkeypatch.setattr(ai, "scoped", lambda *args: nullcontext())
    monkeypatch.setattr(ai, "enabled", lambda: True)
    with patch.object(ai, "sql") as query, patch.object(ai.Provider, "call") as call:
        query.return_value.scalar.return_value = calc(fixture())[1][0]
        call.return_value = {
            "candidates": [{"content": {"parts": [{"text": '"Wrong case USD 500"'}]}}]
        }
        assert ai.compose(None, 1, "case")["mode"] == "Evidence template"

        def safe(method, body, models):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        body["generationConfig"]["responseSchema"][
                                            "enum"
                                        ][0]
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

        call.side_effect = safe
        assert "USD 100.00" in ai.compose(None, 1, "case")["text"]


def test_embedding_fallback_models_are_separate(monkeypatch):
    import app.ai.assistant as ai

    monkeypatch.setenv("GEMINI_EMBEDDING_MODEL", " a, b, b ")
    with patch.object(ai, "search_model", side_effect=[[], ["summary"]]) as calls:
        assert ai.retrieve(None, 1, "risk", None) == ["summary"]
        assert [x.args[-1] for x in calls.call_args_list] == ["a", "b"]


def test_invalid_stream_preserves_snapshot(monkeypatch):
    if os.environ.get("RUN_DB_TESTS") != "1":
        pytest.skip("Use isolated PostgreSQL")
    from app.api.main import app
    from fastapi.testclient import TestClient

    a = TestClient(app)
    w = a.post("/api/workspaces").json()["workspace"]
    a.headers.update({"X-Workspace": w})
    assert (
        a.post(
            "/api/import?revision=0&confirm=true", files=sample("golden")
        ).status_code
        == 200
    )
    with patch("app.services.service.pdf", side_effect=RuntimeError("no PDF")):
        events = a.post(
            "/api/import?revision=1&confirm=true&stream=true", files=sample("dirty")
        ).text.splitlines()
    assert "error" in json.loads(events[-1])
    data = a.get("/api/dashboard").json()
    assert data["revision"] == 1 and data["report"]["total"] == "160.00"


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="isolated PostgreSQL")
def test_write_races_and_chat(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from uuid import uuid4
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    client = TestClient(app)

    def key():
        return {"Idempotency-Key": str(uuid4())}

    def race(f):
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(f, range(2)))

    creation = key()
    workspaces = race(
        lambda _: client.post("/api/workspaces", headers=creation).json()["workspace"]
    )
    assert workspaces[0] == workspaces[1]
    client.headers.update({"X-Workspace": workspaces[0]})
    token = key()
    results = race(
        lambda _: client.post(
            "/api/import?revision=0&confirm=true", headers=token, files=sample("dirty")
        )
    )
    assert [x.json()["revision"] for x in results] == [1, 1]
    assert (
        client.post(
            "/api/import?revision=0&confirm=true", headers=token, files=sample("golden")
        ).status_code
        == 409
    )

    def ask(q, h=None):
        return client.post(
            "/api/chat?revision=1", json={"question": q, "history": h or []}
        ).json()

    assert "9,933.73" in ask("What is the final analysis")["answer"]
    q = "What the orphan records say"
    response = ask(q)
    assert "6 records" in response["answer"] and "USD 322.00" in response["answer"]
    assert len(response["cases"]) == 6 and all(
        x["reason"].startswith("No ERP match") for x in response["cases"]
    )
    assert (
        "unmatched bills"
        in ask("what to do now", [{"question": q, "answer": response["answer"]}])[
            "answer"
        ]
    )
    assert "SwiftShip" in ask("who are you")["answer"]
    case = client.get("/api/dashboard").json()["cases"][0]
    url = "/api/actions/" + case["id"] + "?revision=1"
    token = key()
    outcomes = race(
        lambda _: client.post(
            url,
            headers=token,
            json={"action": "Escalated", "expected": "Open", "note": "investigate"},
        )
    )
    assert all(x.status_code == 200 for x in outcomes)
    assert len(client.get("/api/dashboard").json()["audit"]) == 1
    assert (
        client.post(
            url,
            headers=key(),
            json={"action": "Resolved", "expected": "Open", "note": "stale"},
        ).status_code
        == 409
    )
    statuses = race(
        lambda _: client.post("/api/simulate?revision=1", headers=key()).status_code
    )
    assert sorted(statuses) == [200, 409]
    assert client.get("/api/dashboard").json()["revision"] == 2


def test_same_question_shares_only_inflight_work():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    import app.core.writes as writes

    waiting = Event()
    release = Event()
    executions = []

    class Observed(writes.Future):
        def result(self, *args, **kwargs):
            waiting.set()
            return super().result(*args, **kwargs)

    def compute():
        executions.append(1)
        assert release.wait(3)
        return "ok"

    with patch.object(writes, "Future", Observed), ThreadPoolExecutor(
        max_workers=2
    ) as pool:
        jobs = [
            pool.submit(writes.shared_read, ["session", 1, "question"], compute)
            for _ in range(2)
        ]
        assert waiting.wait(2)
        release.set()
        assert all(f.result() == "ok" for f in jobs)
    assert len(executions) == 1
    assert not writes._flights


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="isolated PostgreSQL")
def test_case_drafts_and_explanations(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.main import app

    monkeypatch.setenv("AI_ENABLED", "false")
    client = TestClient(app)
    client.headers.update(
        {"X-Workspace": client.post("/api/workspaces").json()["workspace"]}
    )
    assert client.post(
        "/api/import?revision=0&confirm=true", files=sample("dirty")
    ).is_success
    data = client.get("/api/dashboard").json()
    assert len(data["cases"]) == 122
    for item in data["cases"]:
        subject, body = item["email"].split("\n\n", 1)
        assert (
            subject.startswith("Subject: ")
            and item["order"] in subject
            and body.strip()
        )
        if item["type"] in (SLA, STALL):
            assert "USD" not in body
        if item["type"] == CONFLICT:
            assert "Operations team" in body
    for item in data["report"]["top"]:
        response = client.post("/api/diagnosis/" + item["id"] + "?revision=1").json()
        assert item["order"] in response["text"] and "Next step:" in response["text"]

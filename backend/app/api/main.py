import csv
from app.domain import ledger
from app.data import provenance
from app.data.ingest import parse, digest
from app.core.db import get_engine, scope, sql
from app.services.service import current, read, dashboard, publish, history, log
from app.data.ingest import ASOF, DATA, schema, stamp, require
from fastapi import (
    FastAPI,
    File,
    UploadFile,
    Form,
    Header,
    Depends,
    HTTPException,
    Request,
    Response,
)
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.gzip import GZipMiddleware
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import BoundedSemaphore
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel, Field
from uuid import uuid4, UUID
import os, io, zipfile, time, json
from collections import deque, defaultdict
from app.ai import assistant
import hashlib
from app.core.writes import once, remember, shared_read
from app.services.scenarios import estimate_savings

KEY = Header(None, alias="Idempotency-Key")

app = FastAPI(title="SwiftShip")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip().rstrip("/")
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Workspace", "Idempotency-Key"],
)
app.add_middleware(GZipMiddleware, minimum_size=4096, compresslevel=4)
workers = ThreadPoolExecutor(max_workers=3)
capacity = BoundedSemaphore(6)
hits = defaultdict(deque)


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        if not request.headers.get("content-length", "").isdigit() or int(
            request.headers["content-length"]
        ) > (
            15100000
            if request.url.path.endswith("/import")
            else 5100000 if request.url.path.startswith("/api/append/") else 64000
        ):
            return JSONResponse({"detail": "Missing length or request too large"}, 413)
        q = hits[
            (
                request.client.host if request.client else "unknown",
                (
                    request.url.path.split("/")[2]
                    if request.url.path.startswith("/api/")
                    else "other"
                ),
            )
        ]
        now = time.monotonic()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= 20:
            return JSONResponse({"detail": "Try again in one minute"}, 429)
        q.append(now)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(ValueError)
async def invalid(request, e):
    return JSONResponse({"detail": str(e)[:240]}, 422)


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, e):
    return JSONResponse(
        {"detail": "Database unavailable. Check connectivity and migrations."}, 503
    )


def session():
    with get_engine().begin() as c:
        scope(c)
        yield c


def workspace(x_workspace: UUID = Header()):
    return x_workspace


DB = Depends(session, scope="function")
W = Depends(workspace)


@app.get("/", include_in_schema=False)
def index():
    return {"service": "SwiftShip", "health": "/api/health", "ready": "/api/ready"}


@app.get("/api/health")
def health():
    return {"status": "ok", "aiConfigured": assistant.enabled()}


@app.get("/api/ready")
def ready(c=DB):
    sql(c, "select 1 from knowledge limit 1")
    return health()


@app.get("/api/schema")
def guide():
    return schema


@app.get("/api/samples")
def samples():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in DATA.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(DATA))
    return Response(
        out.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=SwiftShip.zip"},
    )


@app.get("/api/templates/{source}.{ext}")
def template(source: str, ext: str):
    require(source in schema and ext in ("csv", "json"), "Unknown template")
    return Response(
        (DATA / "templates" / f"{source}.{ext}").read_bytes(),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={source}.{ext}"},
    )


@app.post("/api/workspaces")
def create(c=DB, key: UUID | None = KEY):
    w = uuid4()
    sql(c, "select pg_advisory_xact_lock(14574023)")
    sql(c, "delete from workspace where touched<now()-interval '7 days'")
    if key:
        saved = sql(
            c,
            "select result from write_receipts where token=:k and fingerprint='create'",
            k=key,
        ).scalar()
        if saved:
            return saved
    if sql(c, "select count(*) from workspace").scalar() >= 250:
        raise HTTPException(429, "Demo capacity reached")
    sql(c, "insert into workspace(id) values(:w)", w=w)
    return remember(c, w, key, "create", dict(workspace=str(w), revision=0))


def stream_job(task):
    if not capacity.acquire(False):
        raise HTTPException(503, "Import queue busy. Retry shortly.")
    events = Queue()

    def execute():
        try:
            result = task(lambda stage: events.put(dict(stage=stage)))
            events.put(dict(result=result))
        except HTTPException as e:
            events.put(dict(error=e.detail))
        except ValueError as e:
            events.put(dict(error=str(e)[:240]))
        except Exception:
            events.put(
                dict(
                    error="Processing failed. Refresh to check your last saved revision."
                )
            )
        finally:
            capacity.release()
            events.put(None)

    workers.submit(execute)

    def lines():
        for item in iter(events.get, None):
            yield json.dumps(item) + "\n"

    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={"X-Accel-Buffering": "no", "Content-Encoding": "identity"},
    )


@app.post("/api/import")
def upload(
    revision: int,
    erp: UploadFile,
    tracking: UploadFile,
    billing: UploadFile,
    as_of: str = Form(ASOF),
    confirm: bool = False,
    stream: bool = False,
    key: UUID | None = KEY,
    w=W,
):
    files = {
        s: (f.filename or "", f.file.read(5000001))
        for s, f in zip(schema, [erp, tracking, billing])
    }

    def process(progress):
        try:
            with get_engine().begin() as c:
                scope(c)

                def save():
                    return publish(
                        c,
                        w,
                        revision,
                        files,
                        stamp(as_of),
                        preview=not confirm,
                        progress=progress,
                    )

                if not confirm:
                    return save()
                identity = [
                    (s, name, hashlib.sha256(b).hexdigest())
                    for s, (name, b) in files.items()
                ]
                return once(c, w, key, ["import", revision, as_of, identity], save)
        except ValueError as exc:
            with get_engine().begin() as c:
                scope(c)
                current(c, w, revision, True)
                source = str(exc).partition(" • ")[0]
                if source == "No valid ERP orders":
                    source = "erp"
                if source in files:
                    provenance.retain(c, w, source, *files[source], str(exc))
                history(c, w, "Validation failed", revision, {})
            raise

    return stream_job(process) if stream else process(lambda _: None)


@app.get("/api/dashboard")
def view(carrier: str = "", tier: str = "", kind: str = "", w=W, c=DB):
    sql(c, "set transaction isolation level repeatable read")
    return dashboard(c, w, carrier, tier, kind)


@app.get("/api/export/cases.csv")
def export_cases(
    revision: int,
    carrier: str = "",
    tier: str = "",
    kind: str = "",
    w=W,
    c=DB,
):
    sql(c, "set transaction isolation level repeatable read")
    active = current(c, w, revision)
    if not active.revision:
        raise HTTPException(409, "Import records before exporting")
    data = dashboard(c, w, carrier, tier, kind)
    if not data.get("report"):
        raise HTTPException(409, "Import records before exporting")
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "order",
            "type",
            "carrier",
            "tier",
            "impact_usd",
            "state",
            "payment",
            "confirmed_remaining_usd",
            "projected_remaining_usd",
            "financial_status",
            "invoice",
            "detail",
        ]
    )
    for x in data["cases"]:
        writer.writerow(
            [
                ledger.csv_cell(x["order"]),
                ledger.csv_cell(x["type"]),
                ledger.csv_cell(x["carrier"]),
                ledger.csv_cell(x["tier"]),
                x["impact"] if x["impact"] is not None else "",
                ledger.csv_cell(x["state"]),
                ledger.csv_cell(x.get("payment", "Unknown")),
                x["confirmed_remaining"],
                x["projected_remaining"],
                x["financial_status"],
                ledger.csv_cell(x.get("invoice") or ""),
                ledger.csv_cell(x["detail"]),
            ]
        )
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=SwiftShip-exceptions-r"
            + str(data["revision"])
            + ".csv"
        },
    )


@app.get("/api/report.pdf")
def download(revision: int, w=W, c=DB):
    pdf = sql(
        c, "select pdf from reports where w=:w and revision=:r", w=w, r=revision
    ).scalar()
    if not pdf:
        raise HTTPException(409, "Refresh report")
    return Response(bytes(pdf), media_type="application/pdf")


@app.get("/api/evidence")
def evidence(order: str, revision: int, w=W, c=DB):
    current(c, w, revision, True)
    return provenance.evidence(c, w, order)


@app.post("/api/finance/{entity}")
def finance(
    entity: str, revision: int, item: ledger.Entry, w=W, c=DB, key: UUID | None = KEY
):
    def save():
        current(c, w, revision, True)
        return ledger.record(c, w, revision, entity, item)

    return once(
        c, w, key, ["finance", revision, entity, item.model_dump(mode="json")], save
    )


class Link(BaseModel):
    source_id: str = Field(min_length=1, max_length=120)


@app.post("/api/finance/{entity}/link/{entry_id}")
def link(
    entity: str,
    entry_id: int,
    item: Link,
    revision: int,
    w=W,
    c=DB,
    key: UUID | None = KEY,
):
    def save():
        current(c, w, revision, True)
        ledger.link_credit(c, w, entity, entry_id, item.source_id)
        log(
            c,
            w,
            revision,
            f"Settlement {entry_id}",
            "Credit linked",
            "Operator recorded",
            f"{entity} · {item.source_id}",
        )
        return dict(message="Credit linked to the original recovery")

    return once(c, w, key, ["link", revision, entity, entry_id, item.source_id], save)


@app.get("/api/history")
def archived(revision: int, w=W, c=DB):
    active = str(current(c, w, revision, True).dataset)
    return read(
        c,
        w,
        """select dataset,revision,entity,at,action,note from audit where w=:w and dataset<>:d
    union all select dataset,revision,entity,created,kind,concat(proof,' · USD ',amount,' · ',verification,' ',source_id)
    from settlements where w=:w and dataset<>:d order by at desc""",
        d=active,
    )


@app.get("/api/failed")
def failures(c=DB, w=W):
    return read(
        c,
        w,
        "select id,source,filename,created,digest,reason from failed_files where w=:w order by id desc",
    )


@app.get("/api/failed/{ident}")
def failed(ident: int, c=DB, w=W):
    data = sql(
        c, "select body from failed_files where w=:w and id=:i", w=w, i=ident
    ).scalar()
    if data is None:
        raise HTTPException(404, "File unavailable")
    return Response(
        bytes(data),
        media_type="application/octet-stream",
        headers={"Content-Disposition": "attachment; filename=failed-upload.bin"},
    )


@app.post("/api/sample")
def sample(revision: int, stream: bool = False, w=W, key: UUID | None = KEY):
    require(revision == 0, "Use an empty workspace for samples")
    files = {
        s: (s + ".csv", (DATA / "samples" / "dirty" / (s + ".csv")).read_bytes())
        for s in schema
    }

    def process(progress):
        with get_engine().begin() as c:
            scope(c)
            return once(
                c, w, key, ["sample"],
                lambda: publish(c, w, 0, files, progress=progress),
            )

    return stream_job(process) if stream else process(lambda _: None)


@app.post("/api/append/{source}")
def append(
    source: str,
    revision: int,
    file: UploadFile,
    as_of: str | None = None,
    c=DB,
    w=W,
    key: UUID | None = KEY,
):
    require(source in schema, "Unknown source")
    name = file.filename or ""
    body = file.file.read(5000001)
    try:
        items = parse(source, name, body)
    except (ValueError, csv.Error, RecursionError, OverflowError) as exc:
        current(c, w, revision, True)
        provenance.retain(c, w, source, name, body, str(exc))
        return JSONResponse({"detail": str(exc)[:160]}, status_code=422)
    return once(
        c,
        w,
        key,
        ["append", revision, source, digest(items), stamp(as_of) if as_of else None],
        lambda: publish(c, w, revision, at=as_of, append=(source, items)),
    )


@app.post("/api/webhook")
def webhook(
    revision: int,
    event: dict,
    as_of: str | None = None,
    w=W,
    c=DB,
    key: UUID | None = KEY,
):
    items = parse("tracking", "event.json", json.dumps([event]).encode())
    return once(
        c,
        w,
        key,
        ["tracking", revision, digest(items), stamp(as_of) if as_of else None],
        lambda: publish(c, w, revision, at=as_of, append=("tracking", items)),
    )


@app.post("/api/reevaluate")
def reevaluate(
    revision: int,
    as_of: str | None = None,
    c=DB,
    w=W,
    key: UUID | None = KEY,
):
    return once(
        c,
        w,
        key,
        ["reevaluate", revision, stamp(as_of) if as_of else None],
        lambda: publish(c, w, revision, at=as_of, reevaluate=True),
    )


@app.post("/api/simulate")
def simulate(revision: int, c=DB, w=W, key: UUID | None = KEY):
    return once(
        c,
        w,
        key,
        ["simulate", revision],
        lambda: publish(c, w, revision, simulate=True),
    )


@app.post("/api/replay/{n}")
def replay(n: int, revision: int, payload: dict, c=DB, w=W, key: UUID | None = KEY):
    return once(
        c,
        w,
        key,
        ["replay", revision, n, payload],
        lambda: publish(c, w, revision, repair=(n, payload)),
    )


class Action(BaseModel):
    expected: str | None = None
    action: str
    note: str = Field(max_length=500)


class Scenario(BaseModel):
    billing_reduction: int = Field(default=0, ge=0, le=100)
    sla_reduction: int = Field(default=0, ge=0, le=100)
    orphan_reduction: int = Field(default=0, ge=0, le=100)
    carrier: str = Field(default="", max_length=64)
    tier: str = Field(default="", max_length=32)
    kind: str = Field(default="", max_length=64)


@app.post("/api/scenario")
def scenario(item: Scenario, revision: int, w=W, c=DB):
    current(c, w, revision, True)
    data = dashboard(c, w, item.carrier, item.tier, item.kind)
    value = estimate_savings(
        data["cases"],
        billing=item.billing_reduction,
        sla=item.sla_reduction,
        orphan=item.orphan_reduction,
    )
    return {
        "revision": revision,
        "estimated_savings": value,
        "assumptions": {
            "billing_reduction": item.billing_reduction,
            "sla_reduction": item.sla_reduction,
            "orphan_reduction": item.orphan_reduction,
            "carrier": item.carrier,
            "tier": item.tier,
            "kind": item.kind,
        },
    }


@app.post("/api/actions/{entity}")
def action(entity: str, revision: int, item: Action, c=DB, w=W, key: UUID | None = KEY):
    return once(
        c,
        w,
        key,
        ["action", revision, entity, item.model_dump()],
        lambda: transition(c, w, revision, entity, item),
    )


def transition(c, w, revision, entity, item):
    current(c, w, revision, True)
    x = sql(c, "select payload from cases where w=:w and id=:i", w=w, i=entity).scalar()
    require(x, "Case unavailable")
    prior = (
        sql(
            c,
            """select action from audit where w=:w and entity=:i
               and dataset=(select dataset::text from workspace where id=:w)
               order by seq desc limit 1""",
            w=w,
            i=entity,
        ).scalar()
        or "Open"
    )
    if item.expected is not None and item.expected != prior:
        raise HTTPException(
            409, "Case changed in another request. Refresh before acting."
        )
    require(
        prior != "Resolved"
        and prior != item.action
        and item.action in ["Escalated", "Resolved", "Dispute approved"],
        "Invalid transition",
    )
    require(
        item.action != "Dispute approved" or x["type"] == "Billing overcharge",
        "Only billing cases qualify",
    )
    if item.action == "Dispute approved":
        require(ledger.D(x["impact"] or 0) > 0, "No outstanding dispute")
    log(c, w, revision, entity, item.action, prior, item.note)
    return dict(message=item.action)


class Turn(BaseModel):
    question: str = Field(max_length=600)
    answer: str = Field(max_length=2000)


class Question(BaseModel):
    history: list[Turn] = Field(default_factory=list, max_length=6)
    question: str = Field(min_length=1, max_length=600)


@app.post("/api/guide")
def guide_question(item: Question):
    try:
        return assistant.answer(
            None, 0, item.question, [x.model_dump() for x in item.history]
        )
    except ValueError:
        return dict(
            answer="Upload ERP, tracking and billing files or explore the sample workspace to answer report questions. You can ask about SLA, quarantine or the assignment now.",
            revision=0,
            mode="Guide",
            source="Guide",
            cases=[],
        )


@app.post("/api/chat")
def chat(item: Question, revision: int, w=W):
    return shared_read(
        ["chat", str(w), revision, item.model_dump()],
        lambda: assistant.answer(
            w, revision, item.question, [x.model_dump() for x in item.history]
        ),
    )


@app.post("/api/diagnosis/{case_id}")
def diagnosis(case_id: str, revision: int, w=W):
    return shared_read(
        ["diagnose", str(w), revision, case_id],
        lambda: assistant.compose(w, revision, case_id),
    )

from db import engine, scope, sql
from service import current, read, dashboard, publish, history, log
from ingest import ASOF, DATA, schema, stamp, require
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
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel, Field
from uuid import uuid4, UUID
import os, io, zipfile, time, json
from collections import deque, defaultdict
import assistant

app = FastAPI(title="SwiftShip")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Workspace"],
)
hits = defaultdict(deque)


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        if not request.headers.get("content-length", "").isdigit() or int(
            request.headers["content-length"]
        ) > (15100000 if request.url.path.endswith("/import") else 64000):
            return JSONResponse({"detail": "Missing length or request too large"}, 413)
        q = hits[(request.client.host, request.url.path)]
        now = time.monotonic()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= 20:
            return JSONResponse({"detail": "Try again in one minute"}, 429)
        q.append(now)
    return await call_next(request)


@app.exception_handler(ValueError)
async def invalid(request, e):
    return JSONResponse({"detail": str(e)[:240]}, 422)


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, e):
    return JSONResponse(
        {"detail": "Database unavailable. Check connectivity and migrations."}, 503
    )


def session():
    with engine.begin() as c:
        scope(c)
        yield c


def workspace(x_workspace: UUID = Header()):
    return x_workspace


DB = Depends(session, scope="function")
W = Depends(workspace)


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


def seed():
    return {
        s: (s + ".csv", (DATA / "samples" / "dirty" / (s + ".csv")).read_bytes())
        for s in schema
    }


@app.post("/api/workspaces")
def create(c=DB):
    w = uuid4()
    sql(c, "delete from workspace where touched<now()-interval '7 days'")
    if sql(c, "select count(*) from workspace").scalar() >= 250:
        raise HTTPException(429, "Demo capacity reached")
    sql(c, "insert into workspace(id) values(:w)", w=w)
    return dict(workspace=w, **publish(c, w, 0, seed()))


@app.post("/api/demo")
def demo(revision: int, c=DB, w=W):
    return publish(c, w, revision, seed())


@app.post("/api/import")
def upload(
    revision: int,
    erp: UploadFile,
    tracking: UploadFile,
    billing: UploadFile,
    as_of: str = Form(ASOF),
    confirm: bool = False,
    w=W,
):
    files = {
        s: (f.filename or "", f.file.read(5000001))
        for s, f in zip(schema, [erp, tracking, billing])
    }
    try:
        with engine.begin() as c:
            scope(c)
            return publish(c, w, revision, files, stamp(as_of), preview=not confirm)
    except ValueError:
        with engine.begin() as c:
            scope(c)
            history(c, w, "Validation failed", revision, {})
        raise


@app.get("/api/dashboard")
def view(carrier: str = "", tier: str = "", kind: str = "", w=W, c=DB):
    sql(c, "set transaction isolation level repeatable read")
    return dashboard(c, w, carrier, tier, kind)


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
    return [
        dict(x)
        for x in sql(
            c,
            """select source,raw.line,raw.payload as original,correction,canonical.payload as normalized from canonical join raw using(w,n,source) where w=:w and oid=:o order by canonical.payload->>'event_timestamp',canonical.payload->>'invoice_date'""",
            w=w,
            o=order,
        ).mappings()
    ]


@app.post("/api/simulate")
def simulate(revision: int, c=DB, w=W):
    return publish(c, w, revision, simulate=True)


@app.post("/api/replay/{n}")
def replay(n: int, revision: int, payload: dict, c=DB, w=W):
    return publish(c, w, revision, repair=(n, payload))


class Action(BaseModel):
    action: str
    note: str = Field(max_length=500)


@app.post("/api/actions/{entity}")
def action(entity: str, revision: int, item: Action, c=DB, w=W):
    current(c, w, revision, True)
    x = sql(c, "select payload from cases where w=:w and id=:i", w=w, i=entity).scalar()
    require(x, "Case unavailable")
    prior = (
        sql(
            c,
            "select action from audit where w=:w and entity=:i order by seq desc limit 1",
            w=w,
            i=entity,
        ).scalar()
        or "Open"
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
    log(c, w, revision, entity, item.action, prior, item.note)
    return dict(message=item.action)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=600)


@app.post("/api/chat")
def chat(item: Question, revision: int, w=W):
    return assistant.answer(w, revision, item.question)


@app.post("/api/diagnosis/{case_id}")
def diagnosis(case_id: str, revision: int, w=W):
    return assistant.compose(w, revision, case_id)

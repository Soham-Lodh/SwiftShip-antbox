from app.data.incremental import affected
from app.domain import ledger
from app.data.ingest import *
from app.services.correspondence import draft_for
from app.domain.finance import reconcile, summary, pdf
from app.core.db import sql, text
from fastapi import HTTPException
from datetime import datetime, timedelta
from uuid import uuid4


def many(c, q, items):
    if items:
        c.execute(text(q), items)


def read(c, w, q, **p):
    return [dict(x) for x in sql(c, q, w=w, **p).mappings()]


def current(c, w, rev=None, lock=False):
    x = sql(
        c,
        "select revision,asof,fingerprint,dataset from workspace where id=:w"
        + (" for update" if lock else ""),
        w=w,
    ).first()
    if not x:
        raise HTTPException(404, "Workspace expired")
    if rev is not None and x.revision != rev:
        raise HTTPException(409, "Data changed. Refresh to see the current revision.")
    return x


def history(c, w, mode, rev, stats):
    sql(
        c,
        "insert into batches(w,mode,revision,summary) values(:w,:m,:r,cast(:s as jsonb))",
        w=w,
        m=mode,
        r=rev,
        s=json.dumps(stats),
    )


def log(c, w, rev, entity, action, prior, note):
    sql(
        c,
        """insert into audit(w,dataset,revision,entity,action,prior,note)
           values(:w,(select dataset::text from workspace where id=:w),:r,:e,:a,:p,:n)""",
        w=w,
        r=rev,
        e=entity,
        a=action,
        p=prior,
        n=note,
    )


EXPECTED_FEED_HOURS = {"erp": 24, "tracking": 24, "billing": 168}


def feed_status(age, expected, active, heartbeat_failed=False):
    if heartbeat_failed:
        return "Confirmed outage"
    if age is None:
        return "No data"
    if age <= expected:
        return "Current"
    if active and age > expected * 3:
        return "Suspected outage"
    return "Stale"


def integration_health(c, w, asof, batches):
    last = {}
    for b in batches:
        mode = b.get("mode") or ""
        name = mode[7:] if mode.startswith("Append ") else None
        targets = (
            schema
            if mode in ("Import", "Dirty feed")
            else [name] if name in schema else []
        )
        for s in targets:
            if s not in last:
                last[s] = b.get("created")
    sources = [
        dict(
            source=s,
            last_import=last.get(s),
            expected_hours=EXPECTED_FEED_HOURS[s],
        )
        for s in schema
    ]
    latest = {}
    for r in sql(
        c,
        """select source, payload->>'carrier_code' as carrier,
                  max(case source
                        when 'tracking' then payload->>'event_timestamp'
                        when 'billing' then payload->>'invoice_date'
                        else payload->>'created_at' end) as latest
           from canonical where w=:w
           group by source, payload->>'carrier_code'""",
        w=w,
    ).mappings():
        latest.setdefault(r["carrier"], {})[r["source"]] = r["latest"]
    now = asof if isinstance(asof, datetime) else datetime.fromisoformat(asof)
    carriers = []
    active = set(
        sql(
            c,
            """select distinct e.payload->>'carrier_code' from canonical e
        where e.w=:w and e.source='erp' and e.payload->>'order_status'='Confirmed'
        and not exists(select 1 from canonical t where t.w=e.w and t.oid=e.oid and t.source='tracking'
          and t.payload->>'carrier_code'=e.payload->>'carrier_code' and t.payload->>'status' in ('Delivered','Cancelled'))""",
            w=w,
        ).scalars()
    )
    for carrier in sorted(latest):
        feeds = []
        for source in schema:
            value = latest[carrier].get(source)
            expected = EXPECTED_FEED_HOURS[source]
            age = None
            if value:
                try:
                    age = max(
                        0.0,
                        (now - datetime.fromisoformat(value)).total_seconds() / 3600,
                    )
                except (TypeError, ValueError):
                    age = None
            status = feed_status(
                age, expected, source == "tracking" and carrier in active
            )
            feeds.append(
                dict(
                    source=source,
                    latest=value,
                    age_hours=None if age is None else round(age, 1),
                    expected_hours=expected,
                    status=status,
                )
            )
        carriers.append(
            dict(
                name=carrier,
                outage=any(
                    f["status"] in ("Suspected outage", "Confirmed outage")
                    for f in feeds
                ),
                feeds=feeds,
            )
        )
    return dict(
        expected_hours=EXPECTED_FEED_HOURS,
        sources=sources,
        carriers=carriers,
        outages=sum(1 for x in carriers if x["outage"]),
    )


def publish(
    c,
    w,
    rev,
    files=None,
    at=None,
    repair=None,
    simulate=False,
    preview=False,
    append=None,
    reevaluate=False,
    progress=lambda _: None,
):
    old = current(c, w, rev, True)
    base_at = stamp(old.asof.isoformat()) if old.revision else ASOF
    if at is None:
        at = base_at
    else:
        at = stamp(at)
        # A full replacement starts an independent dataset, so its historical
        # cutoff may move before the replaced dataset's cutoff.
        if old.revision and at < base_at and not files:
            raise ValueError("Analysis time cannot move backwards within a dataset")
    moved = bool(old.revision) and at != base_at
    progress("Reading source files")
    raw = []
    if files:
        mode = "Import"
        for s, (name, b) in files.items():
            try:
                items = parse(s, name, b)
            except (ValueError, csv.Error, RecursionError, OverflowError) as e:
                raise ValueError(s + " • " + str(e)[:160])
            raw.extend((s, i, r) for i, r in enumerate(items, 1))
        start = 0
    else:
        require(old.revision > 0, "Upload three sources first")
        raw = [
            tuple(x)
            for x in sql(
                c,
                "select source,line,coalesce(correction,payload) from raw where w=:w order by n",
                w=w,
            )
        ]
        start = len(raw)
        require(
            sql(
                c, "select snapshot->'report'->'policy' from reports where w=:w", w=w
            ).scalar()
            == POLICY,
            "Policy changed. Reimport the full dataset.",
        )
        if append:
            source, items = append
            batch = digest(items)
            applied = sql(
                c,
                "select 1 from source_batches where w=:w and source=:s and digest=:d",
                w=w,
                s=source,
                d=batch,
            ).scalar()
            if applied:
                if not moved:
                    return dict(message="Batch already applied", revision=rev)
                # The records are already stored, but the later cutoff must
                # still recalculate SLA and stalled shipment outcomes.
                mode = "Re-evaluation"
                append = None
                reevaluate = True
            else:
                mode = "Append " + source
                raw.extend((source, i, row) for i, row in enumerate(items, 1))
                sql(
                    c,
                    "insert into source_batches values(:w,:s,:d,:r)",
                    w=w,
                    s=source,
                    d=batch,
                    r=rev + 1,
                )
        elif simulate:
            mode = "Dirty feed"
            order = f"FEED-{rev}"

            def when(h):
                return (old.asof - timedelta(hours=h)).isoformat()

            erp = dict(
                orderId=order,
                customer_name="Sample Co",
                customer_tier="Enterprise",
                carrierCode="Atlas",
                created_at=when(110),
                promisedDate=when(20),
                order_value="2500",
                currency="USD",
                order_status="Confirmed",
                contractedRate="150",
            )
            event = dict(
                order_id=order,
                event_id=order + "-E",
                event_timestamp=when(70),
                status="InTransit",
                carrier_code="Atlas",
            )
            raw.extend(
                [
                    ("erp", 1, erp),
                    ("tracking", 1, event),
                    ("tracking", 2, event),
                    (
                        "billing",
                        1,
                        dict(
                            order_id=order,
                            invoice_id=order + "-B",
                            amount="230",
                            currency="USD",
                            invoice_date=when(5),
                            carrier_code="Atlas",
                        ),
                    ),
                    ("erp", 2, dict(erp, orderId=order + "-X", order_value="invalid")),
                ]
            )
        elif repair:
            mode = "Replay"
            n, p = repair
            require("\\u0000" not in json.dumps(p), "Unsupported null character")
            require(
                sql(
                    c, "select 1 from quarantine where w=:w and n=:n", w=w, n=n
                ).scalar(),
                "Record already corrected or unavailable",
            )
            raw[n] = (*raw[n][:2], p)
        elif reevaluate:
            mode = "Re-evaluation"
        else:
            raise ValueError("Nothing to replay")
    require(len(raw) <= 15500, "Workspace row limit exceeded")
    progress("Validating fields and duplicate IDs")
    valid, bad, stats, fp = stage([(i, s, r) for i, (s, _, r) in enumerate(raw)], at)
    if preview:
        return dict(
            stats=stats, errors=list(bad.values())[:10], same=fp == old.fingerprint
        )
    if fp == old.fingerprint and files:
        history(c, w, "Skipped duplicate", rev, stats)
        return dict(revision=rev, message="Identical batch skipped")
    if repair:
        require(n not in bad, bad.get(n, "Invalid correction"))
    progress("Staging validated records")
    conflicts = {
        str(mapped(raw[i][0], raw[i][2])["order_id"]).strip()
        for i, e in bad.items()
        if e.startswith("Conflicting ")
    }
    progress("Matching shipments and invoices")
    if append and not moved and not reevaluate:
        cases, orders = affected(c, w, valid, at, conflicts)
    else:
        cases, orders = reconcile(
            ((v["s"], json.loads(v["p"])) for v in valid), at, conflicts
        )
    rev += 1
    dataset = str(uuid4()) if files else old.dataset
    for table in ["canonical", "quarantine", "cases", "knowledge"] + (
        ["raw", "files", "source_batches"] if files else []
    ):
        sql(c, f"delete from {table} where w=:w", w=w)
    if files:
        for s, (_, b) in files.items():
            sql(
                c,
                "insert into files values(:w,:s,:d,:b)",
                w=w,
                s=s,
                d=hashlib.sha256(b).hexdigest(),
                b=b,
            )
    if repair:
        sql(
            c,
            "update raw set correction=cast(:p as jsonb) where w=:w and n=:n",
            w=w,
            n=n,
            p=json.dumps(p),
        )
        log(c, w, rev, str(n), "Replayed", "Quarantined", "Validated correction")
    many(
        c,
        "insert into raw(w,n,source,line,payload) values(:w,:n,:s,:l,cast(:p as jsonb))",
        [
            dict(w=w, n=i, s=s, l=l, p=json.dumps(r))
            for i, (s, l, r) in enumerate(raw)
            if i >= start
        ],
    )
    many(
        c,
        "insert into canonical values(:w,:n,:s,:oid,:k,cast(:p as jsonb))",
        [dict(w=w, **x) for x in valid],
    )
    many(
        c,
        "insert into quarantine values(:w,:n,:e)",
        [dict(w=w, n=i, e=e) for i, e in bad.items()],
    )
    many(
        c,
        "insert into cases values(:w,:id,:o,cast(:p as jsonb))",
        [dict(w=w, id=x["id"], o=x["order"], p=json.dumps(x)) for x in cases],
    )
    many(
        c,
        "insert into exposures values(:w,:id,:usd)",
        [
            dict(w=w, id=x["id"], usd=D(x["impact"]))
            for x in cases
            if x["impact"] is not None
        ],
    )
    progress("Checking ledger totals")
    limits = {x["id"]: D(x["impact"] or 0) for x in cases}
    # Source corrections can legitimately reduce an exposure below an
    # operator-recorded outcome. Keep the financial history and clamp the
    # active remaining balance instead of rejecting the entire import.
    report = summary(cases, orders, stats)
    report["policy"] = POLICY
    sql(
        c,
        "insert into changes(w,revision,mode,before_usd,after_usd,policy) values(:w,:r,:m,coalesce((select (snapshot->'report'->>'total')::numeric from reports where w=:w),0),:t,cast(:p as jsonb))",
        w=w,
        r=rev,
        m=mode,
        t=report["total"],
        p=json.dumps(POLICY),
    )
    require(
        D(report["total"])
        == sql(
            c, "select coalesce(sum(usd),0) from exposures where w=:w", w=w
        ).scalar(),
        "Stored total mismatch",
    )
    progress("Generating report and PDF")
    chunks = [(x["id"], x["detail"] + " " + x["action"]) for x in cases] + [
        (k, json.dumps(report[k])) for k in ["stats", "types", "performance", "fixes"]
    ]
    many(
        c,
        "insert into knowledge(w,id,content) values(:w,:i,:t)",
        [dict(w=w, i=i, t=t) for i, t in chunks],
    )
    sql(
        c,
        "insert into reports values(:w,:r,cast(:p as jsonb),:b) on conflict(w) do update set revision=excluded.revision,snapshot=excluded.snapshot,pdf=excluded.pdf",
        w=w,
        r=rev,
        p=json.dumps(dict(report=report, orders=orders)),
        b=pdf(report, at, rev),
    )
    sql(
        c,
        "update workspace set revision=:r,asof=:a,fingerprint=:f,dataset=:d,touched=now() where id=:w",
        w=w,
        r=rev,
        a=at,
        f=fp,
        d=dataset,
    )
    progress("Verifying saved report")
    stored = sql(
        c,
        "select snapshot->'report'->>'total',octet_length(pdf) from reports where w=:w and revision=:r",
        w=w,
        r=rev,
    ).one()
    require(
        stored[0] == report["total"] and stored[1] > 0, "Report integrity check failed"
    )
    history(c, w, mode, rev, stats)
    return dict(revision=rev, message=mode + " complete")


def dashboard(c, w, carrier="", tier="", kind=""):
    x = current(c, w)
    if not x.revision:
        return dict(revision=0, report=None)
    snap = sql(c, "select snapshot from reports where w=:w", w=w).scalar()
    cases = [r[0] for r in sql(c, "select payload from cases where w=:w", w=w)]
    cases.sort(key=lambda v: (-D(v["impact"] or "-1"), v["id"]))
    dataset = str(x.dataset)
    audit = read(
        c,
        w,
        "select * from audit where w=:w and dataset=:d order by seq desc",
        d=dataset,
    )
    states = {a["entity"]: a["action"] for a in reversed(audit)}
    for v in cases:
        v["state"] = states.get(v["id"], "Open")
        v["email"] = draft_for(v)
    orders = snap["orders"]
    report = summary(cases, orders, snap["report"]["stats"], carrier, tier, kind)
    ledger.enrich(c, w, cases, audit)
    selected = [
        v
        for v in cases
        if (not carrier or v["carrier"] == carrier)
        and (not tier or v["tier"] == tier)
        and (not kind or v["type"] == kind)
    ]
    report.update(
        policy=snap["report"].get("policy"),
        recovery=ledger.metrics(selected),
        carrier_metrics=ledger.performance(
            selected,
            [
                x
                for x in orders
                if (not tier or x["tier"] == tier)
                and (not carrier or x["carrier"] == carrier)
            ],
        ),
    )
    batches = read(
        c,
        w,
        "select created,mode,revision,summary from batches where w=:w order by id desc limit 10",
    )
    return dict(
        changes=read(
            c,
            w,
            "select revision,mode,before_usd,after_usd from changes where w=:w order by revision desc limit 20",
        ),
        revision=x.revision,
        dataset=dataset,
        asof=x.asof,
        report=report,
        carriers=sorted({v["carrier"] for v in orders + cases}),
        cases=selected,
        audit=audit,
        errors=read(
            c,
            w,
            "select n,source,line,payload,reason from quarantine join raw using(w,n) where w=:w order by n",
        ),
        batches=batches,
        integration=integration_health(c, w, x.asof, batches),
    )

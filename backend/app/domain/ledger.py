from decimal import Decimal as D
from typing import Literal, Optional
from pydantic import BaseModel, Field
from app.data.ingest import cents, require
from app.core.db import sql
from app.domain.finance import BILL, SLA, STALL, CONFLICT


class Entry(BaseModel):
    kind: Literal[
        "Recovered",
        "Prevented",
        "Carrier response",
        "Evidence reviewed",
        "Payment verified",
        "Unpaid verified",
    ]
    amount: D = Field(default=D(0), ge=0, decimal_places=2, max_digits=20)
    proof: str = Field(min_length=3, max_length=300)
    verification: Literal["Operator recorded", "Source confirmed"] = "Operator recorded"
    source_id: Optional[str] = Field(default=None, max_length=120)


def record(c, w, rev, entity, item):
    proof = item.proof.strip()
    source_id = (item.source_id or "").strip() or None
    require(len(proof) >= 3, "Provide a unique evidence reference")
    row = sql(
        c, "select payload from cases where w=:w and id=:i", w=w, i=entity
    ).scalar()
    require(row, "Case unavailable")
    paid = sql(
        c,
        "select coalesce(sum(amount),0) from settlements where w=:w and entity=:i",
        w=w,
        i=entity,
    ).scalar()
    cap = D(row["impact"] or 0)
    verified = sql(
        c,
        "select kind from settlements where w=:w and entity=:i and kind in ('Payment verified','Unpaid verified') order by id desc limit 1",
        w=w,
        i=entity,
    ).scalar()
    payment = {"Payment verified": "Paid", "Unpaid verified": "Unpaid"}.get(
        verified, row.get("payment")
    )
    if item.kind in ("Payment verified", "Unpaid verified"):
        require(
            row["type"] == BILL and paid == 0,
            "Cannot change verification after settlement",
        )
    if item.kind in ("Recovered", "Prevented"):
        require(
            0 < item.amount <= cap - paid,
            "Amount exceeds outstanding exposure or is zero",
        )
        if row["type"] == BILL:
            require(
                payment
                in (["Paid"] if item.kind == "Recovered" else ["Unpaid", "Pending"]),
                "Verify invoice payment status before recording this outcome",
            )
    if item.verification == "Source confirmed":
        require(source_id, "Source-confirmed outcomes require a billing record ID")
        found = sql(
            c,
            """select 1 from canonical
               where w=:w and source='billing'
                 and (payload->>'invoice_id'=:source or payload->>'related_invoice_id'=:source)
                 and oid=:o limit 1""",
            w=w,
            source=source_id,
            o=row["order"],
        ).scalar()
        require(found, "Source record was not found for this case")
    else:
        if item.kind in ("Carrier response", "Evidence reviewed", "Payment verified", "Unpaid verified"):
            require(item.amount == 0, "Notes cannot include money")
    result = sql(
        c,
        """insert into settlements(w,dataset,revision,entity,original,kind,amount,proof,verification,source_id)
           values(:w,(select fingerprint from workspace where id=:w),:r,:i,:o,:k,:a,:p,:v,:s)
           on conflict do nothing returning id""",
        w=w,
        r=rev,
        i=entity,
        o=cap,
        k=item.kind,
        a=item.amount,
        p=proof,
        v=item.verification,
        s=source_id,
    )
    require(result.scalar(), "Evidence reference already used")
    return dict(message="Evidence recorded")


def enrich(c, w, cases, audit):
    entries = {}
    for r in sql(
        c,
        "select entity,kind,amount,proof,created,revision,verification,source_id from settlements where w=:w order by id desc",
        w=w,
    ).mappings():
        entries.setdefault(r["entity"], []).append(dict(r))
    approved = {a["entity"] for a in audit if a["action"] == "Dispute approved"}
    for x in cases:
        x["approved"] = x["id"] in approved
        x["entries"] = entries.get(x["id"], [])
        status = next(
            (
                e["kind"]
                for e in x["entries"]
                if e["kind"] in ["Payment verified", "Unpaid verified"]
            ),
            None,
        )
        if status:
            x["payment"] = "Paid" if status == "Payment verified" else "Unpaid"
        for k in ["Recovered", "Prevented"]:
            x[k.lower()] = cents(
                sum((e["amount"] for e in x["entries"] if e["kind"] == k), D(0))
            )
        x["remaining"] = cents(
            max(D(0), D(x["impact"] or 0) - D(x["recovered"]) - D(x["prevented"]))
        )
        x["recovery_status"] = (
            "Source-confirmed"
            if any(e.get("verification") == "Source confirmed" for e in x["entries"])
            else "Operator-recorded"
            if x["entries"]
            else "Not recorded"
        )


def total(rows, key="impact"):
    return sum((D(x[key] or 0) for x in rows), D(0))


def metrics(rows):
    amount = total(rows)
    recovered = total(rows, "recovered")
    return dict(
        identified=cents(amount),
        approved=cents(total(x for x in rows if x["approved"])),
        disputed=cents(
            total(x for x in rows if x.get("payment") == "Disputed"),
        ),
        recovered=cents(recovered),
        prevented=cents(total(rows, "prevented")),
        remaining=cents(total(rows, "remaining")),
        rate=cents(100 * recovered / amount) if amount else None,
        payments={
            p: cents(
                total(
                    x
                    for x in rows
                    if x["type"] == BILL and x.get("payment", "Unknown") == p
                )
            )
            for p in ["Paid", "Unpaid", "Pending", "Disputed", "Unknown"]
        },
    )


def performance(rows, orders):
    result = []
    for carrier in sorted({x["carrier"] for x in orders + rows}):
        group = [
            x for x in orders if x["carrier"] == carrier and not x.get("cancelled")
        ]
        active = [x for x in group if not x["unknown"]]
        breaches = sum(x["breach"] for x in active)
        delays = [D(x["delay"]) for x in active if x.get("delay")]
        cases = [x for x in rows if x["carrier"] == carrier]
        bills = [x for x in cases if x["type"] == BILL]
        result.append(
            dict(
                name=carrier,
                volume=len(group),
                eligible=len(active),
                breaches=breaches,
                rate=cents(D(100) * breaches / len(active)) if active else None,
                delay=cents(sum(delays) / len(delays)) if delays else None,
                overcharges=len(bills),
                billing=cents(total(bills)),
                per_order=cents(total(bills) / len(group)) if group else None,
                stalled=sum(x["type"] == STALL for x in cases),
                recovered=cents(total(cases, "recovered")),
                risk=cents(total(cases)),
            )
        )
    return result


def simulate(rows, billing=0, sla=0, orphan=0):
    return cents(
        sum(
            (
                D(x["remaining"])
                * {BILL: billing, SLA: sla, CONFLICT: orphan}.get(x["type"], 0)
                / 100
                for x in rows
            ),
            D(0),
        )
    )

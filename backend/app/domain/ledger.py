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


def csv_cell(value):
    """Protect CSV exports from spreadsheet formula prefixes."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _is_source(entry):
    return entry.get("verification") == "Source confirmed"


def _gross(case):
    """Original identified exposure before linked carrier credits."""
    gross = case.get("gross_impact")
    if gross is not None:
        return D(gross)
    return D(case.get("impact") or 0) + D(case.get("credit") or 0)


def _breakdown(case, entries):
    credited = D(case.get("credit") or 0)
    credit_ids = {x for x in (case.get("credit_ids") or []) if x}
    recovered = [e for e in entries if e.get("kind") == "Recovered"]
    operator = sum(
        (D(e.get("amount") or 0) for e in recovered if not _is_source(e)), D(0)
    )
    source = sum((D(e.get("amount") or 0) for e in recovered if _is_source(e)), D(0))
    linked_operator = sum(
        (
            D(e.get("amount") or 0)
            for e in recovered
            if not _is_source(e) and e.get("source_id") in credit_ids
        ),
        D(0),
    )
    unlinked_operator = max(D(0), operator - linked_operator)
    confirmed_credits = min(
        credited,
        sum(
            (
                D(e.get("amount") or 0)
                for e in recovered
                if _is_source(e) and e.get("source_id") in credit_ids
            ),
            D(0),
        ),
    )
    extra_source = max(D(0), source - confirmed_credits)
    prevented = sum(
        (D(e.get("amount") or 0) for e in entries if e.get("kind") == "Prevented"),
        D(0),
    )
    return dict(
        operator=operator,
        source=source,
        credited=credited,
        linked_operator=linked_operator,
        unlinked_operator=unlinked_operator,
        confirmed_credits=confirmed_credits,
        extra_operator=unlinked_operator,
        extra_source=extra_source,
        prevented=prevented,
        needs_reconciliation=bool(credited > 0 and unlinked_operator > 0),
    )


def remaining_balance(case, entries):
    """Subtract applied credits once, then distinct recoveries and prevention.

    Finance already removes linked carrier credits from the case impact. An
    operator-recorded recovery only overlaps a credit when its source_id links
    to that credit. Unlinked operator amounts stay separate and are flagged for
    reconciliation instead of being silently merged.
    """
    impact = D(case.get("impact") or 0)
    b = _breakdown(case, entries)
    return cents(max(D(0), impact - b["extra_operator"] - b["extra_source"] - b["prevented"]))


def effective_recovery(case, entries):
    """Return distinct recovered cash, without counting one credit twice."""
    b = _breakdown(case, entries)
    gross = _gross(case)
    return cents(
        min(gross, b["credited"] + b["extra_operator"] + b["extra_source"])
    )


def validate_source(case, kind, amount, source_id, record, consumed=D(0)):
    """Validate that a billing row proves the recorded cash outcome."""
    require(kind in ("Recovered", "Prevented"), "Only cash outcomes can be source confirmed")
    require(source_id, "Source-confirmed outcomes require a billing record ID")
    require(isinstance(record, dict), "Source record was not found for this case")
    require(
        source_id in {record.get("invoice_id"), record.get("related_invoice_id")},
        "Source record does not match the supplied ID",
    )
    invoice = case.get("invoice")
    if kind == "Prevented":
        raise ValueError(
            "Billing records prove credits, not avoided charges. Unpaid status is not prevention."
        )
    require(
        record.get("transaction_type") == "CarrierCredit",
        "Source record must be a carrier credit",
    )
    require(
        record.get("payment_status") == "Credited",
        "Source credit is not marked as credited",
    )
    require(
        not invoice or record.get("related_invoice_id") == invoice,
        "Credit does not belong to the disputed invoice",
    )
    credit = D(record.get("usd") or 0)
    require(D(amount) == credit, "Credit amount does not match the recorded recovery")
    require(consumed + D(amount) <= credit, "Source credit was already consumed")
    return True


def record(c, w, rev, entity, item):
    proof = item.proof.strip()
    source_id = (item.source_id or "").strip() or None
    require(len(proof) >= 3, "Provide a unique evidence reference")
    row = sql(
        c, "select payload from cases where w=:w and id=:i", w=w, i=entity
    ).scalar()
    require(row, "Case unavailable")
    entries = [
        dict(r)
        for r in sql(
            c,
            """select kind,amount,verification,source_id from settlements
               where w=:w and entity=:i
                 and dataset=(select dataset::text from workspace where id=:w)""",
            w=w,
            i=entity,
        ).mappings()
    ]
    if item.kind in ("Carrier response", "Evidence reviewed", "Payment verified", "Unpaid verified"):
        require(item.amount == 0, "Notes cannot include money")
    if item.kind in ("Payment verified", "Unpaid verified"):
        require(
            row["type"] == BILL
            and not any(e["kind"] in ("Recovered", "Prevented") for e in entries),
            "Cannot change verification after settlement",
        )
    if item.kind in ("Recovered", "Prevented"):
        outstanding = D(remaining_balance(row, entries))
        limit = outstanding
        # A credit-linked outcome confirms an already applied credit. It does
        # not reduce the remaining balance again, so cap it by the credit.
        if (
            item.kind == "Recovered"
            and source_id
            and source_id in (row.get("credit_ids") or [])
        ):
            limit = max(limit, D(row.get("credit") or 0))
        require(
            0 < item.amount <= limit,
            "Amount exceeds outstanding exposure or is zero",
        )
        verified = next(
            (
                e["kind"]
                for e in reversed(entries)
                if e["kind"] in ("Payment verified", "Unpaid verified")
            ),
            None,
        )
        payment = {"Payment verified": "Paid", "Unpaid verified": "Unpaid"}.get(
            verified, row.get("payment")
        )
        if row["type"] == BILL:
            require(
                item.kind != "Prevented",
                "An unpaid invoice is not a prevented expense. Verify payment or record a carrier credit.",
            )
            require(
                payment == "Paid",
                "Verify invoice payment status before recording this outcome",
            )
    if item.verification == "Source confirmed":
        found = sql(
            c,
            """select payload from canonical
               where w=:w and source='billing'
                 and (payload->>'invoice_id'=:source or payload->>'related_invoice_id'=:source)
                 and oid=:o limit 1""",
            w=w,
            source=source_id,
            o=row["order"],
        ).scalar()
        consumed = sum(
            (
                D(e["amount"] or 0)
                for e in entries
                if e["kind"] == "Recovered" and e.get("source_id") == source_id
            ),
            D(0),
        )
        validate_source(row, item.kind, item.amount, source_id, found, consumed)
    result = sql(
        c,
        """insert into settlements(w,dataset,revision,entity,original,kind,amount,proof,verification,source_id)
           values(:w,(select dataset::text from workspace where id=:w),:r,:i,:o,:k,:a,:p,:v,:s)
           on conflict do nothing returning id""",
        w=w,
        r=rev,
        i=entity,
        o=row["impact"] or 0,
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
        """select entity,kind,amount,proof,created,revision,verification,source_id
           from settlements where w=:w
             and dataset=(select dataset::text from workspace where id=:w)
           order by id desc""",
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
        b = _breakdown(x, x["entries"])
        credits = D(x.get("credit") or 0)
        gross = _gross(x)
        x["gross_impact"] = cents(gross)
        x["operator_recovered"] = cents(b["extra_operator"])
        x["source_confirmed_recovery"] = cents(min(gross, credits + b["extra_source"]))
        x["unlinked_operator"] = cents(b["unlinked_operator"])
        x["needs_reconciliation"] = b["needs_reconciliation"]
        x["recovered"] = effective_recovery(x, x["entries"])
        x["prevented"] = cents(b["prevented"])
        x["remaining"] = remaining_balance(x, x["entries"])
        cash = [e for e in x["entries"] if e["kind"] in ("Recovered", "Prevented")]
        x["recovery_status"] = (
            "Source-confirmed"
            if any(_is_source(e) for e in cash) or credits > 0
            else "Operator-recorded"
            if cash
            else "Not recorded"
        )


def total(rows, key="impact"):
    return sum((D(x.get(key) or 0) for x in rows), D(0))


def metrics(rows):
    amount = total(rows)
    gross = sum((_gross(x) for x in rows), D(0))
    recovered = total(rows, "recovered")
    outstanding = total(rows, "remaining")
    return dict(
        identified=cents(amount),
        gross_identified=cents(gross),
        approved=cents(total(x for x in rows if x["approved"])),
        disputed=cents(
            total(x for x in rows if x.get("payment") == "Disputed"),
        ),
        recovered=cents(recovered),
        operator_recorded=cents(total(rows, "operator_recovered")),
        source_confirmed=cents(total(rows, "source_confirmed_recovery")),
        prevented=cents(total(rows, "prevented")),
        remaining=cents(outstanding),
        outstanding=cents(outstanding),
        rate=cents(100 * recovered / gross) if gross else None,
        needs_reconciliation=sum(bool(x.get("needs_reconciliation")) for x in rows),
        unlinked_operator=cents(total(rows, "unlinked_operator")),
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

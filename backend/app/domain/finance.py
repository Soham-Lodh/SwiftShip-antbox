from app.data.ingest import D, cents, digest, datetime, require
from datetime import timedelta
from app.core.policy import rules, POLICY
from app.domain.investigation import explain_case, hours
from collections import defaultdict
from reportlab.pdfgen.canvas import Canvas
from io import BytesIO
import textwrap

SLA, BILL, STALL, CONFLICT = (
    "SLA breach",
    "Billing overcharge",
    "Stalled shipment",
    "Orphan or conflict",
)
actions = {
    SLA: "Operations • Review missed commitments",
    BILL: "Finance • Dispute invalid charges",
    STALL: "Dispatch • Request a new scan",
    CONFLICT: "Integration • Verify unmatched evidence",
}


def reconcile(records, at, conflicts):
    groups = defaultdict(lambda: dict(erp=[], tracking=[], billing=[]))
    for s, r in records:
        groups[r["order_id"]][s].append(r)
    shipments = defaultdict(set)
    for oid, g in groups.items():
        if g["erp"]:
            x = g["erp"][0]
            shipments[x.get("shipment_id", oid)].add(oid)
    cases = []
    orders = []
    for oid, g in sorted(groups.items()):
        erp = g["erp"][0] if g["erp"] else {}
        carrier = erp.get("carrier_code", "Unknown")
        tier = erp.get("customer_tier", "Unknown")
        track = sorted(
            g["tracking"], key=lambda e: (e["event_timestamp"], e["event_id"])
        )
        bills = sorted(g["billing"], key=lambda b: (b["invoice_date"], b["invoice_id"]))
        rate = erp.get("rate")
        promise = erp.get("promised_delivery_at", "N/A")

        rule = rules(carrier)
        threshold = rule["stall_hours"]

        def issue(
            kind,
            why,
            amount=None,
            b=None,
            e=None,
            ref="",
            credit=D(0),
            claim=D(0),
            duplicate=False,
            case_key=None,
            credit_ids=None,
            gross=None,
        ):
            inv = b or next(
                (x for x in bills if x["transaction_type"] == "CarrierCharge"), None
            )
            invoiced = (
                f"{inv['invoice_id']} on {inv['invoice_date']} for USD {inv['usd']}"
                if inv
                else "N/A"
            )
            detail = (
                f"{oid} • {why}. Promise {promise}. Invoice {invoiced}. Contract USD {rate or 'N/A'}. At risk "
                + ("unquantified" if amount is None else "USD " + cents(amount))
                + "."
            )
            # Keep identity tied to business evidence rather than generated
            # prose or amounts, so later credits/corrections revise the case.
            identity = (
                case_key
                or ref
                or (
                    [
                        "invoice",
                        b.get("carrier_code"),
                        b.get("invoice_id"),
                        b.get("transaction_type"),
                    ]
                    if b
                    else (
                        ["event", e.get("carrier_code"), e.get("event_id")]
                        if e
                        else ["reason", why]
                    )
                )
            )
            key = digest(["case", kind, oid, identity])[:24]
            item = dict(
                id=key,
                order=oid,
                carrier=(b or e or {}).get("carrier_code", carrier),
                tier=tier,
                type=kind,
                reason=why,
                impact=None if amount is None else cents(amount),
                detail=detail,
                action=actions[kind],
                case_identity={"type": kind, "order": oid, "key": identity},
                policy_evidence={
                    "version": rule["version"],
                    "tolerance_usd": str(rule["tolerance"]),
                    "stall_hours": int(rule["stall_hours"]),
                    "penalty_rate": str(rule["penalty"].get(tier, "0")),
                },
            )
            explain_case(item, erp, inv, track, rule, credit, claim, duplicate)
            if kind == BILL:
                if D(amount) == 0:
                    item["action"] = "Finance • Retain the credit note. No dispute due."
                item["credits"] = {c["invoice_id"]: c["usd"] for c in credit_ids or []}
                item["credit_ids"] = sorted(c["invoice_id"] for c in (credit_ids or []))
                if amount is not None:
                    item["gross_impact"] = cents(
                        gross if gross is not None else D(amount) + credit
                    )
                if D(amount or 0) == 0:
                    item["email"] = (
                        f"Subject: Credit confirmed for invoice {b['invoice_id']} ({oid})\n\nHello {carrier} billing team,\n\nWe received {invoiced}. {why}. No balance remains in dispute for this overcharge. Please keep this credit reference with the corrected statement.\n\nSwiftShip Finance"
                    )
                else:
                    item["email"] = (
                        f"Subject: Review invoice {b['invoice_id']} for {oid}\n\nHello {carrier} billing team,\n\nWe received {invoiced}. {why}. Please review the USD {item['impact']} in dispute and send a corrected statement or supporting evidence within two business days.\n\nSwiftShip Finance"
                    )
            if kind in (SLA, STALL):
                item["email"] = (
                    f"Subject: Shipment update for {oid}\n\nHello {erp['customer_name']},\n\nYour promised delivery time is {promise}. {why.split(' | ')[0]}. We will review the tracking history with {carrier} and follow up within one business day.\n\nSwiftShip Operations"
                )
            cases.append(item)

        if oid in conflicts:
            issue(CONFLICT, "Conflicting source IDs excluded from calculations")
        if not erp:
            for e in track:
                issue(
                    CONFLICT,
                    f"No ERP match for {e['event_id']} at {e['event_timestamp']}",
                    e=e,
                )
            for b in bills:
                issue(
                    CONFLICT,
                    "No ERP match for invoice",
                    D(b["usd"]) if b["transaction_type"] == "CarrierCharge" else None,
                    b,
                )
            continue

        related = shipments[erp.get("shipment_id", oid)]
        shared = len(related) > 1
        if shared:
            issue(
                CONFLICT,
                "Shipment reference shared by ERP orders "
                + ", ".join(sorted(related)[:10])
                + ". Verify ownership before pricing",
            )

        def match(r):
            return r["carrier_code"] == carrier and r.get(
                "shipment_id", erp.get("shipment_id", oid)
            ) == erp.get("shipment_id", oid)

        for e in track:
            if not match(e) or e["event_timestamp"] < erp["created_at"]:
                issue(
                    CONFLICT,
                    "Invalid shipment, carrier or scan time " + e["event_id"],
                    e=e,
                )
        track = [
            e for e in track if match(e) and e["event_timestamp"] >= erp["created_at"]
        ]
        cancelled = erp["order_status"] == "Cancelled"
        freight = []
        claims = []
        credits = defaultdict(D)
        credit_rows = defaultdict(list)
        for b in bills:
            if b["invoice_date"] < erp["created_at"]:
                issue(
                    CONFLICT,
                    "Invoice predates order creation " + erp["created_at"],
                    b=b,
                )
            elif not match(b):
                issue(CONFLICT, "Carrier or shipment mismatch", b=b)
            elif b["transaction_type"] == "CarrierCharge":
                if b.get("charge_type", "Freight") == "Freight" and not shared:
                    freight.append(b)
                elif b.get("charge_type", "Freight") != "Freight":
                    issue(
                        CONFLICT,
                        "Separate "
                        + b["charge_type"]
                        + " fee requires supporting terms",
                        b=b,
                    )
            elif b["transaction_type"] == "CustomerRefundClaim":
                claims.append(b)
        amounts = {b["invoice_id"]: D(b["usd"]) for b in freight}
        invoice_dates = {b["invoice_id"]: b["invoice_date"] for b in freight}
        for b in bills:
            if (
                match(b)
                and b["invoice_date"] >= erp["created_at"]
                and b["transaction_type"] == "CarrierCredit"
            ):
                k = b.get("related_invoice_id")
                if (
                    b.get("payment_status") == "Credited"
                    and k in amounts
                    and b["invoice_date"] >= invoice_dates[k]
                    and credits[k] + D(b["usd"]) <= amounts[k]
                ):
                    credits[k] += D(b["usd"])
                    credit_rows[k].append(b)
                else:
                    issue(CONFLICT, "Credit requires verified linkage", b=b)
        for i, b in enumerate(freight):
            credit = credits[b["invoice_id"]]
            net = D(b["usd"]) - credit
            note = f" after USD {credit} credit" if credit else ""
            if cancelled or i:
                label = (
                    "Cancelled shipment billed"
                    if cancelled
                    else "Additional freight bill after " + freight[0]["invoice_id"]
                )
                if net:
                    issue(
                        BILL,
                        label + note,
                        net,
                        b,
                        credit=credit,
                        duplicate=bool(i and not cancelled),
                        case_key=[
                            "invoice",
                            b.get("carrier_code"),
                            b["invoice_id"],
                            b["transaction_type"],
                        ],
                        credit_ids=credit_rows[b["invoice_id"]],
                    )
                elif credit > 0:
                    issue(
                        BILL,
                        label + f" fully offset by USD {credit} credit",
                        D(0),
                        b,
                        credit=credit,
                        duplicate=bool(i and not cancelled),
                        case_key=[
                            "invoice",
                            b.get("carrier_code"),
                            b["invoice_id"],
                            b["transaction_type"],
                        ],
                        credit_ids=credit_rows[b["invoice_id"]],
                        gross=D(b["usd"]),
                    )
            elif rate is None:
                issue(CONFLICT, "Missing contracted rate", b=b)
            else:
                gross_over = D(b["usd"]) - D(rate)
                if net - D(rate) > D(rule["tolerance"]):
                    issue(
                        BILL,
                        f"Freight exceeds USD {rate} contract by more than USD {rule['tolerance']}"
                        + note,
                        net - D(rate),
                        b,
                        credit=credit,
                        case_key=[
                            "invoice",
                            b.get("carrier_code"),
                            b["invoice_id"],
                            b["transaction_type"],
                        ],
                        credit_ids=credit_rows[b["invoice_id"]],
                        gross=gross_over,
                    )
                elif credit > 0 and gross_over > D(rule["tolerance"]):
                    # Keep a fully recovered overcharge in the ledger so its
                    # recovery remains in historical statistics.
                    issue(
                        BILL,
                        f"Overcharge of USD {cents(gross_over)} reduced to within tolerance by USD {credit} carrier credit",
                        D(0),
                        b,
                        credit=credit,
                        case_key=[
                            "invoice",
                            b.get("carrier_code"),
                            b["invoice_id"],
                            b["transaction_type"],
                        ],
                        credit_ids=credit_rows[b["invoice_id"]],
                        gross=gross_over,
                    )
        delivered = next((e for e in track if e["status"] == "Delivered"), None)
        if cancelled:
            orders.append(
                dict(
                    order=oid,
                    carrier=carrier,
                    tier=tier,
                    unknown=True,
                    breach=False,
                    cancelled=True,
                )
            )
            if delivered:
                issue(CONFLICT, "Delivery recorded for a cancelled order", e=delivered)
            continue
        if not track:
            issue(CONFLICT, "No usable tracking evidence")
        uncertain = any(
            e["status"] == "Cancelled"
            or (
                delivered
                and e["event_timestamp"] >= delivered["event_timestamp"]
                and e["status"] != "Delivered"
            )
            for e in track
        )
        uncertain = (
            uncertain
            or len({e["event_timestamp"] for e in track if e["status"] == "Delivered"})
            > 1
        )
        if uncertain:
            issue(CONFLICT, "Contradictory terminal scans. Verify delivery time")
        if erp["order_status"] == "Completed" and not delivered:
            issue(CONFLICT, "ERP completed without delivery scan")
        unknown = bool(
            uncertain
            or shared
            or not track
            or (erp["order_status"] == "Completed" and not delivered)
        )
        not_due = not delivered and at <= promise
        breach = (
            not unknown
            and (delivered["event_timestamp"] if delivered else at) > promise
        )
        orders.append(
            dict(
                carrier=carrier,
                tier=tier,
                breach=breach,
                unknown=unknown or not_due,
                not_due=not_due,
                uncertain=unknown,
                delay=(
                    hours(promise, delivered["event_timestamp"])
                    if breach and delivered
                    else None
                ),
                order=oid,
            )
        )
        if breach:
            penalty = D(cents(D(erp["usd"]) * D(rule["penalty"][tier])))
            claim = max((D(b["usd"]) for b in claims), default=D(0))
            why = (
                f"Delivered at {delivered['event_timestamp']} ({delivered['event_id']})"
                if delivered
                else "No delivery recorded by " + at
            )
            issue(
                SLA,
                why
                + f" | Higher of {tier} penalty USD {penalty} and largest refund claim USD {claim}",
                max(penalty, claim),
                e=delivered,
                claim=claim,
                case_key=["order", oid],
            )
        elif claims:
            issue(CONFLICT, "Refund without confirmed breach", b=claims[0])
        if track and not delivered and not uncertain:
            last = track[-1]
            if datetime.fromisoformat(at) - datetime.fromisoformat(
                last["event_timestamp"]
            ) > timedelta(hours=threshold):
                issue(
                    STALL,
                    f"Last scan {last['event_id']} at {last['event_timestamp']} is over {threshold} hours old",
                    e=last,
                    case_key=["order", oid, "stall", last["event_id"]],
                )
    for oid in sorted(conflicts - set(groups)):
        carrier = tier = "Unknown"
        rate = None
        promise = "N/A"
        bills = []
        erp = {}
        track = []
        rule = rules("Unknown")
        issue(CONFLICT, "Conflicting identifiers in quarantine")
    return sorted(cases, key=lambda x: (-D(x["impact"] or "-1"), x["id"])), orders


def summary(cases, orders, stats, carrier="", tier="", kind=""):
    def matches(x):
        return (not carrier or x["carrier"] == carrier) and (
            not tier or x["tier"] == tier
        )

    subset = [x for x in cases if matches(x) and (not kind or x["type"] == kind)]
    eligible = [x for x in orders if matches(x) and not x["unknown"]]

    def total(rows):
        return cents(sum((D(x["impact"] or 0) for x in rows), D(0)))

    def breakdown(k):
        parts = defaultdict(list)
        for x in subset:
            parts[x[k]].append(x)
        result = [
            dict(name=n, value=total(v), count=len(v)) for n, v in sorted(parts.items())
        ]
        require(
            sum(D(x["value"]) for x in result) == D(total(subset)), "Ledger mismatch"
        )
        return sorted(result, key=lambda x: -D(x["value"]))

    def sla(rows):
        n = sum(x["breach"] for x in rows)
        return dict(
            breaches=n,
            eligible=len(rows),
            rate=cents(D(100) * n / len(rows)) if rows else None,
        )

    types = breakdown("type")
    bills = [x for x in subset if x["type"] == BILL]
    return dict(
        total=total(subset),
        not_due=sum(bool(x.get("not_due")) for x in orders if matches(x)),
        uncertain=sum(bool(x.get("uncertain")) for x in orders if matches(x)),
        **sla(eligible),
        billing=total(bills),
        charges=sum(D(x["impact"]) > 0 for x in bills),
        quarantine=sum(x["rejected"] for x in stats.values()),
        unpriced=sum(x["impact"] is None for x in subset),
        types=types,
        carriers=breakdown("carrier"),
        tiers=breakdown("tier"),
        performance=[
            dict(name=t, **sla([x for x in eligible if x["tier"] == t]))
            for t in ["Enterprise", "Standard"]
        ],
        fixes=[
            dict(**x, action=actions[x["name"]]) for x in types if D(x["value"]) > 0
        ][:3],
        top=[x for x in subset if x["type"] != BILL or D(x["impact"]) > 0][:3],
        stats=stats,
    )


def pdf(report, at, rev):
    out = BytesIO()
    c = Canvas(out, pagesize=(595, 842))
    c.setTitle("SwiftShip | Operations brief")
    y = 800

    def line(s, size=11):
        nonlocal y
        for part in textwrap.wrap(s, 95 if size <= 11 else 62):
            if y < 48:
                c.showPage()
                y = 800
            c.setFillColorRGB(0.06, 0.17, 0.27)
            c.setFont("Helvetica-Bold" if size > 11 else "Helvetica", size)
            c.drawString(38, y, part)
            y -= size + 6

    line("SwiftShip   /   Operations brief", 21)
    line(
        f"All records   /   {at}   /   Revision {rev}   /   Synthetic policy {report.get('policy',POLICY)['version']}"
    )
    y -= 20
    line("USD " + report["total"] + " at risk", 19)
    line(
        "SLA breaches {breaches}/{eligible}   |   {charges} overcharges (USD {billing})   |   {quarantine} quarantined".format(
            **report
        )
    )
    line(
        f"{report['unpriced']} unpriced exceptions. Exposure is potential, not recovered cash."
    )
    for k in ["fixes", "carriers", "types", "tiers", "top", "stats"]:
        y -= 12
        line("Case diagnoses" if k == "top" else k.title(), 14)
        if k == "stats":
            for s, v in report[k].items():
                line(s + "   " + ", ".join(f"{n} {a}" for n, a in v.items()))
        else:
            for x in report[k]:
                if k == "top":
                    line(x["detail"])
                    for observation in x.get("observations", []):
                        line(observation)
                    if x.get("hypothesis"):
                        line("Possible cause - " + x["hypothesis"])
                        line("Verify - " + x["missing"])
                    line(x["action"])
                else:
                    line(
                        f"{x.get('action',x['name'])}   /   {x['count']} cases   /   USD {x['value']}"
                    )
    c.save()
    return out.getvalue()

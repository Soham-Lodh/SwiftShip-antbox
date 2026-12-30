"""Operational questions answered directly from the scoped ledger, without model selection."""

import re
from decimal import Decimal
from app.domain.finance import BILL, SLA, STALL, CONFLICT


def money(amount):
    return f"USD {Decimal(amount):,.2f}"


def intent(text):
    for pattern, topic in [
        (r"\b(orphan\w*|unmatched|unlinked|missing erp|no erp)\b", "orphans"),
        (r"\b(stall\w*|stuck|no scans?)\b", STALL),
        (r"\b(conflict\w*|contradict\w*)\b", CONFLICT),
        (r"\b(quarantin\w*|rejected|bad rows|data quality)\b", "quality"),
        (r"\b(sla|breach\w*|late deliver\w*)\b", SLA),
        (r"\b(overcharg\w*|billing|invoice\w*)\b", BILL),
        (
            r"\b(analysis|summary|summari[sz]e|overview|conclusion|takeaway\w*|findings|insights|results?|overall|executive|recap|how are we doing|what happened)\b",
            "analysis",
        ),
    ]:
        if re.search(pattern, text, re.I):
            return topic


def wants_action(text):
    return bool(
        re.search(
            r"\b(what (?:should (?:i|we) |to |do (?:i|we) )?do|what now|now what|next steps?|what.{0,10}next|how (?:do|can|should|to)|recommend\w*|what (?:should|can) (?:i|we)|resolve|fix\w*|prioriti\w*|take action)\b",
            text,
            re.I,
        )
    )


def explain(question, history, report, cases, scope, revision, order):
    action = wants_action(question)
    topic = intent(question)
    if not topic and (
        action
        or re.search(
            r"\b(them|those|these|why|explain that|tell me more)\b", question, re.I
        )
    ):
        topic = next(
            (intent(t["question"]) for t in reversed(history) if intent(t["question"])),
            None,
        )
    if not order:
        cases = [x for x in cases if x["type"] != BILL or Decimal(x["impact"]) > 0]
    if not topic and not action:
        return
    if order and not action and topic != "orphans":
        return
    if order:
        cases = [x for x in cases if x["order"] == order]

    def result(body, refs=(), source="Reports"):
        return dict(
            answer=(scope + "\n" if scope != "All carriers / all tiers" else "") + body,
            revision=revision,
            mode="Verified report",
            cases=list(refs)[:6],
            source=source,
        )

    if topic == "quality":
        stats = report["stats"]
        return result(
            f"The workspace has {report['quarantine']} quarantined rows. "
            + ", ".join(f"{s.upper()} {v['rejected']}" for s, v in stats.items())
            + ". Open Data health, correct the flagged fields against the original export, then replay and check the new totals.",
            source="Data health",
        )
    if topic == "orphans":
        rows = [
            x
            for x in cases
            if x["type"] == CONFLICT and x["reason"].startswith("No ERP match")
        ]
        if not rows:
            return result(
                "No unmatched tracking or billing records were found in this scope.",
                source="Exceptions",
            )
        invoices = [x for x in rows if x["reason"] == "No ERP match for invoice"]
        ids = list(dict.fromkeys(x["order"] for x in rows))
        amount = sum(
            (Decimal(x["impact"]) for x in invoices if x["impact"] is not None),
            Decimal(0),
        )
        text = f"{len(rows)} records have no matching valid ERP order across {len(ids)} order references. {len(invoices)} are billing records and {len(rows)-len(invoices)} are tracking events.\n\n"
        if any(x["impact"] is not None for x in invoices):
            text += f"{money(amount)} in charges needs verification. Tracking events add no separate dollar amount.\n"
        text += (
            "Order references: "
            + ", ".join(ids[:8])
            + (" and more" if len(ids) > 8 else "")
            + "."
        )
        steps = "Check the unmatched bills before payment. Match order IDs against the ERP export, resolve duplicate or missing orders, then replay corrected rows or import the corrected batch. Verify that the unmatched count drops."
        return result(
            (
                (steps + "\n\n" + text)
                if action
                else text
                + "\n\nStart by checking the ERP references for the billed orders."
            ),
            rows,
            "Exceptions",
        )
    if topic in (STALL, SLA, BILL, CONFLICT) or order:
        rows = (
            [x for x in cases if x["type"] == topic]
            if topic in (STALL, SLA, BILL, CONFLICT)
            else cases
        )
        if not rows and topic == SLA and not order:
            rate = "0.00%" if report["eligible"] else "unavailable"
            return result(
                f"0 of {report['eligible']} eligible orders breached the SLA. The breach rate is {rate}."
            )
        if not rows:
            return result(
                "There are no matching exceptions in this scope.", source="Exceptions"
            )
        amounts = [Decimal(x["impact"]) for x in rows if x["impact"] is not None]
        impact = (
            money(sum(amounts)) + " in potential exposure"
            if amounts
            else "no verified dollar amount"
        )
        first = rows[0]
        advice = {
            STALL: "Request the latest scan and ETA from dispatch. Escalate missed commitments separately.",
            BILL: "Compare the highest-value invoice with the contract and linked credits. Open its dispute draft for finance review.",
            SLA: "Check the promise against the delivery scan. Confirm any refund before sending the customer update.",
            CONFLICT: "Check conflicting source IDs and missing ERP links before approving a charge.",
        }
        body = f"{topic if topic in advice else order} · {len(rows)} cases, {impact}."
        if topic == SLA:
            body += f" {report['breaches']} of {report['eligible']} eligible orders breached the SLA ({report['rate']}%)."
        body += "\n\n" + first["detail"] + "\n\n" + advice[first["type"]]
        return result(body, rows, "Exceptions")
    if action:
        cases = [
            x
            for x in cases
            if x.get("state") != "Resolved"
            and (x["type"] != BILL or Decimal(x["impact"]) > 0)
        ]
        if not cases:
            return result(
                "No exceptions are open for review in this scope. Check Data health for rejected rows."
            )
        # The report shows all identified exposure, including resolved cases.
        # Next-action guidance must instead rank the remaining open work.
        grouped = {}
        for case in cases:
            amount = Decimal(case["impact"] or 0)
            action = case["action"]
            grouped[action] = grouped.get(action, Decimal(0)) + amount
        ranked = [
            {"action": action, "value": value}
            for action, value in sorted(grouped.items(), key=lambda item: (-item[1], item[0]))
            if value > 0
        ][:3]
        lines = [
            f"{i}. {x['action']} — {money(x['value'])}."
            for i, x in enumerate(ranked, 1)
        ]
        return result(
            "Start with "
            + cases[0]["order"]
            + ". "
            + cases[0]["reason"]
            + ".\n\n"
            + "\n".join(lines or [cases[0]["action"]])
            + "\n\nRecord the outcome in the case. Confirm recovery with finance before reporting savings.",
            cases[:3],
        )
    if topic == "analysis":
        body = f"Total identified exposure is {money(report['total'])}. This is potential risk, not confirmed loss."
        if report["fixes"]:
            largest = report["fixes"][0]
            body += f" {largest['name']} is the largest source at {money(largest['value'])}."
        body += f"\n\n{report['charges']} billing overcharges account for {money(report['billing'])}. "
        body += (
            f"{report['breaches']} of {report['eligible']} eligible orders missed their delivery window ({report['rate']}%)."
            if report["eligible"]
            else "No eligible orders for SLA measurement."
        )
        body += f" {report['unpriced']} exceptions have no quantified impact. Workspace quarantine contains {report['quarantine']} rows."
        if report["fixes"]:
            body += (
                "\n\nFirst priority: "
                + report["fixes"][0]["action"]
                + ". Start with "
                + cases[0]["order"]
                + "."
            )
        return result(body, cases[:3])

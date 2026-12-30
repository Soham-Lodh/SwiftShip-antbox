from datetime import datetime
from decimal import Decimal as D
from app.data.ingest import cents, FX
from app.core.policy import POLICY


def hours(a, b):
    delta = datetime.fromisoformat(b) - datetime.fromisoformat(a)
    return cents(D(delta.days * 86400 + delta.seconds) / 3600)


def explain_case(item, order, invoice, events, rule, credit, claim, duplicate):
    """Only derived evidence can be labelled confirmed."""
    kind = item["type"]
    deadline = order.get("promised_delivery_at")
    item.update(
        policy=POLICY["version"],
        payment=invoice.get("payment_status", "Unknown") if invoice else "Unknown",
        invoice=invoice.get("invoice_id") if invoice else None,
        customer=order.get("customer_name"),
        shipment=order.get("shipment_id", item["order"]),
        credit=cents(credit),
        duplicate=duplicate,
        owner=item["action"].split(" • ")[0],
    )
    calc = {}
    facts = []
    if invoice:
        item["invoice_usd"] = invoice["usd"]
        calc["Invoice conversion"] = (
            f"{invoice['amount']} {invoice['currency']} × {FX[invoice['currency']]} = USD {invoice['usd']}"
        )
    if order.get("rate"):
        code = order.get("contracted_currency", order["currency"]).upper()
        calc["Contract conversion"] = (
            f"{order['contracted_shipping_rate']} {code} × {FX[code]} = USD {order['rate']}"
        )
    if kind == "Billing overcharge":
        net = D(invoice["usd"]) - credit
        full = duplicate or order["order_status"] == "Cancelled"
        calc["After linked credits"] = (
            f"{invoice['usd']} − {cents(credit)} = USD {cents(net)}"
        )
        calc["Applicable rule"] = (
            (
                "No second base freight fee allowed"
                if duplicate
                else "No cancelled freight fee allowed"
            )
            if full
            else f"Excess must exceed USD {rule['tolerance']}. Dispute the full excess."
        )
        calc["Disputable amount"] = (
            f"{cents(net)} − {'0.00' if full else order['rate']} = USD {item['impact']}"
        )
        if D(item["impact"]) == 0:
            calc["Disputable amount"] = (
                f"Net USD {cents(net)} is within terms. No dispute remains."
            )
        hypothesis = (
            "A repeat billing submission is possible."
            if duplicate
            else "A rate or service-code mismatch is possible."
        )
        missing = "Request the original waybill and an itemized carrier statement before assigning fault."
    elif kind == "SLA breach":
        delivered = next((e for e in events if e["status"] == "Delivered"), None)
        if delivered:
            facts.append(
                f"Delivered {hours(deadline,delivered['event_timestamp'])} hours late."
            )
            previous = [
                e for e in events if e["event_timestamp"] < delivered["event_timestamp"]
            ]
            if previous:
                last = previous[-1]
                facts.append(
                    f"Previous scan {last['event_id']} ({last['status']}) at {last['event_timestamp']}, {hours(last['event_timestamp'],delivered['event_timestamp'])} hours before delivery."
                )
        else:
            facts.append(
                "Overdue with no delivery confirmation. Whether physical delivery occurred is unverified."
            )
        rate = rule["penalty"][order["customer_tier"]]
        penalty = cents(D(order["usd"]) * D(rate))
        calc["Order conversion"] = (
            f"{order['order_value']} {order['currency']} × {FX[order['currency']]} = USD {order['usd']}"
        )
        calc["Tier penalty"] = f"{order['usd']} × {rate} = USD {penalty}"
        calc["Non-overlapping liability"] = (
            f"Higher of USD {penalty} penalty and USD {cents(claim)} refund = USD {item['impact']}"
        )
        hypothesis = "Transit disruption or missing scans could explain the gap."
        missing = "Request the movement log and proof of delivery. The scans alone do not establish responsibility."
    elif kind == "Stalled shipment":
        hypothesis = "A scan feed outage or a transit hold is possible."
        missing = "Ask dispatch for the last physical handoff and carrier feed status."
    else:
        if item["impact"] is not None:
            calc["Unsupported charge"] = (
                f"Unmatched charge counted once, USD {item['impact']}, pending verification."
            )
        hypothesis = (
            "A missing source row or incorrect reference may explain the mismatch."
        )
        missing = (
            "Compare original identifiers and excluded rows before assigning a charge."
        )
    item.update(
        calculation=calc, observations=facts, hypothesis=hypothesis, missing=missing
    )

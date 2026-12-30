from datetime import datetime, timedelta
from pathlib import Path
import csv, json

base = Path(__file__).resolve().parents[1] / "data"
fields = dict(
    erp="order_id customer_name customer_tier carrier_code created_at promised_delivery_at order_value currency order_status",
    tracking="event_id order_id carrier_code status event_timestamp",
    billing="invoice_id order_id carrier_code amount currency invoice_date",
)
optional = dict(
    erp="contracted_shipping_rate contracted_currency shipment_id customer_email service_level",
    tracking="received_at shipment_id location",
    billing="transaction_type shipment_id charge_type payment_status related_invoice_id",
)
aliases = dict(
    orderId="order_id",
    order_number="order_id",
    promisedDate="promised_delivery_at",
    promised_delivery="promised_delivery_at",
    carrierCode="carrier_code",
    contractedRate="contracted_shipping_rate",
    eventId="event_id",
    timestamp="event_timestamp",
    eventTime="event_timestamp",
)
schema = {
    s: dict(
        required=f.split(),
        optional=optional[s].split(),
        aliases={
            k: v for k, v in aliases.items() if v in (f + " " + optional[s]).split()
        },
    )
    for s, f in fields.items()
}
(base / "schema.json").write_text(json.dumps(schema, indent=2))
for name in [
    "clean",
    "dirty",
    "replacement",
    "schema_drift",
    "fatal_invalid",
    "templates",
    "golden",
]:
    folder = base / ("templates" if name == "templates" else "samples/" + name)
    folder.mkdir(parents=True, exist_ok=True)
    erp, tracking, billing = [], [], []
    dirty = name in ["dirty", "schema_drift", "replacement"]
    for i in range(1, 2 if name in ("templates", "golden") else 193):
        order = ("RP" if name == "replacement" else "SS") + f"-{i:04}"
        carrier = ["Atlas", "Northstar", "Relay", "Summit"][i % 4]
        day = datetime(2026, 12, 1) + (timedelta(days=i % 23))

        def ts(h):
            return (day + timedelta(hours=h)).isoformat() + "Z"

        gold = name == "golden"
        cancel = dirty and i % 31 == 0
        active = dirty and i % 11 == 0
        late = gold or dirty and i % 5 == 0
        erp.append(
            dict(
                order_id=order,
                customer_name=f"Studio {i}",
                customer_tier="Enterprise" if gold or i % 3 == 0 else "Standard",
                carrier_code="" if dirty and i == 2 else carrier,
                created_at=day.strftime("%Y/%m/%d"),
                promised_delivery_at=ts(72),
                order_status="Cancelled" if cancel else "Confirmed",
                currency="USD",
                order_value="2,000.00" if gold else str(500 + i * 21),
                contracted_shipping_rate="150",
            )
        )
        if not cancel:
            for j, status in enumerate(
                ["PickedUp", "InTransit"] + ([] if active else ["Delivered"])
            ):
                tracking.append(
                    dict(
                        order_id=order,
                        carrier_code=carrier,
                        event_id=f"{order}-E{j}",
                        status=status,
                        event_timestamp=ts([4, 30, 90 if late else 72][j]),
                    )
                )
        billing.append(
            dict(
                order_id=order,
                carrier_code=carrier,
                invoice_id=order + "-B",
                amount=(
                    "210"
                    if gold
                    else (
                        "151"
                        if i == 1
                        else (
                            str(165 + i)
                            if dirty and i % 7 == 0
                            else "120" if i % 8 == 0 else "$150"
                        )
                    )
                ),
                currency="GBP" if i % 8 == 0 and not (dirty and i % 7 == 0) else "USD",
                invoice_date=ts(96),
                transaction_type="CarrierCharge",
            )
        )
        if dirty and i % 17 == 0:
            billing.append(dict(billing[-1], invoice_id=order + "-D"))
        if dirty and i == 15:
            billing.append(
                dict(
                    billing[-1],
                    invoice_id=order + "-R",
                    amount="95",
                    transaction_type="CustomerRefundClaim",
                )
            )
    if dirty:
        tracking.reverse()
        tracking.extend(
            [
                tracking[0],
                dict(tracking[3], status="Delayed"),
                dict(tracking[1], event_id="Lost", order_id="Unknown"),
                dict(tracking[2], event_id="Bad", event_timestamp="03/04/2026"),
            ]
        )
        billing.extend(
            [
                billing[1],
                dict(billing[2], amount="275"),
                dict(billing[4], order_id="Missing", invoice_id="Orphan"),
                dict(billing[4], invoice_id="Bad", amount="-1"),
                dict(billing[4], currency="XYZ"),
            ]
        )
        erp.extend(
            [
                erp[0].copy(),
                dict(erp[6], order_value="99"),
                dict(erp[8], order_id="New", created_at="yesterday"),
            ]
        )
    if name in ["schema_drift", "fatal_invalid"]:
        for r in erp:
            r["promisedDate" if name == "schema_drift" else "unmapped"] = r.pop(
                "promised_delivery_at"
            )
    for s, rows in zip(fields, (erp, tracking, billing)):
        (folder / (s + ".json")).write_text(
            json.dumps(rows, separators=(",", ":")) + "\n"
        )
        with (folder / (s + ".csv")).open("w", newline="") as file:
            w = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

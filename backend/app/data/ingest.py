import csv, json, re, io, hashlib
from datetime import datetime, timezone
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from collections import defaultdict

DATA = Path(__file__).resolve().parents[2] / "data"
schema = json.loads((DATA / "schema.json").read_text())
ASOF = "2026-12-30T00:00:00+00:00"
from app.core.policy import POLICY

FX = {k: D(v) for k, v in POLICY["fx"].items()}


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(items):
    d = {}
    for k, v in items:
        require(k not in d, "Duplicate JSON field " + k[:50])
        d[k] = v
    return d


def mapped(s, r):
    m = {}
    for k, v in r.items():
        key = re.sub(r"\s+", "_", k.strip())
        key = schema[s]["aliases"].get(key, key.lower())
        require(key and key not in m, "Ambiguous column " + key)
        m[key] = v
    return m


def parse(s, name, b):
    require(0 < len(b) <= 5000000, "Empty file or over 5 MB")
    t = b.decode("utf-8-sig")
    if name.lower().endswith(".csv"):
        reader = csv.reader(io.StringIO(t), strict=True)
        keys = next(reader, [])
        require(len(set(keys)) == len(keys), "Duplicate CSV header")
        headers = set(mapped(s, dict.fromkeys(keys)))
        rows = [
            (
                dict(zip(keys, line))
                if len(line) == len(keys)
                else {"invalid_columns": line}
            )
            for line in reader
            if line
        ]
    else:
        require(name.lower().endswith(".json"), "Use CSV or JSON")
        rows = json.loads(
            t,
            parse_float=str,
            parse_int=str,
            object_pairs_hook=unique,
            parse_constant=lambda _: require(False, "Invalid number"),
        )
        if isinstance(rows, dict):
            rows = rows.get("records", [rows] if s == "tracking" else None)
        require(isinstance(rows, list), "Expected a JSON array")
        headers = {k for r in rows if isinstance(r, dict) for k in mapped(s, r)}
        if not rows and s != "erp":
            return []
    require(len(rows) <= 5000, "Maximum 5000 rows per file")
    missing = set(schema[s]["required"]) - headers
    require(not missing, "Missing fields " + ", ".join(sorted(missing)))
    require("\\u0000" not in json.dumps(rows), "Unsupported null character")
    json.dumps(rows, ensure_ascii=False).encode()
    return rows


def stamp(x, field="as_of"):
    try:
        dt = datetime.fromisoformat(x.replace("/", "-"))
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        raise ValueError(field + " must use YYYY-MM-DD or ISO timestamp")


def cents(x):
    return str(x.quantize(D(".01"), rounding=ROUND_HALF_UP))


def money(v, c, k):
    require(c in FX, k + " unsupported currency " + c)
    if v[:1] in ["$", "€", "£"]:
        require({"$": "USD", "€": "EUR", "£": "GBP"}[v[0]] == c, k + " symbol mismatch")
        v = v[1:]
    require(
        re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,6})?", v) and len(v) <= 20,
        k + " requires nonnegative decimal",
    )
    x = D(v.replace(",", ""))
    require(x <= 10**10, k + " too large")
    return cents(x * FX[c])


def normalize(s, raw, at):
    require(isinstance(raw, dict), "Expected object")
    require(
        len(raw) <= 48
        and all(
            isinstance(v, (str, int, type(None))) and len(str(v)) <= 256
            for v in raw.values()
        ),
        "Expected short scalar fields",
    )
    r = {
        k: str(v).strip()
        for k, v in mapped(s, raw).items()
        if v not in ("", None) and k in schema[s]["required"] + schema[s]["optional"]
    }
    for k in schema[s]["required"]:
        if k != "carrier_code" or s != "erp":
            require(r.get(k), k + " is required")
    for k in ["order_id", "event_id", "invoice_id", "shipment_id", "carrier_code"]:
        if r.get(k):
            require(re.fullmatch(r"[\w. /:-]{1,64}", r[k]), k + " invalid identifier")
    r["carrier_code"] = r.get("carrier_code", "").upper()

    def enum(k, choices, default=""):
        opts = {x.lower(): x for x in choices.split()}
        v = r.get(k, default).lower()
        require(v in opts, k + " expected " + choices)
        r[k] = opts[v]

    for k in [
        "created_at",
        "promised_delivery_at",
        "event_timestamp",
        "received_at",
        "invoice_date",
    ]:
        if k in r:
            r[k] = stamp(r[k], k)
            if k not in ("promised_delivery_at", "received_at"):
                require(r[k] <= at, k + " after analysis time")
    if s != "tracking":
        r["currency"] = r["currency"].upper()
        k = "order_value" if s == "erp" else "amount"
        r["usd"] = money(r[k], r["currency"], k)
        r[k] = format(D(r[k].lstrip("$£€").replace(",", "")).normalize(), "f")
    if s == "erp":
        enum("order_status", "Confirmed Completed Cancelled")
        enum("customer_tier", "Enterprise Standard")
        require(
            r["promised_delivery_at"] >= r["created_at"], "Promise precedes creation"
        )
        if r.get("customer_email"):
            require(
                re.fullmatch(r"[^@\s]+@example\.(invalid|com)", r["customer_email"]),
                "Use example.com for customer_email",
            )
        r["rate"] = (
            money(
                r["contracted_shipping_rate"],
                r.get("contracted_currency", r["currency"]).upper(),
                "contracted_shipping_rate",
            )
            if r.get("contracted_shipping_rate")
            else None
        )
        return (r["order_id"],), r
    if s == "tracking":
        enum("status", "PickedUp InTransit Delayed OutForDelivery Delivered Cancelled")
        return (r["carrier_code"], r["event_id"]), r
    enum(
        "transaction_type",
        "CarrierCharge CustomerRefundClaim CarrierCredit",
        "CarrierCharge",
    )
    enum("charge_type", "Freight Fuel Surcharge Accessorial Insurance Tax", "Freight")
    if r.get("payment_status"):
        enum("payment_status", "Unpaid Paid Disputed Credited Pending")
    return (r["carrier_code"], r["invoice_id"], r["transaction_type"]), r


def stage(rows, at):
    stats = {
        s: dict(received=0, accepted=0, duplicates=0, rejected=0, orphans=0)
        for s in schema
    }
    groups = defaultdict(list)
    bad = {}
    valid = []
    links = defaultdict(set)
    finger = []
    for n, s, r in rows:
        stats[s]["received"] += 1
        try:
            key, v = normalize(s, r, at)
            if s == "tracking":
                v.pop(
                    "received_at", None
                )  # receipt metadata remains in immutable raw evidence
            groups[s, key].append((n, v))
            finger.append((s, digest(v)))
        except ValueError as e:
            bad[n] = str(e)
            finger.append((s, digest(r)))
    for (s, key), items in sorted(groups.items(), reverse=True):
        n, v = items[0]
        if any(x != v for _, x in items):
            for i, _ in items:
                bad[i] = "Conflicting " + s + " ID " + key[-1]
            continue
        oid = v["order_id"]
        if s != "erp":
            links[oid].add(v["carrier_code"])
        elif not v["carrier_code"]:
            if len(links[oid]) != 1:
                for i, _ in items:
                    bad[i] = "carrier_code not uniquely recoverable"
                continue
            v["carrier_code"] = next(iter(links[oid]))
            v["repaired"] = True
        stats[s]["duplicates"] += len(items) - 1
        stats[s]["accepted"] += 1
        valid.append(dict(n=n, s=s, k=digest(key), oid=oid, p=json.dumps(v)))
    orders = {v["oid"] for v in valid if v["s"] == "erp"}
    require(orders, "No valid ERP orders")
    for v in valid:
        if v["oid"] not in orders:
            stats[v["s"]]["orphans"] += 1
    for a in stats.values():
        a["rejected"] = a["received"] - a["accepted"] - a["duplicates"]
    require(
        sum(a["rejected"] for a in stats.values()) == len(bad), "Accounting mismatch"
    )
    return valid, bad, stats, digest([at, sorted(finger), POLICY])

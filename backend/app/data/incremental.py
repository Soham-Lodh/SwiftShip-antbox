"""Reuse unaffected case calculations while validating natural keys globally."""

import json
from collections import defaultdict
from decimal import Decimal
from app.core.db import sql
from app.domain.finance import reconcile


def affected(c, w, valid, at, conflicts):
    previous = {
        r.n: (r.source, r.payload)
        for r in sql(c, "select n,source,payload from canonical where w=:w", w=w)
    }
    next_rows = {r["n"]: (r["s"], json.loads(r["p"])) for r in valid}
    changed = set(conflicts)
    for n in previous.keys() | next_rows.keys():
        if previous.get(n) != next_rows.get(n):
            for rows in [previous, next_rows]:
                if n in rows:
                    changed.add(rows[n][1]["order_id"])
    # A new conflict can involve two previously unseen source identifiers.
    shipments = defaultdict(set)
    for rows in [previous, next_rows]:
        for source, row in rows.values():
            if source == "erp":
                shipments[row.get("shipment_id", row["order_id"])].add(row["order_id"])
    for siblings in shipments.values():
        if siblings & changed:
            changed.update(siblings)
    cases, orders = reconcile(
        (v for v in next_rows.values() if v[1]["order_id"] in changed), at, conflicts
    )
    cases.extend(
        r.payload
        for r in sql(c, "select payload from cases where w=:w", w=w)
        if r.payload["order"] not in changed
    )
    orders.extend(
        row
        for row in sql(
            c, "select snapshot->'orders' from reports where w=:w", w=w
        ).scalar()
        if row["order"] not in changed
    )
    cases.sort(key=lambda x: (-Decimal(x["impact"] or "-1"), x["id"]))
    return cases, sorted(orders, key=lambda x: x["order"])

"""Read-only report tools. Model output never controls SQL or arithmetic."""

from typing import Literal
import re
from pydantic import BaseModel, Field
from app.domain.ledger import simulate, D, BILL


class Plan(BaseModel):
    tool: Literal[
        "sla_rank",
        "billing_compare",
        "largest_unpaid",
        "approved",
        "replay",
        "duplicate_credits",
        "recovery",
        "scenario",
    ]
    limit: int = Field(default=5, ge=1, le=20)
    percent: int = Field(default=0, ge=0, le=100)
    bucket: Literal["billing", "sla", "orphan"] = "sla"


def plan(q):
    pct = re.search(r"(?<![.\d-])(100|[0-9]{1,2})\s*(?:%|percent)", q)
    if pct and re.search("sav|reduc|prevent|what if", q):
        buckets = [k for k in ["billing", "sla", "orphan"] if k in q]
        if len(buckets) == 1:
            return Plan(tool="scenario", percent=int(pct[1]), bucket=buckets[0])
    if "unpaid" in q and re.search("largest|top|overcharg", q):
        n = re.search(r"\b(\d+|one|two|three|four|five)\b", q)
        value = n[1] if n else "5"
        return Plan(
            tool="largest_unpaid",
            limit=(
                min(20, max(1, int(value)))
                if value.isdigit()
                else "zero one two three four five".split().index(value)
            ),
        )
    if "sla" in q and re.search("worst|rank|compar", q):
        return Plan(tool="sla_rank")
    if "compar" in q and re.search("bill|overcharg", q):
        return Plan(tool="billing_compare")
    if "duplicate" in q and "credit" in q:
        return Plan(tool="duplicate_credits")
    if "approv" in q and re.search("unresolved|open|pending", q):
        return Plan(tool="approved")
    if "replay" in q and re.search("chang|delta|after", q):
        return Plan(tool="replay")
    if re.search("recovery status|recovery report|how much.*recovered", q):
        return Plan(tool="recovery")


def run(p, data, carriers):
    tool = p.tool
    rows = data["cases"]
    report = data["report"]
    metrics = [
        x for x in report["carrier_metrics"] if not carriers or x["name"] in carriers
    ]
    refs = []
    if tool == "scenario":
        value = simulate(rows, **{p.bucket: p.percent})
        text = f"Reducing outstanding {p.bucket} exposure by {p.percent}% would save an estimated USD {value}, assuming proportional financial impact."
    elif tool == "sla_rank":
        ranked = sorted((x for x in metrics if x["rate"]), key=lambda x: -D(x["rate"]))
        text = "\n".join(
            f"{x['name']} · {x['breaches']}/{x['eligible']} eligible orders breached ({x['rate']}%)"
            for x in ranked[: p.limit]
        )
    elif tool == "billing_compare":
        text = "\n".join(
            f"{x['name']} · USD {x['billing']} across {x['overcharges']} overcharges"
            for x in metrics
        )
    elif tool == "replay":
        row = next((x for x in data["changes"] if x["mode"] == "Replay"), None)
        text = (
            f"Workspace replay r{row['revision']} · USD {row['before_usd']} → USD {row['after_usd']} ({row['after_usd']-row['before_usd']:+.2f})"
            if row
            else "No replay in the last 20 revisions."
        )
    elif tool == "recovery":
        text = " · ".join(
            f"{k.replace("_"," ").title()} USD {report['recovery'][k]}"
            for k in [
                "identified",
                "approved",
                "disputed",
                "source_confirmed",
                "operator_recorded",
                "prevented",
                "confirmed_remaining",
                "projected_remaining",
            ]
        )
    else:
        if tool == "approved":
            refs = [
                x
                for x in rows
                if x["approved"]
                and D(x["impact"] or 0) > 0
                and x["state"] != "Resolved"
            ]
        elif tool == "duplicate_credits":
            refs = [x for x in rows if x.get("duplicate") and D(x["credit"]) > 0]
        else:
            refs = sorted(
                [
                    x
                    for x in rows
                    if x["type"] == BILL
                    and x.get("payment") == "Unpaid"
                    and D(x["impact"] or 0) > 0
                ],
                key=lambda x: (-D(x["impact"]), x["id"]),
            )
        refs = refs[: p.limit]
        text = "\n".join(
            f"{x['order']} · {x.get('invoice')} · billed USD {x.get('invoice_usd','unknown')} · overcharge USD {x['impact']} · {x['state']}"
            for x in refs
        )
    return dict(
        answer=text or "No matching verified records in this scope.",
        revision=data["revision"],
        mode="Report analysis",
        cases=refs,
    )

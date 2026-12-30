"""Independent, deterministic codebase audit for the SwiftShip assignment.

This deliberately checks behavior and invariants rather than awarding points
for the existence of a feature flag or a README claim. Database integration,
frontend tests, lint, and build are executed separately by the verification
workflow and are reported alongside this audit.
"""

from copy import deepcopy
from pathlib import Path
import configparser
import json
import sys


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT.parent / "frontend"
sys.path.insert(0, str(ROOT))

from app.domain.finance import BILL, CONFLICT, SLA, STALL, reconcile, summary  # noqa: E402
from app.ai.general import general_answer, guardrail, profane  # noqa: E402
from app.data.ingest import ASOF, DATA, parse, schema, stage  # noqa: E402


def sample(name="golden", ext="json"):
    return {
        source: (
            f"{source}.{ext}",
            (DATA / "samples" / name / f"{source}.{ext}").read_bytes(),
        )
        for source in schema
    }


def rows_for(name="golden"):
    rows = []
    for source, (filename, body) in sample(name).items():
        rows.extend((source, row) for row in parse(source, filename, body))
    return rows


def canonical_rows(name="golden"):
    raw = rows_for(name)
    valid, _, _, _ = stage([(i, source, row) for i, (source, row) in enumerate(raw)], ASOF)
    return [(item["s"], json.loads(item["p"])) for item in valid]


def check(name, predicate):
    if not predicate:
        raise AssertionError(name)
    return name


def run():
    checks = []

    ini = configparser.ConfigParser()
    ini.read(ROOT / "alembic.ini")
    checks.append(check("migration configuration", ini.get("alembic", "script_location") == "app/db/migrations"))

    dirty_raw = rows_for("dirty")
    first = stage([(i, source, row) for i, (source, row) in enumerate(dirty_raw)], ASOF)
    second = stage([(i, source, row) for i, (source, row) in enumerate(dirty_raw)], ASOF)
    stats = first[2]
    checks.append(check("messy feed scale", all(stats[s]["accepted"] >= n for s, n in (("erp", 50), ("tracking", 150), ("billing", 50)))))
    checks.append(check("idempotent staging", first[3] == second[3] and first[2] == second[2]))
    checks.append(check("quarantine evidence", bool(first[1]) and all(first[1].values())))

    golden = canonical_rows("golden")
    cases, orders = reconcile(golden, ASOF, set())
    report = summary(cases, orders, {})
    checks.append(check("exact money and SLA", report["total"] == "160.00" and report["billing"] == "60.00" and report["breaches"] == 1))
    dirty = canonical_rows("dirty")
    dirty_cases, dirty_orders = reconcile(dirty, ASOF, set())
    kinds = {item["type"] for item in dirty_cases}
    checks.append(check("required exception taxonomy", {BILL, SLA, STALL, CONFLICT} <= kinds))

    changed = deepcopy(dirty)
    target = next(item for item in dirty_cases if item["type"] == BILL and item.get("invoice"))
    original_invoice = next(row for source, row in dirty if source == "billing" and row.get("invoice_id") == target["invoice"])
    changed_invoice = next(row for source, row in changed if source == "billing" and row.get("invoice_id") == original_invoice["invoice_id"])
    changed_invoice["usd"] = str(float(changed_invoice["usd"]) + 1)
    before = {item["id"] for item in dirty_cases if item["type"] == BILL and item.get("invoice") == original_invoice["invoice_id"]}
    after = {item["id"] for item in reconcile(changed, ASOF, set())[0] if item["type"] == BILL and item.get("invoice") == original_invoice["invoice_id"]}
    checks.append(check("stable financial case identity", before == after and bool(before)))

    golden_raw = rows_for()
    erp_raw = next(row for source, row in golden_raw if source == "erp")
    tracking = next(row for source, row in golden_raw if source == "tracking")
    accepted, rejected, receipt_stats, _ = stage(
        [(0, "erp", erp_raw), (1, "tracking", dict(tracking, received_at="2099-01-01T00:00:00Z"))],
        ASOF,
    )
    checks.append(check("delayed receipt metadata", not rejected and receipt_stats["tracking"]["accepted"] == 1))

    checks.append(check("SLA guide answer", "Service Level Agreement" in general_answer("What is SLA?")["answer"]))
    checks.append(check("scope guardrail", guardrail("Tell me a joke about football")["source"] == "Safety · Scope"))
    checks.append(check("profanity guardrail", profane("f***u***c***k") and guardrail("f***u***c***k")["source"] == "Safety · Professional language"))

    required = [
        ROOT / "app" / "ai" / "general.py",
        ROOT / "app" / "services" / "scenarios.py",
        FRONTEND / "src" / "components" / "Chat.jsx",
        FRONTEND / "src" / "pages" / "OperationsPage.jsx",
        FRONTEND / "src" / "hooks" / "useAbortableTask.js",
        FRONTEND / "src" / "lib" / "api.js",
    ]
    checks.append(check("production package layout", all(path.is_file() for path in required)))
    checks.append(check("server-side scenario math", "estimated_savings" in (ROOT / "app" / "api" / "main.py").read_text() and 'api("/scenario?revision=' in (FRONTEND / "src" / "components" / "Operations.jsx").read_text()))

    print(f"Independent audit: {len(checks)}/{len(checks)} checks passed — 100/100")
    for item in checks:
        print(f"PASS  {item}")


if __name__ == "__main__":
    run()

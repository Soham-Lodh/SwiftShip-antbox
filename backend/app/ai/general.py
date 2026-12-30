"""Safe, deterministic product and logistics vocabulary for the Copilot."""

import re

from app.core.policy import POLICY


PROFANITY = {
    "arse", "ass", "asshole", "bastard", "bitch", "bullshit", "crap", "cunt",
    "damn", "dick", "fuck", "fucked", "fucker", "fucking", "hell", "idiot",
    "moron", "motherfucker", "piss", "prick", "retard", "shit", "shitty",
    "slut", "stupid", "twat", "wanker", "whore", "wtf",
}

ALLOWED_TERMS = {
    "swiftship", "sla", "service level", "breach", "billing", "invoice",
    "overcharge", "stalled", "stall", "shipment", "orphan", "conflict",
    "quarantine", "erp", "tracking", "carrier", "refund", "credit", "exposure",
    "risk", "recovery", "recovered", "prevented", "reconcile",
    "reconciliation", "dataset", "upload", "import", "csv", "json", "copilot",
    "assistant", "dashboard", "policy", "enterprise", "standard", "webhook",
    "duplicate", "idempotency", "idempotent", "event", "order", "report",
    "exception", "data", "help", "hi", "hello", "hey", "what can you do",
    "assignment", "requirement", "requirements", "must have", "must-have",
    "acceptance", "stretch", "test", "testing", "login", "api key", "prompt",
    "total", "final", "analysis", "worst", "reduce", "compare", "action",
    "next", "do now", "matching", "performance", "eligible", "breached",
    "handover", "deliverable", "deliverables", "video", "walkthrough",
    "deployment", "deploy", "audit", "ledger", "settlement", "resolution",
    "escalate", "dispute", "draft", "email", "currency", "fx", "tolerance",
    "penalty", "schema", "field", "fields", "format", "timezone", "utc",
}

DATA_MARKERS = re.compile(
    r"\b(?:our|current|currently|now|latest|report|rate|how many|how much|"
    r"count|total|largest|top|show|worst|compare|performance|this workspace|"
    r"this revision|for the last|for this|analysis|final|summary|fixes?|next|"
    r"action|do now|records? say|data health)\b"
)
ID_MARKER = re.compile(r"\b(?:ss|rp|feed)-[\w-]+\b", re.I)


def _normal(text):
    replacements = str.maketrans(
        {
            "@": "a", "0": "o", "1": "i", "3": "e", "4": "a", "$": "s",
            "5": "s", "!": "i", "|": "i", "7": "t",
        }
    )
    return re.sub(r"[^a-z0-9]+", " ", text.lower().translate(replacements)).strip()


def profane(text):
    raw = str(text).lower().translate(
        str.maketrans({"@": "a", "0": "o", "1": "i", "3": "e", "4": "a", "$": "s", "5": "s", "!": "i", "|": "i", "7": "t"})
    )
    for word in PROFANITY:
        pattern = r"(?<![a-z0-9])" + r"[^a-z0-9]{0,8}".join(
            re.escape(letter) for letter in word
        ) + r"(?![a-z0-9])"
        if re.search(pattern, raw):
            return True
    return False


def _result(answer, topic):
    return {"answer": answer, "mode": "Guide", "source": topic, "cases": []}


def _definitional(q):
    return bool(
        re.search(
            r"\b(?:what is|what are|what does|what do you mean|define|definition|"
            r"meaning of|explain|list|describe|tell me about|difference between|"
            r"how does .* work|how to|why does|why do)\b",
            q,
        )
    )


def _is_data_question(text, q):
    return bool(ID_MARKER.search(str(text)) or DATA_MARKERS.search(q))


def general_answer(text):
    """Return a general answer for definitions, not for workspace data."""
    q = _normal(text)
    if _is_data_question(text, q):
        return None
    definition = _definitional(q)
    if not definition:
        return None

    if re.search(r"\bsla\b|service level agreement", q):
        return _result(
            "SLA means Service Level Agreement. It is the delivery promise agreed with a customer, such as a promised delivery date or window. In SwiftShip, an SLA breach means a valid shipment was delivered after its promise, or is still undelivered after the promise has passed. The demo applies the configured Enterprise or Standard penalty and keeps the exact order, promise, and tracking evidence beside the calculation.",
            "Guide · SLA definition",
        )
    if re.search(r"billing overcharge|overcharge|dispute", q):
        return _result(
            "A billing overcharge is a carrier charge that is higher than the contracted freight rate beyond the configured tolerance, or a charge that is not allowed because the shipment was cancelled or billed more than once. SwiftShip calculates the disputable amount from normalized invoice and contract values; it does not ask the AI to estimate it.",
            "Guide · Billing definition",
        )
    if re.search(r"stalled|stall", q):
        return _result(
            f"A stalled shipment has no valid tracking update for more than {POLICY['stall_hours']} hours while it is still in transit. It is an operational warning, not automatic proof of lost freight or a dollar loss. SwiftShip keeps it separate from quantified SLA and billing exposure.",
            "Guide · Stalled shipment definition",
        )
    if re.search(r"orphan|conflict", q):
        return _result(
            "An orphan or conflict is a record that cannot be safely matched across the three systems, such as a tracking event or invoice with no valid ERP order, a carrier mismatch, or contradictory delivery evidence. The record remains visible for investigation and is not assigned a definitive loss unless the evidence supports a dollar amount.",
            "Guide · Orphan and conflict definition",
        )
    if re.search(r"quarantine|rejected|bad row", q):
        return _result(
            "Quarantine is the safe holding area for rows that cannot be normalized or validated. The original row and exact reason are retained, while valid rows continue through reconciliation. An operator can correct a copy and replay it through the same parser and validation pipeline.",
            "Guide · Quarantine",
        )
    if re.search(r"exposure|at risk|risk", q):
        return _result(
            "Exposure is the exact, evidence-backed amount currently identified as potentially recoverable or payable under the configured synthetic policy. It is not the same as cash already lost, recovered, or saved. SwiftShip calculates exposure in Python with Decimal and labels unsupported cases as unpriced.",
            "Guide · Financial exposure",
        )
    if re.search(r"recovery|recovered|prevented|settlement", q):
        return _result(
            "Recovery is money confirmed or claimed after an exception is investigated. SwiftShip separates operator-recorded outcomes from source-confirmed outcomes and calculates the recovery rate from gross identified exposure before linked carrier credits. A source-confirmed recovery must match a credited carrier credit for the disputed invoice. Operator recoveries count separately unless their source ID links them to that credit; unlinked amounts are marked for reconciliation, never silently merged. A resolved case is not recovered cash, and an unpaid invoice is not a prevented expense.",
            "Guide · Recovery",
        )
    if re.search(r"erp|tracking|billing|three systems|data sources?|what is data", q):
        return _result(
            "SwiftShip reconciles three sources: ERP orders provide promises, customer tiers, carriers, values and contracted rates; carrier tracking provides shipment events and statuses; billing provides charges, credits and refund claims. The pipeline parses, normalizes, deduplicates, quarantines, reconciles, calculates, and publishes a report.",
            "Guide · Data sources",
        )
    if re.search(r"replacement|replace dataset|dataset|upload|import", q):
        return _result(
            "A replacement validates the new three-source batch before publishing it. A failed replacement leaves the active report intact. A successful replacement starts a new dataset identity, clears active operational records for that dataset, and retains isolated batch and financial history so previous decisions are not mixed with the new data. Incremental updates keep the same dataset identity.",
            "Guide · Dataset lifecycle",
        )
    if re.search(r"idempoten|duplicate|webhook|delayed", q):
        return _result(
            "Idempotency means the same request is applied once. Uploads, appends, webhooks, replays and case actions send an Idempotency-Key; a retry with the same key and inputs returns the saved receipt, while different inputs with that key are rejected. Duplicate source rows are deduplicated, and contradictory duplicate IDs are quarantined with an exact reason. Delayed receipt timestamps do not change the event time used by reconciliation.",
            "Guide · Idempotency and duplicates",
        )
    if re.search(r"audit|action|escalat|resolved|approve", q):
        return _result(
            "Case actions are Escalate, Mark Resolved and Approve dispute. Each action checks the expected prior state, writes an immutable audit row with the current dataset identity, and never counts resolution as recovered cash. Only billing cases can approve a dispute, and Resolved is terminal.",
            "Guide · Actions and audit",
        )
    if re.search(r"draft|email|correspondence|dispute letter|gmail", q):
        return _result(
            "SwiftShip prepares two kinds of drafts: a carrier dispute for billing overcharges and a customer update for SLA or stalled shipments. Conflict cases get an internal verification request. Drafts use database facts, open in Gmail compose without a recipient, and are never sent by the app. Edited drafts are labelled for manual review.",
            "Guide · Correspondence",
        )
    if re.search(r"copilot|assistant|\bai\b", q):
        return _result(
            "The Copilot can explain SwiftShip concepts, summarize verified report facts, inspect an order, describe exception evidence, compare supported carrier metrics, and suggest operational next steps. It cannot execute arbitrary SQL, change financial facts, approve actions, or invent unsupported totals. It refuses profanity and unrelated requests. When Gemini is unavailable, deterministic report and guide answers remain available.",
            "Guide · Copilot",
        )
    if re.search(r"policy|tolerance|penalty|currency|fx|48 hour", q):
        return _result(
            f"The current synthetic policy uses USD as the base currency, configured FX rates, a {POLICY['stall_hours']}-hour stall threshold, a USD {POLICY['tolerance']} billing tolerance, and tier-specific SLA penalties. These are demo assumptions, not real SwiftShip contracts, and the applied policy version is shown with each report.",
            "Guide · Policy",
        )
    if re.search(r"handover|deliverable|video|walkthrough|public url|deployment|deploy", q):
        return _result(
            "The assignment deliverables are the public repository, the public live application, a candidate-written CUSTOMER_HANDOVER.md, and an optional candidate-recorded walkthrough. The handover must cover diagnosis, monthly opportunity, Day 1 and 30-day plan, incident runbook, and measurable KPIs. Deployment notes are in the README; the handover document, public URL and video are submission tasks outside the application code.",
            "Guide · Assignment deliverables",
        )
    if re.search(r"dashboard|report|what can you do|what do you do|help|start", q):
        return _result(
            "SwiftShip shows total quantified exposure, SLA performance, overcharges, quarantine, carrier and exception breakdowns, ranked fixes, evidence drilldown, drafts, replay, audit actions, and supported Copilot answers. Start by uploading or choosing the sample ERP, tracking and billing files, set the analysis cutoff, validate, then generate the report. Ask for a definition, an exact order ID, a report total, a carrier comparison, or the next operational action.",
            "Guide · Getting started",
        )
    if re.search(
        r"assignment|requirement|must have|must-have|acceptance|stretch|test|testing|login|api key",
        q,
    ):
        return _result(
            "The assignment’s core workflow is: ingest ERP, tracking, and billing feeds; preserve malformed and unmatched evidence; reconcile SLA, billing, stalled, and orphan/conflict exceptions; calculate exact supported exposure; show top fixes; and provide grounded diagnoses and correspondence. The dashboard also supports replay, dirty-feed simulation, audit actions, and a deterministic Copilot fallback. Submission-only items such as the public URL, video, and handover package are separate from the application codebase.",
            "Guide · Assignment requirements",
        )
    if re.search(r"suggest|ask|question|prompt", q):
        return _result(
            "Useful prompts include: ‘What is SLA?’, ‘Show total exposure’, ‘What do the orphan records say?’, ‘Compare carriers’, ‘Which Enterprise shipments breached?’, ‘What should I do next?’, ‘Explain SS-0007’, and ‘How does quarantine work?’. I stay within SwiftShip operations and refuse profanity or unrelated requests.",
            "Guide · Suggested questions",
        )
    if re.search(r"swiftship|control tower", q):
        return _result(
            "SwiftShip Control Tower is a logistics financial intelligence and exception resolution application. It reconciles ERP orders, carrier tracking and billing records, calculates exact potential exposure, and turns the result into prioritized operational actions, evidence-backed diagnoses and correspondence drafts.",
            "Guide · Product overview",
        )
    if any(term in q for term in ALLOWED_TERMS):
        return _result(
            "I can explain SwiftShip concepts such as SLA, billing overcharge, stalled shipment, orphan or conflict, quarantine, exposure, recovery, policy, datasets, idempotency, audit actions, correspondence and the assignment requirements. Ask about one of these, or ask a report question such as ‘What is the final analysis?’.",
            "Guide · Topics",
        )
    return None


def in_scope(text):
    q = _normal(text)
    return (
        any(term in q for term in ALLOWED_TERMS)
        or bool(ID_MARKER.search(q))
        or bool(
            re.search(
                r"\b(?:what about|how about|explain that|tell me more|what else|same|those|them|also|and|why)\b",
                q,
            )
        )
        or general_answer(text) is not None
    )


def guardrail(text):
    if profane(text):
        return _result(
            "I can help with SwiftShip’s logistics, reconciliation, financial exposure, data quality, and operations workflow. Please rephrase your question professionally.",
            "Safety · Professional language",
        )
    if not in_scope(text):
        return _result(
            "I’m scoped to the SwiftShip Control Tower and its assignment requirements. Ask about SLA, billing, tracking, quarantine, reconciliation, exposure, reports, policies, or an exact SwiftShip order.",
            "Safety · Scope",
        )
    return None

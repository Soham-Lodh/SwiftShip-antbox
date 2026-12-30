"""Safe, deterministic product and logistics vocabulary for the Copilot."""

import re

from app.core.policy import POLICY


PROFANITY = {
    "ass", "bastard", "bitch", "crap", "damn", "fuck", "fucking",
    "hell", "idiot", "shit", "stupid", "wtf",
}

ALLOWED_TERMS = {
    "swiftship", "sla", "service level", "breach", "billing", "invoice",
    "overcharge", "stalled", "shipment", "orphan", "conflict", "quarantine",
    "erp", "tracking", "carrier", "refund", "credit", "exposure", "risk",
    "recovery", "reconcile", "reconciliation", "dataset", "upload", "csv",
    "json", "copilot", "dashboard", "policy", "enterprise", "standard",
    "webhook", "duplicate", "event", "order", "report", "exception", "data",
    "help", "hi", "hello", "hey", "what can you do", "assignment",
    "requirement", "requirements", "must have", "must-have", "acceptance",
    "stretch", "test", "testing", "login", "api key", "prompt",
    "total", "final", "analysis", "worst", "reduce", "compare", "action",
    "next", "do now", "matching", "performance", "eligible", "breached",
}


def _normal(text):
    replacements = str.maketrans(
        {"@": "a", "0": "o", "1": "i", "3": "e", "4": "a", "$": "s", "5": "s"}
    )
    return re.sub(r"[^a-z0-9]+", " ", text.lower().translate(replacements)).strip()


def profane(text):
    normalized = _normal(text)
    if any(word in PROFANITY for word in normalized.split()):
        return True
    raw = str(text).lower()
    return any(
        re.search(pattern, raw)
        for pattern in (
            r"\bf[^a-z0-9]{0,5}u[^a-z0-9]{0,5}c[^a-z0-9]{0,5}k\b",
            r"\bs[^a-z0-9]{0,5}h[^a-z0-9]{0,5}i[^a-z0-9]{0,5}t\b",
            r"\bb[^a-z0-9]{0,5}i[^a-z0-9]{0,5}t[^a-z0-9]{0,5}c[^a-z0-9]{0,5}h\b",
        )
    )


def _result(answer, topic):
    return {"answer": answer, "mode": "Guide", "source": topic, "cases": []}


def general_answer(text):
    """Return a general answer when the user asks about SwiftShip concepts."""
    q = _normal(text)
    definition = bool(
        re.search(
            r"\bwhat is\b|\bwhat are\b|\bwhat does\b|\bdefine\b|\bmeaning of\b|\bexplain\b|\blist\b",
            q,
        )
    )
    if not definition:
        return None
    if re.search(r"\bsla\b", q):
        return _result(
            "SLA means Service Level Agreement. It is the delivery promise agreed with a customer, such as a promised delivery date or window. In SwiftShip, an SLA breach means a valid shipment was delivered after its promise, or is still undelivered after the promise has passed. The demo applies the configured Enterprise or Standard penalty and keeps the exact order, promise, and tracking evidence beside the calculation.",
            "Guide · SLA definition",
        )
    if re.search(r"billing overcharge|overcharge", q):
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
    if re.search(r"recovery|recovered|prevented", q):
        return _result(
            "Recovery is money confirmed or claimed after an exception is investigated. SwiftShip separates operator-recorded outcomes from source-confirmed outcomes, and a resolved case is not automatically counted as recovered cash.",
            "Guide · Recovery",
        )
    if re.search(r"erp|tracking|billing|three systems|data source", q):
        return _result(
            "SwiftShip reconciles three sources: ERP orders provide promises, customer tiers, carriers, values and contracted rates; carrier tracking provides shipment events and statuses; billing provides charges, credits and refund claims. The pipeline parses, normalizes, deduplicates, quarantines, reconciles, calculates, and publishes a report.",
            "Guide · Data sources",
        )
    if re.search(r"replacement|replace dataset|upload", q):
        return _result(
            "A replacement validates the new three-source batch before publishing it. A failed replacement leaves the active report intact. A successful replacement starts a fresh active analysis, clears active operational records for that dataset, and retains sanitized batch and financial history so previous decisions are not silently erased.",
            "Guide · Dataset lifecycle",
        )
    if re.search(r"copilot|ai|assistant", q):
        return _result(
            "The Copilot can explain SwiftShip concepts, summarize verified report facts, inspect an order, describe exception evidence, compare supported carrier metrics, and suggest operational next steps. It cannot execute arbitrary SQL, change financial facts, approve actions, or invent unsupported totals. When Gemini is unavailable, deterministic report and guide answers remain available.",
            "Guide · Copilot",
        )
    if re.search(r"policy|tolerance|penalty|currency|fx|48 hour", q):
        return _result(
            f"The current synthetic policy uses USD as the base currency, configured FX rates, a {POLICY['stall_hours']}-hour stall threshold, a USD {POLICY['tolerance']} billing tolerance, and tier-specific SLA penalties. These are demo assumptions, not real SwiftShip contracts, and the applied policy version is shown with each report.",
            "Guide · Policy",
        )
    if re.search(r"dashboard|report|what can you do|help", q):
        return _result(
            "SwiftShip shows total quantified exposure, SLA performance, overcharges, quarantine, carrier and exception breakdowns, ranked fixes, evidence drilldown, drafts, replay, audit actions, and supported Copilot answers. Ask for a definition, an exact order ID, a report total, a carrier comparison, or the next operational action.",
            "Guide · Getting started",
        )
    if re.search(
        r"assignment|requirement|must have|must-have|acceptance|stretch|testing|test suite|login|api key",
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
    return None


def in_scope(text):
    q = _normal(text)
    return (
        any(term in q for term in ALLOWED_TERMS)
        or bool(re.search(r"\b(?:ss|rp|feed)-[\w-]+\b", q))
        or bool(re.search(r"\b(?:what about|same|also|those|that|this|them|it|its)\b", q))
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

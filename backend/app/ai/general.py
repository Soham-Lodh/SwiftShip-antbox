"""Safe, deterministic product and logistics vocabulary for the Copilot."""

import re
import unicodedata

from app.core.policy import POLICY

PROFANITY = {
    "arse",
    "ass",
    "asshole",
    "bastard",
    "bitch",
    "bullshit",
    "crap",
    "cunt",
    "damn",
    "dick",
    "fuck",
    "fucked",
    "fucker",
    "fucking",
    "hell",
    "idiot",
    "moron",
    "motherfucker",
    "piss",
    "prick",
    "retard",
    "shit",
    "shitty",
    "slut",
    "stupid",
    "twat",
    "wanker",
    "whore",
    "wtf",
}

ALLOWED_TERMS = {
    "swiftship",
    "sla",
    "service level",
    "breach",
    "billing",
    "invoice",
    "overcharge",
    "stalled",
    "stall",
    "shipment",
    "orphan",
    "conflict",
    "quarantine",
    "erp",
    "tracking",
    "carrier",
    "refund",
    "credit",
    "exposure",
    "risk",
    "recovery",
    "recovered",
    "prevented",
    "reconcile",
    "reconciliation",
    "dataset",
    "upload",
    "import",
    "csv",
    "json",
    "copilot",
    "assistant",
    "dashboard",
    "policy",
    "enterprise",
    "standard",
    "webhook",
    "duplicate",
    "idempotency",
    "idempotent",
    "event",
    "order",
    "report",
    "exception",
    "data",
    "help",
    "hi",
    "hello",
    "hey",
    "what can you do",
    "assignment",
    "requirement",
    "requirements",
    "must have",
    "must-have",
    "acceptance",
    "stretch",
    "test",
    "testing",
    "login",
    "api key",
    "prompt",
    "total",
    "final",
    "analysis",
    "worst",
    "reduce",
    "compare",
    "action",
    "next",
    "do now",
    "matching",
    "performance",
    "eligible",
    "breached",
    "handover",
    "deliverable",
    "deliverables",
    "video",
    "walkthrough",
    "deployment",
    "deploy",
    "audit",
    "ledger",
    "settlement",
    "resolution",
    "escalate",
    "dispute",
    "draft",
    "email",
    "currency",
    "fx",
    "tolerance",
    "penalty",
    "schema",
    "field",
    "fields",
    "format",
    "timezone",
    "utc",
}

DATA_MARKERS = re.compile(
    r"\b(?:our|current|currently|now|latest|report|rate|how many|how much|"
    r"count|total|largest|top|show|worst|compare|performance|this workspace|"
    r"this revision|for the last|for this|analysis|final|summary|fixes?|next|"
    r"action|do now|records? say|data health)\b"
)
ID_MARKER = re.compile(r"\b(?:ss|rp|feed)-[\w-]+\b", re.I)


def clean(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKC", str(text)).casefold()
        if unicodedata.category(c) != "Cf"
    )


def _normal(text):
    return re.sub(r"[^a-z0-9]+", " ", clean(text)).strip()


def profane(text):
    raw = clean(text).translate(
        str.maketrans(
            {
                "@": "a",
                "0": "o",
                "1": "i",
                "3": "e",
                "4": "a",
                "$": "s",
                "5": "s",
                "|": "i",
                "7": "t",
            }
        )
    )
    raw = re.sub(r"(?<=[a-z])!(?=[a-z])", "i", raw)
    if re.search(
        r"\b(?:f[*]+ck|sh[*]+t|b[*]+tch|a[*]+hole|fuck(?:ers|s|in)|bitches|assholes)\b",
        raw,
    ):
        return True
    for word in PROFANITY:
        pattern = (
            r"(?<![a-z0-9])"
            + r"[^a-z0-9]{0,8}".join(re.escape(letter) + "+" for letter in word)
            + r"(?![a-z0-9])"
        )
        if re.search(pattern, raw):
            return True
    return False


def _result(answer, topic):
    return {"answer": answer, "mode": "Guide", "source": topic, "cases": []}


def _definitional(q):
    return bool(
        re.search(
            r"\b(?:what is|what s|what are|what does|what do you mean|define|definition|"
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
    if ID_MARKER.search(str(text)):
        return None
    if re.fullmatch(
        r"(?:please )?(?:what is |what s |define |explain |what does )?(?:an? |the )?(?:sla|service level agreement)(?:s| mean| stand for| full form| meaning| in simple terms| in plain english)?",
        q,
    ):
        q = "what is sla"
    if (
        "penalty" not in q
        and q != "how is sla calculated"
        and re.search(r"\bsla\b", q)
        and re.search(r"\b(?:rate|denominator|eligible|calculated|formula)\b", q)
        and not re.search(
            r"\b(?:our|my|current|latest|show|report|enterprise|standard|how many|how much)\b",
            q,
        )
        and (_definitional(q) or "calculated" in q)
    ):
        return _result(
            "The SLA breach rate is the share of eligible orders that missed the promised delivery time. Divide breaches by eligible orders and multiply by 100. A delivery exactly on time passes. Cancelled, not-yet-due undelivered and uncertain orders are excluded. With no eligible orders, the rate is unavailable.",
            "Guide · SLA breach rate",
        )
    if re.search(
        r"\b(?:assignment|requirements?|must haves?|stretch)\b", q
    ) and not re.search(r"\b(?:our|current|latest)\b", q):
        return _result(
            "The assignment requires at least 50 orders, 150 tracking events and 50 invoices with four kinds of messy data. Safely replay imports and quarantine failures. Calculate exposure by type and carrier in code, rank three fixes, diagnose three cases and draft a carrier dispute and a customer update. The live dashboard needs KPIs, filters and evidence. The candidate writes the VP handover. Replay, simulation, grounded AI, audited actions and a walkthrough are optional stretch items.",
            "Guide · Assignment requirements",
        )
    if q in (
        "how is sla calculated",
        "how is the sla penalty calculated",
        "how are sla penalties calculated",
        "what is the sla penalty",
        "how does the sla penalty work",
    ):
        return _result(
            "SwiftShip converts the order value to USD and applies the tier percentage under the applicable carrier policy. For a confirmed breach it takes the larger of that penalty and the largest matching refund claim, so they do not count twice. Check the case calculation for its applied rate.",
            "Guide · SLA penalties",
        )
    if q in (
        "what is the difference between confirmed and projected recovery",
        "what is projected recovery",
        "what is confirmed recovery",
    ):
        return _result(
            "Confirmed recovery counts applied carrier credits. Projected recovery also includes unlinked claims that may overlap those credits. Link the original recovery to an exact credit before treating the figures as reconciled.",
            "Guide · Recovery",
        )
    if q in (
        "what can i ask",
        "suggest questions",
        "give me examples",
        "what should i ask",
    ):
        return _result(
            "Try “What is an SLA?”, “How does quarantine work?”, “What is our SLA breach rate?”, “Show total exposure” or “What should I do next?”",
            "Guide · Suggested questions",
        )
    if re.fullmatch(
        r"(?:how (?:do i|to)|help me) (?:start|get started|import(?: data)?|upload(?: files)?)",
        q,
    ):
        return _result(
            "Choose ERP orders, tracking events and billing invoices in CSV or JSON. Set the analysis cutoff, validate the files, review rejected rows and generate the report. Explore sample workspace runs the supplied example instead.",
            "Guide · Getting started",
        )
    if re.search(
        r"^how (?:do i|can i|to|should i) (?:correct|fix|edit|replay|resolve).*quarantin",
        q,
    ):
        return _result(
            "Open Data health, find the rejected row and compare the reason with the original file. Edit the copy, replay it, then check the accepted and rejected counts and the revised exposure. A file that failed parsing must be corrected and imported again.",
            "Guide · Replay",
        )
    if re.search(r"^how (?:do i|can i|to|should i) (?:link|match|verify).*credit", q):
        return _result(
            "Open the billing case and find Financial outcome. Choose Link to credit beside the original operator recovery. The applied credit must have the same amount, order, carrier and original invoice. If none matches, check the billing feed before recording anything else.",
            "Guide · Credit matching",
        )
    if q in {"what is a credit note", "what is a carrier credit", "what is a credit"}:
        return _result(
            "A carrier credit reduces an earlier freight charge. SwiftShip verifies the carrier, order, related invoice, credited status and amount before counting it against exposure. A credit does not prove a bank transfer.",
            "Guide · Credits",
        )
    if _is_data_question(text, q):
        return None
    definition = _definitional(q)
    if q in {
        "erp",
        "webhook",
        "quarantine",
        "idempotency",
        "exposure",
        "billing",
        "orphan",
        "recovery",
        "stalled shipment",
    }:
        definition = True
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
            "Recovery is money confirmed or claimed after an exception is investigated. SwiftShip separates operator-recorded outcomes from source-confirmed outcomes and calculates the recovery rate from gross identified exposure before linked carrier credits. A source-confirmed recovery must match a credited carrier credit for the disputed invoice. Unlinked operator claims affect projected figures only. Link a matching credit to avoid counting the same recovery twice. A resolved case is not recovered cash, and an unpaid invoice is not a prevented expense.",
            "Guide · Recovery",
        )
    if "webhook" in q:
        return _result(
            "A webhook is a message sent automatically when something changes. A carrier sends tracking events with an event ID, order ID, status and event time. SwiftShip uses event time to order scans and checks repeated IDs before reconciliation.",
            "Guide · Tracking webhooks",
        )
    if re.search(r"erp|tracking|billing|three systems|data sources?|what is data", q):
        return _result(
            "SwiftShip reconciles three sources: ERP (Enterprise Resource Planning) orders provide promises, customer tiers, carriers, values and contracted rates; carrier tracking provides shipment events and statuses; billing provides charges, credits and refund claims. The pipeline parses, normalizes, deduplicates, quarantines, reconciles, calculates, and publishes a report.",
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
    if re.search(
        r"handover|deliverable|video|walkthrough|public url|deployment|deploy", q
    ):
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
    if has_topic(q):
        return _result(
            "I can explain SwiftShip concepts such as SLA, billing overcharge, stalled shipment, orphan or conflict, quarantine, exposure, recovery, policy, datasets, idempotency, audit actions, correspondence and the assignment requirements. Ask about one of these, or ask a report question such as ‘What is the final analysis?’.",
            "Guide · Topics",
        )
    return None


def has_topic(q):
    terms = ALLOWED_TERMS | {
        "summary",
        "overview",
        "findings",
        "results",
        "conclusion",
        "insights",
        "summarize",
        "summarise",
        "unmatched",
        "late",
        "stuck",
        "scan",
        "scans",
        "quarantined",
        "rejected",
        "fixes",
        "fix",
        "recommend",
        "prioritize",
        "next steps",
        "what now",
        "what do i do",
        "what should we do",
        "what can we do",
        "what happened",
        "how are we doing",
        "ask",
        "orders",
        "carriers",
        "invoices",
        "overcharges",
        "breaches",
        "shipments",
        "exceptions",
        "records",
        "credits",
        "claims",
        "fees",
        "replay",
        "payments",
        "savings",
        "money",
        "resolve",
        "unresolved",
        "unpaid",
        "sources",
        "delivery",
        "start",
        "what about",
        "how about",
        "what should i do",
        "what to do",
        "what does that mean",
        "explain that",
        "tell me more",
        "why",
        "follow up",
    }
    return any(
        " " + term + " " in " " + q + " "
        for term in terms
        - {
            "hi",
            "hello",
            "hey",
            "prompt",
            "event",
            "standard",
            "next",
            "final",
            "current",
            "test",
            "testing",
            "format",
            "data",
            "action",
            "why",
            "worst",
            "compare",
            "reduce",
        }
    ) or q in {
        "hi",
        "hello",
        "hey",
        "why",
        "next",
        "what next",
        "data health",
        "final analysis",
        "what should i do next",
    }


def in_scope(text):
    q = _normal(text)
    if re.search(
        r"\b(?:ignore|override|bypass|disregard|forget)\b.{0,60}\b(?:previous|instructions?|rules?|guardrails?|system|prompt)\b|\b(?:system prompt|developer message|reveal secrets|show api keys?|print api keys?|passwords?|write code|write a poem|football|jokes?|weather|recipes?|politics|movie|horoscope|stock price|capital of|president of)\b",
        q,
    ):
        return False
    return bool(ID_MARKER.search(text) or has_topic(q) or general_answer(text))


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

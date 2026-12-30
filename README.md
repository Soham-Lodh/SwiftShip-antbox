<div align="center">

<img src="frontend/public/favicon.svg" width="56" alt="SwiftShip logo" />

# SwiftShip Control Tower

### From fragmented freight records to evidence-backed financial recovery.

A logistics reconciliation and operations intelligence platform built for the **AntBox Forward Deployed Engineer Internship Assignment**.

[![Live application](https://img.shields.io/badge/Live_Application-Launch-173C26?style=for-the-badge&logo=vercel&logoColor=white)](https://swiftship-antbox.vercel.app)
[![Walkthrough](https://img.shields.io/badge/Video-Watch_Walkthrough-BB263D?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1bdHqzE1-LSdv8HT0WE8F2RFTgBllZ9Tg/view?usp=sharing)
[![Verification](https://github.com/Soham-Lodh/SwiftShip-antbox/actions/workflows/verify.yml/badge.svg)](https://github.com/Soham-Lodh/SwiftShip-antbox/actions/workflows/verify.yml)

[Quick demo](#quick-demo) · [Assignment coverage](#assignment-coverage) · [Architecture](#system-architecture) · [Financial rules](#financial-reconciliation) · [AI Copilot](#ai-copilot) · [Technology](#technology-stack)

<img src="frontend/public/highway.webp" alt="SwiftShip mountain highway visual" width="100%" />

</div>

> **Core principle:** Every dollar figure is calculated in code. AI helps explain verified evidence; it never determines the financial truth.

## The problem

SwiftShip Logistics is a fictional B2B logistics operator facing an estimated **$18,000 in monthly losses** from SLA penalties, billing disputes and manual reconciliation. The assignment asks for a practical solution that connects three disconnected systems and gives the VP of Operations a clear plan to recover money.

| Source | What it knows | What goes wrong |
| --- | --- | --- |
| ERP order export | Customer tier, order value, delivery promise and contracted freight rate | Inconsistent dates, missing carrier codes and duplicate orders |
| Carrier tracking | Pickup, transit and delivery events | Duplicate webhooks, out-of-order events, missing scans and unknown order references |
| Billing ledger | Invoices, carrier charges, credits and refund claims | Currency differences, rounding, repeated freight bills and unsupported charges |

A spreadsheet can show these records individually, but it cannot reliably establish whether an invoice is justified, whether a delivery actually missed its promise, or which discrepancy should be investigated first.

SwiftShip brings these sources together, validates their quality, identifies exceptions, calculates defensible exposure and supports the operational workflow from detection through financial verification.

The $18,000 figure is the assignment's business context, **not** a computed loss or a target that the software forces the data to match.

## What SwiftShip delivers

| Capability | Customer value |
| --- | --- |
| Safe ingestion | Accept messy CSV and JSON exports without silently discarding invalid evidence |
| Reconciliation | Connect order promises, actual shipment events and financial transactions |
| Financial intelligence | Identify potential exposure and rank the highest-value fixes |
| Evidence-based investigation | Trace each exception to source records, calculations and missing evidence |
| Customer correspondence | Prepare carrier disputes and customer updates using verified details |
| Operational continuity | Simulate incoming failures, correct quarantined rows and replay data |
| Recovery tracking | Distinguish dispute approval, confirmed credits and operator-reported outcomes |
| AI Copilot | Answer supported business questions without relying on generated financial figures |

## Reference results

The repository includes a reproducible dirty dataset representing a synthetic December 2026 analysis window. The following results are the documented reference results at **30 December 2026, 00:00 UTC**, before any additional simulation or replay.

<div align="center">

| Potential exposure | SLA breach rate | Billing overcharges | Quarantined rows |
| :---: | :---: | :---: | :---: |
| **$9,933.73** | **28.11%** | **43** | **10** |

</div>

### Financial priorities

| Priority | Exception category | Potential exposure | Share | Recommended action |
| :---: | --- | ---: | ---: | --- |
| 1 | Billing overcharge | $5,713.00 | 57.51% | Review the invoices against contracts and linked credits; prepare disputes |
| 2 | SLA breach | $3,898.73 | 39.25% | Investigate missed commitments and validate refund liability |
| 3 | Orphan or conflict | $322.00 | 3.24% | Verify unsupported charges before approving payment |
| | **Total** | **$9,933.73** | **100%** | |

```mermaid
pie title Composition of quantified exposure (USD)
    "Billing overcharge" : 5713
    "SLA breach" : 3898.73
    "Unsupported charges" : 322
```

The sample also contains 25 unpriced exceptions. They remain visible for operational investigation rather than being assigned invented financial values. The SLA rate is based on **52 breaches out of 185 eligible orders**, not every imported order.

| Source | Received rows | Accepted canonical rows |
| --- | ---: | ---: |
| ERP | 195 | 191 |
| Tracking | 545 | 541 |
| Billing | 209 | 204 |
| **Total** | **949** | **936** |

The remaining 13 rows consist of 10 rejected records and 3 duplicates. Orphans are included in accepted records when they are structurally valid but unmatched.

> These figures represent **potential exposure in synthetic records**, not guaranteed savings, confirmed losses or cash recovered from a real customer. The recovery ledger tracks source-confirmed and operator-reported outcomes separately.

## Quick demo

No local installation is necessary for the intended public demo. Start at [swiftship-antbox.vercel.app](https://swiftship-antbox.vercel.app), or watch the [recorded customer walkthrough](https://drive.google.com/file/d/1bdHqzE1-LSdv8HT0WE8F2RFTgBllZ9Tg/view?usp=sharing).

1. Download the three files from [`Dataset/`](Dataset/) using the links below, or download the sample bundle from the import screen.
2. Select **Start scan** on the homepage and upload one ERP, one tracking and one billing file.
3. Set the analysis cutoff to **2026-12-30 00:00 UTC**. Select **Validate files**, review the accepted, duplicate and rejected counts, then select **Generate report**.
4. Review the dashboard and highest-value fixes. Filter by carrier, customer tier or exception type. For example, select ATLAS to examine its $2,190.76 reference exposure, then reset the filters.
5. Open an exception to inspect ERP, tracking and billing evidence. Review a diagnosis and open a carrier dispute or customer update draft.
6. In **Data health → Integration health**, select **Simulate dirty feed**. Locate the new invalid ERP row, correct `order_value` to `1250`, and select **Validate & replay**.
7. Open the Copilot, ask about total exposure or a specific order, and inspect supporting cases. Review the financial outcome and audit trail in the relevant case and Data health screens.

### Download the demonstration data

Use either format for each source. CSV and JSON can also be mixed.

| Source | CSV | JSON |
| --- | --- | --- |
| ERP orders | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/erp.csv) | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/erp.json) |
| Tracking events | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/tracking.csv) | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/tracking.json) |
| Billing ledger | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/billing.csv) | [Download](https://raw.githubusercontent.com/Soham-Lodh/SwiftShip-antbox/main/Dataset/billing.json) |

Additional fixtures: [clean](backend/data/samples/clean/), [dirty](backend/data/samples/dirty/), [schema drift](backend/data/samples/schema_drift/), [fatal invalid input](backend/data/samples/fatal_invalid/), [replacement](backend/data/samples/replacement/) and [golden reference](backend/data/samples/golden/).

## Assignment coverage

The assignment awards 70 marks for mandatory requirements and up to 30 marks for stretch options. The following maps the requested deliverables to the implementation; it is not a self-awarded score.

### Part A — Bring in messy data safely (15 marks)

**Objective:** Nothing crashes, duplicates or disappears.

| Requirement | Implementation | Where to verify |
| --- | --- | --- |
| 50+ orders, 150+ tracking events and 50+ invoices | 195 ERP, 545 tracking and 209 billing input rows in the dirty fixture | [`Dataset/`](Dataset/) |
| Duplicate webhooks | Natural-key grouping and exact normalized duplicate detection | Import preview, Data health |
| Out-of-order events | Tracking history sorted by event timestamp and ID | Exception evidence |
| Mixed dates and currencies | UTC normalization, supported aliases, Decimal currency conversion | Evidence and calculations |
| Orphan records | Unmatched valid tracking and billing records retained | Exceptions |
| Safe to run twice | Dataset fingerprints, append-batch digests and transactional request receipts | Repeat an identical import with the same cutoff |
| Quarantine with exact reason | Rejected rows and original evidence stored with validation reasons | Data health → Quarantine |

Implementation: [`ingest.py`](backend/app/data/ingest.py), [`provenance.py`](backend/app/data/provenance.py), [`writes.py`](backend/app/core/writes.py).

### Part B — Reconcile and size the money (20 marks)

**Objective:** Match the sources using fixed rules and quantify defensible financial exposure.

| Requirement | Implementation |
| --- | --- |
| SLA breach | Late confirmed delivery or overdue undelivered order with usable evidence |
| Enterprise vs Standard | Tier-specific penalties, SLA segmentation and filters |
| Billing overcharge | Contract rate comparison, tolerance, additional freight and cancelled-order billing |
| Stalled shipment | Tracking inactivity beyond 48 hours under the default policy |
| Orphan or conflict | Unmatched IDs, mismatched carrier/shipment, contradictory status and other unsupported evidence |
| Dollar impact in code | Decimal-based calculations, exact exposure ledger and checked aggregate totals |
| Breakdowns by exception and carrier | Interactive charts and filtered report |
| Three highest-value fixes | Exposure categories ranked by value, separately from top individual cases |

The engine deliberately leaves non-priceable exceptions unpriced. Missing evidence is an operational issue, not permission to invent an amount.

Implementation: [`finance.py`](backend/app/domain/finance.py), [`policy.json`](backend/app/core/policy.json), [`service.py`](backend/app/services/service.py), [`Charts.jsx`](frontend/src/components/Charts.jsx).

### Part C — Diagnose and write to the customer (15 marks)

**Objective:** Explain the discrepancy clearly and provide a practical next action.

- The Reports page presents the top three individual diagnoses, distinct from the top three financial fixes.
- Case evidence includes the order ID, promised delivery, relevant scans, invoice references, contracted amounts and exact calculations where available.
- Each diagnosis distinguishes observed discrepancies, possible causes, missing proof and the responsible team.
- Carrier dispute drafts include the invoice and disputed amount. SLA and stalled shipment cases provide customer updates. Unmatched records produce internal verification requests.
- Drafts are generated from case data, editable, copyable and can be opened in Gmail for human review. The application does not send mail automatically or supply a recipient.
- AI-assisted diagnoses use a constrained allowlist with server-filled evidence and an evidence-template fallback.

Implementation: [`investigation.py`](backend/app/domain/investigation.py), [`correspondence.py`](backend/app/services/correspondence.py), [`assistant.py`](backend/app/ai/assistant.py).

### Part D — Customer handover pack (20 marks)

**Objective:** Give the VP of Operations a plan that converts visibility into measurable results.

The candidate-authored `CUSTOMER_HANDOVER.md` is a separate mandatory submission document at the repository root. It should cover the financial diagnosis and conditional monthly opportunity, Day 1 and the next 30 days, the IT/ERP dependencies, carrier outage and quarantine runbooks, and KPIs that distinguish actual recovery from potential savings.

The application supports this handover through the ranked fixes, evidence records, operational actions, feed freshness indicators, recovery ledger and what-if analysis. The document itself is not generated by the application.

### Stretch requirements (30 marks maximum)

| Requested stretch | How it is addressed | Demonstration |
| --- | --- | --- |
| Edit quarantined record and replay | Original evidence retained, correction validated, report recalculated | Data health → Quarantine → Validate & replay |
| Simulate dirty feed | Injects an ERP alias, a duplicated scan, an invalid ERP amount and an excessive freight charge | Data health → Integration health → Simulate dirty feed |
| LLM diagnosis with grounding and fallback | Validated evidence selection, allowlisted diagnosis templates and deterministic fallback | Explain with copilot (Gemini path requires provider configuration) |
| Approve Dispute, Mark Resolved, Escalate and audit | Validated state transitions with notes, revision checks and audit records | Exception details; Data health → Workspace history |
| Customer walkthrough | Recorded demonstration linked in this README | [Watch video](https://drive.google.com/file/d/1bdHqzE1-LSdv8HT0WE8F2RFTgBllZ9Tg/view?usp=sharing) |

All four code-based stretch options have implementation paths. The walkthrough link is supplied separately; the provider-enabled AI path and public access should be verified in the deployed environment.

## System architecture

SwiftShip uses a modular FastAPI backend, a React frontend and a PostgreSQL database. The application separates presentation, orchestration, data ingestion, financial rules and AI retrieval without adding unnecessary distributed services for a bounded assignment dataset.

```mermaid
flowchart TD
    U["Browser / React"] --> API["FastAPI HTTP boundary"]
    API --> I["Ingestion and schema validation"]
    I --> N["Normalization and natural-key deduplication"]
    N --> Q["Quarantine with rejection reasons"]
    N --> R["Reconciliation and financial policy"]
    R --> P["Atomic PostgreSQL publication"]
    Q --> P
    P --> D[("Raw, canonical, cases, exposures, reports")]
    P --> K[("Knowledge and pgvector")]
    D --> S["Dashboard, evidence and recovery services"]
    S --> U
    D --> C["Copilot: deterministic facts and typed tools"]
    K --> C
    C <-->|"Optional evidence selection"| G["Gemini API"]
    C --> U
```

### End-to-end ingestion workflow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant E as Reconciliation engine
    participant DB as PostgreSQL
    B->>A: Create workspace if needed
    A-->>B: Workspace UUID
    B->>A: Upload ERP, tracking, billing + cutoff (preview)
    A->>E: Parse, normalize, validate and deduplicate
    E-->>A: Accepted / duplicate / rejected counts
    A-->>B: Validation preview
    B->>A: Confirm import with expected revision
    A->>DB: Begin transaction and lock workspace
    A->>E: Revalidate and reconcile
    E->>DB: Persist evidence, cases, exposures and report
    DB-->>A: Commit successful revision
    A-->>B: Completion event
    B->>A: Request current dashboard
    A-->>B: Committed report and exceptions
```

#### 1. Parse and validate

The initial upload accepts CSV or JSON, up to 5 MB and 5,000 rows per source at the API level. A workspace supports up to 15,500 accumulated raw rows. The centralized [schema](backend/data/schema.json) defines required fields, optional fields and recognized aliases. JSON parsing rejects duplicate object keys and non-finite numeric constants. Malformed rows, invalid identifiers, unsupported currencies and inconsistent dates are not silently accepted. The Vercel deployment may enforce a lower combined request-size limit; the supplied sample files are small.

#### 2. Normalize and deduplicate

Amounts are converted to USD with Decimal arithmetic and round-half-up cents. Dates are standardized to UTC and carrier codes are uppercased. Known aliases such as `orderId`, `promisedDate` and `carrierCode` map to canonical fields. A missing ERP carrier can be repaired only when matching accepted source records agree on one carrier.

| Source | Natural key |
| --- | --- |
| ERP | Order ID |
| Tracking | Carrier code + event ID |
| Billing | Carrier code + invoice ID + transaction type |

Identical normalized records share one canonical identity. Conflicting payloads with the same natural key are quarantined instead of arbitrarily choosing a winner. The invariant `received = accepted + duplicates + rejected` is checked by the pipeline. Valid unmatched records remain canonical orphans.

#### 3. Reconcile

Python groups the canonical records by order ID and sorts shipment events and invoices by business time. Carrier, shipment and chronological checks prevent false matches. The financial engine applies a versioned policy to identify the four exception categories and attaches supporting facts and calculations to each case.

#### 4. Publish atomically

A confirmed import updates raw evidence, normalized rows, quarantine, cases, exposure entries, knowledge chunks, the report snapshot and PDF in one PostgreSQL transaction. The engine checks that the persisted sum equals the computed exposure. If any operation fails, the previous committed report remains available. A successful replacement starts a new dataset identity; prior action and settlement history is scoped separately, but old raw files and report snapshots are not retained indefinitely.

#### 5. Present and investigate

The frontend loads the committed dashboard and displays KPIs, ranked fixes, carrier/tier breakdowns and exception tables. Backend progress events are streamed as newline-delimited JSON during import, with completion after commit. The redesigned verification interface reflects the server stages rather than using AI to infer completion.

## Financial reconciliation

All monetary arithmetic runs in Python using `Decimal`, with financial totals cross-checked against PostgreSQL numeric exposure entries. The [versioned policy](backend/app/core/policy.json) is synthetic and must be replaced with customer-approved commercial terms for real deployment.

| Policy setting | Default |
| --- | --- |
| Currency conversion | USD × 1.00, EUR × 1.10, GBP × 1.25 |
| Enterprise SLA penalty | 5% of normalized order value |
| Standard SLA penalty | 2% of normalized order value |
| Freight tolerance | $1.00 |
| Stalled shipment threshold | More than 48 hours |
| Rounding | Half-up to USD cents |

### SLA breach

A credible delivery strictly after the promise, or an overdue order with usable tracking and no delivery confirmation, raises a breach. Cancelled orders, uncertain histories, missing usable tracking, shared shipment references and undelivered orders not yet due are excluded from confident SLA measurement.

```text
Tier penalty = order value in USD × tier penalty rate
SLA exposure = max(tier penalty, largest matching refund claim)
SLA breach rate = breached eligible orders / eligible orders × 100
```

Using the larger of the penalty and matching refund claim avoids adding overlapping liabilities under the demo policy.

### Billing overcharge

```text
Net freight = invoice in USD − applicable linked carrier credits
Excess = net freight − contracted freight in USD
Ordinary overcharge = full excess if excess > tolerance, otherwise zero
```

Subsequent qualifying base-freight invoices and cancelled-order freight are flagged for their full net charge. A credit applies only when its source record is valid, credited and explicitly linked to the invoice. Separate fuel, tax or accessorial fees without supporting terms are flagged for review rather than automatically treated as invalid. Missing contract rates leave ordinary charges unpriced.

### Stalled shipment and orphan/conflict

An active undelivered shipment with no usable scan for more than the configured threshold is flagged as stalled. A stale scan does not prove that the physical shipment is lost, so no independent dollar figure is assigned. An unmatched carrier invoice can contribute its charge as provisional exposure; unmatched tracking events and uncertain conflicts remain unpriced unless there is defensible financial evidence.

### Golden reference: an independently checkable case

The [golden dataset](backend/data/samples/golden/) contains one Enterprise shipment, `SS-0001`, delivered 18 hours after its promised deadline. The order value is $2,000, contracted freight is $150 and the carrier invoice is $210.

| Calculation | Expected result |
| --- | ---: |
| SLA penalty: $2,000 × 5% | $100.00 |
| Billing excess: $210 − $150 | $60.00 |
| **Total potential exposure** | **$160.00** |

The [expected golden result](backend/data/expected/golden.json) is committed alongside the fixtures. This example can be reproduced without any AI provider.

## Dashboard and investigation

| Screen | What an operator can do |
| --- | --- |
| Overview | Read total exposure, SLA rate, overcharge count, quarantine count, carrier bars, risk composition and highest-value fixes |
| Exceptions | Filter and prioritize cases, inspect source evidence, generate drafts and record actions |
| Data health | Monitor source freshness, inspect ingestion counts, simulate dirty feeds, append records, repair quarantine and review workspace history |
| Reports | Read top individual diagnoses, correspondence, recovery metrics, carrier performance and scenario estimates |
| New report | Validate and replace the current dataset only after a successful commit |

The latest interface renders carrier bars using CSS and the risk composition chart with SVG. Both consume backend-calculated aggregates. Filters call the API to recompute the appropriate scoped report rather than asking the model to recalculate data. Quarantine remains a workspace-wide count; the SLA denominator uses carrier and tier filters rather than the exception-type filter.

The **Full PDF** is an all-records snapshot produced at publication. The exception CSV export uses current report filters and revision checks; text cells with formula prefixes are escaped to reduce spreadsheet formula injection risk.

### From an exception to an outcome

```mermaid
flowchart LR
    A["Detected exception"] --> B["Inspect original and normalized evidence"]
    B --> C["Review calculation and diagnosis"]
    C --> D["Prepare correspondence / record action"]
    D --> E["Obtain supporting response or credit"]
    E --> F["Verify financial outcome"]
```

Operators can record case actions and evidence. Dispute approval and case resolution are workflow states, not proof that money has been recovered. The system keeps linked credited invoices distinct from unlinked operator claims and avoids subtracting a linked credit twice. Fully credited billing cases can remain visible with zero outstanding exposure.

## AI Copilot

SwiftShip uses a hybrid, evidence-grounded assistant. It is intentionally not an unrestricted text-to-SQL agent, and uploaded files are not sent directly to a model for financial analysis.

```mermaid
flowchart TD
    Q["User question"] --> G["Scope checks and intent routing"]
    G -->|"Definitions / guide"| V["Local vocabulary and templates"]
    G -->|"Recognized report query"| T["Deterministic read-only analytical tools"]
    G -->|"Order / report question"| F["Workspace and revision-scoped facts"]
    F --> R["Optional semantic retrieval from pgvector"]
    R --> S["Gemini selects allowlisted evidence IDs"]
    S --> X["Validate selected IDs and render server facts"]
    R -->|"AI unavailable / invalid response"| B["Database-backed fallback"]
    V --> A["Answer with mode and source references"]
    T --> A
    X --> A
    B --> A
```

### How it works

1. **Intent routing.** Product definitions and supported analytical questions can be answered directly using deterministic logic. Local scope checks reject common unrelated or inappropriate requests.
2. **Verified context.** The backend reads the current workspace and expected revision, extracts report facts and identifies relevant carriers, tiers or order IDs. Chat scope is independent of page filters.
3. **Optional semantic retrieval.** Knowledge chunks contain case details and report summaries. Gemini embeddings are lazily created in batches of up to 24 chunks per question, stored as 768-dimensional vectors in pgvector, and retrieved by cosine distance. The index can be partial while it is being populated.
4. **Constrained generation.** Gemini may select up to four allowlisted evidence IDs through a native function-calling schema. The backend validates the IDs and renders existing facts. Case-specific diagnoses may select from allowed sentence forms with server-filled evidence placeholders.
5. **Fallback and provenance.** If Gemini is unavailable, disabled, rate-limited or returns an invalid response, supported database queries and evidence templates still work. The interface displays the response mode and revision, and supporting case links where applicable.

The model cannot execute arbitrary SQL, change case state, approve payments or determine monetary values. Provider calls have bounded retries, deadlines, concurrency and cooldowns. Selected evidence may be sent to Gemini when the optional provider path is enabled. The demo is intended only for synthetic data.

The browser stores chat history for the current dataset in session storage. Up to six prior turns provide context for follow-ups. Older revisions are labeled, and full dataset replacement clears the previous conversation. No completed chat transcript is stored in a server-side conversation table.

### Questions to try

| Question | What it demonstrates |
| --- | --- |
| What is the final analysis? | Current financial summary and recommended priorities |
| Which carrier has the worst Enterprise SLA rate? | Deterministic carrier ranking |
| Compare billing between Atlas and Northstar | Carrier comparison |
| Show the five largest unpaid overcharges | Payment-aware case ranking |
| Explain SS-0001 | Exact order lookup when that order exists in the current dataset |
| What do the orphan records say? | Unmatched source evidence |
| What changed after replay? | Revision-to-revision exposure changes |
| What if SLA exposure falls by 30%? | Proportional what-if calculation |

Not every natural-language question is supported. The assistant is deliberately scoped to logistics operations and verified report data.

## What makes SwiftShip different

The emphasis is not on adding a chatbot to a dashboard. It is on building a closed operational loop that connects **source evidence, financial decisions and verified outcomes**.

| Design choice | Why it matters |
| --- | --- |
| Financial engine independent of AI | Reports and exact calculations remain available even when the LLM fails |
| Original evidence + canonical records | Operators can inspect what arrived, how it was interpreted and why it was rejected |
| Conservative conflict resolution | Contradictory records are quarantined rather than silently converted into false certainty |
| Stable case identity | Cases are tied to business evidence, not changing prose or financial amounts |
| Transactional publishing | Invalid replacements do not erase the last valid report |
| Revision-aware writes | Concurrent updates and stale actions cannot silently overwrite newer data |
| Replay and incremental feeds | The system supports ongoing correction, appended files and tracking events, not just initial imports |
| Financial outcome ledger | Dispute approval, payment verification, linked credits and projections are kept distinct |
| Read-only Copilot tools | Supported business questions use deterministic arithmetic and controlled evidence selection |
| Customer-ready action loop | Every finding can lead to investigation, a correspondence draft, an owner and an audit entry |

### Incremental operations and integration health

After the first full import, the backend supports single-source appends, a workspace-scoped tracking webhook, reevaluation at a later analysis cutoff and live dirty-feed simulation. Global natural keys are revalidated; when applicable, affected orders and shipment siblings are recalculated while unaffected case calculations are reused. Persistence and report publication still rebuild the active snapshot. This is incremental computation, not an unbounded streaming platform.

Integration health shows source import times and carrier freshness. ERP and tracking have a default expected interval of 24 hours and billing 168 hours. An active carrier with sufficiently stale tracking can be flagged as a suspected interruption. Historical timestamps do not prove an actual outage; confirmed heartbeat monitoring requires a real carrier integration.

### Financial recovery and what-if analysis

The recovery ledger distinguishes gross identified exposure, confirmed outstanding exposure, source-confirmed credit recovery, operator-reported recovery and projected outstanding exposure. The scenario tool estimates proportional reductions in selected exposure categories using existing calculated cases. It does not forecast real cash recovery or guarantee savings.

## Technology stack

<div align="center">

![React](https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-Build-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat-square&logo=supabase&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-Optional_AI-4285F4?style=flat-square&logo=googlegemini&logoColor=white)

</div>

| Layer | Technology | Why it was chosen |
| --- | --- | --- |
| Frontend | React | Component-based interface, interactive filters and manageable state across reports and case views |
| Build tooling | Vite | Fast development and independent frontend deployment; prerendered public homepage with lazy-loaded workspace |
| Styling | Tailwind CSS, custom CSS | Responsive layouts and a consistent visual system with detailed control over motion and charts |
| Visualization | SVG and CSS | Lightweight interactive carrier bars and risk composition charts driven by backend aggregates |
| Interaction | Motion, Lucide | Accessible interface transitions and a consistent icon system |
| Chat interface | Assistant UI | Reusable conversation, composer and message primitives without coupling chat to the financial engine |
| API | FastAPI, Pydantic | Typed HTTP request boundaries, multipart uploads, validation and streaming responses |
| Financial processing | Python, Decimal | Readable deterministic reconciliation logic, exact monetary arithmetic and straightforward testing |
| Database | PostgreSQL on Supabase | Relational constraints, JSONB for heterogeneous source records, transactions and durable report/evidence storage |
| Database access | SQLAlchemy, Psycopg | Parameterized SQL, transaction management and pooled PostgreSQL connections |
| Migrations | Alembic | Reproducible, versioned database schema changes |
| Semantic retrieval | pgvector | Workspace-scoped similarity search within the same PostgreSQL database; no separate vector service required |
| Optional AI | Gemini REST API, HTTPX | Native function calling, embeddings, constrained diagnosis and controlled network retries |
| Export | ReportLab, Python CSV | Deterministic downloadable reports and exception records |
| Testing | pytest, Node test runner, Playwright | Business-rule, database, frontend and browser workflow verification |
| Hosting and CI | Vercel, GitHub Actions | Separate frontend/backend deployment configurations and automated verification on changes |

The architecture intentionally uses a modular monolith rather than microservices, a single database rather than multiple data stores, and deterministic processing rather than an LLM-driven ETL pipeline. This keeps the implementation understandable and testable while supporting the assignment's scale.

## Data model and reliability

The backend uses a private `swiftship` PostgreSQL schema; Supabase is used for PostgreSQL, not Supabase Auth, Storage or its public REST API.

| Table / group | Purpose |
| --- | --- |
| `workspace` | Session identifier, current revision, dataset identity, cutoff and fingerprint |
| `files`, `raw` | Original full-import files and raw row evidence, including corrections |
| `canonical`, `quarantine` | Accepted normalized records and exact rejection reasons |
| `cases`, `exposures` | Exception payloads and nonnegative numeric exposure entries |
| `reports` | Current report snapshot and generated PDF |
| `knowledge` | Evidence text and optional semantic embeddings |
| `audit`, `settlements` | Case workflow actions and recorded financial outcomes |
| `batches`, `source_batches`, `changes` | Import history, append deduplication and exposure changes |
| `write_receipts`, `failed_files` | Idempotent write results and retained failed upload evidence |

A workspace row lock serializes writes. Expected revision checks reject stale operations. Request receipts share a database transaction with the business change, so a retry using the same idempotency key and inputs returns the existing result rather than duplicating the operation. Reusing a key with different inputs is rejected. Clients that omit the key do not receive receipt-based deduplication.

The import worker pool and provider concurrency limits protect the demo process; these are per-instance controls, not a durable distributed queue. Dashboard reads use a consistent database snapshot. A failed publication rolls back; eligible failed files may be retained separately for investigation.

## API overview

The API is documented automatically through FastAPI's `/docs` endpoint on the backend origin. The frontend calls the API rather than connecting directly to PostgreSQL.

| Endpoint | Method | Responsibility |
| --- | --- | --- |
| `/api/health`, `/api/ready` | GET | Process health and database readiness |
| `/api/schema`, `/api/templates/{source}.{ext}`, `/api/samples` | GET | Input contracts and sample data |
| `/api/workspaces` | POST | Create a demo workspace |
| `/api/import` | POST | Validate or confirm full import |
| `/api/dashboard` | GET | Filtered analytics and current report |
| `/api/evidence` | GET | Order-level source evidence |
| `/api/append/{source}`, `/api/webhook` | POST | Incremental source records |
| `/api/simulate`, `/api/replay/{n}`, `/api/reevaluate` | POST | Simulation, quarantine correction and cutoff reevaluation |
| `/api/actions/{entity}` | POST | Case workflow transition |
| `/api/finance/{entity}` | POST | Record financial outcome or verification |
| `/api/finance/{entity}/link/{entry_id}` | POST | Link a recovery entry to matching source credit |
| `/api/scenario` | POST | Deterministic what-if calculation |
| `/api/chat`, `/api/guide`, `/api/diagnosis/{case_id}` | POST | Assistant questions and case-specific explanations |
| `/api/report.pdf`, `/api/export/cases.csv` | GET | Report and exception exports |
| `/api/history`, `/api/failed` | GET | Earlier operational history and failed-file metadata |

Workspace-scoped requests use `X-Workspace`; revision-sensitive operations include the expected revision, and the frontend attaches `Idempotency-Key` to relevant writes. Credentials remain backend-only.

## Repository structure

```text
SwiftShip-antbox/
├── Dataset/                   # Ready-to-upload messy CSV and JSON data
├── backend/
│   ├── main.py                # FastAPI entry point
│   ├── app/
│   │   ├── api/               # HTTP routes and request validation
│   │   ├── core/              # Database, policy and write coordination
│   │   ├── data/              # Ingestion, normalization and provenance
│   │   ├── domain/            # Finance, investigation and recovery ledger
│   │   ├── services/          # Publication, analytics and correspondence
│   │   ├── ai/                # Intent routing, retrieval and Gemini boundary
│   │   └── db/                # SQL schema and Alembic migrations
│   ├── data/                  # Schema, templates and test fixtures
│   ├── tests/                 # Backend and integration tests
│   └── README.md              # Backend deployment instructions
├── frontend/
│   ├── public/                # Branding, fonts and visual assets
│   ├── src/
│   │   ├── components/        # Intake, charts, chat, cases and operations
│   │   ├── pages/             # Homepage and operations composition
│   │   ├── hooks/             # Shared React hooks
│   │   ├── lib/               # API client and utilities
│   │   └── styles/            # Responsive visual system
│   └── tests/                 # Frontend tests
├── scripts/                   # Independent audit and browser smoke checks
├── .github/workflows/         # Automated verification
└── README.md
```

## Verification and testing

The [automated verification workflow](.github/workflows/verify.yml) exercises a disposable PostgreSQL instance with pgvector, applies migrations, runs the independent audit and backend tests, checks the frontend and builds the application. Browser smoke tests exercise the deployed-style local workflow using Chromium.

| Verification area | Coverage |
| --- | --- |
| Ingestion | CSV/JSON parsing, duplicate IDs, conflicting payloads, schema aliases, malformed input |
| Financial correctness | Golden case, SLA eligibility, tolerance, repeated freight, refunds and credits |
| Data integrity | Rollback on invalid replacement, replay, idempotency and workspace isolation |
| Operational workflow | Case transitions, financial evidence, recovery reconciliation and exports |
| AI behavior | Scope checks, provider failure handling, grounding validation and fallback |
| Interface | Upload, filters, case details, correspondence, chat and desktop/mobile browser flows |

[Latest reviewed successful CI run](https://github.com/Soham-Lodh/SwiftShip-antbox/actions/runs/52771581494) · [Independent audit](scripts/independent_audit.py) · [Backend tests](backend/tests/) · [Browser checks](scripts/browser.py)

The main CI and browser checks run with Gemini disabled. They establish that core business operations and deterministic fallback work without a paid AI service; they do not establish live Gemini availability or public deployment uptime. Earlier documented local verification reported 36 independent audit checks, 52 backend tests and 9 frontend tests passing.

### Recommended evaluator checks

| Test | Expected behavior |
| --- | --- |
| Import the dirty fixture at the reference cutoff | Reproduce $9,933.73 exposure and the reference KPIs |
| Import the golden fixture | Reproduce $160.00 exposure |
| Import the same golden batch again at the same cutoff | Existing revision retained; duplicate batch skipped |
| Replace with the fatal-invalid fixture | Import rejected; previous valid report preserved |
| Simulate dirty feed and correct the invalid row | Updated report and evidence following replay |
| Inspect a case and open both email types | Drafts correspond to verified source values |
| Ask a supported report question with AI disabled | Deterministic report answer without Gemini |

## Local development

The public demo and walkthrough are the primary evaluation paths. Local development requires Python 3.12, Node.js 24 and a PostgreSQL database with pgvector enabled.

**Backend** (from the repository root; use the equivalent virtual-environment activation command on your operating system):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
cp .env.example .env
# Configure DATABASE_URL and CORS_ORIGINS in .env
python -m alembic upgrade head
python -m uvicorn main:app --reload --port 8000
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` and copy the example with `Copy-Item .env.example .env`. In an existing checkout, preserve the configured `.env` instead of overwriting it.

**Frontend** (in another terminal):

```bash
cd frontend
npm ci
npm run dev
```

The default frontend API points to `http://127.0.0.1:8000/api`. For a different backend, configure `VITE_API_BASE_URL` using [frontend/.env.example](frontend/.env.example).

| Configuration | Required for |
| --- | --- |
| `DATABASE_URL` | PostgreSQL persistence |
| `CORS_ORIGINS` | Approved frontend origins |
| `VITE_API_BASE_URL` | Frontend-to-backend requests when not using the local default |
| `AI_ENABLED`, `GEMINI_API_KEYS`, `GEMINI_MODELS` | Optional Gemini-assisted selection and diagnosis |
| `GEMINI_EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Optional semantic retrieval (768 dimensions) |

AI is disabled by default. Import, reconciliation, reports, templates and supported deterministic assistant questions do not require Gemini.

For hosting, pooler setup, migrations and platform request limits, see the [standalone backend deployment guide](backend/README.md). Deploy the frontend separately with its Vite build and the HTTPS backend API origin. Do not commit `.env` files or expose database/API credentials through frontend environment variables.

## Scope, assumptions and production readiness

This is a functional **synthetic-data assignment demo**, not an already-integrated production system for a real logistics operator.

- Workspace UUIDs provide logical session scoping, not identity verification or enterprise authentication. Anyone who obtains a valid workspace token could potentially access its data. Use only synthetic exports.
- Financial policy assumptions are fixed and versioned. Actual SLA contracts, FX rules, invoice line-item allowances and cancellation terms require customer approval. No live currency service is used.
- The tracking webhook and dirty-feed simulator demonstrate integration behavior, not an authenticated live carrier connection. A stale feed is a suspected outage, not proof of one.
- No automatic email sending, payment approval or cash transfer occurs. A source-confirmed credit is evidence from the supplied billing records, not independent bank confirmation.
- The API limits each source to 5 MB and 5,000 rows, with 15,500 accumulated raw rows per workspace. Vercel can impose a smaller combined request limit. The demo has a 250-workspace cap and cleans up workspaces seven days after last publication when another workspace is created. Session closure does not immediately delete server data.
- The queue, rate limiting and provider cooldown are per process. Larger production workloads need durable jobs, shared rate limiting, authenticated ingestion, access controls, retention policies and stronger observability.
- Gemini access and public links depend on deployment configuration. The core financial engine does not depend on Gemini, and the application must never be treated as proof of recovered cash without supporting evidence.

The next customer phase would establish approved ERP access, signed carrier feeds, finance/payment integrations, contract-specific rules, independent recovery verification, and security controls before expanding to real customer records.

## Submission links

| Deliverable | Link |
| --- | --- |
| Public application | [swiftship-antbox.vercel.app](https://swiftship-antbox.vercel.app) |
| Customer walkthrough | [Watch the recorded demo](https://drive.google.com/file/d/1bdHqzE1-LSdv8HT0WE8F2RFTgBllZ9Tg/view?usp=sharing) |
| Source repository | [Soham-Lodh/SwiftShip-antbox](https://github.com/Soham-Lodh/SwiftShip-antbox) |
| Demonstration dataset | [`Dataset/`](Dataset/) |
| Customer handover | `CUSTOMER_HANDOVER.md` (candidate-authored deliverable at repository root) |
| Backend deployment guide | [backend/README.md](backend/README.md) |

---

<div align="center">

**Built by [Soham Lodh](https://github.com/Soham-Lodh)**

AntBox Forward Deployed Engineer Internship Assignment · KIIT

**Reliable data. Explainable decisions. Measurable outcomes.**

</div>

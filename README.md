# SwiftShip Control Tower

A synthetic logistics reconciliation demo. React, Vite, Tailwind and interactive charts run independently of FastAPI. The browser talks only to the API. SQLAlchemy and Psycopg access PostgreSQL. A private schema holds source files, records, cases, exposures, PDFs and pgvector knowledge. Nothing requires Gemini to import, reconcile or report.

[Homepage](docs/home.webp) · [Import screen](docs/intake.webp) · [Verification](docs/verification.webp) · [Assistant alongside the dashboard](docs/chat.webp) · [Verify stored records](backend/app/db/sql/verify_storage.sql)

## First run

Use Python 3.12, Node 24 and a PostgreSQL database with pgvector available. Open two terminals at the repository root. No virtual environment activation, shell script execution policy change or global npm install is necessary. Create each environment file **once**. Preserve existing local settings on subsequent runs.

### Git Bash on Windows

Terminal 1

```bash
cd backend
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.lock
cp -n .env.example .env
notepad.exe .env
# Save DATABASE_URL before continuing
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn main:app --reload --port 8000
```

Terminal 2

```bash
cd frontend
cp -n .env.example .env
npm ci
npm run dev
```

### Windows PowerShell

Terminal 1

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad.exe .env
# Save DATABASE_URL before continuing
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Terminal 2

```powershell
Set-Location frontend
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm.cmd ci
npm.cmd run dev
```

### Linux or macOS

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
cp -n .env.example .env
# Edit backend/.env with your own database URI
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m uvicorn main:app --reload --port 8000
```

In the second terminal use the same frontend commands as Git Bash. For subsequent starts run only the uvicorn and npm dev commands in their respective folders. Run migrations after schema changes. Stop either service with Ctrl+C.

Open [dashboard](http://localhost:5173), [API docs](http://localhost:8000/docs) or [readiness](http://localhost:8000/api/ready). Keep the API URL ending in /api. If Vite uses another port update CORS_ORIGINS and restart the API. If database setup fails, check the pooler host, encoded password, TLS and extension permission before retrying.

## Repository layout

The backend is a package, not a root-module collection. `backend/main.py` is only the stable ASGI launcher; implementation is under `backend/app/`: `api` contains HTTP routes, `core` contains configuration/database/write coordination, `data` contains ingestion and provenance, `domain` contains financial logic, `services` contains orchestration, `ai` contains Copilot behavior, and `db/sql` plus `db/migrations` contain database assets. Backend tests live in `backend/tests` and the cross-project audit lives in `scripts/independent_audit.py`.

Vite loads `frontend/src/entry.jsx` and the workspace loads `frontend/src/main.jsx` on demand. UI implementation is under `frontend/src/components`, reusable infrastructure under `frontend/src/lib`, hooks under `frontend/src/hooks`, page composition under `frontend/src/pages`, styles under `frontend/src/styles`, and tests under `frontend/tests`. There are no duplicate implementation modules in the old `src` or backend root locations.

## Configuration

| Location | Setting | Meaning |
|---|---|---|
| frontend/.env | VITE_API_BASE_URL | Public FastAPI base only. Rebuild after changing. |
| backend/.env | DATABASE_URL | Copy Supabase Connect → Session pooler. Use postgresql+psycopg, the pooler username, URL-encoded password and sslmode=require. A local disposable database can use postgresql+psycopg://postgres@127.0.0.1:5432/swiftship. |
| backend/.env | CORS_ORIGINS | Comma-separated exact browser origins without trailing slash or spaces. |
| backend/.env | APP_ENV | Environment label. No authentication is enabled in any environment. |
| backend/.env | AI_ENABLED, GEMINI_API_KEYS, GEMINI_MODELS | Default off. Set true and ordered, comma-separated authorized keys and native function-calling model IDs available to those projects. |
| backend/.env | GEMINI_EMBEDDING_MODEL, EMBEDDING_DIMENSION | Ordered comma-separated models supporting batchEmbedContents with 768 dimensions. Changing dimensions needs a migration. |
| backend/.env | AI_REQUEST_DEADLINE_SECONDS, AI_MAX_TOTAL_ATTEMPTS, AI_MAX_ATTEMPTS_PER_PAIR | Default 30 seconds, 9 total attempts, at most 3 for each eligible key/model pair. |

The app does not use Supabase Auth, REST or Storage. No publishable key, secret API key or JWKS URL is needed. Keep secrets out of browser variables and Git. Rotate exposed credentials. Use the schema owner for migration and a restricted database user for serving where possible. The initial migration is idempotent on the provisioned SwiftShip schema. Running Alembic registers its version separately.

## Demo and evidence

1. Choose **Start scan** from the homepage to open the three empty upload slots. The first validation creates an empty workspace. To reproduce the results below, choose Sample files, unzip the bundle and select data from samples/dirty. Set the cutoff to 2026-12-30 00:00 UTC, validate, then generate the report. Use Overview to filter ATLAS ($2,190.76) and reset. Select a case to compare the raw row and normalized values from each source. The SLA denominator uses carrier and tier filters. Quarantine always shows the entire workspace.
2. Reports ranks fixes separately from individual cases. Choose **Explain with copilot** to open a case-specific explanation and supporting evidence in the assistant. Select **Email draft** on any exception row, in its evidence dialog, or under a top diagnosis. The Correspondence selector lists every case matching the current report filters. Billing cases have carrier disputes, SLA and stalled cases have customer updates, and conflicts have internal verification requests. Copy the subject, body or entire draft. **Open in Gmail** passes the subject and body to Gmail in a new tab via a compose URL. No recipients are prefilled. Check your sending account, add recipients and review the text before sending. Only use synthetic data since compose URLs may appear in browser history. The app never sends mail. The full PDF always covers all records.
3. Escalate a case or approve a billing dispute. Check **Data health → Workspace history**. Resolved is terminal and does not establish a cash recovery.
4. Data health → Simulate dirty feed. An ERP alias, repeated scan and malformed order go through the pipeline. Edit the last invalid order_value to 1250 and replay. Inspect updated counts and audit.
5. New report → Sample files. Unzip and select the three files from one directory. Validate, inspect the counts, then confirm. Upload golden twice, try fatal_invalid, then replacement. The first produces $160, the repeat is skipped, the invalid batch preserves the previous report, and replacement uses RP orders. A new independent tab starts blank.
6. Open the bottom-right assistant and ask “What is the final analysis?”, “What do the orphan records say?” and “What should I do now?”. Expand Sources to inspect the supporting cases. Switch pages or minimize the drawer while a reply is pending. The same thread stays mounted. The assistant can look up an exact order such as SS-0015, a carrier, SLA performance or total exposure. It uses workspace-wide data independent of page filters. Only synthetic data belongs here.

[Input dictionary](backend/data/README.md) · [Schema and aliases](backend/data/schema.json) · [Candidate checklist](HANDOVER_CHECKLIST.md)

## Data visibility and runtime checks

Supabase Table Editor defaults to public. Select the **swiftship** schema or use the SQL Editor. No schema needs to be exposed via the Data API. Use these read-only checks without printing any customer content.

```sql
select (select count(*) from swiftship.workspace) as workspaces,
       (select count(*) from swiftship.canonical) as validated_rows,
       (select count(*) from swiftship.reports) as reports,
       (select count(*) from swiftship.knowledge where embedding is not null) as embedded;
```

No seed is inserted automatically. A preview alone never publishes a report. Original evidence is retained only for explicitly imported records and simulations. The optional samples come from downloadable test fixtures. The app does not read prior workspaces by default. An old deployment's existing data is not globally deleted.

The browser requests streamed NDJSON updates for imports. Each stage corresponds to executed Python work, and completion follows transaction commit. Three workers and a six-job bound per API process protect the connection pool. This is an in-process queue. Requests cannot resume after process restart. If disconnected, refresh to verify the committed revision before retrying. Configure intermediaries to allow unbuffered responses. The same endpoint supports ordinary JSON without stream=true.

For live chat set AI_ENABLED=true and supply backend-only keys. The example puts the successfully tested gemini-3.1-flash-lite first. Your existing .env still controls the order. Gemini provider errors do not invalidate reports. With a golden upload ask “What is the total at risk?” and verify USD 160.00 and the reported retrieval mode. A live smoke test used PostgreSQL with pgvector locally and remote Gemini, successfully embedding six chunks. The Supabase connector verified the hosted schema separately.

## Verification and financial operations

- On the empty screen, **Explore sample workspace** explicitly loads the dirty CSV set. The initial screen never auto-loads another session's data.
- Open **Reports → Correspondence**. Expand search, then try an order, invoice, carrier, amount or several words together. The current report filters still apply. Select the exception, inspect the evidence or ask Copilot to explain its calculation and missing proof. Edits apply to copying and Gmail compose. They are discarded when the draft unmounts. Gmail opens without a recipient and requires manual sending.
- Case details show raw rows, rejection reasons, normalized fields, calculations and payment evidence. Record an evidence reference when verifying payment, recording a carrier response or reporting a partial recovery. Paid invoices support recovery. An unpaid invoice is not a prevented expense; unpaid verification is only a status note, and prevention applies to non-invoice exposures. Paid credits are confirmed recovery. Source-confirmed recovery must match a credited carrier credit. Unlinked operator claims affect projections only. From Financial outcome, link a matching credit to an existing recovery. A match requires the exact credit ID, carrier, order, transaction type, related invoice and amount. The audit trail records the link. The recovery rate uses gross identified exposure before linked credits as its denominator. These are operator attestations, not bank confirmations. Use unique references. The server checks the remaining amount under a workspace lock. Reports show overlapping approval and dispute indicators, gross identified exposure, confirmed recovery, outstanding exposure, normalized carrier comparisons and a proportional scenario estimate. Fully credited overcharges stay in historical recovery statistics with zero remaining exposure. The PDF remains the original exposure snapshot.
- Data health accepts a single additional source after the initial import. POST /api/append/{source}?revision=N takes multipart field file. POST /api/webhook?revision=N takes one tracking JSON object. Send X-Workspace and a fresh UUID Idempotency-Key, reusing the key for retries. The webhook is a workspace API, not a public signed carrier integration. Keep it behind an authenticated adapter. Both routes retain the current cutoff, revalidate global keys, recalculate affected orders and shipment siblings, then republish the snapshot. A repeated source batch is not stored twice, but a later analysis cutoff still recalculates SLA and stalled shipments. Use full replacement for a new dataset or policy. Replacement starts a new dataset identity, resets the active ledger and case history, and keeps earlier dataset records isolated and hidden. A replacement may use an earlier historical cutoff because it starts an independent dataset. Export evidence before replacing. POST /api/reevaluate?revision=N&as_of=... recalculates existing records at a later cutoff, including newly overdue and newly stalled shipments. An incremental update that would invalidate a recorded amount is rejected. GET /api/export/cases.csv?revision=N validates the active revision, rejects empty workspaces, and prefixes spreadsheet formula markers in text cells. Data health also reports the last successful import per source, expected feed frequency, carrier feed freshness and outage detection.
- Up to ten distinct failed files at or below 5 MB are retained per workspace and downloadable as inert .bin files. Never open untrusted spreadsheets directly. Oversize requests are rejected without saving the payload.
- Edit backend/app/core/policy.json and increment its version before restarting and reimporting. Carrier overrides use uppercase codes and can override tolerance, stall_hours or penalty by tier. FX is global. Older saved reports need reimport to populate new evidence fields.
- Try “Which carrier has the worst Enterprise SLA rate?”, “Show the five largest unpaid overcharges”, “Compare billing between Atlas and Northstar”, “What changed after replay?” or “What if SLA exposure falls by 30%?”. Typed read-only tools use deterministic phrase matching. No provider is required for these questions.

## Reading the results

- Confirmed outstanding is the exposure still supported by source records. Projected outstanding also deducts unlinked operator claims and reported prevention. For example, a $100 overcharge with a $40 credit and an unlinked $40 claim shows $60 confirmed and $20 projected. Linking that claim to the credit makes both balances $60. The API exposes confirmed_remaining and projected_remaining. The legacy remaining, recovered and rate fields are projections.
- Outstanding overcharges exclude invoices brought within tolerance. Historical cases remain searchable. Workflow state is independent of financial status. Data health → Workspace history offers read-only access to earlier actions and settlements in this workspace only.
- Carrier timestamps show freshness at the chosen cutoff. Tracking older than three expected intervals for an active carrier indicates a suspected interruption. There is no live heartbeat integration. Historical records alone cannot confirm an outage.
- The assistant answers definitions and assignment questions without an upload. Try “What is SLA?”, “How is the SLA breach rate calculated?” and after import “What is our SLA breach rate?”. Local language and topic filters cover common English patterns and obfuscations. They cannot guarantee detection of every paraphrase or language. Financial arithmetic stays in Python.

## Concurrent requests

Apply Alembic through the current migration head (`swiftship_005`). The browser sends a UUID Idempotency-Key on workspace creation, confirmed imports, replay, simulation and case actions. The server records a minimal receipt in the same PostgreSQL transaction. A retry with that key and identical payload returns the original result. Different payloads with the same workspace key are rejected. Use one fresh key per intentional operation. Clients omitting the header retain the older revision checks but do not get replay receipts.

A workspace row lock serializes writers. Stale revisions or unexpected case states return a conflict. Independent sessions can write concurrently. Dashboard reads use a consistent snapshot. A client retries one failed network request with the same key. For an interrupted response stream, refresh to check whether it committed. Receipts are deleted with the workspace. Chat and diagnosis calls share identical concurrent requests per API process only. No completed chat text is stored on the server. Reloading while waiting can interrupt a pending answer.

## Calculation and lifecycle

- backend/app/data/ingest.py validates files, maps columns, converts currencies, orders identifiers and separates duplicate replays from contradictory payloads. Check data/templates and data/samples. Every received row is accepted, duplicated or quarantined. Orphans are a subset of accepted rows.
- backend/app/services/service.py locks the workspace row and checks its revision. The previous records are removed inside an uncommitted transaction. PostgreSQL readers keep the old snapshot until all writes, reconciliation, exposure checks and PDF creation commit. A failure rolls everything back. Incremental operations rebuild from saved rows and corrections, retaining the original raw evidence and audit. A normalized fingerprint includes the snapshot and policy. Batch summaries survive replacement.
- backend/app/domain/finance.py uses Decimal, half-up to USD cents. Synthetic December 2026 FX assumptions are USD 1, EUR 1.10 and GBP 1.25. Enterprise SLA is 5% of normalized value, Standard 2%. Use the larger of that penalty or largest matching refund claim. Assume claims relate to that breach. First credible delivery strictly after promise or no delivery past promise triggers SLA. Exclude cancelled orders, future promises without delivery, shared shipments, missing usable tracking, unverified completed orders and contradictory delivery histories from the denominator. An active scan older than 48 hours is an unpriced stall.
- Freight is ordered by invoice date then ID. Dispute the full excess only above $1 tolerance. Distinct subsequent freight charges and cancelled bills are fully disallowed. Only explicitly linked confirmed credits reduce exposure. Orphan charges are provisional. Each priced case has one ledger entry. An unresolved amount is unpriced. The scenario's monthly estimate is not a calculation input.
- backend/app/ai/assistant.py uses Gemini REST function calling to select read-only evidence IDs. The server renders typed facts and rejects unknown IDs. Optional diagnoses use constrained sentence forms with server-filled evidence. Embeddings are indexed lazily in batches of up to 24 chunks per question, scoped to the workspace and invalidated on revision change. Retrieval can be partial while indexing. SQL and Python compute complete totals. Without Gemini the copilot uses supported keyword and ID lookups. Assistant UI keeps the transcript in sessionStorage. Up to six prior turns from the current revision provide context for follow-ups. Earlier revisions stay visible with their revision labels during replay and simulation. Replacement clears the old thread to prevent cross-dataset leakage. Browser tab duplication and session restoration can copy or recover tab storage. Closing a tab is not a server deletion request. No conversation table is written. No unrestricted SQL or AI writes.
- Transient timeouts and server failures retry with backoff. Unsupported models and invalid credentials skip eligible pairs. Quota responses enter cooldown and fall back without key hopping. Provider availability and model access vary. [Models](https://ai.google.dev/gemini-api/docs/models) · [Function calling](https://ai.google.dev/gemini-api/docs/function-calling) · [Embeddings](https://ai.google.dev/gemini-api/docs/embeddings) · [Pooler](https://supabase.com/docs/guides/database/connecting-to-postgres).

## Verification

From backend using the virtual environment Python, run `python -m pytest -q`. For the integration test use a **disposable migrated PostgreSQL database**. Set DATABASE_URL for that shell first. Then use `RUN_DB_TESTS=1 .venv/bin/python -m pytest -q` on Linux, `RUN_DB_TESTS=1 .venv/Scripts/python.exe -m pytest -q` in Git Bash or `$env:RUN_DB_TESTS='1'` followed by `.\.venv\Scripts\python.exe -m pytest -q` in PowerShell. Run the independent audit with `python ../scripts/independent_audit.py`; it prints the number of passing checks and validates the data contract, exact money, case identity, gross recovery-rate accounting, fully recovered history, credit reconciliation, duplicate batch cutoff handling, historical replacement cutoffs, CSV export guards, integration monitoring, dataset isolation, Copilot routing and guardrails, and structure. No paid AI calls run in tests.

From frontend run `npm ci`, `npm test`, `npm run lint` (format check) and `npm run build`. For browser smoke, start both servers with AI off. In a separate Python environment install playwright and run `python -m playwright install chromium`, then `python scripts/browser.py` from the root. The additional script `python scripts/cases_browser.py` checks case actions and intercepts Gmail compose links locally. Regenerate fixtures with `python backend/scripts/generate_datasets.py` and check `git diff -- backend/data`.

Verified locally on Python 3.12, PostgreSQL 16 with pgvector and Node 24. Clean install, migration, 36/36 repository audit checks, 52 backend tests with AI disabled, 9 frontend tests, format check, production build and Chromium desktop/mobile smoke with Gemini disabled passed. The dirty sample at 2026-12-30 00:00 UTC has 191 valid orders, 541 tracking events and 204 billing rows. Gross potential exposure $9,933.73, 52/185 SLA breaches, 43 overcharges and 10 rejected rows. The independent golden case is $210 minus $150 plus 5% of $2,000. No verified recovered cash is asserted.

## Hosting and limitations

1. Provision Supabase PostgreSQL with vector support and apply the migration. Verify /api/ready on the deployed API. This project's private schema and extension were provisioned through Supabase. Direct pooler DNS was unavailable in the development sandbox.
2. Deploy the API from `backend` with the FastAPI preset. Follow the [standalone Vercel setup](backend/README.md) for environment variables, migrations, request limits and smoke checks. Render can also use `backend` as its root with `pip install -r requirements.lock` and `python -m uvicorn main:app --host 0.0.0.0 --port $PORT` after migration.
3. Deploy a separate Vercel frontend project rooted at `frontend` with Vite, `npm ci`, `npm run build` and output `dist`. Set VITE_API_BASE_URL to the HTTPS backend origin plus /api. Add the exact frontend origin to backend CORS_ORIGINS and redeploy.
4. Demo only. Browser tokens isolate visitors but provide no identity verification. Five MB and 5,000 rows per source, 250 workspaces, seven-day cleanup from last publish on new workspace creation. Rate limiting and AI cooldowns are per process. Large reports and case lists are in memory. Use synthetic files only. No live feed, automatic recovery, production access controls or public deployment is claimed.
5. The assignment requires the candidate to write CUSTOMER_HANDOVER.md personally, verify public links and submit. The optional walkthrough must also be recorded by the candidate.

## Web routes and motion

The production build prerenders the public homepage at `/` and emits `scan/index.html` and `404.html`. Serve the contents of `frontend/dist` from the site root with directory indexes and a custom 404 page. Avoid a blanket redirect of unknown paths to the homepage. Set `VITE_SITE_URL` to the final public origin at build time for canonical and social image URLs.

The workspace loads on `/scan/`. **New report** opens a new import while retaining the saved report until replacement succeeds. Validation and publication follow server events. The last transition waits for the refreshed snapshot. Reduced motion removes animated travel, rain and shimmer.

The alpine photograph is generated artwork. The truck uses a transparent Blender Cycles render with animated scenery and road reflections. The browser does not require Blender or a WebGL context. Manrope is self-hosted under the license in frontend/public.

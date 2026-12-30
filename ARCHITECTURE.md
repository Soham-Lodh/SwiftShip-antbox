# SwiftShip code organization

The application keeps the assignment’s stable launch commands (`uvicorn main:app` and the existing test imports) while exposing a production-oriented package layout for new work.

```text
backend/
  app/
    api/          HTTP-router boundary (incremental extraction point)
    ai/           deterministic Copilot vocabulary, safety, and model boundary
    data/         ingestion/persistence boundary
    db/sql/       schema, operational SQL, receipts, and storage verification
    financial/    reconciliation and outcome-ledger boundary
    services/     pure application services, including scenario estimates
  versions/       Alembic migrations
  schema.sql      database schema
  operations.sql  operational tables and constraints
frontend/src/
  components/    UI component entry points
  pages/         page-level composition entry points
  hooks/         reusable React lifecycle/network hooks
  lib/           API client and shared infrastructure
```

Root modules are compatibility facades during the migration so deployments and the supplied evaluation commands do not break. New package-owned logic is imported by the active application path; `general.py` delegates to `app/ai/general.py`, scenario calculation delegates to `app/services/scenarios.py`, and the frontend’s active imports use `components`, `pages`, and `lib`.

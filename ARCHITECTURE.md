# SwiftShip code organization

The application keeps the assignment’s stable launch command (`uvicorn main:app`) while using a physically separated production-oriented package layout.

```text
backend/
  app/
    api/          HTTP-router boundary (incremental extraction point)
    ai/           deterministic Copilot vocabulary, safety, and model boundary
    data/         ingestion/persistence boundary
    db/sql/       schema, operational SQL, receipts, and storage verification
    financial/    reconciliation and outcome-ledger boundary
    services/     pure application services, including scenario estimates
  db/
    migrations/   Alembic environment and version history
    sql/          schema, operational SQL, receipts, and storage verification
frontend/src/
  components/    UI component entry points
  pages/         page-level composition entry points
  hooks/         reusable React lifecycle/network hooks
  lib/           API client and shared infrastructure
```

The backend root contains only deployment configuration, dependency manifests, and the stable `main.py` ASGI launcher. Implementation modules live under `backend/app`; tests and audit tooling are under `backend/tests` and `backend/scripts`. The frontend root entrypoint remains `frontend/src/main.jsx`; all other UI code is organized under components, pages, hooks, lib, and styles.

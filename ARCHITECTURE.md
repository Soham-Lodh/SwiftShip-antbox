# SwiftShip code organization

Deploy the API and web client as independent projects. They communicate over HTTP.

## Backend

- `backend/main.py` exports the ASGI application. `backend/app/api` owns HTTP routes and streaming.
- `backend/app/core` contains configuration, database access and write coordination.
- `backend/app/data` contains ingestion and provenance code. `backend/data` holds the input schema, templates and synthetic datasets.
- `backend/app/db` contains Alembic migrations and SQL. `backend/app/domain` owns reconciliation and ledgers. `backend/app/services` coordinates reports and scenarios.
- `backend/app/ai` handles Copilot intent, guardrails and model access.
- `backend/tests` and `backend/scripts` contain backend checks and dataset generation.

## Frontend

Vite serves `frontend/src/entry.jsx`. The production build prerenders the homepage and loads `frontend/src/main.jsx` on the scan route. UI code is grouped under components, pages, hooks, lib and styles.

The repository-level `scripts` directory contains browser checks and the independent audit that reads both projects. Neither deployment needs these scripts.

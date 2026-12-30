# SwiftShip API on Vercel

This directory is a complete FastAPI project. The runtime reads its schema, sample records and templates from `data/`. The package also contains the SQL migrations and reporting code. No parent directory or frontend checkout is required.

## Project settings

1. Import the Git repository into a separate Vercel project. Set **Root Directory** to `backend` or use `.` for a copy of this folder. You can turn off **Include source files outside of the Root Directory**.
2. Use the **FastAPI** preset. Clear custom install, build and output overrides. Vercel discovers `main.py` and installs `requirements.txt` on Python 3.12. Do not set an npm build, a static output directory or a Uvicorn start command.
3. Set the following variables in each environment you use. Redeploy after changing variables. Keep production credentials out of untrusted previews.

| Variable | Value |
| --- | --- |
| DATABASE_URL | PostgreSQL URI for the Supabase pooler. Use the pooler username, URL-encoded password and TLS. See .env.example. |
| CORS_ORIGINS | Exact frontend origins separated by commas, including https and excluding paths. |
| APP_ENV | production |
| AI_ENABLED | false for a first deployment. To enable Gemini, also supply backend-only keys and models from .env.example. |

## Migrate the database once

Use a trusted terminal with Python 3.12 in this folder. Set DATABASE_URL in that shell or copy .env.example to .env and edit it privately. Use the Supabase session pooler and an account with migration privileges. Skip migrations if Alembic already reports the current head. Never run them on each request.

```sh
python -m venv .venv
```

Git Bash on Windows

```bash
.venv/Scripts/python.exe -m pip install -r requirements.lock
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m alembic current
```

PowerShell

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Linux or macOS

```bash
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m alembic current
```

## Check the deployment

- Open `/` to see the service routes. `/api/health` checks process startup. `/api/ready` also queries the database. A 503 there means you should check DATABASE_URL, database reachability, permissions and migrations.
- Check `/api/schema`, `/api/templates/erp.csv` and `/api/samples` for bundled assets. For local verification use `python -m scripts.check_bundle` with dependencies installed. Only enable RUN_DB_TESTS=1 against a disposable database because it writes a sample workspace.
- Set the frontend VITE_API_BASE_URL to the deployed API origin followed by `/api`. Rebuild the frontend. Check deployment protection settings if cross-origin requests get a login page.
- [Vercel request limits](https://vercel.com/docs/functions/limitations#request-body-size) apply to the entire multipart upload. Keep the three files together below 4.5 MB with room for headers on the default configuration. The API also enforces 5 MB per file. Use smaller matching datasets or configure Vercel's larger request option on an eligible project. Large non-streamed responses are also subject to platform limits.
- The workspace token isolates demo sessions. Use synthetic records. Rate limits and model cooldowns are per function instance.

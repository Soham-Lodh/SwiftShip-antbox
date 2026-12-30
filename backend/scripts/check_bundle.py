"""Run with python -m scripts.check_bundle in a backend-only checkout."""
import asyncio
from io import BytesIO
import json
import os
from zipfile import ZipFile

import httpx

from main import app


async def check():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://backend.test"
    ) as client:
        assert (await client.get("/api/health")).json()["status"] == "ok"
        sources = (await client.get("/api/schema")).raise_for_status().json()
        assert set(sources) == {"erp", "tracking", "billing"}
        archive = (await client.get("/api/samples")).raise_for_status()
        with ZipFile(BytesIO(archive.content)) as bundle:
            assert json.loads(bundle.read("schema.json")) == sources
            for source in sources:
                for ext in ("csv", "json"):
                    path = f"templates/{source}.{ext}"
                    template = (await client.get("/api/" + path)).raise_for_status()
                    assert template.content == bundle.read(path)
                    assert bundle.read(f"samples/dirty/{source}.{ext}")
        print("Health, schema, samples and all six templates passed")
        if not os.getenv("DATABASE_URL"):
            assert (await client.get("/api/ready")).status_code == 503
            print("Missing database correctly reports unavailable")
        if os.getenv("RUN_DB_TESTS") != "1":
            return
        # Use only a migrated disposable test database for the write checks.
        (await client.get("/api/ready")).raise_for_status()
        session = (await client.post("/api/workspaces", json={})).raise_for_status()
        client.headers["X-Workspace"] = session.json()["workspace"]
        response = await client.post("/api/sample?revision=0&stream=true", json={})
        events = [json.loads(line) for line in response.raise_for_status().iter_lines()]
        assert "result" in events[-1] and any("stage" in row for row in events)
        report = (await client.get("/api/dashboard")).raise_for_status().json()
        assert report["revision"] == 1 and float(report["report"]["total"]) == 9933.73
        pdf = (await client.get("/api/report.pdf?revision=1")).raise_for_status()
        assert pdf.content.startswith(b"%PDF")
        print("Database, streamed reconciliation, dashboard and PDF passed")


if __name__ == "__main__":
    asyncio.run(check())

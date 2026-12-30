"""Receipts share a transaction with the corresponding business changes."""

import json
from fastapi import HTTPException
from app.core.db import sql
from app.data.ingest import digest
from app.services.service import current


def remember(c, w, key, fp, result):
    if key:
        sql(
            c,
            "insert into write_receipts values(:w,:k,:f,cast(:result as jsonb))",
            w=w,
            k=key,
            f=fp,
            result=json.dumps(result),
        )
    return result


def once(c, w, key, request, perform):
    if not key:
        return perform()
    current(c, w, lock=True)
    fp = digest(request)
    previous = sql(
        c,
        "select fingerprint,result from write_receipts where w=:w and token=:k",
        w=w,
        k=key,
    ).first()
    if previous:
        if previous.fingerprint != fp:
            raise HTTPException(
                409, "This request key was already used with different inputs."
            )
        return previous.result
    return remember(c, w, key, fp, perform())


# Keep provider work out of database transactions. No completed chat transcript is cached.
from concurrent.futures import Future
from threading import Lock

_flights = {}
_gate = Lock()


def shared_read(identity, perform):
    key = digest(identity)
    with _gate:
        pending = _flights.get(key)
        leader = pending is None
        if leader:
            pending = Future()
            _flights[key] = pending
    if not leader:
        return pending.result()
    try:
        result = perform()
        pending.set_result(result)
        return result
    except Exception as exc:
        pending.set_exception(exc)
        raise
    finally:
        with _gate:
            del _flights[key]

from app.core.db import sql
from app.data.ingest import mapped
import hashlib


def retain(c, w, source, name, body, reason):
    if len(body) > 5000000:
        return
    sql(
        c,
        "insert into failed_files(w,source,filename,body,digest,reason) values(:w,:s,:f,:b,:d,:r) on conflict do nothing",
        w=w,
        s=source,
        f=name[:180],
        b=body,
        d=hashlib.sha256(body).hexdigest(),
        r=reason[:300],
    )
    sql(
        c,
        "delete from failed_files where w=:w and id in (select id from failed_files where w=:w order by id desc offset 10)",
        w=w,
    )


def evidence(c, w, order):
    rows = []
    for r in sql(
        c,
        """select r.source,r.line,r.payload as original,r.correction,a.payload as normalized,q.reason
    from raw r left join canonical a using(w,n) left join quarantine q using(w,n)
    where r.w=:w and (a.oid=:o or a.oid is null) order by a.payload->>'event_timestamp',a.payload->>'invoice_date',r.n""",
        w=w,
        o=order,
    ).mappings():
        if not r.normalized:
            if not isinstance(r.correction or r.original, dict):
                continue
            try:
                if (
                    str(
                        mapped(r.source, r.correction or r.original).get("order_id", "")
                    ).strip()
                    != order
                ):
                    continue
            except ValueError:
                continue
        rows.append(
            {
                **r,
                "normalized": r.normalized or {},
                "outcome": (
                    "Rejected"
                    if r.reason
                    else "Accepted" if r.normalized else "Duplicate"
                ),
            }
        )
    return rows

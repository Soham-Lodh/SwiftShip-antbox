import React, { useState, useEffect } from "react";
import { api, usd } from "../lib/api";

export function Recovery({ r, cases, revision, filters = {} }) {
  const m = r.recovery;
  const [rates, set] = useState({
    "Billing overcharge": 0,
    "SLA breach": 0,
    "Orphan or conflict": 0,
  });
  const [estimate, setEstimate] = useState(null),
    [pending, setPending] = useState(false),
    [failed, setFailed] = useState("");
  const { carrier = "", tier = "", kind = "" } = filters;
  useEffect(() => {
    if (!m) return;
    let active = true;
    const timer = setTimeout(() => {
      setPending(true);
      setFailed("");
      api("/scenario?revision=" + revision, {
        billing_reduction: rates["Billing overcharge"],
        sla_reduction: rates["SLA breach"],
        orphan_reduction: rates["Orphan or conflict"],
        carrier,
        tier,
        kind,
      })
        .then((x) => {
          if (active) setEstimate(x.estimated_savings);
        })
        .catch((e) => {
          if (active) {
            setEstimate(null);
            setFailed(e.message || "Calculation failed");
          }
        })
        .finally(() => active && setPending(false));
    }, 250);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [rates, revision, carrier, tier, kind, m]);
  if (!m) return null;
  return (
    <>
      <section>
        <h2>Recovery ledger</h2>
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            ["identified", "Identified (net)"],
            ["gross_identified", "Gross identified"],
            ["approved", "Approved"],
            ["disputed", "Disputed"],
            ["recovered", "Projected recovery"],
            ["operator_recorded", "Operator recorded"],
            ["source_confirmed", "Source confirmed"],
            ["prevented", "Prevented"],
            ["confirmed_remaining", "Confirmed outstanding"],
            ["projected_remaining", "Projected outstanding"],
          ].map(([k, label]) => (
            <div key={k}>
              <small>{label}</small>
              <b className="text-xl tabular-nums">{usd(m[k])}</b>
            </div>
          ))}
        </div>
        <p>
          Confirmed recovery ·{" "}
          {m.confirmed_rate == null ? "N/A" : m.confirmed_rate + "%"} of gross
          identified exposure before linked carrier credits. Outstanding
          exposure is {usd(m.outstanding)}. Approval and dispute figures can
          overlap. Closing a case does not count as recovery.
        </p>
        <p>
          Billing · {m.identified_count} identified · {m.credited_count} fully
          credited · {m.outstanding_count} outstanding · {m.pending_count}{" "}
          awaiting verification
        </p>
        {m.needs_reconciliation > 0 && (
          <p role="alert">
            {m.needs_reconciliation} case(s) need reconciliation. Projections
            include operator recovery of {usd(m.unlinked_operator)} and reported
            prevention. Verify these against source records before counting
            savings.
          </p>
        )}
        <small>Billing exposure by payment status</small>
        <div className="row">
          {Object.entries(m.payments).map(([p, v]) => (
            <span key={p}>
              {p} · {usd(v)}
            </span>
          ))}
        </div>
      </section>
      <section>
        <h2>
          Potential savings ·{" "}
          {pending ? "Calculating…" : failed ? "Unavailable" : usd(estimate)}
        </h2>
        <p>
          Estimate the effect of reducing outstanding exposure. The backend
          calculates this with Decimal; these assumptions do not update the
          ledger.
        </p>
        {failed && <p role="alert">{failed}</p>}
        {Object.entries(rates).map(([k, v]) => (
          <label key={k}>
            {k} · {v}%
            <input
              className="w-full accent-gold"
              type="range"
              min="0"
              max="100"
              value={v}
              onChange={(e) => set({ ...rates, [k]: Number(e.target.value) })}
            />
          </label>
        ))}
      </section>
      <section>
        <h2>Carrier performance</h2>
        <small>
          Volume excludes cancellations. SLA uses eligible orders. Average delay
          covers confirmed late deliveries only. Case filters affect financial
          figures and exception counts.
        </small>
        <div className="overflow-x-auto">
          <table>
            <thead>
              <tr>
                {[
                  "Carrier",
                  "Orders",
                  "Breaches / eligible",
                  "Breach rate",
                  "Avg delay",
                  "Overcharges",
                  "Excess / order",
                  "Stalled",
                  "Recovered",
                  "At risk",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.carrier_metrics.map((x) => (
                <tr key={x.name}>
                  <td>{x.name}</td>
                  <td>{x.volume}</td>
                  <td>
                    {x.breaches} / {x.eligible}
                  </td>
                  <td>{x.rate ? x.rate + "%" : "—"}</td>
                  <td>{x.delay ? x.delay + " h" : "—"}</td>
                  <td>{x.overcharges}</td>
                  <td>{x.per_order ? usd(x.per_order) : "—"}</td>
                  <td>{x.stalled}</td>
                  <td>{usd(x.recovered)}</td>
                  <td>{usd(x.risk)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {r.policy && (
          <details>
            <summary>Applied policy · {r.policy.version}</summary>
            <pre>{JSON.stringify(r.policy, null, 2)}</pre>
          </details>
        )}
      </section>
    </>
  );
}

export function Investigation({ x, change, busy }) {
  const [kind, set] = useState("Evidence reviewed");
  const cash = ["Recovered", "Prevented"].includes(kind);
  return (
    <>
      {x.hypothesis && (
        <section>
          <h2>Verification</h2>
          {x.observations.map((f) => (
            <p key={f}>{f}</p>
          ))}
          {Object.entries(x.calculation).map(([label, v]) => (
            <div key={label}>
              <small>{label}</small>
              {v}
            </div>
          ))}
          <p>Possible cause · {x.hypothesis}</p>
          <p>Still needed · {x.missing}</p>
        </section>
      )}
      <section>
        <h2>Financial outcome</h2>
        <p>
          {x.payment || "Unknown"} ·{" "}
          {x.impact == null
            ? "Unpriced"
            : usd(x.confirmed_remaining) +
              " confirmed outstanding · " +
              usd(x.projected_remaining) +
              " projected"}
        </p>
        {x.entries?.map((e) => (
          <p key={e.proof}>
            {e.kind} · {usd(e.amount)} · {e.proof} ·{" "}
            {e.verification || "Operator recorded"} ·{" "}
            {new Date(e.created).toLocaleString()}{" "}
            {e.source_id && " · " + e.source_id}
            {e.kind === "Recovered" &&
              !e.source_id &&
              Object.entries(x.credits || {})
                .filter(
                  ([id, value]) =>
                    Number(value) === Number(e.amount) &&
                    !x.entries.some((entry) => entry.source_id === id),
                )
                .map(([id]) => (
                  <button
                    disabled={!!busy}
                    key={id}
                    onClick={() =>
                      change("/finance/" + x.id + "/link/" + e.id, {
                        source_id: id,
                      })
                    }
                  >
                    Link to credit {id} · {usd(e.amount)}
                  </button>
                ))}
          </p>
        ))}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            change(
              "/finance/" + x.id,
              Object.fromEntries(new FormData(e.currentTarget)),
            );
          }}
        >
          <fieldset className="row" disabled={busy}>
            <label>
              Outcome
              <select
                name="kind"
                value={kind}
                onChange={(e) => set(e.target.value)}
              >
                <option>Evidence reviewed</option>
                <option>Carrier response</option>
                {x.type === "Billing overcharge" &&
                  !Number(x.recovered) &&
                  !Number(x.prevented) && (
                    <>
                      <option>Payment verified</option>
                      <option>Unpaid verified</option>
                    </>
                  )}
                {Number(x.remaining) > 0 && (
                  <>
                    {(x.type !== "Billing overcharge" ||
                      x.payment === "Paid") && <option>Recovered</option>}
                    {x.type !== "Billing overcharge" && (
                      <option>Prevented</option>
                    )}
                  </>
                )}
              </select>
            </label>
            <label>
              Verification
              <select
                name="verification"
                key={kind}
                defaultValue="Operator recorded"
              >
                <option>Operator recorded</option>
                {kind === "Recovered" && x.credit_ids?.length > 0 && (
                  <option>Source confirmed</option>
                )}
              </select>
            </label>
            {cash && (
              <label>
                USD
                <input
                  type="number"
                  step=".01"
                  min=".01"
                  max={
                    kind === "Recovered" && x.credit_ids?.length
                      ? undefined
                      : x.remaining
                  }
                  name="amount"
                  required
                />
              </label>
            )}
            {kind === "Recovered" && x.credit_ids?.length > 0 && (
              <label>
                Applied credit
                <select name="source_id">
                  <option value="">Unlinked claim</option>
                  {x.credit_ids.map((id) => (
                    <option key={id} value={id}>
                      {id} · {usd(x.credits?.[id])}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Evidence reference
              <input
                name="proof"
                minLength={3}
                maxLength={300}
                required
                placeholder="Credit note or ticket ID"
              />
            </label>
            <button>Record outcome</button>
          </fieldset>
        </form>
      </section>
    </>
  );
}

export function Failures({ busy }) {
  const [rows, set] = useState([]),
    [error, fail] = useState("");
  useEffect(() => {
    if (busy || !sessionStorage.swift) return;
    const ctrl = new AbortController();
    api("/failed", undefined, ctrl.signal)
      .then(set)
      .catch((e) => {
        if (!ctrl.signal.aborted) fail(e.message);
      });
    return () => ctrl.abort();
  }, [busy]);
  async function download(x) {
    try {
      const url = URL.createObjectURL(await api("/failed/" + x.id));
      const a = document.createElement("a");
      a.href = url;
      a.download = x.filename + ".bin";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch (e) {
      fail(e.message);
    }
  }
  return rows.length || error ? (
    <section>
      <h2>Rejected files</h2>
      {error}
      {rows.map((x) => (
        <div key={x.id}>
          <p>
            {x.filename} · {x.reason}
          </p>
          <small className="break-all">SHA-256 · {x.digest}</small>
          <button onClick={() => download(x)}>Download original bytes</button>
        </div>
      ))}
    </section>
  ) : null;
}

export function Append({ change, d }) {
  const [asOf, setAsOf] = useState(() => new Date().toISOString().slice(0, 16));
  return (
    <section>
      <h2>Append one source</h2>
      <p>
        Use the existing report cutoff. New rows are checked against all
        sources. Conflicting identifiers go to quarantine.
      </p>
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          const body = new FormData(e.currentTarget);
          const cutoff = new Date(body.get("as_of") + "Z").toISOString();
          change(
            "/append/" +
              body.get("source") +
              "?as_of=" +
              encodeURIComponent(cutoff),
            body,
          );
        }}
      >
        <select name="source" aria-label="Source">
          <option>tracking</option>
          <option>billing</option>
          <option>erp</option>
        </select>
        <input
          name="file"
          type="file"
          aria-label="Additional records"
          accept=".csv,.json"
          required
        />
        <label>
          Analysis cutoff (UTC)
          <input
            name="as_of"
            type="datetime-local"
            value={asOf}
            onChange={(e) => setAsOf(e.target.value)}
            required
          />
        </label>
        <button>Validate and append</button>
      </form>
      {d.changes?.map((x) => (
        <small key={x.revision}>
          r{x.revision} · {x.mode} · {usd(x.before_usd)} → {usd(x.after_usd)}
        </small>
      ))}
    </section>
  );
}

export function Archive({ revision }) {
  const [rows, setRows] = useState([]),
    [selected, select] = useState(""),
    [error, fail] = useState("");
  useEffect(() => {
    const ctrl = new AbortController();
    api("/history?revision=" + revision, undefined, ctrl.signal)
      .then(setRows)
      .catch((e) => {
        if (!ctrl.signal.aborted) fail(e.message);
      });
    return () => ctrl.abort();
  }, [revision]);
  if (error) return <p role="alert">{error}</p>;
  if (!rows.length) return null;
  const datasets = new Map();
  for (const row of rows)
    if (!datasets.has(row.dataset)) datasets.set(row.dataset, row.at);
  return (
    <details>
      <summary>Archived actions and settlements · read only</summary>
      <label>
        Previous dataset
        <select value={selected} onChange={(e) => select(e.target.value)}>
          <option value="">Select a dataset</option>
          {[...datasets].map(([id, at]) => (
            <option key={id} value={id}>
              {new Date(at).toLocaleString()} · {id.slice(0, 8)}
            </option>
          ))}
        </select>
      </label>
      {rows
        .filter((r) => r.dataset === selected)
        .map((r, i) => (
          <p key={i}>
            {r.action} · {r.note}
            <small>
              {r.entity} · r{r.revision} · {new Date(r.at).toLocaleString()}
            </small>
          </p>
        ))}
    </details>
  );
}

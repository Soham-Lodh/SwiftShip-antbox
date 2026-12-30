import React, { useState as state, useEffect, useRef } from "react";
import { X } from "lucide-react";
import { Draft } from "./Draft";
import { Investigation } from "./Operations";
import { usd } from "../lib/api";
const sources = ["erp", "tracking", "billing"];
export function Detail({ x, close, change, notice, busy, explain }) {
  const [mail, setMail] = state(false);
  const ref = useRef(),
    [note, N] = state("");
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      className="m-auto w-[96vw] max-w-6xl max-h-[90vh] rounded-xl p-5 backdrop:bg-black/50 text-mist space-y-4"
      ref={ref}
      onCancel={close}
    >
      <button className="float-right" aria-label="Close" onClick={close}>
        <X />
      </button>
      <h2>
        {x.type} · {x.order} · {usd(x.impact)}
      </h2>
      {notice}
      <p>
        Workflow · {x.state} · Finance · {x.financial_status}
      </p>
      <p>{x.detail}</p>
      <small>
        {x.action} · {x.id} · Policy {x.policy || "v1"}
      </small>
      <div className="case-tools">
        <button aria-expanded={mail} onClick={() => setMail(!mail)}>
          {mail ? "Hide draft" : "Email draft"}
        </button>
        <button className="link" onClick={() => explain(x)}>
          Explain with copilot
        </button>
      </div>
      {mail && <Draft item={x} />}
      <Investigation {...{ x, change, busy }} />
      <div className="grid md:grid-cols-3 gap-3">
        {sources.map((s) => (
          <section key={s}>
            <h2>{s.toUpperCase()}</h2>
            {!x.rows.some((a) => a.source === s) && "No usable record"}
            {x.rows
              .filter((a) => a.source === s)
              .map((a, i) => (
                <div key={i} className="mb-4 break-words">
                  <b>
                    {a.outcome} · {a.reason}{" "}
                    {a.normalized.status ||
                      a.normalized.invoice_id ||
                      a.normalized.order_id}
                  </b>
                  {Object.entries(a.normalized).map(([k, v]) => (
                    <div
                      className="text-xs border-b border-mist/10 py-1"
                      key={k}
                    >
                      <span className="text-mist/70">
                        {k.replaceAll("_", " ")} ·{" "}
                      </span>
                      {String(v ?? "N/A")}
                    </div>
                  ))}
                  <details>
                    {a.correction && (
                      <pre>{JSON.stringify(a.correction, null, 2)}</pre>
                    )}
                    <summary>Original · row {a.line}</summary>
                    <pre>{JSON.stringify(a.original, null, 2)}</pre>
                  </details>
                </div>
              ))}
          </section>
        ))}
      </div>

      {x.state !== "Resolved" && (
        <fieldset disabled={!!busy} className="row">
          <input
            value={note}
            maxLength={500}
            placeholder="Optional audit note"
            onChange={(e) => N(e.target.value)}
          />
          {[
            ["Resolved", "Mark resolved"],
            ["Escalated", "Escalate"],
            ...(x.type === "Billing overcharge" && Number(x.impact) > 0
              ? [["Dispute approved", "Approve dispute"]]
              : []),
          ]
            .filter(([a]) => x.state !== a)
            .map(([action, l]) => (
              <button
                key={action}
                onClick={() =>
                  change("/actions/" + x.id, {
                    action,
                    note,
                    expected: x.state,
                  })
                }
              >
                {l}
              </button>
            ))}
        </fieldset>
      )}
    </dialog>
  );
}

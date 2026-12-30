import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  LayoutDashboard,
  TriangleAlert,
  Database,
  FileChartColumn,
  History,
  Sparkles,
  Upload,
  BookOpen,
  Download,
  ArrowRight,
  Wallet,
  Timer,
  Receipt,
  ShieldAlert,
  X,
} from "lucide-react";
import { api, usd, base } from "./api";
import { Charts } from "./Charts";
import "./style.css";
const nav = {
  Overview: LayoutDashboard,
  Exceptions: TriangleAlert,
  "Data health": Database,
  "Import data": Upload,
  Reports: FileChartColumn,
  Copilot: Sparkles,
  "Audit trail": History,
  Guide: BookOpen,
};
const sources = ["erp", "tracking", "billing"],
  empty = { carrier: "", tier: "", kind: "" };
function App() {
  const [d, set] = state(),
    [page, go] = state("Overview"),
    [filters, F] = state(empty),
    [busy, B] = state("Loading workspace"),
    [error, E] = state(""),
    [message, M] = state(""),
    [selected, S] = state(),
    [chat, C] = state([]);
  const seq = useRef(0),
    ctrl = useRef();
  async function run(label, task) {
    const n = ++seq.current;
    ctrl.current?.abort();
    ctrl.current = new AbortController();
    B(label);
    E("");
    M("");
    try {
      await task(ctrl.current.signal, () => n === seq.current);
    } catch (e) {
      if (n === seq.current) E(e.message);
    } finally {
      if (n === seq.current) B("");
    }
  }
  async function load(f = filters, msg = "") {
    await run("Reading report", async (signal, current) => {
      if (!localStorage.swift)
        localStorage.swift = (await api("/workspaces", {})).workspace;
      const result = await api(
        "/dashboard?" + new URLSearchParams(f),
        undefined,
        signal,
      );
      if (current()) {
        if (result.revision !== d?.revision) C([]);
        set(result);
        F(f);
        M(msg);
      }
    });
  }
  useEffect(() => {
    load();
  }, []);
  const rev = "revision=" + d?.revision;
  function change(path, body = {}, reset = false) {
    return run("Processing records", async () => {
      const res = await api(
        path + (path.includes("?") ? "&" : "?") + rev,
        body,
      );
      S(null);
      if (reset) go("Overview");
      await load(reset ? empty : filters, res.message);
    });
  }
  function open(x) {
    run("Loading evidence", async (signal, current) => {
      const rows = await api(
        "/evidence?order=" + encodeURIComponent(x.order) + "&" + rev,
        undefined,
        signal,
      );
      if (current()) S({ ...x, rows });
    });
  }
  function filter(k, v) {
    load({ ...filters, [k]: v });
  }
  const r = d?.report;
  function download() {
    run("Preparing PDF", async () => {
      const url = URL.createObjectURL(await api("/report.pdf?" + rev));
      const a = document.createElement("a");
      a.href = url;
      a.download = "SwiftShip-r" + d.revision + ".pdf";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    });
  }
  const notice = error ? (
    <div role="alert" className="p-3 bg-red-50 text-red-800 rounded-lg">
      {error}{" "}
      <button
        onClick={() => {
          S(null);
          load();
        }}
      >
        Refresh
      </button>
    </div>
  ) : busy ? (
    <div role="status" className="p-3 bg-blue-50">
      {busy}…{" "}
      {busy === "Consulting evidence" && (
        <button onClick={() => ctrl.current.abort()}>Cancel</button>
      )}
    </div>
  ) : message ? (
    <div role="status" className="tag">
      {message}
    </div>
  ) : null;
  return (
    <div className="lg:pl-56">
      <aside className="bg-[#101e39] text-white lg:fixed lg:inset-y-0 left-0 lg:w-56 p-4 flex lg:flex-col gap-5 items-center lg:items-stretch overflow-auto">
        <div className="flex gap-2 items-center px-2 lg:py-4">
          <Layers size={32} className="text-blue-400" />
          <div className="text-xl font-bold tracking-tight">
            SwiftShip
            <small className="text-slate-400 font-normal tracking-wide">
              Control Tower
            </small>
          </div>
        </div>
        <nav className="flex lg:flex-col gap-1">
          {Object.entries(nav).map(([key, Icon]) => (
            <button
              key={key}
              onClick={() => {
                go(key);
                M("");
                window.scrollTo(0, 0);
              }}
              className={
                "flex items-center gap-3 whitespace-nowrap border-0 py-3 hover:text-white hover:bg-blue-800 " +
                (page === key ? "bg-blue-600" : "bg-transparent text-slate-300")
              }
            >
              <Icon size={17} />
              {key}
            </button>
          ))}
        </nav>
        <small className="hidden lg:block mt-auto text-slate-400 px-2">
          Anonymous demo
          <br />
          Synthetic records only
        </small>
      </aside>
      <main className="max-w-[1500px] mx-auto p-4 md:p-8 space-y-5">
        <header className="flex flex-wrap gap-3 items-center justify-between">
          <div>
            <h1>{page}</h1>
            <small>
              {d
                ? "Snapshot · " +
                  d.asof.slice(0, 16).replace("T", " ") +
                  " UTC   /   Revision " +
                  d.revision
                : "Operations control tower"}
            </small>
          </div>
          {d && (
            <div className="row">
              <button className="row" onClick={download}>
                <Download size={16} />
                Full PDF
              </button>
              <button className="primary" onClick={() => go("Import data")}>
                <Upload size={16} />
                Import data
              </button>
            </div>
          )}
        </header>
        {notice}
        {!d && busy && (
          <div className="h-80 bg-white rounded-2xl motion-safe:animate-pulse" />
        )}
        {d && (
          <fieldset disabled={!!busy} className="min-w-0 space-y-5">
            {["Overview", "Reports", "Exceptions"].includes(page) && (
              <>
                <div className="row">
                  {Object.entries({
                    carrier: d.carriers,
                    tier: ["Standard", "Enterprise", "Unknown"],
                    kind: [
                      "Billing overcharge",
                      "SLA breach",
                      "Stalled shipment",
                      "Orphan or conflict",
                    ],
                  }).map(([k, options]) => (
                    <select
                      key={k}
                      aria-label={k}
                      value={filters[k]}
                      onChange={(e) => filter(k, e.target.value)}
                    >
                      <option value="">
                        All{" "}
                        {k === "kind"
                          ? "exceptions"
                          : k === "tier"
                            ? "tiers"
                            : "carriers"}
                      </option>
                      {options.map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  ))}
                  <button className="link ml-2" onClick={() => load(empty)}>
                    Reset filters
                  </button>
                </div>
                <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-3">
                  {[
                    [
                      "Total at risk",
                      usd(r.total),
                      "Potential exposure · USD",
                      Wallet,
                    ],
                    [
                      "SLA breach rate",
                      r.rate === null ? "N/A" : r.rate + "%",
                      r.breaches +
                        " of " +
                        r.eligible +
                        " eligible · all types",
                      Timer,
                    ],
                    [
                      "Overcharges",
                      r.charges,
                      usd(r.billing) + " in billing risk",
                      Receipt,
                    ],
                    [
                      "Quarantined",
                      r.quarantine,
                      "All sources · unfiltered",
                      ShieldAlert,
                    ],
                  ].map(([label, v, h, Icon], i) => (
                    <section
                      key={label}
                      className={!i ? "bg-[#214ec5] text-white border-0" : ""}
                    >
                      <div className="flex justify-between items-center">
                        {label}
                        <Icon size={18} />
                      </div>
                      <div className="text-3xl font-semibold tracking-tight my-3">
                        {v}
                      </div>
                      <small className={!i ? "text-blue-100" : ""}>{h}</small>
                    </section>
                  ))}
                </div>
                {page !== "Exceptions" && (
                  <>
                    <Charts r={r} filter={filter} />
                    <div className="grid md:grid-cols-[1.5fr_1fr] gap-4">
                      <section>
                        <h2>Highest-value fixes</h2>
                        {!r.fixes.length && "No quantified risk"}
                        {r.fixes.map((x, i) => (
                          <button
                            key={x.name}
                            className="flex text-left items-center gap-3 w-full py-3 border-0 border-t rounded-none"
                            onClick={() => {
                              filter("kind", x.name);
                              go("Exceptions");
                            }}
                          >
                            <span className="tag">{i + 1}</span>
                            {x.action}
                            <b className="ml-auto">{usd(x.value)}</b>
                            <ArrowRight size={15} />
                          </button>
                        ))}
                      </section>
                      <section>
                        <h2>SLA breaches by tier</h2>
                        {r.performance.map((x) => (
                          <div key={x.name} className="my-4">
                            <div className="flex justify-between">
                              <span>
                                {x.name} · {x.breaches}/{x.eligible}
                              </span>
                              <b>{x.rate ? x.rate + "%" : "N/A"}</b>
                            </div>
                            <div className="bg-slate-100 rounded-full mt-2">
                              <div
                                className="h-2 rounded-full bg-teal-500"
                                style={{ width: (x.rate || 0) + "%" }}
                              />
                            </div>
                          </div>
                        ))}
                      </section>
                    </div>
                  </>
                )}
                {page === "Reports" ? (
                  <Reports
                    key={rev}
                    {...{ r, open, rev, run }}
                    cases={d.cases}
                  />
                ) : (
                  <Cases
                    key={JSON.stringify(filters) + page + d.revision}
                    rows={d.cases}
                    open={open}
                    go={go}
                    compact={page === "Overview"}
                  />
                )}
              </>
            )}
            {page === "Import data" && (
              <Import change={change} run={run} rev={rev} />
            )}
            {page === "Data health" && <Health d={d} change={change} />}
            {page === "Audit trail" && (
              <section>
                <h2>Workspace history</h2>
                {d.audit.map((x) => (
                  <p key={x.seq} className="py-3 border-b break-words">
                    {x.prior} → <b>{x.action}</b> · {x.note}
                    <small>
                      {x.at} · {x.entity} · r{x.revision}
                    </small>
                  </p>
                ))}
                {d.batches.map((x, i) => (
                  <p className="py-2" key={i}>
                    {x.mode} · r{x.revision} · {x.created}
                  </p>
                ))}
              </section>
            )}
            {page === "Guide" && (
              <section className="space-y-4">
                <h2>Synthetic policy v1</h2>
                <p>
                  One shipment per order. All times use UTC. USD 1 · EUR 1.10 ·
                  GBP 1.25. Round each converted amount half up to cents.
                </p>
                <p>
                  After the promise, use the larger of the refund claim and the
                  tier penalty (5% Enterprise, 2% Standard). Cancelled orders
                  and uncertain delivery timelines are excluded. A gap over 48
                  hours in active tracking triggers a separate unpriced alert.
                </p>
                <p>
                  Dispute the full excess above a $1 tolerance. Duplicate and
                  cancelled freight is disallowed in full after verified
                  credits. Orphan bills are potential exposure pending
                  verification. Resolution never means cash recovered.
                </p>
                <a className="link" href={base + "/samples"}>
                  Download all test files
                </a>
              </section>
            )}
            {page === "Copilot" && (
              <Chat {...{ rev, run, chat, C, go, open }} />
            )}
          </fieldset>
        )}
        {selected && (
          <Detail
            key={selected.id}
            x={selected}
            close={() => S(null)}
            change={change}
            notice={notice}
            busy={busy}
          />
        )}
      </main>
    </div>
  );
}
function Cases({ rows, open, compact, go }) {
  const [offset, O] = state(0),
    [q, Q] = state(""),
    [sort, T] = state(false);
  const list = rows.filter((x) =>
    x.order.toLowerCase().includes(q.toLowerCase()),
  );
  if (sort) list.sort((a, b) => a.order.localeCompare(b.order));
  return (
    <section>
      <div className="row justify-between mb-3">
        <h2>
          {compact ? "Priority exceptions" : "Exceptions · " + list.length}
        </h2>
        {compact ? (
          <button className="link" onClick={() => go("Exceptions")}>
            View all →
          </button>
        ) : (
          <div className="row">
            <input
              placeholder="Search order ID"
              value={q}
              onChange={(e) => {
                Q(e.target.value);
                O(0);
              }}
            />
            <button onClick={() => T(!sort)}>
              Sort by {sort ? "risk" : "order"}
            </button>
          </div>
        )}
      </div>
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              {[
                "Order",
                "Carrier",
                "Tier",
                "Exception",
                "Status",
                "USD at risk",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.slice(offset, offset + (compact ? 5 : 12)).map((x) => (
              <tr
                key={x.id}
                className="cursor-pointer hover:bg-blue-50"
                onClick={() => open(x)}
              >
                <td>
                  <button className="link">{x.order}</button>
                </td>
                <td>{x.carrier}</td>
                <td>{x.tier}</td>
                <td>{x.type}</td>
                <td>
                  <span className="tag">{x.state}</span>
                </td>
                <td className="font-semibold">{usd(x.impact)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!list.length && <p className="py-5">No exceptions in this view.</p>}
      {!compact && (
        <div className="row mt-4">
          <button disabled={!offset} onClick={() => O(offset - 12)}>
            Previous
          </button>
          {offset + 1}–{Math.min(offset + 12, list.length)} of {list.length}
          <button
            disabled={offset + 12 >= list.length}
            onClick={() => O(offset + 12)}
          >
            Next
          </button>
        </div>
      )}
    </section>
  );
}
function Draft({ text }) {
  const [label, L] = state("Copy draft");
  return (
    <section>
      <p className="whitespace-pre-wrap mb-3">{text}</p>
      <button
        onClick={() =>
          navigator.clipboard
            .writeText(text)
            .then(() => L("Copied"))
            .catch(() => L("Select text to copy"))
        }
      >
        {label}
      </button>
    </section>
  );
}
function Reports({ r, cases, open, rev, run }) {
  const [notes, N] = state({});
  function explain(id) {
    run("Consulting evidence", async (signal, current) => {
      const note = await api("/diagnosis/" + id + "?" + rev, {}, signal);
      if (current()) N((old) => ({ ...old, [id]: note }));
    });
  }
  return (
    <>
      <section>
        <h2>Top individual diagnoses</h2>
        {r.top.map((x) => (
          <div key={x.id} className="mb-4">
            <button
              className="w-full text-left mb-2"
              key={x.id}
              onClick={() => open(x)}
            >
              {notes[x.id]?.text || x.detail}
              <small>{notes[x.id]?.mode || x.action}</small>
            </button>
            <button className="link" onClick={() => explain(x.id)}>
              Explain with copilot
            </button>
          </div>
        ))}
        {!r.top.length && "No matching cases"}
      </section>
      <section>
        <h2>Exposure by tier</h2>
        {r.tiers.map((x) => (
          <p key={x.name}>
            {x.name} · {x.count} cases · {usd(x.value)}
          </p>
        ))}
      </section>
      <h2>Correspondence · drafts only</h2>
      <div className="grid md:grid-cols-2 gap-4">
        {["Billing overcharge", "SLA breach"].map((t) => {
          const x = cases.find((x) => x.type === t && x.email);
          return x ? (
            <Draft key={x.id} text={x.email} />
          ) : (
            <section key={t}>No {t} draft in scope.</section>
          );
        })}
      </div>
    </>
  );
}
function Detail({ x, close, change, notice, busy }) {
  const ref = useRef(),
    [note, N] = state("");
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      className="m-auto w-[96vw] max-w-6xl max-h-[90vh] rounded-xl p-5 backdrop:bg-slate-950/50 text-slate-800 space-y-4"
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
      <p>{x.detail}</p>
      <small>
        {x.action} · {x.id} · Policy v1
      </small>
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
                    {a.normalized.status ||
                      a.normalized.invoice_id ||
                      a.normalized.order_id}
                  </b>
                  {Object.entries(a.normalized).map(([k, v]) => (
                    <div
                      className="text-xs border-b border-slate-100 py-1"
                      key={k}
                    >
                      <span className="text-slate-500">
                        {k.replaceAll("_", " ")} ·{" "}
                      </span>
                      {String(v ?? "N/A")}
                    </div>
                  ))}
                  <details>
                    <summary>Original · row {a.line}</summary>
                    <pre>{JSON.stringify(a.original, null, 2)}</pre>
                  </details>
                </div>
              ))}
          </section>
        ))}
      </div>
      {x.email && <Draft text={x.email} />}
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
            ...(x.type === "Billing overcharge"
              ? [["Dispute approved", "Approve dispute"]]
              : []),
          ]
            .filter(([a]) => x.state !== a)
            .map(([action, l]) => (
              <button
                key={action}
                onClick={() => change("/actions/" + x.id, { action, note })}
              >
                {l}
              </button>
            ))}
        </fieldset>
      )}
    </dialog>
  );
}
function Import({ change, run, rev }) {
  const [files, F] = state({}),
    [at, A] = state("2026-12-30T00:00"),
    [preview, P] = state(),
    [schema, H] = state({});
  useEffect(() => {
    api("/schema")
      .then(H)
      .catch(() => H({}));
  }, []);
  function form() {
    const data = new FormData();
    for (const s of sources) data.append(s, files[s]);
    data.append("as_of", at + "Z");
    return data;
  }
  function choose(s, file) {
    P(null);
    F((old) => ({ ...old, [s]: file }));
  }
  return (
    <>
      <section>
        <h2>Replace this workspace</h2>
        <p>
          Upload three synthetic exports only. Validate first. A successful
          replacement removes the previous records, reports, chats and case
          history in this browser workspace.
        </p>
        <div className="row mt-4">
          <a href={base + "/samples"} className="btn">
            Download sample ZIP
          </a>
          <button
            onClick={() =>
              confirm("Replace with the demo batch?") &&
              change("/demo", {}, true)
            }
          >
            Restore demo
          </button>
        </div>
      </section>
      <div className="grid xl:grid-cols-3 gap-3">
        {sources.map((s) => (
          <section
            key={s}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              choose(s, e.dataTransfer.files[0]);
            }}
          >
            <h2>{s.toUpperCase()}</h2>
            <label className="block cursor-pointer p-6 border border-dashed border-blue-300 bg-blue-50 rounded-xl break-all">
              <Upload className="mb-2" />
              {files[s]?.name || "Drop or choose CSV / JSON"}
              <input
                key={files[s]?.name || s}
                aria-label={s}
                type="file"
                className="sr-only"
                accept=".csv,.json"
                onChange={(e) => choose(s, e.target.files[0])}
              />
            </label>
            {files[s] && (
              <button onClick={() => choose(s, null)}>
                Remove · {files[s].size} bytes
              </button>
            )}
            <div className="row py-3">
              Templates{" "}
              {["csv", "json"].map((ext) => (
                <a
                  className="link"
                  key={ext}
                  href={base + "/templates/" + s + "." + ext}
                >
                  {ext.toUpperCase()}
                </a>
              ))}
            </div>
            <small>Required · {schema[s]?.required.join(", ")}</small>
            <small>Optional · {schema[s]?.optional.join(", ")}</small>
          </section>
        ))}
      </div>
      <section>
        <div className="row">
          <label>
            Analyze at UTC{" "}
            <input
              type="datetime-local"
              value={at}
              onChange={(e) => {
                P(null);
                A(e.target.value);
              }}
            />
          </label>
          <button
            className="primary"
            disabled={!at || sources.some((s) => !files[s])}
            onClick={() =>
              run("Validating three sources", async () =>
                P(await api("/import?" + rev, form())),
              )
            }
          >
            Validate files
          </button>
        </div>
        {preview && (
          <>
            <Stats stats={preview.stats} />
            {preview.errors.map((e, i) => (
              <p key={i}>{e}</p>
            ))}
            <button
              className="primary mt-3"
              onClick={() => change("/import?confirm=true", form(), true)}
            >
              {preview.same
                ? "Confirm identical batch · no changes"
                : "Confirm replacement & analyze"}
            </button>
          </>
        )}
      </section>
    </>
  );
}
function Stats({ stats }) {
  return (
    <div className="overflow-auto my-4">
      <table>
        <thead>
          <tr>
            <th>Source</th>
            {Object.keys(stats.erp).map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sources.map((s) => (
            <tr key={s}>
              <td>{s}</td>
              {Object.keys(stats.erp).map((k) => (
                <td key={k}>{stats[s][k]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Health({ d, change }) {
  const [bad, L] = state("");
  return (
    <>
      <section>
        <div className="row justify-between">
          <h2>Source quality</h2>
          <button className="primary" onClick={() => change("/simulate")}>
            Simulate dirty feed
          </button>
        </div>
        <Stats stats={d.report.stats} />
        <small>
          Orphans are included in accepted rows. Simulation adds a renamed
          promise field, repeated scan and invalid order.
        </small>
      </section>
      <section>
        <h2>Quarantine · {d.errors.length}</h2>
        {bad && <p role="alert">{bad}</p>}
        {d.errors.map((x) => (
          <details className="py-3 border-t border-slate-100" key={x.n}>
            <summary className="cursor-pointer">
              {x.source} · row {x.line} · {x.reason}
            </summary>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                try {
                  const value = JSON.parse(e.target.record.value);
                  L("");
                  change("/replay/" + x.n, value);
                } catch {
                  L("Enter valid JSON");
                }
              }}
            >
              <textarea
                className="w-full my-3 font-mono text-xs"
                name="record"
                rows={12}
                defaultValue={JSON.stringify(x.payload, null, 2)}
              />
              <button>Validate & replay</button>
            </form>
          </details>
        ))}
      </section>
    </>
  );
}
function Chat({ rev, run, chat, C, go, open }) {
  const [q, Q] = state("");
  function ask(question) {
    run("Consulting evidence", async (signal, current) => {
      const a = await api("/chat?" + rev, { question }, signal);
      if (current()) {
        C((old) => [...old, { question, ...a }]);
        Q("");
      }
    });
  }
  return (
    <section>
      <h2>Operations copilot</h2>
      <small>
        Workspace-wide · Questions and selected synthetic evidence may be
        processed by Gemini when configured.
      </small>
      <div className="row my-5">
        {[
          "Total at risk",
          "Top fixes",
          "Explain SS-0015",
          "Compare carriers",
          "Data quality",
        ].map((x) => (
          <button onClick={() => ask(x)} key={x}>
            {x}
          </button>
        ))}
      </div>
      {chat.map((m, i) => (
        <div key={i} className="mb-5">
          <b>{m.question}</b>
          <p className="my-3 whitespace-pre-wrap">{m.answer}</p>
          <small>
            {m.mode} · revision {m.revision}
          </small>
          <button className="link" onClick={() => go("Reports")}>
            Reports
          </button>
          {m.cases.map((x) => (
            <button key={x.id} className="link ml-3" onClick={() => open(x)}>
              {x.order} · {x.type}
            </button>
          ))}
        </div>
      ))}
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          ask(q);
        }}
      >
        <input
          className="flex-1"
          value={q}
          required
          maxLength={600}
          onChange={(e) => Q(e.target.value)}
          placeholder="Ask about an order or report…"
        />
        <button className="primary">Ask</button>
      </form>
    </section>
  );
}
createRoot(document.getElementById("root")).render(<App />);

import { Archive } from "./components/Operations";
import { Recovery, Failures, Append } from "./pages/OperationsPage";
import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  TriangleAlert,
  Database,
  FileChartColumn,
  History,
  MessageCircle,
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
import { api, usd, base } from "./lib/api";
import { Import, Skeleton, Mark } from "./components/Intake";
const Charts = React.lazy(() =>
  import("./components/Charts").then((m) => ({ default: m.Charts })),
);
const Chat = React.lazy(() => import("./components/Chat"));
import "./styles/style.css";
import { Correspondence } from "./components/Correspondence";
import { Detail } from "./components/Detail";
import { DraftDialog } from "./components/Draft";
const nav = {
  Overview: LayoutDashboard,
  Exceptions: TriangleAlert,
  "Data health": Database,
  "Import data": Upload,
  Reports: FileChartColumn,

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
    [guide, G] = state(false);
  const [panel, setPanel] = state(false),
    [started, startChat] = state(false);
  const [draft, showDraft] = state(null);
  const [explanations, queue] = state([]);
  function explain(item) {
    S(null);
    toggleChat(true);
    queue((old) =>
      old.some((t) => t.item.id === item.id && t.rev === rev)
        ? old
        : [...old, { item, rev }],
    );
  }
  const launcher = useRef(null);
  function toggleChat(value) {
    if (value) startChat(true);
    setPanel(value);
    if (!value) launcher.current?.focus();
  }
  const submitting = useRef(false);
  const seq = useRef(0),
    ctrl = useRef(new Map());
  async function run(label, task) {
    const n = ++seq.current;
    ctrl.current.get(label)?.abort();
    const controller = new AbortController();
    ctrl.current.set(label, controller);
    B(label);
    E("");
    M("");
    try {
      await task(
        controller.signal,
        () => !controller.signal.aborted && n === seq.current,
      );
    } catch (e) {
      if (n === seq.current && e.name !== "AbortError") {
        if (!sessionStorage.swift && d?.revision) {
          set({ revision: 0 });
          go("Overview");
          S(null);
        }
        E(e.message);
      }
    } finally {
      if (ctrl.current.get(label) === controller) ctrl.current.delete(label);
      if (n === seq.current) B("");
    }
  }
  async function load(f = filters, msg = "") {
    await run("Reading report", async (signal, current) => {
      if (!sessionStorage.swift) {
        sessionStorage.removeItem("thread");
        set({ revision: 0 });
        return;
      }
      const result = await api(
        "/dashboard?" + new URLSearchParams(f),
        undefined,
        signal,
      );
      if (current()) {
        if (result.revision !== d?.revision && sessionStorage.thread) {
          const saved = JSON.parse(sessionStorage.thread);
          if (
            saved.workspace !== sessionStorage.swift ||
            saved.dataset !== result.dataset
          )
            sessionStorage.removeItem("thread");
        }
        set(result);
        F(f);
        M(msg);
      }
    });
  }
  useEffect(() => {
    localStorage.removeItem("swift");
    load();
  }, []);
  const rev = "revision=" + d?.revision;
  async function send(path, body, signal, stream = true) {
    if (!sessionStorage.swift)
      sessionStorage.swift = (await api("/workspaces", {}, signal)).workspace;
    return api(path, body, signal, stream ? B : undefined);
  }
  async function change(path, body = {}, reset = false) {
    if (submitting.current) return;
    submitting.current = true;
    try {
      await run("Processing records", async (signal) => {
        const res = await (
          path.startsWith("/import")
            ? send
            : path === "/sample"
              ? (path, body, signal) => send(path, body, signal, false)
              : api
        )(path + (path.includes("?") ? "&" : "?") + rev, body, signal);
        S(null);
        if (reset) {
          go("Overview");
          window.scrollTo(0, 0);
        }
        await load(reset ? empty : filters, res.message);
      });
    } finally {
      submitting.current = false;
    }
  }
  function open(x) {
    if (submitting.current) return;
    run("Loading evidence", async (signal, current) => {
      const rows = await api(
        "/evidence?order=" + encodeURIComponent(x.order) + "&" + rev,
        undefined,
        signal,
      );
      if (current())
        S({
          ...x,
          ...d.cases.find((c) => c.id === x.id),
          state: d.cases.find((c) => c.id === x.id)?.state || x.state || "Open",
          rows,
        });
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
  function exportCsv() {
    run("Preparing CSV", async () => {
      const query = new URLSearchParams({ ...filters, revision: d.revision });
      const url = URL.createObjectURL(await api("/export/cases.csv?" + query));
      const a = document.createElement("a");
      a.href = url;
      a.download = "SwiftShip-exceptions-r" + d.revision + ".csv";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    });
  }
  const notice = error ? (
    <div role="alert" className="p-3 bg-ink text-mist rounded-lg">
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
    <div role="status" className="progress p-3">
      {busy}…{" "}
      {busy === "Consulting evidence" && (
        <button onClick={() => ctrl.current.get(busy)?.abort()}>Cancel</button>
      )}
    </div>
  ) : message ? (
    <div role="status" className="complete tag">
      {message}
    </div>
  ) : null;
  return (
    <div
      className={"shell " + (r ? "has-report " : "") + (panel ? "docked" : "")}
    >
      <div className="mast">
        <div className="wrap row">
          <div className="brand">
            <Mark />
            SwiftShip
          </div>
          <span className="mastlabel hidden sm:block">Control Tower</span>
          <button className="ml-auto row" onClick={() => G(true)}>
            <BookOpen size={16} />
            Import guide
          </button>
        </div>
      </div>
      {guide && <Guide close={() => G(false)} />}
      {r && (
        <nav className="wrap">
          {Object.entries(nav).map(([key, Icon]) => (
            <button
              key={key}
              aria-current={page === key ? "page" : undefined}
              onClick={() => {
                go(key);
                M("");
                window.scrollTo(0, 0);
              }}
            >
              <Icon size={16} />
              {key}
            </button>
          ))}
        </nav>
      )}
      <main className="wrap space-y-5">
        {d && !r && (
          <fieldset className="min-w-0" disabled={!!busy}>
            <Import {...{ change, run, rev, send, busy, notice }} />
            <button onClick={() => change("/sample", {}, true)}>
              Explore sample workspace
            </button>
            <Failures busy={busy} />
          </fieldset>
        )}
        {!d && (
          <>
            {notice}
            <Skeleton />
          </>
        )}
        {r && (
          <>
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
                  <button className="row" onClick={exportCsv}>
                    <Download size={16} />
                    Export CSV
                  </button>
                  <button className="primary" onClick={() => go("Import data")}>
                    <Upload size={16} />
                    Import data
                  </button>
                </div>
              )}
            </header>
            {notice}
            {busy === "Reading report" && <Skeleton />}
            {d && (
              <fieldset
                hidden={busy === "Reading report"}
                disabled={!!busy}
                className="min-w-0 space-y-5"
              >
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
                    <div className="metrics grid sm:grid-cols-2 xl:grid-cols-4 gap-3">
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
                          "Outstanding overcharges",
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
                        <section key={label} className={!i ? "featured" : ""}>
                          <div className="flex justify-between items-center">
                            {label}
                            <Icon size={18} />
                          </div>
                          <div className="text-3xl font-semibold tracking-tight my-3">
                            {v}
                          </div>
                          <small className={!i ? "text-mist" : ""}>{h}</small>
                        </section>
                      ))}
                    </div>
                    {page !== "Exceptions" && (
                      <>
                        <React.Suspense fallback={<Skeleton />}>
                          <Charts r={r} filter={filter} />
                        </React.Suspense>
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
                            <small>
                              {r.not_due} not yet due · {r.uncertain} with
                              uncertain evidence. Both groups are excluded from
                              eligible orders.
                            </small>
                            {r.performance.map((x) => (
                              <div key={x.name} className="my-4">
                                <div className="flex justify-between">
                                  <span>
                                    {x.name} · {x.breaches}/{x.eligible}
                                  </span>
                                  <b>{x.rate ? x.rate + "%" : "N/A"}</b>
                                </div>
                                <div className="bg-ink rounded-full mt-2">
                                  <div
                                    className="h-2 rounded-full bg-[#F24D5C]"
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
                        {...{
                          r,
                          open,
                          explain,
                          showDraft,
                          revision: d.revision,
                          filters,
                        }}
                        cases={d.cases}
                      />
                    ) : (
                      <Cases
                        key={JSON.stringify(filters) + page + d.revision}
                        {...{ showDraft, explain }}
                        rows={d.cases}
                        open={open}
                        go={go}
                        compact={page === "Overview"}
                      />
                    )}
                  </>
                )}
                {page === "Import data" && (
                  <>
                    <Import {...{ change, run, rev, send, busy }} replace />
                    <Failures busy={busy} />
                  </>
                )}
                {page === "Data health" && (
                  <>
                    <Health d={d} change={change} />
                    <Append d={d} change={change} />
                    <Failures busy={busy} />
                  </>
                )}
                {page === "Audit trail" && (
                  <section>
                    <h2>Workspace history</h2>
                    <Archive revision={d.revision} />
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
                    <h2>Synthetic policy {r.policy?.version || "v1"}</h2>
                    <p>
                      One shipment per order. All times use UTC.{" "}
                      {r.policy
                        ? Object.entries(r.policy.fx)
                            .map(([k, v]) => k + " " + v)
                            .join(" · ")
                        : "USD 1 · EUR 1.10 · GBP 1.25"}
                      . Round each converted amount half up to cents.
                    </p>
                    <p>
                      After the promise, use the larger of the refund claim and
                      the tier penalty (
                      {100 * (r.policy?.penalty.Enterprise ?? 0.05)}%
                      Enterprise, {100 * (r.policy?.penalty.Standard ?? 0.02)}%
                      Standard). Cancelled orders and uncertain delivery
                      timelines are excluded. A gap over{" "}
                      {r.policy?.stall_hours ?? 48} hours in active tracking
                      triggers a separate unpriced alert.
                    </p>
                    <p>
                      Dispute the full excess above a{" "}
                      {usd(r.policy?.tolerance ?? 1)} tolerance. Duplicate and
                      cancelled freight is disallowed in full after verified
                      credits. Orphan bills are potential exposure pending
                      verification. Resolution never means cash recovered.
                    </p>
                    <a className="link" href={base + "/samples"}>
                      Download all test files
                    </a>
                  </section>
                )}
              </fieldset>
            )}
            {selected && (
              <Detail
                key={selected.id}
                explain={explain}
                x={selected}
                close={() => S(null)}
                change={change}
                notice={notice}
                busy={busy}
              />
            )}
          </>
        )}{" "}
      </main>
      <button
        ref={launcher}
        className="launcher"
        aria-label={panel ? "Minimize assistant" : "Open SwiftShip assistant"}
        aria-expanded={panel}
        aria-controls="assistant"
        onClick={() => toggleChat(!panel)}
      >
        {panel ? <X /> : <MessageCircle />}
        <span>SwiftShip assistant</span>
      </button>
      {draft && <DraftDialog item={draft} close={() => showDraft(null)} />}
      {started && (
        <aside
          className="assistant"
          id="assistant"
          aria-label="SwiftShip assistant"
          hidden={!panel}
          onKeyDown={(e) => {
            if (e.key === "Escape") toggleChat(false);
          }}
        >
          <React.Suspense fallback={<Skeleton />}>
            <Chat
              key={d?.dataset ?? "empty"}
              dataset={d?.dataset}
              {...{ rev, open, panel, explanations, queue }}
              close={() => toggleChat(false)}
              go={(key) => {
                toggleChat(false);
                go(key);
                window.scrollTo(0, 0);
              }}
            />
          </React.Suspense>
        </aside>
      )}
    </div>
  );
}
function Cases({ rows, open, compact, go, showDraft, explain }) {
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
                "Actions",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.slice(offset, offset + (compact ? 5 : 12)).map((x) => (
              <tr
                key={x.id}
                className="cursor-pointer hover:bg-ink"
                onClick={() => open(x)}
              >
                <td>
                  <button className="link">{x.order}</button>
                </td>
                <td>{x.carrier}</td>
                <td>{x.tier}</td>
                <td>{x.type}</td>
                <td>
                  <span className="tag">
                    {x.financial_status === "Fully credited" ||
                    x.financial_status === "Within tolerance"
                      ? x.financial_status
                      : x.state}
                  </span>
                  {x.needs_reconciliation && (
                    <small>Awaiting verification</small>
                  )}
                </td>
                <td className="font-semibold">{usd(x.impact)}</td>
                <td onClick={(e) => e.stopPropagation()}>
                  <div className="row">
                    <button className="link" onClick={() => showDraft(x)}>
                      Email draft
                    </button>
                    <button className="link" onClick={() => explain(x)}>
                      Explain
                    </button>
                  </div>
                </td>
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
function Reports({ r, cases, open, explain, showDraft, revision, filters }) {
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
              {x.detail}
              <small>{x.observations?.join(" ")}</small>
              <small>{x.missing}</small>
              <small>{x.action}</small>
            </button>
            <div className="case-tools">
              <button className="link" onClick={() => explain(x)}>
                Explain with copilot
              </button>
              <button onClick={() => showDraft(x)}>Email draft</button>
            </div>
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
      <Correspondence {...{ cases, open, explain }} />
      <Recovery r={r} cases={cases} revision={revision} filters={filters} />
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
          <h2>Integration health</h2>
          <button className="primary" onClick={() => change("/simulate")}>
            Simulate dirty feed
          </button>
        </div>
        <Stats stats={d.report.stats} />
        {d.integration && (
          <div className="overflow-x-auto">
            <h3>Source feed status</h3>
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Last successful import</th>
                  <th>Expected frequency</th>
                </tr>
              </thead>
              <tbody>
                {d.integration.sources.map((s) => (
                  <tr key={s.source}>
                    <td>{s.source}</td>
                    <td>{s.last_import || "—"}</td>
                    <td>{s.expected_hours} h</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h3>Carrier feed freshness</h3>
            <p>
              {d.integration.outages
                ? d.integration.outages +
                  " carrier(s) with suspected interruptions. Check active shipments and confirm with the carrier."
                : "Record age measures freshness at the cutoff. It cannot confirm a connection failure."}
            </p>
            <table>
              <thead>
                <tr>
                  <th>Carrier</th>
                  <th>Source</th>
                  <th>Latest record</th>
                  <th>Age (h)</th>
                  <th>Expected (h)</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {d.integration.carriers.flatMap((carrier) =>
                  carrier.feeds.map((f) => (
                    <tr key={carrier.name + f.source}>
                      <td>{carrier.name}</td>
                      <td>{f.source}</td>
                      <td>{f.latest || "—"}</td>
                      <td>{f.age_hours == null ? "—" : f.age_hours}</td>
                      <td>{f.expected_hours}</td>
                      <td>{f.status}</td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
        )}
        <small>
          {d.batches[0]
            ? "Last batch: " +
              d.batches[0].mode +
              " · r" +
              d.batches[0].revision +
              " · " +
              d.batches[0].created
            : "No batches recorded yet."}
        </small>
        <small>
          Orphans are included in accepted rows. Simulation adds a renamed
          promise field, repeated scan and invalid order.
        </small>
      </section>
      <section>
        <h2>Quarantine · {d.errors.length}</h2>
        {bad && <p role="alert">{bad}</p>}
        {d.errors.map((x) => (
          <details className="py-3 border-t border-mist/10" key={x.n}>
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
function Guide({ close }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      className="m-auto max-w-lg p-7 space-y-5"
    >
      <button className="float-right" onClick={close} aria-label="Close">
        <X size={18} />
      </button>
      <h2>Import guide</h2>
      <p>
        Use synthetic records only. Add the three exports from the same period,
        in any combination of CSV and JSON. Match order IDs exactly across
        sources.
      </p>
      <p>
        Use ISO dates and USD, GBP or EUR. The UTC cutoff determines which
        events count. Future scans are quarantined. For the sample bundle, use
        December 30, 2026 at 00:00 UTC.
      </p>
      <p>
        Review rejected rows before confirming. A replacement clears the old
        dataset. This tab holds your workspace and chat access. Closing a tab
        removes access. Server records are cleaned up on the next workspace
        creation after seven days without a publish.
      </p>
      <a className="btn row" href={base + "/samples"}>
        Download test files and dictionary <Download size={16} />
      </a>
    </dialog>
  );
}
createRoot(document.getElementById("root")).render(<App />);

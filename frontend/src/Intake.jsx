import React, { useEffect, useState } from "react";
import {
  Package,
  Route,
  ReceiptText,
  ArrowRight,
  CloudUpload,
  Download,
  Check,
  CalendarClock,
  FileCheck2,
  ChevronDown,
} from "lucide-react";
import { motion, MotionConfig } from "motion/react";
import { api, base } from "./api";
const inputs = [
  ["erp", "ERP orders", "Promises, rates and customer tiers", Package],
  ["tracking", "Carrier tracking", "Shipment events and timestamps", Route],
  ["billing", "Billing ledger", "Invoices, credits and refunds", ReceiptText],
];
export function Mark() {
  return (
    <svg
      width="37"
      height="32"
      viewBox="0 0 40 32"
      fill="#fca311"
      aria-hidden="true"
    >
      <path d="M1 4H38L33 11H12L9 15H1L8 7H1ZM11 14H31L26 21H6ZM4 24H23L18 31H0Z" />
    </svg>
  );
}
export function Skeleton() {
  return (
    <div className="skeleton" aria-label="Loading report" role="status">
      <div className="grid sm:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((x) => (
          <i key={x} />
        ))}
      </div>
      <div className="grid sm:grid-cols-2 gap-4">
        <i />
        <i />
      </div>
    </div>
  );
}
function Freight() {
  return (
    <svg
      className="freight"
      viewBox="0 0 480 200"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <pattern id="grid" width="32" height="16" patternUnits="userSpaceOnUse">
          <path
            d="M0 8L16 0 32 8 16 16Z"
            stroke="#e5e5e5"
            opacity=".12"
            strokeWidth=".6"
          />
        </pattern>
        <linearGradient id="fade">
          <stop stopColor="#000000" />
          <stop offset=".5" stopColor="#000000" stopOpacity="0" />
          <stop offset="1" stopColor="#000000" />
        </linearGradient>
      </defs>
      <rect width="480" height="200" fill="url(#grid)" />
      <rect width="480" height="200" fill="url(#fade)" />
      <g stroke="#fca311" strokeWidth="1.3" strokeDasharray="4 5">
        <path d="M27 156L115 112 202 156 427 44" />
        <path d="M68 68L140 32 390 157 447 128" />
      </g>
      {[
        [115, 112],
        [427, 44],
        [140, 32],
        [390, 157],
      ].map(([cx, cy]) => (
        <g key={cx}>
          <circle {...{ cx, cy }} r="8" fill="#fca311" opacity=".13" />
          <circle {...{ cx, cy }} r="3" fill="#fca311" />
        </g>
      ))}
      <g transform="translate(246 23)" strokeLinejoin="round">
        {[
          [0, 46],
          [0, 23],
          [0, 0],
        ].map(([x, y], i) => (
          <g
            key={i}
            transform={"translate(" + x + " " + y + ")"}
            stroke={i === 2 ? "#fca311" : "#e5e5e5"}
            strokeWidth="1"
          >
            <path
              d="M-94 46L0 0 94 46 0 92Z"
              fill={i === 2 ? "#fca311" : "#14213d"}
            />
            <path d="M-94 46V59L0 105V92Z" fill="#14213d" />
            <path d="M94 46V59L0 105V92Z" fill="#000000" />
            {Array.from({ length: 12 }, (_, j) => (
              <path
                key={j}
                d={"M" + (-86 + j * 7) + " " + (52 + j * 3.43) + "v6"}
                opacity=".6"
              />
            ))}
            <path d="M11 93l19 -9" strokeWidth="3" />
          </g>
        ))}
        <path d="M-94 46 -1 0 94 46 0 92Z" stroke="#ffffff" opacity=".4" />
        <path
          d="M-38 45L1 26 39 45 0 64Z M-18 35L20 54 M-18 54L20 35"
          stroke="#000000"
          strokeWidth="3"
        />
      </g>
    </svg>
  );
}
export function Import({ run, rev, send, change, busy, notice, replace }) {
  const [files, F] = useState({}),
    [preview, P] = useState(),
    [schema, H] = useState({}),
    [drag, D] = useState(""),
    [issue, I] = useState("");
  const [at, A] = useState(() => new Date().toISOString().slice(0, 16));
  useEffect(() => {
    api("/schema")
      .then(H)
      .catch(() =>
        I("Schema unavailable. Download a template for field names."),
      );
  }, []);
  function choose(s, file) {
    D("");
    I("");
    P(null);
    if (
      file &&
      (!/\.(csv|json)$/i.test(file.name) || !file.size || file.size > 5000000)
    ) {
      I("Choose a nonempty CSV or JSON file up to 5 MB.");
      file = null;
    }
    F((v) => ({ ...v, [s]: file }));
  }
  function form() {
    const f = new FormData();
    for (const [s] of inputs) f.append(s, files[s]);
    f.append("as_of", at + "Z");
    return f;
  }
  const count = Object.values(files).filter(Boolean).length;
  return (
    <MotionConfig reducedMotion="user">
      <div className="intake">
        {!replace && (
          <div className="hero">
            <div>
              <div className="eyebrow">
                <span />
                Shipment reconciliation
              </div>
              <h1>
                Import your data<span>.</span>
              </h1>
              <p>
                Match orders, tracking events and invoices to find delivery
                delays and billing discrepancies.
              </p>
            </div>
            <Freight />
          </div>
        )}
        {replace && (
          <p>
            Replace this tab’s dataset only after validation. Previous records,
            reports and chat will be cleared when a new batch commits.
          </p>
        )}
        <div className="lineup">
          <h2>
            Source files <span className="counter">{count} / 3</span>
          </h2>
          <a href={base + "/samples"} className="link row">
            <Download size={15} />
            Sample files
          </a>
        </div>
        <div className="sources">
          {inputs.map(([s, title, sub, Icon], i) => (
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.24, delay: i * 0.045 }}
              className={
                "source " +
                (drag === s ? "drag " : "") +
                (files[s] ? "picked" : "")
              }
              key={s}
              onDragOver={(e) => {
                e.preventDefault();
                D(s);
              }}
              onDragLeave={() => D("")}
              onDrop={(e) => {
                e.preventDefault();
                choose(s, e.dataTransfer.files[0]);
              }}
            >
              <div className="lineup">
                <div className="glyph">
                  <Icon size={23} strokeWidth={1.7} />
                </div>
                <span className="index">0{i + 1}</span>
              </div>
              <h3>{title}</h3>
              <small>{sub}</small>
              <label className="target">
                <input
                  aria-label={s}
                  type="file"
                  accept=".csv,.json"
                  className="sr-only"
                  onChange={(e) => {
                    choose(s, e.target.files[0]);
                    e.target.value = "";
                  }}
                />
                {files[s] ? (
                  <>
                    <FileCheck2 />
                    <strong>{files[s].name}</strong>
                    <small>
                      {(files[s].size / 1024).toFixed(1)} KB · Replace file
                    </small>
                  </>
                ) : (
                  <>
                    <CloudUpload size={25} />
                    <strong>
                      Drop file or <em>browse</em>
                    </strong>
                    <small>CSV or JSON · Up to 5 MB</small>
                  </>
                )}
              </label>
              <div className="lineup">
                <details>
                  <summary>
                    File structure <ChevronDown size={13} />
                  </summary>
                  <p>Required · {schema[s]?.required.join(", ")}</p>
                  <p>Optional · {schema[s]?.optional.join(", ")}</p>
                </details>
                {files[s] ? (
                  <button className="link" onClick={() => choose(s, null)}>
                    Remove
                  </button>
                ) : (
                  <div className="row">
                    {["csv", "json"].map((ext) => (
                      <a
                        key={ext}
                        aria-label={s + " " + ext + " template"}
                        title="Download template"
                        href={base + "/templates/" + s + "." + ext}
                      >
                        {ext.toUpperCase()}
                      </a>
                    ))}
                  </div>
                )}
              </div>
              {preview && (
                <div className="counts">
                  {preview.stats[s].accepted} accepted ·{" "}
                  {preview.stats[s].duplicates} duplicates ·{" "}
                  {preview.stats[s].rejected} rejected
                </div>
              )}
            </motion.section>
          ))}
        </div>
        {issue && <p role="alert">{issue}</p>}
        {preview && (
          <section className="review">
            <h2>
              <Check />
              Validation complete
            </h2>
            {preview.errors.length ? (
              <>
                <p>
                  Rows with errors will go to quarantine. Review the first
                  issues below.
                </p>
                {preview.errors.map((e, i) => (
                  <small key={i}>{e}</small>
                ))}
              </>
            ) : (
              <p>All three sources passed validation.</p>
            )}
          </section>
        )}
        <div className="controls">
          <label>
            <CalendarClock size={18} />
            Analysis cutoff <span>UTC</span>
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
            disabled={!!busy || count !== 3 || !at}
            onClick={() =>
              preview
                ? change("/import?confirm=true", form(), true)
                : run("Uploading files", async (signal) =>
                    P(await send("/import?" + rev, form(), signal)),
                  )
            }
          >
            {busy ||
              (!preview
                ? "Validate files"
                : preview.same
                  ? "Keep current report"
                  : replace
                    ? "Confirm replacement & analyze"
                    : "Generate report")}
            <ArrowRight size={17} />
          </button>
        </div>
        {notice}
        <footer>
          <span>
            Use synthetic records only. Your workspace is scoped to this tab.
          </span>
          <span>SwiftShip Logistics</span>
        </footer>
      </div>
    </MotionConfig>
  );
}

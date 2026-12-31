import Freight from "./Freight";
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
import { api, base } from "../lib/api";
const inputs = [
  ["erp", "ERP orders", "Promises, rates and customer tiers", Package],
  ["tracking", "Carrier tracking", "Shipment events and timestamps", Route],
  ["billing", "Billing ledger", "Invoices, credits and refunds", ReceiptText],
];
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
        <div className="hero">
          <div>
            <div className="eyebrow">
              <span />
              Workspace / Import
            </div>
            <h1>{replace ? "Start a new scan" : "Import your data"}</h1>
            <p>
              Reconcile delivery promises, tracking scans and freight charges in
              one report.
            </p>
            {!replace && (
              <button
                className="sample-button"
                disabled={!!busy}
                title="Analyze the included dirty dataset without uploading files"
                onClick={() => change("/sample", {}, true)}
              >
                View demo <ArrowRight size={16} />
              </button>
            )}
          </div>
          <Freight />
        </div>
        {replace && (
          <p>
            Replace this tab’s dataset only after validation. Your current
            report stays available until you confirm a new batch. Save a PDF
            first if you need a copy.
          </p>
        )}
        <div className="manifest">
          <div className="fileList">
            <div className="lineup">
              <h2>
                Source files <span className="counter">{count} / 3</span>
              </h2>
              <a href={base + "/samples"} className="link row">
                <Download size={15} />
                Sample files
              </a>
            </div>
            <small className="instructions">
              Drop files onto their rows or select them from your device.
            </small>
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
                  <div className="glyph">
                    <Icon size={23} strokeWidth={1.7} />
                  </div>
                  <div className="desc">
                    <h3>{title}</h3>
                    <small>{sub}</small>
                  </div>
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
                        <strong>Choose file</strong>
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
          </div>
          <div className="controls">
            <div className="lineup">
              <h2>Report setup</h2>
              <span className="counter">
                {preview ? "Validated" : count === 3 ? "Ready" : "Draft"}
              </span>
            </div>
            <div className="steps">
              {inputs.map(([s, title], i) => (
                <div key={s} className={files[s] ? "done" : ""}>
                  <span>{files[s] ? <Check size={13} /> : i + 1}</span>
                  {title}
                  <small>{files[s] ? "Attached" : "Waiting"}</small>
                </div>
              ))}
            </div>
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
            <small className="hint">
              Only records up to this time are included in the analysis.
            </small>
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
              {!preview
                ? "Validate files"
                : preview.same
                  ? "Keep current report"
                  : replace
                    ? "Confirm replacement & analyze"
                    : "Generate report"}
              <ArrowRight size={17} />
            </button>
          </div>
        </div>
        {notice}
        <footer>
          <span>
            Use synthetic records only. Your workspace is scoped to this tab.
          </span>
          <span>CSV or JSON · 5 MB per file</span>
        </footer>
      </div>
    </MotionConfig>
  );
}

import React, { useEffect, useState, useRef } from "react";
import { Check, LoaderCircle } from "lucide-react";
import Freight from "./Freight";
import { Mark } from "./Brand";
const stages = [
  ["Collecting records", "Reading orders, tracking events and invoices."],
  ["Validating inputs", "Checking fields and separating conflicting IDs."],
  ["Matching shipments", "Connecting scans and invoices to their ERP orders."],
  ["Checking exposure", "Applying contract terms and verifying the totals."],
  ["Preparing your report", "Saving the results and checking the PDF."],
];
const events = {
  "Reading source files": 0,
  "Validating fields and duplicate IDs": 1,
  "Staging validated records": 1,
  "Matching shipments and invoices": 2,
  "Checking ledger totals": 3,
  "Generating report and PDF": 4,
  "Verifying saved report": 4,
};
export function Verification({ event, preview, finish }) {
  const ref = useRef(null);
  const rows = preview ? stages.slice(0, 2) : stages;
  const [shown, set] = useState(0);
  const done = event === "ready";
  const target = done ? rows.length : (events[event] ?? 0);
  const leaving = shown === rows.length;
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  useEffect(() => {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!leaving && shown >= target) return;
    const timer = setTimeout(
      () => (leaving ? finish() : set(reduce ? target : shown + 1)),
      reduce ? 10 : leaving ? 540 : preview ? 170 : 300,
    );
    return () => clearTimeout(timer);
  }, [shown, target, leaving, preview, finish]);
  return (
    <dialog
      className={"verification" + (leaving ? " departing" : "")}
      ref={ref}
      onCancel={(e) => e.preventDefault()}
      aria-labelledby="verify-title"
    >
      <div className="verify-content">
        <div className="brand">
          <Mark />
          SwiftShip
        </div>
        <div className="verify-art">
          <Freight loading />
        </div>
        <div className="stage-copy">
          <div className="kicker">
            {leaving
              ? "Verified"
              : "Step " + (shown + 1) + " of " + rows.length}
          </div>
          <h1 id="verify-title" aria-live="polite">
            {leaving
              ? preview
                ? "Validation complete"
                : "Report ready"
              : rows[shown][0]}
          </h1>
          <p>
            {leaving
              ? preview
                ? "Review your files before generating a report."
                : "Opening your dashboard…"
              : rows[shown][1]}
          </p>
        </div>
        <ol>
          {rows.map(([title], i) => (
            <li
              key={title}
              className={i < shown ? "passed" : i === shown ? "active" : ""}
              aria-current={i === shown ? "step" : undefined}
            >
              <span>
                {i < shown ? (
                  <Check size={17} />
                ) : i === shown ? (
                  <LoaderCircle size={18} />
                ) : (
                  i + 1
                )}
              </span>
              {title}
            </li>
          ))}
        </ol>
      </div>
    </dialog>
  );
}

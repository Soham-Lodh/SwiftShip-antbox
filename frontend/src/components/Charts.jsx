import React, { useState } from "react";
import { usd } from "../lib/api";
const colors = {
  "Billing overcharge": "#f24d5c",
  "SLA breach": "#99cfa4",
  "Orphan or conflict": "#fff",
  "Stalled shipment": "#99cfa477",
};
export function Charts({ r, filter }) {
  const [focus, select] = useState("");
  const max = Math.max(1, ...r.carriers.map((x) => Number(x.value)));
  const total = Number(r.total);
  const hovered = r.types.find((x) => x.name === focus);
  let offset = 0;
  return (
    <div className="risk-plots">
      <section>
        <h2>Exposure by carrier</h2>
        <small>Select a carrier to filter the report</small>
        <div className="carrier-list">
          {r.carriers.length === 0 && <p>No matching exceptions</p>}
          {r.carriers.map((x) => (
            <button key={x.name} onClick={() => filter("carrier", x.name)}>
              <span>{x.name}</span>
              <b>{usd(x.value)}</b>
              <i>
                <span style={{ width: (100 * Number(x.value)) / max + "%" }} />
              </i>
            </button>
          ))}
        </div>
      </section>
      <section>
        <h2>Risk composition</h2>
        <small>Select an exception type to investigate</small>
        <div className="composition">
          <div className="donut">
            <svg viewBox="0 0 120 120" aria-hidden="true">
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="var(--line)"
                strokeWidth="14"
              />
              {r.types.map((x) => {
                const pct = total ? (100 * Number(x.value)) / total : 0;
                const start = offset;
                offset += pct;
                if (!pct) return null;
                const length = pct === 100 ? 100 : Math.max(pct * 0.8, pct - 1);
                return (
                  <circle
                    key={x.name}
                    fill="none"
                    cx="60"
                    cy="60"
                    r="50"
                    pathLength="100"
                    strokeWidth={focus === x.name ? 17 : 14}
                    transform="rotate(-90 60 60)"
                    stroke={colors[x.name]}
                    strokeDasharray={length + " " + (100 - length)}
                    strokeDashoffset={-start}
                    onPointerEnter={() => select(x.name)}
                    onPointerLeave={() => select("")}
                    onClick={() => filter("kind", x.name)}
                  />
                );
              })}
            </svg>
            <div>
              {hovered && total
                ? ((100 * Number(hovered.value)) / total).toFixed(1) + "%"
                : r.unpriced}
              <small>{hovered && total ? "of exposure" : "unpriced"}</small>
            </div>
          </div>
          <div>
            {r.types.map((x) => (
              <button
                className="legend-row"
                key={x.name}
                onPointerEnter={() => select(x.name)}
                onPointerLeave={() => select("")}
                onFocus={() => select(x.name)}
                onBlur={() => select("")}
                onClick={() => filter("kind", x.name)}
              >
                <i style={{ background: colors[x.name] }} />
                {x.name} ({x.count})<b>{usd(x.value)}</b>
              </button>
            ))}
            {!r.types.length && <small>No matching exceptions</small>}
          </div>
        </div>
      </section>
    </div>
  );
}

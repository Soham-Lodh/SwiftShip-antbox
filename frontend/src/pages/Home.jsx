import React, { useState, useEffect } from "react";

import {
  ArrowUpRight,
  ArrowDown,
  FileStack,
  Route,
  ReceiptText,
  Menu,
  X,
  Plus,
  Pause,
  Play,
  ScanLine,
  ClipboardCheck,
  ChartNoAxesCombined,
} from "lucide-react";
import { Brand, Footer } from "../components/Brand";
const links = [
  ["checks", "What we check"],
  ["process", "How it works"],
  ["faq", "FAQ"],
];
const checks = [
  [
    FileStack,
    "Order records",
    "Compare customer tiers, promised delivery times and contracted rates against each order.",
  ],
  [
    Route,
    "Delivery scans",
    "Rebuild the journey from carrier events and flag late deliveries or gaps over 48 hours.",
  ],
  [
    ReceiptText,
    "Freight invoices",
    "Find duplicate charges, missing order references and invoices above the agreed rate.",
  ],
];
const steps = [
  [
    ScanLine,
    "Bring three files",
    "Add your ERP orders, tracking events and billing ledger in CSV or JSON. You can also view the demo with all three sample files.",
  ],
  [
    ClipboardCheck,
    "Verify the matches",
    "Review the validation summary. SwiftShip sets unreadable rows aside with a reason so you can correct and replay them.",
  ],
  [
    ChartNoAxesCombined,
    "Act on the findings",
    "See the highest-value fixes, inspect the original records and export a PDF. Copy a dispute draft or open it in Gmail for review.",
  ],
];
const questions = [
  [
    "What files do I need?",
    "One file each for orders, tracking and billing. Use CSV or JSON up to 5 MB per file. The scan page includes templates and sample files.",
  ],
  [
    "How is the amount at risk calculated?",
    "SwiftShip compares invoices with contract rates, checks linked credits and applies delivery penalties by tier. Each case shows the calculation. Unpriced cases stay separate from the dollar total.",
  ],
  [
    "Can I try it without company data?",
    "Yes. Select View demo to open a separate workspace and analyze the included dirty dataset without uploading files. Use synthetic records only.",
  ],
  [
    "Does SwiftShip send emails automatically?",
    "No. You can edit and copy drafts or open a prefilled Gmail message. You choose the recipient and send it yourself.",
  ],
];
function Start() {
  return (
    <a className="scan-link" href="/scan/">
      Start scan
      <ArrowUpRight size={18} />
    </a>
  );
}
export default function Home() {
  const [menu, show] = useState(false),
    [paused, pause] = useState(false);
  useEffect(() => {
    if (location.hash)
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }, []);
  return (
    <div
      className="landing"
      onKeyDown={(e) => {
        if (e.key === "Escape") show(false);
      }}
    >
      <header className="homebar">
        <div className="frame">
          <Brand />
          <nav aria-label="Main" className={menu ? "expanded" : ""} id="menu">
            {links.map(([id, text]) => (
              <a href={"#" + id} key={id} onClick={() => show(false)}>
                {text}
              </a>
            ))}
          </nav>
          <Start />
          <button
            className="menu-toggle"
            aria-label="Toggle navigation"
            aria-controls="menu"
            aria-expanded={menu}
            onClick={() => show(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main>
        <div className={"panorama" + (paused ? " paused" : "")}>
          <img
            fetchPriority="high"
            className="highway"
            width="1944"
            height="809"
            src="/highway.webp"
            alt="SwiftShip freight truck crossing a mountain pass at dusk"
          />
          <div className="rain" aria-hidden="true" />
          <div className="frame pitch">
            <div className="kicker">Freight reconciliation</div>
            <h1>
              Freight audits,
              <br />
              <em>made clear.</em>
            </h1>
            <p>
              Match orders, tracking and invoices to uncover overcharges and
              late deliveries. See what’s at risk and what to fix first.
            </p>
            <div className="cta">
              <Start />
              <a href="/scan/?demo=1" target="_blank" rel="noopener noreferrer">
                View demo <ArrowUpRight size={17} />
              </a>
              <a href="#process">
                How it works <ArrowDown size={17} />
              </a>
            </div>
          </div>
          <button
            className="motion-toggle"
            onClick={() => pause(!paused)}
            aria-label={paused ? "Play motion" : "Pause motion"}
          >
            {paused ? <Play size={15} /> : <Pause size={15} />}
          </button>
        </div>
        <div className="frame">
          <section id="checks" className="checks">
            <div className="kicker">What we check</div>
            <div className="check-grid">
              {checks.map(([Icon, label, copy]) => (
                <article key={label}>
                  <Icon size={29} strokeWidth={1.6} />
                  <h2>{label}</h2>
                  <p>{copy}</p>
                </article>
              ))}
            </div>
          </section>
          <section id="process" className="process">
            <div>
              <div className="kicker">How it works</div>
              <h2>
                From raw files
                <br />
                to a clear plan.
              </h2>
              <Start />
            </div>
            <ol>
              {steps.map(([Icon, label, copy], i) => (
                <li key={label}>
                  <span>0{i + 1}</span>
                  <div>
                    <h3>{label}</h3>
                    <p>{copy}</p>
                  </div>
                  <Icon aria-hidden size={25} />
                </li>
              ))}
            </ol>
          </section>
          <section id="faq" className="process">
            <div>
              <div className="kicker">FAQ</div>
              <h2>Before you scan</h2>
            </div>
            <div>
              {questions.map(([q, a]) => (
                <details key={q}>
                  <summary>
                    {q}
                    <Plus size={20} />
                  </summary>
                  <p>{a}</p>
                </details>
              ))}
            </div>
          </section>
        </div>
      </main>
      <Footer />
    </div>
  );
}

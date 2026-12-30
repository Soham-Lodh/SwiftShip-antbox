import React, { useMemo, useRef, useState } from "react";
import { Search, X, MessageCircle, Paperclip } from "lucide-react";
import { searchCases } from "../lib/search";
import { Draft } from "./Draft";
import { usd } from "../lib/api";

export function Correspondence({ cases, open, explain }) {
  const [expanded, expand] = useState(false),
    [query, update] = useState(""),
    [id, choose] = useState("");
  const field = useRef(),
    trigger = useRef();
  const matches = useMemo(() => searchCases(cases, query), [query, cases]);
  const selected = matches.find((x) => x.id === id) || matches[0];
  function clear() {
    update("");
    choose("");
    field.current.focus();
  }
  function toggle() {
    if (expanded) {
      update("");
      expand(false);
      trigger.current.focus();
    } else {
      expand(true);
      requestAnimationFrame(() => field.current.focus());
    }
  }
  return (
    <section className="draft-picker">
      <div className="lineup flex-wrap">
        <h2>Correspondence</h2>
        <div className={"draft-search " + (expanded ? "expanded" : "")}>
          <button
            ref={trigger}
            aria-label={expanded ? "Close search" : "Search drafts"}
            aria-expanded={expanded}
            aria-controls="draft-query"
            onClick={toggle}
          >
            {expanded ? <X size={18} /> : <Search size={18} />}
          </button>
          <input
            ref={field}
            id="draft-query"
            type="search"
            aria-label="Search correspondence"
            value={query}
            placeholder="Order, invoice, carrier, amount…"
            tabIndex={expanded ? 0 : -1}
            onChange={(e) => {
              update(e.target.value);
              choose("");
            }}
            onKeyDown={(e) => {
              if (e.key === "Escape") toggle();
            }}
          />
        </div>
      </div>
      <small aria-live="polite">
        {matches.length} of {cases.length} drafts · Current report filters apply
      </small>
      {selected ? (
        <>
          <label>
            Choose a case
            <select
              aria-label="Choose a case"
              value={selected.id}
              onChange={(e) => choose(e.target.value)}
            >
              {matches.map((x, i) => (
                <option key={x.id} value={x.id}>
                  {i + 1}. {x.order} · {x.type} · {usd(x.impact)} · {x.reason}
                </option>
              ))}
            </select>
          </label>
          <div className="row">
            <button className="primary" onClick={() => explain(selected)}>
              <MessageCircle size={16} />
              Explain with copilot
            </button>
            <button className="row" onClick={() => open(selected)}>
              <Paperclip size={15} />
              View evidence
            </button>
            <small>
              {selected.carrier} · {selected.tier} ·{" "}
              {selected.financial_status === "Fully credited"
                ? selected.financial_status
                : selected.state}
            </small>
          </div>
          <Draft key={selected.id} item={selected} />
        </>
      ) : (
        <div className="row">
          <p>
            {query
              ? "No search results found. Try another order ID, invoice or carrier."
              : "No drafts match the current filters."}
          </p>
          {query && <button onClick={clear}>Clear search</button>}
        </div>
      )}
    </section>
  );
}

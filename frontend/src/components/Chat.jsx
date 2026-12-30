import React, { useState, useRef, useEffect } from "react";
import {
  AssistantRuntimeProvider,
  useExternalStoreRuntime,
  ThreadPrimitive,
  ComposerPrimitive,
  MessagePrimitive,
  useAuiState,
} from "@assistant-ui/react";
import {
  ArrowUp,
  Square,
  ArrowUpRight,
  Copy,
  Check,
  ChevronDown,
  Minus,
  MessagesSquare,
  FileText,
  RotateCcw,
} from "lucide-react";
import { api } from "../lib/api";
import { Mark } from "./Intake";
function restore(dataset) {
  try {
    const saved = JSON.parse(sessionStorage.thread || "null");
    return saved?.workspace === sessionStorage.swift &&
      saved?.dataset === dataset
      ? saved.turns
      : [];
  } catch {
    return [];
  }
}
function Bubble({ turns, go, open, revision, close }) {
  const m = useAuiState((s) => s.message);
  const turn = turns.find((x) => x.id === m.id);
  const [copied, set] = useState(false);
  return (
    <div className={"bubble " + m.role}>
      {turn && (
        <small className="attribution">
          <Mark />
          SwiftShip · {turn.mode}{" "}
          {turn.revision > 0 ? " / r" + turn.revision : ""}
        </small>
      )}
      <div>
        <MessagePrimitive.Parts />
      </div>
      {turn && (
        <div className="footnotes">
          {turn.revision === revision && revision > 0 ? (
            <details>
              <summary>
                <FileText size={14} />
                {1 + turn.cases.length}{" "}
                {turn.cases.length ? "sources" : "source"}
                <ChevronDown size={14} />
              </summary>
              <button onClick={() => go(turn.source || "Reports")}>
                {turn.source || "Reports"} <ArrowUpRight size={14} />
              </button>
              {turn.cases.map((x) => (
                <button
                  key={x.id}
                  onClick={() => {
                    close();
                    open(x);
                  }}
                >
                  {x.order} · {x.type}
                  <ArrowUpRight size={14} />
                </button>
              ))}
            </details>
          ) : turn.revision > 0 ? (
            <small>Earlier report revision</small>
          ) : null}
          <button
            className="icon"
            aria-label="Copy response"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(turn.answer);
                set(true);
                setTimeout(() => set(false), 1800);
              } catch {
                set(false);
              }
            }}
          >
            {copied ? <Check size={15} /> : <Copy size={15} />}
          </button>
        </div>
      )}
    </div>
  );
}
export default function Chat({
  rev,
  go,
  open,
  dataset,
  panel,
  close,
  explanations,
  queue,
}) {
  const [turns, set] = useState(() => restore(dataset)),
    [pending, P] = useState(""),
    [error, E] = useState(""),
    [last, L] = useState(""),
    ctrl = useRef(),
    input = useRef();
  const revision = Number(rev.split("=")[1]) || 0;
  useEffect(() => () => ctrl.current?.abort(), []);
  useEffect(() => {
    if (panel) input.current?.focus({ preventScroll: true });
  }, [panel]);
  useEffect(() => {
    if (!explanations.length || pending || ctrl.current) return;
    const next = explanations[0];
    queue((list) => list.filter((entry) => entry !== next));
    if (next.rev !== rev) {
      E("Report changed. Select the case again.");
      return;
    }
    ask(
      "Explain " +
        next.item.type.toLowerCase() +
        " for " +
        next.item.order +
        " and what to do next.",
      next.item,
    );
  }, [explanations, pending, rev]);
  async function ask(question, item) {
    if (!question || ctrl.current) return;
    const c = new AbortController();
    ctrl.current = c;
    P(question);
    L({ question, item });
    E("");
    try {
      const history = turns
        .filter((t) => t.revision === revision)
        .slice(-6)
        .map((t) => ({
          question: t.question,
          answer: t.answer.slice(0, 2000),
        }));
      let result;
      if (item) {
        const note = await api(
          "/diagnosis/" + item.id + "?" + rev,
          {},
          c.signal,
        );
        result = {
          answer: note.text,
          mode: note.mode,
          revision,
          cases: [item],
          source: "Reports",
        };
      } else if (revision)
        result = await api("/chat?" + rev, { question, history }, c.signal);
      else {
        const general =
          /^(?:hi|hello|hey|who are you|what are you|what can you do|help|introduce yourself|what is|what are|define|meaning|explain)\b/i.test(
            question.trim(),
          );
        if (general) {
          try {
            if (!sessionStorage.swift)
              sessionStorage.swift = (await api("/workspaces", {})).workspace;
            result = await api(
              "/chat?revision=0",
              { question, history: [] },
              c.signal,
            );
          } catch {
            result = null;
          }
        }
        if (!result)
          result = {
            answer:
              /^(?:hi|hello|hey|who are you|what are you|what can you do|help|introduce yourself)\b/i.test(
                question.trim(),
              )
                ? "I’m SwiftShip’s operations assistant. I can explain SwiftShip terms and requirements, and after you upload ERP, tracking and billing exports I can summarize your report and show the records behind it."
                : "I’m SwiftShip’s operations assistant. Add ERP orders, tracking and billing exports, then validate and generate your report. I can explain SwiftShip terms and findings and show you the records behind them.",
            revision: 0,
            mode: general ? "Guide" : "Import help",
            cases: [],
            source: "Guide",
          };
      }
      if (c.signal.aborted) return;
      const next = [...turns, { ...result, id: crypto.randomUUID(), question }];
      set(next);
      try {
        if (revision)
          sessionStorage.thread = JSON.stringify({
            workspace: sessionStorage.swift,
            dataset,
            turns: next,
          });
      } catch {
        E("Storage full. New replies will last until refresh.");
      }
    } catch (e) {
      E(c.signal.aborted ? "Response stopped." : e.message);
    } finally {
      P("");
      ctrl.current = null;
    }
  }
  const messages = turns.flatMap((t) => [
    { id: "q" + t.id, role: "user", content: t.question },
    { id: t.id, role: "assistant", content: t.answer },
  ]);
  if (pending) messages.push({ id: "pending", role: "user", content: pending });
  const runtime = useExternalStoreRuntime({
    messages,
    isRunning: !!pending,
    convertMessage: (m) => m,
    onNew: async (m) => ask(m.content[0].text.trim()),
    onCancel: async () => ctrl.current?.abort(),
  });
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <ThreadPrimitive.Root className="thread">
        <div className="threadTitle">
          <Mark />
          <div>
            <b>SwiftShip assistant</b>
            <small>
              {revision
                ? "Current report · Revision " + revision
                : "Import help"}
            </small>
          </div>
          <button
            aria-label="Hide conversation"
            className="icon"
            onClick={close}
          >
            <Minus size={19} />
          </button>
        </div>
        <ThreadPrimitive.Viewport className="viewport">
          <ThreadPrimitive.Empty>
            <div className="welcome">
              <MessagesSquare size={32} />
              <h2>
                {revision ? "What should we check?" : "Start with your exports"}
              </h2>
              <p>
                {revision
                  ? "Ask about your latest report or enter an order ID to trace a shipment."
                  : "Upload three files to unlock shipment analysis. I can help you get started."}
              </p>
              {(revision
                ? [
                    "What is SLA?",
                    "What is the final analysis?",
                    "What do the orphan records say?",
                    "What should I do next?",
                  ]
                : ["Who are you?", "How do I start?"]
              ).map((q) => (
                <button key={q} onClick={() => ask(q)}>
                  {q}
                  <ArrowUpRight size={15} />
                </button>
              ))}
            </div>
          </ThreadPrimitive.Empty>
          <ThreadPrimitive.Messages
            components={{
              Message: () => (
                <Bubble {...{ turns, go, open, revision, close }} />
              ),
            }}
          />
          {pending && (
            <div role="status" className="thinking">
              Checking report evidence…
            </div>
          )}
          {error && (
            <div role="alert">
              {error}
              {last && (
                <button
                  className="row"
                  onClick={() => ask(last.question, last.item)}
                >
                  <RotateCcw size={14} />
                  Retry
                </button>
              )}
            </div>
          )}
          <ThreadPrimitive.ScrollToBottom
            className="jump"
            aria-label="Latest response"
          >
            <ChevronDown size={16} />
          </ThreadPrimitive.ScrollToBottom>
        </ThreadPrimitive.Viewport>
        <ComposerPrimitive.Root className="composer">
          <ComposerPrimitive.Input
            ref={input}
            aria-label="Question"
            maxLength={600}
            placeholder="Ask SwiftShip…"
          />
          {pending ? (
            <ComposerPrimitive.Cancel aria-label="Cancel">
              <Square size={16} />
            </ComposerPrimitive.Cancel>
          ) : (
            <ComposerPrimitive.Send className="primary" aria-label="Send">
              <ArrowUp size={20} />
            </ComposerPrimitive.Send>
          )}
        </ComposerPrimitive.Root>
        <small className="text-center mt-2">
          Tab history · Selected evidence may go to Gemini
        </small>
      </ThreadPrimitive.Root>
    </AssistantRuntimeProvider>
  );
}

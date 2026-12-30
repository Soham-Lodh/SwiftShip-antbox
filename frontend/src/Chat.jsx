import React, { useState, useRef, useEffect } from "react";
import {
  AssistantRuntimeProvider,
  useExternalStoreRuntime,
  ThreadPrimitive,
  ComposerPrimitive,
  MessagePrimitive,
  useAuiState,
} from "@assistant-ui/react";
import { ArrowUp, Square, Sparkles } from "lucide-react";
import { api } from "./api";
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
function Bubble({ turns, go, open, rev }) {
  const m = useAuiState((s) => s.message);
  const turn = turns.find((x) => x.id === m.id);
  return (
    <div className={"bubble " + m.role}>
      <div>
        <MessagePrimitive.Parts />
      </div>
      {turn && (
        <div className="row mt-3">
          <small>
            {turn.mode} · r{turn.revision}
          </small>
          <button className="link" onClick={() => go("Reports")}>
            Report
          </button>
          {turn.revision === Number(rev.split("=")[1]) &&
            turn.cases.map((x) => (
              <button key={x.id} className="link" onClick={() => open(x)}>
                {x.order} · {x.type}
              </button>
            ))}
        </div>
      )}
    </div>
  );
}
export default function Chat({ rev, go, open, dataset }) {
  const [turns, set] = useState(() => restore(dataset)),
    [pending, P] = useState(""),
    [error, E] = useState(""),
    ctrl = useRef();
  useEffect(() => () => ctrl.current?.abort(), []);
  async function ask(question) {
    if (!question || ctrl.current) return;
    const c = new AbortController();
    ctrl.current = c;
    P(question);
    E("");
    try {
      const history = turns
        .filter((t) => t.revision === Number(rev.split("=")[1]))
        .slice(-6)
        .map((t) => ({
          question: t.question,
          answer: t.answer.slice(0, 2000),
        }));
      const result = await api("/chat?" + rev, { question, history }, c.signal);
      if (c.signal.aborted) return;
      const next = [...turns, { ...result, id: crypto.randomUUID(), question }];
      set(next);
      try {
        sessionStorage.thread = JSON.stringify({
          workspace: sessionStorage.swift,
          rev,
          dataset,
          turns: next,
        });
      } catch {
        E("Tab storage full. New answers will last until refresh.");
      }
    } catch (e) {
      if (!c.signal.aborted) E(e.message);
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
        <ThreadPrimitive.Viewport className="viewport">
          <ThreadPrimitive.Empty>
            <div className="welcome">
              <Sparkles />
              <h2>Ask about your shipments</h2>
              <p>Explore the current report or enter an exact order ID.</p>
              <div className="row justify-center mt-5">
                {[
                  "Total at risk",
                  "Top fixes",
                  "Compare carriers",
                  "Data quality",
                ].map((q) => (
                  <button key={q} onClick={() => ask(q)}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </ThreadPrimitive.Empty>
          <ThreadPrimitive.Messages
            components={{
              Message: () => <Bubble {...{ turns, go, open, rev }} />,
            }}
          />
          {pending && (
            <div role="status" className="thinking">
              Checking report evidence…
            </div>
          )}
          {error && <p role="alert">{error}</p>}
        </ThreadPrimitive.Viewport>
        <ComposerPrimitive.Root className="composer">
          <ComposerPrimitive.Input
            aria-label="Question"
            maxLength={600}
            placeholder="Ask a follow-up or look up an order…"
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
          All records in this report · Selected evidence and recent turns may be
          sent to Gemini.
        </small>
      </ThreadPrimitive.Root>
    </AssistantRuntimeProvider>
  );
}

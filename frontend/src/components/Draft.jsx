import React, { useState, useRef, useEffect } from "react";
import { Copy, ExternalLink, X, Mail } from "lucide-react";
import { gmailCompose, splitDraft } from "../lib/gmail.js";
export function Draft({ item }) {
  const original = splitDraft(item.email);
  const [subject, S] = useState(original.subject),
    [body, B] = useState(original.body),
    [editing, edit] = useState(false);
  const [feedback, setFeedback] = useState("");
  const protectedText = subject + "\n" + body;
  const grounded =
    protectedText.includes(item.order) &&
    (item.type !== "Billing overcharge" ||
      (item.invoice &&
        protectedText.includes(item.invoice) &&
        protectedText.includes(String(item.impact))));
  const manual = useRef();
  const audience = {
    "Billing overcharge": "Carrier dispute",
    "SLA breach": "Customer update",
    "Stalled shipment": "Customer update",
    "Orphan or conflict": "Internal verification",
  }[item.type];
  async function copy(label, value) {
    try {
      await navigator.clipboard.writeText(value);
      setFeedback(label + " copied");
    } catch {
      manual.current.hidden = false;
      manual.current.value = value;
      manual.current.focus();
      manual.current.select();
      setFeedback("Clipboard unavailable. Copy the selected text below.");
    }
  }
  return (
    <section className="draft">
      <div className="row">
        <Mail size={17} />
        <b>{audience}</b>
        <small>
          {item.order} · {item.type}
        </small>
        <small role="status">
          {grounded
            ? original.subject === subject && original.body === body
              ? "Database-grounded draft"
              : "Manually edited · protected facts verified"
            : "Verification mismatch · reset before sending"}
        </small>
      </div>
      <div className="draft-subject">
        <div>
          <small>Subject</small>
          {editing ? (
            <input
              aria-label="Draft subject"
              value={subject}
              onChange={(e) => S(e.target.value)}
            />
          ) : (
            <strong>{subject}</strong>
          )}
        </div>
        <button className="link" onClick={() => copy("Subject", subject)}>
          Copy subject
        </button>
      </div>
      {editing ? (
        <textarea
          aria-label="Draft body"
          rows={11}
          value={body}
          onChange={(e) => B(e.target.value)}
        />
      ) : (
        <p className="draft-body">{body}</p>
      )}
      <div className="row mb-3">
        <button onClick={() => edit(!editing)}>
          {editing ? "Preview draft" : "Edit draft"}
        </button>
        {item.type === "Billing overcharge" && item.invoice && (
          <small>Invoice {item.invoice}</small>
        )}
        {(original.subject !== subject || original.body !== body) && (
          <>
            <button
              className="link"
              onClick={() => {
                S(original.subject);
                B(original.body);
              }}
            >
              Reset edits
            </button>
            <small>Local edits reset when switching cases.</small>
          </>
        )}
      </div>
      <div className="row">
        <a
          className={"primary " + (!grounded ? "disabled" : "")}
          target="_blank"
          rel="noopener noreferrer"
          href={gmailCompose(subject, body)}
          onClick={(e) => {
            if (!grounded) {
              e.preventDefault();
              setFeedback("Reset the draft before opening Gmail.");
            }
          }}
        >
          Open in Gmail <ExternalLink size={15} />
        </a>
        <button onClick={() => copy("Body", body)}>Copy body</button>
        <button
          className="row"
          onClick={() => copy("Draft", "Subject: " + subject + "\n\n" + body)}
        >
          <Copy size={15} />
          Copy draft
        </button>
      </div>
      <small className="mt-2">
        Gmail opens with the subject and body filled in. Choose the sending
        account, add recipients and review before sending.
      </small>
      <small aria-live="polite">{feedback}</small>
      <textarea
        ref={manual}
        hidden
        readOnly
        aria-label="Text for manual copy"
        className="w-full"
        rows={6}
      />
    </section>
  );
}
export function DraftDialog({ item, close }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog
      aria-label="Email draft"
      className="draft-dialog m-auto w-[95vw] max-w-2xl"
      ref={ref}
      onCancel={close}
    >
      <button aria-label="Close draft" className="float-right" onClick={close}>
        <X size={17} />
      </button>
      <h2>Email draft</h2>
      <Draft item={item} />
    </dialog>
  );
}

import React, { useState, useRef, useEffect } from "react";
import { Copy, ExternalLink, X, Mail } from "lucide-react";
import { gmailCompose, splitDraft } from "./gmail.js";
export function Draft({ item }) {
  const { subject, body } = splitDraft(item.email);
  const [feedback, setFeedback] = useState("");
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
      </div>
      <div className="draft-subject">
        <div>
          <small>Subject</small>
          <strong>{subject}</strong>
        </div>
        <button className="link" onClick={() => copy("Subject", subject)}>
          Copy subject
        </button>
      </div>
      <p className="draft-body">{body}</p>
      <div className="row">
        <a
          className="primary"
          target="_blank"
          rel="noopener noreferrer"
          href={gmailCompose(subject, body)}
        >
          Open in Gmail <ExternalLink size={15} />
        </a>
        <button onClick={() => copy("Body", body)}>Copy body</button>
        <button className="row" onClick={() => copy("Draft", item.email)}>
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

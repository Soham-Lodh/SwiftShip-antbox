import test from "node:test";
import assert from "node:assert/strict";
import { splitDraft, gmailCompose } from "../src/lib/gmail.js";
test("Gmail compose preserves special characters, subject and paragraph breaks without recipients", () => {
  const { subject, body } = splitDraft(
    "Subject: Invoice #1 & 2 + tax\r\n\r\nHello,\r\n\r\nA&B? ₹500 + 5%\r\nTo: test",
  );
  assert.equal(subject, "Invoice #1 & 2 + tax");
  assert.equal(body, "Hello,\n\nA&B? ₹500 + 5%\nTo: test");
  const url = new URL(gmailCompose(subject, body));
  assert.equal(url.origin, "https://mail.google.com");
  assert.deepEqual(Object.fromEntries(url.searchParams), {
    view: "cm",
    fs: "1",
    su: subject,
    body,
  });
});

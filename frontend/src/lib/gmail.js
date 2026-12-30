export function splitDraft(text) {
  const [first, ...rest] = text.replace(/\r\n?/g, "\n").split("\n");
  return {
    subject: first.replace(/^Subject:\s*/i, ""),
    body: rest.join("\n").trimStart(),
  };
}

export function gmailCompose(subject, body) {
  const query = new URLSearchParams({ view: "cm", fs: "1", su: subject, body });
  return "https://mail.google.com/mail/?" + query.toString();
}

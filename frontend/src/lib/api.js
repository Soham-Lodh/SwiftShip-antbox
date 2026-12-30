export const base = (
  import.meta.env?.VITE_API_BASE_URL || "http://127.0.0.1:8000/api"
).replace(/\/$/, "");

export async function api(path, body, signal, progress) {
  const headers = {};
  if (sessionStorage.swift) headers["X-Workspace"] = sessionStorage.swift;
  const post = body !== undefined;
  if (post && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  if (progress) path += "&stream=true";
  const write =
    post &&
    !path.startsWith("/chat") &&
    !path.startsWith("/diagnosis") &&
    (!path.startsWith("/import") || path.includes("confirm=true"));
  if (write) headers["Idempotency-Key"] = crypto.randomUUID();
  const request = () =>
    fetch(base + path, {
      method: post ? "POST" : "GET",
      headers,
      body,
      signal,
    });
  let r;
  try {
    r = await request();
  } catch (e) {
    if (!write || signal?.aborted) throw e;
    r = await request();
  }
  if (!r.ok) {
    if (r.status === 404 && path.startsWith("/dashboard")) {
      delete sessionStorage.swift;
      delete sessionStorage.thread;
    }
    if (r.status === 413)
      throw Error(
        "The upload exceeds the server limit. Reduce the combined size of your files and try again.",
      );
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Request failed. Check fields or retry.",
    );
  }
  if (progress) {
    let buffer = "";
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    while (true) {
      const { done, value } = await reader.read();
      if (done)
        throw Error(
          "Connection interrupted. Refresh to check your saved report.",
        );
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        const event = JSON.parse(line);
        if (event.error) throw Error(event.error);
        if (event.result) return event.result;
        progress(event.stage);
      }
    }
  }
  return path.startsWith("/report.pdf") ||
    path.startsWith("/failed/") ||
    path.startsWith("/export/")
    ? r.blob()
    : r.json();
}

export const usd = (v) =>
  v == null
    ? "Unpriced"
    : "$" +
      Number(v).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });

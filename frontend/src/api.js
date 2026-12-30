export const base = (
  import.meta.env?.VITE_API_BASE_URL || "http://127.0.0.1:8000/api"
).replace(/\/$/, "");
export async function api(path, body, signal) {
  const headers = {};
  if (localStorage.swift) headers["X-Workspace"] = localStorage.swift;
  const post = body !== undefined;
  if (post && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const r = await fetch(base + path, {
    method: post ? "POST" : "GET",
    headers,
    body,
    signal,
  });
  if (!r.ok) {
    if (r.status === 404 && path.startsWith("/dashboard"))
      delete localStorage.swift;
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Request failed. Check fields or retry.",
    );
  }
  return path.startsWith("/report.pdf") ? r.blob() : r.json();
}
export const usd = (v) =>
  v == null
    ? "Unpriced"
    : "$" +
      Number(v).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });

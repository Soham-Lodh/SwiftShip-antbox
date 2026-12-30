import test from "node:test";
import assert from "node:assert/strict";
import { api, usd } from "../src/lib/api.js";
test("USD preserves cents and unknown exposure", () => {
  assert.equal(usd("9933.73"), "$9,933.73");
  assert.equal(usd(null), "Unpriced");
  assert.equal(usd("0.00"), "$0.00");
});
test("scope and stale data errors", async () => {
  Object.defineProperty(globalThis, "sessionStorage", {
    value: { swift: "isolated" },
  });
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers["X-Workspace"], "isolated");
    return Response.json({ detail: "Stale revision" }, { status: 409 });
  };
  await assert.rejects(api("/dashboard"), /Stale revision/);
});
test("live verification handles fragmented messages and completion", async () => {
  const stream = () =>
    new ReadableStream({
      start(c) {
        for (const x of [
          '{"sta',
          'ge":"Validating"}\n{"stage":"Matching"}\n',
          '{"result":{"revision":1}}\n',
        ])
          c.enqueue(new TextEncoder().encode(x));
        c.close();
      },
    });
  globalThis.fetch = async () => new Response(stream());
  const seen = [];
  const out = await api("/import?revision=0", new FormData(), undefined, (s) =>
    seen.push(s),
  );
  assert.deepEqual(seen, ["Validating", "Matching"]);
  assert.equal(out.revision, 1);
});
test("broken verification streams cannot publish success", async () => {
  globalThis.fetch = async () => new Response('{"stage":"Validating"}\n');
  await assert.rejects(
    api("/import?revision=0", new FormData(), undefined, () => {}),
    /interrupted/,
  );
});
test("a network retry reuses the operation key, separate actions do not", async () => {
  const seen = [];
  globalThis.fetch = async (url, options) => {
    seen.push(options.headers["Idempotency-Key"]);
    if (seen.length === 1) throw new TypeError("network");
    return Response.json({ revision: 2 });
  };
  await api("/simulate?revision=1", {});
  await api("/simulate?revision=2", {});
  assert.ok(seen[0]);
  assert.equal(seen[0], seen[1]);
  assert.notEqual(seen[0], seen[2]);
});
test("a plain-text host rejection explains the combined upload limit", async () => {
  globalThis.fetch = async () =>
    new Response("FUNCTION_PAYLOAD_TOO_LARGE", { status: 413 });
  await assert.rejects(
    api("/import?revision=0", new FormData()),
    /combined size/,
  );
});

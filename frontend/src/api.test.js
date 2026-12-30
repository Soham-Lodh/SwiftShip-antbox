import test from "node:test";
import assert from "node:assert/strict";
import { api, usd } from "./api.js";
test("USD preserves cents and unknown exposure", () => {
  assert.equal(usd("9933.73"), "$9,933.73");
  assert.equal(usd(null), "Unpriced");
  assert.equal(usd("0.00"), "$0.00");
});
test("scope and stale data errors", async () => {
  Object.defineProperty(globalThis, "localStorage", {
    value: { swift: "isolated" },
  });
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers["X-Workspace"], "isolated");
    return Response.json({ detail: "Stale revision" }, { status: 409 });
  };
  await assert.rejects(api("/dashboard"), /Stale revision/);
});

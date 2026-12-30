import test from "node:test";
import assert from "node:assert/strict";
import { searchCases } from "../src/lib/search.js";
test("draft search intersects terms across verified fields", () => {
  const x = {
    invoice: "AC/43",
    order: "SS-1",
    impact: "10.00",
    carrier: "Atlas",
    email: "Subject: delayed delivery",
  };
  const rows = [x, { order: "SS-2" }];
  assert.deepEqual(searchCases(rows, "  atlas  AC/43 delayed 10.00"), [x]);
  assert.deepEqual(searchCases(rows, "SS-2 delayed"), []);
  assert.equal(searchCases(rows, ""), rows);
});

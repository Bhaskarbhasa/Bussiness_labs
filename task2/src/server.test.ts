import test from "node:test";
import assert from "node:assert/strict";
import { latestUnchangedRun } from "./learning.js";
import { mustReview } from "./reviewPolicy.js";

test("edited human reply resets the unchanged run", () => {
  const history = [
    { category: "how-to", unchanged: true },
    { category: "how-to", unchanged: true },
    { category: "how-to", unchanged: false },
  ];
  assert.equal(latestUnchangedRun(history, "how-to"), 0);
});

test("other email categories do not affect a category run", () => {
  const history = [
    { category: "refund", unchanged: false },
    { category: "how-to", unchanged: true },
  ];
  assert.equal(latestUnchangedRun(history, "how-to"), 1);
});

test("twenty consecutive unchanged replies meet the threshold", () => {
  const history = Array.from({ length: 20 }, () => ({ category: "how-to", unchanged: true }));
  assert.equal(latestUnchangedRun(history, "how-to"), 20);
});

test("refund requests require a human even if the model misses the risk", () => {
  assert.equal(mustReview("Please refund the duplicate charge.", false), true);
});

test("knowledge escalations prevent auto-send", () => {
  assert.equal(mustReview("How do I change a theme color?", true), true);
});

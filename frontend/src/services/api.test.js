import assert from "node:assert/strict";
import test from "node:test";

import { streamChat } from "./api.js";

test("streamChat returns response metadata and emits answer tokens", async (context) => {
  const events = [
    'data: {"type":"token","text":"Grounded answer"}\n\n',
    `data: ${JSON.stringify({ type: "metadata", response: { answer: "Grounded answer", sources: [] } })}\n\n`,
    "data: [DONE]\n\n",
  ].join("");
  context.mock.method(globalThis, "fetch", async () => new Response(events, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  }));
  const tokens = [];
  const response = await streamChat("Question", [], (token) => tokens.push(token));
  assert.deepEqual(tokens, ["Grounded answer"]);
  assert.equal(response.answer, "Grounded answer");
});

test("streamChat surfaces API errors", async (context) => {
  context.mock.method(globalThis, "fetch", async () => new Response(
    JSON.stringify({ detail: "Answer generation failed" }),
    { status: 502, headers: { "Content-Type": "application/json" } },
  ));
  await assert.rejects(streamChat("Question", [], () => {}), /Answer generation failed/);
});

test("streamChat surfaces errors received after the stream starts", async (context) => {
  const events = [
    'data: {"type":"error","message":"Answer generation failed"}\n\n',
    "data: [DONE]\n\n",
  ].join("");
  context.mock.method(globalThis, "fetch", async () => new Response(events, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  }));
  await assert.rejects(streamChat("Question", [], () => {}), /Answer generation failed/);
});

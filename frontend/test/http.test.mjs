import assert from "node:assert/strict";
import { once } from "node:events";
import test from "node:test";
import { createApp } from "../server.mjs";

test("HTTP server serves the page and health proxy", {
  skip: process.env.DATAFLOW_HTTP_INTEGRATION !== "1",
}, async (t) => {
  const server = createApp({ fetchImpl: async () => Response.json({ status: "ok" }) });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => new Promise((resolve, reject) => {
    server.close((error) => error ? reject(error) : resolve());
  }));
  const base = `http://127.0.0.1:${server.address().port}`;
  assert.equal((await fetch(base)).status, 200);
  assert.deepEqual(await (await fetch(`${base}/api/health`)).json(), { status: "ok" });
});

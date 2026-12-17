import assert from "node:assert/strict";
import test from "node:test";
import { createHandler } from "../server.mjs";

async function request(handler, url, method = "GET") {
  const response = {
    headers: {},
    status: 0,
    body: "",
    setHeader(name, value) { this.headers[name] = value; },
    writeHead(status, headers = {}) {
      this.status = status;
      Object.assign(this.headers, headers);
      return this;
    },
    end(body = "") { this.body = body.toString(); },
  };
  await handler({ method, url }, response);
  return response;
}

test("serves the status page and proxies a healthy API", async () => {
  const handler = createHandler({
    apiUrl: "http://api.example",
    fetchImpl: async (url) => {
      assert.equal(url.href, "http://api.example/health");
      return Response.json({ status: "ok" });
    },
  });
  const page = await request(handler, "/");
  assert.equal(page.status, 200);
  assert.match(page.body, /Service status/);
  const health = await request(handler, "/api/health");
  assert.equal(health.status, 200);
  assert.deepEqual(JSON.parse(health.body), { status: "ok" });
});

test("returns unavailable when the API fails", async () => {
  const handler = createHandler({
    fetchImpl: async () => { throw new Error("private detail"); },
  });
  const health = await request(handler, "/api/health");
  assert.equal(health.status, 503);
  assert.deepEqual(JSON.parse(health.body), { status: "unavailable" });
});

test("rejects unknown paths and methods", async () => {
  const handler = createHandler();
  assert.equal((await request(handler, "/unknown")).status, 404);
  assert.equal((await request(handler, "/", "POST")).status, 405);
});

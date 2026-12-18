import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

const assets = new Map([
  ["/", ["index.html", "text/html; charset=utf-8"]],
  ["/app.mjs", ["app.mjs", "text/javascript; charset=utf-8"]],
  ["/styles.css", ["styles.css", "text/css; charset=utf-8"]],
]);

const publicDirectory = new URL("./public/", import.meta.url);

export function createHandler({
  apiUrl = process.env.DATAFLOW_API_URL || "http://127.0.0.1:8000",
  fetchImpl = globalThis.fetch,
} = {}) {
  const healthUrl = new URL("/health", apiUrl);

  return async (request, response) => {
    response.setHeader("Cache-Control", "no-store");
    response.setHeader("X-Content-Type-Options", "nosniff");
    response.setHeader("Content-Security-Policy", "default-src 'self'; connect-src 'self'");

    if (request.method !== "GET") {
      response.writeHead(405, { Allow: "GET" }).end();
      return;
    }

    const path = new URL(request.url || "/", "http://localhost").pathname;
    if (path === "/api/health") {
      try {
        const upstream = await fetchImpl(healthUrl, { signal: AbortSignal.timeout(2000) });
        const body = await upstream.json();
        if (!upstream.ok || body.status !== "ok") {
          throw new Error("Unhealthy API");
        }
        response.writeHead(200, { "Content-Type": "application/json" });
        response.end(JSON.stringify({ status: "ok" }));
      } catch {
        response.writeHead(503, { "Content-Type": "application/json" });
        response.end(JSON.stringify({ status: "unavailable" }));
      }
      return;
    }

    const asset = assets.get(path);
    if (!asset) {
      response.writeHead(404).end();
      return;
    }
    try {
      const content = await readFile(new URL(asset[0], publicDirectory));
      response.writeHead(200, { "Content-Type": asset[1] });
      response.end(content);
    } catch {
      response.writeHead(500).end();
    }
  };
}

export function createApp(options) {
  return createServer(createHandler(options));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const port = Number(process.env.PORT || 3000);
  const host = process.env.HOST || "127.0.0.1";
  createApp().listen(port, host, () => {
    process.stdout.write(`DataFlow status page listening on ${host}:${port}\n`);
  });
}

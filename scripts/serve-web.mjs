import { createServer } from "node:http";
import { existsSync } from "node:fs";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";

const PORT = Number(process.env.WEB_PORT || process.env.PORT || 8081);
const HOST = process.env.WEB_HOST || "127.0.0.1";
const DIST_DIR = path.resolve(import.meta.dirname, "..", "web-build");

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".txt": "text/plain; charset=utf-8",
  ".ttf": "font/ttf",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};

if (!existsSync(path.join(DIST_DIR, "index.html"))) {
  console.error(
    `Missing built web bundle at ${DIST_DIR}. Run "npm run build:web" first.`,
  );
  process.exit(1);
}

const server = createServer(async (req, res) => {
  try {
    const reqUrl = new URL(req.url || "/", `http://${HOST}:${PORT}`);
    const decodedPath = decodeURIComponent(reqUrl.pathname);

    // Prevent directory traversal
    const safeRelative = path
      .normalize(decodedPath)
      .replace(/^(\.\.[/\\])+/, "")
      .replace(/^[/\\]+/, "");

    let filePath = path.join(DIST_DIR, safeRelative || "index.html");
    let fileStat = await stat(filePath).catch(() => null);

    if (fileStat?.isDirectory()) {
      filePath = path.join(filePath, "index.html");
      fileStat = await stat(filePath).catch(() => null);
    }

    // SPA fallback for client routes (/auth, /auth/callback, /capture, etc.)
    if (!fileStat || !fileStat.isFile()) {
      filePath = path.join(DIST_DIR, "index.html");
    }

    const ext = path.extname(filePath).toLowerCase();
    const contentType = MIME_TYPES[ext] || "application/octet-stream";
    const data = await readFile(filePath);

    const isNoCache =
      path.basename(filePath) === "index.html" ||
      path.basename(filePath) === "sw.js" ||
      path.basename(filePath) === "manifest.json";

    res.writeHead(200, {
      "Content-Type": contentType,
      "Cache-Control": isNoCache
        ? "no-cache, no-store, must-revalidate"
        : "public, max-age=31536000, immutable",
      "X-Content-Type-Options": "nosniff",
    });
    res.end(data);
  } catch {
    res.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Internal server error");
  }
});

server.listen(PORT, HOST, () => {
  console.log(`SMARTBIO PRO web app available at http://${HOST}:${PORT}`);
});

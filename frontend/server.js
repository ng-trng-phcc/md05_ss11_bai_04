// Minimal HTTP server for the React frontend fixture from md05_ss11_bai_01,
// adapted for md05_ss11_bai_02 path-based routing verification.
// Binds strictly to loopback 127.0.0.1:3000 inside the shared network namespace.
// Nginx routes /api/* to the backend, so this server never receives API requests.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DIST = path.join(path.dirname(fileURLToPath(import.meta.url)), 'dist');
const HOST = '127.0.0.1';
const PORT = 3000;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.json': 'application/json; charset=utf-8',
};

function send(res, status, body, type) {
  res.writeHead(status, {
    'Content-Type': type,
    'Content-Length': Buffer.byteLength(body),
    'X-Upstream-App': 'rikkei-ss11-bai02-frontend',
  });
  res.end(body);
}

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
  console.log(`[frontend] ${req.method} ${req.url} peer=${req.socket.remoteAddress}`);

  // Explicit SPA fallback marker: only non-API paths reach this server.
  if (urlPath === '/frontend-health') {
    send(
      res,
      200,
      JSON.stringify({
        app: 'rikkei-ss11-bai02-frontend',
        status: 'ok',
        listen: `http://${HOST}:${PORT}`,
        path: urlPath,
        peerAddress: req.socket.remoteAddress,
      }),
      'application/json; charset=utf-8'
    );
    return;
  }

  // Serve built static files safely; SPA fallback to index.html for React routes.
  const candidate = path.normalize(path.join(DIST, urlPath));
  const filePath = candidate.startsWith(DIST)
    ? fs.existsSync(candidate) && fs.statSync(candidate).isFile()
      ? candidate
      : path.join(DIST, 'index.html')
    : path.join(DIST, 'index.html');

  if (!fs.existsSync(filePath)) {
    send(res, 500, 'Frontend build missing (dist/index.html not found)\n', 'text/plain; charset=utf-8');
    return;
  }

  let body = fs.readFileSync(filePath);
  if (filePath.endsWith('index.html')) {
    // Genuine per-route HTML marker injected by the frontend upstream so that
    // SPA fallback responses can be verified with plain HTTP clients as well
    // as in a real browser (React still renders the route client-side).
    const marker = `<meta name="frontend-route" content="${urlPath}" />`;
    body = Buffer.from(body.toString('utf8').replace('<head>', `<head>\n    ${marker}`));
  }
  send(res, 200, body, MIME[path.extname(filePath)] || 'application/octet-stream');
});

server.listen(PORT, HOST, () => {
  console.log(`[frontend] Rikkei E-Commerce React fixture listening on http://${HOST}:${PORT}`);
});

// Lightweight educational API Gateway fixture for md05_ss11_bai_02.
// NOT a production API Gateway: no upstream service discovery, auth, rate limiting,
// database or business logic. It exists to verify Nginx path-based routing,
// URI/query preservation, HTTP method/body forwarding and forwarded headers.
// Binds strictly to 127.0.0.1:8080 inside the shared network namespace.
import http from 'node:http';
import crypto from 'node:crypto';

const HOST = '127.0.0.1';
const PORT = 8080;
const SERVICE = 'api-gateway';
const MAX_BODY = 13 * 1024 * 1024;

// Safe allowlist: never echo Authorization, Cookie, tokens or unrelated headers.
const SAFE_HEADERS = ['host', 'x-real-ip', 'x-forwarded-for', 'x-forwarded-proto'];

function safeHeaders(req) {
  const out = {};
  for (const name of SAFE_HEADERS) {
    out[name] = req.headers[name] === undefined ? null : req.headers[name];
  }
  return out;
}

function peerAddress(req) {
  // Immediate TCP transport peer, completely independent of forwarded headers.
  return req.socket.remoteAddress || 'unknown';
}

function send(res, status, payload) {
  const body = JSON.stringify(payload, null, 2) + '\n';
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'X-Upstream-App': 'rikkei-ss11-bai02-backend',
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY) {
        reject(new Error('body too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

async function readBuffer(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY) {
        reject(new Error('body too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

function parseMultipartFile(body, contentType) {
  const match = /boundary=(?:\"([^\"]+)\"|([^;]+))/i.exec(contentType || '');
  if (!match) throw new Error('multipart boundary missing');
  const boundary = match[1] || match[2];
  const boundaryBuffer = Buffer.from(`--${boundary}`);
  const headerSeparator = Buffer.from('\r\n\r\n');
  const nextBoundaryPrefix = Buffer.from(`\r\n--${boundary}`);

  let cursor = 0;
  while (cursor < body.length) {
    const boundaryIndex = body.indexOf(boundaryBuffer, cursor);
    if (boundaryIndex < 0) break;
    const headersStart = boundaryIndex + boundaryBuffer.length + 2;
    const headersEnd = body.indexOf(headerSeparator, headersStart);
    if (headersEnd < 0) break;
    const headers = body.subarray(headersStart, headersEnd).toString('utf8');
    const contentStart = headersEnd + headerSeparator.length;
    const contentEnd = body.indexOf(nextBoundaryPrefix, contentStart);
    if (contentEnd < 0) break;
    if (/name=\"file\"/i.test(headers)) {
      const filenameMatch = /filename=\"([^\"]*)\"/i.exec(headers);
      return {
        filename: filenameMatch?.[1] || 'upload.bin',
        content: body.subarray(contentStart, contentEnd),
      };
    }
    cursor = contentEnd + 2;
  }
  throw new Error('file field not found');
}

const PRODUCTS = [
  { id: 1, sku: 'SKU-1001', name: 'Rikkei DevOps Mug', price: 12.0, description: 'Reusable educational catalog item used to verify JSON routing and gzip compression through the Nginx reverse proxy. The response is intentionally realistic, deterministic, textual, and large enough to cross the configured compression threshold without creating an artificial bulk payload.' },
  { id: 2, sku: 'SKU-1002', name: 'Nginx Reverse Proxy Sticker Pack', price: 5.0, description: 'Synthetic e-commerce data for the Session 11 laboratory. It contains no customer information or secrets and gives the compression verification a stable application/json representation whose decoded bytes can be compared exactly before and after reload.' },
  { id: 3, sku: 'SKU-1003', name: 'Loopback Cable (1 m)', price: 9.5, description: 'A third deterministic product entry retained from the inherited exercise fixture. Together the catalog remains representative rather than enormous, while reliably exceeding gzip_min_length 1024 so HTTP content negotiation can be verified from real response headers and bytes.' },
];

const server = http.createServer(async (req, res) => {
  const rawUrl = req.url || '/';
  const parsed = new URL(rawUrl, `http://${req.headers.host || 'localhost'}`);
  const query = Object.fromEntries(parsed.searchParams.entries());

  console.log(
    `[api-gateway] ${req.method} ${rawUrl} peer=${peerAddress(req)} ` +
      `Host=${req.headers.host || '-'} ` +
      `X-Real-IP=${req.headers['x-real-ip'] || '-'} ` +
      `X-Forwarded-For=${req.headers['x-forwarded-for'] || '-'} ` +
      `X-Forwarded-Proto=${req.headers['x-forwarded-proto'] || '-'}`
  );

  if (parsed.pathname === '/api/health') {
    send(res, 200, {
      service: SERVICE,
      status: 'ok',
      upstream: 'rikkei-ss11-bai02-backend',
      listen: `http://${HOST}:${PORT}`,
      method: req.method,
      path: parsed.pathname,
      query,
      peerAddress: peerAddress(req),
      headers: safeHeaders(req),
    });
    return;
  }

  if (parsed.pathname === '/api/products') {
    const items = query.id
      ? PRODUCTS.filter((p) => String(p.id) === String(query.id))
      : PRODUCTS;
    send(res, 200, {
      service: SERVICE,
      upstream: 'rikkei-ss11-bai02-backend',
      method: req.method,
      path: parsed.pathname,
      query,
      count: items.length,
      products: items,
    });
    return;
  }

  if (parsed.pathname === '/api/verification/slow' && req.method === 'GET') {
    const seconds = Math.max(1, Math.min(8, Number(parsed.searchParams.get('seconds') || '5')));
    const startedAt = new Date().toISOString();
    console.log(`[slow-start] seconds=${seconds} startedAt=${startedAt}`);
    await new Promise((resolve) => setTimeout(resolve, seconds * 1000));
    send(res, 200, {
      service: SERVICE,
      status: 'completed',
      seconds,
      startedAt,
      completedAt: new Date().toISOString(),
      marker: 'in-flight-request-completed',
    });
    return;
  }

  if (parsed.pathname === '/api/avatar' && req.method === 'POST') {
    try {
      const body = await readBuffer(req);
      const file = parseMultipartFile(body, req.headers['content-type']);
      const sha256 = crypto.createHash('sha256').update(file.content).digest('hex');
      console.log(`[upload-success] filename=${file.filename} size=${file.content.length} sha256=${sha256}`);
      send(res, 200, {
        status: 'uploaded',
        filename: file.filename,
        size: file.content.length,
        sha256,
      });
    } catch (error) {
      send(res, error.message === 'body too large' ? 413 : 400, {
        status: 'rejected',
        error: error.message,
      });
    }
    return;
  }

  if (parsed.pathname === '/api/request-info') {
    send(res, 200, {
      service: SERVICE,
      method: req.method,
      path: parsed.pathname,
      query,
      peerAddress: peerAddress(req),
      headers: safeHeaders(req),
    });
    return;
  }

  if (parsed.pathname === '/api/echo' && req.method === 'POST') {
    try {
      const raw = await readBody(req);
      let body;
      try {
        body = JSON.parse(raw);
      } catch {
        body = raw;
      }
      send(res, 200, {
        service: SERVICE,
        method: req.method,
        path: parsed.pathname,
        query,
        peerAddress: peerAddress(req),
        headers: safeHeaders(req),
        body,
      });
    } catch {
      send(res, 413, { service: SERVICE, error: 'request body too large' });
    }
    return;
  }

  send(res, 404, {
    service: SERVICE,
    error: 'endpoint not found',
    method: req.method,
    path: parsed.pathname,
    query,
    peerAddress: peerAddress(req),
  });
});

server.listen(PORT, HOST, () => {
  console.log(`[api-gateway] Educational backend fixture listening on http://${HOST}:${PORT}`);
});

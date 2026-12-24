/**
 * Serves _site/ the way GitHub Pages does: under /sparkquill/, with 404.html for missing pages,
 * `name` answering with `name.html`, gzip for text, and ten minutes of browser cache for every file.
 *   node tests/browser/server.mjs [port] [folder]
 */
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import { gzipSync } from 'node:zlib';

const SITE = path.resolve(process.argv[3] ?? path.join(import.meta.dirname, '../../_site'));
const BASE = '/sparkquill/';
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.webmanifest': 'application/manifest+json',
  '.wasm': 'application/wasm',
};

async function find(pathname) {
  const file = path.join(SITE, pathname);
  if (file !== SITE && !file.startsWith(SITE + path.sep)) return null;
  for (const candidate of [pathname.endsWith('/') ? path.join(file, 'index.html') : file, `${file}.html`]) {
    if ((await stat(candidate).catch(() => null))?.isFile()) return candidate;
  }
  return null;
}

createServer(async (req, res) => {
  let pathname = '';
  try {
    pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  } catch {
    // a malformed address is a missing page
  }
  const found = pathname.startsWith(BASE) ? await find(pathname.slice(BASE.length) || '/') : null;
  const file = found || path.join(SITE, '404.html');
  const type = TYPES[path.extname(file)] || 'application/octet-stream';
  const headers = { 'content-type': type, 'cache-control': 'max-age=600' };
  let body = await readFile(file);
  if (/^(text|application\/json|image\/svg)/.test(type) && /\bgzip\b/.test(req.headers['accept-encoding'])) {
    headers['content-encoding'] = 'gzip';
    body = gzipSync(body);
  }
  res.writeHead(found ? 200 : 404, headers);
  res.end(req.method === 'HEAD' ? undefined : body);
}).listen(Number(process.argv[2]) || 8099, '127.0.0.1');

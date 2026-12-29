/**
 * The offline copy of the site. It runs only in browsers where someone asked for it (offline.html, or the
 * installed app): nobody else ever gets a service worker.
 *
 * - offline.json, written by the build, lists every file with a hash of its content. A file is stored under its
 *   hash, so an update downloads only what changed, a download that was cut off goes on where it stopped, and the
 *   copy in use is replaced in one step, when the new one is complete.
 * - With a connection, pages and data come from the site as always. The copy answers when the network doesn't.
 * - Cache storage belongs to the whole origin (other projects on github.io too), so only our own cache is touched.
 *
 * A classic script without imports. Messages are described in ui/offline.js.
 */
'use strict';

const SCOPE = self.registration.scope;
const CACHE = `sparkquill-offline:${new URL(SCOPE).pathname}`;
const FORMAT = 'sparkquill.offline/1';
const CHOICES = ['core', 'all'];

const NETWORK_MS = 4000; // how long a page waits for a slow network when there is a copy
const QUIET_MS = 30_000; // after that, how long the copy goes first
const DOWNLOAD_MS = 60_000;
const DOWNLOADS = 6;
const CHECK_MS = 6 * 60 * 60 * 1000;
const RETRY_MS = 10 * 60 * 1000;
const ANNOUNCE_MS = 200;

const at = (path) => new URL(path, SCOPE).href;
const MANIFEST = at('offline-store/manifest');
const STATE = at('offline-store/state');
const fileKey = (hash, path) => at(`offline-store/${hash}/${path}`);

/** The small choice leaves out the Academy's pages and its search index, but not the list of lessons the home page needs. */
const isIn = (choice, path) => choice === 'all' || !path.startsWith('academy/') || path === 'academy/index.json';

class OfflineProblem extends Error {
  constructor(code, cause) {
    super(code, { cause });
    this.code = code;
  }
}

// ------------------------------------------------------------------ what is stored

const openCache = () => caches.open(CACHE);

async function readJson(key) {
  const response = await (await openCache()).match(key);
  return response ? response.json() : null;
}

const writeJson = async (key, value) => (await openCache()).put(key, new Response(JSON.stringify(value), { headers: { 'content-type': 'application/json' } }));

let copy; // the manifest of the copy in use; undefined until it is read, null when there is none
const currentCopy = async () => (copy === undefined ? (copy = await readJson(MANIFEST)) : copy);

// { want: 'core' | 'all' | null, checked, tried, problem }
const readState = async () => (await readJson(STATE)) ?? { want: null };
let writing = Promise.resolve();
function changeState(change) {
  writing = writing.catch(() => {}).then(async () => writeJson(STATE, { ...(await readState()), ...change }));
  return writing;
}

// ------------------------------------------------------------------ saving and updating

let job = null;
let progress = null;
let stopped = false;
let clearing = Promise.resolve(); // the removal of the files
let lastAnnounced = 0;
const downloads = new Set(); // what can be stopped

async function status() {
  const [{ want, problem = null, checked = null }, saved] = [await readState(), await currentCopy()];
  return {
    type: 'offline-status',
    want,
    problem,
    checked,
    saved: saved && { version: saved.version, choice: saved.choice, files: saved.count, bytes: saved.bytes },
    progress,
  };
}

async function announce() {
  lastAnnounced = Date.now();
  const message = await status();
  for (const client of await self.clients.matchAll({ includeUncontrolled: true })) client.postMessage(message);
}

async function sha256(bytes) {
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  return Array.from(digest, (b) => b.toString(16).padStart(2, '0')).join('');
}

const STAMP = /(assets\/(?:js|css)\/[^"?#\s]+)\?v=[0-9a-f]{12}"/g;
const VERSION = /<span data-version>v[^<]*<\/span>/g;

/** The hash in offline.json (sparkquill.offline.content_hash): a page that only got a new stamp or version number counts as unchanged. */
async function contentHash(path, bytes) {
  if (!path.endsWith('.html')) return (await sha256(bytes)).slice(0, 16);
  const text = new TextDecoder().decode(bytes).replace(STAMP, '$1"').replace(VERSION, '<span data-version></span>');
  return (await sha256(new TextEncoder().encode(text))).slice(0, 16);
}

async function get(path, cache) {
  const download = new AbortController();
  const timer = setTimeout(() => download.abort(), DOWNLOAD_MS);
  downloads.add(download);
  let response;
  try {
    response = await fetch(at(path), { cache, signal: download.signal });
    if (response.ok) return { type: response.headers.get('content-type') ?? '', bytes: await response.arrayBuffer() };
  } catch (err) {
    throw new OfflineProblem('network', err);
  } finally {
    clearTimeout(timer);
    downloads.delete(download);
  }
  throw new OfflineProblem(response.status === 404 ? 'changed' : 'network');
}

/** Download one file and keep it, if it is the file the list means. During a release a server can still send the old one. */
async function keep(store, path, hash) {
  for (const cache of ['no-cache', 'reload']) {
    const { type, bytes } = await get(path, cache);
    if ((await contentHash(path, bytes)) !== hash) continue;
    try {
      if (!stopped) await store.put(fileKey(hash, path), new Response(bytes, { headers: { 'content-type': type } }));
    } catch (err) {
      throw new OfflineProblem(err?.name === 'QuotaExceededError' ? 'full' : 'storage', err);
    }
    return;
  }
  throw new OfflineProblem('changed');
}

async function readList() {
  const { bytes } = await get('offline.json', 'no-cache');
  try {
    const list = JSON.parse(new TextDecoder().decode(bytes));
    if (list.format === FORMAT) return list;
  } catch (err) {
    throw new OfflineProblem('changed', err);
  }
  throw new OfflineProblem('changed');
}

async function saveOnce(choice) {
  const list = await readList();
  const files = Object.fromEntries(Object.entries(list.files).filter(([path]) => isIn(choice, path)));
  const store = await openCache();
  const have = new Set((await store.keys()).map((request) => request.url));
  const queue = Object.entries(files).filter(([path, [hash]]) => !have.has(fileKey(hash, path)));
  progress = { done: 0, total: queue.reduce((sum, [, [, size]]) => sum + size, 0) };
  await announce();
  let failure = null;
  const worker = async () => {
    while (queue.length && !failure && !stopped) {
      const [path, [hash, size]] = queue.shift();
      try {
        await keep(store, path, hash);
      } catch (err) {
        failure ??= err;
        return;
      }
      progress.done += size;
      if (Date.now() - lastAnnounced > ANNOUNCE_MS) await announce();
    }
  };
  await Promise.all(Array.from({ length: DOWNLOADS }, worker));
  if (failure) throw failure;
  if (stopped) return;

  const sizes = Object.values(files).map(([, size]) => size);
  const next = { version: list.version, stamp: list.stamp, files, choice, count: sizes.length, bytes: sizes.reduce((a, b) => a + b, 0) };
  await writeJson(MANIFEST, next); // from here on the new copy answers
  copy = next;
  const inUse = new Set([MANIFEST, STATE, ...Object.entries(files).map(([path, [hash]]) => fileKey(hash, path))]);
  for (const request of await store.keys()) if (!inUse.has(request.url)) await store.delete(request);
}

/** Bring the copy up to what is wanted. One at a time; a choice made in the meantime is done right after. */
function update() {
  job ??= (async () => {
    stopped = false;
    try {
      await clearing.catch(() => {}); // a file that stayed is known by its content, so it does no harm
      await changeState({ tried: Date.now(), problem: null });
      let want;
      do {
        ({ want } = await readState());
        if (want) await saveOnce(want);
      } while (!stopped && want !== (await readState()).want);
      if (!stopped) await changeState({ checked: Date.now() });
    } catch (err) {
      if (!stopped) await changeState({ problem: err instanceof OfflineProblem ? err.code : 'storage' }).catch(() => {});
    } finally {
      progress = null;
      job = null;
    }
    await announce();
  })();
  return job;
}

/**
 * Pages can ask for something at any moment of this. So "nothing is wanted" is written first and never deleted
 * (it also keeps the installed app from saving it all again), and a new download waits until the old files are gone.
 */
async function removeCopy() {
  await changeState({ want: null });
  while (job) {
    stopped = true;
    for (const download of downloads) download.abort();
    await job;
  }
  clearing = (async () => {
    copy = null;
    const store = await openCache();
    for (const request of await store.keys()) if (request.url !== STATE) await store.delete(request);
  })();
  await clearing;
  await announce();
}

/** Every page that opens says which version it is. */
async function check(version) {
  const [{ want, checked = 0, tried = 0 }, saved] = [await readState(), await currentCopy()];
  if (!want || job || self.navigator.connection?.saveData) return;
  const isCurrent = saved?.version === version && saved.choice === want && Date.now() - checked < CHECK_MS;
  if (!isCurrent && Date.now() - tried > RETRY_MS) await update();
}

const HANDLERS = {
  async save({ choice }) {
    if (!CHOICES.includes(choice)) return;
    await changeState({ want: choice });
    await update();
  },
  remove: removeCopy,
  check: ({ version }) => check(version),
  async status() {
    const { want, problem } = await readState();
    // The browser may stop a service worker in the middle of a long download. An open page starts it again.
    if (want && !problem && !job && (await currentCopy())?.choice !== want) await update();
    else await announce();
  },
};

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));
self.addEventListener('message', (event) => {
  const type = event.data?.type;
  if (Object.hasOwn(HANDLERS, type)) event.waitUntil(HANDLERS[type](event.data));
});

// ------------------------------------------------------------------ answering requests

let quietUntil = 0; // the network was too slow a moment ago

/** A file of the copy, or undefined. */
async function fromCopy(path) {
  const saved = await currentCopy();
  if (!saved || !Object.hasOwn(saved.files, path)) return undefined;
  const response = await (await openCache()).match(fileKey(saved.files[path][0], path));
  if (!response || !path.endsWith('.html')) return response;
  // A page that didn't change is kept from an older version, and asks for that version's scripts.
  const text = (await response.text()).replace(STAMP, `$1?v=${saved.stamp}"`);
  return new Response(text, { headers: response.headers });
}

/** The file an address means, the way GitHub Pages reads it, or null. */
function findFile(files, address) {
  if (address === '' || address.endsWith('/')) address += 'index.html';
  return [address, `${address}.html`].find((path) => Object.hasOwn(files, path)) ?? null;
}

async function fromNetwork(request, hasCopy) {
  if (!hasCopy) return fetch(request);
  let timer;
  const answer = fetch(request);
  const slow = new Promise((_, reject) => {
    timer = setTimeout(() => {
      quietUntil = Date.now() + QUIET_MS;
      reject(new OfflineProblem('network'));
    }, NETWORK_MS);
  });
  try {
    const response = await Promise.race([answer, slow]);
    if (response.status >= 500) throw new OfflineProblem('network');
    quietUntil = 0;
    return response;
  } finally {
    clearTimeout(timer);
    answer.catch(() => {}); // it may still fail after the copy has answered
  }
}

async function answer(request, address) {
  const saved = await currentCopy();
  if (!saved) return fetch(request);
  const url = new URL(request.url);
  const path = findFile(saved.files, address);
  if (!path && Object.hasOwn(saved.files, `${address}/index.html`)) return Response.redirect(`${url.origin}${url.pathname}/${url.search}`);

  const isOurVersion = url.searchParams.get('v') === saved.stamp; // the address names the content, so the copy is right
  const copyFirst = path && (isOurVersion || !self.navigator.onLine || Date.now() < quietUntil);
  if (copyFirst) {
    const response = await fromCopy(path);
    if (response) return response;
  }
  try {
    return await fromNetwork(request, path !== null);
  } catch (err) {
    const response = path && (await fromCopy(path));
    if (response) return response;
    if (request.mode === 'navigate' && address !== 'offline.html') return Response.redirect(at(`offline.html?page=${encodeURIComponent(address)}`));
    throw err;
  }
}

const RUNNER = 'offline-runner';
const SANDBOX = 'sandbox allow-scripts allow-modals allow-forms';

/**
 * runner.html for the lesson examples. A frame with a sandbox attribute never asks a service worker, so it can't
 * open without a network. This address gives the same page with the same sandbox as a header instead. Only this
 * script answers it: the site has no such file, so the page can never open without the sandbox. A sandboxed page
 * can't ask for its script either, so it is put into the page.
 */
async function runner() {
  const read = async (path) => ((await fromCopy(path)) ?? (await fetch(at(path)))).text();
  const [page, script] = [await read('runner.html'), await read('assets/js/runner/runner.js')];
  const inline = `<script>${script.replace(/<\/script/gi, '<\\/script')}</script>`;
  return new Response(
    page.replace(/<script src="[^"]*"><\/script>/, () => inline),
    { headers: { 'content-type': 'text/html; charset=utf-8', 'content-security-policy': SANDBOX } },
  );
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || !request.url.startsWith(SCOPE)) return;
  let address;
  try {
    address = decodeURIComponent(new URL(request.url).pathname.slice(new URL(SCOPE).pathname.length));
  } catch {
    return; // a malformed address is a missing page, and the server says so
  }
  if (address === 'offline.json' || address === 'sw.js') return;
  event.respondWith(address === RUNNER ? runner() : answer(request, address));
});

/**
 * Sharing decks and labs without a server. No DOM here.
 *
 *   shared.html#deck=1.<token>     the whole deck: compact JSON, zlib (its checksum catches a cut-off link), URL-safe base64
 *   shared.html#lab=1.<token>      a whole lab, packed the same way
 *   shared.html#from=<address>     a public file or Gist on GitHub with a deck or lab in it
 *
 * Browsers never send the part after # to a server. The first two mirror src/sparkquill/share.py
 * (tests/fixtures/share.json). Everything that comes in here was made by a stranger: it is unpacked with a size
 * limit, validated like any file, and nothing is saved or fetched until the visitor asks for it.
 */
import { DataFileError, DeckLoadError, ErrorCode, ImportExportError, LegacyFormatError, ShareError } from './errors.js';
import { DECK_SCHEMA, LIMITS, validateDeck } from './schema.js';
import { FETCH_TIMEOUT_MS, MAX_IMPORT_BYTES, parseDeckText } from './decks.js';
import { LAB_SCHEMA, validateLab } from './lab.js';
import { parseLabText } from './labstore.js';
import { inflate } from './data/bytes.js';

export const PAGE = 'shared.html';
export const VERSION = '1';
/** The most characters a link may have. Browsers take more; other programs that pass links on often don't. */
export const MAX_LINK = 32000;
/** From here on, say that a chat app might cut the link. */
export const LONG_LINK = 2000;
const DAMAGED = { hint: 'It may have been cut off on the way. Ask for the link again, or for the file.' };

/**
 * What can be shared. `kind` in this file and on the page is one of these names, and the word in the link.
 * `item` is the deck or lab itself.
 */
const KINDS = {
  deck: { schema: DECK_SCHEMA, validate: validateDeck, parse: (text, fileName) => parseDeckText(text, { fileName }).deck },
  lab: { schema: LAB_SCHEMA, validate: validateLab, parse: (text, fileName) => parseLabText(text, { fileName }) },
};

/* ------------------------------------------------------------------ a deck or lab in a link */

async function deflate(bytes) {
  let stream;
  try {
    stream = new CompressionStream('deflate');
  } catch (err) {
    throw new ShareError("This browser can't make a link.", { hint: 'Update it, or send the file instead.', cause: err });
  }
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
}

function toBase64(bytes) {
  let text = '';
  for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(text).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}

/** The token of a deck or lab: "1." and the packed JSON. */
export async function pack(kind, item) {
  const text = JSON.stringify(KINDS[kind].validate(item));
  return `${VERSION}.${toBase64(await deflate(new TextEncoder().encode(text)))}`;
}

/** The deck or lab in a token, checked like a file. */
export async function unpack(kind, token) {
  if (token.length > MAX_LINK) throw new ShareError('This link is too long to be a share link.', DAMAGED);
  const [, version, body] = /^([^.]*)\.?(.*)$/s.exec(token);
  if (/^[0-9]+$/.test(version) && version !== VERSION && body) {
    throw new ShareError('This link was made by a newer version of SparkQuill.', { hint: 'Reload this page, then open the link again.' });
  }
  if (version !== VERSION || !/^[A-Za-z0-9_-]+$/.test(body)) throw new ShareError('This link holds no deck or lab, or it is damaged.', DAMAGED);
  let text;
  try {
    const packed = Uint8Array.from(atob(body.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0));
    const bytes = await inflate(packed, 'deflate', MAX_IMPORT_BYTES);
    text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
    JSON.parse(text);
  } catch (err) {
    if (err instanceof DataFileError && /unpacks to more/.test(err.message)) {
      throw new ShareError('What this link holds is too large.', { hint: `The limit is ${MAX_IMPORT_BYTES / 1048576} MB.`, cause: err });
    }
    throw new ShareError('This link is damaged.', { ...DAMAGED, cause: err });
  }
  return KINDS[kind].parse(text, `The shared ${kind}`);
}

/** A link that opens a deck or lab. `page` is the address of shared.html. */
export async function shareLink(kind, item, page) {
  const link = `${page}#${kind}=${await pack(kind, item)}`;
  if (link.length > MAX_LINK) {
    throw new ShareError(`"${item.title}" is too big for a link (${link.length} characters, the limit is ${MAX_LINK}).`, {
      hint: 'Put the file on GitHub and share its address.',
    });
  }
  return link;
}

/**
 * What a pasted text or the end of an address asks for: a share link, or an address on GitHub.
 * Spaces and line breaks that a mail program put in are ignored.
 * @returns {{kind: 'deck' | 'lab', token: string} | {address: string} | null}
 */
export function readShare(text) {
  const clean = String(text ?? '').replace(/\s+/g, '');
  const packed = /#(deck|lab)(?:=|%3D)(.*)/i.exec(clean);
  if (packed) return { kind: packed[1].toLowerCase(), token: packed[2].replace(/[^A-Za-z0-9_-]+$/, '') };
  const from = /#from=(.*)/.exec(clean);
  if (!from) return null;
  try {
    return { address: decodeURIComponent(from[1]) };
  } catch (err) {
    throw new ShareError('This link is damaged.', { ...DAMAGED, cause: err });
  }
}

/* ------------------------------------------------------------------ a file on GitHub */

const RAW = 'raw.githubusercontent.com';
const GIST_RAW = 'gist.githubusercontent.com';
const GIST_API = 'https://api.github.com/gists/';
/** A Gist's answer holds all of its files, so it may be bigger than one of them. */
const MAX_GIST_BYTES = 8 * MAX_IMPORT_BYTES;

const wrongAddress = (message, cause) =>
  new ShareError(message, {
    code: ErrorCode.SHARE_ADDRESS,
    hint: 'Use the address of a deck or lab file in a public GitHub repository, or of a public Gist.',
    cause,
  });

/** How github.com names a file in the address of a Gist: "my deck.json" is #file-my-deck-json. */
const fileAnchor = (name) => `file-${name.toLowerCase().replace(/[^a-z0-9_]+/g, '-')}`;

/**
 * Where a deck or lab can be read from. Only GitHub's own addresses count. The query is dropped, because GitHub puts access
 * tokens for private files there, and those must not travel in a link.
 * @returns {{kind: 'file' | 'gist', url: string, address: string, file?: string}} `address` is the one to show and share.
 */
export function resolveAddress(text) {
  const typed = String(text ?? '').trim();
  let url;
  try {
    url = new URL(/^[a-z][a-z0-9+.-]*:/i.test(typed) ? typed : `https://${typed}`);
  } catch (err) {
    throw wrongAddress('This is not a web address.', err);
  }
  if (url.protocol !== 'https:' || url.username || url.password || url.port) throw wrongAddress("Decks and labs can't be opened from this address.");
  const path = url.pathname;
  const file = (address) => ({ kind: 'file', url: address, address });
  switch (url.hostname) {
    case RAW:
      if (/^\/[^/]+\/[^/]+\/[^/]+\/.+/.test(path)) return file(`https://${RAW}${path}`);
      break;
    case GIST_RAW:
      if (/^\/[^/]+\/[0-9a-f]{20,}\/raw(\/|$)/.test(path)) return file(`https://${GIST_RAW}${path}`);
      break;
    case 'github.com':
    case 'www.github.com': {
      const found = /^\/([^/]+\/[^/]+)\/(?:blob|raw)\/(.+)$/.exec(path);
      if (found) return file(`https://${RAW}/${found[1]}/${found[2]}`);
      throw wrongAddress('This address is not a file on GitHub.');
    }
    case 'gist.github.com': {
      const found = /^\/(?:[^/]+\/)?([0-9a-f]{20,})(?:\/|$)/.exec(path);
      if (!found) break;
      const anchor = /^#(file-[\w-]+)$/.exec(url.hash)?.[1];
      return {
        kind: 'gist',
        url: GIST_API + found[1],
        address: `https://gist.github.com/${found[1]}${anchor ? `#${anchor}` : ''}`,
        ...(anchor ? { file: anchor } : {}),
      };
    }
    default:
  }
  throw wrongAddress("Decks and labs can't be opened from this address.");
}

/** Read a text from GitHub: no cookies, no referrer, a time limit for all of it, and no more than `limit` bytes. */
async function readText(url, limit, { fetchImpl = globalThis.fetch, timeoutMs = FETCH_TIMEOUT_MS } = {}) {
  const { hostname } = new URL(url);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetchImpl(url, { signal: controller.signal, cache: 'no-cache', credentials: 'omit', referrerPolicy: 'no-referrer' });
    if (response.status === 404) {
      throw new DeckLoadError('GitHub has no public file at this address.', {
        code: ErrorCode.DECK_NOT_FOUND,
        hint: 'Check the address. A file in a private repository can only be opened as a download.',
      });
    }
    if (response.status === 403 || response.status === 429) {
      throw new DeckLoadError('GitHub is not answering right now, because too many requests came from your network.', { hint: 'Try again in an hour.' });
    }
    if (!response.ok) throw new DeckLoadError(`GitHub answered ${response.status}.`, { hint: 'Try again in a few minutes.' });
    const chunks = [];
    let size = 0;
    const reader = response.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > limit) {
        controller.abort();
        throw new ImportExportError('This file is too large to be a deck or lab.', {
          code: ErrorCode.IMPORT_TOO_LARGE,
          hint: `The limit is ${MAX_IMPORT_BYTES / 1048576} MB.`,
        });
      }
      chunks.push(value);
    }
    return await new Blob(chunks).text();
  } catch (err) {
    if (err instanceof DeckLoadError || err instanceof ImportExportError) throw err;
    const timedOut = err?.name === 'AbortError';
    throw new DeckLoadError(timedOut ? `Timed out loading the file from ${hostname}.` : `Could not reach ${hostname}.`, {
      code: timedOut ? ErrorCode.DECK_TIMEOUT : ErrorCode.DECK_FETCH_FAILED,
      cause: err,
    });
  } finally {
    clearTimeout(timer);
  }
}

/** Which kind a file says it is, or null. */
function kindOf(text) {
  try {
    const schema = JSON.parse(text)?.schema;
    return Object.keys(KINDS).find((kind) => KINDS[kind].schema === schema) ?? null;
  } catch {
    return null;
  }
}

/** A file that may be either kind. */
function parseFile(text, name) {
  const kind = kindOf(text);
  if (kind) return { kind, item: KINDS[kind].parse(text, name) };
  try {
    KINDS.deck.parse(text, name); // says what is wrong with an empty or broken file
  } catch (err) {
    if (!(err instanceof LegacyFormatError)) throw err;
  }
  throw new LegacyFormatError(`${name} is not a SparkQuill deck or lab.`, { hint: `The file must have "schema": "${DECK_SCHEMA}" or "${LAB_SCHEMA}".` });
}

/** The one deck or lab in a Gist's answer. */
async function itemInGist(text, anchor, options) {
  let gist;
  try {
    gist = JSON.parse(text);
  } catch (err) {
    throw new DeckLoadError('GitHub sent an answer that could not be read.', { code: ErrorCode.DECK_PARSE_FAILED, cause: err });
  }
  let files = Object.values(gist?.files ?? {}).filter((f) => typeof f?.filename === 'string' && typeof f.content === 'string');
  if (anchor) files = files.filter((f) => fileAnchor(f.filename) === anchor);
  else if (files.length > 1) files = files.filter((f) => /\.json$/i.test(f.filename));
  // The answer holds the first megabyte of a file. The rest is at an address of its own.
  const read = async (f) => {
    if (!f.truncated) return { name: f.filename, text: f.content };
    const { kind, url } = resolveAddress(f.raw_url);
    if (kind !== 'file') throw wrongAddress('GitHub sent an address that is not a file.');
    return { name: f.filename, text: await readText(url, MAX_IMPORT_BYTES, options) };
  };
  const all = [];
  for (const f of files) all.push(await read(f));
  const found = all.filter((f) => kindOf(f.text));
  if (found.length > 1) {
    throw new ImportExportError(`This Gist has ${found.length} decks or labs in it.`, {
      hint: `Add the one you want to the address: ${found
        .slice(0, 5)
        .map((f) => `#${fileAnchor(f.name)}`)
        .join(' or ')}`,
    });
  }
  const only = found[0] ?? (all.length === 1 ? all[0] : null); // a single wrong file: say what is wrong with it
  if (!only) throw new ImportExportError('There is no SparkQuill deck or lab in this Gist.');
  return parseFile(only.text, only.name);
}

/**
 * Get a deck or lab from an address that resolveAddress accepts. Call this only when the visitor asked for it.
 * @returns {Promise<{kind: 'deck' | 'lab', item: object}>}
 */
export async function fetchShared(address, options = {}) {
  const place = resolveAddress(address);
  if (place.kind === 'gist') return itemInGist(await readText(place.url, MAX_GIST_BYTES, options), place.file, options);
  let name = place.url.split('/').pop();
  try {
    name = decodeURIComponent(name);
  } catch {
    /* show it the way it is written */
  }
  return parseFile(await readText(place.url, MAX_IMPORT_BYTES, options), name);
}

/** A short link to a deck or lab on GitHub. */
export const addressLink = (address, page) => `${page}#from=${encodeURIComponent(resolveAddress(address).address)}`;

/* ------------------------------------------------------------------ keeping both */

/** A deck or lab under the first free id: my-deck-2, my-deck-3 ... */
export function copyItem(kind, item, takenIds) {
  const taken = new Set(takenIds);
  let n = 2;
  const id = () => `${item.id.slice(0, 63 - String(n).length).replace(/-+$/, '')}-${n}`;
  while (taken.has(id())) n += 1;
  const mark = ` (${n})`;
  return KINDS[kind].validate({ ...item, id: id(), title: `${item.title.slice(0, LIMITS.maxTitle - mark.length).trimEnd()}${mark}` });
}

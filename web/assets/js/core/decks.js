/**
 * Loading decks: the built-in catalog the build writes to decks/, and custom decks
 * saved in the browser. All failures surface as SparkQuill errors.
 */
import { DeckLoadError, ImportExportError, LegacyFormatError, ErrorCode, wrapError } from './errors.js';
import { validateCatalog, validateDeck, DECK_SCHEMA } from './schema.js';
import { Keys } from './storage.js';

export const FETCH_TIMEOUT_MS = 10000;
export const MAX_IMPORT_BYTES = 2 * 1024 * 1024;

/**
 * fetch() JSON with a timeout, turning every failure into DeckLoadError.
 * `no-cache` asks the server whether a kept copy is still current, so a page never
 * reads data from before the last deploy.
 * @param {string} url
 * @param {{timeoutMs?: number, fetchImpl?: typeof fetch}} [options]
 */
export async function fetchJson(url, { timeoutMs = FETCH_TIMEOUT_MS, fetchImpl = globalThis.fetch } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response;
  try {
    response = await fetchImpl(url, { signal: controller.signal, cache: 'no-cache', headers: { Accept: 'application/json' } });
  } catch (err) {
    const timedOut = err && err.name === 'AbortError';
    throw new DeckLoadError(timedOut ? `Timed out loading ${url}.` : `Could not reach ${url}.`, {
      code: timedOut ? ErrorCode.DECK_TIMEOUT : ErrorCode.DECK_FETCH_FAILED,
      details: { url },
      cause: err,
    });
  } finally {
    clearTimeout(timer);
  }
  if (response.status === 404) {
    throw new DeckLoadError(`Nothing found at ${url}.`, {
      code: ErrorCode.DECK_NOT_FOUND,
      hint: 'The deck may have been renamed or removed.',
      details: { url, status: 404 },
    });
  }
  if (!response.ok) {
    throw new DeckLoadError(`Server answered ${response.status} for ${url}.`, { details: { url, status: response.status } });
  }
  try {
    return await response.json();
  } catch (err) {
    throw new DeckLoadError(`${url} is not valid JSON.`, {
      code: ErrorCode.DECK_PARSE_FAILED,
      hint: 'The deck file is damaged. Run "sparkquill check" to find the problem.',
      details: { url },
      cause: err,
    });
  }
}

/** Load and validate the built-in catalog. */
export async function loadCatalog({ base = 'decks/', ...opts } = {}) {
  return validateCatalog(await fetchJson(`${base}index.json`, opts));
}

/** Custom decks saved in this browser: { [id]: deck }. Invalid ones are skipped. */
export function loadCustomDecks(store) {
  const saved = store.get(Keys.customDecks, {});
  const out = {};
  if (!saved || typeof saved !== 'object' || Array.isArray(saved)) return out;
  for (const [id, raw] of Object.entries(saved)) {
    try {
      out[id] = validateDeck(raw, { source: `Custom deck "${id}"` });
    } catch {
      /* A broken saved deck must not take the library down; the builder can still show it. */
    }
  }
  return out;
}

export function saveCustomDeck(store, deck) {
  const valid = validateDeck(deck, { source: `Deck "${deck?.title ?? ''}"` });
  const saved = store.get(Keys.customDecks, {}) || {};
  saved[valid.id] = valid;
  store.set(Keys.customDecks, saved);
  return valid;
}

export function deleteCustomDeck(store, id) {
  const saved = store.get(Keys.customDecks, {}) || {};
  delete saved[id];
  store.set(Keys.customDecks, saved);
  store.remove(Keys.session(id));
}

/**
 * Find a deck by id: custom decks first (prefixed "custom:"), then the catalog.
 * @returns {Promise<{deck: object, source: 'custom'|'builtin'}>}
 */
export async function loadDeck(id, { store, base = 'decks/', ...opts } = {}) {
  if (typeof id !== 'string' || !id) {
    throw new DeckLoadError('No deck was chosen.', { code: ErrorCode.DECK_NOT_FOUND, hint: 'Pick a deck from the library.' });
  }
  if (id.startsWith('custom:')) {
    const customId = id.slice('custom:'.length);
    const deck = loadCustomDecks(store)[customId];
    if (!deck) {
      throw new DeckLoadError(`Custom deck "${customId}" is not saved in this browser.`, {
        code: ErrorCode.DECK_NOT_FOUND,
        hint: 'Custom decks live in the browser that made them. Import the deck file here first.',
      });
    }
    return { deck, source: 'custom' };
  }
  const catalog = await loadCatalog({ base, ...opts });
  const entry = catalog.decks.find((d) => d.id === id);
  if (!entry) {
    throw new DeckLoadError(`There is no deck called "${id}".`, { code: ErrorCode.DECK_NOT_FOUND, hint: 'Pick a deck from the library.' });
  }
  const raw = await fetchJson(`${base}${entry.file}`, opts);
  const deck = validateDeck(raw, { source: `Deck "${entry.title}"` });
  if (deck.id !== entry.id) {
    throw new DeckLoadError(`Deck file ${entry.file} has id "${deck.id}" but the catalog expects "${entry.id}".`, {
      code: ErrorCode.CATALOG_INVALID,
    });
  }
  return { deck, source: 'builtin' };
}

/**
 * Recognise files from the projects SparkQuill replaced, so the error can say
 * exactly how to convert them. They are never accepted directly.
 * @returns {'ccna'|'quizmodel'|null}
 */
export function detectLegacy(raw) {
  if (Array.isArray(raw) && raw.length && raw.every((q) => q && typeof q === 'object' && 'question' in q && 'answers' in q)) return 'quizmodel';
  if (raw && typeof raw === 'object' && !Array.isArray(raw) && !('schema' in raw)) {
    const items = Object.values(raw);
    if (items.length && items.every((q) => q && typeof q === 'object' && 'choices' in q && 'answer_key' in q)) return 'ccna';
  }
  return null;
}

/**
 * Parse an uploaded file's text into a validated deck.
 * Strict: only the SparkQuill deck format (sparkquill.deck/1) is accepted.
 * Anything else is rejected with a specific error and a way forward.
 */
export function parseDeckText(text, { fileName = 'file' } = {}) {
  if (typeof text !== 'string' || !text.trim()) throw new ImportExportError(`${fileName} is empty.`);
  if (text.length > MAX_IMPORT_BYTES) {
    throw new ImportExportError(`${fileName} is too large to import.`, {
      code: ErrorCode.IMPORT_TOO_LARGE,
      hint: `The limit is ${Math.round(MAX_IMPORT_BYTES / 1024 / 1024)} MB.`,
    });
  }
  let raw;
  try {
    raw = JSON.parse(text);
  } catch (err) {
    throw wrapError(err, ImportExportError, `${fileName} is not valid JSON.`, {
      hint: 'Check for a missing or trailing comma. "sparkquill validate" pinpoints the line.',
    });
  }
  const legacy = detectLegacy(raw);
  if (legacy) {
    throw new LegacyFormatError(`${fileName} is in the old ${legacy === 'ccna' ? 'CCNA_STUDY' : 'QuizModel'} format.`, {
      hint: `SparkQuill only accepts its own deck format. Convert it first: sparkquill convert ${fileName}`,
      details: { format: legacy },
    });
  }
  if (!raw || typeof raw !== 'object' || Array.isArray(raw) || raw.schema !== DECK_SCHEMA) {
    throw new LegacyFormatError(`${fileName} is not a SparkQuill deck.`, {
      hint: `Deck files must start with "schema": "${DECK_SCHEMA}". See docs/SCHEMA.md for the format.`,
    });
  }
  return { deck: validateDeck(raw, { source: fileName }) };
}

/** Serialise a deck for download. */
export function deckToJson(deck) {
  // Same canonical layout as the Python writer (sparkquill.files.dumps_deck).
  return `${JSON.stringify({ $schema: SCHEMA_HINT, ...validateDeck(deck) }, null, 2)}\n`;
}

/** Lets editors validate deck files against schema/deck.schema.json. */
export const SCHEMA_HINT = '../schema/deck.schema.json';

/**
 * Loading decks: the built-in catalog the build writes to decks/, and custom decks
 * saved in the browser. All failures surface as SparkQuill errors.
 */
import { DeckLoadError, ImportExportError, LegacyFormatError, ErrorCode, wrapError } from './errors.js';
import { validateCatalog, validateDeck, DECK_SCHEMA } from './schema.js';
import { GENERATE_PREFIX, TOPICS, generatedDeck } from './generate.js';
import { Keys } from './storage.js';
import { STUDY_KINDS, forget, studyRefs } from './study.js';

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
  store.remove(Keys.session(`custom:${id}`));
  forget(store, `custom:${id}`);
}

/**
 * Find a deck by id: custom decks first (prefixed "custom:"), then the catalog.
 * @returns {Promise<{deck: object, source: 'custom'|'builtin', guides?: {title: string, url: string}[]}>}
 */
export async function loadDeck(id, { store, base = 'decks/', catalog = null, ...opts } = {}) {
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
  const { decks } = catalog ?? (await loadCatalog({ base, ...opts }));
  const entry = decks.find((d) => d.id === id);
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
  return { deck, source: 'builtin', guides: entry.guides };
}

/** Every id a question can be remembered under: published decks, saved ones, and the generated topics. */
export function knownDeckIds(catalog, store) {
  return [
    ...catalog.decks.map((d) => d.id),
    ...Object.keys(loadCustomDecks(store)).map((id) => `custom:${id}`),
    ...TOPICS.map((t) => `${GENERATE_PREFIX}${t.id}`),
  ];
}

/** Most questions one study run offers. The rest wait for the next run. */
export const MAX_STUDY = 200;
export const STUDY_PREFIX = 'study:';

/**
 * Build the deck of a study run ("study:due", "study:weak", "study:flagged") from questions of many
 * decks. Each question keeps everything it has, gets the id "<deck>/<question>" and a `source` with
 * the deck and question it came from. Questions that no longer exist are forgotten.
 * @param {string[]} [options.savedIds]  Question ids of a paused run: `all` has these too, `deck` only what is up now.
 * @returns {Promise<{deck: object, all: object}>}
 */
export async function loadStudyDeck(id, { store, savedIds = [], ...opts }) {
  const kind = id.slice(STUDY_PREFIX.length);
  if (!Object.hasOwn(STUDY_KINDS, kind)) {
    throw new DeckLoadError(`There is no study run called "${kind}".`, { code: ErrorCode.DECK_NOT_FOUND, hint: 'Pick one on the quizzes page.' });
  }
  const catalog = await loadCatalog(opts);
  const known = new Set(knownDeckIds(catalog, store));
  const refs = studyRefs(store, kind)
    .filter((r) => known.has(r.deckId))
    .slice(0, MAX_STUDY);
  // A deck id never has a slash, so the first one ends it.
  const saved = savedIds.map((s) => ({ deckId: s.slice(0, s.indexOf('/')), id: s.slice(s.indexOf('/') + 1) })).filter((r) => known.has(r.deckId));
  const deckIds = [...new Set([...refs, ...saved].map((r) => r.deckId))];
  const load = async (d) => {
    if (!d.startsWith(GENERATE_PREFIX)) return (await loadDeck(d, { store, catalog, ...opts })).deck;
    const ids = [...refs, ...saved].filter((r) => r.deckId === d).map((r) => r.id);
    return generatedDeck(d.slice(GENERATE_PREFIX.length), ids);
  };
  const decks = new Map(await Promise.all(deckIds.map(async (d) => [d, await load(d)])));

  const questions = new Map();
  const gone = {};
  for (const { deckId, id: questionId } of [...refs, ...saved]) {
    const deck = decks.get(deckId);
    const question = deck.questions.find((q) => q.id === questionId);
    if (question)
      questions.set(`${deckId}/${questionId}`, { ...question, id: `${deckId}/${questionId}`, source: { deckId, id: questionId, title: deck.title } });
    else (gone[deckId] ??= []).push(questionId);
  }
  for (const [deckId, ids] of Object.entries(gone)) forget(store, deckId, ids);

  const { title, about } = STUDY_KINDS[kind];
  const all = { id, title, description: about, questions: [...questions.values()] };
  const now = new Set(refs.map((r) => `${r.deckId}/${r.id}`));
  return { all, deck: { ...all, questions: all.questions.filter((q) => now.has(q.id)) } };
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

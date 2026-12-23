/** Labs made in this browser: saved ones, import and export. The published labs load through lab.js. */
import { DeckLoadError, ErrorCode, ImportExportError, LegacyFormatError, wrapError } from './errors.js';
import { LAB_SCHEMA, loadLab, validateLab } from './lab.js';
import { MAX_IMPORT_BYTES } from './decks.js';
import { Keys } from './storage.js';

/** Lets editors validate lab files against schema/lab.schema.json. */
export const LAB_SCHEMA_HINT = '../schema/lab.schema.json';
/** In links and in saved results, a lab of your own is "custom:<id>". */
export const CUSTOM = 'custom:';

function savedLabs(store) {
  const saved = store.get(Keys.customLabs, {});
  return saved && typeof saved === 'object' && !Array.isArray(saved) ? saved : {};
}

/** Saved labs: { [id]: lab }. Damaged ones are skipped. */
export function loadCustomLabs(store) {
  const out = {};
  for (const [id, raw] of Object.entries(savedLabs(store))) {
    try {
      out[id] = validateLab(raw, { source: `Lab "${id}"` });
    } catch {
      /* One damaged lab must not take the page down. */
    }
  }
  return out;
}

export function saveCustomLab(store, lab) {
  const valid = validateLab(lab, { source: `Lab "${lab?.title ?? ''}"` });
  store.set(Keys.customLabs, { ...savedLabs(store), [valid.id]: valid });
  return valid;
}

/** Delete a saved lab with its paused run and its results. */
export function deleteCustomLab(store, id) {
  const { [id]: gone, ...rest } = savedLabs(store);
  store.set(Keys.customLabs, rest);
  store.remove(Keys.lab(CUSTOM + id));
  const { [CUSTOM + id]: result, ...results } = store.get(Keys.labResults, {}) || {};
  if (result) store.set(Keys.labResults, results);
  return gone !== undefined;
}

/** A lab by id: "custom:<id>" from this browser, anything else from the published labs. */
export async function findLab(id, { store, ...opts } = {}) {
  if (typeof id !== 'string' || !id.startsWith(CUSTOM)) return loadLab(id, opts);
  const lab = loadCustomLabs(store)[id.slice(CUSTOM.length)];
  if (!lab) {
    throw new DeckLoadError(`The lab "${id.slice(CUSTOM.length)}" is not saved in this browser.`, {
      code: ErrorCode.LAB_NOT_FOUND,
      hint: 'Your own labs live in the browser that made them. Import the lab file in the lab builder here first.',
    });
  }
  return lab;
}

/** The text of an uploaded file as a lab. Only sparkquill.lab/1 is accepted. */
export function parseLabText(text, { fileName = 'file' } = {}) {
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
  if (!raw || typeof raw !== 'object' || Array.isArray(raw) || raw.schema !== LAB_SCHEMA) {
    throw new LegacyFormatError(`${fileName} is not a SparkQuill lab.`, {
      hint: `Lab files must have "schema": "${LAB_SCHEMA}". Quiz decks open in the deck builder instead.`,
    });
  }
  return validateLab(raw, { source: fileName });
}

/** A lab as the text of its file, laid out like sparkquill.labs.dumps_lab. */
export function labToJson(lab) {
  return `${JSON.stringify({ $schema: LAB_SCHEMA_HINT, ...validateLab(lab) }, null, 2)}\n`;
}

/**
 * What SparkQuill remembers about single questions, in this browser: the ones you flagged.
 * No DOM. A question is known by the id its deck is played under ("python", "custom:my-deck")
 * and its own id, which never changes.
 */
import { Keys } from './storage.js';
import { isPlainObject } from './schema.js';

/** Flagged questions as { deckId: [questionId, …] }, in the order they were flagged. */
export function loadFlags(store) {
  const raw = store.get(Keys.flags, {});
  const out = {};
  if (!isPlainObject(raw)) return out;
  for (const [deckId, ids] of Object.entries(raw)) {
    const clean = Array.isArray(ids) ? [...new Set(ids.filter((id) => typeof id === 'string' && id))] : [];
    if (clean.length) out[deckId] = clean;
  }
  return out;
}

export function isFlagged(flags, deckId, questionId) {
  return Object.hasOwn(flags, deckId) && flags[deckId].includes(questionId);
}

/** Flag or unflag a question and save it. Returns whether it is flagged now. */
export function setFlag(store, deckId, questionId, on) {
  const flags = loadFlags(store); // read again: another tab may have changed it
  const others = (Object.hasOwn(flags, deckId) ? flags[deckId] : []).filter((id) => id !== questionId);
  if (on) others.push(questionId);
  if (others.length) flags[deckId] = others;
  else delete flags[deckId];
  store.set(Keys.flags, flags);
  return on;
}

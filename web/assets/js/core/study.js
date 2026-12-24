/**
 * What SparkQuill remembers about single questions, in this browser: the ones you flagged,
 * and a card for each one you answered. No DOM. A question is known by the id its deck is
 * played under ("python", "custom:my-deck") and its own id, which never changes.
 *
 * Spaced repetition uses five Leitner boxes. A question comes back after BOX_DAYS of its box:
 * a right answer on or after that day moves it one box up, and a wrong answer puts it back in
 * box 1. A right answer before the day changes nothing, so cramming doesn't look like memory.
 */
import { InvalidArgumentError } from './errors.js';
import { localDay } from './gamify.js';
import { Keys } from './storage.js';
import { isPlainObject } from './schema.js';

/** Days until a question comes back, for boxes 1 to 5. */
export const BOX_DAYS = Object.freeze([1, 3, 7, 14, 30]);
/** This many right answers in a row take a question off the weak spots. */
export const STRONG_STREAK = 3;
const RECENT = 5;

/** The runs made from what you answered before: play.html?deck=study:<kind>. */
export const STUDY_KINDS = Object.freeze({
  due: {
    title: 'Due today',
    about: 'Questions you answered before, back just before you would forget them.',
    empty: 'Nothing is due today. Every question you answer comes back here after a day, and later each time you get it right.',
  },
  weak: {
    title: 'Weak spots',
    about: `The questions you miss most, from every deck. ${STRONG_STREAK} right answers in a row take one off the list.`,
    empty: 'No weak spots right now. Questions you get wrong in any deck collect here.',
  },
  flagged: {
    title: 'Flagged questions',
    about: 'Every question you flagged, from every deck.',
    empty: 'No flagged questions. Use the Flag button above a question to keep it here.',
  },
});

/** Flagged questions as { deckId: [questionId, …] }, in the order they were flagged. */
export function loadFlags(store) {
  return cleanFlags(store.get(Keys.flags, {}));
}

/** Flags from anywhere, without what is damaged. */
export function cleanFlags(raw) {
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

/** `days` after a YYYY-MM-DD day. */
export function addDays(day, days) {
  return new Date(Date.parse(`${day}T00:00:00Z`) + days * 86_400_000).toISOString().slice(0, 10);
}

const isDay = (v) => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(`${v}T00:00:00Z`));
const isCount = (v) => Number.isInteger(v) && v >= 0;

function isCard(c) {
  return (
    isPlainObject(c) &&
    isCount(c.seen) &&
    c.seen > 0 &&
    isCount(c.missed) &&
    c.missed <= c.seen &&
    typeof c.recent === 'string' &&
    /^[01]{1,5}$/.test(c.recent) &&
    Number.isInteger(c.box) &&
    c.box >= 1 &&
    c.box <= BOX_DAYS.length &&
    isDay(c.due) &&
    isDay(c.last) &&
    Number.isFinite(c.seconds) &&
    c.seconds >= 0 &&
    isCount(c.clocked)
  );
}

/**
 * Every card as { deckId: { questionId: card } }. A card is
 * { seen, missed, recent, box, due, last, seconds, clocked }: `recent` is the last five answers
 * as "10111" (1 is right, newest last), and `seconds` is the time spent on `clocked` answers.
 * Damaged cards are left out.
 */
export function loadCards(store) {
  return cleanCards(store.get(Keys.study, {}));
}

/** Cards from anywhere, without the damaged ones. */
export function cleanCards(raw) {
  const out = {};
  if (!isPlainObject(raw)) return out;
  for (const [deckId, cards] of Object.entries(raw)) {
    if (!isPlainObject(cards)) continue;
    const good = Object.entries(cards).filter(([, c]) => isCard(c));
    if (good.length) out[deckId] = Object.fromEntries(good);
  }
  return out;
}

/** The card after one more answer (`card` is null for a first answer). */
export function nextCard(card, isCorrect, seconds, today) {
  const before = card ?? { seen: 0, missed: 0, recent: '', box: 1, due: today, last: today, seconds: 0, clocked: 0 };
  let { box, due } = before;
  if (!isCorrect) {
    box = 1;
    due = addDays(today, BOX_DAYS[0]);
  } else if (due <= today) {
    box = Math.min(BOX_DAYS.length, box + 1);
    due = addDays(today, BOX_DAYS[box - 1]);
  }
  const isClocked = Number.isFinite(seconds) && seconds >= 0;
  return {
    seen: before.seen + 1,
    missed: before.missed + (isCorrect ? 0 : 1),
    recent: `${before.recent}${isCorrect ? 1 : 0}`.slice(-RECENT),
    box,
    due,
    last: today,
    seconds: Math.round((before.seconds + (isClocked ? seconds : 0)) * 10) / 10,
    clocked: before.clocked + (isClocked ? 1 : 0),
  };
}

/**
 * One card from two copies of it, for restoring a backup. The one with more answers wins. When the
 * other one was answered later (another browser, or a new start after the data was cleared), its
 * answers count as the latest, and a miss there still sends the question back to box 1.
 */
export function mergeCards(a, b) {
  const [most, other] = b.seen > a.seen || (b.seen === a.seen && b.last > a.last) ? [b, a] : [a, b];
  if (other.last <= most.last) return most;
  const merged = { ...most, last: other.last, recent: `${most.recent}${other.recent}`.slice(-RECENT) };
  return other.recent.endsWith('0') ? { ...merged, box: 1, due: other.due } : merged;
}

/** Save one answer. Returns the question's new card. */
export function recordAnswer(store, deckId, questionId, isCorrect, seconds, today = localDay()) {
  const cards = loadCards(store); // read again: another tab may have changed it
  const deck = Object.hasOwn(cards, deckId) ? cards[deckId] : {};
  const card = nextCard(Object.hasOwn(deck, questionId) ? deck[questionId] : null, isCorrect, seconds, today);
  cards[deckId] = { ...deck, [questionId]: card };
  store.set(Keys.study, cards);
  return card;
}

/** Forget a deleted deck, or with `questionIds` only those questions of it. */
export function forget(store, deckId, questionIds = null) {
  const cards = loadCards(store);
  const flags = loadFlags(store);
  for (const id of questionIds ?? []) if (cards[deckId]) delete cards[deckId][id];
  if (questionIds === null) delete cards[deckId];
  const left = questionIds === null ? [] : (flags[deckId] ?? []).filter((id) => !questionIds.includes(id));
  if (left.length) flags[deckId] = left;
  else delete flags[deckId];
  store.set(Keys.study, cards);
  store.set(Keys.flags, flags);
}

const missRate = (c) => (c.missed + 1) / (c.seen + 2); // so one miss of one ranks below five of five

const isWeak = (c) => c.missed > 0 && !c.recent.endsWith('1'.repeat(STRONG_STREAK));

/**
 * The questions of a study run as [{ deckId, id }], most useful first: for `due` the lowest box,
 * for `weak` the highest miss rate, for `flagged` the order you flagged them in.
 */
export function studyRefs(store, kind, today = localDay()) {
  if (kind === 'flagged') return Object.entries(loadFlags(store)).flatMap(([deckId, ids]) => ids.map((id) => ({ deckId, id })));
  const all = Object.entries(loadCards(store)).flatMap(([deckId, cards]) => Object.entries(cards).map(([id, card]) => ({ deckId, id, card })));
  let picked;
  if (kind === 'due') {
    picked = all.filter((r) => r.card.due <= today).sort((a, b) => a.card.box - b.card.box || a.card.due.localeCompare(b.card.due));
  } else if (kind === 'weak') {
    picked = all
      .filter((r) => isWeak(r.card))
      .sort((a, b) => missRate(b.card) - missRate(a.card) || b.card.missed - a.card.missed || a.card.last.localeCompare(b.card.last));
  } else throw new InvalidArgumentError(`Unknown study run "${kind}".`);
  return picked.map(({ deckId, id }) => ({ deckId, id }));
}

/** How many questions each study run has, counting only decks that still exist. */
export function studyCounts(store, deckIds, today = localDay()) {
  const known = new Set(deckIds);
  return Object.fromEntries(Object.keys(STUDY_KINDS).map((kind) => [kind, studyRefs(store, kind, today).filter((r) => known.has(r.deckId)).length]));
}

/**
 * The study data in a backup file besides the profile and the Academy: run history, flags,
 * memory cards, your own decks and labs, paused runs, lab results, leaderboards, solved
 * exercises, builder drafts and settings. No DOM. core/backup.js holds the file format around it.
 *
 * SECTIONS has one entry per part of the file. A new thing the site saves gets a key in
 * `Keys` and a section here (tests/js/backup.test.mjs fails when it is missing). A section has
 *
 *   key      the storage key it lives under, or `prefix` for one key per entry
 *   clean    (raw) => [value, dropped]: only whole entries, and how many were damaged
 *   merge    (mine, theirs, context) => { value, added, kept? }: never loses what is here.
 *            `kept` counts entries where this browser's different version stayed
 *
 * Everything in a file is untrusted. A merge must change nothing the second time.
 */
import { isPlainObject, validateDeck } from './schema.js';
import { validateLab } from './lab.js';
import { loadBoards } from './speedrun.js';
import { isRun } from './stats.js';
import { cleanCards, cleanFlags, mergeCards } from './study.js';
import { cleanSettings } from './settings.js';
import { HISTORY_LIMIT, Keys } from './storage.js';

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const asObject = (v) => (isPlainObject(v) ? v : {});
const isCount = (n) => Number.isInteger(n) && n >= 0;
const isTime = (t) => typeof t === 'string' && !Number.isNaN(Date.parse(t));
const isLater = (a, b) => isTime(a) && (!isTime(b) || Date.parse(a) > Date.parse(b));
const strings = (v) => [...new Set((Array.isArray(v) ? v : []).filter((s) => typeof s === 'string' && s))];
const size = (v) => (Array.isArray(v) ? v.length : Object.keys(asObject(v)).length);
const sum = (map, count) => Object.values(asObject(map)).reduce((n, v) => n + count(v), 0);

/** Clean a map entry by entry: `fix` returns the entry, or null when it is damaged. */
function cleanMap(raw, fix) {
  const good = Object.entries(raw)
    .map(([id, v]) => [id, fix(v, id)])
    .filter(([, v]) => v !== null);
  return [Object.fromEntries(good), size(raw) - good.length];
}

/** Add the entries that are not here. An entry that is here stays, and counts as kept when it differs. */
function addMissing(mine, theirs, isSame = same) {
  const value = { ...asObject(mine) };
  let added = 0;
  let kept = 0;
  for (const [id, entry] of Object.entries(theirs)) {
    if (!Object.hasOwn(value, id)) {
      value[id] = entry;
      added += 1;
    } else if (!isSame(value[id], entry)) kept += 1;
  }
  return { value, added, kept };
}

const union = (mine, theirs) => {
  const value = strings(mine);
  const fresh = theirs.filter((v) => !value.includes(v));
  return { value: [...value, ...fresh], added: fresh.length };
};

/** Your own decks or labs. Compared as the validator returns them, so field order doesn't matter. */
function ownFiles(key, validate) {
  const valid = (raw) => {
    try {
      return validate(raw);
    } catch {
      return null;
    }
  };
  return {
    key,
    clean: (raw) =>
      cleanMap(raw, (v, id) => {
        const file = valid(v);
        return file?.id === id ? file : null;
      }),
    merge: (mine, theirs) => addMissing(mine, theirs, (a, b) => same(valid(a), b)),
  };
}

/**
 * Paused runs. One that is here stays, unless the file has the same run further on. One whose
 * deck or lab was finished after it started is over, so it doesn't come back.
 */
function pausedRuns({ prefix, isWhole, stateOf, steps, finishedAt }) {
  return {
    prefix,
    clean: (raw) => cleanMap(raw, (v) => (isWhole(v) ? v : null)),
    merge(mine, theirs, context) {
      const value = { ...mine };
      let added = 0;
      let kept = 0;
      for (const [id, run] of Object.entries(theirs)) {
        const here = Object.hasOwn(mine, id) && isWhole(mine[id]) ? mine[id] : null;
        if (here) {
          const isSameRun = stateOf(here).startedAt === stateOf(run).startedAt;
          if (isSameRun && steps(run) > steps(here)) {
            value[id] = run;
            added += 1;
          } else if (!isSameRun) kept += 1;
        } else if (!isLater(finishedAt(context, id), stateOf(run).startedAt)) {
          value[id] = run;
          added += 1;
        }
      }
      return { value, added, kept };
    },
  };
}

/** A builder draft: one per browser, so the one here stays. */
function draft(key, isWhole) {
  return {
    key,
    clean: (raw) => (isWhole(raw) ? [raw, 0] : [null, 1]),
    merge: (mine, theirs) => (mine === null ? { value: theirs, added: 1 } : { value: mine, added: 0, kept: same(mine, theirs) ? 0 : 1 }),
  };
}

const runId = (r) => `${r.deckId} ${r.finishedAt}`;

const pickRun = (r) => {
  const { deckId, deckTitle, score, total, percent, finishedAt, examMinutes, seconds, clocked, categories } = r;
  return { deckId, deckTitle, score, total, percent, finishedAt, examMinutes, seconds, clocked, categories };
};

const history = {
  key: Keys.history,
  isList: true,
  clean(raw) {
    const good = raw.filter(isRun).map((r) => JSON.parse(JSON.stringify(pickRun(r))));
    return [good, raw.length - good.length];
  },
  merge(mine, theirs) {
    const here = Array.isArray(mine) ? mine : [];
    const known = new Set(here.filter(isRun).map(runId));
    const fresh = theirs.filter((r) => !known.has(runId(r)) && known.add(runId(r)));
    if (!fresh.length) return { value: here, added: 0 };
    const when = (r) => Date.parse(r?.finishedAt) || 0;
    const value = [...here, ...fresh].sort((a, b) => when(b) - when(a)).slice(0, HISTORY_LIMIT); // newest first
    return { value, added: fresh.filter((r) => value.includes(r)).length };
  },
};

const flags = {
  key: Keys.flags,
  clean(raw) {
    const value = cleanFlags(raw);
    return [value, sum(raw, (v) => (Array.isArray(v) ? new Set(v).size : 1)) - sum(value, size)];
  },
  merge(mine, theirs) {
    const value = cleanFlags(mine);
    let added = 0;
    for (const [deckId, ids] of Object.entries(theirs)) {
      const both = union(value[deckId], ids);
      value[deckId] = both.value;
      added += both.added;
    }
    return { value, added };
  },
};

const cards = {
  key: Keys.study,
  clean(raw) {
    const value = cleanCards(raw);
    return [value, sum(raw, (v) => (isPlainObject(v) ? size(v) : 1)) - sum(value, size)];
  },
  merge(mine, theirs) {
    const value = cleanCards(mine);
    let added = 0;
    for (const [deckId, deck] of Object.entries(theirs)) {
      const here = { ...value[deckId] };
      for (const [id, card] of Object.entries(deck)) {
        const next = Object.hasOwn(here, id) ? mergeCards(here[id], card) : card;
        if (!Object.hasOwn(here, id) || !same(here[id], next)) added += 1;
        here[id] = next;
      }
      value[deckId] = here;
    }
    return { value, added };
  },
};

const isLabResult = (r) =>
  isPlainObject(r) && [r.attempts, r.completions, r.lastDone, r.total].every(isCount) && (r.best === null || isCount(r.best)) && isTime(r.finishedAt);

const labResults = {
  key: Keys.labResults,
  clean: (raw) =>
    cleanMap(raw, (r) => {
      if (!isLabResult(r)) return null;
      const { attempts, completions, best, lastDone, total, finishedAt } = r;
      return { attempts, completions, best, lastDone, total, finishedAt };
    }),
  merge(mine, theirs) {
    const value = { ...asObject(mine) };
    let added = 0;
    for (const [id, b] of Object.entries(theirs)) {
      const a = Object.hasOwn(value, id) && isLabResult(value[id]) ? value[id] : null;
      const times = [a?.best, b.best].filter(isCount);
      const next = !a
        ? b
        : {
            ...(isLater(b.finishedAt, a.finishedAt) ? b : a), // the last run
            attempts: Math.max(a.attempts, b.attempts),
            completions: Math.max(a.completions, b.completions),
            best: times.length ? Math.min(...times) : null,
          };
      if (a && Object.keys(next).every((k) => next[k] === a[k])) continue;
      value[id] = next;
      added += 1;
    }
    return { value, added };
  },
};

const speedrun = {
  key: Keys.speedrun,
  clean(raw) {
    const value = loadBoards(raw);
    return [value, sum(raw.boards, (v) => (Array.isArray(v) ? v.length : 1)) - sum(value.boards, size)];
  },
  merge(mine, theirs) {
    const here = loadBoards(mine);
    const boards = { ...here.boards };
    let added = 0;
    for (const [id, runs] of Object.entries(theirs.boards)) {
      const left = (boards[id] ?? []).map((r) => JSON.stringify(r));
      // Two runs may look the same, so each one here accounts for one in the file.
      const fresh = runs.filter((r) => {
        const at = left.indexOf(JSON.stringify(r));
        if (at >= 0) left.splice(at, 1);
        return at < 0;
      });
      const board = loadBoards({ boards: { [id]: [...(boards[id] ?? []), ...fresh] } }).boards[id]; // sorted and cut to size
      const had = (boards[id] ?? []).length;
      if (!same(board, boards[id])) added += Math.max(1, board.length - had);
      boards[id] = board;
    }
    return { value: { name: isPlainObject(mine) ? here.name : theirs.name, boards }, added };
  },
};

const sql = {
  key: Keys.sqlConsole,
  clean(raw) {
    const solved = strings(raw.solved);
    const [drafts, dropped] = cleanMap(asObject(raw.drafts), (v) => (typeof v === 'string' ? v : null));
    return [{ solved, drafts }, dropped + size(raw.solved) - solved.length];
  },
  merge(mine, theirs) {
    const solved = union(mine?.solved, theirs.solved);
    const drafts = addMissing(mine?.drafts, theirs.drafts);
    return { value: { solved: solved.value, drafts: drafts.value }, added: solved.added };
  },
};

const data = {
  key: Keys.dataDashboard,
  clean(raw) {
    const solved = strings(raw.solved);
    return [{ solved }, size(raw.solved) - solved.length];
  },
  merge(mine, theirs) {
    const { value, added } = union(mine?.solved, theirs.solved);
    return { value: { solved: value }, added };
  },
};

/** The theme and the shortcuts switch: what was chosen here stays. */
const settings = {
  key: Keys.settings,
  clean(raw) {
    const value = cleanSettings(raw);
    return [value, size(raw) - size(value)];
  },
  merge: (mine, theirs) => addMissing(cleanSettings(mine), theirs),
};

const isText = (v) => ['string', 'boolean', 'number'].includes(typeof v) || v === null;
/** The deck builder opens its draft as it is, so every field must be what its form expects. */
const isDraftQuestion = (q) =>
  isPlainObject(q) &&
  typeof q.type === 'string' &&
  Array.isArray(q.choices) &&
  q.choices.every((c) => isPlainObject(c) && Object.values(c).every(isText)) &&
  Object.entries(q).every(
    ([k, v]) => k === 'choices' || isText(v) || (Array.isArray(v) && v.every(isText)) || (isPlainObject(v) && Object.values(v).every(isText)),
  );
const isDeckDraft = (d) =>
  isPlainObject(d) && Array.isArray(d.questions) && d.questions.every(isDraftQuestion) && Object.entries(d).every(([k, v]) => k === 'questions' || isText(v));

/** The order matters: a paused run is checked against the merged history and lab results. */
export const SECTIONS = Object.freeze({
  decks: ownFiles(Keys.customDecks, validateDeck),
  labs: ownFiles(Keys.customLabs, validateLab),
  history,
  flags,
  cards,
  labResults,
  quizRuns: pausedRuns({
    prefix: Keys.session(''),
    isWhole: (r) => isPlainObject(r) && Array.isArray(r.order) && Array.isArray(r.responses) && isTime(r.startedAt),
    stateOf: (r) => r,
    steps: (r) => r.responses.length,
    finishedAt: (context, id) => context.history.find((r) => r?.deckId === id)?.finishedAt,
  }),
  labRuns: pausedRuns({
    prefix: Keys.lab(''),
    isWhole: (r) =>
      isPlainObject(r) &&
      isPlainObject(r.session) &&
      Array.isArray(r.session.done) &&
      Array.isArray(r.session.history) &&
      isTime(r.session.startedAt) &&
      Number.isFinite(r.elapsed) &&
      r.elapsed >= 0,
    stateOf: (r) => r.session,
    steps: (r) => r.session.history.length,
    finishedAt: (context, id) => asObject(context.labResults)[id]?.finishedAt,
  }),
  speedrun,
  sql,
  data,
  deckDraft: draft(Keys.builderDraft, isDeckDraft),
  labDraft: draft(Keys.labDraft, isPlainObject), // the lab builder repairs its own (repairDraft)
  settings,
});

function readSection(store, { key, prefix }) {
  if (key) return store.get(key, null);
  return Object.fromEntries(store.keys(prefix).map((k) => [k.slice(prefix.length), store.get(k)]));
}

/** Everything that is saved, as the `saved` part of a backup file. Parts with nothing in them are left out. */
export function readSaved(store) {
  const out = {};
  for (const [name, section] of Object.entries(SECTIONS)) {
    const value = readSection(store, section);
    const isRight = section.isList ? Array.isArray(value) : isPlainObject(value);
    if (isRight && size(value)) out[name] = value;
  }
  return out;
}

/**
 * Check the `saved` part of a file (undefined in files from before 1.24.11).
 * Returns { saved, dropped, issues }: `dropped` counts damaged entries that were left out.
 */
export function checkSaved(raw) {
  const issues = [];
  const saved = {};
  let dropped = 0;
  if (raw === undefined) return { saved, dropped, issues };
  if (!isPlainObject(raw)) return { saved, dropped, issues: [{ path: 'saved', message: 'must be an object' }] };
  for (const [name, value] of Object.entries(raw)) {
    const section = Object.hasOwn(SECTIONS, name) ? SECTIONS[name] : null;
    if (!section) issues.push({ path: `saved.${name}`, message: 'is not known to this version of SparkQuill' });
    else if (section.isList ? !Array.isArray(value) : !isPlainObject(value)) {
      issues.push({ path: `saved.${name}`, message: `must be ${section.isList ? 'a list' : 'an object'}` });
    } else {
      const [good, bad] = section.clean(value);
      if (good !== null) saved[name] = good;
      dropped += bad;
    }
  }
  return { saved, dropped, issues };
}

/**
 * Merge checked data into what the store has, without saving it. Returns { values, added, kept }:
 * `values` holds the storage keys that change, `added` how many entries of each section are new or
 * newer, and `kept` how many differ from the file but stayed as they are here.
 */
export function mergeSaved(store, saved) {
  const values = {};
  const added = {};
  const kept = {};
  const context = { history: store.get(Keys.history, []) ?? [], labResults: store.get(Keys.labResults, {}) };
  if (!Array.isArray(context.history)) context.history = [];
  for (const [name, section] of Object.entries(SECTIONS)) {
    if (!Object.hasOwn(saved, name)) continue;
    const mine = readSection(store, section);
    const merged = section.merge(mine, saved[name], context);
    if (merged.added) added[name] = merged.added;
    if (merged.kept) kept[name] = merged.kept;
    if (name in context) context[name] = merged.value;
    if (section.key) {
      if (!same(mine, merged.value)) values[section.key] = merged.value;
    } else {
      for (const [id, run] of Object.entries(merged.value)) if (!same(mine[id], run)) values[section.prefix + id] = run;
    }
  }
  return { values, added, kept };
}

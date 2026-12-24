/**
 * Safe, namespaced wrapper around localStorage.
 *
 * - Works when localStorage is missing or blocked (private mode, sandboxed
 *   iframes): falls back to an in-memory store and reports it once.
 * - Corrupt JSON is removed and reported instead of crashing the page.
 * - Quota errors become StorageError(SQ_STORAGE_QUOTA).
 */
import { StorageError, ErrorCode } from './errors.js';
import { localDay, normaliseProfile, recordAchievements, recordLab, recordLesson, recordQuiz, recordSpeedrun, recordTopics } from './gamify.js';
import { normaliseAcademy } from './academy.js';
import { NAMESPACE } from './site.js';

export { NAMESPACE };

export const Keys = Object.freeze({
  customDecks: 'custom-decks',
  history: 'history',
  flags: 'flags',
  study: 'study',
  session: (deckId) => `session:${deckId}`,
  builderDraft: 'builder-draft',
  lab: (labId) => `lab:${labId}`,
  labResults: 'lab-results',
  customLabs: 'custom-labs',
  labDraft: 'lab-draft',
  profile: 'profile',
  academy: 'academy',
  sqlConsole: 'sql-console',
  dataDashboard: 'data-dashboard',
  speedrun: 'speedrun',
  settings: 'settings',
});

export const HISTORY_LIMIT = 500;

class MemoryBackend {
  constructor() {
    this.map = new Map();
  }
  getItem(k) {
    return this.map.has(k) ? this.map.get(k) : null;
  }
  setItem(k, v) {
    this.map.set(k, String(v));
  }
  removeItem(k) {
    this.map.delete(k);
  }
  get length() {
    return this.map.size;
  }
  key(i) {
    return [...this.map.keys()][i] ?? null;
  }
}

/**
 * @param {object} [options]
 * @param {Storage} [options.backend]  Defaults to globalThis.localStorage.
 * @param {(err: StorageError) => void} [options.onWarning]  Called for non-fatal problems.
 */
export function createStore({ backend, onWarning = () => {} } = {}) {
  let store = backend;
  let persistent = true;
  if (store === undefined) {
    try {
      store = globalThis.localStorage;
      const probe = `${NAMESPACE}__probe__`;
      store.setItem(probe, '1');
      store.removeItem(probe);
    } catch (err) {
      store = null;
      onWarning(new StorageError('Browser storage is unavailable.', { cause: err }));
    }
  }
  if (!store) {
    store = new MemoryBackend();
    persistent = false;
  }

  return {
    get persistent() {
      return persistent;
    },

    get(key, fallback = null) {
      let raw;
      try {
        raw = store.getItem(NAMESPACE + key);
      } catch (err) {
        onWarning(new StorageError(`Could not read "${key}".`, { cause: err }));
        return fallback;
      }
      if (raw === null || raw === undefined) return fallback;
      try {
        return JSON.parse(raw);
      } catch (err) {
        try {
          store.removeItem(NAMESPACE + key);
        } catch {
          /* ignore */
        }
        onWarning(
          new StorageError(`Saved data for "${key}" was corrupt and has been cleared.`, {
            code: ErrorCode.STORAGE_CORRUPT,
            hint: '',
            cause: err,
          }),
        );
        return fallback;
      }
    },

    set(key, value) {
      let raw;
      try {
        raw = JSON.stringify(value);
      } catch (err) {
        throw new StorageError(`Could not serialise "${key}".`, { code: ErrorCode.STORAGE_CORRUPT, hint: '', cause: err });
      }
      try {
        store.setItem(NAMESPACE + key, raw);
      } catch (err) {
        const quota = err && (err.name === 'QuotaExceededError' || err.code === 22 || err.code === 1014);
        throw new StorageError(quota ? 'Browser storage is full.' : `Could not save "${key}".`, {
          code: quota ? ErrorCode.STORAGE_QUOTA : ErrorCode.STORAGE_UNAVAILABLE,
          hint: quota ? 'Delete some custom decks or export them, then try again.' : undefined,
          cause: err,
        });
      }
    },

    /** Save several values or none: when one doesn't fit, what was there before is put back. */
    setAll(values) {
      const before = Object.keys(values).map((key) => [key, store.getItem(NAMESPACE + key)]);
      try {
        for (const [key, value] of Object.entries(values)) this.set(key, value);
      } catch (err) {
        for (const [key] of before) store.removeItem(NAMESPACE + key); // make room first
        for (const [key, raw] of before) if (raw !== null) store.setItem(NAMESPACE + key, raw);
        throw err;
      }
    },

    /** Every saved key that starts with `prefix`, sorted. */
    keys(prefix = '') {
      const out = [];
      try {
        for (let i = 0; i < store.length; i += 1) {
          const key = store.key(i);
          if (key.startsWith(NAMESPACE + prefix)) out.push(key.slice(NAMESPACE.length));
        }
      } catch (err) {
        onWarning(new StorageError('Could not list the saved data.', { cause: err }));
      }
      return out.sort();
    },

    remove(key) {
      try {
        store.removeItem(NAMESPACE + key);
      } catch (err) {
        onWarning(new StorageError(`Could not remove "${key}".`, { cause: err }));
      }
    },
  };
}

/**
 * Append a result summary to history (newest first, capped). `answers` (from QuizSession.results)
 * adds the score per category as [right, answered] and the time spent, for the statistics page.
 */
export function recordResult(store, results) {
  const history = Array.isArray(store.get(Keys.history, [])) ? store.get(Keys.history, []) : [];
  const entry = {
    deckId: results.deckId,
    deckTitle: results.deckTitle,
    score: results.score,
    total: results.total,
    percent: results.percent,
    finishedAt: results.finishedAt || new Date().toISOString(),
  };
  if (results.examMinutes) entry.examMinutes = results.examMinutes;
  if (results.answers) {
    const clocked = results.answers.filter((a) => a.seconds !== null);
    entry.seconds = Math.round(clocked.reduce((n, a) => n + a.seconds, 0));
    entry.clocked = clocked.length;
    entry.categories = {};
    for (const a of results.answers) {
      const tally = (entry.categories[a.question.category || 'General'] ??= [0, 0]);
      tally[1] += 1;
      if (a.isCorrect) tally[0] += 1;
    }
  }
  const next = [entry, ...history].slice(0, HISTORY_LIMIT);
  store.set(Keys.history, next);
  return next;
}

/** Best and latest score per deck id. */
export function summariseHistory(history) {
  const out = {};
  for (const h of Array.isArray(history) ? history : []) {
    if (!h || typeof h.deckId !== 'string' || typeof h.percent !== 'number') continue;
    const s = (out[h.deckId] ??= { best: h.percent, last: h.percent, attempts: 0 });
    s.attempts += 1;
    s.best = Math.max(s.best, h.percent);
  }
  return out;
}

/**
 * Remember a finished Terminal Lab: attempts, completions and the best (lowest)
 * completion time in whole seconds. Returns the updated entry.
 */
export function recordLabResult(store, results, seconds) {
  const all = store.get(Keys.labResults, {});
  const map = all && typeof all === 'object' && !Array.isArray(all) ? all : {};
  const prev = map[results.labId] && typeof map[results.labId] === 'object' ? map[results.labId] : {};
  const secs = Number.isFinite(seconds) && seconds >= 0 ? Math.round(seconds) : null;
  const entry = {
    attempts: (Number.isInteger(prev.attempts) ? prev.attempts : 0) + 1,
    completions: (Number.isInteger(prev.completions) ? prev.completions : 0) + (results.complete ? 1 : 0),
    best: Number.isInteger(prev.best) ? prev.best : null,
    lastDone: results.done,
    total: results.total,
    finishedAt: results.finishedAt || new Date().toISOString(),
  };
  if (results.complete && secs !== null && (entry.best === null || secs < entry.best)) entry.best = secs;
  map[results.labId] = entry;
  store.set(Keys.labResults, map);
  return entry;
}

/** The saved XP profile (cleaned; an empty one if there is none). */
export function loadProfile(store) {
  return normaliseProfile(store.get(Keys.profile, null));
}

/** Add a lab run to the saved profile. Returns the award (XP, parts, new badges, rank, streak). */
export function awardLab(store, lab, results, seconds, today = localDay()) {
  const [profile, award] = recordLab(loadProfile(store), lab, results, seconds, today);
  store.set(Keys.profile, profile);
  return award;
}

/** Add a finished quiz to the saved profile. Returns the award. */
export function awardQuiz(store, correct, total, today = localDay()) {
  const [profile, award] = recordQuiz(loadProfile(store), correct, total, today);
  store.set(Keys.profile, profile);
  return award;
}

/** Add a finished speed run to the saved profile. Returns the award. */
export function awardSpeedrun(store, results, today = localDay()) {
  const [profile, award] = recordSpeedrun(loadProfile(store), results.solved, results.clean, today);
  store.set(Keys.profile, profile);
  return award;
}

/** Add a finished Academy lesson to the saved profile. Returns the award (0 XP if it was done before). */
export function awardLesson(store, key, today = localDay()) {
  const [profile, award] = recordLesson(loadProfile(store), key, today);
  store.set(Keys.profile, profile);
  return award;
}

/** Save the levels reached in exam topics, as { "ccna/1.1": 2 }. Returns the award. */
export function awardTopics(store, levels) {
  const [profile, award] = recordTopics(loadProfile(store), levels);
  store.set(Keys.profile, profile);
  return award;
}

/** Unlock achievements, given as { "<set>/<id>": XP }. Returns the award. */
export function awardAchievements(store, earned, today = localDay()) {
  const [profile, award] = recordAchievements(loadProfile(store), earned, today);
  store.set(Keys.profile, profile);
  return award;
}

/** Remember that something was done once, for the achievements that need it (ACTIONS in sparkquill.achievements). True the first time. */
export function recordAction(store, id) {
  const profile = loadProfile(store);
  if (profile.actions.includes(id)) return false;
  store.set(Keys.profile, normaliseProfile({ ...profile, actions: [...profile.actions, id] }));
  return true;
}

/** Save the XP profile (cleaned first). */
export function saveProfile(store, profile) {
  store.set(Keys.profile, normaliseProfile(profile));
}

/** Saved Academy done marks and notes (cleaned; an empty state if there are none). */
export function loadAcademy(store) {
  return normaliseAcademy(store.get(Keys.academy, null));
}

/** Save Academy done marks and notes. */
export function saveAcademy(store, state) {
  store.set(Keys.academy, normaliseAcademy(state));
}

/**
 * Achievements: what finishing tracks, labs, quizzes and exams unlocks. The build writes
 * achievements/index.json from the sets in achievements/ (see sparkquill.achievements, which
 * checks them). No DOM.
 *
 * Everything is worked out from what the browser keeps anyway, so work done before an achievement
 * existed counts too. The profile saves the day each one was unlocked, and it stays unlocked when
 * a track or an exam grows.
 */
import { AchievementsError } from './errors.js';
import { fetchJson } from './decks.js';
import { isPlainObject } from './schema.js';
import { loadBoards } from './speedrun.js';
import { readRuns } from './stats.js';
import { Keys, awardAchievements, loadProfile } from './storage.js';

export const ACHIEVEMENTS_FORMAT = 'sparkquill.achievement-index/1';

const isStrings = (v) => Array.isArray(v) && v.every((s) => typeof s === 'string');
const isCheck = (c) => isPlainObject(c) && isStrings(c.keys) && c.keys.length > 0 && [c.type, c.text, c.url].every((s) => typeof s === 'string');
const isEntry = (a) => isPlainObject(a) && typeof a.id === 'string' && Array.isArray(a.checks) && a.checks.length > 0 && a.checks.every(isCheck);

/** The index: { groups, tiers, sets }. */
export async function loadAchievements({ base = '', ...opts } = {}) {
  const raw = await fetchJson(`${base}achievements/index.json`, opts);
  const isFine =
    isPlainObject(raw) &&
    raw.schema === ACHIEVEMENTS_FORMAT &&
    [raw.groups, raw.tiers, raw.sets].every(Array.isArray) &&
    raw.sets.every((s) => isPlainObject(s) && Array.isArray(s.achievements) && s.achievements.every(isEntry));
  if (!isFine) throw new AchievementsError('The list of achievements is damaged.');
  return raw;
}

/** What the browser has saved, in the shape the checks look things up in. */
export function achievementState(store) {
  const profile = loadProfile(store);
  const solved = (key) => {
    const saved = store.get(key, null)?.solved;
    return new Set(isStrings(saved) ? saved : []);
  };
  const quizzes = new Map();
  for (const run of readRuns(store.get(Keys.history, []))) quizzes.set(run.deckId, [...(quizzes.get(run.deckId) ?? []), run]);
  return {
    lesson: new Set(profile.lessons),
    lab: new Set(profile.cleared),
    action: new Set(profile.actions),
    sql: solved(Keys.sqlConsole),
    data: solved(Keys.dataDashboard),
    topics: profile.topics,
    boards: loadBoards(store.get(Keys.speedrun, null)).boards,
    quizzes,
    totals: { labs: profile.cleared.length, lessons: profile.lessons.length, quizzes: profile.quizzes, streak: profile.streak.best },
  };
}

/** Whether `state` has one key of a check. */
const HAS = {
  lesson: (state, key) => state.lesson.has(key),
  lab: (state, key) => state.lab.has(key),
  action: (state, key) => state.action.has(key),
  sql: (state, key) => state.sql.has(key),
  data: (state, key) => state.data.has(key),
  topic: (state, key, check) => (Object.hasOwn(state.topics, key) ? state.topics[key] : 0) >= check.value,
  quiz: (state, key, check) => (state.quizzes.get(key) ?? []).some((run) => run.percent >= check.value && run.total >= check.least),
  speedrun: (state, key, check) => (Object.hasOwn(state.boards, key) ? state.boards[key] : []).some((run) => run.solved >= check.value),
};

/** How far one check is: { done, of, isMet }. A kind this version doesn't know is never met. */
export function checkProgress(check, state) {
  const of = check.type === 'total' ? check.value : check.keys.length;
  const has = Object.hasOwn(HAS, check.type) ? HAS[check.type] : () => false;
  const done = check.type === 'total' ? Math.min(of, state.totals[check.keys[0]] ?? 0) : check.keys.filter((key) => has(state, key, check)).length;
  return { done, of, isMet: done >= of };
}

/**
 * Every achievement with its progress, as a flat list in page order. `share` runs from 0 to 1 (each
 * check counts the same), `day` is the day it was unlocked or null, and `isReached` says that
 * nothing is missing, unlocked or not.
 */
export function achievementProgress(index, state, unlocked) {
  return index.sets.flatMap((set) =>
    set.achievements.map((a) => {
      const key = `${set.id}/${a.id}`;
      const checks = a.checks.map((check) => ({ ...check, ...checkProgress(check, state) }));
      const day = Object.hasOwn(unlocked, key) ? unlocked[key] : null;
      return {
        ...a,
        key,
        set,
        checks,
        day,
        isReached: checks.every((c) => c.isMet),
        share: checks.reduce((n, c) => n + c.done / c.of, 0) / checks.length,
      };
    }),
  );
}

/** The locked achievements you have started, the closest to done first. */
export function nextUp(list, count) {
  return list
    .filter((a) => !a.day && a.share > 0)
    .sort((a, b) => b.share - a.share)
    .slice(0, count);
}

/** Unlock everything that is reached. Returns { award, earned }, or null when nothing is new. */
export function unlockReached(store, index) {
  const list = achievementProgress(index, achievementState(store), loadProfile(store).achievements);
  const earned = list.filter((a) => a.isReached && !a.day);
  if (!earned.length) return null;
  return { earned, award: awardAchievements(store, Object.fromEntries(earned.map((a) => [a.key, a.xp]))) };
}

/** After a run, a lab or a lesson: unlock what it reached. `base` leads to the site root. */
export async function checkAchievements(store, opts = {}) {
  return unlockReached(store, await loadAchievements(opts));
}

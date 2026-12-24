/**
 * XP, ranks, badges and streaks: the game layer on top of quizzes and Terminal Labs.
 *
 * Mirrors src/sparkquill/gamify.py (see it for the scoring rules), and
 * tests/fixtures/gamify.json keeps the two identical. Pure functions: each
 * takes a profile and returns a new one. No DOM.
 */
import { InvalidArgumentError } from './errors.js';
import { isPlainObject } from './schema.js';

export const PROFILE_VERSION = 1;

/** XP needed for each rank, lowest first. */
export const RANKS = Object.freeze([
  [0, 'Newbie'],
  [100, 'Script runner'],
  [300, 'Operator'],
  [700, 'Specialist'],
  [1500, 'Engineer'],
  [3000, 'Architect'],
  [6000, 'Root'],
]);

export const OBJECTIVE_XP = Object.freeze({ entry: 10, intermediate: 15, advanced: 20, expert: 25 });
export const NO_HINTS_XP = 20;
export const CLEAN_RUN_XP = 15;
export const BEAT_CLOCK_XP = 25;
export const REPLAY_PERCENT = 25;
export const QUIZ_XP_PER_CORRECT = 2;
export const PERFECT_QUIZ_XP = 10;
export const PERFECT_QUIZ_MIN = 5;
export const LESSON_XP = 10;
export const SPEEDRUN_XP_PER_RUNG = 2;
/**
 * The levels of an exam topic, from 1: [name, what it takes, XP]. core/exams.js works the level
 * out from the answers and labs.
 */
export const TOPIC_LEVELS = Object.freeze([
  ['Covered', 'Answer every question of the topic and clear its labs', 25],
  ['Understood', 'Covered, and your last answer is right on 80% of the questions', 50],
  ['Mastered', 'Covered, and 80% of the questions right again on later days', 100],
]);
/** Exam topic keys: `<exam>/<topic>`. */
export const TOPIC_KEY = /^[a-z0-9][a-z0-9-]*\/[a-z0-9][a-z0-9.-]*$/;
/** Academy lesson keys: `<section>/<slug>`. */
export const LESSON_KEY = /^[a-z0-9][a-z0-9-]*\/[a-z0-9][a-z0-9-]*$/;

/** Achievement keys: `<set>/<id>` (see core/achievements.js). */
export const ACHIEVEMENT_KEY = /^[a-z0-9][a-z0-9-]*\/[a-z0-9][a-z0-9-]*$/;

/** Every badge, in display order: [id, name, how to earn it]. */
export const BADGES = Object.freeze([
  ['first-root', 'First root', 'Clear any lab'],
  ['no-hints', 'No hints needed', 'Clear a lab without a hint'],
  ['clean-run', 'Clean run', 'Clear a lab without a wrong command'],
  ['beat-the-clock', 'Beat the clock', 'Clear a timed lab in under half its time'],
  ['polyglot', 'Polyglot', 'Clear labs in 3 different shells or languages'],
  ['cross-platform', 'Cross-platform', 'Clear a Linux, a macOS and a Windows lab'],
  ['code-runner', 'Code runner', 'Clear a Python, a C# and a Rust lab'],
  ['lab-regular', 'Lab regular', 'Clear 10 different labs'],
  ['flawless', 'Flawless', 'Score 100% on a quiz of 10 or more questions'],
  ['on-a-roll', 'On a roll', 'Study 3 days in a row'],
  ['week-streak', 'Week streak', 'Study 7 days in a row'],
  ['first-lesson', 'Class is in', 'Finish an Academy lesson'],
  ['bookworm', 'Bookworm', 'Finish 10 Academy lessons'],
  ['speed-demon', 'Speed demon', 'Finish a speed-run ladder without losing a life'],
  ['on-the-map', 'On the map', 'Cover an exam topic: every question answered, every lab cleared'],
  ['it-clicked', 'It clicked', 'Understand an exam topic: cover it with 80% right'],
  ['burned-in', 'Burned in', 'Master an exam topic: 80% right again on later days'],
  ['cartographer', 'Cartographer', 'Understand 10 exam topics'],
]);
export const BADGE_IDS = Object.freeze(BADGES.map((b) => b[0]));

/** An empty profile. */
export function newProfile() {
  return {
    version: PROFILE_VERSION,
    xp: 0,
    cleared: [],
    shells: [],
    platforms: [],
    quizzes: 0,
    streak: { days: 0, best: 0, last: null },
    badges: [],
    lessons: [],
    topics: {},
    achievements: {},
    actions: [],
  };
}

function strings(value, allowed = null) {
  if (!Array.isArray(value)) return [];
  const out = [];
  for (const v of value) {
    if (typeof v === 'string' && v && v.length <= 64 && !out.includes(v) && (allowed === null || allowed.includes(v))) out.push(v);
  }
  return out;
}

function count(value) {
  return Number.isInteger(value) && value >= 0 ? value : 0;
}

function dayNumber(iso) {
  return Date.parse(`${iso}T00:00:00Z`) / 86400000;
}

/** A real calendar date YYYY-MM-DD from 1970 on, or null. */
function day(value) {
  if (typeof value !== 'string' || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value) || value < '1970') return null;
  const d = new Date(`${value}T00:00:00Z`);
  return Number.isNaN(d.getTime()) || d.toISOString().slice(0, 10) !== value ? null : value;
}

/** The player's local date as YYYY-MM-DD. */
export function localDay(now = new Date()) {
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
}

/** Clean a stored profile: anything missing or damaged falls back to its empty value. */
export function normaliseProfile(raw) {
  const p = newProfile();
  if (!isPlainObject(raw) || raw.version !== PROFILE_VERSION) return p;
  p.xp = count(raw.xp);
  p.cleared = strings(raw.cleared);
  p.shells = strings(raw.shells);
  p.platforms = strings(raw.platforms);
  p.quizzes = count(raw.quizzes);
  const s = isPlainObject(raw.streak) ? raw.streak : {};
  p.streak = { days: count(s.days), best: count(s.best), last: day(s.last) };
  p.badges = strings(raw.badges, BADGE_IDS);
  p.lessons = strings(raw.lessons).filter((k) => LESSON_KEY.test(k));
  p.topics = Object.fromEntries(Object.entries(isPlainObject(raw.topics) ? raw.topics : {}).filter(([k, v]) => isTopic(k, v)));
  p.achievements = Object.fromEntries(Object.entries(isPlainObject(raw.achievements) ? raw.achievements : {}).filter(([k, v]) => isAchievement(k) && day(v)));
  p.actions = strings(raw.actions);
  return p;
}

const isAchievement = (key) => key.length <= 64 && ACHIEVEMENT_KEY.test(key);

const isTopic = (key, level) => key.length <= 64 && TOPIC_KEY.test(key) && Number.isInteger(level) && level >= 1 && level <= TOPIC_LEVELS.length;

/**
 * Combine two profiles, for importing a backup: nothing earned on either side
 * is lost. Mirrors sparkquill.gamify.merge_profiles.
 */
export function mergeProfiles(current, incoming) {
  const a = normaliseProfile(current);
  const b = normaliseProfile(incoming);
  const p = normaliseProfile(a);
  p.xp = Math.max(a.xp, b.xp);
  p.quizzes = Math.max(a.quizzes, b.quizzes);
  for (const k of ['cleared', 'shells', 'platforms', 'badges', 'lessons', 'actions']) p[k] = [...a[k], ...b[k].filter((v) => !a[k].includes(v))];
  for (const [k, level] of Object.entries(b.topics)) p.topics[k] = Math.max(a.topics[k] ?? 0, level);
  for (const [k, when] of Object.entries(b.achievements)) {
    if (!a.achievements[k] || when < a.achievements[k]) p.achievements[k] = when;
  }
  const sa = a.streak;
  const sb = b.streak;
  const newer = (sb.last || '') > (sa.last || '') || (sb.last === sa.last && sb.days > sa.days) ? sb : sa;
  p.streak = { days: newer.days, best: Math.max(sa.best, sb.best, newer.days), last: newer.last };
  return p;
}

/** The rank for an XP total: { level, name, floor, next, progress }. */
export function rank(xp) {
  xp = count(xp);
  let level = 0;
  RANKS.forEach(([floor], i) => {
    if (xp >= floor) level = i;
  });
  const [floor, name] = RANKS[level];
  const next = level + 1 < RANKS.length ? RANKS[level + 1][0] : null;
  const progress = next === null ? 100 : Math.floor(((xp - floor) * 100) / (next - floor));
  return { level: level + 1, name, floor, next, progress };
}

/** Cleared a timed lab in under half its time limit. */
export function beatTheClock(lab, results, seconds) {
  const limit = lab.timeLimit;
  if (!limit || !results.complete || results.timedOut || results.timed === false) return false;
  return typeof seconds === 'number' && Number.isFinite(seconds) && seconds >= 0 && seconds * 2 < limit;
}

/** XP for one lab run: { xp, parts: [{ label, xp }], replay }. */
export function labXp(lab, results, seconds = null, { replay = false } = {}) {
  const per = OBJECTIVE_XP[lab.difficulty || 'entry'] || OBJECTIVE_XP.entry;
  const done = count(results.done);
  const parts = [];
  if (done) parts.push({ label: `${done} objective${done !== 1 ? 's' : ''} × ${per}`, xp: done * per });
  if (results.complete) {
    parts.push({ label: 'Lab cleared', xp: Math.floor((done * per) / 2) });
    if (count(results.hints) === 0) parts.push({ label: 'No hints', xp: NO_HINTS_XP });
    if (count(results.misses) === 0) parts.push({ label: 'Clean run', xp: CLEAN_RUN_XP });
    if (beatTheClock(lab, results, seconds)) parts.push({ label: 'Beat the clock', xp: BEAT_CLOCK_XP });
  }
  let total = parts.reduce((n, p) => n + p.xp, 0);
  if (replay && total) total = Math.floor((total * REPLAY_PERCENT) / 100);
  return { xp: total, parts, replay: Boolean(replay) };
}

/** XP for a finished quiz. */
export function quizXp(correct, total) {
  correct = count(correct);
  total = count(total);
  const parts = [];
  if (correct) parts.push({ label: `${correct} correct × ${QUIZ_XP_PER_CORRECT}`, xp: correct * QUIZ_XP_PER_CORRECT });
  if (total >= PERFECT_QUIZ_MIN && correct === total) parts.push({ label: 'Perfect score', xp: PERFECT_QUIZ_XP });
  return { xp: parts.reduce((n, p) => n + p.xp, 0), parts, replay: false };
}

function nextStreak(streak, today) {
  if (streak.last === today) return streak;
  let days = 1;
  if (streak.last !== null && dayNumber(today) - dayNumber(streak.last) === 1) days = streak.days + 1;
  return { days, best: Math.max(streak.best, days), last: today };
}

function earned(p, event) {
  const have = [];
  const cleared = Boolean(event.cleared);
  if (p.cleared.length) have.push('first-root');
  if (cleared && event.hints === 0) have.push('no-hints');
  if (cleared && event.misses === 0) have.push('clean-run');
  if (cleared && event.beatClock) have.push('beat-the-clock');
  if (p.shells.length >= 3) have.push('polyglot');
  if (['linux', 'macos', 'windows'].every((x) => p.platforms.includes(x))) have.push('cross-platform');
  if (['python', 'csharp', 'rust'].every((x) => p.shells.includes(x))) have.push('code-runner');
  if (p.cleared.length >= 10) have.push('lab-regular');
  if (event.flawless) have.push('flawless');
  if (p.streak.days >= 3) have.push('on-a-roll');
  if (p.streak.days >= 7) have.push('week-streak');
  if (p.lessons.length) have.push('first-lesson');
  if (p.lessons.length >= 10) have.push('bookworm');
  if (event.cleanSpeedrun) have.push('speed-demon');
  const levels = Object.values(p.topics);
  if (levels.length) have.push('on-the-map');
  if (levels.some((n) => n >= 2)) have.push('it-clicked');
  if (levels.some((n) => n >= 3)) have.push('burned-in');
  if (levels.filter((n) => n >= 2).length >= 10) have.push('cartographer');
  return have;
}

function finish(before, p, award, event) {
  p.xp += award.xp;
  const fresh = earned(p, event).filter((b) => !p.badges.includes(b));
  p.badges = BADGE_IDS.filter((b) => p.badges.includes(b) || fresh.includes(b));
  const rBefore = rank(before.xp);
  const rAfter = rank(p.xp);
  return [p, { ...award, badges: fresh, rank: rAfter, rankUp: rAfter.level > rBefore.level, streak: p.streak.days }];
}

/**
 * Add a lab run to a profile. Returns [newProfile, award].
 * @param {string} today The player's local date, YYYY-MM-DD (see localDay).
 */
export function recordLab(profile, lab, results, seconds, today) {
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  p.streak = nextStreak(p.streak, day(today) || localDay());
  const cleared = Boolean(results.complete);
  const award = labXp(lab, results, seconds, { replay: cleared && p.cleared.includes(lab.id) });
  if (cleared) {
    for (const [key, value] of [
      ['cleared', lab.id],
      ['shells', lab.shell],
      ['platforms', lab.platform],
    ]) {
      if (!p[key].includes(value)) p[key].push(value);
    }
  }
  const event = { cleared, hints: count(results.hints), misses: count(results.misses), beatClock: beatTheClock(lab, results, seconds) };
  return finish(before, p, award, event);
}

/** Add a finished quiz to a profile. Returns [newProfile, award]. */
export function recordQuiz(profile, correct, total, today) {
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  p.streak = nextStreak(p.streak, day(today) || localDay());
  p.quizzes += 1;
  const award = quizXp(correct, total);
  const event = { flawless: count(total) >= 10 && count(correct) === count(total) };
  return finish(before, p, award, event);
}

/** The running streak in days as of `today`: 0 once a whole day has gone by without studying. */
export function streakDays(profile, today = localDay()) {
  const { streak } = normaliseProfile(profile);
  const now = day(today);
  if (streak.last === null || now === null) return 0;
  return dayNumber(now) - dayNumber(streak.last) <= 1 ? streak.days : 0;
}

/**
 * Add a speed run to a profile. Returns [newProfile, award]. `solved` counts the commands
 * answered right; `clean` is a whole ladder on the clock without losing a life.
 */
export function recordSpeedrun(profile, solved, clean, today) {
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  p.streak = nextStreak(p.streak, day(today) || localDay());
  solved = count(solved);
  const xp = solved * SPEEDRUN_XP_PER_RUNG;
  const parts = solved ? [{ label: `${solved} command${solved !== 1 ? 's' : ''} × ${SPEEDRUN_XP_PER_RUNG}`, xp }] : [];
  return finish(before, p, { xp, parts, replay: false }, { cleanSpeedrun: clean === true });
}

/**
 * Mark an Academy lesson done. Returns [newProfile, award] like recordLab.
 * Only the first time earns XP; marking it again is a replay worth 0.
 */
export function recordLesson(profile, key, today) {
  if (typeof key !== 'string' || key.length > 64 || !LESSON_KEY.test(key)) {
    throw new InvalidArgumentError(`Not a lesson key: ${JSON.stringify(key)}.`, { hint: 'Lesson keys look like sentinel/s02-parsing-log-lines.' });
  }
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  p.streak = nextStreak(p.streak, day(today) || localDay());
  const replay = p.lessons.includes(key);
  const parts = replay ? [] : [{ label: 'Lesson done', xp: LESSON_XP }];
  if (!replay) p.lessons.push(key);
  const award = { xp: parts.reduce((n, x) => n + x.xp, 0), parts, replay };
  return finish(before, p, award, {});
}

/**
 * Keep the levels reached in exam topics, as { "ccna/1.1": 2 }. Returns [newProfile, award].
 * A level never goes down and earns its XP once; award.topics holds the new ones. The streak
 * stays as it is.
 */
export function recordTopics(profile, levels) {
  if (!isPlainObject(levels) || !Object.entries(levels).every(([k, v]) => isTopic(k, v))) {
    throw new InvalidArgumentError('Not a list of topic levels.', { hint: 'Topic levels look like {"ccna/1.1": 2}.' });
  }
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  const had = (key) => before.topics[key] ?? 0;
  const topics = Object.fromEntries(Object.entries(levels).filter(([k, v]) => v > had(k)));
  const parts = [];
  TOPIC_LEVELS.forEach(([name, , xp], i) => {
    const n = Object.entries(topics).filter(([k, v]) => had(k) <= i && v > i).length;
    if (n) parts.push({ label: `${n} topic${n !== 1 ? 's' : ''} ${name.toLowerCase()} × ${xp}`, xp: n * xp });
  });
  Object.assign(p.topics, topics);
  return finish(before, p, { xp: parts.reduce((n, x) => n + x.xp, 0), parts, replay: false, topics }, {});
}

/**
 * Unlock achievements, given as { "<set>/<id>": XP }. Returns [newProfile, award]. One that was
 * unlocked before is left out, so each pays once; award.achievements lists the new ones.
 */
export function recordAchievements(profile, earned, today) {
  if (!isPlainObject(earned) || !Object.entries(earned).every(([k, v]) => isAchievement(k) && Number.isInteger(v) && v >= 0)) {
    throw new InvalidArgumentError('Not a list of achievements.', { hint: 'Achievements look like {"kql-hunting/spray-spotter": 15}.' });
  }
  const before = normaliseProfile(profile);
  const p = normaliseProfile(before);
  const fresh = Object.keys(earned).filter((k) => !Object.hasOwn(p.achievements, k));
  const xp = fresh.reduce((n, k) => n + earned[k], 0);
  const parts = fresh.length ? [{ label: `${fresh.length} achievement${fresh.length !== 1 ? 's' : ''}`, xp }] : [];
  const when = day(today) || localDay();
  for (const k of fresh) p.achievements[k] = when;
  return finish(before, p, { xp, parts, replay: false, achievements: fresh }, {});
}

/** { id, name, description } for a badge id. */
export function badgeInfo(id) {
  const b = BADGES.find((x) => x[0] === id);
  if (!b) throw new InvalidArgumentError(`Unknown badge "${id}".`);
  return { id: b[0], name: b[1], description: b[2] };
}

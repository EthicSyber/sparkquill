/** Achievements: what counts, what is unlocked, and that it survives a backup. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ACHIEVEMENTS_FORMAT,
  achievementProgress,
  achievementState,
  checkAchievements,
  checkProgress,
  loadAchievements,
  nextUp,
  unlockReached,
} from '../../web/assets/js/core/achievements.js';
import { checkBackup, exportBackup, restoreBackup } from '../../web/assets/js/core/backup.js';
import { AchievementsError } from '../../web/assets/js/core/errors.js';
import { Keys, awardLesson, createStore, loadProfile, recordAction } from '../../web/assets/js/core/storage.js';

const memory = () => createStore({ backend: null });
const check = (type, keys, more = {}) => ({ type, keys, text: type, url: 'x.html', ...more });
const entry = (id, ...checks) => ({ id, name: id, tier: 'foothold', xp: 15, about: 'You did it.', checks });
const index = (...achievements) => ({
  schema: ACHIEVEMENTS_FORMAT,
  groups: [],
  tiers: [],
  sets: [{ id: 'net', title: 'Net', mark: 'NET', group: 'labs', achievements }],
});
const site = (body) => async () => ({ ok: true, status: 200, json: async () => body });
const run = (deckId, percent, total) => ({ deckId, deckTitle: deckId, score: 1, total, percent, finishedAt: '2026-12-24T00:00:00Z' });

test('every kind of check reads what the browser saved', () => {
  const store = memory();
  store.set(Keys.profile, {
    version: 1,
    cleared: ['l1'],
    lessons: ['t/a'],
    topics: { 'x/1': 2 },
    quizzes: 4,
    streak: { days: 1, best: 9, last: '2026-12-24' },
  });
  store.set(Keys.history, [run('d', 95, 5), run('d', 80, 20), 'junk']);
  store.set(Keys.sqlConsole, { solved: ['s1'] });
  store.set(Keys.dataDashboard, { solved: ['f/q1'] });
  store.set(Keys.speedrun, { boards: { git: [{ score: 5, solved: 16, combo: 2, day: '2026-12-24' }] } });
  recordAction(store, 'waved');
  const state = achievementState(store);
  const is = (...args) => checkProgress(check(...args), state);
  assert.deepEqual(is('lesson', ['t/a', 't/b']), { done: 1, of: 2, isMet: false });
  for (const met of [
    is('lab', ['l1']),
    is('topic', ['x/1'], { value: 2 }),
    is('quiz', ['d'], { value: 80, least: 20 }),
    is('sql', ['s1']),
    is('data', ['f/q1']),
    is('speedrun', ['git'], { value: 16 }),
    is('action', ['waved']),
    is('total', ['streak'], { value: 7 }),
  ])
    assert.equal(met.isMet, true);
  for (const missed of [
    is('topic', ['x/1'], { value: 3 }),
    is('topic', ['constructor'], { value: 1 }),
    is('quiz', ['d'], { value: 90, least: 20 }), // 95% was a run of 5 questions
    is('speedrun', ['git'], { value: 17 }),
    is('sql', ['s2']),
    is('from-the-future', ['x']),
  ])
    assert.equal(missed.isMet, false);
  assert.deepEqual(is('total', ['quizzes'], { value: 10 }), { done: 4, of: 10, isMet: false });
});

test('damaged saved data counts as nothing', () => {
  const store = memory();
  for (const key of [Keys.profile, Keys.history, Keys.sqlConsole, Keys.dataDashboard, Keys.speedrun]) store.set(key, 'junk');
  const state = achievementState(store);
  assert.equal(checkProgress(check('sql', ['s1']), state).done, 0);
  assert.equal(checkProgress(check('speedrun', ['git'], { value: 1 }), state).done, 0);
});

test('a reached achievement is unlocked once, with its XP, and stays', () => {
  const store = memory();
  const list = index(entry('one', check('lesson', ['t/a'])), entry('two', check('lesson', ['t/a', 't/b'])), entry('three', check('lab', ['l1'])));
  assert.equal(unlockReached(store, list), null);
  awardLesson(store, 't/a', '2026-12-24');
  const { earned, award } = unlockReached(store, list);
  assert.deepEqual(
    earned.map((a) => a.key),
    ['net/one'],
  );
  assert.equal(award.xp, 15);
  assert.equal(loadProfile(store).xp, 25);
  assert.equal(unlockReached(store, list), null);
  const grown = index(entry('one', check('lesson', ['t/a', 't/new'])), ...list.sets[0].achievements.slice(1));
  const all = achievementProgress(grown, achievementState(store), loadProfile(store).achievements);
  assert.ok(all[0].day && !all[0].isReached);
  assert.deepEqual(
    nextUp(all, 5).map((a) => [a.id, a.share]),
    [['two', 0.5]],
  );
});

test('a backup carries achievements and actions to another browser', () => {
  const store = memory();
  awardLesson(store, 't/a', '2026-12-24');
  recordAction(store, 'waved');
  recordAction(store, 'waved');
  unlockReached(store, index(entry('one', check('lesson', ['t/a']))));
  const file = JSON.parse(JSON.stringify(exportBackup(store)));
  const other = memory();
  restoreBackup(other, checkBackup(file));
  assert.deepEqual(loadProfile(other).achievements, loadProfile(store).achievements);
  assert.deepEqual(Object.keys(loadProfile(other).achievements), ['net/one']);
  assert.deepEqual(loadProfile(other).actions, ['waved']);
});

test('the index is fetched from the site root and checked', async () => {
  const store = memory();
  awardLesson(store, 't/a', '2026-12-24');
  const asked = [];
  const body = index(entry('one', check('lesson', ['t/a'])));
  const fetchImpl = (url) => (asked.push(url), site(body)());
  assert.equal((await checkAchievements(store, { base: '../../', fetchImpl })).earned.length, 1);
  assert.deepEqual(asked, ['../../achievements/index.json']);
  for (const bad of [null, {}, { ...body, schema: 'x' }, index({ id: 'x', checks: [] }), index(entry('x', { type: 'lab', keys: 'l1' }))]) {
    await assert.rejects(loadAchievements({ fetchImpl: site(bad) }), AchievementsError);
  }
});

/** Back up and Restore (core/backup.js, core/saved.js): all saved data in one file, merged on restore. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { BACKUP_SCHEMA, checkBackup, exportBackup, restoreBackup } from '../../web/assets/js/core/backup.js';
import { SECTIONS } from '../../web/assets/js/core/saved.js';
import { EXPORT_SCHEMA, markDone, newAcademyState, saveNote } from '../../web/assets/js/core/academy.js';
import { newProfile } from '../../web/assets/js/core/gamify.js';
import { ErrorCode, ImportExportError, StorageError } from '../../web/assets/js/core/errors.js';
import {
  HISTORY_LIMIT,
  Keys,
  NAMESPACE,
  createStore,
  loadAcademy,
  loadProfile,
  recordLabResult,
  saveAcademy,
  saveProfile,
} from '../../web/assets/js/core/storage.js';
import { loadCards, loadFlags, mergeCards, recordAnswer, setFlag } from '../../web/assets/js/core/study.js';
import { loadCustomDecks, saveCustomDeck } from '../../web/assets/js/core/decks.js';
import { loadCustomLabs, saveCustomLab } from '../../web/assets/js/core/labstore.js';
import { QuizSession } from '../../web/assets/js/core/engine.js';
import { LabSession, validateLab } from '../../web/assets/js/core/lab.js';
import { FakeStorage, sampleDeck } from './helpers.mjs';

const AT = '2026-12-22T09:30:00.000Z';
const KEY = 'sentinel/s02-parsing-log-lines';
const LAB = validateLab(JSON.parse(await readFile(new URL('../../labs/bash-basics.json', import.meta.url), 'utf8')));

const newStore = () => createStore({ backend: new FakeStorage() });
const dump = (store) => Object.fromEntries(store.keys().map((k) => [k, store.get(k)]));
/** The file as it comes back from disk. */
const fileOf = (store) => JSON.parse(JSON.stringify(exportBackup(store, AT)));
const restore = (store, file) => restoreBackup(store, checkBackup(file));
const run = (deckId, finishedAt, percent = 50) => ({ deckId, deckTitle: deckId, score: percent / 10, total: 10, percent, finishedAt });

/** A browser with something saved under every key. */
function fullStore() {
  const store = newStore();
  saveProfile(store, { ...newProfile(), xp: 50, lessons: [KEY], topics: { 'ccna/1.1': 2 } });
  saveAcademy(store, saveNote(markDone(newAcademyState(), KEY, AT), KEY, 'mine', { id: 'n1', at: AT }));
  saveCustomDeck(store, sampleDeck());
  saveCustomLab(store, { ...LAB, id: 'my-lab' });
  store.set(Keys.history, [{ ...run('python', AT), seconds: 60, clocked: 10, categories: { Lists: [5, 10] } }]);
  setFlag(store, 'python', 'q1', true);
  recordAnswer(store, 'custom:sample', 'q1', true, 4, '2026-12-20');
  const quiz = QuizSession.create(sampleDeck(), { seed: 1 });
  store.set(Keys.session('custom:sample'), quiz.toJSON());
  store.set(Keys.lab('bash-basics'), { session: LabSession.create(LAB).toJSON(), elapsed: 12.5 });
  recordLabResult(store, { labId: 'linux-triage', complete: true, done: 5, total: 5, finishedAt: AT }, 90);
  store.set(Keys.speedrun, { name: 'Ada', boards: { bash: [{ name: 'Ada', score: 900, solved: 9, combo: 4, day: '2026-12-21' }] } });
  store.set(Keys.sqlConsole, { solved: ['s1'], drafts: { s2: 'SELECT 1' } });
  store.set(Keys.dataDashboard, { solved: ['auth/q1'] });
  store.set(Keys.builderDraft, {
    title: 'Half a deck',
    id: '',
    questions: [{ type: 'multiple-choice', prompt: 'Why?', choices: [{ id: 'A', text: '' }], answer: '' }],
  });
  store.set(Keys.labDraft, { title: 'Half a lab' });
  store.set(Keys.settings, { theme: 'amber' });
  return store;
}

test('every kind of saved data is in the backup', () => {
  const sections = Object.values(SECTIONS).map((s) => s.key ?? s.prefix);
  const keys = Object.values(Keys).map((k) => (typeof k === 'function' ? k('') : k));
  assert.deepEqual([...sections, Keys.profile, Keys.academy].sort(), keys.sort(), 'a new key needs a section in core/saved.js');
  assert.deepEqual(Object.keys(fileOf(fullStore()).saved).sort(), Object.keys(SECTIONS).sort());
});

test('a new browser gets all of it back, and a second restore changes nothing', () => {
  const store = fullStore();
  const file = fileOf(store);
  assert.equal(file.schema, BACKUP_SCHEMA);
  const fresh = newStore();
  const first = restore(fresh, file);
  assert.deepEqual(dump(fresh), dump(store));
  assert.deepEqual([first.xpGained, first.notesAdded, first.lessonsDone], [50, 1, 1]);
  for (const name of Object.keys(SECTIONS)) assert.equal(first.added[name], 1, name);
  for (const s of [store, fresh]) {
    const again = restore(s, file);
    assert.deepEqual([again.xpGained, again.notesAdded, again.notesUpdated, again.lessonsDone, again.added, again.kept], [0, 0, 0, 0, {}, {}]);
    assert.deepEqual(dump(s), dump(store));
  }
});

test('files from before 1.24.11 and from the terminal still restore', async () => {
  const { saved, ...old } = fileOf(fullStore());
  assert.ok(saved);
  const store = newStore();
  setFlag(store, 'python', 'q9', true);
  const result = restore(store, old);
  assert.deepEqual([result.xpGained, result.notesAdded, result.added], [50, 1, {}]);
  assert.equal(loadAcademy(store).notes[KEY][0].text, 'mine');
  assert.deepEqual(loadFlags(store), { python: ['q9'] });

  const terminal = JSON.parse(await readFile(new URL('../fixtures/backup.json', import.meta.url), 'utf8'));
  restore(store, terminal);
  assert.equal(loadProfile(store).xp, 120);
});

test('an old backup never replaces newer progress', () => {
  const store = fullStore();
  const file = fileOf(store);
  // Later: another answer, a flag, a better run, an edited deck and lab, a finished quiz, new drafts.
  recordAnswer(store, 'custom:sample', 'q1', false, 3, '2026-12-23');
  setFlag(store, 'python', 'q2', true);
  store.remove(Keys.session('custom:sample'));
  store.set(Keys.history, [run('custom:sample', '2999-01-01T00:00:00.000Z', 90), ...store.get(Keys.history)]);
  saveCustomDeck(store, sampleDeck({ title: 'Better title' }));
  saveCustomLab(store, { ...LAB, id: 'my-lab', title: 'Better lab' });
  recordLabResult(store, { labId: 'linux-triage', complete: true, done: 5, total: 5, finishedAt: '2026-12-23T10:00:00.000Z' }, 60);
  store.set(Keys.sqlConsole, { solved: ['s1', 's2'], drafts: { s2: 'SELECT 2' } });
  store.set(Keys.labDraft, { title: 'Another lab' });
  store.set(Keys.settings, { theme: 'ice', keys: false });
  const before = dump(store);
  const result = restore(store, file);
  assert.deepEqual(dump(store), before);
  assert.deepEqual(result.added, {});
  assert.deepEqual(result.kept, { decks: 1, labs: 1, labDraft: 1, settings: 1 });
});

test('two browsers add up', () => {
  const a = newStore();
  const b = newStore();
  a.set(Keys.history, [run('python', '2026-12-20T10:00:00.000Z')]);
  b.set(Keys.history, [run('python', '2026-12-21T10:00:00.000Z'), run('python', '2026-12-19T10:00:00.000Z')]);
  for (const id of ['q1', 'q2']) setFlag(a, 'python', id, true);
  for (const id of ['q3', 'q2']) setFlag(b, 'python', id, true);
  recordLabResult(a, { labId: 'x', complete: true, done: 5, total: 5, finishedAt: '2026-12-20T10:00:00.000Z' }, 60);
  recordLabResult(b, { labId: 'x', complete: false, done: 2, total: 5, finishedAt: '2026-12-21T10:00:00.000Z' }, 10);
  const score = (n) => ({ name: 'Ada', score: n, solved: 1, combo: 1, day: '2026-12-21' });
  a.set(Keys.speedrun, { name: 'Ada', boards: { bash: [score(50), score(10)] } });
  b.set(Keys.speedrun, { name: 'Bob', boards: { bash: [score(50), score(50), score(30)] } });
  const { added } = restore(a, fileOf(b));
  assert.deepEqual(
    a.get(Keys.history).map((r) => r.finishedAt.slice(8, 10)),
    ['21', '20', '19'],
    'newest first',
  );
  assert.deepEqual(loadFlags(a), { python: ['q1', 'q2', 'q3'] });
  assert.deepEqual(a.get(Keys.labResults).x, { attempts: 1, completions: 1, best: 60, lastDone: 2, total: 5, finishedAt: '2026-12-21T10:00:00.000Z' });
  assert.equal(a.get(Keys.speedrun).name, 'Ada');
  assert.deepEqual(
    a.get(Keys.speedrun).boards.bash.map((r) => r.score),
    [50, 50, 30, 10],
  );
  assert.deepEqual(added, { history: 2, flags: 1, labResults: 1, speedrun: 2 });
});

test('the history stays within its limit and keeps the newest runs', () => {
  const store = newStore();
  const day = (n) => new Date(Date.parse(AT) + n * 86_400_000).toISOString();
  store.set(
    Keys.history,
    Array.from({ length: HISTORY_LIMIT }, (_, i) => run('a', day(HISTORY_LIMIT - i))),
  );
  const file = { ...fileOf(newStore()), saved: { history: [run('b', day(9999)), run('b', day(-1))] } };
  assert.equal(restore(store, file).added.history, 1);
  const history = store.get(Keys.history);
  assert.deepEqual([history.length, history[0].deckId, history.at(-1).deckId], [HISTORY_LIMIT, 'b', 'a']);
  assert.deepEqual(restore(store, file).added, {});
});

test('memory cards: more answers win, and a later miss still counts', () => {
  const card = (o) => ({ seen: 1, missed: 0, recent: '1', box: 2, due: '2026-12-13', last: '2026-12-10', seconds: 1, clocked: 1, ...o });
  const old = card({ seen: 9, missed: 1, recent: '11111', box: 5, due: '2027-01-15', last: '2026-12-16' });
  const later = card({ last: '2026-12-24', due: '2026-12-27' });
  const miss = card({ missed: 1, recent: '0', box: 1, last: '2026-12-24', due: '2026-12-25' });
  // The data was cleared, one question was answered again, then the backup came back.
  assert.deepEqual(mergeCards(later, old), { ...old, last: '2026-12-24' });
  assert.deepEqual(mergeCards(miss, old), { ...old, last: '2026-12-24', recent: '11110', box: 1, due: '2026-12-25' });
  for (const other of [later, miss]) {
    const once = mergeCards(other, old);
    assert.deepEqual(mergeCards(old, other), once, 'either way round');
    assert.deepEqual(mergeCards(once, old), once);
    assert.deepEqual(mergeCards(once, other), once);
  }
});

test('paused runs: the one further on wins, another run here stays', () => {
  const deck = sampleDeck();
  const file = (session) => ({ ...fileOf(newStore()), saved: { quizRuns: { 'custom:sample': session } } });
  const session = QuizSession.create(deck, { seed: 1 }).toJSON();
  const further = { ...session, index: 1, responses: [{ questionId: session.order[0], choiceIds: ['A'], correct: true }] };
  const key = Keys.session('custom:sample');
  const store = newStore();
  store.set(key, session);
  assert.equal(restore(store, file(further)).added.quizRuns, 1);
  assert.deepEqual(store.get(key), further);
  assert.deepEqual(restore(store, file(session)).added, {});
  assert.deepEqual(store.get(key), further);
  assert.equal(QuizSession.restore(deck, store.get(key)).index, 1);
  const other = { ...session, startedAt: '2020-01-01T00:00:00.000Z' };
  assert.deepEqual(restore(store, file(other)).kept, { quizRuns: 1 });
  assert.deepEqual(store.get(key), further);
});

test('a bad backup is refused with every reason, and nothing is saved', () => {
  assert.throws(() => checkBackup('x'), ImportExportError);
  assert.throws(
    () => checkBackup({ schema: EXPORT_SCHEMA, done: {}, notes: {} }),
    (e) => e.code === ErrorCode.IMPORT_FAILED && /Academy notes file/.test(e.message),
  );
  assert.throws(
    () =>
      checkBackup({
        schema: 'nope',
        extra: 1,
        profile: { version: 9 },
        academy: { done: { 'Bad Key': AT }, notes: {} },
        saved: { history: {}, flags: [], fromTheFuture: {} },
      }),
    (e) => {
      const paths = e.details.issues.map((i) => i.path);
      const wanted = ['schema', 'extra', 'profile', 'academy.done.Bad Key', 'saved.history', 'saved.flags', 'saved.fromTheFuture'];
      return wanted.every((p) => paths.includes(p));
    },
  );
});

test('damaged entries are left out and counted, the rest is restored', () => {
  const file = fileOf(fullStore());
  const { saved } = file;
  saved.decks.broken = { id: 'broken' };
  saved.decks.renamed = saved.decks.sample; // filed under another id than its own
  saved.labs.broken = 5;
  saved.history.push(null, { deckId: 'x' });
  saved.flags.python.push(7);
  saved.cards['custom:sample'].q2 = { box: 99 };
  saved.quizRuns.python = { order: 'q1' };
  saved.labRuns['x'] = { session: {}, elapsed: 1 };
  saved.labResults.x = { attempts: -1 };
  saved.speedrun.boards.bash.push({ score: 'a lot' });
  saved.sql.drafts.s3 = {};
  saved.data.solved.push(null);
  saved.deckDraft.questions = [{ type: 'multiple-choice', choices: 'none' }];
  const checked = checkBackup(file);
  assert.equal(checked.dropped, 14);
  const store = newStore();
  restoreBackup(store, checked);
  const expected = dump(fullStoreWithout(Keys.builderDraft));
  // Runs start at the time of the test, so those are compared by what they hold.
  const actual = dump(store);
  assert.deepEqual(Object.keys(actual), Object.keys(expected));
  for (const key of [Keys.history, Keys.flags, Keys.study, Keys.labResults, Keys.speedrun, Keys.sqlConsole, Keys.dataDashboard]) {
    assert.deepEqual(actual[key], expected[key], key);
  }
  assert.deepEqual([Object.keys(loadCustomDecks(store)), Object.keys(loadCustomLabs(store))], [['sample'], ['my-lab']]);
});

function fullStoreWithout(key) {
  const store = fullStore();
  store.remove(key);
  return store;
}

test('a full browser keeps exactly what it had', () => {
  const backend = new FakeStorage();
  const store = createStore({ backend });
  recordAnswer(store, 'python', 'q1', true, 4, '2026-12-20');
  setFlag(store, 'python', 'q1', true);
  const before = [...backend.map].sort();
  const write = backend.setItem.bind(backend);
  backend.setItem = (k, v) => {
    if (k === `${NAMESPACE}${Keys.speedrun}`) throw Object.assign(new Error('full'), { name: 'QuotaExceededError' });
    write(k, v);
  };
  assert.throws(
    () => restore(store, fileOf(fullStore())),
    (e) => e instanceof StorageError && e.code === ErrorCode.STORAGE_QUOTA,
  );
  assert.deepEqual([...backend.map].sort(), before);
  assert.equal(loadCards(store).python.q1.seen, 1);
});

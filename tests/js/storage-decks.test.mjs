import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore, recordResult, summariseHistory, Keys, NAMESPACE, HISTORY_LIMIT } from '../../web/assets/js/core/storage.js';
import {
  fetchJson,
  parseDeckText,
  saveCustomDeck,
  loadCustomDecks,
  deleteCustomDeck,
  loadDeck,
  deckToJson,
  MAX_IMPORT_BYTES,
} from '../../web/assets/js/core/decks.js';
import { ErrorCode, StorageError, DeckValidationError, ImportExportError, DeckLoadError } from '../../web/assets/js/core/errors.js';
import { FakeStorage, sampleDeck } from './helpers.mjs';

test('store namespaces keys and round-trips JSON', () => {
  const backend = new FakeStorage();
  const store = createStore({ backend });
  store.set('k', { a: 1 });
  assert.deepEqual(store.get('k'), { a: 1 });
  assert.ok(backend.map.has(`${NAMESPACE}k`));
  assert.equal(store.get('missing', 'fallback'), 'fallback');
});

test('corrupt data is cleared and reported, not thrown', () => {
  const backend = new FakeStorage();
  backend.setItem(`${NAMESPACE}k`, '{not json');
  const warnings = [];
  const store = createStore({ backend, onWarning: (w) => warnings.push(w) });
  assert.equal(store.get('k', 'safe'), 'safe');
  assert.equal(warnings[0].code, ErrorCode.STORAGE_CORRUPT);
  assert.equal(backend.getItem(`${NAMESPACE}k`), null);
});

test('quota errors become StorageError(SQ_STORAGE_QUOTA)', () => {
  const backend = new FakeStorage();
  backend.setItem = () => {
    const e = new Error('full');
    e.name = 'QuotaExceededError';
    throw e;
  };
  const store = createStore({ backend });
  assert.throws(
    () => store.set('k', 1),
    (e) => e instanceof StorageError && e.code === ErrorCode.STORAGE_QUOTA,
  );
});

test('missing localStorage falls back to memory', () => {
  const warnings = [];
  const store = createStore({ onWarning: (w) => warnings.push(w) });
  store.set('x', 1);
  assert.equal(store.get('x'), 1);
  assert.equal(store.persistent, false);
  assert.equal(warnings.length, 1);
});

test('history is capped and summarised per deck', () => {
  const store = createStore({ backend: new FakeStorage() });
  for (let i = 0; i < HISTORY_LIMIT + 5; i += 1) recordResult(store, { deckId: 'a', deckTitle: 'A', score: i % 3, total: 3, percent: i % 100 });
  const history = store.get(Keys.history);
  assert.equal(history.length, HISTORY_LIMIT);
  const s = summariseHistory(history).a;
  assert.equal(s.attempts, HISTORY_LIMIT);
  assert.equal(s.last, history[0].percent);
  assert.equal(summariseHistory('garbage').a, undefined);
});

test('custom decks save, load, skip broken entries, and delete', () => {
  const store = createStore({ backend: new FakeStorage() });
  saveCustomDeck(store, sampleDeck());
  store.set(Keys.customDecks, { ...store.get(Keys.customDecks), broken: { nope: true } });
  const decks = loadCustomDecks(store);
  assert.deepEqual(Object.keys(decks), ['sample']);
  assert.throws(() => saveCustomDeck(store, { ...sampleDeck(), questions: [] }), DeckValidationError);
  deleteCustomDeck(store, 'sample');
  assert.deepEqual(Object.keys(loadCustomDecks(store)), []);
});

test('parseDeckText accepts only SparkQuill decks', () => {
  assert.equal(parseDeckText(JSON.stringify(sampleDeck())).deck.id, 'sample');
  const legacy = JSON.stringify([{ question: 'Q?', correct_answer: 'Yes', answers: ['Yes', 'No'] }]);
  assert.throws(
    () => parseDeckText(legacy, { fileName: 'my_quiz.json' }),
    (e) => e.code === ErrorCode.LEGACY_FORMAT && e.message === 'my_quiz.json is not a SparkQuill deck.' && /sparkquill\.deck\/1/.test(e.hint),
  );
  assert.throws(() => parseDeckText('{oops'), ImportExportError);
  assert.throws(() => parseDeckText('   '), ImportExportError);
  assert.throws(
    () => parseDeckText('x'.repeat(MAX_IMPORT_BYTES + 1)),
    (e) => e.code === ErrorCode.IMPORT_TOO_LARGE,
  );
  assert.throws(
    () => parseDeckText('{"hello":1}'),
    (e) => e.code === ErrorCode.LEGACY_FORMAT,
  );
  assert.throws(() => parseDeckText(JSON.stringify({ ...sampleDeck(), extra: 1 })), DeckValidationError);
});

test('deckToJson validates before exporting', () => {
  const text = deckToJson(sampleDeck());
  assert.match(text, /^\{\n {2}"\$schema": "\.\.\/schema\/deck\.schema\.json",\n {2}"schema": "sparkquill.deck\/1"/);
  assert.throws(() => deckToJson({}), DeckValidationError);
});

function fakeFetch(routes) {
  return async (url, { signal } = {}) => {
    const route = routes[url];
    if (route === 'hang') {
      return new Promise((_, reject) => signal.addEventListener('abort', () => reject(Object.assign(new Error('aborted'), { name: 'AbortError' }))));
    }
    if (route === 'offline') throw new TypeError('Failed to fetch');
    if (!route) return { ok: false, status: 404, json: async () => ({}) };
    return { ok: true, status: 200, json: async () => (typeof route === 'string' ? JSON.parse(route) : route) };
  };
}

test('fetchJson maps network failures to specific codes', async () => {
  const f = fakeFetch({ hang: 'hang', off: 'offline', bad: '{bad' });
  await assert.rejects(fetchJson('hang', { fetchImpl: f, timeoutMs: 20 }), (e) => e.code === ErrorCode.DECK_TIMEOUT);
  await assert.rejects(fetchJson('off', { fetchImpl: f }), (e) => e.code === ErrorCode.DECK_FETCH_FAILED);
  await assert.rejects(fetchJson('missing', { fetchImpl: f }), (e) => e.code === ErrorCode.DECK_NOT_FOUND);
  await assert.rejects(fetchJson('bad', { fetchImpl: f }), (e) => e.code === ErrorCode.DECK_PARSE_FAILED);
});

test('loadDeck finds built-in and custom decks and checks the catalog id', async () => {
  const store = createStore({ backend: new FakeStorage() });
  const catalog = {
    schema: 'sparkquill.catalog/1',
    decks: [
      { id: 'sample', file: 'sample.json', title: 'Sample', count: 3 },
      { id: 'liar', file: 'liar.json', title: 'Liar' },
    ],
  };
  const fetchImpl = fakeFetch({ 'decks/index.json': catalog, 'decks/sample.json': sampleDeck(), 'decks/liar.json': sampleDeck() });
  const { deck, source } = await loadDeck('sample', { store, fetchImpl });
  assert.equal(source, 'builtin');
  assert.equal(deck.questions.length, 3);
  await assert.rejects(loadDeck('liar', { store, fetchImpl }), (e) => e.code === ErrorCode.CATALOG_INVALID);
  await assert.rejects(loadDeck('nope', { store, fetchImpl }), (e) => e.code === ErrorCode.DECK_NOT_FOUND);
  await assert.rejects(loadDeck('', { store, fetchImpl }), DeckLoadError);
  await assert.rejects(loadDeck('custom:sample', { store, fetchImpl }), (e) => e.code === ErrorCode.DECK_NOT_FOUND);
  saveCustomDeck(store, sampleDeck());
  assert.equal((await loadDeck('custom:sample', { store, fetchImpl })).source, 'custom');
});

test('lab results keep attempts, completions and the best time', async () => {
  const { recordLabResult } = await import('../../web/assets/js/core/storage.js');
  const store = createStore({ backend: new FakeStorage() });
  const base = { labId: 'bash-basics', done: 7, total: 7, complete: true };
  recordLabResult(store, base, 95.4);
  recordLabResult(store, { ...base, done: 3, complete: false }, 20);
  const entry = recordLabResult(store, base, 80.2);
  assert.deepEqual([entry.attempts, entry.completions, entry.best], [3, 2, 80]);
  assert.equal(recordLabResult(store, base, 120).best, 80);
  store.set(Keys.labResults, 'junk');
  assert.equal(recordLabResult(store, base, 10).attempts, 1);
});

test('XP awards are saved in the profile and survive junk', async () => {
  const { awardLab, awardQuiz, loadProfile } = await import('../../web/assets/js/core/storage.js');
  const store = createStore({ backend: new FakeStorage() });
  const lab = { id: 'bash-basics', shell: 'bash', platform: 'linux', difficulty: 'entry' };
  const award = awardLab(store, lab, { done: 7, total: 7, complete: true, hints: 1, misses: 0 }, 60, '2026-12-20');
  assert.equal(award.xp, 70 + 35 + 15);
  assert.equal(awardQuiz(store, 3, 4, '2026-12-21').streak, 2);
  const profile = loadProfile(store);
  assert.deepEqual([profile.xp, profile.cleared, profile.quizzes], [126, ['bash-basics'], 1]);
  store.set(Keys.profile, 'junk');
  assert.equal(loadProfile(store).xp, 0);
});

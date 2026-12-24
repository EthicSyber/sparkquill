/** Generated questions: the same as Python makes them, and playable, flaggable and resumable by id. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  GENERATE_PREFIX,
  KINDS,
  TOPICS,
  buildQuestion,
  generateQuestions,
  generatedDeck,
  isGeneratedId,
  topicOptions,
} from '../../web/assets/js/core/generate.js';
import { QuizSession } from '../../web/assets/js/core/engine.js';
import { loadStudyDeck } from '../../web/assets/js/core/decks.js';
import { createStore } from '../../web/assets/js/core/storage.js';
import { setFlag, studyCounts } from '../../web/assets/js/core/study.js';
import { ErrorCode } from '../../web/assets/js/core/errors.js';

const fixture = JSON.parse(await readFile(new URL('../fixtures/generate.json', import.meta.url), 'utf8'));

test('every kind gives exactly the question Python gives', () => {
  assert.deepEqual(new Set(fixture.questions.map((q) => q.id.replace(/-[tc]-[0-9a-f]{8}$/, ''))), new Set(Object.keys(KINDS)));
  for (const q of fixture.questions) assert.deepEqual(buildQuestion(q.id), q, q.id);
});

test('whole runs pick the same questions as Python', () => {
  for (const { topic, options, ids } of fixture.runs) {
    assert.deepEqual(
      generateQuestions(topic, options).map((q) => q.id),
      ids,
    );
  }
});

test('every topic offers settings that work', () => {
  for (const { id } of TOPICS) {
    const { difficulties, categories } = topicOptions(id);
    for (const difficulty of difficulties) assert.equal(generateQuestions(id, { count: 5, difficulty }).length, 5);
    for (const category of categories) assert.equal(generateQuestions(id, { count: 5, category }).length, 5);
    assert.ok(generateQuestions(id, { count: 40, style: 'typed' }).every((q) => q.type === 'command'));
    assert.ok(generateQuestions(id, { count: 40, style: 'choice' }).every((q) => q.type === 'multiple-choice'));
  }
  assert.throws(() => generateQuestions('nope'), { code: ErrorCode.INVALID_ARGUMENT });
  assert.throws(() => generateQuestions('subnetting', { count: 0 }), { code: ErrorCode.INVALID_ARGUMENT });
  assert.throws(() => generateQuestions('subnetting', { difficulty: 'expert', category: 'Host ranges' }), { code: ErrorCode.QUIZ_EMPTY });
});

test('a paused run is restored from its question ids', () => {
  const ids = generateQuestions('routing', { count: 6 }).map((q) => q.id);
  const session = QuizSession.create(generatedDeck('routing', ids), { shuffleQuestions: false, shuffleChoices: false });
  const saved = JSON.parse(JSON.stringify(session));
  const back = QuizSession.restore(generatedDeck('routing', saved.order), saved);
  assert.deepEqual(back.current(), session.current());
  assert.equal(generatedDeck('subnetting', ids).questions.length, 0);
  assert.equal(isGeneratedId('subnetting', 'network-t-0000000g'), false);
  assert.equal(isGeneratedId('subnetting', 'constructor-t-00000000'), false);
});

test('flagged generated questions come back in the flagged run', async () => {
  const store = createStore({ backend: null });
  const playId = `${GENERATE_PREFIX}subnetting`;
  setFlag(store, playId, 'network-t-9f3a21c0', true);
  setFlag(store, playId, 'gone-t-00000000', true);
  const fetchImpl = async () => ({ ok: true, status: 200, json: async () => ({ schema: 'sparkquill.catalog/1', decks: [] }) });
  const { deck } = await loadStudyDeck('study:flagged', { store, fetchImpl });
  assert.equal(deck.questions.length, 1);
  assert.deepEqual(deck.questions[0].source, { deckId: playId, id: 'network-t-9f3a21c0', title: 'Endless subnetting' });
  assert.equal(studyCounts(store, [playId]).flagged, 1); // the unknown one is forgotten
});

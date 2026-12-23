/** Flags, spaced repetition and weak spots. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore, Keys } from '../../web/assets/js/core/storage.js';
import {
  BOX_DAYS,
  addDays,
  forget,
  isFlagged,
  loadCards,
  loadFlags,
  nextCard,
  recordAnswer,
  setFlag,
  studyCounts,
  studyRefs,
} from '../../web/assets/js/core/study.js';
import { loadStudyDeck, saveCustomDeck, deleteCustomDeck } from '../../web/assets/js/core/decks.js';
import { QuizSession } from '../../web/assets/js/core/engine.js';
import { DeckLoadError, InvalidArgumentError } from '../../web/assets/js/core/errors.js';
import { sampleDeck } from './helpers.mjs';

const memory = () => createStore({ backend: null });

test('flags are kept per deck and can be taken off', () => {
  const store = memory();
  assert.equal(setFlag(store, 'python', 'q1', true), true);
  setFlag(store, 'python', 'q1', true);
  setFlag(store, 'python', 'q2', true);
  setFlag(store, 'custom:mine', 'q1', true);
  assert.deepEqual(loadFlags(store), { python: ['q1', 'q2'], 'custom:mine': ['q1'] });
  assert.ok(isFlagged(loadFlags(store), 'python', 'q2') && !isFlagged(loadFlags(store), 'constructor', 'name'));
  setFlag(store, 'custom:mine', 'q1', false);
  assert.deepEqual(loadFlags(store), { python: ['q1', 'q2'] });
});

test('damaged flags are dropped', () => {
  const store = memory();
  store.set(Keys.flags, { a: 'q1', b: [1, null, 'q2', 'q2'], c: [] });
  assert.deepEqual(loadFlags(store), { b: ['q2'] });
  store.set(Keys.flags, ['a']);
  assert.deepEqual(loadFlags(store), {});
});

test('days are added across months and leap years', () => {
  assert.equal(addDays('2026-12-23', 14), '2027-01-06');
  assert.equal(addDays('2028-02-28', 1), '2028-02-29');
});

test('right answers on the day climb the boxes, early ones wait, a miss goes back to box 1', () => {
  let card = nextCard(null, true, 4.25, '2026-01-01');
  assert.deepEqual(card, { seen: 1, missed: 0, recent: '1', box: 2, due: '2026-01-04', last: '2026-01-01', seconds: 4.3, clocked: 1 });
  card = nextCard(card, true, null, '2026-01-02'); // early
  assert.deepEqual([card.box, card.due, card.seen, card.clocked], [2, '2026-01-04', 2, 1]);
  for (const box of [3, 4, 5, 5]) {
    const today = card.due;
    card = nextCard(card, true, 1, today);
    assert.deepEqual([card.box, card.due], [box, addDays(today, BOX_DAYS[box - 1])]);
  }
  card = nextCard(card, false, 1, '2026-06-01');
  assert.deepEqual([card.box, card.due, card.missed, card.recent], [1, '2026-06-02', 1, '11110']);
  assert.equal(nextCard(card, true, 1, '2026-06-01').box, 1); // right again the same day
});

test('due and weak lists: what is on them and in which order', () => {
  const store = memory();
  const give = (id, answers, day = '2026-01-01') => {
    for (const a of answers) recordAnswer(store, 'python', id, a === '1', 2, day);
  };
  give('always-wrong', '00000');
  give('one-miss', '0');
  give('half', '0101');
  give('recovered', '00111');
  give('right', '1');
  const ids = (kind, day) => studyRefs(store, kind, day).map((r) => r.id);
  assert.deepEqual(ids('weak'), ['always-wrong', 'one-miss', 'half']);
  assert.deepEqual(ids('due', '2026-01-01'), []);
  assert.deepEqual(ids('due', '2026-01-02').sort(), ['always-wrong', 'half', 'one-miss', 'recovered']);
  assert.equal(ids('due', '2026-01-04').at(-1), 'right');
  assert.deepEqual(studyCounts(store, ['python'], '2026-01-04'), { due: 5, weak: 3, flagged: 0 });
  assert.deepEqual(studyCounts(store, ['other'], '2026-01-04'), { due: 0, weak: 0, flagged: 0 });
  assert.throws(() => studyRefs(store, 'nope'), InvalidArgumentError);
});

test('damaged cards are dropped, good ones kept', () => {
  const store = memory();
  const good = nextCard(null, false, 1, '2026-01-01');
  store.set(Keys.study, {
    a: { ok: good, bad: { ...good, box: 9 }, worse: { ...good, due: '2026-99-99' }, no: null },
    b: [],
    c: { x: { ...good, missed: 5 } },
  });
  assert.deepEqual(loadCards(store), { a: { ok: good } });
  store.set(Keys.study, 'x');
  assert.deepEqual(loadCards(store), {});
});

test('a study deck mixes decks, survives a pause, and forgets questions that are gone', async () => {
  const store = memory();
  const mine = saveCustomDeck(store, sampleDeck());
  const other = { ...sampleDeck(), id: 'built-in', title: 'Built in' };
  const fetchImpl = async (url) => ({
    ok: true,
    status: 200,
    json: async () =>
      url.endsWith('index.json')
        ? { schema: 'sparkquill.catalog/1', decks: [{ id: 'built-in', file: 'built-in.json', title: 'Built in', count: other.questions.length }] }
        : other,
  });
  const qid = mine.questions[0].id;
  setFlag(store, `custom:${mine.id}`, qid, true);
  setFlag(store, 'built-in', qid, true);
  setFlag(store, 'built-in', 'deleted', true);
  setFlag(store, 'no-such-deck', 'q', true);
  const { deck } = await loadStudyDeck('study:flagged', { store, fetchImpl });
  assert.deepEqual(
    deck.questions.map((q) => [q.id, q.source.title]),
    [
      [`custom:${mine.id}/${qid}`, mine.title],
      [`built-in/${qid}`, 'Built in'],
    ],
  );
  assert.deepEqual(loadFlags(store)['built-in'], [qid]);

  const saved = QuizSession.create(deck).toJSON();
  setFlag(store, 'built-in', qid, false);
  const later = await loadStudyDeck('study:flagged', { store, fetchImpl, savedIds: saved.order });
  assert.equal(later.deck.questions.length, 1);
  assert.equal(QuizSession.restore(later.all, saved).total, 2);
  await assert.rejects(loadStudyDeck('study:nope', { store, fetchImpl }), DeckLoadError);

  recordAnswer(store, `custom:${mine.id}`, qid, false, 1);
  deleteCustomDeck(store, mine.id);
  assert.deepEqual([loadCards(store), loadFlags(store)['custom:sample']], [{}, undefined]);
  forget(store, 'never-seen');
});

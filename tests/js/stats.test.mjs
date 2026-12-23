/** The numbers on the statistics page and the CSV files. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore, recordResult, Keys } from '../../web/assets/js/core/storage.js';
import { QuizSession } from '../../web/assets/js/core/engine.js';
import { validateDeck } from '../../web/assets/js/core/schema.js';
import { nextCard } from '../../web/assets/js/core/study.js';
import { answersCsv, cardTotals, categoryStats, csv, deckStats, questionsCsv, readRuns, runsCsv, scoreTrend } from '../../web/assets/js/core/stats.js';
import { sampleDeck } from './helpers.mjs';

const run = (day, percent, categories = {}, more = {}) => ({
  deckId: 'net',
  deckTitle: 'Net',
  score: percent / 10,
  total: 10,
  percent,
  finishedAt: `2026-01-${String(day).padStart(2, '0')}T10:00:00.000Z`,
  categories,
  ...more,
});

test('a finished run is saved with its categories and time', () => {
  const deck = validateDeck(sampleDeck());
  const s = QuizSession.create(deck, { seed: 1, examMinutes: 5 });
  s.answer(s.current().question.answer, { elapsed: 4.4 });
  s.next();
  s.finish();
  const store = createStore({ backend: null });
  recordResult(store, s.results());
  const [saved] = store.get(Keys.history);
  assert.deepEqual([saved.seconds, saved.clocked, saved.examMinutes], [4, 1, 5]);
  const tallies = Object.values(saved.categories);
  assert.deepEqual([tallies.reduce((n, t) => n + t[0], 0), tallies.reduce((n, t) => n + t[1], 0)], [1, 3]);
});

test('runs come out oldest first, old entries still count and damaged ones do not', () => {
  const old = { deckId: 'net', deckTitle: 'Net', score: 1, total: 2, percent: 50, finishedAt: '2025-12-31T10:00:00Z' };
  const runs = readRuns([run(2, 80, { A: [1, 2], B: [3, 2], C: 'x' }), null, { deckId: 'x' }, run(1, 60), { ...old, finishedAt: 'soon' }, old]);
  assert.deepEqual(
    runs.map((r) => r.percent),
    [50, 60, 80],
  );
  assert.deepEqual([...runs[2].categories.keys()], ['A']);
  assert.deepEqual(readRuns('x'), []);
});

test('trends can be narrowed to a deck and a category', () => {
  const runs = readRuns([run(1, 50, { A: [1, 4] }), run(2, 70, { B: [1, 1] }), run(3, 90, { A: [3, 4] }, { deckId: 'other' })]);
  assert.equal(scoreTrend(runs).length, 3);
  assert.deepEqual(
    scoreTrend(runs, { deckId: 'net' }).map((p) => p.percent),
    [50, 70],
  );
  assert.deepEqual(
    scoreTrend(runs, { deckId: 'net', category: 'A' }).map((p) => [p.right, p.total, p.percent]),
    [[1, 4, 25]],
  );
});

test('categories: weakest first, with the last three runs against the ones before', () => {
  const runs = readRuns([1, 2, 3, 4].map((d) => run(d, 50, { Up: [d === 1 ? 0 : 5, 10], Flat: [9, 10], ...(d === 4 ? { New: [1, 1] } : {}) })));
  assert.deepEqual(
    categoryStats(runs, 'net').map((c) => [c.name, c.percent, c.change]),
    [
      ['Up', 38, 50],
      ['Flat', 90, 0],
      ['New', 100, null],
    ],
  );
});

test('decks: runs, answers and time, without the mixed study runs', () => {
  const card = nextCard(nextCard(null, false, 10, '2026-02-01'), true, 20, '2026-02-02');
  const runs = readRuns([run(1, 50), run(2, 90), run(3, 20, {}, { deckId: 'study:weak' })]);
  const rows = deckStats(runs, { net: { a: card }, fresh: { b: card } }, new Map([['net', 'Networks']]));
  assert.deepEqual(
    rows.map((d) => [d.deckId, d.title, d.runs, d.best, d.last, d.answers, d.percent, d.seconds]),
    [
      ['fresh', 'fresh', 0, null, null, 2, 50, 15],
      ['net', 'Networks', 2, 90, 90, 2, 50, 15],
    ],
  );
  assert.deepEqual(cardTotals([]), { questions: 0, answers: 0, right: 0, seconds: null, clocked: 0, boxes: [0, 0, 0, 0, 0], percent: null });
});

test('CSV: quoting, and text that a spreadsheet would run', () => {
  assert.equal(
    csv([
      ['a', 'b'],
      ['x,"y"', null],
      ['=1+1', -5],
      ['@me', 'two\nlines'],
    ]),
    'a,b\r\n"x,""y""",\r\n\'=1+1,-5\r\n\'@me,"two\nlines"\r\n',
  );
});

test('the CSV files have a row for each run, question and answer', () => {
  const lines = (text) => text.trimEnd().split('\r\n');
  const runs = readRuns([run(1, 50, {}, { seconds: 45, clocked: 10 }), run(2, 90, {}, { examMinutes: 12 }), run(3, 20, {}, { deckId: 'study:due' })]);
  assert.deepEqual(
    lines(runsCsv(runs))
      .slice(1)
      .map((l) => l.split(',').slice(3).join()),
    ['study,,2,10,20,', 'exam,12,9,10,90,', 'practice,,5,10,50,4.5'],
  );
  const cards = { net: { q1: nextCard(null, false, 2, '2026-01-01') } };
  assert.equal(lines(questionsCsv(cards, new Map([['net', 'Net']]), () => true))[1], 'net,Net,q1,1,1,0,2,1,2026-01-02,2026-01-01,yes');

  const deck = validateDeck(sampleDeck());
  const s = QuizSession.create(deck, { shuffleQuestions: false, seed: 1 });
  s.answer(s.current().question.answer, { elapsed: 2 });
  s.next();
  s.finish();
  const out = answersCsv(s.results());
  assert.match(out, /,correct,2\r\n/);
  assert.equal(out.match(/,no answer,\r\n/g).length, 2);
});

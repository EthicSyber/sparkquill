import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MAX_EXAM_MINUTES, QuizSession, deckCategories, deckDifficulties, examPace } from '../../web/assets/js/core/engine.js';
import { rightText } from '../../web/assets/js/core/schema.js';
import { validateDeck } from '../../web/assets/js/core/schema.js';
import { QuizStateError, InvalidArgumentError, ErrorCode } from '../../web/assets/js/core/errors.js';
import { shuffled, createRng } from '../../web/assets/js/core/random.js';
import { sampleDeck } from './helpers.mjs';

const deck = validateDeck(sampleDeck());

function play(session, pickCorrect = true) {
  while (!session.isComplete) {
    const { question } = session.current();
    const right = question.answer;
    const wrong = question.choices.find((c) => !(Array.isArray(right) ? right : [right]).includes(c.id)).id;
    session.answer(pickCorrect ? right : wrong);
    session.next();
  }
  return session.results();
}

test('a perfect run scores 100%', () => {
  const r = play(QuizSession.create(deck, { seed: 1 }));
  assert.equal(r.score, 3);
  assert.equal(r.percent, 100);
  assert.equal(r.missed.length, 0);
  assert.ok(r.finishedAt);
});

test('a failed run lists every miss with the answer given', () => {
  const r = play(QuizSession.create(deck, { seed: 2 }), false);
  assert.equal(r.score, 0);
  assert.equal(r.missed.length, 3);
  for (const m of r.missed) {
    assert.ok(m.given && rightText(m.question) && m.given !== rightText(m.question));
  }
  assert.deepEqual(Object.keys(r.byCategory).sort(), ['OSI', 'Routing', 'Switching']);
});

test('multi-select must match exactly', () => {
  const s = QuizSession.create(deck, { questionIds: ['q3'] });
  assert.equal(s.answer(['A']).correct, false);
  const s2 = QuizSession.create(deck, { questionIds: ['q3'] });
  assert.equal(s2.answer(['B', 'A']).correct, true);
});

test('the state machine refuses out-of-order calls', () => {
  const s = QuizSession.create(deck, { seed: 3 });
  assert.throws(() => s.next(), QuizStateError);
  assert.throws(() => s.results(), QuizStateError);
  const { question } = s.current();
  assert.throws(
    () => s.answer('nope'),
    (e) => e.code === ErrorCode.QUIZ_ANSWER_INVALID,
  );
  assert.throws(
    () => s.answer([]),
    (e) => e.code === ErrorCode.QUIZ_ANSWER_INVALID,
  );
  s.answer(question.choices[0].id);
  assert.throws(() => s.answer(question.choices[0].id), QuizStateError);
});

test('single-answer questions reject several picks', () => {
  const s = QuizSession.create(deck, { questionIds: ['q1'] });
  assert.throws(() => s.answer(['A', 'B']), QuizStateError);
});

test('filters and limits apply; an empty pool is a clear error', () => {
  assert.equal(QuizSession.create(deck, { limit: 2 }).total, 2);
  assert.equal(QuizSession.create(deck, { difficulty: 'expert' }).total, 1);
  assert.equal(QuizSession.create(deck, { category: 'OSI' }).total, 1);
  assert.throws(
    () => QuizSession.create(deck, { category: 'Nope' }),
    (e) => e.code === ErrorCode.QUIZ_EMPTY,
  );
  assert.throws(() => QuizSession.create(deck, { difficulty: 'godlike' }), InvalidArgumentError);
  assert.throws(() => QuizSession.create(deck, { limit: -1 }), InvalidArgumentError);
  assert.throws(() => QuizSession.create(null), InvalidArgumentError);
});

test('same seed gives the same order; the deck is never mutated', () => {
  const before = JSON.stringify(deck);
  const a = QuizSession.create(deck, { seed: 99 }).toJSON();
  const b = QuizSession.create(deck, { seed: 99 }).toJSON();
  assert.deepEqual(a.order, b.order);
  assert.deepEqual(a.choiceOrder, b.choiceOrder);
  assert.equal(JSON.stringify(deck), before);
});

test('true/false choices keep True before False even when shuffling', () => {
  for (let seed = 0; seed < 20; seed += 1) {
    const s = QuizSession.create(deck, { questionIds: ['q2'], seed });
    assert.deepEqual(
      s.current().question.choices.map((c) => c.text),
      ['True', 'False'],
    );
  }
});

test('save and restore mid-run, including an answered-but-not-advanced question', () => {
  const s = QuizSession.create(deck, { seed: 5 });
  s.answer(s.current().question.choices[0].id);
  const saved = JSON.parse(JSON.stringify(s.toJSON()));
  const r = QuizSession.restore(deck, saved);
  assert.equal(r.isAnswered, true);
  assert.equal(r.score, s.score);
  r.next();
  assert.equal(r.index, 1);
});

test('restore rejects stale or tampered sessions', () => {
  const s = QuizSession.create(deck, { seed: 6 }).toJSON();
  const other = validateDeck(sampleDeck({ id: 'other' }));
  assert.throws(() => QuizSession.restore(other, s), QuizStateError);
  assert.throws(() => QuizSession.restore(deck, { ...s, version: 0 }), QuizStateError);
  assert.throws(() => QuizSession.restore(deck, { ...s, index: 99 }), QuizStateError);
  assert.throws(() => QuizSession.restore(deck, { ...s, order: ['q1', 'zzz'] }), QuizStateError);
  assert.throws(() => QuizSession.restore(deck, null), QuizStateError);
  const edited = validateDeck(sampleDeck());
  edited.questions[0].choices.pop();
  assert.throws(() => QuizSession.restore(edited, s), QuizStateError);
});

test('deck helpers list categories and difficulties in order', () => {
  assert.deepEqual(deckCategories(deck), ['OSI', 'Routing', 'Switching']);
  assert.deepEqual(deckDifficulties(deck), ['entry', 'intermediate', 'expert']);
});

test('shuffled is a non-mutating permutation', () => {
  const src = [1, 2, 3, 4, 5, 6, 7, 8];
  const out = shuffled(src, createRng(42));
  assert.deepEqual(src, [1, 2, 3, 4, 5, 6, 7, 8]);
  assert.deepEqual([...out].sort(), src);
});

test('command questions take typed answers, survive a restore and show the input in results', async () => {
  const { readFile } = await import('node:fs/promises');
  const raw = JSON.parse(await readFile(new URL('../fixtures/valid/commands.json', import.meta.url), 'utf8'));
  const cmd = validateDeck(raw);
  const s = QuizSession.create(cmd, { shuffleQuestions: false });
  const { question } = s.current();
  assert.equal(question.type, 'command');
  assert.throws(
    () => s.answer('   '),
    (e) => e instanceof QuizStateError && e.code === ErrorCode.QUIZ_ANSWER_INVALID,
  );
  assert.throws(
    () => s.answer('x'.repeat(1001)),
    (e) => e instanceof QuizStateError,
  );
  const out = s.answer('sh ip ro');
  assert.equal(out.correct, true);
  assert.deepEqual(out.accept, question.accept);
  const again = QuizSession.restore(cmd, JSON.parse(JSON.stringify(s.toJSON())));
  again.next();
  assert.equal(again.answer('nope').correct, false);
  again.next();
  while (!again.isComplete) {
    again.answer(again.current().question.accept[0]);
    again.next();
  }
  const r = again.results();
  assert.equal(r.missed.length, 2);
  assert.equal(r.missed[0].given, 'nope');
});

/* ------------------------------------------------------ lessons and timers */

const timedDeck = () =>
  validateDeck({
    schema: 'sparkquill.deck/1',
    id: 'timed',
    title: 'Timed',
    questions: [
      { id: 't1', type: 'command', lesson: 'uptime shows load.', prompt: 'Show load.', accept: ['uptime'], timeLimit: 20 },
      {
        id: 't2',
        type: 'multiple-choice',
        prompt: 'Pick A.',
        timeLimit: 10,
        choices: [
          { id: 'A', text: 'a' },
          { id: 'B', text: 'b' },
        ],
        answer: 'A',
      },
      {
        id: 't3',
        type: 'true-false',
        prompt: 'Untimed.',
        choices: [
          { id: 'A', text: 'True' },
          { id: 'B', text: 'False' },
        ],
        answer: 'A',
      },
    ],
  });

test('late answers and timeouts count as wrong, like Python', () => {
  const deck = timedDeck();
  const s = QuizSession.create(deck, { shuffleQuestions: false, seed: 1 });
  assert.ok(s.timed && s.lessons);
  assert.equal(s.timeLimit(deck.questions[0]), 20);
  const late = s.answer('uptime', { elapsed: 21.5 });
  assert.ok(late.timedOut && !late.correct);
  s.next();
  const out = s.timeout();
  assert.ok(out.timedOut && !out.correct);
  assert.deepEqual(out.answer, ['A']);
  s.next();
  assert.ok(s.answer('A', { elapsed: 999 }).correct);
  s.next();
  const r = s.results();
  assert.equal(r.score, 1);
  assert.equal(r.timedOut, 2);
  assert.deepEqual(
    r.missed.map((m) => m.timedOut),
    [true, true],
  );
  assert.equal(QuizSession.restore(deck, s.toJSON()).results().timedOut, 2);
});

test('timers and lessons can be turned off; elapsed is checked', () => {
  const deck = timedDeck();
  const off = QuizSession.create(deck, { shuffleQuestions: false, seed: 1, timed: false, lessons: false });
  assert.ok(!off.timed && !off.lessons);
  assert.equal(off.timeLimit(deck.questions[0]), null);
  assert.ok(off.answer('uptime', { elapsed: 500 }).correct);
  const s = QuizSession.create(deck, { shuffleQuestions: false, seed: 1 });
  assert.throws(() => s.answer('uptime', { elapsed: -1 }), InvalidArgumentError);
  s.answer('uptime', { elapsed: 3 });
  assert.throws(() => s.timeout(), QuizStateError);
});

test('exam pace: 72 seconds a question, in whole minutes', () => {
  assert.deepEqual([1, 5, 10, 50, 100, 5000].map(examPace), [2, 6, 12, 60, 120, MAX_EXAM_MINUTES]);
});

test('an exam has one clock, no question timers and no lessons', () => {
  const s = QuizSession.create(deck, { examMinutes: 30, seed: 1 });
  assert.equal(s.examMinutes, 30);
  assert.equal(s.examEndsAt - Date.parse(s.state.startedAt), 30 * 60_000);
  assert.ok(!s.timed && !s.lessons);
  assert.equal(QuizSession.restore(deck, s.toJSON()).examEndsAt, s.examEndsAt);
  assert.equal(QuizSession.create(deck).examEndsAt, null);
  for (const examMinutes of [0, -1, 1.5, Number.NaN, '30', MAX_EXAM_MINUTES + 1]) {
    assert.throws(() => QuizSession.create(deck, { examMinutes }), InvalidArgumentError);
    const saved = s.toJSON();
    saved.settings.examMinutes = examMinutes;
    if (!Number.isNaN(examMinutes)) assert.throws(() => QuizSession.restore(deck, saved), QuizStateError);
  }
});

test('finish() marks the open questions as unanswered and stops the clock at the end of the exam', () => {
  const s = QuizSession.create(deck, { examMinutes: 10, seed: 1 });
  s.answer(s.current().question.answer, { elapsed: 3.14159 });
  s.next();
  s.state.startedAt = new Date(Date.now() - 3600_000).toISOString();
  s.finish();
  const r = s.results();
  assert.deepEqual([r.score, r.total, r.unanswered, r.missed.length], [1, 3, 2, 2]);
  assert.equal(Date.parse(r.finishedAt), s.examEndsAt);
  assert.equal(r.answers[0].seconds, 3.1);
  assert.ok(r.answers[0].isCorrect && r.answers[2].unanswered);
  assert.throws(() => s.finish(), QuizStateError);
});

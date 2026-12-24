/** Mock exams: the same plan as Python, and a run that follows it. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { QuizSession, mockPlan } from '../../web/assets/js/core/engine.js';
import { validateDeck } from '../../web/assets/js/core/schema.js';

const cases = JSON.parse(readFileSync(new URL('../fixtures/mock.json', import.meta.url), 'utf8'));

test('plans match Python, and a run follows its plan', () => {
  for (const { deck: raw, plan } of cases) {
    const deck = validateDeck(raw);
    assert.deepEqual(mockPlan(deck), plan);
    const session = QuizSession.create(deck, { mock: true });
    const order = session.toJSON().order;
    assert.equal(new Set(order).size, plan.questions);
    for (const { category, count } of plan.shares) {
      assert.equal(order.filter((id) => deck.questions.find((q) => q.id === id).category === category).length, count);
    }
    assert.equal(session.examMinutes, plan.minutes);
    assert.equal(QuizSession.create(deck, { mock: true, examMinutes: 5 }).examMinutes, 5);
  }
});

test('a mock picks its own questions, and needs an exam', () => {
  const deck = validateDeck(cases[0].deck);
  assert.throws(() => QuizSession.create(deck, { mock: true, limit: 5 }), /picks its own/);
  assert.throws(() => QuizSession.create({ ...deck, exam: undefined }, { mock: true }), /no mock exam/);
  assert.equal(QuizSession.create(deck).examMinutes, null);
});

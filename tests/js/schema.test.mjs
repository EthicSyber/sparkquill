import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateDeck, validateQuestion, checkQuestion, slugify, answerIds, validateCatalog, LIMITS } from '../../web/assets/js/core/schema.js';
import { DeckValidationError, QuestionValidationError } from '../../web/assets/js/core/errors.js';
import { sampleDeck } from './helpers.mjs';

test('a valid deck round-trips and is a fresh copy', () => {
  const raw = sampleDeck();
  const deck = validateDeck(raw);
  assert.equal(deck.questions.length, 3);
  assert.notEqual(deck.questions[0], raw.questions[0]);
  assert.deepEqual(validateDeck(deck), deck);
});

test('reports every problem, not just the first', () => {
  const raw = sampleDeck({ id: 'Bad Id', title: '' });
  raw.questions[0].answer = 'Z';
  raw.questions[1].choices = [{ id: 'A', text: 'True' }];
  try {
    validateDeck(raw);
    assert.fail('should throw');
  } catch (err) {
    assert.ok(err instanceof DeckValidationError);
    const paths = err.issues.map((i) => i.path);
    assert.ok(paths.includes('id'));
    assert.ok(paths.includes('title'));
    assert.ok(paths.includes('questions[0].answer'));
    assert.ok(paths.includes('questions[1].choices'));
  }
});

test('rejects duplicate question ids, duplicate choices and non-objects', () => {
  const raw = sampleDeck();
  raw.questions[1].id = 'q1';
  assert.throws(() => validateDeck(raw), /duplicate|failed/);
  const dupChoice = sampleDeck();
  dupChoice.questions[0].choices[1].text = 'network';
  assert.throws(() => validateDeck(dupChoice), DeckValidationError);
  assert.throws(() => validateDeck(null), DeckValidationError);
  assert.throws(() => validateDeck([]), DeckValidationError);
});

test('enforces limits so hostile files cannot blow up the page', () => {
  const raw = sampleDeck();
  raw.questions[0].prompt = 'x'.repeat(LIMITS.maxPrompt + 1);
  assert.throws(() => validateDeck(raw), DeckValidationError);
  const many = sampleDeck({ questions: Array.from({ length: LIMITS.maxQuestions + 1 }, () => sampleDeck().questions[0]) });
  assert.throws(() => validateDeck(many), DeckValidationError);
});

test('multi-select needs an array of 2+ valid ids and at least one wrong choice', () => {
  const base = sampleDeck().questions[2];
  assert.deepEqual(validateQuestion(base).answer, ['A', 'B']);
  assert.throws(() => validateQuestion({ ...base, answer: 'A' }), QuestionValidationError);
  assert.throws(() => validateQuestion({ ...base, answer: ['A'] }), QuestionValidationError);
  assert.throws(() => validateQuestion({ ...base, answer: ['A', 'B', 'C'] }), QuestionValidationError);
  assert.throws(() => validateQuestion({ ...base, answer: ['A', 'Q'] }), QuestionValidationError);
});

test('difficulty must be an exact tier; aliases belong to the converter', () => {
  const q = { ...sampleDeck().questions[0], difficulty: 'Easy' };
  assert.equal(checkQuestion(q).issues[0].path, 'question.difficulty');
});

test('unknown fields are rejected at every level', () => {
  const raw = sampleDeck({ author: 'me' });
  raw.questions[0].hint = 'x';
  raw.questions[0].choices[0].correct = true;
  try {
    validateDeck(raw);
    assert.fail('should throw');
  } catch (err) {
    assert.deepEqual(err.issues.map((i) => i.path).sort(), ['author', 'questions[0].choices[0].correct', 'questions[0].hint']);
  }
});

test('exhibit code keeps its internal whitespace', () => {
  const q = validateQuestion({ ...sampleDeck().questions[0], code: '\nR1# show ip route\n  O  10.0.0.0/8   \n' });
  assert.equal(q.code, 'R1# show ip route\n  O  10.0.0.0/8');
});

test('slugify and answerIds helpers', () => {
  assert.equal(slugify('CCNA: Routing & OSPF!'), 'ccna-routing-ospf');
  assert.equal(slugify('   '), 'deck');
  assert.equal(slugify('Café déjà vu'), 'cafe-deja-vu');
  assert.deepEqual(answerIds({ answer: 'A' }), ['A']);
  assert.deepEqual(answerIds({ answer: ['A', 'C'] }), ['A', 'C']);
});

test('catalog validation catches bad file names and duplicates', () => {
  const ok = { schema: 'sparkquill.catalog/1', decks: [{ id: 'a', file: 'a.json', title: 'A', count: 1 }] };
  assert.equal(validateCatalog(ok).decks.length, 1);
  assert.throws(() => validateCatalog({ ...ok, decks: [{ id: 'a', file: '../etc/passwd', title: 'A' }] }), DeckValidationError);
  assert.throws(() => validateCatalog({ ...ok, decks: [ok.decks[0], ok.decks[0]] }), DeckValidationError);
});

test('study guides in the catalog must be Academy pages', () => {
  const withGuides = (guides) => validateCatalog({ schema: 'sparkquill.catalog/1', decks: [{ id: 'a', file: 'a.json', title: 'A', guides }] }).decks[0].guides;
  const guide = { title: 'Subnetting', url: 'academy/networking-reference/subnetting.html' };
  assert.deepEqual(withGuides([guide]), [guide]);
  assert.deepEqual(withGuides(undefined), []);
  for (const bad of ['x', [null], [{ url: guide.url }], [{ title: 'A', url: 'javascript:alert(1)' }], [{ title: 'A', url: 'https://example.com/a.html' }]]) {
    assert.throws(() => withGuides(bad), DeckValidationError);
  }
});

/** The math core in JavaScript says what the Python one says: tests/fixtures/math.json, written by scripts/make_fixtures.py. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { ErrorCode, GraphError, InvalidArgumentError, MathError, QuizStateError, SparkQuillError } from '../../web/assets/js/core/errors.js';
import { QuizSession } from '../../web/assets/js/core/engine.js';
import { FORMS, FORM_NOTES, isMathMatch, judge } from '../../web/assets/js/core/matching.js';
import { mathKit, needMathKit, provideMathKit } from '../../web/assets/js/core/mathkit.js';
import { validateDeck } from '../../web/assets/js/core/schema.js';
import { checkAnswer } from '../../web/assets/js/core/math/answer.js';
import { TOOLS } from '../../web/assets/js/core/math/catalog.js';
import { graphData, graphProblem, parseGraph } from '../../web/assets/js/core/math/graph.js';
import '../../web/assets/js/core/math/kit.js';
import { graphOf } from '../../web/assets/js/core/math/plot.js';
import { mathProblem, toMathml, toPlain } from '../../web/assets/js/core/math/tex.js';
import { NAMES, run } from '../../web/assets/js/core/math/tools.js';

const fixture = JSON.parse(await readFile(new URL('../fixtures/math.json', import.meta.url), 'utf8'));

/** What `work` gives, or the SparkQuillError it throws, as the fixture has it. */
function attempt(work) {
  try {
    return JSON.parse(JSON.stringify(work()));
  } catch (err) {
    if (!(err instanceof MathError)) throw err;
    assert.ok(err instanceof SparkQuillError);
    return { error: err.code, message: err.message, hint: err.hint || '' };
  }
}

test('every line gives the Python answer, with the same steps', () => {
  for (const { line, result } of fixture.run)
    assert.deepEqual(
      attempt(() => run(line)),
      result,
      line,
    );
});

test('every answer and every step can be shown as a formula', () => {
  for (const { line, result } of fixture.run) {
    for (const { tex } of result ? [{ tex: result.typed }, result, ...(result.steps ?? [])] : []) {
      if (tex) assert.equal(mathProblem(tex), null, `${line}: ${tex}`);
    }
  }
});

test('typed answers are marked the same', () => {
  for (const { call, result } of fixture.answers)
    assert.deepEqual(
      attempt(() => checkAnswer(...call)),
      result,
      JSON.stringify(call),
    );
});

test('formulas and graphs are read the same', () => {
  for (const { tex, result } of fixture.tex)
    assert.deepEqual(
      attempt(() => [toMathml(tex), toPlain(tex)]),
      result,
      tex,
    );
  for (const { lines, problem, result } of fixture.graphs) {
    assert.deepEqual(attempt(() => graphData(parseGraph(lines))), result, lines); // prettier-ignore
    assert.equal(graphProblem(lines), problem);
  }
  assert.throws(() => parseGraph('y = x'), GraphError);
});

test('the list of tools and forms is the Python one', () => {
  assert.deepEqual([...FORMS], fixture.forms);
  assert.deepEqual(TOOLS.map((t) => t.name).sort(), [...NAMES].sort());
  assert.deepEqual(Object.keys(FORM_NOTES), fixture.forms.slice(1));
});

test('the graph of a line on the math page can be drawn', () => {
  for (const line of [
    'x^2',
    '2x + 3 = 11',
    'solve(t^2 = t + 1)',
    '1/x',
    'tan(x)',
    'y = 2x',
    'diff(ln(x))',
    '2x - 3y <= 6',
    '-3 <= 2x + 1 < 7',
    't^2 > 4',
    '|x - 1/3| < sqrt(2)',
    'x^2 <= 0',
    'x < 1 or x > 1',
    "y' = x - y, y(0) = 1",
    "P' = P*(1 - P/10), P(0) = 1",
    "rests(y' = y*(3 - y))",
    "euler(y' = x + y, y(0) = 1, 1, 4)",
    'combine([2, -1], [[1, 2], [3, 0]])',
    'weights([7, 4], [[1, 2], [3, 0]])',
    'weights([1, 2], [[1, 1]])',
    'independent([1, 2], [2, 4])',
    'cosine([1, 2], [-3, 1])',
  ]) {
    assert.equal(graphProblem(graphOf(line)), null, line);
  }
  for (const line of [
    '3',
    'x + y = 1',
    'i x',
    '2 +',
    'gcd(4, 6)',
    '{1, 2}',
    '[1, 2]',
    'dot([1, 2, 3], [4, 5, 6])',
    'combine([a, 1], [[1, 2], [3, 0]])',
    'p and q',
    'x < x',
    '1 < 2',
    'x*y < 1',
    'x > 0 and y > 0',
    "y'' = y",
    "y' = a*y",
  ])
    assert.equal(graphOf(line), null, line);
});

const deck = validateDeck({
  schema: 'sparkquill.deck/1',
  id: 'math',
  title: 'Math',
  questions: [{ id: 'q1', type: 'command', prompt: 'Simplify $`\\frac{2}{4}`$.', accept: ['1/2'], match: 'math', form: 'simplest' }],
});
const session = (options) => QuizSession.create(deck, options);

test('an answer that is unreadable or not finished goes back to the player', () => {
  const quiz = session();
  assert.throws(
    () => quiz.answer('1/'),
    (e) => e instanceof QuizStateError && e.code === ErrorCode.QUIZ_ANSWER_INVALID,
  );
  assert.throws(
    () => quiz.answer('2/4'),
    (e) => e.message === FORM_NOTES.simplest,
  );
  assert.equal(quiz.isAnswered, false);
  assert.equal(quiz.answer('1/2').correct, true);
});

test('an exam marks the form instead of giving it away', () => {
  assert.equal(session({ examMinutes: 5 }).answer('2/4').correct, false);
});

test('math is marked by isMathMatch and judge, and says so when the core is missing', () => {
  assert.equal(isMathMatch('0.5', ['1/2']), true);
  assert.equal(isMathMatch('1/', ['1/2']), false);
  assert.equal(judge('2/4', ['1/2'], 'simplest'), 'form');
  const kit = mathKit();
  provideMathKit(null);
  assert.throws(() => needMathKit(), InvalidArgumentError);
  provideMathKit(kit);
});

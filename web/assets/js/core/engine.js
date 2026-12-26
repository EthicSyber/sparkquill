/**
 * SparkQuill quiz engine.
 *
 * A QuizSession is a small state machine over a validated deck:
 *
 *   create() ──► [question shown] ──answer()──► [answered] ──next()──► …
 *                                                     └──── last one ──► complete
 *
 * It holds no DOM references and never mutates the deck, so it can be
 * tested in Node and saved/restored with toJSON()/restore().
 */
import { QuizStateError, InvalidArgumentError, MathError, ErrorCode, ensure } from './errors.js';
import { createRng, newSeed, shuffled } from './random.js';
import { DIFFICULTIES, answerIds, givenText, isPlainObject, matchingOptions } from './schema.js';
import { FORM_NOTES, MATH_MODE, isMatch, judge, trim, MAX_INPUT } from './matching.js';

export const SESSION_VERSION = 1;

/** Minutes an exam may last. */
export const MAX_EXAM_MINUTES = 600;
/** Exam pacing: the CCNA gives 120 minutes for about 100 questions. */
export const EXAM_SECONDS_PER_QUESTION = 72;

/** The usual number of minutes for an exam of `count` questions. */
export function examPace(count) {
  return Math.min(MAX_EXAM_MINUTES, Math.max(1, Math.ceil((count * EXAM_SECONDS_PER_QUESTION) / 60)));
}

/** Share `count` questions out by weight. What is left over goes to the largest remainders. */
function shareOut(domains, count) {
  const total = domains.reduce((sum, d) => sum + d.weight, 0);
  const shares = domains.map((d) => Math.floor((d.weight * count) / total));
  const rest = (i) => (domains[i].weight * count) % total;
  const left = count - shares.reduce((a, b) => a + b, 0);
  const byRest = domains.map((_, i) => i).sort((a, b) => rest(b) - rest(a) || a - b);
  for (const i of byRest.slice(0, left)) shares[i] += 1;
  return domains.map((d, i) => ({ category: d.category, count: shares[i] }));
}

/**
 * The largest mock exam the deck has questions for with every domain at its real share, or null without `exam`.
 * The clock runs at the pace of the real exam, or `examPace` when that has none.
 * @returns {{questions: number, minutes: number, shares: {category: string, count: number}[]} | null}
 */
export function mockPlan(deck) {
  if (!deck.exam) return null;
  const { questions, minutes, domains } = deck.exam;
  const have = (category) => deck.questions.filter((q) => q.category === category).length;
  const most = new Map(domains.map((d) => [d.category, have(d.category)]));
  let count = Math.min(questions, deck.questions.length);
  let shares = shareOut(domains, count);
  while (count > 1 && shares.some((s) => s.count > most.get(s.category))) {
    count -= 1;
    shares = shareOut(domains, count);
  }
  return { questions: count, minutes: minutes ? Math.ceil((count * minutes) / questions) : examPace(count), shares };
}

export class QuizSession {
  /** Use QuizSession.create or QuizSession.restore. */
  constructor(deck, state) {
    this.deck = deck;
    this.state = state;
    this.byId = new Map(deck.questions.map((q) => [q.id, q]));
  }

  /**
   * Start a new session.
   * @param {object} deck  A deck returned by validateDeck.
   * @param {object} [options]
   * @param {boolean} [options.shuffleQuestions=true]
   * @param {boolean} [options.shuffleChoices=true]
   * @param {number}  [options.limit]       Max number of questions.
   * @param {string}  [options.difficulty]  Only this tier.
   * @param {string}  [options.category]    Only this category.
   * @param {string[]} [options.questionIds] Only these questions (e.g. "retry missed").
   * @param {number}  [options.seed]        For reproducible order.
   * @param {boolean} [options.timed=true]   false ignores every question's timeLimit.
   * @param {boolean} [options.lessons=true] false skips lesson briefings.
   * @param {number}  [options.examMinutes] Makes the run an exam: one clock for the whole run, which starts now
   *   and never pauses. Question timers and lessons are off.
   * @param {boolean} [options.mock=false]  A mock of the deck's real `exam`: mockPlan says how many questions come
   *   from each domain and, without examMinutes, how long it lasts.
   */
  static create(deck, options = {}) {
    ensure(deck && Array.isArray(deck.questions), InvalidArgumentError, 'QuizSession.create needs a validated deck.');
    const {
      shuffleQuestions = true,
      shuffleChoices = true,
      limit,
      difficulty,
      category,
      questionIds,
      seed = newSeed(),
      timed = true,
      lessons = true,
      mock = false,
    } = options;
    const plan = mock ? mockPlan(deck) : null;
    if (mock) {
      ensure(plan, InvalidArgumentError, `The deck "${deck.id}" has no mock exam.`, { hint: 'Decks with an "exam" have one.' });
      ensure(!limit && !difficulty && !category && !questionIds, InvalidArgumentError, 'A mock exam picks its own questions.', {
        hint: 'Leave out the limit, difficulty and category.',
      });
    }
    const examMinutes = options.examMinutes ?? plan?.minutes ?? null;
    const exam = examMinutes !== null;

    if (difficulty !== undefined && difficulty !== '') {
      ensure(DIFFICULTIES.includes(difficulty), InvalidArgumentError, `Unknown difficulty "${difficulty}".`);
    }
    if (limit !== undefined && limit !== null && limit !== '') {
      ensure(Number.isInteger(limit) && limit > 0, InvalidArgumentError, 'Question limit must be a positive whole number.');
    }

    if (exam) {
      ensure(
        Number.isInteger(examMinutes) && examMinutes > 0 && examMinutes <= MAX_EXAM_MINUTES,
        InvalidArgumentError,
        `Exam minutes must be a whole number from 1 to ${MAX_EXAM_MINUTES}.`,
      );
    }

    let pool = deck.questions;
    if (difficulty) pool = pool.filter((q) => q.difficulty === difficulty);
    if (category) pool = pool.filter((q) => q.category === category);
    if (Array.isArray(questionIds)) {
      const wanted = new Set(questionIds);
      pool = pool.filter((q) => wanted.has(q.id));
    }

    ensure(pool.length > 0, QuizStateError, 'No questions match those settings.', {
      code: ErrorCode.QUIZ_EMPTY,
      hint: 'Try a different difficulty or category.',
      details: { difficulty, category },
    });

    const rng = createRng(seed);
    if (plan) {
      const picked = new Set(
        plan.shares.flatMap(({ category: name, count }) =>
          shuffled(
            pool.filter((q) => q.category === name),
            rng,
          )
            .slice(0, count)
            .map((q) => q.id),
        ),
      );
      pool = pool.filter((q) => picked.has(q.id));
    }
    let order = pool.map((q) => q.id);
    if (shuffleQuestions) order = shuffled(order, rng);
    if (limit) order = order.slice(0, limit);

    const choiceOrder = {};
    for (const qid of order) {
      const q = deck.questions.find((x) => x.id === qid);
      const ids = (q.choices || []).map((c) => c.id);
      // True/false keeps its natural order; shuffling it only confuses.
      choiceOrder[qid] = (shuffleChoices && q.type !== 'true-false') || q.type === 'ordering' ? shuffled(ids, rng) : ids;
      // An ordering question is always mixed up, and never right from the start.
      if (q.type === 'ordering' && choiceOrder[qid].every((id, i) => id === q.answer[i])) choiceOrder[qid].push(choiceOrder[qid].shift());
    }

    return new QuizSession(deck, {
      version: SESSION_VERSION,
      deckId: deck.id,
      seed,
      order,
      choiceOrder,
      index: 0,
      responses: [],
      startedAt: new Date().toISOString(),
      finishedAt: null,
      settings: {
        shuffleQuestions,
        shuffleChoices,
        limit: limit || null,
        difficulty: difficulty || null,
        category: category || null,
        timed: timed !== false && !exam,
        lessons: lessons !== false && !exam,
        examMinutes,
        mock: Boolean(mock),
      },
    });
  }

  /**
   * Rebuild a session from toJSON() output. Throws QuizStateError if the saved
   * state no longer matches the deck (e.g. the deck was edited since).
   */
  static restore(deck, saved) {
    const fail = (why) => {
      throw new QuizStateError(`Saved quiz cannot be resumed: ${why}.`, { hint: 'Start a new quiz instead.' });
    };
    if (!saved || typeof saved !== 'object') fail('no saved data');
    if (saved.version !== SESSION_VERSION) fail('it was saved by a different SparkQuill version');
    if (saved.deckId !== deck.id) fail('it belongs to another deck');
    if (!Array.isArray(saved.order) || !saved.order.length) fail('question order is missing');
    const ids = new Set(deck.questions.map((q) => q.id));
    for (const qid of saved.order) {
      if (!ids.has(qid)) fail('the deck has changed');
      const q = deck.questions.find((x) => x.id === qid);
      const co = saved.choiceOrder?.[qid];
      const qc = q.choices || [];
      if (!Array.isArray(co) || co.length !== qc.length || !co.every((c) => qc.some((x) => x.id === c))) {
        fail('the deck has changed');
      }
    }
    if (!Number.isInteger(saved.index) || saved.index < 0 || saved.index > saved.order.length) fail('position is invalid');
    if (!Array.isArray(saved.responses) || saved.responses.length > saved.order.length) fail('answers are invalid');
    saved.responses.forEach((r, i) => {
      if (!r || r.questionId !== saved.order[i] || !(Array.isArray(r.choiceIds) || typeof r.input === 'string' || isPlainObject(r.pairs))) {
        fail('answers are out of order');
      }
    });
    if (saved.responses.length < saved.index || saved.responses.length > saved.index + 1) fail('answers are out of step');
    const minutes = saved.settings?.examMinutes ?? null;
    if (minutes !== null && !(Number.isInteger(minutes) && minutes > 0 && minutes <= MAX_EXAM_MINUTES && !Number.isNaN(Date.parse(saved.startedAt)))) {
      fail('its exam clock is invalid');
    }
    return new QuizSession(deck, structuredCloneSafe(saved));
  }

  get total() {
    return this.state.order.length;
  }

  get index() {
    return this.state.index;
  }

  get isComplete() {
    return this.state.index >= this.total;
  }

  /** Has the current question already been answered? */
  get isAnswered() {
    return this.state.responses.length > this.state.index;
  }

  /** False when the run was started with timers off. */
  get timed() {
    return this.state.settings?.timed !== false;
  }

  /** False when the run was started with lessons off. */
  get lessons() {
    return this.state.settings?.lessons !== false;
  }

  /** Length of the exam in minutes, or null for a practice run. */
  get examMinutes() {
    return this.state.settings?.examMinutes ?? null;
  }

  /** When the exam clock runs out (milliseconds since 1970), or null for a practice run. */
  get examEndsAt() {
    return this.examMinutes === null ? null : Date.parse(this.state.startedAt) + this.examMinutes * 60_000;
  }

  /** Seconds allowed for a question in this run, or null when untimed. */
  timeLimit(question) {
    return this.timed && question.timeLimit ? question.timeLimit : null;
  }

  get score() {
    return this.state.responses.filter((r) => r.correct).length;
  }

  /** The current question, with choices in display order. */
  current() {
    if (this.isComplete) throw new QuizStateError('The quiz is already complete.');
    const qid = this.state.order[this.state.index];
    const q = this.byId.get(qid);
    const choices = this.state.choiceOrder[qid].map((cid) => q.choices.find((c) => c.id === cid));
    if (q.type === 'command') {
      return {
        number: this.state.index + 1,
        total: this.total,
        question: { ...q },
        response: this.isAnswered ? this.state.responses[this.state.index] : null,
      };
    }
    return {
      number: this.state.index + 1,
      total: this.total,
      question: { ...q, choices },
      response: this.isAnswered ? this.state.responses[this.state.index] : null,
    };
  }

  /**
   * Answer the current question.
   * @param {string|string[]|object} selection  One choice id, several for multi-select, all of them in order for
   *   ordering, { choiceId: option } for matching, or the typed text.
   * @param {{elapsed?: number}} [options]  Seconds taken, kept with the answer. On a timed question a late answer is recorded but wrong.
   * @returns {{correct:boolean, choiceIds:string[], answer:string[], explanation?:string, timedOut:boolean}}
   */
  answer(selection, { elapsed } = {}) {
    if (this.isComplete) throw new QuizStateError('Cannot answer: the quiz is complete.');
    if (this.isAnswered) throw new QuizStateError('This question has already been answered.');
    const { question } = this.current();
    if (question.type === 'command') return this.answerTyped(question, selection, elapsed);
    if (question.type === 'matching') return this.answerPairs(question, selection, elapsed);
    const isOrdering = question.type === 'ordering';
    const picked = [...new Set(Array.isArray(selection) ? selection : [selection])];
    const invalid = (why) => new QuizStateError(why, { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: 'Pick a choice first.' });
    if (!picked.length) throw invalid('No choice was selected.');
    if (isOrdering && picked.length !== question.choices.length) {
      throw new QuizStateError('Put every choice in order.', { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: 'Name each one once.' });
    }
    if (question.type !== 'multi-select' && !isOrdering && picked.length > 1) throw invalid('Only one choice can be selected.');
    for (const id of picked) {
      if (!question.choices.some((c) => c.id === id)) throw invalid(`"${id}" is not a choice for this question.`);
    }
    const late = this.isLate(question, elapsed);
    const expected = answerIds(question);
    const correct = !late && picked.length === expected.length && expected.every((id, i) => (isOrdering ? picked[i] === id : picked.includes(id)));
    // Keep the order the choices were shown in, for stable display and storage.
    const choiceIds = isOrdering ? picked : question.choices.map((c) => c.id).filter((id) => picked.includes(id));
    this.state.responses.push(record({ questionId: question.id, choiceIds, correct }, late, elapsed));
    return { correct, choiceIds, answer: expected, explanation: question.explanation, timedOut: late };
  }

  /** The clock ran out before an answer: record the current question as timed out (wrong). */
  timeout() {
    if (this.isComplete) throw new QuizStateError('Cannot time out: the quiz is complete.');
    if (this.isAnswered) throw new QuizStateError('This question has already been answered.');
    const { question } = this.current();
    this.state.responses.push(record({ questionId: question.id, ...blank(question), correct: false }, true, this.timeLimit(question)));
    return {
      correct: false,
      timedOut: true,
      input: '',
      choiceIds: [],
      pairs: {},
      answer: answerIds(question),
      accept: question.accept,
      explanation: question.explanation,
    };
  }

  /** @private */
  isLate(question, elapsed) {
    const limit = this.timeLimit(question);
    if (elapsed !== undefined && elapsed !== null && (typeof elapsed !== 'number' || !Number.isFinite(elapsed) || elapsed < 0)) {
      throw new InvalidArgumentError('elapsed must be a number of seconds, 0 or more.');
    }
    return Boolean(limit && elapsed !== undefined && elapsed !== null && elapsed > limit);
  }

  /** Matching questions: `selection` is { choiceId: option } with every choice in it. */
  answerPairs(question, selection, elapsed) {
    const invalid = (why, hint) => new QuizStateError(why, { code: ErrorCode.QUIZ_ANSWER_INVALID, hint });
    const { choices } = question;
    if (!isPlainObject(selection) || Object.keys(selection).length !== choices.length || !choices.every((c) => Object.hasOwn(selection, c.id))) {
      throw invalid('Every choice needs a match.', 'Pick an option for each one.');
    }
    const options = matchingOptions(question);
    for (const option of Object.values(selection)) {
      if (!options.includes(option)) throw invalid(`"${option}" is not an option for this question.`, 'Pick one from the list.');
    }
    const late = this.isLate(question, elapsed);
    const correct = !late && choices.every((c) => selection[c.id] === c.pair);
    const pairs = Object.fromEntries(choices.map((c) => [c.id, selection[c.id]]));
    this.state.responses.push(record({ questionId: question.id, pairs, correct }, late, elapsed));
    return { correct, pairs, choiceIds: [], answer: [], explanation: question.explanation, timedOut: late };
  }

  /** @private Marks a typed answer. Math that can't be read, or isn't yet in the form asked for, goes back to the player. */
  isRight(question, input, late) {
    if (question.match !== MATH_MODE) return !late && isMatch(input, question.accept, question.match, question.caseSensitive, question);
    let found;
    try {
      found = judge(input, question.accept, question.form, question.tolerance);
    } catch (err) {
      if (!(err instanceof MathError)) throw err;
      throw new QuizStateError(err.message, { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: err.hint || 'Check how it is written.' });
    }
    // Not in an exam, because it would mark the answer.
    if (found === 'form' && !late && this.examMinutes === null) {
      throw new QuizStateError(FORM_NOTES[question.form], { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: 'Keep going from there.' });
    }
    return !late && found === 'right';
  }

  /** Typed answers ("command" questions). */
  answerTyped(question, input, elapsed) {
    if (typeof input !== 'string' || !trim(input)) {
      throw new QuizStateError('Type an answer first.', { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: 'Type a command or a line of code.' });
    }
    if (input.length > MAX_INPUT) {
      throw new QuizStateError('That answer is too long.', { code: ErrorCode.QUIZ_ANSWER_INVALID, hint: `Keep it under ${MAX_INPUT} characters.` });
    }
    const late = this.isLate(question, elapsed);
    const correct = this.isRight(question, input, late);
    this.state.responses.push(record({ questionId: question.id, input, correct }, late, elapsed));
    return { correct, input, choiceIds: [], answer: [], accept: question.accept, explanation: question.explanation, timedOut: late };
  }

  /** Move to the next question. Returns false when the quiz just finished. */
  next() {
    if (this.isComplete) throw new QuizStateError('The quiz is already complete.');
    if (!this.isAnswered) throw new QuizStateError('Answer the current question before moving on.');
    this.state.index += 1;
    if (this.isComplete) {
      this.state.finishedAt = new Date().toISOString();
      return false;
    }
    return true;
  }

  /**
   * End the run now. Every question without an answer counts as wrong and is marked
   * `unanswered`. For an exam whose clock ran out, or one handed in early.
   */
  finish() {
    if (this.isComplete) throw new QuizStateError('The quiz is already complete.');
    for (const questionId of this.state.order.slice(this.state.responses.length)) {
      this.state.responses.push({ questionId, ...blank(this.byId.get(questionId)), correct: false, unanswered: true });
    }
    this.state.index = this.total;
    const now = Date.now();
    this.state.finishedAt = new Date(this.examEndsAt === null ? now : Math.min(now, this.examEndsAt)).toISOString();
  }

  /** Summary for the results screen. Only valid once complete. */
  results() {
    if (!this.isComplete) throw new QuizStateError('Results are only available once the quiz is complete.');
    const total = this.total;
    const score = this.score;
    const byCategory = {};
    const byDifficulty = {};
    const answers = [];
    for (const r of this.state.responses) {
      const q = this.byId.get(r.questionId);
      tally(byCategory, q.category || 'General', r.correct);
      tally(byDifficulty, q.difficulty || 'unrated', r.correct);
      answers.push({
        question: q,
        isCorrect: r.correct,
        given: givenText(q, r),
        seconds: r.seconds ?? null,
        timedOut: Boolean(r.timedOut),
        unanswered: Boolean(r.unanswered),
      });
    }
    return {
      deckId: this.deck.id,
      deckTitle: this.deck.title,
      score,
      total,
      percent: total ? Math.round((score / total) * 100) : 0,
      byCategory,
      byDifficulty,
      answers,
      missed: answers.filter((a) => !a.isCorrect),
      timedOut: answers.filter((a) => a.timedOut).length,
      unanswered: answers.filter((a) => a.unanswered).length,
      examMinutes: this.examMinutes,
      startedAt: this.state.startedAt,
      finishedAt: this.state.finishedAt,
      settings: this.state.settings,
    };
  }

  toJSON() {
    return structuredCloneSafe(this.state);
  }
}

/** Categories present in a deck, sorted, for the setup screen. */
export function deckCategories(deck) {
  return [...new Set(deck.questions.map((q) => q.category).filter(Boolean))].sort((a, b) => a.localeCompare(b));
}

/** Difficulty tiers present in a deck, in tier order. */
export function deckDifficulties(deck) {
  const present = new Set(deck.questions.map((q) => q.difficulty).filter(Boolean));
  return DIFFICULTIES.filter((d) => present.has(d));
}

/** The answer of a question nobody answered. */
function blank(question) {
  if (question.type === 'command') return { input: '' };
  return question.type === 'matching' ? { pairs: {} } : { choiceIds: [] };
}

function record(entry, late, elapsed) {
  if (late) entry.timedOut = true;
  if (typeof elapsed === 'number') entry.seconds = Math.round(elapsed * 10) / 10;
  return entry;
}

function tally(bucket, key, correct) {
  bucket[key] ??= { correct: 0, total: 0 };
  bucket[key].total += 1;
  if (correct) bucket[key].correct += 1;
}

function structuredCloneSafe(value) {
  return JSON.parse(JSON.stringify(value));
}

/**
 * SparkQuill deck schema: validation and normalisation.
 *
 * On a page without the math core (core/mathkit.js) formulas, graphs and math
 * answers are not looked at; the pages that show questions all have it.
 *
 * A deck is plain JSON:
 * {
 *   "schema": "sparkquill.deck/1",
 *   "id": "ccna-subnetting",            // lowercase slug, unique per site
 *   "title": "Subnetting",
 *   "description": "…",                 // optional
 *   "tags": ["addressing", "ccna"],     // optional
 *   "questions": [Question, …]
 * }
 *
 * Question:
 * {
 *   "id": "q1",                          // unique inside the deck
 *   "type": "multiple-choice" | "true-false" | "multi-select" | "command" | "ordering" | "matching",
 *   "prompt": "…",
 *   "code": "Router# show ip route …",   // optional, shown monospace
 *   "graph": "alt: …\ny = m*x",          // optional, see core/math/graph.js
 *   "choices": [{ "id": "A", "text": "…" }, …],
 *   "answer": "A",                       // id of the correct choice
 *                                        // multi-select: ["B", "C"] (2 or more ids)
 *                                        // ordering: every id, in the right order
 *                                        // matching: none; each choice has a "pair"
 *   "category": "Subnetting",            // optional
 *   "difficulty": "entry" | "intermediate" | "advanced" | "expert", // optional, exact
 *   "explanation": "…",                  // optional
 *   "lesson": "…",                       // optional briefing shown before the question
 *   "timeLimit": 30                      // optional, whole seconds (5-900)
 * }
 *
 * The canonical definition is schema/deck.schema.json; the Python package
 * (sparkquill.schema) implements the same rules. tests/fixtures keeps all
 * three in step, so change them together.
 *
 * validateDeck never trusts its input: it reports every problem it finds
 * (as DeckValidationError.issues) and returns a fresh, normalised copy.
 */
import { DeckValidationError, QuestionValidationError, ErrorCode } from './errors.js';
import { CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, FORMS, MATH_MODE, QUESTION_MODES, isMatch, isMathMatch, regexProblem } from './matching.js';
import { mathKit } from './mathkit.js';

export const DECK_SCHEMA = 'sparkquill.deck/1';
export const QUESTION_TYPES = Object.freeze(['multiple-choice', 'true-false', 'multi-select', 'command', 'ordering', 'matching']);
export const LANGUAGES = Object.freeze(['cisco-ios', 'bash', 'powershell', 'python', 'csharp', 'javascript', 'html', 'css', 'sql', 'kql', 'text']);
export const DIFFICULTIES = Object.freeze(['entry', 'intermediate', 'advanced', 'expert']);

export const LIMITS = Object.freeze({
  maxQuestions: 1000,
  minChoices: 2,
  maxChoices: 8,
  minOrdering: 3,
  maxDecoys: 8,
  maxDomains: 20,
  maxAlt: 1000,
  maxImageName: 80,
  maxExamMinutes: 600,
  maxTitle: 120,
  maxDescription: 600,
  maxPrompt: 4000,
  maxCode: 8000,
  maxGraph: 3000,
  maxChoiceText: 1000,
  maxExplanation: 4000,
  maxCategory: 80,
  maxTags: 12,
  maxTag: 32,
  maxAccept: 20,
  maxAcceptText: 500,
  maxShell: 40,
  maxLesson: 4000,
  minTimeLimit: 5,
  maxTimeLimit: 900,
});

/** The only fields allowed at each level. Anything else is rejected, not ignored. */
export const DECK_KEYS = Object.freeze(['$schema', 'schema', 'id', 'title', 'description', 'tags', 'exam', 'questions']);
export const IMAGE_KEYS = Object.freeze(['file', 'alt']);
export const IMAGE_FILE = /^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)$/;
export const EXAM_KEYS = Object.freeze(['questions', 'minutes', 'domains']);
export const DOMAIN_KEYS = Object.freeze(['category', 'weight']);
export const QUESTION_KEYS = Object.freeze([
  'id',
  'type',
  'lesson',
  'prompt',
  'code',
  'image',
  'graph',
  'choices',
  'decoys',
  'answer',
  'shell',
  'accept',
  'match',
  'form',
  'tolerance',
  'caseSensitive',
  'language',
  'multiline',
  'example',
  'category',
  'difficulty',
  'timeLimit',
  'explanation',
]);
export const COMMAND_KEYS = Object.freeze(['shell', 'accept', 'match', 'form', 'tolerance', 'caseSensitive', 'language', 'multiline', 'example']);
export const CHOICE_KEYS = Object.freeze(['id', 'text', 'pair']);

export const SLUG = /^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$/;
export const ITEM_ID = /^[A-Za-z0-9_-]{1,40}$/;

/** Turn any title into a safe deck id slug. */
export function slugify(text) {
  const slug = String(text ?? '')
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 64)
    .replace(/-+$/g, '');
  return slug || 'deck';
}

/**
 * Validate and normalise one question.
 * @returns {{ question: object|null, issues: {path:string,message:string}[] }}
 */
export function checkQuestion(raw, path = 'question') {
  const issues = [];
  const add = (p, message) => issues.push({ path: p, message });

  if (!isPlainObject(raw)) {
    add(path, 'must be an object');
    return { question: null, issues };
  }

  unknownKeys(raw, QUESTION_KEYS, path, add);
  const id = typeof raw.id === 'string' ? raw.id.trim() : '';
  if (!ITEM_ID.test(id)) add(`${path}.id`, 'must be 1-40 letters, digits, "-" or "_"');

  const type = raw.type;
  if (!QUESTION_TYPES.includes(type)) add(`${path}.type`, `must be one of ${QUESTION_TYPES.join(', ')}`);

  const prompt = mathText(text(raw.prompt, `${path}.prompt`, LIMITS.maxPrompt, add, true), `${path}.prompt`, add);
  const code = text(raw.code, `${path}.code`, LIMITS.maxCode, add, false, { keepWhitespace: true });
  const image = raw.image === undefined ? null : checkImage(raw.image, `${path}.image`, add);
  const graph = checkGraph(raw.graph, `${path}.graph`, add);
  const explanation = mathText(text(raw.explanation, `${path}.explanation`, LIMITS.maxExplanation, add, false), `${path}.explanation`, add);
  const category = text(raw.category, `${path}.category`, LIMITS.maxCategory, add, false);
  const lesson = mathText(text(raw.lesson, `${path}.lesson`, LIMITS.maxLesson, add, false), `${path}.lesson`, add);
  const timeLimit = checkTimeLimit(raw.timeLimit, `${path}.timeLimit`, add);

  let difficulty;
  if (raw.difficulty !== undefined && raw.difficulty !== '') {
    difficulty = DIFFICULTIES.includes(raw.difficulty) ? raw.difficulty : undefined;
    if (!difficulty) add(`${path}.difficulty`, `must be one of ${DIFFICULTIES.join(', ')}`);
  }

  const choices = [];
  let decoys = [];
  let answer = '';
  let command = {};
  if (type === 'command') {
    for (const key of ['choices', 'decoys', 'answer']) {
      if (key in raw) add(`${path}.${key}`, 'is not used by command questions (use accept)');
    }
    command = checkCommand(raw, path, add);
  } else {
    for (const key of COMMAND_KEYS) {
      if (key in raw) add(`${path}.${key}`, 'is only used by command questions');
    }
    if (!Array.isArray(raw.choices)) {
      add(`${path}.choices`, 'must be an array');
    } else {
      if (raw.choices.length < LIMITS.minChoices || raw.choices.length > LIMITS.maxChoices) {
        add(`${path}.choices`, `must have ${LIMITS.minChoices}-${LIMITS.maxChoices} choices`);
      }
      const seenIds = new Set();
      const seenText = new Set();
      raw.choices.slice(0, LIMITS.maxChoices).forEach((c, i) => {
        const cp = `${path}.choices[${i}]`;
        if (!isPlainObject(c)) return add(cp, 'must be an object with id and text');
        unknownKeys(c, CHOICE_KEYS, cp, add);
        const cid = typeof c.id === 'string' ? c.id.trim() : '';
        if (!ITEM_ID.test(cid)) add(`${cp}.id`, 'must be 1-40 letters, digits, "-" or "_"');
        else if (seenIds.has(cid)) add(`${cp}.id`, `duplicate choice id "${cid}"`);
        const ctext = mathText(text(c.text, `${cp}.text`, LIMITS.maxChoiceText, add, true), `${cp}.text`, add);
        if (ctext) {
          const key = ctext.toLowerCase();
          if (seenText.has(key)) add(`${cp}.text`, 'duplicate choice text');
          seenText.add(key);
        }
        seenIds.add(cid);
        const item = { id: cid, text: ctext };
        if (type === 'matching') item.pair = mathText(text(c.pair, `${cp}.pair`, LIMITS.maxChoiceText, add, true), `${cp}.pair`, add);
        else if ('pair' in c) add(`${cp}.pair`, 'is only used by matching questions');
        choices.push(item);
      });
      if (type === 'true-false' && raw.choices.length !== 2) {
        add(`${path}.choices`, 'true-false questions need exactly 2 choices');
      }
      if (type === 'ordering' && raw.choices.length < LIMITS.minOrdering) {
        add(`${path}.choices`, `ordering questions need at least ${LIMITS.minOrdering} choices`);
      }
    }

    if (type !== 'matching' && 'decoys' in raw) add(`${path}.decoys`, 'is only used by matching questions');
    if (type === 'matching') {
      if ('answer' in raw) add(`${path}.answer`, 'is not used by matching questions (give each choice a pair)');
      decoys = checkDecoys(raw, choices, path, add);
    } else if (type === 'ordering') {
      if (!Array.isArray(raw.answer) || raw.answer.some((a) => typeof a !== 'string')) {
        add(`${path}.answer`, 'ordering answers must be an array of choice ids in the right order');
      } else {
        answer = raw.answer.map((a) => a.trim());
        const sorted = (ids) => JSON.stringify([...ids].sort());
        if (choices.length && sorted(answer) !== sorted(choices.map((c) => c.id))) add(`${path}.answer`, 'must name every choice id exactly once');
      }
    } else if (type === 'multi-select') {
      if (!Array.isArray(raw.answer) || raw.answer.some((a) => typeof a !== 'string')) {
        add(`${path}.answer`, 'multi-select answers must be an array of choice ids');
      } else {
        answer = [...new Set(raw.answer.map((a) => a.trim()))];
        if (answer.length < 2) add(`${path}.answer`, 'multi-select needs at least 2 correct choices');
        if (choices.length && answer.length >= choices.length) add(`${path}.answer`, 'at least one choice must be wrong');
        for (const a of answer) {
          if (choices.length && !choices.some((c) => c.id === a)) add(`${path}.answer`, `"${a}" is not one of the choice ids`);
        }
      }
    } else {
      answer = typeof raw.answer === 'string' ? raw.answer.trim() : '';
      if (Array.isArray(raw.answer)) add(`${path}.answer`, 'must be one choice id; use type "multi-select" for several');
      else if (!answer) add(`${path}.answer`, 'is required');
      else if (choices.length && !choices.some((c) => c.id === answer)) {
        add(`${path}.answer`, `"${answer}" is not one of the choice ids`);
      }
    }
  }

  if (issues.length) return { question: null, issues };

  const question = { id, type };
  if (lesson) question.lesson = lesson;
  question.prompt = prompt;
  if (type === 'command') Object.assign(question, command);
  else {
    question.choices = choices;
    if (decoys.length) question.decoys = decoys;
    if (type !== 'matching') question.answer = answer;
  }
  if (code) question.code = code;
  if (image) question.image = image;
  if (graph) question.graph = graph;
  if (category) question.category = category;
  if (difficulty) question.difficulty = difficulty;
  if (timeLimit) question.timeLimit = timeLimit;
  if (explanation) question.explanation = explanation;
  return { question, issues };
}

/** The extra options of a matching question, which belong to no choice. */
function checkDecoys(raw, choices, path, add) {
  const out = [];
  const pairs = new Set(choices.filter((c) => c.pair).map((c) => c.pair.toLowerCase()));
  if (raw.decoys !== undefined && raw.decoys !== null) {
    if (!Array.isArray(raw.decoys)) {
      add(`${path}.decoys`, 'must be an array of strings');
      return out;
    }
    if (raw.decoys.length > LIMITS.maxDecoys) add(`${path}.decoys`, `at most ${LIMITS.maxDecoys} decoys`);
    raw.decoys.slice(0, LIMITS.maxDecoys).forEach((d, i) => {
      const t = text(d, `${path}.decoys[${i}]`, LIMITS.maxChoiceText, add, true);
      if (!t) return;
      if (pairs.has(t.toLowerCase())) add(`${path}.decoys[${i}]`, 'is already the pair of a choice');
      else if (out.some((o) => o.toLowerCase() === t.toLowerCase())) add(`${path}.decoys[${i}]`, 'duplicate decoy');
      else out.push(t);
    });
  }
  if (choices.length && choices.every((c) => c.pair) && pairs.size + out.length < 2) {
    add(`${path}.choices`, 'matching questions need at least 2 different options');
  }
  return out;
}

/** A time limit in whole seconds (minTimeLimit..maxTimeLimit), or undefined when absent. */
export function checkTimeLimit(value, path, add) {
  if (value === undefined || value === null) return undefined;
  const { minTimeLimit: lo, maxTimeLimit: hi } = LIMITS;
  if (typeof value !== 'number' || !Number.isInteger(value) || value < lo || value > hi) {
    add(path, `must be a whole number of seconds from ${lo} to ${hi}`);
    return undefined;
  }
  return value;
}

/** The `form` and `tolerance` of a `math` answer. */
function checkMath(raw, path, add, isMath) {
  const isSet = (key) => raw[key] !== undefined && raw[key] !== null;
  const unused = isMath ? ['caseSensitive', 'language', 'multiline'] : ['form', 'tolerance'];
  for (const key of unused.filter(isSet)) add(`${path}.${key}`, isMath ? 'is not used with match "math"' : 'is only used with match "math"');
  if (!isMath) return ['any', 0];
  let { form = null, tolerance = null } = raw;
  if (form !== null && !FORMS.includes(form)) {
    add(`${path}.form`, `must be one of ${FORMS.join(', ')}`);
    form = null;
  }
  if (tolerance !== null && !(typeof tolerance === 'number' && tolerance > 0 && tolerance <= 1e6)) {
    add(`${path}.tolerance`, 'must be a number above 0 and at most 1000000');
    tolerance = null;
  }
  return [form ?? 'any', tolerance ?? 0];
}

/** Text people read, which may have formulas between $` and `$. */
function mathText(value, path, add) {
  const problem = value.includes('$`') ? mathKit()?.mathProblem(value) : null;
  if (problem) add(path, problem);
  return value;
}

function checkGraph(raw, path, add) {
  const graph = text(raw, path, LIMITS.maxGraph, add, false, { keepWhitespace: true });
  const problem = graph ? mathKit()?.graphProblem(graph) : null;
  if (problem) add(path, problem);
  return graph;
}

/** Validate the fields of a typed-answer question, returning them normalised in canonical order. */
function checkCommand(raw, path, add) {
  const out = {};
  if (raw.shell !== undefined && raw.shell !== null) {
    if (typeof raw.shell !== 'string') add(`${path}.shell`, 'must be a string');
    else if (raw.shell.length > LIMITS.maxShell) add(`${path}.shell`, `must be at most ${LIMITS.maxShell} characters`);
    else if (raw.shell.trim()) out.shell = raw.shell.trim();
  }
  let mode = raw.match === undefined ? DEFAULT_MODE : raw.match;
  if (!QUESTION_MODES.includes(mode)) {
    add(`${path}.match`, `must be one of ${QUESTION_MODES.join(', ')}`);
    mode = DEFAULT_MODE;
  }
  const isMath = mode === MATH_MODE;
  const [form, tolerance] = checkMath(raw, path, add, isMath);
  const accept = [];
  if (!Array.isArray(raw.accept) || raw.accept.length === 0) {
    add(`${path}.accept`, 'must be a non-empty array of accepted answers');
  } else {
    if (raw.accept.length > LIMITS.maxAccept) add(`${path}.accept`, `at most ${LIMITS.maxAccept} accepted answers`);
    raw.accept.slice(0, LIMITS.maxAccept).forEach((a, i) => {
      const ap = `${path}.accept[${i}]`;
      const t = text(a, ap, LIMITS.maxAcceptText, add, true);
      if (!t) return;
      if (accept.includes(t)) {
        add(ap, 'duplicate accepted answer');
        return;
      }
      if (mode === 'regex') {
        const problem = regexProblem(t);
        if (problem) add(ap, problem);
      }
      const unread = isMath ? mathKit()?.answerProblem(t, form) : null;
      if (unread) add(ap, unread);
      accept.push(t);
    });
  }
  out.accept = accept;
  if (mode !== DEFAULT_MODE) out.match = mode;
  if (form !== 'any') out.form = form;
  if (tolerance) out.tolerance = tolerance;
  if (raw.caseSensitive !== undefined && raw.caseSensitive !== null) {
    if (typeof raw.caseSensitive !== 'boolean') add(`${path}.caseSensitive`, 'must be true or false');
    else if (raw.caseSensitive !== CASE_SENSITIVE_DEFAULT[mode]) out.caseSensitive = raw.caseSensitive;
  }
  if (raw.language !== undefined && raw.language !== null) {
    if (!LANGUAGES.includes(raw.language)) add(`${path}.language`, `must be one of ${LANGUAGES.join(', ')}`);
    else out.language = raw.language;
  }
  if (raw.multiline !== undefined && raw.multiline !== null) {
    if (typeof raw.multiline !== 'boolean') add(`${path}.multiline`, 'must be true or false');
    else if (raw.multiline) out.multiline = true;
  }
  const example = text(raw.example, `${path}.example`, LIMITS.maxAcceptText, add, false);
  if (example) {
    out.example = example;
    const isUsable = accept.length && (mode !== 'regex' || !accept.some(regexProblem));
    const fits = () => (isMath ? !mathKit() || isMathMatch(example, accept, form, tolerance) : isMatch(example, accept, mode, out.caseSensitive, out));
    if (isUsable && !fits()) add(`${path}.example`, 'is not one of the accepted answers');
  }
  return out;
}

/** Like checkQuestion but throws QuestionValidationError. */
export function validateQuestion(raw, path = 'question') {
  const { question, issues } = checkQuestion(raw, path);
  if (issues.length) throw new QuestionValidationError(`Question is invalid (${issues.length} problem(s)).`, issues);
  return question;
}

function checkImage(raw, path, add) {
  if (!isPlainObject(raw)) {
    add(path, 'must be an object');
    return null;
  }
  unknownKeys(raw, IMAGE_KEYS, path, add);
  if (typeof raw.file !== 'string' || raw.file.length > LIMITS.maxImageName || !IMAGE_FILE.test(raw.file)) {
    add(`${path}.file`, 'must be the name of a picture in decks/images, such as "stp-triangle.svg"');
  }
  return { file: raw.file, alt: text(raw.alt, `${path}.alt`, LIMITS.maxAlt, add, true) };
}

function whole(value, path, most, add) {
  if (!Number.isInteger(value) || value < 1 || value > most) {
    add(path, `must be a whole number from 1 to ${most}`);
    return 0;
  }
  return value;
}

/** The real exam a deck prepares for. `categories` is null when the questions themselves have problems. */
function checkExam(raw, categories, add) {
  if (!isPlainObject(raw)) {
    add('exam', 'must be an object');
    return null;
  }
  unknownKeys(raw, EXAM_KEYS, 'exam', add);
  const exam = { questions: whole(raw.questions, 'exam.questions', LIMITS.maxQuestions, add) };
  if (raw.minutes !== undefined) exam.minutes = whole(raw.minutes, 'exam.minutes', LIMITS.maxExamMinutes, add);
  exam.domains = [];
  if (!Array.isArray(raw.domains) || raw.domains.length < 2 || raw.domains.length > LIMITS.maxDomains) {
    add('exam.domains', `must be an array of 2-${LIMITS.maxDomains} domains`);
    return exam;
  }
  raw.domains.forEach((d, i) => {
    const p = `exam.domains[${i}]`;
    if (!isPlainObject(d)) {
      add(p, 'must be an object');
      return;
    }
    unknownKeys(d, DOMAIN_KEYS, p, add);
    const category = text(d.category, `${p}.category`, LIMITS.maxCategory, add, true);
    const weight = whole(d.weight, `${p}.weight`, 100, add);
    if (category && exam.domains.some((x) => x.category === category)) add(`${p}.category`, `duplicate category "${category}"`);
    else if (category && categories && !categories.has(category)) add(`${p}.category`, `no question has the category "${category}"`);
    exam.domains.push({ category, weight });
  });
  return exam;
}

/**
 * Validate and normalise a whole deck.
 * @param {unknown} raw  Parsed JSON.
 * @param {{source?: string}} [options]
 * @throws {DeckValidationError}
 */
export function validateDeck(raw, { source = 'deck' } = {}) {
  const issues = [];
  const add = (path, message) => issues.push({ path, message });

  if (!isPlainObject(raw)) {
    throw new DeckValidationError(`${source} is not a SparkQuill deck.`, [{ path: 'deck', message: 'must be a JSON object' }]);
  }

  if (raw.schema !== DECK_SCHEMA) add('schema', `must be "${DECK_SCHEMA}"`);
  unknownKeys(raw, DECK_KEYS, 'deck', add);
  if (raw.$schema !== undefined && typeof raw.$schema !== 'string') add('$schema', 'must be a string');

  const id = typeof raw.id === 'string' ? raw.id.trim() : '';
  if (!SLUG.test(id)) add('id', 'must be a lowercase slug such as "ccna-routing"');

  const title = text(raw.title, 'title', LIMITS.maxTitle, add, true);
  const description = text(raw.description, 'description', LIMITS.maxDescription, add, false);

  const tags = [];
  if (raw.tags !== undefined) {
    if (!Array.isArray(raw.tags)) add('tags', 'must be an array of strings');
    else {
      if (raw.tags.length > LIMITS.maxTags) add('tags', `at most ${LIMITS.maxTags} tags`);
      raw.tags.slice(0, LIMITS.maxTags).forEach((t, i) => {
        const tag = text(t, `tags[${i}]`, LIMITS.maxTag, add, true);
        if (tag && !tags.includes(tag.toLowerCase())) tags.push(tag.toLowerCase());
      });
    }
  }

  const questions = [];
  if (!Array.isArray(raw.questions)) add('questions', 'must be an array');
  else if (raw.questions.length === 0) add('questions', 'needs at least one question');
  else if (raw.questions.length > LIMITS.maxQuestions) add('questions', `at most ${LIMITS.maxQuestions} questions`);
  else {
    const seen = new Set();
    raw.questions.forEach((q, i) => {
      const { question, issues: qIssues } = checkQuestion(q, `questions[${i}]`);
      issues.push(...qIssues);
      if (question) {
        if (seen.has(question.id)) add(`questions[${i}].id`, `duplicate question id "${question.id}"`);
        seen.add(question.id);
        questions.push(question);
      }
    });
  }

  let exam = null;
  if (raw.exam !== undefined) {
    const whole = Array.isArray(raw.questions) && questions.length === raw.questions.length;
    exam = checkExam(raw.exam, whole ? new Set(questions.map((q) => q.category ?? '')) : null, add);
  }

  if (issues.length) {
    throw new DeckValidationError(`${source} failed validation with ${issues.length} problem(s).`, issues, {
      details: { source },
    });
  }

  // Key order matches the Python writer so exported files are byte-identical.
  const deck = { schema: DECK_SCHEMA, id, title };
  if (description) deck.description = description;
  if (tags.length) deck.tags = tags;
  if (exam) deck.exam = exam;
  deck.questions = questions;
  return deck;
}

/** The study guides of a deck or lab in a generated index: [{ title, url }]. */
export function checkGuides(raw, path, add) {
  if (raw === undefined) return [];
  if (!Array.isArray(raw)) {
    add(path, 'must be an array');
    return [];
  }
  return raw.map((g, i) => {
    const url = isPlainObject(g) && typeof g.url === 'string' ? g.url : '';
    if (!/^academy\/[a-z0-9-]+\/[a-z0-9-]+\.html$/.test(url)) add(`${path}[${i}].url`, 'must be an Academy page');
    return { title: text(g?.title, `${path}[${i}].title`, LIMITS.maxTitle, add, true), url };
  });
}

/**
 * Validate the deck catalog (decks/index.json, generated by "sparkquill build").
 * { "schema": "sparkquill.catalog/1", "decks": [{ id, title, file, description?, tags?, count?, guides?: [{ title, url }] }] }
 */
export const CATALOG_SCHEMA = 'sparkquill.catalog/1';
export function validateCatalog(raw) {
  const issues = [];
  const add = (path, message) => issues.push({ path, message });
  if (!isPlainObject(raw)) {
    throw new DeckValidationError('Deck catalog is not an object.', [{ path: 'catalog', message: 'must be an object' }], {
      code: ErrorCode.CATALOG_INVALID,
    });
  }
  if (raw.schema !== CATALOG_SCHEMA) add('schema', `must be "${CATALOG_SCHEMA}"`);
  const decks = [];
  if (!Array.isArray(raw.decks)) add('decks', 'must be an array');
  else {
    const seen = new Set();
    raw.decks.forEach((d, i) => {
      const p = `decks[${i}]`;
      if (!isPlainObject(d)) return add(p, 'must be an object');
      const id = typeof d.id === 'string' ? d.id : '';
      if (!SLUG.test(id)) add(`${p}.id`, 'must be a slug');
      else if (seen.has(id)) add(`${p}.id`, `duplicate deck id "${id}"`);
      seen.add(id);
      const file = typeof d.file === 'string' ? d.file : '';
      if (!/^[a-z0-9-]+\.json$/.test(file)) add(`${p}.file`, 'must be a plain file name like "ccna-routing.json"');
      const title = text(d.title, `${p}.title`, LIMITS.maxTitle, add, true);
      const description = text(d.description, `${p}.description`, LIMITS.maxDescription, add, false);
      const count = Number.isInteger(d.count) && d.count >= 0 ? d.count : undefined;
      const tags = Array.isArray(d.tags) ? d.tags.filter((t) => typeof t === 'string').slice(0, LIMITS.maxTags) : [];
      const guides = checkGuides(d.guides, `${p}.guides`, add);
      decks.push({ id, file, title, description, count, tags, guides });
    });
  }
  if (issues.length) {
    throw new DeckValidationError('Deck catalog failed validation.', issues, { code: ErrorCode.CATALOG_INVALID });
  }
  return { schema: CATALOG_SCHEMA, decks };
}

/* ------------------------------------------------------------------------ */

export function unknownKeys(obj, allowed, path, add) {
  for (const key of Object.keys(obj)) {
    if (!allowed.includes(key)) add(path === 'deck' ? key : `${path}.${key}`, 'is not a SparkQuill field');
  }
}

export function isPlainObject(v) {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** Read an optional/required string field, trimmed, with a length cap. */
export function text(value, path, max, add, required, { keepWhitespace = false } = {}) {
  if (value === undefined || value === null || value === '') {
    if (required) add(path, 'is required');
    return '';
  }
  if (typeof value !== 'string') {
    add(path, 'must be a string');
    return '';
  }
  const cleaned = keepWhitespace ? value.replace(/\s+$/g, '').replace(/^\n+/, '') : value.trim();
  if (required && !cleaned) add(path, 'must not be blank');
  if (cleaned.length > max) add(path, `must be at most ${max} characters`);
  return cleaned;
}

/** The correct choice ids, always as an array: in order for ordering, empty for command and matching. */
export function answerIds(question) {
  if (question.type === 'command' || question.type === 'matching') return [];
  return Array.isArray(question.answer) ? question.answer : [question.answer];
}

/** Numbers by value first, then text by letter. Mirrors sparkquill.models.sort_options. */
export function sortOptions(options) {
  const key = (o) => (/^[0-9]{1,15}$/.test(o) ? [0, Number(o), o] : [1, o.toLowerCase(), o]);
  return [...options]
    .map((o) => ({ o, k: key(o) }))
    .sort((a, b) => {
      const i = a.k.findIndex((v, n) => v !== b.k[n]);
      return i < 0 ? 0 : a.k[i] < b.k[i] ? -1 : 1;
    })
    .map(({ o }) => o);
}

/** What the choices of a matching question can be paired with, sorted so the order gives nothing away. */
export function matchingOptions(question) {
  return sortOptions(new Set([...question.choices.map((c) => c.pair), ...(question.decoys ?? [])]));
}

const pairsText = (question, pairs) =>
  question.choices
    .filter((c) => Object.hasOwn(pairs, c.id))
    .map((c) => `${c.text} → ${pairs[c.id]}`)
    .join('; ');

const choicesText = (question, ids) =>
  ids
    .map((id) => question.choices.find((c) => c.id === id)?.text)
    .filter(Boolean)
    .join(question.type === 'ordering' ? ' → ' : ' + ');

/** The right answer as text (a regex question shows its example when it has one). */
export function rightText(question) {
  if (question.type === 'command') return question.example ?? (question.match === MATH_MODE ? question.accept[0] : question.accept.join('  |  '));
  if (question.type === 'matching') return pairsText(question, Object.fromEntries(question.choices.map((c) => [c.id, c.pair])));
  return choicesText(question, answerIds(question));
}

/** A recorded answer (an engine response) as text; empty when there was none. */
export function givenText(question, response) {
  if (question.type === 'command') return response.input ?? '';
  if (question.type === 'matching') return pairsText(question, response.pairs ?? {});
  return choicesText(question, response.choiceIds ?? []);
}

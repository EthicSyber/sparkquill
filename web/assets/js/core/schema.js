/**
 * SparkQuill deck schema: validation and normalisation.
 *
 * A deck is plain JSON:
 * {
 *   "schema": "sparkquill.deck/1",
 *   "id": "ccna-subnetting",            // lowercase slug, unique per site
 *   "title": "CCNA: Subnetting",
 *   "description": "…",                 // optional
 *   "tags": ["ccna", "networking"],     // optional
 *   "questions": [Question, …]
 * }
 *
 * Question:
 * {
 *   "id": "q1",                          // unique inside the deck
 *   "type": "multiple-choice" | "true-false" | "multi-select" | "command",
 *   "prompt": "…",
 *   "code": "Router# show ip route …",   // optional, shown monospace
 *   "choices": [{ "id": "A", "text": "…" }, …],
 *   "answer": "A",                       // id of the correct choice
 *                                        // multi-select: ["B", "C"] (2 or more ids)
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
import { CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, MATCH_MODES, regexProblem } from './matching.js';

export const DECK_SCHEMA = 'sparkquill.deck/1';
export const QUESTION_TYPES = Object.freeze(['multiple-choice', 'true-false', 'multi-select', 'command']);
export const LANGUAGES = Object.freeze(['cisco-ios', 'bash', 'powershell', 'python', 'csharp', 'javascript', 'html', 'css', 'sql', 'kql', 'text']);
export const DIFFICULTIES = Object.freeze(['entry', 'intermediate', 'advanced', 'expert']);

export const LIMITS = Object.freeze({
  maxQuestions: 1000,
  minChoices: 2,
  maxChoices: 8,
  maxTitle: 120,
  maxDescription: 600,
  maxPrompt: 4000,
  maxCode: 8000,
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
export const DECK_KEYS = Object.freeze(['$schema', 'schema', 'id', 'title', 'description', 'tags', 'questions']);
export const QUESTION_KEYS = Object.freeze([
  'id',
  'type',
  'lesson',
  'prompt',
  'code',
  'choices',
  'answer',
  'shell',
  'accept',
  'match',
  'caseSensitive',
  'language',
  'category',
  'difficulty',
  'timeLimit',
  'explanation',
]);
export const COMMAND_KEYS = Object.freeze(['shell', 'accept', 'match', 'caseSensitive', 'language']);
export const CHOICE_KEYS = Object.freeze(['id', 'text']);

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

  const prompt = text(raw.prompt, `${path}.prompt`, LIMITS.maxPrompt, add, true);
  const code = text(raw.code, `${path}.code`, LIMITS.maxCode, add, false, { keepWhitespace: true });
  const explanation = text(raw.explanation, `${path}.explanation`, LIMITS.maxExplanation, add, false);
  const category = text(raw.category, `${path}.category`, LIMITS.maxCategory, add, false);
  const lesson = text(raw.lesson, `${path}.lesson`, LIMITS.maxLesson, add, false);
  const timeLimit = checkTimeLimit(raw.timeLimit, `${path}.timeLimit`, add);

  let difficulty;
  if (raw.difficulty !== undefined && raw.difficulty !== '') {
    difficulty = DIFFICULTIES.includes(raw.difficulty) ? raw.difficulty : undefined;
    if (!difficulty) add(`${path}.difficulty`, `must be one of ${DIFFICULTIES.join(', ')}`);
  }

  const choices = [];
  let answer = '';
  let command = {};
  if (type === 'command') {
    for (const key of ['choices', 'answer']) {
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
        const ctext = text(c.text, `${cp}.text`, LIMITS.maxChoiceText, add, true);
        if (ctext) {
          const key = ctext.toLowerCase();
          if (seenText.has(key)) add(`${cp}.text`, 'duplicate choice text');
          seenText.add(key);
        }
        seenIds.add(cid);
        choices.push({ id: cid, text: ctext });
      });
      if (type === 'true-false' && raw.choices.length !== 2) {
        add(`${path}.choices`, 'true-false questions need exactly 2 choices');
      }
    }

    if (type === 'multi-select') {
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
  else Object.assign(question, { choices, answer });
  if (code) question.code = code;
  if (category) question.category = category;
  if (difficulty) question.difficulty = difficulty;
  if (timeLimit) question.timeLimit = timeLimit;
  if (explanation) question.explanation = explanation;
  return { question, issues };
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

/** Validate the fields of a typed-answer question, returning them normalised in canonical order. */
function checkCommand(raw, path, add) {
  const out = {};
  if (raw.shell !== undefined && raw.shell !== null) {
    if (typeof raw.shell !== 'string') add(`${path}.shell`, 'must be a string');
    else if (raw.shell.length > LIMITS.maxShell) add(`${path}.shell`, `must be at most ${LIMITS.maxShell} characters`);
    else if (raw.shell.trim()) out.shell = raw.shell.trim();
  }
  let mode = raw.match === undefined ? DEFAULT_MODE : raw.match;
  if (!MATCH_MODES.includes(mode)) {
    add(`${path}.match`, `must be one of ${MATCH_MODES.join(', ')}`);
    mode = DEFAULT_MODE;
  }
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
      accept.push(t);
    });
  }
  out.accept = accept;
  if (mode !== DEFAULT_MODE) out.match = mode;
  if (raw.caseSensitive !== undefined && raw.caseSensitive !== null) {
    if (typeof raw.caseSensitive !== 'boolean') add(`${path}.caseSensitive`, 'must be true or false');
    else if (raw.caseSensitive !== CASE_SENSITIVE_DEFAULT[mode]) out.caseSensitive = raw.caseSensitive;
  }
  if (raw.language !== undefined && raw.language !== null) {
    if (!LANGUAGES.includes(raw.language)) add(`${path}.language`, `must be one of ${LANGUAGES.join(', ')}`);
    else out.language = raw.language;
  }
  return out;
}

/** Like checkQuestion but throws QuestionValidationError. */
export function validateQuestion(raw, path = 'question') {
  const { question, issues } = checkQuestion(raw, path);
  if (issues.length) throw new QuestionValidationError(`Question is invalid (${issues.length} problem(s)).`, issues);
  return question;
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

  if (issues.length) {
    throw new DeckValidationError(`${source} failed validation with ${issues.length} problem(s).`, issues, {
      details: { source },
    });
  }

  // Key order matches the Python writer so exported files are byte-identical.
  const deck = { schema: DECK_SCHEMA, id, title };
  if (description) deck.description = description;
  if (tags.length) deck.tags = tags;
  deck.questions = questions;
  return deck;
}

/**
 * Validate the deck catalog (decks/index.json, generated by "sparkquill build").
 * { "schema": "sparkquill.catalog/1", "decks": [{ id, title, file, description?, tags?, count? }] }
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
      decks.push({ id, file, title, description, count, tags });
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

/** The correct choice ids of a question, always as an array. */
export function answerIds(question) {
  if (question.type === 'command') return [];
  return Array.isArray(question.answer) ? question.answer : [question.answer];
}

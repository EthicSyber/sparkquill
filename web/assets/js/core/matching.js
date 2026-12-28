/**
 * Checking typed answers for "command" questions.
 *
 * Mirrors src/sparkquill/matching.py exactly; tests/fixtures/matching.json is
 * checked by both test suites. See that module for the full description.
 *
 *   command (default)  whitespace collapsed, case-insensitive
 *   abbrev             IOS-style word prefixes of 2+ letters ("sh ip int br")
 *   code               whitespace ignored next to punctuation, quotes kept, case-sensitive
 *   exact              ends trimmed only, case-sensitive
 *   regex              full-match patterns, case-insensitive
 *
 * Questions have one more mode, `math`: the answers are read as math, see judge().
 *
 * A multiline answer is compared line by line; see the Python module.
 */
import { InvalidArgumentError, MathError } from './errors.js';
import { sameBlock } from './labcode.js';
import { needMathKit } from './mathkit.js';

export const MATCH_MODES = Object.freeze(['command', 'abbrev', 'code', 'exact', 'regex']);
export const MATH_MODE = 'math';
/** The modes of a typed question: those above and `math`. */
export const QUESTION_MODES = Object.freeze([...MATCH_MODES, MATH_MODE]);
/** How a `math` answer has to be written: any way, or in one of these forms. */
export const FORMS = Object.freeze(['any', 'simplest', 'expanded', 'factored', 'scientific', 'split', 'joined', 'general', 'inside']);
export const DEFAULT_MODE = 'command';
export const CASE_SENSITIVE_DEFAULT = Object.freeze({ command: false, abbrev: false, code: true, exact: true, regex: false, math: false });
export const MAX_INPUT = 1000;

// Explicit whitespace set, identical in Python (\s differs between the two).
const WS = '[ \\t\\r\\n\\f\\v\\u00a0]';
const WS_RUN = new RegExp(`${WS}+`, 'g');
const WS_EDGES = new RegExp(`^${WS}+|${WS}+$`, 'g');
const WS_END = new RegExp(`${WS}+$`);
const WS_ONE = new RegExp(`^${WS}$`);
const WORD = /^[A-Za-z0-9_]$/;
const LETTERS = /^[A-Za-z-]+$/;

export function caseSensitiveFor(mode, caseSensitive) {
  return caseSensitive === undefined || caseSensitive === null ? CASE_SENSITIVE_DEFAULT[mode] : Boolean(caseSensitive);
}

export function trim(text) {
  return String(text).replace(/\r\n/g, '\n').replace(WS_EDGES, '');
}

export function squash(text) {
  return trim(text).replace(WS_RUN, ' ');
}

/** Drop whitespace that sits next to punctuation; keep quoted text verbatim. */
export function codeKey(text) {
  const src = trim(text);
  let out = '';
  let i = 0;
  const n = src.length;
  while (i < n) {
    const ch = src[i];
    if (ch === "'" || ch === '"' || ch === '`') {
      let j = i + 1;
      while (j < n && src[j] !== ch) j += src[j] === '\\' ? 2 : 1;
      out += src.slice(i, j + 1);
      i = j + 1;
    } else if (WS_ONE.test(ch)) {
      let j = i;
      while (j < n && WS_ONE.test(src[j])) j += 1;
      const prev = out ? out[out.length - 1] : '';
      const next = j < n ? src[j] : '';
      if (prev && next && WORD.test(prev) && WORD.test(next)) out += ' ';
      i = j;
    } else {
      out += ch;
      i += 1;
    }
  }
  return out;
}

const fold = (text, cs) => (cs ? text : text.toLowerCase());

function abbrevMatch(typed, accepted, cs) {
  const t = fold(squash(typed), cs).split(' ');
  const a = fold(squash(accepted), cs).split(' ');
  if (t.length !== a.length) return false;
  return t.every((word, i) => (LETTERS.test(a[i]) ? a[i].startsWith(word) && word.length >= Math.min(2, a[i].length) : word === a[i]));
}

/** The lines of an answer that count. */
function linesOf(text, mode) {
  return trim(text)
    .split('\n')
    .map((line) => line.replace(WS_END, ''))
    .filter((line) => line && !(mode === 'abbrev' && trim(line) === '!'));
}

/** True when `typed` matches any accepted answer under `mode`. `multiline` and `language` are those of the question. */
export function isMatch(typed, accept, mode = DEFAULT_MODE, caseSensitive = null, { multiline = false, language = '' } = {}) {
  if (!MATCH_MODES.includes(mode)) {
    throw new InvalidArgumentError(`Unknown match mode "${mode}".`, { hint: `Use one of: ${MATCH_MODES.join(', ')}.` });
  }
  if (typeof typed !== 'string' || !trim(typed) || typed.length > MAX_INPUT) return false;
  const cs = caseSensitiveFor(mode, caseSensitive);
  if (multiline && mode === 'code' && language === 'python') return accept.some((answer) => sameBlock(typed, answer, cs));
  if (multiline && ['command', 'abbrev', 'exact'].includes(mode)) {
    const rows = linesOf(typed, mode);
    return accept.some((answer) => {
      const want = linesOf(answer, mode);
      // In exact answers indentation counts, as in YAML.
      const same = (row, i) => (mode === 'exact' ? fold(row, cs) === fold(want[i], cs) : isMatch(row, [want[i]], mode, cs));
      return rows.length === want.length && rows.every(same);
    });
  }
  return accept.some((answer) => {
    switch (mode) {
      case 'command':
        return fold(squash(typed), cs) === fold(squash(answer), cs);
      case 'abbrev':
        return abbrevMatch(typed, answer, cs);
      case 'code':
        return fold(codeKey(typed), cs) === fold(codeKey(answer), cs);
      case 'exact':
        return fold(trim(typed), cs) === fold(trim(answer), cs);
      case 'regex':
        return new RegExp(`^(?:${answer})$`, cs ? '' : 'i').test(trim(typed));
      default:
        throw new InvalidArgumentError(`Unknown match mode "${mode}".`);
    }
  });
}

/** What to say about an answer with the right value that isn't written the way the question asks. */
export const FORM_NOTES = Object.freeze({
  simplest: 'That is equal to the answer, but it is not in its simplest form yet.',
  expanded: 'That is equal to the answer, but it is not multiplied out yet.',
  factored: 'That is equal to the answer, but it is not fully factored yet.',
  scientific: 'That is equal to the answer, but it is not in scientific notation yet.',
  split: 'That is equal to the answer, but it can still be taken apart.',
  joined: 'That is equal to the answer, but it is not written as one function yet.',
  general: 'That is one answer, but there are more, and one letter covers them all: + C.',
  inside: 'That means the same. Now write it without arrows, and with not only right in front of a letter.',
});

/** `right`, `form` or `wrong` for a `math` answer. Throws a MathError when `typed` can't be read. */
export const judge = (typed, accept, form = 'any', tolerance = 0) => needMathKit().bestCheck(typed, accept, form, tolerance);

export function isMathMatch(typed, accept, form = 'any', tolerance = 0) {
  try {
    return judge(typed, accept, form, tolerance) === 'right';
  } catch (err) {
    if (err instanceof MathError) return false;
    throw err;
  }
}

/** Why a regex can't be used, or null. Same rules as the Python side. */
export function regexProblem(pattern) {
  if (/\(\?P|\(\?#|\\[AZz]|\(\?[aiLmsux-]+[:)]/.test(pattern)) return 'uses Python-only regex syntax';
  if (!/\(\?<[=!]/.test(pattern) && /\(\?<[A-Za-z]/.test(pattern)) return 'named groups are not allowed';
  try {
    new RegExp(pattern);
  } catch {
    return 'is not a valid regular expression';
  }
  return null;
}

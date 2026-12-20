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
 */
import { InvalidArgumentError } from './errors.js';

export const MATCH_MODES = Object.freeze(['command', 'abbrev', 'code', 'exact', 'regex']);
export const DEFAULT_MODE = 'command';
export const CASE_SENSITIVE_DEFAULT = Object.freeze({ command: false, abbrev: false, code: true, exact: true, regex: false });
export const MAX_INPUT = 1000;

// Explicit whitespace set, identical in Python (\s differs between the two).
const WS = '[ \\t\\r\\n\\f\\v\\u00a0]';
const WS_RUN = new RegExp(`${WS}+`, 'g');
const WS_EDGES = new RegExp(`^${WS}+|${WS}+$`, 'g');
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
  return t.every((word, i) =>
    LETTERS.test(a[i]) ? a[i].startsWith(word) && word.length >= Math.min(2, a[i].length) : word === a[i],
  );
}

/** True when `typed` matches any accepted answer under `mode`. */
export function isMatch(typed, accept, mode = DEFAULT_MODE, caseSensitive = null) {
  if (!MATCH_MODES.includes(mode)) {
    throw new InvalidArgumentError(`Unknown match mode "${mode}".`, { hint: `Use one of: ${MATCH_MODES.join(', ')}.` });
  }
  if (typeof typed !== 'string' || !trim(typed) || typed.length > MAX_INPUT) return false;
  const cs = caseSensitiveFor(mode, caseSensitive);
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

/** Why a regex can't be used, or null. Same rules as the Python side. */
export function regexProblem(pattern) {
  if (/\(\?P|\(\?#|\\[AZz]|\(\?[aiLmsux-]+[:)]/.test(pattern)) return 'uses Python-only regex syntax';
  if (!/\(\?<[=!]/.test(pattern) && /\(\?<[A-Za-z]/.test(pattern)) return 'named groups are not allowed';
  try {
    new RegExp(pattern); // eslint-disable-line no-new
  } catch {
    return 'is not a valid regular expression';
  }
  return null;
}

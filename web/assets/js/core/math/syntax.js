/**
 * Reading and writing math the way people type it. Mirrors
 * src/sparkquill/mathkit/syntax.py, where the nodes of a tree are described;
 * tests/fixtures/math.json is checked by both test suites.
 */
import { MathLimitError, MathSyntaxError } from '../errors.js';

export const MAX_MATH = 1000;
export const MAX_DEPTH = 60;

export const FUNCTIONS = Object.freeze(
  ('sqrt cbrt root abs exp ln log sin cos tan sec csc cot asin acos atan sinh cosh tanh asinh acosh atanh ' + 'floor ceil round sign factorial').split(' '),
);
const ALIASES = { arcsin: 'asin', arccos: 'acos', arctan: 'atan', cosec: 'csc', sgn: 'sign', lg: 'log', ceiling: 'ceil' };
const INVERSE = { sin: 'asin', cos: 'acos', tan: 'atan', sinh: 'asinh', cosh: 'acosh', tanh: 'atanh' };
/** `f(x) = `, `g(t) = `: the names a function can have in a line of math, and `f^-1` for the way back. */
export const DEFINES = /^ *([fghFGH]) *\( *([a-z]) *\) *=(?!=)([^]+)$/;
export const BACK = /(?<![A-Za-z])([fghFGH]) ?(?:\^ ?\(? ?-1 ?\)?|\u207b\u00b9)(?= ?\()/g;
/** f'(3), for a function that a line of math defines. */
export const SLOPE = /(?<![A-Za-z])([fghFGH]) ?('{1,3})(?= ?\()/g;
const RATE = /(?<![A-Za-z])d([A-Za-z]) ?\/ ?d([a-z])(?![A-Za-z])/g; // dy/dx
const RATE_2 = /(?<![A-Za-z])d\^\(?2\)? ?([A-Za-z]) ?\/ ?d ?([a-z]) ?\^(?:\(2\)|2)/g;
const LOG_BASE = /([0-9]+)(?= *\()/y;
const FUNCTION_NAME = /^[fghFGH](?:inverse|(?:prime){1,3})?$/;
const CONSTANTS = { pi: 'pi', e: 'e', i: 'i', inf: 'inf', infinity: 'inf' };
export const GREEK = Object.freeze('alpha beta gamma delta epsilon theta lambda mu rho sigma tau phi omega'.split(' '));

const NONE = 'no solution';
const ALL = 'all real numbers';
export const WORDS = Object.freeze({
  'no solution': NONE,
  'no solutions': NONE,
  none: NONE,
  'no real solution': NONE,
  'no real solutions': NONE,
  'empty set': NONE,
  '{}': NONE,
  '∅': NONE,
  'all real numbers': ALL,
  'all reals': ALL,
  'all numbers': ALL,
  'every number': ALL,
  'any number': ALL,
  'infinitely many': ALL,
  'infinitely many solutions': ALL,
  'infinite solutions': ALL,
  ℝ: ALL,
  undefined: 'undefined',
  'not defined': 'undefined',
  'does not exist': 'undefined',
  dne: 'undefined',
  true: 'true',
  false: 'false',
});

// prettier-ignore
const SWAP = [['\u2212', '-'], ['\u2013', '-'], ['\u00d7', '*'], ['\u00b7', '*'], ['\u22c5', '*'], ['\u00f7', '/'], ['\u2264', '<='],
  ['\u2265', '>='], ['\u2260', '!='], ['=<', '<='], ['=>', '>='], ['==', '='], ['**', '^'], ['+/-', '\u00b1'], ['+-', '\u00b1'],
  ['\u03c0', ' pi '], ['\u221e', ' inf '], ['\u221a', ' sqrt '], ['\u03b8', ' theta '], ['\u00bd', ' 1/2'], ['\u00bc', ' 1/4'],
  ['\u00be', ' 3/4'], ['\u2227', ' and '], ['\u2228', ' or '], ['\u00ac', ' not '], ['\u2192', '->'], ['\u2194', '<->'],
  ['\u00a0', ' '], ['\u2061', ''], ['\u2019', "'"], ['\u2032', "'"], ['\u2033', "''"]];
const SUPER = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁻': '-' };
const SUPER_RUN = /[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+/g;
const TIMES_TEN = /(?<=[0-9]) ?x ?10 ?\^/g; // 4.2x10^-4
const DEGREES = /(?<=[0-9)]) ?deg(?:rees?)?(?![A-Za-z_]| ?\()/g; // 30 deg
const THOUSANDS = /(?<![0-9.,])[0-9]{1,3}(?:,[0-9]{3})+(?![0-9]|,[0-9])/g;
const TOKEN = /[ \t\r\n]*(?:([0-9]+(?:\.[0-9]+)?|\.[0-9]+)|([A-Za-z]+)((?:_[A-Za-z0-9]+)?)|(<->|->|<=|>=|!=|'+|[-+*/^=<>(),;[\]{}|!%°±]))/y;
const RELS = ['=', '<', '>', '<=', '>=', '!='];
const CLOSE = { '(': ')]', '[': '])', '{': '}' };

const NO_NAMES = new Set();
const own = (o, k) => (Object.hasOwn(o, k) ? o[k] : undefined);
const trimSpaces = (s) => s.replace(/^ +| +$/g, '');
export const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/**
 * Whether the commas of `text.slice(start, end)` divide a list, as in `gcd(12,180)` and `[5,125,250]`, and not the thousands of a
 * number. `lists` are the functions that take more than one value. A group such as 000, or a space after another comma, means thousands.
 */
function inList(text, start, end, lists) {
  if (text.slice(start, end).includes(',0')) return false;
  const opens = (c) => '([{'.includes(c);
  const closes = (c) => ')]}'.includes(c);
  let depth = 0;
  let at = start - 1;
  for (; at >= 0 && (depth || !opens(text[at])); at -= 1) depth += closes(text[at]) - opens(text[at]);
  if (at < 0) return false;
  depth = 0;
  let stop = end;
  for (; stop < text.length && (depth || !closes(text[stop])); stop += 1) depth += opens(text[stop]) - closes(text[stop]);
  if (text.slice(at, stop).includes(', ')) return false;
  if (text[at] !== '(') return true;
  const word = /[A-Za-z0-9_]*$/.exec(text.slice(0, at))[0];
  if (word) return lists.has(word);
  return at + 1 === start && stop === end && at > 0 && '(,['.includes(text[at - 1]);
}

/** `text` with the signs of a keyboard: `×` becomes `*`, `x²` becomes `x^(2)`, `1,000` becomes `1000`, `dy/dx` becomes `y'`, and in `4.2x10^3` the x is a times sign. */
export function plainInput(text, thousands = true, lists = NO_NAMES) {
  let out = text;
  for (const [a, b] of SWAP) out = out.replaceAll(a, b);
  out = out.replace(SUPER_RUN, (m) => `^(${[...m].map((c) => SUPER[c]).join('')})`);
  out = out.replace(TIMES_TEN, '*10^');
  const isUsual = (y, x) => (y === 'y') === (x === 'x');
  out = out.replace(RATE_2, (m, y, x) => (isUsual(y, x) ? `${y}''` : m));
  out = out.replace(RATE, (m, y, x) => (isUsual(y, x) ? `${y}'` : m));
  out = out.replace(DEGREES, '°');
  if (thousands) {
    const whole = out;
    out = whole.replace(THOUSANDS, (m, at) => (inList(whole, at, at + m.length, lists) ? m : m.replaceAll(',', '')));
  }
  return trimSpaces(out.replace(/[ \t\r\n]+/g, ' '));
}

class Parser {
  constructor(text, names) {
    this.names = names;
    this.toks = []; // kind, text, position, space before
    this.at = 0;
    this.depth = 0;
    this.bars = 0;
    this.text = text;
    this.unknown = new Set([...text.matchAll(/([A-Za-z])'/g)].map((m) => m[1])); // y in y' = 2y
    this.read();
  }

  read() {
    const { text } = this;
    let pos = 0;
    while (pos < text.length) {
      TOKEN.lastIndex = pos;
      const m = TOKEN.exec(text);
      if (!m) {
        const rest = trimSpaces(text.slice(pos));
        if (!rest) break;
        throw new MathSyntaxError(`"${[...rest][0]}" can't be read as math.`, { details: { position: pos } });
      }
      const space = m[0][0] === ' ';
      if (m[2] && !m[3] && ['log', 'lg'].includes(m[2].toLowerCase()) && !this.names.has(m[2])) {
        LOG_BASE.lastIndex = TOKEN.lastIndex;
        const base = LOG_BASE.exec(text);
        if (base) {
          // log2(8)
          this.toks.push(['fn', 'log', pos, space], ['base', base[1], pos, false]);
          pos = LOG_BASE.lastIndex;
          continue;
        }
      }
      if (m[1]) this.toks.push(['num', m[1], pos, space]);
      else if (m[2]) this.word(m[2], m[3], pos, space);
      else if (m[4][0] === "'") {
        const last = this.toks.at(-1);
        if (last?.[0] !== 'sym' || last[1].length !== 1 || space) {
          throw new MathSyntaxError('"\'" can\'t be read as math.', { details: { position: pos } });
        }
        this.toks[this.toks.length - 1] = ['sym', last[1] + m[4], last[2], last[3]];
      } else this.toks.push(['op', m[4], pos, space]);
      pos = TOKEN.lastIndex;
    }
  }

  name(word, called = false) {
    if (this.names.has(word) && (called || word.length !== 2)) return ['fn', word]; // qr and lu are tools in front of a bracket, and letters elsewhere
    let low = word.toLowerCase();
    low = own(ALIASES, low) ?? low;
    if (FUNCTIONS.includes(low)) return ['fn', low];
    if (own(CONSTANTS, word) || (word.length > 1 && own(CONSTANTS, low))) return ['const', CONSTANTS[low]];
    if (['and', 'or', 'not', 'mod'].includes(low)) return ['op', low];
    return GREEK.includes(word) ? ['sym', word] : null;
  }

  word(word, sub, pos, space) {
    if (!sub && ['true', 'false'].includes(word.toLowerCase())) {
      this.toks.push(['word', word.toLowerCase(), pos, space]);
      return;
    }
    const after = this.text
      .slice(pos)
      .replace(/^ +/, '')
      .slice(word.length + sub.length)
      .replace(/^ +/, '');
    const called = after[0] === '(';
    const whole = sub ? null : this.name(word, called);
    if (whole) {
      this.toks.push([...whole, pos, space]);
      return;
    }
    const root = /^..?(?:sqrt|cbrt)$/.test(word); // isqrt(3) is i*sqrt(3)
    if (this.names.size && word.length > 2 && !root && called && !sub) {
      let known = false;
      for (let n = word.length; n > 1; n -= 1) known = known || Boolean(this.name(word.slice(0, n)));
      if (!known) {
        throw new MathSyntaxError(`There is no function called "${word}".`, {
          details: { position: pos },
          hint: 'Look it up in the list of tools, or put * between letters that are multiplied.',
        });
      }
    }
    let i = 0;
    while (i < word.length) {
      let n = word.length - i;
      for (; n > 1; n -= 1) {
        const found = i || n < word.length || sub ? this.name(word.slice(i, i + n)) : null;
        if (found && found[0] !== 'op') break;
      }
      const part = word.slice(i, i + n);
      const first = i === 0;
      i += n;
      const last = i >= word.length;
      const found = last && sub ? null : this.name(part);
      if (last && !found && this.name(part)?.join() === 'fn,log') {
        // log_2(8)
        this.toks.push(['fn', 'log', pos, space && first], ['base', sub.slice(1), pos, false]);
        continue;
      }
      this.toks.push([...(found || ['sym', part + (last ? sub : '')]), pos, space && first]);
    }
  }

  peek() {
    return this.toks[this.at] || ['end', '', this.text.length, false];
  }

  isOp(...ops) {
    const t = this.peek();
    return t[0] === 'op' && ops.includes(t[1]);
  }

  take() {
    const t = this.peek();
    this.at += 1;
    return t;
  }

  fail(message, hint = '') {
    return new MathSyntaxError(message, { hint, details: { position: this.peek()[2] } });
  }

  deeper(message) {
    this.depth += 1;
    if (this.depth > MAX_DEPTH) throw new MathLimitError(message);
  }

  // grammar, loosest first

  top() {
    const items = [this.logic()];
    while (this.isOp(',', ';')) {
      this.take();
      items.push(this.logic());
    }
    if (this.peek()[0] !== 'end') {
      const t = this.peek()[1];
      if ([')', ']', '}'].includes(t)) throw this.fail(`There is a "${t}" with nothing to close.`);
      throw this.fail(`"${t}" is not expected there.`);
    }
    return items.length === 1 ? items[0] : ['seq', ...items];
  }

  logic() {
    this.deeper('There are too many brackets inside each other.');
    let left = this.chain('or', () => this.chain('and', () => this.negated()));
    if (this.isOp('->', '<->')) {
      const op = this.take()[1];
      left = [op === '->' ? 'imp' : 'iff', left, this.logic()];
    }
    this.depth -= 1;
    return left;
  }

  chain(word, next) {
    const items = [next()];
    while (this.isOp(word)) {
      this.take();
      items.push(next());
    }
    return items.length === 1 ? items[0] : [word, ...items];
  }

  negated() {
    if (!this.isOp('not')) return this.relation();
    this.take();
    this.deeper('There are too many brackets inside each other.');
    const out = ['not', this.negated()];
    this.depth -= 1;
    return out;
  }

  /** `y(0)` in `y(0) = 3`, when y is what an equation with y' looks for. */
  valueAt() {
    const isUnknown = ([kind, text]) => kind === 'sym' && this.unknown.has(text.replace(/'+$/, ''));
    const t = this.peek();
    if (!isUnknown(t) || this.toks[this.at + 1]?.[1] !== '(') return null;
    let end = this.at + 2;
    for (let depth = 1; depth; end += 1) {
      const tok = this.toks[end];
      if (!tok || isUnknown(tok)) return null;
      depth += (tok[1] === '(') - (tok[1] === ')');
    }
    if (this.toks[end]?.[1] !== '=') return null;
    this.take();
    return ['call', t[1], ...this.group()[2]];
  }

  relation() {
    const items = [this.valueAt() || this.sum()];
    const ops = [];
    while (this.isOp(...RELS)) {
      ops.push(this.take()[1]);
      items.push(this.sum());
    }
    return ops.length ? ['rel', ops.join(' '), ...items] : items[0];
  }

  sum() {
    let left;
    if (this.isOp('±')) {
      this.take();
      left = ['pm', ['num', '0'], this.product()];
    } else left = this.product();
    let terms = [left];
    const joined = () => (terms.length === 1 ? terms[0] : ['add', ...terms]);
    while (this.isOp('+', '-', '±')) {
      const op = this.take()[1];
      const right = this.product();
      if (op === '±') terms = [['pm', joined(), right]];
      else terms.push(op === '-' ? ['neg', right] : right);
    }
    return joined();
  }

  startsAtom() {
    const [kind, text] = this.peek();
    if (kind === 'op') return text === '(' || text === '[' || text === '{' || (text === '|' && !this.bars);
    return kind === 'sym' || kind === 'const' || kind === 'fn' || kind === 'num';
  }

  product() {
    if (this.isOp('-')) {
      // -3x is -(3x), not (-3)x
      this.take();
      this.deeper('There are too many signs in a row.');
      const inner = this.product();
      this.depth -= 1;
      return ['neg', inner];
    }
    let factors = [this.unary()];
    const joined = () => (factors.length === 1 ? factors[0] : ['mul', ...factors]);
    for (;;) {
      if (this.isOp('*')) {
        this.take();
        factors.push(this.unary());
      } else if (this.isOp('/')) {
        this.take();
        factors = [['div', joined(), this.unary()]];
      } else if (this.isOp('mod')) {
        this.take();
        factors = [['call', 'mod', joined(), this.unary()]];
      } else if (this.startsAtom()) {
        const [kind, text] = this.peek();
        const before = this.toks[this.at - 1];
        if (kind === 'num' && ['num', 'sym', 'const'].includes(before[0])) {
          throw this.fail(`"${before[1]}${text}" can't be read.`, `Write ${before[1]}^${text} for a power, or put a sign between them.`);
        }
        factors.push(this.power());
      } else return joined();
    }
  }

  unary() {
    if (!this.isOp('-', '+')) return this.power();
    const sign = this.take()[1];
    this.deeper('There are too many signs in a row.');
    const inner = this.unary();
    this.depth -= 1;
    return sign === '-' ? ['neg', inner] : inner;
  }

  power() {
    const base = this.postfix();
    if (!this.isOp('^')) return base;
    this.take();
    return ['pow', base, this.unary()];
  }

  postfix() {
    let out = this.atom();
    for (;;) {
      if (this.isOp('!')) out = ['call', 'factorial', out];
      else if (this.isOp('°')) out = ['deg', out];
      else if (this.isOp('%')) out = ['pct', out];
      else return out;
      this.take();
    }
  }

  group() {
    const opened = this.take()[1];
    const items = [];
    const { bars } = this;
    this.bars = 0;
    const closes = (t) => t[0] === 'op' && CLOSE[opened].includes(t[1]);
    if (!closes(this.peek())) {
      items.push(this.logic());
      while (this.isOp(',', ';')) {
        this.take();
        items.push(this.logic());
      }
    }
    const t = this.peek();
    if (!closes(t)) {
      if (t[0] === 'end') throw this.fail(`A "${opened}" is never closed.`);
      throw this.fail(`"${t[1]}" is not expected there.`);
    }
    this.take();
    this.bars = bars;
    return [opened, t[1], items];
  }

  /** What a function without brackets applies to: `sin 2x` is sin(2x), but `sqrt 2x` is sqrt(2) times x. */
  argument(one) {
    if (this.isOp('-')) {
      this.take();
      return ['neg', this.argument(one)];
    }
    if (!this.startsAtom()) throw this.fail('A function needs something in brackets.', 'Write it like sin(x) or sqrt(2).');
    const parts = [one ? this.postfix() : this.power()];
    while (!one && this.startsAtom() && ['sym', 'const'].includes(this.peek()[0])) parts.push(this.power());
    return parts.length === 1 ? parts[0] : ['mul', ...parts];
  }

  atom() {
    const [kind, text] = this.peek();
    if (kind === 'num') {
      this.take();
      const [a, b, c] = this.toks.slice(this.at, this.at + 3);
      const plain = (t) => t && t[0] === 'num' && !t[1].includes('.');
      if (!text.includes('.') && plain(a) && a[3] && b && b[1] === '/' && plain(c)) {
        this.at += 3;
        return ['mixed', text, a[1], c[1]];
      }
      return ['num', text];
    }
    if (kind === 'sym' || kind === 'const' || kind === 'word') {
      this.take();
      return [kind, text];
    }
    if (kind === 'fn') return this.function();
    if (kind === 'op' && text === '|') {
      this.take();
      this.bars += 1;
      const inner = this.sum();
      this.bars -= 1;
      if (!this.isOp('|')) throw this.fail('A "|" is never closed.');
      this.take();
      return ['call', 'abs', inner];
    }
    if (kind === 'op' && own(CLOSE, text)) {
      const [opened, closed, items] = this.group();
      if (opened === '(' && closed === ')' && items.length === 1) return items[0];
      if (!items.length && opened === '(') throw this.fail('There is nothing between the brackets.');
      return ['group', opened, closed, ...items];
    }
    if (kind === 'end') throw this.fail('Something is missing at the end.');
    throw this.fail(`Something is missing before "${text}".`);
  }

  function() {
    const name = this.take()[1];
    let power = null;
    if (this.isOp('^') && FUNCTIONS.includes(name)) {
      this.take();
      power = this.unaryPower();
    }
    let base = null;
    if (this.peek()[0] === 'base') {
      const text = this.take()[1];
      const digits = /^[0-9]+$/.test(text);
      if (digits) base = ['num', text];
      else base = text === 'e' ? ['const', 'e'] : ['sym', text];
      if (text.length > 1 && !digits) throw this.fail("This base can't be read.", 'Write log(8, 2) for the base-2 logarithm of 8.');
    }
    let args;
    if (this.isOp('(')) {
      const [, closed, items] = this.group();
      if (closed !== ')') throw this.fail(`The brackets of ${name} don't match.`);
      args = items;
    } else if (this.names.has(name)) throw this.fail(`${name} needs brackets.`, `Write ${name}(...).`);
    else args = [this.argument(name === 'sqrt' || name === 'cbrt')];
    if (base) {
      if (args.length !== 1) throw this.fail('This logarithm has two bases.', 'Write log_2(8) or log(8, 2).');
      args = [...args, base];
    }
    if (FUNCTIONS.includes(name) && !this.names.has(name)) {
      const most = ['log', 'root', 'round'].includes(name) ? 2 : 1;
      if (args.length < (name === 'root' ? 2 : 1) || args.length > most) {
        throw this.fail(`${name} takes ${name === 'root' ? '2 values' : most === 1 ? 'one value' : '1 or 2 values'}.`);
      }
    }
    const out = ['call', name, ...args];
    if (power === null) return out;
    if (same(power, ['neg', ['num', '1']]) && own(INVERSE, name)) return ['call', INVERSE[name], ...args];
    return ['pow', out, power];
  }

  unaryPower() {
    if (!this.isOp('-')) return this.atom();
    this.take();
    return ['neg', this.atom()];
  }
}

/** The tree of `text`. `names` are more function names to know, and `lists` those that take more than one value. Throws a MathSyntaxError with a hint. */
export function parse(text, names = NO_NAMES, { thousands = true, lists = NO_NAMES } = {}) {
  if (typeof text !== 'string') throw new MathSyntaxError('Math has to be text.');
  if (text.length > MAX_MATH) throw new MathLimitError(`That is too long to read as math (at most ${MAX_MATH} characters).`);
  let clean = plainInput(text, thousands, lists);
  if (clean.endsWith('.') && !clean.endsWith('..')) clean = clean.slice(0, -1).replace(/ +$/, '');
  if (!clean) throw new MathSyntaxError('There is nothing to read.', { hint: 'Type a number or an expression, such as 2x + 3.' });
  const word = own(WORDS, clean.toLowerCase());
  return word ? ['word', word] : new Parser(clean, names).top();
}

/** What a line with functions of its own means, for people: `f(x) = 2x` is about f, not about f times x. */
export function parseShown(text, names = NO_NAMES, options = {}) {
  if (typeof text !== 'string' || !DEFINES.test(text)) return parse(text, names, options);
  const line = text.replace(BACK, '$1inverse');
  const used = [...line.matchAll(/(?<![A-Za-z])([fghFGH](?:inverse)?) ?\(/g)].map((m) => m[1]);
  return parse(line, new Set([...names, ...used]), options);
}

// --- writing a tree ---------------------------------------------------------

// prettier-ignore
const LEVEL = { seq: 0, imp: 1, iff: 1, or: 2, and: 3, not: 4, rel: 5, add: 6, pm: 6, neg: 7, mul: 8, div: 8, pct: 10, deg: 10, pow: 9, mixed: 8 };
const level = (t) => LEVEL[t[0]] ?? 11;
const isZeroNum = (t) => t[0] === 'num' && t[1] === '0';

function wrap(t, least) {
  const s = toText(t);
  return level(t) < least ? `(${s})` : s;
}

/** The tree as plain text that `parse` reads back to the same thing. */
/** What stands after the letter of a function: a mark for each derivative, or the sign of the inverse. */
const markOf = (name, back) => (name.endsWith('inverse') ? back : "'".repeat(name.split('prime').length - 1));

export function toText(t) {
  const [kind, a, b] = t;
  const rest = t.slice(1);
  switch (kind) {
    case 'num':
    case 'sym':
    case 'const':
    case 'word':
      return a;
    case 'mixed':
      return `${a} ${b}/${t[3]}`;
    case 'add':
      return (
        wrap(a, 7) +
        t
          .slice(2)
          .map((x) => (x[0] === 'neg' ? ` - ${wrap(x[1], 8)}` : ` + ${wrap(x, 7)}`))
          .join('')
      );
    case 'pm':
      return (isZeroNum(a) ? '±' : `${toText(a)} ± `) + wrap(b, 8);
    case 'neg':
      return `-${wrap(a, 8)}`;
    case 'mul': {
      let out = wrap(a, a[0] === 'div' ? 9 : 8);
      for (let i = 2; i < t.length; i += 1) {
        const s = wrap(t[i], 9);
        const tight = (t[i - 1][0] === 'num' && !/^[0-9.]/.test(s)) || (out.endsWith(')') && s[0] === '(');
        out += tight ? s : `*${s}`;
      }
      return out;
    }
    case 'div':
      return `${wrap(a, 8)}/${wrap(b, 9)}`;
    case 'pow':
      return `${wrap(a, 10)}^${wrap(b, 10)}`;
    case 'pct':
      return `${a[0] === 'mixed' ? toText(a) : wrap(a, 10)}%`;
    case 'deg':
      return `${wrap(a, 10)}°`;
    case 'call':
      if (a === 'factorial') return `${wrap(b, 11)}!`;
      return `${FUNCTION_NAME.test(a) ? a[0] + markOf(a, '^-1') : a}(${t.slice(2).map(toText).join(', ')})`;
    case 'rel':
      return a.split(' ').reduce((out, op, i) => `${out} ${op} ${wrap(t[i + 3], 6)}`, wrap(b, 6));
    case 'not':
      return `not ${wrap(a, 4)}`;
    case 'and':
    case 'or':
      return rest.map((x) => wrap(x, LEVEL[kind] + 1)).join(` ${kind} `);
    case 'imp':
    case 'iff':
      return `${wrap(a, 2)} ${kind === 'imp' ? '->' : '<->'} ${wrap(b, 2)}`;
    case 'group':
      return a + t.slice(3).map(toText).join(', ') + b;
    case 'seq':
      return rest.map(toText).join(', ');
    default:
      throw new MathSyntaxError(`A "${kind}" can't be written as math.`);
  }
}

const TEX_REL = { '=': '=', '<': '<', '>': '>', '<=': '\\le', '>=': '\\ge', '!=': '\\ne', '≈': '\\approx' };
const TEX_FN = ['sin', 'cos', 'tan', 'sec', 'csc', 'cot', 'ln', 'log', 'exp', 'sinh', 'cosh', 'tanh'];

function texWrap(t, least) {
  const s = toTex(t);
  return level(t) < least ? `\\left(${s}\\right)` : s;
}

function texName(name) {
  const at = name.indexOf('_');
  const base = at < 0 ? name : name.slice(0, at);
  const out = GREEK.includes(base) ? `\\${base}` : base;
  return at < 0 ? out : `${out}_{${name.slice(at + 1)}}`;
}

const namesIn = (t) => (t[0] === 'sym' ? [t[1]] : t.filter(Array.isArray).flatMap(namesIn));

/** The integral sign, if it is clear which letter runs. */
function texIntegral(args) {
  const names = new Set(namesIn(args[0]));
  let name = args[1]?.[0] === 'sym' ? args[1][1] : '';
  if (args.length % 2) name = names.has('x') || !names.size ? 'x' : names.size === 1 ? [...names][0] : '';
  if (!name || args.length > 4) return '';
  const limits = args.length > 2 ? `_{${toTex(args.at(-2))}}^{${toTex(args.at(-1))}}` : '';
  return `\\int${limits} ${texWrap(args[0], 8)} \\, d${texName(name)}`;
}

/** The sign for a sum or a product, with where it starts and ends. */
function texSum(name, args) {
  if (args.length !== 4 || args[1][0] !== 'sym') return '';
  const [e, [, k], from, to] = args;
  return `${name === 'sum' ? '\\sum' : '\\prod'}_{${texName(k)} = ${toTex(from)}}^{${toTex(to)}} ${texWrap(e, 8)}`;
}

function texCall(name, args) {
  const [a, b] = args;
  if (name === 'sqrt') return `\\sqrt{${toTex(a)}}`;
  if (name === 'cbrt') return `\\sqrt[3]{${toTex(a)}}`;
  if (name === 'root' && args.length === 2) return `\\sqrt[${toTex(b)}]{${toTex(a)}}`;
  if (name === 'abs') return `\\left|${toTex(a)}\\right|`;
  if (name === 'floor') return `\\left\\lfloor ${toTex(a)}\\right\\rfloor`;
  if (name === 'ceil') return `\\left\\lceil ${toTex(a)}\\right\\rceil`;
  if (name === 'factorial') return `${texWrap(a, 11)}!`;
  if (name === 'log' && args.length === 2) return `\\log_{${toTex(b)}}\\left(${toTex(a)}\\right)`;
  if (FUNCTION_NAME.test(name)) return `${name[0]}${markOf(name, '^{-1}')}\\left(${args.map(toTex).join(', ')}\\right)`; // a line of math defines it
  const makes = { integrate: texIntegral, nint: texIntegral, sum: (vs) => texSum(name, vs), product: (vs) => texSum(name, vs) }[name];
  const made = makes ? makes(args) : '';
  if (made) return made;
  if (/^.'*$/.test(name)) return `${name}\\left(${args.map(toTex).join(', ')}\\right)`; // y(0), y'(0)
  const head =
    { asin: '\\sin^{-1}', acos: '\\cos^{-1}', atan: '\\tan^{-1}' }[name] ||
    (TEX_FN.includes(name) ? `\\${name}` : `\\operatorname{${name.replaceAll('_', '')}}`);
  return `${head}\\left(${args.map(toTex).join(', ')}\\right)`;
}

/** The tree in LaTeX, in the part of it that tex.js shows. */
export function toTex(t) {
  const [kind, a, b] = t;
  const rest = t.slice(1);
  switch (kind) {
    case 'num':
      return a;
    case 'word':
      return `\\text{${a.replace(/[{}]/g, '\\$&')}}`;
    case 'sym':
      return texName(a);
    case 'const':
      return { pi: '\\pi', inf: '\\infty' }[a] || a;
    case 'mixed':
      return `${a}\\,\\frac{${b}}{${t[3]}}`;
    case 'add':
      return (
        texWrap(a, 7) +
        t
          .slice(2)
          .map((x) => (x[0] === 'neg' ? ` - ${texWrap(x[1], 8)}` : ` + ${texWrap(x, 7)}`))
          .join('')
      );
    case 'pm':
      return `${isZeroNum(a) ? '' : `${toTex(a)} `}\\pm ${texWrap(b, 8)}`;
    case 'neg':
      return `-${texWrap(a, 8)}`;
    case 'mul': {
      let out = texWrap(a, 8);
      for (let i = 2; i < t.length; i += 1) {
        const x = t[i];
        const before = t[i - 1][0];
        const s = texWrap(x, 8);
        const digit = ['num', 'mixed', 'div'].includes(x[0]) || /^\d/.test(s);
        const named = (before === 'call' && x[0] === 'call' && !out.endsWith(')')) || (before === 'div' && x[0] === 'div');
        if (digit || named) out += ` \\cdot ${s}`;
        else out += s[0] === '\\' || /[A-Za-z]$/.test(out) ? ` ${s}` : s;
      }
      return out;
    }
    case 'div':
      return `\\frac{${toTex(a)}}{${toTex(b)}}`;
    case 'pow': {
      const named = a[0] === 'call' && TEX_FN.includes(a[1]);
      if (named && a.length === 3 && b[0] === 'num') return `\\${a[1]}^{${b[1]}}\\left(${toTex(a[2])}\\right)`;
      return `${texWrap(a, named ? 11 : 10)}^{${toTex(b)}}`;
    }
    case 'pct':
      return `${a[0] === 'mixed' ? toTex(a) : texWrap(a, 10)}\\%`;
    case 'deg':
      return `${texWrap(a, 10)}^{\\circ}`;
    case 'call':
      return texCall(a, t.slice(2));
    case 'rel':
      return a.split(' ').reduce((out, op, i) => `${out} ${TEX_REL[op]} ${texWrap(t[i + 3], 6)}`, texWrap(b, 6));
    case 'not':
      return `\\neg ${texWrap(a, 4)}`;
    case 'and':
    case 'or':
      if (kind === 'or' && rest.some((x) => x[0] === 'rel' || x[0] === 'group')) return rest.map(toTex).join(' \\text{ or } ');
      return rest.map((x) => texWrap(x, LEVEL[kind] + 1)).join(kind === 'and' ? ' \\land ' : ' \\lor ');
    case 'imp':
    case 'iff':
      return `${texWrap(a, 2)} \\${kind === 'imp' ? 'to' : 'leftrightarrow'} ${texWrap(b, 2)}`;
    case 'group': {
      const rows = t.slice(3);
      if (a === '[' && b === ']' && rows.length && rows.every((r) => r[0] === 'group' && r[1] === '[' && r.length === rows[0].length)) {
        return `\\begin{bmatrix}${rows.map((r) => r.slice(3).map(toTex).join(' & ')).join(' \\\\ ')}\\end{bmatrix}`;
      }
      return `\\left${a === '{' ? '\\{' : a}${rows.map(toTex).join(', ')}\\right${b === '}' ? '\\}' : b}`;
    }
    case 'seq':
      return rest.map(toTex).join(',\\; ');
    default:
      throw new MathSyntaxError(`A "${kind}" can't be written as math.`);
  }
}

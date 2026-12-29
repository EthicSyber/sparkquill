/**
 * Calculating with few digits: rounding, errors, base 2, the numbers in a
 * computer, and how a small error grows. Mirrors
 * src/sparkquill/mathkit/rounding.py. Every tool gives back a value, steps, a
 * note and a table. Rounded numbers are exact fractions here, and true values
 * have about 60 digits, so nothing depends on the machine that runs this.
 */
import { MathDomainError, MathLimitError, MathShapeError, MathSyntaxError } from '../errors.js';
import { coefficients, numberTree, pickLetter, simplify } from './algebra.js';
import { diff } from './calculus.js';
import { add, div, fn, isNum, letters, mul, num, subs, sym, treeOf } from './expr.js';
import * as pr from './precise.js';
import { Q, bitLength } from './rational.js';
import { toText } from './syntax.js';

const FIGURES = 60;
const MAX_FIGURES = 50; // so many digits of a value can be shown
const MAX_KEPT = 15; // a calculation can keep so many digits
const MAX_BITS = 60; // so many digits in base 2 after the point
const MAX_ITEMS = 40;
const MAX_OPERATIONS = 60;
const BITS = 52; // a number in a computer has so many digits in base 2 after its first 1
const [LOWEST, HIGHEST] = [-1022, 1023];
const [Q0, Q1, Q2, HUNDRED] = [0n, 1n, 2n, 100n].map((n) => new Q(n));
const TWO_64 = new Q(1n << 64n);
const twoTo = (k) => Q2.pow(k);
const total = (vs) => vs.reduce((a, b) => a.add(b), Q0);

// --- how numbers are written -----------------------------------------------------------

/** Rounded to so many figures, such as 0.00314 or 3.14e-9. `zeros` keeps the zeros at the end. */
export function figuresOf(v, figures, zeros = false) {
  if (!v.n) return '0';
  v = pr.nearest(v, figures);
  const exp = pr.lead(v);
  let digits = String(
    v
      .abs()
      .div(pr.ten(exp - figures + 1))
      .floor(),
  );
  if (!zeros) digits = digits.replace(/0+$/, '');
  const sign = v.n < 0n ? '-' : '';
  if (exp < -6 || exp >= 15) return `${sign}${digits[0]}${digits.length > 1 ? `.${digits.slice(1)}` : ''}e${exp}`;
  if (exp < 0) return `${sign}0.${'0'.repeat(-exp - 1)}${digits}`;
  return sign + (digits.length <= exp + 1 ? digits.padEnd(exp + 1, '0') : `${digits.slice(0, exp + 1)}.${digits.slice(exp + 1)}`);
}

/** In a sentence, 3.14e-9 is 3.14*10^-9. */
const words = (text) => text.replaceAll('e', '*10^');
export const short = (v, figures = 4) => words(figuresOf(v, figures));

/** How many digits a number has after the point, or null if they never end. */
function ends(v) {
  let [below, twos, fives] = [v.d, 0, 0];
  for (; below % 2n === 0n; below /= 2n) twos += 1;
  for (; below % 5n === 0n; below /= 5n) fives += 1;
  return below === 1n ? Math.max(twos, fives) : null;
}

/** Every digit of a number that ends. */
function wholeText(v) {
  const after = ends(v);
  const digits = String(v.abs().mul(pr.ten(after)).floor()).padStart(after + 1, '0');
  return (v.n < 0n ? '-' : '') + (after ? `${digits.slice(0, -after)}.${digits.slice(-after)}` : digits);
}

/** Every digit if there are only a few more than `figures`, and otherwise the first ones with dots. */
function long(v, figures) {
  const many = figures + 4;
  let cut = pr.nearest(v, many);
  if (v.eq(cut)) return words(figuresOf(v, many));
  if (cut.abs().cmp(v.abs()) > 0) cut = cut.sub(pr.ten(pr.lead(v) - many + 1).mul(new Q(v.n > 0n ? 1n : -1n)));
  const [head, tail] = figuresOf(cut, many, true).split('e');
  return words(head + (head.includes('.') || tail !== undefined ? '…' : '') + (tail === undefined ? '' : `e${tail}`));
}

/** A number the way people write it: with all its digits if there are few of them. */
function decimalTree(v) {
  const after = ends(v);
  return after === null || after > 12 ? treeOf(num(v)) : numberTree(wholeText(v));
}
/** A fraction with a long bar below isn't worth reading, so it's rounded. */
const rough = (e) => (isNum(e) && e.q.d > 1000n ? numberTree(figuresOf(e.q, 6)) : treeOf(e));

/** A sentence that ends with a number. After dots, there's no other one. */
const ended = (text) => (text.endsWith('…') ? text : `${text}.`);
const say = (e) => toText(treeOf(e));
export const many = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
const held = (text) => (text.startsWith('-') ? `(${text})` : text);

function kept(n) {
  if (n < 1 || n > MAX_KEPT) throw new MathLimitError(`This works with 1 to ${MAX_KEPT} digits.`);
  return n;
}

// --- rounding and errors ---------------------------------------------------------------

/** The value of an expression with up to 50 digits. */
export function manyDigits(e, n) {
  if (n < 1 || n > MAX_FIGURES) throw new MathLimitError(`This shows 1 to ${MAX_FIGURES} digits.`);
  const v = pr.fine(e);
  const exact = pr.nearest(v, n).eq(v) && isNum(e);
  return [numberTree(figuresOf(v, n, !exact)), [], exact ? "That's exact." : `Rounded to ${many(n, 'digit')}.`, null];
}

function scientific(v, n) {
  const k = pr.lead(v);
  const digits = String(
    v
      .abs()
      .div(pr.ten(k - n + 1))
      .floor(),
  );
  return `${v.n < 0n ? '-' : ''}${digits[0]}${n > 1 ? `.${digits.slice(1)}` : ''}e${k}`;
}

/** A number rounded to so many digits that count. */
export function significant(e, n) {
  const v = pr.fine(e);
  kept(n);
  if (!v.n) return [num(0), [['0 stays 0. It has no first digit that counts.', null]], '', null];
  const [k, out] = [pr.lead(v), pr.nearest(v, n)];
  const digits = String(
    v
      .abs()
      .mul(pr.ten(n - k))
      .floor(),
  );
  const steps = [[`Start at the first digit that isn't 0. That's the ${digits[0]}.`, null]];
  if (out.eq(v)) steps.push([`The number has no more than ${many(n, 'digit')} from there on, so nothing changes.`, null]);
  else {
    const up = out.abs().cmp(v.abs()) > 0;
    steps.push([`Keep ${many(n, 'digit')}: ${digits.slice(0, n)}. The next one is ${digits[n]}, so round ${up ? 'up' : 'down'}.`, null]);
  }
  const text = figuresOf(out, n, true);
  const plain = !text.includes('e') && !text.includes('.') && text.endsWith('0') && k >= n;
  const note = plain ? `The zeros at the end only hold the place. Written as ${words(scientific(out, n))}, everybody sees which digits count.` : '';
  return [numberTree(text), steps, note, null];
}

/** How many digits of a rounded number are right: the error is at most half a unit in the last of them. */
function rightDigits(gap, truth) {
  let n = 0;
  while (n < MAX_FIGURES && Q2.mul(gap).cmp(pr.ten(pr.lead(truth) - n)) <= 0) n += 1;
  return n;
}

function errors(near, truth, relative) {
  const [a, b] = [pr.fine(near), pr.fine(truth)];
  const exact = isNum(near) && isNum(truth);
  const gap = a.sub(b).abs();
  const show = (v) => (exact ? decimalTree(v) : numberTree(figuresOf(v, 6)));
  const text = (v) => short(v, 6);
  const steps = [[`The absolute error is the distance from the true value: |${long(a, 8)} - ${held(long(b, 8))}| = ${text(gap)}.`, null]];
  const rows = [['Absolute error', text(gap)]];
  if (!b.n) {
    if (relative) throw new MathDomainError("There's no relative error if the true value is 0.", { hint: 'Use offby for the absolute error.' });
    return [show(gap), steps, "The true value is 0, so there's no relative error.", { head: ['Error', 'Size'], rows }];
  }
  const part = gap.div(b.abs());
  const percent = `${short(HUNDRED.mul(part))}%`;
  steps.push([`The relative error compares it with the true value: ${text(gap)} ÷ ${long(b.abs(), 8)} = ${text(part)}. That's ${percent}.`, null]);
  rows.push(['Relative error', text(part)], ['In percent', percent], ['Digits that are right', gap.n ? String(rightDigits(gap, b)) : 'all']);
  return [show(relative ? part : gap), steps, '', { head: ['Error', 'Size'], rows }];
}

/** The absolute error of a value, and everything else there is to say about it. */
export const offBy = (near, truth) => errors(near, truth, false);
/** The error as a part of the true value. */
export const relativeError = (near, truth) => errors(near, truth, true);

// --- base 2 ----------------------------------------------------------------------------

/** A number in base 2, also with digits after the point. */
export function binary(v, places = null) {
  if (places !== null && (places < 1 || places > MAX_BITS)) throw new MathLimitError(`This shows 1 to ${MAX_BITS} digits after the point.`);
  if (v.abs().cmp(TWO_64) >= 0) throw new MathLimitError('This works for numbers below 2^64.');
  const [sign, size] = [v.n < 0n ? '-' : '', v.abs()];
  const whole = size.floor();
  let [left, out, block] = [size.sub(new Q(whole)), '', null];
  const [seen, rows] = [new Map(), []];
  const steps = [[`The whole number: ${whole} is ${whole.toString(2)} in base 2.`, null]];
  if (left.n) {
    steps.push(["After the point: double what's left, again and again. If it gets to 1 or more, write a 1 and take the 1 away. If not, write a 0.", null]);
  }
  while (left.n && out.length < (places ?? MAX_BITS)) {
    if (seen.has(String(left))) {
      block = out.slice(seen.get(String(left)));
      break;
    }
    seen.set(String(left), out.length);
    const double = Q2.mul(left);
    const digit = double.floor();
    rows.push([String(left), String(double), String(digit)]);
    out += digit;
    left = double.sub(new Q(digit));
  }
  const table = rows.length ? { head: ["What's left", 'Doubled', 'Digit'], rows } : null;
  const start = `${sign}${whole.toString(2)}`;
  if (!left.n) return [['word', start + (out ? `.${out}` : '')], steps, out ? 'It ends, so this is exact.' : '', table];
  if (block && places === null) {
    steps.push([`${left} was left before, so from here on, everything repeats.`, null]);
    let shown = out + block;
    while (shown.length < 8) shown += block;
    const one = block.length === 1;
    return [['word', `${start}.${shown}…`], steps, `The ${one ? 'digit' : 'digits'} ${block} ${one ? 'repeats' : 'repeat'} without end.`, table];
  }
  if (block) {
    while (out.length < places) out += block;
    out = out.slice(0, places);
  }
  return [['word', `${start}.${out}…`], steps, 'It goes on. In base 2, only fractions with 2, 4, 8, 16 and so on below the bar end.', table];
}

const powerOfTwo = (k) => (k >= 0 ? ['num', String(2n ** BigInt(k))] : ['div', ['num', '1'], ['num', String(2n ** BigInt(-k))]]);
const raised = (k) => ['pow', ['num', '2'], k < 0 ? ['neg', ['num', String(-k)]] : ['num', String(k)]];

/** The value of a number that's written in base 2. */
export function fromBinary(t) {
  const minus = t[0] === 'neg';
  const inside = minus ? t[1] : t;
  const text = inside[0] === 'num' ? inside[1] : '';
  if (!/^[01.]+$/.test(text)) {
    throw new MathSyntaxError('This needs a number in base 2, with the digits 0 and 1.', { hint: 'Try frombinary(101.011).' });
  }
  if (text.length > 2 * MAX_BITS) throw new MathLimitError(`This works with up to ${2 * MAX_BITS} digits.`);
  const [whole, tail = ''] = text.split('.');
  const size = new Q(BigInt(`0b${whole}${tail}`), 1n << BigInt(tail.length));
  const v = minus ? size.neg() : size;
  const ones = [...`${whole}${tail}`].flatMap((d, i) => (d === '1' ? [whole.length - 1 - i] : []));
  const steps = [];
  if (ones.length && ones.length <= 16) {
    const tree = ones.map(powerOfTwo);
    steps.push(
      ["Each 1 is worth a power of two. Before the point it's 1, 2, 4, 8 and so on, and after it 1/2, 1/4, 1/8 and so on.", null],
      ['Add what the ones are worth:', tree.length > 1 ? ['add', ...tree] : tree[0]],
    );
  }
  const after = ends(size);
  return [num(v), steps, after && after <= 24 ? `As a decimal, that's ${wholeText(v)}.` : '', null];
}

/** The nearest whole number of a number from 0 up. A half goes to the even one, as in a computer. */
function nearestEven(v) {
  const n = v.floor();
  const side = Q2.mul(v.sub(new Q(n))).cmp(Q1);
  return side > 0 || (side === 0 && n % 2n) ? n + 1n : n;
}

/** A number from 0 up as m * 2^(e - 52), with m between 2^52 and 2^53: the way a computer keeps it. */
function doubled(v) {
  let e = bitLength(v.n) - bitLength(v.d);
  if (v.cmp(twoTo(e)) < 0) e -= 1;
  let m = nearestEven(v.div(twoTo(e - BITS)));
  if (m === 1n << BigInt(BITS + 1)) [m, e] = [m / 2n, e + 1];
  if (e > HIGHEST) {
    throw new MathLimitError("That's more than a computer can keep in 64 bits. It would say infinity.", {
      hint: 'The largest number is about 1.8*10^308.',
    });
  }
  if (e < LOWEST) throw new MathLimitError("That's too close to 0 for this tool.", { hint: 'It works from about 2.2*10^-308 up.' });
  return [m, e];
}

/** The number that a computer keeps in 64 bits instead of the one you type. */
export function stored(v) {
  if (!v.n) return [num(0), [['0 has its own pattern: 64 zeros.', null]], "It's stored exactly.", null];
  const [m, e] = doubled(v.abs());
  const size = new Q(m).mul(twoTo(e - BITS));
  const out = v.n > 0n ? size : size.neg();
  const steps = [
    [`Write it as a number from 1 to 2, times a power of two: ${long(v.abs().div(twoTo(e)), 8)}*2^${e}.`, null],
    [`In base 2, keep ${BITS} digits after the point, and round the last one. That gives ${m}*2^${e - BITS}.`, null],
  ];
  const bits = m.toString(2).slice(1);
  const rows = [
    ['Sign', v.n < 0n ? '1' : '0', v.n < 0n ? 'minus' : 'plus'],
    ['Exponent', (e + HIGHEST).toString(2).padStart(11, '0'), `${e + HIGHEST} - ${HIGHEST} = ${e}`],
    ['Digits', `${bits.slice(0, 26)} ${bits.slice(26)}`, `after 1. in base 2, ${BITS} of them`],
  ];
  const gap = out.sub(v);
  let note = gap.n ? `It's stored ${short(gap.abs(), 3)} too ${gap.n > 0n ? 'high' : 'low'}.` : "It's stored exactly.";
  let text = wholeText(out);
  if (text.length > 120) {
    text = figuresOf(out, 40);
    note += ' Only the first 40 digits are shown.';
  }
  return [numberTree(text), steps, note, { head: ['Part', 'Bits', 'Meaning'], rows }];
}

/** How far it is from a number in a computer to the next one. */
export function spacing(v) {
  if (!v.n) throw new MathDomainError("This needs a number that isn't 0.");
  const [m, e] = doubled(v.abs());
  const k = e - BITS;
  const steps = [
    [`The number lies between 2^${e} and 2^${e + 1}.`, null],
    [`With ${BITS} digits after the first one, the last digit is worth 2^${e} ÷ 2^${BITS} = 2^${k}.`, null],
  ];
  return [raised(k), steps, `That's about ${short(twoTo(k), 3)}, or about ${short(new Q(1n, m), 2)} of the number.`, null];
}

// --- a calculation with few digits -----------------------------------------------------

/** Works out a tree, and rounds after every operation to so many digits. Without a number of digits, it keeps about 60. */
class Few {
  constructor(digits, known) {
    this.digits = digits;
    this.known = known;
    this.steps = [];
    this.count = 0;
  }

  show(v) {
    return words(figuresOf(v, this.digits ?? 12));
  }

  /** The result of one operation, rounded. */
  keep(said, v) {
    if (this.digits === null) return bitLength(v.d) > 200 ? pr.nearest(v, FIGURES) : v;
    this.count += 1;
    if (this.count > MAX_OPERATIONS) throw new MathLimitError(`This works with up to ${MAX_OPERATIONS} operations.`);
    const out = pr.nearest(v, this.digits);
    const text = `${said} = ${long(v, this.digits)}`;
    this.steps.push([out.eq(v) ? `${text}.` : `${ended(text)} Rounded: ${this.show(out)}.`, null]);
    return out;
  }

  /** A number that goes in. It's rounded too, if it has more digits. */
  start(said, v) {
    if (this.digits === null) return v;
    const out = pr.nearest(v, this.digits);
    if (!out.eq(v)) this.steps.push([`${said} is kept as ${this.show(out)}.`, null]);
    return out;
  }

  two(a, sign, b, v) {
    const second = held(this.show(b));
    return this.keep(sign === '^' ? `${held(this.show(a))}^${second}` : `${this.show(a)} ${sign} ${second}`, v);
  }

  work(t) {
    const [kind, name] = t;
    if (kind === 'num') return this.start(name, Q.parse(name));
    if (kind === 'const' && ['pi', 'e'].includes(name)) return this.start(name, name === 'pi' ? pr.pi() : pr.exp(Q1));
    if (kind === 'sym') {
      if (!this.known.has(name)) {
        throw new MathSyntaxError(`The value of ${name} is not known.`, {
          hint: 'Say what it is after the number of digits: fewdigits(x^2 - 2, 4, x = 1.41).',
        });
      }
      return this.start(name, this.known.get(name));
    }
    if (kind === 'mixed') return this.start(`${t[1]} ${t[2]}/${t[3]}`, new Q(BigInt(t[1])).add(new Q(BigInt(t[2]), BigInt(t[3]))));
    if (kind === 'pct') return this.work(t[1]).div(HUNDRED);
    if (kind === 'neg') return this.work(t[1]).neg();
    if (kind === 'add') {
      let out = this.work(t[1]);
      for (const x of t.slice(2)) {
        const minus = x[0] === 'neg';
        const v = this.work(minus ? x[1] : x);
        out = this.two(out, minus ? '-' : '+', v, minus ? out.sub(v) : out.add(v));
      }
      return out;
    }
    if (kind === 'mul') {
      let out = this.work(t[1]);
      for (const x of t.slice(2)) {
        const v = this.work(x);
        out = this.two(out, '·', v, out.mul(v));
      }
      return out;
    }
    if (kind === 'div' || kind === 'pow') {
      const a = this.work(t[1]);
      const b = this.work(t[2]);
      if (kind === 'pow') return this.two(a, '^', b, pr.power(a, b));
      if (b.n) return this.two(a, '÷', b, a.div(b));
      throw new MathDomainError("You can't divide by zero.", {
        hint: this.digits ? 'With so few digits, the number below the bar became 0.' : '',
      });
    }
    if (kind === 'call' && t.length > 2) {
      const vs = t.slice(2).map((x) => this.work(x));
      return this.keep(`${name}(${vs.map((v) => this.show(v)).join(', ')})`, valueOf(name, vs));
    }
    throw new MathSyntaxError('This needs a calculation with numbers.', { hint: 'Try fewdigits(sqrt(101) - 10, 4).' });
  }
}

function valueOf(name, vs) {
  if (name === 'sqrt') {
    if (vs[0].n < 0n) throw new MathDomainError('An even root of a negative number is not real.');
    return pr.root(vs[0]);
  }
  if (name === 'exp') return pr.exp(vs[0]);
  if (Object.hasOwn(pr.WORK, name) && vs.length === 1) return pr.WORK[name](vs[0]);
  return pr.fine(fn(name, ...vs.map((v) => num(v))));
}

/** A calculation where only so many digits are kept after every operation. `known` is a Map from letters to values. */
export function fewDigits(t, n, known) {
  const few = new Few(kept(n), known);
  const out = few.work(t);
  if (!few.steps.length) {
    throw new MathSyntaxError('This needs a calculation, with an operation in it.', { hint: 'Try fewdigits(sqrt(101) - 10, 4).' });
  }
  const truth = new Few(null, known).work(t);
  const gap = out.sub(truth).abs();
  let note = "That's exactly right.";
  if (gap.n) {
    note = `With all the digits, it's ${ended(long(truth, 6))}`;
    note += truth.n ? ` The relative error is ${short(HUNDRED.mul(gap).div(truth.abs()), 3)}%.` : ` The error is ${short(gap, 3)}.`;
  }
  return [numberTree(figuresOf(out, n)), few.steps, note, null];
}

/** A long sum with few digits: in the order that's given, from small to large, and with a correction. */
export function addUp(items, n) {
  kept(n);
  if (items.length < 2 || items.length > MAX_ITEMS) throw new MathShapeError(`This needs from 2 to ${MAX_ITEMS} numbers.`);
  const round = (v) => pr.nearest(v, n);
  const vs = items.map(round);
  const show = (v) => words(figuresOf(v, n));
  const steps = [];
  const run = (values, told = false) =>
    values.reduce((sum, v) => {
      const exact = sum.add(v);
      const next = round(exact);
      if (told) {
        steps.push([ended(`${show(sum)} + ${held(show(v))} = ${long(exact, n + 6)}`) + (exact.eq(next) ? '' : ` Rounded: ${show(next)}.`), null]);
      }
      return next;
    });
  const given = run(vs, true);
  const small = run([...vs].sort((a, b) => a.abs().cmp(b.abs())));
  let [sum, lost] = [Q0, Q0];
  for (const v of vs) {
    const y = round(v.sub(lost));
    const next = round(sum.add(y));
    lost = round(round(next.sub(sum)).sub(y));
    sum = next;
  }
  const truth = total(vs);
  const off = (v) => v.sub(truth).abs();
  const row = (name, v) => [name, show(v), off(v).n ? short(off(v), 3) : '0'];
  const rows = [row('In this order', given), row('From small to large', small), row('With a correction', sum), ['The true sum', long(truth, n + 6), '']];
  const best = 'The correction keeps what gets lost in one step, and puts it back in the next one.';
  return [numberTree(figuresOf(given, n)), steps, off(sum).cmp(off(given)) < 0 ? best : '', { head: ['Way', 'Sum', 'Off by'], rows }];
}

// --- how errors grow ---------------------------------------------------------------------

/** How much larger a small relative error gets when it goes through a function. */
export function condition(e, at = null) {
  const x = pickLetter(e);
  const slope = simplify(diff(e, x));
  const whole = simplify(div(mul(sym(x), slope), e));
  const steps = [
    ['The derivative says how much the result moves:', treeOf(slope)],
    [`Relative errors compare with ${x} and with the result, so it's ${x} times the derivative, divided by the function:`, treeOf(whole)],
  ];
  if (at === null) {
    return [simplify(fn('abs', whole)), steps, 'A small relative error of the number that goes in gets so many times as large.', null];
  }
  if (letters(at).length) throw new MathDomainError('This needs a number for the letter.');
  if (
    pr
      .fine(e, { [x]: pr.fine(at) })
      .abs()
      .cmp(pr.ten(-40)) < 0
  ) {
    throw new MathDomainError("The function is 0 there, so there's no relative error of the result.", { hint: 'Try a place close by.' });
  }
  const v = simplify(subs(whole, { [x]: at }));
  steps.push([`Put in ${x} = ${isNum(at) ? toText(decimalTree(at.q)) : say(at)}:`, rough(v)]);
  const out = simplify(fn('abs', v));
  const size = pr.fine(out);
  const lost = size.n ? pr.lead(size) : 0;
  const said = `If ${x} is off by 1%, the result is off by about ${short(size, 3)}%.`;
  return [rough(out), steps, said + (lost > 0 ? ` You lose about ${many(lost, 'digit')}: a touchy question.` : ''), null];
}

/** The value of a polynomial with as few multiplications as possible. */
export function horner(e, at) {
  const x = pickLetter(e);
  const cs = coefficients(e, x);
  if (!cs || cs.length < 2 || cs.some((c) => letters(c).length) || letters(at).length) {
    throw new MathDomainError('This needs a polynomial with one letter, and a number.', { hint: 'Try horner(2x^3 - 6x^2 + 2x - 1, 3).' });
  }
  if (cs.length > MAX_ITEMS) throw new MathLimitError(`This works up to the power ${MAX_ITEMS - 1}.`);
  let sum = cs.at(-1);
  const rows = [[say(sum), '', say(sum)]];
  const steps = [[`Start with the first coefficient: ${say(sum)}.`, null]];
  for (const c of cs.slice(0, -1).reverse()) {
    const times = simplify(mul(sum, at));
    sum = simplify(add(times, c));
    steps.push([`Times ${say(at)}, plus ${say(c)}: ${say(times)} + ${held(say(c))} = ${say(sum)}.`, null]);
    rows.push([say(c), say(times), say(sum)]);
  }
  const n = cs.length - 1;
  const note = n > 1 ? `That's ${many(n, 'multiplication')}. With every power on its own, it can take ${(n * (n + 1)) / 2}.` : '';
  return [sum, steps, note, { head: ['Coefficient', `Times ${say(at)}`, 'Sum'], rows }];
}

/** The order of a method, from the errors that it makes while the step shrinks. */
export function orderOf(items, by = null) {
  const vs = items.map((e) => pr.fine(e).abs());
  const ratio = by ? pr.fine(by) : Q2;
  if (vs.length < 2 || vs.length > MAX_ITEMS) {
    throw new MathShapeError('This needs at least two errors.', { hint: 'Try orderof([0.1, 0.025, 0.00625]).' });
  }
  if (vs.some((v) => !v.n)) throw new MathDomainError('An error of 0 says nothing about the order.', { hint: 'Try a larger step.' });
  if (ratio.cmp(Q1) <= 0) {
    throw new MathDomainError('The last number says how many times smaller the step gets, so it has to be more than 1.');
  }
  const rows = [['1', short(vs[0], 5), '', '']];
  let p = Q0;
  for (let i = 1; i < vs.length; i += 1) {
    const [a, b] = [vs[i - 1], vs[i]];
    p = a.eq(b) ? Q0 : pr.ln(a.div(b)).div(pr.ln(ratio));
    rows.push([String(i + 1), short(b, 5), short(a.div(b), 4), short(p, 4)]);
  }
  const [a, b] = vs.slice(-2);
  const q = short(a.div(b), 4);
  const size = short(ratio, 4);
  const steps = [
    [`Divide each error by the next one. The last time, that's ${short(a, 5)} ÷ ${short(b, 5)} = ${q}.`, null],
    [`Which power of ${size} is that? The order is ln(${q}) ÷ ln(${size}) = ${short(p, 4)}.`, null],
  ];
  const whole = p.cmp(new Q(1n, 2n)) >= 0 ? pr.nearest(p, pr.lead(p) + 1) : Q0;
  const near = whole.n && p.sub(whole).abs().cmp(new Q(1n, 5n)) <= 0;
  const note = near
    ? `That's close to ${whole}: with a step that's ${size} times smaller, the error is about ${short(ratio.pow(whole.n), 4)} times smaller.`
    : '';
  return [numberTree(figuresOf(p, 4)), steps, note, { head: ['Try', 'Error', 'Error before ÷ this one', 'Order'], rows }];
}

/** A slope from two values with few digits, for smaller and smaller steps: first it gets better, and then worse. */
export function tinySteps(e, at, n) {
  kept(n);
  const x = pickLetter(e);
  if (letters(at).length) throw new MathDomainError('This needs a number for the letter.');
  const a = pr.fine(at);
  const truth = pr.fine(simplify(diff(e, x)), { [x]: a });
  const round = (v) => pr.nearest(v, n);
  const f = (v) => round(pr.fine(e, { [x]: v }));
  const start = f(a);
  const rows = [];
  let best = null;
  for (let k = 1; k < n + 2; k += 1) {
    const h = pr.ten(-k);
    const slope = round(round(f(a.add(h)).sub(start)).div(h));
    const gap = slope.sub(truth).abs();
    rows.push([k < 4 ? figuresOf(h, 1) : `10^-${k}`, words(figuresOf(slope, n)), gap.n ? short(gap, 3) : '0']);
    if (!best || gap.cmp(best[1]) < 0) best = [k, gap];
  }
  const steps = [
    [`The true slope is ${ended(long(truth, 6))}`, null],
    [`Work out (f(${x} + h) - f(${x})) ÷ h, and keep ${many(n, 'digit')} each time.`, null],
  ];
  const note = `A large step isn't close enough, and with a tiny one, the digits cancel. Here, h = 10^-${best[0]} is best.`;
  return [numberTree(figuresOf(pr.ten(-best[0]), 1)), steps, note, { head: ['h', 'Slope', 'Error'], rows }];
}

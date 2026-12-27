/**
 * Systems of equations as tables of numbers, matrices with the steps, and
 * fractions taken apart. Mirrors src/sparkquill/mathkit/systems.py. Every
 * function that is exported gives back [value, steps, note].
 */
import { MathDomainError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
// prettier-ignore
import { asFraction, coefficients, factorPoly, pickLetter, polyDiv, polyExpr, polyMul, polyOf, simplify, together } from './algebra.js';
import { MINUS, ZERO, add, expand, isZero, letters, mul, neg, num, power, sub, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { Q } from './rational.js';
import { toText } from './syntax.js';

export const HOW_SYSTEM = 'Write equations such as x + y = 5, x - y = 1, with only numbers in front of the letters.';
const HOW_FRACTION = 'Write a fraction of two polynomials in one letter, such as apart((5x - 1)/(x^2 - 1)).';
const MAX_LETTERS = 8;
const MAX_ENTRIES = 9;
const MAX_BOTTOM = 10;

const say = (e) => toText(treeOf(e));
/** A factor in a product written with words: brackets around everything but a plain number or letter. */
const inside = (e) => (/^[\p{L}\d]+$/u.test(say(e)) ? say(e) : `(${say(e)})`);
const times = (a, b) => `${inside(a)}*${inside(b)}`;
const table = (m) => ['group', '[', ']', ...m.map((r) => ['group', '[', ']', ...r.map(treeOf)])];
const is = (name, e) => ['rel', '=', ['sym', name], treeOf(e)];
const inARow = (items) => (items.length === 1 ? items[0] : ['seq', ...items]);
const and = (words) => [words.slice(0, -1).join(', '), words.at(-1)].filter(Boolean).join(' and ');
const drawn = (steps) => steps.map(([s, g]) => [s, table(g)]);

// --- systems as tables ------------------------------------------------------

/** The letters in order, and one row for each equation, with the right side last. */
function numbersOf(sides) {
  const fs = sides.map(([a, b]) => expand(sub(a, b)));
  const names = [...new Set(fs.flatMap(letters))].sort();
  if (!names.length) throw new MathSyntaxError('There is no letter to solve for.', { hint: HOW_SYSTEM });
  if (names.length > MAX_LETTERS || fs.length > MAX_LETTERS) {
    throw new MathLimitError(`A system can have at most ${MAX_LETTERS} letters and ${MAX_LETTERS} equations here.`);
  }
  const rows = fs.map((f) => {
    let rest = f;
    const row = names.map((n) => {
      const cs = coefficients(rest, n);
      if (!cs || cs.length > 2 || cs.slice(1).some((c) => letters(c).length)) {
        throw new MathUnsolvedError('A table needs equations of the first degree, without powers or products of letters.', { hint: HOW_SYSTEM });
      }
      [rest] = cs;
      return cs.length === 2 ? simplify(cs[1]) : ZERO;
    });
    return [...row, simplify(neg(rest))];
  });
  return [names, rows];
}

const header = (names) => `One row for each equation. The columns are ${names.join(', ')} and the right side.`;

export function augmented(sides) {
  const [names, m] = numbersOf(sides);
  return [m, [], header(names)];
}

const isNever = (row) => row.slice(0, -1).every(isZero) && !isZero(row.at(-1));

export function gauss(sides) {
  const [names, m] = numbersOf(sides);
  const [done, pivots, after] = mx.rref(m);
  const steps = [[header(names), m], ...after];
  if (pivots.includes(names.length)) {
    const end = steps.findIndex(([, g]) => g.some(isNever));
    const at = steps[end][1].findIndex(isNever);
    const last = `Row ${at + 1} says 0 = ${say(steps[end][1][at].at(-1))}, and that is never true.`;
    return [['word', 'no solution'], [...drawn(steps.slice(0, end + 1)), [last, null]], ''];
  }
  if (!pivots.length) return [['word', 'all real numbers'], drawn(steps), ''];
  const free = names.map((_, k) => k).filter((k) => !pivots.includes(k));
  const found = pivots.map((p, r) => {
    const others = free.map((k) => mul(done[r][k], sym(names[k])));
    return is(names[p], simplify(sub(done[r].at(-1), add(...others))));
  });
  const note = free.length ? `There are endlessly many solutions: ${and(free.map((k) => names[k]))} can be any number.` : '';
  return [inARow(found), drawn(steps), note];
}

export function cramer(sides) {
  const [names, m] = numbersOf(sides);
  if (names.length !== m.length) {
    throw new MathShapeError(`Cramer's rule needs as many equations as letters, and yours are ${m.length} and ${names.length}.`);
  }
  const main = mx.det(m.map((r) => r.slice(0, -1)));
  if (isZero(main)) {
    const hint = 'gauss(...) tells you whether there is none or endlessly many.';
    throw new MathDomainError("The determinant is 0, so there isn't exactly one solution.", { hint });
  }
  const steps = [[`${header(names)} The determinant without the right side is ${say(main)}.`, table(m)]];
  const found = names.map((n, k) => {
    const d = mx.det(m.map((r) => [...r.slice(0, k), r.at(-1), ...r.slice(k + 1, -1)]));
    const line = is(n, simplify(mul(d, power(main, MINUS))));
    steps.push([`Put the right side in the column of ${n}. The determinant is ${say(d)}, and divided by ${say(main)} it gives ${n}.`, line]);
    return line;
  });
  return [inARow(found), steps, ''];
}

// --- matrices with the steps ------------------------------------------------

const small = (m) => mx.tidy(sub(mul(m[0][0], m[1][1]), mul(m[0][1], m[1][0])));
const crosswise = (m) => `${times(m[0][0], m[1][1])} - ${times(m[0][1], m[1][0])}`;

export function determinant(m) {
  const out = mx.det(m);
  if (m.length === 2) return [out, [[`Multiply crosswise and subtract: ${crosswise(m)}.`, treeOf(out)]], ''];
  if (m.length !== 3) return [out, [], ''];
  const parts = m.map((_, j) => small(m.slice(1).map((r) => r.filter((__, k) => k !== j))));
  const [a, b, c] = m[0].map((v, j) => times(v, parts[j]));
  const words = `Go along the first row. For each entry, leave out its row and its column. The small determinants are ${and(parts.map(say))}.`;
  return [
    out,
    [
      [words, null],
      [`Multiply, with the signs plus, minus, plus: ${a} - ${b} + ${c}.`, treeOf(out)],
    ],
    '',
  ];
}

export function inverse(m) {
  const out = mx.inverse(m);
  if (m.length === 2) {
    const [[a, b], [c, d]] = m;
    const main = mx.det(m);
    const turned = [
      [d, neg(b)],
      [neg(c), a],
    ];
    const steps = [
      [`The determinant is ${crosswise(m)} = ${say(main)}.`, null],
      ['Swap the two numbers on the diagonal, and change the sign of the other two.', table(turned)],
      [`Divide everything by ${say(main)}.`, table(out)],
    ];
    return [out, steps, ''];
  }
  const one = mx.identity(m.length);
  const wide = m.map((r, i) => [...r, ...one[i]]);
  const steps = [
    ['Write the identity matrix next to it.', table(wide)],
    ...drawn(mx.rref(wide)[2]),
    ['The left half is the identity now, so the right half is the inverse.', table(out)],
  ];
  return [out, steps, ''];
}

/** The product of two matrices, or of a matrix and a vector, entry by entry. */
export function matmul(left, right) {
  const isFlat = Array.isArray(right) && right.length > 0 && !Array.isArray(right[0]);
  const a = mx.check(left);
  const b = isFlat ? mx.vector(right).map((v) => [v]) : mx.check(right);
  const out = mx.matMul(a, b);
  const entry = (v, i, j) => [`Row ${i + 1} times column ${j + 1}: ${a[i].map((x, k) => times(x, b[k][j])).join(' + ')}.`, treeOf(v)];
  const steps = out.length * out[0].length <= MAX_ENTRIES ? out.flatMap((r, i) => r.map((v, j) => entry(v, i, j))) : [];
  const sizes = [a, b, out].map((m) => `${m.length} by ${m[0].length}`);
  return [isFlat ? out.map((r) => r[0]) : out, steps, `${sizes[0]} times ${sizes[1]} is ${sizes[2]}.`];
}

// --- fractions taken apart --------------------------------------------------

const over = (top, bottom) => ['div', top, treeOf(bottom)];
const Q1 = new Q(1n);
const Q0 = new Q(0n);

/** One place for each unknown number, and the fractions they stand in. The share is what a number multiplies once the bottoms are gone. */
function placesOf(factors, low, x) {
  const free = [...'ABCDEFGHKLM'].filter((n) => n !== x);
  const places = [];
  const shown = [];
  for (const [f, often] of factors) {
    let share = low;
    for (let k = 1; k <= often; k += 1) {
      [share] = polyDiv(share, f);
      const mine = [];
      for (let n = f.length - 2; n >= 0; n -= 1) {
        const name = free[places.length];
        places.push({ name, f, k, isLast: k === often, share: polyMul(share, [...Array(n).fill(Q0), Q1]) });
        mine.push(mul(sym(name), power(sym(x), num(n))));
      }
      shown.push(over(treeOf(add(...mine)), power(polyExpr(f, x), num(k))));
    }
  }
  return [places, shown];
}

export function apart(e) {
  if (letters(e).length !== 1) throw new MathUnsolvedError('Only a fraction with one letter can be taken apart.', { hint: HOW_FRACTION });
  const x = pickLetter(e);
  const [top, low] = asFraction(together(e)).map((v) => polyOf(expand(v), x));
  if (!top || !low) throw new MathUnsolvedError('The top and the bottom must be polynomials.', { hint: HOW_FRACTION });
  if (low.length === 1) return [expand(together(e)), [], 'There is no fraction left to take apart.'];
  if (low.length - 1 > MAX_BOTTOM) throw new MathLimitError(`The bottom can have at most degree ${MAX_BOTTOM} here.`);
  const [whole, rest] = polyDiv(top, low);
  const [front, factors] = factorPoly(low);
  const steps = [];
  if (whole.some((c) => c.sign)) {
    const line = ['add', treeOf(polyExpr(whole, x)), over(treeOf(polyExpr(rest, x)), polyExpr(low, x))];
    steps.push(["The top isn't smaller than the bottom, so divide first.", line]);
  }
  if (factors.length === 1 && factors[0][1] === 1) {
    const done = add(polyExpr(whole, x), mul(polyExpr(rest, x), power(polyExpr(low, x), MINUS)));
    return [done, steps, "The bottom has only one factor, so it can't be taken apart any further."];
  }
  const [places, shown] = placesOf(factors, low, x);
  steps.push(['Factor the bottom.', treeOf(mul(num(front), ...factors.map(([f, k]) => power(polyExpr(f, x), num(k)))))]);
  let why = 'Give each factor a fraction of its own.';
  if (factors.some(([, k]) => k > 1)) why += ' A factor with a power gets one for each power.';
  if (factors.some(([f]) => f.length > 2)) why += ` A quadratic factor needs a letter times ${x}, too.`;
  steps.push([why, ['add', ...shown]]);
  const at = (p, k) => (k < p.length ? num(p[k]) : ZERO);
  const m = Array.from({ length: low.length - 1 }, (_, k) => [...places.map((p) => at(p.share, k)), at(rest, k)]);
  const values = Object.fromEntries(mx.rref(m)[0].map((r, i) => [places[i].name, r.at(-1)]));
  const left = [];
  for (const { name, f, isLast } of places) {
    if (f.length === 2 && isLast) {
      const root = say(num(f[0].div(f[1]).neg()));
      steps.push([`Multiply by the whole bottom and put in ${x} = ${root}. Only ${name} is left.`, is(name, values[name])]);
    } else left.push(name);
  }
  if (left.length) steps.push([`Compare the numbers in front of each power of ${x} for the rest.`, inARow(left.map((n) => is(n, values[n])))]);
  const fractions = factors.flatMap(([f, often]) =>
    Array.from({ length: often }, (_, k) => {
      const mine = places.filter((p) => p.f === f && p.k === k + 1).map((p) => values[p.name].q);
      return mul(polyExpr(mine.reverse(), x), power(polyExpr(f, x), num(-k - 1)));
    }),
  );
  return [add(polyExpr(whole, x), ...fractions), steps, ''];
}

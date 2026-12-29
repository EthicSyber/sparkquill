/**
 * Every math tool by name: `run('solve(2x + 3 = 11)')`. Mirrors
 * src/sparkquill/mathkit/tools.py. Names, summaries and examples are in
 * catalog.js, which scripts/make_fixtures.py writes from the Python list.
 *
 * A tool gets values, not text: an Expr, a list, a SetOf, a Rel or a tree of
 * logic. It gives back a value, or an Answer when there is more to say. A list
 * and a tree are both arrays: a tree starts with a word, a list never does.
 */
import { MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import * as al from './algebra.js';
import * as bs from './bases.js';
import * as be from './bends.js';
import * as es from './estimates.js';
import * as ca from './calculus.js';
import * as ch from './chance.js';
import { conic, fromFocus } from './conics.js';
import * as cd from './codes.js';
import * as co from './columns.js';
import * as cn from './connections.js';
import * as ct from './counting.js';
import * as nn from './nearness.js';
import * as ne from './networks.js';
import * as da from './data.js';
import * as de from './derivatives.js';
import * as di from './distributions.js';
import * as dq from './diffeq.js';
import * as en from './endless.js';
import * as fm from './families.js';
import * as fi from './fields.js';
import * as fl from './flows.js';
import * as it from './integrals.js';
import * as li from './limits.js';
import * as lk from './locks.js';
import * as lo from './logic.js';
import * as mc from './machines.js';
import * as mx from './matrix.js';
import * as me from './measures.js';
import * as nt from './numbers.js';
import * as gg from './gaps.js';
import * as gu from './guesses.js';
import * as hy from './hypotheses.js';
import * as pt from './parts.js';
import * as pk from './peaks.js';
import * as pp from './perpendicular.js';
import * as rel from './relations.js';
import * as sa from './samples.js';
import * as se from './series.js';
import * as sh from './shape.js';
import * as sn from './spans.js';
import * as mo from './stepping.js';
import * as st from './stretches.js';
import * as sx from './strict.js';
import * as sf from './surfaces.js';
import * as gi from './insides.js';
import * as gr from './symmetry.js';
import * as mv from './moves.js';
import * as ri from './rings.js';
import * as ro from './roots.js';
import * as sp from './space.js';
import * as sy from './systems.js';
import * as tr from './trig.js';
import * as tt from './totals.js';
import * as tri from './triangle.js';
import * as vec from './vectors.js';
import * as ra from './ratios.js';
import * as rd from './rounding.js';
import * as sg from './signs.js';
import * as te from './tenths.js';
import * as vo from './volumes.js';
import * as wh from './wholes.js';
import { TOOLS } from './catalog.js';
import { fine } from './precise.js';
// prettier-ignore
import { Expr, HALF, I, INF, MINUS, ONE, PI, TWO, ZERO, add, compileReal, decimal, div, evalf, expand, fn, fromTree, has, isInt, isNum, isZero, letters,
  mul, neg, num, partsOf, power, sameValue, splitCoef, sub, subs, sym, termsOf, treeOf, walk, writtenTerms } from './expr.js';
import { Q, absBig, floorDiv, gcdBig, sortBy } from './rational.js';
import { BACK, DEFINES, MAX_MATH, SLOPE, parse, plainInput, same, toTex, toText } from './syntax.js';

export { TOOLS };

const { simplify, numberTree } = al;
const isTree = (v) => Array.isArray(v) && typeof v[0] === 'string';
const isList = (v) => Array.isArray(v) && typeof v[0] !== 'string';
const isExpr = (v) => v instanceof Expr;
const say = (v) => toText(tree(v));

export class SetOf {
  constructor(items) {
    this.items = items;
  }

  static of(values) {
    const out = new Map();
    for (const v of values) if (!out.has(say(v))) out.set(say(v), v);
    return new SetOf(sortBy([...out.values()], place));
  }
}

/** Numbers come first, then letters, then pairs by their parts, then sets by their size. */
function place(v) {
  if (isExpr(v) && !letters(v).length && !has(v, '#i')) return [0, evalf(v), ''];
  if (v instanceof SetOf) return [3, v.items.length, v.items.map(place)];
  if (isList(v)) return [2, v.length, v.map(place)];
  return [1, 0, say(v)];
}

/** A member of a set as a tree. A pair has round brackets there, also inside another pair. */
const member = (v) => (isList(v) && v.length > 1 ? ['group', '(', ')', ...v.map(member)] : tree(v));
const nameOf = (v) => toText(member(v));

export class Rel {
  constructor(op, left, right) {
    this.op = op;
    this.left = left;
    this.right = right;
  }
}

/** A value with steps ([words, tree or null]), a note, and a table { head, rows }. */
export class Answer {
  constructor(value, { steps = [], note = '', table = null } = {}) {
    this.value = value;
    this.steps = steps;
    this.note = note;
    this.table = table;
  }
}

function complexDecimals(v) {
  let parts;
  try {
    parts = partsOf(v).map((p) => al.simplify(p));
  } catch (err) {
    al.onlyThese(err, MathError);
    return '';
  }
  if (!parts.some((p) => decimals(p))) return '';
  const [re, im] = parts.map((p) => decimals(p) || String(p));
  const minus = im[0] === '-';
  const digits = minus ? im.slice(1) : im;
  const size = digits === '1' ? 'i' : `${digits}i`;
  if (re === '0') return (minus ? '-' : '') + size;
  return `${re} ${minus ? '-' : '+'} ${size}`;
}

function decimals(v) {
  const list = v instanceof al.Solutions && !v.ranges ? v.exact : v;
  if (isList(list) && list.length && list.every(isExpr)) {
    return list.some((e) => decimals(e)) ? list.map((e) => decimals(e) || String(e)).join(', ') : '';
  }
  if (!isExpr(v) || letters(v).length || has(v, '#inf') || isInt(v)) return '';
  if (has(v, '#i')) return complexDecimals(v);
  try {
    return decimal(evalf(v));
  } catch (err) {
    al.onlyThese(err, MathError);
    return '';
  }
}

/** What `run` gives back: { typed, text, tex, decimal, steps, note, table }, without what is empty. */
function result(typed, a) {
  const t = tree(a.value);
  const out = { typed: toTex(typed), text: toText(t), tex: toTex(t) };
  const short = decimals(a.value);
  if (short) out.decimal = short;
  if (a.steps.length) {
    out.steps = a.steps.map(([words, line]) => (line ? { say: words, text: toText(line), tex: toTex(line) } : { say: words }));
  }
  if (a.note) out.note = a.note;
  if (a.table) out.table = a.table;
  return out;
}

// --- values and trees -------------------------------------------------------

/** Any value as a tree. */
export function tree(v) {
  if (isExpr(v)) return treeOf(v);
  if (isTree(v)) return v;
  switch (typeof v) {
    case 'boolean':
      return ['word', v ? 'true' : 'false'];
    case 'bigint':
      return treeOf(num(v));
    case 'number': // a decimal; whole numbers are BigInt
      return numberTree(decimal(v));
    case 'string':
      return ['word', v];
    default:
  }
  if (Array.isArray(v)) return ['group', '[', ']', ...v.map(tree)];
  if (v instanceof SetOf) return ['group', '{', '}', ...v.items.map(member)];
  if (v instanceof Rel) return ['rel', v.op, tree(v.left), tree(v.right)];
  if (v instanceof al.Solutions) return v.tree();
  throw new MathSyntaxError("That value can't be written as math.");
}

const isTool = (t) => t[0] === 'call' && Object.hasOwn(RUN, t[1]);

/** The value of a tree, with every tool in it worked out. */
function valueOf(t) {
  const [kind] = t;
  if (kind === 'group') {
    const items = t.slice(3).map(valueOf);
    return t[1] === '{' ? SetOf.of(items) : items;
  }
  if (kind === 'rel') {
    if (t[1].includes(' ')) return t; // a chain such as 1 < x <= 3, for solve
    return new Rel(t[1], numberOf(t[2]), numberOf(t[3]));
  }
  if (kind === 'word' || lo.LOGIC.includes(kind)) return t;
  if (isTool(t)) {
    const v = call(t).value;
    return typeof v === 'bigint' || typeof v === 'number' ? fromTree(tree(v)) : v;
  }
  const size = barsOf(t);
  if (size) return size;
  if (['add', 'mul', 'neg', 'pow', 'div'].includes(kind)) {
    const kids = t.slice(1).map(valueOf);
    if (kids.some(isList)) return matrixSum(kind, kids);
  }
  return numberOf(t);
}

const hasList = (t) => t[0] === 'group' || (t[0] !== 'call' && t.some((x) => Array.isArray(x) && hasList(x)));

/** The length of a vector between bars, `|[3, 4]|`, or nothing for anything else. */
function barsOf(t) {
  if (t[0] !== 'call' || t[1] !== 'abs' || !hasList(t[2])) return null;
  const v = valueOf(t[2]);
  return isList(v) ? mx.norm(mx.vector(v)) : null;
}

/** The expression a tree stands for, with tools inside it worked out first. */
function numberOf(t) {
  const clean = (x) => {
    if (isTool(x)) return tree(call(x).value);
    const size = barsOf(x);
    return size ? ['value', size] : x.map((y) => (Array.isArray(y) ? clean(y) : y));
  };
  return fromTree(clean(t));
}

const isGrid = (v) => isList(v) && v.length > 0 && isList(v[0]);

/** Signs between matrices and vectors. */
function matrixSum(kind, kids) {
  if (kind === 'neg') return times(MINUS, kids[0]);
  if (kind === 'div') {
    if (isList(kids[1])) throw new MathShapeError("You can't divide by a matrix.", { hint: 'Multiply by its inverse: A*inv(B).' });
    return times(kids[0], power(expression(kids[1]), MINUS));
  }
  if (kind === 'pow') {
    if (!isGrid(kids[0]) || !isExpr(kids[1]) || !isInt(kids[1])) {
      throw new MathShapeError('Only a square matrix can have a power, and the power must be a whole number.');
    }
    return mx.matPow(mx.check(kids[0], true), small(kids[1]));
  }
  return kids.reduce(kind === 'add' ? plus : times);
}

function plus(a, b) {
  if (!isList(a) || !isList(b)) throw new MathShapeError("A number and a matrix can't be added.");
  return isGrid(a) && isGrid(b) ? mx.matAdd(mx.check(a), mx.check(b)) : mx.matAdd([mx.vector(a)], [mx.vector(b)])[0];
}

function times(a, b) {
  if (![a, b].every((v) => isExpr(v) || isList(v))) throw new MathSyntaxError('Only numbers, vectors and matrices can be multiplied.');
  if (isExpr(a) && isExpr(b)) return mul(a, b);
  if (isExpr(a) || isExpr(b)) {
    const [c, m] = isExpr(a) ? [a, b] : [b, a];
    return isGrid(m) ? mx.scale(c, mx.check(m)) : mx.scale(c, [mx.vector(m)])[0];
  }
  if (isGrid(a) && isGrid(b)) return mx.matMul(mx.check(a), mx.check(b));
  if (isGrid(a)) {
    return mx
      .matMul(
        mx.check(a),
        mx.vector(b).map((x) => [x]),
      )
      .map((r) => r[0]);
  }
  throw new MathShapeError('Use dot(a, b) or cross(a, b) to multiply two vectors.');
}

// --- checking arguments -----------------------------------------------------

function expression(v) {
  if (!isExpr(v)) throw new MathSyntaxError('This needs an expression.');
  return v;
}

/** A whole number as a BigInt. */
function int(v, what = 'a whole number') {
  if (!isExpr(v) || !isInt(v)) throw new MathDomainError(`This needs ${what}.`, { hint: 'Only whole numbers work here.' });
  return v.q.n;
}

/** A whole number as a Number: exact while it is small, and still too large when it is too large. */
const small = (v, what) => Number(int(v, what));

function float(v) {
  if (!isExpr(v) || letters(v).length) throw new MathDomainError('This needs a number.');
  return evalf(v);
}

function letter(v) {
  if (!isExpr(v) || v.kind !== 's') throw new MathSyntaxError('This needs a letter, such as x.');
  return v.name;
}

/** Values given one by one or as one list. */
function data(args) {
  const vs = args.length === 1 && isList(args[0]) ? args[0] : args;
  if (!vs.length || !vs.every(isExpr)) throw new MathShapeError('This needs a list of numbers, such as 2, 4, 9.');
  return vs;
}

function numbers(args) {
  const vs = data(args);
  if (vs.some((v) => letters(v).length)) throw new MathDomainError('This needs numbers, not letters.');
  return vs;
}

function setOf(v) {
  if (v instanceof SetOf) return v;
  if (isTree(v) && same(v, ['word', 'no solution'])) return new SetOf([]);
  throw new MathSyntaxError('This needs a set, such as {1, 2, 3}.');
}

const poly = (e) => {
  const x = al.pickLetter(expression(e));
  return [x, al.polyOf(e, x)];
};

// --- algebra ----------------------------------------------------------------

/** `simplify`, with the steps when a fraction gets shorter. */
function shorten(e) {
  if (!isExpr(e)) return e;
  const out = simplify(e);
  const [steps, note] = al.cancelSteps(e);
  if (steps.length && !same(steps.at(-1)[1], treeOf(out))) steps.push(['Write it as short as possible.', treeOf(out)]);
  return new Answer(out, { steps, note });
}

function polyDivide(a, b) {
  [a, b] = [expression(a), expression(b)];
  let x = 'x';
  if (letters(a).length) x = al.pickLetter(a);
  else if (letters(b).length) x = al.pickLetter(b);
  const [p, q] = [al.polyOf(a, x), al.polyOf(b, x)];
  if (!p || !q) throw new MathUnsolvedError('Both must be polynomials in the same letter, with plain numbers.');
  return new Answer(
    al.polyDiv(p, q).map((r) => al.polyExpr(r, x)),
    { steps: al.divisionSteps(p, q, x), note: 'The quotient, then the remainder.' },
  );
}

function coefficientsOf(e, v) {
  const x = v ? letter(v) : al.pickLetter(expression(e));
  const cs = al.coefficients(expression(e), x);
  if (cs) return cs;
  throw new MathDomainError(`This isn't a polynomial in ${x}.`, { hint: `In a polynomial, ${x} is never in a denominator, under a root or in an exponent.` });
}

function degreeOf(e, v = null) {
  const names = letters(expression(e));
  if (v || names.length < 2) {
    const cs = coefficientsOf(e, v);
    if (cs.length === 1 && isZero(cs[0])) throw new MathDomainError("Zero has no degree, because it has no term that isn't zero.");
    return num(cs.length - 1);
  }
  names.forEach((x) => coefficientsOf(e, sym(x)));
  const one = (f) => (f.kind === '^' && f.args[0].kind === 's' ? Number(f.args[1].q.n) : Number(f.kind === 's'));
  return num(Math.max(...writtenTerms(expand(e)).map((t) => (t.kind === '*' ? t.args : [t]).reduce((n, f) => n + one(f), 0))));
}

function quadraticOf(e, why) {
  const [x, p] = poly(e);
  if (!p || p.length !== 3) throw new MathUnsolvedError(`${why} needs a quadratic, such as x^2 + 6x + 5.`);
  return [x, p];
}

function vertex(e) {
  const [x, [c, b, a]] = quadraticOf(e, 'A vertex');
  const h = b.div(a.mul(new Q(2))).neg();
  const k = c.add(b.mul(h)).add(a.mul(h).mul(h));
  const eq = (name, v) => ['rel', '=', ['sym', name], treeOf(num(v))];
  return new Answer([num(h), num(k)], {
    steps: [
      [`The vertex is at ${x} = -b/(2a), here with a = ${say(num(a))} and b = ${say(num(b))}.`, eq(x, h)],
      [`Put ${say(num(h))} in for ${x}.`, eq('y', k)],
    ],
    note: `The parabola ${a.sign > 0 ? 'opens upward, so this is its lowest' : 'opens downward, so this is its highest'} point.`,
  });
}

function discriminant(e, v = null) {
  const x = v ? letter(v) : al.pickLetter(expression(e));
  const cs = al.coefficients(expression(e), x);
  if (!cs || cs.length !== 3) throw new MathUnsolvedError('A discriminant needs a quadratic, such as x^2 + 6x + 5.');
  const [c, b, a] = cs;
  const d = expand(sub(mul(b, b), mul(num(4), a, c)));
  const notes = {
    1: `It's positive, so there are two real values of ${x} that make the quadratic 0.`,
    0: `It's 0, so exactly one value of ${x} makes the quadratic 0.`,
    '-1': `It's negative, so no real value of ${x} makes the quadratic 0.`,
  };
  return new Answer(d, {
    steps: [[`The discriminant is b^2 - 4ac, here with a = ${say(a)}, b = ${say(b)} and c = ${say(c)}.`, null]],
    note: isNum(d) ? notes[d.q.cmp(new Q(0))] : '',
  });
}

/** Whether this is an equation in x and y, as for a circle or an ellipse. */
const isInTwo = (e) => e instanceof Rel && e.op === '=' && ['x', 'y'].every((n) => has(e.left, n) || has(e.right, n));

function conicTool(e, side = null, ratio = null) {
  if (!side) {
    const eq = e instanceof Rel ? e : new Rel('=', expression(e), ZERO);
    if (eq.op !== '=') throw new MathSyntaxError('This needs an equation, such as 4x^2 + 9y^2 = 36.');
    return explained(conic(eq.left, eq.right));
  }
  if (!(side instanceof Rel) || side.op !== '=') {
    throw new MathSyntaxError('The directrix is an equation, such as y = -1.', {
      hint: 'Write the focus, the directrix and the eccentricity, as in conic((0, 1), y = -1, 1).',
    });
  }
  return explained(fromFocus(e, [side.left, side.right], ratio ? expression(ratio) : ONE));
}

function completeSquare(e) {
  if (isInTwo(e)) return conicTool(e);
  if (e instanceof Rel && e.op === '=') {
    const s = al.completeAndSolve(e.left, e.right, al.pickLetter(sub(e.left, e.right)));
    return new Answer(s, { steps: s.steps });
  }
  if (isExpr(e) && letters(e).length === 2) return explained(pk.complete(e));
  const [x, p] = quadraticOf(e, 'Completing the square');
  const [c, b, a] = p;
  const h = b.div(a.mul(new Q(2)));
  const k = c.sub(a.mul(h).mul(h));
  return new Answer(add(mul(num(a), power(add(sym(x), num(h)), TWO)), num(k)), {
    steps: al.squareSteps(p, x),
    note: `The ${a.sign > 0 ? 'lowest' : 'highest'} value is ${k}, at ${x} = ${h.neg()}.`,
  });
}

function zerosTool(e, v = null) {
  const [left, right] = e instanceof Rel && e.op === '=' ? [e.left, e.right] : [expression(e), ZERO];
  const x = v ? letter(v) : null;
  const found = vec.solveComplex(left, right, x);
  if (found) return explained(found);
  const [s, note] = al.allZeros(left, right, x);
  return new Answer(s, { steps: s.steps, note });
}

/** The size of each `asin(1/3)` in the solutions. */
function inverses(s) {
  const all = [...s.exact, ...(s.ranges || []).flatMap((r) => r.slice(0, 2))].flatMap((e) => [...walk(e)]);
  const found = new Map(all.filter((f) => f.kind === 'f' && tr.INVERSE.includes(f.name) && !letters(f).length).map((f) => [f.key, f]));
  return [...found.values()].map((f) => `${toText(treeOf(f))} is about ${decimal(evalf(f), 5)}`).join(' and ') + (found.size ? '.' : '');
}

/** `0 <= x < 2pi` as the letter, both ends, and whether they count, or null. */
function endsOf(t) {
  if (!isTree(t) || t[0] !== 'rel' || t.length !== 5) return null;
  let [low, x, high] = t.slice(2).map((e) => numberOf(e));
  let ops = t[1].split(' ');
  if (ops.every((op) => op[0] === '>')) [low, high, ops] = [high, low, [ops[1].replace('>', '<'), ops[0].replace('>', '<')]];
  if (x.kind !== 's' || letters(low).length || letters(high).length || !ops.every((op) => op[0] === '<')) return null;
  const [a, b] = [evalf(low), evalf(high)];
  if (!(a < b) || a === -Infinity || b === Infinity) {
    throw new MathDomainError('A range needs two numbers, the smaller one first.', { hint: 'An example: 0 <= x < 2pi.' });
  }
  return [x.name, low, high, ops[0] === '<=', ops[1] === '<='];
}

function solveBetween(eq, more, [x, ...ends]) {
  if (!(eq instanceof Rel) || more) throw new MathSyntaxError('This needs an equation and a range, such as solve(sin(x) = 1/2, 0 <= x < 2pi).');
  let s;
  if (eq.op === '=') s = al.between(al.solve(eq.left, eq.right, x), ...ends);
  else {
    s = al.solveInequality(eq.left, eq.right, eq.op, x, ends);
    if (!tr.hasAngles(sub(eq.left, eq.right))) s = al.combine('and', [s, new al.Solutions(x, [ends])], x);
  }
  return new Answer(s, { steps: s.steps, note: inverses(s) });
}

function solveTool(first, ...rest) {
  const ends = rest.length ? endsOf(rest.at(-1)) : null;
  if (ends) return solveBetween(isExpr(first) ? new Rel('=', first, ZERO) : first, rest.length > 1, ends);
  if (isList(first) && first.every((r) => r instanceof Rel)) return system(first, rest.map(letter));
  if (rest[0] instanceof Rel) {
    const isRel = (v) => v instanceof Rel;
    return system([first, ...rest.filter(isRel)], rest.filter((v) => !isRel(v)).map(letter));
  }
  if (isTree(first) && isCompound(first)) return compound(first, rest.length === 1 ? letter(rest[0]) : null);
  if (rest.length > 1) throw new MathSyntaxError('solve takes an equation and the letter to solve for.');
  const x = rest.length ? letter(rest[0]) : null;
  const eq = isExpr(first) ? new Rel('=', first, ZERO) : first;
  if (!(eq instanceof Rel)) throw new MathSyntaxError('This needs an equation, such as 2x + 3 = 11.');
  const found = eq.op === '=' && vec.solveComplex(eq.left, eq.right, x);
  if (found) return explained(found);
  const s = eq.op === '=' ? al.solve(eq.left, eq.right, x) : al.solveInequality(eq.left, eq.right, eq.op, x);
  const under = s.exact.some((v) => [...walk(v)].some((t) => t.kind === '^' && isNum(t.args[1]) && t.args[1].q.d % 2n === 0n && has(t.args[0], 'n')));
  let note = s.periodic && (s.exact.length || s.ranges?.length) ? `n is any whole number${under ? ' with no negative number under a root' : ''}.` : '';
  if (s.periodic || inverses(s)) note = [note, inverses(s)].filter(Boolean).join(' ');
  else if (s.ranges?.length) {
    const isLog = (k) => k.kind === 'f' && (k.name === 'ln' || k.name === 'log');
    const ends = new Map(s.ranges.flatMap((r) => r.slice(0, 2)).map((e) => [e.key, e]));
    const shown = [...ends.values()].filter((e) => !letters(e).length && [...walk(e)].some(isLog));
    note = shown.map((e) => `${toText(treeOf(e))} is about ${decimal(evalf(e), 5)}`).join(' and ') + (shown.length ? '.' : '');
  }
  return new Answer(s, { steps: s.steps, note });
}

function scientific(v, digits = null) {
  const n = digits === null ? 15 : small(digits);
  if (n < 1 || n > 15) throw new MathLimitError('A decimal has from 1 to 15 figures here.');
  const e = expression(v);
  const x = float(e);
  if (x === 0) throw new MathDomainError("Zero has no first figure, so it can't be written this way.");
  let text = decimal(Math.abs(x), n);
  if (digits === null && !(isNum(e) && Q.parse(text).cmp(e.q.abs()) === 0)) text = decimal(Math.abs(x));
  const [head, tail = '0'] = text.split('e');
  const [whole, rest = ''] = head.split('.');
  const all = (whole + rest).replace(/^0+/, '');
  const exp = Number(tail) + (whole === '0' ? all.length - rest.length - 1 : whole.length - 1);
  const figures = all.replace(/0+$/, '');
  const front = ['num', figures[0] + (figures.length > 1 ? `.${figures.slice(1)}` : '')];
  const t = ['mul', front, ['pow', ['num', '10'], numberTree(String(exp))]];
  const k = Math.abs(exp);
  const up = exp > 0;
  const steps = [
    [`Move the decimal point ${k} place${k === 1 ? '' : 's'} to the ${up ? 'left' : 'right'}, so that one figure other than 0 stands in front of it.`, front],
    [`That made the number ${up ? 'smaller' : 'larger'}, so multiply by a ${up ? '' : 'negative '}power of ten to make up for it.`, t],
  ];
  return new Answer(x < 0 ? ['neg', t] : t, { steps: exp ? steps : [] });
}

/** Equations and inequalities joined with `and` or `or`, or in a chain such as 1 < x <= 3. */
const isCompound = ([kind, ...rest]) => kind === 'rel' || ((kind === 'and' || kind === 'or') && rest.every((x) => isTree(x) && isCompound(x)));

/** The parts of a chain or of a compound statement. */
const links = (t) => (t[0] === 'rel' ? t[1].split(' ').map((op, i) => ['rel', op, t[i + 2], t[i + 3]]) : t.slice(1));

const unknowns = (t) => (t[0] === 'rel' ? t.slice(2).flatMap((x) => letters(numberOf(x))) : t.slice(1).flatMap(unknowns));

function compound(t, wanted) {
  const names = [...new Set(unknowns(t))];
  if (!names.length) return new Answer(isTrue(t));
  if (names.length > 1) throw new MathUnsolvedError('Parts that belong together can only have one letter here.');
  const s = solveParts(t, wanted || names[0]);
  return new Answer(s, { steps: s.steps });
}

function isTrue(t) {
  const parts = links(t);
  if (t[0] === 'rel' && parts.length === 1) return compared(valueOf(t));
  const found = parts.map(isTrue);
  return t[0] === 'or' ? found.includes(true) : !found.includes(false);
}

/** The solutions of an equation or inequality in a tree, or null when it isn't one. */
export function solutionsOf(t) {
  if (!isCompound(t)) return null;
  const names = [...new Set(unknowns(t))].sort();
  return names.length === 1 || (t[0] === 'rel' && names.join() === 'x,y') ? solveParts(t, names.at(-1)) : null;
}

function solveParts(t, x) {
  const parts = links(t);
  if (t[0] === 'rel' && parts.length === 1) {
    const rel = valueOf(t);
    return rel.op === '=' ? al.solve(rel.left, rel.right, x) : al.solveInequality(rel.left, rel.right, rel.op, x);
  }
  const kind = t[0] === 'or' ? 'or' : 'and';
  const found = parts.map((p) => solveParts(p, x));
  const out = al.combine(kind, found, x);
  let steps = t[0] === 'rel' && parts.length === 2 ? al.chainSteps(...t.slice(2).map(numberOf), t[1].split(' '), x) : null;
  if (!steps) {
    steps = [];
    found.forEach((s, i) => {
      if (s.steps.length) steps.push(['Solve this part on its own:', parts[i]], ...s.steps);
      const last = s.steps.length ? s.steps.at(-1)[1] : parts[i];
      if (!last || !same(s.tree(), last)) steps.push(['This part gives:', s.tree()]);
    });
    const text = {
      and: 'Both parts have to be true, so keep only what they share.',
      or: 'One true part is enough, so keep everything that solves either of them.',
    };
    steps.push([text[kind], null]);
  }
  out.steps = steps;
  return out;
}

function system(rels, names) {
  if (!rels.length || !rels.every((r) => r instanceof Rel && r.op === '=')) {
    throw new MathSyntaxError('A system needs equations, such as x + y = 5, x - y = 1.');
  }
  const [found, steps, free] = al.solveSystem(
    rels.map((r) => [r.left, r.right]),
    names.length ? names : null,
  );
  if (!found.length) return new Answer(['word', 'no solution'], { steps });
  const lines = found.map((s) =>
    Object.keys(s)
      .sort()
      .map((n) => ['rel', '=', ['sym', n], treeOf(simplify(s[n]))]),
  );
  if (!lines[0].length) return new Answer(['word', 'all real numbers'], { steps });
  const sets = lines.map((s) => (s.length === 1 ? s[0] : ['seq', ...s]));
  const note = free.length ? `There are endlessly many solutions: ${free.join(' and ')} can be any number.` : '';
  return new Answer(sets.length === 1 ? sets[0] : ['or', ...sets], { steps, note });
}

/** Both sides of every equation. */
function sidesOf(given) {
  const rels = given.length === 1 && Array.isArray(given[0]) ? given[0] : given;
  if (!rels.length || !rels.every((r) => r instanceof Rel && r.op === '=')) throw new MathSyntaxError('This needs equations.', { hint: sy.HOW_SYSTEM });
  return rels.map((r) => [r.left, r.right]);
}

const invert = (m) => explained(sy.inverse(mx.check(m, true)));

function undoFunction(e) {
  if (Array.isArray(e)) return invert(e);
  if (e instanceof SetOf) return new Answer(SetOf.of(pairsOf(e).map(([a, b]) => [b, a])), { note: 'Every pair is turned around.' });
  const x = al.pickLetter(expression(e));
  const s = al.solve(e, sym('y'), x);
  if (!s.exact.length) throw new MathUnsolvedError("SparkQuill can't undo this function.");
  const out = s.exact.map((v) => simplify(subs(v, { y: sym(x) })));
  if (out.length > 1) return new Answer(out, { steps: s.steps, note: 'It is not one-to-one, so each part has its own inverse.' });
  return new Answer(out[0], { steps: s.steps, note: inverseNote(e, x) });
}

/** The inverse of an even root only takes what the root can give. */
function inverseNote(e, x) {
  const parts = termsOf(e).filter((t) => has(t, x));
  if (letters(e).join() !== x || parts.length !== 1) return '';
  const factors = parts[0].kind === '*' ? parts[0].args : [parts[0]];
  const fs = factors.filter((f) => has(f, x));
  const front = mul(...factors.filter((f) => !has(f, x)));
  const isRoot = fs.length === 1 && fs[0].kind === '^' && isNum(fs[0].args[1]) && fs[0].args[1].q.d % 2n === 0n && fs[0].args[1].q.n > 0n;
  if (!isRoot || !isNum(front)) return '';
  const up = front.q.n > 0n;
  const end = say(simplify(sub(e, parts[0])));
  return `Only for ${x} ${up ? '>=' : '<='} ${end}: the function never gives anything ${up ? 'less' : 'more'}.`;
}

const ZERO_TREE = ['num', '0'];
const HAS_NO_GAPS = new Set('abs cbrt root exp sin cos atan sinh tanh cosh asinh floor ceil sign'.split(' '));

/** What has to be true so that every part of a tree has a value: [words, relation]. */
function needsOf(t, out = []) {
  const [kind, a, b] = t;
  t.slice(1)
    .filter(Array.isArray)
    .forEach((x) => needsOf(x, out));
  if (kind === 'div') out.push(["You can't divide by 0.", ['rel', '!=', b, ZERO_TREE]]);
  else if (kind === 'pow') {
    const p = numberOf(b);
    if (letters(p).length) {
      if (letters(numberOf(a)).length) out.push(['With a letter in the exponent, what is raised has to be above 0.', ['rel', '>', a, ZERO_TREE]]);
    } else if (isNum(p)) {
      const below = p.q.n < 0n;
      if (p.q.d % 2n === 0n) {
        out.push([`An even root needs a number that isn't negative${below ? ", and you can't divide by 0." : '.'}`, ['rel', below ? '>' : '>=', a, ZERO_TREE]]);
      } else if (below) out.push(["You can't divide by 0.", ['rel', '!=', a, ZERO_TREE]]);
    }
  } else if (kind === 'call') {
    const n = a === 'root' ? numberOf(t[3]) : null;
    if (a === 'sqrt' || (n && isInt(n) && int(n) % 2n === 0n)) out.push(["An even root needs a number that isn't negative.", ['rel', '>=', b, ZERO_TREE]]);
    else if (a === 'ln' || a === 'log') out.push(['A logarithm needs a number above 0.', ['rel', '>', b, ZERO_TREE]]);
    else if (a === 'asin' || a === 'acos') out.push([`${a} needs a number from -1 to 1.`, ['rel', '<= <=', ['neg', ['num', '1']], b, ['num', '1']]]);
    else if (!HAS_NO_GAPS.has(a)) throw new MathUnsolvedError(`SparkQuill can't find the domain of ${a}.`, { hint: 'Draw it to see where it has a value.' });
  }
  return out;
}

const lettersIn = (t) => (t[0] === 'sym' ? [t[1]] : t.filter(Array.isArray).flatMap(lettersIn));

/** The domain, from what was typed: a fraction that cancels still has no value where its denominator is 0. */
function domainOf(typed) {
  const t = isTool(typed) ? tree(call(typed).value) : typed;
  const e = numberOf(t);
  const names = [...new Set(lettersIn(t))].sort();
  const x = letters(e).length ? al.pickLetter(e) : (names[0] ?? 'x');
  if (names.length > 1) throw new MathUnsolvedError('A domain is found for one letter.');
  const [steps, found, seen] = [[], [], new Set()];
  for (const [words, rel] of needsOf(t)) {
    if (seen.has(toText(rel))) continue;
    seen.add(toText(rel));
    if (!unknowns(rel).length) {
      if (isTrue(rel)) continue;
      return new Answer(['word', 'no solution'], { steps: [[words, rel]], note: 'It has no value for any number.' });
    }
    const s = solveParts(rel, x);
    steps.push([words, rel]);
    if (toText(s.tree()) !== toText(rel)) steps.push(['This gives:', withoutPoints(s)]);
    found.push(s);
  }
  if (!found.length) return new Answer(['word', 'all real numbers'], { note: 'Every number can be put in.' });
  const out = found.length > 1 ? al.combine('and', found, x) : found[0];
  if (found.length > 1) steps.push(['All of that has to be true at once.', withoutPoints(out)]);
  return new Answer(withoutPoints(out), { steps });
}

/** All numbers but a few are shown as `x != 2 and x != 5`. */
function withoutPoints(s) {
  const gaps = s.gaps();
  if (!gaps.length) return s.tree();
  return gaps.length === 1 ? gaps[0] : ['and', ...gaps];
}

const BIG_POWER = 40;

const notTwoPolys = () =>
  new MathUnsolvedError('Asymptotes are found for a fraction of two polynomials, a power such as 2^x, a logarithm, and tan, cot, sec or csc.', {
    hint: 'An example: asymptotes((2x + 1)/(x - 3)).',
  });

/** A tree as one polynomial over another. Nothing is canceled, so every place without a value is still there. */
function twoPolys(t, x) {
  const [kind] = t;
  const { polyMul, polyDiv, polyGcd } = al;
  const one = [new Q(1)];
  if (kind === 'num' || kind === 'sym') return [al.polyOf(numberOf(t), x), one];
  if (kind === 'neg') {
    const [top, low] = twoPolys(t[1], x);
    return [top.map((c) => c.neg()), low];
  }
  if (kind === 'group' && t.length === 4) return twoPolys(t[3], x);
  if (kind === 'add' || kind === 'mul' || kind === 'div') {
    let [top, low] = twoPolys(t[1], x);
    for (const part of t.slice(2)) {
      const [a, b] = twoPolys(part, x);
      if (kind === 'add') {
        const more = polyDiv(b, polyGcd(low, b))[0];
        const both = polyMul(low, more);
        const [up, down] = [polyMul(top, more), polyMul(a, polyDiv(both, b)[0])];
        const sum = Array.from({ length: Math.max(up.length, down.length) }, (_, k) => (up[k] ?? new Q(0)).add(down[k] ?? new Q(0)));
        top = al.polyOf(al.polyExpr(sum, x), x);
        low = both;
      } else if (kind === 'mul') [top, low] = [polyMul(top, a), polyMul(low, b)];
      else {
        if (a.every((c) => !c.sign)) throw new MathDomainError("You can't divide by 0.");
        const keep = b.length > 1 ? b : one; // where b is 0, the whole thing has no value
        [top, low] = [polyMul(polyMul(top, b), keep), polyMul(polyMul(low, a), keep)];
      }
    }
    return [top, low];
  }
  if (kind === 'pow') {
    const n = numberOf(t[2]);
    const k = isInt(n) ? int(n) : null;
    if (k !== null && absBig(k) <= BIG_POWER) {
      if (k < 0n) return twoPolys(['div', ['num', '1'], ['pow', t[1], ['num', String(-k)]]], x);
      const [top, low] = twoPolys(t[1], x);
      let [up, down] = [one, one];
      for (let i = 0n; i < k; i += 1n) [up, down] = [polyMul(up, top), polyMul(down, low)];
      return [up, down];
    }
  }
  throw notTwoPolys();
}

/** The one asymptote of `a * b^(mx + n) + c` and of `a * log(mx + n) + c`, or null. */
/** The names that belong to 1/sin and so on, and to a quotient of two functions of the same angle. */
const BELOW = { sin: 'csc', cos: 'sec', tan: 'cot' };
const QUOTIENTS = { 'sin/cos': 'tan', 'cos/sin': 'cot' };

/** One term as `size * name(speed*x + ahead)` with a positive speed, or null. */
function oneWave(t, x) {
  let inside = null;
  const [front, names, below] = [[], [], []];
  for (const f of t.kind === '*' ? t.args : [t]) {
    if (!has(f, x)) {
      front.push(f);
      continue;
    }
    const under = f.kind === '^' && f.args[1].key === '-1';
    const g = under ? f.args[0] : f;
    if (g.kind !== 'f' || !Object.hasOwn(BELOW, g.name) || (inside && g.args[0].key !== inside.key)) return null;
    [inside] = g.args;
    (under ? below : names).push(g.name);
  }
  if (!inside || names.length + below.length > 2) return null;
  let name = null;
  if (names.length === 1 && below.length === 1) name = QUOTIENTS[`${names[0]}/${below[0]}`] ?? null;
  else if (names.length + below.length === 1) name = names[0] ?? BELOW[below[0]];
  const line = al.coefficients(inside, x);
  if (!name || !line || line.length !== 2 || line.some((c) => letters(c).length) || has(inside, '#i')) return null;
  let size = mul(...front);
  let [ahead, speed] = line;
  if (evalf(speed) < 0) {
    [speed, ahead] = [neg(speed), neg(ahead)];
    if (name !== 'cos' && name !== 'sec') size = neg(size);
  }
  [size, speed, ahead] = [size, speed, ahead].map((v) => simplify(v));
  const turn = name === 'tan' || name === 'cot' ? PI : mul(TWO, PI);
  // start is where the inside of the brackets is 0
  return { size, name, speed, ahead, period: simplify(div(turn, speed)), start: simplify(neg(div(ahead, speed))) };
}

/** The letter, the waves in a sum, and what is added to them. */
function wavesOf(typed, what) {
  const e = expand(expression(typed));
  const x = al.pickLetter(e);
  const hint = `An example: ${what}(3sin(2x) + 1).`;
  if (!has(e, x)) throw new MathDomainError('This needs a function that repeats, such as sin(x).', { hint });
  if (letters(e).length > 1) throw new MathUnsolvedError('This works for one letter, with numbers in all other places.', { hint });
  let terms = e.kind === '+' ? e.args : [e];
  const waves = () => terms.filter((t) => has(t, x)).map((t) => oneWave(t, x));
  let found = waves();
  if (found.includes(null)) {
    const joined = expand(tr.putTogether(e)[0]); // sin(x)^2 is a wave, too
    if (has(joined, x)) {
      terms = joined.kind === '+' ? joined.args : [joined];
      found = waves();
    }
  }
  if (found.includes(null)) throw new MathUnsolvedError('This works for sin, cos, tan, sec, csc and cot of a line such as 2x + 1.', { hint });
  return [x, found, simplify(add(...terms.filter((t) => !has(t, x))))];
}

function singleWave(e, what) {
  const [x, found, middle] = wavesOf(e, what);
  if (found.length < 2) return [x, found[0], middle];
  const [a, b] = sineAndCosine(found);
  if (isZero(a) && isZero(b)) throw new MathDomainError('The waves cancel each other out, so nothing goes up and down.');
  const [size, ahead] = tr.oneWave(a, b);
  const { speed } = found[0];
  const w = { size, name: 'sin', speed, ahead, period: simplify(div(mul(TWO, PI), speed)), start: simplify(neg(div(ahead, speed))) };
  return [x, w, middle];
}

/** What stands in front of the sine and of the cosine when waves with the same period are added. */
function sineAndCosine(found) {
  found.forEach(needsHeight);
  if (found.some((w) => w.speed.key !== found[0].speed.key)) {
    throw new MathUnsolvedError('Only waves with the same period make one wave together.', { hint: 'period finds out when their sum repeats.' });
  }
  const [sines, cosines] = [[], []];
  for (const w of found) {
    const [s, c] = ['sin', 'cos'].map((name) => mul(w.size, fn(name, w.ahead)));
    sines.push(w.name === 'sin' ? c : neg(s));
    cosines.push(w.name === 'sin' ? s : c);
  }
  return [sines, cosines].map((list) => simplify(add(...list)));
}

const isWave = (w) => w.name === 'sin' || w.name === 'cos';

function needsHeight(w) {
  if (isWave(w)) return;
  const hint = 'wave shows its period and its asymptotes.';
  throw new MathDomainError(`The graph of ${w.name} goes up and down without end, so it has no amplitude.`, { hint });
}

const sizeOf = (e) => (evalf(e) < 0 ? simplify(neg(e)) : e);

/** `3sin(2(x - 1)) + 4`: the number next to x in front of the brackets. */
function tidyWave(x, w, middle) {
  let inside = treeOf(sub(sym(x), w.start));
  if (w.speed.key !== '1') inside = ['mul', treeOf(w.speed), inside];
  let out = ['call', w.name, inside];
  if (sizeOf(w.size).key !== '1') out = ['mul', treeOf(sizeOf(w.size)), out];
  if (evalf(w.size) < 0) out = ['neg', out];
  if (isZero(middle)) return out;
  const rest = treeOf(middle);
  return ['add', out, ...(rest[0] === 'add' ? rest.slice(1) : [rest])];
}

function periodSteps(w) {
  const [whole, words] = w.name === 'tan' || w.name === 'cot' ? ['pi', 'Half a turn'] : ['2pi', 'A full turn'];
  const back = `${words}, ${whole}, brings ${w.name} back to the same values.`;
  return [[`${back} So divide ${whole} by the number in front of the letter, ${say(w.speed)}.`, treeOf(w.period)]];
}

/** The asymptotes of tan, cot, sec and csc. */
function uprightLines(x, w) {
  const n = sym(x === 'n' ? 'k' : 'n');
  const [side, edge] = w.name === 'tan' || w.name === 'sec' ? ['cosine', div(PI, TWO)] : ['sine', ZERO];
  const apart = simplify(div(PI, w.speed));
  const from = simplify(add(w.start, div(edge, w.speed)));
  const turns = simplify(div(from, apart));
  const first = simplify(sub(from, mul(num(isNum(turns) ? turns.q.floor() : Math.floor(evalf(turns))), apart)));
  const lines = al.equation(sym(x), add(first, mul(apart, n)));
  const where = al.equation(add(mul(w.speed, sym(x)), w.ahead), add(edge, mul(PI, n)));
  const steps = [
    [`${w.name} has no value where the ${side} is 0.`, where],
    [`Solve this for ${x}.`, lines],
  ];
  return new Answer(lines, { steps, note: `${n.key} is any whole number.` });
}

function waveOf(e) {
  const [x, w, middle] = singleWave(e, 'wave');
  const [steps, rows] = [[], []];
  if (w.speed.key !== '1' && !isZero(w.start)) steps.push(['Put the number next to the letter in front of the brackets.', tidyWave(x, w, middle)]);
  const high = sizeOf(w.size);
  if (isWave(w)) {
    steps.push([`The amplitude is the size of the number in front of ${w.name}.`, treeOf(high)]);
    rows.push(['amplitude', say(high)]);
  }
  steps.push(...periodSteps(w));
  rows.push(['period', say(w.period)]);
  if (isZero(w.start)) rows.push(['shift', 'none']);
  else {
    const side = evalf(w.start) > 0 ? 'right' : 'left';
    const start = al.equation(sym(x), w.start);
    steps.push([`Where are the brackets 0? That is where the wave starts, so it is moved to the ${side}.`, start]);
    rows.push(['shift', `${say(sizeOf(w.start))} to the ${side}`]);
  }
  if (isWave(w)) {
    const words = isZero(middle) ? 'Nothing is added at the end, so the midline is the x-axis.' : 'What is added at the end is the height of the midline.';
    steps.push([words, al.equation(sym('y'), middle)]);
    rows.push(['midline', `y = ${say(middle)}`], ['highest', say(simplify(add(middle, high)))], ['lowest', say(simplify(sub(middle, high)))]);
  } else rows.push(['asymptotes', toText(uprightLines(x, w).value)]);
  const note = evalf(w.size) < 0 ? `The minus in front turns the graph of ${w.name} upside down.` : '';
  return new Answer(tidyWave(x, w, middle), { steps, note, table: { head: ['what', 'value'], rows } });
}

function oneWaveOf(e) {
  const [x, found, middle] = wavesOf(e, 'onewave');
  const [a, b] = sineAndCosine(found);
  if (isZero(a) && isZero(b)) return new Answer(middle, { note: 'The waves cancel each other out.' });
  const [size, angle] = tr.oneWave(a, b);
  let out = ['call', 'sin', treeOf(add(mul(found[0].speed, sym(x)), angle))];
  if (size.key !== '1') out = ['mul', treeOf(size), out];
  if (!isZero(middle)) {
    const rest = treeOf(middle);
    out = ['add', out, ...(rest[0] === 'add' ? rest.slice(1) : [rest])];
  }
  const legs = ['add', ...[a, b].map((leg) => ['pow', treeOf(leg), ['num', '2']])];
  const steps = [
    [
      `The size comes from the theorem of Pythagoras, with ${say(a)} for the sine and ${say(b)} for the cosine.`,
      ['rel', '=', ['call', 'sqrt', legs], treeOf(size)],
    ],
    [`The angle leads to the point (${say(a)}, ${say(b)}).`, treeOf(angle)],
  ];
  const about = isInt(simplify(div(mul(num(180), angle), PI))) ? '' : 'about ';
  return new Answer(out, { steps, note: `In degrees, the angle is ${about}${inDegrees(angle)}.` });
}

function expandTrig(e) {
  const [out, steps] = tr.takeApart(expression(e));
  if (!steps.length) return new Answer(out, { note: 'There is no sum and no multiple of an angle to take apart.' });
  const double = [...walk(e)].some((f) => f.kind === 'f' && f.name === 'cos' && splitCoef(f.args[0])[0].is(2));
  return new Answer(out, { steps, note: double ? 'Because of sin(a)^2 + cos(a)^2 = 1, cos(2a) is also 2cos(a)^2 - 1 and 1 - 2sin(a)^2.' : '' });
}

function joinTrig(e) {
  const [out, steps] = tr.putTogether(expression(e));
  return new Answer(out, { steps, note: steps.length ? '' : 'There is no product of sines and cosines to put together.' });
}

function verify(rel) {
  if (!(rel instanceof Rel) || rel.op !== '=') throw new MathSyntaxError('This needs an equation.', { hint: 'Write verify(sin(2x) = 2sin(x)cos(x)).' });
  const { left, right } = rel;
  if (has(left, '#i') || has(right, '#i')) throw new MathUnsolvedError('This works for real numbers.');
  const open = letters(left).length + letters(right).length > 0;
  const steps = tr.proof(left, right);
  if (steps) {
    const where = tr.mayBreak(left) || tr.mayBreak(right) ? 'wherever both sides have a value' : 'for every value';
    return new Answer(true, { steps, note: open ? `This is an identity: it is true ${where}.` : '' });
  }
  const found = tr.differentAt(left, right);
  if (!found) throw new MathUnsolvedError('SparkQuill found no proof, and no place where the two sides are different.');
  const [env, a, b] = found;
  const differ = al.equation(a, b, '!=');
  if (!open) return new Answer(false, { steps: [['The two sides have different values.', differ]] });
  const at = Object.entries(env)
    .map(([name, v]) => `${name} = ${say(v)}`)
    .join(' and ');
  return new Answer(false, {
    steps: [[`Try ${at}. The left side and the right side are not the same.`, differ]],
    note: 'One such place is enough: this is no identity. It can still be true for some values.',
  });
}

function amplitude(e) {
  const [, w] = singleWave(e, 'amplitude');
  needsHeight(w);
  const high = sizeOf(w.size);
  const steps = [[`The amplitude is the size of the number in front of ${w.name}.`, treeOf(high)]];
  return new Answer(high, { steps, note: 'It is the way from the midline up to the highest place.' });
}

function midline(e) {
  const [, w, middle] = singleWave(e, 'midline');
  needsHeight(w);
  return new Answer(al.equation(sym('y'), middle), { note: 'The wave goes equally far above this line and below it.' });
}

function periodOf(e) {
  const [, found] = wavesOf(e, 'period');
  if (found.length === 1) return new Answer(found[0].period, { steps: periodSteps(found[0]) });
  if (!found.every(isWave)) throw new MathUnsolvedError('In a sum, this works for sin and cos.', { hint: 'Ask for the period of each part.' });
  const groups = new Map(); // waves of the same speed make one wave together, unless they cancel out
  for (const w of found) {
    if (!groups.has(w.speed.key)) groups.set(w.speed.key, { speed: w.speed, across: 0, up: 0 });
    const group = groups.get(w.speed.key);
    const turned = evalf(w.ahead) + (w.name === 'cos' ? Math.PI / 2 : 0);
    group.across += evalf(w.size) * Math.cos(turned);
    group.up += evalf(w.size) * Math.sin(turned);
  }
  const each = [...groups.values()];
  if (each.some((g) => Math.hypot(g.across, g.up) < 1e-9)) {
    throw new MathUnsolvedError('Some of these waves cancel out.', { hint: 'Leave them away, and ask again.' });
  }
  const first = each[0].speed;
  const shares = each.map((g) => simplify(div(g.speed, first)));
  const periods = each.map((g) => simplify(div(mul(TWO, PI), g.speed)));
  const steps = each.length > 1 ? [['The periods of the parts are:', ['seq', ...periods.map(treeOf)]]] : [];
  if (!shares.every(isNum)) {
    return new Answer('none', { steps, note: 'No number of whole waves of one part fits the other, so the sum never repeats.' });
  }
  let [top, low] = [0n, 1n];
  for (const { q } of shares) [top, low] = [gcdBig(top * q.d, q.n * low), low * q.d];
  const period = simplify(div(mul(TWO, PI), mul(first, num(new Q(top, low)))));
  if (each.length > 1) steps.push(['The sum repeats after the shortest stretch into which whole waves of every part fit.', treeOf(period)]);
  return new Answer(period, { steps });
}

function curveLine(t, x) {
  let e;
  try {
    e = expand(fromTree(t));
  } catch (err) {
    if (err instanceof MathError) return null;
    throw err;
  }
  const bent = (e.kind === '+' ? e.args : [e]).filter((p) => has(p, x));
  if (bent.length !== 1) return null;
  const wave = oneWave(bent[0], x);
  if (wave && isWave(wave)) return new Answer('none', { note: 'The graph goes up and down for ever and never settles, so it has no asymptote.' });
  if (wave) return uprightLines(x, wave);
  const pieces = (bent[0].kind === '*' ? bent[0].args : bent).filter((f) => has(f, x));
  if (pieces.length !== 1) return null;
  const [f] = pieces;
  if (f.kind === '^' && !has(f.args[0], x)) {
    const p = al.polyOf(f.args[1], x);
    if (!p || p.length !== 2 || evalf(f.args[0]) <= 0) return null;
    const end = al.equation(sym('y'), simplify(sub(e, bent[0])));
    const to = evalf(f.args[0]) > 1 === p[1].sign > 0 ? 'left' : 'right';
    return new Answer(end, { steps: [[`Far out to the ${to}, the power gets close to 0. What is left is the asymptote.`, end]] });
  }
  if (f.kind === 'f' && (f.name === 'ln' || (f.name === 'log' && !has(f.args[1], x)))) {
    const p = al.polyOf(f.args[0], x);
    if (!p || p.length !== 2) return null;
    const edge = al.equation(sym(x), num(p[0].div(p[1]).neg()));
    const steps = [
      ['A logarithm needs a number above 0. Where is what is inside 0?', al.equation(f.args[0], ZERO)],
      ['Close to that place, the logarithm goes down without end, so there is a vertical asymptote.', edge],
    ];
    return new Answer(edge, { steps });
  }
  return null;
}

function logsTool(typed, change) {
  const e = expression(typed);
  if (![...walk(e)].some((k) => al.logParts(k))) {
    throw new MathUnsolvedError('There is no logarithm in this.', { hint: 'An example: splitlogs(ln(x^2/y)) or joinlogs(2ln(x) - ln(y)).' });
  }
  const [out, steps] = change(e);
  if (!steps.length) return new Answer(out, { note: 'There is nothing to change here.' });
  return new Answer(out, { steps, note: letters(out).length ? 'This is true wherever everything inside a logarithm is above 0.' : '' });
}

/** The lines a graph gets close to, and the holes in it. */
function asymptotes(typed) {
  let t = isTool(typed) ? tree(call(typed).value) : typed;
  let names = [...new Set(lettersIn(t))].sort();
  const isPair = t[0] === 'rel' && t[1] === '=' && names.join() === 'x,y';
  if (isPair && t[2][0] === 'sym' && t[2][1] === 'y' && !lettersIn(t[3]).includes('y')) {
    [t, names] = [t[3], ['x']];
  } else if (isPair) {
    const [, steps, note, table] = conic(fromTree(t[2]), fromTree(t[3]));
    const found = table?.rows.find(([part]) => part === 'asymptotes');
    return new Answer(['word', found ? found[1] : 'none'], { steps, note });
  }
  if (names.length > 1) throw new MathUnsolvedError('Asymptotes are found for one letter, or for a hyperbola in x and y.');
  const x = names[0] ?? 'x';
  const curve = curveLine(t, x);
  if (curve) return curve;
  const [top, low] = twoPolys(t, x);
  const shared = top.some((c) => c.sign) ? al.polyGcd(top, low) : al.primitive(low)[1];
  let [c, p] = al.primitive(al.polyDiv(top, shared)[0]);
  let [d, q] = al.primitive(al.polyDiv(low, shared)[0]);
  c = c.div(d);
  p = p.map((k) => k.mul(new Q(c.n)));
  q = q.map((k) => k.mul(new Q(c.d)));
  const below = al.polyExpr(q, x);
  const f = div(al.polyExpr(p, x), below);
  const y = sym('y');
  const [steps, lines, notes] = [[], [], []];
  if (shared.length > 1) {
    steps.push(["Factor above and below, and cancel what's the same.", al.equation(y, f)]);
    const zeros = al.solve(al.polyExpr(shared, x), ZERO, x);
    const holes = [
      ...zeros.exact.filter((e) => !isZero(expand(subs(below, { [x]: e })))).map((e) => ['group', '(', ')', treeOf(e), treeOf(simplify(subs(f, { [x]: e })))]),
      ...zeros.rounded
        .filter((v) => Math.abs(evalf(below, { [x]: v })) > 1e-7)
        .map((v) => ['group', '(', ')', numberTree(decimal(v)), numberTree(decimal(evalf(f, { [x]: v })))]),
    ];
    if (holes.length) notes.push(`The graph has ${holes.length === 1 ? 'a hole' : 'holes'} at ${holes.map(toText).join(' and ')}.`);
  }
  if (q.length > 1) {
    const found = al.solve(below, ZERO, x).tree();
    steps.push(['Where is the denominator 0?', al.equation(below, ZERO)]);
    if (found[0] === 'word') steps.push(['It never is, so there is no vertical asymptote.', null]);
    else {
      steps.push(["The numerator isn't 0 there, so there's a vertical asymptote in every such place.", found]);
      lines.push(...(found[0] === 'or' ? found.slice(1) : [found]));
    }
    const [whole] = al.polyDiv(p, q);
    const end = al.polyExpr(whole, x);
    let words = 'Divide the polynomials. Far out, the remainder over the denominator gets close to 0.';
    if (p.length < q.length) words = 'The denominator has the higher degree, so far out the fraction gets close to 0.';
    else if (p.length === q.length) words = 'The degrees are the same, so far out only the two leading coefficients count.';
    steps.push([words, al.equation(y, end)]);
    if (whole.length <= 2) lines.push(al.equation(y, end));
    else notes.push(`Far out, the graph gets close to the curve y = ${toText(treeOf(end))}, which is no line.`);
  }
  if (!lines.length) return new Answer('none', { steps, note: notes.join(' ') || 'This is a polynomial, and the graph of one has no asymptote.' });
  return new Answer(lines.length > 1 ? ['seq', ...lines] : lines[0], { steps, note: notes.join(' ') });
}

function parity(v) {
  const e = expression(v);
  const x = al.pickLetter(e);
  const turned = simplify(subs(e, { [x]: neg(sym(x)) }));
  const isSame = isZero(simplify(sub(turned, e)));
  const isOpposite = isZero(simplify(add(turned, e)));
  const steps = [[`Put -${x} in place of ${x} and simplify.`, treeOf(turned)]];
  if (isSame && isOpposite) return new Answer('even and odd', { steps, note: 'Only the function that is 0 everywhere is both.' });
  if (isSame) return new Answer('even', { steps, note: 'Nothing changed, so the graph is the same on both sides of the y-axis.' });
  if (isOpposite) {
    return new Answer('odd', { steps, note: 'Only the sign changed, so the graph looks the same after half a turn around the origin.' });
  }
  return new Answer('neither', { steps, note: `That is neither what you started with nor its opposite, ${say(simplify(neg(e)))}.` });
}

function averageRate(...values) {
  const [e, a, b] = values.map((v) => expression(v));
  if (sameValue(a, b)) throw new MathDomainError('The two places have to be different.', { hint: 'Between a place and itself, nothing changes.' });
  const x = al.pickLetter(e);
  const [low, high] = [a, b].map((at) => simplify(subs(e, { [x]: at })));
  const [up, along] = [simplify(sub(high, low)), simplify(sub(b, a))];
  return new Answer(simplify(div(up, along)), {
    steps: [
      ['Work out the value at both places.', ['seq', treeOf(low), treeOf(high)]],
      ['Divide the change of the value by the change of the letter.', ['div', treeOf(up), treeOf(along)]],
    ],
  });
}

function valueTable(e, low, high, step = ONE) {
  const x = al.pickLetter(expression(e));
  const [a, b, d] = [low, high, step].map(expression);
  const n = isZero(d) ? -1 : float(div(sub(b, a), d));
  if (!(n >= 0 && n <= 200)) throw new MathLimitError('A table can have at most 200 rows.');
  const rows = [];
  for (let k = 0; k <= Math.floor(n + 1e-9); k += 1) {
    const v = add(a, mul(num(k), d));
    let y = 'undefined';
    try {
      const at = simplify(subs(e, { [x]: v }));
      y = decimals(at) || String(at);
    } catch (err) {
      al.onlyThese(err, MathDomainError);
    }
    rows.push([String(v), y]);
  }
  return new Answer(e, { table: { head: [x, String(e)], rows } });
}

// --- geometry ---------------------------------------------------------------

const isInSpace = (...points) => points.every((p) => isList(p) && p.length === 3);

function distance(a, b) {
  if (b instanceof Rel && b.op === '=') return explained(sp.distance(a, b.left, b.right));
  mx.sameLength(mx.vector(a), mx.vector(b));
  const gaps = a.map((v, i) => sub(b[i], v));
  const squares = gaps.map((g) => ['pow', treeOf(simplify(g)), ['num', '2']]);
  const line = gaps.length > 1 ? ['call', 'sqrt', ['add', ...squares]] : treeOf(gaps[0]);
  return new Answer(simplify(power(add(...gaps.map((g) => mul(g, g))), HALF)), {
    steps: [['Subtract each pair of coordinates, square the differences, add them and take the root.', line]],
  });
}

function midpoint(a, b) {
  mx.sameLength(mx.vector(a), mx.vector(b));
  return a.map((v, i) => simplify(div(add(v, b[i]), TWO)));
}

function flat(...ps) {
  ps.forEach(mx.vector);
  if (ps.some((p) => p.length !== 2)) throw new MathShapeError('These points need two coordinates each.');
  return ps;
}

function slope(a, b) {
  flat(a, b);
  const [run1, rise] = [0, 1].map((k) => simplify(sub(b[k], a[k])));
  if (isZero(run1)) throw new MathDomainError('A vertical line has no slope.');
  return new Answer(simplify(div(rise, run1)), { steps: [['Divide the change in y by the change in x.', ['div', treeOf(rise), treeOf(run1)]]] });
}

function lineThrough(a, b) {
  if (isInSpace(a, b)) return explained(sp.line(a, b));
  flat(a, b);
  if (isZero(sub(a[0], b[0]))) {
    if (isZero(sub(a[1], b[1]))) throw new MathDomainError('Two different points are needed for a line.');
    return new Rel('=', sym('x'), a[0]);
  }
  const m = simplify(div(sub(b[1], a[1]), sub(b[0], a[0])));
  const c = simplify(sub(a[1], mul(m, a[0])));
  return new Answer(new Rel('=', sym('y'), add(expand(mul(m, sym('x'))), c)), {
    steps: [
      [`The slope is ${m}.`, null],
      [`The line crosses the y-axis at ${c}.`, null],
    ],
  });
}

const around = (ps) => ps.map((p, i) => [p, ps[(i + 1) % ps.length]]);

function polygonArea(...points) {
  if (points.length === 3 && isInSpace(...points)) return explained(sp.triangleArea(...points));
  const ps = flat(...(points.length === 1 && isGrid(points[0]) ? points[0] : points));
  if (ps.length < 3) throw new MathShapeError('An area needs at least three corners.');
  const twice = add(...around(ps).map(([p, q]) => sub(mul(p[0], q[1]), mul(q[0], p[1]))));
  return simplify(fn('abs', simplify(div(twice, TWO))));
}

function perimeter(...points) {
  const ps = flat(...points);
  return simplify(add(...around(ps).map(([p, q]) => distance(p, q).value)));
}

function leg(c, a) {
  const d = simplify(sub(power(expression(c), TWO), power(expression(a), TWO)));
  if (!letters(d).length && evalf(d) <= 0) throw new MathDomainError('The hypotenuse must be the longest side.');
  return simplify(power(d, HALF));
}

const explained = ([value, steps, note, table]) => new Answer(value, { steps, note, table });

function triangle(...parts) {
  if (!parts.some((p) => p instanceof Rel)) return explained(tri.fromSides(numbers(parts)));
  const given = parts.map((p) => {
    const name = p instanceof Rel && p.op === '=' && p.left.kind === 's' ? p.left.name : '';
    if (![...tri.SIDES, ...tri.ANGLES].includes(name)) {
      throw new MathSyntaxError('The parts of a triangle are the sides a, b, c and the angles A, B, C.', { hint: tri.HOW });
    }
    return [name, p.right];
  });
  return explained(tri.fromParts(given));
}

function eliminate(...given) {
  const right = (name) => given.find((p) => p instanceof Rel && p.op === '=' && p.left.key === name)?.right;
  if (given.length !== 2 || !right('x') || !right('y')) {
    throw new MathSyntaxError('This needs one equation for x and one for y.', { hint: sp.HOW_CLOCK });
  }
  return explained(sp.eliminate(right('x'), right('y')));
}

function planeOf(...given) {
  if (given.length > 1) return explained(sp.plane(...given));
  const [e] = given;
  if (!(e instanceof Rel) || e.op !== '=') throw new MathSyntaxError('This needs an equation or points.', { hint: sp.HOW_PLANE });
  return explained(sp.describe(e.left, e.right));
}

function sphereOf(e, radius = null) {
  if (radius) return explained(sp.sphereOf(e, expression(radius)));
  if (!(e instanceof Rel) || e.op !== '=') throw new MathSyntaxError('This needs an equation, or a center and a radius.', { hint: sp.HOW_SPHERE });
  return explained(sp.sphere(e.left, e.right));
}

function circleOf(...ps) {
  if (ps.length === 1 && ps[0] instanceof Rel) {
    const found = conicTool(ps[0]);
    if (found.table?.rows[1][0] !== 'radius') throw new MathDomainError(`This is no circle. ${found.note}`);
    return found;
  }
  if (ps.length < 3) throw new MathSyntaxError('circle takes three points, or an equation such as x^2 + y^2 - 4x = 5.');
  flat(...ps);
  const [x, y, k] = ['a', 'b', 'c'].map(sym);
  const eqs = ps.map((v) => [add(mul(v[0], x), mul(v[1], y), k), neg(add(power(v[0], TWO), power(v[1], TWO)))]);
  const [found, , free] = al.solveSystem(eqs, ['a', 'b', 'c']);
  if (!found.length || free.length) throw new MathDomainError('Those three points are on one line, so no circle goes through them.');
  const [{ a, b, c }] = found;
  const [h, v] = [a, b].map((w) => simplify(div(neg(w), TWO)));
  const r2 = simplify(sub(add(power(h, TWO), power(v, TWO)), c));
  return new Answer(new Rel('=', add(power(sub(sym('x'), h), TWO), power(sub(sym('y'), v), TWO)), r2), {
    note: `The center is (${h}, ${v}) and the radius is ${simplify(power(r2, HALF))}.`,
  });
}

function polygon(n) {
  const k = int(n);
  if (k < 3n || k > 10n ** 6n) throw new MathDomainError('A polygon has 3 or more sides.');
  const total = 180n * (k - 2n);
  return new Answer(num(total), {
    steps: [['Each corner added after a triangle adds another 180 degrees.', null]],
    note: `That is the sum of the angles in degrees. In a regular one, each is ${num(total, k)} degrees.`,
  });
}

// --- complex numbers --------------------------------------------------------

const parts = (z) => partsOf(expression(z)).map(simplify);

/** An angle, the same direction from 0 up to a full turn, its quarter (0 to 3), and whether it lies on an axis. */
function onCircle(e) {
  const a = simplify(expression(e));
  if (letters(a).length || has(a, '#i')) throw new MathDomainError('This needs an angle, such as 210° or 7pi/6.');
  const turns = simplify(div(a, mul(TWO, PI)));
  if (Math.abs(evalf(turns)) > 1_000_000) throw new MathLimitError('The angle is too large.');
  const whole = isNum(turns) ? Number(turns.q.floor()) : Math.floor(evalf(turns));
  const rest = simplify(sub(a, mul(num(2 * whole), PI)));
  const quarters = simplify(mul(num(4), sub(turns, num(whole))));
  return { a, rest, quarter: isNum(quarters) ? Number(quarters.q.floor()) : Math.floor(evalf(quarters)), axis: isInt(quarters) };
}

function inDegrees(a) {
  const size = simplify(div(mul(num(180), a), PI));
  return `${isInt(size) ? say(size) : decimal(evalf(size), 8)}°`;
}

function lessTurns({ a, rest }) {
  const turns = Number(simplify(div(sub(a, rest), mul(TWO, PI))).q.n);
  if (!turns) return [];
  const many = `${Math.abs(turns)} full turn${Math.abs(turns) > 1 ? 's' : ''}`;
  return [[`${turns > 0 ? 'Take away' : 'Add'} ${many}, which leads to the same place: ${inDegrees(a)} becomes ${inDegrees(rest)}.`, treeOf(rest)]];
}

const AXES = ['to the right', 'up', 'to the left', 'down'];
const ORDINALS = ['first', 'second', 'third', 'fourth'];

/** The angle between a direction and the x-axis, and the steps. */
function toTheAxis({ rest, quarter, axis }) {
  if (axis) return [mul(num(quarter % 2, 2), PI), []];
  if (!quarter) return [rest, [['It is in the first quadrant, so it is its own reference angle.', null]]];
  const [words, from] = [
    ['Take it from half a turn', () => sub(PI, rest)],
    ['Take half a turn away', () => sub(rest, PI)],
    ['Take it from a full turn', () => sub(mul(TWO, PI), rest)],
  ][quarter - 1];
  const size = simplify(from());
  return [size, [[`It is in the ${ORDINALS[quarter]} quadrant. ${words}: ${inDegrees(size)}.`, treeOf(size)]]];
}

function coterminal(e) {
  const at = onCircle(e);
  return new Answer(at.rest, { steps: lessTurns(at), note: `In degrees: ${inDegrees(at.rest)}.` });
}

function quadrant(e) {
  const at = onCircle(e);
  const steps = lessTurns(at);
  const q = at.quarter;
  if (at.axis) return new Answer('none', { steps, note: `The direction is straight ${AXES[q]}, on an axis between two quadrants.` });
  return new Answer(num(q + 1), { steps, note: `It is between ${90 * q}° and ${90 * q + 90}°.` });
}

function reference(e) {
  const at = onCircle(e);
  const [size, steps] = toTheAxis(at);
  return new Answer(size, { steps: [...lessTurns(at), ...steps], note: `In degrees: ${inDegrees(size)}. It is the angle to the x-axis.` });
}

function unitCircle(e) {
  const at = onCircle(e);
  const { rest, quarter, axis } = at;
  const [size, steps] = toTheAxis(at);
  const [x, y] = ['cos', 'sin'].map((name) => simplify(fn(name, rest)));
  const slopeThere = isZero(x) ? 'undefined' : say(simplify(fn('tan', rest)));
  if (!axis && quarter) {
    const signs = ['a negative x and a positive y', 'a negative x and a negative y', 'a positive x and a negative y'][quarter - 1];
    steps.push([`A point there has ${signs}. The sizes are those of the reference angle.`, null]);
  }
  const rows = [
    ['angle', `${inDegrees(rest)} = ${say(rest)}`],
    ['quadrant', axis ? 'none' : String(quarter + 1)],
    ['reference angle', `${inDegrees(size)} = ${say(size)}`],
    ['cos', say(x)],
    ['sin', say(y)],
    ['tan', slopeThere],
  ];
  return new Answer([x, y], {
    steps: [...lessTurns(at), ...steps],
    note: 'The point on the unit circle: the cosine across, the sine up.',
    table: { head: ['what', 'value'], rows },
  });
}

// --- calculus ---------------------------------------------------------------

function derivative(e, x, n = ONE) {
  expression(e);
  if (x && isExpr(x) && isInt(x)) [x, n] = [null, x];
  const name = x ? letter(x) : al.pickLetter(e);
  return explained(de.derivative(e, name, small(n)));
}

function implicitTool(e, at) {
  if (!isInTwo(e)) throw new MathSyntaxError('This needs an equation with x and y.', { hint: 'An example: implicit(x^2 + y^2 = 25).' });
  return explained(de.implicit(e.left, e.right, at ? spot(at) : null));
}

function spot(at) {
  const p = mx.vector(at);
  if (p.length !== 2) throw new MathShapeError('A point of a curve has two coordinates, such as (3, 4).');
  return p;
}

/** The tangent or, with `across`, the normal. */
function touching(e, at, across) {
  const [sides, steps] = isInTwo(e) ? de.curveLine(e.left, e.right, spot(at), across) : de.graphLine(expression(e), expression(at), across);
  return new Answer(new Rel('=', ...sides), { steps });
}

const withSides = ([sides, steps, note, table]) => new Answer(new Rel('=', ...sides), { steps, note, table });

function isEquation(e) {
  if (e instanceof Rel && e.op !== '=') throw new MathSyntaxError('This needs an equation or a function, not an inequality.');
  return e instanceof Rel;
}

function partialTool(e, names) {
  if (!isEquation(e)) return explained(sf.partial(expression(e), names));
  if (names.length > 1) throw new MathSyntaxError('For an equation, give one letter.');
  return explained(sf.partialOfEquation(e.left, e.right, names[0]));
}

/** A letter with its two borders, such as (x, 0, 2). */
function spanOf(v, count = 3) {
  if (!Array.isArray(v) || v.length !== count || !v.every(isExpr) || v[0].kind !== 's')
    throw new MathSyntaxError(
      count === 2
        ? "This needs a letter with its start, such as (x, 1). The letters e and i are taken, because they're numbers."
        : count === 3
          ? 'This needs a range: a letter, where it starts and where it ends, such as (x, 0, 2).'
          : 'This needs a range with a number of parts, such as (x, 0, 2, 4).',
    );
  return [v[0].name, ...v.slice(1)];
}

function gridOf(v) {
  const [x, a, b, n] = spanOf(v, 4);
  return [x, a, b, small(n)];
}

const isSpan = (v) => Array.isArray(v) && v.length === 3 && isExpr(v[0]) && v[0].kind === 's';

/** Work along a curve with a range, or along straight ways between points. */
function workTool(field, ...way) {
  if (way.length === 2 && isSpan(way[1])) return explained(fi.work(mx.vector(field), mx.vector(way[0]), spanOf(way[1])));
  return explained(
    fi.workOnLines(
      mx.vector(field),
      way.map((p) => mx.vector(p)),
    ),
  );
}

/** Something that takes a path with a range, or points. */
const pathOr = (first, more, alongIt, points) =>
  explained(more.length === 1 && isSpan(more[0]) ? alongIt(mx.vector(first), spanOf(more[0])) : points([first, ...more].map((p) => mx.vector(p))));

const fluxAcrossTool = (field, first, ...more) => {
  const f = mx.vector(field);
  return pathOr(
    first,
    more,
    (curve, r) => fl.fluxAcross(f, curve, r),
    (corners) => fl.fluxAcrossLines(f, corners),
  );
};
const enclosedTool = (first, ...more) => pathOr(first, more, fl.enclosed, fl.enclosedCorners);

/** A number with about 60 digits, or exactly. */
const fineValue = (v) => fine(expression(v));

function fewDigitsTool(t, digits, ...known) {
  const values = new Map();
  for (const k of known) {
    if (k[0] !== 'rel' || k[1] !== '=' || k[2][0] !== 'sym') {
      throw new MathSyntaxError('After the number of digits come the values of the letters.', { hint: 'Try fewdigits(x^2 - 2, 4, x = 1.41).' });
    }
    values.set(k[2][1], fineValue(valueOf(k[3])));
  }
  return explained(rd.fewDigits(t, small(valueOf(digits)), values));
}

const spansOf = (ranges) => ranges.map((r) => spanOf(r));
/** A tool for a field or a surface, and ranges. */
const overRanges =
  (work) =>
  (first, ...ranges) =>
    explained(work(mx.vector(first), spansOf(ranges)));
/** A tool for a field, a surface and two ranges. */
const throughSurface =
  (work) =>
  (field, surface, ...ranges) =>
    explained(work(mx.vector(field), mx.vector(surface), spansOf(ranges)));

/** A tool for a function and two or three ranges. */
const withSpans =
  (work) =>
  (e, ...ranges) =>
    explained(
      work(
        expression(e),
        ranges.map((r) => spanOf(r)),
      ),
    );

/** A letter and what it stands for, from `x = t^2`. */
function lagrangeTool(e, ...rules) {
  if (!rules.every(isEquation)) throw new MathSyntaxError('The rule is an equation, such as x + y = 10.');
  return explained(pk.lagrange(expression(e), rules.map((r) => [r.left, r.right]))); // prettier-ignore
}

function withinTool(e, ...region) {
  const [rule] = region;
  if (rule instanceof Rel) {
    if (region.length > 1 || !['<', '<=', '>', '>='].includes(rule.op)) {
      throw new MathSyntaxError('The region is one inequality, such as x^2 + y^2 <= 4, or its corners.');
    }
    const sides = [rule.left, rule.right];
    return explained(pk.withinRule(expression(e), ...(rule.op[0] === '<' ? sides : sides.reverse())));
  }
  if (region.length < 2) throw new MathSyntaxError('Give two opposite corners of a rectangle, or all the corners of the region.');
  return explained(pk.withinCorners(expression(e), region.map((p) => mx.vector(p)))); // prettier-ignore
}

function ruleOf(e) {
  if (!(e instanceof Rel) || e.op !== '=' || !isExpr(e.left) || e.left.kind !== 's') {
    throw new MathSyntaxError('This needs a rule for one letter, such as x = 1.');
  }
  return [e.left.name, expression(e.right)];
}

function integrateTool(e, x, a, b) {
  expression(e);
  if (!b && a) [x, a, b] = [null, x, a];
  const name = x ? letter(x) : al.pickLetter(e);
  if (!a) return explained(it.antiderivative(e, name));
  const [value, steps] = it.definite(e, name, expression(a), expression(b));
  return new Answer(value, { steps });
}

function usubTool(e, u, a, b) {
  if (!a !== !b) throw new MathSyntaxError('Give both limits or none.', { hint: 'An example: usub(2x*cos(x^2), x^2, 0, 2).' });
  return explained(it.substitution(expression(e), ...[u, a, b].map((v) => (v ? expression(v) : null))));
}

function byPartsTool(e, f, a, b) {
  if (!a !== !b) throw new MathSyntaxError('Give both limits or none.', { hint: 'An example: byparts(x*e^x, x, 0, 1).' });
  return explained(it.byParts(...[e, f, a, b].map((v) => (v ? expression(v) : null))));
}

/** A tool that takes one or two functions, and the ends. */
const measured =
  (tool) =>
  (...args) =>
    explained(tool(...args.map(expression)));

const inPieces = (tool) => (e, a, b, n) => explained(tool(expression(e), expression(a), expression(b), small(n, 'a whole number of pieces')));

function areaBetweenTool(f, g, a, b) {
  if (!a !== !b) throw new MathSyntaxError('Give both ends or none.', { hint: 'An example: areabetween(x + 2, x^2, -1, 2).' });
  return explained(it.areaBetween(...[f, g, a, b].map((v) => (v ? expression(v) : null))));
}

function limitTool(e, x, at, side) {
  expression(e);
  if (!at || (!side && !(isExpr(x) && x.kind === 's'))) [x, at, side] = [sym(al.pickLetter(e)), x, at];
  const [k, place, from] = [letter(x), expression(at), side ? sideOf(side, 'left', 'right') : 0];
  try {
    return explained(li.limit(e, k, place, from));
  } catch (err) {
    const found = err instanceof MathError && place.key === INF.key ? en.farOut(e, k) : null;
    if (!found) throw err;
    return explained(found);
  }
}

const SIDES = { left: -1, middle: 0, right: 1 };

/** `left` or -1, `right` or 1, and `middle` or 0. A word is read as a product of its letters. */
function sideOf(v, ...words) {
  const word = words.find((w) => isExpr(v) && [fromTree(parse(w)).key, num(SIDES[w]).key].includes(v.key));
  if (!word) throw new MathDomainError(`The side is ${words.slice(0, -1).join(', ')} or ${words.at(-1)}.`);
  return SIDES[word];
}

function extremesTool(e, a, b) {
  if (!a) return explained(sh.turningPoints(expression(e)));
  if (!b) throw new MathSyntaxError('A stretch needs two ends, such as extremes(x^3 - 3x, -3, 2).');
  return explained(sh.highestAndLowest(expression(e), expression(a), expression(b)));
}

function newtonTool(e, start, times) {
  const f = e instanceof Rel && e.op === '=' ? sub(e.left, e.right) : expression(e);
  return explained(sh.newton(f, expression(start), times ? small(times) : 6));
}

/** An equation with everything on one side. */
const asZero = (e) => (e instanceof Rel && e.op === '=' ? sub(e.left, e.right) : expression(e));

/** A tool for an equation, one or two starting places, and a number of steps. */
const guessing =
  (tool, starts) =>
  (e, ...rest) =>
    explained(tool(asZero(e), ...rest.slice(0, starts).map(expression), ...rest.slice(starts).map((n) => small(n))));

function fixedPointTool(e, start, ...times) {
  const isEquation = e instanceof Rel && e.op === '=';
  if (isEquation && e.left.kind !== 's') {
    throw new MathSyntaxError('On the left side, the letter has to stand alone.', { hint: 'An example: fixedpoint(x = cos(x), 1).' });
  }
  return explained(gu.fixedPoint(expression(isEquation ? e.right : e), expression(start), ...times.map((n) => small(n))));
}

/** Rules, a start for each letter, and some numbers at the end. The last one is the number of steps. */
const withStarts =
  (work, after) =>
  (rules, ...more) => {
    const [starts, rest] = [more.slice(0, -after).map((v) => spanOf(v, 2)), more.slice(-after)];
    return explained(work(isList(rules) ? mx.vector(rules) : [expression(rules)], starts, ...rest.slice(0, -1).map(expression), small(rest[rest.length - 1])));
  };

const pushed = (work) => (e, start, end, n) => {
  if (!Array.isArray(start) || start.length !== 3 || !start.every(isExpr) || start[0].kind !== 's') {
    throw new MathSyntaxError('This needs a letter with its place and its speed at the start, such as (x, 1, 0).');
  }
  return explained(work(expression(e), [start[0].name, ...start.slice(1)], expression(end), small(n)));
};

const atStep = (work) => (e, at, h) => explained(work(expression(e), expression(at), expression(h)));

const onPoints =
  (work) =>
  (...points) =>
    explained(work(points));

function bundle(v) {
  if (isList(v)) return v;
  throw new MathShapeError('This needs several equations in brackets.', {
    hint: 'An example: newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5)).',
  });
}

const rowByRow =
  (tool) =>
  (m, b, ...times) =>
    explained(tool(mx.check(m), mx.vector(b), ...times.map((n) => small(n))));

function lhopitalTool(e, x, at, side) {
  expression(e);
  if (!at || (!side && !(isExpr(x) && x.kind === 's'))) [x, at, side] = [sym(al.pickLetter(e)), x, at];
  return explained(sh.lhopital(e, letter(x), expression(at), side ? sideOf(side, 'left', 'right') : 0));
}

const SYMMETRY = { even: 'the same on both sides of the y-axis', odd: 'the same after half a turn around the origin' };

/** Everything about a curve that helps to draw it. A line that can't be worked out is left out. */
function sketch(v) {
  const e = expression(v);
  const x = al.pickLetter(e);
  const typed = treeOf(e);
  const spots = (kind) => () => {
    const found = sh.extremes(e, x).filter((f) => f[2] === kind);
    return found.map(([p, y]) => `(${say(p)}, ${say(y)})`).join(', ') || 'none';
  };
  const ranges = (make, word) => () => {
    const rows = make(e)[3]?.rows || [];
    return (
      rows
        .filter((r) => r[2] === word)
        .map((r) => r[0])
        .join(' or ') || 'nowhere'
    );
  };
  const turns = () => {
    const [value] = sh.bends(e);
    return isList(value) ? value.map((p) => `(${say(p)}, ${say(simplify(subs(e, { [x]: p })))})`).join(', ') : say(value);
  };
  const parts = {
    domain: () => say(domainOf(typed).value),
    symmetry: () => SYMMETRY[parity(e).value] || 'none',
    'where it is 0': () => toText(al.solve(e, ZERO, x).tree()),
    [`at ${x} = 0`]: () => say(simplify(subs(e, { [x]: ZERO }))),
    asymptotes: () => say(asymptotes(typed).value),
    'far to the left': () => say(ca.limit(e, x, al.NEG_INF)),
    'far to the right': () => say(ca.limit(e, x, INF)),
    climbs: ranges(sh.climbs, 'climbs'),
    falls: ranges(sh.climbs, 'falls'),
    hills: spots('maximum'),
    valleys: spots('minimum'),
    'bends upward': ranges(sh.bends, 'upward'),
    'bends downward': ranges(sh.bends, 'downward'),
    'inflection points': turns,
  };
  const rows = [];
  for (const [name, make] of Object.entries(parts)) {
    try {
      rows.push([name, make()]);
    } catch (err) {
      al.onlyThese(err, MathError);
    }
  }
  const d = simplify(ca.diff(e, x));
  const steps = [
    ['The derivative says where it climbs and falls.', treeOf(d)],
    ['The second derivative says which way it bends.', treeOf(simplify(ca.diff(d, x)))],
  ];
  return new Answer(e, { steps, table: { head: ['what', 'answer'], rows } });
}

function over(e, x, from, to, start, join) {
  const name = letter(x);
  expression(e);
  const [a, b] = [int(from), int(to)];
  if (b - a > 5000n) throw new MathLimitError('At most 5000 terms can be worked out.');
  let out = start;
  let batch = [];
  for (let k = a; k <= b; k += 1n) {
    batch.push(subs(e, { [name]: num(k) }));
    if (batch.length > 200) [out, batch] = [join(out, ...batch), []];
  }
  return simplify(join(out, ...batch));
}

const told = ([value, steps, note]) => new Answer(value, { steps, note });

/** A sum without an end: a geometric series, one with a known sum, or the reason why there is none. */
function endlessSum(e, k, a) {
  let found;
  try {
    return se.endlessSum(e, k, a);
  } catch (err) {
    if (!(err instanceof MathUnsolvedError)) throw err;
    found = en.knownSum(e, k, a);
  }
  if (found) return found;
  const names = letters(e);
  if (names.length === 1 && names[0] === k) {
    const [word, steps] = en.converges(e, k, a);
    if (word === 'diverges') throw new MathDomainError(`This series has no sum. ${steps.at(-1)[0]}`);
    throw new MathUnsolvedError('This series settles, but SparkQuill knows no exact sum for it.', {
      hint: `See what it gets close to with partialsums(${say(e)}, ${k}, ${a}, 50).`,
    });
  }
  throw new MathUnsolvedError('SparkQuill knows no exact sum for this series.', {
    hint: 'It knows geometric series, and those of e^x, sines, cosines, logarithms and arctangents.',
  });
}

function sumTool(e, x, from, to) {
  expression(e);
  const [name, a, b] = [letter(x), int(from), expression(to)];
  if (b.key === '#inf') return told(endlessSum(e, name, Number(a)));
  if (letters(b).length) return told(se.closedSum(e, name, Number(a), b));
  if (int(b) - a > 5000n) {
    try {
      return told(se.closedSum(e, name, Number(a), b));
    } catch (err) {
      if (!(err instanceof MathUnsolvedError)) throw err;
      throw new MathLimitError('At most 5000 terms can be worked out.');
    }
  }
  const total = over(e, x, from, b, ZERO, add);
  return new Answer(total, { steps: se.sumSteps(e, name, Number(a), Number(int(b))) });
}

function iterateTool(e, x, start, count) {
  const [names, first] = [x, start].map((v) => (isList(v) ? v : [v]));
  return se.iterate(expression(e), names.map(letter), first.map(expression), small(count));
}

function pascal(row) {
  const n = small(row);
  if (n < 0 || n > 60) throw new MathLimitError("A row of Pascal's triangle has a number from 0 to 60 here.");
  const numbers = Array.from({ length: n + 1 }, (_, k) => num(nt.combinations(BigInt(n), BigInt(k))));
  return new Answer(numbers, { note: 'The top row, with only a 1, is row 0.' });
}

function odeTool(e, start, end, steps) {
  expression(e);
  const [[x0, y0]] = flat(start);
  const n = steps ? small(steps) : 100;
  const pts = ca.ode(e, float(x0), float(y0), float(end), n);
  const every = (k) => Math.floor((2 * k * n + 10) / 20);
  const show = n > 10 ? Array.from({ length: 11 }, (_, k) => every(k)) : pts.map((_, k) => k);
  return new Answer(Number(decimal(pts.at(-1)[1], 8)), {
    note: "The value of y at the end, by Runge and Kutta's method.",
    table: { head: ['x', 'y'], rows: show.map((k) => pts[k].map((v) => decimal(v, 8))) },
  });
}

const gradient = (e, names) => mx.vector(names).map((x) => simplify(ca.diff(expression(e), letter(x))));

// --- matrices and vectors ---------------------------------------------------

/** Vectors one after the other, or in one more pair of brackets. */
const several = (vs) => (vs.length === 1 && isGrid(vs[0]) ? vs[0] : vs);

/** The value, unless it is zero. */
// --- statistics -------------------------------------------------------------

/** A tool for one list of numbers. */
const listed =
  (tool, check = numbers) =>
  (...vs) =>
    explained(tool(check(vs)));

/** A tool that picks values out of a list, or finds none. */
const picked =
  (tool) =>
  (...vs) => {
    const [found, ...rest] = tool(numbers(vs));
    return explained([found ? SetOf.of(found) : ['word', 'none'], ...rest]);
  };

const spread =
  (isSample, isRoot) =>
  (...vs) =>
    explained(da.spread(data(vs), isSample, isRoot));

function weightedMean(vs, ws) {
  [vs, ws] = [data([vs]), data([ws])];
  mx.sameLength(vs, ws);
  return explained(da.weighted(vs, ws));
}

function pairs(xs, ys) {
  const both = [numbers([xs]), numbers([ys])];
  mx.sameLength(...both);
  return both;
}

/** A tool for two lists that belong together. */
const paired = (tool) => (xs, ys) => explained(tool(...pairs(xs, ys)));

function regression(xs, ys) {
  const [[slope, start], steps, note, table] = cn.bestLine(...pairs(xs, ys));
  return new Answer(new Rel('=', sym('y'), add(mul(slope, sym('x')), start)), { steps, note, table });
}

/** A tool for a few probabilities. */
const chanceTool =
  (tool) =>
  (...ps) =>
    explained(tool(...ps.map((p) => expression(p))));

/** A tool for values and their chances. */
const expectedTool =
  (tool, ...more) =>
  (vs, ps) => {
    [vs, ps] = [data([vs]), data([ps])];
    mx.sameLength(vs, ps);
    return explained(tool(vs, ps, ...more));
  };

/** A whole number that is only used for counting. A very large one stays large. */
const whole = (v) => Number(int(v));

/** How sure an interval is, if nobody says so. */
const SURE = num(19, 20);
const LINE = num(1, 20);

/** One share against a claim, or two shares against each other. */
const shareTest = (hits, n, third, fourth) =>
  explained(fourth === undefined ? hy.oneShare(whole(hits), whole(n), expression(third)) : hy.twoShares(...[hits, n, third, fourth].map((v) => whole(v))));

function tTest(first, second, sd, n) {
  if (Array.isArray(first)) {
    if (sd !== undefined) throw new MathSyntaxError('For a list, only add what the mean should be, or a second list.');
    if (Array.isArray(second)) return explained(hy.twoLists(numbers([first]), numbers([second])));
    return explained(hy.fromList(numbers([first]), second === undefined ? ZERO : expression(second)));
  }
  if (sd === undefined || n === undefined) {
    throw new MathSyntaxError(
      'This needs the mean, what it should be, the standard deviation and how many values there are, such as ttest(52, 50, 6, 9), or a list.',
    );
  }
  return explained(hy.fromSample(expression(first), expression(second), expression(sd), whole(n)));
}

/** One mean against a claim, or two means against each other. */
function zTest(first, second, third, n, sd2, n2) {
  if (sd2 === undefined) return explained(hy.knownSpread(expression(first), expression(second), expression(third), whole(n)));
  if (n2 === undefined) {
    throw new MathSyntaxError(
      'For two groups, this needs the mean, the standard deviation and the number of values of both, such as ztest(83, 12, 40, 78, 10, 50).',
    );
  }
  return explained(hy.twoMeans(expression(first), expression(second), whole(third), expression(n), expression(sd2), whole(n2)));
}

/** A tool for hits in a sample, and how sure to be. */
const ofHits =
  (tool) =>
  (hits, n, level = SURE) =>
    explained(tool(whole(hits), whole(n), expression(level)));

function intervalOf(first, second, n, level = SURE) {
  if (Array.isArray(first)) {
    if (n !== undefined) throw new MathSyntaxError('For a list, only add how sure you want to be, such as tinterval([4, 6, 11], 0.95).');
    return explained(sa.fromList(numbers([first]), expression(second ?? SURE)));
  }
  if (second === undefined || n === undefined) {
    throw new MathSyntaxError('This needs the mean, the standard deviation and how many values there are, such as tinterval(52, 6, 9), or a list.');
  }
  return explained(sa.fromSample(expression(first), expression(second), whole(n), expression(level)));
}

/** A tool for a chance or a mean, and a number to count to. */
const firstTool = (tool) => (p, k) => explained(tool(expression(p), whole(k)));

// --- whole numbers ----------------------------------------------------------

function nextPrime(n) {
  let k = int(n) + 1n;
  if (k < 2n) k = 2n;
  while (!nt.isPrime(k)) k += 1n;
  return k;
}

function remainders(rests, mods) {
  const [a, b] = [rests, mods].map((v) => mx.vector(v).map((n) => int(n)));
  mx.sameLength(a, b);
  return explained(wh.clocks(a, b));
}

const wholeSet = (found) => new SetOf(found.map((v) => (Array.isArray(v) ? v.map((x) => num(x)) : num(v))));

/** A tool for whole numbers. The shape says how its value is written. */
const wholeTool =
  (work, shape = '') =>
  (...ns) => {
    const [found, ...more] = work(...ns.map((v) => int(v)));
    if (shape === 'list') return explained([found.map((v) => num(v)), ...more]);
    if (shape === 'grid') return explained([found.map((row) => row.map((v) => num(v))), ...more]);
    return explained([shape === 'set' && found[0] !== 'word' ? wholeSet(found) : found, ...more]);
  };

/** An exact number that isn't a root or the like, as a fraction. */
function exact(v) {
  const e = simplify(expression(v));
  if (!isNum(e)) throw new MathSyntaxError('This needs whole numbers or fractions.', { hint: 'Write 3/4 or 1 3/4.' });
  return e.q;
}

/** A tool for fractions. */
const partTool =
  (work) =>
  (...vs) =>
    explained(work(...vs.map(exact)));

/** A tool for fractions that takes 15 and 15% for the same thing. */
const percentTool = (work) => {
  const bare = (t) => {
    if (t[0] === 'div' && t[2][0] === 'pct') return ['div', t[1], t[2][1]]; // 3/8% is 3/8 of a percent here
    if (t[0] === 'neg') return ['neg', bare(t[1])];
    return t[0] === 'pct' ? t[1] : t;
  };
  return (...ts) => explained(work(...ts.map((t) => exact(numberOf(bare(t))))));
};

/** What a calculation comes to, with every step if its numbers are whole or fractions. */
function byHand(t, found, least = 2) {
  const whole = sg.oneStep(t) ?? co.inOrder(t);
  let [steps, note] = whole ? [whole, ''] : (pt.inParts(t) ?? [[], '']);
  if (steps.length < least && ['Add.', 'Subtract.', 'Multiply.', 'Divide.', 'Take the power.'].includes(steps[0]?.[0])) steps = [];
  return new Answer(found.value, { steps, note: found.note || note });
}

function byStepsTool(t) {
  const a = byHand(t, new Answer(simplify(numberOf(t))), 1);
  if (!a.steps.length) {
    throw new MathSyntaxError('This needs a calculation with whole numbers or fractions.', { hint: 'Try 20 - 2*(1 + 3)^2/4 or 3/4 + 5/6.' });
  }
  return a;
}

const folded =
  (work) =>
  (...vs) =>
    explained(work(data(vs).map((v) => int(v))));

function wholePairs(a, b, c) {
  const [found, ...more] = wh.pairs(int(a), int(b), int(c));
  return explained([found[0] === 'word' ? found : found.map(([start, go]) => add(num(start), mul(num(go), sym('k')))), ...more]);
}

function affineRule(a, b) {
  const [[back, rest], ...more] = lk.affine(int(a), int(b));
  return explained([add(mul(num(back), sym('x')), num(rest)), ...more]);
}

/** A point with two whole numbers. */
function wholePoint(v) {
  const point = mx.vector(v);
  if (point.length !== 2) throw new MathShapeError('This needs points with two numbers each.', { hint: 'Write (3, 6).' });
  return point.map((x) => int(x));
}

/** A tool for a curve y^2 = x^3 + a x + b modulo p: three numbers, some points, and maybe more numbers. */
const onCurve =
  (work, spots) =>
  (a, b, p, ...more) => {
    const [found, ...rest] = work(int(a), int(b), int(p), ...more.slice(0, spots).map(wholePoint), ...more.slice(spots).map((v) => int(v)));
    return explained([found[0] === 'word' ? found : found.map((v) => num(v)), ...rest]);
  };

function modulo(a, n) {
  const [x, y] = [expression(a), expression(n)];
  const left = fromTree(['call', 'mod', treeOf(x), treeOf(y)]);
  return isInt(x) && isInt(y) && int(n) > 0n ? explained([left, wh.rest(int(a), int(n))[1]]) : left;
}

function continued(x) {
  if (expression(x).kind !== 'n') throw new MathDomainError('This needs a fraction or a decimal.');
  const out = [];
  let [n, d] = [x.q.n, x.q.d];
  while (d && out.length < 60) {
    const k = floorDiv(n, d);
    out.push(num(k));
    [n, d] = [d, n - k * d];
  }
  return out;
}

// --- logic: a tree whose letters are true or false --------------------------

/** Whether a statement about numbers is true, with logic, equations and tools in it. */
function isSo(t) {
  const [kind, ...parts] = t;
  if (lo.LOGIC.includes(kind)) return lo.truth([kind, ...parts.map((x) => (isSo(x) ? lo.TRUE : lo.FALSE))], {});
  if (kind === 'rel') return isTrue(t);
  let v = valueOf(t);
  if (isTree(v) && (same(v, lo.TRUE) || same(v, lo.FALSE))) v = v[1] === 'true';
  if (typeof v !== 'boolean') throw new MathSyntaxError('This needs a statement that is true or false for each number, such as n^2 >= n.');
  return v;
}

let tries = 0;
const TOO_MANY = `At most ${lo.MAX_TRIES} values can be tried.`;

function check(t) {
  tries += 1;
  if (tries > lo.MAX_TRIES) throw new MathLimitError(TOO_MANY);
  return isSo(t);
}

/** Whether a statement is true for every value, or for one of them. */
function withEach(kind, t, by, ...where) {
  if (by[0] !== 'sym') throw new MathSyntaxError('This needs a letter, such as n.');
  let values;
  if (where.length === 1) values = setOf(valueOf(where[0])).items;
  else {
    const [a, b] = where.map((w) => int(valueOf(w)));
    if (b - a >= BigInt(lo.MAX_TRIES)) throw new MathLimitError(TOO_MANY);
    values = Array.from({ length: Math.max(0, Number(b - a) + 1) }, (_, k) => num(a + BigInt(k)));
  }
  if (!values.every(isExpr)) throw new MathSyntaxError('This needs numbers to try.');
  return explained(lo.each(kind, by[1], values, (v) => put(t, by, treeOf(v)), check));
}

// --- sets -------------------------------------------------------------------

/** The members of a set by their names. */
const members = (s) => new Map(setOf(s).items.map((v) => [nameOf(v), v]));
const without = (a, b) => [...a].filter(([k]) => !b.has(k));
const counted = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

function intersect(first, ...sets) {
  const others = sets.map(members);
  return SetOf.of([...members(first)].filter(([k]) => others.every((o) => o.has(k))).map(([, v]) => v));
}

const difference = (a, b) => SetOf.of(without(members(a), members(b)).map(([, v]) => v));

function complement(a, everything) {
  const [inside, all] = [members(a), members(everything)];
  const [outside] = without(inside, all);
  if (outside) throw new MathDomainError(`${outside[0]} is in the first set, but not in the one with everything.`);
  return SetOf.of(without(all, inside).map(([, v]) => v));
}

function subset(first, second) {
  const [a, b] = [members(first), members(second)];
  const [out] = without(a, b);
  if (out) return new Answer(false, { note: `${out[0]} is in the first set, but not in the second.` });
  return new Answer(true, { note: a.size === b.size ? "They're equal." : "It's a proper subset: the second set has more." });
}

function sameSet(first, second) {
  const [a, b] = [members(first), members(second)];
  const [[only] = [], [other] = []] = [without(a, b), without(b, a)];
  if (only) return new Answer(false, { note: `${only[0]} is only in the first set.` });
  if (other) return new Answer(false, { note: `${other[0]} is only in the second set.` });
  return new Answer(true, { note: "They have the same members. The order doesn't count." });
}

/** Which members are in which of the sets, and the sum that counts each of them once. */
function regions(...given) {
  const sets = given.map(members);
  const all = SetOf.of(sets.flatMap((s) => [...s.values()]));
  const choices = sets.length === 2 ? [[0], [1], [0, 1]] : [[0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]];
  const rows = choices.map((c) => {
    const inside = SetOf.of(all.items.filter((v) => sets.every((s, i) => s.has(nameOf(v)) === c.includes(i))));
    const names = c.map((i) => 'ABC'[i]);
    return [names.length === 1 ? `only ${names[0]}` : names.join(' and '), nameOf(inside), String(inside.items.length)];
  });
  const sizes = choices.map((c) => `${c.length % 2 ? '+' : '-'} ${intersect(...c.map((i) => given[i])).items.length}`);
  const words = `Add the sizes, take away what was counted twice${sets.length === 3 ? ", and add what's in all three" : ''}`;
  const n = all.items.length;
  return new Answer(all, {
    steps: [[`${words}: ${sizes.join(' ').slice(2)} = ${n}.`]],
    note: `It has ${counted(n, 'member')}.`,
    table: { head: ['where', 'members', 'size'], rows },
  });
}

function powerSet(a) {
  const { items } = setOf(a);
  if (items.length > 8) throw new MathLimitError('A power set is listed for at most 8 values.');
  const all = Array.from({ length: 2 ** items.length }, (_, k) => new SetOf(items.filter((__, i) => (k >> i) & 1)));
  return new Answer(SetOf.of(all), { note: `It has ${counted(all.length, 'set')} in it.` });
}

const MOST_PAIRS = 400;

/** Every way to pick k of the items one after the other. `next` says which items are left after one was taken. */
function pickings(items, k, next) {
  if (!k) return [[]];
  return items.flatMap((v, i) => pickings(next(items, i), k - 1, next).map((rest) => [v, ...rest]));
}

function listing(a, k, next, what, count) {
  const { items } = setOf(a);
  const many = k === undefined ? items.length : whole(k);
  if (many < 0) throw new MathDomainError('Counting needs whole numbers from 0 up.');
  if (many <= items.length && count(BigInt(items.length), BigInt(many)) > MOST_PAIRS) {
    throw new MathLimitError(`That is more than ${MOST_PAIRS} ${what}.`);
  }
  const found = many > items.length ? [] : pickings(items, many, next);
  return [found, { note: `It has ${counted(found.length, 'member')}.` }];
}

/** Every choice of k members, where the order doesn't count. */
function allChoices(a, k) {
  const [found, more] = listing(a, k, (items, i) => items.slice(i + 1), 'choices', nt.combinations);
  return new Answer(new SetOf(found.map((c) => new SetOf(c))), more);
}

/** Every order of the members, or of k of them. */
function allOrders(a, k) {
  if (setOf(a).items.length < 2 || (k !== undefined && whole(k) === 1)) throw new MathDomainError('An order needs at least two members.');
  const [found, more] = listing(a, k, (items, i) => items.filter((_, j) => j !== i), 'orders', nt.permutations);
  return new Answer(new SetOf(found), more);
}

/** A counting tool for whole numbers. */
const countedBy =
  (tool) =>
  (...ns) =>
    explained(tool(...ns.map(whole)));
const coinsOf = (v) => (v instanceof SetOf ? v.items : data([v])).map(whole);
const rowOf = (v) => (isExpr(v) ? [v] : data([v]));
const orNull = (v) => (v === undefined ? null : expression(v));
const TOO_MANY_PAIRS = `That is more than ${MOST_PAIRS} pairs.`;

function allPairs(a, b) {
  const [first, second] = [setOf(a).items, setOf(b).items];
  if (first.length * second.length > MOST_PAIRS) throw new MathLimitError(TOO_MANY_PAIRS);
  return new SetOf(first.flatMap((x) => second.map((y) => [x, y])));
}

// --- relations: sets of pairs -----------------------------------------------

function pairsOf(v) {
  const { items } = setOf(v);
  if (!items.every((p) => isList(p) && p.length === 2)) throw new MathSyntaxError('This needs a set of pairs, such as {(1, 2), (2, 3)}.');
  if (items.length > MOST_PAIRS) throw new MathLimitError(TOO_MANY_PAIRS);
  return items;
}

/** The pairs and the members by their names, and a way back from the names. */
function relation(v, everything) {
  const pairs = pairsOf(v);
  const items = everything ? setOf(everything).items : SetOf.of(pairs.flat()).items;
  const back = new Map([...items, ...pairs.flat()].map((x) => [nameOf(x), x]));
  return [pairs.map((p) => p.map(nameOf)), items.map(nameOf), (name) => back.get(name)];
}

const asPairs = (pairs, back) => new SetOf(pairs.map((p) => p.map(back)));

/** A tool that works with names: `show` makes its value from them again. */
const withNames = (work, show) => (pairs, everything) => {
  const [names, items, back] = relation(pairs, everything);
  const [found, ...rest] = work(names, items);
  return explained([show(found, back), ...rest]);
};

/** The dots of a network and its lines, from pairs, triples with a number, and dots without a line. */
function netOf(v, way = false) {
  if (!(v instanceof SetOf) || !v.items.length) {
    throw new MathSyntaxError('This needs a set of lines, such as {(a, b), (b, c)}.', {
      hint: 'Write (a, b, 7) for a line with a length, and a name without brackets for a dot without a line.',
    });
  }
  const ends = v.items.filter(isList);
  if (!ends.every((p) => p.length === 2 || p.length === 3)) throw new MathSyntaxError('A line is a pair such as (a, b), or a triple such as (a, b, 7).');
  const every = new Map([...ends.flatMap((p) => p.slice(0, 2)), ...v.items.filter((x) => !isList(x))].map((x) => [nameOf(x), x]));
  // The letter e is no number here.
  const dots = sortBy([...every.values()], (x) => (isExpr(x) && isNum(x) ? [0, evalf(x), ''] : [1, 0, nameOf(x)]));
  const spots = new Map(dots.map((x, i) => [nameOf(x), i]));
  const lines = new Map();
  for (const p of ends) {
    const [a, b] = p.slice(0, 2).map((x) => spots.get(nameOf(x)));
    const size = p.length === 3 ? Number(int(p[2], 'a whole number for each line')) : 1;
    if (a === b) throw new MathDomainError(`A line has to join two different dots, but both ends are ${nameOf(p[0])}.`);
    if (size < 0) throw new MathDomainError("The number of a line can't be negative.");
    if (size > 1e9) throw new MathLimitError('The number of a line can be a billion at most.');
    const line = way || a < b ? [a, b] : [b, a];
    const known = lines.get(String(line)) ?? [...line, size];
    if (known[2] !== size) throw new MathDomainError(`The line from ${nameOf(p[0])} to ${nameOf(p[1])} has two different numbers.`);
    lines.set(String(line), known);
  }
  return [dots, sortBy([...lines.values()], (line) => line)];
}

function dotOf(dots, x) {
  const spot = dots.findIndex((d) => nameOf(d) === nameOf(x));
  if (spot < 0) throw new MathDomainError(`${nameOf(x)} isn't a dot of this network.`);
  return spot;
}

/** What the places in the value of a network tool stand for. */
const SHAPES = {
  way: (found, dots) => found.map((i) => dots[i]),
  lines: (found, dots) => new SetOf(found.map((line) => line.map((i) => dots[i]))),
  sets: (found, dots) => new SetOf(found.map((part) => new SetOf(part.map((i) => dots[i])))),
  far: (found, dots) => new SetOf(found.map(([i, far]) => [dots[i], num(far)])),
  grid: (found) => found.map((row) => row.map((x) => num(x))),
};

const drawn =
  (work, shape = '') =>
  (v, ...more) => {
    const [dots, lines] = netOf(v);
    const [found, ...rest] = work(new ne.Net(dots.map(nameOf), lines), ...more);
    return explained([shape && found[0] !== 'word' ? SHAPES[shape](found, dots) : found, ...rest]);
  };

/** A tool that goes from one dot to another. */
const between =
  (work, shape = '') =>
  (v, start, end, ...more) => {
    const [dots] = netOf(v);
    return drawn(work, shape)(v, dotOf(dots, start), dotOf(dots, end), ...more.map(whole));
  };

const hops = (v, start, end) => (end === undefined ? drawn(ne.hops, 'far')(v, dotOf(netOf(v)[0], start)) : between(ne.hops, 'way')(v, start, end));

function maxflow(v, start, end) {
  const [dots, lines] = netOf(v, true);
  return explained(ne.maxflow(dots.map(nameOf), lines, dotOf(dots, start), dotOf(dots, end)));
}

function samenet(...both) {
  const nets = both.map((v) => netOf(v));
  const [found, ...rest] = ne.samenet(...nets.map(([dots, lines]) => new ne.Net(dots.map(nameOf), lines)));
  return explained([found[0] === 'word' ? found : new SetOf(found.map(([a, b]) => [nets[0][0][a], nets[1][0][b]])), ...rest]);
}

/** What two sets of pairs make after each other. The second one is done first. */
function chained(second, first) {
  const out = first.flatMap(([a, b]) => second.filter(([c]) => nameOf(b) === nameOf(c)).map(([, d]) => [a, d]));
  return new Answer(SetOf.of(out), { note: 'The second one is done first.' });
}

/** Every pair that makes a statement true. */
function relate(statement, x, y, first, second) {
  if (x[0] !== 'sym' || y[0] !== 'sym' || same(x, y)) throw new MathSyntaxError('This needs two letters, such as x and y.');
  const one = setOf(valueOf(first)).items;
  const two = second ? setOf(valueOf(second)).items : one;
  const all = one.length * two.length;
  if (all > MOST_PAIRS) throw new MathLimitError(TOO_MANY_PAIRS);
  const out = one.flatMap((a) => two.filter((b) => check(put(put(statement, x, tree(a)), y, tree(b)))).map((b) => [a, b]));
  return new Answer(new SetOf(out), { note: `${out.length} of ${all} pairs fit.` });
}

// --- groups -----------------------------------------------------------------

function permutation(v) {
  const p = mx.vector(v).map((n) => small(n));
  if ([...p].sort((a, b) => a - b).some((k, i) => k !== i + 1)) {
    throw new MathDomainError('A permutation lists every number from 1 up once, such as [2, 3, 1].');
  }
  return p;
}

function cycles(v) {
  const p = permutation(v);
  const seen = new Set();
  const found = [];
  for (let start = 1; start <= p.length; start += 1) {
    const c = [];
    for (let k = start; !seen.has(k); k = p[k - 1]) {
      seen.add(k);
      c.push(k);
    }
    if (c.length > 1) found.push(c);
  }
  const order = found.map((c) => BigInt(c.length)).reduce((a, b) => (a / gcdBig(a, b)) * b, 1n);
  const odd = found.reduce((n, c) => n + c.length - 1, 0) % 2;
  return new Answer(
    found.map((c) => c.map((k) => num(k))),
    { note: `The order is ${order}, and the permutation is ${odd ? 'odd' : 'even'}.` },
  );
}

function compose(a, b) {
  if (a instanceof SetOf || b instanceof SetOf) return chained(pairsOf(a), pairsOf(b));
  const [p, q] = [permutation(a), permutation(b)];
  mx.sameLength(p, q);
  return new Answer(
    q.map((k) => num(p[k - 1])),
    { note: 'The second one is done first.' },
  );
}

/** A tool for a mix-up, maybe with a whole number after it. Lists of numbers are written as lists again. */
const mixed =
  (work) =>
  (p, ...more) => {
    const [found, ...rest] = work(permutation(p), ...more.map((n) => int(n)));
    const isList = Array.isArray(found) && found[0] !== 'word';
    return explained([isList ? found.map((v) => (Array.isArray(v) ? v.map((x) => num(x)) : num(v))) : found, ...rest]);
  };

const wholes = (v) => mx.vector(v).map((x) => int(x));

function mixup(...loops) {
  const [found, ...rest] = gr.mixup(loops.map((c) => wholes(c).map(Number)));
  return explained([found.map((v) => num(v)), ...rest]);
}

/** The names of the members of a set, what a rule makes of two of them, and the values behind the names. */
function withRule(rule, x, y, members) {
  if (x[0] !== 'sym' || y[0] !== 'sym' || same(x, y)) throw new MathSyntaxError('This needs two letters, such as a and b.');
  const { items } = setOf(valueOf(members));
  const back = new Map(items.map((v) => [nameOf(v), v]));
  const work = (i, j) => {
    let v = valueOf(put(put(rule, x, tree(items[i])), y, tree(items[j])));
    if (isExpr(v)) v = simplify(v);
    const name = nameOf(v);
    if (!back.has(name)) back.set(name, v);
    return name;
  };
  return [items.map(nameOf), work, back];
}

function opTable(...given) {
  const [names, work, back] = withRule(...given);
  const [steps, note, table] = gr.opTable(names, work);
  return explained([table.rows.map((row) => row.slice(1).map((v) => back.get(v))), steps, note, table]);
}

const isGroup = (...given) => explained(gr.isGroup(...withRule(...given).slice(0, 2)));

const GROUP_NAME = /^([ZUDSAQ])_(\d{1,4})$/;

function groupParts(t) {
  if (t[0] === 'mul') return t.slice(1).flatMap(groupParts);
  if (t[0] === 'pow') {
    const k = Number(int(valueOf(t[2])));
    if (k < 1 || k > 6) throw new MathLimitError('From 1 to 6 groups of the same kind can stand side by side here.');
    const parts = groupParts(t[1]);
    return Array.from({ length: k }, () => parts).flat();
  }
  const m = t[0] === 'sym' && GROUP_NAME.exec(t[1]);
  if (!m) {
    throw new MathSyntaxError('This needs a group, such as Z_12 or D_4.', {
      hint: 'There are Z_n, U_n, D_n, S_n, A_n and Q_8, and Z_2*Z_4 puts two side by side.',
    });
  }
  return [gi.named(m[1], Number(m[2]))];
}

const groupFrom = (t) => gi.sideBySide(groupParts(t));
const placeOf = (g, thing) => g.things.findIndex((x) => String(x) === String(thing));

/** The number of a member that somebody typed, such as t^2f in D_4 or [2, 3, 1] in S_3. */
function inGroup(g, t, letter = null, member = 0) {
  if (letter && same(t, letter)) return member;
  const read = (x) => inGroup(g, x, letter, member);
  if (g.kind === 'A') {
    // A product such as (1, 2)(3, 4) is made of odd ones, so it's worked out in S_n.
    const whole = gi.named('S', g.n);
    const p = whole.things[inGroup(whole, t, letter, placeOf(whole, g.things[member]))];
    if (placeOf(g, p) < 0) throw new MathDomainError(`This permutation is odd, so it isn't a member of ${g.title}.`);
    return placeOf(g, p);
  }
  if (g.kind === 'Z' || g.kind === 'U') {
    const n = BigInt(g.n);
    const k = Number(((int(valueOf(t)) % n) + n) % n);
    if (placeOf(g, k) < 0) throw new MathDomainError(`${k} isn't a member of ${g.title}, because it shares a factor with ${g.n}.`);
    return placeOf(g, k);
  }
  if (t[0] === 'mul') return t.slice(1).reduce((out, x) => g.t[out][read(x)], 0);
  if (t[0] === 'pow') {
    const [a, k] = [read(t[1]), int(valueOf(t[2]))];
    const n = BigInt(gi.order(g, a));
    let out = 0;
    for (let left = ((k % n) + n) % n; left > 0n; left -= 1n) out = g.t[out][a];
    return out;
  }
  const [kind, name] = t;
  if ((kind === 'num' && name === '1') || (kind === 'const' && name === 'e')) return 0;
  if (g.kind === '*' && kind === 'group' && name === '(' && t.length === g.parts.length + 3) {
    return placeOf(g, g.parts.map((p, i) => inGroup(p, t[i + 3], letter, member))); // prettier-ignore
  }
  if (g.kind === 'D' && kind === 'sym' && (name === 't' || name === 'f')) return name === 't' ? 1 : g.n;
  if (g.kind === 'Q' && ((kind === 'const' && name === 'i') || (kind === 'sym' && (name === 'j' || name === 'k')))) return g.names.indexOf(name);
  if (g.kind === 'Q' && kind === 'neg') return g.t[1][read(name)];
  if (g.kind === 'S' && kind === 'group' && (name === '[' || name === '(')) {
    let row = wholes(valueOf(t)).map(Number);
    if (name === '(') [row] = gr.mixup([row]);
    else row = permutation(valueOf(t));
    while (row.length < g.n) row.push(row.length + 1);
    if (placeOf(g, row) >= 0) return placeOf(g, row);
    throw new MathDomainError(`This permutation isn't a member of ${g.title}.`);
  }
  const loops = g.kind === 'S' ? ' Write loops with commas, such as (1, 2, 3).' : '';
  throw new MathSyntaxError(`This isn't a member of ${g.title}.`, {
    hint: `Its members look like ${g.names.slice(1, 4).join(', ') || g.names[0]}.${loops}`,
  });
}

function someMembers(g, t) {
  const items = t[0] === 'group' && t[1] === '{' ? t.slice(3) : [t];
  if (!items.length) throw new MathDomainError('The set is empty.');
  return [...new Set(items.map((x) => inGroup(g, x)))].sort((a, b) => a - b);
}

/** A tool for rings. Its value comes as a text that is read as math, a list of texts, or a set. */
const ringTool =
  (work, read) =>
  (...given) => {
    const [found, ...rest] = work(...read(...given));
    if (typeof found === 'string') return explained([parse(found), ...rest]);
    if (found[0] === 'set') return explained([wholeSet(found[1]), ...rest]);
    if (found[0] === 'word') return explained([found, ...rest]);
    return explained([found.map((v) => valueOf(parse(v))), ...rest]);
  };

function clockOf(t) {
  const m = t[0] === 'sym' && GROUP_NAME.exec(t[1]);
  if (m && m[1] === 'Z') return Number(m[2]);
  throw new MathSyntaxError('This needs a clock, such as Z_5.', { hint: 'Z_5 are the numbers from 0 to 4, where 4 + 1 is 0.' });
}

/** A whole number that is only allowed to be small. A large one stays too large. */
const smallInt = (v, what) => Number(int(v, what));
const gaussian = (t) => partsOf(expression(valueOf(t))).map((p) => smallInt(simplify(p), 'whole numbers with i, such as 3 + 2i'));
const gaussians = (...ts) => ts.map(gaussian);
const clockOnly = (t) => [clockOf(t)];

/** Polynomials in one letter with fractions. */
function polysIn(ts) {
  const es = ts.map((t) => expression(valueOf(t)));
  const names = [...new Set(es.flatMap((e) => letters(e)))];
  if (names.length > 1) throw new MathDomainError('This needs polynomials in one letter.');
  const [x = 'x'] = names;
  const ps = es.map((e) => al.polyOf(e, x));
  if (ps.every(Boolean)) return [ps, x];
  throw new MathDomainError(`This isn't a polynomial in ${x} with plain numbers.`);
}

/** Polynomials with the rests of their numbers on a clock, where a fraction such as 1/2 has a value, too. */
function polysOnClock(...ts) {
  const n = clockOf(ts.at(-1));
  if (n < 1 || n > ri.MAX_CLOCK) throw new MathLimitError(`The clock can have from 2 to ${ri.MAX_CLOCK} numbers here.`);
  const [ps, x] = polysIn(ts.slice(0, -1));
  if (ps.flat().some((c) => gcdBig(c.d, BigInt(n)) > 1n)) {
    throw new MathDomainError(`One of the denominators shares a factor with ${n}, so you can't divide by it on this clock.`);
  }
  return [...ps.map((p) => ri.onClock(p, n)), n, x];
}

const smallInts = (t) => wholes(valueOf(t)).map(Number);
const wordOnClock = (xs, k, clock) => [smallInts(xs), smallInt(valueOf(k)), clockOf(clock)];

function codeRows(rows, clock) {
  const m = valueOf(rows);
  const all = Array.isArray(m) && Array.isArray(m[0]) ? m : [m];
  return [all.map((r) => wholes(r).map(Number)), clockOf(clock)];
}

function openClosedTool(v) {
  const wrong = () => new MathDomainError('This needs an inequality in one letter, such as x^2 < 2.');
  if (v instanceof SetOf) {
    const points = new al.Solutions('x');
    points.exact = v.items.map((x) => expression(x));
    return explained(gg.openClosed(points, false));
  }
  if (!(v instanceof Rel) && !(isTree(v) && isCompound(v))) throw wrong();
  const found = solveTool(v).value;
  if (!(found instanceof al.Solutions)) throw wrong();
  return explained(gg.openClosed(found));
}

function openSpans(v) {
  if (!isList(v) || !v.every((p) => isList(p) && p.length === 2)) {
    throw new MathDomainError('This needs a list of intervals with two ends each.', { hint: 'An example: subcover([[-1, 1], [0, 2]], 0, 1).' });
  }
  return v.map((p) => p.map((x) => expression(x)));
}

const boundTool = (side) => (v) => {
  if (v instanceof Rel || (isTree(v) && isCompound(v))) {
    const found = solveTool(v).value;
    if (!(found instanceof al.Solutions)) throw new MathDomainError('This needs an inequality in one letter, such as x^2 < 2.');
    return explained(nn.boundOfSolutions(found, side));
  }
  if (v instanceof SetOf)
    return explained(
      nn.boundOfSet(
        v.items.map((x) => expression(x)),
        side,
      ),
    );
  return explained(nn.bound(expression(v), side));
};

function onePoly(t) {
  const e = expression(valueOf(t));
  const names = letters(e);
  const p = names.length === 1 ? al.polyOf(e, names[0]) : null;
  if (p) return [p];
  throw new MathDomainError('This needs a polynomial in one letter with plain numbers.');
}

function minimal(t) {
  const e = expression(valueOf(t));
  if (letters(e).length) throw new MathDomainError('This needs a number, without letters.');
  return explained(ro.smallest(expand(e)));
}

function cardanoTool(t) {
  const [found, ...rest] = ro.cardano(...onePoly(t));
  return explained([typeof found === 'string' ? valueOf(parse(found)) : found, ...rest]);
}

function irreducible(t, clock) {
  if (clock) return explained(ri.irreducibleOnClock(...polysOnClock(t, clock)));
  const [[p], x] = polysIn([t]);
  if (p.length < 2) throw new MathDomainError('This question is for polynomials of degree 1 and up.');
  const whole = al.primitive(p)[1];
  const [, found] = al.factorPoly(whole);
  if (found.reduce((many, [, k]) => many + k, 0) === 1) return explained([['word', 'irreducible'], ri.whyIrreducible(whole.map((c) => c.n), x)]); // prettier-ignore
  const made = mul(...found.map(([q, k]) => power(al.polyExpr(q, x), num(k))));
  return explained([['word', 'not irreducible'], [["It's a product of smaller ones.", treeOf(made)]]]);
}

/** A tool for a group, maybe with some of its members, or with one of them. */
const ofGroup =
  (work, read = someMembers) =>
  (t, ...more) => {
    const g = groupFrom(t);
    return explained(work(g, ...more.map((x) => read(g, x))));
  };
const withMember = (work) => ofGroup(work, (g, x) => inGroup(g, x));

/** A tool for a rule that sends every member of a group to a member of another one. */
const withMap = (work) => (rule, x, a, b) => {
  const [g, h] = [groupFrom(a), groupFrom(b)];
  const one = x[0] === 'sym';
  const pair = x[0] === 'group' && x[1] === '(' ? x.slice(3) : [];
  const places = one ? [x] : pair;
  const parts = one ? [g] : g.parts;
  if (!places.length || places.some((p) => p[0] !== 'sym') || places.length !== parts.length) {
    throw new MathSyntaxError('This needs a letter for a member, such as x, or (x, y) for two groups side by side.');
  }
  let to;
  if (parts.every((p) => p.kind === 'Z' || p.kind === 'U')) {
    to = g.things.map((v) => {
      const values = one ? [v] : v.map((i, j) => parts[j].things[i]);
      return inGroup(h, places.reduce((now, p, i) => put(now, p, ['num', String(values[i])]), rule)); // prettier-ignore
    });
  } else if (one && g.title === h.title) {
    to = g.things.map((_, i) => inGroup(h, rule, x, i));
  } else throw new MathUnsolvedError('A rule can start from numbers on clocks, or go from a group to itself.');
  return explained(work(g, h, to));
};

const CUBE_TURN = /^([URFDLB])('*)$/;
const HOW_MOVES = 'Write a group such as D_4, or moves in braces, such as {(1, 2, 3, 4), (1, 2)} or {R, U}.';

/** A list such as [2, 3, 1], loops such as (1, 2)(3, 4), or products and powers of them. */
function aPermutation(t) {
  const [kind, name] = t;
  if ((kind === 'num' && name === '1') || (kind === 'const' && name === 'e')) return [];
  if (kind === 'mul') {
    return t.slice(1).reduce((out, x) => {
      const p = aPermutation(x);
      const n = Math.max(out.length, p.length);
      return gr.after(longer(out, n), longer(p, n));
    }, []);
  }
  if (kind === 'pow') return gr.repeat(aPermutation(name), int(valueOf(t[2])))[0].map(Number);
  let p;
  if (kind === 'group' && name === '(' && t.length > 3) [p] = gr.mixup([wholes(valueOf(t)).map(Number)]);
  else if (kind === 'group' && name === '[') p = permutation(valueOf(t));
  else throw new MathSyntaxError("This isn't a permutation.", { hint: 'Write a list such as [2, 3, 1] or loops such as (1, 2, 3).' });
  if (p.length > mv.MAX_POINTS) throw new MathLimitError(`At most ${mv.MAX_POINTS} things can be moved here.`);
  return p;
}

const longer = (p, n) => Array.from({ length: Math.max(n, p.length) }, (_, i) => p[i] ?? i + 1);

/** Turns of Rubik's cube, done from left to right. */
function cubeMoves(t) {
  const m = t[0] === 'sym' && CUBE_TURN.exec(t[1]);
  if (m) return gr.repeat(mv.faceTurn(m[1]), m[2].length % 2 ? 3n : 1n)[0].map(Number);
  if (t[0] === 'mul') return t.slice(1).reduce((out, x) => gr.after(cubeMoves(x), out), longer([], mv.CUBE));
  if (t[0] === 'pow') return gr.repeat(cubeMoves(t[1]), int(valueOf(t[2])))[0].map(Number);
  if (t[0] === 'group' && t[1] === '(' && t.length === 4) return cubeMoves(t[3]);
  throw new MathSyntaxError("This isn't a turn of the cube.", {
    hint: "The faces are U, D, L, R, F and B. Write R for a quarter turn, R' for the way back and R^2 for a half turn.",
  });
}

function onCube(t) {
  if (t[0] === 'sym') return CUBE_TURN.test(t[1]);
  if (t[0] === 'mul' || t[0] === 'pow') return onCube(t[1]);
  return t[0] === 'group' && t.length === 4 && onCube(t[3]);
}

/** The moves of Z_n, D_n, S_n or A_n, and their names. */
function namedMoves(title, kind, n) {
  const least = { Z: 1, D: 3, S: 1, A: 1 }[kind];
  if (!least) throw new MathDomainError(`What does ${title} move?`, { hint: HOW_MOVES });
  if (n < least || n > mv.MAX_POINTS) throw new MathLimitError(`For ${kind}_n, the number goes from ${least} to ${mv.MAX_POINTS} here.`);
  const still = longer([], n);
  const turn = still.map((k) => (k % n) + 1);
  const looped = (c) => longer(gr.mixup([c])[0], n);
  if (kind === 'Z') return [[turn], ['t']];
  if (kind === 'D') return [[turn, [...still].reverse()], ['t', 'f']]; // prettier-ignore
  if (kind === 'S') return n > 1 ? [[looped([1, 2]), turn], ['a', 'b']] : [[still], ['a']]; // prettier-ignore
  const found = n > 2 ? still.slice(2).map((k) => looped([1, 2, k])) : [still];
  return [found, found.map((_, i) => `a_${i + 1}`)];
}

/** The moves that make a group, and their names. */
function someMoves(t) {
  const m = t[0] === 'sym' && GROUP_NAME.exec(t[1]);
  if (m) return namedMoves(m[0], m[1], Number(m[2]));
  const items = t[0] === 'group' && t[1] === '{' ? t.slice(3) : [t];
  if (!items.length || items.length > 12) throw new MathDomainError('This needs from 1 to 12 moves.', { hint: HOW_MOVES });
  if (items.every(onCube)) {
    const short = (x) => x[0] === 'sym' || (x[0] === 'pow' && same(x[2], ['num', '2']));
    return [items.map(cubeMoves), items.map((x) => (short(x) ? toText(x) : `(${toText(x)})`))];
  }
  if (t[0] === 'sym') throw new MathSyntaxError('This needs moves.', { hint: HOW_MOVES });
  const found = items.map(aPermutation);
  const n = Math.max(1, ...found.map((p) => p.length));
  return [found.map((p) => longer(p, n)), found.map((_, i) => String.fromCharCode(97 + i))];
}

/** A tool for moves, maybe with whole numbers after them. */
const withMoves =
  (work, named = false) =>
  (t, ...more) => {
    const [gens, names] = someMoves(t);
    const [found, ...rest] = work(gens, ...(named ? [names] : []), ...more.map((x) => int(valueOf(x))));
    const isList = Array.isArray(found) && found[0] !== 'word';
    return explained([isList ? found.map((c) => c.map((k) => num(k))) : found, ...rest]);
  };

const inventory = (t, sizes) => explained(mv.inventory(someMoves(t)[0], wholes(valueOf(sizes)).map(Number)));

function cycleIndex(t) {
  const [text, ...rest] = mv.cycleIndex(someMoves(t)[0]);
  return explained([parse(text), ...rest]);
}

function commutator(a, b) {
  const [p, q] = [aPermutation(a), aPermutation(b)];
  const n = Math.max(1, p.length, q.length);
  return explained(mv.commutator(longer(p, n), longer(q, n)));
}

function fewestMoves(t, goal) {
  const [gens, names] = someMoves(t);
  const p = onCube(goal) ? cubeMoves(goal) : aPermutation(goal);
  const n = Math.max(p.length, gens[0].length);
  return explained(mv.fewestMoves(gens.map((g) => longer(g, n)), names, longer(p, n))); // prettier-ignore
}

function units(n) {
  const k = int(n);
  if (k < 2n || k > 60n) throw new MathLimitError('The modulus must be from 2 to 60.');
  const us = [];
  for (let a = 1n; a < k; a += 1n) if (gcdBig(a, k) === 1n) us.push(a);
  const cyclic = us.some((a) => nt.orderMod(a, k) === BigInt(us.length));
  return new Answer(
    us.map((a) => num(a)),
    {
      note: `This group has ${us.length} members and is ${cyclic ? 'cyclic' : 'not cyclic'}.`,
      table: { head: ['*', ...us.map(String)], rows: us.map((a) => [a, ...us.map((b) => (a * b) % k)].map(String)) },
    },
  );
}

const RUN = {
  places: partTool(te.places),
  words: partTool(te.words),
  compare: (...ts) => explained(te.compare(...ts.map((t) => [t, exact(numberOf(t))]))),
  nearest: partTool(te.nearest),
  column: (t) => explained(te.column(t)),
  boxes: wholeTool(co.boxes),
  longdiv: wholeTool(co.longDivision),
  shorten: (t) => explained(pt.shorten(t)),
  mixed: partTool(pt.mixed),
  samebottom: partTool(pt.commonBottom),
  partof: partTool(pt.partOf),
  wholefrom: partTool(pt.wholeFrom),
  todecimal: partTool(te.toDecimal),
  tofraction: (...ts) => explained(te.toFraction(...ts)),
  walk: (t) => explained(sg.walk(t)),
  gather: (t) => explained(sg.gather(t)),
  signs: (t) => explained(sg.signs(t)),
  opposite: (t) => explained(sg.opposite(t)),
  howfar: (a, b) => explained(sg.howFar(a, b)),
  ratio: partTool(ra.ratio),
  share: partTool(ra.share),
  ruleofthree: partTool(ra.ruleOfThree),
  tradeoff: partTool(ra.tradeOff),
  percent: partTool(ra.percent),
  percentof: percentTool(ra.percentOf),
  hundred: percentTool(ra.hundred),
  percentchange: partTool(ra.percentChange),
  afterpercent: percentTool(ra.afterPercent),
  interest: percentTool(ra.interest),
  bysteps: byStepsTool,
  simplify: shorten,
  decimal: (e, digits = num(10)) => {
    const n = small(digits);
    if (n < 1 || n > 15) throw new MathLimitError('A decimal has from 1 to 15 figures here.');
    return numberTree(decimal(float(e), n));
  },
  scientific,
  gcd: folded(wh.common),
  lcm: folded(wh.multiple),
  base: wholeTool(wh.digits),
  contfrac: continued,
  expand: (e) => new Answer(expand(expression(e)), { steps: al.expandSteps(e) }),
  factor: (e) => (isInt(expression(e)) ? explained(wh.factors(int(e))) : new Answer(al.factor(e), { steps: al.factorSteps(e) })),
  together: (e) => al.together(expression(e)),
  subs: (e, ...changes) => {
    expression(e);
    if (!changes.every((c) => c instanceof Rel && c.op === '=' && c.left.kind === 's')) {
      throw new MathSyntaxError('Say what to put in, such as subs(x^2 + 1, x = 3).');
    }
    return simplify(subs(e, Object.fromEntries(changes.map((c) => [c.left.key, c.right]))));
  },
  solve: solveTool,
  nsolve: (eq, low, high) => {
    const f = eq instanceof Rel ? sub(eq.left, eq.right) : expression(eq);
    return ca.nsolve(f, al.pickLetter(f), float(low), float(high));
  },
  square: completeSquare,
  vertex,
  asymptotes,
  sequence: (...vs) => told(se.findRule(data(vs))),
  terms: (e, x, a, b) => se.terms(expression(e), letter(x), small(a), small(b)),
  iterate: iterateTool,
  pascal,
  splitlogs: (e) => logsTool(e, al.splitLogs),
  joinlogs: (e) => logsTool(e, al.joinLogs),
  zeros: zerosTool,
  discriminant,
  degree: degreeOf,
  coefficients: (e, v = null) => new Answer(coefficientsOf(e, v).reverse(), { note: 'The highest power comes first. A 0 stands for a power that is missing.' }),
  polydiv: polyDivide,
  inverse: undoFunction,
  domain: domainOf,
  parity,
  rate: averageRate,
  table: valueTable,
  dist: distance,
  midpoint,
  slope,
  line: lineThrough,
  area: polygonArea,
  perimeter,
  hypot: (a, b) => simplify(power(add(power(expression(a), TWO), power(expression(b), TWO)), HALF)),
  leg,
  triangle,
  circumradius: (...sides) => explained(tri.around(numbers(sides))),
  inradius: (...sides) => explained(tri.inside(numbers(sides))),
  circle: circleOf,
  conic: conicTool,
  eliminate,
  plane: planeOf,
  sphere: sphereOf,
  polygon,
  degrees: (e) => simplify(div(mul(num(180), expression(e)), PI)),
  radians: (e) => simplify(div(mul(PI, expression(e)), num(180))),
  coterminal,
  quadrant,
  reference,
  unitcircle: unitCircle,
  wave: waveOf,
  onewave: oneWaveOf,
  expandtrig: expandTrig,
  jointrig: joinTrig,
  verify,
  amplitude,
  period: periodOf,
  midline,
  re: (z) => parts(z)[0],
  im: (z) => parts(z)[1],
  conj: (z) => {
    const [re, im] = parts(z);
    return add(re, neg(mul(im, I)));
  },
  arg: (z) => vec.angleOf(...parts(z)),
  polar: (z) => explained(vec.toPolar(z)),
  frompolar: (size, angle) => explained(vec.fromPolar(size, angle)),
  demoivre: (z, n) => explained(vec.toPower(z, n)),
  roots: (z, n) => explained(vec.roots(z, n)),
  diff: derivative,
  integrate: integrateTool,
  nint: (e, a, b) => ca.quad(compileReal(expression(e)), al.pickLetter(e), float(a), float(b)),
  limit: limitTool,
  near: (e, at) => explained(li.near(expression(e), expression(at))),
  bisect: (e, low, high, times) => explained(li.bisect(expression(e), expression(low), expression(high), times ? small(times) : 5)),
  diffquotient: (e, at) => explained(li.differenceQuotient(expression(e), at && expression(at))),
  rectangles: (e, a, b, n, side) =>
    explained(li.rectangles(expression(e), expression(a), expression(b), expression(n), side ? sideOf(side, 'left', 'middle', 'right') : 1)),
  taylor: (e, at, order) => explained(en.taylor(expression(e), al.pickLetter(e), expression(at), small(order))),
  taylorerror: (e, at, order, place) => explained(en.taylorError(expression(e), al.pickLetter(e), expression(at), small(order), expression(place))),
  powerseries: (e, at = ZERO) => explained(en.powerSeries(expression(e), al.pickLetter(e), expression(at))),
  converges: (e, x, start = ONE) => explained(en.converges(expression(e), x ? letter(x) : al.pickLetter(e), small(start))),
  interval: (e, k, x, start = ONE) => explained(en.interval(expression(e), letter(k), letter(x), small(start))),
  partialsums: (e, x, start, count) => explained(en.partialSums(expression(e), letter(x), small(start), small(count))),
  extremes: extremesTool,
  climbs: (e) => explained(sh.climbs(expression(e))),
  bends: (e) => explained(sh.bends(expression(e))),
  sketch,
  usub: usubTool,
  areabetween: areaBetweenTool,
  byparts: byPartsTool,
  trapezoid: inPieces(me.trapezoids),
  simpson: inPieces(me.simpson),
  volume: measured(me.volume),
  shells: measured(me.shells),
  arclength: measured(me.arcLength),
  surface: measured(me.surface),
  centroid: measured(me.balancePoint),
  polararea: measured(me.polarArea),
  avgvalue: (e, a, b) => explained(it.averageValue(expression(e), expression(a), expression(b))),
  fromslope: (e, at, value) => explained(it.fromSlope(expression(e), expression(at), expression(value))),
  diffint: (e, x, a, b) => explained(it.slopeOfIntegral(expression(e), letter(x), expression(a), expression(b))),
  meanvalue: (e, a, b) => explained(sh.meanValue(expression(e), expression(a), expression(b))),
  linearize: (e, at, value) => explained(sh.linearize(expression(e), expression(at), value ? expression(value) : null)),
  newton: newtonTool,
  lhopital: lhopitalTool,
  tangent: (e, at) => touching(e, at, false),
  normal: (e, at) => touching(e, at, true),
  implicit: implicitTool,
  logdiff: (e) => explained(de.throughTheLog(expression(e))),
  sum: sumTool,
  product: (e, x, a, b) => over(e, x, a, b, ONE, mul),
  dsolve: (...trees) => explained(dq.dsolve(...trees)),
  issolution: (f, ...trees) => explained(dq.isSolution(f, ...trees)),
  rests: (...trees) => explained(dq.rests(...trees)),
  euler: (...trees) => explained(dq.euler(...trees)),
  ode: odeTool,
  grad: gradient,
  jacobian: (fs, names) => mx.vector(fs).map((f) => gradient(f, names)),
  partial: (e, ...names) => partialTool(e, names.map(letter)),
  gradient: (e, at) => explained(sf.gradient(expression(e), at ? mx.vector(at) : null)),
  slopeto: (e, at, way) => explained(sf.slopeToward(expression(e), mx.vector(at), mx.vector(way))),
  steepest: (e, at) => explained(sf.steepest(expression(e), mx.vector(at))),
  tangentplane: (e, at) => withSides(isEquation(e) ? sf.tangentPlaneOfEquation(e.left, e.right, mx.vector(at)) : sf.tangentPlane(expression(e), mx.vector(at))),
  nearby: (e, at, goal) => explained(sf.nearby(expression(e), mx.vector(at), goal ? mx.vector(goal) : null)),
  errorof: (e, at, off) => explained(sf.errorOf(expression(e), mx.vector(at), mx.vector(off))),
  hessian: (e, at) => explained(sf.hessian(expression(e), at ? mx.vector(at) : null)),
  level: (e, height) => withSides(sf.level(expression(e), isExpr(height) ? height : mx.vector(height))),
  cut: (e, rule) => withSides(isEquation(e) ? sf.cut(e.left, e.right, ...ruleOf(rule)) : sf.cut(expression(e), null, ...ruleOf(rule))),
  critical: (e) => explained(pk.critical(expression(e))),
  secondtest: (e, at) => explained(pk.secondTest(expression(e), mx.vector(at))),
  closeup: (e, at) => explained(pk.closeUp(expression(e), mx.vector(at))),
  lagrange: lagrangeTool,
  within: withinTool,
  descend: (e, start, size, count) => explained(pk.descend(expression(e), mx.vector(start), expression(size), small(count))),
  double: withSpans(vo.several),
  triple: withSpans(vo.several),
  swaporder: withSpans(vo.swapOrder),
  inpolar: withSpans((e, spans) => vo.inRound(e, spans, 'polar')),
  incylinder: withSpans((e, spans) => vo.inRound(e, spans, 'cylinder')),
  insphere: withSpans((e, spans) => vo.inRound(e, spans, 'sphere')),
  areafactor: (...formulas) => explained(vo.areaFactor(formulas.map(expression))),
  averageover: withSpans(vo.averageOver),
  balance: withSpans(vo.balance),
  inertia: withSpans(vo.inertia),
  gridsum: (e, ...ranges) => explained(vo.gridSum(expression(e), ranges.map(gridOf))),
  velocity: (curve, at) => explained(fi.velocity(mx.vector(curve), at ? expression(at) : null)),
  tangentline: (curve, at) => explained(fi.tangentLine(mx.vector(curve), expression(at))),
  curvelength: (curve, r) => explained(fi.curveLength(mx.vector(curve), spanOf(r))),
  curvature: (curve, at) => explained(fi.curvature(mx.vector(curve), at ? expression(at) : null)),
  motion: (push, v0, start) => explained(fi.motion(mx.vector(push), mx.vector(v0), mx.vector(start))),
  alongcurve: (e, curve, r) => explained(fi.alongCurve(expression(e), mx.vector(curve), spanOf(r))),
  work: workTool,
  potential: (field) => explained(fi.potential(mx.vector(field))),
  divergence: (field, at) => explained(fi.divergence(mx.vector(field), at ? mx.vector(at) : null)),
  curl: (field, at) => explained(fi.curl(mx.vector(field), at ? mx.vector(at) : null)),
  drift: (field, start, size, count) => explained(fi.drift(mx.vector(field), mx.vector(start), expression(size), small(count))),
  fluxacross: fluxAcrossTool,
  enclosed: enclosedTool,
  circulation: overRanges(fl.circulation),
  outflow: overRanges(fl.outflow),
  surfacenormal: (surface, at) => explained(fl.normalTo(mx.vector(surface), at ? mx.vector(at) : null)),
  surfacearea: overRanges(fl.surfaceArea),
  oversurface: (e, surface, ...ranges) => explained(fl.overSurface(expression(e), mx.vector(surface), spansOf(ranges))),
  flux: throughSurface(fl.flux),
  stokes: throughSurface(fl.stokes),
  laplacian: (e, at) => explained(fl.laplacian(expression(e), at ? mx.vector(at) : null)),
  precisely: (e, n) => explained(rd.manyDigits(expression(e), n ? small(n) : 30)),
  sigfigs: (e, n) => explained(rd.significant(expression(e), small(n))),
  offby: (a, b) => explained(rd.offBy(expression(a), expression(b))),
  relerror: (a, b) => explained(rd.relativeError(expression(a), expression(b))),
  binary: (v, places) => explained(rd.binary(exact(v), places ? small(places) : null)),
  frombinary: (t) => explained(rd.fromBinary(t)),
  stored: (v) => explained(rd.stored(fineValue(v))),
  spacing: (v) => explained(rd.spacing(fineValue(v))),
  fewdigits: fewDigitsTool,
  addup: (vs, digits) => {
    if (!isList(vs)) throw new MathShapeError('This needs a list of numbers.', { hint: 'Try addup([1000, 0.4, 0.4, 0.4], 4).' });
    return explained(rd.addUp(data([vs]).map(fineValue), small(digits)));
  },
  condition: (e, at) => explained(rd.condition(expression(e), at ? expression(at) : null)),
  horner: (e, at) => explained(rd.horner(expression(e), expression(at))),
  orderof: (errors, by) => {
    if (!isList(errors)) throw new MathShapeError('This needs a list of errors.', { hint: 'Try orderof([0.1, 0.025, 0.00625]).' });
    return explained(rd.orderOf(data([errors]), by ? expression(by) : null));
  },
  tinysteps: (e, at, n) => explained(rd.tinySteps(expression(e), expression(at), small(n))),
  signchanges: guessing(gu.signChanges, 2),
  cuts: (...vs) => explained(gu.cuts(...vs.map(expression))),
  falseposition: guessing(gu.falsePosition, 2),
  secant: guessing(gu.secant, 2),
  safenewton: guessing(gu.safeNewton, 2),
  fixedpoint: fixedPointTool,
  settles: (e, at) => explained(gu.settles(expression(e), expression(at))),
  speedup: (vs) => explained(gu.speedUp(numbers([vs]))),
  pace: (vs, goal) => explained(gu.pace(numbers([vs]), expression(goal))),
  deflate: (e, zero) => explained(gu.deflate(expression(e), expression(zero))),
  newtonsystem: (es, start, ...times) => explained(gu.newtonSystem(bundle(es).map(asZero), mx.vector(start), ...times.map((n) => small(n)))),
  jacobi: rowByRow(gu.jacobi),
  seidel: rowByRow(gu.seidel),
  dominant: (m) => explained(gu.dominant(mx.check(m))),
  between: (p, q, x) => explained(be.between(p, q, x)),
  turns: onPoints(be.turns),
  divided: onPoints(be.divided),
  neville: (x, ...ps) => explained(be.neville(x, ps)),
  howoff: (e, xs, x) => explained(be.howOff(expression(e), numbers([xs]), expression(x))),
  chebyshev: (n, a, b) => explained(be.chebyshev(small(n), expression(a), expression(b))),
  howclose: (e, a, b, n) => explained(be.howClose(expression(e), expression(a), expression(b), small(n))),
  hermite: (...vs) => explained(be.hermite(...vs)),
  spline: onPoints(be.spline),
  clamped: (a, b, ...ps) => explained(be.spline(ps, a, b)),
  splineat: (x, ...ps) => explained(be.splineAt(x, ps)),
  bezier: onPoints(be.bezier),
  bezierat: (t, ...ps) => explained(be.bezierAt(t, ps)),
  leaveout: onPoints(be.leaveOut),
  bothsides: atStep(es.bothSides),
  bendat: atStep(es.bendAt),
  stencil: (ps, k) => explained(es.stencil(numbers([ps]), small(k))),
  tableslope: onPoints(es.tableSlope),
  beststep: (a, b) => explained(es.bestStep(expression(a), expression(b))),
  richardson: (vs, p) => explained(es.richardson(numbers([vs]), small(p))),
  tablearea: onPoints(es.tableArea),
  middles: inPieces(es.middles),
  romberg: inPieces(es.romberg),
  gausspoints: (n) => explained(es.gaussPoints(small(n))),
  gaussarea: inPieces(es.gaussArea),
  adaptive: (e, a, b, r) => explained(es.adaptive(expression(e), expression(a), expression(b), expression(r))),
  exactfor: (ps, ws, a, b) => explained(es.exactFor(numbers([ps]), numbers([ws]), expression(a), expression(b))),
  arearace: inPieces(es.race),
  darts: (e, ...more) => explained(es.darts(expression(e), spansOf(more.slice(0, -1)), small(more[more.length - 1], 'a whole number of darts'))),
  heun: (...trees) => explained(mo.heun(...trees)),
  midstep: (...trees) => explained(mo.midstep(...trees)),
  rungekutta: (...trees) => explained(mo.rungeKutta(...trees)),
  backward: (...trees) => explained(mo.backward(...trees)),
  steprace: (...trees) => explained(mo.stepRace(...trees)),
  stepfit: (eq, start, end, room) => explained(mo.stepFit(eq, start, end, fromTree(room))),
  onestep: (z) => explained(mo.oneStep(expression(z))),
  simulate: withStarts(mo.simulate, 2),
  tinypush: withStarts(mo.tinyPush, 3),
  leapfrog: pushed(mo.leapfrog),
  energyrace: pushed(mo.energyRace),
  orbit: (place, speed, m, end, n) => explained(mo.orbit(mx.vector(place), mx.vector(speed), expression(m), expression(end), small(n))),
  pendulum: (a, b) => explained(mo.pendulum(expression(a), expression(b))),
  epidemic: (a, b, c, days) => explained(mo.epidemic(expression(a), expression(b), expression(c), small(days))),
  heatrod: (ts, r, n) => explained(mo.heatRod(numbers([ts]), expression(r), small(n))),
  planelimit: (e, at) => explained(sf.planeLimit(expression(e), mx.vector(at))),
  chain: (e, ...rules) => explained(sf.chain(expression(e), rules.map(ruleOf))),
  det: (m) => explained((mx.check(m, true).length > 3 ? mc : sy).determinant(m)),
  inv: invert,
  matmul: (a, b) => explained(sy.matmul(a, b)),
  augmented: (...rels) => explained(sy.augmented(sidesOf(rels))),
  gauss: (...rels) => explained(sy.gauss(sidesOf(rels))),
  cramer: (...rels) => explained(sy.cramer(sidesOf(rels))),
  apart: (e) => explained(sy.apart(expression(e))),
  transpose: (m) => mx.transpose(mx.check(m)),
  rref: (m) => {
    const [done, , steps] = mx.rref(m);
    return new Answer(done, { steps: steps.map(([s, g]) => [s, tree(g)]) });
  },
  use: (m, v) => explained(mc.use(m, v)),
  sends: (starts, goals) => explained(mc.sends(starts, goals)),
  turn: (angle, axis) => explained(mc.turn(angle, axis)),
  mirror: (v) => explained(mc.mirror(v)),
  shadow: (v) => explained(mc.shadow(v)),
  shift: (v) => explained(mc.shift(v)),
  lu: (m) => explained(mc.split(m)),
  rank: (m) => explained(sn.rank(m)),
  combine: (numbersOf, vs) => explained(sn.combine(numbersOf, vs)),
  weights: (goal, vs) => explained(sn.weights(goal, vs)),
  independent: (...vs) => explained(sn.independent(several(vs))),
  relation: (...vs) => explained(sn.relation(several(vs))),
  cosine: (a, b) => explained(sn.alike(a, b)),
  nullspace: (m) => explained(bs.lost(m)),
  nullity: (m) => explained(bs.nullity(m)),
  colspace: (m) => explained(bs.columns(m)),
  rowspace: (m) => explained(bs.rows(m)),
  basis: (...vs) => explained(bs.basis(several(vs))),
  coords: (v, vs) => explained(bs.coords(v, vs)),
  inbasis: (m, vs) => explained(bs.inBasis(m, vs)),
  cr: (m) => explained(bs.needed(m)),
  interpolate: (...points) => explained(bs.through(several(points))),
  eigen: (m) => explained(st.eigen(m)),
  diagonalize: (m) => explained(st.diagonalize(m)),
  matpower: (m, n) => explained(st.matpower(m, n)),
  powermethod: (...parts) => explained(st.powermethod(...parts)),
  steady: (m) => explained(st.steady(m)),
  dsystem: (m, v) => explained(st.dsystem(m, v)),
  spectral: (m) => explained(st.spectral(m)),
  quadform: (e) => explained(st.quadform(e)),
  svd: (m) => explained(st.svd(m)),
  lowrank: (m, k) => explained(st.lowrank(m, k)),
  pca: (...points) => explained(st.pca(several(points))),
  charpoly: (m) => mx.charpoly(m),
  trace: (m) => simplify(add(...mx.check(m, true).map((r, i) => r[i]))),
  identity: (n) => mx.identity(small(n)),
  dot: (a, b) => explained(vec.dot(a, b)),
  cross: (a, b) => explained(sp.cross(a, b)),
  norm: (a) => explained(vec.length(a)),
  unit: (a) => explained(vec.unit(a)),
  angle: (a, b) => explained(vec.between(a, b)),
  proj: (a, b) => explained(vec.shadow(a, b)),
  onto: (v, vs) => explained(pp.onto(v, vs)),
  perp: (...vs) => explained(pp.perp(several(vs))),
  straighten: (...vs) => explained(pp.straighten(several(vs))),
  orthonormal: (...vs) => explained(pp.orthonormal(several(vs))),
  projector: (...vs) => explained(pp.projector(several(vs))),
  flip: (v) => explained(pp.flip(v)),
  qr: (m) => explained(pp.qr(m)),
  leastsquares: (m, v) => explained(pp.leastSquares(m, v)),
  shortest: (m, v) => explained(pp.shortest(m, v)),
  polyfit: (n, ...points) => explained(pp.polyfit(n, several(points))),
  summary: listed(da.summary),
  mean: listed(da.mean, data),
  median: listed(da.median),
  mode: picked(da.mostOften),
  wmean: weightedMean,
  geomean: listed(da.geometric),
  harmean: listed(da.harmonic),
  freq: listed(da.frequencies),
  bins: (vs, width) => explained(da.bins(numbers([vs]), expression(width))),
  range: listed(da.reach),
  quartiles: listed(da.quartiles),
  iqr: listed(da.boxLength),
  outliers: picked(da.outliers),
  percentile: (vs, p) => explained(da.percentile(numbers([vs]), expression(p))),
  var: spread(true, false),
  stdev: spread(true, true),
  pvar: spread(false, false),
  pstdev: spread(false, true),
  zscore: (x, m, sd) => explained(da.score(expression(x), expression(m), expression(sd))),
  linreg: regression,
  corr: paired(cn.correlation),
  cov: paired(cn.together),
  rsquared: paired(cn.explained),
  residuals: paired(cn.residuals),
  predict: (xs, ys, x) => explained(cn.predict(...pairs(xs, ys), expression(x))),
  spearman: paired(cn.byRank),
  slopetest: paired(cn.slopeTest),
  slopeinterval: (xs, ys, level = SURE) => explained(cn.slopeInterval(...pairs(xs, ys), expression(level))),
  forecast: (xs, ys, x, level = SURE) => explained(cn.forecast(...pairs(xs, ys), expression(x), expression(level))),
  expreg: paired(cn.growth),
  powreg: paired(cn.powerLaw),
  either: chanceTool(ch.either),
  given: chanceTool(ch.given),
  bayes: chanceTool(ch.bayes),
  atleastone: (p, n) => explained(ch.atLeastOne(expression(p), whole(n))),
  comb: (n, k) => explained(ch.choices(whole(n), whole(k))),
  perm: (n, k) => explained(ch.arrangements(whole(n), whole(k))),
  rearrange: (...sizes) => explained(ch.groups(data(sizes).map(whole))),
  draws: (...ns) => explained(ch.draw(...ns.map(whole))),
  expected: expectedTool(ch.expected),
  expvar: expectedTool(ch.expectedSpread, false),
  expsd: expectedTool(ch.expectedSpread, true),
  dice: (count, sides) => explained(ch.dice(whole(count), sides ? whole(sides) : 6)),
  birthday: (people, days) => explained(ch.birthday(whole(people), days ? whole(days) : 365)),
  tries: (p, n, seed) => explained(ch.tries(expression(p), whole(n), seed ? int(seed) : 1n)),
  binomial: (n, p) => explained(di.hits(whole(n), expression(p))),
  binompdf: (n, p, k) => explained(di.exactly(whole(n), expression(p), whole(k))),
  binomcdf: (n, p, k) => explained(di.fromTo(whole(n), expression(p), Math.min(0, whole(k)), whole(k))),
  binombetween: (n, p, low, high) => explained(di.fromTo(whole(n), expression(p), whole(low), whole(high))),
  geompdf: firstTool(di.firstAt),
  geomcdf: firstTool(di.firstBy),
  poissonpdf: firstTool(di.events),
  poissoncdf: firstTool(di.eventsUpTo),
  expcdf: (m, x) => explained(di.waiting(expression(m), expression(x))),
  normcdf: (x, m = ZERO, sd = ONE) => explained(di.below(...[x, m, sd].map((v) => expression(v)))),
  normbetween: (low, high, m = ZERO, sd = ONE) => explained(di.between(...[low, high, m, sd].map((v) => expression(v)))),
  norminv: (p, m = ZERO, sd = ONE) => explained(di.valueAt(...[p, m, sd].map((v) => expression(v)))),
  tcdf: (t, df) => nt.tCdf(float(t), float(df)),
  tinv: (p, df) => explained(sa.tValue(expression(p), expression(df))),
  meanerror: firstTool(sa.meanError),
  properror: firstTool(sa.shareError),
  zinterval: (m, sd, n, level = SURE) => explained(sa.knownSpread(expression(m), expression(sd), whole(n), expression(level))),
  tinterval: intervalOf,
  propinterval: ofHits(sa.forShare),
  wilson: ofHits(sa.wilson),
  meandiff: (m, sd, n, m2, sd2, n2, level = SURE) =>
    explained(sa.meanGap(expression(m), expression(sd), whole(n), expression(m2), expression(sd2), whole(n2), expression(level))),
  propdiff: (h, n, h2, n2, level = SURE) => explained(sa.shareGap(...[h, n, h2, n2].map((v) => whole(v)), expression(level))),
  meansize: (margin, sd, level = SURE) => explained(sa.sizeForMean(expression(margin), expression(sd), expression(level))),
  propsize: (margin, level = SURE, p = HALF) => explained(sa.sizeForShare(expression(margin), expression(level), expression(p))),
  recapture: (...three) => explained(sa.recapture(...three.map((v) => whole(v)))),
  tanks: (...two) => explained(sa.tanks(...two.map((v) => whole(v)))),
  bootstrap: (vs, runs, seed) => explained(sa.bootstrap(numbers([vs]), runs ? whole(runs) : 1000, seed ? whole(seed) : 1)),
  chisqcdf: (x, df) => nt.chi2Cdf(float(x), float(df)),
  chisqinv: (p, df) => explained(hy.chiValue(expression(p), expression(df))),
  binomtest: (hits, n, p) => explained(hy.exactHits(whole(hits), whole(n), expression(p))),
  proptest: shareTest,
  ztest: zTest,
  ttest: tTest,
  fisher: (...four) => explained(hy.fisher(...four.map((v) => whole(v)))),
  shuffle: (a, b, runs, seed) => explained(hy.shuffle(numbers([a]), numbers([b]), runs ? whole(runs) : 1000, seed ? whole(seed) : 1)),
  chisqfit: (seen, shares) => explained(hy.fits(numbers([seen]), shares && numbers([shares]))),
  chisqtable: (m) => explained(hy.connected(mx.check(m).map((row) => numbers([row])))),
  testpower: (gap, sd, n, alpha = LINE) => explained(hy.powerOf(expression(gap), expression(sd), whole(n), expression(alpha))),
  testsize: (gap, sd, sure = num(4, 5), alpha = LINE) => explained(hy.sizeFor(...[gap, sd, sure, alpha].map((v) => expression(v)))),
  isprime: wholeTool(wh.prime),
  primefactors: wholeTool(wh.factors),
  primes: (a, b) => (b ? nt.primes(int(a), int(b)) : nt.primes(2n, int(a))).map((p) => num(p)),
  nextprime: nextPrime,
  divisors: wholeTool(wh.divisors, 'list'),
  mod: modulo,
  powmod: wholeTool(wh.powerRest),
  modinv: wholeTool(wh.undo),
  bezout: wholeTool(wh.mix, 'list'),
  crt: remainders,
  totient: wholeTool(wh.strangers),
  divisorcount: wholeTool(wh.divisorCount),
  divisorsum: wholeTool(wh.divisorSum),
  primecount: wholeTool(wh.primeCount),
  factpower: wholeTool(wh.inFactorial),
  goldbach: wholeTool(wh.goldbach, 'set'),
  congruence: wholeTool(wh.solveRest, 'set'),
  dioph: wholePairs,
  timestable: wholeTool(wh.timesTable, 'grid'),
  luhn: wholeTool(wh.luhn),
  ean: wholeTool(wh.barcode),
  xor: wholeTool(lk.xor),
  affine: affineRule,
  fermattest: wholeTool(lk.fermatTest),
  millerrabin: wholeTool(lk.millerRabin),
  dlog: wholeTool(lk.discreteLog),
  diffie: wholeTool(lk.diffie),
  rsa: wholeTool(lk.rsa, 'list'),
  legendre: wholeTool(lk.legendre),
  sqrtmod: wholeTool(lk.squareRoots, 'set'),
  squarerests: wholeTool(lk.squareRests, 'set'),
  fermatsplit: wholeTool(lk.fermatSplit, 'list'),
  rho: wholeTool(lk.rho),
  curvepoints: wholeTool(lk.curvePoints, 'set'),
  curveadd: onCurve(lk.curveAdd, 2),
  curvetimes: onCurve(lk.curveTimes, 1),
  fieldmul: wholeTool(lk.fieldTimes),
  secret: (p, ...points) => explained(lk.sharedSecret(int(p), points.map(wholePoint))),
  fibonacci: (n) => nt.fibonacci(int(n)),
  truth: (p) => explained(lo.tableOf(p)),
  equiv: (p, q) => explained(lo.equiv(p, q)),
  negate: (p) => explained(lo.negate(p)),
  follows: (premises, end) => explained(lo.follows(premises[0] === 'group' ? premises.slice(3) : [premises], end)),
  satisfy: (...ts) => explained(lo.satisfy(...ts)),
  minimize: (p) => explained(lo.minimize(p)),
  dnf: (p) => explained(lo.dnf(p)),
  cnf: (p) => explained(lo.cnf(p)),
  forall: (...args) => withEach('forall', ...args),
  exists: (...args) => withEach('exists', ...args),
  induction: (term, k, start, formula) => explained(lo.induction(expression(term), letter(k), int(start), expression(formula))),
  union: (...sets) => SetOf.of(sets.flatMap((s) => setOf(s).items)),
  intersect,
  difference,
  symdiff: (a, b) => SetOf.of([...difference(a, b).items, ...difference(b, a).items]),
  complement,
  regions,
  size: (a) => BigInt(setOf(a).items.length),
  subset,
  sameset: sameSet,
  powerset: powerSet,
  pairs: allPairs,
  relate,
  properties: withNames(rel.properties, (word) => word),
  classes: withNames(rel.classes, (found, back) => new SetOf(found.map((c) => new SetOf(c.map(back))))),
  closure: withNames(rel.closure, asPairs),
  hasse: withNames(rel.hasse, asPairs),
  toposort: withNames(rel.toposort, (found, back) => found.map(back)),
  mapping: (pairs, start, goal) =>
    explained(rel.mapping(...[pairsOf(pairs).map((p) => p.map(nameOf)), start, goal].map((v, i) => (i ? [...members(v).keys()] : v)))),
  order: wholeTool(wh.cycleLength),
  primroot: (n) => nt.primitiveRoot(int(n)),
  units,
  cycles,
  compose,
  symmetries: wholeTool(gr.symmetries),
  mixup,
  undo: mixed(gr.undo),
  home: mixed(gr.home),
  repeat: mixed(gr.repeat),
  swaps: mixed(gr.swaps),
  riffle: wholeTool(gr.riffle),
  fifteen: (v) => explained(gr.fifteen(wholes(v).map(Number))),
  optable: opTable,
  isgroup: isGroup,
  around: wholeTool(gr.around, 'list'),
  generators: wholeTool(gr.generators, 'list'),
  clockorders: folded(gr.clockOrders),
  samegroup: (a, b) => explained(gr.sameGroup(wholes(a), wholes(b))),
  abelian: wholeTool(gr.abelian),
  members: ofGroup(gi.members),
  makes: ofGroup(gi.makes),
  issubgroup: ofGroup(gi.isSubgroup),
  subgroups: ofGroup(gi.subgroups),
  cosets: ofGroup(gi.cosets),
  conjugates: withMember(gi.conjugates),
  center: ofGroup(gi.center),
  commutes: withMember(gi.commutes),
  isnormal: ofGroup(gi.isNormal),
  quotient: ofGroup(gi.quotient),
  whichgroup: ofGroup(gi.whichGroup),
  clockmaps: wholeTool(gi.clockMaps, 'list'),
  keepsrule: withMap(gi.keepsRule),
  kernel: withMap(gi.kernel),
  automorphisms: ofGroup(gi.automorphisms),
  orbits: withMoves(mv.orbits),
  groupsize: withMoves(mv.groupSize),
  stabilizer: withMoves(mv.stabilizer),
  solid: wholeTool(mv.solid),
  patterns: withMoves(mv.patterns),
  inventory,
  cycleindex: cycleIndex,
  necklaces: wholeTool(mv.necklaces),
  bracelets: wholeTool(mv.bracelets),
  paint: wholeTool(mv.paint),
  commutator,
  farthest: withMoves(mv.farthest, true),
  fewestmoves: fewestMoves,
  rubik: (t) => explained(mv.rubik(cubeMoves(t))),
  cubelaws: wholeTool(mv.cubeLaws),
  ring: ringTool(ri.ring, clockOnly),
  zerodivisors: ringTool(ri.zeroDivisors, clockOnly),
  idempotents: ringTool(ri.idempotents, clockOnly),
  gaussdivide: ringTool(ri.gaussDivide, gaussians),
  gaussgcd: ringTool(ri.gaussGcd, gaussians),
  gaussfactor: ringTool(ri.gaussFactor, gaussians),
  twosquares: ringTool(ri.twoSquares, (t) => [smallInt(valueOf(t))]),
  polymod: ringTool(ri.polyOnClock, polysOnClock),
  zerosmod: ringTool(ri.polyZeros, polysOnClock),
  dividemod: ringTool(ri.polyDivide, polysOnClock),
  gcdmod: ringTool(ri.polyCommon, polysOnClock),
  factormod: ringTool(ri.polyFactor, polysOnClock),
  irreducible,
  irreducibles: ringTool(ri.irreducibles, (t, d) => [clockOf(t), smallInt(valueOf(d))]),
  restring: ringTool(ri.restRing, polysOnClock),
  restinverse: ringTool(ri.restInverse, polysOnClock),
  finitefield: ringTool(cd.finiteField, (t) => [smallInt(valueOf(t))]),
  powertable: ringTool(cd.powerTable, polysOnClock),
  restpower: ringTool(cd.restPower, (g, k, p, clock) => {
    const [a, b, n, x] = polysOnClock(g, p, clock);
    return [a, smallInt(valueOf(k)), b, n, x];
  }),
  minpoly: ringTool(cd.smallestPolynomial, polysOnClock),
  hamming: ringTool(cd.hamming, (a, b) => [smallInts(a), smallInts(b)]),
  code: ringTool(cd.code, codeRows),
  cycliccode: ringTool(cd.cyclicCode, (g, length, clock) => {
    const [p, n, x] = polysOnClock(g, clock);
    return [p, smallInt(valueOf(length)), n, x];
  }),
  checkbits: ringTool(cd.checkBits, (xs) => [smallInts(xs)]),
  repairbits: ringTool(cd.repairBits, (xs) => [smallInts(xs)]),
  reedsolomon: ringTool(cd.reedSolomon, wordOnClock),
  rsrepair: ringTool(cd.rsRepair, wordOnClock),
  minimal,
  rulerandcompass: ringTool(ro.polygon, (t) => [smallInt(valueOf(t))]),
  cardano: cardanoTool,
  splittypes: ringTool(ro.splitTypes, onePoly),
  galois: ringTool(ro.galois, onePoly),
  solvable: ofGroup(ro.solvable),
  supremum: boundTool(1),
  infimum: boundTool(-1),
  rising: (e) => explained(nn.rising(expression(e))),
  fromwhere: (e, h) => explained(nn.fromWhere(expression(e), expression(h))),
  cauchyfrom: (e, h) => explained(nn.cauchyFrom(expression(e), expression(h))),
  clusters: (e) => explained(nn.clusters(expression(e))),
  fractionin: (a, b) => explained(nn.fractionIn(expression(a), expression(b))),
  babylon: (a, b, k) => explained(nn.babylon(expression(a), expression(b), smallInt(k))),
  ebounds: (n) => explained(nn.eBounds(smallInt(n))),
  telescope: (e, k = ONE) => explained(tt.telescope(expression(e), smallInt(k))),
  condense: (e) => explained(tt.condense(expression(e))),
  restafter: (e, k) => explained(tt.restAfter(expression(e), smallInt(k))),
  enoughterms: (e, h) => explained(tt.enoughTerms(expression(e), expression(h))),
  rootratio: (e) => explained(tt.rootRatio(expression(e))),
  greedy: (g, k) => explained(tt.greedy(expression(g), smallInt(k))),
  reorder: (p, q) => explained(tt.reorder(smallInt(p), smallInt(q))),
  seriesproduct: (a, b, k) => explained(tt.seriesProduct(expression(a), expression(b), smallInt(k))),
  cantor: (x) => explained(tt.cantor(expression(x))),
  dust: (k) => explained(tt.dust(smallInt(k))),
  offthelist: (v) => explained(tt.offTheList(isList(v) ? v.map((x) => expression(x)) : [])),
  blanket: (h, k) => explained(tt.blanket(expression(h), smallInt(k))),
  delta: (e, a, h) => explained(gg.delta(expression(e), expression(a), expression(h))),
  kindofgap: (e, a) => explained(gg.kindOfGap(expression(e), expression(a))),
  glue: (f, g, a) => explained(gg.glue(expression(f), expression(g), expression(a))),
  openclosed: openClosedTool,
  subcover: (v, a, b) => explained(gg.subCover(openSpans(v), expression(a), expression(b))),
  thomae: (x, h = null) => explained(gg.thomae(expression(x), h && expression(h))),
  stairs: (x) => explained(gg.stairs(expression(x))),
  lipschitz: (e, a, b) => explained(gg.lipschitz(expression(e), expression(a), expression(b))),
  onedelta: (e, a, b, h) => explained(gg.oneDelta(expression(e), expression(a), expression(b), expression(h))),
  farapart: (e, h, d) => explained(gg.farApart(expression(e), expression(h), expression(d))),
  staysin: (g, a, b) => explained(gg.staysIn(expression(g), expression(a), expression(b))),
  slopekind: (e, a) => explained(sx.slopeKind(expression(e), expression(a))),
  smoothglue: (f, g, a) => explained(sx.smoothGlue(expression(f), expression(g), expression(a))),
  rolle: (e, a, b) => explained(sx.rolle(expression(e), expression(a), expression(b))),
  cauchymean: (f, g, a, b) => explained(sx.cauchyMean(expression(f), expression(g), expression(a), expression(b))),
  whereslope: (e, m, a, b) => explained(sx.whereSlope(expression(e), expression(m), expression(a), expression(b))),
  restplace: (e, a, n, b) => explained(sx.restPlace(expression(e), expression(a), small(n), expression(b))),
  darboux: (e, low, high = null, pieces = null) => {
    if (!high) return explained(sx.darboux(expression(e), mx.vector(low)));
    if (!pieces) throw new MathSyntaxError('This needs the number of pieces, too.', { hint: 'An example: darboux(x^2, 0, 1, 4).' });
    return explained(sx.darbouxEven(expression(e), expression(low), expression(high), small(pieces)));
  },
  enoughpieces: (e, a, b, h) => explained(sx.enoughPieces(expression(e), expression(a), expression(b), expression(h))),
  cutsum: (e, p, q) => explained(sx.cutSum(expression(e), mx.vector(p), mx.vector(q))),
  popcornsum: (n) => explained(sx.popcornSum(small(n))),
  pointlimit: (e, places) => explained(fm.pointLimit(expression(e), Array.isArray(places) ? mx.vector(places) : [expression(places)])),
  supnorm: (...parts) => explained((parts.length === 3 ? fm.supNorm : fm.supDistance)(...parts.map((p) => expression(p)))),
  distances: (...parts) => explained(fm.distances(...parts.map((p) => expression(p)))),
  uniformfrom: (...parts) => explained(fm.uniformFrom(...parts.map((p) => expression(p)))),
  limitareas: (...parts) => explained(fm.limitAreas(...parts.map((p) => expression(p)))),
  mtest: (...parts) => explained(fm.mTest(...parts.map((p) => expression(p)))),
  bernstein: (e, n) => explained(fm.bernstein(expression(e), small(n))),
  contraction: (...parts) => explained(fm.contraction(...parts.map((p) => expression(p)))),
  picard: (e, a, b, n) => explained(fm.picard(expression(e), expression(a), expression(b), small(n))),
  seriessolve: (f, s, n) => explained(fm.seriesSolve(mx.vector(f), mx.vector(s), small(n))),
  blancmange: (x, n = null) => explained(fm.blancmange(expression(x), n && small(n))),
  choices: allChoices,
  orders: allOrders,
  multichoose: countedBy(ct.multichoose),
  pigeonhole: countedBy(ct.pigeonhole),
  derange: countedBy(ct.derange),
  surjections: countedBy(ct.surjections),
  stirling: countedBy(ct.stirling),
  bell: countedBy(ct.bell),
  partitions: countedBy(ct.partitions),
  catalan: countedBy(ct.catalan),
  change: (amount, coins) => explained(ct.change(whole(amount), coinsOf(coins))),
  unroll: (rule, starts, last, extra) => explained(ct.unroll(rowOf(rule), rowOf(starts), whole(last), orNull(extra))),
  recur: (rule, starts, extra) => explained(ct.recur(rowOf(rule), rowOf(starts), orNull(extra))),
  degseq: drawn(ne.degseq),
  adjmatrix: drawn(ne.adjmatrix, 'grid'),
  samenet,
  components: drawn(ne.components, 'sets'),
  bridges: drawn(ne.bridges, 'lines'),
  walks: between(ne.walks),
  hops,
  route: between(ne.route, 'way'),
  onestroke: drawn(ne.onestroke, 'way'),
  roundtrip: drawn(ne.roundtrip, 'way'),
  spantree: drawn(ne.spantree, 'lines'),
  treecount: drawn(ne.treecount),
  twoteams: drawn(ne.twoteams, 'sets'),
  matching: drawn(ne.matching, 'lines'),
  colors: drawn(ne.colors),
  planar: drawn(ne.planar),
  maxflow,
};

export const BY_NAME = new Map(TOOLS.map((t) => [t.name, t]));
export const NAMES = new Set(Object.keys(RUN));
/** The tools that take more than one value: a comma in them divides two values, also in `gcd(12,180)`. */
export const LISTS = new Set(TOOLS.filter((t) => t.most > 1).map((t) => t.name));

/** The tools that read an equation with y' in it. */
const EQUATIONS = ['dsolve', 'issolution', 'euler', 'rests', 'heun', 'midstep', 'rungekutta', 'backward', 'steprace', 'stepfit'];
/** The tools that read a statement, with letters that are true or false or with a letter to try numbers for. */
const LOGIC_TOOLS = [
  'truth',
  'equiv',
  'negate',
  'follows',
  'satisfy',
  'dnf',
  'cnf',
  'minimize',
  'forall',
  'exists',
  'relate',
  'optable',
  'isgroup',
  'members',
  'makes',
  'issubgroup',
  'subgroups',
  'cosets',
  'conjugates',
  'center',
  'commutes',
  'isnormal',
  'quotient',
  'whichgroup',
  'keepsrule',
  'kernel',
  'automorphisms',
  'orbits',
  'groupsize',
  'stabilizer',
  'patterns',
  'inventory',
  'cycleindex',
  'commutator',
  'farthest',
  'fewestmoves',
  'rubik',
  'ring',
  'zerodivisors',
  'idempotents',
  'gaussdivide',
  'gaussgcd',
  'gaussfactor',
  'twosquares',
  'polymod',
  'zerosmod',
  'dividemod',
  'gcdmod',
  'factormod',
  'irreducible',
  'irreducibles',
  'restring',
  'restinverse',
  'finitefield',
  'powertable',
  'restpower',
  'minpoly',
  'hamming',
  'code',
  'cycliccode',
  'checkbits',
  'repairbits',
  'reedsolomon',
  'rsrepair',
  'minimal',
  'rulerandcompass',
  'cardano',
  'splittypes',
  'galois',
  'solvable',
];
/** The tools that know the turns of Rubik's cube, where R' is the way back from R. */
const CUBE_TOOLS = ['orbits', 'groupsize', 'stabilizer', 'patterns', 'farthest', 'fewestmoves', 'rubik'];
const TAKES_TREES = new Set([
  ...LOGIC_TOOLS,
  'domain',
  'asymptotes',
  ...EQUATIONS,
  'column',
  'bysteps',
  'shorten',
  'compare',
  'tofraction',
  'walk',
  'gather',
  'signs',
  'opposite',
  'howfar',
  'percentof',
  'hundred',
  'afterpercent',
  'interest',
  'frombinary',
  'fewdigits',
]);

function call(t) {
  const [, name, ...args] = t;
  const tool = BY_NAME.get(name);
  const n = args.length;
  if (n < tool.least || n > tool.most) {
    throw new MathSyntaxError(`${name} got ${n} value${n === 1 ? '' : 's'}.`, { hint: `Write ${tool.call}, for example ${tool.example}.` });
  }
  if (!EQUATIONS.includes(name) && !CUBE_TOOLS.includes(name) && dq.hasMarks(t)) {
    throw new MathSyntaxError(`${name} can't read a derivative such as y'.`, { hint: 'For the derivative of a function, write diff(x^3).' });
  }
  let out;
  if (TAKES_TREES.has(name)) out = RUN[name](...args);
  else if (['terms', 'sum', 'product'].includes(name) && args[1][0] === 'sym' && toolWith(args[0], args[1])) out = oneByOne(name, ...args);
  else out = RUN[name](...args.map((t) => asExpr(valueOf(t))));
  return out instanceof Answer ? out : new Answer(out);
}

const WRITTEN = new Set(['num', 'add', 'neg', 'mul', 'div', 'pow', 'call']);

/** What another tool wrote in its own way, as an expression again. */
const asExpr = (v) => (Array.isArray(v) && WRITTEN.has(v[0]) ? fromTree(v) : v);

/** Whether a tool in the tree works on `letter`, as in `comb(5, k)`. It needs a number there. */
function toolWith(t, letter, inside = false) {
  const now = inside || isTool(t);
  return (now && same(t, letter)) || t.some((x) => Array.isArray(x) && toolWith(x, letter, now));
}

const put = (t, letter, v) => (same(t, letter) ? v : t.map((x) => (Array.isArray(x) ? put(x, letter, v) : x)));

/** The terms of a rule with a tool in it, each worked out with its number. */
function oneByOne(name, e, by, from, to) {
  const [a, b] = [from, to].map((t) => int(valueOf(t)));
  if (b < a && name === 'terms') throw new MathDomainError('The last number must not be below the first.');
  if (b - a >= BigInt(se.MAX_SHOWN)) throw new MathLimitError(`At most ${se.MAX_SHOWN} terms with a tool in them can be worked out.`);
  const found = [];
  for (let k = a; k <= b; k += 1n) found.push(expression(valueOf(put(e, by, treeOf(num(k))))));
  return name === 'terms' ? found : simplify(name === 'sum' ? add(...found) : mul(...found));
}

function compared({ op, left, right }) {
  if (op === '=' || op === '!=') return sameValue(left, right) === (op === '=');
  const gap = sameValue(left, right) ? 0 : evalf(sub(left, right));
  if (op === '<') return gap < 0;
  if (op === '>') return gap > 0;
  return op === '<=' ? gap <= 0 : gap >= 0;
}

/** The names of the constants in a tree, apart from what is inside a tool. */
function constants(t) {
  if (t[0] === 'const') return [t[1]];
  return isTool(t) ? [] : t.filter(Array.isArray).flatMap(constants);
}

function work(t) {
  const [kind] = t;
  if (isTool(t)) return call(t);
  if (dq.hasMarks(t)) return explained(dq.dsolve(...(kind === 'seq' ? t.slice(1) : [t])));
  if (kind === 'seq') {
    if (t.slice(1).every((x) => x[0] === 'rel')) return solveTool(...t.slice(1).map(valueOf));
    throw new MathSyntaxError('Type one thing at a time.', { hint: 'For a list, use brackets: [1, 2, 3].' });
  }
  if (isCompound(t) && (kind !== 'rel' || t[1].includes(' '))) return compound(t, null);
  if (kind === 'rel') {
    const rel = valueOf(t);
    return letters(rel.left).length || letters(rel.right).length ? solveTool(rel) : new Answer(compared(rel));
  }
  if (lo.LOGIC.includes(kind)) return explained(lo.tableOf(t));
  if (kind === 'pm') return new Answer([['neg', t[2]], t[2]].map((side) => simplify(numberOf(['add', t[1], side]))));
  const v = valueOf(t);
  const endless = isExpr(v) && (has(v, '#inf') ? v.key !== '#inf' && v.key !== al.NEG_INF.key : isNum(v) && constants(t).includes('inf'));
  if (endless) throw new MathDomainError('Infinity is not a number you can calculate with.', { hint: 'Use it in limit, integrate or sum.' });
  const out = shorten(v);
  const a = out instanceof Answer ? out : new Answer(out);
  return a.steps.length ? a : byHand(t, a);
}

const MAX_PARTS = 4000;

/** The functions a line defines, such as f(x) = 2x + 1, and their use in the rest of it. */
class Functions {
  constructor() {
    this.known = new Map(); // name: [letter, tree]
    this.parts = 0;
  }

  read(text) {
    for (const name of 'FGHfgh') {
      if (this.known.size && !this.known.has(name) && new RegExp(`(?<![A-Za-z])${name} ?\\(`).test(text)) {
        throw new MathDomainError(`Nothing says what ${name} does.`, { hint: `Define it first, such as ${name}(x) = x + 1.` });
      }
    }
    const names = [...this.known.keys()].flatMap((n) => ['', 'inverse', 'prime', 'primeprime', 'primeprimeprime'].map((more) => n + more));
    const line = plainInput(text, true, LISTS).replace(SLOPE, (m, name, marks) => name + 'prime'.repeat(marks.length));
    return parse(line.replace(BACK, '$1inverse'), new Set([...NAMES, ...names]), { lists: LISTS });
  }

  define(name, x, body) {
    this.known.set(name, [x, ['word', 'undefined']]);
    const t = this.read(body);
    const isUsed = (u) => (u[0] === 'call' && u[1].replace(/inverse|prime/g, '') === name) || u.some((v) => Array.isArray(v) && isUsed(v));
    if (isUsed(t)) throw new MathDomainError(`${name} can't be defined by itself.`);
    this.known.set(name, [x, this.putIn(t)]);
  }

  count() {
    this.parts += 1;
    if (this.parts > MAX_PARTS) throw new MathLimitError('With the functions put in, that is too long.');
  }

  /** The tree with every f(...) replaced by what f does. */
  putIn(t) {
    this.count();
    const name = t[0] === 'call' ? t[1] : '';
    const found = this.known.get(name.replace(/inverse|prime/g, ''));
    if (!found) return t.map((x) => (Array.isArray(x) ? this.putIn(x) : x));
    if (t.length !== 3) throw new MathSyntaxError('A function takes one value here, such as f(3).');
    let [x, body] = found;
    if (name.endsWith('prime')) {
      let slope = numberOf(body);
      for (let k = 1; k < name.length; k += 5) slope = simplify(ca.diff(slope, x));
      body = treeOf(slope);
    } else if (name.length > 1) {
      const back = undoFunction(numberOf(body)).value;
      if (!isExpr(back)) {
        throw new MathDomainError(`${name[0]} has no inverse function: it takes different numbers to the same place.`, {
          hint: 'Two numbers that go to the same place have no single way back.',
        });
      }
      const place = numberOf(this.putIn(t[2]));
      const from = simplify(subs(back, { [x]: place }));
      if (!letters(place).length && !sameValue(subs(numberOf(body), { [x]: from }), place)) {
        throw new MathDomainError(`${name[0]} never gives ${say(place)}, so there is no way back from it.`);
      }
      body = treeOf(back);
    }
    return this.replace(body, x, this.putIn(t[2]));
  }

  replace(t, x, value) {
    this.count();
    if (t[0] === 'sym' && t[1] === x) return value;
    return t.map((y) => (Array.isArray(y) ? this.replace(y, x, value) : y));
  }
}

/** `text` at the commas and semicolons that are outside every bracket. */
function piecesOf(text) {
  const out = [''];
  let depth = 0;
  for (const ch of text) {
    depth += Number('([{'.includes(ch)) - Number(')]}'.includes(ch));
    if ((ch === ',' || ch === ';') && depth === 0) out.push('');
    else out[out.length - 1] += ch;
  }
  return out;
}

/** A line such as `f(x) = 2x + 1, f(3)`: what was typed, and what is asked with the functions put in. Null when it defines none. */
export function withFunctions(text) {
  if (typeof text !== 'string' || text.length > MAX_MATH || !DEFINES.test(text)) return null;
  const fs = new Functions();
  const pieces = piecesOf(plainInput(text, true, LISTS));
  const typed = [];
  for (let m = DEFINES.exec(pieces[0]); m && !fs.known.has(m[1]); m = pieces.length ? DEFINES.exec(pieces[0]) : null) {
    fs.define(m[1], m[2], m[3]);
    typed.push(['rel', '=', ['call', m[1], ['sym', m[2]]], fs.known.get(m[1])[1]]);
    pieces.shift();
  }
  if (!pieces.length) return { typed: typed.length > 1 ? ['seq', ...typed] : typed[0], asked: null, t: typed.at(-1)[3], last: typed.at(-1)[2] };
  const asked = fs.read(pieces.join(','));
  return { typed: ['seq', ...typed, asked], asked, t: fs.putIn(asked) };
}

function workWithFunctions({ typed, asked, t, last }) {
  const a = work(t);
  if (!asked) {
    const [, name, [, x]] = last;
    a.note ||= `Say what you want to know about it: ${name}(3), ${name}(${x}) = 5, or domain(${name}(${x})).`;
  } else if (!same(t, asked) && t[0] !== 'word' && !isTool(t)) a.steps = [['Put in what the function does.', t], ...a.steps];
  return result(typed, a);
}

/** Lines as people say them: `15% of 80`, `3/4 of 60` and `12 : 18`. */
const SAID = [
  [/^\s*([\d.]+(?: +\d+\/\d+)?) *% +of +([\d.]+)\s*$/, 'percentof'],
  [/^\s*((?:\d+ +)?\d+\/\d+) +of +([\d.]+)\s*$/, 'partof'],
];

/** A line as people say it, written with a tool. */
export function asSaid(text) {
  for (const [shape, tool] of SAID) {
    const found = shape.exec(text);
    if (found) return `${tool}(${found[1]}, ${found[2]})`;
  }
  if (text.includes(':') && /^[\d\s.:/]+$/.test(text)) return `ratio(${text.split(':').join(', ')})`;
  return text.replace(/% +of +/g, '%*');
}

/**
 * Work out one line: a tool, an equation to solve, or an expression to simplify.
 * A line can define functions first: `f(x) = 2x + 1, f(3)`.
 */
export function run(line) {
  const text = typeof line === 'string' ? asSaid(line) : line;
  const found = withFunctions(text);
  if (found) return workWithFunctions(found);
  const t = parse(text, NAMES, { lists: LISTS });
  tries = 0;
  return result(t, work(t));
}

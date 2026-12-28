/**
 * Directions that a matrix only stretches, and what they're good for: powers,
 * steady states, motion, and the best small picture of a table. Mirrors
 * src/sparkquill/mathkit/stretches.py. Every function that is exported gives
 * back [value, steps, note, table].
 */
import { MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { factorPoly, numberTree, polyOf, simplify } from './algebra.js';
import { diff } from './calculus.js';
// prettier-ignore
import { E, Expr, HALF, I, ONE, ZERO, add, decimal, div, evalf, fn, isInt, isZero, letters, mul, neg, num, power, sub, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import * as pp from './perpendicular.js';
import { count, onlyNumbers, row, say, table, weights, whole } from './spans.js';
import { toText } from './syntax.js';

const BIG = 6; // eigenvalues are worked out exactly up to this size
const DIGITS = 6;
const MANY = 200;

const is = (name, thing) => ['rel', '=', ['sym', name], thing];
const allOf = (vs) => (vs.length === 1 ? vs[0] : ['seq', ...vs]);
const lessOnDiagonal = (m, v) => m.map((r, i) => r.map((a, j) => (i === j ? mx.tidy(sub(a, v)) : a)));
const isFraction = (e) => e.kind === 'n';
const listed = (words) => (words.length === 1 ? words[0] : `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`);

/** The same direction without fractions, if there are no roots or letters in it. */
const neat = (v) => (v.every(isFraction) ? whole(v) : v.map(simplify));

// --- eigenvalues ------------------------------------------------------------

/** The complex eigenvalues that can be written exactly, as the part without i and the one with it. */
function pairsWithI(m) {
  const ps = polyOf(mx.charpoly(m), 'x');
  const out = [];
  for (const [f] of ps ? factorPoly(ps)[1] : []) {
    if (f.length !== 3) continue;
    const [c, b, a] = f.map((v) => num(v));
    const under = sub(mul(num(4), a, c), mul(b, b));
    if (under.args[0].sign <= 0) continue;
    out.push([div(neg(b), mul(num(2), a)), simplify(div(power(under, HALF), mul(num(2), a)))]);
  }
  return out;
}

const withI = (real, im) => [im, neg(im)].map((c) => say(add(real, mul(c, I))));

function foundIn(m) {
  const out = mx.eigen(m).map(([v, k, vs]) => [v, k, vs.map(neat)]);
  return out.some(([v]) => letters(v).length) ? out : out.sort((a, b) => evalf(a[0]) - evalf(b[0]));
}

/** An eigenvalue as a tree. The rounded ones are the ones without vectors. */
const valueTree = (v, vs) => (vs.length ? treeOf(v) : numberTree(decimal(evalf(v))));

export function eigen(matrix) {
  const m = mx.check(matrix, true);
  const p = mx.charpoly(m);
  const taken = m.map((r, i) => r.map((a, j) => (i === j ? sub(a, sym('x')) : a)));
  const steps = [
    ['Take x away from each number on the diagonal.', table(taken)],
    [
      `This matrix loses a direction only if its determinant is 0${m.length % 2 ? ', here with all signs changed' : ''}.`,
      ['rel', '=', treeOf(p), treeOf(ZERO)],
    ],
  ];
  const found = foundIn(m);
  const hasLetters = m.some((r) => r.some((e) => letters(e).length));
  const pairs = hasLetters ? [] : pairsWithI(m).flatMap((pair) => withI(...pair));
  if (!found.length) {
    const note = 'This matrix has no real eigenvalues.';
    return [['word', 'none'], steps, pairs.length ? `${note} The complex ones are ${listed(pairs)}.` : note];
  }
  steps.push(['Solve this equation. These are the eigenvalues.', ['group', '{', '}', ...found.map(([v, , vs]) => valueTree(v, vs))]]);
  for (const [v, , vs] of found) {
    if (!vs.length) continue;
    const words = `For ${say(v)}: take it away on the diagonal, and find what this matrix sends to zero.`;
    steps.push([words, ['seq', table(lessOnDiagonal(m, v)), ...vs.map(row)]]);
  }
  const notes = pairs.length ? [`It also has the complex eigenvalues ${listed(pairs)}.`] : [];
  if (found.some(([, , vs]) => !vs.length)) notes.push('Some values are rounded, so they come without vectors.');
  const rows = found.map(([v, k, vs]) => [toText(valueTree(v, vs)), String(k), vs.map((w) => toText(row(w))).join('; ') || '-']);
  const value = found.map(([v, , vs]) => (vs.length ? v : valueTree(v, vs)));
  return [value, steps, notes.join(' '), { head: ['value', 'times', 'vectors'], rows }];
}

function numbers(matrix) {
  const m = mx.check(matrix, true);
  onlyNumbers(...m);
  return m;
}

/** As many [eigenvalue, eigenvector] as the matrix has rows, or an error that says what is missing. */
function complete(m) {
  const found = foundIn(m);
  if (found.some(([, , vs]) => !vs.length)) {
    throw new MathUnsolvedError("The eigenvalues of this matrix can't be written exactly.", { hint: 'eigen gives them as decimals.' });
  }
  const ways = found.flatMap(([v, , vs]) => vs.map((w) => [v, w]));
  if (ways.length >= m.length) return ways;
  if (found.reduce((sum, [, k]) => sum + k, 0) < m.length) {
    const hint = 'eigen shows them.';
    throw new MathUnsolvedError("Some eigenvalues of this matrix are complex, so there aren't enough real directions.", { hint });
  }
  throw new MathUnsolvedError(`This matrix has only ${count(ways.length, 'independent eigenvector')}, and it needs ${m.length}.`);
}

/** Every vector with the matrix used on it: the value times the vector is this. */
const stretched = (ways) => ['seq', ...ways.map(([v, w]) => ['rel', '=', ['mul', treeOf(v), row(w)], row(w.map((e) => mx.tidy(mul(v, e))))])];

const diagonal = (values, zero = ZERO) => values.map((v, i) => values.map((_, j) => (i === j ? v : zero)));

/** P, D and the inverse of P, the eigenvalues, and the steps. */
function piecesOf(m) {
  const ways = complete(m);
  const p = mx.transpose(ways.map(([, w]) => w));
  const values = ways.map(([v]) => v);
  const d = diagonal(values);
  const steps = [
    ['Find the eigenvalues, and a vector for each one.', stretched(ways)],
    ['Write the vectors as the columns of P.', is('P', table(p))],
    ['Write the eigenvalues on the diagonal of D, in the same order.', is('D', table(d))],
  ];
  return { p, d, values, back: mx.inverse(p), steps };
}

/** A matrix as P*D*P^-1, where D only stretches. */
export function diagonalize(matrix) {
  const { p, d, back, steps } = piecesOf(numbers(matrix));
  const words = 'This is the inverse of P. It turns a vector into its numbers along these directions.';
  return [['seq', table(p), table(d)], [...steps, [words, table(back)]], 'P times D times the inverse of P is the matrix.'];
}

// --- powers -----------------------------------------------------------------

/** The eigenvalue of a 2 by 2 matrix that has only one direction, or null. */
function repeated(m) {
  const found = m.length === 2 ? foundIn(m) : [];
  return found.length === 1 && found[0][1] === 2 && found[0][2].length === 1 ? found[0][0] : null;
}

/** A power of a matrix, also with a letter as the exponent. */
export function matpower(matrix, n) {
  const m = numbers(matrix);
  if (!(n instanceof Expr)) throw new MathSyntaxError('The exponent is a number or a letter.', { hint: 'Write matpower([[4, 1], [2, 3]], n).' });
  if (!letters(n).length) {
    if (!isInt(n)) throw new MathUnsolvedError('The exponent is a whole number or a letter.');
    return [mx.matPow(m, Number(n.args[0].n)), [], ''];
  }
  const one = repeated(m);
  if (one) return shearPower(m, one, n);
  const { p, back, values, steps } = piecesOf(m);
  const high = values.map((v) => (isZero(v) ? ZERO : power(v, n)));
  const parts = partsOf(m, p, back, values);
  const out = m.map((r, i) => r.map((_, j) => add(...parts.map((part, k) => mul(part[i][j], high[k])))));
  steps.push(
    ['In a power, every P^-1 meets the next P, and they cancel. Only D gets the exponent.', table(diagonal(high))],
    ['Multiply P, this power and the inverse of P.', table(out)],
  );
  return [out, steps, values.some(isZero) ? 'One eigenvalue is 0, so this holds from the first power on.' : ''];
}

/** What each direction adds to the matrix, for a stretch by 1. */
function partsOf(m, p, back, values) {
  if (m.length === 2 && !isZero(sub(...values))) {
    return [values, [...values].reverse()].map(([v, w]) => mx.scale(div(ONE, sub(v, w)), lessOnDiagonal(m, w)));
  }
  return m.map((_, k) => p.map((r) => back[k].map((e) => mx.tidy(mul(r[k], e)))));
}

function shearPower(m, v, n) {
  const rest = lessOnDiagonal(m, v);
  const words = `The only eigenvalue is ${say(v)}, with one direction. Split the matrix into ${say(v)} times the identity and a rest.`;
  const steps = [
    [words, is('R', table(rest))],
    ['The square of the rest is zero, so only two terms of the power are left.', null],
  ];
  if (isZero(v)) return [diagonal([ZERO, ZERO]), steps, 'This holds from the second power on.'];
  const once = mul(n, power(v, sub(n, ONE)));
  const out = rest.map((r, i) => r.map((e, j) => simplify(add(i === j ? power(v, n) : ZERO, mul(once, e)))));
  return [out, [...steps, ['The power of the value times the identity, plus n times one power less times the rest.', table(out)]], ''];
}

const total = (values) => values.reduce((sum, v) => sum + v, 0);
const clean = (v) => (Math.abs(v) < 1e-9 ? '0' : decimal(v, DIGITS));
const textOf = (w) => `[${w.map(clean).join(', ')}]`;
const largest = (w) => w.reduce((best, e) => (Math.abs(e) > Math.abs(best) * (1 + 1e-12) ? e : best), w[0]);

/** The largest eigenvalue by using the matrix again and again. */
export function powermethod(matrix, start, steps = null) {
  const [m, v] = [numbers(matrix), mx.vector(start)];
  mx.sameLength(m, v);
  onlyNumbers(v);
  let times = 10;
  if (steps !== null) times = steps instanceof Expr && isInt(steps) ? Number(steps.args[0].n) : 0;
  if (times < 1 || times > MANY) {
    throw new MathSyntaxError(`The number of steps is a whole number from 1 to ${MANY}.`, { hint: 'Write powermethod([[4, 1], [2, 3]], [1, 0], 10).' });
  }
  const a = m.map((r) => r.map((e) => evalf(e)));
  let w = v.map((e) => evalf(e));
  const rows = [['0', textOf(w), '-']];
  let [factor, before] = [0, 0];
  for (let k = 1; k <= times; k++) {
    const now = a.map((r) => total(r.map((x, i) => x * w[i])));
    [before, factor] = [factor, largest(now)];
    if (factor === 0) throw new MathDomainError('This start is sent to zero.', { hint: 'Take another start.' });
    w = now.map((e) => e / factor);
    rows.push([String(k), textOf(w), decimal(factor, DIGITS)]);
  }
  const every = Math.max(1, Math.ceil(times / 10));
  const settled = Math.abs(factor - before) <= 1e-6 * Math.abs(factor);
  const note = settled ? "The factor has settled down. It's the eigenvalue with the largest size." : "The factor hasn't settled down yet.";
  const words = 'Use the matrix, and divide by the number with the largest size. Do it again and again.';
  const shown = rows.filter((_, k) => k % every === 0 || k === rows.length - 1);
  return [factor, [[words, null]], note, { head: ['step', 'vector', 'factor'], rows: shown }];
}

const addToOne = (rows) => rows.every((r) => isZero(sub(add(...r), ONE)));

/** The shares that stay as they are, for a table of moves whose columns add up to 1. */
export function steady(matrix) {
  const m = numbers(matrix);
  if (m.some((r) => r.some((e) => evalf(e) < 0))) throw new MathDomainError("A share can't be negative.");
  if (!addToOne(mx.transpose(m))) {
    const swap = 'Here the rows do. Use transpose to turn them into columns.';
    throw new MathDomainError('Every column has to add up to 1.', { hint: addToOne(m) ? swap : 'A column says where everything from one place goes.' });
  }
  const rest = lessOnDiagonal(m, ONE);
  const ways = mx.nullspace(rest);
  if (ways.length > 1) {
    throw new MathUnsolvedError(`There are ${ways.length} places or groups that nothing leaves, so the end depends on the start.`);
  }
  const one = neat(ways[0]);
  const sum = mx.tidy(add(...one));
  const out = one.map((e) => mx.tidy(div(e, sum)));
  const steps = [
    ['Nothing changes if the matrix sends the shares to themselves. Take 1 away on the diagonal.', table(rest)],
    ['Find what this matrix sends to zero.', row(one)],
    ['Divide by the sum, so that the shares add up to 1.', row(out)],
  ];
  const note = settles(m)
    ? 'From every start, the shares come closer and closer to these.'
    : 'From other starts the shares go round and round, and never settle down.';
  return [out, steps, note];
}

/** Whether some power has a row without zeros. */
function settles(m) {
  const can = m.map((r) => r.map((e) => !isZero(e)));
  let now = can;
  for (let k = 0; k < m.length ** 2; k++) {
    if (now.some((r) => r.every(Boolean))) return true;
    const last = now;
    now = last.map((r) => r.map((_, j) => r.some((yes, i) => yes && can[i][j])));
  }
  return false;
}

/** The motion x' = M*x from a start. */
export function dsystem(matrix, start) {
  const [m, v] = [numbers(matrix), mx.vector(start)];
  mx.sameLength(m, v);
  onlyNumbers(v);
  const t = sym('t');
  const grow = (c) => power(E, mul(c, t));
  const apply = (a) => a.map((r) => mx.dot(r, v));
  const pairs = m.length === 2 ? pairsWithI(m) : [];
  if (pairs.length) {
    const [real, im] = pairs[0];
    const side = apply(lessOnDiagonal(m, real)).map((e) => mx.tidy(div(e, im)));
    const angle = mul(im, t);
    const out = v.map((a, i) => simplify(mul(grow(real), add(mul(a, fn('cos', angle)), mul(side[i], fn('sin', angle))))));
    const steps = [
      [`The eigenvalues are ${listed(withI(real, im))}, so the motion turns.`, null],
      [`Take ${say(real)} away on the diagonal, use this matrix on the start, and divide by ${say(im)}.`, row(side)],
      [`The start goes with cos(${say(angle)}), and this vector with sin(${say(angle)}).`, row(out)],
    ];
    return [out, steps, fate([real], true)];
  }
  const one = repeated(m);
  if (one) {
    const push = apply(lessOnDiagonal(m, one));
    const out = v.map((a, i) => simplify(mul(grow(one), add(a, mul(push[i], t)))));
    const steps = [
      [`The only eigenvalue is ${say(one)}, with one direction.`, null],
      ['Take it away on the diagonal, and use this matrix on the start.', row(push)],
      ['The motion is the start plus t times this vector, all times the power of e.', row(out)],
    ];
    return [out, steps, fate([one], !push.every(isZero))];
  }
  const ways = complete(m);
  const parts = weights(
    v,
    ways.map(([, w]) => w),
  )[0];
  const used = ways.map(([value, w], k) => [value, w, parts[k]]).filter(([, , c]) => !isZero(c));
  const out = v.map((_, i) => simplify(add(...used.map(([value, w, c]) => mul(c, w[i], grow(value))))));
  const steps = [
    ['Find the eigenvalues, and a vector for each one.', stretched(ways)],
    ['Mix the start from these vectors. These are the weights.', row(parts)],
    ['Along each vector, the motion only grows or shrinks, with e to the eigenvalue times t. Add the pieces.', row(out)],
  ];
  return [
    out,
    steps,
    used.length
      ? fate(
          used.map(([value]) => value),
          false,
        )
      : 'It never moves.',
  ];
}

function fate(rates, moves) {
  const top = Math.max(...rates.map((r) => evalf(r)));
  if (top > 0) return 'It gets further and further away.';
  if (top < 0) return 'It goes back to zero.';
  if (moves) return rates.length === 1 && isZero(rates[0]) ? 'It goes round for ever.' : 'It stays in reach.';
  return rates.every(isZero) ? 'It never moves.' : 'It settles down, but not at zero.';
}

// --- symmetric matrices -----------------------------------------------------

/** Eigenvalues and unit vectors of a symmetric matrix as decimals, the largest first. */
function jacobi(s) {
  const n = s.length;
  const a = s.map((r) => [...r]);
  const v = s.map((r, i) => r.map((_, j) => (i === j ? 1 : 0)));
  const size = total(a.flat().map((e) => e * e));
  const beside = () => total(a.flatMap((r, p) => r.slice(p + 1).map((e) => e * e)));
  for (let round = 0; round < 60 && beside() > 1e-30 * size; round++) {
    for (let p = 0; p < n; p++) {
      for (let q = p + 1; q < n; q++) {
        if (a[p][q] === 0) continue;
        const half = (a[q][q] - a[p][p]) / (2 * a[p][q]);
        const t = (half >= 0 ? 1 : -1) / (Math.abs(half) + Math.sqrt(half * half + 1));
        const c = 1 / Math.sqrt(t * t + 1);
        const d = t * c;
        const spin = (x, y) => [c * x - d * y, d * x + c * y];
        for (const r of a) [r[p], r[q]] = spin(r[p], r[q]);
        for (let k = 0; k < n; k++) [a[p][k], a[q][k]] = spin(a[p][k], a[q][k]);
        for (const r of v) [r[p], r[q]] = spin(r[p], r[q]);
      }
    }
  }
  return a.map((r, k) => [r[k], forward(v.map((w) => w[k]))]).sort((x, y) => y[0] - x[0]);
}

/** The one of the two directions whose first number is positive. */
const forward = (w) => ((w.find((e) => Math.abs(e) > 1e-9) ?? 1) < 0 ? w.map((e) => -e) : w);

/**
 * Eigenvalues and perpendicular vectors of a symmetric matrix, the largest
 * first, and whether they are exact. Exact vectors have no roots and any
 * length. Decimal ones have the length 1.
 */
function spreadOf(s) {
  if (s.length <= BIG && s.flat().every(isFraction)) {
    const found = mx.eigen(s);
    if (found.every(([v, , vs]) => vs.length && isFraction(v))) {
      found.sort((x, y) => evalf(y[0]) - evalf(x[0]));
      return [found.flatMap(([v, , vs]) => pp.straighten(vs)[0].map((w) => [v, neat(w)])), true];
    }
  }
  return [jacobi(s.map((r) => r.map((e) => evalf(e)))), false];
}

const figure = (v) => numberTree(clean(v));
const figures = (w) => ['group', '[', ']', ...w.map(figure)];
const figureTable = (m) => ['group', '[', ']', ...m.map(figures)];

function unit(w) {
  const size = mx.norm(w);
  return w.map((e) => mx.tidy(div(e, size)));
}

const ROUNDED = 'The eigenvalues have no simple form, so these are decimals.';

/** A symmetric matrix as Q*D*Q^T, with perpendicular unit vectors in Q. */
export function spectral(matrix) {
  const m = numbers(matrix);
  if (m.some((r, i) => r.some((e, j) => j < i && !isZero(sub(e, m[j][i]))))) {
    throw new MathDomainError("This matrix isn't symmetric.", { hint: 'Use diagonalize, or svd, which works for every matrix.' });
  }
  const [found, exact] = spreadOf(m);
  found.reverse();
  const [values, ways] = [found.map(([v]) => v), found.map(([, w]) => w)];
  const q = exact ? table(mx.transpose(ways.map(unit))) : figureTable(mx.transpose(ways));
  const d = exact ? table(diagonal(values)) : figureTable(diagonal(values, 0));
  const right = () => ['The matrix is symmetric, so its eigenvectors can be chosen with right angles between them.', ['seq', ...ways.map(row)]];
  const steps = [
    exact ? right() : [ROUNDED, null],
    ['Divide each vector by its length. These are the columns of Q.', is('Q', q)],
    ['The eigenvalues are on the diagonal of D.', is('D', d)],
  ];
  return [['seq', q, d], steps, 'Q times D times the transpose of Q is the matrix.'];
}

/** The symmetric matrix of an expression in which every term has the degree 2, and its signs. */
export function quadform(e) {
  const names = e instanceof Expr ? letters(e) : [];
  const hint = 'Write quadform(5x^2 + 4x*y + 2y^2).';
  if (names.length < 1 || names.length > BIG) throw new MathSyntaxError(`This needs an expression with 1 to ${BIG} letters.`, { hint });
  const m = names.map((a) => names.map((b) => mx.tidy(mul(HALF, diff(diff(e, a), b)))));
  const back = add(...names.flatMap((a, i) => names.map((b, j) => mul(m[i][j], sym(a), sym(b)))));
  if (m.flat().some((v) => letters(v).length) || !isZero(sub(e, back))) {
    throw new MathUnsolvedError('Every term has to be a number times a square or times two letters.', { hint });
  }
  const [found, exact] = spreadOf(m);
  const values = found.map(([v]) => (exact ? evalf(v) : v));
  const edge = 1e-9 * Math.max(...values.map(Math.abs));
  const [up, down] = [values.some((v) => v > edge), values.some((v) => v < -edge)];
  let note = `It's ${up ? 'positive' : 'negative'} everywhere except at 0.`;
  if (up && down) note = "It's positive in some directions and negative in others: a saddle.";
  else if (values.some((v) => Math.abs(v) <= edge)) note = `It's never ${up ? 'negative' : 'positive'}, but it's 0 along a whole direction.`;
  const order = names.join(', ');
  const steps = [
    [`The numbers in front of the squares go on the diagonal, in the order ${order}. The others are split into two halves.`, table(m)],
    ['The eigenvalues tell the signs.', ['group', '{', '}', ...found.map(([v]) => (exact ? treeOf(v) : figure(v)))]],
  ];
  return [m, steps, note];
}

// --- singular values --------------------------------------------------------

/** The eigenvalues above zero of A^T*A with their vectors, whether they are exact, and A^T*A. */
function singular(m) {
  if (m.flat().every(isZero)) throw new MathDomainError('This matrix has only zeros in it.');
  const square = mx.matMul(mx.transpose(m), m);
  const [found, exact] = spreadOf(square);
  return [found.slice(0, mx.rref(m)[1].length), exact, square];
}

function tableOfNumbers(matrix) {
  const m = mx.check(matrix);
  onlyNumbers(...m);
  return m;
}

const applyFloat = (m, w) => m.map((r) => total(r.map((e, i) => evalf(e) * w[i])));

/** Any matrix as U*S*V^T: a turn, a stretch along the axes, and another turn. */
export function svd(matrix) {
  const m = tableOfNumbers(matrix);
  const [found, exact, square] = singular(m);
  const roots = found.map(([v]) => (exact ? power(v, HALF) : Math.sqrt(v)));
  const right = found.map(([, w]) => (exact ? unit(w) : w));
  const show = exact ? table : figureTable;
  const left = exact ? right.map((w, k) => m.map((r) => mx.tidy(div(mx.dot(r, w), roots[k])))) : right.map((w, k) => applyFloat(m, w).map((e) => e / roots[k]));
  const [u, s, v] = [show(mx.transpose(left)), show(diagonal(roots, exact ? ZERO : 0)), show(mx.transpose(right))];
  const steps = [
    ['Multiply the transpose by the matrix. The result is symmetric.', table(square)],
    ...(exact ? [] : [[ROUNDED, null]]),
    ['Find its eigenvalues above 0. Their roots are the singular values.', ['seq', ...found.map(([e]) => (exact ? treeOf(e) : figure(e)))]],
    ['The singular values go on the diagonal of S, the largest first.', is('S', s)],
    ['The unit eigenvectors are the columns of V.', is('V', v)],
    ['Use the matrix on each of them, and divide by the singular value. These are the columns of U.', is('U', u)],
  ];
  return [['seq', u, s, v], steps, 'U times S times the transpose of V is the matrix.'];
}

/** The matrix with this rank that comes closest. */
export function lowrank(matrix, k) {
  const m = tableOfNumbers(matrix);
  const n = k instanceof Expr && isInt(k) ? Number(k.args[0].n) : 0;
  if (n < 1 || n > mx.MAX_SIZE) {
    throw new MathSyntaxError('The rank is a whole number, and at least 1.', { hint: 'Write lowrank([[1, 2], [2, 3]], 1).' });
  }
  const [found, exact] = singular(m);
  if (n >= found.length) return [m, [], `The rank of this matrix is ${found.length}, so nothing changes.`];
  const keep = found.slice(0, n).map(([, w]) => w);
  const piece = (w) => m.map((r) => w.map((e) => mx.tidy(div(mul(mx.dot(r, w), e), mx.dot(w, w)))));
  const parts = keep.map((w) => (exact ? piece(w) : applyFloat(m, w).map((a) => w.map((e) => a * e))));
  const sum = (list) => (exact ? mx.tidy(add(...list)) : total(list));
  const out = m.map((r, i) => r.map((_, j) => sum(parts.map((p) => p[i][j]))));
  const show = exact ? table : figureTable;
  const sizes = found.map(([v]) => (exact ? evalf(v) : v));
  const steps = [
    ...(exact ? [] : [[ROUNDED, null]]),
    ['These are the squares of the singular values.', ['seq', ...found.map(([v]) => (exact ? treeOf(v) : figure(v)))]],
    ['Keep only the largest ones, with these directions.', allOf(keep.map(exact ? row : figures))],
    [
      "For each direction, multiply the matrix by the vector, and each result by the vector's numbers, divided by the square of its length.",
      allOf(parts.map(show)),
    ],
    ...(n > 1 ? [['Add these matrices.', show(out)]] : []),
  ];
  const gone = exact ? say(add(...found.slice(n).map(([v]) => v))) : decimal(total(sizes.slice(n)), DIGITS);
  const share = decimal((100 * total(sizes.slice(0, n))) / total(sizes), 4);
  return [exact ? out : show(out), steps, `It keeps ${share}% of the sum of all squares. The squares of the gaps add up to ${gone}.`];
}

/** The directions in which a cloud of points is widest. */
export function pca(points) {
  const rows = tableOfNumbers(points);
  const n = rows.length;
  if (n < 2) throw new MathShapeError('This needs at least two points.', { hint: 'Write pca([1, 2], [2, 4], [3, 5]).' });
  const middle = mx.transpose(rows).map((c) => mx.tidy(div(add(...c), num(n))));
  const moved = rows.map((r) => r.map((e, i) => mx.tidy(sub(e, middle[i]))));
  if (moved.flat().every(isZero)) throw new MathDomainError("All the points are the same, so there's no direction.");
  const cov = mx.scale(div(ONE, num(n - 1)), mx.matMul(mx.transpose(moved), moved));
  const [all, exact] = spreadOf(cov);
  const found = all.slice(0, mx.rref(moved)[1].length);
  const ways = found.map(([, w]) => (exact ? unit(w) : w));
  const sizes = found.map(([v]) => (exact ? evalf(v) : v));
  const words = `Multiply the transpose of this table by the table, and divide by ${n - 1}. These are the variances and covariances.`;
  const last = () => ['Find the eigenvectors, the one with the largest eigenvalue first.', ['seq', ...found.map(([, w]) => row(w))]];
  const steps = [
    ['Find the mean of each column.', row(middle)],
    ['Take it away from every point.', table(moved)],
    [words, table(cov)],
    exact ? last() : [ROUNDED, null],
  ];
  const lines = found.map(([v], k) => [
    exact ? toText(row(ways[k])) : textOf(ways[k]),
    exact ? say(v) : clean(v),
    `${decimal((100 * sizes[k]) / total(sizes), 4)}%`,
  ]);
  const info = { head: ['direction', 'variance', 'share'], rows: lines };
  return [exact ? ways : figureTable(ways), steps, `The first direction holds ${lines[0][2]} of the spread.`, info];
}

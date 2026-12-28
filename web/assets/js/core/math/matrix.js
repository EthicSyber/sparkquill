/**
 * Vectors and matrices with exact entries: a vector is a list of expressions
 * and a matrix a list of rows. Mirrors src/sparkquill/mathkit/matrix.py.
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { factorPoly, numberTree, polyOf, simplify, solve } from './algebra.js';
// prettier-ignore
import { Expr, HALF, MINUS, ONE, ZERO, add, decimal, evalf, expand, fn, fromTree, has, isZero, letters, mul, neg, num, power, sub,
  sym } from './expr.js';

export const MAX_SIZE = 12;

export function check(m, square = false) {
  if (!Array.isArray(m) || !m.length || !m.every((r) => Array.isArray(r) && r.length)) {
    throw new MathShapeError('That is not a matrix.', { hint: 'Write one as rows in brackets: [[1, 2], [3, 4]].' });
  }
  if (m.some((r) => r.length !== m[0].length)) throw new MathShapeError('Every row of a matrix needs the same number of values.');
  if (m.length > MAX_SIZE || m[0].length > MAX_SIZE) throw new MathLimitError(`A matrix can have at most ${MAX_SIZE} rows and columns here.`);
  if (m.some((r) => r.some((v) => !(v instanceof Expr)))) throw new MathShapeError('The values of a matrix must be numbers or expressions.');
  if (square && m.length !== m[0].length) throw new MathShapeError(`This needs a square matrix, and yours is ${m.length} by ${m[0].length}.`);
  return m;
}

export function vector(v) {
  if (!Array.isArray(v) || !v.length || !v.every((a) => a instanceof Expr)) {
    throw new MathShapeError('That is not a vector.', { hint: 'Write one in brackets: [1, 2, 3].' });
  }
  return v;
}

export function sameLength(a, b) {
  if (a.length !== b.length) throw new MathShapeError(`Both need the same number of values, and yours have ${a.length} and ${b.length}.`);
}

export function identity(n) {
  if (n < 1 || n > MAX_SIZE) throw new MathLimitError(`The size must be from 1 to ${MAX_SIZE}.`);
  return Array.from({ length: n }, (_, i) => Array.from({ length: n }, (__, j) => (i === j ? ONE : ZERO)));
}

export const tidy = (e) => (e.kind === 'n' ? e : simplify(expand(e)));

export const transpose = (m) => m[0].map((_, j) => m.map((r) => r[j]));

export function matAdd(a, b) {
  if (a.length !== b.length || a[0].length !== b[0].length) {
    throw new MathShapeError(`Only matrices of the same size can be added, and yours are ${a.length} by ${a[0].length} and ${b.length} by ${b[0].length}.`);
  }
  return a.map((r, i) => r.map((v, j) => tidy(add(v, b[i][j]))));
}

export const scale = (c, m) => m.map((r) => r.map((v) => tidy(mul(c, v))));

export function matMul(a, b) {
  if (a[0].length !== b.length) {
    throw new MathShapeError(`A ${a.length} by ${a[0].length} matrix can't be multiplied by a ${b.length} by ${b[0].length} one.`, {
      hint: 'The columns of the first must match the rows of the second.',
    });
  }
  const columns = transpose(b);
  return a.map((r) => columns.map((c) => tidy(add(...r.map((v, i) => mul(v, c[i]))))));
}

export function matPow(m, power1) {
  check(m, true);
  if (Math.abs(power1) > (m.some((r) => r.some((v) => letters(v).length)) ? 20 : 200)) throw new MathLimitError('That power is too large.');
  let n = Math.abs(power1);
  if (power1 < 0) m = inverse(m);
  let out = identity(m.length);
  while (n) {
    if (n % 2) out = matMul(out, m);
    n = Math.floor(n / 2);
    if (n) m = matMul(m, m);
  }
  return out;
}

/** The first row from `from` on with something in column `col`, or -1. */
const pivotRow = (m, from, col) => m.findIndex((r, i) => i >= from && !isZero(r[col]));

export function det(m) {
  check(m, true);
  if (m.length <= 6 && m.some((r) => r.some((v) => v.kind !== 'n'))) return tidy(minors(m));
  m = [...m];
  let out = ONE;
  for (let i = 0; i < m.length; i += 1) {
    const k = pivotRow(m, i, i);
    if (k < 0) return ZERO;
    if (k !== i) {
      [m[i], m[k]] = [m[k], m[i]];
      out = neg(out);
    }
    out = mul(out, m[i][i]);
    for (let r = i + 1; r < m.length; r += 1) {
      const c = mul(m[r][i], power(m[i][i], MINUS));
      m[r] = m[r].map((v, j) => tidy(sub(v, mul(c, m[i][j]))));
    }
  }
  return tidy(out);
}

function minors(m) {
  if (m.length === 1) return m[0][0];
  const out = [];
  m[0].forEach((v, j) => {
    if (v.key === '0') return;
    const t = mul(v, minors(m.slice(1).map((r) => r.filter((_, i) => i !== j))));
    out.push(j % 2 ? neg(t) : t);
  });
  return expand(add(...out));
}

const often = (c) => (c.key === '1' ? '' : `${c} times `);

/** Reduced row echelon form, the pivot columns, and every step. */
export function rref(m) {
  m = [...check(m)];
  const pivots = [];
  const steps = [];
  let row = 0;
  for (let col = 0; col < m[0].length && row < m.length; col += 1) {
    const k = pivotRow(m, row, col);
    if (k < 0) continue;
    if (k !== row) {
      [m[row], m[k]] = [m[k], m[row]];
      steps.push([`Swap row ${row + 1} and row ${k + 1}.`, [...m]]);
    }
    const lead = m[row][col];
    if (lead.key !== '1') {
      m[row] = m[row].map((v) => tidy(mul(v, power(lead, MINUS))));
      steps.push([`Divide row ${row + 1} by ${lead}.`, [...m]]);
    }
    for (let r = 0; r < m.length; r += 1) {
      const c = m[r][col];
      if (r === row || isZero(c)) continue;
      const base = m[row];
      m[r] = m[r].map((v, j) => tidy(sub(v, mul(c, base[j]))));
      const minus = c.kind !== 'n' || c.q.sign > 0;
      const words = `${minus ? 'Subtract' : 'Add'} ${often(minus ? c : neg(c))}row ${row + 1} ${minus ? 'from' : 'to'} row ${r + 1}.`;
      steps.push([words, [...m]]);
    }
    pivots.push(col);
    row += 1;
  }
  return [m, pivots, steps];
}

export function inverse(m) {
  check(m, true);
  const n = m.length;
  if (n > MAX_SIZE / 2) throw new MathLimitError(`An inverse is worked out up to ${MAX_SIZE / 2} by ${MAX_SIZE / 2}.`);
  const unit = identity(n);
  const [done, pivots] = rref(m.map((r, i) => [...r, ...unit[i]]));
  if (pivots.some((p, i) => p !== i)) throw new MathDomainError('This matrix has no inverse: its determinant is 0.');
  return done.map((r) => r.slice(n));
}

export function nullspace(m) {
  const [done, pivots] = rref(m);
  const out = [];
  for (let free = 0; free < m[0].length; free += 1) {
    if (pivots.includes(free)) continue;
    const v = m[0].map((_, j) => (j === free ? ONE : ZERO));
    pivots.forEach((p, r) => {
      v[p] = tidy(neg(done[r][free]));
    });
    out.push(v);
  }
  return out;
}

export function charpoly(m, x = 'x') {
  check(m, true);
  if (m.length > 6) throw new MathLimitError('Eigenvalues are worked out up to 6 by 6.');
  return det(m.map((r, i) => r.map((v, j) => (i === j ? sub(sym(x), v) : neg(v)))));
}

/** Each real eigenvalue, how often it comes, and its eigenvectors. Decimal values come without vectors. */
export function eigen(m) {
  const p = charpoly(m);
  const found = solve(p, ZERO, 'x');
  const ps = polyOf(p, 'x');
  const out = found.exact.map((v) => {
    let times = 1;
    for (const [f, k] of ps ? factorPoly(ps)[1] : []) {
      const cs = f.map((c) => c.toNumber());
      const at = cs.reduce((sum, c, i) => sum + c * evalf(v) ** i, 0);
      if (Math.abs(at) < 1e-7 * Math.max(1, ...cs.map(Math.abs))) times = k;
    }
    return [v, times, nullspace(m.map((r, i) => r.map((a, j) => (i === j ? sub(a, v) : a))))];
  });
  return [...out, ...found.rounded.map((v) => [fromTree(numberTree(decimal(v))), 1, []])];
}

export function dot(a, b) {
  sameLength(a, b);
  return tidy(add(...a.map((v, i) => mul(v, b[i]))));
}

export function cross(a, b) {
  if (a.length !== 3 || b.length !== 3) throw new MathShapeError('A cross product needs two vectors with 3 values.');
  // prettier-ignore
  return [[1, 2], [2, 0], [0, 1]].map(([i, j]) => tidy(sub(mul(a[i], b[j]), mul(a[j], b[i]))));
}

export function norm(a) {
  if (a.some((v) => has(v, '#i'))) return power(tidy(add(...a.map((v) => power(fn('abs', v), num(2))))), HALF);
  return power(dot(a, a), HALF);
}

/** Gram and Schmidt's method. */
export function orthonormal(vs) {
  const out = [];
  for (const v of vs) {
    let w = v;
    for (const u of out) {
      const c = dot(v, u);
      w = w.map((a, i) => tidy(sub(a, mul(c, u[i]))));
    }
    const size = norm(w);
    if (!isZero(size)) out.push(w.map((a) => tidy(mul(a, power(size, MINUS)))));
  }
  return out;
}

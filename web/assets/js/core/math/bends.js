/**
 * Curves through points: polynomials, broken lines, splines and Bézier curves,
 * and how far they are from the truth. Mirrors src/sparkquill/mathkit/bends.py.
 * Every tool gives back a value, steps, a note and a table. The points have
 * fractions as their numbers, so nothing is rounded. Only values of functions
 * are, to about 40 digits.
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { numberTree, polyExpr } from './algebra.js';
import { isNum, letters, num, treeOf } from './expr.js';
import * as pr from './precise.js';
import { Q } from './rational.js';
import { figuresOf, short } from './rounding.js';
import { parse, toText } from './syntax.js';

const MOST_POINTS = 12;
const MOST_PLACES = 20;
const GRID = 200; // places where the largest error is looked for
const KEPT = 40;
const EXAMPLE = '[0, 1], [1, 3], [2, 2]';
const whole = (n) => new Q(BigInt(n));
const [Q0, Q1, Q2, Q3] = [0, 1, 2, 3].map(whole);

export function number(e) {
  if (!isNum(e)) throw new MathDomainError('This needs numbers such as 2, -0.5 or 3/4.');
  return e.q;
}

export function pairs(points, least) {
  if (!(points.length >= least && points.length <= MOST_POINTS) || points.some((p) => !Array.isArray(p) || p.length !== 2)) {
    throw new MathShapeError(`This needs ${least} to ${MOST_POINTS} points with two numbers each.`, { hint: `An example: ${EXAMPLE}.` });
  }
  const found = points.map((p) => [number(p[0]), number(p[1])]);
  if (different(found.map(([x]) => x)) < found.length) {
    throw new MathDomainError('Two of the points have the same x, and a function has only one value there.');
  }
  return found;
}

const different = (vs) => new Set(vs.map(String)).size;
export const say = (v) => toText(treeOf(num(v)));
const held = (v) => (v.n < 0n || v.d > 1n ? `(${say(v)})` : say(v));
const show = (v) => short(v, 10);
const small = (v) => short(v, 3);
const total = (vs) => vs.reduce((a, b) => a.add(b), Q0);
const power = (x, k) => (k ? x.pow(k) : Q1);
const least = (vs) => vs.reduce((a, b) => (a.cmp(b) <= 0 ? a : b));
const most = (vs) => vs.reduce((a, b) => (a.cmp(b) >= 0 ? a : b));

// --- polynomials, as lists of their numbers from the constant on ------------------------------

const plus = (a, b) => Array.from({ length: Math.max(a.length, b.length) }, (_, k) => (a[k] || Q0).add(b[k] || Q0));

function times(a, b) {
  const out = new Array(a.length + b.length - 1).fill(Q0);
  a.forEach((p, i) =>
    b.forEach((q, j) => {
      out[i + j] = out[i + j].add(p.mul(q));
    }),
  );
  return out;
}

const valueAt = (p, x) => p.reduceRight((out, c) => out.mul(x).add(c), Q0);

/** The polynomial as a tree. */
function curve(p, x = 'x') {
  let n = p.length;
  while (n > 1 && !p[n - 1].n) n -= 1;
  return treeOf(polyExpr(p.slice(0, n), x));
}

/** The factor that is 0 at x. */
const awayFrom = (x) => (x.n ? `(x ${x.n < 0n ? '+' : '-'} ${say(x.abs())})` : 'x');

/** The columns of the table of divided differences. */
function differences(points) {
  const columns = [points.map(([, y]) => y)];
  for (let k = 1; k < points.length; k += 1) {
    const last = columns[k - 1];
    columns.push(last.slice(1).map((v, i) => v.sub(last[i]).div(points[i + k][0].sub(points[i][0]))));
  }
  return columns;
}

/** The polynomial through all the points. */
function through(points) {
  let [out, factor] = [[Q0], [Q1]];
  const columns = differences(points);
  points.forEach(([x], k) => {
    out = plus(out, times([columns[k][0]], factor));
    factor = times(factor, [x.neg(), Q1]);
  });
  return out;
}

// --- one polynomial through all the points ------------------------------------------------------

/** A straight line between two points. */
export function between(p, q, x) {
  const [[a, u], [b, v]] = pairs([p, q], 2);
  const at = number(x);
  const part = at.sub(a).div(b.sub(a));
  const steps = [
    [`From ${say(a)} to ${say(b)}, how far along is ${say(at)}? That's ${say(part)} of the way.`, null],
    [`Go just as far from ${say(u)} to ${say(v)}.`, null],
  ];
  const inside = part.n >= 0n && part.cmp(Q1) <= 0;
  const note = inside ? '' : "That's outside of the two points, so it's a forecast and not a value in between.";
  return [num(u.add(v.sub(u).mul(part))), steps, note, null];
}

/** Lagrange's way: each point gets a polynomial that is 1 there and 0 at all the others. */
export function turns(points) {
  const ps = pairs(points, 2);
  const rows = [];
  let out = [Q0];
  ps.forEach(([x, y], i) => {
    const others = ps.filter((_, k) => k !== i).map(([a]) => a);
    const below = others.reduce((v, a) => v.mul(x.sub(a)), Q1);
    const block = others.reduce((v, a) => times(v, [a.neg(), Q1]), [Q1]);
    rows.push([say(x), others.map(awayFrom).join(''), say(below), say(y)]);
    out = plus(out, times([y.div(below)], block));
  });
  const steps = [
    ["Each point gets a polynomial of its own. It's 0 at all the other places, and after the division, it's 1 at its own.", null],
    ['Multiply each one by its y, and add them all up.', null],
  ];
  return [curve(out), steps, '', { head: ['Place', '0 at the others', 'Divide by', 'Times'], rows }];
}

/** A sum of numbers with factors behind them, as text. */
function sumOf(terms) {
  let out = '';
  for (const [c, factor] of terms) {
    if (!c.n) continue;
    const size = c.abs().cmp(Q1) === 0 && factor ? '' : held(c.abs());
    const sign = c.n < 0n ? '-' : '+';
    out += (out ? ` ${sign} ` : c.n < 0n ? '-' : '') + size + factor;
  }
  return out || '0';
}

/** Newton's way: a table of differences, and one more term for each point. */
export function divided(points) {
  const ps = pairs(points, 2);
  const columns = differences(ps);
  const rows = ps.map(([x], i) => [say(x), ...columns.map((c) => (i < c.length ? say(c[i]) : ''))]);
  const factors = ps.map((_, k) =>
    ps
      .slice(0, k)
      .map(([x]) => awayFrom(x))
      .join(''),
  );
  const steps = [
    ['Each number is the difference of two neighbors in the column before, divided by the distance of the places that they reach from and to.', null],
    ['The first row has the numbers for the polynomial. Each new point adds one term:', parse(sumOf(columns.map((c, k) => [c[0], factors[k]])))],
  ];
  return [curve(through(ps)), steps, '', { head: ['x', 'y', ...ps.slice(1).map((_, k) => `Step ${k + 1}`)], rows }];
}

/** The value of the polynomial at one place, without the polynomial. */
export function neville(x, points) {
  const ps = pairs(points, 2);
  const at = number(x);
  const columns = [ps.map(([, y]) => y)];
  for (let k = 1; k < ps.length; k += 1) {
    const last = columns[k - 1];
    columns.push(
      last.slice(1).map((v, i) => {
        const [a, b] = [ps[i][0], ps[i + k][0]];
        return at.sub(a).mul(v).sub(at.sub(b).mul(last[i])).div(b.sub(a));
      }),
    );
  }
  const rows = ps.map(([a], i) => [say(a), ...columns.map((c) => (i < c.length ? say(c[i]) : ''))]);
  const steps = [
    [
      `Two neighbors in a column are the values at ${say(at)} of two polynomials. A line between them gives the value of the one through all their points.`,
      null,
    ],
  ];
  const [end] = columns[ps.length - 1];
  const change = end.sub(columns[ps.length - 2][0]).abs();
  let note = `The last point changed the value by ${small(change)}. That's a first idea of how good it is.`;
  const places = ps.map(([a]) => a);
  if (at.cmp(least(places)) < 0 || at.cmp(most(places)) > 0) note += ' But this place is outside of the points, and there, the curve can run off anywhere.';
  return [num(end), steps, note, { head: ['x', 'y', ...ps.slice(1).map((_, k) => `${k + 2} points`)], rows }];
}

// --- how far from the truth ----------------------------------------------------------------------

function ruleOf(e) {
  const names = letters(e);
  if (names.length !== 1) throw new MathDomainError('This needs a function with one letter.', { hint: 'An example: 1/(1 + x^2).' });
  return [names[0], (v) => pr.nearest(pr.fine(e, { [names[0]]: v }), KEPT)];
}

function valueOf(e) {
  if (letters(e).length) throw new MathDomainError('This needs numbers, not letters.');
  return pr.nearest(pr.fine(e), KEPT);
}

const decimal = (v, figures) => numberTree(figuresOf(v, figures));

/** The first number of each column of differences, rounded a little so that they don't get longer and longer. */
function topsOf(points) {
  const out = [];
  let column = points.map(([, y]) => y);
  for (let k = 1; k <= points.length; k += 1) {
    out.push(column[0]);
    const last = column;
    column = last.slice(1).map((v, i) => pr.nearest(v.sub(last[i]).div(points[i + k][0].sub(points[i][0])), KEPT + 10));
  }
  return out;
}

const topsAt = (points, tops, x) => tops.reduceRight((out, c, k) => pr.nearest(out.mul(x.sub(points[k][0])).add(c), KEPT + 10), Q0);

/** The error of the polynomial through some points of a function. */
export function howOff(e, places, where) {
  const [x, f] = ruleOf(e);
  const xs = places.map(valueOf);
  const at = valueOf(where);
  if (!(xs.length >= 1 && xs.length <= MOST_PLACES) || different(xs) < xs.length) {
    throw new MathShapeError(`This needs 1 to ${MOST_PLACES} different places.`, { hint: 'An example: howoff(sin(x), [0, 1, 2], 1.5).' });
  }
  const points = xs.map((v) => [v, f(v)]);
  const [said, truth] = [topsAt(points, topsOf(points), at), f(at)];
  const product = xs.reduce((v, a) => v.mul(at.sub(a)), Q1);
  const steps = [
    [
      `The polynomial goes through ${xs.length === 1 ? 'one point' : `${xs.length} points`} of the curve. At ${x} = ${show(at)}, it says ${show(said)}. The true value is ${show(truth)}.`,
      null,
    ],
    [
      `The product of the distances to the places is ${small(product)}. The error is this product, times a derivative of order ${xs.length}, divided by ${xs.length}!.`,
      null,
    ],
  ];
  return [decimal(truth.sub(said).abs(), 6), steps, '', { head: [x, 'Value'], rows: points.map(([v, y]) => [show(v), show(y)]) }];
}

function span(low, high) {
  const [a, b] = [valueOf(low), valueOf(high)];
  if (a.cmp(b) >= 0) throw new MathDomainError('The first end has to be smaller than the second one.');
  return [a, b];
}

function edgePlaces(n, a, b) {
  const turn = pr.pi().div(whole(2 * n));
  const [middle, half] = [a.add(b).div(Q2), b.sub(a).div(Q2)];
  return Array.from({ length: n }, (_, k) => pr.nearest(middle.sub(half.mul(pr.cos(turn.mul(whole(2 * k + 1))))), KEPT));
}

const TINY = pr.ten(-30);

/** The best places for the points of a polynomial: close together at the edges. */
export function chebyshev(n, low, high) {
  const [a, b] = span(low, high);
  if (!(n >= 1 && n <= MOST_PLACES)) throw new MathLimitError(`The number has to be from 1 to ${MOST_PLACES}.`);
  const xs = edgePlaces(n, a, b).map((x) => (x.abs().cmp(TINY) < 0 ? Q0 : x));
  const steps = [
    [`Cut a half circle into ${n} equal ${n === 1 ? 'arc' : 'arcs'}, and look at the middle of each one from above.`, null],
    [`Then stretch it to the range from ${show(a)} to ${show(b)}.`, null],
  ];
  const trees = xs.map((x) => decimal(x, 10));
  return [
    n > 1 ? ['group', '(', ')', ...trees] : trees[0],
    steps,
    "They're close together at both ends, where a polynomial likes to swing.",
    { head: ['Point', 'x'], rows: xs.map((x, k) => [String(k + 1), show(x)]) },
  ];
}

/** Which piece x is in: the number of the point at its right end. */
function pieceOf(points, x) {
  for (let i = 1; i < points.length - 1; i += 1) if (x.cmp(points[i][0]) < 0) return i;
  return points.length - 1;
}

/** The value on a curve of cubic pieces with these slopes at its points. */
const pieces = (points, slopes) => (x) => {
  const k = pieceOf(points, x);
  const [[a, u], [b, v]] = [points[k - 1], points[k]];
  const h = b.sub(a);
  const t = x.sub(a).div(h);
  const s = Q1.sub(t);
  const first = s
    .mul(s)
    .mul(Q1.add(Q2.mul(t)))
    .mul(u);
  const second = t
    .mul(t)
    .mul(Q1.add(Q2.mul(s)))
    .mul(v);
  const pull = h
    .mul(s)
    .mul(t)
    .mul(s.mul(slopes[k - 1]).sub(t.mul(slopes[k])));
  return pr.nearest(first.add(second).add(pull), KEPT + 10);
};

const broken = (points) => (x) => {
  const k = pieceOf(points, x);
  const [[a, u], [b, v]] = [points[k - 1], points[k]];
  return u.add(v.sub(u).mul(x.sub(a)).div(b.sub(a)));
};

const WAYS = ['even points', 'points at the edges', 'broken line', 'spline'];

/** Four curves through n points of a function, and the largest error of each one. */
export function howClose(e, low, high, n) {
  const [, f] = ruleOf(e);
  const [a, b] = span(low, high);
  if (!(n >= 2 && n <= MOST_PLACES)) throw new MathLimitError(`The number of points has to be from 2 to ${MOST_PLACES}.`);
  const placed = (k, parts) => a.add(b.sub(a).mul(whole(k)).div(whole(parts)));
  const evenly = Array.from({ length: n }, (_, k) => placed(k, n - 1)).map((x) => [x, f(x)]);
  const edges = edgePlaces(n, a, b).map((x) => [x, f(x)]);
  const [one, two] = [topsOf(evenly), topsOf(edges)];
  const ways = [(x) => topsAt(evenly, one, x), (x) => topsAt(edges, two, x), broken(evenly), pieces(evenly, slopesOf(evenly, null, null, KEPT + 10))];
  const worst = ways.map(() => [Q0, a]);
  for (let k = 0; k <= GRID; k += 1) {
    const x = placed(k, GRID);
    const truth = f(x);
    ways.forEach((way, i) => {
      const gap = way(x).sub(truth).abs();
      if (gap.cmp(worst[i][0]) > 0) worst[i] = [gap, x];
    });
  }
  const errors = worst.map(([gap]) => (gap.cmp(TINY) < 0 ? Q0 : gap));
  const rows = WAYS.map((way, i) => [way, errors[i].n ? small(errors[i]) : '0', errors[i].n ? short(worst[i][1], 4) : '']);
  const steps = [
    [
      `Take ${n} points of the curve. Draw a polynomial through even points and one through points that are closer together at the edges. Then join the even points with straight lines and with a spline.`,
      null,
    ],
    [`Compare each curve with the function at ${GRID + 1} places, and keep the largest error.`, null],
  ];
  return [['word', WAYS[firstLeast(errors)]], steps, "That's the one with the smallest error here.", { head: ['Curve', 'Largest error', 'Near x'], rows }];
}

const firstLeast = (vs) => vs.reduce((best, v, k) => (v.cmp(vs[best]) < 0 ? k : best), 0);

// --- in pieces -------------------------------------------------------------------------------------

/** The numbers of the cubic from (a, u) with the slope m to (b, v) with the slope w, in powers of x - a. */
function shiftedCubic([a, u], m, [b, v], w) {
  const h = b.sub(a);
  const d = v.sub(u).div(h);
  return [u, m, Q3.mul(d).sub(Q2.mul(m)).sub(w).div(h), m.add(w).sub(Q2.mul(d)).div(h.mul(h))];
}

const cubic = (from, m, to, w) => shiftedCubic(from, m, to, w).reduceRight((out, c) => plus([c], times([from[0].neg(), Q1], out)), [Q0]);

/** The cubic through two points with two given slopes. */
export function hermite(p, m, q, w) {
  const [from, to] = pairs([p, q], 2);
  const [one, two] = [number(m), number(w)];
  if (from[0].cmp(to[0]) > 0) throw new MathDomainError('The first point has to be on the left of the second one.');
  const h = to[0].sub(from[0]);
  const base = awayFrom(from[0]);
  const shifted = sumOf(shiftedCubic(from, one, to, two).map((c, k) => [c, ['', base, `${base}^2`, `${base}^3`][k]]));
  const steps = [
    [`The straight way from point to point has the slope ${say(to[1].sub(from[1]).div(h))}.`, null],
    [`The curve starts with the slope ${say(one)} and ends with ${say(two)}. With h = ${say(h)}, that gives`, parse(shifted)],
  ];
  return [curve(cubic(from, one, to, two)), steps, '', null];
}

/** The slopes at the points for which a curve of cubics has no jump in its bending. Without slopes for its ends, it doesn't bend there. */
function slopesOf(points, first, last, figures = null) {
  const keep = (v) => (figures === null ? v : pr.nearest(v, figures));
  const n = points.length;
  const hs = points.slice(1).map(([x], k) => x.sub(points[k][0]));
  const ds = points.slice(1).map(([, y], k) => y.sub(points[k][1]).div(hs[k]));
  const rows = [first === null ? [Q0, Q2, Q1, Q3.mul(ds[0])] : [Q0, Q1, Q0, first]];
  for (let k = 1; k < n - 1; k += 1) {
    const [g, h] = [hs[k - 1], hs[k]];
    rows.push([h, Q2.mul(g.add(h)), g, Q3.mul(h.mul(ds[k - 1]).add(g.mul(ds[k])))]);
  }
  rows.push(last === null ? [Q1, Q2, Q0, Q3.mul(ds[n - 2])] : [Q0, Q1, Q0, last]);
  const [over, right] = [[], []];
  rows.forEach(([low, mid, high, r], k) => {
    const below = k ? mid.sub(low.mul(over[k - 1])) : mid;
    over.push(keep(high.div(below)));
    right.push(keep((k ? r.sub(low.mul(right[k - 1])) : r).div(below)));
  });
  const out = [right[n - 1]];
  for (let k = n - 2; k >= 0; k -= 1) out.unshift(keep(right[k].sub(over[k].mul(out[0]))));
  return out;
}

const inOrder = (points) => pairs(points, 2).sort((p, q) => p[0].cmp(q[0]));

/** Cubic pieces that fit together so well that nobody sees where they meet. */
export function spline(points, first = null, last = null) {
  const ps = inOrder(points);
  const ends = [first, last].map((v) => (v === null ? null : number(v)));
  const slopes = slopesOf(ps, ...ends);
  const curves = ps.slice(1).map((to, k) => curve(cubic(ps[k], slopes[k], to, slopes[k + 1])));
  const steps = [
    ['Each piece is a cubic. At every point inside, two pieces have the same slope and the same second derivative.', null],
    [
      first === null
        ? 'At both ends, the second derivative is 0: the curve runs out straight.'
        : `At the ends, the slopes are ${say(ends[0])} and ${say(ends[1])}.`,
      null,
    ],
    [`That's a linear system for the slopes at the points: ${slopes.map(say).join(', ')}`, null],
  ];
  const rows = curves.map((c, k) => [`${say(ps[k][0])} to ${say(ps[k + 1][0])}`, toText(c)]);
  const several = curves.length > 1;
  return [several ? ['group', '(', ')', ...curves] : curves[0], steps, several ? 'One formula for each piece.' : '', { head: ['x', 'Formula'], rows }];
}

/** The height of the natural spline at one place. */
export function splineAt(x, points) {
  const ps = inOrder(points);
  const at = number(x);
  const [start, end] = [ps[0][0], ps[ps.length - 1][0]];
  if (at.cmp(start) < 0 || at.cmp(end) > 0) throw new MathDomainError(`A spline only knows the way from ${say(start)} to ${say(end)}.`);
  const slopes = slopesOf(ps, null, null);
  const k = pieceOf(ps, at);
  const piece = cubic(ps[k - 1], slopes[k - 1], ps[k], slopes[k]);
  const steps = [
    [`${say(at)} is in the piece from ${say(ps[k - 1][0])} to ${say(ps[k][0])}:`, curve(piece)],
    ['Put it in.', null],
  ];
  return [num(valueAt(piece, at)), steps, '', null];
}

// --- curves that are pulled ------------------------------------------------------------------------

function controls(points, top = 6) {
  const size = points.length && Array.isArray(points[0]) ? points[0].length : 0;
  if (!(points.length >= 2 && points.length <= top) || !(size === 2 || size === 3) || points.some((p) => !Array.isArray(p) || p.length !== size)) {
    throw new MathShapeError(`This needs 2 to ${top} points with two or three numbers each.`, { hint: 'An example: bezier([0, 0], [1, 2], [3, 0]).' });
  }
  return points.map((p) => p.map(number));
}

const spot = (p) => `(${p.map(say).join(', ')})`;

/** 3(1 - t)^2t and its like. */
function weight(c, down, up) {
  const low = down ? (down === 1 ? '(1 - t)' : `(1 - t)^${down}`) : '';
  const high = up ? (up === 1 ? 't' : `t^${up}`) : '';
  return (c > 1 ? String(c) : '') + low + high;
}

/** The formulas of a Bézier curve. */
export function bezier(points) {
  const ps = controls(points);
  let level = ps.map((p) => p.map((v) => [v]));
  while (level.length > 1) {
    const last = level;
    level = last.slice(1).map((two, i) => two.map((q, k) => plus(times([Q1, Q1.neg()], last[i][k]), times([Q0, Q1], q))));
  }
  const n = ps.length - 1;
  const weights = [];
  for (let k = 0, choose = 1; k <= n; k += 1) {
    weights.push(weight(choose, n - k, k));
    choose = (choose * (n - k)) / (k + 1);
  }
  const steps = [
    [`Each point pulls with a weight that changes from t = 0 to t = 1: ${weights.join(', ')}`, null],
    ['Multiply each point by its weight, and add them up.', null],
  ];
  const note = `It starts at ${spot(ps[0])} and ends at ${spot(ps[n])}.${n > 1 ? ' The points in between only pull.' : ''}`;
  return [['group', '(', ')', ...level[0].map((c) => curve(c, 't'))], steps, note, null];
}

/** De Casteljau's way: line after line until there's only one point left. */
export function bezierAt(t, points) {
  const ps = controls(points);
  const at = number(t);
  const spots = (list) => list.map(spot).join(' ');
  const rows = [['0', spots(ps)]];
  let level = ps;
  const [left, right] = [[ps[0]], [ps[ps.length - 1]]];
  while (level.length > 1) {
    const last = level;
    level = last.slice(1).map((two, i) => two.map((q, k) => Q1.sub(at).mul(last[i][k]).add(at.mul(q))));
    rows.push([String(rows.length), spots(level)]);
    left.push(level[0]);
    right.unshift(level[level.length - 1]);
  }
  const steps = [
    [`On each line from one point to the next, go ${say(at)} of the way. Do the same with the new points, until there's only one.`, null],
    [`The curve can be cut here. The first part has the points ${spots(left)}, and the second one ${spots(right)}.`, null],
  ];
  const inside = at.n >= 0n && at.cmp(Q1) <= 0;
  return [
    ['group', '(', ')', ...level[0].map((v) => treeOf(num(v)))],
    steps,
    inside ? '' : 'The curve itself only goes from t = 0 to t = 1.',
    { head: ['Round', 'Points'], rows },
  ];
}

// --- which degree ----------------------------------------------------------------------------------

/** The polynomial with the smallest squares of the gaps. */
function fit(points, degree) {
  const size = degree + 1;
  const sums = Array.from({ length: 2 * degree + 1 }, (_, k) => total(points.map(([x]) => power(x, k))));
  const m = Array.from({ length: size }, (_, i) => [...sums.slice(i, i + size), total(points.map(([x, y]) => y.mul(power(x, i))))]);
  for (let i = 0; i < size; i += 1) {
    const p = m.findIndex((row, r) => r >= i && row[i].n);
    [m[i], m[p]] = [m[p], m[i]];
    const lead = m[i][i];
    m[i] = m[i].map((v) => v.div(lead));
    for (let r = 0; r < size; r += 1) {
      const c = m[r][i];
      if (r !== i && c.n) m[r] = m[r].map((v, k) => v.sub(c.mul(m[i][k])));
    }
  }
  return m.map((row) => row[size]);
}

const square = (v) => v.mul(v);

/** Which degree guesses best what it hasn't seen. */
export function leaveOut(points) {
  const ps = pairs(points, 4);
  const [rows, scores] = [[], []];
  for (let degree = 0; degree <= Math.min(ps.length - 2, 5); degree += 1) {
    const all = fit(ps, degree);
    const gaps = total(ps.map(([x, y]) => square(valueAt(all, x).sub(y))));
    const hidden = total(
      ps.map(([x, y], k) =>
        square(
          valueAt(
            fit(
              ps.filter((_, i) => i !== k),
              degree,
            ),
            x,
          ).sub(y),
        ),
      ),
    );
    scores.push(hidden);
    rows.push([String(degree), short(gaps, 4), short(hidden, 4)]);
  }
  const steps = [
    ['Hide one point, fit a polynomial to all the others, and look how far it is from the hidden one. Do that for each point, and add up the squares.', null],
  ];
  const note = "A higher degree always gets closer to the points that it knows. What counts is how close it gets to the ones that it doesn't know.";
  return [num(firstLeast(scores)), steps, note, { head: ['Degree', 'Squares, all points known', 'Squares, point hidden'], rows }];
}

/**
 * Slopes and areas from numbers: differences, better and better mixes,
 * Gauss's places, and darts. Mirrors src/sparkquill/mathkit/estimates.py.
 * Every tool gives back a value, steps, a note and a table. Tables of points
 * stay fractions. Values of functions have about 40 digits, and only the
 * darts use the computer's own numbers.
 */
import { MathConvergenceError, MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { numberTree } from './algebra.js';
import { number, pairs, say } from './bends.js';
import { diff } from './calculus.js';
import { compileReal, evalf, letters, num, treeOf } from './expr.js';
import * as pr from './precise.js';
import { Q } from './rational.js';
import { figuresOf, short } from './rounding.js';

const KEPT = 40;
const TINY = pr.ten(-18);
const MOST_PIECES = 200;
const MOST_ROWS = 60;
const MOST_DARTS = 20000;
const whole = (n) => new Q(BigInt(n));
const by = (a, b) => new Q(BigInt(a), BigInt(b));
const [Q0, Q1, Q2] = [0, 1, 2].map(whole);

const isTiny = (v) => v.abs().cmp(TINY) < 0;
const show = (v) => (isTiny(v) ? '0' : short(v, 10));
const small = (v) => (isTiny(v) ? '0' : short(v, 3));
const tree = (v, figures = 12) => numberTree(isTiny(v) ? '0' : figuresOf(v, figures));
const keep = (v) => pr.nearest(v, KEPT);
const total = (vs) => vs.reduce((a, b) => a.add(b), Q0);
export const group = (trees) => ['group', '(', ')', ...trees];

function valueOf(e) {
  if (letters(e).length) throw new MathDomainError('This needs numbers, not letters.');
  return keep(pr.fine(e));
}

function ruleOf(e, constant = false) {
  const names = letters(e);
  if (names.length > 1 || (!names.length && !constant)) throw new MathDomainError('This needs a function with one letter.', { hint: 'An example: e^(-x^2).' });
  const x = names[0] || 'x';
  return [x, (v) => keep(pr.fine(e, { [x]: v }))];
}

function endsOf(low, high) {
  const [a, b] = [valueOf(low), valueOf(high)];
  if (a.cmp(b) >= 0) throw new MathDomainError('The first end has to be smaller than the second one.');
  return [a, b];
}

function count(n, least, most, words) {
  if (!(n >= least && n <= most)) throw new MathLimitError(`The number of ${words} has to be from ${least} to ${most}.`);
}

function stepOf(e) {
  const h = valueOf(e);
  if (h.n <= 0n) throw new MathDomainError('The step has to be larger than 0.');
  return h;
}

// --- slopes ----------------------------------------------------------------------------------

/** The slope from the step ahead, from the step back, and from both. */
export function bothSides(e, at, step) {
  const [x, f] = ruleOf(e);
  const [p, h] = [valueOf(at), stepOf(step)];
  const [before, here, after] = [f(p.sub(h)), f(p), f(p.add(h))];
  const truth = keep(pr.fine(diff(e, x), { [x]: p }));
  const ways = [
    ['one step ahead', after.sub(here).div(h)],
    ['one step back', here.sub(before).div(h)],
    ['both sides', after.sub(before).div(h.mul(Q2))],
  ];
  const steps = [
    [`The values at ${show(p.sub(h))}, ${show(p)} and ${show(p.add(h))} are ${show(before)}, ${show(here)} and ${show(after)}.`, null],
    ['For both sides, subtract the first value from the last one, and divide by two steps.', null],
  ];
  const rows = ways.map(([way, v]) => [way, show(v), small(v.sub(truth).abs())]);
  return [tree(ways[2][1]), steps, `The true slope is ${show(truth)}.`, { head: ['Way', 'Slope', 'Error'], rows }];
}

/** The second derivative from three values. */
export function bendAt(e, at, step) {
  const [x, f] = ruleOf(e);
  const [p, h] = [valueOf(at), stepOf(step)];
  const spots = [p.sub(h), p, p.add(h)];
  const ys = spots.map(f);
  const said = ys[0].sub(ys[1].mul(Q2)).add(ys[2]).div(h.mul(h));
  const truth = keep(pr.fine(diff(diff(e, x), x), { [x]: p }));
  const steps = [
    ['Add the two outer values, and take away the one in the middle twice.', null],
    [`Divide by the square of the step, ${show(h.mul(h))}.`, null],
  ];
  const note = `The true second derivative is ${show(truth)}, so this is off by ${small(said.sub(truth).abs())}.`;
  return [tree(said), steps, note, { head: [x, 'Value', 'Counts'], rows: spots.map((v, k) => [show(v), show(ys[k]), ['1', '-2', '1'][k]]) }];
}

function solve(rows) {
  const n = rows.length;
  for (let i = 0; i < n; i += 1) {
    const p = rows.findIndex((r, k) => k >= i && r[i].n);
    [rows[i], rows[p]] = [rows[p], rows[i]];
    const lead = rows[i][i];
    rows[i] = rows[i].map((v) => v.div(lead));
    for (let r = 0; r < n; r += 1) {
      const c = rows[r][i];
      if (r !== i && c.n) rows[r] = rows[r].map((v, k) => v.sub(c.mul(rows[i][k])));
    }
  }
  return rows.map((r) => r[n]);
}

const powerOf = (x, k) => (k ? x.pow(k) : Q1);
const factorial = (n) => (n < 2 ? 1 : n * factorial(n - 1));

/** How much each neighbor counts in a formula for a derivative. */
export function stencil(places, order) {
  const ps = places.map(number);
  const n = ps.length;
  if (!(n >= 2 && n <= 9) || new Set(ps.map(String)).size < n) {
    throw new MathShapeError('This needs 2 to 9 different places, counted in steps.', { hint: 'An example: stencil([-1, 0, 1], 2).' });
  }
  if (!(order >= 1 && order < n)) throw new MathDomainError(`With ${n} places, the derivative can have the order 1 to ${n - 1}.`);
  const weights = solve(ps.map((_, k) => [...ps.map((p) => powerOf(p, k)), k === order ? whole(factorial(order)) : Q0]));
  let free = n;
  while (!total(ps.map((p, i) => weights[i].mul(powerOf(p, free)))).n) free += 1;
  const steps = [
    [
      n > 2
        ? `The formula has to be right for the powers 1, x and so on, up to x^${n - 1}. That's a linear system for the ${n} numbers.`
        : "The formula has to be right for 1 and for x. That's a linear system for the 2 numbers.",
      null,
    ],
    [`Multiply each value by its number, add them up, and divide by ${order === 1 ? 'h' : `h^${order}`}.`, null],
  ];
  const note = `The error shrinks like ${free - order === 1 ? 'h' : `h^${free - order}`}.`;
  return [group(weights.map((w) => treeOf(num(w)))), steps, note, { head: ['Place', 'Counts'], rows: ps.map((p, k) => [say(p), say(weights[k])]) }];
}

const inOrder = (points, least) => pairs(points, least).sort((p, q) => p[0].cmp(q[0]));

/** The slope at each point of a table, from the parabola through it and its neighbors. */
export function tableSlope(points) {
  const ps = inOrder(points, 3);
  const slopes = [];
  const rows = ps.map(([x, y], k) => {
    const i = Math.min(Math.max(k - 1, 0), ps.length - 3);
    const [[a, u], [b, v], [c, w]] = ps.slice(i, i + 3);
    const [one, two] = [v.sub(u).div(b.sub(a)), w.sub(v).div(c.sub(b))];
    slopes.push(one.add(two.sub(one).div(c.sub(a)).mul(x.mul(Q2).sub(a).sub(b))));
    return [say(x), say(y), say(slopes[k]), i === k - 1 ? 'both sides' : 'one side'];
  });
  const steps = [
    ['Draw a parabola through each point and its two neighbors, and take its slope at the point.', null],
    ['The first and the last point only have neighbors on one side. There, the parabola goes through the three points at the edge.', null],
  ];
  return [group(slopes.map((s) => treeOf(num(s)))), steps, '', { head: ['x', 'y', 'Slope', 'From'], rows }];
}

/** The step for a slope from both sides, if every value can be wrong a little. */
export function bestStep(noise, size) {
  const [off, bend] = [valueOf(noise), valueOf(size)];
  if (off.n <= 0n || bend.n <= 0n) throw new MathDomainError('Both numbers have to be larger than 0.');
  const three = off.mul(whole(3));
  const h = keep(pr.root(three.div(bend), 3));
  const steps = [
    [`If each value is wrong by at most ${show(off)}, the slope can be wrong by ${show(off)}/h. A small step makes that large.`, null],
    [`The method itself is off by at most ${show(bend)}*h^2/6. A large step makes that large.`, null],
    ['The sum is smallest where the slopes of both parts cancel: at the third root of 3 times the noise, divided by the third derivative.', null],
  ];
  return [tree(h, 6), steps, `Even then, the slope can be off by ${small(three.div(h.mul(Q2)))}.`, null];
}

/** Values for a step, half of it, a quarter of it and so on, mixed so that the largest error cancels. */
export function richardson(values, order) {
  const vs = values.map(valueOf);
  if (!(vs.length >= 2 && vs.length <= 10)) {
    throw new MathShapeError('This needs 2 to 10 values: one for a step, one for half of it, and so on.', {
      hint: 'An example: richardson([0.743, 0.7459], 2).',
    });
  }
  count(order, 1, 12, 'the order');
  const [columns, steps] = [[vs], []];
  for (let p = order; columns[columns.length - 1].length > 1; p += order % 2 === 0 ? 2 : 1) {
    const last = columns[columns.length - 1];
    const two = 2 ** p;
    columns.push(
      last.slice(1).map((v, i) =>
        v
          .mul(whole(two))
          .sub(last[i])
          .div(whole(two - 1)),
      ),
    );
    steps.push([
      p > 1
        ? `The error shrinks like h^${p}, so half a step leaves 1/${two} of it. Take ${two} times the better value, minus the other one, and divide by ${two - 1}.`
        : 'The error shrinks like h, so half a step leaves 1/2 of it. Take the better value twice, minus the other one.',
      null,
    ]);
  }
  const rows = vs.map((_, k) => [k ? `h/${2 ** k}` : 'h', ...columns.map((c, i) => (k >= i ? show(c[k - i]) : ''))]);
  return [tree(columns[columns.length - 1][0]), steps, '', { head: ['Step', 'Value', ...vs.slice(1).map((_, k) => `Mix ${k + 1}`)], rows }];
}

// --- areas -----------------------------------------------------------------------------------

const bells = [];

/** Places between -1 and 1, crowded at both ends: which end is near, how far it is, and how much the place counts. Each level has the places between the old ones. */
function bell(level) {
  if (bells[level]) return bells[level];
  const [out, half, parts] = [[], pr.pi().div(Q2), 8 * 2 ** level];
  const end = 29 * 2 ** level;
  for (let k = -end; k <= end; k += 1) {
    if (level && k % 2 === 0) continue;
    const up = pr.exp(by(Math.abs(k), parts));
    const big = pr.exp(half.mul(up.sub(Q1.div(up))).div(Q2));
    const both = big.add(Q1.div(big));
    out.push([
      k > 0,
      keep(Q2.div(Q1.add(big.mul(big)))),
      keep(
        half
          .mul(up.add(Q1.div(up)))
          .mul(Q2)
          .div(both.mul(both)),
      ),
    ]);
  }
  bells[level] = out;
  return out;
}

/** The area to about 20 digits, or null if the function isn't smooth enough inside. */
function truthOf(f, a, b) {
  const half = b.sub(a).div(Q2);
  let [sum, last] = [Q0, null];
  for (let level = 0; level < 4; level += 1) {
    for (const [right, gap, weight] of bell(level)) {
      try {
        sum = sum.add(weight.mul(f(right ? b.sub(half.mul(gap)) : a.add(half.mul(gap)))));
      } catch (error) {
        if (error instanceof MathDomainError || error instanceof MathLimitError) return null;
        throw error;
      }
    }
    const area = keep(sum.mul(half).div(whole(8 * 2 ** level)));
    if (
      last &&
      area
        .sub(last)
        .abs()
        .cmp(pr.ten(-10).mul(Q1.add(area.abs()))) <= 0
    )
      return area;
    last = area;
  }
  return null;
}

function offBy(said, truth) {
  if (!truth) return '';
  const gap = said.sub(truth).abs();
  return isTiny(gap) ? 'This is the true area.' : `The true area is ${show(truth)}, so this is off by ${small(gap)}.`;
}

/** The area under a table of values, with a trapezoid from each point to the next. */
export function tableArea(points) {
  const ps = inOrder(points, 2);
  const areas = [];
  const rows = ps.slice(1).map(([b, v], k) => {
    const [a, u] = ps[k];
    const mean = u.add(v).div(Q2);
    areas.push(b.sub(a).mul(mean));
    return [`${say(a)} to ${say(b)}`, say(mean), say(areas[k])];
  });
  const steps = [
    ['Each piece is as large as its width times the mean of its two heights.', null],
    ['Add up all the pieces.', null],
  ];
  return [treeOf(num(total(areas))), steps, '', { head: ['From', 'Mean height', 'Area'], rows }];
}

function flats(f, a, b, n) {
  const h = b.sub(a).div(whole(n));
  const spots = Array.from({ length: n }, (_, k) => a.add(h.mul(by(2 * k + 1, 2)))).map((p) => [p, f(p)]);
  return [h.mul(total(spots.map(([, y]) => y))), spots];
}

/** The area from flat strips that are as high as the curve in their middle. */
export function middles(e, low, high, n) {
  const [, f] = ruleOf(e, true);
  const [a, b] = endsOf(low, high);
  count(n, 1, MOST_PIECES, 'pieces');
  const [area, spots] = flats(f, a, b, n);
  const width = b.sub(a);
  const steps = [
    [`Each strip is ${show(width.div(whole(n)))} wide. Take the height in the middle of each one.`, null],
    [`Add the heights, that's ${show(area.mul(whole(n)).div(width))}, and multiply by the width.`, null],
  ];
  return [tree(area), steps, offBy(area, truthOf(f, a, b)), { head: ['Middle', 'Height'], rows: spots.slice(0, MOST_ROWS).map((r) => r.map(show)) }];
}

function slants(f, a, b, n) {
  const h = b.sub(a).div(whole(n));
  const inside = Array.from({ length: n - 1 }, (_, k) => f(a.add(h.mul(whole(k + 1)))));
  return h.mul(f(a).add(f(b)).div(Q2).add(total(inside)));
}

/** Trapezoids with 1, 2, 4 and so on pieces, and mixes of them in which the errors cancel. */
export function romberg(e, low, high, rounds) {
  const [, f] = ruleOf(e, true);
  const [a, b] = endsOf(low, high);
  count(rounds, 1, 7, 'rounds');
  const rows = [];
  let [last, change] = [[], Q0];
  for (let k = 0; k <= rounds; k += 1) {
    const n = 2 ** k;
    // the old places are still good, only the middles between them are new
    const line = [k ? last[0].add(flats(f, a, b, n / 2)[0]).div(Q2) : slants(f, a, b, 1)];
    for (let i = 0; i < k; i += 1) {
      const four = whole(4 ** (i + 1));
      line.push(keep(four.mul(line[i]).sub(last[i]).div(four.sub(Q1))));
    }
    rows.push([String(n), ...line.map(show), ...new Array(rounds - k).fill('')]);
    if (k) change = line[k].sub(last[k - 1]).abs();
    last = line;
  }
  const steps = [
    ['The first column has trapezoids with 1, 2, 4 and so on pieces. Each line only needs the new places in the middle.', null],
    [
      "Half a step leaves a quarter of the error. So 4 times the better value minus the other one, divided by 3, has a much smaller error. In the next columns, it's 16 and 15, then 64 and 63.",
      null,
    ],
  ];
  const note = [`The last line changed the result by ${small(change)}.`, offBy(last[rounds], truthOf(f, a, b))].filter(Boolean).join(' ');
  const head = ['Pieces', 'Trapezoids', ...Array.from({ length: rounds }, (_, k) => `Mix ${k + 1}`)];
  return [tree(last[rounds]), steps, note, { head, rows }];
}

const gausses = new Map();

/** Gauss's places between -1 and 1, and how much each one counts. */
function gaussOf(n) {
  if (gausses.has(n)) return gausses.get(n);
  const out = [];
  for (let k = 1; k <= n; k += 1) {
    let x = keep(pr.cos(pr.pi().mul(by(4 * k - 1, 4 * n + 2))));
    let slope;
    for (let round = 0; round < 8; round += 1) {
      // the Legendre polynomials, one after the other
      let [p, q] = [Q1, x];
      for (let j = 2; j <= n; j += 1) {
        const next = whole(2 * j - 1)
          .mul(x)
          .mul(q)
          .sub(whole(j - 1).mul(p))
          .div(whole(j));
        [p, q] = [q, pr.nearest(next, KEPT + 10)];
      }
      slope = whole(n).mul(x.mul(q).sub(p)).div(x.mul(x).sub(Q1));
      const step = q.div(slope);
      x = pr.nearest(x.sub(step), KEPT + 5);
      if (step.abs().cmp(pr.ten(-30)) < 0) break;
    }
    if (x.abs().cmp(pr.ten(-30)) < 0) x = Q0;
    const below = Q1.sub(x.mul(x)).mul(slope).mul(slope);
    out.unshift([x, keep(Q2.div(below))]);
  }
  gausses.set(n, out);
  return out;
}

/** Gauss's places and weights for the range from -1 to 1. */
export function gaussPoints(n) {
  count(n, 1, 12, 'places');
  const found = gaussOf(n);
  const steps = [
    [`The places are the zeros of the Legendre polynomial with the degree ${n}.`, null],
    ['The weights are chosen so that the rule is exact for as many powers as possible.', null],
  ];
  const note = `With ${n} ${n === 1 ? 'place' : 'places'}, the rule is exact for every polynomial up to the degree ${2 * n - 1}.`;
  return [n > 1 ? group(found.map(([x]) => tree(x, 10))) : tree(found[0][0]), steps, note, { head: ['Place', 'Counts'], rows: found.map((r) => r.map(show)) }];
}

function gaussSum(f, a, b, n) {
  const [middle, half] = [a.add(b).div(Q2), b.sub(a).div(Q2)];
  const spots = gaussOf(n).map(([x, w]) => {
    const p = keep(middle.add(half.mul(x)));
    return [p, f(p), w];
  });
  return [keep(half.mul(total(spots.map(([, y, w]) => w.mul(y))))), spots];
}

/** The area from a few heights at Gauss's places. */
export function gaussArea(e, low, high, n) {
  const [x, f] = ruleOf(e, true);
  const [a, b] = endsOf(low, high);
  count(n, 1, 12, 'places');
  const [area, spots] = gaussSum(f, a, b, n);
  const steps = [
    [`Stretch the places from the range between -1 and 1 to the range from ${show(a)} to ${show(b)}.`, null],
    [`Multiply each height by its weight, add them up, and multiply by half of the length, ${show(b.sub(a).div(Q2))}.`, null],
  ];
  return [tree(area), steps, offBy(area, truthOf(f, a, b)), { head: [x, 'Height', 'Counts'], rows: spots.map((r) => r.map(show)) }];
}

/** Arcs of parabolas, with short pieces only where the curve is difficult. */
export function adaptive(e, low, high, room) {
  const [, f] = ruleOf(e, true);
  const [a, b] = endsOf(low, high);
  const allowed = valueOf(room);
  if (allowed.n <= 0n) throw new MathDomainError('The error that you allow has to be larger than 0.');
  const seen = new Map();
  const height = (p) => {
    const key = String(p);
    if (!seen.has(key)) seen.set(key, f(p));
    return seen.get(key);
  };
  const arc = (p, q) => {
    const sum = height(p)
      .add(whole(4).mul(height(p.add(q).div(Q2))))
      .add(height(q));
    return keep(q.sub(p).div(whole(6)).mul(sum));
  };
  const [todo, rows, fifteen] = [[[a, b, arc(a, b)]], [], whole(15)];
  let sum = Q0;
  while (todo.length) {
    const [p, q, one] = todo.pop();
    const m = p.add(q).div(Q2);
    const [left, right] = [arc(p, m), arc(m, q)];
    const both = left.add(right);
    const gap = both.sub(one);
    if (
      gap
        .abs()
        .div(fifteen)
        .cmp(allowed.mul(q.sub(p)).div(b.sub(a))) <= 0
    ) {
      sum = sum.add(both).add(gap.div(fifteen));
      rows.push([show(p), show(q), show(both)]);
    } else todo.push([m, q, right], [p, m, left]);
    if (rows.length + todo.length > MOST_PIECES) {
      throw new MathConvergenceError(`Even ${MOST_PIECES} pieces aren't enough for this error.`, {
        hint: 'Allow a larger error, or cut the range where the curve has a corner or a pole.',
      });
    }
  }
  const steps = [
    ['Work out each piece twice: as one arc of a parabola, and as two arcs over its halves.', null],
    [
      "If the two are close, 1/15 of their difference says how large the error still is. If that's too much, cut the piece in half and look at both parts.",
      null,
    ],
  ];
  const note = [`${rows.length} ${rows.length === 1 ? 'piece' : 'pieces'} and ${seen.size} heights.`, offBy(sum, truthOf(f, a, b))].filter(Boolean).join(' ');
  return [tree(sum), steps, note, { head: ['From', 'To', 'Area'], rows: rows.slice(0, MOST_ROWS) }];
}

/** The largest degree for which a rule for areas is always right. */
export function exactFor(places, weights, low, high) {
  const [a, b] = endsOf(low, high);
  const [ps, ws] = [places.map(valueOf), weights.map(valueOf)];
  if (!(ps.length >= 1 && ps.length <= 12) || ps.length !== ws.length) {
    throw new MathShapeError("This needs a list of places and a list of weights that's just as long.", {
      hint: 'An example: exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2).',
    });
  }
  const rows = [];
  let good = -1;
  for (let k = 0; k < 2 * ps.length + 2; k += 1) {
    const said = total(ps.map((p, i) => ws[i].mul(powerOf(p, k))));
    const truth = b
      .pow(k + 1)
      .sub(a.pow(k + 1))
      .div(whole(k + 1));
    rows.push([k === 0 ? '1' : k === 1 ? 'x' : `x^${k}`, show(said), show(truth)]);
    if (
      said
        .sub(truth)
        .abs()
        .cmp(pr.ten(-25).mul(Q1.add(truth.abs()))) >= 0
    )
      break;
    good = k;
  }
  const steps = [["Try the rule on 1, x, x^2 and so on. A rule that's right for these is right for all their mixes, so for every polynomial.", null]];
  const note = good < 0 ? 'The weights have to add up to the length of the range.' : '';
  return [good < 0 ? ['word', 'none'] : num(good), steps, note, { head: ['Power', 'The rule says', 'True area'], rows }];
}

/** Four rules for an area, all with the same number of heights. */
export function race(e, low, high, n) {
  const [, f] = ruleOf(e, true);
  const [a, b] = endsOf(low, high);
  if (!(n >= 3 && n <= 11) || n % 2 === 0)
    throw new MathLimitError('The number of heights has to be 3, 5, 7, 9 or 11, because arcs of parabolas need an odd number.');
  const truth = truthOf(f, a, b);
  if (!truth) {
    throw new MathConvergenceError("The true area can't be found with enough digits, so there's nothing to compare with.", {
      hint: 'Cut the range where the curve has a corner or a pole.',
    });
  }
  const [fine, wide] = [slants(f, a, b, n - 1), slants(f, a, b, (n - 1) / 2)];
  const ways = [
    ['trapezoids', fine],
    ['middles', flats(f, a, b, n)[0]],
    ['parabolas', fine.mul(whole(4)).sub(wide).div(whole(3))],
    ['Gauss', gaussSum(f, a, b, n)[0]],
  ];
  const gaps = ways.map(([, v]) => v.sub(truth).abs()).map((v) => (isTiny(v) ? Q0 : v));
  const best = gaps.reduce((m, v, k) => (v.cmp(gaps[m]) < 0 ? k : m), 0);
  const rows = ways.map(([way, v], k) => [way, show(v), small(gaps[k])]);
  const steps = [[`Each rule may look at ${n} heights. The true area is ${show(truth)}.`, null]];
  return [['word', ways[best][0]], steps, "That's the rule with the smallest error here.", { head: ['Rule', 'Area', 'Error'], rows }];
}

// --- darts -----------------------------------------------------------------------------------

/** The next number of a simple random generator, the same on every machine. */
const shot = (seed) => (seed * 48271) % 2147483647;

/** A result of the computer's own numbers. The last digits don't count. */
export function rough(v, figures) {
  if (Math.abs(v) <= 1e-14) return '0';
  const [digits, exp] = v.toExponential(12).split('e');
  return short(new Q(BigInt(digits.replace('.', ''))).mul(pr.ten(Number(exp) - 12)), figures);
}

/** An integral over a box from random points. */
export function darts(e, spans, n) {
  const names = spans.map(([x]) => x);
  if (!(spans.length >= 1 && spans.length <= 6) || new Set(names).size < names.length || letters(e).some((x) => !names.includes(x))) {
    throw new MathShapeError('Each letter needs exactly one range.', { hint: 'An example: darts(x*y, (x, 0, 1), (y, 0, 2), 1000).' });
  }
  count(n, 10, MOST_DARTS, 'darts');
  if (spans.some(([, a, b]) => letters(a).length || letters(b).length)) {
    throw new MathDomainError('Here, the borders of a range have to be numbers, because the darts fly at a box.');
  }
  const borders = spans.map(([, a, b]) => [evalf(a), evalf(b)]);
  if (borders.some(([a, b]) => a >= b)) throw new MathDomainError('The first border has to be smaller than the second one.');
  const box = borders.reduce((v, [a, b]) => v * (b - a), 1);
  const [f, rows, spot] = [compileReal(e), [], {}];
  let [seed, sum, squares] = [123456789, 0, 0];
  for (let k = 1; k <= n; k += 1) {
    borders.forEach(([a, b], i) => {
      seed = shot(seed);
      spot[names[i]] = a + ((b - a) * seed) / 2147483647;
    });
    const y = f(spot);
    if (!Number.isFinite(y)) throw new MathDomainError('The function has no value at one of the darts.');
    sum += y;
    squares += y * y;
    if (k === n || k === 10 || k === 100 || k === 1000 || k === 10000) {
      const spread = Math.sqrt(Math.max(squares / k - (sum / k) ** 2, 0) / k) * box;
      rows.push([String(k), rough((sum / k) * box, 5), rough(spread, 2)]);
    }
  }
  const [, area, spread] = rows[rows.length - 1];
  const steps = [
    [`Throw ${n} darts at random places of the box, and take the mean of all the heights: ${rough(sum / n, 5)}`, null],
    [`Multiply it by the size of the box, ${rough(box, 5)}.`, null],
  ];
  const note = `The error is usually about ${spread}. For one more digit, you need 100 times as many darts.`;
  return [numberTree(area.replace('*10^', 'e')), steps, note, { head: ['Darts', 'Estimate', 'Usual error'], rows }];
}

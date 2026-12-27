/**
 * Rows of numbers: finding their rule, going on with them, and adding them up.
 * Mirrors src/sparkquill/mathkit/series.py. A step is [what was done, tree or
 * null]; what a function finds is [value, steps, note].
 */
import { MathDomainError, MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { Q, gcdBig } from './rational.js';
import { coefficients, factor, polyExpr, simplify, trim } from './algebra.js';
// prettier-ignore
import { MINUS, ONE, ZERO, add, div, evalf, expand, has, isInt, isNum, isZero, letters, mul, neg, num, power, sub, subs, sym, treeOf,
  writtenTerms } from './expr.js';
import { combinations } from './numbers.js';
import { toText } from './syntax.js';

export const MAX_SHOWN = 200; // numbers in one list
const MAX_WRITTEN = 6; // a sum with more terms than this isn't written out as a step
const MAX_POWER = 12;
const ORDINAL = ['numbers', 'squares', 'cubes'];
const ROUNDS = ['', 'one round', 'two rounds', 'three rounds'];

const say = (e) => toText(treeOf(e));
const listed = (vs) => vs.map(say).join(', ');
const row = (vs) => ['group', '[', ']', ...vs.map(treeOf)];
const [T1, T2] = [
  ['num', '1'],
  ['num', '2'],
];
const choose = (n, k) => new Q(combinations(BigInt(n), BigInt(k)));
const at = (e, k, v) => simplify(subs(e, { [k]: num(v) }));

// --- adding up ----------------------------------------------------------------

/** The sum of `k^p` for `k` from 1 to `n`, as a polynomial in `n` (lowest power first). */
export function powerSum(p) {
  const found = [];
  for (let m = 0; m <= p; m += 1) {
    const out = Array.from({ length: m + 2 }, (_, j) => choose(m + 1, j));
    out[0] = out[0].sub(new Q(1));
    found.forEach((lower, j) => {
      lower.forEach((c, i) => {
        out[i] = out[i].sub(choose(m + 1, j).mul(c));
      });
    });
    found.push(trim(out.map((c) => c.div(new Q(m + 1)))));
  }
  return found[p];
}

/** What each value of `t` is multiplied by to get the next one, when that is always the same. */
function ratio(t, k) {
  if (isZero(t)) return null;
  const r = simplify(div(subs(t, { [k]: add(sym(k), ONE) }), t));
  return has(r, k) ? null : r;
}

/** The well-known formula for the sum of the first numbers, squares or cubes, the way books write it. */
function formula(p, n) {
  const t = treeOf(n);
  const up = ['add', t, T1];
  if (p === 1) return ['div', ['mul', t, up], T2];
  if (p === 2) return ['div', ['mul', t, up, ['add', ['mul', T2, t], T1]], ['num', '6']];
  return ['div', ['mul', ['pow', t, T2], ['pow', up, T2]], ['num', '4']];
}

/** The sum of `count` terms that are each `r` times the one before, and how it is worked out. */
function geometric(t, r, k, a, count) {
  const first = at(t, k, a);
  const full = ['pow', treeOf(r), treeOf(count)];
  const words = say(r);
  const by = /^[\p{L}\p{N}]+$/u.test(words) ? words : `(${words})`;
  const grows = !letters(r).length && evalf(r) > 1;
  const top = grows ? ['add', full, ['neg', T1]] : ['add', T1, ['neg', full]];
  const low = grows ? ['add', treeOf(r), ['neg', T1]] : ['add', T1, ['neg', treeOf(r)]];
  const down = isNum(r) && evalf(r) > 0 ? words : by;
  const how = grows ? `(${words}^m - 1)/(${words} - 1)` : `(1 - ${by}^m)/(1 - ${down})`;
  const out = simplify(div(mul(first, sub(ONE, power(r, count))), sub(ONE, r)));
  const put = ['div', first.key === '1' ? top : ['mul', treeOf(first), top], low];
  return [out, [[`Each term is ${words} times the one before. With m terms, the sum is the first term times ${how}.`, put]]];
}

/** The sum of `e` for `k` from `a` (a whole Number) to `b` as one formula. `b` can hold letters. */
export function closedSum(typed, k, a, b) {
  if (has(b, k)) throw new MathDomainError(`The letter ${k} counts the terms, so the last number can't have it.`);
  const e = expand(typed);
  const plain = [];
  const rows = [];
  for (const t of writtenTerms(e)) {
    if (coefficients(t, k)) {
      plain.push(t);
      continue;
    }
    const r = ratio(t, k);
    if (!r) {
      throw new MathUnsolvedError('SparkQuill has no formula for this sum.', {
        hint: 'It knows powers of the counting letter, such as k^2, and terms such as 3*2^k.',
      });
    }
    rows.push([t, r]);
  }
  const count = sub(b, num(a - 1));
  const out = [];
  const steps = [];
  const cs = plain.length ? coefficients(add(...plain), k) : [];
  if (cs.length - 1 > MAX_POWER) throw new MathLimitError(`The power of ${k} can be at most ${MAX_POWER} here.`);
  const show = cs.length <= 4 && (a === 1 || !cs.length || (a === 0 && isZero(cs[0])));
  cs.forEach((c, p) => {
    if (isZero(c)) return;
    const whole = polyExpr(powerSum(p), k);
    out.push(mul(c, sub(subs(whole, { [k]: b }), subs(whole, { [k]: num(a - 1) }))));
    if (show && p === 0) steps.push([`The number ${say(c)}, added ${say(b)} times:`, treeOf(mul(c, b))]);
    else if (show) steps.push([`The sum of the ${ORDINAL[p - 1]} from 1 to ${say(b)}:`, formula(p, b)]);
  });
  for (const [t, r] of rows) {
    const [s, how] = geometric(t, r, k, a, count);
    out.push(s);
    steps.push(...how);
  }
  let total = out.length ? simplify(add(...out)) : ZERO;
  if (!rows.length && letters(total).length === 1) total = factor(total);
  const scaled = show && cs.length > 1 && cs.some((c) => !isZero(c) && c.key !== '1');
  if (out.length > 1 || scaled) {
    const how = cs.length > 1 ? 'Multiply each sum by the number in front of it, and add them up.' : 'Add them up.';
    steps.push([how, treeOf(total)]);
  } else if (steps.length && toText(steps.at(-1)[1]) !== say(total)) {
    steps.push(['Work it out.', treeOf(total)]);
  }
  let note = letters(b).length ? `This is true for every whole number ${say(b)} from ${a} on.` : '';
  if (rows.some(([, r]) => letters(r).length)) note = `This is true when ${say(rows[0][1])} isn't 1.`;
  return [total, show ? steps : [], note];
}

/** How a sum of numbers is worked out: written out when it is short, with a formula when it is long. */
export function sumSteps(e, k, a, b) {
  const count = b - a + 1;
  if (count < 2 || letters(e).some((x) => x !== k)) return [];
  const [first, last] = [a, b].map((v) => at(e, k, v));
  if (count <= MAX_WRITTEN) {
    return [['Put in each number and add.', ['add', ...Array.from({ length: count }, (_, i) => treeOf(at(e, k, a + i)))]]];
  }
  const cs = coefficients(e, k);
  if (cs?.length === 2) {
    const words = `The ${count} terms go from ${say(first)} to ${say(last)} in equal steps. Add the first and the last, multiply by the number of terms, and take half.`;
    return [[words, ['div', ['mul', ['num', String(count)], ['add', treeOf(first), treeOf(last)]], T2]]];
  }
  const r = ratio(e, k);
  if (r && r.key !== '1') return geometric(e, r, k, a, num(count))[1];
  return cs && a === 1 && cs.length <= 4 && cs.every(isNum) ? closedSum(e, k, a, num(b))[1] : [];
}

/** The sum of `e` for `k` from `a` on without end, when every part of it is geometric. */
export function endlessSum(e, k, a) {
  if (isZero(e)) return [ZERO, [], ''];
  const whole = ratio(e, k);
  const parts = whole ? [[e, whole]] : writtenTerms(expand(e)).map((t) => [t, ratio(t, k)]);
  const noSum = () => new MathDomainError("This series has no sum: its terms don't shrink.");
  if (parts.some(([, r]) => !r)) {
    if (coefficients(e, k)) throw noSum();
    throw new MathUnsolvedError('Only a geometric series can be added up without end here.');
  }
  if (parts.some(([, r]) => !letters(r).length && Math.abs(evalf(r)) >= 1)) throw noSum();
  const out = [];
  const steps = [];
  let note = '';
  for (const [t, r] of parts) {
    const first = at(t, k, a);
    out.push(simplify(div(first, sub(ONE, r))));
    const words = `Each term is ${say(r)} times the one before, so the sum is the first term divided by 1 minus ${say(r)}.`;
    steps.push([words, ['div', treeOf(first), ['add', T1, ['neg', treeOf(r)]]]]);
    if (letters(r).length) note = `This is true when ${say(r)} is between -1 and 1.`;
  }
  const total = simplify(add(...out));
  if (out.length > 1) steps.push(['Add them up.', treeOf(total)]);
  return [total, steps, note];
}

// --- rows of numbers ----------------------------------------------------------

/** The values of `e` for `k` from `a` to `b`. */
export function terms(e, k, a, b) {
  if (b < a) throw new MathDomainError('The last number must not be below the first.');
  if (b - a >= MAX_SHOWN) throw new MathLimitError(`At most ${MAX_SHOWN} numbers can be listed.`);
  return Array.from({ length: b - a + 1 }, (_, i) => at(e, k, a + i));
}

/** `count` numbers that begin with `start`. `e` makes the next one from the last ones, oldest first; `n` in it is the place. */
export function iterate(e, names, start, count) {
  if (names.length !== start.length || new Set(names).size !== names.length) {
    throw new MathShapeError('Each letter needs one number to start with.', { hint: 'An example: iterate(a + b, [a, b], [1, 1], 10).' });
  }
  if (count < start.length || count > MAX_SHOWN) throw new MathLimitError(`The number of terms must be from ${start.length} to ${MAX_SHOWN}.`);
  const out = [...start];
  while (out.length < count) {
    const last = out.slice(-names.length);
    out.push(simplify(subs(e, { n: num(out.length + 1), ...Object.fromEntries(names.map((x, i) => [x, last[i]])) })));
  }
  return out;
}

const pairs = (vs, make) => vs.slice(1).map((b, i) => make(vs[i], b));
const differences = (vs) => pairs(vs, (a, b) => simplify(sub(b, a)));
const allSame = (vs) => vs.every((v) => v.key === vs[0].key);

/** Equal steps. */
function steady(vs, n) {
  const d = differences(vs);
  if (!allSame(d)) return null;
  if (isZero(d[0])) return [vs[0], [['Every number is the same.', null]]];
  const gone = sub(n, ONE);
  const rule = simplify(expand(add(vs[0], mul(gone, d[0]))));
  const by = !letters(d[0]).length && evalf(d[0]) < 0 ? `${say(neg(d[0]))} less` : `${say(d[0])} more`;
  return [
    rule,
    [
      [`Each number is ${by} than the one before.`, null],
      [`The number at place ${say(n)} is the first number and ${say(gone)} steps.`, ['add', treeOf(vs[0]), ['mul', treeOf(gone), treeOf(d[0])]]],
      ['Multiply out and collect.', treeOf(rule)],
    ],
  ];
}

/** Equal factors. */
function times(vs, n) {
  if (vs.some(isZero)) return null;
  const r = pairs(vs, (a, b) => simplify(div(b, a)));
  if (!allSame(r)) return null;
  const gone = sub(n, ONE);
  const rule = vs[0].key === r[0].key ? power(r[0], n) : mul(vs[0], power(r[0], gone));
  const grown = treeOf(power(r[0], gone));
  const steps = [
    [`Each number is ${say(r[0])} times the one before.`, null],
    [`The number at place ${say(n)} is the first number, multiplied ${say(gone)} times.`, vs[0].key === '1' ? grown : ['mul', treeOf(vs[0]), grown]],
  ];
  if (toText(steps[1][1]) !== say(rule)) steps.push(['Write it shorter.', treeOf(rule)]);
  return [rule, steps];
}

/** A polynomial: after some rounds, the differences are all the same. */
function powerRule(vs, n) {
  if (!vs.every(isNum)) return null;
  const rows = [vs];
  while (rows.at(-1).length > 1 && !allSame(rows.at(-1))) rows.push(differences(rows.at(-1)));
  const deg = rows.length - 1;
  const end = rows[deg];
  if (deg < 2 || end.length < 2) return null;
  // Newton's formula: the first number of each row, times (n - 1)(n - 2).../deg!
  const out = [];
  let part = ONE;
  let below = 1n;
  rows.forEach((r, i) => {
    out.push(mul(r[0], part));
    part = mul(part, sub(n, num(i + 1)), num(1, i + 1));
    if (i) below *= BigInt(i);
  });
  const rule = simplify(expand(add(...out)));
  const top = power(n, num(deg));
  const lead = mul(div(end[0], num(below)), top);
  const steps = [['Take each number away from the next one.', row(rows[1])]];
  steps.push(...rows.slice(2).map((r) => ['Do the same with those differences.', row(r)]));
  const why = `They are all the same after ${ROUNDS[deg] || `${deg} rounds`}, so the highest power is ${say(top)}.`;
  steps.push([`${why} The number in front of it is ${say(end[0])} divided by ${deg}!, which is ${below}.`, treeOf(lead)]);
  const rest = simplify(sub(rule, lead));
  if (!isZero(rest)) {
    steps.push([`Take ${say(lead)} away from every number. What is left has this rule.`, treeOf(rest)], ['Add the two parts.', treeOf(rule)]);
  }
  return [rule, steps];
}

/** Times the same number and then plus the same number. */
function affine(vs, n) {
  if (vs.length < 4 || !vs.every(isNum) || isZero(sub(vs[1], vs[0]))) return null;
  const r = simplify(div(sub(vs[2], vs[1]), sub(vs[1], vs[0])));
  const c = simplify(sub(vs[1], mul(r, vs[0])));
  if (r.key === '1' || isZero(r) || pairs(vs, (a, b) => simplify(add(mul(r, a), c)).key !== b.key).includes(true)) return null;
  const fixed = simplify(div(c, sub(ONE, r)));
  const first = simplify(sub(vs[0], fixed));
  const rule = add(first.key === r.key ? power(r, n) : mul(first, power(r, sub(n, ONE))), fixed);
  const then = evalf(c) > 0 ? `plus ${say(c)}` : `minus ${say(neg(c))}`;
  const why = `The number ${say(fixed)} would stay the same under this rule. Take it away from every number, and each one is ${say(r)} times the one before.`;
  return [
    rule,
    [
      [`Each number is ${say(r)} times the one before, ${then}.`, null],
      [why, row(vs.map((v) => simplify(sub(v, fixed))))],
      ['So the rule has two parts.', treeOf(rule)],
    ],
  ];
}

const simple = (vs, n) => steady(vs, n) || times(vs, n) || powerRule(vs, n);

/** Fractions with a rule on top and a rule below. */
function fractions(vs, n) {
  if (!vs.every(isNum) || vs.every(isInt)) return null;
  const [top, low] = [vs.map((v) => num(v.q.n)), vs.map((v) => num(v.q.d))];
  const [a, b] = [simple(top, n), simple(low, n)];
  if (!a || !b) return null;
  const rule = div(a[0], b[0]);
  return [
    rule,
    [
      ['Look at the tops of the fractions.', row(top)],
      ['Their rule:', treeOf(a[0])],
      ['Look at the bottoms.', row(low)],
      ['Their rule:', treeOf(b[0])],
      ['Put one over the other.', treeOf(rule)],
    ],
  ];
}

/** Fractions that were shortened, such as 1/3, 1/2, 3/5, 2/3: equal steps on top and below, once they are written as 1/3, 2/4, 3/5, 4/6. */
function shortened(vs, n) {
  if (vs.length < 4 || !vs.every(isNum) || vs.every(isInt)) return null;
  // a*k + b - v*(c*k + d) = 0 for the first three places, by Cramer's rule
  const rows = vs.slice(0, 3).map(({ q: v }, i) => [new Q(i + 1), new Q(1), v.neg().mul(new Q(i + 1)), v.neg()]);
  const found = [0, 1, 2, 3].map((skip) => {
    const [[p, q, r], [s, t, u], [x, y, z]] = rows.map((row) => row.filter((_, i) => i !== skip));
    const cross = (e, f, g, h) => e.mul(f).sub(g.mul(h));
    const v = p
      .mul(cross(t, z, u, y))
      .sub(q.mul(cross(s, z, u, x)))
      .add(r.mul(cross(s, y, t, x)));
    return skip % 2 ? v.neg() : v;
  });
  const line = ([f, g], k) => f.mul(new Q(k)).add(g);
  const [up, down] = [found.slice(0, 2), found.slice(2)];
  if (!down[0].sign || vs.some(({ q: v }, i) => !line(down, i + 1).sign || line(up, i + 1).sub(v.mul(line(down, i + 1))).sign)) return null;
  const whole = found.reduce((m, f) => (m / gcdBig(m, f.d)) * f.d, 1n);
  const shared = found.reduce((m, f) => gcdBig(m, (f.n * whole) / f.d), 0n);
  const scale = new Q(down[0].sign > 0 ? whole : -whole, shared);
  const [top, low] = [up, down].map((pair) => pair.map((f) => f.mul(scale)));
  const written = vs.map((_, i) => ['div', treeOf(num(line(top, i + 1))), treeOf(num(line(low, i + 1)))]);
  const rule = div(...[top, low].map(([f, g]) => add(mul(num(f), n), num(g))));
  const why = 'Some fractions were shortened. Written like this, the tops and the bottoms go in equal steps.';
  return [
    rule,
    [
      [why, ['group', '[', ']', ...written]],
      ['Put the rule for the tops over the rule for the bottoms.', treeOf(rule)],
    ],
  ];
}

/** The signs take turns. */
function signs(vs, n) {
  if (vs.some((v) => letters(v).length || isZero(v))) return null;
  const below = vs.map((v) => evalf(v) < 0);
  if (pairs(below, (a, b) => a === b).includes(true)) return null;
  const plain = vs.map((v, i) => (below[i] ? neg(v) : v));
  const found = simple(plain, n) || fractions(plain, n) || shortened(plain, n);
  if (!found) return null;
  const flip = power(MINUS, below[0] ? n : add(n, ONE));
  const rule = mul(flip, found[0]);
  return [rule, [['The signs take turns. Leave them out first.', row(plain)], ...found[1], [`${say(flip)} gives the signs back.`, treeOf(rule)]]];
}

/** Each number from the two before it: the next three numbers, and the rule in words. */
function twoBack(vs) {
  if (vs.length < 5 || !vs.every(isNum)) return null;
  const qs = vs.map((v) => v.q);
  const [a, b, c, d] = qs;
  const det = a.mul(c).sub(b.mul(b));
  if (!det.sign) return null;
  const q = c.mul(c).sub(b.mul(d)).div(det);
  const p = a.mul(d).sub(b.mul(c)).div(det);
  const next = (x, y) => q.mul(x).add(p.mul(y));
  if (!q.sign || qs.slice(2).some((z, i) => next(qs[i], qs[i + 1]).sub(z).sign)) return null;
  for (let i = 0; i < 3; i += 1) qs.push(next(qs.at(-2), qs.at(-1)));
  const [older, newer] = [num(q), num(p)];
  let words = `Each number is ${say(newer)} times the one before it, plus ${say(older)} times the one before that.`;
  if (older.key === '1' && newer.key === '1') words = 'Each number is the sum of the two before it.';
  else if (!p.sign) words = `Each number is ${say(older)} times the number two places before it.`;
  return [qs.slice(-3).map((v) => num(v)), [[words, null]]];
}

/** The three numbers after the first `count` ones, in words. A rule such as 1/(n - 6) ends at some place. */
function ahead(rule, name, count) {
  const next = [];
  try {
    for (const i of [1, 2, 3]) next.push(at(rule, name, count + i));
  } catch (err) {
    if (!(err instanceof MathDomainError)) throw err;
    return `The rule has no value at place ${count + next.length + 1}.`;
  }
  return `The next numbers are ${listed(next)}.`;
}

/** The rule of a row of numbers for the place `n`, or the next three numbers when there is a rule without a short formula. */
export function findRule(typed) {
  if (typed.length < 3) throw new MathShapeError('Give at least three numbers.', { hint: 'An example: sequence(2, 5, 8, 11).' });
  if (typed.length > MAX_SHOWN) throw new MathLimitError(`At most ${MAX_SHOWN} numbers can be looked at.`);
  const vs = typed.map(simplify);
  const used = new Set(vs.flatMap(letters));
  const free = [...'nkmjpqrst', ...Array.from({ length: MAX_SHOWN + 1 }, (_, i) => `n_${i}`)];
  const name = free.find((x) => !used.has(x));
  const n = sym(name);
  for (const find of [steady, times, powerRule, affine, signs, fractions, shortened]) {
    const found = find(vs, n);
    if (found) {
      return [...found, `${ahead(found[0], name, vs.length)} ${say(n)} is the place, and the first place is 1.`];
    }
  }
  const found = twoBack(vs);
  if (found) return [...found, 'These are the next three numbers.'];
  throw new MathUnsolvedError("SparkQuill can't see a rule in these numbers.", {
    hint: 'More numbers can help: it needs at least one more than the rule itself uses.',
  });
}

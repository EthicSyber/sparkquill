/**
 * Integrals over areas and solids: one after the other, in another order, in
 * round coordinates, and what they're good for. Mirrors
 * src/sparkquill/mathkit/volumes.py. Every function that is exported gives back
 * [value, steps, note, table], besides the helpers for other files. A range is a letter with its two borders. The
 * inside integral comes first, and its borders may use the letters after it.
 */
// prettier-ignore
import { MathConvergenceError, MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { onlyThese, simplify, solve } from './algebra.js';
import { diff, limit, quad } from './calculus.js';
// prettier-ignore
import { ONE, PI, TWO, ZERO, add, compileReal, decimal, div, evalf, expand, fn, has, isNum, isZero, letters, mul, neg, num, power, sub, subs, sym, treeOf, walk } from './expr.js';
import { definite } from './integrals.js';
import { det } from './matrix.js';
import { say, table } from './spans.js';

const NOT_THERE = 'This integral does not exist: the function has no value somewhere in the region, or it grows without end.';
const NOT_FOUND = "SparkQuill can't find this integral in exact form.";
const MAX_BOXES = 200;
/** Places and weights for areas as decimals: Gauss and Legendre, 12 for each piece. */
const SPOTS = [
  [0.1252334085114689, 0.2491470458134028],
  [0.3678314989981802, 0.2334925365383548],
  [0.5873179542866175, 0.2031674267230659],
  [0.7699026741943047, 0.1600783285433462],
  [0.9041172563704749, 0.1069393259953184],
  [0.9815606342467192, 0.0471753363865118],
];
const GAUSS = [-1, 1].flatMap((s) => SPOTS.map(([p, w]) => [s * p, w]));
const TRIED = [0.013, 0.21, 0.39, 0.52, 0.68, 0.83, 0.987];

const isFloat = (v) => typeof v === 'number';
export const floatOf = (v) => (isFloat(v) ? v : evalf(v));
const bordersOf = (ranges) => ranges.flatMap(([, a, b]) => [a, b]);
const running = (ranges) => ranges.map(([n, a, b]) => [n, compileReal(a), compileReal(b)]);
const told = (words) => [words, null];
const joined = (...notes) => notes.filter(Boolean).join(' ');

/** 0 for what's only left over from rounding. */
const clean = (v) => (Math.abs(v) < 1e-11 ? 0 : v);

/** What a piece of work gives, or `other` if there is no value. */
function attempt(work, other) {
  try {
    return work();
  } catch (err) {
    onlyThese(err, MathError);
    return other;
  }
}

/** Checks that every border only needs letters that come later. */
export function checked(ranges) {
  const names = ranges.map(([n]) => n);
  if (new Set(names).size < names.length) throw new MathSyntaxError('Every range needs a letter of its own.');
  ranges.forEach(([n, a, b], i) => {
    const wrong = names.slice(0, i + 1).find((m) => has(a, m) || has(b, m));
    if (wrong)
      throw new MathShapeError(`The borders of ${n} can't use the letter ${wrong}.`, {
        hint: 'The inside integral comes first. Its borders may use the letters of the ranges after it, as in (y, 0, x), (x, 0, 2).',
      });
  });
  return ranges;
}

/** Places between two borders, with their weights. An endless side is squeezed. */
function spots(low, high, pieces) {
  if (low === -Infinity && high === Infinity) return spots(-1, 1, pieces * 2).map(([t, w]) => [t / (1 - t * t), (w * (1 + t * t)) / (1 - t * t) ** 2]);
  if (high === Infinity) return spots(0, 1, pieces * 2).map(([t, w]) => [low + t / (1 - t), w / (1 - t) ** 2]);
  if (low === -Infinity) return spots(0, 1, pieces * 2).map(([t, w]) => [high - t / (1 - t), w / (1 - t) ** 2]);
  const half = (high - low) / pieces / 2;
  const out = [];
  for (let k = 0; k < pieces; k++) for (const [p, w] of GAUSS) out.push([low + half * (2 * k + 1 + p), half * w]);
  return out;
}

/** Whether a function and its borders have no letters but the ones of the ranges. */
function isKnown(e, ranges) {
  const names = ranges.map(([n]) => n);
  return [e, ...bordersOf(ranges)].every((p) => letters(p).every((n) => names.includes(n)));
}

/** The whole integral as a decimal, from many places, and the same without any minus. */
function total(e, ranges, pieces) {
  const f = compileReal(e);
  const borders = running(ranges).reverse();
  const part = (k, at) => {
    if (k === borders.length) {
      const v = f(at);
      if (!Number.isFinite(v)) throw new MathDomainError(NOT_THERE);
      return [v, Math.abs(v)];
    }
    const [n, a, b] = borders[k];
    let [out, size] = [0, 0];
    for (const [v, w] of spots(a(at), b(at), pieces)) {
      const [one, two] = part(k + 1, { ...at, [n]: v });
      out += w * one;
      size += Math.abs(w) * two;
    }
    return [out, size];
  };
  return part(0, {});
}

/** The integral as a decimal that two different ways agree on. */
function decimalOf(e, ranges) {
  if (!isKnown(e, ranges)) throw new MathUnsolvedError(NOT_FOUND);
  if (ranges.length === 1) {
    const [[x, a, b]] = ranges;
    return clean(quad(compileReal(e), x, evalf(a), evalf(b)));
  }
  const [one, small] = total(e, ranges, 2);
  const [two, large] = total(e, ranges, 3);
  if (Math.abs(one - two) > 1e-9 * Math.max(1, Math.abs(two)) || Math.abs(small - large) > 0.01 * large) throw new MathUnsolvedError(NOT_FOUND);
  return clean(two);
}

/** A few places all over a region. */
function places(ranges) {
  let out = [{}];
  for (const [n, a, b] of running(ranges).reverse())
    out = out.flatMap((at) => {
      const [low, high] = [a(at), b(at)];
      return TRIED.map((t) => {
        let v = low + (high - low) * t;
        if (low === -Infinity && high === Infinity) v = (2 * t - 1) / (t - t * t);
        else if (high === Infinity) v = low + t / (1 - t);
        else if (low === -Infinity) v = high - t / (1 - t);
        return { ...at, [n]: v };
      });
    });
  return out;
}

/** Without the absolute values whose inside keeps its sign in the whole region. */
export function plain(e, ranges) {
  for (const t of [...walk(e)].filter((p) => p.kind === 'f' && p.name === 'abs')) {
    const u = t.args[0];
    if (!isKnown(u, ranges)) continue;
    const values = attempt(() => places(ranges).map(compileReal(u)), null);
    if (!values) continue;
    if (values.every((v) => v >= -1e-12)) e = subs(e, { [t.key]: u });
    else if (values.every((v) => v <= 1e-12)) e = subs(e, { [t.key]: neg(u) });
  }
  return simplify(e);
}

export const callOf = (e, [n, a, b]) => ['call', 'integrate', treeOf(e), ['sym', n], treeOf(a), treeOf(b)];

function still(names) {
  if (!names.length) return '';
  return names.length === 1 ? ` Treat ${names[0]} like a number.` : ` Treat ${names.slice(0, -1).join(', ')} and ${names.at(-1)} like numbers.`;
}

/** The integrals from the inside to the outside: the value, the steps and a note. */
function oneByOne(e, ranges) {
  const steps = [];
  let now = e;
  for (const [k, r] of ranges.entries()) {
    const rest = ranges.slice(k + 1);
    const spoken = k === 0 ? 'First the inside. ' : rest.length ? 'Now the next one. ' : 'Now the outside. ';
    const where = ranges.length === 1 ? '' : spoken;
    const used = letters(now).filter((n) => n !== r[0]);
    let made;
    try {
      made = definite(now, ...r);
    } catch (err) {
      onlyThese(err, MathUnsolvedError, MathLimitError);
      const out = decimalOf(now, ranges.slice(k));
      const words = `${where}SparkQuill finds no antiderivative for ${r[0]}, so it adds up very many small parts.`;
      return [out, [...steps, [words, callOf(now, r)]], 'This is a decimal. In another order, there may be an exact value.'];
    }
    const value = rest.length ? plain(made[0], rest) : simplify(made[0]);
    const words = `${where}Integrate for ${r[0]}.${still(used)}`;
    const f = made[1].findLast(([said]) => said.includes('antiderivative'))?.[1];
    if (isNum(now) || !f) steps.push([words, ['rel', '=', callOf(now, r), treeOf(value)]]);
    else steps.push([words, callOf(now, r)], ['An antiderivative:', f], [`Put in the borders for ${r[0]}, and subtract.`, treeOf(value)]);
    now = value;
  }
  return [now, steps, ''];
}

/** Compares a value with a decimal from many places. */
function check(value, e, ranges) {
  if ((!isFloat(value) && letters(value).length) || !isKnown(e, ranges)) return;
  const isOpen = bordersOf(ranges).some((v) => has(v, '#inf'));
  const one = attempt(() => total(e, ranges, 2), null);
  const two = isOpen || !one ? one : attempt(() => total(e, ranges, 3), null);
  if (!one || !two) throw new MathDomainError(NOT_THERE);
  const [[guess, small], [, large]] = [one, two];
  if (Math.abs(guess - floatOf(value)) > (isOpen ? 0.05 : 0.02) * Math.max(1, Math.abs(guess)) || Math.abs(small - large) > 0.03 * large)
    throw new MathDomainError(NOT_THERE);
}

export function integral(e, ranges) {
  let made;
  try {
    made = oneByOne(e, ranges);
  } catch (err) {
    onlyThese(err, MathUnsolvedError, MathConvergenceError);
    if (bordersOf(ranges).some((v) => letters(v).length)) throw err;
    ranges = [...ranges].reverse();
    const [value, steps, note] = oneByOne(e, ranges);
    made = [value, [told('In this order, there is no antiderivative. All the borders are numbers, so the other order gives the same.'), ...steps], note];
  }
  check(made[0], e, ranges);
  return made;
}

/** A warning if a border is on the wrong side. */
export function signs(ranges) {
  if (!isKnown(ZERO, ranges)) return '';
  const runs = running(ranges);
  return attempt(() => {
    for (const at of places(ranges))
      for (const [n, a, b] of runs)
        if (a(at) > b(at) + 1e-12) return `In a part of the region, the lower border of ${n} is above the upper one. This part counts with a minus.`;
    return '';
  }, '');
}

/** Two or three integrals, one after the other. */
export function several(e, ranges) {
  const [value, steps, note] = integral(e, checked(ranges));
  return [value, steps, joined(note, note && ranges.length === 2 && 'Try swaporder.', signs(ranges)), null];
}

// --- round coordinates --------------------------------------------------------

/** What x, y and z are in round coordinates, and the factor that comes with them. */
function roundOf(names) {
  const [r, t, p] = ['r', 't', 'p'].map(sym);
  const own = [...names].sort().join('');
  if (own === 'rt' || own === 'rtz') return [{ x: mul(r, fn('cos', t)), y: mul(r, fn('sin', t)) }, r];
  if (own !== 'prt') return null;
  const flat = mul(r, fn('sin', p));
  return [{ x: mul(flat, fn('cos', t)), y: mul(flat, fn('sin', t)), z: mul(r, fn('cos', p)) }, mul(power(r, TWO), fn('sin', p))];
}

const shorter = (one, two) => (two.key.length < one.key.length ? two : one);

/** A function in the new letters, as short as it gets. */
export function inNew(e, fresh, ranges) {
  let out = simplify(subs(e, fresh));
  for (const t of [...walk(out)].filter((p) => p.kind === '+')) {
    const short = simplify(expand(t));
    if (short.key.length < t.key.length) out = subs(out, { [t.key]: short });
  }
  out = simplify(out);
  return plain(shorter(out, simplify(expand(out))), ranges);
}

const KINDS = {
  polar: ['rt', 'This needs a range for r, the distance, and one for t, the angle.', 'A small piece has the area r dr dt, so multiply by r.'],
  cylinder: [
    'rtz',
    'This needs a range for z, one for r, the distance from the z-axis, and one for t, the angle.',
    'A small piece has the volume r dz dr dt, so multiply by r.',
  ],
  sphere: [
    'prt',
    'This needs a range for r, the distance from the origin, one for p, the angle from the z-axis, and one for t, the angle around it.',
    'A small piece has the volume r^2*sin(p) dr dp dt, so multiply by r^2*sin(p).',
  ],
};

/** An integral in polar, cylindrical or spherical coordinates. The function may use x, y and z. */
export function inRound(e, ranges, kind) {
  checked(ranges);
  const [wanted, problem, words] = KINDS[kind];
  const names = ranges.map(([n]) => n);
  if ([...names].sort().join('') !== wanted) throw new MathSyntaxError(problem);
  const [fresh, factor] = roundOf(names);
  const turned = inNew(e, fresh, ranges);
  const whole = simplify(mul(turned, factor));
  const rules = Object.entries(fresh).map(([n, v]) => ['rel', '=', ['sym', n], treeOf(v)]);
  const steps = [['Write the coordinates with the new letters.', ['seq', ...rules]]];
  if (turned.key !== e.key) steps.push(['Then the function is:', treeOf(turned)]);
  steps.push([words, treeOf(whole)]);
  const [value, how, note] = integral(whole, ranges);
  const isBelow = attempt(() => places(ranges).some((at) => at.r < -1e-12), false);
  const warn = isBelow ? 'r goes below 0 in a part of the region. The factor has to be a distance.' : signs(ranges);
  return [value, [...steps, ...how], joined(note, warn), null];
}

/** How many times larger a small area or volume gets: the determinant of all the slopes. */
export function areaFactor(formulas) {
  const names = [...new Set(formulas.flatMap(letters))].sort();
  if (names.length !== formulas.length)
    throw new MathShapeError(`${formulas.length} formulas need ${formulas.length} letters, and here ${names.length === 1 ? 'is' : 'are'} ${names.length}.`, {
      hint: 'An example: areafactor(r*cos(t), r*sin(t)).',
    });
  const m = formulas.map((e) => names.map((n) => simplify(diff(e, n))));
  const out = simplify(expand(det(m)));
  const what = names.length === 2 ? 'area' : 'volume';
  const steps = [
    [`All the slopes, with a column for each letter (${names.join(', ')}):`, table(m)],
    ['The determinant:', treeOf(out)],
  ];
  const note = isZero(out)
    ? `It's 0, so these formulas press every ${what} flat. They can't be used as new coordinates.`
    : `A small ${what} gets this many times larger. In an integral, multiply by its absolute value.`;
  return [out, steps, note, null];
}

// --- the other order ------------------------------------------------------------

function atEnd(e, x, v, side) {
  if (!has(e, x)) return e;
  return has(v, '#inf') ? limit(e, x, v, side) : simplify(subs(e, { [x]: v }));
}

const wholeFrom = (a, b) => Array.from({ length: b - a + 1 }, (_, k) => num(a + k));

/** Where a curve y = g(x) has the height y: x as formulas of y. */
function edgesOf(g, x, y) {
  if (!has(g, x) || has(g, '#inf')) return [];
  for (const name of ['sin', 'cos']) {
    // a single wave is turned around by hand
    const size = simplify(div(g, fn(name, sym(x))));
    if (letters(size).length) continue;
    const v = fn(`a${name}`, div(sym(y), size));
    return name === 'sin' ? [v, sub(PI, v), sub(neg(PI), v), add(mul(TWO, PI), v)] : [v, neg(v), sub(mul(TWO, PI), v)];
  }
  const found = solve(g, sym(y), x);
  if (found.rounded.length) throw new MathUnsolvedError("SparkQuill can't solve this border for the other letter.");
  return found.periodic ? found.exact.flatMap((v) => wholeFrom(-2, 2).map((k) => simplify(subs(v, { n: k })))) : [...found.exact];
}

/** The places where a border turns, between two ends. */
function turnsOf(c, x, a, b) {
  const slope = simplify(diff(c, x));
  if (!has(slope, x)) return [];
  const zeros = solve(slope, ZERO, x);
  if (zeros.rounded.length) throw new MathUnsolvedError("SparkQuill can't find where this border turns.");
  const all = zeros.periodic ? zeros.exact.flatMap((v) => wholeFrom(-9, 9).map((k) => simplify(subs(v, { n: k })))) : zeros.exact;
  return all.filter((v) => !letters(v).length && !has(v, '#i') && evalf(a) < evalf(v) && evalf(v) < evalf(b));
}

/** A place somewhere between two others, which may be endless. */
function between(p, q, near, share, middle) {
  if (p === -Infinity && q === Infinity) return middle;
  if (q === Infinity) return p + near;
  return p === -Infinity ? q - near : p + share * (q - p);
}

/** The same region with the two letters in the other order, in as many pieces as it takes. */
function turnedAround([y, g, h], [x, a, b]) {
  if ([a, b].some((v) => letters(v).length) || [g, h].some((v) => letters(v).some((n) => n !== x)))
    throw new MathShapeError('The borders outside have to be numbers, and the inside ones can only use the outside letter.');
  if (!(evalf(a) < evalf(b))) throw new MathDomainError('The lower border has to come first.');
  const [low, high] = [compileReal(g), compileReal(h)];
  if (places([[x, a, b]]).some((at) => low(at) > high(at) + 1e-12))
    throw new MathDomainError('The two borders cross inside the region.', { hint: 'Split the region where they cross.' });
  const levels = new Map();
  for (const c of [g, h]) {
    const found = [atEnd(c, x, a, 1), atEnd(c, x, b, -1)];
    if (has(c, x)) found.push(...turnsOf(c, x, a, b).map((v) => atEnd(c, x, v, 1)));
    found.forEach((v) => levels.set(v.key, v));
  }
  const sorted = [...levels.values()].sort((p, q) => (evalf(p) === evalf(q) ? 0 : evalf(p) - evalf(q)));
  const order = sorted.filter((v, k) => k === 0 || evalf(v) - evalf(sorted[k - 1]) > 1e-12);
  if (order.length > 12) throw new MathLimitError('The other order would need too many pieces.');
  const edges = [a, b, ...edgesOf(g, x, y), ...edgesOf(h, x, y)];
  const pieces = [];
  order.slice(1).forEach((d, i) => {
    const c = order[i];
    const m = between(evalf(c), evalf(d), 1.37, 0.4371, 0.37);
    const ends = new Map();
    for (const v of edges) {
      const size = attempt(() => (letters(v).length ? compileReal(v)({ [y]: m }) : evalf(v)), NaN);
      if (size >= evalf(a) - 1e-12 && size <= evalf(b) + 1e-12 && ![...ends.keys()].some((k) => Math.abs(size - k) < 1e-12)) ends.set(size, v);
    }
    const line = [...ends.keys()].sort((p, q) => (p < q ? -1 : 1));
    const run = [];
    line.slice(1).forEach((t, k) => {
      const at = { [x]: between(line[k], t, 1, 0.5, 0) };
      if (!(low(at) <= m && m <= high(at))) return;
      if (run.length && run.at(-1)[1] === line[k]) run.at(-1)[1] = t;
      else run.push([line[k], t]);
    });
    for (const [s, t] of run) {
      const [from, to] = [ends.get(s), ends.get(t)];
      const old = pieces.find((k) => k[0].key === from.key && k[1].key === to.key && k[3].key === c.key);
      if (old) old[3] = d;
      else pieces.push([from, to, c, d]);
    }
  });
  return pieces.map(([s, t, c, d]) => [
    [x, s, t],
    [y, c, d],
  ]);
}

const written = (e, pieces) => pieces.map((p) => `double(${say(e)}, ${p.map(([n, a, b]) => `(${n}, ${say(a)}, ${say(b)})`).join(', ')})`).join(' + ');

/** The same double integral with the two letters in the other order. */
export function swapOrder(e, ranges) {
  const [inner, outer] = checked(ranges);
  const pieces = turnedAround(inner, outer);
  if (!pieces.length) throw new MathDomainError('This region has no area.');
  const [[y, g, h], [x, a, b]] = [inner, outer];
  const ways = pieces.map(([, q]) => `from ${say(q[1])} to ${say(q[2])}`).join(' and ');
  const steps = [
    told(`The region: ${x} goes from ${say(a)} to ${say(b)}, and ${y} from ${say(g)} to ${say(h)}.`),
    told(`Now ${y} comes first. ${pieces.length === 1 ? 'It goes' : 'The region has to be cut, and it goes'} ${ways}.`),
    ...pieces.map(([p, q]) => told(`For a fixed ${y} from ${say(q[1])} to ${say(q[2])}, ${x} goes from ${say(p[1])} to ${say(p[2])}.`)),
  ];
  const note = attempt(() => {
    const values = pieces.map((p) => integral(e, p)[0]);
    if (!values.some(isFloat)) return `The value is ${say(simplify(add(...values)))}.`;
    return `The value is about ${decimal(
      values.reduce((s, v) => s + floatOf(v), 0),
      8,
    )}.`;
  }, '');
  return [written(e, pieces), steps, note, null];
}

// --- averages, masses and balance -----------------------------------------------

/** The coordinates in the letters of the ranges, the factor, which of them there are, and a step. */
export function spaceOf(ranges) {
  const names = checked(ranges).map(([n]) => n);
  if (names.every((n) => 'xyz'.includes(n))) return [{}, ONE, [...names].sort(), []];
  const found = roundOf(names);
  if (!found) throw new MathSyntaxError('The ranges need x and y, x, y and z, or round coordinates: r and t, r, t and z, or r, p and t.');
  const [fresh, factor] = found;
  const step = ['In round coordinates, a small piece comes with this factor:', treeOf(factor)];
  return [fresh, factor, names.length === 2 ? ['x', 'y'] : ['x', 'y', 'z'], [step]];
}

const over = (top, low) => (isFloat(top) || isFloat(low) ? floatOf(top) / floatOf(low) : simplify(div(top, low)));
export const show = (v) => (isFloat(v) ? decimal(Math.abs(v) < 1e-12 ? 0 : v, 8) : say(v));
const isNothing = (v) => (isFloat(v) ? Math.abs(v) < 1e-12 : isZero(v));

function result(e, ranges, name) {
  const [value] = integral(simplify(e), ranges);
  return [value, told(`${name}: integrate ${say(simplify(e))}. That gives ${show(value)}.`)];
}

/** The average of a function over a region. */
export function averageOver(e, ranges) {
  const [fresh, factor, , steps] = spaceOf(ranges);
  const what = ranges.length === 3 ? 'volume' : 'area';
  const [whole, one] = result(mul(inNew(e, fresh, ranges), factor), ranges, 'All the values together');
  const [size, two] = result(factor, ranges, `The ${what} of the region`);
  if (isNothing(size)) throw new MathDomainError(`This region has no ${what}.`);
  const out = over(whole, size);
  return [out, [...steps, one, two, [`Divide by the ${what}.`, isFloat(out) ? null : treeOf(out)]], '', null];
}

/** The mass and the point where a region balances, from its density. */
export function balance(density, ranges) {
  const [fresh, factor, names, steps] = spaceOf(ranges);
  const e = mul(inNew(density, fresh, ranges), factor);
  const [mass, how] = result(e, ranges, 'The mass');
  if (isNothing(mass)) throw new MathDomainError('The mass is 0, so there is no point where it balances.');
  const rows = [['mass', show(mass)]];
  const more = [];
  const out = names.map((n) => {
    const [turn, step] = result(mul(fresh[n] ?? sym(n), e), ranges, `With ${n} as an extra factor`);
    more.push(step);
    rows.push([`integral with ${n}`, show(turn)]);
    return over(turn, mass);
  });
  return [`(${out.map(show).join(', ')})`, [...steps, how, ...more, told('Divide each of them by the mass.')], '', { head: ['what', 'value'], rows }];
}

/** How hard it is to turn something around the origin, or around the z-axis. */
export function inertia(density, ranges) {
  const [fresh, factor, names, steps] = spaceOf(ranges);
  const far = inNew(add(power(sym('x'), TWO), power(sym('y'), TWO)), fresh, ranges);
  if (!['x', 'y'].every((n) => names.includes(n))) throw new MathSyntaxError('This needs ranges for x and y.');
  const e = mul(inNew(density, fresh, ranges), factor);
  const [out, how] = result(mul(far, e), ranges, 'Times the density');
  const [mass, more] = result(e, ranges, 'The mass');
  const ratio = isNothing(mass) ? ZERO : over(out, mass);
  let note = '';
  if (isFloat(ratio) || (!letters(ratio).length && evalf(ratio) > 0)) {
    const radius = isFloat(ratio) ? Math.sqrt(ratio) : simplify(fn('sqrt', ratio));
    note = `The mass is ${show(mass)}. A ring with this mass turns just as hard if its radius is ${show(radius)}.`;
  }
  const words = `The square of the distance from the ${names.length === 2 ? 'origin' : 'z-axis'}:`;
  return [out, [...steps, [words, treeOf(far)], how, more], note, null];
}

// --- boxes ------------------------------------------------------------------------

/** The volume under a surface from boxes. Each box is as high as the surface in its middle. */
export function gridSum(e, [[x, a, b, n], [y, c, d, m]]) {
  if (x === y) throw new MathSyntaxError('Every range needs a letter of its own.');
  if ([a, b, c, d].some((v) => letters(v).length || has(v, '#inf'))) throw new MathDomainError('Boxes need a rectangle, with numbers for its borders.');
  if (![n, m].every((k) => k >= 1 && k <= MAX_BOXES)) throw new MathLimitError(`The number of parts goes from 1 to ${MAX_BOXES}.`);
  if (letters(e).some((k) => k !== x && k !== y)) throw new MathDomainError('The function can only use the letters of the two ranges.');
  const [wide, deep] = [simplify(div(sub(b, a), num(n))), simplify(div(sub(d, c), num(m)))];
  const ground = simplify(mul(wide, deep));
  const steps = [told(`${n} times ${m} parts make ${n * m} boxes. Each one is ${say(wide)} by ${say(deep)}, so its bottom has the area ${say(ground)}.`)];
  if (n * m > 36) {
    const f = compileReal(e);
    const [p, q, u, v] = [a, c, wide, deep].map((k) => evalf(k));
    let sum = 0;
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) sum += f({ [x]: p + u * (i + 0.5), [y]: q + v * (j + 0.5) });
    const out = sum * u * v;
    if (Number.isNaN(out)) throw new MathDomainError('The function has no value in the middle of one of the boxes.');
    steps.push(told('Add the heights in the middle of all the boxes, and multiply by the area.'));
    return [out, steps, 'This is a decimal, and only close to the real volume.', null];
  }
  const middles = (s, w, k) => Array.from({ length: k }, (_, i) => simplify(add(s, mul(w, num(2 * i + 1, 2)))));
  const [xs, ys] = [middles(a, wide, n), middles(c, deep, m)];
  const heights = xs.map((p) => ys.map((q) => simplify(subs(e, { [x]: p, [y]: q }))));
  const sum = simplify(add(...heights.flat()));
  const out = simplify(mul(sum, ground));
  steps.push(told(`The heights in the middle of the boxes add up to ${say(sum)}.`), ['Multiply by the area of the bottom.', treeOf(out)]);
  const rows = xs.map((p, i) => [say(p), ...heights[i].map(say)]);
  return [out, steps, 'This is only close to the real volume. More boxes come closer.', { head: [`${x} and ${y}`, ...ys.map(say)], rows }];
}

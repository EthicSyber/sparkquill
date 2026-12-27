/**
 * What integrals measure: volumes, the length of a curve, surfaces, balance
 * points and areas in polar coordinates, and rules for decimals. Mirrors
 * src/sparkquill/mathkit/measures.py. Every function that is exported gives
 * back [value, steps, note, table].
 */
import { MathConvergenceError, MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { asFraction, factor, numberTree, onlyThese, pickLetter, simplify, together } from './algebra.js';
import { diff, quad } from './calculus.js';
// prettier-ignore
import { HALF, ONE, PI, TWO, ZERO, add, compileReal, decimal, div, evalf, fn, has, isNum, isZero, letters, mul, neg, num, power, splitCoef, sub, subs,
  sym, termsOf, treeOf } from './expr.js';
import * as it from './integrals.js';
import { toText } from './syntax.js';

const MAX_PIECES = 200;
const MAX_ROWS = 20;
const MAX_BELOW = 1000000n; // exact fractions with more below the line than this become decimals
const LOOKS = 101; // odd, so that the middle is one of them

const isFloat = (v) => typeof v === 'number';
const say = (v) => (isFloat(v) ? decimal(v) : toText(treeOf(v)));
const treeFor = (v) => (isFloat(v) ? numberTree(decimal(v)) : treeOf(v));
const sizeOf = (v) => (isFloat(v) ? v : evalf(v));
const integral = (e, x, a, b) => ['call', 'integrate', treeOf(e), ['sym', x], treeFor(a), treeFor(b)];
const square = (e) => power(e, TWO);

function letterOf(...es) {
  const names = [...new Set(es.flatMap((e) => letters(e)))].sort();
  if (names.length > 1) throw new MathDomainError(`There is more than one letter in it: ${names.join(', ')}.`, { hint: 'Put numbers in place of the others.' });
  return names[0] || 'x';
}

function endsOf(a, b, example) {
  if (has(a, '#inf') || has(b, '#inf')) {
    throw new MathDomainError('Both ends have to be numbers here, not infinity.', {
      hint: 'Write the integral yourself, such as integrate(pi/x^2, 1, inf).',
    });
  }
  if (letters(a).length || letters(b).length || evalf(a) === evalf(b)) {
    throw new MathDomainError('The two ends have to be different numbers.', { hint: `An example: ${example}.` });
  }
  return evalf(a) < evalf(b) ? [a, b] : [b, a];
}

/** An integral with its steps, or as a decimal when there is no exact way. */
function workedOut(e, x, a, b) {
  try {
    return it.definite(e, x, a, b);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    return [quad(compileReal(e), x, evalf(a), evalf(b)), []];
  }
}

// --- decimals from a few heights ----------------------------------------------

function heightsOf(e, a, b, n, what, example) {
  if (letters(a).length || letters(b).length || evalf(a) >= evalf(b)) {
    throw new MathDomainError('The area needs two numbers, the smaller one first.', { hint: `An example: ${example}.` });
  }
  if (n < 1 || n > MAX_PIECES) throw new MathLimitError(`There can be from 1 to ${MAX_PIECES} ${what}.`);
  const x = letterOf(e);
  const width = simplify(div(sub(b, a), num(n)));
  const places = Array.from({ length: n + 1 }, (_, k) => simplify(add(a, mul(num(k), width))));
  const exact = places.map((p) => simplify(subs(e, { [x]: p })));
  const run = compileReal(e);
  const real = places.map((p) => run({ [x]: evalf(p) })); // a height that isn't real raises an error
  return { x, width, places, heights: [width, ...exact].every(isNum) && add(...exact).q.d <= MAX_BELOW ? exact : real };
}

/** How far the area from a few heights is from the real one. */
function offBy(e, a, b, x, out) {
  try {
    const real = quad(compileReal(e), x, evalf(a), evalf(b));
    const off = Math.abs(real - sizeOf(out));
    if (off <= 1e-10 * Math.max(1, Math.abs(real))) return 'This is the exact area.';
    return `The area is ${decimal(real)}${off >= 1e-4 && off < 1000 ? `, so this is off by about ${decimal(off, 1)}` : ''}.`;
  } catch (err) {
    onlyThese(err, MathDomainError, MathConvergenceError);
    return '';
  }
}

/** Width / share, times the heights, each as often as its weight says. */
function weighed(e, a, b, { x, width, places, heights }, weights, share, words) {
  const n = places.length - 1;
  let total;
  let out;
  if (isFloat(heights[0])) {
    total = heights.reduce((sum, h, i) => sum + weights[i] * h, 0);
    out = (evalf(width) / share) * total;
  } else {
    total = add(...heights.map((h, i) => mul(num(weights[i]), h)));
    out = simplify(mul(div(width, num(share)), total));
  }
  const steps = [
    [`Each piece is this wide: (${say(b)} - ${evalf(a) >= 0 ? say(a) : `(${say(a)})`})/${n}`, treeOf(width)],
    [`${words} Together that makes ${say(total)}.`, null],
    [`Multiply by the width and divide by ${share}.`, treeFor(out)],
  ];
  const rows = places.map((p, i) => [say(p), say(heights[i]), weights[i] > 1 ? `${weights[i]} times` : 'once']);
  return [out, steps, offBy(e, a, b, x, out), n <= MAX_ROWS ? { head: [x, 'height', 'counts'], rows } : null];
}

const between = (n, weight) => Array.from({ length: n + 1 }, (_, k) => (k === 0 || k === n ? 1 : weight(k)));

/** The area under a curve from slanted strips. */
export function trapezoids(e, a, b, n) {
  const parts = heightsOf(e, a, b, n, 'trapezoids', 'trapezoid(x^2, 0, 3, 6)');
  const words = 'Add the heights. The first and the last one count once, the others twice, because they belong to two trapezoids.';
  return weighed(
    e,
    a,
    b,
    parts,
    between(n, () => 2),
    2,
    words,
  );
}

/** The area under a curve from arcs of parabolas, each over two strips. */
export function simpson(e, a, b, n) {
  if (n % 2) {
    throw new MathDomainError("Simpson's rule needs an even number of pieces, because each parabola covers two.", {
      hint: 'An example: simpson(e^(-x^2), 0, 1, 4).',
    });
  }
  const parts = heightsOf(e, a, b, n, 'pieces', 'simpson(e^(-x^2), 0, 1, 4)');
  const weights = between(n, (k) => (k % 2 ? 4 : 2));
  return weighed(e, a, b, parts, weights, 3, 'Add the heights. They count 1, 4, 2, 4, and so on, and 1 at the end.');
}

// --- volumes --------------------------------------------------------------------

/** Two curves with or without ends, or one curve above the x-axis with ends. */
function piecesOf(args, example) {
  const [f] = args;
  const g = args.length === 3 ? ZERO : args[1];
  const ends = args.length > 2 ? endsOf(...args.slice(-2), example) : [null, null];
  const [x, pieces] = it.piecesBetween(f, g, ...ends, example);
  return { x, pieces, given: args.length > 2 };
}

/** The smallest of a row of heights between two ends. */
function leastOf(e, x, p, q) {
  const run = compileReal(e);
  const low = sizeOf(p);
  const width = sizeOf(q) - low;
  return Math.min(...Array.from({ length: LOOKS }, (_, k) => run({ [x]: low + (width * (k + 0.5)) / LOOKS })));
}

const middleOf = (e, x, p, q) => compileReal(e)({ [x]: (sizeOf(p) + sizeOf(q)) / 2 });

/** The steps for each piece. `density` gives the words for a slice and what to integrate. */
function addUp({ x, pieces, given }, density, name = 'slices') {
  const steps = it.crossingSteps(pieces, given);
  const parts = pieces.map(([p, q, top, low]) => {
    const [words, e] = density(p, q, top, low);
    steps.push([words, treeOf(e)]);
    const [value, more] = isFloat(p) || isFloat(q) ? [it.partBetween(e, x, p, q), []] : workedOut(e, x, p, q);
    steps.push([`Add up all the ${name} from ${say(p)} to ${say(q)}.`, ['rel', '=', integral(e, x, p, q), treeFor(value)]]);
    if (pieces.length === 1) steps.push(...more.slice(0, -1), ['So the integral is:', treeFor(value)]);
    return value;
  });
  const out = it.totalOf(parts);
  if (parts.length > 1) steps.push(['Add the parts.', treeFor(out)]);
  return [out, steps, '', null];
}

/** The solid that a flat shape sweeps out when it spins around the x-axis, from thin slices. */
export function volume(...args) {
  const shape = piecesOf(args, 'volume(sqrt(x), 0, 4)');
  const { x } = shape;
  return addUp(shape, (p, q, top, low) => {
    if (leastOf(mul(top, low), x, p, q) < -1e-12) {
      throw new MathDomainError('The x-axis runs through the shape, so parts of the solid would overlap.', { hint: 'Use one side at a time.' });
    }
    const [outer, inner] = Math.abs(middleOf(top, x, p, q)) >= Math.abs(middleOf(low, x, p, q)) ? [top, low] : [low, top];
    const area = simplify(mul(PI, sub(square(outer), square(inner))));
    if (isZero(inner)) return [`A slice is a disc with the radius ${say(outer)}. Its area is:`, area];
    return [`A slice is a ring, with the radius ${say(outer)} outside and ${say(inner)} inside. Its area is:`, area];
  });
}

/** The solid that a flat shape sweeps out when it spins around the y-axis, from thin shells. */
export function shells(...args) {
  const shape = piecesOf(args, 'shells(x^2, 0, 2)');
  const [first, last] = [sizeOf(shape.pieces[0][0]), sizeOf(shape.pieces.at(-1)[1])];
  if (first < -1e-12 && last > 1e-12) {
    throw new MathDomainError('The y-axis runs through the shape, so parts of the solid would overlap.', { hint: 'Use one side at a time.' });
  }
  const radius = last > 1e-12 ? sym(shape.x) : neg(sym(shape.x));
  return addUp(
    shape,
    (p, q, top, low) => {
      const height = simplify(sub(top, low));
      const words = `A shell has the radius ${say(radius)} and the height ${say(height)}. Cut it open and roll it out: 2pi times the radius, times the height.`;
      return [words, simplify(mul(TWO, PI, radius, height))];
    },
    'shells',
  );
}

// --- lengths and surfaces -------------------------------------------------------

/** The square root of a sum of squares, without the root where a square is under it. */
function rootOf(squares) {
  const e = simplify(squares);
  if (termsOf(e).length === 2) {
    // a - a*cos(u) is 2a*sin(u/2)^2
    for (const t of termsOf(e)) {
      const [c, wave] = splitCoef(t);
      const rest = simplify(sub(e, t));
      const [base, p] = wave.kind === '^' ? wave.args : [wave, ONE];
      if (base.kind === 'f' && base.name === 'sinh' && p.key === '2' && c.sign > 0 && rest.key === num(c).key) {
        return mul(power(rest, HALF), fn('cosh', base.args[0])); // 1 + sinh(u)^2 is cosh(u)^2
      }
      if (wave.kind !== 'f' || wave.name !== 'cos' || !isNum(rest) || rest.key !== num(c.abs()).key) continue;
      const half = fn(c.sign < 0 ? 'sin' : 'cos', div(wave.args[0], TWO));
      return simplify(mul(power(mul(TWO, rest), HALF), fn('abs', half)));
    }
  }
  let [top, low] = asFraction(together(e));
  if (isNum(top) && top.q.sign < 0) [top, low] = [neg(top), neg(low)]; // -1/(x^2 - 1) is 1/(1 - x^2)
  return simplify(div(power(factor(top), HALF), power(factor(low), HALF)));
}

function speedSteps(x, slopes, inside, root) {
  const alone = slopes.length === 1;
  const lines = slopes.map(([name, d]) => ['rel', '=', ['sym', name], treeOf(d)]);
  const long = alone ? "sqrt(1 + (y')^2)" : "sqrt((x')^2 + (y')^2)";
  const plain = power(inside, HALF);
  return [
    alone ? ['Take the derivative.', treeOf(slopes[0][1])] : ['Take both derivatives.', ['seq', ...lines]],
    [`A tiny piece of the curve is the long side of a right triangle, ${long}*d${x} long.`, treeOf(plain)],
    ...(root.key === plain.key ? [] : [['Simplify it.', treeOf(root)]]),
  ];
}

function measured(e, x, a, b, steps, words) {
  const [value, more] = workedOut(e, x, a, b);
  const all = [...steps, [words, ['rel', '=', integral(e, x, a, b), treeFor(value)]], ...more.slice(0, -1), ['So the integral is:', treeFor(value)]];
  return [value, all, isFloat(value) ? 'SparkQuill has no exact formula for this integral, so this is a decimal.' : '', null];
}

/** How long a curve is: `y = f(x)` between two ends, or `x(t), y(t)`. */
export function arcLength(...args) {
  const functions = args.slice(0, -2);
  const alone = functions.length === 1;
  const [a, b] = endsOf(...args.slice(-2), alone ? 'arclength(x^(3/2), 0, 4)' : 'arclength(cos(t), sin(t), 0, pi)');
  const x = letterOf(...functions);
  const slopes = functions.map((f, i) => [alone || i ? "y'" : "x'", simplify(diff(f, x))]);
  const inside = simplify(add(...(alone ? [ONE] : []), ...slopes.map(([, d]) => square(d))));
  const root = rootOf(inside);
  return measured(root, x, a, b, speedSteps(x, slopes, inside, root), `Add up the pieces from ${say(a)} to ${say(b)}.`);
}

/** The outside of the solid that a curve sweeps out when it spins around the x-axis. */
export function surface(curve, from, to) {
  const [a, b] = endsOf(from, to, 'surface(sqrt(x), 0, 2)');
  const x = letterOf(curve);
  const f = middleOf(curve, x, a, b) < 0 ? simplify(neg(curve)) : curve;
  if (leastOf(f, x, a, b) < -1e-12) {
    throw new MathDomainError('The curve crosses the x-axis between the ends.', { hint: 'Take the part on each side alone, and add the two surfaces.' });
  }
  const d = simplify(diff(f, x));
  const inside = simplify(add(ONE, square(d)));
  const root = rootOf(inside);
  const ring = rootOf(simplify(mul(square(f), inside))); // sqrt(x)*sqrt(1 + 1/(4x)) is sqrt(x + 1/4)
  const e = simplify(mul(TWO, PI, ring.key.length <= simplify(mul(f, root)).key.length ? ring : mul(f, root)));
  const steps = speedSteps(x, [["y'", d]], inside, root);
  steps.push([`It sweeps out a ring with the radius ${say(f)}. Multiply by 2pi times the radius.`, treeOf(e)]);
  return measured(e, x, a, b, steps, `Add up the rings from ${say(a)} to ${say(b)}.`);
}

/** Where a flat shape of even thickness balances on a fingertip. */
export function balancePoint(...args) {
  const { x, pieces } = piecesOf(args, 'centroid(x^2, 0, 2)');
  const total = (density) => it.totalOf(pieces.map(([p, q, top, low]) => it.partBetween(density(top, low), x, p, q)));
  const height = (top, low) => simplify(sub(top, low));
  const whole = total(height);
  const side = total((top, low) => simplify(mul(sym(x), height(top, low))));
  const up = total((top, low) => simplify(div(sub(square(top), square(low)), TWO)));
  const share = (v) => treeFor(isFloat(v) || isFloat(whole) ? sizeOf(v) / sizeOf(whole) : simplify(div(v, whole)));
  const out = ['group', '(', ')', share(side), share(up)];
  const steps = [
    ['The area comes from upper minus lower:', treeFor(whole)],
    [`Give every strip its distance from the y-axis, ${x}, as a weight:`, treeFor(side)],
    ['The middle of a strip is at (upper + lower)/2. With that as the weight you get half of upper^2 - lower^2:', treeFor(up)],
    ['Divide both by the area.', out],
  ];
  return [out, steps, '', null];
}

/** The area that a curve in polar coordinates sweeps over, seen from the origin. */
export function polarArea(r, from, to) {
  const [a, b] = endsOf(from, to, 'polararea(1 + cos(t), 0, 2pi)');
  const x = letters(r).length ? pickLetter(r) : 't';
  letterOf(r);
  const e = simplify(div(square(r), TWO));
  const words = `A thin slice is a triangle with the long sides r = ${say(r)} and a tiny arc, r*d${x}. So its area is r^2/2, times d${x}:`;
  return measured(e, x, a, b, [[words, treeOf(e)]], `Add up the slices from ${say(a)} to ${say(b)}.`);
}

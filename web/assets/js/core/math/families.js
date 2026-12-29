/**
 * Sequences of functions: the limit at each place, the largest distance to it,
 * limits of areas, roofs for series, and functions that are built step by step.
 * The number of the function is always the letter n. Mirrors
 * src/sparkquill/mathkit/families.py. A function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { onlyThese, simplify } from './algebra.js';
import { limit, quad } from './calculus.js';
import { converges, farOut } from './endless.js';
// prettier-ignore
import { INF, ONE, ZERO, add, compileReal, decimal, evalf, expand, fn, has, isNum, isZero, letters, mul, num, power, sub, subs, sym,
  treeOf } from './expr.js';
import { attempt, checkEnds, checkPlace, isEndless, isExpr, letterOf, show, sizeOf, steepest, valueAt, word } from './gaps.js';
import { definite, integrate } from './integrals.js';
import { errorOf, line, say } from './nearness.js';
import { Q, sortBy } from './rational.js';
import { highestAndLowest, stretch } from './shape.js';

const SHOWN = [1, 2, 4, 8, 16, 32]; // these functions of a sequence are shown
const MAX_NUMBER = 1_000_000; // the last function that is tried
const MAX_DEGREE = 20;
const MAX_ROUNDS = 6;
const MAX_WAVES = 40;
const MAX_BLOCK = 200; // so many steps until the zigzags of a fraction repeat
const LOOKS = 200;
const LONG = 1_000_000_000n;
const GOLD = (Math.sqrt(5) - 1) / 2;

const { abs, max, min, floor } = Math;
const rounded = (v) => Number(decimal(v));
const absOf = (v) => (isExpr(v) ? simplify(fn('abs', v)) : abs(v));

/** A fraction with a very long number below the line, as a decimal. */
const short = (v) => (isExpr(v) && isNum(v) && v.q.d > LONG ? rounded(evalf(v)) : v);

/** The letter for the place. The letter n is the number of the function. */
function family(e, ...more) {
  const names = [...new Set([e, ...more].flatMap((p) => [...letters(p)]))].filter((v) => v !== 'n').sort();
  if (more.some((m) => letters(m).includes('n'))) throw new MathDomainError("The limit can't have an n in it.");
  if (names.length > 1) {
    throw new MathDomainError('This needs functions with one letter for the place, and n for the number of the function.', { hint: 'An example: x^n.' });
  }
  return names[0] ?? 'x';
}

const member = (e, n) => simplify(subs(e, { n: num(n) }));

// --- the largest distance ---------------------------------------------------

/** The largest size of the values between two ends, from many places and then from closer and closer ones. */
function lookedUp(e, x, low, high) {
  const [run, width] = [compileReal(e), high - low];
  const size = (v) => abs(run({ [x]: v }));
  const even = Array.from({ length: LOOKS - 1 }, (_, k) => low + (width * (k + 1)) / LOOKS);
  const close = Array.from({ length: 22 }, (_, k) => width * 2 ** -(k + 8));
  const marks = [...new Set([low, high, ...even, ...close.map((w) => low + w), ...close.map((w) => high - w)])].sort((a, b) => a - b);
  const heights = marks.map(size);
  const isTop = (h, i) => i > 0 && i < marks.length - 1 && h >= heights[i - 1] && h >= heights[i + 1];
  const tops = heights.flatMap((h, i) => (isTop(h, i) ? [i] : []));
  let best = max(...heights);
  for (const i of sortBy(tops, (t) => -heights[t]).slice(0, 4)) {
    let [a, b] = [marks[i - 1], marks[i + 1]];
    for (let k = 0; k < 60; k += 1) {
      const [p, q] = [b - GOLD * (b - a), a + GOLD * (b - a)];
      if (size(p) < size(q)) a = p;
      else b = q;
    }
    best = max(best, size((a + b) / 2));
  }
  return best;
}

const NO_WAY = "There's no exact way here, so look at many places, and then closer and closer around the best ones.";

/** The largest size of the values between two ends, the steps, and a table. */
function farthest(e, x, low, high) {
  if (!letters(e).length) return [absOf(e), [line('The distance is the same everywhere.')], null];
  const found = attempt(() => highestAndLowest(e, low, high), MathUnsolvedError, MathLimitError);
  if (!found) {
    stretch(e, x, low, high);
    return [rounded(lookedUp(e, x, evalf(low), evalf(high))), [line(NO_WAY)], null];
  }
  const [[small, large], , note, table] = found;
  const best = abs(sizeOf(large)) > abs(sizeOf(small)) ? large : small;
  return [short(absOf(best)), [line(note)], table];
}

/** The largest distance of a function from 0 between two ends. */
export function supNorm(e, low, high) {
  const x = letterOf(e);
  checkEnds(low, high);
  const [best, steps, table] = farthest(e, x, low, high);
  steps.push(line(table ? 'Of these two, take the one with the larger size.' : "That's the largest size."));
  return [best, steps, `Between ${say(low)} and ${say(high)}, the size is never above ${show(best)}, and it gets there.`, table];
}

/** The largest distance between two functions. */
export function supDistance(f, g, low, high) {
  if (new Set([...letters(f), ...letters(g)]).size > 1) {
    throw new MathDomainError('This needs two functions with the same letter.', { hint: 'An example: supnorm(x^2, x, 0, 1).' });
  }
  const apart = simplify(sub(f, g));
  const [best, steps, , table] = supNorm(apart, low, high);
  const note = `Between ${say(low)} and ${say(high)}, the two are never further apart than ${show(best)}, and somewhere they are that far apart.`;
  return [best, [line('Look at the difference of the two functions:', treeOf(apart)), ...steps], note, table];
}

function memberValue(here, n) {
  const v = attempt(() => member(here, n), MathDomainError, MathLimitError);
  if (!v) return 'none';
  const text = say(v);
  return text.length < 12 ? text : (attempt(() => decimal(evalf(v), 6), MathDomainError, MathLimitError) ?? 'none');
}

/** The limit for n without end, also from how fast the parts grow. */
function goalOf(here) {
  try {
    return limit(here, 'n', INF);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    const found = farOut(here, 'n');
    if (!found) throw err;
    return found[0];
  }
}

/** What a sequence of functions goes to at some places, one place at a time. */
export function pointLimit(e, places) {
  const x = family(e);
  const rows = [];
  const out = places.map((p) => {
    checkPlace(p);
    const here = simplify(subs(e, { [x]: p }));
    const goal = letters(here).includes('n') ? goalOf(here) : here;
    rows.push([say(p), ...[1, 2, 4, 8].map((n) => memberValue(here, n)), say(goal)]);
    return goal;
  });
  const steps = [line(`Put the place in for ${x}. Then it's a sequence of numbers, with the letter n.`), line('Find the limit of each of these sequences.')];
  const note = out.some(isEndless)
    ? "At some place, the values grow without end, so there's no limit."
    : 'This is the limit point by point. It says nothing yet about how far away the whole graphs are: try distances.';
  return [out.length === 1 ? out[0] : out, steps, note, { head: [x, 'n = 1', 'n = 2', 'n = 4', 'n = 8', 'limit'], rows }];
}

const fades = (before, last) => last <= before * 0.9 || last < 1e-9;

/** The largest distance of the functions 1, 2, 4, 8, 16 and 32 from a limit. */
export function distances(e, goal, low, high) {
  const x = family(e, goal);
  checkEnds(low, high);
  const out = SHOWN.map((n) => farthest(simplify(sub(member(e, n), goal)), x, low, high)[0]);
  const [before, last] = out.slice(-2).map(sizeOf);
  const what = fades(before, last)
    ? 'They get smaller and smaller here, as they should if the functions converge uniformly.'
    : "They don't seem to go to 0 here, so the functions don't seem to converge uniformly.";
  const rows = SHOWN.map((n, i) => [String(n), show(out[i]), decimal(sizeOf(out[i]), 6)]);
  const steps = [line('Take the difference of each function and the limit, and find its largest size.')];
  return [out, steps, `${what} A table isn't a proof, but it shows what to prove.`, { head: ['n', 'largest distance', 'about'], rows }];
}

/** The first function of a sequence that is closer to the limit than the error everywhere between two ends. */
export function uniformFrom(e, goal, low, high, error) {
  const [x, small] = [family(e, goal), errorOf(error)];
  checkEnds(low, high);
  const seen = new Map();
  const far = (n) => {
    if (!seen.has(n)) seen.set(n, lookedUp(sub(subs(e, { n: num(n) }), goal), x, evalf(low), evalf(high)));
    return seen.get(n);
  };
  const isGood = (n) => far(n) < small.toNumber() * (1 - 1e-9);
  let top = 1;
  while (!isGood(top)) {
    if (top >= MAX_NUMBER) {
      const steps = [line(`Up to n = ${MAX_NUMBER}, no function is that close everywhere.`)];
      return [word('none found'), steps, "So these functions don't seem to converge uniformly here."];
    }
    top = min(2 * top, MAX_NUMBER);
  }
  let bottom = floor(top / 2);
  while (top - bottom > 1) {
    const middle = floor((top + bottom) / 2);
    if (isGood(middle)) top = middle;
    else bottom = middle;
  }
  const numbers = [...new Set([max(1, top - 1), top, top + 1, 2 * top])].sort((a, b) => a - b);
  const steps = [line('Look at the largest distance from the limit between the two ends.'), line(`From n = ${top} on, it's below ${say(small)}.`)];
  const note = "One number that works for all places at once: that's what uniform means. It takes for granted that the distances only fall.";
  return [num(top), steps, note, { head: ['n', 'largest distance'], rows: numbers.map((n) => [String(n), decimal(far(n), 6)]) }];
}

function areaOf(e, x, low, high) {
  if (!letters(e).length) return simplify(mul(e, sub(high, low)));
  try {
    return short(definite(e, x, low, high)[0]);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    const v = quad(compileReal(e), x, evalf(low), evalf(high));
    return abs(v) < 1e-12 ? 0 : rounded(v);
  }
}

/** The areas under the functions 1, 2, 4, 8, 16 and 32, and the area under their limit. */
export function limitAreas(e, goal, low, high) {
  const x = family(e, goal);
  checkEnds(low, high);
  const out = SHOWN.map((n) => areaOf(member(e, n), x, low, high));
  const last = areaOf(goal, x, low, high);
  const apart = out.map((v) => abs(sizeOf(v) - sizeOf(last)));
  const what = fades(...apart.slice(-2))
    ? 'The areas come closer and closer to it.'
    : "The areas don't seem to go there, so here you can't swap the limit and the integral.";
  const steps = [line('Work out the integral of each function between the two ends, and the one of the limit.')];
  const rows = [...SHOWN.map(String), 'limit'].map((n, i) => [n, show(out[i] ?? last), decimal(sizeOf(out[i] ?? last), 6)]);
  return [out, steps, `The area under the limit is ${show(last)}. ${what}`, { head: ['n', 'area', 'about'], rows }];
}

// --- roofs ------------------------------------------------------------------

const factorsOf = (e) => (e.kind === '*' ? e.args.flatMap(factorsOf) : [e]);

/** The term without factors whose size is never above 1: waves with the place in them, and changing signs. */
function withoutWaves(e, x) {
  const kept = [];
  let [hasWaves, hasSigns] = [false, false];
  for (const f of factorsOf(e)) {
    const base = f.kind === '^' ? f.args[0] : f;
    const isWave = base.kind === 'f' && ['sin', 'cos'].includes(base.name) && has(base, x);
    if (isWave && (base === f || (isNum(f.args[1]) && f.args[1].q.n > 0n))) hasWaves = true;
    else if (f.kind === '^' && isNum(base) && base.key === num(-1).key) hasSigns = true;
    else kept.push(f);
  }
  return [kept.length ? simplify(mul(...kept)) : ONE, hasWaves, hasSigns];
}

const flipped = (e) => simplify(mul(num(-1), e));

/** The place where the size of the terms is largest for every n that is tried, and the terms there. */
function roofOver(rest, x, low, high) {
  const tests = [1, 2, 3, 6].map((n) => [n, sizeOf(farthest(member(rest, n), x, low, high)[0])]);
  for (const p of [high, low, ZERO]) {
    if (evalf(p) < evalf(low) || evalf(p) > evalf(high)) continue;
    const roof = simplify(subs(rest, { [x]: p }));
    const values = tests.map(([n]) => (letters(roof).includes('n') ? valueAt(roof, 'n', num(n)) : roof));
    if (values.every((v, i) => v && abs(abs(evalf(v)) - tests[i][1]) <= 1e-9 * max(1, tests[i][1]))) return [p, roof, values.map((v) => evalf(v))];
  }
  throw new MathUnsolvedError('The terms are largest at a place that changes with n, so SparkQuill finds no simple roof.', {
    hint: 'Look for a roof yourself, or try supnorm for one term.',
  });
}

/** A roof without its signs. */
function positive(roof, ways, x) {
  if (ways.every((v) => v <= 0)) return flipped(roof);
  if (!ways.some((v) => v < 0)) return roof;
  const [plain] = withoutWaves(roof, x);
  return evalf(valueAt(plain, 'n', ONE) ?? ONE) < 0 ? flipped(plain) : plain;
}

/** A roof of numbers over the terms of a series of functions, and whether the roofs add up to a number. */
export function mTest(e, low, high) {
  const x = family(e);
  checkEnds(low, high);
  const [rest, hasWaves, hasSigns] = withoutWaves(e, x);
  const steps = [];
  if (hasWaves) steps.push(line('The size of a sine or a cosine is never above 1, so leave it out.'));
  if (hasSigns) steps.push(line("Changing signs don't matter for the size."));
  let roof = letters(rest).length ? rest : absOf(rest);
  if (has(rest, x)) {
    const [p, top, ways] = roofOver(rest, x, low, high);
    steps.push(line(`The size is largest at ${x} = ${say(p)}, for every n that was tried. Put that in:`, treeOf(top)));
    roof = positive(top, ways, x);
  }
  const [answer, more] = converges(roof, 'n', 1);
  steps.push(line('Now ask whether the roofs add up to a number:', treeOf(roof)), ...more);
  const note =
    answer === 'converges'
      ? 'The sum of the roofs converges, so the series of functions converges uniformly between the two ends.'
      : 'The sum of the roofs grows without end, so this test says nothing. The series can still converge.';
  return [roof, steps, note];
}

// --- functions built step by step -------------------------------------------

/** One row of Pascal's triangle. */
function pascal(n) {
  let row = [1];
  for (let k = 0; k < n; k += 1) row = [...row, 0].map((v, i) => v + (row[i - 1] ?? 0));
  return row;
}

/** Bernstein's polynomial: the heights at the places k/n, mixed like the results of n tosses of a coin. */
export function bernstein(e, degree) {
  const x = letterOf(e);
  if (degree < 1 || degree > MAX_DEGREE) throw new MathLimitError(`The degree has to be from 1 to ${MAX_DEGREE}.`);
  const rows = [];
  const parts = pascal(degree).map((count, k) => {
    const at = new Q(k, degree);
    const v = valueAt(e, x, num(at));
    if (!v) {
      throw new MathDomainError(`There's no value at ${x} = ${say(at)}.`, { hint: "Bernstein's polynomials need a function with values from 0 to 1." });
    }
    rows.push([say(at), show(v), String(count)]);
    return expand(mul(v, num(count), power(sym(x), num(k)), power(sub(ONE, sym(x)), num(degree - k))));
  });
  const out = expand(simplify(add(...parts)));
  const steps = [
    line(`Look at the heights at the ${degree + 1} places from 0 to 1.`),
    line(`Multiply each one by its count, by ${x}^k and by (1 - ${x})^(${degree} - k), and add up.`),
    line('Multiply out:', treeOf(out)),
  ];
  const note = 'For a function without gaps, these polynomials converge uniformly to it from 0 to 1.';
  return [out, steps, note, { head: ['k/n', 'height', 'count'], rows }];
}

/** The largest size of the slope, whether the values stay in the interval, and the steps. */
function contracts(g, low, high) {
  const x = letterOf(g);
  checkEnds(low, high);
  if (!letters(g).length) {
    const isInside = evalf(low) <= evalf(g) && evalf(g) <= evalf(high);
    return [ZERO, isInside, [line('The value is the same everywhere.')]];
  }
  const [[small, large], , note] = highestAndLowest(g, low, high);
  const tiny = 1e-9 * max(1, abs(sizeOf(small)), abs(sizeOf(large)));
  const isInside = sizeOf(small) >= evalf(low) - tiny && sizeOf(large) <= evalf(high) + tiny;
  const [most] = steepest(g, low, high);
  const size = show(most);
  const steps = [
    line(note),
    line(`So the function ${isInside ? 'sends the interval into itself' : 'leaves the interval'}.`),
    line(
      `The slope never has a larger size than ${size}. So two places get ${size} times as far apart, or closer. (Look at ${x} from ${say(low)} to ${say(high)}.)`,
    ),
  ];
  return [most, isInside, steps];
}

/** The number by which a function shrinks all distances, and how many rounds bring you close to the point that stays. */
export function contraction(g, low, high, error = null) {
  const small = error && errorOf(error);
  const [most, isInside, steps] = contracts(g, low, high);
  const works = isInside && sizeOf(most) < 1 - 1e-12;
  if (!small) {
    let note = 'The values leave the interval, so the theorem promises nothing here.';
    if (works) note = "It's below 1, so this is a contraction: exactly one point stays, and from every start you get there.";
    else if (isInside) note = "It isn't below 1, so this isn't a contraction. A point that stays can still exist.";
    return [most, steps, note];
  }
  if (!works) return [word('no promise'), steps, 'This only works for a contraction that sends the interval into itself.'];
  const width = simplify(sub(high, low));
  const [shrink, wide, room] = [sizeOf(most), evalf(width), small.toNumber()];
  let n = 0;
  while (wide * shrink ** n >= room * (1 - 1e-12)) {
    n += 1;
    if (n > 5000) throw new MathLimitError('This would need more than 5000 rounds.');
  }
  const start = `At the start, you're at most ${say(width)} away from the point that stays.`;
  steps.push(line(`${start} After n rounds, it's at most ${say(width)} times (${show(most)})^n. That has to be below ${say(small)}.`));
  return [num(n), steps, "That's enough for sure, from every start in the interval."];
}

/** Picard's rounds for y' = slope: put the last guess in, and integrate. */
export function picard(slope, at, start, rounds) {
  checkPlace(at);
  checkPlace(start);
  if (rounds < 1 || rounds > MAX_ROUNDS) throw new MathLimitError(`The number of rounds has to be from 1 to ${MAX_ROUNDS}.`);
  if (letters(slope).some((v) => v !== 'x' && v !== 'y')) {
    throw new MathDomainError('The slope can only have the letters x and y in it.', { hint: 'An example: picard(x + y, 0, 1, 3).' });
  }
  const shown = (e) => ['rel', '=', ['sym', 'y'], treeOf(e)];
  const steps = [line('Start with the function that never changes:', shown(start))];
  let guess = start;
  for (let k = 1; k <= rounds; k += 1) {
    const whole = integrate(expand(simplify(subs(slope, { y: guess }))), 'x');
    guess = expand(simplify(add(start, sub(whole, subs(whole, { x: at })))));
    steps.push(line(`Round ${k}: put it into the slope, integrate from ${say(at)}, and add ${say(start)}:`, shown(guess)));
  }
  return [guess, steps, 'Each round is a function that comes closer to the solution, near the start.'];
}

const factorial = (n) => (n < 2 ? 1n : BigInt(n) * factorial(n - 1));

/** The power series of the function whose highest derivative is a mix of the lower ones, with the start at 0. */
export function seriesSolve(factors, starts, degree) {
  const order = factors.length;
  if (order < 1 || order > 4) throw new MathLimitError('This works for one to four factors.');
  if (starts.length !== order) {
    const words = order === 1 ? '1 factor needs 1 start' : `${order} factors need ${order} starts`;
    throw new MathDomainError(`${words}: the value at 0, then the slope at 0, and so on.`, {
      hint: "An example: seriessolve([-1, 0], [0, 1], 7) is y'' = -y with y(0) = 0 and y'(0) = 1.",
    });
  }
  if (degree < 0 || degree > MAX_DEGREE) throw new MathLimitError(`The degree has to be from 0 to ${MAX_DEGREE}.`);
  [...factors, ...starts].forEach(checkPlace);
  const slopes = [...starts];
  while (slopes.length <= degree) {
    const last = slopes.slice(-order);
    slopes.push(simplify(add(...factors.map((f, i) => mul(f, last[i])))));
  }
  const ds = slopes.slice(0, degree + 1);
  const shares = ds.map((d, k) => mul(d, num(new Q(1n, factorial(k)))));
  const out = simplify(add(...shares.map((s, k) => mul(s, power(sym('x'), num(k))))));
  const rows = ds.map((d, k) => [String(k), say(d), say(simplify(shares[k]))]);
  const steps = [
    line('The equation gives each derivative at 0 from the ones before it.'),
    line("Divide the derivative number k by k!. That's the factor of x^k."),
  ];
  const note =
    ds.slice(-order).every(isZero) && degree >= order
      ? 'All the derivatives from here on are 0, so this is the whole function.'
      : 'The full series goes on without end, and it converges for every x.';
  return [out, steps, note, { head: ['k', 'derivative at 0', 'factor of x^k'], rows }];
}

// --- a curve without slopes -------------------------------------------------

const TWO = new Q(2);
const UNIT = new Q(1);

/** How far a number from 0 to 1 is from the nearest whole one. */
function zigzag(q) {
  const other = UNIT.sub(q);
  return other.sub(q).n < 0n ? other : q;
}

/** The sum of the zigzags at a place that isn't a fraction. */
function roughSum(at, count) {
  let total = 0;
  for (let k = 0; k < count; k += 1) {
    const here = at * 2 ** k;
    const rest = here - floor(here);
    total += min(rest, 1 - rest) / 2 ** k;
  }
  return rounded(total);
}

/** The sum of zigzags, each half as wide and half as high as the one before. It has no gap and no slope anywhere. */
export function blancmange(place, waves = null) {
  checkPlace(place);
  if (waves !== null && (waves < 1 || waves > MAX_WAVES)) throw new MathLimitError(`The number of zigzags has to be from 1 to ${MAX_WAVES}.`);
  if (!isNum(place)) {
    return [roughSum(evalf(place), waves ?? MAX_WAVES), [line('Add up the zigzags. Each one is half as wide and half as high as the one before.')], ''];
  }
  const part = (q) => q.sub(new Q(q.floor()));
  const [rows, seen] = [[], new Map()];
  let [total, here, k] = [new Q(0), part(place.q), 0];
  const power2 = (n) => new Q(1n, 2n ** BigInt(n));
  const key = (q) => `${q.n}/${q.d}`;
  while (k < (waves ?? MAX_BLOCK) && (waves || !seen.has(key(here)))) {
    if (!seen.has(key(here))) seen.set(key(here), [k, total]);
    const high = zigzag(here).mul(power2(k));
    total = total.add(high);
    if (k < 8) rows.push([String(k), say(zigzag(here)), say(high), say(total)]);
    here = part(here.mul(TWO));
    k += 1;
  }
  const table = { head: ['k', 'zigzag at 2^k*x', 'divided by 2^k', 'sum so far'], rows };
  const steps = [line('For each k, take 2^k times the place, and look how far that is from the nearest whole number. Divide by 2^k, and add up.')];
  if (waves) return [num(total), steps, `This is the sum of the first ${waves}.`, table];
  if (!seen.has(key(here))) throw new MathLimitError('The zigzags of this fraction repeat too late.');
  const [first, before] = seen.get(key(here));
  if (here.n) {
    total = before.add(total.sub(before).div(UNIT.sub(power2(k - first))));
    steps.push(line(`After ${k} steps, the places repeat. So the rest is a geometric series, and the sum is exact.`));
  } else {
    steps.push(line('From some k on, the place is a whole number, so all the other zigzags are 0 there.'));
  }
  return [num(total), steps, 'This curve has no gap, and it has no slope at any place.', table];
}

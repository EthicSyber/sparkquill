/**
 * Functions with and without gaps, as real analysis looks at them: the delta
 * for an epsilon, kinds of gaps, open and closed sets, covers, one delta for
 * all places, strange functions, and points that stay where they are. Mirrors
 * src/sparkquill/mathkit/gaps.py. A function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { borders, onlyThese, simplify, solve, solveInequality } from './algebra.js';
import { diff, limit, nsolve } from './calculus.js';
// prettier-ignore
import { INF, Expr, add, compileReal, decimal, div, evalf, fn, has, isNum, isZero, letters, neg, num, rebuild, sameValue, sub, subs, sym,
  treeOf, walk } from './expr.js';
import { errorOf, line, say } from './nearness.js';
import { Q, sortBy } from './rational.js';
import { highestAndLowest } from './shape.js';

const MAX_COVER = 60;
const MAX_BOTTOM = 2000; // the largest number below the line that is looked at one by one
const MAX_DIGITS = 60; // digits in base three until they repeat
const LONG = 1_000_000n; // a longer number below the line comes from a decimal
const FAR = 26; // so often a place is doubled or halved; further out, decimals are too rough
const WAVES = [10, 100, 1000]; // how far to look from a place, if the function has waves
const [UNIT, TWO] = [new Q(1), new Q(2)];
const NONE = 'none';
const WILD = 'wild';
const ORDER = 'The first end has to be the smaller one.';
const PLACES = 'This works at every place between the two ends.';

const { abs, max, min } = Math;
export const isExpr = (v) => v instanceof Expr;
export const isEndless = (v) => has(v, '#inf');
export const sizeOf = (v) => (isExpr(v) ? evalf(v) : v);
export const word = (text) => ['word', text];

/** The value of `make`, or null if one of these errors comes. */
export function attempt(make, ...classes) {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...classes);
    return null;
  }
}

/** Whether a number was found as a decimal only. */
const isRounded = (v) => !isExpr(v) || (isNum(v) && v.q.d > LONG);
/** A number in words, as a decimal if it isn't known exactly. */
export const show = (v) => (isRounded(v) ? decimal(sizeOf(v)) : say(v));
const outOf = (v) => (isRounded(v) ? Number(decimal(evalf(v))) : v);
const about = (v) => (!isExpr(v) || isNum(v) || isEndless(v) ? '' : ` That's about ${decimal(evalf(v), 6)}.`);

export function letterOf(e) {
  const names = letters(e);
  if (names.length > 1) throw new MathDomainError('This needs a function with one letter.', { hint: 'An example: x^2 - 3x.' });
  return names[0] ?? 'x';
}

export function checkPlace(a) {
  if (letters(a).length || isEndless(a) || has(a, '#i')) throw new MathDomainError('The place has to be a number.');
}

export function valueAt(e, x, at) {
  return attempt(
    () => {
      const v = simplify(subs(e, { [x]: at }));
      evalf(v);
      return isEndless(v) ? null : v;
    },
    MathDomainError,
    MathLimitError,
  );
}

export const exists = (run, x, at) => attempt(() => (run({ [x]: at }), true), MathDomainError) ?? false;

// --- one place ----------------------------------------------------------------

/** The last place on one side up to which everything is close enough, and whether it counts itself. */
function reach(ranges, at, way) {
  let [end, isIn] = [at, false];
  const middle = evalf(at);
  for (const [low, high, lowIn, highIn] of way > 0 ? ranges : [...ranges].reverse()) {
    const [near, far] = way > 0 ? [low, high] : [high, low];
    const isAround = (evalf(near) - middle) * way < 0 && (evalf(far) - middle) * way > 0;
    if (near.key === end.key || isAround || sameValue(near, end)) [end, isIn] = [far, way > 0 ? highIn : lowIn];
  }
  return [end, isIn];
}

/** Where the values are close enough to the goal. Waves are looked at in a wider and wider part. */
function closeEnough(apart, room, x, at) {
  const gap = fn('abs', apart);
  let [found, ends] = [null, []];
  for (const wide of WAVES) {
    const [low, high] = [sub(at, num(wide)), add(at, num(wide))];
    found = solveInequality(gap, room, '<', x, [low, high, true, true]);
    const ranges = found.everything ? [[neg(INF), INF, false, false]] : (found.ranges ?? []);
    ends = [-1, 1].map((way) => reach(ranges, at, way));
    if (ends[0][0].key !== low.key && ends[1][0].key !== high.key) break;
  }
  return [gap, found, ends];
}

/** The largest delta for an epsilon: how close to the place all values are closer to the limit than the error. */
export function delta(e, at, error) {
  const [x, small] = [letterOf(e), errorOf(error)];
  checkPlace(at);
  const value = valueAt(e, x, at);
  const goal = value ?? limit(e, x, at);
  const where = `${x} = ${say(at)}`;
  if (!value && isEndless(goal)) throw new MathDomainError('There is no limit at this place: the values grow without end.');
  const steps = [line(value ? `At ${where}, the value is ${say(goal)}.` : `There is no value at ${where}, but the limit there is ${say(goal)}.`)];
  const apart = sub(e, goal);
  if (!letters(apart).includes(x)) return [INF, [...steps, line('Here the distance is always 0:', treeOf(fn('abs', apart)))], 'Any delta works.'];
  const room = num(small);
  const close = (d) => closeEnough(d, room, x, at);
  const [gap, found, ends] = attempt(() => close(value ? apart : simplify(apart)), MathUnsolvedError) ?? close(simplify(apart));
  steps.push(line('Now solve this. It says that the value is close enough:', ['rel', '<', treeOf(gap), treeOf(room)]), line('The solution:', found.tree()));
  const run = compileReal(e);
  const sides = [];
  for (const [i, way] of [-1, 1].entries()) {
    const [end, isIn] = ends[i];
    const to = `To the ${way > 0 ? 'right' : 'left'}`;
    if (end === at && exists(run, x, evalf(at) + way * 1e-7)) {
      throw new MathDomainError(`The values don't stay close to ${say(goal)}, however close you come: there's a gap at ${where}.`, {
        hint: 'kindofgap(1/x, 0) says what kind of gap it is.',
      });
    }
    if (end === at) steps.push(line(`${to} of the place, the function has no values.`));
    else if (isIn || isEndless(end)) steps.push(line(`${to}, all values are close enough.`));
    else {
      const free = simplify(way > 0 ? sub(end, at) : sub(at, end));
      steps.push(line(`${to}, there's room up to ${x} = ${show(end)}. The distance is ${show(free)}.`));
      sides.push(free);
    }
  }
  if (!sides.length) return [INF, steps, 'Any delta works.'];
  const best = sides.reduce((a, b) => (evalf(b) < evalf(a) ? b : a));
  return [outOf(best), steps, `This is the largest delta.${about(best)} Every smaller one works, too.`];
}

/** The limit from one side, `none` if there are no values, or `wild`. */
function sideOf(e, x, at, way, run) {
  const middle = evalf(at);
  if (![4, 5, 6].some((k) => exists(run, x, middle + way * 10 ** -k))) return NONE;
  return attempt(() => limit(e, x, at, way), MathDomainError) ?? WILD;
}

/** What happens at a place: no gap, a hole, a jump, a pole, or a wild place. */
export function kindOfGap(e, at) {
  const x = letterOf(e);
  checkPlace(at);
  const [run, value] = [compileReal(e), valueAt(e, x, at)];
  const sides = [-1, 1].map((way) => sideOf(e, x, at, way, run));
  const words = { [NONE]: 'no values', [WILD]: 'no limit' };
  const [left, right] = sides.map((s) => (isExpr(s) ? say(s) : words[s]));
  const table = { head: ['from the left', 'value', 'from the right'], rows: [[left, value ? say(value) : 'none', right]] };
  const real = sides.filter((s) => s !== NONE);
  const answer = (kind, text, note) => [word(kind), text ? [line(text)] : [], note, table];
  if (!real.length) {
    if (!value) throw new MathDomainError('The function has no values around this place.');
    return answer('no gap', '', "This point stands alone, so there's nothing that it could be away from.");
  }
  if (real.includes(WILD)) {
    return answer('a wild gap', 'From at least one side, the values never settle down.', "There's no limit from that side, so no value can close the gap.");
  }
  if (real.some(isEndless)) return answer('a pole', 'From at least one side, the values grow without end.', 'No value can close this gap.');
  if (real.length === 2 && !sameValue(...real)) {
    const size = say(simplify(sub(real[1], real[0])));
    return answer('a jump', 'Both sides have a limit, but not the same one.', `It jumps by ${size}. No value can close this gap.`);
  }
  const closed = `With the value ${say(real[0])} at ${x} = ${say(at)}, the gap is closed.`;
  if (!value) return answer('a hole', "The limit is there, but the value isn't.", closed);
  if (!sameValue(value, real[0])) return answer('a wrong value', 'The limit is there, but the value is a different number.', closed);
  const where = real.length === 2 ? '' : ' The function only has values on one side, and only that side counts.';
  return answer('no gap', 'The limit is the value.', `The function is continuous there.${where}`);
}

/** The number that makes two pieces meet at a place. */
export function glue(left, right, at) {
  checkPlace(at);
  const names = [...new Set([...letters(left), ...letters(right)])].sort();
  const x = names.includes('x') ? 'x' : (names[0] ?? 'x');
  const rest = names.filter((n) => n !== x);
  if (rest.length !== 1) {
    throw new MathDomainError('This needs one more letter, for the number that you look for.', { hint: 'An example: glue(x^2 + c, 3x, 2).' });
  }
  const ends = attempt(() => [left, right].map((p) => simplify(subs(p, { [x]: at }))), MathDomainError);
  if (!ends) throw new MathDomainError(`One of the pieces has no value at ${x} = ${say(at)}.`);
  const found = solve(ends[0], ends[1], rest[0]);
  const both = ['rel', '=', ...ends.map(treeOf)];
  const steps = [line(`Put ${x} = ${say(at)} into both pieces. The two values have to be the same:`, both), ...found.steps];
  let note = found.exact.length || found.rounded.length ? '' : "The two pieces can't meet there.";
  if (found.everything) note = 'The two pieces meet, whatever the number is.';
  return [found, steps, note];
}

// --- sets ---------------------------------------------------------------------

/** Whether the solutions of an inequality are an open, closed, bounded or compact set. */
export function openClosed(s, isSolved = true) {
  if (s.side || s.periodic || s.complex.length) throw new MathDomainError('This needs an inequality in one letter, such as x^2 < 2.');
  const points = s.everything || s.ranges ? [] : [...s.exact, ...s.rounded.map((v) => num(Q.from(v)))];
  const ranges = s.everything ? [] : (s.ranges ?? []);
  const edges = new Map(points.map((p) => [p.key, [p, true]]));
  for (const [low, high, lowIn, highIn] of ranges) {
    for (const [end, isIn] of [
      [low, lowIn],
      [high, highIn],
    ]) {
      if (!isEndless(end)) edges.set(end.key, [end, isIn || (edges.get(end.key)?.[1] ?? false)]);
    }
  }
  const all = [...edges.values()];
  const [inside, outside] = [true, false].map((want) => all.filter(([, isIn]) => isIn === want).map(([p]) => p));
  const [isOpen, isClosed] = [!inside.length, !outside.length];
  const bounded = !s.everything && !ranges.some((r) => isEndless(r[0]) || isEndless(r[1]));
  let kind = isClosed ? 'closed' : 'neither';
  if (isOpen) kind = isClosed ? 'open and closed' : 'open';
  const listed = (ps) => ps.map(say).join(', ');
  const steps = isSolved ? [line('Solve it first:', s.tree())] : [];
  steps.push(line(all.length ? `The edge points are ${listed(all.map(([p]) => p))}.` : 'There are no edge points.'));
  if (inside.length) steps.push(line(`In the set: ${listed(inside)}. Around such a point, no interval stays in the set, so the set isn't open.`));
  if (outside.length) steps.push(line(`Not in the set: ${listed(outside)}. A sequence in the set can go there, so the set isn't closed.`));
  const compact = bounded && isClosed;
  const row = [isOpen, isClosed, bounded, compact].map((b) => (b ? 'yes' : 'no'));
  const note = compact ? "It's closed and bounded, so it's compact." : "It isn't compact: that needs both closed and bounded.";
  return [word(kind), steps, note, { head: ['open', 'closed', 'bounded', 'compact'], rows: [row] }];
}

/** A few of the open intervals that are enough to cover everything from `low` to `high`. */
export function subCover(intervals, low, high) {
  if (!intervals.length || intervals.length > MAX_COVER) {
    throw new MathDomainError(`This needs a list of 1 to ${MAX_COVER} intervals.`, { hint: 'An example: subcover([[-1, 1], [0, 2]], 0, 1).' });
  }
  [low, high, ...intervals.flat()].forEach((p) => checkPlace(p));
  if (evalf(low) > evalf(high)) throw new MathDomainError(ORDER);
  const [steps, rows, chosen] = [[], [], []];
  let at = low;
  do {
    const here = evalf(at);
    let best = -1;
    intervals.forEach(([a, b], i) => {
      if (evalf(a) < here && here < evalf(b) && (best < 0 || evalf(b) > evalf(intervals[best][1]))) best = i;
    });
    if (best < 0) return [word('not covered'), steps, `The point ${say(at)} isn't in any of the intervals.`];
    const [a, b] = intervals[best];
    chosen.push(best + 1);
    rows.push([String(best + 1), `(${say(a)}, ${say(b)})`, say(at)]);
    steps.push(line(`${say(at)} is in number ${best + 1}. Of all intervals around that point, it goes furthest to the right, up to ${say(b)}.`));
    at = b;
  } while (evalf(at) <= evalf(high));
  const [n, of] = [chosen.length, intervals.length];
  const note = `${n} of ${of} interval${of > 1 ? 's' : ''} ${n === 1 ? 'is' : 'are'} enough, and fewer don't do it.`;
  return [chosen.map((i) => num(i)), steps, note, { head: ['number', 'interval', 'covers from'], rows }];
}

// --- strange functions --------------------------------------------------------

/** Whether a number is a fraction, where that is known. */
function isFraction(v) {
  if (isNum(v)) return true;
  const rest = (v.kind === '+' ? v.args : [v]).filter((t) => !isNum(t));
  if (rest.length === 1) {
    const parts = (rest[0].kind === '*' ? rest[0].args : rest).filter((k) => !isNum(k));
    const isRoot = (p) => p.kind === '^' && isNum(p.args[0]) && isNum(p.args[1]) && p.args[0].q.sign > 0;
    if (parts.length && parts.every(isRoot)) return false; // roots of different primes
    if (parts.length === 1 && ['#pi', '#e'].includes(parts[0].key)) return false;
  }
  throw new MathDomainError("SparkQuill can't tell whether this number is a fraction.", { hint: 'Some examples: 3/8, sqrt(2), pi.' });
}

function thomaeDelta(at, small, isPlain) {
  const most = Number(UNIT.div(small).floor());
  if (most > MAX_BOTTOM) throw new MathLimitError(`The error has to be at least 1/${MAX_BOTTOM}.`);
  if (!most) return [INF, [line('No value is above 1.')], 'Any delta works.'];
  const here = isPlain ? at.q : Q.from(evalf(at));
  let [best, least] = [null, null];
  for (let q = 1; q <= most; q += 1) {
    const p = here.mul(new Q(q)).floor();
    for (const top of [p - 1n, p, p + 1n]) {
      const y = new Q(top, BigInt(q));
      const away = y.sub(here).abs();
      if (away.n !== 0n && (!best || away.cmp(least) < 0)) [best, least] = [y, away];
    }
  }
  const gap = simplify(best.cmp(here) < 0 ? sub(at, num(best)) : sub(num(best), at));
  const steps = [
    line(`A value of ${say(small)} or more needs a fraction p/q with q at most ${most}.`),
    line(`The closest one${isPlain ? ' apart from the place itself' : ''} is ${say(best)}. The distance is ${say(gap)}.`),
  ];
  const but = isPlain ? ', apart from the one at the place itself' : '';
  return [gap, steps, `This is the largest delta.${about(gap)} Between, all values are below ${say(small)}${but}.`];
}

/** Thomae's function: 1/q at a fraction p/q, 0 elsewhere. With an error, how far all other values stay below it. */
export function thomae(at, error = null) {
  checkPlace(at);
  const isPlain = isFraction(at);
  if (error) return thomaeDelta(at, errorOf(error), isPlain);
  if (!isPlain) return [num(0), [line(`${say(at)} isn't a fraction, so the value is 0.`)], 'The function has no gap there.'];
  const steps = [line(`In lowest terms, it's ${say(at)}, and the number below the line is ${at.q.d}.`)];
  return [num(new Q(1n, at.q.d)), steps, "There's a gap: right beside it, there are irrational numbers with the value 0."];
}

const inTwos = (digits) => digits.replaceAll('2', '1');

/** The height at a place with a digit 1 in base three: everything up to the first 1 counts. */
function flatStairs(digits, isEdge) {
  const n = digits.length;
  const height = new Q(BigInt(`0b${inTwos(digits)}`), 2n ** BigInt(n));
  const steps = [
    line(`In base three, it starts with 0.${digits}. Keep everything up to the first 1.`),
    line(`Turn each 2 into a 1: 0.${inTwos(digits)}. Read that in base two.`),
  ];
  const note = isEdge
    ? `Here a flat part of the staircase begins: step ${n} takes out what comes next.`
    : `All around it, the staircase is flat: it's in a part that step ${n} takes out.`;
  return [num(height), steps, note];
}

/** The devil's staircase: it climbs from 0 to 1, and only on the Cantor set. */
export function stairs(value) {
  if (!isNum(value) || value.q.n < 0n || value.q.cmp(UNIT) > 0) {
    throw new MathDomainError('This needs a fraction from 0 to 1.', { hint: 'An example: stairs(1/4).' });
  }
  if (value.q.eq(UNIT)) return [num(1), [line('At the right end, it has reached 1.')], ''];
  let [v, digits] = [value.q, ''];
  const seen = new Map();
  while (!seen.has(say(v)) && !digits.includes('1')) {
    if (digits.length > MAX_DIGITS) throw new MathLimitError('The digits in base three need too long until they repeat.');
    seen.set(say(v), digits.length);
    v = v.mul(new Q(3));
    const d = v.floor();
    digits += d;
    v = v.sub(new Q(d));
  }
  if (digits.includes('1')) return flatStairs(digits, v.n === 0n);
  const turn = seen.get(say(v));
  const [before, again] = [digits.slice(0, turn), digits.slice(turn)];
  const size = 2n ** BigInt(turn);
  const low = new Q(BigInt(`0b${inTwos(before) || 0}`), size);
  const height = low.add(new Q(BigInt(`0b${inTwos(again)}`), (2n ** BigInt(again.length) - 1n) * size));
  const steps = [
    line(`In base three, it's 0.${before}(${again}), and what is in brackets repeats.`),
    line(`There's no 1 in it. Turn each 2 into a 1: 0.${inTwos(before)}(${inTwos(again)}). Read that in base two.`),
  ];
  return [num(height), steps, "It's a point of the Cantor set, so the staircase climbs here."];
}

// --- one delta for all places -------------------------------------------------

export function checkEnds(low, high) {
  checkPlace(low);
  checkPlace(high);
  if (evalf(low) >= evalf(high)) throw new MathDomainError(ORDER);
}

/** The formula without `abs` that holds around a place. */
function withoutBars(t, x, at) {
  if (!['+', '*', '^', 'f'].includes(t.kind)) return t;
  const args = t.args.map((k) => withoutBars(k, x, at));
  if (t.kind !== 'f' || t.name !== 'abs') return rebuild(t, args);
  return compileReal(args[0])({ [x]: at }) >= 0 ? args[0] : neg(args[0]);
}

/** The parts between the corners of `abs`, each as [formula, from, to]. */
function piecesOf(e, x, low, high) {
  const bars = [...walk(e)].filter((t) => t.kind === 'f' && t.name === 'abs');
  if (!bars.length) return [[e, low, high]];
  const zeros = bars.flatMap((t) => solve(t.args[0], num(0), x).exact);
  const corners = new Map(zeros.filter((p) => !letters(p).length && evalf(low) < evalf(p) && evalf(p) < evalf(high)).map((p) => [p.key, p]));
  const marks = [low, ...sortBy([...corners.values()], evalf), high];
  return marks.slice(1).map((b, i) => [withoutBars(e, x, (evalf(marks[i]) + evalf(b)) / 2), marks[i], b]);
}

/** The largest size of the slope between two ends, also with the corners of `abs` in between: [number, steps, table]. */
export function steepest(e, low, high) {
  const x = letterOf(e);
  checkEnds(low, high);
  const found = piecesOf(e, x, low, high).map((part) => steepestPart(x, ...part));
  const best = found.reduce((a, b) => (sizeOf(b[0]) > sizeOf(a[0]) ? b : a));
  return [best[0], found.flatMap((f) => f[1]), found.length === 1 ? best[2] : undefined];
}

function steepestPart(x, e, low, high) {
  const slope = simplify(diff(e, x));
  if (!letters(slope).length) {
    const run = compileReal(e);
    if (![low, high].every((p) => exists(run, x, evalf(p)))) {
      throw new MathDomainError("The function doesn't have a value everywhere between the two ends.");
    }
    return [simplify(fn('abs', slope)), [line('The slope is the same everywhere:', treeOf(slope))]];
  }
  const found = attempt(() => highestAndLowest(slope, low, high), MathDomainError);
  if (!found) {
    throw new MathDomainError('This needs a slope that has a value everywhere between the two ends.', {
      hint: "lipschitz(sqrt(x), 0, 1) can't work: the slope of the root has no bound at 0.",
    });
  }
  const [[small, large], , note, table] = found;
  const best = abs(sizeOf(large)) >= abs(sizeOf(small)) ? large : small;
  return [isExpr(best) ? simplify(fn('abs', best)) : abs(best), [line('Take the derivative:', treeOf(slope)), line(note)], table];
}

/** The smallest number L with |f(a) - f(b)| at most L times |a - b| between two ends. */
export function lipschitz(e, low, high) {
  const [best, steps, table] = steepest(e, low, high);
  steps.push(line('The largest size of the slope is the number.'));
  return [best, steps, `Two values are never further apart than ${show(best)} times the distance of their places.${about(best)}`, table];
}

/** One delta that works at all places between two ends. */
export function oneDelta(e, low, high, error) {
  const small = errorOf(error);
  const [best, steps] = steepest(e, low, high);
  const larger = ' At some places, a larger one works, too.';
  const last = (text) => line(`The slope never has a larger size than ${text}. So a distance below ${say(small)} : ${text} is enough.`);
  if (!isExpr(best)) return [Number(decimal(small.toNumber() / best)), [...steps, last(show(best))], PLACES + larger];
  if (isZero(best)) return [INF, steps, "The function doesn't change, so any delta works."];
  const out = simplify(div(num(small), best));
  return [out, [...steps, last(say(best))], `${PLACES}${about(out)}${larger}`];
}

/** Pairs of places far out, and close to the places without a value. */
function* pairsOf(room, poles) {
  const half = room.div(TWO);
  for (let k = 0; k < FAR; k += 1) {
    const far = new Q(2n ** BigInt(k));
    const step = (half.cmp(UNIT) < 0 ? half : UNIT).div(far);
    for (const way of [UNIT, UNIT.neg()]) {
      yield [num(far.mul(way)), num(far.mul(way).add(half.mul(way)))];
      for (const p of poles) yield [step, step.div(TWO)].map((q) => add(p, num(q.mul(way))));
    }
  }
}

/** Two places that are closer together than `near`, with values that are at least the error apart. */
export function farApart(e, error, near) {
  const [x, small, room] = [letterOf(e), errorOf(error), errorOf(near)];
  const run = compileReal(e);
  const poles = borders([e], x)
    .map(([p]) => p)
    .filter((p) => !letters(p).length)
    .slice(0, 6);
  for (const pair of pairsOf(room, poles)) {
    if (!pair.every((p) => exists(run, x, evalf(p)))) continue;
    const [u, v] = pair.map((p) => run({ [x]: evalf(p) }));
    const apart = abs(u - v);
    if (!Number.isFinite(apart) || apart < small.toNumber() * (1 + 1e-9) || apart <= 1e-9 * abs(u)) continue;
    const values = pair.map((p) => valueAt(e, x, p));
    if (values.some((s) => !s)) continue;
    const shown = (s) => (isNum(s) && say(s).length < 20 ? say(s) : decimal(evalf(s), 8));
    const steps = [
      line(`The two places are less than ${say(room)} apart: the distance is ${decimal(abs(evalf(pair[1]) - evalf(pair[0])), 6)}.`),
      line(`The two values are ${decimal(apart, 6)} apart, and that's at least ${say(small)}.`),
    ];
    const rows = pair.map((p, i) => [say(p), shown(values[i])]);
    return [pair, steps, `So delta = ${say(room)} isn't enough for all places at once.`, { head: [x, 'value'], rows }];
  }
  const tried = line('Places far out were tried, and places close to those without a value.');
  return [word('none found'), [tried], "That's no proof, but perhaps this delta works everywhere."];
}

/** The points between two ends that a function leaves where they are. */
function stayingPoints(g, x, low, high) {
  const [a, b] = [evalf(low), evalf(high)];
  const found = attempt(() => solve(g, sym(x), x), MathError);
  if (!found) {
    const zero = attempt(() => nsolve(sub(g, sym(x)), x, a, b), MathError);
    return zero === null ? [] : [zero];
  }
  if (found.everything || found.periodic) return [];
  const exact = found.exact.filter((p) => !letters(p).length && a - 1e-12 <= evalf(p) && evalf(p) <= b + 1e-12);
  return [...exact, ...found.rounded.filter((v) => a <= v && v <= b)];
}

/** Whether a function sends an interval into itself, and the points that stay where they are. */
export function staysIn(g, low, high) {
  const x = letterOf(g);
  checkEnds(low, high);
  let [small, large, text] = [g, g, `The value is ${say(g)} everywhere.`];
  if (letters(g).length) [[small, large], , text] = highestAndLowest(g, low, high);
  const [from, to] = [sizeOf(small), sizeOf(large)];
  const tiny = 1e-9 * max(1, abs(from), abs(to));
  const isInside = min(from - evalf(low), evalf(high) - to) >= -tiny;
  const shown = (v) => (isExpr(v) ? say(v) : decimal(v));
  const where = `the interval from ${say(low)} to ${say(high)}`;
  const steps = [line(text), line(`So all values are from ${shown(small)} to ${shown(large)}. That's ${isInside ? 'inside' : 'not all inside'} ${where}.`)];
  const points = stayingPoints(g, x, low, high);
  if (points.length) steps.push(line(`Where ${x} and the value are the same, the point stays:`, ['rel', '=', treeOf(g), ['sym', x]]));
  const note = isInside
    ? 'A function without gaps that sends an interval into itself always has a point that stays.'
    : 'The values leave the interval, so the theorem promises nothing here.';
  return [points.length ? points : word(isInside ? 'yes' : 'no'), steps, note];
}

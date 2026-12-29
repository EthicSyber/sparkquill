/**
 * Motion in small steps: better steps than Euler's, steps that fit, springs,
 * planets, epidemics, heat, and tiny pushes. Mirrors
 * src/sparkquill/mathkit/stepping.py. Every tool gives back a value, steps, a
 * note and a table. Everything here uses the computer's own numbers, except
 * for the heat in a rod. The two languages show the same digits, because the
 * last ones are rounded away.
 */
import { MathConvergenceError, MathDomainError, MathLimitError, MathShapeError, MathSyntaxError } from '../errors.js';
import { numberTree, simplify } from './algebra.js';
import { number, say } from './bends.js';
import { diff, quad } from './calculus.js';
import { MAX_STEPS, opening, shownRows } from './diffeq.js';
import { group, rough } from './estimates.js';
import { compileReal, evalf, letters, num, treeOf } from './expr.js';
import * as pr from './precise.js';
import { Q } from './rational.js';
import { short } from './rounding.js';

const HUGE = 1e100;
const EARTH = 9.81;
const ONE_TO_NEXT = 'This is close to the real value, not equal to it. More steps bring it closer.';
const [Q1, Q2] = [new Q(1n), new Q(2n)];

const show = (v, figures = 8) => rough(v, figures);
const tree = (v, figures = 8) => numberTree(rough(v, figures).replace('*10^', 'e'));
const exact = (v) => numberTree(short(v, 6).replace('*10^', 'e'));
const abs = Math.abs;
const many = (n) => (n === 1 ? 'step' : 'steps');

function sound(...vs) {
  if (!vs.every((v) => abs(v) <= HUGE)) {
    throw new MathConvergenceError('The steps run away to infinity before the end.', { hint: 'Try more steps, so that each one is smaller.' });
  }
}

/** How far two values are apart, or 0 if it's only the rounding of the computer. */
const gap = (v, truth) => (abs(v - truth) <= 1e-9 * (1 + abs(truth)) ? '0' : show(abs(v - truth), 3));

// --- one letter: better steps ----------------------------------------------------------------

/** The slopes that a method looks at, and the one that it goes along. */
function looks(way, run, p, x, y, h) {
  const f = (a, b) => run({ [p.x]: a, [p.y]: b });
  const one = f(x, y);
  if (way === 'Euler') return [[one], one];
  if (way === 'Heun') {
    const two = f(x + h, y + h * one);
    return [[one, two], (one + two) / 2];
  }
  const two = f(x + h / 2, y + (h / 2) * one);
  if (way === 'the middle') return [[one, two], two];
  const three = f(x + h / 2, y + (h / 2) * two);
  const four = f(x + h, y + h * three);
  return [[one, two, three, four], (one + 2 * two + 2 * three + four) / 6];
}

function walk(way, { p, f, x0, y: first, h, n }, heads) {
  const [run, rows, lines] = [compileReal(f), [], shownRows(n)];
  let y = first;
  for (let k = 0; k <= n; k += 1) {
    const x = x0 + k * h;
    sound(y);
    const [slopes, go] = k < n ? looks(way, run, p, x, y, h) : [[], 0];
    sound(...slopes);
    if (lines.has(k)) rows.push([show(x), show(y), ...(k < n ? slopes.map((s) => show(s)) : heads.map(() => ''))]);
    if (k < n) y += h * go;
  }
  return [y, { head: [p.x, p.y, ...heads], rows }];
}

const wide = ({ h, n }) => `${n === 1 ? 'One step is' : `${n} steps, each`} ${show(h)} wide.`;

/** Look at the slope here and at the place where Euler would land, and go along their mean. */
export function heun(...trees) {
  const start = opening(...trees);
  const [y, table] = walk('Heun', start, ['slope here', 'slope ahead']);
  const steps = [
    [wide(start), null],
    ["Go one step of Euler's to look ahead. Then take the mean of the slope here and the slope there, and go again from the old place.", null],
  ];
  return [tree(y), steps, ONE_TO_NEXT, table];
}

/** Go half a step to look at the slope there, and use it for the whole step. */
export function midstep(...trees) {
  const start = opening(...trees);
  const [y, table] = walk('the middle', start, ['slope here', 'slope in the middle']);
  const steps = [
    [wide(start), null],
    ['Go half a step along the slope here, only to look. Then take the slope that you find there for the whole step.', null],
  ];
  return [tree(y), steps, ONE_TO_NEXT, table];
}

/** Four looks for each step: here, twice in the middle, and at the end. */
export function rungeKutta(...trees) {
  const start = opening(...trees);
  const [y, table] = walk('Runge-Kutta', start, ['slope 1', 'slope 2', 'slope 3', 'slope 4']);
  const steps = [
    [wide(start), null],
    ['Look here, twice in the middle, and at the end of the step.', null],
    ['The two in the middle count twice: go along (slope 1 + 2 * slope 2 + 2 * slope 3 + slope 4)/6.', null],
  ];
  return [tree(y), steps, ONE_TO_NEXT, table];
}

/** Euler's step with the slope at its end. That's an equation for the new value. */
export function backward(...trees) {
  const start = opening(...trees);
  const { p, f, x0, y: first, h, n } = start;
  const [run, bend, rows, lines] = [compileReal(f), compileReal(simplify(diff(f, p.y))), [], shownRows(n)];
  let y = first;
  for (let k = 0; k <= n; k += 1) {
    const x = x0 + k * h;
    const slope = run({ [p.x]: x, [p.y]: y });
    sound(slope);
    if (lines.has(k)) rows.push([show(x), show(y), show(slope)]);
    if (k === n) break;
    const old = y;
    let done = false;
    for (let tries = 0; tries < 60 && !done; tries += 1) {
      const at = { [p.x]: x + h, [p.y]: y };
      const under = 1 - h * bend(at);
      const step = under ? (y - old - h * run(at)) / under : Infinity;
      y -= step;
      sound(y);
      done = abs(step) <= 1e-14 * (1 + abs(y));
    }
    if (!done) {
      throw new MathConvergenceError("The equation for the next value can't be solved.", { hint: 'Try more steps, so that each one is smaller.' });
    }
  }
  const steps = [
    [wide(start), null],
    [
      `The new value has to fit the slope at the end of the step: new ${p.y} = ${p.y} + h * slope there. Newton's method solves this equation in each step.`,
      null,
    ],
  ];
  return [tree(y), steps, ONE_TO_NEXT, { head: [p.x, p.y, 'slope'], rows }];
}

function endOf(way, { p, f, x0, y: first, h: old, n: m }, n) {
  const [run, h] = [compileReal(f), (old * m) / n];
  let y = first;
  for (let k = 0; k < n; k += 1) {
    y += h * looks(way, run, p, x0 + k * h, y, h)[1];
    sound(y);
  }
  return y;
}

function trueEnd(start) {
  const [a, b] = [endOf('Runge-Kutta', start, 1000), endOf('Runge-Kutta', start, 2000)];
  if (abs(a - b) > 1e-9 * (1 + abs(b))) {
    throw new MathConvergenceError("The true value can't be found with enough digits, so there's nothing to compare with.", {
      hint: "Try an end that's closer to the start.",
    });
  }
  return b + (b - a) / 15;
}

/** Four methods with the same number of looks at the slope. */
export function stepRace(...trees) {
  const begin = opening(...trees);
  const { n } = begin;
  if (n % 4 || n > 400) {
    throw new MathLimitError('The number of looks has to be 4, 8, 12 and so on, up to 400, because Runge and Kutta look four times in each step.');
  }
  const truth = trueEnd(begin);
  const ways = [
    ['Euler', 1],
    ['Heun', 2],
    ['the middle', 2],
    ['Runge-Kutta', 4],
  ];
  const rows = ways.map(([way, each]) => {
    const y = endOf(way, begin, n / each);
    return [way, String(n / each), show(y), gap(y, truth)];
  });
  const steps = [[`Every method may look at the slope ${n} times. Those that look more often in a step have to take longer steps.`, null]];
  return [tree(truth), steps, 'This is the true value, as far as the digits show.', { head: ['Way', 'Steps', 'Result', 'Error'], rows }];
}

/** Heun's steps, each one as long as the allowed error lets it be. */
export function stepFit(eq, start, end, room) {
  const begin = opening(eq, start, end, ['num', '1']);
  const { p, f } = begin;
  let { x0: x, y, h } = begin;
  const allowed = letters(room).length ? 0 : evalf(room);
  if (!(allowed > 0)) throw new MathDomainError('The error that you allow has to be larger than 0.');
  if (!(h > 0)) throw new MathDomainError('The end has to come after the start.');
  const [last, run, lines] = [x + h, compileReal(f), []];
  let tries = 0;
  h /= 10;
  while (last - x > 1e-12 * (1 + abs(last))) {
    h = Math.min(h, last - x);
    const [slopes, go] = looks('Heun', run, p, x, y, h);
    const off = (h / 2) * abs(slopes[1] - slopes[0]);
    sound(off);
    if (off <= allowed) {
      x += h;
      y += h * go;
      sound(y);
      lines.push([show(x), show(y), show(h, 4), show(off, 2)]);
    } else tries += 1;
    h *= off > 0 ? Math.min(2, Math.max(0.2, 0.9 * Math.sqrt(allowed / off))) : 2;
    if (lines.length + tries > MAX_STEPS) {
      throw new MathConvergenceError(`Even ${MAX_STEPS} steps aren't enough for this error.`, { hint: 'Allow a larger error, or stop earlier.' });
    }
  }
  const shown = shownRows(lines.length - 1);
  const steps = [
    ['Make each step twice: with Euler and with Heun. How far they are apart says how large the error is.', null],
    ["If that's too much, try again with a shorter step. If it's little, the next step may be longer.", null],
  ];
  const note = `${lines.length} ${many(lines.length)}. ${tries ? `${tries} ${many(tries)}` : 'No step'} had to be tried again.`;
  return [tree(y, 6), steps, note, { head: [p.x, p.y, 'step', 'guess of the error'], rows: lines.filter((_, k) => shown.has(k)) }];
}

/** By what each method multiplies in one step of y' = k*y, from the product of k and the step. */
export function oneStep(e) {
  if (letters(e).length) throw new MathDomainError('This needs a number: the step, times the number in front of y.', { hint: 'An example: onestep(-2.5).' });
  const z = pr.nearest(pr.fine(e), 40);
  if (z.abs().cmp(new Q(100n)) > 0) throw new MathLimitError('This works with numbers from -100 to 100.');
  const two = Q1.add(z).add(z.mul(z).div(Q2));
  const ways = [
    ['Euler', Q1.add(z)],
    ['Heun', two],
    ['the middle', two],
    ['Runge-Kutta', two.add(z.pow(3).div(new Q(6n))).add(z.pow(4).div(new Q(24n)))],
    ['backward', z.eq(Q1) ? null : Q1.div(Q1.sub(z))],
    ['the truth', pr.exp(z)],
  ];
  const says = (v) => {
    if (!v) return 'no value';
    const size = v.abs().cmp(Q1);
    return size === 0 ? 'stays' : size > 0 ? 'grows' : 'fades';
  };
  const rows = ways.map(([way, v]) => [way, v ? short(v, 6) : '', says(v) + (v && v.n < 0n ? ' and jumps' : '')]);
  const steps = [
    ["In y' = k*y, every step multiplies y by the same number. It only depends on the step, times k.", null],
    ['If this number is between -1 and 1, the values fade. If not, they grow.', null],
  ];
  return [exact(ways[0][1]), steps, "That's the factor for Euler's method.", { head: ['Way', 'Factor', 'After many steps, y'], rows }];
}

// --- several letters -------------------------------------------------------------------------

function crew(rates, starts) {
  const names = starts.map(([x]) => x);
  if (!(names.length >= 1 && names.length <= 4) || new Set(names).size < names.length || rates.length !== names.length) {
    throw new MathShapeError('This needs one rule for each letter, and a start for each letter, in the same order.', {
      hint: 'An example: simulate([v, -x], (x, 1), (v, 0), 10, 100).',
    });
  }
  if (names.includes('t')) throw new MathSyntaxError('The letter t is the time. Take another one.');
  if (rates.some((r) => letters(r).some((x) => x !== 't' && !names.includes(x)))) {
    throw new MathSyntaxError('Only the letters with a start and the time t can be in the rules.');
  }
  if (starts.some(([, at]) => letters(at).length)) throw new MathDomainError('Every letter has to start with a number.');
  const runs = rates.map(compileReal);
  const env = {};
  const f = (t, v) => {
    names.forEach((x, k) => {
      env[x] = v[k];
    });
    env.t = t;
    return runs.map((r) => r(env));
  };
  return [names, f, starts.map(([, at]) => evalf(at))];
}

function long(end, n) {
  const last = letters(end).length ? NaN : evalf(end);
  if (!(last > 0)) throw new MathDomainError("The time at the end has to be a number that's larger than 0.");
  if (!(n >= 1 && n <= 10 * MAX_STEPS)) throw new MathLimitError(`The number of steps is a whole number from 1 to ${10 * MAX_STEPS}.`);
  return last / n;
}

/** One step of Runge and Kutta for all letters at once. */
function together(f, t, v, h) {
  const go = (s, by) => v.map((a, k) => a + by * s[k]);
  const one = f(t, v);
  const two = f(t + h / 2, go(one, h / 2));
  const three = f(t + h / 2, go(two, h / 2));
  const four = f(t + h, go(three, h));
  const out = v.map((a, k) => a + h * ((one[k] + 2 * two[k] + 2 * three[k] + four[k]) / 6));
  sound(...out);
  return out;
}

/** Several letters that change together, with a table. */
export function simulate(rates, starts, end, n) {
  const [names, f, first] = crew(rates, starts);
  const [h, rows, lines] = [long(end, n), [], shownRows(n)];
  let [v, finer] = [first, first];
  for (let k = 0; k < 2 * n; k += 1) finer = together(f, (k * h) / 2, finer, h / 2);
  for (let k = 0; k <= n; k += 1) {
    if (lines.has(k)) rows.push([show(k * h, 6), ...v.map((a) => show(a, 6))]);
    if (k < n) v = together(f, k * h, v, h);
  }
  const steps = [
    ['Each letter has a rule that says how fast it changes. The rules may use all letters.', null],
    [`${n} ${many(n)} of Runge and Kutta, each ${show(h, 6)} long. In every look, all letters move at the same time.`, null],
  ];
  const off = Math.max(...v.map((a, k) => abs(a - finer[k])));
  const same = off < 1e-7 * (1 + Math.max(...v.map(abs)));
  const note = same ? 'Twice as many steps give the same digits.' : `Twice as many steps would change the end by ${show(off, 1)}.`;
  return [v.length === 1 ? tree(v[0], 6) : group(v.map((a) => tree(a, 6))), steps, note, { head: ['t', ...names], rows }];
}

/** The same motion twice. The second time, the first letter starts a tiny bit higher. */
export function tinyPush(rates, starts, push, end, n) {
  const [names, f, first] = crew(rates, starts);
  const more = letters(push).length ? 0 : evalf(push);
  if (!(more > 0)) throw new MathDomainError("The push has to be a number that's larger than 0.");
  let [v, w, apart] = [first, [first[0] + more, ...first.slice(1)], more];
  const [h, rows, lines] = [long(end, n), [], shownRows(n)];
  for (let k = 0; k <= n; k += 1) {
    apart = Math.sqrt(v.reduce((sum, a, i) => sum + (a - w[i]) * (a - w[i]), 0));
    if (lines.has(k)) rows.push([show(k * h, 6), show(v[0], 4), show(w[0], 4), show(apart, 2)]);
    if (k < n) [v, w] = [together(f, k * h, v, h), together(f, k * h, w, h)];
  }
  const steps = [
    [`Start once as you said, and once with ${names[0]} larger by ${show(more, 3)}.`, null],
    ['Follow both with the same steps, and see how far they are apart.', null],
  ];
  const grown = apart / more;
  const small = grown > 0.95 ? "The gap didn't grow." : 'The gap got smaller.';
  const note = grown > 1.05 ? `The gap got ${show(grown, 2)} times as large.` : small;
  return [tree(apart, 2), steps, note, { head: ['t', `${names[0]}, first time`, `${names[0]}, second time`, 'Gap'], rows }];
}

// --- place and speed -------------------------------------------------------------------------

function flight(e, [x, place, speed], end, n) {
  if (letters(e).some((name) => name !== x)) {
    throw new MathSyntaxError(`The push can only depend on the place ${x}.`, { hint: 'For anything else, use simulate.' });
  }
  if (letters(place).length || letters(speed).length) throw new MathDomainError('The place and the speed at the start have to be numbers.');
  const run = compileReal(e);
  return [x, (p) => run({ [x]: p }), evalf(place), evalf(speed), long(end, n)];
}

/** Half a push, a whole step, half a push. */
function hop(a, p, v, h) {
  const half = v + (h / 2) * a(p);
  const next = p + h * half;
  return [next, half + (h / 2) * a(next)];
}

/** A thing that's pushed, with the steps that keep its energy. */
export function leapfrog(e, start, end, n) {
  const [x, a, place, speed, h] = flight(e, start, end, n);
  const [rows, lines] = [[], shownRows(n)];
  let [p, v] = [place, speed];
  for (let k = 0; k <= n; k += 1) {
    if (lines.has(k)) rows.push([show(k * h, 6), show(p, 6), show(v, 6)]);
    if (k < n) {
      [p, v] = hop(a, p, v, h);
      sound(p, v);
    }
  }
  const steps = [
    ['Change the speed for half a step, then the place for a whole step with this speed, and then the speed for the other half.', null],
    [`${n} ${many(n)}, each ${show(h, 6)} long.`, null],
  ];
  return [tree(p, 6), steps, `At the end, the speed is ${show(v, 6)}.`, { head: ['t', x, 'speed'], rows }];
}

/** Four methods for the same motion, and what happens to the energy. */
export function energyRace(e, start, end, n) {
  const [x, a, p0, v0, h] = flight(e, start, end, n);
  const run = compileReal(e);
  const straight = (p, v) => [p + h * v, v + h * a(p)];
  const speedFirst = (p, v) => {
    const w = v + h * a(p);
    return [p + h * w, w];
  };
  const four = (p, v) => {
    const [p2, v2] = [p + (h / 2) * v, v + (h / 2) * a(p)];
    const [p3, v3] = [p + (h / 2) * v2, v + (h / 2) * a(p2)];
    const [p4, v4] = [p + h * v3, v + h * a(p3)];
    return [p + h * ((v + 2 * v2 + 2 * v3 + v4) / 6), v + h * ((a(p) + 2 * a(p2) + 2 * a(p3) + a(p4)) / 6)];
  };
  const first = (v0 * v0) / 2;
  const [rows, gaps] = [[], []];
  const ways = [
    ['Euler', straight],
    ['speed first', speedFirst],
    ['leapfrog', (p, v) => hop(a, p, v, h)],
    ['Runge-Kutta', four],
  ];
  for (const [way, go] of ways) {
    let [p, v, lost] = [p0, v0, false];
    for (let k = 0; k < n && !lost; k += 1) {
      [p, v] = go(p, v);
      lost = !(abs(p) <= 1e6 && abs(v) <= 1e6);
    }
    if (lost) {
      rows.push([way, 'runs away', '', '']);
      gaps.push(Infinity);
    } else {
      const won = (v * v) / 2 - quad(run, x, p0, p) - first;
      const none = abs(won) < 1e-9;
      rows.push([way, show(p, 6), show(v, 6), none ? '0' : show(won, 3)]);
      gaps.push(none ? 0 : abs(won));
    }
  }
  const least = Math.min(...gaps);
  sound(least);
  const steps = [
    [`${n} ${many(n)}, each ${show(h, 6)} long.`, null],
    [
      'The energy of the motion is half of the speed squared. The energy of the place is what the push takes away on the way there. Their sum should stay the same.',
      null,
    ],
  ];
  return [
    ['word', rows[gaps.indexOf(least)][0]],
    steps,
    "That's the way that changed the energy the least here.",
    { head: ['Way', x, 'speed', 'Energy won'], rows },
  ];
}

/** A planet around a sun in the middle, with the leapfrog's steps. */
export function orbit(place, speed, pull, end, n) {
  if (place.length !== 2 || speed.length !== 2) {
    throw new MathShapeError('This needs a place and a speed with two numbers each.', { hint: 'An example: orbit([1, 0], [0, 1], 1, 2pi, 100).' });
  }
  if ([...place, ...speed, pull].some((v) => letters(v).length)) throw new MathDomainError('This needs numbers, not letters.');
  let [x, y, u, v] = [...place, ...speed].map((a) => evalf(a));
  const [m, h] = [evalf(pull), long(end, n)];
  if (!(m > 0) || (x === 0 && y === 0)) {
    throw new MathDomainError("The pull has to be larger than 0, and the planet can't start inside the sun.");
  }
  const energyNow = () => (u * u + v * v) / 2 - m / Math.sqrt(x * x + y * y);
  const push = (a, b) => {
    const r = Math.sqrt(a * a + b * b);
    if (r < 1e-9) throw new MathDomainError('The planet falls into the sun.');
    return [(-m * a) / (r * r * r), (-m * b) / (r * r * r)];
  };
  const [energy, turn, rows, lines] = [energyNow(), x * v - y * u, [], shownRows(n)];
  for (let k = 0; k <= n; k += 1) {
    if (lines.has(k)) rows.push([k * h, x, y, Math.sqrt(x * x + y * y), Math.sqrt(u * u + v * v)].map((a) => show(a, 5)));
    if (k < n) {
      let [a, b] = push(x, y);
      u += (h / 2) * a;
      v += (h / 2) * b;
      x += h * u;
      y += h * v;
      [a, b] = push(x, y);
      u += (h / 2) * a;
      v += (h / 2) * b;
      sound(x, y);
    }
  }
  const steps = [[`${n} ${many(n)}, each ${show(h, 6)} long. The pull points to the sun at (0, 0), and at twice the distance, it's four times weaker.`, null]];
  if (energy < -1e-12) {
    const size = m / (-2 * energy);
    const flat = Math.sqrt(Math.max(1 - (turn * turn) / (m * size), 0));
    const [near, far, time] = [size * (1 - flat), size * (1 + flat), 2 * Math.PI * size * Math.sqrt(size / m)].map((a) => show(a, 5));
    steps.push([
      `The energy ${show(energy, 5)} is negative, so the planet stays. Its way is an ellipse. The distance goes from ${near} to ${far}, and one turn takes ${time}.`,
      null,
    ]);
  } else steps.push(["The energy isn't negative, so the planet is too fast. It leaves and never comes back.", null]);
  const off = energyNow() - energy;
  const note = `The steps have changed the energy by ${abs(off) < 1e-9 ? '0' : show(off, 2)}.`;
  return [group([tree(x, 5), tree(y, 5)]), steps, note, { head: ['t', 'x', 'y', 'Distance', 'Speed'], rows }];
}

/** How long one swing takes, there and back, also for a large angle. */
export function pendulum(angle, length) {
  if (letters(angle).length || letters(length).length) throw new MathDomainError('This needs numbers, not letters.');
  const [a, size] = [evalf(angle), evalf(length)];
  if (!(a > 0 && a < Math.PI && size > 0)) {
    throw new MathDomainError('The angle has to be between 0 and 180 degrees, and the length larger than 0.', { hint: 'An example: pendulum(pi/3, 1).' });
  }
  const [little, rows] = [2 * Math.PI * Math.sqrt(size / EARTH), []];
  let [one, two] = [1, Math.cos(a / 2)];
  for (let k = 0; k < 20; k += 1) {
    rows.push([String(k), show(one), show(two)]);
    if (abs(one - two) < 1e-12) break;
    [one, two] = [(one + two) / 2, Math.sqrt(one * two)];
  }
  const truth = little / one;
  const steps = [
    [`For small angles, one swing takes 2pi*sqrt(L/g), and that's ${show(little, 6)} seconds with g = 9.81.`, null],
    [
      'For the real angle, start with 1 and the cosine of half the angle. Take their mean and the root of their product, again and again, until both are the same. Divide the time by this number.',
      null,
    ],
  ];
  const note = `In seconds. That's ${show(100 * (truth / little - 1), 3)}% longer than for a small swing.`;
  return [tree(truth, 6), steps, note, { head: ['Round', 'Mean', 'Root of the product'], rows }];
}

// --- people and heat -------------------------------------------------------------------------

/** The healthy, the ill and the recovered, as shares of all people. */
export function epidemic(meet, heal, ill, days) {
  if ([meet, heal, ill].some((v) => letters(v).length)) throw new MathDomainError('This needs numbers, not letters.');
  const [b, g, i] = [meet, heal, ill].map((v) => evalf(v));
  if (!(b > 0 && g > 0 && i > 0 && i < 1 && b <= 20 && g <= 20)) {
    throw new MathDomainError('The two rates have to be larger than 0 and at most 20, and the share of ill people between 0 and 1.', {
      hint: 'An example: epidemic(0.4, 0.1, 0.001, 100).',
    });
  }
  if (!(days >= 1 && days <= 1000)) throw new MathLimitError('The number of days is a whole number from 1 to 1000.');
  const f = (_, [s, c]) => [-b * s * c, b * s * c - g * c];
  const [rows, lines] = [[], shownRows(days)];
  let [v, top, when] = [[1 - i, i], i, 0];
  for (let k = 0; k <= 10 * days; k += 1) {
    if (v[1] > top) [top, when] = [v[1], k];
    if (k % 10 === 0 && lines.has(k / 10)) rows.push([String(k / 10), ...[...v, 1 - v[0] - v[1]].map((a) => show(a, 4))]);
    if (k < 10 * days) v = together(f, 0, v, 0.1);
  }
  const spread = b / g;
  const steps = [
    [
      `Each ill person infects ${show(b, 4)} people per day as long as everybody else is healthy, and is ill for ${show(1 / g, 4)} days. That's ${show(spread, 4)} people in all.`,
      null,
    ],
    [
      spread > 1
        ? `The number of ill people grows as long as more than ${show(100 / spread, 4)}% are still healthy.`
        : "That's not more than 1, so the illness fades from the start.",
      null,
    ],
  ];
  let note = "It's only falling from there.";
  if (when) note = when < 10 * days ? `Most people are ill after about ${show(when / 10, 4)} days.` : 'At the end, the number of ill people still grows.';
  return [tree(top, 4), steps, `That's the largest share of ill people at one time. ${note}`, { head: ['Day', 'Healthy', 'Ill', 'Recovered'], rows }];
}

/** Heat creeps along a rod with fixed ends. In each step, a place gets a share of the difference to each neighbor. */
export function heatRod(temps, share, n) {
  let v = temps.map(number);
  const r = number(share);
  if (!(v.length >= 3 && v.length <= 9)) {
    throw new MathShapeError('The rod needs from 3 to 9 places.', { hint: 'An example: heatrod([100, 0, 0, 0, 20], 1/4, 10).' });
  }
  if (!(r.n > 0n && r.cmp(Q1) <= 0)) throw new MathDomainError('The share has to be larger than 0 and at most 1.');
  if (!(n >= 1 && n <= 200)) throw new MathLimitError('The number of steps is a whole number from 1 to 200.');
  const plain = (a) => a.d <= 100n;
  const [rows, lines] = [[], shownRows(n)];
  for (let k = 0; k <= n; k += 1) {
    if (lines.has(k)) rows.push([String(k), ...v.map((a) => (plain(a) ? say(a) : short(a, 6)))]);
    if (k < n) {
      const old = v;
      v = old.map((b, i) => (i === 0 || i === old.length - 1 ? b : pr.nearest(b.add(r.mul(old[i - 1].sub(b.mul(Q2)).add(old[i + 1]))), 40)));
    }
  }
  const steps = [
    [`New temperature = old one + ${say(r)} * (left neighbor - 2 * old one + right neighbor). The two ends stay as they are.`, null],
    [
      r.mul(Q2).cmp(Q1) <= 0
        ? 'The share is at most 1/2, so the result is a mix of the old temperatures, and nothing can go wrong.'
        : 'The share is larger than 1/2. The old temperature then counts negative, and small differences can swing and grow.',
      null,
    ],
  ];
  return [group(v.map((a) => (plain(a) ? treeOf(num(a)) : exact(a)))), steps, '', { head: ['Step', ...v.map((_, k) => `Place ${k + 1}`)], rows }];
}

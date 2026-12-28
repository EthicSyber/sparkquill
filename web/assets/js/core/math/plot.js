/** The graph that goes with a line typed on the math page, as text for graph.js. */
import { MathError } from '../errors.js';
import { hasMarks, pictured } from './diffeq.js';
import { compileReal, evalf, fromTree, has, letters, subs, sym } from './expr.js';
import { onlyThese } from './algebra.js';
import { sumsOf } from './chance.js';
import { graphProblem } from './graph.js';
import { chi2Inverse, normalInverse, tInverse } from './numbers.js';
import { heights as heightsOf } from './spread.js';
import { bestLine, growth, powerLaw } from './connections.js';
import { inverse } from './matrix.js';
import { mirror, sends, shadow, turn } from './machines.js';
import { weights } from './spans.js';
import { toText } from './syntax.js';
import { LISTS, NAMES, solutionsOf, withFunctions } from './tools.js';
import { parse } from './syntax.js';

/** Tools whose first value is worth a graph. */
const DRAWN = new Set(
  'simplify expand factor together solve nsolve square inverse domain parity rate table diff integrate nint limit taylor extremes climbs bends sketch meanvalue linearize newton tangent subs ode'.split(
    ' ',
  ),
);
/** Tools for one list of numbers. The picture shows the numbers. */
const OF_LISTS = new Set('summary mean median mode freq bins range quartiles iqr outliers percentile var stdev pvar pstdev'.split(' '));
/** Tools for two lists that belong together. */
const OF_PAIRS = new Set('linreg corr cov rsquared residuals predict spearman slopetest slopeinterval forecast expreg powreg'.split(' '));
/** Tools for a few vectors. In the plane, they are arrows. */
const OF_ARROWS = new Set(['combine', 'weights', 'coords', 'onto', 'basis', 'straighten', 'independent', 'relation', 'cosine', 'dot', 'angle']);
/** Tools about a matrix as a machine. The ones in MADE build it, and the others get it. */
const OF_MACHINES = new Set(['turn', 'mirror', 'shadow', 'sends', 'inv', 'use', 'det']);
const MADE = { turn, mirror, shadow, sends, inv: inverse };
/** Tools about chance with a picture of their own. */
const OF_CHANCE = new Set(['dice', 'expected', 'expvar', 'expsd', 'tries']);
/** Tools about a distribution: which one, and which part of it gets filled. */
const OF_SPREADS = {
  binomial: ([n, p]) => ['binomial', [n, p], null],
  binompdf: ([n, p, k]) => ['binomial', [n, p], [k, k]],
  binomcdf: ([n, p, k]) => ['binomial', [n, p], [0, k]],
  binombetween: ([n, p, low, high]) => ['binomial', [n, p], [low, high]],
  // the hits of the test, and everything further out on their side
  binomtest: ([hits, n, p]) => ['binomial', [n, p], hits < n * p ? [0, hits] : [hits, n]],
  geompdf: ([p, k]) => ['geometric', [p], [k, k]],
  geomcdf: ([p, k]) => ['geometric', [p], [1, k]],
  poissonpdf: ([m, k]) => ['poisson', [m], [k, k]],
  poissoncdf: ([m, k]) => ['poisson', [m], [0, k]],
  normcdf: ([x, m = 0, sd = 1]) => ['bell', [m, sd], [Math.min(x, m - 4 * sd), x]],
  normbetween: ([low, high, m = 0, sd = 1]) => ['bell', [m, sd], [low, high]],
  chisqcdf: ([x, df]) => ['chisquare', [df], [0, x]],
  chisqinv: ([p, df]) => ['chisquare', [df], [0, chi2Inverse(p, df)]],
  tcdf: ([t, df]) => ['student', [df], [Math.min(t, -8), t]],
  tinv: ([p, df]) => ['student', [df], [-60, tInverse(p, df)]],
  norminv: ([p, m = 0, sd = 1]) => ['bell', [m, sd], [m - 4 * sd, m + sd * normalInverse(p)]],
};
const REACH = 10;

/** The heights to show: where most of the graph is, and always 0. */
function heights(functions) {
  const all = [];
  for (const f of functions) {
    for (let i = 0; i <= 200; i += 1) {
      let y = NaN;
      try {
        y = f({ x: ((2 * i) / 200 - 1) * REACH });
      } catch (err) {
        onlyThese(err, MathError);
      }
      if (Number.isFinite(y)) all.push(y);
    }
  }
  if (!all.length) return null;
  all.sort((a, b) => a - b);
  const low = Math.min(0, all[Math.floor(all.length * 0.1)]);
  const high = Math.max(0, all[Math.floor(all.length * 0.9)]);
  const room = (high - low) * 0.2 || 5;
  const round = (v) => Number(v.toPrecision(2));
  const range = [round(low - room), round(high + room)];
  return Math.abs(range[0]) < 1e6 && Math.abs(range[1]) < 1e6 ? range : null;
}

/** The number line of an inequality in one letter, or the half plane of one in x and y. */
function inequalityOf(t) {
  const s = solutionsOf(t);
  if (s?.side) {
    const [op, rest] = s.side;
    if (s.letter !== 'y' || letters(rest).join() !== 'x') return null;
    const half = `y ${op} ${rest}`;
    return [`alt: The part of the plane where ${half}, for x and y from -${REACH} to ${REACH}.`, half].join('\n');
  }
  if (!s?.ranges?.length || s.everything) return null;
  const endless = (e) => has(e, '#inf');
  const ends = s.ranges.flatMap(([a, b]) => [a, b].filter((e) => !endless(e)).map((e) => evalf(e)));
  const [low, high] = [Math.min(...ends), Math.max(...ends)];
  const room = Math.max(4, (high - low) / 3);
  const part = ([a, b, aIn, bIn]) => {
    if (a.key === b.key) return `x = ${a}`;
    if (endless(a)) return `x ${bIn ? '<=' : '<'} ${b}`;
    return endless(b) ? `x ${aIn ? '>=' : '>'} ${a}` : `${a} ${aIn ? '<=' : '<'} x ${bIn ? '<=' : '<'} ${b}`;
  };
  const words = s.ranges.map(part).join(' or ');
  return [`alt: A number line that shows ${words}.`, `number line: ${Math.floor(low - room)}..${Math.ceil(high + room)}`, `mark ${words}`].join('\n');
}

/** The slopes of an equation with y', and the path from its start. */
function slopesOf(t) {
  let trees = t[0] === 'seq' ? t.slice(1) : [t];
  if (t[0] === 'call') trees = { dsolve: t.slice(2), rests: t.slice(2), euler: t.slice(2, 4), issolution: t.slice(3) }[t[1]] ?? [];
  const found = trees.length ? pictured(trees) : null;
  if (!found) return null;
  const { slope, start } = found;
  const at = start?.map((v) => evalf(v)) ?? [0, 0];
  const reach = Math.max(5, Math.ceil(Math.abs(at[1]) * 1.6));
  if (reach > 1e5 || Math.abs(at[0]) > 1e5) return null;
  const middle = Math.round(at[0]);
  return [
    `alt: The slopes of y' = ${slope}, as short strokes${start ? `, and the path through (${start[0]}, ${start[1]})` : ''}.`,
    `x: ${middle - 5}..${middle + 5}`,
    `y: ${-reach}..${reach}`,
    `slopes ${slope}`,
    ...(start ? [`follow ${slope} from (${start[0]}, ${start[1]})`, `point (${start[0]}, ${start[1]})`] : []),
  ].join('\n');
}

/** Dots and a box for a list of numbers, or a histogram for groups. */
function listOf(t) {
  const [, name, first, ...more] = t;
  const isGroup = first?.[0] === 'group';
  const trees = isGroup ? first.slice(3) : [first, ...more];
  if (trees.length < 2) return null;
  const values = trees.map((v) => evalf(fromTree(v))).sort((a, b) => a - b);
  const [low, high] = [values[0], values.at(-1)];
  if (high - low <= 0 || Math.max(-low, high) > 1e5) return null;
  const shown = values.map((v) => Number(v.toPrecision(8)));
  const room = (high - low) * 0.08;
  const ends = [low - room, high + room].map((v) => Number(v.toPrecision(4)));
  const words = `${values.length} numbers from ${shown[0]} to ${shown.at(-1)}`;
  if (name === 'bins') {
    const width = evalf(fromTree(more[0]));
    const groups = values.map((v) => Math.floor(v / width + 1e-9));
    const most = Math.max(...groups.map((k) => groups.filter((g) => g === k).length));
    return [
      `alt: A histogram of ${words}, in groups ${Number(width.toPrecision(8))} wide.`,
      `x: ${groups[0] * width - width / 2}..${(groups.at(-1) + 1.5) * width}`,
      `y: ${-0.12 * most}..${most * 1.15}`,
      ...(most <= 10 ? ['ystep: 1'] : []),
      `histogram ${shown.join(', ')} by ${width}`,
    ].join('\n');
  }
  const most = Math.max(...shown.map((v) => shown.filter((w) => w === v).length));
  return [
    `alt: ${words[0].toUpperCase()}${words.slice(1)} as dots on a number line, with their box plot above.`,
    `number line: ${ends[0]}..${ends[1]}`,
    `y: -0.8..${Number((1.2 + most * 0.23).toFixed(2))}`,
    `dots ${shown.join(', ')}`,
    `boxplot ${shown.join(', ')} at ${Number((0.6 + most * 0.23).toFixed(2))}`,
  ].join('\n');
}

/** Bars for up to 12 results, named and with their heights. */
function barsOf(alt, names, heights) {
  const most = Math.max(...heights);
  if (names.length < 2 || names.length !== heights.length || names.length > 12 || names.some((n) => n.length > 7) || !(most > 0)) return null;
  const shown = heights.map((v) => Number(v.toPrecision(4)));
  return [`alt: ${alt}`, `x: 0.3..${names.length + 0.7}`, `y: ${-0.14 * most}..${most * 1.15}`, `bars ${shown.join(', ')} "${names.join(', ')}"`].join('\n');
}

/** The ways of each sum, the chance of each value, or the share of hits after more and more tries. */
function chanceOf(t) {
  const [, name, first, second, third] = t;
  const plain = (v) => Number(evalf(fromTree(v)).toPrecision(8));
  if (name === 'dice') {
    const found = sumsOf(plain(first), second ? plain(second) : 6);
    return barsOf('In how many ways each sum comes, as bars.', found.map(([v]) => String(v)), found.map(([, n]) => Number(n))); // prettier-ignore
  }
  if (name === 'tries') {
    const [p, n, luck] = [plain(first), plain(second), third ? plain(third) : 1];
    if (n < 10) return null;
    const last = Math.min(n, 5000);
    return [
      `alt: The share of hits in ${last} tries. It jumps at first, and then it settles near the chance, a dashed line.`,
      `x: 0..${last}`,
      `y: 0..${Math.max(0.2, Math.min(1, 2 * p))}`,
      `tries ${p} for ${last} from ${luck}`,
      `dashed line (0, ${p}) (1, ${p})`,
    ].join('\n');
  }
  const [values, chances] = [first, second].map((g) => g.slice(3).map(plain));
  return barsOf('The chance of each value, as bars.', values.map(String), chances);
}

/** Numbers that the tool itself refuses give no graph, too. */
const drawable = (text) => (text && !graphProblem(text) ? text : null);

/** A distribution, with the part that somebody asked about filled. */
function spreadOf(t) {
  const [, name, ...rest] = t;
  const numbers = rest.map((v) => Number(evalf(fromTree(v)).toPrecision(8)));
  if (name === 'expcdf') {
    const [m, x] = numbers;
    if (!(m > 0 && x > 0)) return null;
    const curve = `e^(-x/${m})/${m}`;
    return [
      `alt: A curve that starts high and falls. The area under it up to ${x} is the chance of a wait of at most ${x}.`,
      `x: 0..${Math.max(5 * m, 1.3 * x)}`,
      `y: ${-0.09 / m}..${1.1 / m}`,
      `y = ${curve}`,
      `area ${curve} for 0..${x}`,
    ].join('\n');
  }
  const [word, of, part] = OF_SPREADS[name](numbers);
  const height = heightsOf(word, of);
  const about = part ? ' The part that counts is filled.' : '';
  const tail = part ? ` from ${part[0]} to ${part[1]}` : '';
  const line = `${word} ${of.join(', ')}${tail}`;
  if (word === 'chisquare') {
    const df = of[0];
    const far = Math.ceil(Math.max(df + 4 * Math.sqrt(2 * df), 1.3 * part[1]));
    const top = df <= 2 ? 0.55 : 1.15 * height(df - 2);
    return ['alt: A chi-squared curve. The part that counts is filled.', `x: ${-0.04 * far}..${far}`, `y: ${-0.09 * top}..${top}`, line].join('\n');
  }
  if (word === 'student') {
    const far = Math.max(4, Math.min(12, 1.3 * Math.abs(part[1])));
    return [
      'alt: A t curve with its middle at 0. The part that counts is filled.',
      `x: ${-far}..${far}`,
      `y: ${-0.09 * height(0)}..${1.12 * height(0)}`,
      line,
    ].join('\n');
  }
  if (word === 'bell') {
    const [m, sd] = of;
    return [`alt: A bell curve with its middle at ${m}.${about}`, `x: ${m - 4 * sd}..${m + 4 * sd}`, `y: ${-0.09 * height(m)}..${1.12 * height(m)}`, line].join(
      '\n',
    );
  }
  const shown = Array.from({ length: 201 }, (_, k) => k).filter((k) => height(k) > 0.0005);
  if (!shown.length) return null;
  const top = Math.max(...shown.map(height));
  const alt = `alt: Bars for the chances of ${word === 'geometric' ? 'each number of tries' : word === 'poisson' ? 'each number of events' : 'each number of hits'}.${about}`;
  return [alt, `x: ${shown[0] - 1}..${shown.at(-1) + 1}`, `y: ${-0.09 * top}..${1.15 * top}`, line].join('\n');
}

/** Both lists as dots, with the line or the curve that fits best. */
function pairsOf(t) {
  const [, name, ...lists] = t;
  const [xs, ys] = lists.slice(0, 2).map((g) => g.slice(3).map((v) => fromTree(v)));
  if (xs.length < 2 || xs.length !== ys.length || xs.length > 60) return null;
  const [us, vs] = [xs, ys].map((list) => list.map((v) => Number(evalf(v).toPrecision(8))));
  const far = name === 'predict' || name === 'forecast' ? [evalf(fromTree(lists[2]))] : [];
  const span = (list) => {
    const [low, high] = [Math.min(...list), Math.max(...list)];
    const room = (high - low || 1) * 0.12;
    return [low - room, high + room].map((v) => Number(v.toPrecision(5))).join('..');
  };
  const points = us.map((u, i) => `(${u}, ${vs[i]})`).join(' ');
  const [[slope, start]] = bestLine(xs, ys);
  const [m, b] = [slope, start].map(evalf);
  const line = `${m.toPrecision(10)}*x + (${b.toPrecision(10)})`;
  const curve = { expreg: growth, powreg: powerLaw }[name];
  const drawn = curve ? [toText(curve(xs, ys)[0])] : name === 'residuals' ? [`y = ${line}`, `gaps ${line} to ${points}`] : [`fit ${points}`];
  return [
    `alt: ${us.length} dots, one for each pair, and the ${curve ? 'curve' : 'line'} that fits them best.`,
    `x: ${span([...us, ...far])}`,
    `y: ${span([...vs, ...far.map((x) => m * x + b)])}`,
    ...drawn,
    `scatter ${points}`,
  ].join('\n');
}

const exact = (g) => g.slice(3).map((v) => (v[0] === 'group' ? exact(v) : fromTree(v)));
const places = (g) => g.slice(3).map((v) => (v[0] === 'group' ? places(v) : Number(evalf(fromTree(v)).toPrecision(8))));

/** Arrows from (0, 0). A mix gets its way from tip to tip, and two arrows in different directions their grid. */
function arrowsOf(t) {
  const [, name, ...given] = t;
  if (!given.every((g) => g[0] === 'group' && g[1] === '[')) return null;
  const lists = given.map(places);
  const isMix = ['combine', 'weights', 'coords', 'onto'].includes(name);
  const vs = isMix ? lists[1] : Array.isArray(lists[0][0]) ? lists[0] : lists;
  const arrow = (v) => Array.isArray(v) && v.length === 2 && v.every(Number.isFinite);
  if (!vs.length || vs.length > 6 || !vs.every(arrow)) return null;
  let steps = [];
  if (isMix) {
    const mixed = name === 'combine' ? lists[0] : weights(...given.map(exact))[0];
    if (mixed[0] === 'word') steps = [lists[0]];
    else {
      const cs = mixed.map((c) => (typeof c === 'number' ? c : evalf(c)));
      steps = vs.reduce((way, [x, y], i) => [...way, [way.at(-1)[0] + cs[i] * x, way.at(-1)[1] + cs[i] * y]], [[0, 0]]);
    }
  }
  const all = [[0, 0], ...vs, ...steps];
  const span = (i) => {
    const [low, high] = [Math.min(...all.map((p) => p[i])), Math.max(...all.map((p) => p[i]))];
    return [low, high];
  };
  const room = Math.max(...[0, 1].map((i) => span(i)[1] - span(i)[0])) * 0.15;
  const at = ([x, y]) => `(${Number(x.toPrecision(8))}, ${Number(y.toPrecision(8))})`;
  const range = (i) => `${(span(i)[0] - room).toPrecision(5)}..${(span(i)[1] + room).toPrecision(5)}`;
  const way = steps.slice(1).flatMap((p, i) => (at(p) === at(steps[i]) ? [] : [`dashed segment ${at(steps[i])} ${at(p)}`]));
  const end = steps.length && at(steps.at(-1)) !== at([0, 0]) ? [`vector (0, 0) ${at(steps.at(-1))} "${name === 'combine' ? 'mix' : 'goal'}"`] : [];
  return [
    `alt: ${vs.length === 1 ? 'An arrow' : `${vs.length} arrows`} from (0, 0)${isMix ? ', and the way to their mix' : ''}.`,
    'size: equal',
    `x: ${range(0)}`,
    `y: ${range(1)}`,
    ...(vs.length === 2 && vs[0][0] * vs[1][1] !== vs[0][1] * vs[1][0] ? [`lattice ${vs.map(at).join(' ')}`] : []),
    ...way,
    ...vs.filter((v) => at(v) !== at([0, 0])).map((v) => `vector (0, 0) ${at(v)}`),
    ...end,
  ].join('\n');
}

/** What a 2 by 2 matrix does: the grid and a flag, before and after. For a determinant, the unit square. */
function machineOf(t) {
  const [, name, ...given] = t;
  const made = Object.hasOwn(MADE, name) ? MADE[name](...given.map((g) => (g[0] === 'group' ? exact(g) : fromTree(g)))) : exact(given[0]);
  const m = name in MADE && name !== 'inv' ? made[0] : made;
  if (!Array.isArray(m) || m.length !== 2 || !m.every((r) => Array.isArray(r) && r.length === 2)) return null;
  const [[a, b], [c, d]] = m.map((r) => r.map((e) => Number(evalf(e).toPrecision(8))));
  const [u, v] = [
    [a, c],
    [b, d],
  ];
  if (![...u, ...v].every(Number.isFinite)) return null;
  const to = ([x, y]) => [x * a + y * b, x * c + y * d];
  const start = name === 'use' ? places(given[1]) : null;
  const isSquare = name === 'det';
  const before = isSquare ? [[1, 1]] : [[0, 2], [1.5, 1.5], ...(start ? [start] : [])]; // prettier-ignore
  const all = [[0, 0], [1, 0], [0, 1], u, v, ...before, ...before.map(to)];
  const span = (i) => [Math.min(...all.map((p) => p[i])), Math.max(...all.map((p) => p[i]))];
  const room = Math.max(...[0, 1].map((i) => span(i)[1] - span(i)[0])) * 0.15;
  const at = ([x, y]) => `(${Number(x.toPrecision(8))}, ${Number(y.toPrecision(8))})`;
  const range = (i) => `${(span(i)[0] - room).toPrecision(5)}..${(span(i)[1] + room).toPrecision(5)}`;
  const along = name === 'mirror' || name === 'shadow' ? [`dashed line (0, 0) ${at(places(given[0]))}`] : [];
  const drawn = isSquare
    ? [`polygon (0, 0) ${at(u)} ${at(to([1, 1]))} ${at(v)}`]
    : [
        'dashed flag (1, 0) (0, 1)',
        `flag ${at(u)} ${at(v)}`,
        ...(start ? [`vector (0, 0) ${at(start)} "before"`, `vector (0, 0) ${at(to(start))} "after"`] : []),
      ];
  const alt = isSquare ? 'What the matrix makes of the unit square, and its grid.' : 'A small flag, dashed, and what the matrix makes of it, with its grid.';
  return [`alt: ${alt}`, 'size: equal', `x: ${range(0)}`, `y: ${range(1)}`, `lattice ${at(u)} ${at(v)}`, ...along, ...drawn].join('\n');
}

/** The lines of a graph for `text`, or null when there is nothing to draw. */
export function graphOf(text) {
  try {
    let t = withFunctions(text)?.t ?? parse(text, NAMES, { lists: LISTS });
    if (hasMarks(t)) return slopesOf(t);
    if (t[0] === 'call' && OF_LISTS.has(t[1])) return listOf(t);
    if (t[0] === 'call' && OF_PAIRS.has(t[1])) return drawable(pairsOf(t));
    if (t[0] === 'call' && OF_ARROWS.has(t[1])) return drawable(arrowsOf(t));
    if (t[0] === 'call' && OF_MACHINES.has(t[1])) return drawable(machineOf(t));
    if (t[0] === 'call' && OF_CHANCE.has(t[1])) return chanceOf(t);
    if (t[0] === 'call' && (t[1] === 'expcdf' || Object.hasOwn(OF_SPREADS, t[1]))) return drawable(spreadOf(t));
    if (t[0] === 'call' && DRAWN.has(t[1])) [, , t] = t;
    if (t[0] !== 'rel' ? t[0] === 'and' || t[0] === 'or' : t[1] !== '=') return inequalityOf(t);
    let sides = [t];
    if (t[0] === 'rel') sides = t[2][0] === 'sym' && t[2][1] === 'y' ? [t[3]] : [t[2], t[3]];
    const found = sides.map((side) => fromTree(side));
    const names = [...new Set(found.flatMap(letters))];
    if (names.length !== 1) return null;
    const drawn = found.map((e) => subs(e, { [names[0]]: sym('x') }));
    const range = heights(drawn.map(compileReal));
    if (!range) return null;
    const words = drawn.map((e) => `y = ${e}`);
    return [
      `alt: The graph of ${words.join(' and ')}, for x from -${REACH} to ${REACH}.`,
      `x: -${REACH}..${REACH}`,
      `y: ${range[0]}..${range[1]}`,
      ...words,
    ].join('\n');
  } catch (err) {
    onlyThese(err, MathError);
    return null;
  }
}

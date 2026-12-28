/** The graph that goes with a line typed on the math page, as text for graph.js. */
import { MathError } from '../errors.js';
import { hasMarks, pictured } from './diffeq.js';
import { compileReal, evalf, fromTree, has, letters, subs, sym } from './expr.js';
import { onlyThese } from './algebra.js';
import { sumsOf } from './chance.js';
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
/** Tools about chance with a picture of their own. */
const OF_CHANCE = new Set(['dice', 'expected', 'expvar', 'expsd', 'tries']);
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

/** The lines of a graph for `text`, or null when there is nothing to draw. */
export function graphOf(text) {
  try {
    let t = withFunctions(text)?.t ?? parse(text, NAMES, { lists: LISTS });
    if (hasMarks(t)) return slopesOf(t);
    if (t[0] === 'call' && OF_LISTS.has(t[1])) return listOf(t);
    if (t[0] === 'call' && OF_CHANCE.has(t[1])) return chanceOf(t);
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

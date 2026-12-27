/** The graph that goes with a line typed on the math page, as text for graph.js. */
import { MathError } from '../errors.js';
import { hasMarks, pictured } from './diffeq.js';
import { compileReal, evalf, fromTree, has, letters, subs, sym } from './expr.js';
import { onlyThese } from './algebra.js';
import { NAMES, solutionsOf, withFunctions } from './tools.js';
import { parse } from './syntax.js';

/** Tools whose first value is worth a graph. */
const DRAWN = new Set(
  'simplify expand factor together solve nsolve square inverse domain parity rate table diff integrate nint limit taylor extremes climbs bends sketch meanvalue linearize newton tangent subs ode'.split(
    ' ',
  ),
);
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

/** The lines of a graph for `text`, or null when there is nothing to draw. */
export function graphOf(text) {
  try {
    let t = withFunctions(text)?.t ?? parse(text, NAMES);
    if (hasMarks(t)) return slopesOf(t);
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

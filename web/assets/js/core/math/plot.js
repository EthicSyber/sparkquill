/** The graph that goes with a line typed on the math page, as text for graph.js. */
import { MathError } from '../errors.js';
import { compileReal, fromTree, letters, subs, sym } from './expr.js';
import { onlyThese } from './algebra.js';
import { NAMES } from './tools.js';
import { parse } from './syntax.js';

/** Tools whose first value is worth a graph. */
const DRAWN = new Set(
  'simplify expand factor together solve nsolve square inverse table diff integrate nint limit taylor extremes tangent subs ode'.split(' '),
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

/** The lines of a graph for `text`, or null when there is nothing to draw. */
export function graphOf(text) {
  try {
    let t = parse(text, NAMES);
    if (t[0] === 'call' && DRAWN.has(t[1])) [, , t] = t;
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

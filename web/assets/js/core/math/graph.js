/**
 * Graphs and shapes, written as a few lines of text. Mirrors
 * src/sparkquill/mathkit/graph.py, where the lines are described. This file only
 * reads them; ui/graph.js draws.
 */
import { GraphError, MathError, MathSyntaxError } from '../errors.js';
import { onlyThese } from './algebra.js';
import { Expr, HALF, PI, add, div, evalf, fn, fromTree, letters, mul, neg, num, power, sub, sym } from './expr.js';
import { FALSE, namesIn, truth } from './logic.js';
import { Q } from './rational.js';
import { parse } from './syntax.js';

const MAX_GRAPH = 3000;
const MAX_LINES = 40;
const MAX_SLIDERS = 6;
const HELPERS = new Set(['dist', 'angle', 'area']);
/** What can be measured of a list of numbers. */
const MEASURES = new Set(['mean', 'median', 'pstdev']);
const NAMES = new Set([...HELPERS, ...MEASURES]);
const CIRCLES = ['A', 'B', 'C'];
/** What a drawing of 2 or 3 sets shows. */
const frameOf = (count) => (count === 2 ? { x: [-3.4, 3.4], y: [-2.1, 2.1] } : { x: [-3.4, 3.4], y: [-3, 2.8] });
const MAX_LEVELS = 20;
const WALLS = /^(.+?) +for +([a-z]) +in +(.+?)\.\.(.+?), *([a-z]) +in +(.+?)\.\.(.+)$/s;
/** What a drawing in space can have. */
// prettier-ignore
const IN_SPACE = ['slider', 'point', 'segment', 'line', 'ray', 'vector', 'polygon', 'curve', 'text', 'show', 'surface', 'axes', 'dashed', 'hollow'];
const LISTS = ['dots', 'boxplot', 'histogram', 'bars'];
const MAX_VALUES = 200;
const MAX_BARS = 20;
const NAME = /^[A-Z][0-9]?$/;
const SLIDER = /^([a-z]) *= *(.+?) *\((.+?)\.\.(.+?)(?: +step +(.+?))?\)$/s;
const NAMED = /^([A-Z][0-9]?) *= *(\(.*\))$/s;
const LABEL = /^(.*?) *"([^"]*)"$/s;
const FOR = /^(.*?) +for +(?:([a-z]) +in +)?(.+?)\.\.(.+)$/s;
const POLAR = /^r *= *(.+)$/s;
const MARK = /^x *(<=|>=|=|<|>) *(.+)$/s;
const BETWEEN = /^(.+?) *(<=|<) *x *(<=|<) *(.+)$/s;
const KEYS = ['alt', 'title', 'x', 'y', 'xstep', 'ystep', 'size', 'grid', 'view', 'number line'];
const SHAPES = { segment: [2, 2], line: [2, 2], vector: [2, 2], polygon: [3, 12], angle: [3, 3], ray: [2, 2], equal: [2, 2], parallel: [2, 2] };
/** These can start with how many strokes the mark has. */
const MARKS = new Set(['angle', 'equal', 'parallel']);
/** What `dashed` can stand in front of. */
const TRIES = /^(.+?) +for +(.+?) +from +(.+)$/s;
const MAX_TRIES = 5000;
const PART = /^(.+?) +from +(.+?) +to +(.+)$/s;
const MAX_HITS = 200;
/** Distributions: how many numbers they need, and what to say without them. */
const SPREADS = {
  binomial: [2, 'binomial needs the number of tries and the chance: binomial 10, 1/2.'],
  geometric: [1, 'geometric needs the chance of a hit: geometric 1/6.'],
  poisson: [1, 'poisson needs the mean: poisson 3.'],
  bell: [2, 'bell needs the mean and the standard deviation: bell 100, 15.'],
  student: [1, 'student needs the degrees of freedom: student 9.'],
  chisquare: [1, 'chisquare needs the degrees of freedom: chisquare 3.'],
};
const MAX_FREEDOM = 1000;
/** Many samples: how many numbers they need, how many samples there can be, and what to say without them. */
const SAMPLES = {
  means: [2, 2000, 'means needs the true mean, the standard error, how many samples, and a number for the luck: means 170, 2 for 200 from 1.'],
  nets: [
    3,
    100,
    'nets needs the true mean, the standard error, how many errors to go to each side, how many samples, and a number for the luck: nets 170, 2, 1.96 for 20 from 1.',
  ],
};
/** Pairs of numbers as points, and how many they need. */
const CLOUDS = { scatter: 1, fit: 2, gaps: 1 };
const MAX_POINTS = 60;
const DASHED = ['segment', 'line', 'ray', 'curve', 'r', 'follow', 'flag'];

const len = (s) => [...s].length;
const strip = (s) => s.replace(/^ +| +$/g, '');
const wrong = (message) => new MathSyntaxError(message);

/** `text` at the first `mark`: what is before it, whether it is there, and what is after it. */
function partition(text, mark) {
  const at = text.indexOf(mark);
  return at < 0 ? [text, false, ''] : [text.slice(0, at), true, text.slice(at + mark.length)];
}

class Reader {
  constructor() {
    this.points = [];
    this.sliders = [];
    this.view = null; // the two angles and the height factor of a drawing in space
  }

  expr(text, more = []) {
    const e = fromTree(this.plain(parse(text, NAMES, { lists: MEASURES })));
    const known = new Set([...more, ...this.sliders.map((s) => s.name), ...(this.view ? [] : this.points).flatMap((p) => [`${p}_x`, `${p}_y`])]);
    for (const name of letters(e)) if (!known.has(name)) throw wrong(`"${name}" is not known here.`);
    return e;
  }

  plain(t) {
    if (t[0] === 'call' && MEASURES.has(t[1])) return ['value', ofList(t[1], t.slice(2).map((a) => fromTree(this.plain(a))))]; // prettier-ignore
    if (t[0] !== 'call' || !HELPERS.has(t[1])) return t.map((x) => (Array.isArray(x) ? this.plain(x) : x));
    if (this.view) throw wrong(`${t[1]} doesn't work in a drawing in space.`);
    const ps = t.slice(2).map((a) => {
      if (a[0] !== 'sym' || !this.points.includes(a[1])) throw wrong(`${t[1]} needs the names of points.`);
      return [sym(`${a[1]}_x`), sym(`${a[1]}_y`)];
    });
    return ['value', measure(t[1], ps)];
  }

  values(text, most = MAX_VALUES) {
    const out = splitTop(text).map((p) => this.expr(p));
    if (out.length > most) throw wrong(`At most ${most} numbers fit here.`);
    return out;
  }

  number(text) {
    const e = fromTree(parse(text));
    if (letters(e).length) throw wrong('This needs a plain number.');
    const v = evalf(e);
    if (!(Math.abs(v) <= 1e6)) throw wrong('Numbers in a graph go up to 1000000.');
    return v;
  }

  span(text) {
    const [a, dots, b] = partition(text, '..');
    if (!dots) throw wrong('A range is written like -5..5.');
    const out = [this.number(a), this.number(b)];
    if (out[0] >= out[1]) throw wrong('The first number of a range must be the smaller one.');
    return out;
  }

  /** A name or `(a, b)`. */
  point(raw) {
    const text = strip(raw);
    if (NAME.test(text)) {
      if (!this.points.includes(text)) throw wrong(`There is no point called "${text}" above this line.`);
      return [sym(`${text}_x`), sym(`${text}_y`)];
    }
    if (text.startsWith('(') && text.endsWith(')')) {
      const parts = splitTop(text.slice(1, -1));
      if (parts.length === (this.view ? 3 : 2)) return this.seen(parts.map((p) => this.expr(p)));
    }
    if (this.view) throw wrong('A point in space is a name such as A, or three numbers such as (1, 2, 3).');
    throw wrong('A point is a name such as A, or two numbers such as (1, 2).');
  }

  /** Where a place is on the page: in space, this depends on where you look from. */
  seen(place) {
    if (!this.view) return place;
    const [x, y, z] = place;
    const [a, b] = this.view.slice(0, 2).map((v) => mul(v, PI, num(new Q(1n, 180n))));
    const near = add(mul(x, fn('cos', a)), mul(y, fn('sin', a)));
    return [sub(mul(y, fn('cos', a)), mul(x, fn('sin', a))), sub(mul(z, this.view[2], fn('cos', b)), mul(near, fn('sin', b)))];
  }
}

function viewOf(r, text) {
  const parts = splitTop(text);
  if (parts.length !== 2 && parts.length !== 3) {
    throw wrong('A view needs two angles in degrees, to the side and above: view: 30, 25. A third number stretches the heights.');
  }
  if (r.view || r.points.length) throw wrong('There can be only one view, and it comes before the points.');
  const out = parts.map((p) => r.expr(p));
  return out.length === 3 ? out : [...out, num(1)];
}

function measure(name, ps) {
  const gap = (p, q) => [sub(q[0], p[0]), sub(q[1], p[1])];
  const size = ([x, y]) => power(add(mul(x, x), mul(y, y)), HALF);
  if (ps.length !== (name === 'dist' ? 2 : 3) && !(name === 'area' && ps.length >= 3 && ps.length <= 12)) {
    throw wrong(`${name} needs ${name === 'dist' ? '2 points' : '3 points'}.`);
  }
  if (name === 'dist') return size(gap(...ps));
  if (name === 'area') {
    const turns = ps.map((p, i) => {
      const q = ps[(i + 1) % ps.length];
      return sub(mul(p[0], q[1]), mul(q[0], p[1]));
    });
    return fn('abs', mul(HALF, add(...turns)));
  }
  const [u, v] = [gap(ps[1], ps[0]), gap(ps[1], ps[2])];
  const cos = div(add(mul(u[0], v[0]), mul(u[1], v[1])), mul(size(u), size(v)));
  return mul(num(180), power(PI, num(-1)), fn('acos', cos));
}

function ofList(name, vs) {
  if (!vs.length) throw wrong(`${name} needs a list of numbers.`);
  if (name === 'median') return median(vs);
  const m = div(add(...vs), num(vs.length));
  return name === 'mean' ? m : power(div(add(...vs.map((v) => power(sub(v, m), num(2)))), num(vs.length)), HALF);
}

/** The middle of a list in which one value can move: it goes along with it, but only from one neighbor to the other. */
function median(vs) {
  const moving = vs.filter((v) => letters(v).length);
  const still = vs.filter((v) => !letters(v).length).sort((a, b) => evalf(a) - evalf(b));
  if (moving.length > 1) throw wrong('In a median, only one of the values can move.');
  const half = Math.floor(still.length / 2);
  if (!moving.length) return still.length % 2 ? still[half] : div(add(still[half - 1], still[half]), num(2));
  const [v] = moving;
  if (!still.length) return v;
  const held = (low, high) => mul(HALF, add(fn('abs', sub(v, low)), neg(fn('abs', sub(v, high))), low, high));
  if (still.length % 2 === 0) return held(still[half - 1], still[half]);
  if (still.length === 1) return div(add(v, still[0]), num(2));
  return mul(HALF, add(still[half], held(still[half - 1], still[half + 1])));
}

/** `text` at the commas that are outside every bracket. */
export function splitTop(text) {
  const out = [];
  let cur = '';
  let depth = 0;
  for (const ch of text) {
    if (ch === '(' || ch === '[') depth += 1;
    if (ch === ')' || ch === ']') depth -= 1;
    if (ch === ',' && depth === 0) {
      out.push(cur);
      cur = '';
    } else cur += ch;
  }
  return [...out, cur];
}

/** `A (1, 2) B` as three pieces. */
function operands(text) {
  const out = [];
  let cur = '';
  let depth = 0;
  for (const ch of text) {
    if (ch === ' ' && depth === 0) {
      if (cur) out.push(cur);
      cur = '';
      continue;
    }
    if (ch === '(') depth += 1;
    if (ch === ')') depth -= 1;
    cur += ch;
  }
  return cur ? [...out, cur] : out;
}

function slider(r, rest) {
  const m = SLIDER.exec(rest);
  if (!m || 'xytei'.includes(m[1])) {
    throw wrong("A slider is written like: slider m = 1 (-3..3 step 0.5), with one small letter that isn't x, y, t, e or i.");
  }
  if (r.sliders.length >= MAX_SLIDERS) throw wrong(`At most ${MAX_SLIDERS} sliders fit in one graph.`);
  if (r.sliders.some((s) => s.name === m[1])) throw wrong(`There are two sliders called "${m[1]}".`);
  const [low, high] = r.span(`${m[3]}..${m[4]}`);
  const step = m[5] ? r.number(m[5]) : (high - low) / 100;
  const value = r.number(m[2]);
  if (value < low || value > high || step <= 0 || (high - low) / step > 10000) {
    throw wrong('A slider starts inside its range, and its step is above zero.');
  }
  r.sliders.push({ name: m[1], value, min: low, max: high, step });
  return { kind: 'slider', name: m[1] };
}

function pointLine(r, word, rest, label) {
  let step = null;
  const cut = rest.lastIndexOf(' step ');
  if (word === 'drag' && cut >= 0) {
    step = r.number(rest.slice(cut + 6));
    rest = rest.slice(0, cut);
    if (step <= 0) throw wrong('A step must be above zero.');
  }
  const m = NAMED.exec(strip(rest));
  if (word === 'drag' && !m) throw wrong('A point to drag needs a name: drag A = (1, 2).');
  const at = r.point(m ? m[2] : rest);
  const name = m ? m[1] : '';
  if (name) {
    if (r.points.includes(name)) throw wrong(`There are two points called "${name}".`);
    r.points.push(name);
  }
  if (word === 'drag' && at.some((c) => letters(c).length)) throw wrong('A point to drag starts at plain numbers.');
  return { kind: word, name, at, label, ...(step ? { step } : {}) };
}

/** A line that starts with a formula, or with `curve` or `area`. */
function formula(r, word, whole, label) {
  const m = FOR.exec(whole);
  const line = m ? m[1] : whole;
  const letter = m?.[2] || 'x';
  const span = m ? [r.expr(m[3]), r.expr(m[4])] : null;
  if (word === 'curve') {
    const rest = strip(line.slice(5));
    const parts = rest.startsWith('(') ? splitTop(rest.slice(1, -1)) : [];
    if (parts.length !== (r.view ? 3 : 2) || !span || !'tx'.includes(letter)) {
      throw wrong(`A curve is written like: curve (cos(t), sin(t)${r.view ? ', t' : ''}) for t in 0..2pi.`);
    }
    return { kind: 'curve', letter, at: r.seen(parts.map((p) => r.expr(p, [letter]))), span, label };
  }
  const around = POLAR.exec(line);
  if (around) {
    if (!'tx'.includes(letter)) throw wrong('A curve around 0 is written like: r = 1 + cos(t) for t in 0..2pi.');
    const size = r.expr(around[1], ['t']);
    const at = ['cos', 'sin'].map((name) => mul(size, fn(name, sym('t'))));
    return { kind: 'curve', letter: 't', at, span: span ?? [num(0), mul(num(2), PI)], label };
  }
  if (word === 'area') {
    if (!span) throw wrong('An area is written like: area x^2 for 0..2.');
    return { kind: 'area', value: r.expr(line.slice(5), ['x']), span, label };
  }
  const f = /^([xy]) *(<=|>=|=|<|>) *(.+)$/s.exec(line);
  if (!f) throw wrong(`"${word}" does not start any line of a graph.`);
  const value = r.expr(f[3], f[1] === 'y' ? ['x'] : []);
  if (f[2] === '=') return { kind: f[1] === 'y' ? 'function' : 'vertical', value, label, ...(span ? { span } : {}) };
  return { kind: 'shade', axis: f[1], op: f[2], value, label };
}

/** Part of a number line: each end with whether it counts, or null where the part goes on forever. */
function markPart(r, text) {
  const out = { low: null, high: null, lowIn: false, highIn: false };
  const both = BETWEEN.exec(text);
  const one = both ? null : MARK.exec(text);
  if (both) Object.assign(out, { low: r.expr(both[1]), lowIn: both[2] === '<=', highIn: both[3] === '<=', high: r.expr(both[4]) });
  else if (one) {
    const e = r.expr(one[2]);
    if (one[1][0] !== '<') Object.assign(out, { low: e, lowIn: one[1] !== '>' });
    if (one[1][0] !== '>') Object.assign(out, { high: e, highIn: one[1] !== '<' });
  } else throw wrong('A mark is written like: mark x > 2, or mark -1 <= x < 3.');
  return out;
}

/** Something drawn from a list of numbers. */
function listItem(r, word, rest, label) {
  if (word === 'dots') return { kind: 'dots', values: r.values(rest), label };
  if (word === 'boxplot') {
    const [text, at, height] = partition(rest, ' at ');
    const values = r.values(text);
    if (values.length < 2) throw wrong('A box plot needs at least two numbers.');
    return { kind: 'boxplot', values, height: at ? r.number(height) : 1, label };
  }
  if (word === 'histogram') {
    const [text, by, end] = partition(rest, ' by ');
    if (!by) throw wrong('A histogram needs a width for its groups: histogram 3, 4, 4, 9 by 2.');
    const values = r.values(text);
    const width = r.expr(end);
    const size = letters(width).length ? 1 : evalf(width);
    if (size <= 0 || (!letters(width).length && values.some((v) => !letters(v).length && Math.abs(evalf(v)) / size > 1e6))) {
      throw wrong('The width of a group must be above zero, and not too small.');
    }
    return { kind: 'histogram', values, width, label };
  }
  const values = r.values(rest, MAX_BARS);
  const names = label ? label.split(',').map(strip) : values.map(() => '');
  if (names.length !== values.length) throw wrong('Bars need one name for each number: bars 5, 3 "red, blue".');
  return { kind: 'bars', values, names, label: '' };
}

/** A distribution. With `from` and `to`, only that part is filled, and with a label, its chance stands below the graph. */
function spread(r, word, rest, label) {
  const m = PART.exec(rest);
  const of = splitTop(m ? m[1] : rest).map((p) => r.expr(p));
  const [count, words] = SPREADS[word];
  if (of.length !== count) throw wrong(words);
  const [first, last] = [of[0], of.at(-1)].map((v) => (letters(v).length ? null : evalf(v)));
  const isIn = (v, low, high) => v === null || (v >= low && v <= high);
  if (word === 'binomial' && !(isIn(first, 1, MAX_HITS) && (first === null || Number.isInteger(first)))) {
    throw wrong(`The number of tries goes from 1 to ${MAX_HITS}.`);
  }
  if ((word === 'binomial' || word === 'geometric') && !isIn(last, 0, 1)) throw wrong('A probability must be from 0 to 1.');
  if (word === 'poisson' && (last === 0 || !isIn(last, 0, MAX_HITS))) throw wrong(`The mean must be above 0, and at most ${MAX_HITS}.`);
  if (word === 'bell' && last !== null && !(last > 0)) throw wrong('A standard deviation must be above 0.');
  if ((word === 'student' || word === 'chisquare') && (last === 0 || !isIn(last, 0, MAX_FREEDOM))) {
    throw wrong(`The degrees of freedom must be above 0, and at most ${MAX_FREEDOM}.`);
  }
  return { kind: 'spread', name: word, of, part: m ? [r.expr(m[2]), r.expr(m[3])] : null, label };
}

/** Many samples of a bell curve: their means as bars, or an interval around each of them. */
function samples(r, word, rest, label) {
  const m = TRIES.exec(rest);
  const of = m ? splitTop(m[1]).map((p) => r.expr(p)) : [];
  const [numbers, most, words] = SAMPLES[word];
  if (of.length !== numbers) throw wrong(words);
  const count = r.number(m[2]);
  if (!Number.isInteger(count) || count < 5 || count > most) throw wrong(`The number of samples goes from 5 to ${most}.`);
  if (of.slice(1).some((v) => !letters(v).length && evalf(v) <= 0)) throw wrong('A standard error must be above 0.');
  return { kind: 'samples', name: word, of, count, luck: r.expr(m[3]), label };
}

/** Pairs of numbers: as dots, with the line that fits them best, or with their gaps to a line. */
function cloud(r, word, rest, label) {
  let more = {};
  if (word === 'gaps') {
    const [text, to, after] = partition(rest, ' to ');
    if (!to) throw wrong('gaps needs a line and points: gaps 2x + 1 to (1, 2) (2, 6).');
    more = { value: r.expr(text, ['x']) };
    rest = after;
  }
  const points = operands(strip(rest)).map((p) => r.point(p));
  if (points.length < CLOUDS[word] || points.length > MAX_POINTS) {
    throw wrong(`${word} needs ${CLOUDS[word]} to ${MAX_POINTS} points, with spaces between them.`);
  }
  return { kind: word, points, label, ...more };
}

/** `z = f(x, y)`, or a surface given by three functions of u and v. The second range can use the first letter. */
function surface(r, rest, label) {
  const m = WALLS.exec(rest);
  if (!m) throw wrong('A surface is written like: surface x^2 - y^2 for x in -2..2, y in -2..2.');
  const [, text, one, low, high, other, bottom, top] = m;
  const inside = text.startsWith('(') && text.endsWith(')') ? splitTop(text.slice(1, -1)) : [];
  const parts = inside.length > 1 ? inside : [text]; // a formula can be (x + y)(x - y)
  const pair = parts.length === 1 ? ['x', 'y'] : ['u', 'v'];
  if ((parts.length !== 1 && parts.length !== 3) || [one, other].sort().join('') !== pair.join('')) {
    throw wrong('A surface is one function of x and y, or three functions of u and v: surface (cos(u), sin(u), v) for u in 0..2pi, v in 0..3.');
  }
  const at = parts.map((p) => r.expr(p, pair));
  if (parts.length === 1) at.unshift(sym('x'), sym('y'));
  const [span, across] = [[low, high].map((p) => r.expr(p)), [bottom, top].map((p) => r.expr(p, [one]))];
  return { kind: 'surface', letters: [one, other], at, span, across, label };
}

function axes(r, rest) {
  const size = splitTop(rest).map((p) => r.expr(p));
  if (size.length !== 1 && size.length !== 3) throw wrong('axes needs one length, or three of them: axes 3, 3, 5.');
  const points = [0, 1, 2].map((k) => r.seen([0, 1, 2].map((i) => (i === k ? (size[k] ?? size[0]) : num(0)))));
  return { kind: 'axes', points, label: '' };
}

function item(r, line) {
  let label = '';
  const named = LABEL.exec(line);
  if (named && !line.startsWith('show ')) {
    [, line, label] = named;
    if (len(label) > 60) throw wrong('A label can have at most 60 characters.');
  }
  const [word, , after] = partition(line, ' ');
  const rest = strip(after);
  if (word === 'dashed') {
    if (!DASHED.includes(partition(rest, ' ')[0])) throw wrong('Only a segment, a line, a ray, a curve or a flag can be dashed.');
    return { ...item(r, rest), label, dashed: true };
  }
  if (word === 'hollow') {
    if (partition(rest, ' ')[0] !== 'point') throw wrong('Only a point can be hollow.');
    return { ...item(r, rest), label, hollow: true };
  }
  if (r.view && !IN_SPACE.includes(word)) throw wrong(`"${word}" does not work in a drawing in space.`);
  if ((word === 'surface' || word === 'axes') && !r.view) throw wrong(`${word} needs a line such as view: 30, 25 above it.`);
  if (word === 'surface') return surface(r, rest, label);
  if (word === 'axes') return axes(r, rest);
  if (word === 'levels') {
    const m = /^(.+) +at +(.+)$/s.exec(rest);
    if (!m) throw wrong('Level curves need a function and its heights: levels x^2 + y^2 at 1, 4, 9.');
    return { kind: 'levels', value: r.expr(m[1], ['x', 'y']), values: r.values(m[2], MAX_LEVELS), label };
  }
  if (word === 'arrows') {
    const parts = rest.startsWith('(') && rest.endsWith(')') ? splitTop(rest.slice(1, -1)) : [];
    if (parts.length !== 2) throw wrong('Arrows need two functions of x and y: arrows (y, -x).');
    return { kind: 'arrows', at: parts.map((p) => r.expr(p, ['x', 'y'])), label };
  }
  if (word === 'slider') return slider(r, rest);
  if (word === 'point' || word === 'drag') return pointLine(r, word, rest, label);
  if (word === 'mark') return { kind: 'mark', parts: rest.split(' or ').map((p) => markPart(r, p)), label };
  if (LISTS.includes(word)) return listItem(r, word, rest, label);
  if (Object.hasOwn(SHAPES, word)) {
    const parts = operands(rest);
    const count = MARKS.has(word) && ['1', '2', '3'].includes(parts[0]) ? Number(parts.shift()) : 1;
    const points = parts.map((p) => r.point(p));
    const [low, high] = SHAPES[word];
    if (points.length < low || points.length > high) {
      throw wrong(`${word} needs ${low === high ? low : `${low} to ${high}`} points, with spaces between them.`);
    }
    return { kind: word, points, label, ...(MARKS.has(word) ? { count } : {}) };
  }
  if (word === 'circle') {
    const parts = operands(rest);
    if (parts.length < 2) throw wrong('A circle is written like: circle (0, 0) 2.');
    return { kind: 'circle', at: r.point(parts[0]), radius: r.expr(parts.slice(1).join(' ')), label };
  }
  if (word === 'slopes') return { kind: 'slopes', value: r.expr(rest, ['x', 'y']), label };
  if (Object.hasOwn(SPREADS, word)) return spread(r, word, rest, label);
  if (word === 'lattice') {
    const points = operands(strip(rest)).map((p) => r.point(p));
    if (points.length !== 2) throw wrong('lattice needs two arrows, with a space between them: lattice (2, 1) (-1, 1).');
    return { kind: word, points, label: '' };
  }
  if (word === 'flag') {
    const m = /^(.+) +at +(.+)$/s.exec(rest);
    const points = operands(strip(m ? m[1] : rest)).map((p) => r.point(p));
    if (points.length !== 2) throw wrong('flag needs the places where (1, 0) and (0, 1) go: flag (2, 1) (-1, 1).');
    return { kind: word, points, label, ...(m ? { at: r.point(m[2]) } : {}) };
  }
  if (word === 'venn') return venn(strip(rest), label);
  if (Object.hasOwn(CLOUDS, word)) return cloud(r, word, rest, label);
  if (Object.hasOwn(SAMPLES, word)) return samples(r, word, rest, label);
  if (word === 'tries') {
    const m = TRIES.exec(rest);
    if (!m) throw wrong('tries needs a chance, how many tries, and a number for the luck: tries 1/6 for 500 from 1.');
    const count = r.number(m[2]);
    if (!Number.isInteger(count) || count < 10 || count > MAX_TRIES) throw wrong(`The number of tries goes from 10 to ${MAX_TRIES}.`);
    return { kind: 'tries', chance: r.expr(m[1]), count, luck: r.expr(m[3]), label };
  }
  if (word === 'follow') {
    const m = /^(.+) +from +(.+)$/s.exec(rest);
    if (!m) throw wrong('A path along slopes is written like: follow x - y from (0, 1).');
    return { kind: 'follow', value: r.expr(m[1], ['x', 'y']), at: r.point(m[2]), label };
  }
  if (word === 'text') {
    if (!label) throw wrong('Text is written like: text (1, 2) "words".');
    return { kind: 'text', at: r.point(rest), label };
  }
  if (word === 'show') {
    const m = /^"([^"]{1,60})" *= *(.+)$/su.exec(rest);
    if (!m) throw wrong('A value to show is written like: show "Slope" = m.');
    return { kind: 'show', label: m[1], value: r.expr(m[2]) };
  }
  return formula(r, word, line, label);
}

function setting(r, out, key, value) {
  if (key === 'alt' || key === 'title') {
    if (len(value) > (key === 'alt' ? 500 : 80)) throw wrong('That is too long.');
    out[key] = value;
  } else if (key === 'number line') Object.assign(out, { x: r.span(value), y: [-1, 1], line: true });
  else if (key === 'x' || key === 'y') out[key] = r.span(value);
  else if (key === 'view') {
    r.view = viewOf(r, value);
    Object.assign(out, { bare: true, equal: true });
  } else if (key === 'size') {
    if (value !== 'equal') throw wrong('The only size is equal, for the same scale on both axes.');
    out.equal = true;
  } else if (key === 'grid') {
    if (value !== 'none' && value !== 'polar') throw wrong('The grid is none, for a drawing without axes, or polar, for circles and rays.');
    Object.assign(out, { [value === 'none' ? 'bare' : 'polar']: true, equal: true });
  } else {
    const step = r.expr(value);
    if (letters(step).length || evalf(step) <= 0) throw wrong('A step must be a number above zero.');
    out[key] = step;
    if (/^[0-9]*\.[0-9]+$/.test(value)) out.decimal = [...(out.decimal ?? []), key[0]]; // the labels are decimals, too
  }
}

/** Two or three sets as circles, and for each part whether it is filled. Part 5 = 1 + 4 is inside A and C, and part 0 is outside. */
function venn(rest, label) {
  const m = /^(.*?) *\bof +([23])$/s.exec(rest);
  const words = m ? m[1] : rest;
  if (!words && !m) throw wrong('venn needs what to fill, with the letters A, B and C: venn A and not B.');
  const t = words ? parse(words) : FALSE;
  const names = namesIn(t);
  const count = m ? Number(m[2]) : names.includes('C') ? 3 : 2;
  if (!names.every((name) => CIRCLES.slice(0, count).includes(name))) {
    throw wrong(`The sets of this drawing are ${count === 2 ? 'A and B' : 'A, B and C'}.`);
  }
  const cells = Array.from({ length: 2 ** count }, (_, k) => truth(t, Object.fromEntries(CIRCLES.map((name, i) => [name, Boolean((k >> i) & 1)]))));
  return { kind: 'venn', count, cells, label };
}

/** The graph as data. Throws a GraphError with every line that has a problem. */
export function parseGraph(text) {
  if (typeof text !== 'string' || len(text) > MAX_GRAPH) throw new GraphError(`A graph is text of at most ${MAX_GRAPH} characters.`);
  const issues = [];
  const out = { alt: '', title: '', x: [-10, 10], y: [-10, 10], equal: false, line: false, bare: false, polar: false, xstep: null, ystep: null, items: [] };
  const r = new Reader();
  let count = 0;
  for (const [n, raw] of text.replaceAll('\r\n', '\n').split('\n').entries()) {
    const line = strip(raw.replace(/[ \t]+/g, ' '));
    if (!line || line[0] === '#') continue;
    count += 1;
    if (count > MAX_LINES) {
      issues.push({ path: `line ${n + 1}`, message: `a graph has at most ${MAX_LINES} lines` });
      break;
    }
    try {
      const [key, colon, value] = partition(line, ':');
      if (colon && KEYS.includes(key)) setting(r, out, key, strip(value));
      else {
        const made = item(r, line);
        if (made.kind !== 'slider') out.items.push(made);
      }
    } catch (err) {
      onlyThese(err, MathError);
      issues.push({ path: `line ${n + 1}`, message: err.message });
    }
  }
  const counts = new Set(out.items.filter((i) => i.kind === 'venn').map((i) => i.count));
  if (counts.size === 1) Object.assign(out, { bare: true, equal: true, ...frameOf([...counts][0]) });
  if (!out.line && out.items.some((i) => i.kind === 'mark')) {
    issues.push({ path: 'graph', message: 'needs a line such as number line: -5..5 for its marks' });
  }
  if (!out.alt) issues.push({ path: 'alt', message: 'is missing: say in words what the graph shows' });
  if (!out.items.length) issues.push({ path: 'graph', message: 'has nothing to draw' });
  if (counts.size > 1) issues.push({ path: 'graph', message: 'has two sets in one venn line and three in another: write of 3 after the shorter one' });
  if (issues.length) throw new GraphError("This graph can't be drawn.", issues);
  return { ...out, ...(r.view ? { view: r.view } : {}), sliders: r.sliders, points: r.points };
}

/** Why a graph can't be drawn, or null. The same words in Python and JavaScript. */
export function graphProblem(text) {
  try {
    parseGraph(text);
    return null;
  } catch (err) {
    onlyThese(err, GraphError);
    if (!err.issues.length) return err.message;
    return err.issues
      .slice(0, 3)
      .map((i) => `${i.path}: ${i.message}`)
      .join('; ');
  }
}

/** The graph with its expressions as text, for tests. */
export function graphData(v) {
  if (v instanceof Expr) return String(v);
  if (Array.isArray(v)) return v.map(graphData);
  return v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, graphData(x)])) : v;
}

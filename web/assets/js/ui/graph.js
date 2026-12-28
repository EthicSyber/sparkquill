/**
 * Draws the graphs and shapes that core/math/graph.js reads, as SVG with no library.
 *
 * `graphView(text)` gives a figure: the drawing, a slider for each `slider` line, points
 * to drag (or to move with the arrow keys) for each `drag` line, and the values of the
 * `show` lines. Every word is set as text, so nothing from a deck becomes markup.
 */
import { MathError } from '../core/errors.js';
import { compileReal, evalf, mul, num } from '../core/math/expr.js';
import { parseGraph } from '../core/math/graph.js';
import { CURVES, caught, heights, lineThrough, sampleMeans, shareOf } from '../core/math/spread.js';
import { onlyThese } from '../core/math/algebra.js';
import { createRng } from '../core/random.js';
import { h, mount } from './dom.js';

const NS = 'http://www.w3.org/2000/svg';
const MIN_HEIGHT = 240;
const MAX_HEIGHT = 460;
/** On a number line, one step up is this many pixels. */
const LINE_UNIT = 55;
const DOT = 5.5;
/** Far outside every drawing, and still a number that browsers can draw. */
const FAR = 5000;
/** More lines than this of one grid would only be a gray patch. */
const MAX_LATTICE = 120;
const FLAG = [
  [0, 0],
  [0, 1],
  [0, 2],
  [1.5, 1.5],
];
const SERIES = 5;
/** Level curves are looked for in squares of about this many pixels. */
const NET = 6;
/** A surface is a net of so many pieces both ways, in so many shades. */
const PIECES = 26;
const SHADES = 6;
const LIGHT = [-0.36, 0.48, 0.8];
/** Two or three sets as circles of the same size: where the middles are, and where the names go. */
const CIRCLE = 1.6;
const VENN = {
  2: {
    middles: [
      [-1, 0],
      [1, 0],
    ],
    names: [
      [-2.4, 1.35],
      [2.4, 1.35],
    ],
  },
  3: {
    middles: [
      [-1, 0.75],
      [1, 0.75],
      [0, -0.95],
    ],
    names: [
      [-2.4, 2.1],
      [2.4, 2.1],
      [1.55, -2.2],
    ],
  },
};

let made = 0;

function s(tag, attrs = {}, ...inside) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined) el.setAttribute(k, String(v));
  el.append(...inside);
  return el;
}

/** The real value of a compiled expression, or NaN where it has none. */
const real = (f) => (env) => {
  try {
    return f(env);
  } catch (err) {
    onlyThese(err, MathError);
    return NaN;
  }
};

/** A number for people: at most `digits` digits after the point, no "-0". */
function pretty(v, digits = 3) {
  if (!Number.isFinite(v)) return 'undefined';
  return String(Number(v.toFixed(digits)) + 0).replace('-', '−');
}

function niceStep(rough) {
  const size = 10 ** Math.floor(Math.log10(rough));
  return [1, 2, 5, 10].find((m) => m * size >= rough * 0.999) * size;
}

/** Where the grid lines go, each with its label. A step such as pi/2 keeps its name, and 0.1 makes decimals. */
function ticks([low, high], pixels, step, isDecimal = false) {
  const out = [];
  let size = step ? evalf(step) : niceStep((high - low) / Math.max(2, pixels / 60));
  let every = 1;
  if (step) {
    if ((high - low) / size > 200) size = (high - low) / 10;
    else while (((high - low) / (size * every)) * 34 > pixels) every += 1;
  }
  for (let k = Math.ceil(low / size - 1e-9); k * size <= high + size * 1e-9; k += 1) {
    const label =
      k % every
        ? ''
        : step && !isDecimal
          ? String(mul(step, num(k)))
              .replaceAll('pi', 'π')
              .replaceAll('*', '')
          : String(Number((k * size).toPrecision(10)));
    out.push({ at: k * size, label: label.replace('-', '−') });
  }
  return out;
}

/** Everything a drawing needs, with each expression as a quick function. */
function prepare(graph) {
  const go = (v) => (Array.isArray(v) ? v.map(go) : v && typeof v === 'object' ? real(compileReal(v)) : v);
  let series = 0;
  return graph.items.map((item) => {
    const out = { ...item };
    for (const key of ['at', 'value', 'span', 'radius', 'points', 'values', 'across', 'width', 'chance', 'luck', 'of', 'part'])
      if (item[key]) out[key] = go(item[key]);
    if (item.parts) out.parts = item.parts.map((p) => ({ ...p, low: p.low && go(p.low), high: p.high && go(p.high) }));
    const isPlain = ['axes', 'slopes', 'point', 'drag', 'text', 'show', 'angle', 'equal', 'parallel'].includes(item.kind);
    // In a shape without a grid, all the lines are one color, and only areas and circles have their own.
    const isSide = graph.bare && ['segment', 'line', 'ray', 'vector', 'curve'].includes(item.kind);
    if (graph.bare && !series) series = 1;
    if (isSide) out.series = 0;
    else out.series = isPlain ? null : series++ % SERIES;
    return out;
  });
}

/** Pixels for numbers, for one size of the drawing. */
function makeScale(graph, width) {
  let { x, y } = graph;
  let height = Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, width * 0.7));
  if (graph.line) height = LINE_UNIT * (y[1] - y[0]);
  else if (graph.equal) {
    height = Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, (width * (y[1] - y[0])) / (x[1] - x[0])));
    // The same scale both ways: show more of the axis that has room to spare.
    // Circles and rays have the angles written around them.
    const [sides, ends] = graph.polar ? [76, 52] : [0, 0];
    const unit = Math.min((width - sides) / (x[1] - x[0]), (height - ends) / (y[1] - y[0]));
    const grow = ([a, b], pixels) => {
      const more = (pixels / unit - (b - a)) / 2;
      return [a - more, b + more];
    };
    x = grow(x, width);
    y = grow(y, height);
  }
  const clamp = (v) => (Number.isNaN(v) ? v : Math.max(-FAR, Math.min(FAR, v)));
  return {
    width,
    height,
    x,
    y,
    px: (v) => clamp(((v - x[0]) / (x[1] - x[0])) * width),
    py: (v) => clamp(height - ((v - y[0]) / (y[1] - y[0])) * height),
    fromX: (p) => x[0] + (p / width) * (x[1] - x[0]),
    fromY: (p) => y[1] - (p / height) * (y[1] - y[0]),
  };
}

/** Whether the curve jumps between two samples, instead of being steep there. */
function jumps(f, a, b, fa, fb) {
  const gap = Math.abs(fb - fa);
  for (let i = 0; i < 24; i += 1) {
    const m = (a + b) / 2;
    const fm = f(m);
    if (!Number.isFinite(fm)) return true;
    if (Math.abs(fm - fa) > Math.abs(fb - fm)) [b, fb] = [m, fm];
    else [a, fa] = [m, fm];
  }
  return Math.abs(fb - fa) > gap * 0.5;
}

/** The runs of points of y = f(x), split where it has no value or jumps. */
function sample(scale, f, low, high) {
  const count = Math.max(2, Math.ceil((scale.px(high) - scale.px(low)) / 1.5));
  const runs = [[]];
  let last = null;
  for (let i = 0; i <= count; i += 1) {
    const x = low + ((high - low) * i) / count;
    const y = f(x);
    if (!Number.isFinite(y)) {
      if (last) runs.push([]);
      last = null;
      continue;
    }
    if (last && Math.abs(scale.py(y) - scale.py(last[1])) > 30 && jumps(f, last[0], x, last[1], y)) runs.push([]);
    last = [x, y];
    runs.at(-1).push(last);
  }
  return runs.filter((r) => r.length);
}

const path = (scale, points) => points.map(([x, y], i) => `${i ? 'L' : 'M'}${scale.px(x).toFixed(2)},${scale.py(y).toFixed(2)}`).join('');
const allFinite = (...vs) => vs.flat().every(Number.isFinite);

/** The two far ends of the line through two points. */
function stretch(scale, [x1, y1], [x2, y2]) {
  const reach =
    (2 * (Math.abs(scale.x[1] - scale.x[0]) + Math.abs(scale.y[1] - scale.y[0]) + Math.abs(x1) + Math.abs(y1))) / (Math.hypot(x2 - x1, y2 - y1) || 1);
  const [dx, dy] = [(x2 - x1) * reach, (y2 - y1) * reach];
  return [
    [x1 - dx, y1 - dy],
    [x1 + dx, y1 + dy],
  ];
}

function arrowHead(scale, from, to) {
  const [x1, y1, x2, y2] = [scale.px(from[0]), scale.py(from[1]), scale.px(to[0]), scale.py(to[1])];
  const turn = Math.atan2(y2 - y1, x2 - x1);
  const corner = (by) => `${(x2 - 11 * Math.cos(turn + by)).toFixed(2)},${(y2 - 11 * Math.sin(turn + by)).toFixed(2)}`;
  return `M${corner(0.45)}L${x2.toFixed(2)},${y2.toFixed(2)}L${corner(-0.45)}`;
}

/** The mark of an angle: an arc, or a small square for 90 degrees. */
function angleMark(scale, [a, b, c], count, words) {
  const at = [scale.px(b[0]), scale.py(b[1])];
  const turn = (p) => Math.atan2(scale.py(p[1]) - at[1], scale.px(p[0]) - at[0]);
  const [from, to] = [turn(a), turn(c)];
  let sweep = to - from;
  if (sweep > Math.PI) sweep -= 2 * Math.PI;
  if (sweep < -Math.PI) sweep += 2 * Math.PI;
  const on = (angle, r) => `${(at[0] + r * Math.cos(angle)).toFixed(2)},${(at[1] + r * Math.sin(angle)).toFixed(2)}`;
  const middle = from + sweep / 2;
  const dot = (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1]);
  const isSquare = Math.abs(dot) < 1e-9 * (1 + Math.hypot(a[0] - b[0], a[1] - b[1]) * Math.hypot(c[0] - b[0], c[1] - b[1]));
  const arc = (r) => `M${on(from, r)}A${r},${r} 0 0 ${sweep > 0 ? 1 : 0} ${on(to, r)}`;
  const d = isSquare ? `M${on(from, 14)}L${on(middle, 14 * Math.SQRT2)}L${on(to, 14)}` : Array.from({ length: count }, (_, i) => arc(22 + 4 * i)).join('');
  // Far enough out for the words to fit between the two sides.
  const away = Math.min(72, Math.max(38, (8 + 3.2 * words.length) / Math.sin(Math.min(Math.abs(sweep), Math.PI) / 2))) + 4 * (count - 1);
  return { d, text: [at[0] + away * Math.cos(middle), at[1] + away * Math.sin(middle)] };
}

const centered = (text, x, y) => s('text', { class: 'graph__label', x: x.toFixed(1), y: (y + 4).toFixed(1), 'text-anchor': 'middle' }, text);

const cross = (u, v) => u[0] * v[1] - u[1] * v[0];

/** How far a place is from a stroke, in pixels. */
function gapTo(p, [a, b]) {
  const [u, v] = [
    [b[0] - a[0], b[1] - a[1]],
    [p[0] - a[0], p[1] - a[1]],
  ];
  const along = Math.max(0, Math.min(1, (u[0] * v[0] + u[1] * v[1]) / (u[0] ** 2 + u[1] ** 2 || 1)));
  return Math.hypot(v[0] - along * u[0], v[1] - along * u[1]);
}

class Drawing {
  constructor(graph, items, env, scale, id) {
    Object.assign(this, { graph, items, env, scale, id, view: graph.view });
    this.back = s('g', { 'clip-path': `url(#${id})` });
    this.front = s('g');
  }

  stroke(item, d, className = item.dashed ? 'graph__line graph__line--open' : 'graph__line') {
    this.back.append(s('path', { class: `${className} viz-c${item.series}`, d }));
  }

  fill(item, d) {
    this.back.append(s('path', { class: `graph__fill viz-c${item.series}`, d }));
  }

  /** Words next to a place, kept inside the drawing. */
  words(text, px, py, className = 'graph__label') {
    if (!text || !allFinite(px, py) || px < 0 || px > this.scale.width || py < 0 || py > this.scale.height) return;
    const isRight = px > this.scale.width - 10 - text.length * 8;
    this.front.append(
      s(
        'text',
        {
          class: className,
          x: (px + (isRight ? -9 : 9)).toFixed(1),
          y: Math.min(this.scale.height - 6, Math.max(14, py - 9)).toFixed(1),
          'text-anchor': isRight ? 'end' : null,
        },
        text,
      ),
    );
  }

  spot([x, y], text) {
    if (this.graph.bare) this.outside([x, y], text);
    else this.words(text, this.scale.px(x), this.scale.py(y));
  }

  /** A place in pixels. */
  pixels([x, y]) {
    return [this.scale.px(x), this.scale.py(y)];
  }

  isInside([px, py]) {
    return px >= 0 && py >= 0 && px <= this.scale.width && py <= this.scale.height;
  }

  /** The middle of all the points in the drawing, in pixels. */
  get heart() {
    const placesOf = (i) => {
      if (i.kind === 'drag') return [[this.env[`${i.name}_x`], this.env[`${i.name}_y`]]];
      return i.kind === 'point' || i.kind === 'circle' ? [this.of(i.at)] : (i.points || []).map((p) => this.of(p));
    };
    const all = this.items
      .flatMap(placesOf)
      .filter((p) => allFinite(p))
      .map((p) => this.pixels(p))
      .filter((p) => this.isInside(p));
    const middle = (axis) => all.reduce((sum, p) => sum + p[axis], 0) / (all.length || 1);
    return [middle(0), middle(1)];
  }

  /** Every straight stroke of the drawing, as two ends in pixels. */
  get straights() {
    return this.items.flatMap((item) => {
      if (!['segment', 'line', 'ray', 'vector', 'polygon'].includes(item.kind)) return [];
      const points = item.points.map((p) => this.of(p));
      if (!allFinite(...points)) return [];
      if (item.kind === 'polygon') return points.map((p, i) => [this.pixels(p), this.pixels(points[(i + 1) % points.length])]);
      const ends = item.kind === 'line' || item.kind === 'ray' ? stretch(this.scale, ...points) : points;
      return [[this.pixels(item.kind === 'ray' ? points[0] : ends[0]), this.pixels(ends[1])]];
    });
  }

  /** Whether a place next to `at` lies inside an angle that is marked there. */
  isMarked(at, to) {
    return this.items.some((item) => {
      if (item.kind !== 'angle') return false;
      const points = item.points.map((p) => this.of(p));
      if (!allFinite(...points)) return false;
      const [a, b, c] = points.map((p) => this.pixels(p));
      if (Math.hypot(b[0] - at[0], b[1] - at[1]) > 1) return false;
      const gap = (p, q) => Math.abs(Math.atan2(cross(p, q), p[0] * q[0] + p[1] * q[1]));
      const [u, v, w] = [a, c, to].map((p) => [p[0] - b[0], p[1] - b[1]]);
      return gap(u, w) + gap(w, v) < gap(u, v) + 0.01;
    });
  }

  /** The name of a point in a shape: on the outer side, and not on a line or an angle mark where that's possible. */
  outside(place, text) {
    const at = this.pixels(place);
    if (!text || !this.isInside(at)) return;
    const { heart, straights } = this;
    const out = Math.atan2(at[1] - heart[1], at[0] - heart[0]) || -Math.PI / 2;
    const half = (text.length - 1) * 4;
    let best = null;
    for (let i = 0; i < 24; i += 1) {
      const turn = ((i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI) / 12;
      const [dx, dy] = [Math.cos(out + turn), Math.sin(out + turn)];
      const spot = [at[0] + dx * (17 + half * Math.abs(dx)), at[1] + dy * 17];
      const near = Math.min(12, ...straights.map((line) => gapTo(spot, line)));
      const cost = (12 - near) * 0.5 + Math.abs(turn) + (this.isMarked(at, spot) ? 2 : 0) + (this.isInside(spot) ? 0 : 9);
      if (!best || cost < best.cost - 1e-9) best = { cost, spot };
    }
    this.front.append(centered(text, ...best.spot));
  }

  /** The size of a side, next to its middle and on the outer side of the shape. */
  beside(place, text, [dx, dy]) {
    const at = this.pixels(place);
    const size = Math.hypot(dx, dy) || 1;
    const { heart } = this;
    const isOut = (at[0] - heart[0]) * -dy + (at[1] - heart[1]) * dx >= 0;
    const [ux, uy] = [-dy, dx].map((v) => (isOut ? v : -v) / size);
    this.front.append(centered(text, at[0] + ux * (15 + (text.length - 1) * 3.4 * Math.abs(ux)), at[1] + uy * 15));
  }

  /** Short strokes across the middle of a side, or arrow heads along it: sides with the same mark belong together. */
  strokes(item, shape) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    const [a, b] = points.map(([x, y]) => [this.scale.px(x), this.scale.py(y)]);
    const size = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const [ux, uy] = [(b[0] - a[0]) / size, (b[1] - a[1]) / size];
    const place = (along, across) => {
      const [x, y] = [(a[0] + b[0]) / 2 + ux * along - uy * across, (a[1] + b[1]) / 2 + uy * along + ux * across];
      return `${x.toFixed(2)},${y.toFixed(2)}`;
    };
    const d = Array.from({ length: item.count }, (_, i) => shape(place, (i - (item.count - 1) / 2) * 6)).join('');
    this.back.append(s('path', { class: 'graph__angle', d }));
  }

  equal(item) {
    this.strokes(item, (place, at) => `M${place(at, -7)}L${place(at, 7)}`);
  }

  parallel(item) {
    this.strokes(item, (place, at) => `M${place(at - 5, -6)}L${place(at + 4, 0)}L${place(at - 5, 6)}`);
  }

  of(point) {
    return point.map((f) => f(this.env));
  }

  draw(item) {
    this[item.kind]?.(item);
  }

  graphOf(item) {
    return (x) => item.value({ ...this.env, x });
  }

  ends(item) {
    if (!item.span) return this.scale.x;
    const [a, b] = this.of(item.span);
    return allFinite(a, b) ? [Math.max(Math.min(a, b), this.scale.x[0]), Math.min(Math.max(a, b), this.scale.x[1])] : [0, 0];
  }

  function(item) {
    const { scale } = this;
    const [low, high] = this.ends(item);
    if (low >= high) return;
    const runs = sample(scale, this.graphOf(item), low, high);
    this.stroke(item, runs.map((r) => path(scale, r)).join(''));
    if (!item.label) return;
    // The label goes to the last place where the curve is well inside the drawing.
    const inside = runs.flat().filter(([x, y]) => scale.px(x) < scale.width - 30 && scale.py(y) > 20 && scale.py(y) < scale.height - 12);
    if (inside.length) this.spot(inside.at(-1), item.label);
  }

  vertical(item) {
    const x = item.value(this.env);
    if (!Number.isFinite(x)) return;
    this.stroke(item, path(this.scale, [[x, this.scale.y[0]], [x, this.scale.y[1]]])); // prettier-ignore
    this.words(item.label, this.scale.px(x), 24);
  }

  shade(item) {
    const { scale } = this;
    const isMore = item.op[0] === '>';
    const edge = item.op.length === 1 ? 'graph__line graph__line--open' : 'graph__line';
    if (item.axis === 'x') {
      const x = item.value(this.env);
      if (!Number.isFinite(x)) return;
      const [y1, y2] = scale.y;
      const far = isMore ? Math.max(x, scale.x[1]) : Math.min(x, scale.x[0]);
      this.fill(item, `${path(scale, [[x, y1], [x, y2], [far, y2], [far, y1]])}Z`); // prettier-ignore
      this.stroke(item, path(scale, [[x, y1], [x, y2]]), edge); // prettier-ignore
      this.words(item.label, scale.px(x), 24);
      return;
    }
    const f = this.graphOf(item);
    const far = isMore ? scale.y[1] : scale.y[0];
    const past = (y) => (isMore ? Math.max(y, far) : Math.min(y, far));
    const runs = sample(scale, f, ...scale.x);
    for (const run of runs) {
      const end = run.at(-1);
      const top = Math[isMore ? 'max' : 'min'](...run.map(([, y]) => past(y)));
      this.fill(item, `${path(scale, [...run, [end[0], top], [run[0][0], top]])}Z`);
    }
    this.stroke(item, runs.map((r) => path(scale, r)).join(''), edge);
    const middle = runs.flat().find(([x, y]) => scale.px(x) > scale.width * 0.1 && scale.py(y) > 20 && scale.py(y) < scale.height - 12);
    if (middle) this.spot(middle, item.label);
  }

  area(item) {
    const [low, high] = this.ends(item);
    if (low >= high) return;
    const runs = sample(this.scale, this.graphOf(item), low, high);
    for (const run of runs) {
      const d = path(this.scale, [[run[0][0], 0], ...run, [run.at(-1)[0], 0]]);
      this.fill(item, `${d}Z`);
      this.stroke(item, d);
    }
    const all = runs.flat();
    if (all.length) this.spot([(low + high) / 2, all[Math.floor(all.length / 2)][1] / 2], item.label);
  }

  curve(item) {
    const [low, high] = this.of(item.span);
    if (!allFinite(low, high)) return;
    const runs = [[]];
    for (let i = 0; i <= 600; i += 1) {
      const env = { ...this.env, [item.letter]: low + ((high - low) * i) / 600 };
      const at = item.at.map((f) => f(env));
      if (allFinite(at)) runs.at(-1).push(at);
      else if (runs.at(-1).length) runs.push([]);
    }
    this.stroke(item, runs.map((r) => path(this.scale, r)).join(''));
    if (runs[0].length) this.spot(runs[0][Math.floor(runs[0].length / 8)], item.label);
  }

  /** A slope as an angle on the page, or NaN where there is none. */
  leanAt(item, x, y) {
    const slope = item.value({ ...this.env, x, y });
    const { scale } = this;
    return Math.atan((slope * (scale.py(0) - scale.py(1))) / (scale.px(1) - scale.px(0)));
  }

  /** Short strokes all over the drawing, each along the slope at its place. */
  slopes(item) {
    const { scale } = this;
    const [across, up] = [scale.width, scale.height].map((v) => Math.max(8, Math.round(v / 30)));
    let d = '';
    for (let i = 0; i < across; i += 1) {
      for (let j = 0; j < up; j += 1) {
        const [px, py] = [((i + 0.5) * scale.width) / across, ((j + 0.5) * scale.height) / up];
        const lean = this.leanAt(item, scale.fromX(px), scale.fromY(py));
        if (Number.isNaN(lean)) continue;
        const [dx, dy] = [Math.cos(lean) * 8, Math.sin(lean) * 8];
        d += `M${(px - dx).toFixed(1)},${(py + dy).toFixed(1)}L${(px + dx).toFixed(1)},${(py - dy).toFixed(1)}`;
      }
    }
    this.back.append(s('path', { class: 'graph__slopes', d }));
  }

  /** An arrow at many places. The longest one is as long as they are apart, and the others are drawn to the same scale. */
  arrows(item) {
    const { scale } = this;
    const [across, up] = [scale.width, scale.height].map((v) => Math.max(6, Math.round(v / 40)));
    const gap = Math.min(scale.width / across, scale.height / up);
    const all = [];
    for (let i = 0; i < across; i += 1) {
      for (let j = 0; j < up; j += 1) {
        const [px, py] = [((i + 0.5) * scale.width) / across, ((j + 0.5) * scale.height) / up];
        const env = { ...this.env, x: scale.fromX(px), y: scale.fromY(py) };
        const [u, v] = item.at.map((f) => f(env));
        if (!allFinite(u, v)) continue;
        all.push([px, py, u * (scale.px(1) - scale.px(0)), v * (scale.py(1) - scale.py(0))]);
      }
    }
    // One place next to a hole doesn't make all the other arrows tiny.
    const sizes = all.map(([, , dx, dy]) => Math.hypot(dx, dy)).sort((a, b) => a - b);
    const most = Math.min(sizes.at(-1), 3 * sizes[Math.floor(sizes.length / 2)] || Infinity);
    let d = '';
    for (const [px, py, dx, dy] of all) {
      const size = Math.hypot(dx, dy);
      if (size < most * 1e-6 || !most) continue;
      const long = Math.min(1, size / most) * gap * 0.92;
      const [ux, uy] = [dx / size, dy / size];
      const [x, y] = [px + (ux * long) / 2, py + (uy * long) / 2];
      const head = Math.min(7, 3 + long * 0.15);
      const corner = (side) => `${(x - head * (ux - side * uy * 0.55)).toFixed(1)},${(y - head * (uy + side * ux * 0.55)).toFixed(1)}`;
      d += `M${(px - (ux * long) / 2).toFixed(1)},${(py - (uy * long) / 2).toFixed(1)}L${x.toFixed(1)},${y.toFixed(1)}M${corner(1)}L${x.toFixed(1)},${y.toFixed(1)}L${corner(-1)}`;
    }
    this.stroke(item, d, 'graph__arrows');
  }

  /** Level curves: where the function has each of these values. Every small square of a net is looked at by itself. */
  levels(item) {
    const { scale } = this;
    const f = (px, py) => item.value({ ...this.env, x: scale.fromX(px), y: scale.fromY(py) });
    const [across, up] = [scale.width, scale.height].map((v) => Math.ceil(v / NET));
    const [dx, dy] = [scale.width / across, scale.height / up];
    const net = Array.from({ length: across + 1 }, (_, i) => Array.from({ length: up + 1 }, (__, j) => f(i * dx, j * dy)));
    const labels = [];
    for (const value of item.values) {
      const goal = value(this.env);
      if (!Number.isFinite(goal)) continue;
      const strokes = [];
      /** Where the edge between two corners meets this height, or null if it only jumps over it. */
      const meet = ([x1, y1, a], [x2, y2, b]) => {
        let [low, high, below, above] = [0, 1, a - goal, b - goal];
        let t = below / (below - above);
        for (let n = 0; n < 3; n += 1) {
          const v = f(x1 + t * (x2 - x1), y1 + t * (y2 - y1)) - goal;
          if (!Number.isFinite(v) || Math.abs(v) > Math.max(Math.abs(a - goal), Math.abs(b - goal)) * 1.01) return null;
          if (v === 0) break;
          if (v > 0 === below > 0) [low, below] = [t, v];
          else [high, above] = [t, v];
          t = low + ((high - low) * below) / (below - above);
        }
        return [x1 + t * (x2 - x1), y1 + t * (y2 - y1)];
      };
      for (let i = 0; i < across; i += 1) {
        for (let j = 0; j < up; j += 1) {
          const corners = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([k, l]) => [k * dx, l * dy, net[k][l]]); // prettier-ignore
          if (!corners.every((c) => Number.isFinite(c[2]))) continue;
          const isUp = corners.map((c) => c[2] >= goal);
          const cuts = [0, 1, 2, 3].filter((k) => isUp[k] !== isUp[(k + 1) % 4]).map((k) => meet(corners[k], corners[(k + 1) % 4]));
          if (!cuts.length || cuts.includes(null)) continue;
          if (cuts.length === 2) strokes.push(cuts);
          // Two opposite corners are higher: the middle says which of them belong together.
          else if (f((i + 0.5) * dx, (j + 0.5) * dy) >= goal === isUp[0]) strokes.push([cuts[0], cuts[1]], [cuts[2], cuts[3]]);
          else strokes.push([cuts[3], cuts[0]], [cuts[1], cuts[2]]);
        }
      }
      if (!strokes.length) continue;
      this.stroke(item, strokes.map(([a, b]) => `M${a.map((v) => v.toFixed(1))}L${b.map((v) => v.toFixed(1))}`).join(''), 'graph__line graph__line--level');
      labels.push([item.label || pretty(goal), strokes.map(([a]) => a)]);
    }
    this.levelNames(labels);
  }

  /** The height of each level curve, written on the curve: away from the edge, and away from the others. */
  levelNames(labels) {
    const { width, height } = this.scale;
    this.written ||= [];
    for (const [text, places] of labels) {
      const half = 12 + text.length * 4;
      const inside = places.filter(([x, y]) => x > half && x < width - half && y > 14 && y < height - 12);
      const room = ([x, y]) => Math.min(90, ...this.written.map(([a, b]) => Math.hypot((x - a) / 1.4, y - b)));
      // Up and to the right, if there's room for it in several places.
      const worth = (p) => room(p) + (p[0] / width - p[1] / height) * 12;
      const best = inside.reduce((a, b) => (a && worth(a) >= worth(b) ? a : b), null);
      if (!best) continue;
      this.written.push(best);
      this.front.append(centered(text, ...best));
    }
  }

  /** The three axes of a drawing in space. */
  axes(item) {
    item.points.forEach((p, i) => {
      const end = this.of(p);
      if (!allFinite(end) || Math.hypot(...end) < 1e-9) return;
      this.stroke(item, path(this.scale, [[0, 0], end]) + arrowHead(this.scale, [0, 0], end), 'graph__axis graph__axis--space'); // prettier-ignore
      const [[a, b], [x, y]] = [this.pixels([0, 0]), this.pixels(end)];
      const size = Math.hypot(x - a, y - b) || 1;
      this.front.append(centered('xyz'[i], x + ((x - a) / size) * 12, y + ((y - b) / size) * 12));
    });
  }

  /** A surface as a net of small pieces, painted from the back to the front, so that the front ones hide the others. */
  surface(item) {
    const [side, above, tall] = this.of(this.view);
    const [low, high] = this.of(item.span);
    if (!allFinite(side, above, tall, low, high)) return;
    const [a, b] = [side, above].map((v) => (v * Math.PI) / 180);
    const [ca, sa, cb, sb] = [Math.cos(a), Math.sin(a), Math.cos(b), Math.sin(b)];
    const [one, other] = item.letters;
    /** Where a place of the net is: across the page, up the page, and how near it is. */
    const seen = (i, j) => {
      const first = low + ((high - low) * i) / PIECES;
      const env = { ...this.env, [one]: first };
      const [from, to] = item.across.map((f) => f(env));
      env[other] = from + ((to - from) * j) / PIECES;
      const [x, y, z] = item.at.map((f) => f(env));
      const flat = x * ca + y * sa;
      return [y * ca - x * sa, z * tall * cb - flat * sb, flat * cb + z * tall * sb];
    };
    const net = Array.from({ length: PIECES + 1 }, (_, i) => Array.from({ length: PIECES + 1 }, (__, j) => seen(i, j)));
    const pieces = [];
    for (let i = 0; i < PIECES; i += 1) {
      for (let j = 0; j < PIECES; j += 1) {
        const corners = [net[i][j], net[i + 1][j], net[i + 1][j + 1], net[i][j + 1]];
        if (!allFinite(...corners)) continue;
        const [u, v] = [[0, 2], [1, 3]].map(([k, l]) => corners[l].map((c, n) => c - corners[k][n])); // prettier-ignore
        const across = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
        const size = Math.hypot(...across);
        if (size < 1e-12) continue;
        // Light comes from the upper left, over the shoulder. Both sides of a surface can be seen.
        const face = across[2] < 0 ? -1 : 1;
        const light = Math.max(0, (face * (LIGHT[0] * across[0] + LIGHT[1] * across[1] + LIGHT[2] * across[2])) / size);
        pieces.push([corners.reduce((sum, c) => sum + c[2], 0), corners, Math.min(SHADES - 1, Math.floor(light * SHADES))]);
      }
    }
    pieces.sort((p, q) => p[0] - q[0]);
    const group = s('g', { class: `graph__surface viz-c${item.series}` });
    for (const [, corners, shade] of pieces) group.append(s('path', { class: `graph__piece graph__piece--${shade + 1}`, d: `${path(this.scale, corners)}Z` }));
    this.back.append(group);
    if (!item.label || !pieces.length) return;
    const top = net.flat().filter((p) => allFinite(p)).reduce((p, q) => (p[1] >= q[1] ? p : q)); // prettier-ignore
    this.spot(top, item.label);
  }

  /** The path along the slopes, both ways from its start: Runge and Kutta's method, in steps of 2 pixels. */
  follow(item) {
    const start = this.of(item.at);
    const { scale } = this;
    if (!allFinite(start)) return;
    const lean = (px, py) => this.leanAt(item, scale.fromX(px), scale.fromY(py));
    const walk = (step) => {
      let [px, py] = this.pixels(start);
      const out = [];
      let before = lean(px, py);
      for (let n = 0; n < 4000; n += 1) {
        const go = (a, by) => [px + Math.cos(a) * by, py - Math.sin(a) * by];
        const a = lean(px, py);
        const b = lean(...go(a, step / 2));
        const c = lean(...go(b, step / 2));
        const d = lean(...go(c, step));
        const turn = Math.max(a, b, c, d) - Math.min(a, b, c, d);
        // Where the slope flips from straight up to straight down, the function ends.
        if (!Number.isFinite(turn) || turn > 2 || Math.abs(a - before) > 2) break;
        before = a;
        [px, py] = go((a + 2 * b + 2 * c + d) / 6, step);
        if (px < -4 || px > scale.width + 4 || py < -40 || py > scale.height + 40) {
          out.push([px, py]);
          break;
        }
        out.push([px, py]);
      }
      return out;
    };
    const line = [...walk(-2).reverse(), this.pixels(start), ...walk(2)];
    this.stroke(item, `M${line.map((p) => p.map((v) => v.toFixed(2)).join(',')).join('L')}`);
    const inside = line.filter(([x, y]) => x < scale.width - 30 && y > 20 && y < scale.height - 12);
    if (inside.length) this.spot([scale.fromX(inside.at(-1)[0]), scale.fromY(inside.at(-1)[1])], item.label);
  }

  circle(item) {
    const [x, y] = this.of(item.at);
    const r = Math.abs(item.radius(this.env));
    if (!allFinite(x, y, r)) return;
    const { scale } = this;
    const size = { cx: scale.px(x), cy: scale.py(y), rx: Math.abs(scale.px(x + r) - scale.px(x)), ry: Math.abs(scale.py(y + r) - scale.py(y)) };
    this.back.append(s('ellipse', { class: `graph__line viz-c${item.series}`, ...size }));
    this.spot([x + r * Math.SQRT1_2, y + r * Math.SQRT1_2], item.label);
  }

  between(item, points) {
    this.stroke(item, path(this.scale, points));
    const [[x1, y1], [x2, y2]] = points;
    const middle = [(x1 + x2) / 2, (y1 + y2) / 2];
    if (!this.graph.bare) this.spot(middle, item.label);
    else if (item.label) this.beside(middle, item.label, [x2 - x1, y1 - y2]);
  }

  segment(item) {
    const points = item.points.map((p) => this.of(p));
    if (allFinite(...points)) this.between(item, points);
  }

  line(item) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    this.stroke(item, path(this.scale, stretch(this.scale, ...points)));
    this.spot(points[1], item.label);
  }

  ray(item) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    this.stroke(item, path(this.scale, [points[0], stretch(this.scale, ...points)[1]]));
    this.spot(points[1], item.label);
  }

  vector(item) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    this.between(item, points);
    this.stroke(item, arrowHead(this.scale, ...points));
  }

  /** The grid that two arrows make: a line through every place that whole numbers of them reach. */
  lattice(item) {
    const [u, v] = item.points.map((p) => this.of(p));
    if (!allFinite(u, v)) return;
    const { scale } = this;
    const area = u[0] * v[1] - u[1] * v[0];
    if (Math.abs(area) < 1e-9) {
      const along = Math.hypot(...u) > 1e-9 ? u : v;
      if (Math.hypot(...along) > 1e-9) this.stroke(item, path(scale, stretch(scale, [0, 0], along)), 'graph__lattice');
      return;
    }
    const corners = scale.x.flatMap((x) => scale.y.map((y) => [x, y]));
    // how often u and v are needed for each corner says which lines can be seen
    const lines = (step, along, needed) => {
      const [low, high] = [Math.ceil(Math.min(...needed)), Math.floor(Math.max(...needed))];
      if (high - low > MAX_LATTICE) return '';
      return Array.from({ length: high - low + 1 }, (_, k) => {
        const from = step.map((c) => c * (low + k));
        return path(scale, stretch(scale, from, [from[0] + along[0], from[1] + along[1]]));
      }).join('');
    };
    const ofU = corners.map(([x, y]) => (x * v[1] - y * v[0]) / area);
    const ofV = corners.map(([x, y]) => (u[0] * y - u[1] * x) / area);
    this.stroke(item, lines(u, v, ofU) + lines(v, u, ofV), 'graph__lattice');
  }

  /** A flag on a pole, after a matrix with these two columns has moved it. It isn't symmetric, so a mirror shows. */
  flag(item) {
    const [u, v] = item.points.map((p) => this.of(p));
    const from = item.at ? this.of(item.at) : [0, 0];
    if (!allFinite(u, v, from)) return;
    const [foot, low, top, tip] = FLAG.map(([a, b]) => [0, 1].map((i) => from[i] + a * u[i] + b * v[i]));
    if (!item.dashed) this.fill(item, `${path(this.scale, [low, top, tip])}Z`);
    this.stroke(item, path(this.scale, [foot, top, tip, low]));
    this.spot(tip, item.label);
  }

  /** Two or three sets as circles in a frame. The parts to fill are painted row by row. */
  venn(item) {
    const { scale } = this;
    const { middles, names } = VENN[item.count];
    const [left, right, top, bottom] = [
      scale.px(this.graph.x[0]) + 1,
      scale.px(this.graph.x[1]) - 1,
      scale.py(this.graph.y[1]) + 1,
      scale.py(this.graph.y[0]) - 1,
    ];
    const radius = scale.px(CIRCLE) - scale.px(0);
    const circles = middles.map((m) => this.pixels(m));
    const partAt = (x, y) => circles.reduce((sum, [a, b], i) => sum + (Math.hypot(x - a, y - b) < radius ? 2 ** i : 0), 0);
    let d = '';
    for (let y = top; y < bottom; y += 1) {
      const middle = Math.min(y + 0.5, bottom);
      const cuts = circles.flatMap(([a, b]) => {
        const half = Math.sqrt(radius ** 2 - (middle - b) ** 2);
        return Number.isNaN(half) ? [] : [a - half, a + half];
      });
      const stops = [left, ...cuts.sort((a, b) => a - b), right];
      for (let i = 1; i < stops.length; i += 1) {
        const [from, to] = [stops[i - 1], stops[i]];
        // a little higher than one row, so that no gap shows between two of them
        if (to > from && item.cells[partAt((from + to) / 2, middle)]) d += `M${from.toFixed(1)},${y.toFixed(1)}H${to.toFixed(1)}v1.2H${from.toFixed(1)}Z`;
      }
    }
    if (d) this.back.append(s('path', { class: `graph__fill graph__fill--part viz-c${item.series}`, d }));
    if (this.items.find((i) => i.kind === 'venn') !== item) return;
    this.back.append(s('rect', { class: 'graph__frame', x: left, y: top, width: right - left, height: bottom - top }));
    circles.forEach(([cx, cy], i) => {
      this.back.append(s('circle', { class: 'graph__set', cx, cy, r: radius }));
      this.front.append(centered('ABC'[i], ...this.pixels(names[i])));
    });
  }

  polygon(item) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    const d = `${path(this.scale, points)}Z`;
    this.fill(item, d);
    this.stroke(item, d);
    const middle = (i) => points.reduce((sum, p) => sum + p[i], 0) / points.length;
    if (this.graph.bare) this.front.append(centered(item.label, this.scale.px(middle(0)), this.scale.py(middle(1))));
    else this.spot([middle(0), middle(1)], item.label);
  }

  angle(item) {
    const points = item.points.map((p) => this.of(p));
    if (!allFinite(...points)) return;
    const mark = angleMark(this.scale, points, item.count, item.label);
    this.back.append(s('path', { class: 'graph__angle', d: mark.d }));
    if (item.label) this.front.append(s('text', { class: 'graph__label', x: mark.text[0], y: mark.text[1] + 4, 'text-anchor': 'middle' }, item.label));
  }

  point(item) {
    const at = this.of(item.at);
    if (!allFinite(at)) return;
    this.front.append(
      s('circle', { class: `graph__point${item.hollow ? ' graph__point--hollow' : ''}`, cx: this.scale.px(at[0]), cy: this.scale.py(at[1]), r: 4.5 }),
    );
    this.spot(at, item.label || item.name);
  }

  /** Part of a number line: a filled end counts, a hollow one doesn't, and an arrow goes on forever. */
  mark(item) {
    const middles = item.parts.map((part) => this.markPart(item, part)).filter((x) => x !== undefined);
    if (middles.length) this.spot([middles.reduce((a, b) => a + b) / middles.length, 0.25], item.label);
  }

  /** Draws one part and gives back its middle, or nothing when it is empty. */
  markPart(item, part) {
    const { scale } = this;
    const [low, high] = [part.low ? part.low(this.env) : scale.x[0], part.high ? part.high(this.env) : scale.x[1]];
    if (!allFinite(low, high) || low > high || (low === high && !(part.lowIn && part.highIn))) return undefined;
    const ends = [
      [low, 0],
      [high, 0],
    ];
    this.stroke(item, path(scale, ends), 'graph__line graph__line--mark');
    if (!part.high) this.stroke(item, arrowHead(scale, ends[0], ends[1]), 'graph__line graph__line--mark');
    if (!part.low) this.stroke(item, arrowHead(scale, ends[1], ends[0]), 'graph__line graph__line--mark');
    const dot = (x, isIn) =>
      this.front.append(s('circle', { class: `graph__end${isIn ? '' : ' graph__end--open'} viz-c${item.series}`, cx: scale.px(x), cy: scale.py(0), r: 6 }));
    if (part.low) dot(low, part.lowIn);
    if (part.high && high !== low) dot(high, part.highIn);
    return (Math.max(low, scale.x[0]) + Math.min(high, scale.x[1])) / 2;
  }

  /** The numbers of a list, in order. */
  listOf(item) {
    return item.values
      .map((f) => f(this.env))
      .filter(Number.isFinite)
      .sort((a, b) => a - b);
  }

  /** A dot for every number, stacked where numbers are the same. On a number line the dots touch, elsewhere each is one step higher. */
  dots(item) {
    const { scale, graph } = this;
    let height = 0;
    const all = this.listOf(item);
    all.forEach((v, i) => {
      height = i && Math.abs(v - all[i - 1]) < 1e-9 ? height + 1 : 1;
      const y = graph.line ? scale.py(0) - DOT * (2.3 * height - 0.6) : scale.py(height);
      this.back.append(s('circle', { class: `graph__end viz-c${item.series}`, cx: scale.px(v).toFixed(2), cy: y.toFixed(2), r: DOT }));
    });
    if (all.length) this.words(item.label, scale.px(all[0]), scale.py(graph.line ? 0.6 : 1));
  }

  /** The box holds the middle half. The lines reach the last values within 1.5 box lengths, and the rest are dots. */
  boxplot(item) {
    const { scale } = this;
    const all = this.listOf(item);
    if (all.length < 2) return;
    const middle = (vs) => (vs[Math.floor((vs.length - 1) / 2)] + vs[Math.floor(vs.length / 2)]) / 2;
    const half = Math.floor(all.length / 2);
    const [low, center, high] = [middle(all.slice(0, half)), middle(all), middle(all.slice(-half))];
    const far = 1.5 * (high - low) + 1e-9;
    const near = all.filter((v) => v >= low - far && v <= high + far);
    const y = item.height;
    const size = 13 / Math.abs(scale.py(0) - scale.py(1));
    const box = `${path(scale, [[low, y - size], [low, y + size], [high, y + size], [high, y - size]])}Z`; // prettier-ignore
    const strokes = [
      [[near[0], y], [low, y]],
      [[high, y], [near.at(-1), y]],
      [[center, y - size], [center, y + size]],
      ...[near[0], near.at(-1)].map((v) => [[v, y - size / 2], [v, y + size / 2]]),
    ]; // prettier-ignore
    this.fill(item, box);
    this.stroke(item, box + strokes.map((p) => path(scale, p)).join(''));
    for (const v of all) {
      if (v < near[0] || v > near.at(-1)) this.back.append(s('circle', { class: `graph__end viz-c${item.series}`, cx: scale.px(v), cy: scale.py(y), r: 4 }));
    }
    this.words(item.label, scale.px(near[0]) - 9, scale.py(y + size) + 3);
  }

  column(item, from, to, height) {
    const d = `${path(this.scale, [[from, 0], [from, height], [to, height], [to, 0]])}Z`; // prettier-ignore
    this.fill(item, d);
    this.stroke(item, d);
  }

  /** How many numbers fall into each group. One on a border belongs to the group above it. */
  histogram(item) {
    const count = new Map();
    const width = item.width(this.env);
    if (!(width > 1e-6)) return;
    for (const v of this.listOf(item)) {
      const k = Math.floor(v / width + 1e-9);
      count.set(k, (count.get(k) ?? 0) + 1);
    }
    for (const [k, n] of count) this.column(item, k * width, (k + 1) * width, n);
    const first = Math.min(...count.keys());
    if (count.size) this.words(item.label, this.scale.px(first * width), this.scale.py(count.get(first)));
  }

  /** A bar at 1, 2, 3 and so on, with its height on top and its name below. */
  bars(item) {
    const { scale } = this;
    item.values.forEach((f, i) => {
      const height = f(this.env);
      if (!Number.isFinite(height)) return;
      this.column(item, i + 0.65, i + 1.35, height);
      this.front.append(centered(pretty(height), scale.px(i + 1), scale.py(height) - 11));
      this.front.append(centered(item.names[i], scale.px(i + 1), scale.py(0) + 14));
    });
  }

  /** A distribution: a bar for each number that can come up, one wide, or a bell curve. Only the part from `from` to `to` is filled. */
  spread(item) {
    const { scale } = this;
    const numbers = this.of(item.of);
    const [low, high] = item.part ? this.of(item.part) : [-Infinity, Infinity];
    if (!allFinite(numbers) || Number.isNaN(low) || Number.isNaN(high)) return;
    const height = heights(item.name, numbers);
    if (CURVES.includes(item.name)) {
      const [from, to] = [Math.max(low, scale.x[0]), Math.min(high, scale.x[1])];
      if (item.part && from < to) {
        const top = sample(scale, height, from, to).flat();
        this.fill(item, `${path(scale, [[from, 0], ...top, [to, 0]])}Z`);
      }
      this.stroke(item, sample(scale, height, ...scale.x).map((run) => path(scale, run)).join('')); // prettier-ignore
      return;
    }
    const last = Math.min(Math.ceil(scale.x[1]), 1000);
    for (let k = Math.max(0, Math.floor(scale.x[0])); k <= last; k += 1) {
      const y = height(k);
      if (!(y > 0)) continue;
      const bar = path(scale, [[k - 0.5, 0], [k - 0.5, y], [k + 0.5, y], [k + 0.5, 0]]); // prettier-ignore
      if (k >= low - 1e-9 && k <= high + 1e-9) this.fill(item, `${bar}Z`);
      this.stroke(item, bar);
    }
  }

  /** The means of many samples: as bars whose area is 1 together, or each with its interval. */
  samples(item) {
    const { scale } = this;
    const [mean, error, width] = this.of(item.of);
    const luck = item.luck(this.env);
    if (!allFinite(mean, error, luck) || !(error > 0)) return;
    const means = sampleMeans(mean, error, item.count, luck);
    if (item.name === 'nets') {
      const missed = { series: (item.series + 2) % SERIES };
      for (const [i, m] of means.entries()) {
        const hit = Math.abs(m - mean) <= width * error;
        const net = path(scale, [[m - width * error, i + 1], [m + width * error, i + 1]]); // prettier-ignore
        this.stroke(hit ? item : missed, net, hit ? undefined : 'graph__line graph__line--mark');
        this.back.append(
          s('circle', { class: `graph__end viz-c${(hit ? item : missed).series}`, cx: scale.px(m).toFixed(2), cy: scale.py(i + 1).toFixed(2), r: 2.5 }),
        );
      }
      return;
    }
    const wide = error / 3;
    const counts = new Map();
    for (const m of means) {
      const k = Math.round((m - mean) / wide);
      counts.set(k, (counts.get(k) ?? 0) + 1);
    }
    for (const [k, count] of counts) {
      const [low, high, y] = [mean + (k - 0.5) * wide, mean + (k + 0.5) * wide, count / item.count / wide];
      const bar = path(scale, [[low, 0], [low, y], [high, y], [high, 0]]); // prettier-ignore
      this.fill(item, `${bar}Z`);
      this.stroke(item, bar);
    }
  }

  /** Pairs of numbers as dots. */
  scatter(item) {
    for (const at of item.points.map((p) => this.of(p))) {
      if (!allFinite(at)) continue;
      this.front.append(
        s('circle', { class: `graph__end viz-c${item.series}`, cx: this.scale.px(at[0]).toFixed(2), cy: this.scale.py(at[1]).toFixed(2), r: 3.5 }),
      );
    }
  }

  /** The line that misses these points the least. */
  fit(item) {
    const { slope, start } = lineThrough(item.points.map((p) => this.of(p)));
    if (!Number.isFinite(slope)) return;
    this.stroke(item, path(this.scale, this.scale.x.map((x) => [x, slope * x + start]))); // prettier-ignore
  }

  /** From each point straight up or down to the line. */
  gaps(item) {
    const strokes = item.points
      .map((p) => this.of(p))
      .map(([x, y]) => [
        [x, y],
        [x, item.value({ ...this.env, x })],
      ]) // prettier-ignore
      .filter((ends) => allFinite(...ends));
    this.stroke(item, strokes.map((ends) => path(this.scale, ends)).join(''));
  }

  /** The share of hits after 1, 2, 3 and more tries. The same number for the luck always gives the same line. */
  tries(item) {
    const chance = item.chance(this.env);
    const luck = createRng(Math.round(item.luck(this.env)));
    const line = [];
    let hits = 0;
    for (let n = 1; n <= item.count; n += 1) {
      if (luck() < chance) hits += 1;
      line.push([n, hits / n]);
    }
    this.stroke(item, path(this.scale, line));
    this.spot(line[Math.floor(line.length * 0.7)], item.label);
  }

  text(item) {
    const at = this.of(item.at);
    if (allFinite(at))
      this.front.append(s('text', { class: 'graph__label', x: this.scale.px(at[0]), y: this.scale.py(at[1]) + 4, 'text-anchor': 'middle' }, item.label));
  }

  /** Only the one axis, with a short stroke at every number. */
  numberLine() {
    const { scale, graph } = this;
    const y = scale.py(0);
    const out = s('g', { 'aria-hidden': 'true' }, s('path', { class: 'graph__axis', d: `M0,${y}H${scale.width}` }));
    for (const { at, label } of ticks(scale.x, scale.width, graph.xstep, graph.decimal?.includes('x'))) {
      const x = scale.px(at);
      if (x < 12 || x > scale.width - 12) continue;
      out.append(s('path', { class: 'graph__axis', d: `M${x.toFixed(2)},${y - 6}V${y + 6}` }));
      out.append(s('text', { class: 'graph__tick', x, y: y + 26, 'text-anchor': 'middle' }, label));
    }
    return out;
  }

  /** Circles around 0, and a ray for every 30 degrees. */
  polarGrid() {
    const { scale, graph } = this;
    const out = s('g', { 'aria-hidden': 'true' });
    const reach = Math.min(graph.x[1], -graph.x[0], graph.y[1], -graph.y[0]);
    const circles = ticks([0, reach], scale.px(reach) - scale.px(0), graph.xstep, graph.decimal?.includes('x'));
    if (circles.length < 2) return out;
    const [x, y] = [scale.px(0), scale.py(0)];
    const size = (at) => scale.px(at) - x;
    const end = size(circles.at(-1).at);
    for (const { at } of circles.slice(1)) out.append(s('circle', { class: 'graph__grid', fill: 'none', cx: x, cy: y, r: size(at).toFixed(2) }));
    for (let turn = 0; turn < 360; turn += 30) {
      const [cos, sin] = [Math.cos((turn * Math.PI) / 180), Math.sin((turn * Math.PI) / 180)];
      out.append(s('path', { class: turn % 90 ? 'graph__grid' : 'graph__axis', d: `M${x},${y}L${(x + end * cos).toFixed(2)},${(y - end * sin).toFixed(2)}` }));
      const anchor = Math.abs(cos) < 0.1 ? 'middle' : cos > 0 ? 'start' : 'end';
      out.append(s('text', { class: 'graph__tick', x: x + (end + 6) * cos, y: y - (end + 11) * sin + 4, 'text-anchor': anchor }, `${turn}°`));
    }
    for (const { at, label } of circles.slice(1)) {
      if (label) out.append(s('text', { class: 'graph__tick', x: x + size(at) - 4, y: y + 14, 'text-anchor': 'end' }, label));
    }
    return out;
  }

  grid() {
    if (this.graph.bare) return s('g');
    if (this.graph.line) return this.numberLine();
    if (this.graph.polar) return this.polarGrid();
    const { scale, graph } = this;
    const { width, height } = scale;
    const out = s('g', { 'aria-hidden': 'true' });
    const zeroX = scale.px(0);
    const zeroY = scale.py(0);
    const labelY = Math.min(height - 5, Math.max(13, zeroY + 14));
    const labelX = Math.min(width - 5, Math.max(28, zeroX - 5));
    const isNamed = this.items.some((i) => i.kind === 'bars'); // bars have names in place of numbers
    for (const { at, label } of isNamed ? [] : ticks(scale.x, width, graph.xstep, graph.decimal?.includes('x'))) {
      const x = scale.px(at);
      out.append(s('path', { class: at === 0 ? 'graph__axis' : 'graph__grid', d: `M${x.toFixed(2)},0V${height}` }));
      if (at !== 0 && label && x > 12 && x < width - 12) out.append(s('text', { class: 'graph__tick', x, y: labelY, 'text-anchor': 'middle' }, label));
    }
    for (const { at, label } of ticks(scale.y, height, graph.ystep, graph.decimal?.includes('y'))) {
      const y = scale.py(at);
      out.append(s('path', { class: at === 0 ? 'graph__axis' : 'graph__grid', d: `M0,${y.toFixed(2)}H${width}` }));
      if (at !== 0 && label && y > 12 && y < height - 8) out.append(s('text', { class: 'graph__tick', x: labelX, y: y + 4, 'text-anchor': 'end' }, label));
    }
    return out;
  }
}

/** The figure for a graph. Throws a GraphError when the text can't be drawn. */
export function graphView(text) {
  const graph = parseGraph(text);
  const items = prepare(graph);
  if (graph.view) graph.view = graph.view.map((v) => real(compileReal(v)));
  const id = `graph-${(made += 1)}`;
  const drags = items.filter((i) => i.kind === 'drag');
  const shows = items
    .filter(
      (i) => i.kind === 'show' || (i.kind === 'spread' && i.part && i.label) || (i.name === 'nets' && i.label) || (['fit', 'gaps'].includes(i.kind) && i.label),
    )
    .map((i) => {
      const numbers = (env, fs) => fs.map((f) => f(env));
      if (i.kind === 'spread') return { label: i.label, value: (env) => shareOf(i.name, numbers(env, i.of), numbers(env, i.part)) };
      if (i.kind === 'samples') return { label: i.label, value: (env) => caught(numbers(env, i.of), i.count, i.luck(env)) };
      if (i.kind === 'fit') return { label: i.label, value: (env) => lineThrough(i.points.map((p) => numbers(env, p))).strength };
      if (i.kind === 'gaps') {
        const square = (env, [x, y]) => (y - i.value({ ...env, x })) ** 2;
        return { label: i.label, value: (env) => i.points.reduce((sum, p) => sum + square(env, numbers(env, p)), 0) };
      }
      return i;
    });
  const start = () => ({
    sliders: Object.fromEntries(graph.sliders.map((v) => [v.name, v.value])),
    places: Object.fromEntries(drags.map((d) => [d.name, d.at.map((f) => f({}))])),
  });
  let state = start();
  let scale = makeScale(graph, 640);
  let frame = 0;

  const drawn = s('g');
  const clip = s('rect', { x: 0, y: 0 });
  const svg = s(
    'svg',
    { class: 'graph__svg', role: drags.length ? 'group' : 'img', 'aria-label': graph.alt },
    s('defs', {}, s('clipPath', { id }, clip)),
    drawn,
  );
  const board = h('div', { class: 'graph__board' }, svg);
  const values = shows.map(() => h('strong', { class: 'graph__value' }));
  const live = h('p', { class: 'visually-hidden', 'aria-live': 'polite' });

  const handles = drags.map((d) => {
    const el = s(
      'g',
      { class: 'graph__handle', tabindex: '0', role: 'button' },
      s('circle', { class: 'graph__grip', r: 20 }),
      s('circle', { class: 'graph__ring', r: 10 }),
      s('circle', { class: 'graph__dot', r: 5 }),
    );
    el.addEventListener('pointerdown', (event) => {
      if (event.button !== 0) return;
      event.preventDefault();
      el.focus({ preventScroll: true });
      el.setPointerCapture(event.pointerId);
      const move = (e) => {
        const box = svg.getBoundingClientRect();
        put(d, [scale.fromX(e.clientX - box.left), scale.fromY(e.clientY - box.top)]);
      };
      const stop = () => {
        el.removeEventListener('pointermove', move);
        say(d);
      };
      el.addEventListener('pointermove', move);
      el.addEventListener('lostpointercapture', stop, { once: true });
    });
    el.addEventListener('keydown', (event) => {
      const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
      if (!by || event.altKey || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      event.stopPropagation();
      const times = event.shiftKey ? 5 : 1;
      const [x, y] = state.places[d.name];
      put(d, [x + by[0] * times * stepOf(d, 'x'), y + by[1] * times * stepOf(d, 'y')]);
      say(d);
    });
    return el;
  });
  svg.append(...handles);

  const stepOf = (d, axis) => d.step ?? niceStep((graph[axis][1] - graph[axis][0]) / 100);
  const placeText = (d) => `(${state.places[d.name].map((v) => pretty(v)).join(', ')})`;
  const say = (d) => {
    live.textContent = `${d.name} is at ${placeText(d)}.`;
  };
  /** Move a point to the nearest place on its steps, inside the drawing. */
  function put(d, to) {
    state.places[d.name] = to.map((v, i) => {
      if (i && graph.line) return state.places[d.name][1]; // a number line has only one direction
      const axis = i ? 'y' : 'x';
      const step = stepOf(d, axis);
      const [low, high] = graph[axis];
      const k = Math.min(Math.floor(high / step + 1e-9), Math.max(Math.ceil(low / step - 1e-9), Math.round(v / step)));
      return Number((k * step).toPrecision(12)) + 0;
    });
    redraw();
  }

  /** The values of the letters: the sliders, then the points, each from the ones above it. */
  function environment() {
    const env = { ...state.sliders };
    for (const item of items) {
      if (!item.name || (item.kind !== 'point' && item.kind !== 'drag')) continue;
      const at = item.kind === 'drag' ? state.places[item.name] : item.at.map((f) => f(env));
      env[`${item.name}_x`] = at[0];
      env[`${item.name}_y`] = at[1];
    }
    return env;
  }

  function draw() {
    const env = environment();
    clip.setAttribute('width', scale.width);
    clip.setAttribute('height', scale.height);
    svg.setAttribute('viewBox', `0 0 ${scale.width} ${scale.height}`);
    const drawing = new Drawing(graph, items, env, scale, id);
    for (const item of items) drawing.draw(item);
    drags.forEach((d, i) => {
      const at = state.places[d.name];
      handles[i].setAttribute('transform', `translate(${scale.px(at[0]).toFixed(2)} ${scale.py(at[1]).toFixed(2)})`);
      handles[i].setAttribute('aria-label', `Point ${d.name} at ${placeText(d)}. Move it with the arrow keys.`);
      drawing.spot(at, d.label || d.name);
    });
    drawn.replaceChildren(drawing.grid(), drawing.back, drawing.front);
    shows.forEach((item, i) => {
      values[i].textContent = pretty(item.value(env));
    });
  }
  function redraw() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(draw);
  }

  const inputs = graph.sliders.map((v) => {
    const out = h('output', { class: 'graph__value' }, pretty(v.value));
    const input = h('input', { type: 'range', min: String(v.min), max: String(v.max), step: String(v.step), value: String(v.value) });
    const set = (value) => {
      state.sliders[v.name] = value;
      out.textContent = pretty(value);
      input.setAttribute('aria-valuetext', pretty(value));
    };
    input.addEventListener('input', () => {
      set(Number(input.value));
      redraw();
    });
    const reset = () => {
      input.value = String(v.value);
      set(v.value);
    };
    return { reset, el: h('label', { class: 'graph__slider' }, h('span', { class: 'graph__name' }, v.name), input, out) };
  });
  const isLive = Boolean(inputs.length || drags.length);
  const reset = h('button', { class: 'btn btn--ghost btn--small', type: 'button' }, 'Reset');
  reset.addEventListener('click', () => {
    state = start();
    for (const i of inputs) i.reset();
    redraw();
  });

  draw();
  new ResizeObserver(([entry]) => {
    const width = Math.round(entry.contentRect.width);
    if (!width || width === scale.width) return;
    scale = makeScale(graph, width);
    redraw();
  }).observe(board);

  return h(
    'figure',
    { class: 'graph' },
    graph.title ? h('figcaption', { class: 'graph__title' }, graph.title) : null,
    board,
    shows.length
      ? h(
          'p',
          { class: 'graph__shows', 'aria-live': 'polite' },
          shows.map((item, i) => h('span', { class: 'graph__show' }, `${item.label} = `, values[i])),
        )
      : null,
    isLive ? h('div', { class: 'graph__controls' }, inputs.map((i) => i.el), reset) : null, // prettier-ignore
    drags.length ? h('p', { class: 'graph__hint muted' }, 'Drag a ringed point, or select it with Tab and use the arrow keys.') : null,
    live,
  );
}

/** Swap the figures that `sparkquill build` wrote for drawings. */
export function drawGraphs(root) {
  for (const figure of root.querySelectorAll('figure[data-graph]')) figure.replaceWith(graphView(figure.dataset.graph));
}

/** Show a graph that may still be wrong, for people who are writing one. */
export function previewGraph(box, text) {
  if (!text.trim()) return mount(box);
  try {
    return mount(box, graphView(text));
  } catch (err) {
    onlyThese(err, MathError);
    const lines = err.issues?.length ? err.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`) : [err.message];
    return mount(box, h('p', { class: 'graph__problem' }, lines.join(' · ')));
  }
}

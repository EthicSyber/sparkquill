/**
 * Networks: dots with lines between them. Degrees, ways, trees, colors, pairs,
 * flows, and drawings without crossings. Mirrors src/sparkquill/mathkit/networks.py.
 * A function gives back [value, steps, note, table], and dots are places in the
 * list of names there.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { sortBy } from './rational.js';

const MAX_DOTS = 40;
const MAX_SEARCH = 10;

const range = (n) => Array.from({ length: n }, (_, i) => i);
const byValue = (a, b) => a - b;
const total = (values) => values.reduce((a, b) => a + b, 0);
const steps2 = (way) => way.slice(1).map((b, i) => [way[i], b]);
const inOrder = (a, b) => (a < b ? [a, b] : [b, a]);
const key = (a, b) => `${a} ${b}`;
const lineKey = (a, b) => key(...inOrder(a, b));
const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

function limited(names) {
  if (names.length > MAX_DOTS) throw new MathLimitError(`A network can have at most ${MAX_DOTS} dots here.`);
}

/** The dots by name, the lines, and who is next to whom. */
export class Net {
  constructor(names, lines) {
    limited(names);
    this.names = names;
    this.lines = lines;
    this.next = names.map(() => []);
    this.weight = new Map();
    for (const [a, b, w] of lines) {
      this.next[a].push(b);
      this.next[b].push(a);
      this.weight.set(key(a, b), w);
      this.weight.set(key(b, a), w);
    }
    for (const near of this.next) near.sort(byValue);
    this.size = names.length;
    this.dots = range(names.length);
  }

  way(dots) {
    return dots.map((d) => this.names[d]).join(' → ');
  }

  few(dots) {
    return dots.map((d) => this.names[d]).join(', ');
  }

  line(a, b) {
    return `(${this.names[a]}, ${this.names[b]})`;
  }

  far(a, b) {
    return this.weight.get(key(a, b));
  }
}

function small(net, most = MAX_SEARCH) {
  if (net.size > most) throw new MathLimitError(`This tries many cases, so it works with at most ${most} dots.`);
}

// --- dots, lines and ways ---------------------------------------------------

export function degseq(net) {
  const degrees = net.next.map((near) => near.length);
  const odd = degrees.filter((n) => n % 2).length;
  const steps = [['Count the lines at each dot.'], [`The sum is ${total(degrees)}, twice the number of lines, because each line has two ends.`]];
  const note = `${count(net.size, 'dot')}, ${count(net.lines.length, 'line')}, and ${count(odd, 'dot')} with an odd degree.`;
  const rows = net.dots.map((d) => [net.names[d], net.few(net.next[d]) || 'nothing', String(degrees[d])]);
  return [degrees.sort((a, b) => b - a), steps, note, { head: ['Dot', 'Linked to', 'Degree'], rows }];
}

export function adjmatrix(net) {
  const rows = net.dots.map((a) => net.dots.map((b) => (net.next[a].includes(b) ? 1 : 0)));
  return [rows, [], `The rows and columns stand for ${net.few(net.dots)}. A 1 means that there's a line.`];
}

export function walks(net, start, end, length) {
  if (length < 0) throw new MathDomainError('The number of steps has to be a whole number from 0 up.');
  if (length > 60) throw new MathLimitError('That is more than 60 steps.');
  let now = net.dots.map((d) => (d === start ? 1n : 0n));
  const rows = [['0', ...now.map(String)]];
  for (let k = 1; k <= length; k += 1) {
    const last = now;
    now = net.dots.map((d) => net.next[d].reduce((sum, a) => sum + last[a], 0n));
    rows.push([String(k), ...now.map(String)]);
  }
  const steps = [
    [`Before the first step, there's one way to be at ${net.names[start]}: stay there.`],
    ['In each step, the number at a dot is the sum of the last numbers at the dots next to it.'],
  ];
  const table = net.size <= 12 && length <= 20 ? { head: ['Steps', ...net.names], rows } : null;
  return [now[end], steps, "It's a number in a power of the adjacency matrix. A walk may use a line several times.", table];
}

/** Every dot you get to from the start, if one line may be missing. */
function reach(net, start, without = '') {
  const out = [start];
  for (const d of out) {
    for (const b of net.next[d]) if (!out.includes(b) && lineKey(d, b) !== without) out.push(b);
  }
  return out.sort(byValue);
}

export function components(net) {
  const out = [];
  const steps = [];
  for (const d of net.dots) {
    if (out.some((c) => c.includes(d))) continue;
    const part = reach(net, d);
    out.push(part);
    steps.push([`From ${net.names[d]}, you get to ${net.few(part.filter((x) => x !== d)) || 'nothing else'}.`]);
  }
  return [out, steps, out.length === 1 ? "It's connected." : `${out.length} parts, with no line between them.`];
}

export function bridges(net) {
  const out = net.lines.filter(([a, b]) => !reach(net, a, lineKey(a, b)).includes(b)).map(([a, b]) => [a, b]);
  const steps = [['Take away one line at a time, and look whether its two ends are still connected.']];
  return [
    out,
    steps,
    out.length ? `${count(out.length, 'line')} can't fail without cutting something off.` : 'Any single line can fail, and nothing gets cut off.',
  ];
}

/** From the start to the end, if you know for each dot where you came from. */
function back(before, end) {
  const way = [end];
  while (before.get(way[0]) !== way[0]) way.unshift(before.get(way[0]));
  return way;
}

/** Rings around the start: everything one step away, then two, and so on. */
export function hops(net, start, end = null) {
  const before = new Map([[start, start]]);
  const dist = new Map([[start, 0]]);
  const rows = [['0', net.names[start]]];
  let ring = [start];
  while (ring.length) {
    const next = [];
    for (const d of ring) {
      for (const b of net.next[d]) {
        if (before.has(b)) continue;
        before.set(b, d);
        dist.set(b, dist.get(d) + 1);
        next.push(b);
      }
    }
    ring = next;
    if (ring.length) rows.push([String(rows.length), net.few([...ring].sort(byValue))]);
  }
  const table = { head: ['Steps', 'Dots'], rows };
  const steps = [['Go out in rings: first everything next to the start, then everything new next to that.']];
  if (end === null) {
    const found = sortBy([...dist], ([d]) => [d]);
    return [found, steps, found.length === net.size ? `Everything is at most ${count(rows.length - 1, 'step')} away.` : "Some dots can't be reached.", table];
  }
  if (!before.has(end)) return [['word', 'no way'], steps, `${net.names[end]} is in another part.`, table];
  const way = back(before, end);
  steps.push(['Go back from the end, one ring at a time.']);
  return [way, steps, `${count(way.length - 1, 'step')}, and it can't be done with fewer.`, table];
}

/** The shortest way by length: always go on from the nearest dot that isn't settled. */
export function route(net, start, end) {
  const best = new Map([[start, 0]]);
  const before = new Map([[start, start]]);
  const done = new Set();
  const steps = [];
  for (;;) {
    const open = sortBy(
      [...best].filter(([d]) => !done.has(d)),
      ([d, far]) => [far, d],
    );
    if (!open.length) return [['word', 'no way'], steps, `${net.names[end]} is in another part.`];
    const [d, far] = open[0];
    done.add(d);
    if (d === end) {
      steps.push([`${net.names[d]} is the nearest open dot now, at ${far}. That's the end.`]);
      return [back(before, end), steps, `The length is ${far}.`];
    }
    const better = [];
    for (const b of net.next[d]) {
      const now = far + net.far(d, b);
      if (done.has(b) || now >= (best.get(b) ?? Infinity)) continue;
      best.set(b, now);
      before.set(b, d);
      better.push(`${net.names[b]} at ${now}`);
    }
    steps.push([`${net.names[d]} is settled at ${far}. ${better.length ? `New: ${better.join(', ')}` : 'Nothing gets shorter'}.`]);
  }
}

// --- every line, every dot --------------------------------------------------

const impossible = (steps, note = '') => [['word', 'not possible'], steps, note];

/** A way that uses every line exactly once. */
export function onestroke(net) {
  const used = net.dots.filter((d) => net.next[d].length);
  if (!used.length) throw new MathDomainError("There's no line to draw.");
  const odd = used.filter((d) => net.next[d].length % 2);
  if (reach(net, used[0]).length < used.length) return impossible([["The lines aren't all connected."]]);
  if (odd.length > 2) return impossible([[`${odd.length} dots have an odd degree: ${net.few(odd)}. Only the start and the end may be odd.`]]);
  const steps = [
    [
      odd.length
        ? `Two dots have an odd degree, ${net.names[odd[0]]} and ${net.names[odd[1]]}. So start at one, and end at the other.`
        : "Every degree is even. So start anywhere, and you'll come back.",
    ],
    ["Walk until you're stuck. Then add a round trip wherever a line is left."],
  ];
  const left = net.next.map((near) => [...near]);
  const stack = [odd.length ? odd[0] : used[0]];
  const way = [];
  while (stack.length) {
    const d = stack.at(-1);
    if (left[d].length) {
      const b = left[d].shift();
      left[b].splice(left[b].indexOf(d), 1);
      stack.push(b);
    } else way.unshift(stack.pop());
  }
  return [way, steps, `Every line is used once.${odd.length ? '' : ' It ends where it starts.'}`];
}

/** The shortest round trip through every dot. */
export function roundtrip(net) {
  small(net);
  if (net.size < 3) throw new MathDomainError('A round trip needs at least 3 dots.');
  let best = Infinity;
  let trip = [];
  const go = (way, far) => {
    if (far >= best) return;
    const last = way.at(-1);
    if (way.length === net.size) {
      if (!net.next[last].includes(way[0])) return;
      const all = far + net.far(last, way[0]);
      if (all < best) [best, trip] = [all, [...way, way[0]]];
      return;
    }
    for (const b of net.next[last]) if (!way.includes(b)) go([...way, b], far + net.far(last, b));
  };
  go([0], 0);
  const steps = [[`Start at ${net.names[0]}, and try every order. Give up on a way as soon as it's too long or stuck.`]];
  if (best < Infinity) return [trip, steps, `The length is ${best}.`];
  const lonely = net.dots.find((d) => net.next[d].length < 2);
  steps.push([lonely === undefined ? 'None of the orders works.' : `${net.names[lonely]} has fewer than two lines, so you can't get in and out.`]);
  return impossible(steps);
}

// --- trees ------------------------------------------------------------------

/** The cheapest lines that connect everything. */
export function spantree(net) {
  let group = [...net.dots];
  const out = [];
  const steps = [];
  let sum = 0;
  const weighted = net.lines.some(([, , w]) => w !== 1);
  for (const [a, b, w] of sortBy(net.lines, ([x, y, v]) => [v, x, y])) {
    if (out.length === net.size - 1) break;
    const line = `${net.line(a, b)}${weighted ? ` for ${w}` : ''}`;
    if (group[a] === group[b]) {
      steps.push([`Leave out ${line}. It would close a circle.`]);
      continue;
    }
    steps.push([`Take ${line}.`]);
    out.push([a, b]);
    sum += w;
    const [now, old] = [group[a], group[b]];
    group = group.map((g) => (g === old ? now : g));
  }
  if (out.length < net.size - 1) throw new MathDomainError("There's no tree, because the network isn't connected.");
  const note = weighted ? `The sum is ${sum}.` : `${count(out.length, 'line')} for ${count(net.size, 'dot')}.`;
  return [sortBy(out, (line) => line), steps, note];
}

const cell = (v) => (v < 0 ? ['neg', ['num', String(-v)]] : ['num', String(v)]);

/** How many trees with all the dots there are, by a determinant. */
export function treecount(net) {
  const some = range(net.size - 1);
  const rows = some.map((a) => some.map((b) => (a === b ? net.next[a].length : net.next[a].includes(b) ? -1 : 0)));
  const shown = some.length && some.length <= 6 ? ['group', '[', ']', ...rows.map((r) => ['group', '[', ']', ...r.map(cell)])] : null;
  const steps = [
    ['Make a matrix with the degrees on the diagonal, and a -1 for each line.'],
    [`Leave out the row and the column of ${net.names.at(-1)}. The determinant is the answer.`, shown],
  ];
  const m = rows.map((r) => r.map(BigInt));
  let last = 1n;
  for (const k of some) {
    if (!m[k][k]) return [0n, steps, "It isn't connected, so there's no such tree."];
    for (let i = k + 1; i < some.length; i += 1) {
      for (let j = k + 1; j < some.length; j += 1) m[i][j] = (m[i][j] * m[k][k] - m[i][k] * m[k][j]) / last;
    }
    last = m[k][k];
  }
  return [last, steps, ''];
}

// --- teams, colors and pairs ------------------------------------------------

/** A team, 0 or 1, for each dot, and an odd circle if there is one. */
function teamsOf(net) {
  const team = net.dots.map(() => -1);
  for (const start of net.dots) {
    if (team[start] >= 0) continue;
    team[start] = 0;
    const order = [start];
    const before = new Map([[start, start]]);
    for (const d of order) {
      for (const b of net.next[d]) {
        if (team[b] < 0) {
          team[b] = 1 - team[d];
          before.set(b, d);
          order.push(b);
        } else if (team[b] === team[d]) {
          const [one, two] = [back(before, d), back(before, b)];
          while (one.length > 1 && two.length > 1 && one[1] === two[1]) {
            one.shift();
            two.shift();
          }
          return [team, [...one, ...two.reverse()]];
        }
      }
    }
  }
  return [team, []];
}

export function twoteams(net) {
  const [team, circle] = teamsOf(net);
  const steps = [['Put a dot into the first team, everything next to it into the second one, and so on.']];
  if (circle.length) {
    steps.push([`This circle has an odd length, ${circle.length - 1}: ${net.way(circle)}.`]);
    return impossible(steps);
  }
  return [[0, 1].map((t) => net.dots.filter((d) => team[d] === t)), steps, 'Every line goes from one team to the other.'];
}

/** The largest group in which everybody is linked to everybody. */
function allLinked(net) {
  let best = [];
  const grow = (have, rest) => {
    if (have.length > best.length) best = have;
    rest.forEach((d, i) =>
      grow(
        [...have, d],
        rest.slice(i + 1).filter((x) => net.next[d].includes(x)),
      ),
    );
  };
  grow([], net.dots);
  return best;
}

/** The smallest number of colors, so that no line joins two dots with the same one. */
export function colors(net) {
  small(net, 12);
  const order = sortBy(net.dots, (d) => [-net.next[d].length, d]);
  const color = net.dots.map(() => 0);
  const paint = (k, most) => {
    if (k === order.length) return true;
    const d = order[k];
    for (let c = 1; c <= Math.min(most, Math.max(...color) + 1); c += 1) {
      if (net.next[d].some((b) => color[b] === c)) continue;
      color[d] = c;
      if (paint(k + 1, most)) return true;
      color[d] = 0;
    }
    return false;
  };
  let many = 1;
  while (!paint(0, many)) many += 1;
  const linked = allLinked(net);
  const steps = [
    [
      linked.length > 1
        ? `${net.few(linked)} are all linked to each other, so they need ${count(linked.length, 'color')}.`
        : "There's no line, so one color is enough.",
    ],
  ];
  if (many > linked.length) steps.push([`With ${count(many - 1, 'color')}, none of the ways to paint it works.`]);
  steps.push([`With ${count(many, 'color')}, it works.`]);
  const rows = range(many).map((c) => [String(c + 1), net.few(net.dots.filter((d) => color[d] === c + 1))]);
  return [many, steps, '', { head: ['Color', 'Dots'], rows }];
}

/** A way from one dot to a free partner, where every second line is a pair already. */
function swaps(net, mate, start) {
  const order = [start];
  const before = new Map();
  for (const d of order) {
    for (const b of net.next[d]) {
      if (before.has(b)) continue;
      before.set(b, d);
      if (mate.has(b)) {
        order.push(mate.get(b));
        continue;
      }
      const way = [d, b];
      while (way[0] !== start) way.unshift(before.get(mate.get(way[0])), mate.get(way[0]));
      return { way };
    }
  }
  return { stuck: order.sort(byValue) };
}

/** As many pairs as possible between two teams. */
export function matching(net) {
  const [team, circle] = teamsOf(net);
  if (circle.length) throw new MathDomainError(`This needs two teams, but ${net.way(circle)} is a circle with an odd length.`);
  const mate = new Map();
  const steps = [];
  let alone = [];
  const first = net.dots.filter((d) => team[d] === 0);
  for (const start of first) {
    const { way, stuck } = swaps(net, mate, start);
    if (stuck) {
      if (!alone.length) alone = stuck;
      steps.push([`${net.names[start]} stays alone.`]);
      continue;
    }
    for (let i = 0; i < way.length; i += 2) {
      mate.set(way[i], way[i + 1]);
      mate.set(way[i + 1], way[i]);
    }
    const simple = `${net.names[start]} takes ${net.names[way.at(-1)]}.`;
    steps.push([way.length === 2 ? simple : `${net.names[start]} needs a swap: ${net.way(way)}. Every second line is new.`]);
  }
  const pairs = first.filter((d) => mate.has(d)).map((d) => [d, mate.get(d)]);
  let note = `${count(pairs.length, 'pair')}.`;
  if (alone.length) {
    const near = [...new Set(alone.flatMap((d) => net.next[d]))].sort(byValue);
    note += ` More isn't possible: ${net.few(alone)} together have only ${net.few(near) || 'nobody'} to choose from.`;
  }
  return [pairs, steps, note];
}

// --- flows ------------------------------------------------------------------

/** As much as possible from the start to the end, through lines with a direction and a limit. */
export function maxflow(names, lines, start, end) {
  if (start === end) throw new MathDomainError('The start and the end have to be different.');
  limited(names);
  const room = new Map();
  const add = (a, b, w) => room.set(key(a, b), (room.get(key(a, b)) ?? 0) + w);
  for (const [a, b, w] of lines) {
    add(a, b, w);
    add(b, a, 0);
  }
  const steps = [];
  let sum = 0;
  let before;
  for (;;) {
    before = new Map([[start, start]]);
    const order = [start];
    for (const d of order) {
      for (const b of names.keys()) {
        if (before.has(b) || !(room.get(key(d, b)) > 0)) continue;
        before.set(b, d);
        order.push(b);
      }
    }
    if (!before.has(end)) break;
    const way = back(before, end);
    const least = Math.min(...steps2(way).map(([a, b]) => room.get(key(a, b))));
    for (const [a, b] of steps2(way)) {
      add(a, b, -least);
      add(b, a, least);
    }
    sum += least;
    if (steps.length < 40) steps.push([`Send ${least} along ${way.map((d) => names[d]).join(' → ')}.`]);
  }
  const line = ([a, b]) => `(${names[a]}, ${names[b]})`;
  const cut = lines.filter(([a, b]) => before.has(a) && !before.has(b)).map(line);
  const listed = cut.join(', ');
  const full = cut.length === 1 ? `The line ${listed} is full, and it lets` : `The lines ${listed} are full, and together they let`;
  steps.push([sum ? `Now every way is blocked. ${full} ${sum} through.` : `There's no way from ${names[start]} to ${names[end]}.`]);
  const rows = lines.map((l) => [line(l), String(Math.max(0, l[2] - room.get(key(l[0], l[1])))), String(l[2])]);
  return [sum, steps, '', { head: ['Line', 'Used', 'Limit'], rows }];
}

// --- the same network, and drawings -----------------------------------------

/** Who is who, if two networks differ only in their names. */
export function samenet(one, two) {
  const no = (why) => [['word', 'different'], [[why]], ''];
  if (one.size !== two.size) return no(`One has ${count(one.size, 'dot')}, the other one has ${two.size}.`);
  if (one.lines.length !== two.lines.length) return no(`One has ${count(one.lines.length, 'line')}, the other one has ${two.lines.length}.`);
  const [first, second] = [one, two].map((net) =>
    net.next
      .map((near) => near.length)
      .sort((a, b) => b - a)
      .join(', '),
  );
  if (first !== second) return no(`The degrees are different: ${first} and ${second}.`);
  small(one);
  const order = sortBy(one.dots, (d) => [-one.next[d].length, d]);
  const image = new Map();
  const match = (k) => {
    if (k === order.length) return true;
    const d = order[k];
    const taken = [...image.values()];
    for (const e of two.dots) {
      if (taken.includes(e) || two.next[e].length !== one.next[d].length) continue;
      if ([...image].some(([b, f]) => one.next[d].includes(b) !== two.next[e].includes(f))) continue;
      image.set(d, e);
      if (match(k + 1)) return true;
      image.delete(d);
    }
    return false;
  };
  if (!match(0)) return no('The dots, the lines and the degrees fit, but none of the ways to give out the names works.');
  const steps = [['Both have the same number of dots and lines, and the same degrees.'], ['With these partners, every line of one is a line of the other.']];
  return [one.dots.map((d) => [d, image.get(d)]), steps, "It's the same network with other names."];
}

/** The lines in groups: two lines belong together if a circle goes through both. */
function blocks(net) {
  const found = new Map();
  const low = new Map();
  const stack = [];
  const out = [];
  const lower = (d, v) => low.set(d, Math.min(low.get(d), v));
  const visit = (d, before) => {
    found.set(d, found.size);
    low.set(d, found.get(d));
    for (const b of net.next[d]) {
      if (b === before) continue;
      if (found.has(b)) {
        if (found.get(b) < found.get(d)) {
          stack.push([d, b]);
          lower(d, found.get(b));
        }
        continue;
      }
      const at = stack.push([d, b]) - 1;
      visit(b, d);
      lower(d, low.get(b));
      if (low.get(b) >= found.get(d)) out.push(stack.splice(at).map(([x, y]) => inOrder(x, y)));
    }
  };
  for (const d of net.dots) if (!found.has(d)) visit(d, -1);
  return out;
}

function circleIn(near) {
  const way = [Math.min(...near.keys())];
  for (;;) {
    const b = near.get(way.at(-1)).find((x) => way.length < 2 || x !== way.at(-2));
    if (way.includes(b)) return way.slice(way.indexOf(b));
    way.push(b);
  }
}

/** What isn't drawn yet, in pieces: where each one touches the drawing, and its lines by their dots. */
function piecesOf(block, near, dots, drawn) {
  const out = block.filter(([a, b]) => !drawn.has(key(a, b)) && dots.has(a) && dots.has(b)).map(([a, b]) => [[a, b], new Map([[a, [b]], [b, [a]]])]); // prettier-ignore
  const seen = new Set();
  for (const start of [...near.keys()].filter((d) => !dots.has(d)).sort(byValue)) {
    if (seen.has(start)) continue;
    seen.add(start);
    const inside = [start];
    const touch = new Set();
    for (const d of inside) {
      for (const b of near.get(d)) {
        if (dots.has(b)) touch.add(b);
        else if (!seen.has(b)) {
          seen.add(b);
          inside.push(b);
        }
      }
    }
    const links = new Map(inside.map((d) => [d, near.get(d)]));
    for (const d of touch) links.set(d, near.get(d).filter((b) => inside.includes(b))); // prettier-ignore
    out.push([[...touch], links]);
  }
  return out;
}

/** A way through a piece, from one dot of the drawing to another one. */
function through([touch, links], dots) {
  const start = Math.min(...touch);
  const before = new Map([[start, start]]);
  const order = [start];
  for (const d of order) {
    for (const b of links.get(d)) {
      if (before.has(b)) continue;
      before.set(b, d);
      if (dots.has(b)) return back(before, b);
      order.push(b);
    }
  }
  return [];
}

/**
 * Whether one block can be drawn without crossings: draw a circle, then add one
 * piece after the other, each one inside a face.
 */
function fits(given) {
  const block = sortBy(given, (line) => line);
  const near = new Map();
  const link = (a, b) => near.set(a, [...(near.get(a) ?? []), b]);
  for (const [a, b] of block) {
    link(a, b);
    link(b, a);
  }
  if (block.length < 9 || near.size < 5) return true;
  if (block.length > 3 * near.size - 6) return false;
  const circle = circleIn(near);
  const faces = [circle, [...circle]];
  const drawn = new Set(steps2([...circle, circle[0]]).map(([a, b]) => lineKey(a, b)));
  const dots = new Set(circle);
  while (drawn.size < block.length) {
    const pieces = piecesOf(block, near, dots, drawn);
    const options = pieces.map(([touch]) => faces.filter((face) => touch.every((d) => face.includes(d))));
    if (options.some((fit) => !fit.length)) return false;
    const k = Math.max(0, options.findIndex((fit) => fit.length === 1)); // prettier-ignore
    const way = through(pieces[k], dots);
    for (const [a, b] of steps2(way)) drawn.add(lineKey(a, b));
    for (const d of way) dots.add(d);
    const face = options[k][0];
    const i = face.indexOf(way[0]);
    const turned = [...face.slice(i), ...face.slice(0, i)];
    const j = turned.indexOf(way.at(-1));
    faces.splice(faces.indexOf(face), 1, [...turned.slice(0, j), ...way.slice(1).reverse()], [...way.slice(0, -1), ...turned.slice(j)]);
  }
  return true;
}

/** Whether it can be drawn so that no lines cross. */
export function planar(net) {
  const [dots, lines] = [net.size, net.lines.length];
  if (dots >= 3 && lines > 3 * dots - 6) {
    return [false, [[`With ${dots} dots, there's room for at most 3 · ${dots} - 6 = ${3 * dots - 6} lines without a crossing. Here are ${lines}.`]], ''];
  }
  if (blocks(net).every(fits)) {
    const faces = lines - dots + 1 + components(net)[0].length;
    const steps = [['Draw a circle, and then add one piece after the other, each one inside a face. It works out.']];
    return [true, steps, `The drawing has ${count(faces, 'face')}, with the one outside.`];
  }
  const most = 2 * dots - 4;
  const why =
    !teamsOf(net)[1].length && lines > most
      ? `It has two teams, so each face has at least 4 sides, and there's room for at most 2 · ${dots} - 4 = ${most} lines. Here are ${lines}.`
      : 'Draw a circle, and then add one piece after the other. At some point, a piece fits into no face.';
  return [false, [[why]], 'K5 or K3,3 is hidden in it.'];
}

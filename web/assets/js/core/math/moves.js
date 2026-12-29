/**
 * Groups at work: where moves carry things, how many patterns are really
 * different, and puzzles such as Rubik's cube. Mirrors
 * src/sparkquill/mathkit/moves.py. A move is a permutation, as the list of the
 * places where 1, 2, 3 and so on go, and a group is given by a few moves that
 * make it. A function gives back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { after, asLoops, gcd, listed, loopsOf, MAX_ROWS, s, say, upTo } from './symmetry.js';

export const MAX_POINTS = 48; // things that are moved
const MAX_GROUP = 6000; // moves that are listed one by one
const MAX_POSITIONS = 20000; // of a puzzle that is searched
const MAX_COLORS = 1000;

// --- small helpers ------------------------------------------------------------

const still = (n) => upTo(n, (i) => i + 1);
const isStill = (p) => p.every((k, i) => k === i + 1);
const together = (ns) => ns.reduce((a, b) => a * BigInt(b), 1n);
const total = (ns) => ns.reduce((a, b) => a + b, 0n);
const byNumber = (a, b) => a - b;

function back(p) {
  const out = Array(p.length);
  p.forEach((k, i) => (out[k - 1] = i + 1));
  return out;
}

/** The lengths of all loops, the long ones first. What stays is a loop of 1. */
function lengths(p) {
  const some = loopsOf(p)
    .map((c) => c.length)
    .sort((a, b) => b - a);
  const moved = some.reduce((a, b) => a + b, 0);
  return [...some, ...Array(p.length - moved).fill(1)];
}

function orbitOf(gens, start) {
  const seen = new Set([start]);
  for (const x of seen) for (const g of gens) seen.add(g[x - 1]);
  return [...seen].sort(byNumber);
}

/** Every move that some moves make. */
function everything(gens) {
  const seen = new Map([[still(gens[0].length).join(), still(gens[0].length)]]);
  for (const p of seen.values()) {
    for (const g of gens) {
      const q = after(g, p);
      const key = q.join();
      if (seen.has(key)) continue;
      if (seen.size >= MAX_GROUP) {
        throw new MathLimitError(`These moves make more than ${MAX_GROUP} moves, too many to go through one by one.`, {
          hint: 'With groupsize, you find out how many.',
        });
      }
      seen.set(key, q);
    }
  }
  return [...seen.values()];
}

/** For one thing after another: how many places it can still go to while the ones before it stay. (Schreier and Sims) */
function chain(gens) {
  const none = still(gens[0].length);
  const levels = []; // each with a thing, moves that keep the things before it, and a way to each place

  function sift(start, from) {
    let [p, i] = [start, from];
    while (i < levels.length && !isStill(p)) {
      const way = levels[i].ways.get(p[levels[i].thing - 1]);
      if (!way) return [p, i];
      p = after(way[1], p);
      i += 1;
    }
    return [p, i];
  }

  function grow(i, p) {
    if (i === levels.length) {
      const thing = none.find((k) => p[k - 1] !== k);
      levels.push({ thing, moves: [], ways: new Map([[thing, [none, none]]]) });
    }
    const { ways, moves } = levels[i];
    moves.push(p);
    const todo = [...ways.keys()].map((x) => [x, p]);
    for (const [x, g] of todo) {
      const [to, q] = [g[x - 1], after(g, ways.get(x)[0])];
      if (!ways.has(to)) {
        ways.set(to, [q, back(q)]);
        for (const m of moves) todo.push([to, m]);
        continue;
      }
      const [left, j] = sift(after(ways.get(to)[1], q), i + 1);
      if (!isStill(left)) for (let m = j; m > i; m -= 1) grow(m, left);
    }
  }

  for (const g of gens) {
    const [p, i] = sift(g, 0);
    if (!isStill(p)) for (let m = i; m >= 0; m -= 1) grow(m, p);
  }
  return levels.map((level) => [level.thing, level.ways.size]);
}

const sizeOf = (gens) => together(chain(gens).map(([, k]) => k));

function few(k) {
  if (k < 1n || k > BigInt(MAX_COLORS)) throw new MathLimitError(`From 1 to ${MAX_COLORS} colors.`);
}

const saidLengths = (ls) => ls.join(' + ');

// --- where things go ----------------------------------------------------------

export function orbits(gens) {
  const seen = new Set();
  const found = [];
  for (const i of still(gens[0].length)) {
    if (seen.has(i)) continue;
    found.push(orbitOf(gens, i));
    found.at(-1).forEach((x) => seen.add(x));
  }
  const alone = found.filter((c) => c.length === 1).map(([x]) => x);
  const never = alone.length ? ` ${listed(alone.slice(0, MAX_ROWS))} never ${alone.length === 1 ? 'moves' : 'move'}.` : '';
  return [
    found,
    [say("Start with 1 and follow every move, until nothing new comes up. Then go on with the first number that's left.")],
    found.length === 1 ? 'Everything can go everywhere.' : `There are ${found.length} orbits.${never}`,
  ];
}

export function groupSize(gens) {
  const levels = chain(gens);
  if (!levels.length) return [1n, [say('Nothing moves.')], '', null];
  const [[first, places], second] = levels;
  const steps = [say(`${first} can go to ${s(places, 'place')}.`)];
  if (second) {
    steps.push(say(`While ${first} stays, ${second[0]} can still go to ${s(second[1], 'place')}, and so on, until everything is fixed.`));
    steps.push(say('Multiply all these numbers.'));
  }
  const rows = levels.slice(0, MAX_ROWS * 2).map((row) => row.map(String));
  return [together(levels.map(([, k]) => k)), steps, '', { head: ['Thing', 'Places left for it'], rows }];
}

export function stabilizer(gens, big) {
  const point = Number(big);
  if (point < 1 || point > gens[0].length) throw new MathDomainError(`The things have the numbers from 1 to ${gens[0].length}.`);
  const orbit = orbitOf(gens, point);
  const size = sizeOf(gens);
  const left = size / BigInt(orbit.length);
  const steps = [
    say(`The group has ${size === 1n ? '1 member' : `${size} members`}.`),
    say(`${point} can go to ${s(orbit.length, 'place')}: ${listed(orbit)}`),
    say(`For each of these places, there are equally many moves. So ${size}/${orbit.length} = ${left} of them leave ${point} where it is.`),
  ];
  return [left, steps, `${orbit.length} * ${left} = ${size}`];
}

// --- solids -------------------------------------------------------------------

const FACES_AXIS = 'the middles of two faces';
const EDGES_AXIS = 'the middles of two edges';
const CORNERS_AXIS = 'two corners';
const THIRDS = '120°, 240°';
const FIFTHS = '72°, 144°, 216°, 288°';
const times = (k, n) => Array(n).fill(k);

/** The name of each solid, how many ways each face can be turned, and its turns: the axis, the angles, how many, and the loops of the faces. */
const SOLIDS = {
  4: ['tetrahedron', 3, [['a corner and a face', THIRDS, 8, [3, 1]], [EDGES_AXIS, '180°', 3, [2, 2]]]], // prettier-ignore
  6: [
    'cube',
    4,
    [
      [FACES_AXIS, '90°, 270°', 6, [4, 1, 1]],
      [FACES_AXIS, '180°', 3, [2, 2, 1, 1]],
      [CORNERS_AXIS, THIRDS, 8, [3, 3]],
      [EDGES_AXIS, '180°', 6, [2, 2, 2]],
    ],
  ],
  8: [
    'octahedron',
    3,
    [
      [CORNERS_AXIS, '90°, 270°', 6, [4, 4]],
      [CORNERS_AXIS, '180°', 3, times(2, 4)],
      [FACES_AXIS, THIRDS, 8, [3, 3, 1, 1]],
      [EDGES_AXIS, '180°', 6, times(2, 4)],
    ],
  ],
  12: [
    'dodecahedron',
    5,
    [
      [FACES_AXIS, FIFTHS, 24, [5, 5, 1, 1]],
      [CORNERS_AXIS, THIRDS, 20, times(3, 4)],
      [EDGES_AXIS, '180°', 15, times(2, 6)],
    ],
  ],
  20: [
    'icosahedron',
    3,
    [
      [CORNERS_AXIS, FIFTHS, 24, times(5, 4)],
      [FACES_AXIS, THIRDS, 20, [...times(3, 6), 1, 1]],
      [EDGES_AXIS, '180°', 15, times(2, 10)],
    ],
  ],
};

function solidWith(faces) {
  if (!(faces in SOLIDS)) throw new MathDomainError('There are only five regular solids. They have 4, 6, 8, 12 or 20 faces.');
  return SOLIDS[faces];
}

export function solid(big) {
  const faces = Number(big);
  const [name, corners, turns] = solidWith(faces);
  const rows = [['none', '0°', '1'], ...turns.map(([where, angle, many]) => [where, angle, String(many)])];
  const steps = [
    say(`This is the ${name}. Each of its ${faces} faces can lie at the bottom.`),
    say(`Then there are ${corners} ways to turn it on that face: ${faces} * ${corners}`),
  ];
  return [BigInt(faces * corners), steps, '', { head: ['Axis through', 'Turned by', 'How many'], rows }];
}

// --- patterns -----------------------------------------------------------------

function power(k, n) {
  const said = String(k ** BigInt(n));
  return said.length < 16 ? said : `${k}^${n}`;
}

/** Burnside's lemma, for kinds of moves with their number and the lengths of their loops. */
function count(kinds, colors) {
  const size = total(kinds.map(([m]) => BigInt(m)));
  const keeps = (ls) => colors ** BigInt(ls.length);
  const sum = total(kinds.map(([m, ls]) => BigInt(m) * keeps(ls)));
  const rows = kinds.slice(0, MAX_ROWS).map(([m, ls]) => [saidLengths(ls), String(m), String(keeps(ls)), String(BigInt(m) * keeps(ls))]);
  const steps = [
    say('A move keeps a pattern if each of its loops has only one color. So count the loops.'),
    say(`Add up what all ${s(Number(size), 'move')} keep: ${sum}`),
    say(`The number of different patterns is the average: ${sum}/${size} = ${sum / size}`),
  ];
  const n = kinds[0][1].reduce((a, b) => a + b, 0);
  const note = `Without the group, there are ${power(colors, n)} patterns.`;
  return [sum / size, steps, note, { head: ['Loops', 'Moves', 'Each keeps', 'Together'], rows }];
}

/** How often each kind of move is there, the ones with many loops first. */
function kindsOf(gens) {
  const found = new Map();
  for (const p of everything(gens)) {
    const ls = lengths(p);
    const key = ls.join();
    if (!found.has(key)) found.set(key, [0, ls]);
    found.get(key)[0] += 1;
  }
  const first = (a, b) => a[a.findIndex((k, i) => k !== b[i])] - b[a.findIndex((k, i) => k !== b[i])];
  return [...found.values()].sort(([, a], [, b]) => b.length - a.length || first(a, b));
}

export function patterns(gens, colors) {
  few(colors);
  return count(kindsOf(gens), colors);
}

export function paint(big, colors) {
  few(colors);
  const faces = Number(big);
  const [name, , turns] = solidWith(faces);
  const [value, steps, note, table] = count([[1, times(1, faces)], ...turns.map(([, , many, ls]) => [many, ls])], colors);
  const many = turns.reduce((n, t) => n + t[2], 1);
  return [value, [say(`The ${name} has ${many} turns.`), ...steps], note, table];
}

/** How many ways there are to give each loop a color, so that the colors cover as many things as they should. */
function cut(ls, sizes) {
  let ways = new Map([[sizes.join(), [sizes, 1n]]]);
  for (const k of ls) {
    const next = new Map();
    for (const [left, m] of ways.values()) {
      left.forEach((x, i) => {
        if (x < k) return;
        const now = left.map((y, j) => (j === i ? y - k : y));
        const key = now.join();
        next.set(key, [now, (next.get(key)?.[1] ?? 0n) + m]);
      });
    }
    ways = next;
  }
  return ways.get(sizes.map(() => 0).join())?.[1] ?? 0n;
}

export function inventory(gens, sizes) {
  const n = gens[0].length;
  if (sizes.length > 6 || n > 30) throw new MathLimitError('At most 6 colors and 30 things here.');
  if (Math.min(...sizes) < 0 || sizes.reduce((a, b) => a + b, 0) !== n) {
    throw new MathDomainError(`The numbers of the colors have to add up to ${n}, because that many things are painted.`);
  }
  const kinds = kindsOf(gens).map(([m, ls]) => [m, ls, cut(ls, sizes)]);
  const size = total(kinds.map(([m]) => BigInt(m)));
  const sum = total(kinds.map(([m, , kept]) => BigInt(m) * kept));
  const steps = [
    say(`The colors are used ${listed(sizes)} times. Each loop gets one color, so count how the loops can be shared out.`),
    say(`All ${s(Number(size), 'move')} together keep ${sum} patterns, and ${sum}/${size} = ${sum / size}.`),
  ];
  const rows = kinds.slice(0, MAX_ROWS).map(([m, ls, kept]) => [saidLengths(ls), String(m), String(kept)]);
  return [sum / size, steps, '', { head: ['Loops', 'Moves', 'Each keeps'], rows }];
}

/** The text of the polynomial, the steps and a note. */
export function cycleIndex(gens) {
  const kinds = kindsOf(gens);
  if (kinds.length > MAX_ROWS) throw new MathLimitError(`This group has more than ${MAX_ROWS} kinds of moves.`);
  const size = kinds.reduce((a, [m]) => a + m, 0);
  const terms = kinds.map(([m, ls]) => {
    const parts = [...new Set(ls)].sort(byNumber).map((k) => {
      const many = ls.filter((x) => x === k).length;
      return `x_${k}${many > 1 ? `^${many}` : ''}`;
    });
    return `${m > 1 ? `${m}*` : ''}${parts.join('*')}`;
  });
  const text = terms.join(' + ');
  return [
    size === 1 ? text : `(${text})/${size}`,
    [say('Write x_1 for each thing that stays, x_2 for each loop of 2, and so on. Multiply them for each move, and take the average.')],
    'Put in the number of colors for every x, and you get the number of patterns.',
  ];
}

const phi = (n) => still(n).filter((k) => gcd(k, n) === 1).length;

function beads(big, colors) {
  if (big < 1n || big > 200n) throw new MathLimitError('From 1 to 200 beads.');
  few(colors);
  const n = Number(big);
  const ds = still(n).filter((d) => n % d === 0);
  const sum = total(ds.map((d) => BigInt(phi(d)) * colors ** BigInt(n / d)));
  return [n, ds.map((d) => [`${s(n / d, 'loop')} of ${d}`, String(phi(d)), power(colors, n / d)]), sum];
}

const shorter = (n) => (String(n).length < 40 ? String(n) : `a number with ${String(n).length} digits`);

export function necklaces(big, colors) {
  const [n, rows, sum] = beads(big, colors);
  const steps = [
    say(`There are ${s(n, 'turn')}. A turn cuts the beads into equal loops, and each loop needs one color.`),
    say(`All turns together keep ${shorter(sum)} patterns. Divide by ${n}.`),
  ];
  return [sum / big, steps, "Flipping isn't allowed here. If it is, use bracelets.", { head: ['Loops', 'Turns', 'Each keeps'], rows }];
}

export function bracelets(big, colors) {
  const [n, rows, turns] = beads(big, colors);
  const flips =
    n % 2
      ? [[n, (n + 1) / 2, 'one bead stays']]
      : [
          [n / 2, n / 2 + 1, 'two beads stay'],
          [n / 2, n / 2, 'no bead stays'],
        ];
  for (const [many, loops, how] of flips) rows.push([`flip, ${how}: ${s(loops, 'loop')}`, String(many), power(colors, loops)]);
  const sum = turns + total(flips.map(([many, loops]) => BigInt(many) * colors ** BigInt(loops)));
  const steps = [
    say(`There are ${s(n, 'turn')} and ${s(n, 'flip')}. Each loop of a move needs one color.`),
    say(`All of them together keep ${shorter(sum)} patterns. Divide by ${2 * n}.`),
  ];
  return [sum / (2n * big), steps, '', { head: ['Loops', 'Moves', 'Each keeps'], rows }];
}

// --- puzzles ------------------------------------------------------------------

export function commutator(a, b) {
  const p = after(after(a, b), after(back(a), back(b)));
  const both = still(p.length).filter((k) => a[k - 1] !== k && b[k - 1] !== k);
  const moved = p.filter((k, i) => k !== i + 1).length;
  const steps = [
    say(`a b a^-1 b^-1, the right one first, with a = ${asLoops(a)} and b = ${asLoops(b)}.`),
    say(both.length ? `Both of them move ${listed(both)}.` : "They move different things, so they don't get into each other's way."),
  ];
  const some = moved < p.length ? `It moves only ${moved} of ${p.length} things.` : 'It moves everything.';
  return [['word', asLoops(p)], steps, moved ? some : 'a and b commute.'];
}

/** How far away every position is, and the last move to it. */
function search(gens, names, goal = '') {
  const start = still(gens[0].length);
  const far = new Map([[start.join(), { p: start, far: 0 }]]);
  const moves = gens.flatMap((g, i) => (back(g).join() === g.join() ? [[names[i], g]] : [[names[i], g], [`${names[i]}'`, back(g)]])); // prettier-ignore
  for (const [key, at] of far) {
    if (key === goal) break;
    for (const [name, g] of moves) {
      const q = after(g, at.p);
      const next = q.join();
      if (far.has(next)) continue;
      if (far.size >= MAX_POSITIONS) {
        throw new MathLimitError(`This puzzle has more than ${MAX_POSITIONS} positions, too many to go through one by one.`);
      }
      far.set(next, { p: q, far: at.far + 1, name, from: key });
    }
  }
  return far;
}

export function farthest(gens, names) {
  const far = search(gens, names);
  const many = [];
  for (const at of far.values()) many[at.far] = (many[at.far] ?? 0) + 1;
  const top = many.length - 1;
  const needs = many[top] === 1 ? 'One of them needs' : `${many[top]} of them need`;
  return [
    BigInt(top),
    [say('Start with the solved puzzle, and try every move and every way back. Then do the same with everything new, again and again.')],
    `There are ${s(far.size, 'position')}. ${needs} ${s(top, 'move')}, and none needs more.`,
    { head: ['Moves', 'Positions'], rows: many.map((n, k) => [String(k), String(n)]).slice(0, MAX_ROWS * 2) },
  ];
}

export function fewestMoves(gens, names, goal) {
  const size = sizeOf(gens);
  if (sizeOf([...gens, goal]) !== size) {
    return [['word', 'impossible'], [say(`The moves make ${size === 1n ? '1 position' : `${size} positions`}, and this one isn't among them.`)], ''];
  }
  const far = search(gens, names, goal.join());
  const way = [];
  for (let at = far.get(goal.join()); at.name; at = far.get(at.from)) way.unshift(at.name);
  const steps = gens.map((g, i) => say(`${names[i]} = ${asLoops(g)}`));
  const note = `${s(way.length, 'move')}, done from left to right. There's no shorter way. The mark ' means the way back.`;
  return [['word', way.join(' ') || 'no move'], steps, note];
}

// --- Rubik's cube -------------------------------------------------------------

const FACES = { U: [0, 1, 0], R: [1, 0, 0], F: [0, 0, 1], D: [0, -1, 0], L: [-1, 0, 0], B: [0, 0, -1] };
export const CUBE = 48;
const dot = (a, b) => a.reduce((sum, x, i) => sum + x * b[i], 0);

/** The place and the side of each sticker that can move, face by face. */
const STICKERS = Object.values(FACES).flatMap((side) => {
  const r = [-1, 0, 1];
  const all = r.flatMap((x) => r.flatMap((y) => r.map((z) => [x, y, z])));
  return all.filter((at) => dot(at, side) === 1 && dot(at, at) > 1).map((at) => [at, side]);
});

/** A quarter turn like a clock, if you look at the face n. */
function turned(v, n) {
  const k = dot(v, n);
  const side = [n[1] * v[2] - n[2] * v[1], n[2] * v[0] - n[0] * v[2], n[0] * v[1] - n[1] * v[0]];
  return n.map((a, i) => k * a - side[i] + 0);
}

export function faceTurn(name) {
  const n = FACES[name];
  const place = new Map(STICKERS.map((x, i) => [x.join('|'), i + 1]));
  return STICKERS.map(([at, side], i) => (dot(at, n) === 1 ? place.get([turned(at, n), turned(side, n)].join('|')) : i + 1));
}

/** Its sides: up or down first, then front or back, then right or left. */
const piece = ([x, y, z]) => ['D', '', 'U'][y + 1] + ['B', '', 'F'][z + 1] + ['L', '', 'R'][x + 1];

export function rubik(p) {
  if (isStill(p)) return [1n, [say('The moves are done from left to right.')], 'Nothing moves. The cube is solved again.', null];
  const pieces = new Map(); // the first sticker of each piece
  STICKERS.forEach(([at], i) => pieces.has(piece(at)) || pieces.set(piece(at), i + 1));
  const seen = new Set();
  const rows = [];
  const homes = [];
  const many = { 2: 0, 3: 0 };
  for (const [name, first] of [...pieces].sort((a, b) => b[0].length - a[0].length || a[1] - b[1])) {
    if (seen.has(name)) continue;
    const way = [];
    let i = first;
    for (let here = name; !way.includes(here); here = piece(STICKERS[i - 1][0])) {
      way.push(here);
      i = p[i - 1];
    }
    way.forEach((w) => seen.add(w));
    const off = i !== first;
    if (way.length === 1 && !off) continue;
    many[name.length] += way.length;
    homes.push(way.length * (off ? name.length : 1));
    const corner = name.length === 3;
    const state = corner ? 'twisted' : 'flipped';
    rows.push([s(way.length, corner ? 'corner' : 'edge'), way.join(' '), off ? state : 'straight', String(homes.at(-1))]);
  }
  const n = homes.reduce((a, b) => (a / gcd(a, b)) * b, 1);
  const moved = [many[3] && s(many[3], 'corner'), many[2] && s(many[2], 'edge')].filter(Boolean);
  const steps = [
    say('The moves are done from left to right.'),
    say("Follow each piece. After a loop, it's back in its place, but maybe twisted or flipped. Then it takes 3 or 2 rounds until it's right."),
  ];
  const different = [...new Set(homes)].sort(byNumber);
  if (different.length > 1) steps.push(say(`Everything is home after ${n} times, the smallest number that ${listed(different)} divide.`));
  const left = 20 - many[2] - many[3];
  const note = `It touches ${listed(moved)}${left ? `, and leaves the other ${s(left, 'piece')} alone.` : ". That's every piece."}`;
  return [BigInt(n), steps, note, { head: ['Pieces', 'Loop', 'After one round', 'Home after'], rows }];
}

export function cubeLaws(...given) {
  const [swapped, twisted, flipped] = given;
  if (swapped < 0n || flipped < 0n) throw new MathDomainError("The number of swaps and of flipped edges can't be below zero.");
  const some = (n, word) => (n === 1n ? `${n} ${word}` : `${n} ${word}s`);
  const laws = [
    [
      swapped % 2n === 0n,
      `${some(swapped, 'swap')} of two pieces: `,
      "odd. But each turn makes two loops of 4, one of corners and one of edges, and that's even.",
      'even',
    ],
    [
      twisted % 3n === 0n,
      `The twists of the corners add up to ${some(twisted, 'third')} of a turn: `,
      'no multiple of 3. But each turn of a face adds a multiple of 3.',
      'a multiple of 3',
    ],
    [flipped % 2n === 0n, `${some(flipped, 'flipped edge')}: `, 'odd. But each turn flips 0 or 4 edges.', 'even'],
  ];
  const ok = laws.every(([fine]) => fine);
  return [
    ['word', ok ? 'possible' : 'impossible'],
    laws.map(([fine, what, bad, good]) => say(what + (fine ? `${good}, so that's fine.` : bad))),
    ok ? '' : "Someone took this cube apart. Out of 12 cubes that are put together at random, 11 can't be solved.",
  ];
}

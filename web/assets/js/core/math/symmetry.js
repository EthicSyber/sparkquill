/**
 * Symmetries and groups: mix-ups of a row of things, their loops and swaps,
 * tables of a rule, clocks that run side by side. Mirrors
 * src/sparkquill/mathkit/symmetry.py. A mix-up is a permutation, as the list of
 * the places where 1, 2, 3 and so on go. A function gives back
 * [value, steps, note, table], with plain numbers.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { factorize } from './numbers.js';

const MAX_THINGS = 100; // in a mix-up
const MAX_MEMBERS = 24; // of a set with a rule
export const MAX_ROWS = 24;
const MOST = 10 ** 12;

export const s = (n, word) => (n === 1 ? `${n} ${word}` : `${n} ${word}s`);
export const listed = (words) => (words.length === 1 ? String(words[0]) : `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`);
const written = (p) => `[${p.join(', ')}]`;
export const loop = (c) => `(${c.join(' ')})`;
export const say = (words) => [words, null];
export const upTo = (n, make) => Array.from({ length: n }, (_, i) => make(i));
const rest = (a, n) => ((a % n) + n) % n;
export const product = (ns) => ns.reduce((a, b) => a * b, 1);
const total = (ns) => ns.reduce((a, b) => a + b, 0);

export function gcd(a, b) {
  while (b) [a, b] = [b, a % b];
  return a;
}
const lcm = (ns) => ns.reduce((a, b) => (a / gcd(a, b)) * b, 1);

/** The loops with more than one member, each from its smallest one. */
export function loopsOf(p) {
  const seen = new Set();
  const out = [];
  for (let start = 1; start <= p.length; start += 1) {
    const c = [];
    for (let i = start; !seen.has(i); i = p[i - 1]) {
      seen.add(i);
      c.push(i);
    }
    if (c.length > 1) out.push(c);
  }
  return out;
}

export const asLoops = (p) => loopsOf(p).map(loop).join('') || 'nothing moves';
/** First q, then p. */
export const after = (p, q) => q.map((k) => p[k - 1]);

function few(p) {
  if (p.length > MAX_THINGS) throw new MathLimitError(`At most ${MAX_THINGS} things can be mixed here.`);
}

// --- shapes -------------------------------------------------------------------

/** Every way to put a polygon with equal sides back into its place. */
export function symmetries(big) {
  const n = Number(big);
  if (n < 3 || n > 12) throw new MathLimitError('The polygon needs from 3 to 12 corners.');
  const rows = upTo(n, (k) => {
    const p = upTo(n, (i) => ((i + k) % n) + 1);
    const whole = (360 * k) % n === 0 ? (360 * k) / n : `${360 * k}/${n}`;
    return [k ? `turn by ${whole}°` : 'leave it', written(p), asLoops(p)];
  });
  for (let c = 0; c < n; c += 1) {
    const p = upTo(n, (i) => rest(c - i, n) + 1);
    const fixed = p.filter((v, i) => v === i + 1);
    const where = fixed.length === 1 ? `corner ${fixed[0]}` : fixed.length ? `corners ${fixed[0]} and ${fixed[1]}` : 'the middles of two sides';
    rows.push([`flip through ${where}`, written(p), asLoops(p)]);
  }
  return [
    BigInt(2 * n),
    [say(`Corner 1 can go to ${n} places.`), say('Its neighbor, corner 2, can then be on either side of it. After that, everything is fixed.')],
    `${n} turns and ${n} flips.`,
    { head: ['Move', 'Where 1, 2, 3 ... go', 'Loops'], rows },
  ];
}

// --- mix-ups ------------------------------------------------------------------

export function mixup(loops) {
  const seen = new Set();
  for (const x of loops.flat()) {
    if (x < 1 || x > MAX_THINGS) throw new MathDomainError(`The numbers in a loop go from 1 to ${MAX_THINGS}.`);
    if (seen.has(x)) throw new MathDomainError(`${x} is there twice. Loops can't share a member.`, { hint: 'For two mix-ups after each other, use compose.' });
    seen.add(x);
  }
  const p = upTo(Math.max(...seen), (i) => i + 1);
  const steps = loops.map((c) => {
    c.forEach((a, i) => {
      p[a - 1] = c[(i + 1) % c.length];
    });
    const ways = c.slice(1).map((b, i) => `${c[i]} goes to ${b}`);
    return say(ways.length ? `${loop(c)}: ${ways.join(', ')}, and ${c.at(-1)} goes back to ${c[0]}.` : `${loop(c)}: ${c[0]} stays.`);
  });
  const still = upTo(p.length, (i) => i + 1).filter((i) => !seen.has(i));
  return [p, steps, still.length ? `${listed(still)} ${still.length === 1 ? 'stays' : 'stay'} in place.` : ''];
}

export function undo(p) {
  few(p);
  const back = [];
  p.forEach((k, i) => {
    back[k - 1] = i + 1;
  });
  const steps = [];
  const i = p.findIndex((k, j) => k !== j + 1) + 1;
  if (i) {
    steps.push(say(`Turn every arrow around. ${i} goes to ${p[i - 1]}, so ${p[i - 1]} has to go back to ${i}, and so on.`));
    steps.push(say(`In loops: ${asLoops(p)} becomes ${asLoops(back)}.`));
  }
  return [back, steps, back.every((k, j) => k === p[j]) ? 'It undoes itself.' : ''];
}

/** How often a mix-up is done until everything is back. */
export function home(p) {
  few(p);
  const loops = loopsOf(p);
  if (!loops.length) return [1n, [say('Nothing moves, so everything is home after one time.')], '', null];
  const sizes = loops.map((c) => c.length);
  const n = lcm(sizes);
  const alike = new Set(sizes).size === 1;
  const steps = [
    say(`The loops: ${asLoops(p)}`),
    say(alike ? `A loop of ${sizes[0]} is home after ${sizes[0]} times.` : `Their lengths are ${listed(sizes)}. Each loop is home after as many times.`),
  ];
  if (!alike) steps.push(say(`All of them are home together after ${n} times, the smallest number that all lengths divide.`));
  if (n > 12 || p.length > 12) return [BigInt(n), steps, '', null];
  let now = p.map((_, i) => i + 1);
  const rows = upTo(n, (k) => {
    now = after(p, now);
    return [String(k + 1), written(now), asLoops(now)];
  });
  return [BigInt(n), steps, '', { head: ['Times', 'Where 1, 2, 3 ... go', 'Loops'], rows }];
}

export function repeat(p, big) {
  few(p);
  if (big > BigInt(MOST) || big < -BigInt(MOST)) throw new MathLimitError('At most 10^12 times.');
  const n = Number(big);
  const loops = loopsOf(p);
  const out = p.map((_, i) => i + 1);
  for (const c of loops) {
    c.forEach((a, i) => {
      out[a - 1] = c[rest(i + n, c.length)];
    });
  }
  const steps = n >= 0 ? [] : [say('A negative number means the way back.')];
  for (const c of loops.slice(0, MAX_ROWS)) {
    const left = rest(n, c.length);
    steps.push(
      say(
        left
          ? `${loop(c)} has the length ${c.length}, and ${n} leaves the rest ${left}. So each member goes ${s(left, 'place')} on.`
          : `${loop(c)} has the length ${c.length}, which divides ${n}. So it's home.`,
      ),
    );
  }
  return [out, steps, loopsOf(out).length ? `In loops: ${asLoops(out)}` : 'Everything is back in its place.'];
}

export function swaps(p) {
  few(p);
  const loops = loopsOf(p);
  const out = loops.flatMap((c) =>
    c
      .slice(1)
      .reverse()
      .map((x) => [c[0], x]),
  );
  if (!out.length) return [['word', 'no swap'], [], "Nothing moves. 0 swaps, so it's even."];
  const steps = loops.slice(0, MAX_ROWS).map((c) => say(`${loop(c)} takes ${s(c.length - 1, 'swap')}, one less than its length.`));
  const kind = out.length % 2 ? 'odd' : 'even';
  return [out, steps, `The last swap is done first. ${s(out.length, 'swap')}, so it's ${kind}. Every other way takes an ${kind} number, too.`];
}

// --- cards and tiles ----------------------------------------------------------

/** How often 1 is doubled until it leaves the rest 1 again, for an odd m. */
function doubling(m) {
  if (m === 1) return 1;
  let k = 1;
  for (let x = 2 % m; x !== 1; x = (x * 2) % m) k += 1;
  return k;
}

/** Perfect shuffles until the deck is back in order. */
export function riffle(big) {
  if (big < 2n || big % 2n) throw new MathDomainError('A perfect shuffle needs two halves, so an even number of cards.');
  if (big > 10000n) throw new MathLimitError('At most 10,000 cards.');
  const n = Number(big);
  const out = doubling(n - 1);
  const steps = [
    say(`Count the places from 0 to ${n - 1}. The card at the place k goes to 2k. If that's too far, take away ${n - 1}.`),
    say(n > 2 ? `So look for the power of 2 that leaves the rest 1, divided by ${n - 1}. That's 2^${out}.` : 'With two cards, nothing moves.'),
  ];
  return [BigInt(out), steps, `That's with the top card staying on top. If the top card goes to the second place, it takes ${s(doubling(n + 1), 'shuffle')}.`];
}

/** Whether a sliding puzzle can be solved. 0 is the gap. */
export function fifteen(tiles) {
  const n = tiles.length;
  const side = Math.floor(Math.sqrt(n));
  if (side * side !== n || side < 2 || side > 8) {
    throw new MathDomainError('A sliding puzzle is a square with 4, 9, 16 or more places.', { hint: 'Write the rows after each other, with 0 for the gap.' });
  }
  if ([...tiles].sort((a, b) => a - b).some((t, i) => t !== i))
    throw new MathDomainError(`The puzzle needs every number from 0 to ${n - 1} once. 0 is the gap.`);
  const need = total(loopsOf(tiles.map((t) => t || n)).map((c) => c.length - 1));
  const spot = tiles.indexOf(0);
  const way = side - 1 - Math.floor(spot / side) + (side - 1 - (spot % side));
  const fits = need % 2 === way % 2;
  const kind = ['even', 'odd'];
  const steps = [
    say('Each move swaps a tile with the gap. The goal has the gap in the last corner.'),
    say(`It takes ${s(need, 'swap')} to put everything in its place. That's ${kind[need % 2]}.`),
    say(`The gap is ${s(way, 'step')} away from its corner. So the number of moves is ${kind[way % 2]}.`),
  ];
  return [
    ['word', fits ? 'solvable' : 'not solvable'],
    steps,
    fits ? 'Both are of the same kind.' : "The two don't go together. Swap any two tiles by hand, and it works.",
  ];
}

// --- a set with a rule --------------------------------------------------------

function grid(names, work) {
  if (!names.length) throw new MathDomainError('The set is empty.');
  if (names.length > MAX_MEMBERS) throw new MathLimitError(`The set can have at most ${MAX_MEMBERS} members here.`);
  return names.map((_, a) => names.map((_, b) => work(a, b)));
}

export function opTable(names, work) {
  const rows = grid(names, work);
  const inside = new Set(names);
  const out = rows.flat().find((v) => !inside.has(v));
  let note = 'The order matters. The row is for the first one, the column for the second.';
  if (out !== undefined) note = `${out} isn't in the set, so the rule leads out of it.`;
  else if (rows.every((row, i) => row.every((v, j) => v === rows[j][i])))
    note = "The table is the same after a flip over its diagonal, so the order doesn't matter.";
  return [[], note, { head: ['', ...names], rows: rows.map((row, i) => [names[i], ...row]) }];
}

/** The first member, pair or triple for which something is true. */
function firstOf(size, count, test, sofar = []) {
  if (sofar.length === count) return test(...sofar) ? sofar : null;
  for (let i = 0; i < size; i += 1) {
    const found = firstOf(size, count, test, [...sofar, i]);
    if (found) return found;
  }
  return null;
}

/** The four rules of a group, one after the other. */
export function isGroup(names, work) {
  const rows = grid(names, work);
  const place = new Map(names.map((a, i) => [a, i]));
  const n = names.length;
  const no = ['word', 'not a group'];
  const out = firstOf(n, 2, (i, j) => !place.has(rows[i][j]));
  if (out) {
    const [i, j] = out;
    return [no, [say(`Not closed: ${names[i]} with ${names[j]} gives ${rows[i][j]}, which isn't in the set.`)], ''];
  }
  const steps = [say('Closed: the rule never leads out of the set.')];
  const t = rows.map((row) => row.map((v) => place.get(v)));
  const bad = firstOf(n, 3, (i, j, k) => t[t[i][j]][k] !== t[i][t[j][k]]);
  if (bad) {
    const [i, j, k] = bad;
    const [a, b, c] = bad.map((x) => names[x]);
    steps.push(
      say(`The brackets matter: (${a} with ${b}) with ${c} gives ${names[t[t[i][j]][k]]}, but ${a} with (${b} with ${c}) gives ${names[t[i][t[j][k]]]}.`),
    );
    return [no, steps, ''];
  }
  steps.push(say("The brackets don't matter, for every three members."));
  const one = names.findIndex((_, e) => names.every((_, i) => t[e][i] === i && t[i][e] === i));
  if (one < 0) {
    steps.push(say('No member leaves all the others as they are.'));
    return [no, steps, ''];
  }
  steps.push(say(`${names[one]} leaves everything as it is.`));
  const back = names.map((_, i) => names.findIndex((_, j) => t[i][j] === one && t[j][i] === one));
  const alone = back.indexOf(-1);
  if (alone >= 0) {
    steps.push(say(`${names[alone]} can't be undone: nothing brings it back to ${names[one]}.`));
    return [no, steps, ''];
  }
  const own = names.filter((_, i) => back[i] === i);
  steps.push(say(`Everything can be undone. ${own.length === 1 ? `${own[0]} undoes itself.` : `${listed(own)} undo themselves.`}`));
  const turned = firstOf(n, 2, (i, j) => t[i][j] !== t[j][i]);
  if (!turned) return [['word', 'a group'], steps, "The order doesn't matter, so the group is commutative."];
  const [i, j] = turned;
  return [['word', 'a group'], steps, `The order matters: ${names[i]} with ${names[j]} gives ${names[t[i][j]]}, the other way round it's ${names[t[j][i]]}.`];
}

// --- clocks -------------------------------------------------------------------

function clock(n, most = 1000) {
  if (n < 1 || n > most) throw new MathLimitError(`A clock can have from 1 to ${most} numbers here.`);
  return Number(n);
}

/** Go k on again and again on a clock with n numbers. */
export function around(by, size) {
  const n = clock(size, 60);
  const k = Number(((by % size) + size) % size);
  const g = gcd(k, n);
  const seen = upTo(n / g, (i) => (i * k) % n);
  const steps = [
    say(`Start at 0 and go ${k} on, again and again. After ${n - 1}, the clock starts over at 0.`),
    say(
      g > 1
        ? `${k} and ${n} share the factor ${g}, so it's back after ${n}/${g} = ${s(seen.length, 'time')}.`
        : `${k} and ${n} share no factor, so it takes all ${s(n, 'time')}.`,
    ),
  ];
  return [seen, steps, `The order of ${k} is ${seen.length}.${seen.length === n ? ' It reaches every number.' : ''}`];
}

/** The numbers that reach everything on a clock. */
export function generators(size) {
  const n = clock(size, 200);
  const all = upTo(n, (k) => k);
  const found = all.filter((k) => gcd(k, n) === 1);
  const table = n <= MAX_ROWS ? { head: ['Number', 'Order'], rows: all.map((k) => [String(k), String(n / gcd(k, n))]) } : null;
  return [found, [say(`A number reaches everything if it shares no factor with ${n}.`)], `${found.length} of ${s(n, 'number')} can make them all.`, table];
}

const together = (ns) => product(ns.map((n) => clock(n)));

/** How many members of several clocks side by side have which order. */
export function clockOrders(bigs) {
  const size = together(bigs);
  const ns = bigs.map(Number);
  let count = new Map([[1, 1]]);
  for (const n of ns) {
    const next = new Map();
    for (let d = 1; d <= n; d += 1) {
      if (n % d) continue;
      const here = upTo(d, (k) => k).filter((k) => gcd(k, d) === 1).length;
      for (const [e, m] of count) {
        const j = lcm([d, e]);
        next.set(j, (next.get(j) ?? 0) + here * m);
      }
    }
    count = next;
  }
  if (count.size > 200) throw new MathLimitError('These clocks have too many orders to list.');
  const orders = [...count.keys()].sort((a, b) => a - b);
  const top = orders.at(-1);
  const steps = ns.length > 1 ? [say('The order of a pair or a longer row is the smallest number that the orders of all its parts divide.')] : [];
  const note =
    `${count.get(top)} of the ${s(size, 'member')} ${count.get(top) === 1 ? 'has' : 'have'} the order ${top}. ` +
    (top === size ? `So it's the same as one clock with ${s(size, 'number')}.` : "None reaches everything, so it isn't one large clock.");
  return [BigInt(top), steps, note, { head: ['Order', 'Members'], rows: orders.map((d) => [String(d), String(count.get(d))]) }];
}

/** The clocks cut into powers of primes, in order. */
const pieces = (ns) =>
  ns
    .flatMap((n) => factorize(BigInt(n)).map(([p, k]) => [Number(p), Number(p) ** Number(k)]))
    .sort((a, b) => a[0] - b[0] || a[1] - b[1])
    .map(([, q]) => q);

export function sameGroup(ms, ns) {
  const [a, b] = [together(ms), together(ns)];
  if (a !== b) return [false, [say(`One has ${s(a, 'member')}, the other has ${b}.`)], ''];
  const [one, two] = [pieces(ms), pieces(ns)];
  const parts = (qs) => (qs.length ? listed(qs) : '1');
  const steps = [
    say("Cut each clock into powers of primes. That's allowed, because they share no factor."),
    say(`${parts(ms)}: the pieces are ${parts(one)}.`),
    say(`${parts(ns)}: the pieces are ${parts(two)}.`),
  ];
  if (one.join() === two.join()) return [true, steps, "The pieces are the same, so it's the same group."];
  const [top, other] = [lcm(ms.map(Number)), lcm(ns.map(Number))];
  return [false, steps, `The pieces are different, so the groups are different.${top === other ? '' : ` The largest orders are ${top} and ${other}.`}`];
}

function splits(n, most) {
  if (n === 0) return [[]];
  const out = [];
  for (let k = Math.min(n, most); k > 0; k -= 1) for (const more of splits(n - k, k)) out.push([k, ...more]);
  return out;
}

/** Every commutative group with n members, as clocks side by side. */
export function abelian(big) {
  if (big < 1n || big > 10n ** 9n) throw new MathLimitError('The number of members must be from 1 to 10^9.');
  const n = Number(big);
  const parts = factorize(big).map((f) => f.map(Number));
  const ways = parts.map(([p, k]) => splits(k, k).map((sum) => sum.map((j) => p ** j)));
  const all = product(ways.map((w) => w.length));
  const steps = n > 1 ? [say(`${n} = ${parts.map(([p, k]) => (k > 1 ? `${p}^${k}` : p)).join(' * ')}`)] : [];
  parts.forEach(([p, k], i) => {
    steps.push(say(`${p}^${k}: split the ${k} into a sum. There ${ways[i].length === 1 ? 'is 1 way' : `are ${ways[i].length} ways`}.`));
  });
  let rows = [[]];
  for (const w of ways) rows = rows.flatMap((r) => w.map((x) => [...r, x])).slice(0, MAX_ROWS);
  const shown = rows.map((r) => {
    const most = Math.max(0, ...r.map((qs) => qs.length));
    const large = upTo(most, (i) => product(r.map((qs) => qs[i] ?? 1)));
    return [r.flat().join(', ') || '1', large.join(', ') || '1'];
  });
  const note =
    (all === 1 ? "There's only one way to put clocks side by side." : 'Each one is made of clocks side by side.') +
    (all > MAX_ROWS ? ` Here are the first ${MAX_ROWS}.` : '');
  return [BigInt(all), steps, note, { head: ['Powers of primes', 'As few clocks as possible'], rows: shown }];
}

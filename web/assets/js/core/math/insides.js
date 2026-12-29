/**
 * Inside a group: its subgroups, their cosets, conjugates, quotients and the
 * maps between groups. Mirrors src/sparkquill/mathkit/insides.py. A group has
 * names and a table: t[a][b] is the number of the product of the members a and
 * b, and member 0 does nothing. A function gives back
 * [value, steps, note, table], with plain numbers.
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { factorize } from './numbers.js';
import { after, gcd, listed, loop, loopsOf, MAX_ROWS, product, s, say, upTo } from './symmetry.js';

const MAX_SIZE = 120; // members of a group
const MAX_SEARCH = 60; // where all subgroups are looked for
const MAX_SHOWN = 24; // members in one line
const MAX_TRIES = 20000; // maps that are tried

const small = (a, b) => a - b;
const sorted = (xs) => [...new Set(xs)].sort(small);
const compare = (a, b) => a.length - b.length || a[a.findIndex((x, i) => x !== b[i])] - b[a.findIndex((x, i) => x !== b[i])] || 0;

/** Every way to pick one of each list, the last one changes fastest. */
const everyPick = (lists) => lists.reduce((rows, list) => rows.flatMap((r) => list.map((x) => [...r, x])), [[]]);

function groupOf(title, things, names, work, kind, n = 0, parts = []) {
  const place = new Map(things.map((x, i) => [String(x), i]));
  return { title, names, t: things.map((a) => things.map((b) => place.get(String(work(a, b))))), kind, n, parts, things, size: names.length };
}

const UNITS = ['1', 'i', 'j', 'k'];
/** What the units make of each other, as [sign, unit]: i with j gives k. */
const UNIT_TABLE = [
  [[1, 0], [1, 1], [1, 2], [1, 3]], // prettier-ignore
  [[1, 1], [-1, 0], [1, 3], [-1, 2]], // prettier-ignore
  [[1, 2], [-1, 3], [-1, 0], [1, 1]], // prettier-ignore
  [[1, 3], [1, 2], [-1, 1], [-1, 0]], // prettier-ignore
];

const turnName = (a, b) => `${a === 0 ? '' : a === 1 ? 't' : `t^${a}`}${b ? 'f' : ''}` || 'e';

/** All permutations of 1 to n, in the order of a dictionary. */
const allPermutations = (left) => (left.length ? left.flatMap((x) => allPermutations(left.filter((y) => y !== x)).map((r) => [x, ...r])) : [[]]);

const LIMITS = { Z: [1, MAX_SIZE], U: [2, 500], D: [3, MAX_SIZE / 2], S: [1, 5], A: [1, 5], Q: [8, 8] };

/** Z_n, U_n, D_n, S_n, A_n or Q_8. */
export function named(kind, n) {
  const title = `${kind}_${n}`;
  const [low, high] = LIMITS[kind];
  if (n < low || n > high) {
    throw new MathLimitError(low < high ? `For ${kind}_n, the number goes from ${low} to ${high} here.` : 'Of this kind, only Q_8 is here.');
  }
  if (kind === 'Z') {
    const all = upTo(n, (k) => k);
    return groupOf(title, all, all.map(String), (a, b) => (a + b) % n, kind, n);
  }
  if (kind === 'U') {
    const us = upTo(n, (k) => k).filter((k) => k && gcd(k, n) === 1);
    if (us.length > MAX_SIZE) throw new MathLimitError(`A group can have at most ${MAX_SIZE} members here.`);
    return groupOf(title, us, us.map(String), (a, b) => (a * b) % n, kind, n);
  }
  if (kind === 'D') {
    const ds = [0, 1].flatMap((b) => upTo(n, (a) => [a, b]));
    const work = ([a, b], [c, d]) => [(b ? a - c + n : a + c) % n, (b + d) % 2];
    return groupOf(title, ds, ds.map(([a, b]) => turnName(a, b)), work, kind, n); // prettier-ignore
  }
  if (kind === 'Q') {
    const qs = UNITS.flatMap((_, u) => [[1, u], [-1, u]]); // prettier-ignore
    const work = ([a, u], [b, v]) => [a * b * UNIT_TABLE[u][v][0], UNIT_TABLE[u][v][1]];
    return groupOf(title, qs, qs.map(([a, u]) => (a < 0 ? '-' : '') + UNITS[u]), work, kind, n); // prettier-ignore
  }
  const even = (p) => loopsOf(p).reduce((k, c) => k + c.length - 1, 0) % 2 === 0;
  const ps = allPermutations(upTo(n, (i) => i + 1)).filter((p) => kind === 'S' || even(p));
  return groupOf(title, ps, ps.map((p) => loopsOf(p).map(loop).join('') || 'e'), after, kind, n); // prettier-ignore
}

export function sideBySide(parts) {
  if (parts.length === 1) return parts[0];
  if (product(parts.map((g) => g.size)) > MAX_SIZE) throw new MathLimitError(`A group can have at most ${MAX_SIZE} members here.`);
  const rows = everyPick(parts.map((g) => upTo(g.size, (i) => i)));
  const names = rows.map((r) => `(${r.map((x, i) => parts[i].names[x]).join(', ')})`);
  return groupOf(parts.map((g) => g.title).join('*'), rows, names, (a, b) => a.map((x, i) => parts[i].t[x][b[i]]), '*', 0, parts); // prettier-ignore
}

// --- small helpers ------------------------------------------------------------

const word = (text) => ['word', text];
const everyone = (g) => upTo(g.size, (a) => a);

function said(g, xs) {
  const shown = xs.slice(0, MAX_SHOWN).map((x) => g.names[x]);
  return `{${shown.join(', ')}${xs.length > MAX_SHOWN ? ', ...' : ''}}`;
}

export const back = (g, a) => g.t[a].indexOf(0);

export function order(g, a) {
  let n = 1;
  for (let x = a; x; x = g.t[x][a]) n += 1;
  return n;
}

const orders = (g) => everyone(g).map((a) => order(g, a));

/** Everything that some members make. In a finite group, products are enough. */
export function closure(g, start) {
  const seen = new Set([0]);
  const todo = [0];
  while (todo.length) {
    const x = todo.pop();
    for (const a of start) {
      const y = g.t[x][a];
      if (!seen.has(y)) {
        seen.add(y);
        todo.push(y);
      }
    }
  }
  return sorted(seen);
}

/** The first pair of members for which something is true. */
function firstPair(as, bs, test) {
  for (const a of as) for (const b of bs) if (test(a, b)) return [a, b];
  return null;
}

function openPair(g, xs) {
  const inside = new Set(xs);
  return firstPair(xs, xs, (a, b) => !inside.has(g.t[a][b]));
}

function subgroup(g, xs) {
  if (xs[0] || openPair(g, xs)) {
    throw new MathDomainError(`${said(g, xs)} isn't a subgroup of ${g.title}.`, { hint: 'With makes, you find out what the members make together.' });
  }
  return xs;
}

/** a h and the way back of a. */
const moved = (g, a, h) => g.t[g.t[a][h]][back(g, a)];

/** A member that carries one of the subgroup out of it. */
function leaves(g, xs) {
  const inside = new Set(xs);
  return firstPair(everyone(g), xs, (a, h) => !inside.has(moved(g, a, h)));
}

const turnedPair = (g) => firstPair(everyone(g), everyone(g), (a, b) => g.t[a][b] !== g.t[b][a]);
const commutative = (g) => !turnedPair(g);

export function partOf(g, xs) {
  const place = new Map(xs.map((x, i) => [x, i]));
  return { title: '', names: xs.map((x) => g.names[x]), t: xs.map((a) => xs.map((b) => place.get(g.t[a][b]))), kind: '', parts: [], size: xs.length };
}

// --- subgroups ----------------------------------------------------------------

export function members(g) {
  const rows = everyone(g)
    .slice(0, MAX_ROWS)
    .map((a) => [g.names[a], String(order(g, a)), g.names[back(g, a)]]);
  const turned = turnedPair(g);
  let note = "The order doesn't matter, so the group is commutative.";
  if (turned) {
    const [a, b] = turned;
    note = `The order matters: ${g.names[a]} with ${g.names[b]} gives ${g.names[g.t[a][b]]}, the other way round it's ${g.names[g.t[b][a]]}.`;
  }
  if (g.size > MAX_ROWS) note += ` Here are the first ${MAX_ROWS} members.`;
  return [BigInt(g.size), [], note, { head: ['Member', 'Order', 'Undone by'], rows }];
}

export function makes(g, xs) {
  const found = closure(g, xs);
  let seen = sorted([0, ...xs]);
  const steps = [say(`Start with ${said(g, seen)}.`)];
  while (seen.length < found.length) {
    const now = seen;
    seen = sorted(now.flatMap((a) => now.map((b) => g.t[a][b])));
    steps.push(say(`Put any two of them together: that makes ${s(seen.length, 'member')}.`));
  }
  steps.push(say('Now nothing new comes up.'));
  const all = found.length === g.size;
  const note = all
    ? `All ${s(g.size, 'member')}, so that's the whole group.`
    : `${s(found.length, 'member')} of ${g.size}. ${g.size}/${found.length} = ${g.size / found.length}`;
  return [word(said(g, found)), steps, note];
}

export function isSubgroup(g, xs) {
  const no = word('not a subgroup');
  if (xs[0]) return [no, [say(`${g.names[0]} is missing. Every group needs the member that does nothing.`)], ''];
  const bad = openPair(g, xs);
  if (bad) {
    const [a, b] = bad;
    return [
      no,
      [say(`${g.names[0]} is there.`), say(`${g.names[a]} with ${g.names[b]} gives ${g.names[g.t[a][b]]}, which isn't in the set.`)],
      g.size % xs.length ? `It couldn't work anyway: ${xs.length} doesn't divide ${g.size}.` : '',
    ];
  }
  const steps = [
    say(`${g.names[0]} is there.`),
    say('No product leads out of the set.'),
    say("In a finite set, that's enough: go on with a member, and one step before its way comes home, you meet what undoes it."),
  ];
  return [word('a subgroup'), steps, `${xs.length} divides ${g.size}, as it has to.`];
}

function allSubgroups(g) {
  if (g.size > MAX_SEARCH) throw new MathLimitError(`All subgroups are looked for in groups with up to ${MAX_SEARCH} members.`);
  const single = [...new Map(everyone(g).map((a) => closure(g, [a])).map((c) => [String(c), c])).values()]; // prettier-ignore
  const found = new Map([['0', [0]]]);
  const todo = [[0]];
  while (todo.length) {
    const h = todo.pop();
    const inside = new Set(h);
    for (const c of single) {
      if (c.every((x) => inside.has(x))) continue;
      const now = closure(g, [...h, ...c]);
      if (!found.has(String(now))) {
        found.set(String(now), now);
        todo.push(now);
      }
    }
  }
  return [...found.values()].sort(compare);
}

export function subgroups(g) {
  const found = allSubgroups(g);
  const normal = found.map((h) => !leaves(g, h));
  const rows = found.map((h, i) => [String(h.length), said(g, h), normal[i] ? 'yes' : 'no']).slice(0, MAX_SEARCH);
  const sizes = sorted(found.map((h) => h.length));
  const many = normal.filter(Boolean).length;
  const note = sizes.length > 1 ? `Their sizes are ${listed(sizes)}. All of them divide ${g.size}.` : "There's only the member that does nothing.";
  return [
    BigInt(found.length),
    [],
    note + (many < found.length ? ` ${many} are normal.` : ' All of them are normal.'),
    { head: ['Size', 'Members', 'Normal'], rows },
  ];
}

function shifts(g, h, left) {
  const seen = new Set();
  const out = [];
  for (const a of everyone(g)) {
    if (seen.has(a)) continue;
    const c = sorted(h.map((x) => (left ? g.t[a][x] : g.t[x][a])));
    c.forEach((x) => seen.add(x));
    out.push(c);
  }
  return out;
}

export function cosets(g, xs) {
  const h = subgroup(g, xs);
  const [left, right] = [shifts(g, h, true), shifts(g, h, false)];
  const alike = String(left) === String(right);
  const steps = [
    say(`H = ${said(g, h)}. Put each member of the group in front of H, then behind it.`),
    say(`Every coset has ${s(h.length, 'member')}, and no two of them overlap. So there are ${g.size}/${h.length} = ${left.length}.`),
  ];
  return [
    BigInt(left.length),
    steps,
    alike ? 'Left and right make the same cosets, so H is normal.' : "Left and right make different cosets, so H isn't normal.",
    { head: ['aH', 'Ha'], rows: left.map((c, i) => [said(g, c), said(g, right[i])]).slice(0, MAX_ROWS) },
  ];
}

// --- seen from elsewhere ------------------------------------------------------

const classOf = (g, a) => sorted(everyone(g).map((x) => moved(g, x, a)));

export function conjugates(g, a = null) {
  if (a !== null) {
    const c = classOf(g, a);
    const steps = [say(`Work out x a x^-1 for every x, with a = ${g.names[a]}.`)];
    for (const y of c.slice(0, MAX_ROWS)) {
      const x = everyone(g).find((z) => moved(g, z, a) === y);
      steps.push(say(`With x = ${g.names[x]}: x, then a, then back is ${g.names[y]}.`));
    }
    return [word(said(g, c)), steps, c.length === 1 ? "It commutes with everything, so it's alone." : `All of them have the order ${order(g, a)}.`];
  }
  const seen = new Set();
  const found = [];
  for (const x of everyone(g)) {
    if (seen.has(x)) continue;
    found.push(classOf(g, x));
    found.at(-1).forEach((y) => seen.add(y));
  }
  found.sort(compare);
  const shown = found.slice(0, MAX_ROWS);
  const sizes = shown.map((c) => c.length).join(' + ') + (found.length > MAX_ROWS ? ' + ...' : '');
  const rows = shown.map((c) => [String(c.length), said(g, c), String(order(g, c[0]))]);
  return [BigInt(found.length), [], `${sizes} = ${g.size}`, { head: ['Size', 'Members', 'Order'], rows }];
}

const centerOf = (g) => everyone(g).filter((a) => everyone(g).every((b) => g.t[a][b] === g.t[b][a]));

export function center(g) {
  const c = centerOf(g);
  let note = `${c.length} of ${g.size} members.`;
  if (c.length === g.size) note = "That's everything, so the group is commutative.";
  else if (c.length === 1) note = 'Only the member that does nothing.';
  return [word(said(g, c)), [say('These members commute with every other one.')], note];
}

export function commutes(g, a) {
  const c = everyone(g).filter((b) => g.t[a][b] === g.t[b][a]);
  const many = g.size / c.length;
  return [
    word(said(g, c)),
    [say(`These members give the same result before and after ${g.names[a]}.`)],
    `${s(c.length, 'member')}. So ${g.names[a]} has ${g.size}/${c.length} = ${s(many, 'conjugate')}, itself included.`,
  ];
}

export function isNormal(g, xs) {
  const h = subgroup(g, xs);
  const out = leaves(g, h);
  if (out) {
    const [a, x] = out;
    return [word('not normal'), [say(`Take x = ${g.names[a]} and h = ${g.names[x]}: x h x^-1 = ${g.names[moved(g, a, x)]}, which isn't in the subgroup.`)], ''];
  }
  let note = '';
  if (g.size === 2 * h.length) note = "Half of a group is always normal: there's only one other coset.";
  else if (commutative(g)) note = 'In a commutative group, every subgroup is normal.';
  return [word('normal'), [say('x h x^-1 stays in the subgroup for every x of the group and every h of the subgroup.')], note];
}

// --- which group is it? -------------------------------------------------------

/** A commutative group as few clocks, the smaller ones divide the larger ones. */
function clocksOf(g) {
  const all = orders(g);
  let big = [];
  const parts = factorize(BigInt(g.size))
    .map(([p, k]) => [Number(p), Number(k)])
    .sort((a, b) => a[0] - b[0]);
  for (const [p, k] of parts) {
    // how many members p^j undoes says how many pieces are at least that large
    const logs = upTo(k + 1, (j) => {
      let here = all.filter((o) => p ** j % o === 0).length;
      let log = 0;
      for (; here > 1; here /= p) log += 1;
      return log;
    });
    const many = upTo(k, (j) => logs[j + 1] - logs[j]);
    const pieces = upTo(many[0], (i) => p ** many.filter((m) => m > i).length);
    big = upTo(Math.max(big.length, pieces.length), (i) => (big[i] ?? 1) * (pieces[i] ?? 1));
  }
  return big.length ? big.sort(small) : [1];
}

const COUNTS = { '1:1 2:1 4:6': 'Q_8', '1:1 2:3 3:8': 'A_4', '1:1 2:9 3:8 4:6': 'S_4', '1:1 2:15 3:20 5:24': 'A_5' };

function countsOf(all) {
  return sorted(all).map((n) => [n, all.filter((m) => m === n).length]);
}

/** The name of a group, or nothing. */
export function kindOf(g) {
  if (commutative(g)) return clocksOf(g).map((n) => `Z_${n}`).join('*'); // prettier-ignore
  const all = orders(g);
  const half = g.size / 2;
  const t = all.indexOf(half);
  if (t >= 0) {
    const turns = new Set(closure(g, [t]));
    if (everyone(g).some((a) => !turns.has(a) && all[a] === 2 && moved(g, a, t) === back(g, t))) return half === 3 ? 'S_3' : `D_${half}`;
  }
  return COUNTS[countsOf(all).map((c) => c.join(':')).join(' ')] ?? ''; // prettier-ignore
}

export function whichGroup(whole, xs = null) {
  const g = xs ? partOf(whole, subgroup(whole, xs)) : whole;
  const name = kindOf(g);
  const table = { head: ['Order', 'Members'], rows: countsOf(orders(g)).map((c) => c.map(String)) };
  if (!name) return [word('no short name'), [], "It isn't commutative, and it's none of D_n, S_4, A_4, A_5 and Q_8.", table];
  let note = "It isn't commutative.";
  if (commutative(g)) note = "It's commutative, so it's made of clocks.";
  else if (name === 'S_3') note = 'S_3 and D_3 are the same group.';
  return [word(name), [], note, table];
}

function quotientOf(g, h) {
  const classes = shifts(g, h, true);
  const place = new Map(classes.flatMap((c, i) => c.map((x) => [x, i])));
  const t = classes.map(([a]) => classes.map(([b]) => place.get(g.t[a][b])));
  return [{ title: '', names: classes.map(() => ''), t, kind: '', parts: [], size: classes.length }, classes];
}

export function quotient(g, xs) {
  const h = subgroup(g, xs);
  const out = leaves(g, h);
  if (out) {
    const [a, x] = out;
    throw new MathDomainError(`This subgroup isn't normal: with x = ${g.names[a]}, x ${g.names[x]} x^-1 = ${g.names[moved(g, a, x)]} is outside.`, {
      hint: 'Only with a normal subgroup do the cosets make a group.',
    });
  }
  const [q, classes] = quotientOf(g, h);
  const plus = g.kind === 'Z' || (g.kind === '*' && g.parts.every((p) => p.kind === 'Z'));
  const names = classes.map(([a], i) => (i ? `${g.names[a]}${plus ? ' + ' : ''}H` : 'H'));
  const steps = [say(`H = ${said(g, h)}, and there are ${g.size}/${h.length} = ${s(classes.length, 'coset')}.`)];
  for (let i = 1; i < Math.min(classes.length, 9); i += 1) steps.push(say(`${names[i]} = ${said(g, classes[i])}`));
  const table = q.size <= 12 ? { head: ['', ...names], rows: names.map((a, i) => [a, ...names.map((_, j) => names[q.t[i][j]])]) } : null;
  return [word(kindOf(q) || 'no short name'), steps, "To put two cosets together, take one member of each. The choice doesn't matter.", table];
}

// --- maps ---------------------------------------------------------------------

/** Every map from a clock to another one that keeps adding. */
export function clockMaps(first, second) {
  if (first < 1n || first > 1000n || second < 1n || second > 1000n) throw new MathLimitError('A clock can have from 1 to 1000 numbers here.');
  const [m, n] = [Number(first), Number(second)];
  const g = gcd(m, n);
  const found = upTo(g, (k) => k * (n / g));
  const steps = [
    say('A map is fixed by where 1 goes, because all the other numbers are sums of ones.'),
    say(`If 1 goes to k, then ${m} goes to ${m}k. But ${m} is 0 on the first clock, so ${m}k has to be 0 on the clock with ${n}.`),
    say(`That works for the multiples of ${n}/${g} = ${n / g}.`),
  ];
  const rows = found.slice(0, MAX_ROWS).map((k) => [k, n / gcd(k, n), m / (n / gcd(k, n))].map(String));
  return [
    found,
    steps,
    `${s(g, 'map')}: as many as the greatest common divisor of ${m} and ${n}.`,
    { head: ['1 goes to', 'Numbers it reaches', 'Numbers that go to 0'], rows },
  ];
}

const broken = (g, h, to) => firstPair(everyone(g), everyone(g), (a, b) => to[g.t[a][b]] !== h.t[to[a]][to[b]]);

function whyBroken(g, h, to, [a, b]) {
  const c = g.t[a][b];
  return `${g.names[a]} with ${g.names[b]} is ${g.names[c]}, which goes to ${h.names[to[c]]}. But ${h.names[to[a]]} with ${h.names[to[b]]} is ${h.names[h.t[to[a]][to[b]]]}.`;
}

export function keepsRule(g, h, to) {
  const rows = everyone(g)
    .slice(0, MAX_ROWS)
    .map((a) => [g.names[a], h.names[to[a]]]);
  const table = { head: ['Member', 'Goes to'], rows };
  const bad = broken(g, h, to);
  if (bad) return [word('breaks the rule'), [say(whyBroken(g, h, to, bad))], '', table];
  const lost = everyone(g).filter((a) => !to[a]);
  const hit = sorted(to);
  const steps = [
    say("For any two members, it doesn't matter whether you put them together before or after the map."),
    say(`The kernel, everything that goes to ${h.names[0]}: ${said(g, lost)}`),
    say(`The image, everything that's reached: ${said(h, hit)}`),
    say(`${g.size}/${lost.length} = ${hit.length}: the image has as many members as the kernel has cosets.`),
  ];
  let note = '';
  if (lost.length === 1 && hit.length === h.size) note = "It's one to one and reaches everything, so the groups are the same.";
  else if (lost.length === 1) note = "It's one to one.";
  else if (hit.length === h.size) note = 'It reaches everything.';
  return [word('keeps the rule'), steps, note, table];
}

export function kernel(g, h, to) {
  const bad = broken(g, h, to);
  if (bad) throw new MathDomainError(`This map doesn't keep the rule. ${whyBroken(g, h, to, bad)}`, { hint: 'Only a map that keeps the rule has a kernel.' });
  const lost = everyone(g).filter((a) => !to[a]);
  const many = g.size / lost.length;
  const note = `${s(lost.length, 'member')}, so the map reaches ${g.size}/${lost.length} = ${s(many, 'member')} of ${h.title}.`;
  return [word(said(g, lost)), [say(`These members go to ${h.names[0]}.`)], note + (lost.length === 1 ? " It's one to one." : '')];
}

function fewMakers(g) {
  const all = orders(g);
  const out = [];
  let have = new Set([0]);
  for (const a of everyone(g).sort((x, y) => all[y] - all[x] || x - y)) {
    if (have.has(a)) continue;
    out.push(a);
    have = new Set(closure(g, out));
  }
  return out;
}

/** Whether some map that keeps the rule sends the makers to these members, one to one. */
function spreads(g, start, goal) {
  const to = everyone(g).map(() => -1);
  to[0] = 0;
  const todo = [0];
  while (todo.length) {
    const x = todo.pop();
    for (let i = 0; i < start.length; i += 1) {
      const [y, z] = [g.t[x][start[i]], g.t[to[x]][goal[i]]];
      if (to[y] < 0) {
        to[y] = z;
        todo.push(y);
      } else if (to[y] !== z) return false;
    }
  }
  return new Set(to).size === g.size;
}

/** Every way to rename the members so that the table stays right. */
export function automorphisms(g) {
  if (g.size > MAX_SEARCH) throw new MathLimitError(`These maps are looked for in groups with up to ${MAX_SEARCH} members.`);
  const makers = fewMakers(g);
  const all = orders(g);
  const goals = makers.map((a) => everyone(g).filter((b) => all[b] === all[a]));
  const tries = product(goals.map((c) => c.length));
  if (tries > MAX_TRIES) throw new MathLimitError('This group has too many maps to try.');
  if (!makers.length) return [1n, [], "There's only one member.", null];
  const found = everyPick(goals).filter((pick) => spreads(g, makers, pick));
  const inner = g.size / centerOf(g).length;
  const one = makers.length === 1;
  const steps = [
    say(`${listed(makers.map((a) => g.names[a]))} ${one ? 'makes' : 'make'} the whole group. So it's enough to know where ${one ? 'it goes' : 'they go'}.`),
    say('A member can only go to one with the same order.'),
    say(`Of ${s(tries, 'choice')}, ${found.length} keep${found.length === 1 ? 's' : ''} the rule.`),
  ];
  return [
    BigInt(found.length),
    steps,
    inner > 1 ? `${inner} of them come from looking at the group from another member: x a x^-1.` : '',
    { head: makers.map((a) => g.names[a]), rows: found.slice(0, MAX_ROWS).map((pick) => pick.map((b) => g.names[b])) },
  ];
}

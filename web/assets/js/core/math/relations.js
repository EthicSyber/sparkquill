/**
 * Relations and functions between finite sets, as sets of pairs: what they are
 * like, their classes, orders and shortcuts. Mirrors
 * src/sparkquill/mathkit/relations.py. A member of a set is the text that stands
 * for it. A function gives back [value, steps, note].
 */
import { MathDomainError, MathLimitError } from '../errors.js';
import { sortBy } from './rational.js';

const MAX_MEMBERS = 40;

const shown = ([a, b]) => `(${a}, ${b})`;
const turned = ([a, b]) => [b, a];
const listed = (words) => (words.length === 1 ? words[0] : `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`);
const few = (words) => (words.length <= 4 ? listed(words) : `${words.slice(0, 3).join(', ')} and ${words.length - 3} more`);

/** Pairs without doubles, with a quick way to ask for one. */
class Links {
  constructor(pairs) {
    this.byName = new Map(pairs.map((p) => [shown(p), p]));
  }

  has(p) {
    return this.byName.has(shown(p));
  }

  get size() {
    return this.byName.size;
  }

  inOrder(members) {
    const place = new Map(members.map((m, i) => [m, i]));
    return sortBy([...this.byName.values()], ([a, b]) => [place.get(a), place.get(b)]);
  }
}

const inOrder = (pairs, members) => new Links(pairs).inOrder(members);

function check(pairs, members) {
  if (members.length > MAX_MEMBERS) throw new MathLimitError(`A relation can have at most ${MAX_MEMBERS} members here.`);
  for (const p of pairs) {
    for (const x of p) if (!members.includes(x)) throw new MathDomainError(`${x} is in the pair ${shown(p)}, but not in the set.`);
  }
}

// --- what a relation is like ------------------------------------------------

/** For each property: what breaks it, or nothing. */
function faultsOf(pairs, members) {
  const links = new Links(pairs);
  const out = { reflexive: '', symmetric: '', antisymmetric: '', transitive: '' };
  const alone = members.map((m) => [m, m]).find((p) => !links.has(p));
  if (alone) out.reflexive = `${shown(alone)} is missing.`;
  const oneWay = pairs.find((p) => !links.has(turned(p)));
  if (oneWay) out.symmetric = `${shown(oneWay)} is there, but ${shown(turned(oneWay))} isn't.`;
  const both = pairs.find((p) => p[0] !== p[1] && links.has(turned(p)));
  if (both) out.antisymmetric = `${shown(both)} and ${shown(turned(both))} are both there.`;
  for (const p of pairs) {
    const q = pairs.find((other) => p[1] === other[0] && !links.has([p[0], other[1]]));
    if (q) {
      out.transitive = `${shown(p)} and ${shown(q)} are there, but ${shown([p[0], q[1]])} isn't.`;
      break;
    }
  }
  return out;
}

const MEANS = {
  reflexive: 'everything is linked to itself.',
  symmetric: 'each link goes both ways.',
  antisymmetric: 'no link between two different members goes both ways.',
  transitive: 'two links in a row always have a shortcut.',
};

const capital = (word) => word[0].toUpperCase() + word.slice(1);

export function properties(given, members) {
  check(given, members);
  const faults = faultsOf(inOrder(given, members), members);
  const steps = Object.entries(faults).map(([name, why]) => [why ? `Not ${name}: ${why}` : `${capital(name)}: ${MEANS[name]}`]);
  const good = Object.keys(faults).filter((name) => !faults[name]);
  const hasAll = (...names) => names.every((n) => good.includes(n));
  let note = '';
  if (hasAll('reflexive', 'symmetric', 'transitive')) note = "So it's an equivalence relation. It puts the members into classes.";
  else if (hasAll('reflexive', 'antisymmetric', 'transitive')) note = "So it's a partial order.";
  return [['word', good.join(', ') || 'none of them'], steps, note];
}

export function classes(given, members) {
  check(given, members);
  const pairs = inOrder(given, members);
  const faults = faultsOf(pairs, members);
  for (const name of ['reflexive', 'symmetric', 'transitive']) {
    if (faults[name]) throw new MathDomainError(`That isn't an equivalence relation, because it isn't ${name}. ${faults[name]}`);
  }
  const out = [];
  const steps = [];
  for (const m of members) {
    if (out.some((c) => c.includes(m))) continue;
    out.push(pairs.filter(([a]) => a === m).map(([, b]) => b));
    steps.push([`Take ${m} and everything that's linked to it: ${listed(out.at(-1))}.`]);
  }
  return [out, steps, `${out.length} class${out.length === 1 ? '' : 'es'}. Every member is in exactly one of them.`];
}

/** All shortcuts of two or more links, added until nothing is missing. */
export function closure(given, members) {
  check(given, members);
  let now = new Links(given);
  const before = now.size;
  const steps = [];
  for (;;) {
    const all = [...now.byName.values()];
    const found = all.flatMap(([a, b]) => all.filter(([c]) => c === b).map(([, d]) => [a, d])).filter((p) => !now.has(p));
    if (!found.length) break;
    const words = steps.length ? 'The new links make more shortcuts possible' : 'Add a shortcut for every two links in a row';
    steps.push([`${words}: ${few(inOrder(found, members).map(shown))}.`]);
    now = new Links([...all, ...found]);
  }
  const added = now.size - before;
  return [now.inOrder(members), steps, added ? `${added} pair${added === 1 ? '' : 's'} had to be added.` : "It's transitive already."];
}

// --- orders -----------------------------------------------------------------

/** Members that lead back to the start, or nothing. */
function circle(pairs, members) {
  const after = new Map(members.map((m) => [m, pairs.filter(([a, b]) => a === m && a !== b).map(([, b]) => b)]));
  const done = new Set();
  const walk = (m, way) => {
    if (way.includes(m)) return [...way.slice(way.indexOf(m)), m];
    if (done.has(m)) return null;
    for (const b of after.get(m)) {
      const found = walk(b, [...way, m]);
      if (found) return found;
    }
    done.add(m);
    return null;
  };
  for (const m of members) {
    const found = walk(m, []);
    if (found) return found;
  }
  return null;
}

function noCircle(pairs, members) {
  const way = circle(pairs, members);
  if (way) throw new MathDomainError(`There's no order, because this goes in a circle: ${way.join(', ')}.`);
}

/** Only the links that don't follow from the others. */
export function hasse(given, members) {
  check(given, members);
  noCircle(given, members);
  const now = inOrder(given, members).filter(([a, b]) => a !== b);
  const steps = [];
  if (now.length < new Links(given).size) steps.push(['Leave out the links from a member to itself.']);
  const full = new Links(closure(now, members)[0]);
  const short = now.filter(([a, b]) => members.some((m) => full.has([a, m]) && full.has([m, b])));
  if (short.length) steps.push([`Leave out the shortcuts, because there's a way with more steps: ${few(short.map(shown))}.`]);
  return [now.filter((p) => !short.includes(p)), steps, 'All the other links follow from these.'];
}

/** An order in which nothing comes before what it needs. */
export function toposort(given, members) {
  check(given, members);
  noCircle(given, members);
  const links = given.filter(([a, b]) => a !== b);
  const out = [];
  const steps = [];
  let only = true;
  while (out.length < members.length) {
    const free = members.filter((m) => !out.includes(m) && !links.some(([a, b]) => b === m && !out.includes(a)));
    only = only && free.length === 1;
    steps.push([free.length === 1 ? `Nothing comes before ${free[0]} any more, so it's next.` : `${listed(free)} are free. Take ${free[0]}.`]);
    out.push(free[0]);
  }
  return [out, steps, only ? "It's the only possible order." : 'Other orders are possible, too.'];
}

// --- functions --------------------------------------------------------------

/** Whether the pairs are a function from one set to the other, and what kind. */
export function mapping(pairs, start, goal) {
  for (const p of pairs) {
    if (!start.includes(p[0])) throw new MathDomainError(`${p[0]} is in the pair ${shown(p)}, but not in the first set.`);
    if (!goal.includes(p[1])) throw new MathDomainError(`${p[1]} is in the pair ${shown(p)}, but not in the second set.`);
  }
  for (const m of start) {
    const found = pairs.filter(([a]) => a === m).map(([, b]) => b);
    if (found.length !== 1) {
      const why = found.length ? `${m} has more than one partner: ${listed(found)}.` : `${m} has no partner.`;
      return [['word', 'not a function'], [[why]], ''];
    }
  }
  const hit = (b) => pairs.filter((p) => p[1] === b).map(([a]) => a);
  const twice = goal.find((b) => hit(b).length > 1);
  const never = goal.filter((b) => !hit(b).length);
  const steps = [
    ["Each member of the first set has exactly one partner, so it's a function."],
    [twice === undefined ? 'Injective: no two of them share a partner.' : `Not injective: ${listed(hit(twice))} share the partner ${twice}.`],
    [never.length ? `Not surjective: nothing leads to ${listed(never)}.` : 'Surjective: every member of the second set is reached.'],
  ];
  let word = never.length ? 'injective' : 'bijective';
  if (twice !== undefined) word = never.length ? 'neither injective nor surjective' : 'surjective';
  return [['word', word], steps, word === 'bijective' ? 'It can be undone.' : ''];
}

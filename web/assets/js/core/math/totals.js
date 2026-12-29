/**
 * Sums without an end, as real analysis looks at them: telescopes, blocks that
 * double, the rest after N terms, roots and ratios, other orders of the same
 * terms, products, and the sets that short intervals can cover or leave behind.
 * Mirrors src/sparkquill/mathkit/totals.py. A function gives back
 * [value, steps, note, table].
 */
import { MathDomainError, MathError, MathLimitError } from '../errors.js';
import { onlyThese } from './algebra.js';
import { apart, converges } from './endless.js';
import { add, decimal, evalf, fn, isNum, letters, mul, num, power, subs, sym, treeOf } from './expr.js';
import { Parts, errorOf, far, line, period, read, say, search, shift, signOf, sizeOf, sum } from './nearness.js';
import { Q } from './rational.js';

const MAX_GAP = 60; // how far apart the poles of a telescope can be
const MAX_ORDER = 500; // terms of a sum in another order
const MAX_PRODUCT = 30;
const MAX_WALK = 3000; // steps on the way into the Cantor set
const REST_KIND = 'This works for c/(n + h)^p with p above 1, for geometric sums, and for sums with changing signs whose terms fall to 0.';
const REST_HINT = 'Some examples: 1/n^2, 1/3^n, (-1)^n/n.';
const [ZERO, UNIT, TWO] = [new Q(0), new Q(1), new Q(2)];

const about = (q, places = 6) => decimal(q.toNumber(), places);
const upTo = (n) => Array.from({ length: n }, (_, i) => i);
const totalOf = (qs) => qs.reduce((a, b) => a.add(b), ZERO);
const largest = (qs) => qs.reduce((a, b) => (b.cmp(a) > 0 ? b : a));
const isWhole = (q) => q.d === 1n;
const s = (n) => (n > 1 ? 's' : '');

// --- telescopes and blocks ----------------------------------------------------

/** The term as one thing minus the same thing one place further, so that almost everything cancels. */
export function telescope(e, start = 1) {
  const names = letters(e);
  if (names.length > 1) throw new MathDomainError('This needs a formula with one counting letter.', { hint: 'An example: telescope(1/(n(n + 1))).' });
  const x = names[0] ?? 'n';
  const f = period(e, x) === 1 ? read(e, x, 1) : [];
  if (f.length !== 1 || !f[0].q.eq(UNIT)) throw new MathDomainError('This needs a fraction of polynomials.', { hint: 'An example: telescope(1/(n(n + 1))).' });
  if (Math.abs(start) > 1000) throw new MathLimitError('The start has to be between -1000 and 1000.');
  const found = apart(f[0].top, f[0].low);
  if (!found) throw new MathDomainError("The number below the line has a factor that can't be taken apart into (n + h).");
  const [whole, poles] = found;
  if (whole.some((c) => c.n !== 0n)) throw new MathDomainError("The terms don't go to 0, so the sum has no end value.");
  const holes = poles.filter(([h]) => isWhole(h) && -h.n >= BigInt(start)).map(([h]) => h.neg());
  if (holes.length) throw new MathDomainError(`There is no value at ${x} = ${say(largest(holes))}.`);
  const b = differenceOf(poles);
  const formula = (ps) => treeOf(add(...ps.map(([h, j, c]) => mul(num(c), power(add(sym(x), num(h)), num(-j))))));
  const total = totalOf(b.map(([h, j, c]) => c.div(h.add(new Q(start)).pow(j))));
  const sorted = [...poles].sort((u, v) => u[0].cmp(v[0]) || u[1] - v[1]);
  const steps = [
    line('Take the term apart:', formula(sorted)),
    line(`So the term is b(${x}) - b(${x} + 1) with this b(${x}):`, formula(b)),
    line(`In a sum from ${start} to N, everything in the middle cancels. What stays is b(${start}) - b(N + 1).`),
    line(`b(N + 1) goes to 0, so the sum is b(${start}) = ${say(total)}.`),
  ];
  return [num(total), steps, ''];
}

/** The parts [h, j, c] of b, if the poles are those of b(n) - b(n + 1). */
function differenceOf(poles) {
  const groups = new Map();
  for (const [h, j, c] of poles) {
    const name = `${j} ${say(h.sub(new Q(h.floor())))}`;
    groups.set(name, [...(groups.get(name) ?? []), [h, j, c]]);
  }
  if ([...groups.values()].some((g) => totalOf(g.map((p) => p[2])).n !== 0n)) {
    throw new MathDomainError("The parts don't cancel, so this isn't a telescope.", { hint: 'converges(1/n^2) says whether a sum has an end value.' });
  }
  const parts = [];
  for (const g of groups.values()) {
    const last = largest(g.map(([h]) => h));
    const size = Number(last.add(largest(g.map(([h]) => h.neg()))).n);
    if (size > MAX_GAP) throw new MathLimitError('The parts are too far apart here.');
    for (const i of upTo(size)) {
      const h = last.sub(new Q(size - i));
      const c = totalOf(g.filter((p) => p[0].cmp(h) <= 0).map((p) => p[2]));
      if (c.n !== 0n) parts.push([h, g[0][1], c]);
    }
  }
  return parts.sort((u, v) => u[1] - v[1] || u[0].cmp(v[0]));
}

/** Cauchy's condensation: only the terms at 1, 2, 4, 8 ... count, each as often as its block is long. */
export function condense(e) {
  const names = letters(e);
  if (names.length !== 1) throw new MathDomainError('This needs a formula with one counting letter.', { hint: 'An example: condense(1/n^2).' });
  const [x] = names;
  let before = Infinity;
  for (const n of [...upTo(39).map((i) => i + 2), 64, 100, 1000, 1e4, 1e6]) {
    const v = evalf(subs(e, { [x]: num(n) }));
    if (!(v >= 0) || v > before * (1 + 1e-12)) throw new MathDomainError('The terms have to be positive, and they may never rise.');
    before = v;
  }
  const k = x === 'k' ? 'j' : 'k';
  const made = condensed(e, x, sym(k));
  const steps = [line(`Put 2^${k} in place of ${x}, and multiply by 2^${k}, the length of the block:`, treeOf(made))];
  let note = '';
  try {
    const [word] = converges(made, k);
    const name = Array.isArray(word) ? word[1] : word;
    steps.push(line(`The sum of these terms ${name}.`));
    note = `So the sum of ${say(e)} ${name}, too.`;
  } catch (err) {
    onlyThese(err, MathError);
  }
  return [made, steps, note];
}

/** 2^k times the term at 2^k, with all powers of 2 put together. */
function condensed(e, x, k) {
  let up = k; // the exponent of 2
  const out = [];
  for (const f of e.kind === '*' ? e.args : [e]) {
    const [base, by] = f.kind === '^' ? f.args : [f, num(1)];
    if (base.key === x) up = add(up, mul(by, k));
    else if (base.kind === 'f' && base.name === 'ln' && base.args[0].key === x) out.push(power(k, by), power(fn('ln', num(2)), by));
    else out.push(subs(f, { [x]: power(num(2), k) }));
  }
  const front = power(num(2), up);
  if (!out.length) return front;
  return isNum(up) && up.q.n === 0n ? mul(...out) : mul(front, ...out);
}

// --- the rest after N terms ---------------------------------------------------

/** What is known about the sum of all terms after the first N. */
class Rest {
  constructor(e) {
    this.s = new Parts(e);
    const found = this.geometric() ?? this.alternating() ?? this.power();
    if (!found) throw new MathDomainError(REST_KIND, { hint: REST_HINT });
    Object.assign(this, found);
  }

  geometric() {
    const { m, parts } = this.s;
    const isFlat = m <= 2 && parts.every((p) => p.length === 1 && p[0].top.length === 1 && p[0].low.length === 1 && p[0].q.eq(parts[0][0].q));
    if (!isFlat) return null;
    const [a, b, c] = [1, 2, 3].map((n) => this.s.term(n));
    const r = b.div(a);
    return c.div(b).eq(r) && r.abs().cmp(UNIT) < 0 ? { kind: 'geometric', start: 1, r } : null;
  }

  alternating() {
    const { m, parts, ways, calm } = this.s;
    if (m !== 2 || !parts.every((p) => p.length)) return null;
    const sides = parts.map(far);
    const sizes = parts.map((p, i) => sum([], p, sides[i][1]));
    const falls = [0, 1].map((i) => far(sum(shift(sizes[1 - i], 1), sizes[i], -1)));
    const isFine = sides[0][1] * sides[1][1] === -1 && falls.every(([, way]) => way === -1) && ways.every((w) => w[2] instanceof Q && w[2].n === 0n);
    if (!isFine) return null;
    let n = Math.max(calm, ...sides.map(([k]) => k), ...falls.map(([k]) => k));
    const isGood = (k) => {
      const [here, next] = [this.s.term(k), this.s.term(k + 1)];
      return signOf(here) * signOf(next) < 0 && next.abs().cmp(here.abs()) <= 0;
    };
    while (n > 1 && isGood(n - 1)) n -= 1;
    return { kind: 'alternating', start: Math.max(1, n - 1) };
  }

  power() {
    const { m, parts } = this.s;
    if (m !== 1 || parts[0].length !== 1 || !parts[0][0].q.eq(UNIT)) return null;
    const [{ top, low }] = parts[0];
    const found = top.length === 1 && low.length > 2 ? apart(top, low) : null;
    if (found?.[1].length !== 1) return null;
    const [[h, p, c]] = found[1];
    return { kind: 'power', start: Math.max(1, Number(h.neg().floor()) + 1), h, p, c };
  }

  /** Two numbers with the rest after `n` terms between them. They are the same if it's known exactly. */
  ends(n) {
    if (this.kind === 'power') {
      const { c, h, p } = this;
      const ends = [n + 1, n].map((k) => c.div(new Q(p - 1).mul(new Q(k).add(h).pow(p - 1))));
      return ends[0].cmp(ends[1]) <= 0 ? ends : ends.reverse();
    }
    const next = this.s.term(n + 1);
    if (this.kind === 'geometric') return Array(2).fill(next.div(UNIT.sub(this.r)));
    return next.n > 0n ? [ZERO, next] : [next, ZERO];
  }

  size(n) {
    return largest(this.ends(n).map((v) => v.abs()));
  }

  why(n) {
    if (this.kind === 'geometric') {
      const r = say(this.r);
      return `Each term is ${r} times the one before. So the rest is the next term divided by 1 - ${this.r.n > 0n ? r : `(${r})`}.`;
    }
    if (this.kind === 'alternating') {
      return `The signs change and the terms fall to 0. So the rest has the sign of the next term, ${sizeOf(this.s.term(n + 1))}, and is smaller.`;
    }
    return 'The terms are boxes next to a falling curve. So the rest is between the area under the curve from N + 1 on and the area from N on.';
  }
}

/** What the terms after the first N add up to: exactly, or between two numbers. */
export function restAfter(e, n) {
  const rest = new Rest(e);
  if (n < rest.start || n > 1e9) throw new MathDomainError(`This works from N = ${rest.start} to 1000000000 here.`);
  const [low, high] = rest.ends(n);
  const isExact = low.eq(high);
  const steps = [line(rest.why(n))];
  if (n <= 300) {
    const have = totalOf(upTo(n).map((k) => rest.s.term(k + 1)));
    steps.push(line(n > 1 ? `The first ${n} terms add up to about ${about(have, 8)}.` : `The first term is ${say(have)}.`));
    if (isExact) steps.push(line(`Together, that's ${sizeOf(have.add(low))}.`));
    else steps.push(line(`So the whole sum is between about ${about(have.add(low), 8)} and about ${about(have.add(high), 8)}.`));
  }
  if (isExact) return [num(low), steps, "That's exact."];
  return [['rel', '< <', treeOf(num(low)), ['word', 'rest'], treeOf(num(high))], steps, ''];
}

/** How many terms are enough, so that the rest is surely smaller than an error. */
export function enoughTerms(e, error) {
  const rest = new Rest(e);
  const eps = errorOf(error);
  const isExact = rest.kind === 'geometric';
  if (isExact && eps.cmp(new Q(1n, 10n ** 300n)) < 0) throw new MathLimitError('This error is too small here.');
  const n = search((k) => rest.size(k).cmp(eps) < 0, rest.start);
  const steps = [line(rest.kind === 'alternating' ? 'The signs change and the terms fall to 0. So the rest is smaller than the next term.' : rest.why(n))];
  if (n > rest.start) {
    const size = sizeOf(rest.size(n - 1));
    steps.push(
      line(`After ${n - 1} term${s(n - 1)}, the rest ${isExact ? 'is' : 'can be as large as'} ${size}, without its sign. That isn't below ${say(eps)}.`),
    );
  }
  steps.push(line(`After ${n} term${s(n)}, ${isExact ? 'it is' : 'it is at most'} ${sizeOf(rest.size(n))}.`));
  return [num(n), steps, ''];
}

// --- roots and ratios ---------------------------------------------------------

/** What a part is like far out: `c * n^d * q^n` as [q, d, c]. */
function leading(f) {
  const { q, top, low } = f.reduce((a, b) => (b.q.cmp(a.q) > 0 ? b : a));
  return [q, top.length - low.length, top.at(-1).div(low.at(-1))];
}

const bySize = (a, b) => (a === null ? (b === null ? 0 : 1) : b === null ? -1 : a.cmp(b));
const different = (list) => [...list].sort(bySize).filter((v, i, all) => !i || bySize(v, all[i - 1]));

/** The largest limits of the root and of the ratio, for the two tests. */
export function rootRatio(e) {
  const seq = new Parts(e);
  const { parts, m } = seq;
  const roots = different(parts.map((p) => (p.length ? leading(p)[0] : ZERO)));
  const root = roots.at(-1);
  const steps = [seq.firstTerms()];
  if (parts.every((p) => p.length)) {
    // null stands for a ratio that passes every number
    const seen = different(
      parts.map((p, i) => {
        const [[q, d, c], [r, g, b]] = [leading(p), leading(shift(parts[(i + 1) % m], 1))];
        const order = r.cmp(q) || g - d;
        if (order) return order > 0 ? null : ZERO;
        return b.div(c).abs();
      }),
    );
    const said = seen.map((v) => (v === null ? 'inf' : say(v)));
    const words = said.length === 2 ? said.join(' and ') : said.join(', ');
    steps.push(line(`The size of a(n + 1)/a(n) ${said.length === 1 ? 'goes' : 'comes back'} to ${words}.`));
    let sure = "the ratio test doesn't know";
    if (bySize(seen.at(-1), UNIT) < 0) sure = 'it converges, says the ratio test';
    else if (bySize(seen[0], UNIT) > 0) sure = 'it diverges, says the ratio test';
    steps.push(line(`So ${sure}.`));
  } else steps.push(line("Some terms are 0, so there's no ratio to look at."));
  const start = 'The n-th root of the size of a(n)';
  steps.push(
    line(
      roots.length === 1 ? `${start} goes to ${say(root)}.` : `${start} comes back to ${roots.map(say).join(' and ')}. The largest one counts: ${say(root)}.`,
    ),
  );
  const order = root.cmp(UNIT);
  let note = "It's 1, so the root test doesn't know, either.";
  if (order < 0) note = "It's below 1, so the sum converges, even without its signs.";
  else if (order > 0) note = "It's above 1, so the sum diverges.";
  return [num(root), steps, note];
}

// --- another order ------------------------------------------------------------

/** 1 - 1/2 + 1/3 - ... in an order that goes to any number you like. */
export function greedy(goal, count) {
  if (letters(goal).length) throw new MathDomainError('This needs a number to go to.', { hint: 'An example: greedy(2, 20).' });
  if (count < 1 || count > MAX_ORDER) throw new MathLimitError(`From 1 to ${MAX_ORDER} terms.`);
  const g = isNum(goal) ? goal.q : Q.from(evalf(goal));
  if (g.abs().cmp(new Q(3)) > 0) throw new MathLimitError('The number has to be between -3 and 3, because the sum grows so slowly.');
  let [odd, even, total] = [1, 2, ZERO];
  const rows = [];
  for (let i = 1; i <= count; i += 1) {
    let t;
    if (total.cmp(g) <= 0) [t, odd] = [new Q(1, odd), odd + 2];
    else [t, even] = [new Q(-1, even), even + 2];
    total = total.add(t);
    if (i <= 15 || i > count - 3) rows.push([String(i), say(t), about(total)]);
  }
  const steps = [
    line(`As long as the sum isn't above ${say(goal)}, take the next one of 1, 1/3, 1/5 and so on.`),
    line("When it's above, take the next one of -1/2, -1/4, -1/6 and so on."),
    line(`After ${count} term${s(count)}, the sum is about ${about(total)}. That's ${(odd - 1) / 2} positive and ${(even - 2) / 2} negative.`),
  ];
  const note = 'Every term gets its turn, and the terms go to 0. So the sum goes to the number that you chose.';
  return [['num', about(total)], steps, note, { head: ['step', 'term', 'sum'], rows }];
}

/** 1 - 1/2 + 1/3 - ... with p positive terms, then q negative ones, and so on. */
export function reorder(p, q) {
  if ([p, q].some((n) => n < 1 || n > 50)) throw new MathLimitError('Both numbers have to be from 1 to 50.');
  const first = upTo(Math.min(p, 6)).map((i) => say(new Q(1, 2 * i + 1)));
  const less = upTo(Math.min(q, 6)).map((i) => say(new Q(1, 2 * i + 2)));
  let total = 0;
  for (let b = 0; b < 1000; b += 1) {
    for (let i = 0; i < p; i += 1) total += 1 / (2 * (b * p + i) + 1);
    for (let i = 0; i < q; i += 1) total -= 1 / (2 * (b * q + i) + 2);
  }
  const isUsual = p === q;
  const steps = [
    line(`One block: ${first.join(' + ')}${p > 6 ? ' + ...' : ''} - ${less.join(' - ')}${q > 6 ? ' - ...' : ''}`),
    line(`After 1000 blocks, the sum is about ${decimal(total, 6)}.`),
    line("In the limit, it's ln(2) + ln(p/q)/2."),
  ];
  const note = isUsual
    ? 'The usual order has as many positive as negative terms, so nothing changes.'
    : 'These are the same terms as in 1 - 1/2 + 1/3 - ..., which adds up to ln(2). Only the order is another one.';
  return [isUsual ? fn('ln', num(2)) : mul(num(new Q(1, 2)), fn('ln', num(new Q(4 * p, q)))), steps, note];
}

/** The first terms of the Cauchy product of two series that start at 0. */
export function seriesProduct(a, b, count) {
  const names = [...new Set([...letters(a), ...letters(b)])];
  if (names.length > 1) {
    throw new MathDomainError('Both formulas need the same counting letter.', { hint: 'An example: seriesproduct(1/2^n, 1/3^n, 5).' });
  }
  if (count < 1 || count > MAX_PRODUCT) throw new MathLimitError(`From 1 to ${MAX_PRODUCT} terms.`);
  const x = names[0] ?? 'n';
  const lists = [a, b].map((e) => upTo(count).map((n) => subs(e, { [x]: num(n) })));
  let show;
  let out;
  if (lists.flat().every(isNum)) {
    const [u, v] = lists.map((vs) => vs.map((t) => t.q));
    const made = upTo(count).map((k) => totalOf(upTo(k + 1).map((i) => u[i].mul(v[k - i]))));
    show = [u, v, made].map((vs) => vs.map((t) => sizeOf(t).replace('about ', '')));
    out = made.map((t) => treeOf(num(t)));
  } else {
    const [u, v] = lists.map((vs) => vs.map((t) => evalf(t)));
    const sums = upTo(count).map((k) => upTo(k + 1).reduce((t, i) => t + u[i] * v[k - i], 0));
    show = [u, v, sums].map((vs) => vs.map((t) => decimal(t, 6)));
    out = show[2].map((t) => (t.startsWith('-') ? ['neg', ['num', t.slice(1)]] : ['num', t]));
  }
  const steps = [line(`The term c(${x}) collects all products whose places add up to ${x}: a(0)b(${x}) + a(1)b(${x} - 1) + ... + a(${x})b(0).`)];
  if (count > 2) steps.push(line(`c(2) = a(0)b(2) + a(1)b(1) + a(2)b(0) = ${show[2][2]}`));
  const rows = upTo(count).map((k) => [String(k), show[0][k], show[1][k], show[2][k]]);
  return [['group', '[', ']', ...out], steps, '', { head: [x, 'a', 'b', 'c'], rows }];
}

// --- small sets ---------------------------------------------------------------

const THIRD = new Q(1, 3);
const shortened = (text) => (text.length <= 40 ? text : `${text.slice(0, 40)}...`);

/** Whether a fraction is in the Cantor set, from its digits in base three. */
export function cantor(value) {
  if (!isNum(value) || value.q.n < 0n || value.q.cmp(UNIT) > 0) {
    throw new MathDomainError('This needs a fraction from 0 to 1.', { hint: 'An example: cantor(1/4).' });
  }
  const x = value.q;
  if (x.d > 1_000_000_000n) throw new MathLimitError('The number below the line is too large here.');
  let [v, low, size, digits] = [x, ZERO, UNIT, ''];
  const [seen, words] = [new Map(), []];
  const twoThirds = THIRD.mul(TWO);
  while (!seen.has(say(v))) {
    if (digits.length > MAX_WALK) throw new MathLimitError('The digits need too long until they repeat.');
    seen.set(say(v), digits.length);
    size = size.mul(THIRD);
    const isRight = v.cmp(twoThirds) >= 0;
    if (!isRight && v.cmp(THIRD) > 0) {
      const [from, to] = [low.add(size), low.add(size.mul(TWO))].map(sizeOf);
      const steps = [
        ...words.slice(0, 5).map((w) => line(w)),
        line(`Step ${digits.length + 1} takes out everything between ${from} and ${to}. ${say(x)} is in there.`),
      ];
      return [['word', 'no'], steps, 'Every way to write it in base three has a digit 1.'];
    }
    if (isRight) low = low.add(size.mul(TWO));
    digits += isRight ? '2' : '0';
    words.push(`Step ${digits.length}: it's in the ${isRight ? 'right' : 'left'} third.`);
    v = v.mul(new Q(3)).sub(isRight ? TWO : ZERO);
  }
  const turn = seen.get(say(v));
  const [before, again] = [digits.slice(0, turn), digits.slice(turn)];
  const steps = [
    ...words.slice(0, 5).map((w) => line(w)),
    line(`After that, it goes on in the same way: in base three it's 0.${shortened(before)}(${shortened(again)}), and what is in brackets repeats.`),
  ];
  const isEnd = again === '0' || again === '2';
  return [['word', 'yes'], steps, isEnd ? "It's the end of a piece, so it stays forever." : "It isn't the end of any piece, and it still stays forever."];
}

/** What is left after n steps of taking out the middle thirds. */
export function dust(n) {
  if (n < 0 || n > 60) throw new MathLimitError('From 0 to 60 steps.');
  const left = (k) => new Q(2n ** BigInt(k), 3n ** BigInt(k));
  const rows = upTo(Math.min(n, 12) + 1).map((k) => [String(k), String(2 ** k), say(THIRD.pow(k)), say(left(k)), about(left(k))]);
  const steps = [
    line(`Every step makes two pieces of each one, so there ${n ? `are ${2n ** BigInt(n)}` : 'is 1'}.`),
    line(`Each one is ${say(THIRD.pow(n))} long.`),
    line(`Together, that's (2/3)^${n}, about ${about(left(n))}. It goes to 0.`),
  ];
  return [num(left(n)), steps, '', { head: ['step', 'pieces', 'length of one', 'all together', 'about'], rows }];
}

/** A number that isn't on a list of numbers, by Cantor's diagonal. */
export function offTheList(values) {
  if (!values.length || !values.every((v) => isNum(v) && v.q.n >= 0n && v.q.cmp(UNIT) < 0)) {
    throw new MathDomainError('This needs a list of numbers from 0 to 1, without the 1.', { hint: 'An example: offthelist([0.31, 1/3, 0.777]).' });
  }
  if (values.length > 30) throw new MathLimitError('At most 30 numbers.');
  const size = 10n ** BigInt(values.length);
  let made = '';
  const rows = values.map(({ q }, i) => {
    const text = String((q.n * size) / q.d).padStart(values.length, '0');
    made += text[i] === '5' ? '4' : '5';
    return [String(i + 1), `0.${text}${(q.n * size) % q.d ? '...' : ''}`, text[i], made.at(-1)];
  });
  const steps = [
    line('Go down the diagonal: look at digit 1 of number 1, digit 2 of number 2, and so on.'),
    line('Write a 5 each time, or a 4 if the digit is a 5.'),
    line(`0.${made} differs from number k at digit k, so it isn't any of them.`),
  ];
  const note = "No digit is a 0 or a 9, so it isn't one of them in another way of writing it, either.";
  return [['num', `0.${made}`], steps, note, { head: ['number', 'digits', 'on the diagonal', 'new digit'], rows }];
}

const gcd = (a, b) => (b ? gcd(b, a % b) : a);

/** Intervals around the fractions between 0 and 1 that are shorter than an error, all together. */
export function blanket(error, count) {
  const eps = errorOf(error);
  if (count < 1 || count > 40) throw new MathLimitError('From 1 to 40 fractions.');
  let [below, above] = [2, 1];
  const rows = [];
  for (let k = 1; k <= count; k += 1) {
    const [f, half] = [new Q(above, below), eps.div(TWO.pow(k + 1))];
    rows.push([String(k), say(f), sizeOf(half.mul(TWO)), about(f.sub(half)), about(f.add(half))]);
    do {
      above += 1;
      if (above === below) [above, below] = [1, below + 1];
    } while (gcd(above, below) !== 1);
  }
  const total = eps.mul(UNIT.sub(UNIT.div(TWO.pow(count))));
  const steps = [
    line(`Fraction number k gets an interval of the length ${say(eps)} divided by 2^k, with the fraction in the middle.`),
    line(count > 1 ? `The first ${count} have the length ${sizeOf(total)} together.` : `The first one has the length ${say(total)}.`),
    line(`All of them, without an end, add up to ${say(eps)}.`),
  ];
  const note =
    eps.cmp(UNIT) < 0
      ? `So all fractions between 0 and 1 fit under a blanket of the length ${say(eps)}. The rest of the line, ${say(UNIT.sub(eps))} or more, holds no fraction at all.`
      : 'Try a smaller error, such as 1/100.';
  return [num(total), steps, note, { head: ['k', 'fraction', 'length', 'from about', 'to about'], rows }];
}

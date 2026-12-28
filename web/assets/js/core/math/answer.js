/**
 * Marking a typed answer as math: `1/2`, `0.5` and `2/4` are the same, and so
 * are `x + 3` and `3 + x`. Mirrors src/sparkquill/mathkit/answer.py, where what
 * can be compared is listed.
 */
import { MathDomainError, MathError, MathSyntaxError } from '../errors.js';
import { Q, absBig, gcdBig } from './rational.js';
import { NEG_INF, asFraction, coefficients, factor, factorPoly, mergeRanges, onlyThese, polyGcd, polyOf, shareRanges, simplify, size } from './algebra.js';
import { diff } from './calculus.js';
import {
  INF,
  PI,
  content,
  div,
  evalf,
  expand,
  fromTree,
  has,
  isInt,
  isNum,
  letters,
  mul,
  neg,
  num,
  sameValue,
  splitCoef,
  sub,
  sym,
  treeOf,
  walk,
} from './expr.js';
import { LOGIC, isInside, isLogic, sameStatement } from './logic.js';
import { parse, same } from './syntax.js';
import { INVERSE } from './trig.js';

const kids = (t) => t.slice(1).filter(Array.isArray);
const lone = (t) => (t[0] === 'sym' ? t[1] : null);

/** `3 ± 2` as two trees. */
function splitPm(t) {
  if (t[0] === 'pm') {
    return [
      ['add', t[1], t[2]],
      ['add', t[1], ['neg', t[2]]],
    ];
  }
  for (let i = 1; i < t.length; i += 1) {
    if (!Array.isArray(t[i])) continue;
    const parts = splitPm(t[i]);
    if (parts.length === 2) return parts.map((p) => t.map((x, k) => (k === i ? p : x)));
  }
  return [t];
}

const FLIP = { '<': '>', '>': '<', '<=': '>=', '>=': '<=' };

// What a tree says: { kind, data, letter }. The kinds are those of _Read in the Python module.
const made = (kind, data, letter = null) => ({ kind, data, letter });
const valuesOf = (t) => splitPm(t).map(fromTree);
const oneLetter = (parts) => parts.every((p) => p.kind === 'range' && p.letter === parts[0].letter);

function read(t) {
  const [kind] = t;
  switch (kind) {
    case 'word':
      return made('word', t[1]);
    case 'or': {
      const parts = t.slice(1).map(read);
      if (oneLetter(parts)) {
        const rows = parts.flatMap((p) => p.data);
        const repeats = rows.some((r) => letters(r[0]).length || letters(r[1]).length);
        return made('range', repeats ? rows : mergeRanges(rows), parts[0].letter);
      }
      if (parts.every((p) => p.kind === 'letters')) {
        return made(
          'cases',
          parts.map((p) => p.data),
        );
      }
      return join(parts);
    }
    case 'and': {
      const parts = t.slice(1).map(read);
      if (!oneLetter(parts)) return join(parts);
      return made(
        'range',
        parts.slice(1).reduce((out, p) => shareRanges(out, p.data), parts[0].data),
        parts[0].letter,
      );
    }
    case 'seq':
      return join(t.slice(1).map(read));
    case 'rel':
      return relation(t);
    case 'group': {
      const [, open, shut, ...inside] = t;
      if (open === '{' && inside.some((p) => p[0] === 'group' || same(p, EMPTY))) return setOf(t);
      if (open === '{') return inside.length ? made('values', inside.flatMap(valuesOf)) : made('word', EMPTY[1]);
      if (open === '[' && inside.length && inside.every((r) => r[0] === 'group' && r[1] === '[')) {
        return made(
          'grid',
          inside.map((r) => r.slice(3).map(fromTree)),
        );
      }
      const fence = open + shut;
      return made('point', inside.map(fromTree), inside.length !== 2 && fence === '[]' ? '()' : fence);
    }
    default:
      return made('values', valuesOf(t));
  }
}

/** How the empty set is read. */
const EMPTY = ['word', 'no solution'];

/** A set with pairs or other sets in it. Here, `{1}` and `1` are different. */
function setOf(t) {
  if (same(t, EMPTY)) return made('set', []);
  return t[0] === 'group' && t[1] === '{' ? made('set', t.slice(3).map(setOf)) : read(t);
}

/** What is in a set, also when somebody leaves out the outer brackets around pairs. */
function membersOf(r) {
  if (r.kind === 'points') return r.data.map((p) => made('point', p, '()'));
  return r.kind === 'set' ? r.data : [r];
}

/** Parts with commas or `or` between them. */
function join(parts) {
  if (parts.every((p) => p.kind === 'values')) {
    const names = [...new Set(parts.map((p) => p.letter).filter(Boolean))].sort();
    if (names.length < 2) {
      return made(
        'values',
        parts.flatMap((p) => p.data),
        names[0] || null,
      );
    }
    if (parts.every((p) => p.letter && p.data.length === 1) && names.length === parts.length) {
      return made('letters', new Map(parts.map((p) => [p.letter, p.data[0]])));
    }
  }
  if (parts.every((p) => p.kind === 'point')) {
    return made(
      'points',
      parts.map((p) => p.data),
    );
  }
  throw new MathSyntaxError("That mix of answers can't be read.", { hint: 'Put commas between numbers, such as 2, -3.' });
}

function relation(t) {
  const ops = t[1].split(' ');
  const sides = t.slice(2);
  if (ops.length === 1 && ops[0] === '=') {
    const [a, b] = sides;
    for (const [one, other] of [
      [a, b],
      [b, a],
    ]) {
      const name = lone(one);
      if (!name) continue;
      const vs = valuesOf(other);
      if (!vs.some((v) => letters(v).includes(name))) return made('values', vs, name);
    }
    return made('equation', sub(fromTree(a), fromTree(b)));
  }
  if (ops.includes('=') || ops.includes('!=')) {
    const [a, b] = lone(sides[0]) ? sides : [sides[1], sides[0]];
    if (ops.length === 1 && lone(a)) {
      const v = fromTree(b);
      return made(
        'range',
        [
          [NEG_INF, v, false, false],
          [v, INF, false, false],
        ],
        lone(a),
      );
    }
    throw new MathSyntaxError("That mix of signs can't be read.");
  }
  if (ops.length === 2 && lone(sides[1]) && ops[0][0] === ops[1][0]) {
    let [low, high, a, b] = [fromTree(sides[0]), fromTree(sides[2]), ...ops];
    if (a[0] === '>') [low, high, a, b] = [high, low, b, a];
    return made('range', [[low, high, a.length === 2, b.length === 2]], lone(sides[1]));
  }
  if (ops.length !== 1) throw new MathSyntaxError("That chain of signs can't be read.", { hint: 'Write it like 1 < x <= 5.' });
  let [op] = ops;
  let [a, b] = sides;
  if (!lone(a) && lone(b)) [a, b, op] = [b, a, FLIP[op]];
  const name = lone(a);
  const right = fromTree(b);
  if (name && !letters(right).length) return made('range', [op[0] === '<' ? [NEG_INF, right, false, op === '<='] : [right, INF, op === '>=', false]], name);
  const f = sub(fromTree(a), right);
  return made('side', [op[0] === '<' ? f : neg(f), op.length === 2]);
}

// --- comparing --------------------------------------------------------------

function close(a, b, tolerance) {
  if (sameValue(a, b)) return true;
  if (!tolerance || [a, b].some((v) => letters(v).length || has(v, '#i'))) return false;
  try {
    return Math.abs(evalf(a) - evalf(b)) <= tolerance * (1 + 1e-9);
  } catch (err) {
    onlyThese(err, MathError);
    return false;
  }
}

/** The same values in any order. A repeated one counts once. */
function sameGroup(a, b, tolerance) {
  const once = (vs) => vs.reduce((out, v) => (out.some((w) => sameValue(v, w)) ? out : [...out, v]), []);
  const rest = once(b);
  const typed = once(a);
  if (typed.length !== rest.length) return false;
  return typed.every((v) => {
    const at = rest.findIndex((w) => close(v, w, tolerance));
    if (at >= 0) rest.splice(at, 1);
    return at >= 0;
  });
}

const sameRow = (a, b, tolerance) => a.length === b.length && a.every((v, i) => close(v, b[i], tolerance));
/** Every item of one list has a partner in the other, both ways. */
const paired = (a, b, test) => a.length === b.length && a.every((p) => b.some((q) => test(p, q))) && b.every((q) => a.some((p) => test(p, q)));

/** `k` with `a = k*b` for a plain number k that isn't 0. */
function timesOf(a, b) {
  a = expand(a);
  b = expand(b);
  const [c, rest] = splitCoef(a.kind === '+' ? a.args.at(-1) : a);
  for (const t of b.kind === '+' ? b.args : [b]) {
    const [d, other] = splitCoef(t);
    if (other.key === rest.key && d.sign && c.sign) {
      const k = c.div(d);
      return sameValue(a, expand(mul(num(k), b))) ? k : null;
    }
  }
  return null;
}

const sameEnd = (a, b, tolerance) => (has(a, '#inf') || has(b, '#inf') ? a.key === b.key : close(a, b, tolerance));
const sameRanges = (a, b, tolerance) =>
  a.length === b.length &&
  a.every((p, i) => {
    const q = b[i];
    return p[2] === q[2] && p[3] === q[3] && sameEnd(p[0], q[0], tolerance) && sameEnd(p[1], q[1], tolerance);
  });

function asRange(r) {
  if (r.kind === 'range') return r.data;
  if (r.kind === 'point' && r.data.length === 2 && r.letter) return [[...r.data, r.letter[0] === '[', r.letter[1] === ']']];
  return null;
}

function sameLetters(a, b, tolerance) {
  return a.size === b.size && [...b].every(([name, v]) => a.has(name) && close(a.get(name), v, tolerance));
}

/** `pi/6 + 2pi*n` as its start and its step, both in half turns, or null. */
function turning(e) {
  const names = letters(e);
  if (names.length !== 1 || !['k', 'm', 'n'].includes(names[0])) return null;
  const cs = coefficients(expand(e), names[0]);
  const step = cs?.length === 2 ? simplify(div(cs[1], PI)) : null;
  return step && isNum(step) && !letters(cs[0]).length ? [evalf(cs[0]) / Math.PI, step.q.abs()] : null;
}

/** Whether two lists describe the same angles, or the same stretches of angles: `5pi/3 + 2pi*n` is `-pi/3 + 2pi*n`. */
function sameTurns(a, b) {
  const rows = [];
  for (const [low, high, ...ends] of [...a, ...b]) {
    const from = turning(low);
    const to = high ? turning(high) : from;
    if (!from || !to || from[1].cmp(to[1])) return false;
    rows.push([...from, [Math.round((to[0] - from[0]) * 1e6), ...ends].join()]);
  }
  const lcm = (x, y) => (x * y) / gcdBig(x, y);
  const above = rows.reduce((n, [, step]) => lcm(n, step.n), 1n);
  const below = rows.reduce((n, [, step]) => gcdBig(n, step.d), 0n);
  const whole = new Q(above, below);
  const counts = rows.map(([, step]) => Number(whole.div(step).n));
  if (counts.reduce((n, k) => n + k, 0) > 400) return false;
  const size = Number(above) / Number(below);
  const [one, other] = [new Map(), new Map()];
  rows.forEach(([start, , kind], i) => {
    for (let k = 0; k < counts[i]; k += 1) {
      const part = start / size + k / counts[i];
      const place = Math.round((part - Math.floor(part)) * 1e9) % 1e9;
      (i < a.length ? one : other).set(`${place} ${kind}`, [place, kind]);
    }
  });
  const isIn = (found) => (row) => [0, 1, -1].some((d) => found.has(`${(row[0] + d + 1e9) % 1e9} ${row[1]}`));
  return [...one.values()].every(isIn(other)) && [...other.values()].every(isIn(one));
}

const inOrder = (map) => [...map.keys()].sort().map((n) => map.get(n));

function matches(a, b, tolerance) {
  const kinds = [a.kind, b.kind];
  if (kinds.includes('word')) {
    if (a.kind === b.kind) return a.data === b.data;
    const [word, other] = b.kind === 'word' ? [b.data, a] : [a.data, b];
    const r = asRange(other);
    return word === 'all real numbers' && r !== null && r.length === 1 && r[0][0].key === NEG_INF.key && r[0][1].key === '#inf';
  }
  if (kinds.includes('set')) {
    if (!kinds.every((k) => ['set', 'point', 'points'].includes(k))) return false;
    const [x, y] = [membersOf(a), membersOf(b)];
    const inside = (list, p) => list.some((q) => matches(p, q, tolerance));
    return x.every((p) => inside(y, p)) && y.every((p) => inside(x, p));
  }
  if (a.kind === 'point' && b.kind === 'point' && a.letter === b.letter) return sameRow(a.data, b.data, tolerance);
  if (a.kind === 'points' && b.kind === 'points') return paired(a.data, b.data, (p, q) => sameRow(p, q, tolerance));
  if (kinds.includes('range')) {
    const [x, y] = [asRange(a), asRange(b)];
    if (a.letter && b.letter && a.kind === b.kind && a.letter !== b.letter) return false;
    return x !== null && y !== null && (sameRanges(x, y, tolerance) || sameTurns(x, y));
  }
  if (a.kind === 'values' && b.kind === 'values') {
    if (a.letter && b.letter && a.letter !== b.letter) return sameEquation(a, b);
    const rows = [a, b].map((r) => r.data.map((e) => [e]));
    return sameGroup(a.data, b.data, tolerance) || sameTurns(...rows) || sameEquation(a, b);
  }
  if (b.kind === 'letters') {
    if (a.kind === 'letters') return sameLetters(a.data, b.data, tolerance);
    return a.kind === 'point' && a.letter === '()' && sameRow(a.data, inOrder(b.data), tolerance);
  }
  if (a.kind === 'letters' && b.kind === 'point' && b.letter === '()') return sameRow(inOrder(a.data), b.data, tolerance);
  if (kinds.includes('cases')) return a.kind === b.kind && paired(a.data, b.data, (p, q) => sameLetters(p, q, tolerance));
  if (a.kind === 'side' && b.kind === 'side') {
    const k = timesOf(a.data[0], b.data[0]);
    return k !== null && k.sign > 0 && a.data[1] === b.data[1];
  }
  if (a.kind === 'grid' && b.kind === 'grid') return a.data.length === b.data.length && a.data.every((r, i) => sameRow(r, b.data[i], tolerance));
  return sameEquation(a, b);
}

/** Equations in several letters. One in a single letter has to be solved, so `2x = 10` is not `x = 5`. */
function sameEquation(a, b) {
  const flat = (r) => {
    if (r.kind === 'equation') return r.data;
    return r.kind === 'values' && r.letter && r.data.length === 1 ? sub(sym(r.letter), r.data[0]) : null;
  };
  const [x, y] = [flat(a), flat(b)];
  if (!x || !y) return false;
  if (a.kind === 'values' && b.kind === 'values' && a.letter === b.letter) return false;
  if (letters(y).length < 2 && b.kind === 'values') return false;
  return timesOf(x, y) !== null;
}

// --- the way it is written --------------------------------------------------

function wholeOf(t) {
  if (t[0] === 'neg') {
    const v = wholeOf(t[1]);
    return v === null ? null : -v;
  }
  return t[0] === 'num' && !t[1].includes('.') ? BigInt(t[1]) : null;
}

/** Nothing left to work out: like terms collected, fractions reduced, no square factors under a root. */
function isSimplest(t) {
  const [kind] = t;
  const parts = kids(t);
  switch (kind) {
    case 'num':
    case 'sym':
    case 'const':
    case 'word':
      return true;
    case 'mixed': {
      const [n, d] = [BigInt(t[2]), BigInt(t[3])];
      return n > 0n && n < d && gcdBig(n, d) === 1n;
    }
    case 'add': {
      const vs = parts.map(fromTree);
      const rests = new Set(vs.map((v) => splitCoef(v)[1].key));
      return rests.size === vs.length && !vs.some((v) => v.key === '0') && parts.every(isSimplest);
    }
    case 'neg':
      return t[1][0] !== 'neg' && isSimplest(t[1]);
    case 'mul': {
      const vs = parts.map(fromTree);
      if (vs.filter(isNum).length > 1 || vs.some((v) => ['0', '1', '-1'].includes(v.key))) return false;
      const bases = [];
      for (const v of vs) {
        if (v.kind === '^' && isNum(v.args[1]) && !v.args[1].q.isInt && isNum(v.args[0]))
          bases.push('root'); // two number roots belong under one
        else if (v.kind === '^' && isNum(v.args[1]) && !v.args[1].q.isInt)
          bases.push(`root ${v.args[0].key}`); // x*sqrt(x) is fine
        else if (letters(v).length) bases.push(v.kind === '^' ? v.args[0].key : v.key);
      }
      return new Set(bases).size === bases.length && parts.every(isSimplest);
    }
    case 'div':
      return isReduced(t);
    case 'pow':
      // (2x)^3 is 8x^3, and x^-2 is 1/x^2
      if (letters(fromTree(t[1])).length && (fromTree(t[1]).kind === '*' || (wholeOf(t[2]) ?? 0n) < 0n)) return false;
      return !isNum(fromTree(t)) && isSimplest(t[1]) && t[1][0] !== 'pow' && !['0', '1'].includes(fromTree(t[2]).key);
    case 'call': {
      const v = fromTree(t);
      if (['sqrt', 'cbrt', 'root'].includes(t[1])) {
        if (v.kind !== '^' && !(v.kind === '*' && !v.args.some(isNum))) return false;
        const index = { sqrt: 2n, cbrt: 3n }[t[1]] ?? wholeOf(t[3]) ?? 0n;
        const inside = fromTree(t[2]);
        const isWhole = (f) => f.kind === '^' && isInt(f.args[1]) && absBig(f.args[1].q.n) >= index; // sqrt(x^3) is x*sqrt(x)
        return !(inside.kind === '*' ? inside.args : [inside]).some(isWhole) && isSimplest(t[2]);
      }
      if ((WAVES.has(t[1]) || INVERSE.includes(t[1])) && ![...walk(simplify(v))].some((f) => f.kind === 'f')) return false; // asin(1/2) is pi/6
      const isBelow = v.kind === '^' && ['sec', 'csc'].includes(t[1]); // kept as 1/cos and 1/sin
      return (v.kind === 'f' || v.kind === '*' || isBelow) && parts.every(isSimplest);
    }
    case 'pm':
      return parts.every((x) => same(x, ['num', '0']) || isSimplest(x));
    case 'rel':
    case 'seq':
    case 'or':
    case 'and':
    case 'group':
      return parts.every(isSimplest);
    default:
      return false;
  }
}

function isReduced(t) {
  const [a, b] = [fromTree(t[1]), fromTree(t[2])];
  if (b.key === '1' || b.key === '-1' || a.key === '0' || (wholeOf(t[2]) ?? 0n) < 0n) return false;
  const [ca, cb] = [content(a), content(b)];
  if (!ca.isInt || !cb.isInt || gcdBig(ca.n, cb.n) !== 1n) return false;
  const names = letters(b);
  if (!names.length && !isNum(b)) return false; // a root below the line
  if (names.length === 1 && same(letters(a), names)) {
    const [p, q] = [polyOf(a, names[0]), polyOf(b, names[0])];
    if (p && q && polyGcd(p, q).length > 1) return false;
  } else if (letters(a).length) {
    const shared = (n) => [a, b].every((v) => (coefficients(v, n) || [])[0]?.key === '0');
    if (names.some(shared)) return false;
  }
  return isSimplest(t[1]) && isSimplest(t[2]);
}

function isExpanded(t) {
  const [kind] = t;
  const isSum = (x) => fromTree(x).kind === '+';
  if (kind === 'pow' && isSum(t[1])) return false;
  if (kind === 'mul' && t.slice(1).some(isSum)) return false;
  if (kind === 'div' && isSum(t[1]) && isExpanded(t[1])) return isSimplest(t);
  if (['rel', 'add', 'neg', 'mul', 'seq', 'or', 'group'].includes(kind)) return isSimplest(t) && kids(t).every(isExpanded);
  return isSimplest(t);
}

function factorsOf(t) {
  if (t[0] === 'mul') return t.slice(1).flatMap(factorsOf);
  if (t[0] === 'neg') return [['num', '-1'], ...factorsOf(t[1])];
  if (t[0] === 'pow' && (wholeOf(t[2]) ?? 0n) > 0n) return factorsOf(t[1]);
  return [t];
}

/** A product of factors that can't be split further, with every common number in front. */
function isFactored(t) {
  if (t[0] === 'rel') return t.slice(2).every(isFactored);
  if (t[0] === 'div') return isFactored(t[1]) && isFactored(t[2]);
  return factorsOf(t).every((f) => {
    if (f[1] === '-1') return true;
    const v = fromTree(f);
    if (v.kind !== '+') return true;
    if (!content(v).is(1)) return false;
    const names = letters(v);
    if (names.length !== 1) return !names.some((n) => (coefficients(v, n) || [])[0]?.key === '0') && factor(v).kind === '+';
    const p = polyOf(v, names[0]);
    if (!p) return true;
    const [, fs] = factorPoly(p);
    return fs.length === 1 && fs[0][1] === 1;
  });
}

/** `4.2*10^-4`: a decimal from 1 up to 10, times a power of ten. */
function isScientific(t) {
  const [kind, a, b] = t;
  if (kind === 'rel') return a === '=' && t.slice(2).some(isScientific);
  if (kind === 'neg') return isScientific(a);
  if (kind === 'mul' && t.length === 3) return a[0] === 'num' && Q.parse(a[1]).cmp(new Q(1n)) >= 0 && Q.parse(a[1]).cmp(new Q(10n)) < 0 && isScientific(b);
  return kind === 'pow' && same(a, ['num', '10']) && wholeOf(b) !== null;
}

const isLog = (t) => t[0] === 'call' && (t[1] === 'ln' || t[1] === 'log');

const WAVES = new Set(['sin', 'cos', 'tan', 'sec', 'csc', 'cot']);
/** How many functions of an angle are written down. */
const waves = (t) => Number(t[0] === 'call' && WAVES.has(t[1])) + kids(t).reduce((n, x) => n + waves(x), 0);
const isWave = (t) => t[0] === 'call' && WAVES.has(t[1]) && letters(fromTree(t)).length > 0;
const hasWave = (t) => isWave(t) || kids(t).some(hasWave);

/** One logarithm, or one function of an angle with a number in front. */
function isJoined(t) {
  const [kind] = t;
  if (kind === 'neg') return isJoined(t[1]) && hasWave(t);
  if (kind === 'mul' || kind === 'div') {
    const waves = kids(t).filter(hasWave);
    const others = kids(t).filter((x) => !hasWave(x));
    return waves.length === 1 && isJoined(waves[0]) && (kind === 'mul' || hasWave(t[1])) && !others.some((x) => letters(fromTree(x)).length);
  }
  return isLog(t) || isWave(t);
}

/**
 * Nothing is left to take apart. No logarithm holds a product, a quotient, a power or a root, and none has a value of its own,
 * such as `log(100)`. No two functions of an angle are multiplied or divided, and none is raised to a power.
 */
function isSplit(t) {
  if (isWave(t)) return true;
  const [kind, a, b] = t;
  if ((kind === 'mul' || kind === 'div') && kids(t).filter(hasWave).length > 1) return false;
  if ((kind === 'div' && hasWave(b)) || (kind === 'pow' && hasWave(a))) return false;
  if (!isLog(t)) return kids(t).every(isSplit);
  const inside = fromTree(t[2]);
  return inside.kind !== '*' && inside.kind !== '^' && !(inside.kind === 'n' && !inside.q.isInt) && fromTree(t).kind === 'f';
}

/** What is added up at the top of a tree. */
function terms(t) {
  if (t[0] === 'add') return kids(t).flatMap(terms);
  return t[0] === 'neg' ? terms(t[1]) : [t];
}

/** Partial fractions: each bottom is a factor or a power of one, and each top has a smaller degree than the factor. */
function isApart(t) {
  if (t[0] === 'rel') return t.slice(2).every(isApart);
  return terms(t).every((term) => {
    const [top, low] = asFraction(fromTree(term));
    const names = letters(low);
    if (names.length !== 1) return true;
    const [p, q] = [top, low].map((e) => polyOf(e, names[0]));
    if (!p || !q) return true;
    const [, factors] = factorPoly(q);
    return factors.length < 2 && p.length < factors[0][0].length;
  });
}

/** Whether an identity makes it shorter, such as `1 - sin(x)^2`. */
function isLonger(t) {
  if (['rel', 'or', 'and', 'seq', 'group', 'pm'].includes(t[0])) return kids(t).some(isLonger);
  const e = fromTree(t);
  const short = simplify(e);
  return size(short) < size(e) || waves(treeOf(short)) < waves(t);
}

/** Whether a tree is written in `form` (one of FORMS in ../matching.js). */
export function inForm(t, form) {
  if (form === 'simplest') return isSimplest(t) && !(hasWave(t) && isLonger(t));
  if (form === 'expanded') return isExpanded(t);
  if (form === 'scientific') return isScientific(t);
  if (form === 'split') return isSplit(t) && (['group', 'seq', 'or'].includes(t[0]) || isApart(t));
  if (form === 'joined') return isJoined(t);
  if (form === 'general') return terms(t).some((x) => same(x, ['sym', 'C']));
  if (form === 'inside') return isInside(t);
  return form !== 'factored' || isFactored(t);
}

const lower = (t) => (t[0] === 'sym' ? ['sym', t[1].toLowerCase()] : t.map((x) => (Array.isArray(x) ? lower(x) : x)));
const hasCapital = (t) => (t[0] === 'sym' ? t[1] !== t[1].toLowerCase() : kids(t).some(hasCapital));
const wantsList = (t) => ['seq', 'group', 'or'].includes(t[0]) || (t[0] === 'rel' && t.slice(2).some(wantsList));

/** `f(x) =`, `f(3) =`, `f(g(x)) =` or `f^-1(x) =` in front of an answer. */
const NAMED =
  /^\s*[fghFGH]\s*(?:\^\s*\(?\s*-\s*1\s*\)?|\u207b\u00b9)?\s*\(\s*(?:[a-z]|-?\s*[0-9.]+(?:\/[0-9]+)?|[fgh]\s*\(\s*(?:[a-z]|-?\s*[0-9.]+(?:\/[0-9]+)?)\s*\))\s*\)\s*=(?!=)/;
const unnamed = (text) => (typeof text === 'string' ? text.replace(NAMED, '') : text);

/**
 * Two antiderivatives: `right` when their slopes agree and the typed one has a constant of any name, `form` without one.
 * So `ln(5x) + c` is `ln(x) + C`.
 */
function general(got, want) {
  const reads = [got, want].map((t) => read(lower(t)));
  if (reads.some((r) => r.kind !== 'values' || r.data.length !== 1)) return 'wrong';
  const [a, b] = reads.map((r) => r.data[0]);
  const names = letters(sub(b, sym('c')));
  const extra = letters(a).filter((n) => !names.includes(n));
  if (extra.length > 1 || names.some((x) => !sameValue(diff(a, x), diff(b, x)))) return 'wrong';
  if (!extra.length) return 'form';
  return letters(diff(a, extra[0])).length ? 'wrong' : 'right';
}

const hasLogic = (t) => LOGIC.includes(t[0]) && (t[0] !== 'or' || t.slice(1).some(hasLogic));

/** Whether two answers are compared as statements that are true or false. `a or b` alone is a choice of two values. */
const isStatement = (got, want) => isLogic(got) && isLogic(want) && (hasLogic(got) || hasLogic(want));

/** `right`, `form` or `wrong`. Throws a MathSyntaxError when `typed` can't be read. */
export function checkAnswer(typed, accepted, form = 'any', tolerance = 0) {
  const want = parse(unnamed(accepted));
  let got = parse(unnamed(typed), undefined, { thousands: !wantsList(want) });
  if (!hasCapital(want)) got = lower(got);
  try {
    if (form === 'general') return general(got, want);
    if (isStatement(got, want)) {
      if (!sameStatement(got, want)) return 'wrong';
      return inForm(got, form) ? 'right' : 'form';
    }
    if (!matches(read(got), read(want), tolerance)) return 'wrong';
    return inForm(got, form) ? 'right' : 'form';
  } catch (err) {
    onlyThese(err, MathDomainError); // such as 1/0: readable, and never the answer
    return 'wrong';
  }
}

/** The best of `checkAnswer` over several accepted answers. */
export function bestCheck(typed, accept, form = 'any', tolerance = 0) {
  let best = 'wrong';
  let trouble = null;
  for (const a of accept) {
    try {
      const found = checkAnswer(typed, a, form, tolerance);
      if (found === 'right') return found;
      if (found === 'form') best = found;
    } catch (err) {
      onlyThese(err, MathError);
      trouble = err;
    }
  }
  if (trouble && best === 'wrong') throw trouble;
  return best;
}

const NOT_YET = {
  simplest: 'is not in its simplest form',
  expanded: 'is not multiplied out',
  factored: 'is not fully factored',
  scientific: 'is not in scientific notation',
  split: 'can still be taken apart',
  joined: 'is not written as one function',
  general: 'needs + C',
  inside: 'has a not in front of a bracket, or an arrow',
};

/** Why an accepted answer can't be used in a question, or null. The same words in Python and JavaScript. */
export function answerProblem(accepted, form = 'any') {
  try {
    const t = parse(unnamed(accepted));
    if (!(hasLogic(t) && isLogic(t))) read(t);
    return inForm(t, form) ? null : NOT_YET[form];
  } catch (err) {
    onlyThese(err, MathError);
    return `can't be read as math: ${err.message}`;
  }
}

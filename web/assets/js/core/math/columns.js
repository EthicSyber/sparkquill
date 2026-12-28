/**
 * Adding, subtracting, multiplying and dividing by hand: digit by digit, with
 * everything that is carried over. Mirrors src/sparkquill/mathkit/columns.py.
 * The functions for the tools give back [value, steps, note, table], and all
 * numbers are BigInt.
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import { is, plus } from './data.js';
import { absBig } from './rational.js';
import { times, w } from './wholes.js';

const MAX_DIGITS = 15;
const MAX_LINES = 12; // so many numbers in one sum
const MAX_OPERATIONS = 30;
const LIMIT = 10n ** BigInt(MAX_DIGITS);
const PLACES = [
  ...['ones', 'tens', 'hundreds', 'thousands', 'ten thousands', 'hundred thousands', 'millions', 'ten millions', 'hundred millions'],
  ...['billions', 'ten billions', 'hundred billions', 'trillions', 'ten trillions', 'hundred trillions'],
];
const SMALL = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const GROUPS = ['', 'thousand', 'million', 'billion', 'trillion'];

function checked(n) {
  if (n < 0n) throw new MathDomainError('This works with whole numbers from 0 up.');
  if (n >= LIMIT) throw new MathLimitError(`This works for numbers with up to ${MAX_DIGITS} digits.`);
  return n;
}

/** The digits, the ones first. */
const digits = (n) => [...String(n)].reverse().map(Number);
const upper = (text) => text[0].toUpperCase() + text.slice(1);
const named = (place) => (place < PLACES.length ? upper(PLACES[place]) : `Place ${place + 1}`);
const one = (place) => PLACES[place].replace(/s$/, '');
/** The value of a place, for the head of a table: 1000, and 10^6 from there on. */
const short = (n) => (n < 6 ? String(10 ** n) : `10^${n}`);
const ten = (n) => 10n ** BigInt(n);

function cells(n, width) {
  const text = [...String(n)];
  return [...Array(width - text.length).fill(''), ...text];
}

// --- what the digits are worth ----------------------------------------------

/** What each digit of a number is worth. */
export function places(n) {
  const ds = digits(checked(n));
  const worth = ds.map((d, i) => [BigInt(d) * ten(i), d, i]).reverse();
  const steps = worth.map(([v, d, i]) => [d ? `${named(i)}: the ${d} is worth ${v}.` : `${named(i)}: the 0 is worth nothing, but it holds the place.`]);
  const parts = worth.filter(([, d]) => d).map(([v]) => w(v));
  const table = { head: ['Digit', 'Place', 'Worth'], rows: worth.map(([v, d, i]) => [String(d), PLACES[i], String(v)]) };
  return [plus(parts.length ? parts : [w(0n)]), steps, ds.length < 4 ? '' : `In words: ${said(n)}.`, table];
}

function said(n) {
  if (n >= 1000n) {
    const parts = [];
    for (let i = 0; n; i += 1) {
      if (n % 1000n) parts.unshift(`${said(n % 1000n)} ${GROUPS[i]}`.trim());
      n /= 1000n;
    }
    return parts.join(' ');
  }
  const v = Number(n);
  if (v < 20) return SMALL[v];
  if (v < 100) return TENS[Math.floor(v / 10)] + (v % 10 ? `-${SMALL[v % 10]}` : '');
  return `${SMALL[Math.floor(v / 100)]} hundred${v % 100 ? ` ${said(BigInt(v % 100))}` : ''}`;
}

/** A number in words. */
export function words(n) {
  checked(n);
  const steps = [];
  let left = n;
  for (let i = 0; n >= 1000n && left; i += 1) {
    const group = i ? ` ${GROUPS[i]}` : '';
    if (left % 1000n) steps.unshift([`${left % 1000n}${group}: ${said(left % 1000n)}${group}.`]);
    left /= 1000n;
  }
  return [['word', said(n)], steps.length ? [['Make groups of three digits, starting at the right.'], ...steps] : []];
}

/** Which of two numbers is larger, and which digit decides it. */
export function compare(a, b) {
  const [x, y] = [digits(checked(a)), digits(checked(b))];
  const many = `${x.length} digit${x.length > 1 ? 's' : ''}`;
  const value = ['rel', a < b ? '<' : a > b ? '>' : '=', w(a), w(b)];
  if (x.length !== y.length) return [value, [[`${a} has ${many}, and ${b} has ${y.length}. The number with more digits is larger.`]]];
  if (a === b) return [value, [['All the digits are the same.']]];
  const i = x.findLastIndex((d, k) => d !== y[k]);
  const same = i < x.length - 1 ? ' The digits before them are the same.' : '';
  return [
    value,
    [
      [`Both have ${many}, so compare them from the left.`],
      [`${named(i)}: ${x[i]} is ${x[i] < y[i] ? 'less' : 'more'} than ${y[i]}, and that decides it.${same}`],
    ],
  ];
}

/** A number rounded to a multiple of 10, 100 or any other unit. A number in the middle goes up. */
export function nearest(n, unit) {
  checked(n);
  if (unit < 1n) throw new MathDomainError('Round to 10, 100 or another number above 0.');
  const low = (n / unit) * unit;
  const high = low + unit;
  if (low === n) return [n, [[`${n} is a multiple of ${unit} already.`]]];
  const half = `${(low + high) / 2n}${unit % 2n ? '.5' : ''}`;
  const twice = 2n * (n - low);
  const best = twice >= unit ? high : low;
  const where = twice === unit ? 'exactly in the middle, and that goes up' : `${twice > unit ? 'above' : 'below'} the middle, so ${best} is closer`;
  return [best, [[`${n} is between ${low} and ${high}.`], [`The middle is ${half}. ${n} is ${where}.`]]];
}

// --- in columns -------------------------------------------------------------

const grid = (width, rows) => ({
  head: ['', ...Array.from({ length: width }, (_, i) => short(width - 1 - i))],
  rows: rows.map(([name, row]) => [name, ...row]),
});

/** A sum in columns. */
function addUp(ns) {
  if (ns.length > MAX_LINES) throw new MathLimitError(`At most ${MAX_LINES} numbers can stand in the columns.`);
  const all = ns.map(checked).reduce((a, b) => a + b, 0n);
  const width = String(all).length;
  const lines = ns.map(digits);
  const longest = Math.max(...lines.map((d) => d.length));
  const [steps, carried] = [[], []];
  let carry = 0;
  for (let i = 0; i < longest; i += 1) {
    const column = lines.filter((d) => i < d.length).map((d) => d[i]);
    if (carry) column.push(carry);
    const s = column.reduce((a, b) => a + b, 0);
    carried.push(carry ? String(carry) : '');
    carry = Math.floor(s / 10);
    const next = carry && i + 1 < longest ? ` Write ${s % 10} and carry ${carry}.` : '';
    steps.push([`${named(i)}: ${column.length > 1 ? `${column.join(' + ')} = ` : ''}${s}.${next}`]);
  }
  const above = carried.some(Boolean) ? [['carried', [...Array(width - carried.length).fill(''), ...carried.reverse()]]] : [];
  return [all, steps, '', grid(width, [...above, ...ns.map((n, k) => [k ? '+' : '', cells(n, width)]), ['=', cells(all, width)]])];
}

/** A difference in columns. */
function takeAway(a, b) {
  checked(a);
  checked(b);
  const turned = a < b;
  if (turned) [a, b] = [b, a];
  const steps = turned ? [[`${a} is the larger number, so take ${b} away from ${a}, and put a minus in front at the end.`]] : [];
  const [x, y] = [digits(a), digits(b)];
  let lent = 0;
  const tops = x.map((p, i) => {
    const q = y[i] ?? 0;
    const have = p - lent;
    const need = have < q;
    const now = have + (need ? 10 : 0);
    const stays = `${p} gave 1 away, so ${have} stays.`;
    let how = lent ? stays : '';
    if (have < 0) how = `0 has nothing to give, so take 1 ${one(i + 1)}. That makes 10, 1 of them is given away, and 9 stays.`;
    else if (need) how = `${lent ? `${stays} That's` : `${p} is`} less than ${q}, so take 1 ${one(i + 1)}, which makes ${now}.`;
    if (q || !lent) how += ` ${now} - ${q} = ${now - q}.`;
    steps.push([`${named(i)}: ${how.trim()}`]);
    lent = Number(need);
    return now;
  });
  const width = x.length;
  const regrouped = tops.some((v, i) => v !== x[i]) ? [['regrouped', tops.reverse().map(String)]] : [];
  const rows = [['', cells(a, width)], ...regrouped, ['-', cells(b, width)], ['=', cells(a - b, width)]];
  return [turned ? b - a : a - b, steps, `Check: ${a - b} + ${b} = ${a}.`, grid(width, rows)];
}

/** How a number is multiplied by one digit, from the ones on. */
function rowOf(a, d) {
  let carry = 0;
  const ds = digits(a);
  return ds
    .map((p, i) => {
      const v = p * d + carry;
      const text = `${p} * ${d}${carry ? ` + ${carry}` : ''} = ${v}`;
      carry = Math.floor(v / 10);
      return carry && i + 1 < ds.length ? `${text}, write ${v % 10}, carry ${carry}` : text;
    })
    .join('; ');
}

function productLimit(a, b) {
  if (checked(a) * checked(b) >= LIMIT) throw new MathLimitError(`This works for products with up to ${MAX_DIGITS} digits.`);
}

/** A product in columns, one line for each digit of the second number. */
function multiply(a, b) {
  productLimit(a, b);
  if (String(a).length < String(b).length) [a, b] = [b, a];
  const all = a * b;
  const width = Math.max(...[all, a, b].map((n) => String(n).length));
  const [steps, lines] = [[], []];
  digits(b).forEach((d, i) => {
    if (!d) return;
    const line = a * BigInt(d) * ten(i);
    lines.push(line);
    const then = i ? ` The ${d} stands for ${BigInt(d) * ten(i)}, so write ${i} zero${i > 1 ? 's' : ''} at the end: ${line}.` : '';
    steps.push([`Times ${d}: ${rowOf(a, d)}. That's ${a * BigInt(d)}.${then}`]);
  });
  const several = lines.length > 1;
  if (several) steps.push(['Add the lines.', is(plus(lines.map(w)), w(all))]);
  const between = several ? lines.map((v, k) => [k ? '+' : '', cells(v, width)]) : [];
  return [all, steps, '', grid(width, [['', cells(a, width)], ['*', cells(b, width)], ...between, ['=', cells(all, width)]])];
}

/** A product as the area of a rectangle that is cut at the tens, hundreds and so on. */
export function boxes(a, b) {
  productLimit(a, b);
  const [top, side] = [a, b].map((n) => {
    const parts = digits(n)
      .map((d, i) => BigInt(d) * ten(i))
      .filter(Boolean)
      .reverse();
    return parts.length ? parts : [0n];
  });
  const sum = (ns) => plus(ns.map(w));
  const rows = side.map((y) => top.map((x) => x * y));
  const steps = side.map((y, k) => [`The ${side.length > 1 ? 'row' : 'boxes'} for ${y}:`, is(['mul', w(y), sum(top)], sum(rows[k]))]);
  if (top.length + side.length > 2) steps.unshift(['Cut both numbers at their places.', is(['mul', w(a), w(b)], ['mul', sum(top), sum(side)])]);
  if (top.length * side.length > 1) steps.push(['Add all the boxes.', is(sum(rows.flat()), w(a * b))]);
  return [a * b, steps, '', { head: ['', ...top.map(String)], rows: side.map((y, k) => [y, ...rows[k]].map(String)) }];
}

/** A division by hand, digit by digit, with what is left over at the end. */
export function longDivision(a, b) {
  checked(a);
  checked(b);
  if (!b) throw new MathDomainError("You can't divide by 0.");
  const text = String(a);
  let at = 1;
  while (at < text.length && BigInt(text.slice(0, at)) < b) at += 1;
  let now = BigInt(text.slice(0, at));
  const [steps, rows] = [[], []];
  for (;;) {
    const q = now / b;
    const goes = !q ? "doesn't fit" : q === 1n ? 'goes in once' : `goes in ${q} times`;
    const then = q ? ` Take away ${q * b}, and ${now % b} is left.` : ` Write 0, and ${now} is left.`;
    steps.push([`How often does ${b} go into ${now}? It ${goes}.${then}`]);
    rows.push([now, q, q * b, now % b].map(String));
    now %= b;
    if (at === text.length) break;
    now = now * 10n + BigInt(text[at]);
    steps.push([`Bring down the next digit, ${text[at]}: ${now}.`]);
    at += 1;
  }
  const q = a / b;
  if (now) steps.push(['Check: multiply back and add the rest.', is(['add', ['mul', w(q), w(b)], w(now)], w(a))]);
  else steps.push(['Check: multiply back.', is(q ? times(w(q), w(b)) : w(0n), w(a))]);
  return [now ? ['word', `${q} rest ${now}`] : q, steps, '', { head: ['You have', `${b} goes in`, 'Take away', 'Left'], rows }];
}

// --- what comes first -------------------------------------------------------

const isWhole = (t) => t[0] === 'num' && /^\d+$/.test(t[1]);

/** The whole number that a tree is, if it is one already. */
function valueOf(t) {
  if (isWhole(t)) return BigInt(t[1]);
  return t[0] === 'neg' && isWhole(t[1]) ? -BigInt(t[1][1]) : null;
}

const WORK = { mul: ['Multiply', '·'], div: ['Divide', '÷'], pow: ['Take the power', '^'] };

/** One operation with two whole numbers, or null if it can't be done with whole numbers. */
function operate(kind, a, b) {
  if (kind === 'mul') return a * b;
  if (kind === 'div') {
    if (!b) throw new MathDomainError("You can't divide by zero.");
    return a % b ? null : a / b;
  }
  if (b < 0n || (!a && !b) || b * BigInt(String(absBig(a)).length) > BigInt(4 * MAX_DIGITS)) return null;
  return a ** b;
}

const replaced = (parts, i, t) => parts.map((x, k) => (k === i ? t : x));

function firstInSum(parts) {
  const minus = parts.map((x) => x[0] === 'neg');
  const shown = parts.map((x, i) => (minus[i] ? x[1] : x));
  const open = shown.findIndex((x) => valueOf(x) === null);
  if (open >= 0) {
    const found = workOut(shown[open]);
    if (!found) return null;
    return [['add', ...replaced(parts, open, minus[open] ? ['neg', found[0]] : found[0])], ...found.slice(1)];
  }
  const a = minus[0] ? -valueOf(shown[0]) : valueOf(shown[0]);
  const b = valueOf(shown[1]);
  const out = minus[1] ? a - b : a + b;
  const next = parts.length === 2 ? w(out) : ['add', w(out), ...parts.slice(2)];
  return [next, [minus[1] ? 'Subtract' : 'Add', a, minus[1] ? '-' : '+', b, out], ''];
}

/** Where a part of a product, a fraction or a power stands, if that says why it comes first. */
function placeOf(kind, part, i) {
  if (!['add', 'mul', 'div'].includes(part[0])) return '';
  if (kind === 'div') return i ? 'Below the bar' : 'Above the bar';
  return part[0] === 'add' || kind === 'pow' ? 'In the brackets' : '';
}

/** The first operation that can be done in a tree, from the left: the tree after it, what was done, and where. Null if it can't be done with whole numbers. */
function workOut(t) {
  const [kind, ...parts] = t;
  if (kind === 'add') return firstInSum(parts);
  if (kind === 'neg') {
    const found = workOut(parts[0]);
    return found && [['neg', found[0]], ...found.slice(1)];
  }
  if (!WORK[kind]) return null;
  const open = parts.findIndex((x) => valueOf(x) === null);
  if (open >= 0) {
    const found = workOut(parts[open]);
    return found && [[kind, ...replaced(parts, open, found[0])], found[1], found[2] || placeOf(kind, parts[open], open)];
  }
  const [a, b] = parts.map(valueOf);
  const out = operate(kind, a, b);
  if (out === null || absBig(out) >= LIMIT * LIMIT) return null;
  const [name, sign] = WORK[kind];
  return [parts.length === 2 ? w(out) : [kind, w(out), ...parts.slice(2)], [name, a, sign, b, out], ''];
}

const lower = (text) => text[0].toLowerCase() + text.slice(1);

/** The steps of a calculation with whole numbers, one operation at a time. Null if it has only one operation, or doesn't stay whole. */
export function inOrder(start) {
  const steps = [];
  for (let t = start; valueOf(t) === null;) {
    const found = steps.length < MAX_OPERATIONS ? workOut(t) : null;
    if (!found) return null;
    const [next, [name, a, sign, b, out], where] = found;
    const isPower = sign === '^';
    const shown = `${a < 0n && isPower ? `(${a})` : a}${isPower ? '^' : ` ${sign} `}${b < 0n ? `(${b})` : b}`;
    steps.push([`${where ? `${where}, ${lower(name)}` : name}: ${shown} = ${out}.`, steps.length ? next : is(start, next)]);
    t = next;
  }
  return steps.length > 1 ? steps : null;
}

/** A calculation, one operation at a time, in the right order. */
export function bysteps(t) {
  const steps = inOrder(t);
  if (!steps) {
    throw new MathSyntaxError('This needs a calculation with whole numbers and at least two operations.', { hint: 'Try 20 - 2*(1 + 3)^2/4.' });
  }
  return [steps.at(-1)[1], steps];
}

/** A sum, a difference or a product as it's written by hand, one number under the other. */
export function column(t) {
  const [kind, ...parts] = t;
  const minus = parts.map((x) => x[0] === 'neg');
  const ns = ['add', 'mul', 'div'].includes(kind) ? parts.map((x) => valueOf(x[0] === 'neg' ? x[1] : x)) : [];
  if (!ns.length || ns.some((n) => n === null || n < 0n)) {
    throw new MathSyntaxError('This needs whole numbers with one sign between them.', { hint: 'Try 347 + 586, 1000 - 347 or 47 * 36.' });
  }
  if (kind === 'div') return longDivision(...ns);
  if (kind === 'add' && !minus.includes(true)) return addUp(ns);
  if (ns.length === 2 && !minus[0] && minus[1] === (kind === 'add')) return kind === 'add' ? takeAway(...ns) : multiply(...ns);
  throw new MathSyntaxError('Only a sum can have more than two numbers here.', { hint: 'Do one step after the other.' });
}

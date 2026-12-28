/**
 * Statements that are true or false: truth tables, equivalent statements, what
 * follows from what, and proofs by induction. Mirrors
 * src/sparkquill/mathkit/logic.py. A statement is a tree whose letters are true
 * or false. What a tool uses gives back [value, steps, note, table].
 */
import { MathLimitError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { simplify } from './algebra.js';
import { ONE, add, fn, letters, mul, num, sameValue, subs, sym, treeOf } from './expr.js';
import { same, toText } from './syntax.js';

export const LOGIC = Object.freeze(['and', 'or', 'not', 'imp', 'iff']);
export const MAX_TRIES = 5000;
const MAX_LETTERS = 6;
const MAX_SHORT = 4; // letters in a statement that is made as short as possible
const MAX_PARTS = 6; // columns of a truth table for the parts of a statement
export const TRUE = Object.freeze(['word', 'true']);
export const FALSE = Object.freeze(['word', 'false']);
const NOT_LOGIC = 'Logic uses letters with and, or, not, -> and <->.';
const OPPOSITE = { '=': '!=', '!=': '=', '<': '>=', '>=': '<', '>': '<=', '<=': '>' };

const isWord = (t) => t[0] === 'word' && (t[1] === 'true' || t[1] === 'false');
const kids = (t) => t.slice(1);
const replaced = (list, at, v) => list.map((x, i) => (i === at ? v : x));

// --- reading a statement ----------------------------------------------------

export function namesIn(t) {
  if (t[0] === 'sym') return [t[1]];
  if (isWord(t)) return [];
  if (!LOGIC.includes(t[0])) {
    throw new MathSyntaxError(NOT_LOGIC, t[0] === 'const' ? { hint: 'The letters e and i are numbers in math, so take other ones.' } : {});
  }
  return kids(t).flatMap(namesIn);
}

/** Whether a tree can be read as a statement with letters. */
export const isLogic = (t) => t[0] === 'sym' || isWord(t) || (LOGIC.includes(t[0]) && kids(t).every(isLogic));

export function truth(t, env) {
  if (t[0] === 'sym') return env[t[1]];
  if (t[0] === 'word') return t[1] === 'true';
  const vs = kids(t).map((x) => truth(x, env));
  switch (t[0]) {
    case 'and':
      return vs.every(Boolean);
    case 'or':
      return vs.some(Boolean);
    case 'not':
      return !vs[0];
    case 'imp':
      return !vs[0] || vs[1];
    default:
      return vs[0] === vs[1];
  }
}

/** The letters, and every way to make them true or false. */
export function cases(ts, most = MAX_LETTERS) {
  const names = [...new Set(ts.flatMap(namesIn))].sort();
  if (names.length > most) throw new MathLimitError(`${most === MAX_LETTERS ? 'A truth table' : 'This'} can have at most ${most} letters.`);
  const line = (k) => Object.fromEntries(names.map((n, i) => [n, !((k >> (names.length - 1 - i)) & 1)]));
  return [names, Array.from({ length: 2 ** names.length }, (_, k) => line(k))];
}

export const sameStatement = (a, b) => cases([a, b])[1].every((env) => truth(a, env) === truth(b, env));

/** Whether there are no arrows, and `not` only stands right in front of a letter. */
export function isInside(t) {
  if (t[0] === 'not') return t[1][0] === 'sym';
  return t[0] !== 'imp' && t[0] !== 'iff' && kids(t).filter(Array.isArray).every(isInside);
}

const mark = (v) => (v ? 'T' : 'F');
const tableFor = (names, rows, ...ts) => ({
  head: [...names, ...ts.map(toText)],
  rows: rows.map((env) => [...names.map((n) => mark(env[n])), ...ts.map((t) => mark(truth(t, env)))]),
});
const listed = (words) => (words.length === 1 ? words[0] : `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`);
const inWords = (env) => listed(Object.entries(env).map(([n, v]) => `${n} is ${v ? 'true' : 'false'}`));
const joined = (kind, parts) => (parts.length === 1 ? parts[0] : [kind, ...parts]);
const inRows = (n) => (n === 1 ? 'one row' : `${n} rows`);

// --- truth tables -----------------------------------------------------------

/** The parts of a statement that aren't single letters, the innermost first. */
function partsIn(t) {
  if (!LOGIC.includes(t[0])) return [];
  const out = [];
  for (const p of [...kids(t).flatMap(partsIn), t]) if (!out.some((q) => same(p, q))) out.push(p);
  return out;
}

export function tableOf(t) {
  const [names, rows] = cases([t]);
  const ends = rows.map((env) => truth(t, env));
  const parts = partsIn(t);
  const hits = ends.filter(Boolean).length;
  let note = `It is true in ${hits} of ${ends.length} rows.`;
  if (hits === ends.length) note = 'It is always true (a tautology).';
  else if (!hits) note = 'It is never true (a contradiction).';
  return [t, [], note, tableFor(names, rows, ...(parts.length > 1 && parts.length <= MAX_PARTS ? parts : [t]))];
}

export function equiv(a, b) {
  const [names, rows] = cases([a, b]);
  const apart = rows.find((env) => truth(a, env) !== truth(b, env));
  return [!apart, [], apart ? `They differ if ${inWords(apart)}.` : 'They agree in every row.', tableFor(names, rows, a, b)];
}

/** The letters of a row, with `not` in front of the ones that are false, or of the ones that are true. */
const lettersOf = (env, flip = false) => Object.entries(env).map(([n, v]) => (v === flip ? ['not', ['sym', n]] : ['sym', n]));
const allRows = (envs) =>
  joined(
    'or',
    envs.map((env) => joined('and', lettersOf(env))),
  );

/** Every way to make all the statements true. */
export function satisfy(...ts) {
  const [names, rows] = cases(ts);
  const good = rows.filter((env) => ts.every((t) => truth(t, env)));
  const each = ts.length === 1 ? 'it' : 'all of them';
  if (!names.length || good.length === rows.length) {
    return [good.length > 0, [], good.length ? `Every row makes ${each} true.` : `Nothing makes ${each} true.`, null];
  }
  if (!good.length) return [['word', 'no solution'], [], `No row makes ${each} true.`, null];
  const note = good.length === 1 ? `Only one row makes ${each} true.` : `${good.length} of ${rows.length} rows make ${each} true.`;
  return [allRows(good), [], note, tableFor(names, good, ...ts)];
}

export function dnf(t) {
  const [names, rows] = cases([t]);
  const good = rows.filter((env) => truth(t, env));
  if (!good.length || !names.length) return [good.length > 0, [], good.length ? 'It is always true.' : 'It is never true.', null];
  const out = allRows(good);
  const steps = [
    [`It's true in ${inRows(good.length)} of its truth table.`, null],
    ['Describe each of these rows with and, and join them with or.', out],
  ];
  return [out, steps, 'This is the disjunctive normal form.', tableFor(names, rows, t)];
}

export function cnf(t) {
  const [names, rows] = cases([t]);
  const bad = rows.filter((env) => !truth(t, env));
  if (!bad.length || !names.length) return [!bad.length, [], bad.length ? 'It is never true.' : 'It is always true.', null];
  const out = joined(
    'and',
    bad.map((env) => joined('or', lettersOf(env, true))),
  );
  const steps = [
    [`It's false in ${inRows(bad.length)} of its truth table.`, null],
    ['Rule out each of these rows: at least one letter has to be different. Join them with and.', out],
  ];
  return [out, steps, 'This is the conjunctive normal form.', tableFor(names, rows, t)];
}

/** Every group of rows that can be described with as few letters as possible. null stands for a letter that doesn't matter. */
function merged(rows) {
  let now = rows;
  const out = [];
  while (now.length) {
    const used = new Set();
    const after = [];
    for (const [i, a] of now.entries()) {
      for (const b of now.slice(i + 1)) {
        const apart = [...a.keys()].filter((k) => a[k] !== b[k]);
        if (apart.length !== 1 || a[apart[0]] === null || b[apart[0]] === null) continue;
        used.add(a).add(b);
        const both = replaced(a, apart[0], null);
        if (!after.some((r) => same(r, both))) after.push(both);
      }
    }
    out.push(...now.filter((r) => !used.has(r)));
    now = after;
  }
  return out;
}

function* choices(items, count, from = 0) {
  if (!count) yield [];
  else for (let i = from; i <= items.length - count; i += 1) for (const rest of choices(items, count - 1, i + 1)) yield [items[i], ...rest];
}

/** As few groups as cover all the rows, and among those the ones with the fewest letters. */
function fewest(groups, good) {
  const covers = (g, k) => g.every((v, i) => v === null || v === k[i]);
  const size = (chosen) => chosen.flat().filter((v) => v !== null).length;
  for (let count = 1; ; count += 1) {
    let best = null;
    for (const c of choices(groups, count)) {
      if (good.every((k) => c.some((g) => covers(g, k))) && (!best || size(c) < size(best))) best = c;
    }
    if (best) return best;
  }
}

/** The shortest statement with only and, or and not that joins groups of rows with or. */
export function minimize(t) {
  const [names, rows] = cases([t], MAX_SHORT);
  const good = rows.filter((env) => truth(t, env)).map((env) => names.map((n) => env[n]));
  if (!good.length || good.length === rows.length) return [good.length > 0, [], good.length ? 'It is always true.' : 'It is never true.', null];
  const named = (g) => Object.fromEntries(names.map((n, i) => [n, g[i]]).filter(([, v]) => v !== null));
  const out = allRows(fewest(merged(good), good).map(named));
  const steps = [
    ["Describe each row where it's true.", allRows(good.map(named))],
    ["If two groups differ in one letter only, this letter doesn't matter there. Keep as few groups as you need for all the rows.", out],
  ];
  return [out, steps, '', tableFor(names, rows, t, out)];
}

// --- moving a not inside ----------------------------------------------------

const nots = (ts) => ts.map((p) => ['not', p]);

/** What `not` in front of `x` becomes, and why. */
function opposite(x) {
  const [kind, ...parts] = x;
  switch (kind) {
    case 'not':
      return [parts[0], 'Two nots cancel each other.'];
    case 'and':
      return [['or', ...nots(parts)], 'Not all of them: at least one is false. So and becomes or.'];
    case 'or':
      return [['and', ...nots(parts)], 'Not even one of them: all are false. So or becomes and.'];
    case 'imp':
      return [['and', parts[0], ['not', parts[1]]], "An arrow is false in one case only: the first part is true, and the second one isn't."];
    case 'iff':
      return [['iff', parts[0], ['not', parts[1]]], "They don't agree, so one agrees with the opposite of the other."];
    case 'word':
      return [parts[0] === 'true' ? FALSE : TRUE, 'The opposite of true is false.'];
    case 'rel':
      if (parts[0].includes(' ')) return null;
      return [['rel', OPPOSITE[parts[0]], ...parts.slice(1)], 'Turn the sign around. An equals sign changes sides, too.'];
    default:
      return null;
  }
}

/** The first `not` from outside that can move further in: the new tree and what was done. */
function push(t) {
  if (t[0] === 'not') return opposite(t[1]);
  if (!LOGIC.includes(t[0])) return null;
  for (let k = 1; k < t.length; k += 1) {
    const found = push(t[k]);
    if (found) return [replaced(t, k, found[0]), found[1]];
  }
  return null;
}

/** Without brackets that aren't needed, as in `(p or q) or r`. */
function flat(t) {
  if (!LOGIC.includes(t[0])) return t;
  const parts = kids(t).map(flat);
  return [t[0], ...(t[0] === 'and' || t[0] === 'or' ? parts.flatMap((x) => (x[0] === t[0] ? kids(x) : [x])) : parts)];
}

export function negate(t) {
  if (![...LOGIC, 'rel', 'sym', 'word'].includes(t[0])) throw new MathSyntaxError('This needs a statement, such as p -> q or x > 3.');
  let now = ['not', t];
  const steps = [];
  for (let found = push(now); found; found = push(now)) {
    now = flat(found[0]);
    steps.push([found[1], now]);
    if (steps.length > 40) throw new MathLimitError('That statement has too many parts.');
  }
  return [now, steps, '', null];
}

// --- what follows -----------------------------------------------------------

export function follows(premises, end) {
  const [names, rows] = cases([...premises, end]);
  const left = rows.filter((env) => premises.every((p) => truth(p, env)));
  const wrong = left.find((env) => !truth(end, env));
  const table = tableFor(names, rows, ...premises, end);
  if (!left.length) return [true, [], 'The premises are never true together, so anything follows from them.', table];
  const count = [`${premises.length > 1 ? 'All the premises are' : 'The premise is'} true in ${inRows(left.length)}.`, null];
  if (!wrong) return [true, [count, ['The conclusion is true there, too.', null]], 'So it always follows, whatever the letters mean.', table];
  const steps = [count, [`In one of them, the conclusion is false: ${inWords(wrong)}.`, null]];
  return [false, steps, "So it doesn't follow. This row is a counterexample.", table];
}

// --- for all, there is ------------------------------------------------------

/** Try a statement with every value. `put` writes the value into it, and `check` says whether it's true then. */
export function each(kind, letter, values, put, check) {
  const want = kind === 'exists';
  const text = (v) => toText(treeOf(v));
  if (!values.length) return [!want, [], `There is nothing to try, so ${want ? 'no number makes it true.' : 'no number breaks it.'}`, null];
  const hits = [];
  for (const v of values) {
    if (check(put(v)) === want) hits.push(v);
    if (hits.length > 3) break;
  }
  if (!hits.length) {
    const few = `It's ${want ? 'false' : 'true'} for ${values.length === 1 ? 'the only value' : `all ${values.length} values`}.`;
    return [!want, [], want ? few : `${few} To know it for all numbers, you'd need a proof.`, null];
  }
  const first = hits.slice(0, 3).map(text);
  const shown = hits.length <= 3 ? listed(first) : `${first.join(', ')} and more`;
  const note = `It's ${want ? 'true' : 'false'} for ${letter} = ${shown}. One ${want ? 'example' : 'counterexample'} is enough.`;
  return [want, [[`Put in ${letter} = ${text(hits[0])}.`, put(hits[0])]], note, null];
}

// --- induction --------------------------------------------------------------

const NEEDS_LETTERS = 'The formula needs one letter for the last number, and the terms another one that counts.';

/** Whether a formula for a sum passes both steps of a proof by induction. */
export function induction(term, k, start, formula) {
  const names = letters(formula);
  if (names.length !== 1 || names[0] === k || letters(term).some((x) => x !== k)) {
    throw new MathSyntaxError(NEEDS_LETTERS, { hint: 'An example: induction(2k - 1, k, 1, n^2).' });
  }
  const [n] = names;
  const after = add(sym(n), ONE);
  const next = subs(term, { [k]: after });
  const first = simplify(subs(term, { [k]: num(start) }));
  const said = simplify(subs(formula, { [n]: num(start) }));
  const steps = [[`The first step: for ${n} = ${start}, the formula gives this.`, treeOf(said)]];
  if (!sameValue(first, said)) {
    return [false, steps, `But the sum starts with ${toText(treeOf(first))}, so the formula is wrong from the beginning.`, null];
  }
  steps.push([
    "That's the first term, so it's right there. Now suppose that the formula is right for some number, and add the next term.",
    ['add', treeOf(formula), treeOf(next)],
  ]);
  const right = subs(formula, { [n]: after });
  if (sameValue(oneFactorial(add(formula, next), n), oneFactorial(right, n))) {
    steps.push([`That's exactly what the formula says for ${n} + 1.`, treeOf(simplify(right))]);
    return [true, steps, `Each number passes it on to the next one, so the formula is right for all of them from ${start} on.`, null];
  }
  steps.push([`But for ${n} + 1, the formula says this, and it isn't the same.`, treeOf(simplify(right))]);
  return [false, steps, firstMiss(term, k, start, formula, n), null];
}

/** `(n + 1)!` and `(n + 2)!` written with `n!`, so that they can be compared. */
function oneFactorial(e, n) {
  const one = add(sym(n), ONE);
  const two = add(sym(n), num(2));
  const small = fn('factorial', sym(n));
  const put = subs(e, { [fn('factorial', two).key]: mul(two, one, small), [fn('factorial', one).key]: mul(one, small) });
  return subs(put, { [small.key]: sym('F') });
}

function firstMiss(term, k, start, formula, n) {
  let total = num(0);
  for (let i = 0n; i < 50n; i += 1n) {
    const v = BigInt(start) + i;
    total = simplify(add(total, subs(term, { [k]: num(v) })));
    const said = simplify(subs(formula, { [n]: num(v) }));
    if (!sameValue(total, said)) {
      return `It fails for ${n} = ${v}: the sum is ${toText(treeOf(total))}, and the formula gives ${toText(treeOf(said))}.`;
    }
  }
  throw new MathUnsolvedError("Whether both sides are the same can't be decided here.");
}

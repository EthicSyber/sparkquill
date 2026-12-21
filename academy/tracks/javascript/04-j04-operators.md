---
title: "J4: Operators and expressions"
group: "Part 1: Language foundations"
summary: Arithmetic, %, **, increments, comparison, logical operators that return values, ?? and ?., ternary, bitwise and the Math object.
decks: [web-dev]
---
## What you'll learn

- Arithmetic, `%` and `**`, and integer maths with `Math.trunc` and `Math.floor`
- Assignment operators and `++`/`--`
- Why `&&` and `||` return one of their operands, not `true` or `false`
- `??` versus `||` for defaults, and optional chaining with `?.`
- Logical assignment: `||=`, `&&=` and `??=`
- Comparison pitfalls with strings, mixed types, `null` and `NaN`
- The conditional (ternary) operator, a little bitwise, and the `Math` object

## Arithmetic

JavaScript has one number type for everything (a 64-bit floating-point number), so there's no separate integer division:

```js run
console.log(7 + 2, 7 - 2, 7 * 2, 7 / 2);   // 9 5 14 3.5: / never truncates
console.log(7 % 3, -7 % 3, 7.5 % 2);        // 1 -1 1.5: the sign follows the left side
console.log(2 ** 10, 2 ** 0.5, (-2) ** 2);  // 1024 1.4142135623730951 4
console.log(0.1 + 0.2);                     // 0.30000000000000004
console.log(1 / 0, -1 / 0, 0 / 0);          // Infinity -Infinity NaN
```

- `/` always gives the exact quotient: `7 / 2` is `3.5`, never `3`.
- `%` is the **remainder**, and takes the sign of the left operand.
- `**` is "to the power of". Write `(-2) ** 2` with brackets: `-2 ** 2` is a syntax error, because it's unclear whether you mean `-(2 ** 2)`.
- Dividing by zero doesn't throw: it gives `Infinity`, or `NaN` for `0 / 0`.

## Integer maths

To divide whole numbers, drop the fractional part yourself:

```js run
const minutes = 135;
console.log(Math.trunc(minutes / 60), minutes % 60);   // 2 15: hours and minutes

console.log(Math.trunc(-7 / 2), Math.floor(-7 / 2));  // -3 -4: they differ for negatives

const mod = (n, m) => ((n % m) + m) % m;               // always 0 to m - 1
console.log(-1 % 7, mod(-1, 7));                       // -1 6: "yesterday" on a 7-day clock

console.log(Number.isInteger(5), Number.isInteger(5.0), Number.isInteger(5.5));   // true true false
console.log(2 ** 53 + 1 === 2 ** 53);                  // true: past MAX_SAFE_INTEGER, integers blur
console.log(Number.MAX_SAFE_INTEGER, 2n ** 64n);       // 9007199254740991 18446744073709551616n
```

`Math.trunc` cuts towards zero, dropping the fraction. `Math.floor` rounds down, towards minus infinity. They only differ for negative numbers, but that's exactly where bugs hide. When you need a remainder that's never negative (days of the week, positions on a circular board), use the `mod` helper above.

Integers are exact only up to `Number.MAX_SAFE_INTEGER` (about 9 × 10¹⁵). For bigger whole numbers, such as 64-bit ids from a database, use `BigInt`: write `n` after the number, as in `2n ** 64n`.

> [!PITFALL]
> `%` is a **remainder**, not a mathematical modulo: its result takes the sign of the left side, so `-7 % 3` is `-1`, not `2`. And `//` isn't an operator at all in JavaScript: it starts a comment. Use `Math.floor(a / b)` to divide and round down.

## Assignment, increment and decrement

```js run
let score = 10;
score += 5;      // 15
score -= 3;      // 12
score *= 2;      // 24
score **= 2;     // 576
score %= 100;    // 76
console.log(score);

let i = 5;
console.log(i++, i);   // 5 6: postfix gives the old value, then adds
console.log(++i, i);   // 7 7: prefix adds first
```

Every arithmetic operator has an assignment form: `+=`, `-=`, `*=`, `/=`, `%=`, `**=`. The difference between `i++` and `++i` only matters when you use the value in the same expression, and code that relies on it is hard to read. Prefer `i += 1` on a line of its own, except in a `for` loop.

## `&&` and `||` return values

You might expect `&&` and `||` to give `true` or `false`. In JavaScript they work on **any** values, using truthiness (J3), and return one of the operands:

- `a && b`: if `a` is falsy, the result is `a`; otherwise it's `b`.
- `a || b`: if `a` is truthy, the result is `a`; otherwise it's `b`.

```js run
console.log(true && "Ada");      // "Ada": all truthy, so the last value
console.log(0 && "Ada");         // 0: stops at the first falsy value
console.log("" || "Guest");      // "Guest": the first truthy value
console.log("Lin" || "Guest");   // "Lin"
console.log(null || 0 || "");    // "": none truthy, so the last value
console.log(!"Ada", !!"Ada");    // false true: ! always gives a boolean

const user = { name: "Ada", isAdmin: true };
user.isAdmin && console.log("show admin menu");   // runs only if isAdmin is truthy
```

Both **short-circuit**: the right side isn't evaluated at all if the left side decides the answer. That's why `user.isAdmin && console.log(...)` only logs for admins. You'll see this in React code; in ordinary code an `if` is clearer.

## Defaults: `??` versus `||`

`||` has long been used for default values, but it replaces **every** falsy value, including perfectly good ones like `0` and `""`. The **nullish coalescing** operator `??` replaces only `null` and `undefined`:

```js run
const settings = { volume: 0, nickname: "", theme: null };

console.log(settings.volume || 50);       // 50 ⚠️ 0 is a real choice, but it's falsy
console.log(settings.volume ?? 50);       // 0: ?? only replaces null and undefined
console.log(settings.nickname || "anon"); // "anon"
console.log(settings.nickname ?? "anon"); // ""
console.log(settings.theme ?? "dark");    // "dark"
```

> [!HINT]
> Use `??` for defaults. Reach for `||` only when you really mean "any falsy value", such as treating an empty string as missing.

## Optional chaining `?.`

Reading a property of `null` or `undefined` throws a `TypeError`. `?.` stops early and gives `undefined` instead:

```js run
const order = { id: 7, customer: { name: "Ada", address: null }, items: [] };

console.log(order.customer?.name);              // "Ada"
console.log(order.customer.address?.city);      // undefined, not a crash
console.log(order.shipping?.method);            // undefined
console.log(order.items[0]?.price);             // undefined: works on [index] too
console.log(order.notify?.());                  // undefined: calls only if it exists
console.log(order.customer.address?.city ?? "no address yet");

try {
  console.log(order.customer.address.city);     // no ?.: TypeError
} catch (e) {
  console.log(e.constructor.name);
}
```

`?.` works for properties (`a?.b`), computed access (`a?.[0]`) and calls (`a.method?.()`). It pairs naturally with `??` for a fallback.

> [!PITFALL]
> Don't sprinkle `?.` everywhere "to be safe". If `order.customer` should always exist, `order.customer?.name` hides the bug where it doesn't, and you get a mysterious `undefined` later instead of a clear error now. Use `?.` where a value is genuinely optional.

## Logical assignment

Three shortcuts combine a logical operator with assignment, and only assign when needed:

```js run
const config = { retries: 0, title: "", cache: null };

config.retries ||= 3;    // 0 is falsy, so it's replaced: 3
config.title ??= "Untitled";   // "" isn't null or undefined: stays ""
config.cache ??= new Map();    // null: replaced
config.debug &&= false;  // undefined is falsy: nothing happens, no property added

console.log(config.retries, JSON.stringify(config.title), config.cache instanceof Map, "debug" in config);
```

| Operator | Means | Assigns when the current value is |
|---|---|---|
| `a ||= b` | `a || (a = b)` | falsy |
| `a &&= b` | `a && (a = b)` | truthy |
| `a ??= b` | `a ?? (a = b)` | `null` or `undefined` |

`??=` is the everyday one: "fill this in if it isn't set yet", for caches and option objects.

## Comparison pitfalls

`<`, `>`, `<=` and `>=` compare numbers as numbers and strings **character by character**, by character code. Mixed types are converted to numbers first. The results can surprise you:

```js run
console.log(5 > 3, "apple" < "banana", "Zebra" < "apple");   // true true true ⚠️ capitals sort first
console.log("10" < "9", 10 < 9, "10" < 9);                    // true false false
console.log(null >= 0, null > 0, null == 0);                  // true false false
console.log(undefined > 0, undefined < 0, NaN === NaN);       // false false false

console.log(["b", "a", "C"].sort());                                   // ["C","a","b"]
console.log(["b", "a", "C"].sort((x, y) => x.localeCompare(y)));       // ["a","b","C"]
console.log([10, 9, 1].sort(), [10, 9, 1].sort((a, b) => a - b));     // [1,10,9] [1,9,10]
```

The rules behind those lines:

- **Strings compare by code**, so `"Zebra" < "apple"` (all capitals come before lower case) and `"10" < "9"` (`"1"` comes before `"9"`). For human sorting use `a.localeCompare(b)`.
- **A string and a number** compare as numbers: `"10" < 9` is `10 < 9`.
- **`null`** becomes `0` for `<` and `>=`, but `null == 0` is `false`, so `null >= 0` is true while `null > 0` and `null == 0` are both false.
- **`undefined` and `NaN`** make every comparison `false`, even `NaN === NaN`. Test with `Number.isNaN(x)`.
- **`sort()`** with no comparer converts everything to strings, so numbers sort as `1, 10, 9`. Always pass `(a, b) => a - b` for numbers.

## The conditional operator

`condition ? valueIfTrue : valueIfFalse` is an `if`/`else` that produces a value:

```js run
const age = 17;
const label = age >= 18 ? "adult" : "minor";
console.log(label);                                // minor

const count = 1;
console.log(`${count} item${count === 1 ? "" : "s"}`);   // 1 item

const score = 72;
const grade = score >= 90 ? "A" : score >= 75 ? "B" : score >= 60 ? "C" : "F";
console.log(grade);                                // C
```

It's perfect inside template strings and for choosing between two values. A chain like the grade example is readable when each condition is on its own line; anything more complicated deserves an `if` or a lookup table.

## The `Math` object

`Math` holds the standard functions and constants:

```js run
console.log(Math.round(2.4), Math.round(2.5), Math.round(-2.5));   // 2 3 -2
console.log(Math.max(3, 9, 4), Math.min(...[3, 9, 4]));            // 9 3
console.log(Math.max(), Math.max(1, "two"));                        // -Infinity NaN
console.log(Math.abs(-4.2), Math.sign(-4.2), Math.sqrt(81), Math.cbrt(27));   // 4.2 -1 9 3
console.log(Math.hypot(3, 4), Math.PI.toFixed(4));                  // 5 3.1416

const clamp = (n, lo, hi) => Math.min(Math.max(n, lo), hi);
console.log(clamp(150, 0, 100), clamp(-5, 0, 100));                 // 100 0

const dice = () => Math.floor(Math.random() * 6) + 1;               // 1 to 6
const rolls = Array.from({ length: 1000 }, dice);
console.log(Math.min(...rolls), Math.max(...rolls));                // 1 6
```

- `Math.round` rounds halves **up** (towards +∞), so `Math.round(2.5)` is `3` but `Math.round(-2.5)` is `-2`.
- `Math.max()` and `Math.min()` take separate arguments; spread an array into them with `...`. Called with nothing they return `-Infinity` and `Infinity`, and any `NaN` argument makes the result `NaN`.
- `Math.random()` gives a number from 0 (inclusive) to 1 (exclusive). Multiply, `floor` and add to get a whole number in a range. It's **not** secure: for tokens, passwords or anything an attacker could guess, use `crypto.getRandomValues` or `crypto.randomUUID()`.

## A little bitwise

`&`, `|`, `^`, `~`, `<<` and `>>` work on the bits of 32-bit integers. You'll meet them for flags and permissions:

```js run
const READ = 1, WRITE = 2, DELETE = 4;       // one bit each: 001, 010, 100
let perms = READ | WRITE;                    // 011 = 3
console.log(perms, (perms & WRITE) !== 0, (perms & DELETE) !== 0);   // 3 true false
perms &= ~WRITE;                             // clear the WRITE bit
console.log(perms.toString(2));              // "1"
console.log(7.9 | 0, -7.9 | 0, 2 ** 31 | 0); // 7 -7 -2147483648 ⚠️ 32-bit only
```

> [!PITFALL]
> Bitwise operators convert their operands to 32-bit integers first. That's why you'll see `x | 0` used as a "fast truncate", and why it silently breaks above 2³¹. Use `Math.trunc` for numbers, and keep bitwise operators for actual bits.

## Operator precedence

Multiplication before addition, comparisons before `&&`, `&&` before `||`, and assignment last, as you'd expect. Two rules worth remembering:

- `**` is **right**-associative: `2 ** 3 ** 2` is `2 ** 9`, which is `512`.
- `??` can't be mixed with `&&` or `||` without brackets: `a || b ?? c` is a syntax error. Write `(a || b) ?? c`.

When in doubt, add brackets. They cost nothing and the next reader will thank you.

## Practice

**1.** Predict, then run:

```js run
console.log(10 / 4, 10 % 4, -10 % 4, 2 ** 3 ** 2);
console.log("" ?? "x", "" || "x", 0 ?? 1, null ?? undefined ?? "z");
console.log(1 < 2 < 3, 3 > 2 > 1);
```

:::answer
`2.5 2 -2 512`: `/` doesn't truncate, the remainder takes the left side's sign, and `**` groups from the right. Then an empty string (`??` keeps `""`), `x`, `0` and `z`. Finally `true false`: `1 < 2 < 3` is `true < 3`, which is `1 < 3`; but `3 > 2 > 1` is `true > 1`, which is `1 > 1`, which is `false`. Chained comparisons don't work in JavaScript: write `1 < x && x < 3`.
:::

**2.** Write `formatDuration(totalSeconds)` that turns seconds into `m:ss`, or `h:mm:ss` from an hour up.

:::hint
Hours are `Math.trunc(total / 3600)`. The minutes are what's left after the hours, divided by 60. `String(n).padStart(2, "0")` gives two digits.
:::

:::solution
```js run
function formatDuration(totalSeconds) {
  const h = Math.trunc(totalSeconds / 3600);
  const m = Math.trunc((totalSeconds % 3600) / 60);
  const s = totalSeconds % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}
for (const t of [5, 65, 3599, 3600, 45296]) console.log(t, formatDuration(t));
```

```text
5 0:05
65 1:05
3599 59:59
3600 1:00:00
45296 12:34:56
```
:::

**3.** Write `displayName(user)` that returns the user's profile display name, or their email, or `"Guest"`, without crashing when `user` or `profile` is missing.

:::solution
```js run
function displayName(user) {
  return user?.profile?.displayName ?? user?.email ?? "Guest";
}
console.log(displayName({ profile: { displayName: "Ada" }, email: "ada@example.com" }));
console.log(displayName({ profile: {}, email: "lin@example.com" }));
console.log(displayName({ profile: { displayName: "" }, email: "x@example.com" }));
console.log(displayName(null));
```

```text
Ada
lin@example.com

Guest
```

The third line is empty: the display name is `""`, and `??` keeps it because it isn't `null` or `undefined`. If an empty name should fall through to the email, use `||` for that step: `user?.profile?.displayName || user?.email || "Guest"`. Choosing between them is a decision about your data, not just syntax.
:::

## Project: Change maker

> [!PROJECT]
> Build a page with "Amount due" and "Amount paid" inputs and a **Make change** button. Show the change, then the fewest bills and coins that make it up, using $20, $10, $5, $1, 25¢, 10¢, 5¢ and 1¢, skipping any with a count of zero. Reject invalid input and payments that are too small, with a friendly message.
>
> Work in **integer cents** throughout: convert once at the start, and format as dollars only for display.

:::hint
`Math.round(n * 100)` turns dollars into cents. Don't use `Math.trunc` there: `4.35 * 100` is `434.99999999999994`.
:::

:::hint
For each denomination, `Math.trunc(left / cents)` is how many to give, and `left %= cents` is what's still owed.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    label { display: block; margin-top: 8px; }
    input, button { font: inherit; padding: 6px 8px; }
    button { margin-top: 12px; }
    #result { margin-top: 14px; white-space: pre; font-family: ui-monospace, monospace; }
    .error { color: #b3261e; }
  </style>
</head>
<body>
  <label for="due">Amount due</label>
  <input id="due" inputmode="decimal" value="12.37">
  <label for="paid">Amount paid</label>
  <input id="paid" inputmode="decimal" value="20">
  <br><button id="go">Make change</button>
  <div id="result"></div>

  <script>
    // Denominations in cents, largest first.
    const DENOMINATIONS = [
      { cents: 2000, label: "$20" }, { cents: 1000, label: "$10" }, { cents: 500, label: "$5" },
      { cents: 100, label: "$1" }, { cents: 25, label: "25¢" }, { cents: 10, label: "10¢" },
      { cents: 5, label: "5¢" }, { cents: 1, label: "1¢" },
    ];

    // Text to whole cents, or null. "12.37" → 1237. Math.round fixes 0.1 + 0.2-style errors:
    // 4.35 * 100 is 434.99999999999994, and Math.trunc would make that 434.
    function toCents(text) {
      const trimmed = text.trim();
      if (trimmed === "") return null;
      const n = Number(trimmed);
      if (!Number.isFinite(n) || n < 0) return null;
      return Math.round(n * 100);
    }

    const money = (cents) => (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });

    function makeChange(dueText, paidText) {
      const due = toCents(dueText);
      const paid = toCents(paidText);
      if (due === null || paid === null) return { error: "Enter both amounts as numbers, like 12.37" };
      if (paid < due) return { error: `That's ${money(due - paid)} short` };

      let left = paid - due;
      const lines = [`Change: ${money(left)}`];
      for (const { cents, label } of DENOMINATIONS) {
        const count = Math.trunc(left / cents);   // how many fit
        left %= cents;                            // what's still to give
        if (count > 0) lines.push(`  ${count} × ${label}`);
      }
      return { text: lines.join("\n") };
    }

    // Page wiring (DOM and events come in J14 and J15):
    const result = document.getElementById("result");
    document.getElementById("go").addEventListener("click", () => {
      const outcome = makeChange(document.getElementById("due").value, document.getElementById("paid").value);
      result.textContent = outcome.error ?? outcome.text;
      result.className = outcome.error ? "error" : "";
    });

    // Self-test in the console:
    for (const [due, paid] of [["12.37", "20"], ["0.30", "1"], ["4.99", "4.50"], ["abc", "5"], ["19.99", "100"]]) {
      const outcome = makeChange(due, paid);
      console.log(`${due} from ${paid}:`, outcome.error ?? outcome.text);
    }
  </script>
</body>
</html>
```

The console self-test prints:

```text
12.37 from 20: Change: $7.63
  1 × $5
  2 × $1
  2 × 25¢
  1 × 10¢
  3 × 1¢
0.30 from 1: Change: $0.70
  2 × 25¢
  2 × 10¢
4.99 from 4.50: That's $0.49 short
abc from 5: Enter both amounts as numbers, like 12.37
19.99 from 100: Change: $80.01
  4 × $20
  1 × 1¢
```

The two decisions that make it correct are working in whole cents (so floating-point fractions never creep in) and using `Math.trunc` for the division. After that, the algorithm is just "take as many of the biggest coin as fit, then move to the next".
:::

> [!CHALLENGE]
> Add a "drawer" that knows how many of each bill and coin are left, and make change only from what's in it (for example, no 25¢ coins left means using 10¢ and 5¢ instead). When exact change is impossible, say so. Is "largest first" still always right with a limited drawer?

## Quick reference

| Task | Code |
|---|---|
| remainder / power | `a % b`, `a ** b` |
| integer division | `Math.trunc(a / b)` (towards zero), `Math.floor(a / b)` (down) |
| non-negative remainder | `((n % m) + m) % m` |
| default for null/undefined | `value ?? fallback` |
| default for any falsy value | `value || fallback` |
| safe property access | `obj?.a?.b`, `arr?.[0]`, `fn?.()` |
| set if missing | `x ??= value` |
| choose a value | `cond ? a : b` |
| compare strings for people | `a.localeCompare(b)` |
| sort numbers | `arr.sort((a, b) => a - b)` |
| round / limit | `Math.round(n)`, `Math.min(Math.max(n, lo), hi)` |
| random whole number 1 to 6 | `Math.floor(Math.random() * 6) + 1` |
| secure random | `crypto.getRandomValues(new Uint32Array(1))`, `crypto.randomUUID()` |
| big whole numbers | `BigInt`: `2n ** 64n` |

## Self-check

**Q1.** What do `0 || 10` and `0 ?? 10` return, and why?

:::answer
`10` and `0`. `||` replaces any falsy value, and `0` is falsy. `??` replaces only `null` and `undefined`, so `0` stays.
:::

**Q2.** Why does `[10, 9, 1].sort()` give `[1, 10, 9]`?

:::answer
Without a comparer, `sort` converts elements to strings and compares them character by character, and `"10"` comes before `"9"` because `"1"` comes before `"9"`. Pass `(a, b) => a - b` to sort numbers.
:::

**Q3.** When is `?.` the wrong tool?

:::answer
When the value should always be there. `?.` turns a missing value into `undefined` silently, which hides the real bug and moves the failure somewhere harder to trace. Use it only for values that are genuinely optional.
:::

**Q4.** Why should money be handled in integer cents?

:::answer
Numbers are binary floating point, so decimal fractions like 0.1 can't be stored exactly and errors creep in (`0.1 + 0.2` is `0.30000000000000004`). Whole numbers up to 2⁵³ are exact, so working in cents keeps sums and comparisons correct; convert to dollars only to display.
:::

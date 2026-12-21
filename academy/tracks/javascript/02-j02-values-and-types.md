---
title: "J2: Values, types and variables"
group: "Part 1: Language foundations"
summary: let, const and var; the seven primitive types and objects; typeof and its quirks; how numbers really work, BigInt, NaN and Infinity; undefined vs null; and values vs references.
decks: [web-dev]
---
## What you'll learn

- Declaring variables with `let` and `const`, and why to avoid `var`
- Block scope and the "temporal dead zone"
- The 7 primitive types, plus objects
- `typeof`, and its two famous quirks
- How JavaScript numbers work (one type for everything), and where they break
- `BigInt`, `NaN`, `Infinity`
- `undefined` vs `null`
- Primitives are copied; objects are shared

## Variables: let and const

```js run
let score = 10;       // can be reassigned
score = 15;

const name = "Ada";   // can't be reassigned
// name = "Grace";    // TypeError: Assignment to constant variable.

console.log(score, name);
```

| Keyword | Reassign? | Scope | Use it |
|---|---|---|---|
| `const` | no | block `{ }` | **by default**, for everything you don't reassign |
| `let` | yes | block `{ }` | for counters, accumulators, values that change |
| `var` | yes | whole function (ignores blocks) | **never** in new code; you'll see it in old code |

> [!HINT]
> Start with `const`. Switch to `let` only when you actually need to reassign. Most variables in good JavaScript are `const`, and it tells the reader "this name always means the same thing".

### const doesn't freeze objects

`const` stops you **reassigning the variable**. It doesn't stop you changing the object it points to:

```js run
const user = { name: "Ada" };
user.name = "Grace";            // allowed: the object changes, the variable still points at it
console.log(user);

const frozen = Object.freeze({ name: "Ada" });
frozen.name = "Grace";          // silently ignored (an error in strict mode)
console.log(frozen);
```

### Block scope

`let` and `const` exist only inside the `{ }` block where they're declared:

```js run
if (true) {
  const inside = "only here";
  var leaky = "var ignores the block";
}
console.log(leaky);             // works: var is function-scoped
console.log(typeof inside);     // "undefined": inside doesn't exist out here
```

### The temporal dead zone

```js run
try {
  console.log(total);   // ReferenceError: can't use it before the declaration line
  let total = 5;
} catch (e) {
  console.log(e.name + ": " + e.message);
}

console.log(old);       // undefined: var is "hoisted" and starts as undefined. Silent bugs!
var old = 5;
```

`let` and `const` declarations are known from the start of their block, but touching them before the declaration line throws. That zone is called the **temporal dead zone**. It turns `var`'s silent `undefined` bugs into loud errors.

> [!NOTE]
> Always declare a variable with `let` or `const` before using it. In strict mode, assigning to a name that was never declared is a `ReferenceError`. A variable declared inside `{ }` (an `if` block, a loop) only exists inside those braces: that's its **scope**.

## The types

JavaScript has **seven primitive types** and **objects**:

| Type | Examples | `typeof` |
|---|---|---|
| number | `42`, `3.14`, `-0`, `NaN`, `Infinity` | `"number"` |
| bigint | `9007199254740993n` | `"bigint"` |
| string | `"hi"`, `'hi'`, `` `hi ${x}` `` | `"string"` |
| boolean | `true`, `false` | `"boolean"` |
| undefined | `undefined` | `"undefined"` |
| null | `null` | `"object"` ⚠️ |
| symbol | `Symbol("id")` | `"symbol"` |
| object | `{}`, `[]`, `new Date()`, functions | `"object"` (functions: `"function"`) |

```js run
console.log(typeof 42, typeof "hi", typeof true, typeof undefined, typeof 10n, typeof Symbol());
console.log(typeof {}, typeof [], typeof null, typeof function () {});
console.log(Array.isArray([]), Array.isArray({}));   // the right way to detect arrays
console.log(null === null);                         // the right way to detect null
```

> [!PITFALL]
> `typeof null` is `"object"`. It's a bug from 1995 that can never be fixed without breaking the web. And `typeof []` is also `"object"`. Use `x === null` and `Array.isArray(x)` instead.

## Numbers: one type for everything

Many languages have separate types for whole numbers and fractions. JavaScript has **one** `number` type for both: a 64-bit floating-point value (the IEEE 754 "double" format). That has consequences:

```js run
console.log(7 / 2);                    // 3.5: no integer division
console.log(Math.trunc(7 / 2));        // 3: integer division by hand
console.log(0.1 + 0.2);                // 0.30000000000000004
console.log(0.1 + 0.2 === 0.3);        // false
console.log(Math.abs(0.1 + 0.2 - 0.3) < Number.EPSILON);   // true: compare with a tolerance
```

### The safe integer limit

Whole numbers are exact only up to 2⁵³ − 1:

```js run
console.log(Number.MAX_SAFE_INTEGER);         // 9007199254740991
console.log(9007199254740992 === 9007199254740993);   // true?! Both round to the same double
console.log(Number.isSafeInteger(2 ** 53));   // false
```

Large IDs (database keys, tweet IDs) bigger than that get **silently corrupted** if you treat them as numbers. Keep them as strings, or use `BigInt`.

### BigInt

```js run
const big = 9007199254740993n;          // the n suffix makes a BigInt
console.log(big + 1n);                  // exact
console.log(2n ** 100n);                // as large as you like
try {
  console.log(big + 1);                 // TypeError: can't mix BigInt and number
} catch (e) { console.log(e.message); }
console.log(big + BigInt(1), Number(5n) + 1);   // convert explicitly
```

`BigInt` is whole numbers only: `7n / 2n` is `3n`. Use it for huge integers, not for everyday math.

### NaN and Infinity

```js run
console.log(1 / 0, -1 / 0);             // Infinity -Infinity (no exception!)
console.log(0 / 0, "abc" * 2);          // NaN NaN ("not a number")
console.log(NaN === NaN);               // false: NaN isn't equal to anything, even itself
console.log(Number.isNaN(NaN));         // true: the right check
console.log(isNaN("hello"), Number.isNaN("hello"));   // true false: the global isNaN converts first
```

> [!HINT]
> Always use `Number.isNaN(x)` and `Number.isFinite(x)`, never the global `isNaN`/`isFinite`. The global versions convert their argument first, so `isNaN("hello")` is `true` even though `"hello"` isn't NaN, it's a string.

> [!PITFALL]
> Dividing by zero doesn't throw in JavaScript. A bug can produce `NaN` or `Infinity` and quietly spread through every calculation after it. If a total shows "NaN", trace back to the first operation that received `undefined` or a non-numeric string.

## Strings and booleans (a first look)

```js run
const single = 'single quotes';
const double = "double quotes";
const template = `template literal: 2 + 2 = ${2 + 2}`;   // backticks allow ${expressions}
console.log(single.length, double.toUpperCase(), template);
console.log(true && false, true || false, !true);
```

Strings are immutable: every string method returns a new string and leaves the original alone. J5 covers them in depth.

## undefined vs null

| | `undefined` | `null` |
|---|---|---|
| meaning | "no value has been given" | "deliberately empty" |
| who sets it | the language: unset variables, missing properties, missing arguments, functions with no `return` | **you**, on purpose |
| `typeof` | `"undefined"` | `"object"` (the bug) |

```js run
let notSet;
const obj = { a: 1 };
function nothing() {}
console.log(notSet, obj.missing, nothing());   // undefined undefined undefined
console.log(null == undefined, null === undefined);   // true false
```

> [!HINT]
> A good convention: never assign `undefined` yourself; use `null` for "intentionally empty". Then `undefined` always means "something was never set", which is usually a bug worth finding.

## Primitives are copied, objects are shared

```js run
let a = 5;
let b = a;       // copies the number
b = 99;
console.log(a);  // 5

const list1 = [1, 2, 3];
const list2 = list1;          // copies the REFERENCE: both names point to one array
list2.push(4);
console.log(list1);           // [1, 2, 3, 4]

const copy = [...list1];      // a real (shallow) copy
copy.push(5);
console.log(list1.length, copy.length);   // 4 5

console.log([1, 2] === [1, 2]);   // false: two different arrays, compared by identity
```

So primitives behave like **values** (each variable has its own copy), and objects and arrays are **references** (two variables can point at the same object).

> [!TIP]
> `b = a` on an array makes `b` a second name for the **same** array. To get an independent copy, write `b = [...a]` (a shallow copy: objects inside it are still shared) or `structuredClone(a)` (a deep copy).

## Practice

**1.** Predict each line, then run it.

```js run
console.log(typeof NaN);
console.log(typeof typeof 1);
console.log(0.5 + 0.25 === 0.75);
console.log(10 / 3);
console.log(Number.MAX_SAFE_INTEGER + 2);
```

:::answer
`"number"` (NaN is a number value!); `"string"` (`typeof 1` is the string `"number"`); `true` (0.5 and 0.25 are exact in binary, unlike 0.1); `3.3333333333333335`; `9007199254740992`, because past the safe limit the result is rounded and is wrong by 1.
:::

**2.** Fix this code so it doesn't throw, without changing what it prints. Why does it throw?

```js run
const total = 0;
for (let i = 1; i <= 3; i++) {
  total += i;
}
console.log(total);
```

:::solution
```js run
let total = 0;            // it's reassigned, so it must be let
for (let i = 1; i <= 3; i++) {
  total += i;
}
console.log(total);       // 6
```
`+=` reassigns `total`, which `const` forbids.
:::

**3.** Write a function `describe(value)` that returns `"null"`, `"array"`, `"NaN"` or otherwise the `typeof` result. Test it on `null`, `[]`, `NaN`, `42`, `"x"` and `{}`.

:::hint
Check the special cases **before** falling back to `typeof`: `value === null`, `Array.isArray(value)`, `Number.isNaN(value)`.
:::

:::solution
```js run
function describe(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return "array";
  if (Number.isNaN(value)) return "NaN";
  return typeof value;
}

for (const v of [null, [], NaN, 42, "x", {}, undefined, 5n]) {
  console.log(v, "→", describe(v));
}
```
:::

## Project: Type explorer and precision lab

> [!PROJECT]
> Print three sections:
> 1. **Types table:** for each sample value (`42`, `3.14`, `"text"`, `true`, `undefined`, `null`, `10n`, `Symbol("s")`, `{}`, `[]`, a function), show the value, `typeof`, and a "better check" column (e.g. `Array.isArray` for arrays, `=== null` for null).
> 2. **Precision lab:** add `0.1` ten times as a number, add `10` cents ten times as integers, and show which one is exactly 1 dollar.
> 3. **Limits lab:** show `Number.MAX_SAFE_INTEGER`, what happens when you add 1 and 2 to it as numbers, and the same with BigInt.

:::hint
`String(value)` turns anything into text for printing, including `null` and symbols. `padEnd(n)` aligns columns.
:::

:::hint
For "better check", a small function with `if`s works well, like `describe` from practice 3.
:::

:::solution Project solution
```js run
const samples = [42, 3.14, "text", true, undefined, null, 10n, Symbol("s"), {}, [], function greet() {}];

function betterCheck(v) {
  if (v === null) return "v === null";
  if (Array.isArray(v)) return "Array.isArray(v)";
  if (typeof v === "function") return "typeof v === 'function'";
  if (typeof v === "number") return Number.isInteger(v) ? "Number.isInteger(v)" : "Number.isFinite(v)";
  return "typeof is fine";
}

function show(v) {
  if (typeof v === "string") return JSON.stringify(v);
  if (typeof v === "bigint") return v + "n";
  if (Array.isArray(v)) return "[]";
  if (typeof v === "function") return "function";
  if (v !== null && typeof v === "object") return "{}";
  return String(v);
}

console.log("VALUE".padEnd(12) + "TYPEOF".padEnd(12) + "BETTER CHECK");
for (const v of samples) {
  console.log(show(v).padEnd(12) + (typeof v).padEnd(12) + betterCheck(v));
}

console.log("");
console.log("Precision lab: ten payments of 10 cents");
let asNumber = 0;
let asCents = 0;
for (let i = 0; i < 10; i++) {
  asNumber += 0.1;
  asCents += 10;
}
console.log(`  as number: ${asNumber}   exact? ${asNumber === 1}`);
console.log(`  as cents:  ${asCents / 100}   exact? ${asCents === 100}`);

console.log("");
console.log("Limits lab:");
const max = Number.MAX_SAFE_INTEGER;
console.log(`  MAX_SAFE_INTEGER     = ${max}`);
console.log(`  as number: +1 = ${max + 1}, +2 = ${max + 2}   (+2 is wrong!)`);
const bigMax = BigInt(max);
console.log(`  as BigInt: +1 = ${bigMax + 1n}, +2 = ${bigMax + 2n}   (exact)`);
```
Storing money as **integer cents** is the standard JavaScript answer to "there's no `decimal` type". Divide by 100 only when displaying.
:::

> [!CHALLENGE]
> Add a "copy lab": show that changing a copied number doesn't affect the original, but changing a "copied" array does, and fix it with `[...arr]` and `structuredClone(obj)` for nested objects.

## Quick reference

| Task | Code |
|---|---|
| constant binding | `const x = 1;` |
| reassignable | `let x = 1;` |
| type of a value | `typeof x` |
| is it an array / null? | `Array.isArray(x)`, `x === null` |
| integer division | `Math.trunc(a / b)` |
| NaN check | `Number.isNaN(x)` |
| float compare | `Math.abs(a - b) < Number.EPSILON` |
| huge integers | `123n`, `BigInt(x)` |
| freeze an object | `Object.freeze(obj)` |
| copy an array | `[...arr]`, deep: `structuredClone(obj)` |

## Self-check

**Q1.** When should you use `let` instead of `const`?

:::answer
Only when the variable is reassigned (`x = ...`, `x += ...`, `x++`). Changing an object's contents doesn't count as reassignment, so `const` is still fine for an object you modify.
:::

**Q2.** Why is `typeof null` `"object"`, and how should you test for null?

:::answer
It's a historical bug kept for compatibility. Test with `value === null`.
:::

**Q3.** Why can `9007199254740993` be printed as `9007199254740992`, and what are two fixes?

:::answer
All numbers are 64-bit floats, which represent integers exactly only up to 2⁵³ − 1. Fix: use `BigInt` (`9007199254740993n`), or keep large IDs as strings.
:::

**Q4.** After `const a = [1]; const b = a; b.push(2);`, what's `a`? Why?

:::answer
`[1, 2]`. Arrays are objects, and assigning copies the reference, so `a` and `b` are the same array.
:::

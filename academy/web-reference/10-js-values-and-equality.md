---
title: Values, types and equality
group: JavaScript
summary: The seven primitive types plus objects, let vs const, truthy and falsy, === vs ==, type conversion, numbers and their traps, and null vs undefined.
---
## Types

| Type | Examples | `typeof` |
|---|---|---|
| number | `42`, `3.14`, `-0`, `NaN`, `Infinity` | `'number'` |
| bigint | `10n`, `2n ** 64n` | `'bigint'` |
| string | `'hi'`, `"hi"`, `` `hi` `` | `'string'` |
| boolean | `true`, `false` | `'boolean'` |
| undefined | `undefined` | `'undefined'` |
| null | `null` | `'object'` (a historical bug) |
| symbol | `Symbol('id')` | `'symbol'` |
| object | `{}`, `[]`, functions, `Date`, `Map` | `'object'` / `'function'` |

Primitives are **copied** and immutable; objects are **shared by reference**.

## let, const and var

```js
const max = 10;        // can't be reassigned
let count = 0;         // can be reassigned
count++;

const user = { name: 'Ada' };
user.name = 'Grace';   // ✅ allowed: const stops reassignment, not mutation
// user = {};          // ❌ TypeError: Assignment to constant variable
```

Use `const` by default and `let` when you must reassign. `var` is function-scoped and hoisted, which causes surprises; don't use it in new code.

## Truthy and falsy

These eight values are **falsy**; everything else is truthy, including `'0'`, `'false'`, `[]` and `{}`:

`false`, `0`, `-0`, `0n`, `''`, `null`, `undefined`, `NaN`

```js
if (items.length) { }            // non-empty array
const label = input || 'Untitled';   // ⚠ replaces '' and 0 too
const size = input ?? 16;            // only replaces null / undefined
```

## Equality

```js run
console.log(1 === 1, '1' === 1);          // true false  strict: no conversion
console.log('1' == 1, 0 == '', null == undefined);   // true true true  loose: converts first
console.log(NaN === NaN, Number.isNaN(NaN));         // false true
console.log([1] === [1]);                 // false: two different objects
console.log(Object.is(-0, 0));            // false
```

Rule: **always use `===` and `!==`**. The one common exception is `x == null`, which checks for both `null` and `undefined`.

## Conversions

```js run
console.log(Number('42'), Number(''), Number('4x'), parseInt('42px', 10), parseFloat('3.5em'));
console.log(String(42), (42).toString(2), (3.14159).toFixed(2));
console.log(Boolean('0'), Boolean(''), !!'text');
console.log('5' * 2, '5' + 2, '5' - 2);   // 10 '52' 3: + prefers strings
```

Convert explicitly at the edges (form inputs, URL params, JSON) and you'll rarely meet coercion surprises.

## Numbers

```js run
console.log(0.1 + 0.2);                           // 0.30000000000000004
console.log((0.1 + 0.2).toFixed(2));              // '0.30'
console.log(Number.MAX_SAFE_INTEGER);             // 9007199254740991
console.log(7 / 2, Math.trunc(7 / 2), 7 % 2);     // 3.5 3 1
console.log(Math.round(2.5), Math.round(-2.5));   // 3 -2
console.log(Number.isInteger(5.0), Number.isFinite(1 / 0));
console.log((1234567.891).toLocaleString('en-US', { maximumFractionDigits: 1 }));
```

For money, store whole cents as integers (`1999` for $19.99) or use `Intl.NumberFormat` only for display.

## null vs undefined

| | `undefined` | `null` |
|---|---|---|
| Means | "never given a value" | "deliberately empty" |
| You get it from | missing variables, properties, arguments, `return;` | your own code, APIs, JSON |
| JSON | dropped from objects | kept as `null` |

```js
const user = { name: 'Ada' };
user.email;           // undefined
user.address?.city;   // undefined, no error
user.phone ?? 'none'; // 'none'
```

> [!NOTE]
> `null` and `undefined` both mean "no value here". JavaScript has one number type, a double-precision float, so `7 / 2` is `3.5`; use `Math.trunc(7 / 2)` when you want a whole number. `==` converts types before it compares, which is why `===` is the safe default.

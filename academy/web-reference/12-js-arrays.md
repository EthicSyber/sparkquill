---
title: Arrays
group: JavaScript
summary: Creating arrays, adding and removing, map/filter/reduce and friends, sorting correctly, copying vs mutating, destructuring and spread, and grouping.
---
## Creating

```js
const empty = [];
const nums = [3, 1, 4, 1, 5];
const filled = Array(3).fill(0);                 // [0, 0, 0]
const range = Array.from({ length: 5 }, (_, i) => i + 1);   // [1, 2, 3, 4, 5]
const chars = Array.from('hey');                 // ['h', 'e', 'y']
Array.isArray(nums);                             // true
```

## Mutating vs non-mutating

Some methods **change the array**; others **return a new one**. Mixing them up is the most common array bug.

| Changes the array | Returns a new array or value |
|---|---|
| `push`, `pop`, `shift`, `unshift` | `concat`, `slice`, `[...a, x]` |
| `splice` | `toSpliced` |
| `sort`, `reverse` | `toSorted`, `toReversed` |
| `fill`, `copyWithin` | `with(index, value)` |
| | `map`, `filter`, `flat`, `flatMap` |

```js run
const a = [3, 1, 2];
const sorted = a.toSorted();     // new array (ES2023)
console.log(a, sorted);          // [3, 1, 2] [1, 2, 3]
a.sort();                        // in place
console.log(a);                  // [1, 2, 3]
```

## The iteration methods

```js run
const players = [
  { name: 'Ada', score: 93, team: 'red' },
  { name: 'Linus', score: 81, team: 'blue' },
  { name: 'Grace', score: 77, team: 'red' },
  { name: 'Ken', score: 52, team: 'blue' },
];

console.log(players.map((p) => p.name));                         // transform each
console.log(players.filter((p) => p.score >= 60).length);        // keep some
console.log(players.reduce((total, p) => total + p.score, 0));   // fold to one value
console.log(players.find((p) => p.team === 'blue')?.name);       // first match or undefined
console.log(players.some((p) => p.score > 90), players.every((p) => p.score > 50));
console.log(players.findLast((p) => p.team === 'red').name);
console.log(Object.groupBy(players, (p) => p.team));             // { red: [...], blue: [...] }
```

| Method | Returns |
|---|---|
| `map(fn)` | a new array of `fn` results, same length |
| `filter(fn)` | a new array with items where `fn` is truthy |
| `reduce(fn, start)` | one value |
| `find(fn)` / `findLast(fn)` | the first / last match, or `undefined` |
| `findIndex(fn)` | its index, or `-1` |
| `some(fn)` / `every(fn)` | `true` / `false` |
| `includes(x)` | `true` if present (works with `NaN`) |
| `flat(depth)` / `flatMap(fn)` | flattened arrays |
| `forEach(fn)` | nothing; use `for…of` instead when you need `break` or `await` |

## Sorting correctly

```js run
console.log([10, 9, 1].toSorted());                     // [1, 10, 9]  ⚠ compares as strings!
console.log([10, 9, 1].toSorted((a, b) => a - b));       // [1, 9, 10]
const names = ['Émile', 'zoe', 'Ada'];
console.log(names.toSorted((a, b) => a.localeCompare(b)));   // human order, accents handled
const byScoreThenName = (a, b) => b.score - a.score || a.name.localeCompare(b.name);
```

The compare function returns negative (a first), positive (b first) or zero.

## Destructuring and spread

```js run
const [first, second = 'none', ...rest] = ['a', 'b', 'c', 'd'];
console.log(first, second, rest);             // a b ['c', 'd']
let x = 1, y = 2;
[x, y] = [y, x];                              // swap
const merged = [...[1, 2], ...[3, 4], 5];
console.log(merged, Math.max(...merged));
const unique = [...new Set([1, 2, 2, 3, 3])];
console.log(unique);
```

## Copying

```js
const shallow = [...nums];             // or nums.slice(), Array.from(nums)
const deep = structuredClone(nested);  // copies nested arrays and objects too
```

A shallow copy shares the objects inside it: change `copy[0].name` and the original changes too.

## Looping

```js
for (const item of items) { }                       // values
for (const [i, item] of items.entries()) { }        // index and value
items.forEach((item, i) => { });                     // no break, no await
```

> [!PYTHON]
> `map`/`filter`/`reduce` replace list comprehensions: `[p.name for p in players if p.score > 60]` is `players.filter((p) => p.score > 60).map((p) => p.name)`. `toSorted` is `sorted()`, `sort` is `list.sort()`. Negative indexes need `at(-1)`; `a[-1]` is `undefined`.

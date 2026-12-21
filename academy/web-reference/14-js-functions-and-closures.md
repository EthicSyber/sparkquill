---
title: Functions, scope and closures
group: JavaScript
summary: Declarations vs expressions vs arrows, parameters, defaults and rest, return values, scope and hoisting, closures, higher-order functions, and debounce.
---
## Three ways to write a function

```js
function area(w, h) { return w * h; }          // declaration: hoisted, usable before this line
const perimeter = function (w, h) { return 2 * (w + h); };   // expression
const square = (n) => n * n;                    // arrow: short, no own this or arguments
const toPoint = (x, y) => ({ x, y });           // return an object: wrap it in ( )
```

Use arrows for small callbacks, and declarations for named, top-level functions.

## Parameters

```js run
function greet(name = 'friend', { shout = false, punctuation = '!' } = {}) {
  const text = `Hello, ${name}${punctuation}`;
  return shout ? text.toUpperCase() : text;
}
console.log(greet());
console.log(greet('Ada', { shout: true }));

function average(...nums) {                     // rest: any number of arguments as an array
  return nums.length ? nums.reduce((a, b) => a + b) / nums.length : 0;
}
console.log(average(2, 4, 9), average(...[1, 2, 3]));
```

Missing arguments are `undefined`; extra ones are ignored. An options object (`{ shout }`) beats a long list of booleans: calls read clearly and order doesn't matter.

## Scope and hoisting

```js
const global = 1;                 // module scope
function outer() {
  const a = 2;                    // function scope
  if (true) {
    const b = 3;                  // block scope: let and const live only inside { }
  }
  // b is not defined here
}
```

`let`/`const` exist from the start of their block but can't be touched before their line (the **temporal dead zone**): using them early throws a `ReferenceError`. `function` declarations are fully hoisted.

## Closures

A function keeps access to the variables where it was **created**, even after that code has finished running:

```js run
function makeCounter(start = 0) {
  let count = start;                    // private to the functions below
  return {
    next: () => ++count,
    reset: () => { count = start; },
  };
}

const a = makeCounter();
const b = makeCounter(100);
console.log(a.next(), a.next(), b.next());   // 1 2 101
a.reset();
console.log(a.next());                       // 1
```

Closures power private state, callbacks, event handlers and the module pattern.

> [!PITFALL]
> With `var`, every loop callback shares one variable: `for (var i = 0; i < 3; i++) setTimeout(() => console.log(i))` logs `3 3 3`. `let` gives each iteration its own `i`, so it logs `0 1 2`.

## Higher-order functions

Functions are values: pass them in, return them out.

```js run
const twice = (fn) => (x) => fn(fn(x));
const addTen = (x) => x + 10;
console.log(twice(addTen)(1));                       // 21

const pipe = (...fns) => (x) => fns.reduce((v, f) => f(v), x);
const slugify = pipe((s) => s.trim(), (s) => s.toLowerCase(), (s) => s.replace(/[^a-z0-9]+/g, '-'));
console.log(slugify('  Hello, World!  '));           // hello-world-

function memo(fn) {
  const cache = new Map();
  return (n) => cache.has(n) ? cache.get(n) : (cache.set(n, fn(n)), cache.get(n));
}
const slowSquare = (n) => { for (let i = 0; i < 1e6; i++); return n * n; };
const fast = memo(slowSquare);
console.log(fast(9), fast(9));
```

## Debounce and throttle

Run a handler only after the user **stops** typing (debounce), or at most every N ms (throttle):

```js
function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

search.addEventListener('input', debounce((e) => runSearch(e.target.value), 250));
```

## Recursion

```js run
const tree = { name: 'root', children: [{ name: 'a', children: [{ name: 'a1', children: [] }] }, { name: 'b', children: [] }] };
const names = (node) => [node.name, ...node.children.flatMap(names)];
console.log(names(tree));                    // ['root', 'a', 'a1', 'b']
```

> [!PYTHON]
> Closures work like Python's, but there's no `nonlocal` needed: an inner function can reassign an outer `let`. Default parameter values are evaluated on every call, so `(list = [])` is safe in JavaScript (unlike Python's mutable default trap).

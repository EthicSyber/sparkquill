---
title: "J19: Scope, closures and hoisting"
group: "Part 4: Deeper JavaScript"
summary: Lexical scope, block vs function scope, closures, hoisting, the temporal dead zone, and the module pattern.
decks: [web-dev]
---
## What you'll learn

- **Scope**: where a name can be used, for global, function, block and module code
- **Closures**: functions that remember the variables around them, and what they're for
- **Hoisting**, and why `let` and `const` can't be used before their line
- The classic loop bug, and why `let` fixes it
- Private state with closures

Part 4 looks under the bonnet. Some of this you've been using without a name: J15's `debounce` remembered its timer between calls, and this module explains how.

## Scope

A name (a variable, constant or function) can be used only inside the part of the code where it was declared, its **scope**:

```js run
const site = "Garden shop";                 // top level of a script: visible everywhere below

function describe(item) {
  const label = `${item} from ${site}`;     // function scope: only inside describe
  if (item.length > 5) {
    const note = "long name";               // block scope: only inside these braces
    return `${label} (${note})`;
  }
  // console.log(note);                     // would be a ReferenceError: note isn't visible here
  return label;
}

console.log(describe("Basil"));
console.log(describe("Tomatoes"));
console.log(typeof label);                  // undefined: label belongs to describe

// The inner scope can see out; the outer scope can't see in.
let count = 0;
function bump() { count += 1; }             // changes the outer count
bump(); bump();
console.log(count);                         // 2

// The same name in an inner scope "shadows" the outer one.
const colour = "green";
{
  const colour = "red";
  console.log(colour);                      // red
}
console.log(colour);                        // green
```

- Each **function** has its own scope: `label` exists only inside `describe`.
- Each **block** (`{ ... }` after `if`, `for`, or on its own) has its own scope for `let` and `const`: `note` exists only inside the `if`.
- Code can see names in the scopes **around** it, all the way out, but never into a scope inside it. `bump` can change the outer `count`; the outside can't see `label`.
- A name declared in an inner scope **shadows** the same name outside, within that block. It's legal, but confusing; pick different names when you can.

This is called **lexical** scope: what a piece of code can see depends on where it's *written*, not on where it's called from.

## Script scope and module scope

The top level of a page is shared by every classic `<script>` on it: a `const` at the top of one script can be used in the next, and two scripts that use the same name clash (J14 found `top` already taken by `window.top`). **Modules** (`<script type="module">`, J21) each get their own top-level scope:

```html run
<script type="module">
  const secret = "only in this module";
  console.log("module:", typeof secret);      // module: string
  window.shared = "put on window on purpose";
</script>
<script>
  // Module scripts wait until the whole page has been read, so this one runs first.
  console.log("classic script first");
  setTimeout(() => {
    console.log("classic:", typeof secret);    // classic: undefined: a module's names stay inside it
    console.log(window.shared);                // put on window on purpose
  }, 0);
</script>
```

The classic script can't see `secret`; to share something on purpose, a module exports it (J21) or puts it on `window`. Note the order, too: module scripts wait until the page has been read, so the classic script ran first.

## Closures

Here's the surprising part. A function made **inside** another function keeps access to the outer function's variables, even after the outer function has returned:

```js run
function makeCounter(start = 0) {
  let count = start;                       // a new count for every call to makeCounter
  return () => {
    count += 1;                            // the inner function still sees count...
    return count;                          // ...after makeCounter has returned
  };
}

const visits = makeCounter();
const clicks = makeCounter(100);
console.log(visits(), visits(), visits());   // 1 2 3
console.log(clicks(), clicks());              // 101 102: its own count
console.log(visits());                        // 4: the two never mix
console.log(typeof count);                    // undefined: nothing outside can reach it
```

- Each call to `makeCounter` creates a new `count`, and returns a function that uses it.
- That function and the variables it can see together are called a **closure**. As long as the function exists, so does its `count`.
- `visits` and `clicks` each have their own `count`, and nothing else can reach either one.
- A closure holds the **variable**, not a copy of its value at the time: if the variable changes, the function sees the new value.

Closures are everywhere in JavaScript. Every event listener that uses a variable from the code around it is one, and so is J15's `debounce`:

```js
function debounce(fn, ms) {
  let timer;                       // one timer per debounced function
  return (...args) => {            // this function closes over timer, fn and ms
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}
```

Every call to the returned function sees the same `timer`, so it can cancel the previous one. That's how six quick keystrokes became one search.

## Hoisting

Before any code in a scope runs, JavaScript sets up every name declared in it. This is called **hoisting**, and it works differently for each kind of declaration:

```js run
console.log(greet("Sam"));              // Hello, Sam: function declarations work before their line
function greet(name) { return `Hello, ${name}`; }

console.log(oldStyle);                  // undefined: var is created early, but empty
var oldStyle = "set";

try {
  console.log(newStyle);                // let and const can't be used before their line
} catch (error) {
  console.log(error.name, "|", error.message);
}
let newStyle = "set";

try {
  sayHi();                              // a function in a const behaves like the const
} catch (error) {
  console.log(error.name);
}
const sayHi = () => "hi";
```

| Declared with | Before its line |
|---|---|
| `function name() {}` | ready to call |
| `var` | exists, but `undefined` |
| `let`, `const`, `class` | exists, but using it is a `ReferenceError` |

The gap between the start of the scope and a `let` or `const` line is called the **temporal dead zone**. It's a feature: reading a variable before it's set is almost always a bug, and an error points straight at it instead of quietly giving `undefined` as `var` does. This is one reason to use `const` and `let`, never `var`, in new code.

## The loop bug

This is one of the best-known puzzles in JavaScript, and it's all about closures and scope:

```js run
const withVar = [];
for (var i = 0; i < 3; i++) {
  withVar.push(() => i);                // all three functions share ONE i
}
console.log(withVar.map(f => f()));     // [3, 3, 3]: i is 3 by the time they run

const withLet = [];
for (let j = 0; j < 3; j++) {
  withLet.push(() => j);                // let makes a new j for each time round the loop
}
console.log(withLet.map(f => f()));     // [0, 1, 2]

for (var k = 0; k < 3; k++) {
  setTimeout(() => console.log("var:", k), 0);   // var: 3, three times
}
for (let k2 = 0; k2 < 3; k2++) {
  setTimeout(() => console.log("let:", k2), 0);  // let: 0, 1, 2
}
// wait 100
```

`var` has function scope, not block scope, so the whole `for` loop shares one `i`, and every function closes over that same variable. By the time they run, the loop has finished and `i` is 3. `let` in a `for` loop gets a fresh variable each time round, so each function keeps its own. Older code worked around this with extra functions; with `let`, the problem disappears.

## Private state

Closures give JavaScript a simple way to keep data private, sometimes called the **module pattern**: a function holds the data in local variables and returns only the functions that may use it:

```js run
function createWallet(owner) {
  let balance = 0;                          // private: only these functions can see it
  const history = [];

  function record(kind, amount) {           // private helper
    history.push(`${kind} ${amount}`);
  }

  return {
    owner,
    deposit(amount) {
      if (!(amount > 0)) throw new RangeError("Deposits must be more than 0");
      balance += amount;
      record("in", amount);
    },
    spend(amount) {
      if (amount > balance) return false;
      balance -= amount;
      record("out", amount);
      return true;
    },
    get balance() { return balance; },      // read-only from outside
    history: () => [...history],            // a copy, so callers can't change ours
  };
}

const wallet = createWallet("Sam");
wallet.deposit(20);
console.log(wallet.spend(5), wallet.spend(50));   // true false
console.log(wallet.balance);                     // 15
wallet.balance = 1000000;                        // ignored: there's no setter
console.log(wallet.balance);                     // 15
wallet.history().push("in 999");                 // changes only the copy
console.log(wallet.history());                   // ["in 20", "out 5"]
```

- `balance`, `history` and `record` can't be reached from outside: there's no property to read or change.
- `get balance()` lets callers read the balance but not set it. Assigning to it is quietly ignored here (in a module or strict-mode code, it throws a `TypeError`).
- `history()` returns a copy, so changing what it returns can't change the wallet's own list.

Classes have their own way of doing this with `#private` fields, which J20 covers.

## Practice

**1. Predict.** What does this print?

```js
let n = 1;
const show = () => console.log(n);
n = 2;
show();
```

:::answer
`2`. The function closes over the variable `n`, not its value when the function was made, so it sees the current value.
:::

**2. Id generator.** Write `makeIdGenerator(prefix)`, which returns a function that gives `"job-1"`, `"job-2"` and so on, with separate counting for each generator.

:::solution
```js run
function makeIdGenerator(prefix) {
  let next = 1;
  return () => `${prefix}-${next++}`;
}

const jobId = makeIdGenerator("job");
const noteId = makeIdGenerator("note");
console.log(jobId(), jobId(), noteId(), jobId());   // job-1 job-2 note-1 job-3
```
:::

**3. Dead zone.** Why does this throw, when the same code with `var` wouldn't?

```js
console.log(total);
let total = 0;
```

:::answer
`let` variables can't be used before their declaration line (the temporal dead zone), so reading `total` throws a `ReferenceError`. With `var`, it would quietly print `undefined`, hiding the mistake.
:::

## Project: Closure utilities

> [!PROJECT]
> In `~/CodingLab/javascript/j19/utils.js`, write four small utilities, each using a closure, and test each one:
> 1. `once(fn)`: runs `fn` the first time only; later calls return the first result.
> 2. `memoize(fn)`: remembers the result for each argument, so a slow function is worked out once per value.
> 3. `debounce(fn, ms)`: runs `fn` once calls have stopped for `ms`, with the last arguments, and has a `cancel()` method.
> 4. `rateLimit(fn, max, perMs)`: allows at most `max` calls in any `perMs` window, and says how long to wait when it refuses.

:::hint
Each utility is a function that sets up some variables, then returns a new function that uses them. For `memoize`, a `Map` from argument to result works for simple arguments. For `rateLimit`, keep an array of the times of recent allowed calls, and drop the ones older than the window. Passing in a `now` function, defaulting to `() => Date.now()`, lets your tests use a pretend clock instead of waiting.
:::

:::solution Project solution
```js run
// once: run fn the first time only; later calls return the first result.
function once(fn) {
  let done = false;
  let result;
  return (...args) => {
    if (!done) {
      done = true;
      result = fn(...args);
    }
    return result;
  };
}

// memoize: remember results by argument, for slow functions of one simple argument.
function memoize(fn) {
  const cache = new Map();
  const remembered = arg => {
    if (!cache.has(arg)) cache.set(arg, fn(arg));
    return cache.get(arg);
  };
  remembered.size = () => cache.size;          // a peek, for testing
  return remembered;
}

// debounce: wait until calls stop for ms, then run once with the last arguments.
function debounce(fn, ms) {
  let timer = null;
  const debounced = (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      fn(...args);
    }, ms);
  };
  debounced.cancel = () => clearTimeout(timer);
  return debounced;
}

// rateLimit: allow at most max calls in any window of perMs milliseconds.
// now is passed in so tests can use a pretend clock.
function rateLimit(fn, max, perMs, now = () => Date.now()) {
  const times = [];                            // when the recent allowed calls happened
  return (...args) => {
    const t = now();
    while (times.length > 0 && times[0] <= t - perMs) times.shift();   // forget old calls
    if (times.length >= max) {
      return { ok: false, retryInMs: times[0] + perMs - t };
    }
    times.push(t);
    return { ok: true, value: fn(...args) };
  };
}

// ----- tests -----
const setup = once(() => { console.log("setting up"); return 42; });
console.log(setup(), setup(), setup());              // setting up, then 42 42 42

let slowCalls = 0;
const square = memoize(n => { slowCalls += 1; return n * n; });
console.log(square(9), square(9), square(4), square(9));   // 81 81 16 81
console.log(slowCalls, square.size());                     // 2 2: worked out twice, not four times

const saves = [];
const save = debounce(text => saves.push(text), 50);
save("T"); save("To"); save("Tom");                    // three quick calls
setTimeout(() => console.log("debounced:", saves), 120);    // debounced: ["Tom"]

let clock = 0;
const send = rateLimit(msg => `sent ${msg}`, 2, 1000, () => clock);
console.log(send("a").value, send("b").value);         // sent a sent b
console.log(send("c"));                                // { ok: false, retryInMs: 1000 }
clock = 600;
console.log(send("d"));                                // { ok: false, retryInMs: 400 }
clock = 1000;
console.log(send("e"));                                // { ok: true, value: "sent e" }: "a" has expired
// wait 200
```

- `once` stores `done` and `result` in its closure; the first call fills them in.
- `memoize` keeps its `Map` private, and gives a `size()` peek for testing: four calls did the slow work twice. A `Map` compares objects by identity (J9), so two equal-looking objects count as different arguments; for several or object arguments, you'd build a key, for example with `JSON.stringify`.
- `debounce` is J15's, plus `cancel`: functions are objects, so you can add methods to them.
- `rateLimit` uses a pretend clock in the tests, so they can check the exact wait (1000 ms, then 400 ms) without waiting at all. When a call is refused, the function isn't run.
:::

> [!CHALLENGE]
> Write `throttle(fn, ms)`: unlike `debounce`, it runs `fn` straight away, then at most once every `ms` while calls keep coming, ending with the last call. Test it with a stream of calls from `setInterval`, and compare how many times each utility runs `fn`.

## Quick reference

| You want | Write |
|---|---|
| A variable for one block | `let` / `const` inside `{ }` |
| Names private to a file | a module (`type="module"`) |
| A function with memory | a function that returns a function using its variables |
| Private data | keep it in a closure; return only the functions that use it |
| Read-only from outside | a getter: `get balance() { return balance; }` |
| A variable per loop pass | `for (let i = 0; ...)`, never `var` |
| Use before declaring | only `function` declarations |

## Self-check

**1.** What is a closure?

:::answer
A function together with the variables from the scope it was created in, which it can keep using after that scope has finished.
:::

**2.** Why does a loop with `var` and `setTimeout` print the same number three times?

:::answer
`var` gives the whole loop one shared variable, and all the callbacks close over it; when they run, it holds the final value. `let` makes a new variable for each pass.
:::

**3.** What happens if you use a `let` variable before its line?

:::answer
A `ReferenceError`: it's in the temporal dead zone until its declaration runs.
:::

**4.** How can a closure keep data private?

:::answer
Variables declared inside a function can't be reached from outside; if the function returns only methods that use them, those methods are the only way in.
:::

**5.** In `debounce`, why does every call see the same `timer`?

:::answer
All calls go to the same returned function, which closes over the one `timer` variable created when `debounce` was called.
:::

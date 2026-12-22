---
title: "J7: Functions"
group: "Part 1: Language foundations"
summary: Declarations, expressions, arrow functions, parameters, defaults, rest and spread, return values, hoisting, callbacks and first-class functions.
decks: [web-dev]
---
## What you'll learn

- Writing and calling functions; parameters, arguments and `return`
- Three ways to write a function: declarations, expressions and arrows
- Hoisting: which functions you can call before they're written
- Missing and extra arguments, default parameters, rest parameters and spread
- Returning several values at once with destructuring
- Functions as values: storing them, passing them (callbacks) and returning them
- Pure functions and side effects, and why the difference matters

## Writing and calling a function

A function is a named, reusable piece of code. You **define** it once and **call** it as often as you like:

```js run
function greet(name) {
  return `Hello, ${name}!`;
}

console.log(greet("Ada"));
console.log(greet("Lin"));
const message = greet("Sam");
console.log(message.length);
```

- `name` is a **parameter**: a variable that exists only inside the function.
- `"Ada"` is an **argument**: the value passed in for that parameter when you call it.
- `return` hands a value back to the caller **and leaves the function at once**. Code after a `return` doesn't run.

A function without a `return` (or with a bare `return;`) gives back `undefined`:

```js run
function logTotal(a, b) {
  console.log("total:", a + b);    // does something, returns nothing
}
const result = logTotal(2, 3);
console.log(result);               // undefined
```

> [!PITFALL]
> `return` and its value must start on the same line. `return` followed by a new line returns `undefined`: JavaScript inserts a semicolon after the bare `return`. If the value is long, open a bracket on the `return` line: `return (` … `);`.

## Three ways to write a function

```js run
// 1. Function declaration
function square(x) {
  return x * x;
}

// 2. Function expression: a function stored in a variable
const cube = function (x) {
  return x * x * x;
};

// 3. Arrow function
const double = (x) => x * 2;              // one expression: its value is returned
const describe = (x) => {                 // braces: a normal body, so you need return
  const kind = x % 2 === 0 ? "even" : "odd";
  return `${x} is ${kind}`;
};
const makePoint = (x, y) => ({ x, y });   // returning an object: wrap it in ( )

console.log(square(4), cube(3), double(21), describe(7), makePoint(1, 2));
```

| Style | Looks like | Use it for |
|---|---|---|
| declaration | `function name(a) { … }` | named, top-level functions; they're hoisted |
| expression | `const name = function (a) { … };` | rarely needed now; you'll see it in older code |
| arrow | `const name = (a) => …` | short functions, and functions passed to other functions |

An arrow with **one expression** after `=>` returns that expression automatically. With braces it becomes a normal body and needs `return`. To return an object literal from a one-expression arrow, wrap it in parentheses, or JavaScript reads the braces as a body.

Arrows also differ in how they treat `this`, which matters for methods (J20); for everything in this lesson they behave the same.

## Hoisting

Function **declarations** are hoisted: JavaScript sets them up before running any code, so you can call one above the line where it's written. Expressions and arrows are stored in `const` variables, which don't exist until their line runs:

```js run
console.log(area(3, 4));        // 12: declarations are hoisted

function area(w, h) {
  return w * h;
}

try {
  console.log(perimeter(3, 4));
} catch (error) {
  console.log(error.name + ": " + error.message);
}
const perimeter = (w, h) => 2 * (w + h);
```

That's why many files put the main code at the top and the helper declarations below it. `try`/`catch` catches the error so the example can carry on; J22 covers it properly.

## Parameters and arguments

JavaScript doesn't check how many arguments you pass. Missing ones are `undefined`, and extras are ignored:

```js run
function add(a, b) {
  return a + b;
}
console.log(add(2, 3), add(2), add(2, 3, 4));   // 5 NaN 5
```

`add(2)` gives `NaN` because `b` is `undefined`, and `2 + undefined` is `NaN`. No error, just a wrong answer, which is why you need to think about what happens when an argument is missing.

### Default parameters

A default is used when the argument is missing or `undefined`:

```js run
function price(amount, taxRate = 0.2, currency = "USD") {
  return (amount * (1 + taxRate)).toLocaleString("en-US", { style: "currency", currency });
}
console.log(price(100));                    // $120.00
console.log(price(100, 0));                 // $100.00: 0 is a real value, so the default isn't used
console.log(price(100, undefined, "EUR"));  // €120.00: undefined means "use the default"
console.log(price(100, null));              // $100.00: null isn't undefined, so the rate is null, and 1 + null is 1
```

Defaults behave like `??` only for `undefined`, not for `null`. They're worked out fresh on every call, and a default can use earlier parameters: `function box(width, height = width) { … }`.

### Rest parameters and spread

A **rest parameter** (`...name`, always last) collects any number of arguments into an array. **Spread** does the opposite at a call: it unpacks an array into separate arguments:

```js run
function sum(...numbers) {
  let total = 0;
  for (const n of numbers) total += n;
  return total;
}
console.log(sum(), sum(5), sum(1, 2, 3, 4));   // 0 5 10

function tag(label, ...items) {
  return `${label}: ${items.join(", ")}`;
}
console.log(tag("fruit", "apple", "pear"));    // fruit: apple, pear

const temps = [12, 19, 7, 15];
console.log(Math.max(...temps), Math.min(...temps));   // 19 7: spread the array into arguments
console.log(Math.max(temps));                          // NaN: one argument, an array
```

The `...` looks the same in both, but its job depends on where it is: in a parameter list it **gathers**, in a call it **spreads**. You'll still see the old `arguments` object in older code; rest parameters replace it.

## Returning several values

A function returns one value, but that value can be an object or an array. **Destructuring** unpacks it at the call:

```js run
function stats(numbers) {
  let min = Infinity;
  let max = -Infinity;
  let total = 0;
  for (const n of numbers) {
    if (n < min) min = n;
    if (n > max) max = n;
    total += n;
  }
  return { min, max, mean: total / numbers.length };
}

const { min, max, mean } = stats([4, 8, 15, 16, 23, 42]);
console.log(min, max, mean);       // 4 42 18

function divide(a, b) {
  return [Math.trunc(a / b), a % b];
}
const [quotient, remainder] = divide(17, 5);
console.log(quotient, remainder);  // 3 2
```

Return an **object** when the values have names (the caller can pick the ones it needs, in any order). Return an **array** for a short, fixed pair where the order is obvious. `{ min, max }` is shorthand for `{ min: min, max: max }`; J9 covers objects in depth.

## Scope: what a function can see

Variables declared inside a function are **local**: they're created for each call and vanish afterwards. A function can read variables from outside it, but it's clearer when everything it needs comes in through its parameters:

```js run
const VAT = 0.2;               // outside: visible inside the function

function withVat(amount) {
  const extra = amount * VAT;  // local to each call
  return amount + extra;
}
console.log(withVat(50));
console.log(typeof extra);     // undefined: extra doesn't exist out here
```

A function remembering the variables around it has a name, **closure**, and J19 is all about it.

## Functions are values

In JavaScript a function is a value like a number or a string. You can store it in a variable, an array or an object, pass it to another function and return it from one. That's what "first-class functions" means.

### Storing functions: a lookup table

```js run
const OPERATIONS = {
  "+": (a, b) => a + b,
  "-": (a, b) => a - b,
  "*": (a, b) => a * b,
  "/": (a, b) => a / b,
};

function calculate(a, op, b) {
  const fn = OPERATIONS[op];
  if (!fn) return `unknown operator ${op}`;
  return fn(a, b);
}
console.log(calculate(6, "*", 7), calculate(1, "/", 8), calculate(2, "^", 3));
```

Compare that with a `switch` of four cases. To add an operator you add one line to the table, and the table can also be listed, for example to show the user which operators exist (`Object.keys(OPERATIONS)`).

### Passing functions: callbacks

A function you pass to another function, for it to call, is a **callback**. You've already met some: the compare function given to `sort`, and the function given to `addEventListener`.

```js run
function repeat(times, action) {
  for (let i = 1; i <= times; i++) action(i);
}
repeat(3, (n) => console.log(`pass ${n}`));

const words = ["kiwi", "fig", "banana", "apple"];
console.log([...words].sort((a, b) => a.length - b.length));    // shortest first
console.log([...words].sort((a, b) => a.localeCompare(b)));     // alphabetical
```

Note the difference between `repeat(3, show)` and `repeat(3, show())`: the first passes the function, the second **calls** it straight away and passes whatever it returned.

### Returning functions

A function can build and return another function:

```js run
function multiplier(factor) {
  return (n) => n * factor;
}
const double = multiplier(2);
const triple = multiplier(3);
console.log(double(5), triple(5), multiplier(10)(4));   // 10 15 40

function between(min, max) {
  return (n) => n >= min && n <= max;
}
const isTeen = between(13, 19);
console.log(isTeen(15), isTeen(21));                    // true false
```

Functions that take or return functions are called **higher-order functions**. They let you write the general part once (`repeat`, `sort`, `between`) and plug in the specific part. J8's array methods (`map`, `filter`, `reduce`) are the most-used higher-order functions in JavaScript.

## Pure functions and side effects

A **pure** function's result depends only on its arguments, and calling it changes nothing outside it. Anything else a function does (printing, changing a variable outside it, changing an object you passed in, writing to the page or to storage) is a **side effect**:

```js run
// Pure: same input, same output, nothing else touched.
const addItem = (cart, item) => [...cart, item];

// Impure: changes the array it was given.
function addItemInPlace(cart, item) {
  cart.push(item);
  return cart;
}

const original = ["tea"];
const updated = addItem(original, "milk");
console.log(original, updated);      // ["tea"] ["tea", "milk"]

addItemInPlace(original, "sugar");
console.log(original);               // ["tea", "sugar"]: the caller's array changed
```

Programs need side effects (otherwise nothing would ever appear on screen), but keep them at the edges. Put calculations in pure functions, which are easy to test (same input, same answer) and can't break code elsewhere, and keep the page-changing code thin. You've been doing this in every project so far: a pure function such as `makeChange` or `checkPassword` does the work, and a few lines of page wiring call it.

## Practice

**1.** Predict, then run:

```js run
const f = (x = 10, y = x * 2) => x + y;
console.log(f(), f(1), f(1, 1), f(undefined, 1), f(null));

function g(first, ...rest) {
  return `${first}|${rest.length}|${rest.at(-1)}`;
}
console.log(g(1), g(1, 2, 3));

const h = () => { value: 1 };
console.log(h());
```

:::answer
`30 3 2 11 0`: with no arguments `y` is `x * 2`, which is 20; `f(1)` makes `y` 2; `undefined` uses the default for `x`; and `null` is a real value, so `x` is `null`, `y` is `null * 2` (which is `0`), and `null + 0` is `0`. Then `1|0|undefined` and `1|2|3`. Finally `undefined`: the braces are read as a function body containing a label called `value`, not an object. Write `() => ({ value: 1 })`.
:::

**2.** Write `compose(...fns)` that returns a function running each function in turn on the result of the last, so `compose(trim, lower, exclaim)("  HeLLo ")` is `"hello!"`.

:::hint
Return `(input) => { … }`. Inside, start with `let value = input;` and loop over `fns`, replacing `value` with `fn(value)` each time.
:::

:::solution
```js run
function compose(...fns) {
  return (input) => {
    let value = input;
    for (const fn of fns) value = fn(value);
    return value;
  };
}
const trim = (s) => s.trim();
const lower = (s) => s.toLowerCase();
const exclaim = (s) => s + "!";

const shout = compose(trim, lower, exclaim);
console.log(shout("  HeLLo "));
console.log(compose()("unchanged"));
```

```text
hello!
unchanged
```

With no functions at all, `compose()` returns its input unchanged, which is the sensible answer.
:::

**3.** Write `once(fn)`, which returns a function that calls `fn` the first time and simply returns the first result on every later call. Use it to make a "send welcome email" function that can't send twice.

:::hint
Keep two variables in `once`: `called` (false at first) and `result`. The returned function checks `called` before doing anything.
:::

:::solution
```js run
function once(fn) {
  let called = false;
  let result;
  return (...args) => {
    if (!called) {
      called = true;
      result = fn(...args);
    }
    return result;
  };
}
const sendWelcome = once((user) => {
  console.log(`(sending welcome email to ${user})`);
  return `sent to ${user}`;
});
console.log(sendWelcome("ada"));
console.log(sendWelcome("ada"));
console.log(sendWelcome("lin"));
```

```text
(sending welcome email to ada)
sent to ada
sent to ada
sent to ada
```

The returned function keeps `called` and `result` alive between calls. That's a closure, the subject of J19. `...args` and `fn(...args)` pass on whatever arguments the caller gave, so `once` works with any function.
:::

## Project: Calculator with memory

> [!PROJECT]
> Build a one-line calculator. The user types a line such as `12 * 3.5` and presses Enter; the page shows the result and keeps a history. Support:
>
> - `+ - * / % ^` through an **operations table** that maps each operator to a function
> - `ans` for the last result, and `m` for the memory, in place of either number (`ans / 2`, `m + 1`)
> - the commands `m+` (add the last result to memory), `m-`, `mc` (clear memory) and `help` (list the operators from the table)
> - clear error messages for bad numbers, unknown operators and division by zero
>
> Build it from small functions: one to read a number, one to evaluate a line, one for commands.

:::hint
`line.trim().split(/\s+/)` turns `"12 * 3.5"` into `["12", "*", "3.5"]`. If you get exactly three parts, look up the operator in the table and read both numbers.
:::

:::hint
Keep the calculator's state (last answer and memory) in one object, and have `evaluate(line, state)` return a message. A `readNumber(token, state)` helper can turn `"ans"`, `"m"` or `"3.5"` into a number, or return `null` when it can't.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    input { font: inherit; font-family: ui-monospace, monospace; padding: 6px 8px; width: 16rem; }
    #log { font-family: ui-monospace, monospace; white-space: pre-wrap; background: #f4f4f5; padding: 8px; min-height: 6rem; }
    #memory { color: #555; }
  </style>
</head>
<body>
  <form id="form">
    <label for="line">Calculate</label>
    <input id="line" autocomplete="off" placeholder="12 * 3.5, ans / 2, m+, help">
  </form>
  <p id="memory"></p>
  <div id="log" role="log" aria-live="polite"></div>

  <script>
    const OPERATIONS = {
      "+": (a, b) => a + b,
      "-": (a, b) => a - b,
      "*": (a, b) => a * b,
      "/": (a, b) => {
        if (b === 0) throw new Error("can't divide by zero");
        return a / b;
      },
      "%": (a, b) => a % b,
      "^": (a, b) => a ** b,
    };

    const COMMANDS = {
      "m+": (state) => { state.memory += state.ans; return `memory = ${state.memory}`; },
      "m-": (state) => { state.memory -= state.ans; return `memory = ${state.memory}`; },
      "mc": (state) => { state.memory = 0; return "memory cleared"; },
      "help": () => `operators: ${Object.keys(OPERATIONS).join(" ")}; names: ans m; commands: ${Object.keys(COMMANDS).join(" ")}`,
    };

    // "ans", "m" or a number written as text, to a number; null if it isn't one.
    function readNumber(token, state) {
      if (token === "ans") return state.ans;
      if (token === "m") return state.memory;
      const n = Number(token);
      return token !== "" && Number.isFinite(n) ? n : null;
    }

    // Tidy floating-point noise for display: 0.1 + 0.2 shows as 0.3.
    const show = (n) => String(Number(n.toPrecision(12)));

    function evaluate(line, state) {
      const text = line.trim().toLowerCase();
      if (text === "") return "";
      if (COMMANDS[text]) return COMMANDS[text](state);

      const parts = text.split(/\s+/);
      if (parts.length !== 3) return "error: write it as  number operator number, such as 12 * 3";
      const [left, op, right] = parts;
      const fn = OPERATIONS[op];
      if (!fn) return `error: unknown operator ${op} (try help)`;
      const a = readNumber(left, state);
      const b = readNumber(right, state);
      if (a === null || b === null) return `error: ${a === null ? left : right} isn't a number`;

      try {
        state.ans = fn(a, b);
        return `${line.trim()} = ${show(state.ans)}`;
      } catch (error) {
        return `error: ${error.message}`;
      }
    }

    // Self-test in the console:
    const test = { ans: 0, memory: 0 };
    for (const line of ["12 * 3.5", "ans / 2", "m+", "0.1 + 0.2", "m + ans", "2 ^ 10", "5 / 0", "7 & 2", "x + 1", "1 +", "help"]) {
      console.log(evaluate(line, test));
    }

    // Page wiring (DOM and events come in J14 and J15):
    const state = { ans: 0, memory: 0 };
    const input = document.getElementById("line");
    const log = document.getElementById("log");
    document.getElementById("form").addEventListener("submit", (event) => {
      event.preventDefault();
      const message = evaluate(input.value, state);
      if (message) log.textContent = message + "\n" + log.textContent;   // newest at the top
      document.getElementById("memory").textContent = `ans = ${show(state.ans)}, memory = ${show(state.memory)}`;
      input.value = "";
    });
  </script>
</body>
</html>
```

The console self-test prints:

```text
12 * 3.5 = 42
ans / 2 = 21
memory = 21
0.1 + 0.2 = 0.3
m + ans = 21.3
2 ^ 10 = 1024
error: can't divide by zero
error: unknown operator & (try help)
error: x isn't a number
error: write it as  number operator number, such as 12 * 3
operators: + - * / % ^; names: ans m; commands: m+ m- mc help
```

The tables do the heavy lifting: adding an operator or a command is one line, and `help` lists them by reading the tables, so it can never go out of date. Division by zero is the one rule that belongs to an operator, so the `/` function reports it with `throw`, and `evaluate` turns that into a message with `try`/`catch` (J22). `evaluate` and `readNumber` take the state as an argument instead of using a global, which is what lets the self-test run its own separate calculator.
:::

> [!CHALLENGE]
> Add functions of one number: `sqrt 16`, `abs -3`, `round 2.5`, in a second table. Then allow longer lines such as `2 + 3 * 4`, working strictly left to right. (Getting `*` to come before `+` is a classic problem; look up the "shunting-yard algorithm" if you want to go further.)

## Quick reference

| Task | Code |
|---|---|
| declare a function | `function name(a, b) { return a + b; }` |
| arrow, one expression | `const name = (a, b) => a + b;` |
| arrow returning an object | `const point = (x, y) => ({ x, y });` |
| default value | `function f(rate = 0.2) { … }` |
| any number of arguments | `function f(...items) { … }` |
| array into arguments | `Math.max(...numbers)` |
| return several values | `return { min, max };` then `const { min, max } = f();` |
| lookup table of functions | `const OPS = { "+": (a, b) => a + b }; OPS[op](a, b)` |
| pass a function | `list.sort((a, b) => a - b)` |
| return a function | `const by = (k) => (n) => n * k;` |

## Self-check

**Q1.** Why can you call a function declaration above the line where it's written, but not an arrow function stored in a `const`?

:::answer
Declarations are hoisted: JavaScript sets them up before running the code. An arrow function is a value assigned to a `const` variable, and the variable can't be used until its line has run.
:::

**Q2.** What's the difference between `button.addEventListener("click", save)` and `button.addEventListener("click", save())`?

:::answer
The first passes the function `save` to be called on each click. The second calls `save` immediately, once, and passes its return value (often `undefined`) as the listener.
:::

**Q3.** When is a default parameter used?

:::answer
When the argument is missing or exactly `undefined`. Other values, including `null`, `0` and `""`, are used as they are.
:::

**Q4.** What makes a function pure, and why is that useful?

:::answer
Its result depends only on its arguments, and it changes nothing outside itself (no printing, no changing shared variables or the objects passed in). Pure functions always give the same answer for the same input, so they're easy to test and can't cause surprises elsewhere in the program.
:::

---
title: "J1: How JavaScript runs, and your first programs"
group: "Part 1: Language foundations"
summary: Where JavaScript runs (browsers and Node.js), the developer console, script tags, console output, statements and semicolons, strict mode, and reading errors.
decks: [web-dev]
---
## What you'll learn

- Where JavaScript runs: in browsers, and on your Mac with Node.js
- How a browser loads and runs a script
- The developer console, your most important tool
- `console.log` and its siblings
- Statements, semicolons, comments and naming
- Strict mode, and the three error types you'll meet first
- JavaScript's main features at a glance

## Where JavaScript runs

JavaScript code is run by a **JavaScript engine**:

| Where | Engine | How you run code |
|---|---|---|
| Chrome, Edge | V8 | a `<script>` in a web page, or the DevTools console |
| Safari | JavaScriptCore | same |
| Firefox | SpiderMonkey | same |
| **Node.js** | V8 | `node file.js` in a terminal: servers, scripts, build tools |
| the Academy | your browser's engine | the **▶ Run** button |

The **language** is the same everywhere; it's standardized as *ECMAScript* (that's what "ES2015" or "ES2025" refer to). What differs is the **environment** around it: browsers give you `document` and `window`; Node.js gives you files, processes and networking instead.

> [!NOTE]
> JavaScript is **dynamically typed**: variables don't have types, values do, and the same variable can hold a number now and text later. Its engines compile frequently run code to machine code on the fly (just-in-time, or JIT, compilation), which makes modern JavaScript very fast.

## Setting up

1. **Browser:** you already have one. Open DevTools with **⌥⌘I** (Chrome/Edge) or **⌥⌘C** (Safari; enable *Show features for web developers* in Safari's settings first). Click the **Console** tab.
2. **Node.js:** install the current **LTS** version from [nodejs.org](https://nodejs.org), or with Homebrew: `brew install node`. Check it:

```bash
node --version
node            # an interactive prompt (REPL); type .exit to leave
```

3. **Editor:** VS Code works great for JavaScript out of the box.

## Your first program, three ways

**In the Academy:** press Run.

```js run
console.log("Hello, JavaScript!");
console.log(2 + 3);
```

**In Node.js:** save the same code as `hello.js`, then:

```bash
node hello.js
```

**In a web page:** JavaScript lives in a `<script>` element. Press Run to see the page:

```html run
<!doctype html>
<html>
  <body>
    <h1 id="title">Hello!</h1>
    <script>
      console.log("This runs when the browser reaches the script tag.");
      document.getElementById("title").textContent = "Hello from JavaScript!";
    </script>
  </body>
</html>
```

## How a browser runs scripts

The browser reads HTML top to bottom. When it reaches a `<script>`, it **stops**, downloads and runs the script, then carries on. That's why scripts that touch the page should run after the page is built. The modern way is an external file with `defer`:

```html
<head>
  <script src="app.js" defer></script>   <!-- downloads now, runs after the HTML is parsed -->
</head>
```

| Attribute | Downloads | Runs | Use for |
|---|---|---|---|
| (none) | blocks parsing | immediately | rarely |
| `defer` | in parallel | after parsing, in order | **your app's scripts** |
| `async` | in parallel | as soon as downloaded, any order | independent scripts (analytics) |
| `type="module"` | in parallel | deferred automatically | modern modular code (J21) |

> [!HINT]
> If `document.getElementById(...)` returns `null`, your script probably ran **before** the element existed. Add `defer`, or move the `<script>` to the end of `<body>`.

## The console

The console is where you print values, read errors and try ideas. Its methods:

```js run
console.log("plain message", 42, true);
console.info("information");
console.warn("a warning");
console.error("an error");
console.log({ name: "Ada", born: 1815 });   // objects are shown structured
console.log([1, 2, 3]);
console.table([{ id: 1, item: "pen" }, { id: 2, item: "ink" }]);
```

In real DevTools you also get `console.group()`, `console.time()` and clickable, expandable objects. Typing an expression directly into the DevTools console shows its value, even without `console.log`.

> [!TIP]
> `console.log({ total, count })` prints both variable **names** and values, like `{ total: 12, count: 3 }`. Much clearer than `console.log(total, count)`.

## Statements and semicolons

```js
let total = 10;         // a statement; the semicolon ends it
total = total + 5;
console.log(total);
```

JavaScript has **Automatic Semicolon Insertion (ASI)**: if you leave a semicolon out, the engine usually adds one at the line break. Usually. This classic surprise shows why many teams always write them:

```js run
function getUser() {
  return          // ASI inserts a semicolon HERE...
  {
    name: "Ada"
  };
}
console.log(getUser());   // undefined! The object on the next line is never returned.
```

> [!PITFALL]
> Never put a line break straight after `return`, `throw`, `break` or `continue`. Keep the value on the same line: `return {`.

## Comments and naming

```js
// single-line comment
/* multi-line
   comment */

/**
 * JSDoc comment: editors show this when you hover the function.
 * @param {number} price
 */
function withTax(price) { return price * 1.08; }
```

| Kind | Style | Example |
|---|---|---|
| variables, functions | camelCase | `userName`, `calculateTotal` |
| classes, constructors | PascalCase | `ShoppingCart` |
| true constants | UPPER_SNAKE_CASE | `MAX_RETRIES` |
| files | kebab-case | `shopping-cart.js` |

JavaScript is **case-sensitive**: `console.Log` doesn't exist.

## Strict mode

Old JavaScript silently allowed some mistakes. **Strict mode** turns them into errors:

```js run
"use strict";
total = 5;   // ReferenceError in strict mode. Without it, this silently creates a global variable!
```

You get strict mode automatically inside **modules** (`type="module"`, J21) and **classes**. For plain scripts, put `"use strict";` at the top. Always use it.

## Reading errors

```js run
console.log("before");
let price = 10;
console.log(pirce);      // a typo
console.log("after");    // never runs: the error stops the script
```

The three errors you'll meet first:

| Error | Meaning | Typical cause |
|---|---|---|
| `SyntaxError` | the code can't even be parsed | a missing `)`, `}` or quote; the script doesn't run **at all** |
| `ReferenceError` | that name doesn't exist | a typo, or using a variable before declaring it |
| `TypeError` | the value can't do that | calling something that isn't a function, or reading a property of `undefined`/`null` |

In DevTools, each error shows the file and line, and you can click straight to it.

> [!HINT]
> "Cannot read properties of undefined (reading 'x')" is the most common JavaScript error of all. It means you wrote `something.x` while `something` was `undefined`. Look at what's **before** the dot.

## JavaScript at a glance

| Feature | In JavaScript | Covered in |
|---|---|---|
| typing | dynamic: values have types, variables don't | J2 |
| checked before running? | only the syntax; other mistakes show up when that line runs | this module |
| variables | `let` (can change) and `const` (can't be reassigned) | J2 |
| blocks | `{ }` around the statements of an `if`, a loop or a function | J6 |
| equality | `===` (always use this one) | J3 |
| "nothing" | two values: `undefined` **and** `null` | J2 |
| text | `"…"`, `'…'`, and template literals `` `…${x}` `` | J5 |
| doing several things at once | one thread with an event loop, plus `async`/`await` | J11 |

## Practice

**1.** Print your name, your age next year (as a calculation), and an object with your two favorite languages.

:::solution
```js run
const name = "Ada";
const age = 36;
console.log(name);
console.log(age + 1);
console.log({ favorites: ["C#", "JavaScript"] });
```
:::

**2.** This script has three bugs. Run it, read each error, and fix them one at a time.

```js run
const greeting = "Hello"
console.log(greting);
const user = undefined;
console.log(user.name);
console.Log("done");
```

:::hint
The first is a typo (`ReferenceError`), the second reads a property of `undefined` (`TypeError`), and the third is a capitalization problem.
:::

:::solution
```js run
const greeting = "Hello";
console.log(greeting);
const user = { name: "Ada" };   // or check first: user?.name (J4)
console.log(user.name);
console.log("done");
```
:::

**3.** Change the HTML example so the heading says your name and the page shows a second paragraph added by JavaScript.

:::hint
`document.body.append("text")` adds text to the page. You'll learn proper DOM building in J14.
:::

:::solution
```html run
<!doctype html>
<html>
  <body>
    <h1 id="title">Hello!</h1>
    <script>
      document.getElementById("title").textContent = "Hello, Ada!";
      const p = document.createElement("p");
      p.textContent = "This paragraph was added by JavaScript.";
      document.body.append(p);
    </script>
  </body>
</html>
```
:::

## Project: Business card printer

> [!PROJECT]
> Store a name, a job title, an email and a city in variables, and print a framed business card to the console. Every line must be the same width, and values that are too long should be cut with `…`.

```text
+------------------------------+
| Ada Lovelace                 |
| Analytical Engineer          |
| ada@example.com              |
| London                       |
+------------------------------+
```

:::hint
`"text".padEnd(28)` pads with spaces on the right to 28 characters. `"-".repeat(30)` makes 30 dashes.
:::

:::hint
To cut a long string: `text.length > 28 ? text.slice(0, 27) + "…" : text`.
:::

:::solution Project solution
```js run
const WIDTH = 28;

const name = "Ada Lovelace";
const title = "Analytical Engineer and Mathematician of Note";
const email = "ada@example.com";
const city = "London";

function fit(text) {
  return text.length > WIDTH ? text.slice(0, WIDTH - 1) + "…" : text;
}

function line(text) {
  return "| " + fit(text).padEnd(WIDTH) + " |";
}

const border = "+" + "-".repeat(WIDTH + 2) + "+";

console.log(border);
console.log(line(name));
console.log(line(title));
console.log(line(email));
console.log(line(city));
console.log(border);
```
`padEnd` pads a value to a fixed width, `"-".repeat(n)` builds the border, and `slice` cuts values that are too long. The browser has no "read a line from the keyboard" function; reading what the user types comes with forms and events in J15–J16.
:::

> [!CHALLENGE]
> Make the card's width adapt to the longest value (up to 40), instead of a fixed 28. `Math.max(a.length, b.length, ...)` will help.

## Quick reference

| Task | Code |
|---|---|
| print | `console.log(a, b)` |
| print with names | `console.log({ a, b })` |
| warn / error | `console.warn(x)`, `console.error(x)` |
| table | `console.table(arrayOfObjects)` |
| run a file with Node | `node app.js` |
| load a script in a page | `<script src="app.js" defer></script>` |
| strict mode | `"use strict";` (automatic in modules and classes) |
| open DevTools (Chrome) | ⌥⌘I |

## Self-check

**Q1.** What's the difference between JavaScript the language and the browser or Node.js?

:::answer
The language (ECMAScript) defines syntax, types and built-ins like `Math` and `Array`. The environment adds the rest: browsers provide `document`, `window` and `fetch`; Node.js provides files, processes and networking.
:::

**Q2.** Why does `return` followed by a line break and then `{ name: "Ada" }` return `undefined`?

:::answer
Automatic Semicolon Insertion puts a semicolon right after `return`, so it returns nothing (`undefined`), and the object below it is never reached.
:::

**Q3.** Your script's `getElementById` returns `null`. What's the likely cause and the fix?

:::answer
The script ran before the element was parsed. Add `defer` to the script tag (or `type="module"`), or move the script to the end of `<body>`.
:::

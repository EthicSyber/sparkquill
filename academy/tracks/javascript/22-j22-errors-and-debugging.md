---
title: "J22: Errors and debugging"
group: "Part 4: Deeper JavaScript"
summary: Error types, try/catch/finally, throwing, custom errors, error cause, debugging with breakpoints, and defensive code.
decks: [web-dev]
---
## What you'll learn

- The built-in error types, and how to read an error message and its stack trace
- `try`, `catch` and `finally`, and throwing errors of your own
- Custom error classes, and `cause`, which keeps the original problem attached
- When to throw, and when to return a list of problems instead
- Why `try`/`catch` misses errors in code that runs later
- Finding bugs with the DevTools debugger instead of a trail of `console.log`

You've caught errors before: J9 wrapped `JSON.parse` in `try`/`catch`, and J20's bank account threw an `InsufficientFundsError`. This module covers what those lines really do, and how to track down the bugs that don't announce themselves.

## Built-in error types

When JavaScript can't carry on, it **throws** an error: an object with a `name`, a `message` and a `stack`. The name tells you what kind of problem it is:

```js run
const attempts = [
  () => totl + 1,                          // a name that doesn't exist
  () => null.length,                       // a property of nothing
  () => (5).toUpperCase(),                 // calling something that isn't a function
  () => (3.14159).toFixed(200),            // a number outside the allowed range
  () => JSON.parse("{ name: 'Sam' }"),     // text that breaks the rules of JSON
];

for (const attempt of attempts) {
  try {
    attempt();
  } catch (error) {
    console.log(`${error.name}: ${error.message}`);
  }
}
```

```text
ReferenceError: totl is not defined
TypeError: Cannot read properties of null (reading 'length')
TypeError: 5.toUpperCase is not a function
RangeError: toFixed() digits argument must be between 0 and 100
SyntaxError: Expected property name or '}' in JSON at position 2 (line 1 column 3)
```

| Type | Usually means |
|---|---|
| `ReferenceError` | a misspelt name, or a `let`/`const` used before its line (J19) |
| `TypeError` | a value isn't what you thought: often `undefined` or `null` where you expected an object |
| `RangeError` | a number, or a length, outside what's allowed |
| `SyntaxError` | code or JSON that can't be read at all |

`TypeError` is the one you'll meet most. The exact wording comes from the browser: Chrome, Firefox and Safari describe the same mistake in different words. So read messages, but never write code that depends on their text. Check `error.name`, or use `instanceof`.

## `try`, `catch` and `finally`

An error stops the current function, then the function that called it, and so on outwards until something catches it. If nothing does, the browser prints "Uncaught ..." in the console and gives up on that piece of code:

```js run
function readAge(text) {
  const { age } = JSON.parse(text);        // may throw
  return age;                              // skipped if it did
}

function report(text) {
  console.log("start");
  try {
    console.log("age:", readAge(text));
    console.log("after readAge");
  } catch (error) {
    console.log("caught:", error.name);
  } finally {
    console.log("finally");
  }
  console.log("carrying on");
}

report('{ "age": 34 }');
console.log("---");
report("oops");
```

```text
start
age: 34
after readAge
finally
carrying on
---
start
caught: SyntaxError
finally
carrying on
```

- When a line inside `try` throws, the rest of the `try` is skipped and `catch` runs. The error came from inside `readAge`, and it was still caught: `try` covers everything called from it.
- `finally` runs either way, even after a `return`. Use it to tidy up: hide a "Loading" message, or enable a button again.
- If you don't need the error object, write `catch { ... }`.

> [!PITFALL]
> An empty `catch {}` around a large block hides every bug inside it, including your own typos. Keep `try` blocks small, catch only what you know how to handle, and let the rest carry on outwards with `throw error;`.

## Throwing your own errors

Use `throw` when a function can't do what its name promises:

```js run
function splitBill(total, people) {
  if (!Number.isFinite(total)) throw new TypeError(`total must be a number, got ${total} (${typeof total})`);
  if (!Number.isInteger(people) || people < 1) throw new RangeError(`people must be 1 or more, got ${people}`);
  return Math.round((total / people) * 100) / 100;
}

console.log(splitBill(48, 5));             // 9.6
for (const args of [["48", 5], [48, 0]]) {
  try {
    splitBill(...args);
  } catch (error) {
    console.log(`${error.name}: ${error.message}`);
  }
}
console.log(48 / 0);                       // Infinity: without the check, no error at all
```

- Checking at the top of the function is a **guard**. Without it, `48 / 0` quietly gives `Infinity`, which turns up later as a strange total on the page, far from the mistake.
- Put the bad value in the message. "people must be 1 or more, got 0" is half the debugging done.
- Always throw an `Error` object, never a string: `throw "bad"` has no `name`, no `stack` and no `cause`.

## Custom errors and `cause`

A class of your own lets the code that catches an error tell your expected problems from bugs. `cause` keeps the original error attached when you replace it with a clearer one:

```js run
class SettingsError extends Error {
  constructor(message, options) {
    super(message, options);               // options can hold { cause }
    this.name = "SettingsError";
  }
}

function loadSettings(text) {
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new SettingsError("Your saved settings can't be read", { cause: error });
  }
}

function start(text) {
  try {
    const settings = loadSettings(text);
    console.log("theme is", settings.theme.toUpperCase());
  } catch (error) {
    if (!(error instanceof SettingsError)) throw error;     // not ours: a bug, so let it out
    console.log("For the person:", error.message);
    console.log("For you:", error.cause.name);
  }
}

start('{ "theme": "dark" }');
start("{ theme");
try {
  start("{}");                             // valid JSON, but there's no theme
} catch (error) {
  console.log("A bug:", error.name);
}
```

```text
theme is DARK
For the person: Your saved settings can't be read
For you: SyntaxError
A bug: TypeError
```

- The `SettingsError` message is written for the person using the page. The `SyntaxError` inside `cause` is for you, and the console shows both.
- The `instanceof` check is the important line. With `{}`, the settings load but `settings.theme` is `undefined`, so `.toUpperCase()` throws a `TypeError`. That's a bug in `start`, and reporting it as "settings can't be read" would send you looking in the wrong place.

## Throw, or return the problems?

Not every problem deserves an error. Someone leaving a form field empty is normal, and you want to tell them about *all* the mistakes at once, but `throw` stops at the first:

| Situation | Do |
|---|---|
| Expected, and there may be several: form fields, rows in a file | **return** a list of problems |
| The function can't do its job at all: the file isn't JSON | **throw** a custom error |
| A mistake in the code: wrong arguments, impossible state | **throw** a `TypeError` or `RangeError`, and fix the code |

The project uses all three.

## Errors in code that runs later

`try`/`catch` only covers code that runs while the `try` block is running. A timer callback runs afterwards, when the block has long finished:

```js run
try {
  setTimeout(() => {
    throw new Error("too late to catch");
  }, 20);
  console.log("the try block has finished");
} catch (error) {
  console.log("never printed");
}

setTimeout(() => {
  try {
    throw new Error("caught in here");     // the try is inside the callback, so this works
  } catch (error) {
    console.log(error.message);
  }
}, 40);
// wait 200
```

```text
the try block has finished
Uncaught Error: too late to catch
caught in here
```

The same is true of event listeners. J23 shows how `await` brings `try`/`catch` back for code that waits.

As a last resort, a page can listen for every error that nothing caught, to show a message or send a report:

```html run
<p id="oops" role="alert"></p>
<button id="go">Break something</button>
<script>
  const show = () => { document.querySelector("#oops").textContent = "Something went wrong. Reload the page and try again."; };
  window.addEventListener("error", show);
  window.addEventListener("unhandledrejection", show);     // the same, for promises (J23)
  document.querySelector("#go").addEventListener("click", () => {
    undefinedFunction();
  });
</script>
```

Press the button: the person sees a calm message, and the console still shows the real error for you.

## Reading a stack trace

Save this as `app.js`, load it from a page, and open the console:

```js
function average(numbers) {
  const total = numbers.reduce((sum, n) => sum + n, 0);
  return total / numbers.length;
}

function describe(plant) {
  return `${plant.name}: ${average(plant.heights).toFixed(1)} cm`;
}

const plants = [
  { name: "Basil", heights: [12, 14, 19] },
  { name: "Mint", hieghts: [8, 11] },
];
console.log(plants.map(describe).join("\n"));
```

Chrome stops with this:

```text
Uncaught TypeError: Cannot read properties of undefined (reading 'reduce')
    at average (app.js:2:25)
    at describe (app.js:7:28)
    at Array.map (<anonymous>)
    at app.js:14:20
```

Read it from the top:

1. **The message** says what happened: something `undefined` had `reduce` read from it.
2. **The first line** says where: line 2 of `app.js`, inside `average`. So `numbers` was `undefined`.
3. **The lines below** say how it got there: `describe` called `average`, from the `map` on line 14.

`average` is where it broke, but not where the mistake is. Follow the trace down and ask at each step where the bad value came from: `describe` passed `plant.heights`, and one plant has `hieghts`. Click any line in the trace to open that spot in the code.

## The debugger

`console.log` shows what you thought to print. The debugger stops the program and shows everything:

1. Open DevTools (F12, or ⌥⌘I on a Mac) and choose **Sources** (**Debugger** in Firefox).
2. Open your file and click a line number to set a **breakpoint**. Writing `debugger;` in the code does the same while DevTools is open.
3. Reload, or do whatever runs that line. The page freezes *before* the line runs.
4. Look around: hover over a name to see its value, or read the **Scope** panel. **Call Stack** lists how you got here; click an entry to see that function's variables.
5. Move on one step at a time:

| Button | Key | Does |
|---|---|---|
| Resume | F8 | runs to the next breakpoint |
| Step over | F10 | runs this line, without going into the functions it calls |
| Step into | F11 | goes into the function called on this line |
| Step out | Shift+F11 | finishes this function and stops in its caller |

Three more that save a lot of time:

- **Pause on uncaught exceptions** (a checkbox in the Breakpoints panel) stops at the moment an error is thrown, with every variable still there. For the plants bug, it stops in `average` with `numbers: undefined`; click `describe` in the call stack and `plant` shows the misspelt `hieghts`.
- A **conditional breakpoint** (right-click a line number) stops only when an expression is true, such as `plant.name === "Mint"`. Good for the 90th pass of a loop.
- A **logpoint**, from the same menu, prints a message without changing your code.

**Watch** keeps an expression such as `numbers?.length` on screen as you step. While paused, the Console works inside the paused function, so you can try a fix before you write it.

## Defensive code, in the right place

It's tempting to put `?.` and `?? 0` everywhere so nothing can ever throw. For the plants above, `average(plant.heights ?? [])` "fixes" the crash, and prints `Mint: NaN cm`. The bug is still there, only quieter.

Instead, check data **where it enters** your program: parsed JSON, form fields, storage, replies from a server. Past that point, trust it, and let a mistake throw loudly so you can find it.

## Practice

**1. Predict.** What does this print, and what does `f()` return?

```js
function f() {
  try {
    return "try";
  } finally {
    console.log("finally");
  }
}
console.log(f());
```

:::answer
`finally`, then `try`. The `return` value is worked out, then `finally` runs, then the function returns `"try"`.
:::

**2. Safe number reading.** Write `parseQuantity(text)`, which returns a whole number from 1 to 99, or throws a `RangeError` that says what was wrong with the text it was given. Test it with `"12"`, `" 7 "`, `""`, `"2.5"` and `"100"`.

:::solution
```js run
function parseQuantity(text) {
  const n = Number(text);
  if (text.trim() === "" || !Number.isInteger(n)) throw new RangeError(`"${text}" isn't a whole number`);
  if (n < 1 || n > 99) throw new RangeError(`Quantity must be 1 to 99, got ${n}`);
  return n;
}

for (const text of ["12", " 7 ", "", "2.5", "100"]) {
  try {
    console.log(parseQuantity(text));
  } catch (error) {
    console.log(`${error.name}: ${error.message}`);
  }
}
```

The empty string needs its own check, because `Number("")` is `0` (J3).
:::

**3. What's wrong here?**

```js
try {
  showOrders(JSON.parse(text));
} catch {
  alert("The file isn't valid JSON.");
}
```

:::answer
It also catches any bug inside `showOrders` and blames the file for it. Parse inside the `try`, and call `showOrders` after it.
:::

**4. Debug it.** This should print the most expensive item, but prints `Twine`. Set a breakpoint inside the loop, watch `best`, and find out why.

```js
const items = [{ name: "Twine", price: "9" }, { name: "Spade", price: "24" }, { name: "Seeds", price: "3" }];
let best = items[0];
for (const item of items) {
  if (item.price > best.price) best = item;
}
console.log(best.name);
```

:::answer
The debugger shows the prices in quotes: they're strings, so `"24" > "9"` compares text, and `"2"` comes before `"9"`. Convert them where the data comes in: `Number(item.price)`.
:::

## Project: Robust JSON importer

> [!PROJECT]
> In `~/CodingLab/javascript/j22/`, build a contact importer. Someone pastes JSON, and your page imports what it can and explains everything it can't:
> 1. Text that isn't JSON, or isn't a list, gives one clear message (a custom `ImportError`, with the parser's error as its `cause`).
> 2. Each contact needs a `name` and an `email` containing `@`; `phone` is optional, but must be text. Report **every** problem, with the item's number and the field.
> 3. Two contacts with the same email, ignoring case: keep the first and report the second.
> 4. Good contacts are imported even when others have problems. Unknown fields are dropped.
> 5. Only `ImportError` is handled. A bug in your code must still appear in the console as itself.
> 6. Nothing pasted can crash the page or run as HTML.

:::hint
Use three layers. `parseList(text)` throws an `ImportError` if there's no list to work with. `checkContact(item)` returns an array of problems for one item, empty if it's fine. `importContacts(text)` calls both and returns `{ contacts, problems }`. The page code catches `ImportError` and rethrows anything else. Items might be `null` or a number, so check that before reading `item.name`.
:::

:::solution Project solution
```html run
<style>
  .importer { font-family: system-ui, sans-serif; max-width: 40rem; color: #1e293b; }
  .importer label { display: block; font-weight: 600; margin-block-end: 0.25rem; }
  .importer textarea { width: 100%; box-sizing: border-box; height: 10rem; font-family: ui-monospace, monospace; font-size: 0.85rem; border: 1px solid #64748b; }
  .importer button { font: inherit; margin-block: 0.5rem; padding: 0.4rem 1rem; border: 1px solid #0c4f75; border-radius: 0.25rem; background: #0c4f75; color: white; }
  .importer .error { color: #a61b1b; }
  .importer li { overflow-wrap: anywhere; }
</style>
<section class="importer">
  <h1>Import contacts</h1>
  <form id="import">
    <label for="json">Contacts as JSON</label>
    <textarea id="json" spellcheck="false">[
  { "name": "Ada", "email": "ada@example.com", "phone": "555-0100" },
  { "name": "", "email": "nobody" },
  { "name": "Lin", "email": "lin@example.com", "phone": 5550123 },
  null,
  { "name": "Ada again", "email": "ADA@example.com" },
  { "name": "Sam", "email": "sam@example.com", "isAdmin": true }
]</textarea>
    <button>Import</button>
  </form>
  <p id="message" role="status"></p>
  <div id="results"></div>
</section>
<script>
  // ----- logic: no DOM -----
  class ImportError extends Error {
    constructor(message, options) {
      super(message, options);
      this.name = "ImportError";
    }
  }

  // Throws an ImportError if there's no list to work with.
  function parseList(text) {
    if (text.trim() === "") throw new ImportError("Paste some JSON first.");
    let data;
    try {
      data = JSON.parse(text);
    } catch (error) {
      throw new ImportError("That isn't valid JSON. Look for a missing quote or an extra comma.", { cause: error });
    }
    if (!Array.isArray(data)) throw new ImportError("Expected a list of contacts, starting with [ and ending with ].");
    return data;
  }

  const isText = value => typeof value === "string" && value.trim() !== "";

  // Returns every problem with one item; an empty array means it's fine.
  function checkContact(item) {
    if (typeof item !== "object" || item === null || Array.isArray(item)) {
      return [{ field: "item", message: "isn't a contact" }];
    }
    const problems = [];
    if (!isText(item.name)) problems.push({ field: "name", message: "is missing" });
    if (!isText(item.email)) problems.push({ field: "email", message: "is missing" });
    else if (!item.email.includes("@")) problems.push({ field: "email", message: `"${item.email}" has no @` });
    if (item.phone !== undefined && typeof item.phone !== "string") {
      problems.push({ field: "phone", message: "must be text, in quotes" });
    }
    return problems;
  }

  function importContacts(text) {
    const contacts = [];
    const problems = [];
    const seen = new Map();                          // email -> the item number that used it
    for (const [index, item] of parseList(text).entries()) {
      const number = index + 1;
      const found = checkContact(item);
      if (found.length === 0) {
        const email = item.email.trim().toLowerCase();
        if (seen.has(email)) {
          found.push({ field: "email", message: `is the same as item ${seen.get(email)}` });
        } else {
          seen.set(email, number);
          contacts.push({ name: item.name.trim(), email, phone: item.phone?.trim() ?? "" });   // known fields only
        }
      }
      problems.push(...found.map(problem => ({ number, ...problem })));
    }
    return { contacts, problems };
  }

  // ----- page -----
  const message = document.querySelector("#message");
  const results = document.querySelector("#results");

  function section(title, lines) {
    if (lines.length === 0) return [];
    const heading = document.createElement("h2");
    heading.textContent = title;
    const list = document.createElement("ul");
    list.append(...lines.map(line => {
      const li = document.createElement("li");
      li.textContent = line;                         // text, never HTML
      return li;
    }));
    return [heading, list];
  }

  document.querySelector("#import").addEventListener("submit", event => {
    event.preventDefault();
    results.replaceChildren();
    message.className = "";
    message.textContent = "";
    try {
      const { contacts, problems } = importContacts(document.querySelector("#json").value);
      message.textContent = `Imported ${contacts.length}. Problems found: ${problems.length}.`;
      results.append(
        ...section("Problems", problems.map(p => `Item ${p.number}: ${p.field} ${p.message}`)),
        ...section("Imported", contacts.map(c => [c.name, c.email, c.phone].filter(Boolean).join(", "))),
      );
    } catch (error) {
      if (!(error instanceof ImportError)) throw error;     // a bug: let the console show it
      message.className = "error";
      message.textContent = error.message;
      if (error.cause) console.warn("Import failed:", error.cause.name);
    }
  });

  // ----- checks -----
  const { contacts, problems } = importContacts(document.querySelector("#json").value);
  console.log(contacts);
  console.log(problems.map(p => `${p.number} ${p.field} ${p.message}`).join("\n"));
  for (const text of ["", "[1, 2,]", '{"name":"Ada"}']) {
    try {
      importContacts(text);
    } catch (error) {
      console.log(`${error.name}: ${error.message}`, "| cause:", error.cause?.name);
    }
  }
</script>
```

The checks at the bottom print:

```text
[{ name: "Ada", email: "ada@example.com", phone: "555-0100" }, { name: "Sam", email: "sam@example.com", phone: "" }]
2 name is missing
2 email "nobody" has no @
3 phone must be text, in quotes
4 item isn't a contact
5 email is the same as item 1
ImportError: Paste some JSON first. | cause: undefined
ImportError: That isn't valid JSON. Look for a missing quote or an extra comma. | cause: SyntaxError
ImportError: Expected a list of contacts, starting with [ and ending with ]. | cause: undefined
```

- One item can have several problems: item 2 is reported twice, because `checkContact` collects them instead of stopping at the first.
- `parseList` throws because there's nothing to import; `checkContact` returns problems because bad items are expected.
- Only `name`, `email` and `phone` are copied, so Sam's `isAdmin` is dropped (J9's rule).

Checked in Chrome: pasting `<img src=x onerror=alert(1)>` as a name showed it as plain text and created no image. With a bug added to `checkContact` on purpose (a misspelt name), the console showed the real `ReferenceError`, not "That isn't valid JSON". axe found no problems, and nothing scrolled sideways at 320px wide.
:::

> [!CHALLENGE]
> Add line numbers. When the text isn't valid JSON, Chrome's message ends with a position, but its wording is different in other browsers, so you can't rely on it. Write `findTrailingComma(text)`, which finds the most common mistake (a comma just before `]` or `}`) and gives its line number, and add that to the `ImportError` message when it applies. Commas inside quoted text don't count.

## Quick reference

| You want | Write |
|---|---|
| Handle a failure | `try { ... } catch (error) { ... }` |
| Always tidy up | `finally { ... }` |
| Signal a failure | `throw new RangeError("people must be 1 or more, got 0")` |
| Your own type | `class ImportError extends Error { ... this.name = "ImportError" }` |
| Keep the original error | `new ImportError("message", { cause: error })` |
| Catch only your type | `if (!(error instanceof ImportError)) throw error;` |
| See errors nothing caught | `window.addEventListener("error", ...)`, `"unhandledrejection"` |
| Stop in the debugger | click a line number in Sources, or `debugger;` |
| Step | F10 over, F11 into, Shift+F11 out, F8 resume |
| Stop where an error starts | Pause on uncaught exceptions |

## Self-check

**1.** What does `TypeError: Cannot read properties of undefined (reading 'name')` tell you?

:::answer
Something before `.name` was `undefined`. The stack trace says where; the next question is where that value should have come from.
:::

**2.** When does `finally` run?

:::answer
Always: after the `try` finishes, after a `catch`, and even when either of them returns or throws.
:::

**3.** Why check `instanceof` in a `catch` and rethrow everything else?

:::answer
So only the failures you planned for are handled. A bug in your own code still shows up as itself instead of being reported as something it isn't.
:::

**4.** Why return a list of problems for a form instead of throwing?

:::answer
Mistakes in a form are expected, and there may be several. Throwing stops at the first one; a list lets you show them all together.
:::

**5.** Why doesn't `try`/`catch` around `setTimeout` catch an error in the callback?

:::answer
The callback runs later, after the `try` block has finished. Put the `try` inside the callback.
:::

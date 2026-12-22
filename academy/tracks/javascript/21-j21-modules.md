---
title: "J21: Modules"
group: "Part 4: Deeper JavaScript"
summary: ES modules: export and import, default vs named exports, module scope, dynamic import, and CommonJS in Node.
decks: [web-dev]
---
## What you'll learn

- Splitting code into files with `export` and `import`
- Named and default exports
- Modules in the browser: `<script type="module">`, and the rules that come with it
- Loading code only when it's needed, with `import()`
- Modules in Node.js, CommonJS (`require`), and why ES modules won
- Organising a project into modules that each do one job

J18's todo app is over 200 lines in one file. That's still manageable, but every name shares one scope (J19), and to find the storage code you scroll past everything else. **Modules** let you split code into files, where each file keeps its names to itself and shares only what it chooses.

## `export` and `import`

A module is a file. Anything it wants to share, it **exports**; anything it needs from another module, it **imports**:

```js
// logic.js
export const FILTERS = ["all", "active", "done"];

export function addTodo(todos, text) {
  // ...
}

export const removeTodo = (todos, id) => todos.filter(t => t.id !== id);

function helper() {}        // not exported: no other file can use it
```

```js
// main.js
import { addTodo, removeTodo } from "./logic.js";      // just the names you need
import * as storage from "./storage.js";               // everything, as one object: storage.load()
import { render as draw } from "./view.js";            // renamed while importing
```

- `export` goes in front of a `const`, `let`, `function` or `class` declaration. You can also export a list at the end: `export { addTodo, removeTodo };`.
- Imported names are **read-only** in the importing file: `addTodo = null` there is an error.
- Imports are hoisted: they're all done before the module's own code runs, wherever they're written. Put them at the top anyway, where people look.

## Default exports

A module can also have one **default** export, imported without braces and under any name:

```js
// shout.js
export default function shout(text) {
  return `${text.toUpperCase()}!`;
}

// main.js
import shout from "./shout.js";
import yell from "./shout.js";          // the same function: the importer picks the name
```

Default exports are common in libraries and frameworks, but named exports are usually clearer: everyone uses the same name, a typo is an error instead of a quietly different name, and editors can find every use. This course uses named exports.

## Modules in the browser

A page loads its entry module with `type="module"`, and that module imports the rest:

```html
<script type="module" src="main.js"></script>
```

Module scripts behave differently from classic scripts:

```html run
<script type="module">
  console.log(this);                                    // undefined: modules are always strict
  console.log(document.querySelector("#later") !== null);   // true: modules wait for the whole page
  const answer = await Promise.resolve(42);             // await works at the top level of a module
  console.log(answer);                                  // 42
  try {
    undeclared = 5;                                     // strict mode: no accidental globals
  } catch (error) {
    console.log(error.name);                            // ReferenceError
  }
</script>
<p id="later">This paragraph comes after the script.</p>
```

| Rule | Why it matters |
|---|---|
| **Own scope** | top-level names stay in the file (J19) |
| **Strict mode**, always | `this` is `undefined` at the top level; assigning to an undeclared name throws |
| **Deferred** | runs after the page has been read, so a `<script>` in the `<head>` can find every element |
| **Top-level `await`** | a module can wait for something before carrying on (J23) |
| **Runs once** | the project's `logic.js` is imported by three modules, and Chrome fetched it once |
| **Needs a server** | opened from `file://`, Chrome refuses to load `main.js`: "blocked by CORS policy" |
| **Exact paths** | `"./logic.js"`, with the `./` and the `.js`; `"logic"` doesn't work in the browser |

The last two catch everyone. Open module pages through VS Code's preview or Live Server (J0), and write import paths exactly as the files are named. A bare name like `"lodash"` works only with a build tool (J27) or an import map.

## Loading code later: `import()`

`import` statements load everything before the page starts. For code that most visits never need, **`import()`** loads a module when it's called, and returns a promise of it:

```js
document.querySelector("#download").addEventListener("click", async () => {
  const { downloadJson } = await import("./export.js");      // fetched the first time only
  downloadJson("garden-jobs.json", { version: 1, todos: state.todos });
});
```

In the project, Chrome didn't fetch `export.js` when the page loaded; it fetched it on the first click, and not again on the second. `await` and `async` are covered properly in J23; here, `await` waits for the module to arrive.

## Modules in Node.js

Node.js runs the same modules. Tell it a folder uses them with a `package.json` beside your files:

```json
{
  "type": "module"
}
```

(or name files `.mjs`). Node can then run `logic.js` directly, which the project uses to test it.

Node also has an older module system, **CommonJS**, which you'll see in older code and tutorials:

```js
// units.cjs
function toKg(grams) {
  return grams / 1000;
}
module.exports = { toKg };

// app.cjs
const { toKg } = require("./units.cjs");
console.log(toKg(2500));      // 2.5
```

An ES module can import a CommonJS one (`import { toKg } from "./units.cjs"` worked), so old packages still work. ES modules won because they're part of the language itself, so the same code runs in browsers and Node, and because `import` and `export` are fixed at the top level: tools can see exactly what's used without running anything, and leave the rest out (J27). Write new code as ES modules.

## Organising modules

Give each module **one job**, and let imports point one way:

```text
main.js  ──►  view.js  ──►  logic.js
   │                           ▲
   └──────►  storage.js  ──────┘
```

- `logic.js` imports nothing and touches neither the page nor storage, so it can run anywhere, including in Node for tests.
- `view.js` is the only module that builds elements; `storage.js` the only one that knows the storage format.
- `main.js` holds the state and connects the others. It's the only module with "side effects" (doing something just by being loaded); the rest only define things.
- Avoid two modules importing each other (a **cycle**). It's allowed, but one of them will see the other half-loaded. If two modules need each other, the shared part usually belongs in a third.

## Practice

**1. Fix the imports.** In the browser, both of these fail. Why?

```js
import { addTodo } from "logic.js";
import { render } from "./view";
```

:::answer
Browser import paths must be exact URLs: the first needs `./` (without it, `logic.js` is a "bare" name the browser can't resolve), and the second needs the `.js` extension.
:::

**2. A money module.** Write `money.js` with named exports `formatPence(pence)` (giving `£1,234.56`) and `parsePounds(text)` (giving pence, or `null` for anything that isn't pounds with optional two-digit pence), and test it in Node.

:::solution
```js
const gbp = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });

export function formatPence(pence) {
  return gbp.format(pence / 100);
}

export function parsePounds(text) {
  const match = /^£?(\d+)(?:\.(\d{2}))?$/.exec(text.trim());
  if (!match) return null;
  return Number(match[1]) * 100 + Number(match[2] ?? 0);
}
```

```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { formatPence, parsePounds } from "./money.js";

test("formatPence", () => {
  assert.equal(formatPence(123456), "£1,234.56");
  assert.equal(formatPence(5), "£0.05");
});

test("parsePounds", () => {
  assert.equal(parsePounds("£12.50"), 1250);
  assert.equal(parsePounds(" 7 "), 700);
  assert.equal(parsePounds("12.5"), null);    // pence need two digits
  assert.equal(parsePounds("ten"), null);
});
```

With `"type": "module"` in `package.json`, `node --test` finds `money.test.js` and passes both tests.
:::

**3. Default or named?** A module exports one function as `export default`. Two files import it as `format` and `formatMoney`. What's the downside?

:::answer
The same function has different names in different files, so it's harder to search for and to recognise. A named export gives it one name everywhere.
:::

## Project: The todo app in modules

> [!PROJECT]
> In `~/CodingLab/javascript/j21/`, split your J18 todo app into modules, with no change in what it does:
> 1. `logic.js`: the pure functions (no DOM, no storage).
> 2. `storage.js`: loading and saving.
> 3. `view.js`: `render(state, focus)`.
> 4. `main.js`: the state, `update`, and the event listeners.
> 5. `index.html` loading `main.js` as a module from the `<head>`.
> 6. `logic.test.js`, testing `logic.js` in Node with `node --test`.
> 7. A "Download as JSON" button whose code is in `export.js`, loaded only when it's first clicked.

:::hint
Move code one module at a time, reloading after each move. Start with `logic.js`, since it depends on nothing. Things that `render` used to read from global variables (the state, the focus target) become arguments. Anything the view needs to work out, such as counts and the next item to focus, is logic: put it in `logic.js` and export it, so it can be tested.
:::

:::solution Project solution
The files:

```text
j21/
├── index.html
├── main.js
├── logic.js
├── logic.test.js
├── storage.js
├── view.js
├── export.js
└── package.json
```

`logic.js`, which now also works out counts and the item to move focus to:

```js
// Data and logic: pure functions, no DOM, no storage. Runs in the browser and in Node.
export const FILTERS = ["all", "active", "done"];

export function addTodo(todos, text) {
  const id = todos.reduce((max, t) => Math.max(max, t.id), 0) + 1;
  return [...todos, { id, text, done: false }];
}
export const toggleTodo = (todos, id) => todos.map(t => (t.id === id ? { ...t, done: !t.done } : t));
export const editTodo = (todos, id, text) => todos.map(t => (t.id === id ? { ...t, text } : t));
export const removeTodo = (todos, id) => todos.filter(t => t.id !== id);
export const clearDone = todos => todos.filter(t => !t.done);
export const visible = (todos, filter) =>
  filter === "active" ? todos.filter(t => !t.done) : filter === "done" ? todos.filter(t => t.done) : todos;

export function counts(todos) {
  const left = todos.filter(t => !t.done).length;
  return { left, done: todos.length - left };
}

// The item after this one in the current view, or before it; null if there's none.
export function neighbour(todos, filter, id) {
  const shown = visible(todos, filter);
  const i = shown.findIndex(t => t.id === id);
  return (shown[i + 1] ?? shown[i - 1])?.id ?? null;
}
```

`storage.js`:

```js
// Saving and loading (J17). Knows the storage format; knows nothing about the page.
import { FILTERS } from "./logic.js";

const KEY = "garden-jobs.state";
const VERSION = 1;

function openStorage() {
  try {
    localStorage.setItem("__test__", "1");
    localStorage.removeItem("__test__");
    return localStorage;
  } catch {
    return null;
  }
}
const storage = openStorage();

export function load() {
  try {
    const saved = JSON.parse(storage?.getItem(KEY) ?? "null");
    if (saved?.version !== VERSION || !Array.isArray(saved.todos)) return {};
    const todos = saved.todos.filter(t => Number.isInteger(t.id) && typeof t.text === "string" && typeof t.done === "boolean");
    return { todos, filter: FILTERS.includes(saved.filter) ? saved.filter : "all" };
  } catch {
    return {};
  }
}

export function save({ todos, filter }) {
  try {
    storage?.setItem(KEY, JSON.stringify({ version: VERSION, todos, filter }));
  } catch {
    // full or blocked: the app still works, it just won't remember
  }
}
```

`view.js`:

```js
// The view: state in, DOM out. The only module that builds elements.
import { visible, counts } from "./logic.js";

const list = document.querySelector("#items");

function button(text, action, label) {
  const b = document.createElement("button");
  b.type = action === "save" ? "submit" : "button";
  b.textContent = text;
  b.dataset.action = action;
  b.dataset.part = action;
  if (label) b.setAttribute("aria-label", label);
  return b;
}

function todoItem(todo, editing) {
  const li = document.createElement("li");
  li.dataset.id = todo.id;
  li.classList.toggle("done", todo.done);

  if (editing === todo.id) {
    const form = document.createElement("form");
    const input = document.createElement("input");
    input.type = "text";
    input.value = todo.text;
    input.required = true;
    input.maxLength = 200;
    input.dataset.part = "edit";
    input.setAttribute("aria-label", `Edit job: ${todo.text}`);
    form.append(input, button("Save", "save"), button("Cancel", "cancel"));
    li.append(form);
    return li;
  }

  const box = document.createElement("input");
  box.type = "checkbox";
  box.id = `todo-${todo.id}`;
  box.checked = todo.done;
  box.dataset.action = "toggle";
  box.dataset.part = "toggle";
  const label = document.createElement("label");
  label.className = "text";
  label.htmlFor = box.id;
  label.textContent = todo.text;
  li.append(box, label, button("Edit", "edit", `Edit ${todo.text}`), button("Delete", "delete", `Delete ${todo.text}`));
  return li;
}

const EMPTY = { all: "No jobs yet. Add one above.", active: "All done!", done: "Nothing done yet." };

// focus is [id, part], or [null, elementId], or null to leave focus alone.
export function render(state, focus = null) {
  const shown = visible(state.todos, state.filter);
  list.replaceChildren(...shown.map(todo => todoItem(todo, state.editing)));

  const { left, done } = counts(state.todos);
  document.querySelector("#count").textContent = `${left} to do, ${done} done`;
  document.querySelector("#empty").textContent = shown.length > 0 ? "" : EMPTY[state.filter];
  document.querySelector("#clear").hidden = done === 0;
  for (const b of document.querySelectorAll("[data-filter]")) {
    b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
  }

  if (focus) {
    const [id, part] = focus;
    const target = id === null ? document.getElementById(part) : list.querySelector(`[data-id="${id}"] [data-part="${part}"]`);
    (target ?? document.querySelector("#new-text")).focus();
  }
}
```

`main.js`:

```js
// Wires everything together: holds the state, turns events into updates.
import { addTodo, toggleTodo, editTodo, removeTodo, clearDone, visible, neighbour } from "./logic.js";
import * as storage from "./storage.js";
import { render } from "./view.js";

let state = { todos: [], filter: "all", editing: null, ...storage.load() };

function update(changes, focus = null) {
  state = { ...state, ...changes };
  storage.save(state);
  render(state, focus);
}

const after = id => {
  const next = neighbour(state.todos, state.filter, id);
  return next === null ? [null, "new-text"] : [next, "toggle"];
};
const idOf = element => Number(element.closest("li").dataset.id);
const list = document.querySelector("#items");

document.querySelector("#add").addEventListener("submit", event => {
  event.preventDefault();
  const input = document.querySelector("#new-text");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  update({ todos: addTodo(state.todos, text), filter: state.filter === "done" ? "all" : state.filter }, [null, "new-text"]);
});

document.querySelector(".filters").addEventListener("click", event => {
  const b = event.target.closest("[data-filter]");
  if (b) update({ filter: b.dataset.filter, editing: null });
});

document.querySelector("#clear").addEventListener("click", () => {
  update({ todos: clearDone(state.todos) }, [null, "new-text"]);
});

document.querySelector("#download").addEventListener("click", async () => {
  const { downloadJson } = await import("./export.js");      // fetched the first time only
  downloadJson("garden-jobs.json", { version: 1, todos: state.todos });
});

list.addEventListener("change", event => {
  if (event.target.dataset.action !== "toggle") return;
  const id = idOf(event.target);
  const todos = toggleTodo(state.todos, id);
  const stays = visible(todos, state.filter).some(t => t.id === id);
  update({ todos }, stays ? [id, "toggle"] : after(id));
});

list.addEventListener("click", event => {
  const action = event.target.closest("[data-action]")?.dataset.action;
  if (!action || action === "toggle" || action === "save") return;
  const id = idOf(event.target);
  if (action === "edit") update({ editing: id }, [id, "edit"]);
  if (action === "cancel") update({ editing: null }, [id, "edit"]);
  if (action === "delete") update({ todos: removeTodo(state.todos, id) }, after(id));
});

list.addEventListener("submit", event => {
  event.preventDefault();
  const id = idOf(event.target);
  const text = event.target.querySelector("input").value.trim();
  if (text) update({ todos: editTodo(state.todos, id, text), editing: null }, [id, "edit"]);
});

list.addEventListener("keydown", event => {
  if (event.key === "Escape" && state.editing !== null) update({ editing: null }, [state.editing, "edit"]);
});

render(state);
```

`export.js`:

```js
// Loaded only when someone asks to download: most visits never need it.
export function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}
```

`index.html` is J18's markup and styles, wrapped in a full page with `<script type="module" src="main.js"></script>` in the `<head>`, the page inside `<main>`, and the extra Download button.

`logic.test.js`:

```js
// Run with: node --test
import { test } from "node:test";
import assert from "node:assert/strict";
import { addTodo, toggleTodo, removeTodo, visible, counts, neighbour } from "./logic.js";

const three = ["Sow basil", "Water tomatoes", "Buy twine"].reduce(addTodo, []);

test("addTodo gives ids 1, 2, 3 and leaves the old array alone", () => {
  const before = three.slice(0, 2);
  assert.deepEqual(three.map(t => t.id), [1, 2, 3]);
  addTodo(before, "x");
  assert.equal(before.length, 2);
});

test("ids carry on from the highest, even after a delete", () => {
  assert.equal(addTodo(removeTodo(three, 2), "x").at(-1).id, 4);
});

test("filters and counts", () => {
  const todos = toggleTodo(three, 1);
  assert.deepEqual(visible(todos, "active").map(t => t.id), [2, 3]);
  assert.deepEqual(visible(todos, "done").map(t => t.id), [1]);
  assert.deepEqual(counts(todos), { left: 2, done: 1 });
});

test("neighbour picks the next item, then the one before, then null", () => {
  assert.equal(neighbour(three, "all", 1), 2);
  assert.equal(neighbour(three, "all", 3), 2);
  assert.equal(neighbour(three.slice(0, 1), "all", 1), null);
});
```

```text
$ node --test
✔ addTodo gives ids 1, 2, 3 and leaves the old array alone
✔ ids carry on from the highest, even after a delete
✔ filters and counts
✔ neighbour picks the next item, then the one before, then null
ℹ tests 4
ℹ pass 4
ℹ fail 0
```

Checked in Chrome on a served page: J18's keyboard run gave the same results (focus kept on ticking, back on Edit after saving, moved to the next job after deleting), the jobs survived a reload, and axe found no problems. `logic.js` was fetched once, although three modules import it, and `export.js` only on the first click of Download, which saved `garden-jobs.json`. Opened from `file://`, nothing worked, and the console showed the CORS error.
:::

> [!CHALLENGE]
> Add an `import.js` module, loaded with `import()` when someone chooses a file, that reads a downloaded `garden-jobs.json` back in. Put the checking of its contents in `logic.js` as a pure function (`checkImport(data)` returning the todos or a list of problems), and test it with `node --test`.

## Quick reference

| You want | Write |
|---|---|
| Share a name | `export function f() {}`, `export const x = 1` |
| Use names from a module | `import { f, x } from "./file.js"` |
| Rename while importing | `import { f as g } from "./file.js"` |
| Everything as one object | `import * as file from "./file.js"` |
| A default export | `export default ...`; `import anything from "./file.js"` |
| Load a module in a page | `<script type="module" src="main.js"></script>` |
| Load on demand | `const mod = await import("./file.js")` |
| ES modules in Node | `"type": "module"` in `package.json`, or `.mjs` |
| Older Node code | `const x = require("./file.cjs")`, `module.exports = {...}` |
| Test a module in Node | `node --test` with `node:test` and `node:assert/strict` |

## Self-check

**1.** What's the difference between a named and a default export?

:::answer
A module can have many named exports, imported in braces by their exact names; it can have one default export, imported without braces under any name.
:::

**2.** Why does a module page opened from `file://` fail?

:::answer
Browsers load modules with CORS rules, which `file://` pages can't satisfy, so the module is blocked. Serve the page over `http://`, for example with Live Server.
:::

**3.** When does a `<script type="module">` in the `<head>` run?

:::answer
After the whole page has been read (modules are deferred), so it can find every element.
:::

**4.** Three modules import `logic.js`. How many times does it run?

:::answer
Once. Every importer gets the same, already-loaded module.
:::

**5.** Why keep `logic.js` free of DOM and storage code?

:::answer
So it depends on nothing: it's easy to understand, can be reused, and can be tested in Node without a browser.
:::

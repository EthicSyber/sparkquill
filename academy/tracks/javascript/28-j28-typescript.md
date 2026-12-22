---
title: "J28: TypeScript essentials"
group: "Part 5: Real-world JavaScript"
summary: Why TypeScript, type annotations, interfaces and types, unions, generics, narrowing, and strict mode.
decks: [web-dev]
---
## What you'll learn

- What TypeScript checks, and what it can't
- Annotations, and how much TypeScript works out by itself
- Describing objects with `interface` and `type`
- Unions, literal types and **narrowing**
- `unknown` for data from outside, and why `any` and `as` are risky
- Generics: functions that work for any type and still know which one
- Typing code that touches the page

In JavaScript, passing text where a number should be isn't an error until that line runs, and sometimes not even then: you get `NaN` on the page. **TypeScript** is JavaScript with types written in. A checker reads your code *before* it runs and tells you where the types don't fit. Most professional front-end projects use it.

## Your first check

Save this as `total.ts`:

```ts
function total(prices: number[], discount: number): number {
  return prices.reduce((sum, p) => sum + p, 0) * (1 - discount);
}

total([250, 300], 0.1);
total([250, 300], "10%");
total([250, 300]);

const plant = { name: "Basil", height: 40 };
console.log(plant.hieght);
plant.height = "tall";
```

`prices: number[]` is an **annotation**: `prices` must be an array of numbers. The `: number` after the brackets is what the function returns. TypeScript's checker is a program called `tsc`:

```text
total.ts(6,19): error TS2345: Argument of type 'string' is not assignable to parameter of type 'number'.
total.ts(7,1): error TS2554: Expected 2 arguments, but got 1.
total.ts(10,19): error TS2551: Property 'hieght' does not exist on type '{ name: string; height: number; }'. Did you mean 'height'?
total.ts(11,1): error TS2322: Type 'string' is not assignable to type 'number'.
```

Plain JavaScript would run all of these. VS Code understands TypeScript without any setup, so you'll see these as red underlines while you type, along with suggestions that know exactly what `plant` contains.

Notice that `plant` has no annotation. TypeScript **inferred** its type from the value. A good habit: annotate function parameters and return values, and let it work out the rest.

## Types disappear

A browser can't run TypeScript. Before your code gets there, the types are removed, and what's left is JavaScript. **Nothing checks types while the program runs.** This one passes the checker:

```ts
function total(prices: number[], discount: number): number {
  return prices.reduce((sum, p) => sum + p, 0) * (1 - discount);
}
const discount: number = JSON.parse('"10%"');      // TypeScript believes you
console.log(total([250, 300], discount));
```

and prints `NaN`. `JSON.parse` can return anything, and the annotation is only your claim about it. So the rule from J22 still stands: check data where it enters the program. TypeScript makes sure you're consistent *after* that.

Node.js 22.18 and later can run a `.ts` file directly (`node total.ts`), by removing the types as it reads the file. It doesn't check them. Vite does the same. The checking is always a separate step: your editor, or `tsc`.

## The types you'll use most

| Type | Means |
|---|---|
| `string`, `number`, `boolean` | the basic values |
| `string[]` | an array of strings |
| `string \| null` | one or the other: a **union** |
| `"small" \| "large"` | exactly one of these texts: **literal types** |
| `{ name: string; phone?: string }` | an object; `?` means it may be missing |
| `(text: string) => void` | a function that takes text and returns nothing useful |
| `Map<string, number>` | a `Map` from text to numbers |
| `Record<string, number>` | an object used as a lookup table |
| `Partial<Todo>` | a `Todo` where every property may be missing |
| `Promise<Todo[]>` | what an async function gives back |
| `unknown` | could be anything: check before using it |
| `any` | switches checking off: avoid it |

## Naming shapes: `interface` and `type`

Give a shape a name when you use it more than once:

```ts
interface Todo {
  readonly id: number;
  readonly text: string;
  readonly done: boolean;
}

type Filter = "all" | "active" | "done";

const filter: Filter = "actve";     // error: not one of the three
```

- `interface` describes objects. `type` names anything, including unions. For an object, either works. This course uses `interface` for objects and `type` for everything else.
- `readonly` means the property can't be assigned to after the object is made. J18's rule of making new objects instead of changing old ones is now checked for you.
- What matters is the **shape**, not the name. Any object with the right properties is a `Todo`, wherever it came from.

`"actve"` shows why literal types are so useful. In JavaScript, a misspelt filter silently shows the wrong list.

## Unions and narrowing

A union says a value could be one of several things. Before you use it, find out which, with the ordinary checks you already know. TypeScript follows along, and that's called **narrowing**:

```ts
function shout(text: string | null): string {
  if (text === null) return "";
  return text.toUpperCase();              // here it knows text is a string
}
```

`typeof x === "string"`, `x instanceof Date`, `Array.isArray(x)`, `x === null` and `"name" in x` all narrow.

The most useful pattern puts a label on each kind of object. J24's four states become:

```ts
type Result =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; plants: string[] };

function describe(result: Result): string {
  switch (result.status) {
    case "loading":
      return "Loading...";
    case "error":
      return `Problem: ${result.message}`;
    case "ready":
      return `${result.plants.length} plants`;
  }
}

function careless(result: Result): string {
  return result.message;
}
```

```text
b.ts(18,17): error TS2339: Property 'message' does not exist on type 'Result'.
  Property 'message' does not exist on type '{ status: "loading"; }'.
```

Inside `case "error"`, there's a `message`; outside it, there isn't, and `careless` is refused. A state with both an error message and plants can't even be written down.

The `switch` has another benefit. Add a new status to the union and forget to handle it, and the function no longer returns a string every time, so you get `error TS2366: Function lacks ending return statement`. The checker takes you to every place that needs updating.

## `unknown`, `any` and `as`

| | What it says |
|---|---|
| `unknown` | "I don't know what this is." You must narrow it before you use it. |
| `any` | "Don't check this, or anything made from it." |
| `value as Todo` | "Trust me, it's a `Todo`." Nothing is checked or converted. |

`JSON.parse` returns `any`, which quietly switches off checking for everything you do with the result. Put it in an `unknown` straight away, then prove what it is with a **type guard**: a function whose return type is `value is Something`:

```ts
const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

const isTodo = (value: unknown): value is Todo =>
  isObject(value) &&
  Number.isInteger(value.id) &&
  typeof value.text === "string" &&
  typeof value.done === "boolean";

const data: unknown = JSON.parse(text);
const todos = Array.isArray(data) ? data.filter(isTodo) : [];      // Todo[], and it's true
```

> [!PITFALL]
> `JSON.parse(text) as Todo[]` looks tidier and does nothing at all. If the data is wrong, the error appears later, somewhere else, with TypeScript insisting that everything is fine.

## Generics

Some functions work for many types. With `any`, you'd lose track of which. A **generic** has a type parameter, a stand-in filled in at each call:

```ts
function first<T>(items: T[]): T | undefined {
  return items[0];
}

const herb = first(["Basil", "Mint"]);      // string | undefined
const height = first([40, 60]);             // number | undefined
herb.toUpperCase();
herb?.toUpperCase();                        // fine: only runs if there is one
```

```text
c.ts(7,1): error TS18048: 'herb' is possibly 'undefined'.
```

`T` is `string` in the first call and `number` in the second; you don't have to say so. You've used generics already: `number[]` is short for `Array<number>`, and `Map<string, number>` and `Promise<Todo>` are generic types.

A parameter can have a limit, written with `extends`. Here `K` must be the name of one of `T`'s properties:

```ts
function byKey<T, K extends keyof T>(items: T[], key: K): T[K][] {
  return items.map((item) => item[key]);
}
const plants = [{ name: "Basil", height: 40 }];
const heights: number[] = byKey(plants, "height");
byKey(plants, "colour");
```

```text
e.ts(6,15): error TS2345: Argument of type '"colour"' is not assignable to parameter of type '"height" | "name"'.
```

You'll use generics written by others every day, and write your own now and then. If a type parameter appears only once in a function, you don't need it.

## Typing code that touches the page

TypeScript knows every browser feature, but it can't see your HTML:

```ts
const input = document.querySelector("#age");
input.value;
```

```text
error TS18047: 'input' is possibly 'null'.
error TS2339: Property 'value' does not exist on type 'Element'.
```

Both are fair. There may be no such element, and it may not be an input. You could write `querySelector<HTMLInputElement>("#age")!`, where the `!` means "it's not null, trust me", but that's two unchecked promises. The project checks once, in a small helper, and gets a useful message when the HTML and the code disagree:

```ts
// Finds an element and checks what it is, so the rest of the code doesn't have to.
export function find<T extends Element>(
  selector: string,
  type: new () => T,
  root: ParentNode = document,
): T {
  const element = root.querySelector(selector);
  if (!(element instanceof type)) {
    throw new Error(`Expected a ${type.name} at "${selector}"`);
  }
  return element;
}
```

`find("#age", HTMLInputElement)` returns an `HTMLInputElement`, really.

`event.target` has the same problem: it could be any kind of target. Narrow it with `instanceof` before calling `closest`.

## `strict`

TypeScript's settings live in `tsconfig.json`. The one that matters is `"strict": true`. Without it, `null` can hide anywhere and parameters without types are silently `any`. It's on by default since TypeScript 6; write it down anyway, so nobody has to wonder. `"noUncheckedIndexedAccess": true` is worth adding: it makes `items[5]` possibly `undefined`, which it is.

> [!NOTE]
> TypeScript 7 (July 2026) is a rewrite that checks code around ten times faster. Some tools that build on the old version hadn't caught up by December 2026, including `typescript-eslint`, which connects ESLint to TypeScript and accepts only versions below 6.1. That's why this project leaves ESLint out: `tsc` already reports misspelt names and unused variables. If you need ESLint too, TypeScript's release notes show how to install version 6 beside version 7.

## Practice

**1. What's inferred?** Give the type of each: a) `const a = [1, 2, 3]`, b) `const b = "red"`, c) `let c = "red"`, d) `const d = [1, "two"]`.

:::answer
a) `number[]`. b) `"red"`: a `const` can't change, so it's that exact text. c) `string`. d) `(string | number)[]`.
:::

**2. Design the union.** A booking is either requested, confirmed (with a table number), or cancelled (with a reason). Write the type, and `summary(booking)`.

:::solution
```ts
type Booking =
  | { status: "requested"; name: string }
  | { status: "confirmed"; name: string; table: number }
  | { status: "cancelled"; name: string; reason: string };

function summary(booking: Booking): string {
  switch (booking.status) {
    case "requested":
      return `${booking.name} is waiting to hear`;
    case "confirmed":
      return `${booking.name} has table ${booking.table}`;
    case "cancelled":
      return `${booking.name} cancelled: ${booking.reason}`;
  }
}
```

With one shape and optional fields, `{ name, table?, reason? }`, a confirmed booking without a table would be allowed.
:::

**3. Fix it without `any` or `as`.**

```ts
function readAge(text: string): number {
  const data = JSON.parse(text);
  return data.person.age;
}
```

:::solution
```ts
const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

function readAge(text: string): number {
  const data: unknown = JSON.parse(text);
  if (!isObject(data) || !isObject(data.person) || typeof data.person.age !== "number") {
    throw new TypeError("Expected { person: { age: number } }");
  }
  return data.person.age;
}
```
:::

## Project: Convert the todo app to TypeScript

> [!PROJECT]
> In `~/CodingLab/javascript/j28/`, make a TypeScript version of J27's todo app:
> 1. Start from `npm create vite@latest garden-jobs-ts -- --template vanilla-ts`, with `strict` and `noUncheckedIndexedAccess` on.
> 2. Describe the app's shapes in `types.ts`, using literal types for the filter and a union for where focus goes.
> 3. No `any`, no `as`, no `!`.
> 4. Saved data is `unknown` until it's been checked, with tests for damaged data.
> 5. `npm run check` runs Prettier, `tsc` and the tests.
> 6. The app behaves exactly as before.

:::hint
Rename the files to `.ts`, change the imports to match, and run `npx tsc`. Don't be put off by the length of the list: J27's code gave 88 errors, and most came from the same few causes. Start with `types.ts` and `logic.ts`, because typing the parameters there clears the most.
:::

:::hint
`render`'s focus argument was `[id, part]` or `[null, elementId]`, which is hard to describe and easy to get wrong. Give it a label instead: `{ kind: "job", id, part }` or `{ kind: "page", elementId }`.
:::

:::solution Project solution
```bash
cd ~/CodingLab/javascript/j28
npm create vite@latest garden-jobs-ts -- --template vanilla-ts
cd garden-jobs-ts
npm install
npm install -D prettier @types/node
rm -r src/* public/*
```

Copy `src`, `index.html`, `.prettierrc` and the two `.env` files from J27. Rename each `.js` in `src` to `.ts`, change the imports, and point `index.html` at `/src/main.ts`. In `tsconfig.json`, three lines change:

```json
"types": ["vite/client", "node"],
"strict": true,
"noUncheckedIndexedAccess": true,
```

`"node"` is for the tests. The template already sets `"erasableSyntaxOnly"`, which keeps you to TypeScript that Node can run by removing types, and `"allowImportingTsExtensions"`, so imports can say `./logic.ts`.

`src/types.ts`:

```ts
// The shapes the whole app shares.
export type Filter = "all" | "active" | "done";

export interface Todo {
  readonly id: number;
  readonly text: string;
  readonly done: boolean;
}

export interface State {
  todos: Todo[];
  filter: Filter;
  editing: number | null; // the id of the job being edited
}

// Where focus goes after a redraw: a control in one job, or an element on the page.
export type Focus =
  { kind: "job"; id: number; part: "toggle" | "edit" } | { kind: "page"; elementId: string };
```

`src/dom.ts` is the helper from the lesson. `src/logic.ts`:

```ts
// Data and logic: pure functions, no DOM, no storage. Runs in the browser and in Node.
import type { Filter, Todo } from "./types.ts";

export const FILTERS: readonly Filter[] = ["all", "active", "done"];

export function addTodo(todos: Todo[], text: string): Todo[] {
  const id = todos.reduce((max, t) => Math.max(max, t.id), 0) + 1;
  return [...todos, { id, text, done: false }];
}
export const toggleTodo = (todos: Todo[], id: number): Todo[] =>
  todos.map((t) => (t.id === id ? { ...t, done: !t.done } : t));
export const editTodo = (todos: Todo[], id: number, text: string): Todo[] =>
  todos.map((t) => (t.id === id ? { ...t, text } : t));
export const removeTodo = (todos: Todo[], id: number): Todo[] => todos.filter((t) => t.id !== id);
export const clearDone = (todos: Todo[]): Todo[] => todos.filter((t) => !t.done);

export function visible(todos: Todo[], filter: Filter): Todo[] {
  switch (filter) {
    case "all":
      return todos;
    case "active":
      return todos.filter((t) => !t.done);
    case "done":
      return todos.filter((t) => t.done);
  }
}

export function counts(todos: Todo[]): { left: number; done: number } {
  const left = todos.filter((t) => !t.done).length;
  return { left, done: todos.length - left };
}

// The item after this one in the current view, or before it; null if there's none.
export function neighbour(todos: Todo[], filter: Filter, id: number): number | null {
  const shown = visible(todos, filter);
  const i = shown.findIndex((t) => t.id === id);
  return (shown[i + 1] ?? shown[i - 1])?.id ?? null;
}
```

`src/storage.ts`:

```ts
// Saving and loading (J17). Knows the storage format; knows nothing about the page.
import { FILTERS } from "./logic.ts";
import type { Filter, State, Todo } from "./types.ts";

const KEY = "garden-jobs.state";
const VERSION = 1;

function openStorage(): Storage | null {
  try {
    localStorage.setItem("__test__", "1");
    localStorage.removeItem("__test__");
    return localStorage;
  } catch {
    return null;
  }
}
const storage = openStorage();

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

const isFilter = (value: unknown): value is Filter => FILTERS.some((f) => f === value);

const isTodo = (value: unknown): value is Todo =>
  isObject(value) &&
  Number.isInteger(value.id) &&
  typeof value.text === "string" &&
  typeof value.done === "boolean";

// Saved text can be anything: old, damaged, or edited by hand. Nothing gets out unchecked.
export function parseSaved(text: string | null): Partial<State> {
  let saved: unknown;
  try {
    saved = JSON.parse(text ?? "null");
  } catch {
    return {};
  }
  if (!isObject(saved) || saved.version !== VERSION || !Array.isArray(saved.todos)) return {};
  return {
    todos: saved.todos.filter(isTodo),
    filter: isFilter(saved.filter) ? saved.filter : "all",
  };
}

export const load = (): Partial<State> => parseSaved(storage?.getItem(KEY) ?? null);

export function save({ todos, filter }: State): void {
  try {
    storage?.setItem(KEY, JSON.stringify({ version: VERSION, todos, filter }));
  } catch {
    // full or blocked: the app still works, it just won't remember
  }
}
```

`src/view.ts`:

```ts
// The view: state in, DOM out. The only module that builds elements.
import { find } from "./dom.ts";
import { visible, counts } from "./logic.ts";
import type { Filter, Focus, State, Todo } from "./types.ts";

type Action = "save" | "cancel" | "edit" | "delete";

const list = find("#items", HTMLUListElement);
const newText = find("#new-text", HTMLInputElement);

function button(text: string, action: Action, label?: string): HTMLButtonElement {
  const b = document.createElement("button");
  b.type = action === "save" ? "submit" : "button";
  b.textContent = text;
  b.dataset.action = action;
  b.dataset.part = action;
  if (label) b.setAttribute("aria-label", label);
  return b;
}

function todoItem(todo: Todo, editing: number | null): HTMLLIElement {
  const li = document.createElement("li");
  li.dataset.id = String(todo.id);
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
  li.append(
    box,
    label,
    button("Edit", "edit", `Edit ${todo.text}`),
    button("Delete", "delete", `Delete ${todo.text}`),
  );
  return li;
}

const EMPTY: Record<Filter, string> = {
  all: "No jobs yet. Add one above.",
  active: "All done!",
  done: "Nothing done yet.",
};

function focusTarget(focus: Focus): HTMLElement {
  const target =
    focus.kind === "page"
      ? document.getElementById(focus.elementId)
      : list.querySelector<HTMLElement>(`[data-id="${focus.id}"] [data-part="${focus.part}"]`);
  return target ?? newText;
}

export function render(state: State, focus: Focus | null = null): void {
  const shown = visible(state.todos, state.filter);
  list.replaceChildren(...shown.map((todo) => todoItem(todo, state.editing)));

  const { left, done } = counts(state.todos);
  find("#count", HTMLElement).textContent = `${left} to do, ${done} done`;
  find("#empty", HTMLElement).textContent = shown.length > 0 ? "" : EMPTY[state.filter];
  find("#clear", HTMLButtonElement).hidden = done === 0;
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-filter]")) {
    b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
  }

  if (focus) focusTarget(focus).focus();
}
```

`src/main.ts`:

```ts
// Wires everything together: holds the state, turns events into updates.
import { find } from "./dom.ts";
import {
  FILTERS,
  addTodo,
  toggleTodo,
  editTodo,
  removeTodo,
  clearDone,
  visible,
  neighbour,
} from "./logic.ts";
import * as storage from "./storage.ts";
import type { Focus, State } from "./types.ts";
import { render } from "./view.ts";
import "./style.css";

let state: State = { todos: [], filter: "all", editing: null, ...storage.load() };

function update(changes: Partial<State>, focus: Focus | null = null): void {
  state = { ...state, ...changes };
  storage.save(state);
  render(state, focus);
}

const NEW_TEXT: Focus = { kind: "page", elementId: "new-text" };

function after(id: number): Focus {
  const next = neighbour(state.todos, state.filter, id);
  return next === null ? NEW_TEXT : { kind: "job", id: next, part: "toggle" };
}

// The control an event came from, and the job it belongs to; null if it came from anywhere else.
function jobControl(event: Event): { id: number; action: string | undefined } | null {
  if (!(event.target instanceof Element)) return null;
  const job = event.target.closest<HTMLElement>("li[data-id]");
  if (!job) return null;
  const control = event.target.closest<HTMLElement>("[data-action]");
  return { id: Number(job.dataset.id), action: control?.dataset.action };
}

const list = find("#items", HTMLUListElement);
const newText = find("#new-text", HTMLInputElement);

find("#add", HTMLFormElement).addEventListener("submit", (event) => {
  event.preventDefault();
  const text = newText.value.trim();
  if (!text) return;
  newText.value = "";
  const filter = state.filter === "done" ? "all" : state.filter;
  update({ todos: addTodo(state.todos, text), filter }, NEW_TEXT);
});

find(".filters", HTMLElement).addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) return;
  const chosen = event.target.closest<HTMLElement>("[data-filter]")?.dataset.filter;
  const filter = FILTERS.find((f) => f === chosen);
  if (filter) update({ filter, editing: null });
});

find("#clear", HTMLButtonElement).addEventListener("click", () => {
  update({ todos: clearDone(state.todos) }, NEW_TEXT);
});

find("#download", HTMLButtonElement).addEventListener("click", async () => {
  const { downloadJson } = await import("./export.ts"); // fetched the first time only
  downloadJson("garden-jobs.json", { version: 1, todos: state.todos });
});

list.addEventListener("change", (event) => {
  const control = jobControl(event);
  if (control?.action !== "toggle") return;
  const { id } = control;
  const todos = toggleTodo(state.todos, id);
  const stays = visible(todos, state.filter).some((t) => t.id === id);
  update({ todos }, stays ? { kind: "job", id, part: "toggle" } : after(id));
});

list.addEventListener("click", (event) => {
  const control = jobControl(event);
  if (!control) return;
  const { id, action } = control;
  if (action === "edit") update({ editing: id }, { kind: "job", id, part: "edit" });
  if (action === "cancel") update({ editing: null }, { kind: "job", id, part: "edit" });
  if (action === "delete") update({ todos: removeTodo(state.todos, id) }, after(id));
});

list.addEventListener("submit", (event) => {
  event.preventDefault();
  const control = jobControl(event);
  if (!control || !(event.target instanceof HTMLFormElement)) return;
  const { id } = control;
  const text = find("input", HTMLInputElement, event.target).value.trim();
  if (text) {
    update(
      { todos: editTodo(state.todos, id, text), editing: null },
      { kind: "job", id, part: "edit" },
    );
  }
});

list.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && state.editing !== null) {
    update({ editing: null }, { kind: "job", id: state.editing, part: "edit" });
  }
});

render(state);
```

`src/export.ts` needs only types on its parameters and result:

```ts
export function downloadJson(filename: string, data: unknown): void {
```

`src/storage.test.ts`:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseSaved } from "./storage.ts";

const saved = (todos: unknown, filter: unknown = "all") =>
  JSON.stringify({ version: 1, todos, filter });
const good = { id: 1, text: "Sow basil", done: false };

test("good data comes back", () => {
  assert.deepEqual(parseSaved(saved([good], "done")), { todos: [good], filter: "done" });
});

test("nothing saved, or not JSON, gives nothing", () => {
  assert.deepEqual(parseSaved(null), {});
  assert.deepEqual(parseSaved("{oops"), {});
});

test("damaged jobs are dropped and the good ones kept", () => {
  const { todos } = parseSaved(saved([null, 7, { id: "2", text: "x", done: false }, good]));
  assert.deepEqual(todos, [good]);
});

test("an unknown filter becomes all", () => {
  assert.equal(parseSaved(saved([], "sideways")).filter, "all");
});
```

`package.json`'s scripts:

```json
"scripts": {
  "dev": "vite",
  "build": "tsc && vite build",
  "preview": "vite preview",
  "format": "prettier --write .",
  "test": "node --test",
  "check": "prettier --check . && tsc && node --test"
}
```

- `visible` has no `default` and no return at the end, on purpose. If someone adds a filter, `tsc` points at it.
- `import type` says that an import is only a type, so it can be removed completely.
- `Record<Filter, string>` makes `EMPTY` complete: leave out a filter, or misspell one, and it's an error.
- `build` runs `tsc` first, because Vite doesn't check types.

**Did it find anything?** Yes. J21's `load` read `t.id` from each saved job without asking whether `t` was an object. One `null` in the saved list threw an error, `catch` returned nothing, and *every* job was lost. With `unknown`, you can't write that: `isTodo` has to check first. Tried in Chrome with `[null, { "id": 1, "text": "kept", "done": false }]` saved, the old version opened empty, and this one shows "kept".

All eight tests pass, and `tsc` reports nothing. J18's keyboard run in the built site gave the same results as before. The JavaScript went from 6.7 kB to 7.3 kB because of the added checks; the types themselves add nothing.
:::

> [!CHALLENGE]
> Add a due date to each job. Change `Todo` first, and let `tsc` lead you to every place that needs to know. Old saved data has no dates, so raise `VERSION` to 2 and write `upgrade(saved)`, which turns version 1 data into version 2 instead of throwing it away.

## Quick reference

| You want | Write |
|---|---|
| A typed function | `function f(name: string, n = 1): string { ... }` |
| An object's shape | `interface Todo { id: number; note?: string }` |
| One of a few values | `type Size = "small" \| "large"` |
| Kinds of object | `type R = { status: "ok"; data: D } \| { status: "error"; message: string }` |
| Data from outside | `const data: unknown = JSON.parse(text)` |
| Prove a type | `(value: unknown): value is Todo => ...` |
| Any type, remembered | `function first<T>(items: T[]): T \| undefined` |
| Every key covered | `Record<Filter, string>` |
| Import only a type | `import type { Todo } from "./types.ts"` |
| Check everything | `npx tsc` (with `"noEmit": true` in `tsconfig.json`) |

## Self-check

**1.** What happens to types when the code runs?

:::answer
They're gone. They're removed before the browser or Node runs the code, so nothing is checked at run time.
:::

**2.** What's the difference between `unknown` and `any`?

:::answer
Both can hold anything. `unknown` makes you check before you use it; `any` turns checking off.
:::

**3.** What does narrowing mean?

:::answer
After a check such as `typeof x === "string"`, TypeScript knows the more exact type inside that branch.
:::

**4.** Why is `{ status: "error"; message: string }` in a union better than an optional `message`?

:::answer
The message exists exactly when the status is `"error"`, so you can't forget it, or read it in the wrong state.
:::

**5.** Vite builds your project without complaint. Are the types correct?

:::answer
You don't know. Vite only removes the types. Run `tsc` to check them.
:::

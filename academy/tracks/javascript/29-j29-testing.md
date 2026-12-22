---
title: "J29: Testing JavaScript"
group: "Part 5: Real-world JavaScript"
summary: Unit tests with Vitest, test structure, mocking, testing DOM code, and what to test.
decks: [web-dev]
---
## What you'll learn

- Writing tests with **Vitest**: `describe`, `it` and `expect`
- Reading a failure
- Making code easy to test by passing in what it depends on
- Mocks and fake timers
- Testing code that uses the page
- What coverage tells you, and what to test at all

You've been checking code since J18: with `console.assert`, then with `node --test` in J21. A test is only that: code that runs your code and complains if the answer is wrong. The point isn't today's bug, which you can see. It's next month's, when you change something and forget what else depended on it.

`node --test` is fine for plain logic. **Vitest** adds a clearer `expect`, tests that rerun as you save, and a pretend page to test the DOM with. It uses your Vite settings, so TypeScript and imports work without more setup.

## A first test

```bash
npm install -D vitest
npx vitest
```

Tests live next to the code they test, in files ending in `.test.ts` or `.test.js`. Here's a function, and three tests for it:

```ts
export function formatPence(pence: number): string {
  return `£${(pence / 100).toFixed(2)}`;
}
```

```ts
import { describe, expect, it } from "vitest";
import { formatPence } from "./price.ts";

describe("formatPence", () => {
  it("shows pounds and pence", () => {
    expect(formatPence(1250)).toBe("£12.50");
  });

  it("keeps two decimal places", () => {
    expect(formatPence(5)).toBe("£0.05");
  });

  it("puts commas in thousands", () => {
    expect(formatPence(123456)).toBe("£1,234.56");
  });
});
```

- `it` is one test. Its name says what should be true, so together with `describe` it reads as a sentence: "formatPence keeps two decimal places".
- `expect(actual).toBe(expected)` is the check. A test passes if nothing in it throws.

The third one fails:

```text
 ❯ price.test.ts (3 tests | 1 failed) 8ms
   ❯ formatPence (3)
     ✓ shows pounds and pence 2ms
     ✓ keeps two decimal places 0ms
     × puts commas in thousands 5ms

AssertionError: expected '£1234.56' to be '£1,234.56' // Object.is equality

Expected: "£1,234.56"
Received: "£1234.56"

 ❯ price.test.ts:14:33
     12|
     13|   it("puts commas in thousands", () => {
     14|     expect(formatPence(123456)).toBe("£1,234.56");
       |                                 ^
```

Read it like a stack trace: which test, what it expected, what it got, and the line. The fix is `Intl.NumberFormat`, as in J21. Leave `npx vitest` running while you make it, and the test turns green when you save.

| Check | Passes when |
|---|---|
| `toBe(x)` | it's the same value, or the very same object |
| `toEqual(x)` | objects and arrays have equal contents |
| `toBeNull()`, `toBeUndefined()` | what they say |
| `toContain(x)`, `toHaveLength(n)` | for arrays and text |
| `toBeCloseTo(0.3)` | decimals are near enough (J4) |
| `toThrow("text")` | the function throws: `expect(() => f()).toThrow("text")` |
| `.not` | turns any of them round |

> [!PITFALL]
> `expect([1, 2]).toBe([1, 2])` fails, because they're two different arrays (J9). Use `toEqual` for contents.

## A good test

Most tests have three steps: **arrange** what you need, **act** once, **assert** the result. Then:

- **One reason to fail.** When "carries on from the highest id" goes red, you know what broke.
- **Test what it does, not how.** Check the list that comes back, not which loop made it. Then you can rewrite the inside freely.
- **Independent.** Each test makes its own data and could run alone.
- **Go for the edges**: empty, one, last, missing, wrong. Bugs live there.
- **See it fail.** A test that has never failed might not be able to. Break the code on purpose for a moment and watch.

For several inputs with the same check, `it.each` runs one test per row and names each one.

## Code that's easy to test

A pure function (J7) needs no preparation: give it values, look at what comes back. That's why the todo app keeps its logic apart from the page.

Other code depends on something outside: the clock, storage, the network. J28's `storage.ts` picked up `localStorage` by itself when it loaded, so a test could never give it a full or a blocked one. The project changes that:

```ts
export function createStore(storage: Storage | null): Store {
```

The app passes the real storage. A test passes a pretend one. Handing a function what it depends on, instead of letting it reach out, is called **dependency injection**. You did it in J19, when `rateLimit` took its clock as an argument.

## Mocks

A **mock** is a stand-in function that records how it was called. `vi.fn()` makes one:

```ts
import { expect, it, vi } from "vitest";

type Fetch = (url: string) => Promise<Response>;

async function plantNames(get: Fetch): Promise<string[]> {
  const response = await get("/plants");
  if (!response.ok) throw new Error(`The server answered ${response.status}`);
  const plants: { name: string }[] = await response.json();
  return plants.map((p) => p.name);
}

it("returns the names", async () => {
  const get = vi.fn<Fetch>().mockResolvedValue(Response.json([{ name: "Basil" }]));
  expect(await plantNames(get)).toEqual(["Basil"]);
  expect(get).toHaveBeenCalledWith("/plants");
});

it("fails clearly when the server does", async () => {
  const get = async () => new Response("oops", { status: 500 });
  await expect(plantNames(get)).rejects.toThrow("500");
});
```

- `mockResolvedValue(x)` makes it return a promise of `x`. There's `mockReturnValue(x)` for ordinary values.
- `Response.json(data)` makes a real `Response`, so the code under test does everything it would with a real reply.
- For a promise that should fail, `await expect(promise).rejects.toThrow(...)`. Forget the `await` and the test can finish before the check does.
- `vi.spyOn(object, "method")` replaces a method on something that already exists.

Mock what's slow, unpredictable or outside your control: networks, clocks, random numbers. Don't mock your own logic. A test full of mocks mostly tests the mocks.

## Fake timers

A test for J15's `debounce` shouldn't really wait. Fake timers let the test move the clock:

```ts
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { debounce } from "./debounce.ts";

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

it("runs once, with the last value, after the typing stops", () => {
  const search = vi.fn();
  const debounced = debounce(search, 300);

  debounced("b");
  debounced("ba");
  vi.advanceTimersByTime(299);
  expect(search).not.toHaveBeenCalled();

  debounced("bas");
  vi.advanceTimersByTime(300);
  expect(search).toHaveBeenCalledOnce();
  expect(search).toHaveBeenCalledWith("bas");
});
```

It checks 300 ms of waiting, to the millisecond, in no time at all. `vi.setSystemTime(date)` fakes today's date too.

## Testing the page

Tests run in Node.js, which has no `document`. **jsdom** is a pretend browser page written in JavaScript. Install it (`npm install -D jsdom`), and ask for it at the top of a test file:

```ts
// @vitest-environment jsdom
```

Now `document`, events and `localStorage` exist. Test as a person would use the page: fill in the field, submit the form, look at what's shown.

jsdom has no layout. It can't tell you that a button is off the screen, that text is unreadable, or that a `Tab` goes to the wrong place. For that you need a real browser: by hand, or with a tool such as Playwright, or Vitest's own browser mode. A sensible mix is many tests of plain logic, some of the page in jsdom, and a few of the most important journeys in a real browser.

## Coverage

**Coverage** lists which lines ran during your tests. Install `@vitest/coverage-v8` and run `npx vitest run --coverage`. This is the project's:

```text
 % Coverage report from v8
------------|---------|----------|---------|---------|--------------------------
File        | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s        
------------|---------|----------|---------|---------|--------------------------
All files   |   82.16 |    73.49 |    82.6 |   85.16 |                          
 dom.ts     |      75 |    66.66 |     100 |      75 | 9                        
 export.ts  |       0 |      100 |       0 |       0 | 3-8                      
 logic.ts   |     100 |      100 |     100 |     100 |                          
 main.ts    |   64.78 |    45.94 |   46.15 |   74.13 | ...3,67-68,72-77,104-105 
 storage.ts |   95.83 |      100 |     100 |   95.23 | 20                       
 types.ts   |       0 |        0 |       0 |       0 |                          
 view.ts    |     100 |    93.33 |     100 |     100 | 70                       
------------|---------|----------|---------|---------|--------------------------
```

Read the last column, not the percentages. Lines that never ran are lines where any bug would go unnoticed. In `main.ts`, 104 and 105 are the Escape key: change `"Escape"` to `"Esc"` and all 31 tests still pass.

Covered doesn't mean checked, though. A test with no `expect` at all covers every line it runs. So use coverage to find what you forgot, not as a score to reach.

## What's worth testing?

- **Yes:** logic with rules in it, money, dates, reading outside data, and anything that has broken before. When you fix a bug, first write the test that shows it.
- **Lightly:** the main things people do on each page.
- **No:** the browser, your libraries, and code with no decisions in it.

## Practice

**1. What's wrong with this test?**

```ts
it("works", async () => {
  const names = plantNames(get);
  expect(names).toBeTruthy();
});
```

:::answer
There's no `await`, so `names` is a promise, which is always truthy, and the test can never fail. The name says nothing either. Write `expect(await plantNames(get)).toEqual(["Basil"])` under a name like "returns the names".
:::

**2. Choose the edges.** `splitBill(total, people)` from J22 divides a bill. List the cases you'd test.

:::answer
An even split; one that doesn't divide exactly, such as 100 between 3; one person; 0 people, which should throw; half a person; a total of 0; and a total that isn't a number.
:::

**3. Cover Escape.** Write the missing test: add a job, start editing it, change the text, press Escape, and check that the job is unchanged and that focus is back on its Edit button. Use the project's `app.test.ts` for the setup.

:::solution
```ts
it("Escape leaves the job as it was", () => {
  add("Sow basil");
  find("[data-action='edit']", HTMLButtonElement).click();
  const input = find("#items form input", HTMLInputElement);
  input.value = "Changed";
  input.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  expect(shown()).toEqual(["Sow basil"]);
  expect(document.activeElement?.getAttribute("aria-label")).toBe("Edit Sow basil");
});
```

`bubbles: true` matters: the app listens on the list, not on the input (J15). With it, changing `"Escape"` to `"Esc"` in the app makes this test fail.
:::

## Project: Test the todo app

> [!PROJECT]
> Copy J28's project to `~/CodingLab/javascript/j29/` and give it a proper set of tests:
> 1. `logic.test.ts`: every function, including the edges of `neighbour`.
> 2. `storage.test.ts`: good data, five kinds of useless data, damaged jobs, and storage that is full or blocked. Change `storage.ts` so the storage is passed in.
> 3. `app.test.ts`: the main things people do, in jsdom.
> 4. `npm test` watches, `npm run check` runs everything once, and `npm run coverage` shows what's missed.
> 5. Break the app in at least five ways, one at a time, and make sure a test notices each.

:::hint
Write a small function that builds a job, `job(id, changes)`, so each test mentions only what matters to it. For the page tests, `import page from "../index.html?raw"` gives you the HTML as text. The app starts as soon as `main.ts` is imported, so call `vi.resetModules()` before importing it again, or you get the one already loaded.
:::

:::solution Project solution
```bash
npm install -D vitest @vitest/coverage-v8 jsdom
npm uninstall @types/node
rm src/*.test.ts
echo coverage >> .gitignore
```

In `tsconfig.json`, `types` goes back to `["vite/client"]`. `package.json`'s scripts:

```json
"test": "vitest",
"coverage": "vitest run --coverage --coverage.include=src/**/*.ts",
"check": "prettier --check . && tsc && vitest run"
```

`src/storage.ts`, from `openStorage` down. The guards and `parseSaved` in the middle haven't changed:

```ts
export interface Store {
  load(): Partial<State>;
  save(state: State): void;
}

// The browser's storage if it works, or null if it's blocked.
export function openStorage(): Storage | null {
  // as before
}

// ... isObject, isFilter, isTodo and parseSaved ...

// The storage is passed in, so tests can pass a pretend one.
export function createStore(storage: Storage | null): Store {
  return {
    load: () => parseSaved(storage?.getItem(KEY) ?? null),
    save({ todos, filter }) {
      try {
        storage?.setItem(KEY, JSON.stringify({ version: VERSION, todos, filter }));
      } catch {
        // full or blocked: the app still works, it just won't remember
      }
    },
  };
}
```

`main.ts` makes one, and uses `store.load()` and `store.save(state)`:

```ts
import { createStore, openStorage } from "./storage.ts";

const store = createStore(openStorage());
```

`src/logic.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import {
  addTodo,
  clearDone,
  counts,
  editTodo,
  neighbour,
  removeTodo,
  toggleTodo,
  visible,
} from "./logic.ts";
import type { Todo } from "./types.ts";

// A fresh list for each test. Say only what matters to the test; the rest is filled in.
const job = (id: number, changes: Partial<Todo> = {}): Todo => ({
  id,
  text: `Job ${id}`,
  done: false,
  ...changes,
});
const ids = (todos: Todo[]): number[] => todos.map((t) => t.id);

describe("addTodo", () => {
  it("adds a job to the end, not done", () => {
    expect(addTodo([job(1)], "Sow basil")).toEqual([
      job(1),
      { id: 2, text: "Sow basil", done: false },
    ]);
  });

  it("starts at id 1", () => {
    expect(ids(addTodo([], "x"))).toEqual([1]);
  });

  it("carries on from the highest id, wherever it is", () => {
    expect(ids(addTodo([job(7), job(3)], "x"))).toEqual([7, 3, 8]);
  });

  it("leaves the old list alone", () => {
    const before = [job(1)];
    addTodo(before, "x");
    expect(before).toEqual([job(1)]);
  });
});

describe("changing one job", () => {
  const list = [job(1), job(2, { done: true }), job(3)];

  it("toggles only that job, both ways", () => {
    expect(toggleTodo(list, 1).map((t) => t.done)).toEqual([true, true, false]);
    expect(toggleTodo(list, 2).map((t) => t.done)).toEqual([false, false, false]);
  });

  it("edits the text and keeps the rest", () => {
    expect(editTodo(list, 2, "New")[1]).toEqual({ id: 2, text: "New", done: true });
  });

  it("removes one job, or none if the id isn't there", () => {
    expect(ids(removeTodo(list, 2))).toEqual([1, 3]);
    expect(ids(removeTodo(list, 99))).toEqual([1, 2, 3]);
  });

  it("clears the done jobs", () => {
    expect(ids(clearDone(list))).toEqual([1, 3]);
  });
});

describe("visible and counts", () => {
  const list = [job(1), job(2, { done: true }), job(3)];

  it.each([
    ["all", [1, 2, 3]],
    ["active", [1, 3]],
    ["done", [2]],
  ] as const)("%s shows %j", (filter, expected) => {
    expect(ids(visible(list, filter))).toEqual(expected);
  });

  it("counts what's left and what's done", () => {
    expect(counts(list)).toEqual({ left: 2, done: 1 });
    expect(counts([])).toEqual({ left: 0, done: 0 });
  });
});

describe("neighbour: where focus goes when a job leaves the list", () => {
  const list = [job(1), job(2, { done: true }), job(3)];

  it("is the next job, or the one before when it's last", () => {
    expect(neighbour(list, "all", 1)).toBe(2);
    expect(neighbour(list, "all", 3)).toBe(2);
  });

  it("skips jobs that the filter hides", () => {
    expect(neighbour(list, "active", 1)).toBe(3);
  });

  it("is null when nothing else is shown", () => {
    expect(neighbour(list, "done", 2)).toBeNull();
  });
});
```

`src/storage.test.ts`:

```ts
import { describe, expect, it, vi } from "vitest";
import { createStore, parseSaved } from "./storage.ts";
import type { State } from "./types.ts";

const good = { id: 1, text: "Sow basil", done: false };
const saved = (changes: object): string =>
  JSON.stringify({ version: 1, todos: [good], filter: "all", ...changes });

// Enough of a Storage for these tests, kept in a Map.
function fakeStorage(): Storage {
  const items = new Map<string, string>();
  return {
    getItem: (key) => items.get(key) ?? null,
    setItem: (key, value) => void items.set(key, value),
    removeItem: (key) => void items.delete(key),
    clear: () => items.clear(),
    key: (index) => [...items.keys()][index] ?? null,
    get length() {
      return items.size;
    },
  };
}

describe("parseSaved", () => {
  it("reads good data", () => {
    expect(parseSaved(saved({ filter: "done" }))).toEqual({ todos: [good], filter: "done" });
  });

  it.each([
    ["nothing saved", null],
    ["text that isn't JSON", "{oops"],
    ["JSON that isn't an object", "7"],
    ["another version", saved({ version: 2 })],
    ["todos that aren't a list", saved({ todos: "none" })],
  ])("gives nothing for %s", (_name, text) => {
    expect(parseSaved(text)).toEqual({});
  });

  it("drops damaged jobs and keeps the good ones", () => {
    const damaged = [null, 7, { ...good, id: "1" }, { ...good, text: 5 }, { id: 2, text: "x" }];
    expect(parseSaved(saved({ todos: [...damaged, good] })).todos).toEqual([good]);
  });

  it("uses all when the filter makes no sense", () => {
    expect(parseSaved(saved({ filter: "sideways" })).filter).toBe("all");
  });
});

describe("createStore", () => {
  const state: State = { todos: [good], filter: "active", editing: 1 };

  it("loads what it saved, except what's being edited", () => {
    const store = createStore(fakeStorage());
    store.save(state);
    expect(store.load()).toEqual({ todos: [good], filter: "active" });
  });

  it("carries on when storage is full", () => {
    const storage = fakeStorage();
    const setItem = vi.spyOn(storage, "setItem").mockImplementation(() => {
      throw new DOMException("full", "QuotaExceededError");
    });
    expect(() => createStore(storage).save(state)).not.toThrow();
    expect(setItem).toHaveBeenCalledOnce();
  });

  it("carries on when storage is blocked", () => {
    const store = createStore(null);
    store.save(state);
    expect(store.load()).toEqual({});
  });
});
```

`src/app.test.ts`:

```ts
// @vitest-environment jsdom
import { beforeEach, expect, it, vi } from "vitest";
import page from "../index.html?raw";
import { find } from "./dom.ts";

const shown = (): (string | null)[] =>
  [...document.querySelectorAll("#items .text")].map((label) => label.textContent);

function add(text: string): void {
  find("#new-text", HTMLInputElement).value = text;
  find("#add", HTMLFormElement).requestSubmit();
}

// Every test starts with an empty page, empty storage, and a newly loaded app.
beforeEach(async () => {
  localStorage.clear();
  document.body.innerHTML = new DOMParser().parseFromString(page, "text/html").body.innerHTML;
  vi.resetModules();
  await import("./main.ts");
});

it("adds jobs and counts them", () => {
  add("Sow basil");
  add("   ");
  add("Buy twine");
  expect(shown()).toEqual(["Sow basil", "Buy twine"]);
  expect(find("#count", HTMLElement).textContent).toBe("2 to do, 0 done");
});

it("shows text as text, never as HTML", () => {
  add("<img src=x>");
  expect(shown()).toEqual(["<img src=x>"]);
  expect(document.querySelector("img")).toBeNull();
});

it("moves focus to the next job when one is deleted", () => {
  add("Sow basil");
  add("Buy twine");
  find("[data-id='1'] [data-action='delete']", HTMLButtonElement).click();
  expect(shown()).toEqual(["Buy twine"]);
  expect(document.activeElement?.id).toBe("todo-2");
});

it("edits the right job when it isn't the first", () => {
  add("Sow basil");
  add("Buy twine");
  find("[data-id='2'] [data-action='edit']", HTMLButtonElement).click();
  find("#items form input", HTMLInputElement).value = "Buy string";
  find("#items form", HTMLFormElement).requestSubmit();
  expect(shown()).toEqual(["Sow basil", "Buy string"]);
});

it("remembers jobs after the page is loaded again", async () => {
  add("Sow basil");
  vi.resetModules();
  await import("./main.ts");
  expect(shown()).toEqual(["Sow basil"]);
});
```

```text
 ✓ src/logic.test.ts (15 tests) 8ms
 ✓ src/storage.test.ts (11 tests) 8ms
 ✓ src/app.test.ts (5 tests) 163ms

 Test Files  3 passed (3)
      Tests  31 passed (31)
```

Breaking the app on purpose:

| Change | Tests that failed |
|---|---|
| `neighbour` never looks at the job before | 1 |
| New ids don't add 1 | 5 |
| Saved data of any version is accepted | 1 |
| Ids in saved data aren't checked | 1 |
| Saving an edit reads the first input in the list, not the form's | 1 |
| Focus isn't moved after a redraw | 1 |
| Empty jobs can be added | 1 |
| Escape is misspelt | **0**, which is practice 3 |

**Sometimes the test is wrong.** "Edits the right job" failed at first, though the app was fine. The test looked for `[data-part='edit']`, which also matches the *Edit button* of the first job, and typed into that. It had used `querySelector<HTMLInputElement>`, J28's unchecked claim, so TypeScript believed it. With `find`, which checks, the same mistake says `Expected a HTMLInputElement at "[data-part='edit']"`.
:::

> [!CHALLENGE]
> Write the test first. Pick J18's challenge, Undo for deletes, and write a failing test for it before any code: delete a job, press Undo, and the job is back in its old place. Then write just enough to make it pass, tidy up, and repeat for the ten-second limit with fake timers. This way of working is called **test-driven development**.

## Quick reference

| You want | Write |
|---|---|
| A test | `it("does something", () => { expect(f(1)).toBe(2); })` |
| A group | `describe("f", () => { ... })` |
| Many inputs | `it.each([[1, 2], [2, 4]])("doubles %i to %i", (n, expected) => ...)` |
| Before each test | `beforeEach(() => { ... })` |
| Something that throws | `expect(() => f()).toThrow("text")` |
| A promise | `expect(await f()).toBe(x)`, `await expect(f()).rejects.toThrow()` |
| A mock | `const f = vi.fn(); expect(f).toHaveBeenCalledWith("x")` |
| Move the clock | `vi.useFakeTimers(); vi.advanceTimersByTime(300)` |
| A page | `// @vitest-environment jsdom` at the top of the file |
| Watch / run once | `npx vitest` / `npx vitest run` |
| Only one test | `it.only(...)`; don't commit it |

## Self-check

**1.** When do you use `toEqual` instead of `toBe`?

:::answer
For the contents of objects and arrays. `toBe` asks whether it's the very same object.
:::

**2.** Why pass storage into a function instead of using `localStorage` inside it?

:::answer
A test can then pass a pretend one that's empty, full or broken, without touching the real thing.
:::

**3.** What are fake timers for?

:::answer
Testing code that waits, without waiting. The test moves the clock itself, so it's fast and exact.
:::

**4.** All your lines are covered. Is your code correct?

:::answer
Not necessarily. Coverage says the lines ran, not that anyone checked the results.
:::

**5.** Why break your code on purpose?

:::answer
To see that a test notices. A test that can't fail protects nothing.
:::

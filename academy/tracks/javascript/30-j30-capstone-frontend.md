---
title: "J30: Capstone: a front end for your API"
group: "Part 5: Real-world JavaScript"
summary: A complete TypeScript + Vite front end for the Expense Tracker API from the ASP.NET Core track.
decks: [web-dev]
---
## What you'll build

An app for tracking what you spend, on a real API with a real database:

- **Sign in** or create an account
- A **dashboard** for any month: the total, the change from the month before, spending by category, and a chart of the year
- The month's **expenses**, with adding, editing and deleting
- Clear messages when something is wrong: a mistake in the form, no connection, or a sign-in that has run out
- **30 tests**, and a build that ships in the same container as the API

There's no framework. It's under a thousand lines of TypeScript in small modules, using what you've learned since J0.

It brings together two other projects: the **API** from the ASP.NET Core track (A21) and the **pages and styles** from the HTML & CSS track (H21). You need both to run it. If you haven't done them, the design below still makes sense by itself, and each of those lessons has its full code in its project solution.

## Plan it first

### Screens

Each screen has an address, so the Back button, bookmarks and links work. The part after `#` never goes to the server, so one HTML page can serve them all:

| Address | Screen | Asks the API for |
|---|---|---|
| `#/` or `#/?month=2026-11` | Dashboard | expenses, categories report, months report |
| `#/expenses?month=2026-11` | The month's expenses | expenses |
| `#/add` | Add an expense | category names |
| `#/edit/24` | Edit or delete one | the expense, category names |
| any, when signed out | Sign in | |

### State

J18's app kept its data in one `state` object. Here the data belongs to the **server**: the same person might be adding expenses on their phone. So each screen asks for what it shows, and throws it away when you leave. That's a little slower than keeping a copy, and never out of date.

What's left to remember is small: the address says which screen and month, a cookie says who's signed in, and the form holds what's being typed.

### Modules

```text
expense-web/
├── index.html           the header, the navigation and an empty <main>
├── vite.config.ts
├── public/icon.svg
└── src/
    ├── types.ts         what the API sends, and guards that check it
    ├── api.ts           every request
    ├── logic.ts         addresses, dates, money, checking the form
    ├── dom.ts           find and h, for finding and making elements
    ├── region.ts        loading, ready, empty or error
    ├── charts.ts        the two charts
    ├── expense-table.ts
    ├── main.ts          which screen to show
    ├── screens/         dashboard, month, expenses, form, sign-in
    ├── css/, kit/       from H21
    └── *.test.ts
```

Only `api.ts` uses `fetch`. `logic.ts` touches neither the page nor the network, so it's the easiest to test (J29).

## One origin, two servers

While you work, Vite serves the page on port 5173 and the API runs on 5190. Those are different **origins**, so the browser would block the requests (J24). Vite can pass them on instead:

```ts
import { defineConfig } from "vite";

export default defineConfig({
  server: {
    // In development, Vite passes API requests on, so the page and the API share one origin.
    proxy: { "/api": "http://localhost:5190" },
  },
  build: {
    assetsInlineLimit: 0, // no data: URLs, which the API's security policy forbids
  },
});
```

The page asks for `/api/expenses` from its own address, and Vite fetches it from the API. The browser sees one origin: no CORS settings, and the sign-in cookie just works. It's the same in production, where the API serves the page itself.

## A typed API client

TypeScript can't check what arrives over the network. So `types.ts` has an interface for each reply, and a guard that proves it (J28):

```ts
// What the API sends and accepts (A21's Contracts.cs), and guards that prove it.
export interface ExpenseInput {
  date: string; // "2026-12-20"
  amount: number;
  category: string;
  description: string;
}

export interface Expense extends ExpenseInput {
  id: number;
}

export interface CategoryReport {
  month: string; // "2026-12"
  total: number;
  categories: { category: string; total: number; count: number }[];
}

export interface MonthTotal {
  month: string;
  total: number;
  count: number;
}

export type Guard<T> = (value: unknown) => value is T;

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

export const isText = (value: unknown): value is string => typeof value === "string";

export const listOf =
  <T>(guard: Guard<T>): Guard<T[]> =>
  (value): value is T[] =>
    Array.isArray(value) && value.every(guard);

export const isExpense = (value: unknown): value is Expense =>
  isObject(value) &&
  typeof value.id === "number" &&
  typeof value.date === "string" &&
  typeof value.amount === "number" &&
  typeof value.category === "string" &&
  typeof value.description === "string";

export const isMonthTotal = (value: unknown): value is MonthTotal =>
  isObject(value) &&
  typeof value.month === "string" &&
  typeof value.total === "number" &&
  typeof value.count === "number";

export const isCategoryReport = (value: unknown): value is CategoryReport =>
  isObject(value) &&
  typeof value.month === "string" &&
  typeof value.total === "number" &&
  Array.isArray(value.categories) &&
  value.categories.every(
    (row) =>
      isObject(row) &&
      typeof row.category === "string" &&
      typeof row.total === "number" &&
      typeof row.count === "number",
  );

export const isAccount = (value: unknown): value is { email: string } =>
  isObject(value) && typeof value.email === "string";

// The errors part of a ProblemDetails reply: { "Amount": ["Amount must be..."] }
export function problemFields(value: unknown): Map<string, string> {
  const fields = new Map<string, string>();
  if (!isObject(value) || !isObject(value.errors)) return fields;
  for (const [name, messages] of Object.entries(value.errors)) {
    if (Array.isArray(messages)) fields.set(name.toLowerCase(), messages.filter(isText).join(" "));
  }
  return fields;
}
```

`listOf` takes a guard and makes a new one, for a list of those things.

`api.ts` turns everything that can go wrong into two kinds of error. The rest of the app never sees a status code:

```ts
// The only module that talks to the server. Everything it returns has been checked.
import {
  isAccount,
  isCategoryReport,
  isExpense,
  isMonthTotal,
  isText,
  listOf,
  problemFields,
} from "./types.ts";
import type { CategoryReport, Expense, ExpenseInput, Guard, MonthTotal } from "./types.ts";

// A failure with a message for the person. `fields` has one message per form field, if any.
export class ApiError extends Error {
  readonly fields: Map<string, string>;
  constructor(message: string, fields = new Map<string, string>(), options?: ErrorOptions) {
    super(message, options);
    this.name = "ApiError";
    this.fields = fields;
  }
}

export class SignedOutError extends Error {
  override name = "SignedOutError";
}

interface Options {
  method?: "POST" | "PUT" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
}

async function send(path: string, { method, body, signal }: Options = {}): Promise<unknown> {
  const init: RequestInit = { method: method ?? "GET" };
  init.signal = AbortSignal.any([AbortSignal.timeout(10_000), ...(signal ? [signal] : [])]);
  if (body !== undefined) {
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(body);
  }

  let response: Response;
  let text: string;
  try {
    response = await fetch(`/api${path}`, init);
    text = await response.text(); // some replies have no body, so not json()
  } catch (error) {
    if (signal?.aborted) throw error; // we moved on: not a failure
    throw new ApiError("Couldn't reach the server. Check your connection.", undefined, {
      cause: error,
    });
  }

  let data: unknown = null;
  try {
    if (text) data = JSON.parse(text);
  } catch {
    // an error page in HTML, for example: the status says enough
  }
  if (response.status === 401) throw new SignedOutError();
  if (response.status === 404) throw new ApiError("That expense doesn't exist. Was it deleted?");
  if (!response.ok) {
    const fields = problemFields(data);
    const message = fields.size > 0 ? "Check the form." : "The server had a problem. Try again.";
    throw new ApiError(message, fields);
  }
  return data;
}

async function get<T>(path: string, guard: Guard<T>, signal?: AbortSignal): Promise<T> {
  const data = await send(path, signal ? { signal } : {});
  if (!guard(data)) throw new ApiError("The server sent something this page doesn't understand.");
  return data;
}

export const api = {
  account: () => get("/account/manage/info", isAccount),
  register: (email: string, password: string) =>
    send("/account/register", { method: "POST", body: { email, password } }),
  signIn: (email: string, password: string) =>
    send("/account/login?useCookies=true", { method: "POST", body: { email, password } }),
  signOut: () => send("/account/logout", { method: "POST" }),

  categories: (signal: AbortSignal): Promise<string[]> =>
    get("/categories", listOf(isText), signal),
  expenses: (month: string, signal: AbortSignal): Promise<Expense[]> =>
    get(`/expenses?month=${month}`, listOf(isExpense), signal),
  expense: (id: number, signal: AbortSignal): Promise<Expense> =>
    get(`/expenses/${id}`, isExpense, signal),
  byCategory: (month: string, signal: AbortSignal): Promise<CategoryReport> =>
    get(`/reports/categories?month=${month}`, isCategoryReport, signal),
  byMonth: (year: string, signal: AbortSignal): Promise<MonthTotal[]> =>
    get(`/reports/months?year=${year}`, listOf(isMonthTotal), signal),

  add: (input: ExpenseInput) => send("/expenses", { method: "POST", body: input }),
  update: (id: number, input: ExpenseInput) =>
    send(`/expenses/${id}`, { method: "PUT", body: input }),
  remove: (id: number) => send(`/expenses/${id}`, { method: "DELETE" }),
};
```

- **`ApiError`** has a message you can show to a person, and any messages for form fields. **`SignedOutError`** means "ask them to sign in".
- **Cancelled isn't failed.** When you leave a screen, its requests are stopped. That error is passed on as it is, and nobody is told about it.
- **`AbortSignal.any`** joins two reasons to stop: leaving the screen, and ten seconds going by.
- **`cause`** keeps the original error for you to find in the console (J22).
- `response.json()` fails on an empty reply, and this API sends some. Reading text first copes with those, and with an HTML error page from a proxy.

> [!WARNING]
> The sign-in cookie is `HttpOnly`: JavaScript can't read it, and the browser sends it for you. Don't keep sign-in tokens in `localStorage`, where any script on the page can take them.

## Showing data: four states

Every part that loads is in one of four states, as in H21: loading, ready, empty, or error. If each screen handled that itself, one of them would forget the error. So it's written once:

```ts
// A part of the page that loads data: one state at a time (H21's data-region).
import { ApiError } from "./api.ts";
import { errorAlert, h } from "./dom.ts";

export type Content = { kind: "ready"; nodes: Node[] } | { kind: "empty"; nodes: Node[] };

export function region(
  label: string,
  load: (signal: AbortSignal) => Promise<Content>,
  signal: AbortSignal,
): HTMLElement {
  const element = h("div", { class: "data-region", tabindex: "-1" });

  const show = (state: string, ...nodes: Node[]): void => {
    element.dataset.state = state;
    element.replaceChildren(h("div", { "data-show": state }, ...nodes));
  };

  async function run(): Promise<void> {
    const spinner = h("span", { class: "loading__spinner", "aria-hidden": "true" });
    show("loading", h("p", { class: "loading", role: "status" }, spinner, ` Loading ${label}...`));
    try {
      const { kind, nodes } = await load(signal);
      if (!signal.aborted) show(kind, ...nodes);
    } catch (error) {
      if (signal.aborted) return;
      const known = error instanceof ApiError;
      const again = h("button", { class: "button button--secondary", type: "button" }, "Try again");
      again.addEventListener("click", () => {
        void run();
        element.focus(); // the button has gone, so give the keyboard somewhere to be
      });
      show("error", errorAlert(known ? error.message : "Something went wrong."), again);
      if (!known) throw error; // signed out, or a bug: main.ts decides
    }
  }

  void run();
  return element;
}
```

A screen gives it a function that loads the data and says whether it's `ready` or `empty`. `region` does the rest, including *Try again*.

**Old answers.** Click quickly from December to November to October, and three sets of requests are on their way. If December's answer comes last, it mustn't appear under October's heading. `main.ts` makes an `AbortController` for each screen and aborts the last one's, and `region` checks `signal.aborted` after waiting.

## Forms

The server checks everything, because anyone can send it anything. The page checks the obvious things too, because an instant answer is kinder. That's `checkForm`, in `logic.ts`:

```ts
// Rules and calculations: no DOM, no network.
import type { Expense, ExpenseInput, MonthTotal } from "./types.ts";

// ----- routes: the part of the address after # -----
export type Route =
  | { screen: "dashboard"; month: string }
  | { screen: "expenses"; month: string }
  | { screen: "add" }
  | { screen: "edit"; id: number }
  | { screen: "missing" };

export function parseRoute(hash: string, thisMonth: string): Route {
  const [path = "", query = ""] = hash.replace(/^#/, "").split("?");
  const asked = new URLSearchParams(query).get("month") ?? "";
  const month = /^20\d{2}-(0[1-9]|1[0-2])$/.test(asked) ? asked : thisMonth;
  const edit = /^\/edit\/(\d{1,9})$/.exec(path);
  if (edit) return { screen: "edit", id: Number(edit[1]) };
  if (path === "" || path === "/") return { screen: "dashboard", month };
  if (path === "/expenses") return { screen: "expenses", month };
  if (path === "/add") return { screen: "add" };
  return { screen: "missing" };
}

// ----- dates, as text: "2026-12-20" and "2026-12" -----
const two = (n: number): string => String(n).padStart(2, "0");

// The date where the person is, which isn't always the date in UTC.
export const localDate = (now: Date): string =>
  `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;

export function addMonths(month: string, count: number): string {
  const date = new Date(`${month}-01T00:00:00Z`);
  date.setUTCMonth(date.getUTCMonth() + count);
  return date.toISOString().slice(0, 7);
}

const format = (options: Intl.DateTimeFormatOptions): ((date: string) => string) => {
  const formatter = new Intl.DateTimeFormat("en-GB", { ...options, timeZone: "UTC" });
  return (date) => formatter.format(new Date(date)); // "2026-12" alone means the first of the month
};
export const monthName = format({ month: "long", year: "numeric" });
export const monthInitial = format({ month: "narrow" });
export const shortDate = format({ weekday: "short", day: "numeric", month: "short" });

// ----- money -----
const pounds = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });
export const money = (amount: number): string => pounds.format(amount);
export const signedMoney = (amount: number): string => (amount > 0 ? "+" : "") + money(amount);

// Adding decimals drifts (0.1 + 0.2), so add whole pence.
export const total = (expenses: Expense[]): number =>
  expenses.reduce((pence, e) => pence + Math.round(e.amount * 100), 0) / 100;

// "1,234.50" or "£12" to a number, or null if it isn't an amount.
export function parseAmount(text: string): number | null {
  const match = /^£?(\d+|\d{1,3}(?:,\d{3})+)(\.\d{1,2})?$/.exec(text.trim());
  return match ? Number(`${match[1]?.replaceAll(",", "")}${match[2] ?? ""}`) : null;
}

export const monthTotal = (months: MonthTotal[], month: string): number =>
  months.find((m) => m.month === month)?.total ?? 0;

// ----- the form -----
export type Checked =
  { ok: true; input: ExpenseInput } | { ok: false; fields: Map<string, string> };

// Catches the obvious mistakes at once. The server checks everything again.
export function checkForm(form: Record<string, string>): Checked {
  const { date = "", category = "" } = form;
  const amount = parseAmount(form.amount ?? "");
  const description = (form.description ?? "").trim();
  const fields = new Map<string, string>();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) fields.set("date", "Enter a date.");
  if (amount === null) fields.set("amount", "Enter an amount in pounds, like 12.50.");
  else if (amount === 0) fields.set("amount", "The amount must be more than 0.");
  if (category === "") fields.set("category", "Choose a category.");
  if (description === "") fields.set("description", "Say what it was for.");
  if (fields.size > 0 || amount === null) return { ok: false, fields };
  return { ok: true, input: { date, amount, category, description } };
}
```

`checkForm` returns *either* an expense that's ready to send *or* messages by field. You can't get at `input` without looking at `ok` first, so TypeScript won't let you send a bad one.

The page doesn't repeat every rule. "Not in the future" is only on the server. The API answers with messages by field, so both kinds go to the same `showErrors`:

```text
Check the form.
  Amount must be more than 0 and at most 1,000,000.
  Date can't be in the future.
```

They appear in a summary at the top, which gets focus and links to each field, and beside the fields themselves, joined by `aria-describedby` (J16, H21).

The button is disabled while saving, so a double click doesn't add two expenses.

## An optimistic delete

After you confirm a delete, waiting for the server feels slow, and it nearly always says yes. An **optimistic update** shows the result at once, and puts things back if the server refuses.

```ts
import { ApiError, api } from "../api.ts";
import { errorAlert, h } from "../dom.ts";
import { expenseTable } from "../expense-table.ts";
import { money, monthName, total } from "../logic.ts";
import { region } from "../region.ts";
import type { Content } from "../region.ts";
import type { Expense } from "../types.ts";
import { emptyMonth, monthNav } from "./month.ts";

// A delete the person has confirmed, but the server hasn't yet.
export interface PendingDelete {
  expense: Expense;
  done: Promise<unknown>;
}

export function expenses(month: string, signal: AbortSignal, pending?: PendingDelete): Node[] {
  const message = h("div", { role: "status" });

  const view = (list: Expense[]): Content =>
    list.length === 0
      ? { kind: "empty", nodes: [emptyMonth(month)] }
      : {
          kind: "ready",
          nodes: [
            expenseTable(`Expenses in ${monthName(month)}, newest first`, list),
            h("p", { class: "u-text-end" }, h("strong", {}, `Total: ${money(total(list))}`)),
          ],
        };

  const load = async (): Promise<Content> => {
    const list = await api.expenses(month, signal);
    // The server may answer before it has finished deleting, so leave the row out ourselves.
    return view(list.filter((e) => e.id !== pending?.expense.id));
  };

  const page = h("div", {}, region("your expenses", load, signal));

  if (pending) {
    const { expense, done } = pending;
    message.textContent = `Deleted ${expense.description}, ${money(expense.amount)}.`;
    done.catch((error: unknown) => {
      if (signal.aborted) return;
      const reason = error instanceof ApiError ? error.message : "Something went wrong.";
      message.replaceChildren(errorAlert(`${expense.description} wasn't deleted. ${reason}`));
      pending = undefined; // so the reload shows it again
      page.replaceChildren(region("your expenses", load, signal));
      if (!(error instanceof ApiError)) throw error;
    });
  }

  return [
    h(
      "div",
      { class: "app__page-head" },
      h("h1", {}, `Expenses: ${monthName(month)}`),
      monthNav("#/expenses", month),
    ),
    message,
    page,
  ];
}
```

1. The edit screen hands over a `PendingDelete`: the expense, and the promise for the request.
2. The list leaves that row out, whatever the server has got to, and says "Deleted Train, £74.60."
3. If the promise fails, it says why, forgets the pending delete, and loads the list again. The row is back.

Adding and editing *aren't* optimistic. The server often has something to say about those, and you'd have to bring back a form that had gone.

> [!TIP]
> Be optimistic when the server nearly always agrees, undoing is easy, and being wrong for a second does no harm. A "Payment sent" message should wait until it's true.

## Charts

The category chart is H21's: a list with bars in CSS, so the text is real text. For the year, `charts.ts` draws **SVG**: shapes described by elements, which stay sharp at any size and take their colours from CSS.

```ts
import { h } from "./dom.ts";
import { addMonths, money, monthName, monthInitial, monthTotal } from "./logic.ts";
import type { CategoryReport, MonthTotal } from "./types.ts";

// H21's bars: a list, with widths from a custom property.
export function categoryChart({ total, categories }: CategoryReport): HTMLElement {
  return h(
    "ul",
    { class: "chart" },
    ...categories.map((row) => {
      const share = total > 0 ? (row.total / total) * 100 : 0;
      const bar = h("span", { class: "chart__bar", "aria-hidden": "true" });
      bar.style.setProperty("--share", `${share.toFixed(1)}%`);
      const amount = `${money(row.total)} (${Math.round(share)}%)`;
      return h(
        "li",
        { class: "chart__row" },
        h("span", {}, row.category),
        bar,
        h("span", { class: "chart__amount" }, amount),
      );
    }),
  );
}

// SVG elements need their namespace, so they can't be made with h().
function svg(tag: string, attributes: Record<string, string | number>, text = ""): SVGElement {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, String(value));
  element.textContent = text;
  return element;
}

const SLOT = 30; // each month's share of the width
const WIDTH = SLOT * 12;
const HEIGHT = 160;
const TOP = 24; // the height of the tallest bar, with its amount above
const BASE = 136; // where the bars stand, with the months below

// One bar for each of the year's months, with the chosen month picked out.
export function monthChart(months: MonthTotal[], chosen: string): SVGElement {
  const year = chosen.slice(0, 4);
  const highest = Math.max(0, ...months.map((m) => m.total));

  const spoken = months.map((m) => `${monthName(m.month)} ${money(m.total)}`).join(", ");
  const chart = svg("svg", {
    viewBox: `0 0 ${WIDTH} ${HEIGHT}`,
    class: "months",
    role: "img",
    "aria-label": `Spending in ${year}: ${spoken || "nothing yet"}`,
  });
  chart.append(
    svg("line", { x1: 0, x2: WIDTH, y1: TOP, y2: TOP, class: "months__line" }),
    svg("text", { x: 0, y: TOP - 6, class: "months__scale" }, money(highest)),
    svg("line", { x1: 0, x2: WIDTH, y1: BASE, y2: BASE, class: "months__line" }),
  );
  for (let i = 0; i < 12; i++) {
    const month = addMonths(`${year}-01`, i);
    const height = highest > 0 ? (monthTotal(months, month) / highest) * (BASE - TOP) : 0;
    chart.append(
      svg("rect", {
        x: i * SLOT + 5,
        y: BASE - height,
        width: SLOT - 10,
        height,
        class: month === chosen ? "months__bar months__bar--chosen" : "months__bar",
      }),
      svg(
        "text",
        { x: (i + 0.5) * SLOT, y: BASE + 18, class: "months__label" },
        monthInitial(month),
      ),
    );
  }
  return chart;
}
```

- **`viewBox`** sets the drawing's own coordinates: 360 across, 160 down. The browser scales it to fit.
- SVG's **y goes down**. A bar that stands on the line at 136 and is 50 tall starts at `136 - 50`.
- `createElement("rect")` would make an unknown *HTML* element that draws nothing. SVG needs `createElementNS`.
- `role="img"` and an `aria-label` with the amounts make it one picture with a description.

`<canvas>` is the other way to draw: you paint pixels with code. It's faster for thousands of moving things, such as games, but there are no elements to style, click or read out. For a few bars, use SVG. For many kinds of chart, use a library.

## Which screen?

`main.ts` reads the address, builds the screen and swaps it in:

```ts
// Decides which screen to show, and what to do when someone isn't signed in.
import { ApiError, SignedOutError, api } from "./api.ts";
import { errorAlert, find, h } from "./dom.ts";
import { localDate, parseRoute } from "./logic.ts";
import { dashboard } from "./screens/dashboard.ts";
import { expenses } from "./screens/expenses.ts";
import type { PendingDelete } from "./screens/expenses.ts";
import { addScreen, editScreen } from "./screens/form.ts";
import { signInScreen } from "./screens/sign-in.ts";
import type { Expense } from "./types.ts";

const main = find("#main", HTMLElement);
const nav = find("#nav", HTMLElement);
const signOut = find("#sign-out", HTMLButtonElement);
const email = find("#email", HTMLElement);

let controller = new AbortController(); // stops the last screen's requests
let pending: PendingDelete | undefined; // handed from the edit screen to the list
let firstScreen = true;

const showMonth = (date: string): void => {
  location.hash = `#/expenses?month=${date.slice(0, 7)}`;
};

function deleteExpense(expense: Expense): void {
  pending = { expense, done: api.remove(expense.id) };
  showMonth(expense.date);
}

async function build(signal: AbortSignal): Promise<Node[]> {
  const today = localDate(new Date());
  const route = parseRoute(location.hash, today.slice(0, 7));
  for (const link of nav.querySelectorAll<HTMLElement>("a")) {
    if (link.dataset.screen === route.screen) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  switch (route.screen) {
    case "dashboard":
      return dashboard(route.month, signal);
    case "expenses": {
      const deleted = pending;
      pending = undefined;
      return expenses(route.month, signal, deleted);
    }
    case "add":
      return addScreen(today, signal, (input) => showMonth(input.date));
    case "edit":
      return editScreen(route.id, signal, (input) => showMonth(input.date), deleteExpense);
    case "missing":
      return [h("h1", {}, "Page not found"), h("p", {}, h("a", { href: "#/" }, "Dashboard"))];
  }
}

function show(nodes: Node[]): void {
  main.replaceChildren(...nodes);
  const heading = find("h1", HTMLElement, main);
  document.title = `${heading.textContent}: Expense Tracker`;
  heading.tabIndex = -1;
  if (!firstScreen) heading.focus(); // tells screen readers, and starts Tab from here
  firstScreen = false;
}

async function navigate(): Promise<void> {
  controller.abort();
  controller = new AbortController();
  const { signal } = controller;
  try {
    const nodes = await build(signal);
    if (!signal.aborted) show(nodes);
  } catch (error) {
    if (signal.aborted) return;
    if (!(error instanceof ApiError)) throw error;
    show([h("h1", {}, "Something went wrong"), errorAlert(error.message)]);
  }
}

function setSignedIn(address: string | null): void {
  nav.hidden = address === null;
  signOut.hidden = address === null;
  email.textContent = address ?? "";
}

function askToSignIn(): void {
  controller.abort();
  setSignedIn(null);
  show(signInScreen(() => void start()));
}

async function start(): Promise<void> {
  try {
    const account = await api.account();
    setSignedIn(account.email);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return show([h("h1", {}, "Expense Tracker"), errorAlert(error.message)]);
  }
  await navigate();
}

// Any request, from any screen, can find that the person is no longer signed in.
window.addEventListener("unhandledrejection", (event) => {
  if (!(event.reason instanceof SignedOutError)) return;
  event.preventDefault();
  askToSignIn();
});
signOut.addEventListener("click", async () => {
  try {
    await api.signOut();
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return show([h("h1", {}, "You're still signed in"), errorAlert(error.message)]);
  }
  askToSignIn();
});
window.addEventListener("hashchange", () => void navigate());
void start();
```

- **The title and focus move.** Loading a new page does that for you, but here only part of the page changes. Focusing the heading tells a screen reader that something happened, and puts Tab in the right place.
- **Signed out, from anywhere.** Nothing catches `SignedOutError`, so it ends up in `unhandledrejection` (J23), where one handler shows the sign-in form. The address hasn't changed, so signing in takes you back to where you were.
- **Bugs aren't hidden.** An error that isn't an `ApiError` is thrown again, so it reaches the console.

## Build and deploy

The API already serves files from `wwwroot`. Put the built front end there, and there's one thing to deploy, with one address and one version.

Docker can do both builds. This replaces A21's `ExpenseApi/Dockerfile`:

```dockerfile
# ExpenseApi/Dockerfile: build the front end, build the API, and put both in one small image.
FROM node:24 AS web
WORKDIR /web
COPY expense-web/package.json expense-web/package-lock.json ./
RUN npm ci
COPY expense-web .
RUN npm run build

FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY ExpenseApi/ExpenseApi.csproj .
RUN dotnet restore
COPY ExpenseApi .
COPY --from=web /web/dist wwwroot
RUN dotnet publish --no-restore -c Release -o /app

# "Chiseled": Ubuntu with only what .NET needs. No shell, no package manager, runs as a non-root user.
FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled
WORKDIR /app
COPY --from=build /app .
EXPOSE 8080
ENTRYPOINT ["dotnet", "ExpenseApi.dll"]
```

Three stages: Node builds the page, the .NET SDK builds the API, and only the results go in the final image. It has no Node, no `node_modules` and no source code.

Move `expense-web` into the `expenses` folder, delete the old files in `ExpenseApi/wwwroot`, and make the whole folder the build context in `compose.yaml`, because the build now needs both projects:

```yaml
  migrate:
    build:
      context: .
      dockerfile: ExpenseApi/Dockerfile
```

`.dockerignore` moves up beside it. It keeps your password file out of the build:

```text
secrets
**/node_modules
**/dist
**/bin
**/obj
**/*.local
```

In `Program.cs`, say how long browsers may keep each file. Replace `app.UseStaticFiles();`:

```csharp
app.UseStaticFiles(new StaticFileOptions
{
    // Vite puts a hash of the contents in the names of the files in assets, so a name never gets
    // new contents and can be kept for a year. Everything else is checked for changes each time.
    OnPrepareResponse = file => file.Context.Response.Headers.CacheControl =
        file.Context.Request.Path.StartsWithSegments("/assets")
            ? "public, max-age=31536000, immutable"
            : "no-cache",
});
```

`no-cache` doesn't mean "don't keep it". It means "ask whether it has changed before using it". Without it, a browser could show an old `index.html` that asks for files you've since replaced.

```bash
docker compose up -d --build
```

Open `https://localhost:8443`.

> [!NOTE]
> A21 sends a strict **Content Security Policy**, `default-src 'self'`: only files from this site may be used, and no code or styles written into the page. This app needs no exceptions. Setting `--share` from a script is allowed, but a `style="..."` attribute in HTML wouldn't be. `assetsInlineLimit: 0` stops Vite turning small images into `data:` addresses, which the policy also blocks.

## Practice

**1. Search.** Add a search box above the month's expenses. It should look in descriptions and categories, find `cake food` in either order, and update the total. Don't ask the server again.

:::hint
You already have the month's list. Put the matching rule in `logic.ts`, and redraw only the table and total, not the box, or it loses focus on every key.
:::

:::solution
In `logic.ts`:

```ts
// Every word typed must be somewhere in the description or category.
export function matches({ description, category }: Expense, search: string): boolean {
  const text = `${description} ${category}`.toLowerCase();
  return search
    .toLowerCase()
    .split(/\s+/)
    .every((word) => text.includes(word));
}
```

In `screens/expenses.ts`, the ready state's nodes become ``searchable(`Expenses in ${monthName(month)}, newest first`, list)``, with:

```ts
function searchable(caption: string, list: Expense[]): Node[] {
  const box = h("input", { class: "input", id: "search", type: "search", autocomplete: "off" });
  const count = h("p", { role: "status" });
  const results = h("div");

  function draw(): void {
    const found = list.filter((e) => matches(e, box.value));
    count.textContent = box.value.trim() ? `Showing ${found.length} of ${list.length}` : "";
    results.replaceChildren(
      expenseTable(caption, found),
      h("p", { class: "u-text-end" }, h("strong", {}, `Total: ${money(total(found))}`)),
    );
  }
  box.addEventListener("input", draw);
  draw();
  return [
    h("label", { class: "field__label", for: "search" }, "Search this month"),
    box,
    count,
    results,
  ];
}
```

An empty search splits into one empty word, and every text includes that, so everything shows.
:::

**2. Test the chart.** Test that `monthChart` draws twelve bars in proportion, marks only the chosen month, and copes with a year with nothing in it.

:::hint
`npm install -D jsdom`, and start the file with `// @vitest-environment jsdom`. Bars are `rect` elements with a `height` attribute.
:::

:::solution
```ts
// @vitest-environment jsdom
import { expect, it } from "vitest";
import { monthChart } from "./charts.ts";

const chart = monthChart(
  [
    { month: "2026-11", total: 200, count: 3 },
    { month: "2026-12", total: 50, count: 1 },
  ],
  "2026-12",
);
const heights = [...chart.querySelectorAll("rect")].map((bar) =>
  Number(bar.getAttribute("height")),
);

it("draws twelve bars, in proportion", () => {
  expect(heights).toHaveLength(12);
  expect(heights[10]).toBeGreaterThan(0);
  expect(heights[11]).toBeCloseTo((heights[10] ?? 0) / 4);
  expect(heights[0]).toBe(0);
});

it("marks only the chosen month", () => {
  expect(chart.querySelectorAll(".months__bar--chosen")).toHaveLength(1);
});

it("says the amounts in words", () => {
  expect(chart.getAttribute("aria-label")).toBe(
    "Spending in 2026: November 2026 £200.00, December 2026 £50.00",
  );
});

it("copes with a year with nothing in it", () => {
  expect(monthChart([], "2025-03").getAttribute("aria-label")).toBe(
    "Spending in 2025: nothing yet",
  );
});
```

An empty year is the one to worry about: dividing by a highest total of 0 would give `NaN` for every height.
:::

**3. A changed API.** Someone changes the API to send amounts as text: `"48.20"`. What does the person see, and what would they have seen without the guards?

:::solution
`isExpense` says no, so the region shows "The server sent something this page doesn't understand." and *Try again*.

Without guards, nothing would complain. The page would even look right, because `Intl.NumberFormat` and `*` both turn text into numbers. Then one day someone writes `a.amount + b.amount`, which joins text instead of adding, and a wrong amount appears with no error at all. A clear failure is better than a wrong answer about money.
:::

## Project: Expense Tracker web client

> [!PROJECT]
> Build the whole front end, against your own API.
>
> 1. Start with `npm create vite@latest expense-web -- --template vanilla-ts`, H21's `css` and `kit` folders, and J29's settings and scripts. Run the API and check that `/api/categories` answers through Vite's proxy.
> 2. Write `types.ts` and `api.ts`, with tests, before any screen.
> 3. Sign in, then the expenses list, then add and edit, then the dashboard. Get each one working before the next.
> 4. Try to break it: stop the API while the page is open, clear the cookie, use only the keyboard, and make the window 320px wide.
> 5. Build it into the container and test it again at `https://localhost:8443`.

:::hint
Start the API with `docker compose up -d db` in `expenses`, then `dotnet run` in `ExpenseApi`. To see the error states without stopping anything, choose **Offline** in the Network tab of the developer tools. Clear the cookie in the **Application** tab.
:::

:::solution Project solution
`types.ts`, `api.ts`, `logic.ts`, `region.ts`, `charts.ts`, `main.ts`, `screens/expenses.ts` and `vite.config.ts` are above in full. This is the rest.

```bash
npm create vite@latest expense-web -- --template vanilla-ts
cd expense-web
npm install -D prettier vitest
```

Delete the template's files in `src` and `public`. Copy `css` and `kit` from H21 into `src`. `tsconfig.json` has `strict` and `noUncheckedIndexedAccess` on, as in J28, and `package.json`'s scripts are:

```json
"scripts": {
  "dev": "vite",
  "build": "tsc && vite build",
  "preview": "vite preview",
  "format": "prettier --write .",
  "test": "vitest",
  "check": "prettier --check . && tsc && vitest run"
}
```

`index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Expense Tracker</title>
    <meta name="description" content="Track what you spend, by month and category." />
    <link rel="icon" href="/icon.svg" />
    <link rel="stylesheet" href="/src/css/app.css" />
    <script type="module" src="/src/main.ts"></script>
  </head>
  <body>
    <div class="app">
      <header class="app__header">
        <a class="app__name" href="#/">Expense Tracker</a>
        <span id="email"></span>
        <button id="sign-out" class="button button--secondary button--small" type="button" hidden>
          Sign out
        </button>
      </header>
      <nav class="app__nav" aria-label="Main" id="nav" hidden>
        <ul class="app__nav-list">
          <li><a href="#/" data-screen="dashboard">Dashboard</a></li>
          <li><a href="#/expenses" data-screen="expenses">Expenses</a></li>
          <li><a href="#/add" data-screen="add">Add an expense</a></li>
        </ul>
      </nav>
      <main class="app__main" id="main" tabindex="-1"></main>
    </div>
  </body>
</html>
```

`public/icon.svg`:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <rect width="16" height="16" rx="3" fill="#0c4f75" />
  <path d="M3 13V9h2.5v4zm3.75 0V6h2.5v7zm3.75 0V3H13v10z" fill="#fff" />
</svg>
```

`src/css/months.css`, imported at the end of `app.css` with `@import url("months.css") layer(components);`:

```css
/* Spending by month: an SVG drawn by charts.ts, coloured here from the tokens. */
.months {
  display: block;
  inline-size: 100%;
  max-inline-size: 30rem;
  block-size: auto;
}

.months__line {
  stroke: var(--color-border);
}

.months__bar {
  fill: var(--color-border);
}

.months__bar--chosen {
  fill: var(--color-accent);
}

.months__label,
.months__scale {
  fill: var(--color-text);
  font-size: 15px;
}

.months__label {
  text-anchor: middle;
}

.month-nav {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.app__header #email {
  margin-inline-start: auto;
  overflow-wrap: anywhere;
}

.grid + .card {
  margin-block-start: var(--space-4);
}
```

`src/dom.ts`:

```ts
// Small helpers for building and finding elements.
export function find<T extends Element>(
  selector: string,
  type: new () => T,
  root: ParentNode = document,
): T {
  const element = root.querySelector(selector);
  if (!(element instanceof type)) throw new Error(`Expected a ${type.name} at "${selector}"`);
  return element;
}

// h("a", { href: "#/" }, "Home"). Text is always added as text, never as HTML.
export function h<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attributes: Record<string, string> = {},
  ...children: (Node | string)[]
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  element.append(...children);
  return element;
}

export const errorAlert = (message: string): HTMLElement =>
  h(
    "div",
    { class: "alert alert--error", role: "alert" },
    h("span", { class: "alert__title" }, "Error:"),
    ` ${message}`,
  );
```

`src/expense-table.ts`:

```ts
import { h } from "./dom.ts";
import { money, shortDate } from "./logic.ts";
import type { Expense } from "./types.ts";

export function expenseTable(caption: string, expenses: Expense[]): HTMLTableElement {
  const heading = (text: string, className = ""): HTMLElement =>
    h("th", { scope: "col", class: className }, text);
  return h(
    "table",
    { class: "table expense-list" },
    h("caption", { class: "u-visually-hidden" }, caption),
    h(
      "thead",
      {},
      h(
        "tr",
        {},
        heading("Date"),
        heading("Description"),
        heading("Category"),
        heading("Amount", "expense-list__amount"),
        heading("Change", "expense-list__actions"),
      ),
    ),
    h("tbody", {}, ...expenses.map(expenseRow)),
  );
}

function expenseRow({ id, date, description, category, amount }: Expense): HTMLElement {
  const day = shortDate(date);
  const edit = h(
    "a",
    { href: `#/edit/${id}`, "aria-label": `Edit ${description}, ${day}` },
    "Edit",
  );
  return h(
    "tr",
    {},
    h("td", { class: "expense-list__date" }, h("time", { datetime: date }, day)),
    h("td", { class: "expense-list__description" }, description),
    h("td", { class: "expense-list__category" }, category),
    h("td", { class: "expense-list__amount" }, money(amount)),
    h("td", { class: "expense-list__actions" }, edit),
  );
}
```

`src/screens/month.ts`:

```ts
// What the two month screens share: moving between months, and an empty month.
import { h } from "../dom.ts";
import { addMonths, monthName } from "../logic.ts";

export function monthNav(path: string, month: string): HTMLElement {
  const link = (to: string): HTMLElement =>
    h("a", { class: "button button--secondary", href: `${path}?month=${to}` }, monthName(to));
  return h(
    "nav",
    { class: "month-nav", "aria-label": "Other months" },
    link(addMonths(month, -1)),
    link(addMonths(month, 1)),
  );
}

export const emptyMonth = (month: string): HTMLElement =>
  h(
    "div",
    { class: "empty" },
    h("h2", {}, `Nothing in ${monthName(month)} yet`),
    h("p", {}, "When you add an expense, it will appear here."),
    h("p", {}, h("a", { class: "button", href: "#/add" }, "Add an expense")),
  );
```

`src/screens/dashboard.ts`:

```ts
import { api } from "../api.ts";
import { categoryChart, monthChart } from "../charts.ts";
import { h } from "../dom.ts";
import { expenseTable } from "../expense-table.ts";
import { addMonths, monthName, monthTotal, money, signedMoney } from "../logic.ts";
import { region } from "../region.ts";
import { emptyMonth, monthNav } from "./month.ts";

const figure = (label: string, value: string): HTMLElement =>
  h(
    "div",
    { class: "card" },
    h("p", { class: "summary__label" }, label),
    h("p", { class: "summary__value" }, value),
  );

const card = (title: string, ...content: Node[]): HTMLElement =>
  h("section", { class: "card" }, h("h2", { class: "card__title" }, title), ...content);

export function dashboard(month: string, signal: AbortSignal): Node[] {
  const before = addMonths(month, -1);

  const content = region(
    "your spending",
    async () => {
      // In January, last month is in another year's report.
      const years = [...new Set([month.slice(0, 4), before.slice(0, 4)])];
      const [expenses, report, ...reports] = await Promise.all([
        api.expenses(month, signal),
        api.byCategory(month, signal),
        ...years.map((year) => api.byMonth(year, signal)),
      ]);
      if (expenses.length === 0) return { kind: "empty", nodes: [emptyMonth(month)] };

      const change = report.total - monthTotal(reports.flat(), before);
      const all = `All ${expenses.length} in ${monthName(month)}`;
      return {
        kind: "ready",
        nodes: [
          h(
            "section",
            { class: "summary", "aria-label": "This month" },
            figure("Spent", money(report.total)),
            figure("Expenses", String(expenses.length)),
            figure(`Compared with ${monthName(before)}`, signedMoney(change)),
          ),
          h(
            "div",
            { class: "grid" },
            card("By category", categoryChart(report)),
            card(`Months of ${month.slice(0, 4)}`, monthChart(reports[0] ?? [], month)),
          ),
          card(
            "Most recent",
            h(
              "div",
              { class: "data-region", "data-state": "ready" },
              h(
                "div",
                { "data-show": "ready" },
                expenseTable("The five most recent", expenses.slice(0, 5)),
              ),
            ),
            h("p", {}, h("a", { href: `#/expenses?month=${month}` }, all)),
          ),
        ],
      };
    },
    signal,
  );

  return [
    h("div", { class: "app__page-head" }, h("h1", {}, monthName(month)), monthNav("#/", month)),
    content,
  ];
}
```

`src/screens/form.ts`:

```ts
// The add and edit screens: one form.
import { ApiError, api } from "../api.ts";
import { find, h } from "../dom.ts";
import { checkForm, money, shortDate } from "../logic.ts";
import type { Expense, ExpenseInput } from "../types.ts";

interface FormOptions {
  categories: string[];
  start: { date: string; amount: string; category: string; description: string };
  submitLabel: string;
  save: (input: ExpenseInput) => Promise<unknown>;
  onSaved: (input: ExpenseInput) => void;
}

function field(
  name: string,
  label: string,
  control: HTMLInputElement | HTMLSelectElement,
  hint?: string,
): HTMLElement {
  control.id = name;
  control.setAttribute("name", name);
  control.required = true;
  if (hint) control.setAttribute("aria-describedby", `${name}-hint`);
  return h(
    "div",
    { class: "field" },
    h("label", { class: "field__label", for: name }, label),
    ...(hint ? [h("p", { class: "field__hint", id: `${name}-hint` }, hint)] : []),
    control,
    h("p", { class: "field__error", id: `${name}-error`, hidden: "" }),
  );
}

function expenseForm(options: FormOptions): HTMLElement {
  const { categories, start, submitLabel, save, onSaved } = options;
  const input = (value: string, attributes: Record<string, string>): HTMLInputElement =>
    h("input", { class: "input", value, ...attributes });

  const summary = h("div", { class: "alert alert--error", tabindex: "-1", hidden: "" });
  const select = h("select", { class: "select" });
  select.append(new Option("Choose one", ""), ...categories.map((name) => new Option(name)));
  select.value = start.category;
  const submit = h("button", { class: "button", type: "submit" }, submitLabel);
  const form = h(
    "form",
    { class: "expense-form", novalidate: "" },
    field("date", "Date", input(start.date, { type: "date", min: "2000-01-01" })),
    field(
      "amount",
      "Amount",
      input(start.amount, { inputmode: "decimal", autocomplete: "off" }),
      "In pounds, like 12.50",
    ),
    field("category", "Category", select),
    field(
      "description",
      "Description",
      input(start.description, { maxlength: "100" }),
      "Up to 100 characters",
    ),
    h(
      "div",
      { class: "cluster" },
      submit,
      h("a", { class: "button button--secondary", href: "#/expenses" }, "Cancel"),
    ),
  );

  // Puts each message beside its field, and all of them in a summary at the top (H21).
  function showErrors(message: string, fields: Map<string, string>): void {
    for (const control of form.querySelectorAll<HTMLElement>("input, select")) {
      const text = fields.get(control.id);
      const error = find(`#${control.id}-error`, HTMLElement, form);
      const hint = form.querySelector(`#${control.id}-hint`)?.id;
      error.hidden = text === undefined;
      error.textContent = text === undefined ? "" : `Error: ${text}`;
      control.toggleAttribute("aria-invalid", false);
      if (text !== undefined) control.setAttribute("aria-invalid", "true");
      const describedBy = [hint, text === undefined ? undefined : error.id]
        .filter(Boolean)
        .join(" ");
      if (describedBy) control.setAttribute("aria-describedby", describedBy);
      else control.removeAttribute("aria-describedby");
    }
    const links = [...fields].map(([name, text]) => {
      const button = h("a", { href: `#${name}` }, text);
      button.addEventListener("click", (event) => {
        event.preventDefault(); // the address after # belongs to the router
        form.querySelector<HTMLElement>(`#${CSS.escape(name)}`)?.focus();
      });
      return h("li", {}, button);
    });
    summary.replaceChildren(h("p", { class: "alert__title" }, message), h("ul", {}, ...links));
    summary.hidden = message === "";
    if (message) summary.focus();
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const values: Record<string, string> = {};
    for (const [name, value] of new FormData(form))
      if (typeof value === "string") values[name] = value;
    const checked = checkForm(values);
    if (!checked.ok) return showErrors("There is a problem with this expense:", checked.fields);

    submit.disabled = true; // one click, one expense
    try {
      await save(checked.input);
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      return showErrors(error.message, error.fields);
    } finally {
      submit.disabled = false;
    }
    onSaved(checked.input);
  });

  return h("div", {}, summary, form);
}

export async function addScreen(
  today: string,
  signal: AbortSignal,
  onSaved: (input: ExpenseInput) => void,
): Promise<Node[]> {
  const categories = await api.categories(signal);
  return [
    h("h1", {}, "Add an expense"),
    expenseForm({
      categories,
      start: { date: today, amount: "", category: "", description: "" },
      submitLabel: "Add expense",
      save: api.add,
      onSaved,
    }),
  ];
}

export async function editScreen(
  id: number,
  signal: AbortSignal,
  onSaved: (input: ExpenseInput) => void,
  onDelete: (expense: Expense) => void,
): Promise<Node[]> {
  const [expense, categories] = await Promise.all([
    api.expense(id, signal),
    api.categories(signal),
  ]);

  const about = `${expense.description}, ${money(expense.amount)}, ${shortDate(expense.date)}.`;
  const dialog = h(
    "dialog",
    { class: "dialog", "aria-labelledby": "confirm-title" },
    h("h2", { class: "dialog__title", id: "confirm-title" }, "Delete this expense?"),
    h("p", {}, `${about} This can't be undone.`),
    h(
      "form",
      { method: "dialog", class: "dialog__actions" },
      h("button", { class: "button button--secondary", value: "keep", autofocus: "" }, "Keep it"),
      h("button", { class: "button button--danger", value: "delete" }, "Delete"),
    ),
  );
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "delete") onDelete(expense);
  });
  const remove = h("button", { class: "button button--danger", type: "button" }, "Delete expense");
  remove.addEventListener("click", () => {
    dialog.returnValue = "";
    dialog.showModal();
  });

  return [
    h("h1", {}, "Edit expense"),
    expenseForm({
      categories,
      start: { ...expense, amount: expense.amount.toFixed(2) },
      submitLabel: "Save changes",
      save: (input) => api.update(id, input),
      onSaved,
    }),
    h("h2", {}, "Delete this expense"),
    h("p", {}, remove),
    dialog,
  ];
}
```

`src/screens/sign-in.ts`:

```ts
import { ApiError, SignedOutError, api } from "../api.ts";
import { errorAlert, find, h } from "../dom.ts";

export function signInScreen(onSignedIn: () => void): Node[] {
  const problem = h("div");
  const field = (name: string, label: string, attributes: Record<string, string>): HTMLElement =>
    h(
      "div",
      { class: "field" },
      h("label", { class: "field__label", for: name }, label),
      h("input", { class: "input", id: name, name, required: "", ...attributes }),
    );
  const form = h(
    "form",
    {},
    field("sign-in-email", "Email", { type: "email", autocomplete: "username" }),
    field("password", "Password (15 characters or more)", {
      type: "password",
      autocomplete: "current-password",
      minlength: "15",
    }),
    h(
      "div",
      { class: "cluster" },
      h("button", { class: "button", value: "sign-in" }, "Sign in"),
      h("button", { class: "button button--secondary", value: "register" }, "Create account"),
    ),
  );

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    problem.replaceChildren();
    const email = find("#sign-in-email", HTMLInputElement, form).value;
    const password = find("#password", HTMLInputElement, form).value;
    const register =
      event.submitter instanceof HTMLButtonElement && event.submitter.value === "register";
    try {
      if (register) await api.register(email, password);
      await api.signIn(email, password);
    } catch (error) {
      if (error instanceof SignedOutError) {
        problem.replaceChildren(errorAlert("Wrong email or password."));
      } else if (error instanceof ApiError) {
        problem.replaceChildren(errorAlert([...error.fields.values()].join(" ") || error.message));
      } else {
        throw error;
      }
      return;
    }
    onSignedIn();
  });

  return [h("h1", {}, "Sign in"), problem, form];
}
```

`src/logic.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import { addMonths, checkForm, localDate, parseAmount, parseRoute, total } from "./logic.ts";

describe("parseRoute", () => {
  it.each([
    ["", { screen: "dashboard", month: "2026-12" }],
    ["#/", { screen: "dashboard", month: "2026-12" }],
    ["#/?month=2026-10", { screen: "dashboard", month: "2026-10" }],
    ["#/expenses?month=2026-13", { screen: "expenses", month: "2026-12" }],
    ["#/add", { screen: "add" }],
    ["#/edit/24", { screen: "edit", id: 24 }],
    ["#/edit/24x", { screen: "missing" }],
    ["#/nope", { screen: "missing" }],
  ])("reads %j", (hash, route) => {
    expect(parseRoute(hash, "2026-12")).toEqual(route);
  });
});

describe("parseAmount", () => {
  it.each([
    ["12.50", 12.5],
    [" £12 ", 12],
    ["1,234.5", 1234.5],
    ["0", 0],
    ["", null],
    ["12.505", null],
    ["-5", null],
    ["1,23", null],
    ["12.50abc", null],
    ["1e3", null],
  ])("reads %j as %j", (text, amount) => {
    expect(parseAmount(text)).toBe(amount);
  });
});

it("adds money without drifting", () => {
  const spent = [0.1, 0.2].map((amount, id) => ({
    id,
    amount,
    date: "2026-12-01",
    category: "Food",
    description: "x",
  }));
  expect(total(spent)).toBe(0.3);
});

it("moves between months across a new year", () => {
  expect(addMonths("2026-01", -1)).toBe("2025-12");
  expect(addMonths("2026-12", 1)).toBe("2027-01");
});

it("uses the date where the person is", () => {
  expect(localDate(new Date(2026, 11, 5, 23, 30))).toBe("2026-12-05");
});

describe("checkForm", () => {
  const good = { date: "2026-12-20", amount: "£48.20", category: "Food", description: " Tea " };

  it("turns good text into what the API wants", () => {
    expect(checkForm(good)).toEqual({
      ok: true,
      input: { date: "2026-12-20", amount: 48.2, category: "Food", description: "Tea" },
    });
  });

  it("reports every problem at once", () => {
    const checked = checkForm({ date: "", amount: "lots", category: "", description: "  " });
    expect(checked.ok).toBe(false);
    if (!checked.ok) {
      expect([...checked.fields.keys()]).toEqual(["date", "amount", "category", "description"]);
    }
  });
});
```

`src/api.test.ts`:

```ts
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, SignedOutError, api } from "./api.ts";

const fetchMock = vi.fn<typeof fetch>();
beforeEach(() => void vi.stubGlobal("fetch", fetchMock));
afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
});

const { signal } = new AbortController();
const tea = { id: 1, date: "2026-12-20", amount: 2.5, category: "Food", description: "Tea" };

describe("reading", () => {
  it("returns checked data", async () => {
    fetchMock.mockResolvedValue(Response.json([tea]));
    expect(await api.expenses("2026-12", signal)).toEqual([tea]);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/expenses?month=2026-12");
  });

  it("refuses data in the wrong shape", async () => {
    fetchMock.mockResolvedValue(Response.json([{ ...tea, amount: "2.50" }]));
    await expect(api.expenses("2026-12", signal)).rejects.toThrow("doesn't understand");
  });
});

describe("failures", () => {
  it("gives the API's messages by field", async () => {
    const errors = { Amount: ["Too big.", "Too precise."], Date: ["In the future."] };
    fetchMock.mockResolvedValue(Response.json({ title: "Bad", errors }, { status: 400 }));
    const error = await api.add(tea).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    if (error instanceof ApiError) {
      expect(Object.fromEntries(error.fields)).toEqual({
        amount: "Too big. Too precise.",
        date: "In the future.",
      });
    }
  });

  it("knows when you're signed out", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 401 }));
    await expect(api.account()).rejects.toBeInstanceOf(SignedOutError);
  });

  it("copes with an HTML error page", async () => {
    fetchMock.mockResolvedValue(new Response("<h1>Bad gateway</h1>", { status: 502 }));
    await expect(api.remove(1)).rejects.toThrow("The server had a problem");
  });

  it("says so when there's no connection, and keeps the cause", async () => {
    const cause = new TypeError("Failed to fetch");
    fetchMock.mockRejectedValue(cause);
    await expect(api.account()).rejects.toMatchObject({ name: "ApiError", cause });
  });

  it("doesn't report a request we cancelled", async () => {
    const controller = new AbortController();
    controller.abort();
    fetchMock.mockRejectedValue(controller.signal.reason);
    await expect(api.expenses("2026-12", controller.signal)).rejects.toHaveProperty(
      "name",
      "AbortError",
    );
  });
});
```

```text
 ✓ src/logic.test.ts (23 tests) 7ms
 ✓ src/api.test.ts (7 tests) 29ms

 Test Files  2 passed (2)
      Tests  30 passed (30)
```

The build:

```text
dist/index.html                  1.21 kB │ gzip: 0.54 kB
dist/assets/index-DDwRYkmM.css  11.84 kB │ gzip: 3.06 kB
dist/assets/index-kFrp6tWv.js   15.69 kB │ gzip: 6.14 kB
```

**Checked in Chrome**, first through Vite and then in the container, through Caddy. Both gave the same results:

- A wrong password said "Wrong email or password." A new account started with an empty month.
- After six expenses, December was £817.60 and £12.79 less than November.
- An expense called `<img src=x onerror=alert(1)>` was shown as text. `h` adds text with `append`, never as HTML.
- With the server made to refuse a delete, the row went, then came back with "Train wasn't deleted. The server had a problem. Try again."
- With the cookie cleared, the next screen was the sign-in form. Signing in went back to the same month.
- axe found no problems on any screen, light or dark, and nothing scrolled sideways at 320px.

**What testing found.** After *Try again* worked, focus was lost: the button had been removed from the page, so the browser put focus on `<body>`. A mouse user would never notice. `region` now focuses itself first.
:::

> [!CHALLENGE]
> If a delete is refused *after* you've left the list, nobody tells you, because the message belonged to a screen that has gone. Give `main.ts` one place for messages that stays when the screen changes, and show failed deletes there. Then add an **Undo** button to "Deleted Train, £74.60.": the simplest way is to add the same expense again.

That's the end of the JavaScript track. You've gone from a first variable to an app with accounts, charts, tests and a deployment, and there's nothing in it you can't explain. If you learn a framework such as React, Vue or Svelte next, you'll recognise what it does for you: `h`, redrawing from state, and stopping old requests.

## Quick reference

| You want | Write |
|---|---|
| Send API requests to another port while developing | `server: { proxy: { "/api": "http://localhost:5190" } }` |
| A screen from the address | `location.hash`, and the `hashchange` event |
| Read `?month=2026-12` | `new URLSearchParams(query).get("month")` |
| Stop old requests | one `AbortController` per screen; `abort()` on leaving |
| Stop for either of two reasons | `AbortSignal.any([a, b])` |
| Result or messages | `{ ok: true; input } \| { ok: false; fields }` |
| An SVG element | `document.createElementNS("http://www.w3.org/2000/svg", "rect")` |
| A chart that scales | `viewBox="0 0 360 160"`, sized with CSS |
| Keep hashed files for a year | `Cache-Control: public, max-age=31536000, immutable` |
| Always check for a new page | `Cache-Control: no-cache` |

## Self-check

**1.** Why does the page check the form if the server checks it again?

:::answer
For speed and kindness: people see mistakes at once. The server's check is the one that counts, because anyone can send requests without your page.
:::

**2.** What are the two parts of an optimistic update?

:::answer
Showing the result before the server answers, and putting things back, with a message, if it says no.
:::

**3.** You change months quickly and see November's expenses under December's heading. What's missing?

:::answer
Stopping the old screen's requests, and checking `signal.aborted` before showing an answer.
:::

**4.** Why is `index.html` sent with `no-cache` when the files in `assets` are kept for a year?

:::answer
An asset's name changes when its contents do, so an old copy is never wrong. `index.html` always has the same name, and it's what says which assets to use.
:::

**5.** When is SVG a better choice than canvas?

:::answer
For a modest number of shapes that should stay sharp, be styled with CSS, or respond to clicks. Canvas suits thousands of things redrawn many times a second.
:::

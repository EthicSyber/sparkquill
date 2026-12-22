---
title: "H21: Capstone: the Expense Tracker interface"
group: "Part 5: Real pages"
summary: Design and build the complete static interface for the Expense Tracker: dashboard, expense list, add and edit forms, and categories, responsive, accessible and themeable, ready for J30.
decks: [web-dev]
---
## What you'll build

The complete interface for an Expense Tracker, in HTML and CSS only:

- a **dashboard**: this month's total, count and change, a **bar chart** of spending by category drawn in CSS, and the most recent expenses
- an **expense list** that's a table on wide screens and a list of cards on narrow ones
- **add and edit forms** with field names that match the API, hints, and error messages
- **loading, empty and error states**, ready for JavaScript to switch between
- all of it from your H20 UI kit and tokens, in light and dark, from 320px up, with no accessibility problems a tool or a keyboard can find

The sample data on these pages is real: it came from the Expense Tracker API built in the ASP.NET track (A21), run against PostgreSQL with sixteen expenses added through it. If you haven't done that track, the JSON below is all you need. In the JavaScript track, **J30** replaces the sample data with live calls to the API.

## Plan the screens from the data

Before drawing anything, look at what the API gives you. These are its real responses.

`GET /api/expenses?month=2026-12` returns the month's expenses, newest first (the first two of eleven):

```json
[
  {
    "id": 24,
    "date": "2026-12-20",
    "amount": 48.2,
    "category": "Food",
    "description": "Groceries"
  },
  {
    "id": 23,
    "date": "2026-12-19",
    "amount": 9.6,
    "category": "Transport",
    "description": "Train to the coast"
  }
]
```

`GET /api/reports/categories?month=2026-12` returns the month's total and a total per category, largest first:

```json
{
  "month": "2026-12",
  "total": 1064.64,
  "categories": [
    {
      "category": "Housing",
      "total": 650.0,
      "count": 1
    },
    {
      "category": "Food",
      "total": 166.85,
      "count": 4
    },
    {
      "category": "Bills",
      "total": 123.19,
      "count": 2
    },
    {
      "category": "Transport",
      "total": 74.6,
      "count": 2
    },
    {
      "category": "Fun",
      "total": 32.0,
      "count": 1
    },
    {
      "category": "Health",
      "total": 18.0,
      "count": 1
    }
  ]
}
```

`GET /api/reports/months?year=2026` returns each month's total and count:

```json
[
  {
    "month": "2026-11",
    "total": 830.39,
    "count": 5
  },
  {
    "month": "2026-12",
    "total": 1064.64,
    "count": 11
  }
]
```

`GET /api/categories` returns the seven allowed categories: `["Food","Housing","Transport","Bills","Health","Fun","Other"]`. And a bad `POST /api/expenses` returns a **ProblemDetails** response with an error list per field:

```json
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.1",
  "title": "One or more validation errors occurred.",
  "status": 400,
  "errors": {
    "Amount": [
      "Amount must be more than 0 and at most 1,000,000."
    ],
    "Category": [
      "Category must be one of: Food, Housing, Transport, Bills, Health, Fun, Other."
    ]
  },
  "traceId": "00-..."
}
```

What that tells you about the interface:

- The dashboard can show the total, the count, and the change from last month (1,064.64 − 830.39 = **+£234.25**) from two report calls, and a chart from the category report.
- Amounts arrive as numbers (`48.2`), so the page formats them (`£48.20`). Dates arrive as `2026-12-20`; show them in a friendlier form, with the original in a `<time datetime>`.
- The form's fields should be named `date`, `amount`, `category` and `description`, exactly as in the JSON, so J30 can build the request from the form. The `category` select gets the seven allowed categories.
- Errors come keyed by field name (`Amount`), so each can be shown next to its field, and in a summary at the top.
- Descriptions are limited to 100 characters, and amounts to two decimal places, more than 0: the form can say so up front.

## The files

```text
h21-capstone/
├── index.html          dashboard
├── expenses.html       the list for a month
├── add.html            add an expense
├── edit.html           edit or delete one
├── states.html         the list's four states, for checking the design
├── css/
│   ├── app.css         imports the kit, then the app's components
│   ├── shell.css       header, navigation and main area
│   ├── summary.css     the dashboard's figures
│   ├── chart.css       the bar chart
│   ├── expense-list.css
│   └── states.css
└── kit/                your UI kit from H20
```

`app.css` is the only stylesheet each page links:

```css
/* The Expense Tracker's stylesheet: the UI kit, then the app's own components. */
@import url("../kit/styles.css");
@import url("shell.css") layer(components);
@import url("summary.css") layer(components);
@import url("chart.css") layer(components);
@import url("expense-list.css") layer(components);
@import url("states.css") layer(components);
```

The kit's `styles.css` sets the layer order; the app's components join the `components` layer, so the kit's utilities still win over them.

## The layout

Every page has the same shell: a header, the navigation, and the main area. With grid areas (H13), the navigation goes above the content on small screens and beside it from 56rem:

```css
/* The page: header, navigation and main area, with grid areas (H13). */
.app {
  display: grid;
  grid-template:
    "header" auto
    "nav" auto
    "main" 1fr
    / 1fr;
  min-block-size: 100vh;
}

.app__header {
  grid-area: header;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border-block-end: 1px solid var(--color-line);
}

.app__name {
  font-weight: 700;
  color: inherit;
  text-decoration: none;
}

.app__nav {
  grid-area: nav;
  background: var(--color-surface);
  border-block-end: 1px solid var(--color-line);
}

.app__nav-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-3);
  margin: 0;
  padding: 0 var(--space-3);
  list-style: none;

  & a {
    display: inline-block;
    padding-block: var(--space-2);
    color: var(--color-text);
    text-decoration: none;
    border-block-end: 3px solid transparent;
  }

  & a:hover {
    text-decoration: underline;
  }

  & [aria-current="page"] {
    border-block-end-color: var(--color-accent);
    font-weight: 600;
  }
}

.app__main {
  grid-area: main;
  inline-size: 100%;
  max-inline-size: 64rem;
  margin-inline: auto;
  padding: var(--space-4) var(--space-3);
}

.app__page-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2) var(--space-3);
  margin-block-end: var(--space-4);
}

@media (width >= 56rem) {
  .app {
    grid-template:
      "header header" auto
      "nav main" 1fr
      / 13rem 1fr;
  }

  .app__nav {
    border-block-end: 0;
    border-inline-end: 1px solid var(--color-line);
  }

  .app__nav-list {
    flex-direction: column;
    padding: var(--space-3);

    & a {
      border-block-end: 0;
      border-inline-start: 3px solid transparent;
      padding-inline-start: var(--space-2);
    }

    & [aria-current="page"] {
      border-inline-start-color: var(--color-accent);
    }
  }
}
```

The page's HTML, up to the start of the main content:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Dashboard: Expense Tracker</title>
  <meta name="description" content="Track what you spend, by month and category.">
  <link rel="stylesheet" href="css/app.css">
</head>
<body>
  <a class="u-visually-hidden-until-focus" href="#main">Skip to content</a>
  <div class="app">
    <header class="app__header">
      <a class="app__name" href="index.html">Expense Tracker</a>
    </header>
    <nav class="app__nav" aria-label="Main">
      <ul class="app__nav-list">
          <li><a href="index.html" aria-current="page">Dashboard</a></li>
          <li><a href="expenses.html">Expenses</a></li>
          <li><a href="add.html">Add an expense</a></li>
      </ul>
    </nav>
    <main class="app__main" id="main" tabindex="-1">
      <div class="app__page-head">
        <h1>December 2026</h1>
        <a class="button" href="add.html">Add an expense</a>
      </div>
```

`aria-current="page"` marks the current page, for screen readers and for the CSS that underlines it. The media query uses the newer **range syntax**, `(width >= 56rem)`, which means the same as `(min-width: 56rem)`; Stylelint's standard config asks for it.

## The dashboard

The three figures are kit cards. The chart is a list: each row has the category, a bar, and the amount with its share. The bar's width comes from a custom property set on the element:

```css
/* Spending by category: a list whose bars are drawn by CSS from --share. */
.chart {
  display: grid;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}

.chart__row {
  display: grid;
  grid-template-columns: 6rem 1fr auto;
  align-items: center;
  gap: var(--space-2) var(--space-3);
}

.chart__bar {
  block-size: 1rem;
  inline-size: var(--share);
  min-inline-size: 2px;
  background: var(--color-accent);
  border-radius: 0 var(--radius) var(--radius) 0;
}

.chart__amount {
  font-variant-numeric: tabular-nums;
  text-align: end;
}
```

```html
        <section class="card" aria-labelledby="by-category">
          <h2 class="card__title" id="by-category">By category</h2>
          <ul class="chart">
          <li class="chart__row">
            <span>Housing</span>
            <span class="chart__bar" style="--share: 61.1%" aria-hidden="true"></span>
            <span class="chart__amount">£650.00 (61%)</span>
          </li>
          <li class="chart__row">
            <span>Food</span>
            <span class="chart__bar" style="--share: 15.7%" aria-hidden="true"></span>
            <span class="chart__amount">£166.85 (16%)</span>
          </li>
          <li class="chart__row">
            <span>Bills</span>
            <span class="chart__bar" style="--share: 11.6%" aria-hidden="true"></span>
            <span class="chart__amount">£123.19 (12%)</span>
          </li>
          <li class="chart__row">
            <span>Transport</span>
            <span class="chart__bar" style="--share: 7.0%" aria-hidden="true"></span>
            <span class="chart__amount">£74.60 (7%)</span>
          </li>
          <li class="chart__row">
            <span>Fun</span>
            <span class="chart__bar" style="--share: 3.0%" aria-hidden="true"></span>
            <span class="chart__amount">£32.00 (3%)</span>
          </li>
          <li class="chart__row">
            <span>Health</span>
            <span class="chart__bar" style="--share: 1.7%" aria-hidden="true"></span>
            <span class="chart__amount">£18.00 (2%)</span>
          </li>
          </ul>
        </section>
```

The bars are decoration (`aria-hidden="true"`): the numbers next to them carry the information, so a screen reader reads "Housing, £650.00 (61%)", and nothing depends on seeing the bars. J30 will set `--share` from the report. Housing's bar is 61.1% of its column, and Health's 1.7%; `min-inline-size: 2px` keeps a tiny share visible.

## The expense list

On a wide screen, the expenses are a table, with the headers a screen reader needs. Where there isn't room, each row becomes a card: the description and the amount on top, the date and category below, and the Edit link underneath.

```css
/* The expense table: a table where there's room, a list of cards where there isn't.
   A container query, so it works in a narrow card on a wide screen too. */
.data-region {
  container-type: inline-size;
}

.expense-list__amount {
  font-variant-numeric: tabular-nums;
  text-align: end;
  white-space: nowrap;
}

.expense-list__actions {
  text-align: end;
}

@container (width <= 36rem) {
  .expense-list,
  .expense-list :where(thead, tbody, tr, th, td) {
    display: block;
  }

  /* Hidden visually, still read by screen readers as the table's headers */
  .expense-list thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }

  .expense-list tbody tr {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: var(--space-1) var(--space-3);
    padding: var(--space-3);
    margin-block-end: var(--space-2);
    background: var(--color-surface);
    border: 1px solid var(--color-line);
    border-radius: var(--radius);
  }

  .expense-list :where(th, td) {
    padding: 0;
    border: 0;
  }

  .expense-list__description {
    font-weight: 600;
  }

  .expense-list__amount {
    grid-row: 1;
    grid-column: 2;
    font-weight: 600;
  }

  .expense-list__date,
  .expense-list__category {
    color: var(--color-muted);
    font-size: var(--text-sm);
  }

  .expense-list__actions {
    grid-column: 1 / -1;
    text-align: start;
  }
}
```

The first version used a media query, `(max-width: 40rem)`. On a 768px screen that kept the dashboard's "Most recent" list as a five-column table, squeezed into a card 326px wide, and the page scrolled sideways to 790px. A **container query** (H14) on the list's region fixed it: the same list is now cards in the dashboard's narrow card and a table on the full-width expenses page, at the same window width.

When CSS changes a table's `display`, some browsers have dropped its table meaning in the past, so a screen reader no longer heard rows and columns. Chrome kept it: at 320px, the accessibility tree still had the table, its column headers and every cell. Check in VoiceOver too, as H18 showed.

Each "Edit" link has an `aria-label` such as "Edit Groceries, Sun 20 Dec", because eleven links all called "Edit" would be useless in a screen reader's list of links. The label starts with the visible word "Edit", so voice-control users can still say "click Edit".

## States

Data from an API isn't there straight away, may not exist, and may fail to arrive. The list's region has all four versions inside it, and an attribute chooses which one shows:

```css
/* One region, four states. JavaScript (J30) changes data-state; CSS shows the matching part. */
.data-region > [data-show] {
  display: none;
}

.data-region[data-state="loading"] > [data-show="loading"],
.data-region[data-state="empty"] > [data-show="empty"],
.data-region[data-state="error"] > [data-show="error"],
.data-region[data-state="ready"] > [data-show="ready"] {
  display: block;
}

.loading {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-muted);
}

.loading__spinner {
  inline-size: 1.25rem;
  block-size: 1.25rem;
  border: 3px solid var(--color-accent);
  border-inline-end-color: transparent;
  border-radius: 50%;
}

@media (prefers-reduced-motion: no-preference) {
  .loading__spinner {
    animation: loading-spin 0.8s linear infinite;
  }
}

@keyframes loading-spin {
  to {
    transform: rotate(1turn);
  }
}

.empty {
  padding: var(--space-4);
  text-align: center;
  border: 2px dashed var(--color-line);
  border-radius: var(--radius);
}
```

```html
      <div class="data-region" data-state="ready">
        <div data-show="loading">
          <p class="loading" role="status"><span class="loading__spinner" aria-hidden="true"></span> Loading your expenses...</p>
        </div>
        <div data-show="empty">
          <div class="empty">
            <h2>No expenses in December yet</h2>
            <p>When you add one, it will appear here.</p>
            <p><a class="button" href="add.html">Add an expense</a></p>
          </div>
        </div>
        <div data-show="error">
          <div class="alert alert--error" role="alert">
            <span class="alert__title">Error:</span> Your expenses couldn't be loaded. Check your connection and <a href="expenses.html">try again</a>.
          </div>
        </div>
        <div data-show="ready">
          <table class="table expense-list">
            <caption class="u-visually-hidden">Expenses in December 2026, newest first</caption>
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Description</th>
                <th scope="col">Category</th>
                <th scope="col" class="expense-list__amount">Amount</th>
                <th scope="col" class="expense-list__actions"><span class="u-visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td class="expense-list__date"><time datetime="2026-12-20">Sun 20 Dec</time></td>
                <td class="expense-list__description">Groceries</td>
                <td class="expense-list__category">Food</td>
                <td class="expense-list__amount">£48.20</td>
                <td class="expense-list__actions"><a href="edit.html?id=24" aria-label="Edit Groceries, Sun 20 Dec">Edit</a></td>
              </tr>
```

The rest of the rows follow, then the total:

```html
              </tr>
            </tbody>
          </table>
          <p class="u-text-end"><strong>Total: £1,064.64</strong></p>
        </div>
      </div>
```

In J30, JavaScript will set `data-state="loading"` before it asks the API, then `"ready"`, `"empty"` or `"error"`, and CSS does the rest. Setting each value in Chrome showed only the matching part. The loading message is a `role="status"` region and the error a `role="alert"`, so screen readers announce them when they appear. `states.html` shows all four at once, so you can check their design without an API.

## The forms

The add and edit pages share one form. The field names match the API's JSON, and each field says what it needs before anyone gets it wrong:

```html
      <h1>Add an expense</h1>
      <div class="alert alert--error" role="alert" tabindex="-1" id="error-summary">
        <span class="alert__title">There is a problem with this expense:</span>
        <ul>
            <li><a href="#amount">Amount must be more than 0 and at most 1,000,000.</a></li>
        </ul>
      </div>
      <form class="expense-form" action="expenses.html" method="post" novalidate>
        <div class="field">
          <label class="field__label" for="date">Date</label>
          <input class="input" type="date" id="date" name="date" value="2026-12-21" min="2000-01-01" required>
        </div>
        <div class="field">
          <label class="field__label" for="amount">Amount</label>
          <p class="field__hint" id="amount-hint">In pounds, like 12.50</p>
          <input class="input" type="text" inputmode="decimal" id="amount" name="amount" value="-5" autocomplete="off" required aria-describedby="amount-hint amount-error" aria-invalid="true">
          <p class="field__error" id="amount-error">Error: Amount must be more than 0 and at most 1,000,000.</p>
        </div>
        <div class="field">
          <label class="field__label" for="category">Category</label>
          <select class="select" id="category" name="category" required>
            <option>Food</option>
            <option>Housing</option>
            <option>Transport</option>
            <option>Bills</option>
            <option>Health</option>
            <option>Fun</option>
            <option>Other</option>
          </select>
        </div>
        <div class="field">
          <label class="field__label" for="description">Description</label>
          <p class="field__hint" id="description-hint">Up to 100 characters</p>
          <input class="input" type="text" id="description" name="description" value="Kite" maxlength="100" required aria-describedby="description-hint">
        </div>
        <div class="cluster">
          <button class="button" type="submit">Add expense</button>
          <a class="button button--secondary" href="expenses.html">Cancel</a>
        </div>
      </form>
```

This is the page as it would look after the API refused an amount of −5, with its real error message. The **error summary** at the top lists every problem as a link to its field (WCAG suggests this for forms with several fields): in Chrome, following the link moved focus to the Amount field. The field itself is marked invalid and described by both its hint and its error: "In pounds, like 12.50 Error: Amount must be more than 0 and at most 1,000,000."

A few choices worth noticing:

- The amount is `type="text"` with `inputmode="decimal"`, not `type="number"`: number fields change their value when you scroll over them, drop trailing zeros, and some screen readers announce them oddly. `inputmode` still gives phones a number keyboard.
- `novalidate` on the form turns off the browser's own error bubbles, because J30 will show the API's messages in the same place as its own.
- The edit page adds a **Delete** button that opens a kit `dialog`, with focus on "Keep it" (checked in Chrome).

## Checking it

Every page was checked in Chrome, in the light and dark themes:

| Check | Result |
|---|---|
| axe (WCAG 2.2 A and AA, and best practices) | no problems on any of the 6 pages, in either theme |
| Width at 320, 768 and 1200px | never wider than the window |
| Navigation | above the content below 56rem, beside it from 56rem |
| Expense list | cards in a region narrower than 36rem, a table otherwise |
| States | each `data-state` value shows only its own part |
| Error summary | links move focus to the field |
| Delete dialog | opens with focus on "Keep it" |
| `npm run check` | Prettier and Stylelint pass |
| Dashboard weight | 20 files, 20.7 KB in all, no JavaScript, no web fonts |

The dashboard needed 20 files because each `@import` is a separate download, one after another. That's fine for learning, and fast over a local connection; for a real site, a build tool such as Vite (J27) can join them into one CSS file.

## Project: Expense Tracker UI

> [!PROJECT]
> In `~/CodingLab/html-css/h21-capstone/`, build the full static interface, using your H20 UI kit and tokens:
> 1. A **dashboard** with this month's total, count and change from last month, a CSS **bar chart** by category, and the latest five expenses.
> 2. An **expense list** for a month: a table where there's room, cards where there isn't, with an Edit link for each expense, and a total.
> 3. **Add** and **edit** pages with fields named as in the API, hints, an error summary, and a delete confirmation dialog on the edit page.
> 4. **Loading, empty and error states** for the list, switched by one attribute.
> 5. Realistic sample data: use the API responses above, or your own A21 API's.
> 6. Final checks: no axe problems in light and dark; nothing scrolls sideways from 320px up; everything works with the keyboard; `npm run check` passes.

:::hint
Start from the data and the shell, then build one page at a time, checking each at 320px before going wider. Put each new component in its own file in `css/`, in the `components` layer. Use the kit's tokens for every colour and space, so the dark theme works without extra rules.
:::

:::solution Project solution
The solution is the set of files shown through this module: `app.css`, `shell.css`, `chart.css`, `expense-list.css` and `states.css` above, and `summary.css`:

```css
/* Summary cards on the dashboard: one figure each. */
.summary {
  display: grid;
  gap: var(--space-3);
  grid-template-columns: repeat(auto-fit, minmax(min(12rem, 100%), 1fr));
  margin-block-end: var(--space-4);
}

.summary__label {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

.summary__value {
  font-size: 1.75rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
```

The edit page, `edit.html`, is the add form filled in with the expense, with "Edit expense" as its heading and "Save changes" on its button, followed by:

```html
      <h2>Delete this expense</h2>
      <p><button class="button button--danger" type="button" onclick="document.getElementById('confirm-delete').showModal()">Delete expense</button></p>
      <dialog class="dialog" id="confirm-delete" aria-labelledby="confirm-title">
        <h2 class="dialog__title" id="confirm-title">Delete this expense?</h2>
        <p>Board game for the club, £32.00, on 17 December. This can't be undone.</p>
        <form method="dialog" class="dialog__actions">
          <button class="button button--secondary" value="keep" autofocus>Keep it</button>
          <button class="button button--danger" value="delete">Delete</button>
        </form>
      </dialog>
```

The kit needed two changes for the capstone: `.card__title` lost its top margin inside cards, and a utility, `.u-visually-hidden-until-focus`, hides the skip link until it's focused.
:::

> [!CHALLENGE]
> Add a **month by month** view: a bar for each month of the year from `GET /api/reports/months?year=2026`, using the same chart component turned on its side (bars growing upwards, with `block-size: var(--share)`). How will you show a month with no expenses, which the API leaves out of its list?

## Quick reference

| You want | Write |
|---|---|
| A bar sized by data | `style="--share: 61.1%"` and `inline-size: var(--share)` |
| A table that becomes cards where there's no room | `container-type: inline-size` on its region, then `@container (width <= 36rem) { ... }` |
| One region, several states | `data-state="loading"` and `[data-state="loading"] > [data-show="loading"] { display: block; }` |
| Announce loading or errors | `role="status"`, `role="alert"` |
| A number keyboard without `type="number"` | `inputmode="decimal"` |
| An error summary | A `role="alert"` box of links to each field (`href="#amount"`) |
| Field names for an API | `name` matching the JSON property |
| A media query in range syntax | `@media (width >= 56rem)` |

## Self-check

**1.** Why name the form's fields exactly as the API's JSON properties?

:::answer
So JavaScript can turn the form into the request body directly, and map the API's errors (keyed by field) back to the right fields.
:::

**2.** Why did the expense list need a container query rather than a media query?

:::answer
The same list appears in a narrow dashboard card and on a full-width page. A media query only knows the window's width, so the list stayed a table inside the narrow card and overflowed. A container query responds to the space the list actually has.
:::

**3.** The chart's bars have `aria-hidden="true"`. Why is that acceptable?

:::answer
The bars are decoration: the category name, amount and percentage beside each bar are real text, so screen reader users get all the information without them.
:::

**4.** What does each `data-state` value mean, and who sets it?

:::answer
`loading` (waiting for the API), `ready` (data to show), `empty` (no data), `error` (the request failed). JavaScript sets it in J30; CSS shows the matching part.
:::

**5.** Why use `type="text"` with `inputmode="decimal"` for the amount?

:::answer
Number fields have problems: scrolling over them changes the value, trailing zeros are dropped, and some screen readers announce them poorly. `inputmode="decimal"` still shows a number keyboard on phones.
:::

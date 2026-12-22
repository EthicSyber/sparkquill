---
title: "H20: Organizing CSS"
group: "Part 5: Real pages"
summary: A modern reset, file structure, naming conventions (BEM and utility classes), cascade layers for control, avoiding specificity wars, and when frameworks like Tailwind or Bootstrap help.
decks: [web-dev]
---
## What you'll learn

- A small modern reset, and base styles for plain elements
- Splitting CSS into files: tokens, base, layout, components, utilities
- **BEM** naming (`card__title`, `button--danger`) and why it keeps specificity flat
- Utility classes, and the utility-first approach of frameworks such as Tailwind
- **Cascade layers** to set the order once, so you never need `!important`
- Scoped CSS in Blazor (`.razor.css`)
- Linting with **Stylelint** and formatting with **Prettier**

A 50-line stylesheet can be organised any way you like. At 2,000 lines, with several people changing it, the usual problems appear: nobody knows where a rule lives, a change in one place breaks another, and rules fight over specificity until someone adds `!important`, then someone else adds a more specific `!important`. This module gives your CSS a structure that stays easy to change as it grows. The project reorganises the H19 UI kit.

## A modern reset

Browsers' default styles differ a little, and some get in the way. A **reset** fixes those few things and nothing else:

```css
/* A small modern reset: fix the defaults that get in the way, and nothing else. */
*,
*::before,
*::after {
  box-sizing: border-box;
}

body,
h1,
h2,
h3,
p,
figure,
blockquote,
dl,
dd {
  margin: 0;
}

img,
picture,
svg,
video {
  display: block;
  max-width: 100%;
  height: auto;
}

input,
button,
select,
textarea {
  font: inherit;
  color: inherit;
}

p,
h1,
h2,
h3 {
  overflow-wrap: break-word;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

- `box-sizing: border-box` everywhere (H9).
- No default margins on headings and paragraphs: spacing comes from your layout instead (here, a `.stack` class).
- Images and videos never overflow their container (H14).
- Form controls use the page's font (H19).
- Long words break instead of overflowing.
- Reduced motion turns animations and smooth scrolling almost off for everyone who's asked for it. This is one of the few good uses of `!important`: it must beat any component's animation.

Older resets removed everything, including list bullets and heading sizes, and every project then put them back. Keep yours small.

## Files and structure

Split the CSS by what each part does, from the most general to the most specific:

| File | What goes in it | Example |
|---|---|---|
| `reset.css` | Fixes to browser defaults | `box-sizing` |
| `tokens.css` | Custom properties only (H15) | `--color-accent` |
| `base.css` | Plain elements, no classes | `body`, `a`, `h1`, `:focus-visible` |
| `layout.css` | Page-level patterns | `.container`, `.stack`, `.cluster`, `.grid` |
| `components/*.css` | One file per component | `button.css`, `field.css` |
| `utilities.css` | Single-purpose classes | `.u-visually-hidden`, `.u-mb-0` |

One `styles.css` imports them in order, and pages link only that file. Many `@import`s mean many small downloads; that's fine while you learn, over HTTP/2 or HTTP/3, and a build tool can join them into one file for production.

## Naming: BEM

The hardest part of CSS at scale is **specificity** (H8). Rules like `.alert strong` or `.sidebar .card h2` are more specific than a single class, so overriding them takes something even more specific, and the arms race begins. **BEM** (Block, Element, Modifier) avoids it by giving everything its own single class:

- **Block**: a standalone component. `.card`, `.alert`, `.button`.
- **Element**: a part of a block, joined with two underscores. `.card__title`, `.alert__title`, `.dialog__actions`.
- **Modifier**: a variant, joined with two hyphens. `.button--danger`, `.alert--error`, `.button--large`.

```html
<div class="alert alert--error">
  <span class="alert__title">Error:</span> The server couldn't be reached.
</div>
```

Every selector is one class, so every rule has the same specificity, (0, 1, 0), and the later rule wins. A modifier always beats its block, because it comes later in the file. The names are long, but you can tell from the HTML which CSS file to open.

Specificity still creeps in, especially with nesting (H17). Here, a table's own rule beats its modifier:

```html run
<style>
  table { border-collapse: collapse; margin-bottom: 1rem; }
  td { padding: 0.25rem 1rem; border: 1px solid #cbd5e1; width: 8rem; }

  /* Version 1: the component's own rule is more specific than its modifier */
  .t1 td { text-align: start; }            /* (0, 1, 1) */
  .t1__number { text-align: end; }         /* (0, 1, 0): loses, even though it comes later */

  /* Version 2: :where() keeps the component rule at (0, 1, 0) */
  .t2 :where(td) { text-align: start; }    /* (0, 1, 0) */
  .t2__number { text-align: end; }         /* (0, 1, 0), and later: wins */
</style>
<table class="t1"><tr><td>Rent</td><td class="t1__number">£650.00</td></tr></table>
<table class="t2"><tr><td>Rent</td><td class="t2__number">£650.00</td></tr></table>
```

In the first table, Chrome aligned the amount at the start: `.t1 td` is (0, 1, 1), more specific than `.t1__number`'s (0, 1, 0), so it won even though it came first. Wrapping the element selector in `:where()` (H17), which counts as zero, kept the component's rule at (0, 1, 0), and the modifier won. The kit's `table.css` uses this.

## Utility classes

A **utility class** does one thing: `.u-mb-0` sets `margin-block-end: 0`, `.u-text-end` sets `text-align: end`. They're handy for one-off adjustments without writing a new modifier. The `u-` prefix shows which classes are utilities.

Some frameworks take this all the way. **Tailwind CSS** (version 4.3 in December 2026) is *utility-first*: almost no component CSS, and HTML like `<button class="rounded-md bg-sky-900 px-6 py-2 font-semibold text-white hover:brightness-110">`. A build step scans your HTML and writes only the utilities you used. **Bootstrap** (version 5.3) is the other kind: ready-made components (`.btn .btn-danger`, `.card`, `.modal`) with a set of utilities.

When does one help?

- **A framework helps** when a team needs to build many screens quickly and consistently, when you're prototyping, or when the project already uses one.
- **Your own CSS helps** when you're learning (you have to understand what a framework generates to fix it), for small sites, and when the design is very much your own.

Either way, everything in this course still applies: frameworks are CSS, and you'll debug them with the same DevTools.

## Layers: controlling the order

Cascade layers (H17) solve the last ordering problem: utilities must always beat components, and components must always beat base styles, however specific each rule is. The kit's `styles.css`:

```css
/* The one file a page links to. The first line fixes the order of the layers:
   later layers win, whatever the specificity of the rules inside them. */
@layer reset, tokens, base, layout, components, utilities;

@import url("reset.css") layer(reset);
@import url("tokens.css") layer(tokens);
@import url("base.css") layer(base);
@import url("layout.css") layer(layout);
@import url("components/field.css") layer(components);
@import url("components/button.css") layer(components);
@import url("components/card.css") layer(components);
@import url("components/alert.css") layer(components);
@import url("components/badge.css") layer(components);
@import url("components/table.css") layer(components);
@import url("components/dialog.css") layer(components);
@import url("utilities.css") layer(utilities);
```

The first line fixes the order of the layers; each `@import ... layer(name)` puts a file's rules in one. Now a utility in the last layer wins over a component rule with more specificity, with no `!important`. In the project's proof section, `.u-text-end` on a table caption beat `.table caption`, which is (0, 1, 1) against the utility's (0, 1, 0): Chrome aligned the caption at the end. With the same files joined into one stylesheet *without* layers, the caption stayed at the start.

## Scoped CSS in Blazor

ASP.NET's Blazor (A16) has its own way to keep component CSS apart: put a file next to the component with `.css` added, such as `Home.razor.css` beside `Home.razor`. When the project builds, every selector in it gets an attribute unique to that component. A rule `h1 { color: teal; }` in `Home.razor.css` came out of a .NET 10 build as:

```css
h1[b-05awhpo97a] { color: teal; }
```

and the `h1` in `Home.razor` was given the same `b-05awhpo97a` attribute, so the rule can't touch any other component. All the components' files are bundled into one stylesheet, `ExpenseBoard.styles.css` for a project called ExpenseBoard, which the template's `App.razor` already links. To style a child component's insides from its parent, prefix the selector with `::deep`. Tokens and base styles still go in a normal global stylesheet.

## Linting and formatting

Two tools keep a stylesheet tidy without arguments about style:

- **Stylelint** finds mistakes and enforces rules: unknown properties, duplicate selectors, colours written two ways, class names that don't follow your convention.
- **Prettier** formats the code (spaces, line breaks, quotes) the same way every time.

Set them up with npm (from H0) in the project folder:

```json
{
  "name": "ui-kit",
  "private": true,
  "scripts": {
    "lint": "stylelint \"kit/**/*.css\"",
    "format": "prettier --write kit",
    "check": "prettier --check kit && stylelint \"kit/**/*.css\""
  },
  "devDependencies": {
    "prettier": "^3.10.3",
    "stylelint": "^18.2.0",
    "stylelint-config-standard": "^41.1.0"
  }
}
```

```json
{
  "extends": ["stylelint-config-standard"],
  "rules": {
    "selector-class-pattern": [
      "^[a-z][a-z0-9]*(-[a-z0-9]+)*(__[a-z0-9]+(-[a-z0-9]+)*)?(--[a-z0-9]+(-[a-z0-9]+)*)?$",
      { "message": "Use BEM names: block, block__element, block--modifier (all lower-case)" }
    ]
  }
}
```

`npm install`, then `npm run check` runs both. The first run on the kit (Stylelint 18.2, with the standard config) reported **24 problems**: 19 BEM class names, because the standard config expects plain kebab-case names (`.alert-title`), 3 colours that could be shorter (`#ffffff` as `#fff`), and 2 places in `tokens.css` that needed or didn't want a blank line before a custom property. Prettier reformatted `tokens.css` too. The `selector-class-pattern` rule above teaches Stylelint the BEM pattern instead, and its message says what's expected; after that and a tidy-up of the tokens, both tools passed with no problems. Most editors can run both every time you save.

## Practice

**1. Name it.** In BEM, what would you call: a card's image; a small version of a badge; the close button inside a dialog?

:::answer
`.card__image`; `.badge--small`; `.dialog__close`.
:::

**2. A utility that loses.** Without layers, a page has `.sidebar .card .card__title { margin-block-end: 1rem; }` and a utility `.u-mb-0 { margin-block-end: 0; }` later in the file. Which wins on a card title in the sidebar, and what are two ways to fix it?

:::answer
The component rule: (0, 3, 0) beats (0, 1, 0), whatever the order. Fixes: put utilities in a later cascade layer than components, or flatten the component rule to a single BEM class (`.card__title`), so the utility, which comes later, wins. (Adding `!important` to the utility works too, but starts the arms race.)
:::

**3. Lint it.** Stylelint reports `Expected "#FFFFFF" to be "#fff" (color-hex-length)`. What does it want, and can it fix it for you?

:::answer
The short, lower-case form of the colour. Yes: `npx stylelint "**/*.css" --fix` fixes this kind of problem automatically (the report says how many are fixable).
:::

## Project: Refactor your styles

> [!PROJECT]
> Reorganise your H19 UI kit:
> 1. Split `kit.css` into `reset.css`, `tokens.css`, `base.css`, `layout.css`, a file per component in `components/`, and `utilities.css`, imported in layers by one `styles.css`.
> 2. Rename the classes to BEM (`.button--danger`, `.alert__title`, `.field__hint`) and update the HTML.
> 3. Add a section to the kit page that **proves a utility class always wins**, against a component rule that's more specific, without `!important`.
> 4. Add Stylelint (checking BEM names) and Prettier, and make `npm run check` pass.
> 5. The page must look the same as before, in both themes, with no new accessibility problems.

:::solution Project solution
The files:

```text
h20/
├── index.html
├── package.json
├── .stylelintrc.json
└── kit/
    ├── styles.css
    ├── reset.css
    ├── tokens.css
    ├── base.css
    ├── layout.css
    ├── utilities.css
    └── components/
        ├── alert.css   badge.css   button.css   card.css
        └── dialog.css  field.css   table.css
```

`tokens.css`, regrouped with a comment for each group:

```css
/* Design tokens: every colour, space and size the components use. */
:root {
  color-scheme: light dark;

  /* Surfaces and text */
  --color-bg: light-dark(#f8fafc, #0b1220);
  --color-surface: light-dark(#fff, #111a2e);
  --color-text: light-dark(#1e293b, #e2e8f0);
  --color-muted: light-dark(#475569, #a3b1c6);

  /* Field borders need 3:1 contrast; lines are decoration */
  --color-border: light-dark(#64748b, #7b8ba3);
  --color-line: light-dark(#e2e8f0, #26324a);

  /* Actions and focus */
  --color-accent: light-dark(#0c4f75, #7dd3fc);
  --color-on-accent: light-dark(#fff, #0b1220);
  --color-danger: light-dark(#b91c1c, #fca5a5);
  --color-on-danger: light-dark(#fff, #0b1220);
  --color-focus: light-dark(#0c4f75, #fde047);

  /* Tones for alerts and badges */
  --tone-info: light-dark(#0c4f75, #7dd3fc);
  --tone-success: light-dark(#166534, #86efac);
  --tone-warning: light-dark(#854d0e, #fde047);
  --tone-error: light-dark(#b91c1c, #fca5a5);

  /* Spacing, type and shape */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 1rem;
  --space-4: 1.5rem;
  --text-sm: 0.875rem;
  --text-lg: 1.125rem;
  --radius: 0.375rem;
  --control-height: 2.75rem;
}

:root[data-theme="light"] {
  color-scheme: light;
}

:root[data-theme="dark"] {
  color-scheme: dark;
}
```

`components/button.css`, with BEM modifiers and nesting:

```css
.button {
  --button-bg: var(--color-accent);
  --button-text: var(--color-on-accent);

  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  min-height: var(--control-height);
  padding: 0 var(--space-4);
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  color: var(--button-text);
  background: var(--button-bg);
  border: 2px solid var(--button-bg);
  border-radius: var(--radius);

  &:hover {
    filter: brightness(1.1);
  }

  &:disabled {
    opacity: 0.6;
    cursor: not-allowed;
    filter: none;
  }
}

.button--secondary {
  --button-text: var(--color-accent);

  background: transparent;
}

.button--danger {
  --button-bg: var(--color-danger);
  --button-text: var(--color-on-danger);
}

.button--small {
  min-height: 2rem;
  padding: 0 var(--space-3);
  font-size: var(--text-sm);
}

.button--large {
  min-height: 3.25rem;
  padding: 0 2rem;
  font-size: var(--text-lg);
}
```

`utilities.css`:

```css
/* Single-purpose classes. In the last layer, so they beat any component
   rule without !important. */
.u-visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.u-mt-0 {
  margin-block-start: 0;
}

.u-mb-0 {
  margin-block-end: 0;
}

.u-text-end {
  text-align: end;
}

.u-full-width {
  width: 100%;
  max-width: none;
}
```

The proof section of `index.html`:

```html
  </section>
  <section aria-labelledby="proof">
    <h2 id="proof">Utilities always win</h2>
    <p>Each element below has a component class and a utility class. The component rules are as specific or more, but utilities are in the last layer.</p>
    <table class="table" id="proof-table">
      <caption class="u-text-end">Caption moved to the end by .u-text-end, beating .table caption</caption>
      <tbody><tr><td>Rent</td><td class="table__number">£650.00</td></tr></tbody>
    </table>
    <div class="field u-mb-0" id="proof-field">
      <label class="field__label" for="search">Search, full width</label>
      <input class="input u-full-width" id="search" type="search">
    </div>
  </section>
```

Checked, served over HTTP from the folder (`python3 -m http.server`):

| | Layers | Same files, no layers |
|---|---|---|
| Caption with `.u-text-end`, against `.table caption` | end: the utility won | start: the component won |
| `.field` with `.u-mb-0` | 0px | 0px (same specificity, utility later) |
| `.table__number` against `.table :where(th, td)` | end | end |

`npm run check` passed (Prettier, then Stylelint with no problems), and axe found no problems in the light or the dark theme. Chrome opened the page from a `file://` address too, but some DevTools features and scripts can't read stylesheets loaded that way, so test through a local server.
:::

> [!CHALLENGE]
> Add a `utilities` rule that hides an element visually but not from screen readers (`.u-visually-hidden` is already there) and one that hides it from everyone (`[hidden]`). Then find out why `display: flex` on a component can make the `hidden` attribute stop working, and fix it in the reset.

## Quick reference

| You want | Write |
|---|---|
| Order the layers | `@layer reset, tokens, base, layout, components, utilities;` |
| Put a file in a layer | `@import url("button.css") layer(components);` |
| A block, an element, a modifier | `.card`, `.card__title`, `.card--featured` |
| A rule with zero-specificity parts | `.table :where(th, td) { ... }` |
| A utility | `.u-mb-0 { margin-block-end: 0; }` |
| Scoped CSS in Blazor | `Home.razor.css` next to `Home.razor`; `::deep` for children |
| Lint | `npx stylelint "**/*.css"` (add `--fix`) |
| Format | `npx prettier --write .` |
| BEM names in Stylelint | `selector-class-pattern` |

## Self-check

**1.** What's the job of a reset, and what should it leave alone?

:::answer
To fix browser defaults that get in the way (box sizing, margins, images overflowing, form fonts). It should leave useful defaults alone, rather than removing everything for each project to put back.
:::

**2.** Why does BEM help with specificity?

:::answer
Every rule is a single class, so every rule has the same specificity, and the order in the file decides. No rule needs a longer selector to win.
:::

**3.** How do cascade layers let a utility beat a more specific component rule?

:::answer
Layers are compared before specificity. If utilities are in a later layer than components, any utility rule wins over any component rule.
:::

**4.** What does Blazor do to the rules in `Home.razor.css`?

:::answer
At build time it adds an attribute unique to the component (such as `[b-05awhpo97a]`) to each selector, adds the same attribute to that component's elements, and bundles the result into the app's `.styles.css` file.
:::

**5.** What's the difference between Stylelint and Prettier?

:::answer
Stylelint checks for mistakes and rules (unknown properties, naming patterns, colour formats). Prettier only reformats the code's layout consistently.
:::

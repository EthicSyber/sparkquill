---
title: "H15: Custom properties and theming"
group: "Part 4: Polish and modern CSS"
summary: CSS variables with --name and var(), fallbacks, scoping and inheritance, design tokens, dark mode with prefers-color-scheme and light-dark(), and a theme switch.
decks: [web-dev]
---
## What you'll learn

- Declaring custom properties (`--brand: #0f766e;`) and using them with `var(--brand)`
- Fallback values, and how custom properties inherit and cascade
- What happens when a custom property holds the wrong kind of value
- **Design tokens**: a small, named set of colours, spaces and sizes
- Dark mode with `color-scheme` and `light-dark()`
- A theme attribute on `html`, ready for a JavaScript switch (J17 wires it up)
- `prefers-contrast`, and a high-contrast theme
- `@property` for typed custom properties that can animate

Change a site's main colour, and you'll find it in forty places. **Custom properties** (often called CSS variables) let you write a value once, name it, and use the name everywhere. Because they cascade and inherit like other properties, they also make themes possible: change a few values on one element, and everything inside it follows.

## Declaring and using custom properties

A custom property is any property whose name starts with two dashes. `var()` reads it:

```html run
<style>
  :root {
    --brand: #0f766e;          /* declared on the root: every element inherits it */
    --radius: 0.5rem;
  }
  .button {
    background: var(--brand);
    color: white;
    border: 0;
    border-radius: var(--radius);
    padding: 0.5rem 1rem;
  }
  .danger { --brand: #b91c1c; }            /* a new value for this element and its children */
  .note { color: var(--accent, #6d28d9); } /* --accent is never set, so the fallback is used */
</style>
<p><button class="button">Save</button></p>
<div class="danger">
  <p><button class="button">Delete</button> (inside <code>.danger</code>: same class, red)</p>
</div>
<p class="note">This text uses the fallback colour.</p>
```

- Declared on `:root` (the `html` element), a custom property is **inherited** by every element on the page.
- Declaring it again on an element gives that element, and everything inside it, a new value. The Delete button has the same `.button` CSS as Save, but it sits inside `.danger`, so `var(--brand)` is red there: Chrome computed `rgb(15, 118, 110)` for Save and `rgb(185, 28, 28)` for Delete.
- `var(--name, fallback)` uses the fallback when the property isn't set at all. `--accent` is never declared, so the note is purple.

Names are case-sensitive (`--Brand` and `--brand` are different), and a custom property can hold any value: a colour, a length, a list of fonts, or half of a `box-shadow`.

## When the value is wrong

The browser doesn't check what's in a custom property until it's used. What happens when it doesn't fit?

```html run
<style>
  :root { --space: red; }                    /* a mistake: not a length */
  .box { padding: var(--space, 2rem);         /* is the fallback used? */
         border: 2px solid teal; margin-bottom: 1rem; }
  .box2 { padding: 2rem;
          padding: var(--space, 2rem); border: 2px solid teal; }
</style>
<div class="box">How much padding?</div>
<div class="box2">And this one?</div>
```

Both boxes got **0px** of padding. The fallback in `var(--space, 2rem)` is only for a property that isn't set; `--space` *is* set (to `red`), so the fallback is ignored. And the earlier `padding: 2rem` in `.box2` doesn't help either: when the browser read the CSS, `padding: var(...)` looked valid, so it replaced the first line. Only later, when it worked out `red` wasn't a length, was it too late, and the property fell back to its initial value, 0. This is called **invalid at computed-value time**. If a `var()` seems to do nothing, check the property's value in DevTools' Computed tab.

## Design tokens

**Design tokens** are a small set of named values that every component uses instead of raw numbers: colours with names for what they're *for* (`--color-text`, `--color-muted`, `--color-accent`), one spacing scale, a few type sizes.

```html run
<style>
  :root {
    /* Colours */
    --color-bg: #ffffff;
    --color-surface: #f1f5f9;
    --color-text: #1e293b;
    --color-muted: #475569;
    --color-accent: #0f5f8a;
    /* Spacing: one scale, used everywhere */
    --space-1: 0.25rem;
    --space-2: 0.5rem;
    --space-3: 1rem;
    --space-4: 1.5rem;
    /* Type */
    --text-sm: 0.875rem;
    --text-lg: 1.25rem;
    --radius: 0.5rem;
  }
  .card { background: var(--color-surface); color: var(--color-text); padding: var(--space-3);
          border-radius: var(--radius); display: grid; gap: var(--space-2); max-width: 22rem; }
  .card h1 { margin: 0; font-size: var(--text-lg); }
  .card p { margin: 0; }
  .card .meta { color: var(--color-muted); font-size: var(--text-sm); }
  .card a { color: var(--color-accent); }
</style>
<article class="card">
  <h1>Tokens</h1>
  <p class="meta">5 minute read</p>
  <p>Every colour, space and size here comes from a named token. <a href="#">Read more</a></p>
</article>
```

Name colour tokens by **role**, not by colour: `--color-accent`, not `--blue`. In a dark theme, the accent may be light blue; in a high-contrast theme, yellow. `--blue: yellow` makes no sense; `--color-accent: yellow` does.

A spacing scale (here 0.25, 0.5, 1 and 1.5rem) keeps a page consistent: you choose from four or five spaces, not any number of pixels. Keep the set small. If every component has its own tokens, they're just variables with longer names.

## Dark mode

Two lines give a page both a light and a dark theme that follow the person's system setting:

```html run
<style>
  :root {
    color-scheme: light dark;                       /* "this page supports both" */
    --bg: light-dark(#ffffff, #0f172a);
    --text: light-dark(#1e293b, #e2e8f0);
    --accent: light-dark(#0f5f8a, #7dd3fc);
  }
  .panel { background: var(--bg); color: var(--text); padding: 1rem; border: 1px solid; }
  .panel a { color: var(--accent); }
</style>
<div class="panel">
  <p>The colours follow your system's light or dark setting. <a href="#">A link</a></p>
  <p><label>Form controls follow too: <input value="typed text"></label></p>
</div>
```

- **`color-scheme: light dark`** tells the browser the page supports both. It switches the browser's own colours to match: form controls, scrollbars, and the default background. In dark mode, Chrome drew the input dark grey (`rgb(59, 59, 59)`) with white text, with no CSS for it.
- **`light-dark(a, b)`** picks `a` in light mode and `b` in dark mode. It only works where `color-scheme` allows both.

Measured in Chrome: in light mode, the panel was white with `rgb(30, 41, 59)` text; with dark mode emulated, `rgb(15, 23, 42)` with `rgb(226, 232, 240)` text, and the link turned from dark blue to light blue. Before `light-dark()` (Baseline 2024), the same thing took a `@media (prefers-color-scheme: dark)` block that redeclared each token; you'll still see that in older CSS, and it still works.

Dark mode isn't just inverted colours: pure white on pure black is harsh, so dark themes usually use a very dark blue-grey with light grey text. Check contrast in both themes (H10).

## A theme attribute

To let people *choose* a theme on your site, rather than always following their system, put an attribute on an element and override the tokens there:

```html run
<style>
  .themed {
    --bg: #ffffff; --text: #1e293b; --accent: #0f5f8a;
    background: var(--bg); color: var(--text); padding: 1rem; margin-bottom: 0.5rem; border: 1px solid #94a3b8;
  }
  [data-theme="dark"] { --bg: #0f172a; --text: #e2e8f0; --accent: #7dd3fc; }
  [data-theme="contrast"] { --bg: #000000; --text: #ffffff; --accent: #ffff00; }
  .themed a { color: var(--accent); }
</style>
<div class="themed"><p>No attribute: the default theme. <a href="#">Link</a></p></div>
<div class="themed" data-theme="dark"><p>data-theme="dark". <a href="#">Link</a></p></div>
<div class="themed" data-theme="contrast"><p>data-theme="contrast". <a href="#">Link</a></p></div>
```

Each box has the same CSS; only the attribute differs. On a real site, the attribute goes on `html`: `<html lang="en" data-theme="dark">`, with rules like `:root[data-theme="dark"] { ... }`. A JavaScript switch then only has to change that one attribute, and remember the choice (J17 builds it). With no attribute, the page follows the system setting.

## High contrast

Some people ask their system for more contrast. CSS can see that with `@media (prefers-contrast: more)`: a good response is stronger text colours (no light grey text) and thicker borders. Windows also has a **forced colours** mode, where the system replaces your colours with its own (`@media (forced-colors: active)`); let it, and make sure borders and focus outlines still show, since backgrounds may disappear.

The project has both: an automatic response to `prefers-contrast`, and a `data-theme="contrast"` theme people can choose.

## `@property`: typed custom properties

To the browser, a normal custom property is just text, so it can't animate between two values: it doesn't know `0%` and `75%` are numbers. **`@property`** registers a custom property with a type:

```html run
<style>
  @property --angle {
    syntax: "<angle>";
    inherits: false;
    initial-value: 0deg;
  }
  .ring, .plain { border: 0; padding: 0; }
  .ring {
    width: 6rem; aspect-ratio: 1; border-radius: 50%;
    background: conic-gradient(teal var(--angle), #e2e8f0 0);
    transition: --angle 1s;                  /* works because --angle is typed */
  }
  .ring:hover, .ring:focus { --angle: 270deg; }
  .plain {
    --stop: 0%;                              /* not registered: just text to the browser */
    width: 6rem; aspect-ratio: 1; border-radius: 50%;
    background: conic-gradient(teal var(--stop), #e2e8f0 0);
    transition: --stop 1s;                   /* can't be animated: it jumps */
  }
  .plain:hover, .plain:focus { --stop: 75%; }
  .row { display: flex; gap: 2rem; }
</style>
<div class="row">
  <button class="ring" aria-label="Typed: fills smoothly"></button>
  <button class="plain" aria-label="Untyped: jumps"></button>
</div>
<p>Hover over (or tab to) each ring.</p>
```

Hovering or focusing each ring starts a one-second transition. 0.4 seconds in, Chrome measured the typed `--angle` at between 184deg and 191deg over two runs, part-way to 270deg; the untyped `--stop` was already at 75%: it jumped. `@property` also gives a property an `initial-value`, and `inherits: false` stops it from being inherited, which can be faster on big pages.

## Practice

**1. Which padding?** With `:root { --gap: 1rem; }` and `.box { --gap: 10; padding: var(--gap, 2rem); }`, how much padding does `.box` get?

:::answer
**0**. `--gap` is set on `.box` (to `10`, a number with no unit), so the fallback isn't used. `10` isn't a valid length, so `padding` is invalid at computed-value time and becomes its initial value, 0. (The `:root` value doesn't help either: `.box`'s own declaration wins.)
:::

**2. Compact mode.** Using a card whose padding and gap come from `--space-3` and `--space-2`, make a `.compact` wrapper that halves the spacing of every card inside it, without touching the card's CSS.

:::solution
```html run
<style>
  :root { --space-2: 0.5rem; --space-3: 1rem; }
  .compact { --space-2: 0.25rem; --space-3: 0.5rem; }   /* the whole change */

  .card { display: grid; gap: var(--space-2); padding: var(--space-3);
          border: 1px solid #94a3b8; border-radius: 0.5rem; margin-bottom: 1rem; max-width: 22rem; }
  .card h1, .card p { margin: 0; }
  .card h1 { font-size: 1.1rem; }
</style>
<article class="card"><h1>Normal</h1><p>Spacing from the tokens.</p></article>
<div class="compact">
  <article class="card"><h1>Compact</h1><p>Same CSS, smaller tokens.</p></article>
</div>
```

The normal card has 16px of padding and an 8px gap; inside `.compact`, 8px and 4px. Redeclaring the tokens on the wrapper is the whole change.
:::

**3. Badge variants.** Make a `.badge` with success, warning and error versions, where each variant changes only one custom property.

:::hint
Give `.badge` a `--badge-color` and use it for the text and border. For a pale background in the same colour, look up `color-mix()`.
:::

:::solution
```html run
<style>
  .badge {
    --badge-color: #334155;                     /* the default, and the only thing variants change */
    display: inline-block; padding: 0.125rem 0.5rem; border-radius: 999px;
    border: 1px solid var(--badge-color);
    color: var(--badge-color);
    background: color-mix(in srgb, var(--badge-color) 10%, white);
  }
  .badge.success { --badge-color: #166534; }
  .badge.warning { --badge-color: #854d0e; }
  .badge.error   { --badge-color: #b91c1c; }
</style>
<p>
  <span class="badge">Draft</span>
  <span class="badge success">Published</span>
  <span class="badge warning">Needs review</span>
  <span class="badge error">Failed</span>
</p>
```

Each variant sets only `--badge-color`. `color-mix(in srgb, var(--badge-color) 10%, white)` makes a pale background from it. Measured contrast, text on background: 8.75 (Draft), 6.12, 5.9 and 5.46 (Failed): all pass WCAG AA for small text.
:::

## Project: Themeable site

> [!PROJECT]
> Refactor your H14 personal site so that:
> 1. Every colour, space and size comes from **tokens** declared on `:root`. Below the tokens, the CSS uses no raw colours at all.
> 2. It has an automatic **dark mode** that follows the system setting.
> 3. `data-theme="light"`, `"dark"` and `"contrast"` on `html` pick a theme by hand, with the high-contrast theme using black, white and yellow and thicker borders.
> 4. People who ask for more contrast in their system settings get stronger text and borders automatically.
> 5. Every text colour passes WCAG AAA (7:1) in the light and dark themes.

:::hint
Use `light-dark()` for each colour token, so dark mode needs no extra rules. For `data-theme="light"` and `"dark"`, you only need to set `color-scheme`. To test, use the Rendering panel in DevTools to emulate `prefers-color-scheme` and `prefers-contrast`, and add the attribute in the Elements panel.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sam Rivera: learning web development</title>
  <style>
    /* ===== Tokens: the only place colours, spaces and sizes are written ===== */
    :root {
      color-scheme: light dark;
      --color-bg:        light-dark(#f8fafc, #0b1220);
      --color-surface:   light-dark(#ffffff, #111a2e);
      --color-callout:   light-dark(#e0f2fe, #0c2a3e);
      --color-text:      light-dark(#1e293b, #e2e8f0);
      --color-muted:     light-dark(#475569, #a3b1c6);
      --color-accent:    light-dark(#0c4f75, #7dd3fc);
      --color-border:    light-dark(#cbd5e1, #334155);
      --color-header-bg: #0b1220;
      --color-header-text: #e2e8f0;
      --color-focus:     light-dark(#0c4f75, #fde047);

      --space-1: 0.25rem;  --space-2: 0.5rem;  --space-3: 1rem;  --space-4: 1.5rem;  --space-5: 2rem;
      --text-body: clamp(1rem, 0.9rem + 0.4vw, 1.125rem);
      --text-h1:   clamp(1.75rem, 1.2rem + 2.5vw, 2.75rem);
      --radius: 0.5rem;
      --border-width: 1px;
    }
    /* Pick a theme by hand: data-theme on <html> wins over the system setting */
    :root[data-theme="light"] { color-scheme: light; }
    :root[data-theme="dark"]  { color-scheme: dark; }
    :root[data-theme="contrast"] {
      color-scheme: dark;
      --color-bg: #000000; --color-surface: #000000; --color-callout: #000000;
      --color-text: #ffffff; --color-muted: #ffffff; --color-accent: #ffff00;
      --color-border: #ffffff; --color-header-bg: #000000; --color-header-text: #ffffff;
      --color-focus: #ffff00; --border-width: 2px;
    }
    /* People who ask their system for more contrast get stronger text and borders */
    @media (prefers-contrast: more) {
      :root:not([data-theme]) {
        --color-muted: var(--color-text);
        --color-border: light-dark(#334155, #e2e8f0);
        --border-width: 2px;
      }
    }

    /* ===== Components: only tokens from here down ===== */
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; line-height: 1.5;
           font-size: var(--text-body); background: var(--color-bg); color: var(--color-text); }
    img { display: block; max-width: 100%; height: auto; }
    a { color: var(--color-accent); }
    :focus-visible { outline: 3px solid var(--color-focus); outline-offset: 2px; }
    .skip { position: absolute; left: -9999px; }
    .skip:focus { left: var(--space-3); top: var(--space-3); padding: var(--space-2) var(--space-3);
                  background: var(--color-surface); color: var(--color-text); }

    .site-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
                   gap: var(--space-2) var(--space-4); padding: var(--space-3);
                   background: var(--color-header-bg); border-bottom: var(--border-width) solid var(--color-border); }
    .site-header a { color: var(--color-header-text); }
    .site-header p { margin: 0; font-weight: 700; }
    .site-header ul { display: flex; flex-wrap: wrap; gap: var(--space-1) var(--space-3); margin: 0; padding: 0; list-style: none; }
    .site-header nav a { display: inline-block; padding: var(--space-2) var(--space-1); }
    .site-header [aria-current="page"] { text-decoration-thickness: 3px; }

    .page { display: grid; gap: var(--space-4); max-width: 70rem; margin: 0 auto; padding: var(--space-3); }
    @media (min-width: 48rem) {
      .page { grid-template-columns: 1fr 16rem; padding: var(--space-5); }
      .page footer { grid-column: 1 / -1; }
    }
    h1 { font-size: var(--text-h1); line-height: 1.15; margin: 0 0 var(--space-2); }
    .intro { color: var(--color-muted); }

    .projects { display: grid; gap: var(--space-3); grid-template-columns: repeat(auto-fit, minmax(min(18rem, 100%), 1fr)); }
    .card-slot { container-type: inline-size; }
    .card-slot.featured { grid-column: 1 / -1; }
    .card { display: grid; gap: var(--space-3); padding: var(--space-3); background: var(--color-surface);
            border: var(--border-width) solid var(--color-border); border-radius: var(--radius); }
    .card img { width: 100%; aspect-ratio: 2 / 1; object-fit: cover; border-radius: var(--space-1); }
    .card h2, .card p { margin: 0; }
    .card h2 { line-height: 1.2; }
    @container (min-width: 30rem) {
      .card { grid-template-columns: 10rem 1fr; align-items: start; }
      .card img { grid-row: span 3; aspect-ratio: 1; }
    }
    aside { padding: var(--space-3); background: var(--color-callout); border-radius: var(--radius);
            border: var(--border-width) solid var(--color-border); align-self: start; }
    aside h2 { margin-top: 0; }
    footer { color: var(--color-muted); }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="site-header">
    <p><a href="index.html">Sam Rivera</a></p>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html" aria-current="page">Home</a></li>
        <li><a href="about.html">About</a></li>
      </ul>
    </nav>
  </header>
  <div class="page">
    <main id="main" tabindex="-1">
      <h1>Learning web development</h1>
      <p class="intro">I'm working through HTML and CSS. Here's what I've made so far.</p>
      <div class="projects">
        <div class="card-slot featured">
          <article class="card">
            <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="" width="400" height="200">
            <h2>A recipe page</h2>
            <p>My grandmother's tomato pasta, marked up with lists, a definition list for the timings, and a quote. <a href="recipe.html">See the recipe</a></p>
          </article>
        </div>
        <div class="card-slot">
          <article class="card">
            <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="" width="400" height="200">
            <h2>An event sign-up form</h2>
            <p>Every input type I could find, with labels, help text and validation. <a href="form.html">Try the form</a></p>
          </article>
        </div>
      </div>
    </main>
    <aside aria-labelledby="next">
      <h2 id="next">Up next</h2>
      <p>JavaScript, starting with values and variables.</p>
    </aside>
    <footer>
      <p>© 2026 Sam Rivera. Made by hand, in HTML and CSS.</p>
    </footer>
  </div>
</body>
</html>
```

Checked in Chrome. The lowest contrast ratio of any text on its background, in each theme:

| Theme | How it was turned on | Lowest ratio | Borders |
|---|---|---|---|
| Light | system setting | 7.24 (the muted intro and footer) | 1px |
| Dark | system setting | 8.61 | 1px |
| Dark | `data-theme="dark"` on a light system | 8.61 | 1px |
| Contrast | `data-theme="contrast"` | 19.56 (yellow links) | 2px |
| Light, more contrast | `prefers-contrast: more` | muted text now 13.98 | 2px |

The first version's light-mode links were 6.94 to 1, just under AAA; a darker accent (`#0c4f75`) brought them to 8.78.

The header stays dark in both themes, which is why it has its own `--color-header-bg` and `--color-header-text` tokens instead of using the page colours.
:::

> [!CHALLENGE]
> Add a "sepia" theme for reading: warm paper background, dark brown text, with every pair passing AAA. How many tokens did you need to change?

## Quick reference

| You want | Write |
|---|---|
| Declare a custom property | `:root { --brand: #0f766e; }` |
| Use it | `color: var(--brand);` |
| Use it, with a fallback if it isn't set | `var(--accent, purple)` |
| A different value inside one element | `.danger { --brand: #b91c1c; }` |
| Support light and dark | `:root { color-scheme: light dark; }` |
| A light and a dark value | `light-dark(#1e293b, #e2e8f0)` |
| A chosen theme | `:root[data-theme="dark"] { ... }` |
| Respond to a contrast setting | `@media (prefers-contrast: more) { ... }` |
| A typed, animatable property | `@property --angle { syntax: "<angle>"; inherits: false; initial-value: 0deg; }` |
| Mix two colours | `color-mix(in srgb, var(--brand) 10%, white)` |

## Self-check

**1.** A custom property is declared on `:root`. Can a `.card` use a different value for it?

:::answer
Yes: declare it again on `.card` (or any ancestor). Custom properties cascade and inherit, so the card and everything inside it see the new value.
:::

**2.** When is the fallback in `var(--x, fallback)` used?

:::answer
Only when `--x` isn't set (or is set to `initial`). If `--x` is set to a value that's wrong for the property, the fallback is *not* used; the property becomes invalid at computed-value time instead.
:::

**3.** Why name a colour token `--color-accent` rather than `--blue`?

:::answer
Tokens are named for their role, so the value can change by theme. In a dark or high-contrast theme, the accent might be light blue or yellow, and `--blue: yellow` would be confusing.
:::

**4.** What does `color-scheme: light dark` do on its own?

:::answer
It tells the browser the page supports both. The browser switches its own colours to match the system setting: form controls, scrollbars and the default page background. It also lets `light-dark()` work.
:::

**5.** Why might a transition on a custom property jump instead of animating?

:::answer
An unregistered custom property is just text to the browser, so it can't work out the values in between. Registering it with `@property` and a `syntax` such as `"<angle>"` or `"<percentage>"` lets it animate.
:::

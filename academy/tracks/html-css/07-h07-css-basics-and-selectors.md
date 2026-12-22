---
title: "H7: CSS basics and selectors"
group: "Part 2: CSS foundations"
summary: Rules, properties and values; the three ways to add CSS; type, class, ID, attribute and universal selectors; combinators; pseudo-classes and pseudo-elements; and reading the Styles pane.
decks: [web-dev]
---
## What you'll learn

- How a CSS rule is put together: selector, declarations, properties and values
- The three ways to add CSS to a page, and the one to use
- Selecting elements by type, class, ID and attribute
- Combinators: choosing elements by where they are
- Pseudo-classes for states (`:hover`, `:focus-visible`) and positions (`:nth-child()`)
- Pseudo-elements for parts of an element (`::marker`, `::before`)
- The browser's default styles, and reading styles in DevTools

HTML says what things are. **CSS** (Cascading Style Sheets) says how they look: colours, fonts, spacing, and later, layout. This module is about the most important skill in CSS: *selecting* the elements you want to style, and only those.

## A rule

A stylesheet is a list of **rules**. Each rule has a **selector**, which says which elements it applies to, and a **declaration block** in braces, with one or more **declarations**. Each declaration is a **property**, a colon, a **value**, and a semicolon:

```css
h1 {                       /* selector: every h1 */
  color: #0b5394;          /* property: value; */
  font-size: 2.5rem;
}
```

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>A rule</title>
  <style>
    h1 {
      color: #0b5394;
      font-family: Georgia, serif;
    }
    p {
      max-width: 40ch;        /* about 40 characters per line */
      line-height: 1.6;
    }
  </style>
</head>
<body>
  <h1>Weeknight tomato pasta</h1>
  <p>A twenty-minute dinner from cupboard ingredients. The sauce cooks while the pasta boils.</p>
</body>
</html>
```

Change `#0b5394` to `crimson` and press Run. A mistake in a declaration (a misspelled property, a value that doesn't fit) doesn't break the page: the browser skips that one declaration and carries on. That's forgiving, but it also means CSS errors are silent; DevTools shows them (see the end of this module).

Comments are `/* ... */`, the only kind CSS has.

## Adding CSS to a page

There are three ways:

```html
<!-- 1. A stylesheet file, linked in the head. Use this. -->
<link rel="stylesheet" href="css/site.css">

<!-- 2. A style element in the head: fine for one-page demos like the previews here. -->
<style>
  h1 { color: #0b5394; }
</style>

<!-- 3. A style attribute on one element. Avoid it. -->
<h1 style="color: #0b5394">Hello</h1>
```

A **linked stylesheet** is the one to use: every page shares one file, so a change applies everywhere, and the browser downloads it once and keeps it. A `style` element is handy for a single page or a quick experiment. A `style` attribute mixes the look into the HTML, can only style that one element, can't use any of the selectors below, and beats almost every other rule (H8 explains why), which makes it hard to change later.

## Type, class, ID and attribute selectors

| Selector | Selects | Example |
|---|---|---|
| `p` | every element of that type | `p { line-height: 1.6; }` |
| `.note` | every element with `class="note"` (among others) | `.note { background: #fff8d6; }` |
| `#intro` | the one element with `id="intro"` | `#intro { font-size: 1.25rem; }` |
| `[href]` | every element that has the attribute | `a[href] { ... }` |
| `[type="email"]` | ...with exactly that value | `input[type="email"] { ... }` |
| `[href^="https"]` | ...whose value starts with | `a[href^="https"] { ... }` |
| `[href$=".pdf"]` | ...whose value ends with | `a[href$=".pdf"] { ... }` |
| `*` | every element | `* { box-sizing: border-box; }` (H9) |
| `h1, h2, h3` | any of these (a **selector list**) | `h1, h2, h3 { font-family: Georgia, serif; }` |

An element can have several classes, separated by spaces, and selectors can combine with no space between them, meaning "all of these at once":

```html run
<style>
  .note { padding: 0.5rem 1rem; border-left: 4px solid #999; }
  .note.warning { border-left-color: #c62828; }       /* both classes */
  p.note { font-style: italic; }                      /* a p that has class note */
  a[href$=".pdf"]::after { content: " (PDF)"; }       /* more on ::after below */
</style>
<p class="note">A plain note.</p>
<p class="note warning">A note that's also a warning.</p>
<div class="note">A div note: not italic.</div>
<p>Download the <a href="menu.pdf">menu</a> or see the <a href="menu.html">online menu</a>.</p>
```

> [!TIP]
> Style with **classes**. A class can go on any element, as many times as you like, and says what something is for (`.warning`, `.card`, `.price`). An ID can be used only once per page, and its rules are very hard to override (H8). Keep `id` for what it's really for: link targets (`#main`), labels (`for`), and JavaScript.

## Combinators

A **combinator** selects elements by their place relative to another element:

| Combinator | Selects | Example |
|---|---|---|
| `A B` (a space) | B anywhere inside A: a **descendant** | `nav a` |
| `A > B` | B directly inside A: a **child** | `ul > li` |
| `A + B` | the B right after A, with the same parent | `h2 + p` |
| `A ~ B` | every B after A, with the same parent | `h2 ~ p` |

```html run
<style>
  article p { color: #333; }                 /* any p inside an article */
  .menu > li { display: inline; }            /* only the menu's own items, not nested ones */
  h2 + p { font-size: 1.15rem; }             /* the first paragraph after each h2 */
  h2 ~ p { margin-left: 1rem; }              /* every paragraph after the h2 */
</style>
<ul class="menu">
  <li>Home</li>
  <li>Recipes
    <ul><li>Nested: not inline</li></ul>
  </li>
</ul>
<article>
  <p>Before the heading: no indent.</p>
  <h2>Steps</h2>
  <p>Right after the h2: larger and indented.</p>
  <p>Later: indented only.</p>
</article>
```

Keep selectors short. `.recipe-steps li` is clear; `body main article section ol > li` breaks as soon as the HTML changes, and is harder to override.

## Pseudo-classes

A **pseudo-class** (one colon) selects elements in a *state* or a *position*:

| Pseudo-class | Selects |
|---|---|
| `:hover` | the element the mouse pointer is over |
| `:focus-visible` | the element with keyboard focus, when the browser shows focus (keyboard use, not mouse clicks) |
| `:focus` | the element with focus, however it got it |
| `:visited` | links the visitor has already opened |
| `:first-child`, `:last-child` | the first or last child of its parent |
| `:nth-child(2)`, `:nth-child(odd)`, `:nth-child(3n)` | children by position, counting from 1 |
| `:not(.done)` | elements that don't match the selector inside |
| `:checked`, `:disabled`, `:invalid` | form states (H5) |

```html run
<style>
  a { color: #0b5394; }
  a:visited { color: #6a3d9a; }
  a:hover { text-decoration-thickness: 3px; }
  a:focus-visible { outline: 3px solid #ffb300; outline-offset: 2px; }

  li:nth-child(odd) { background: #f1f4f8; }
  li:not(.done) { font-weight: bold; }
  li:last-child { border-bottom: 2px solid #0b5394; }
</style>
<p>Point at <a href="#a">this link</a>, then click in the preview and press Tab to reach <a href="#b">this one</a>.</p>
<ul>
  <li class="done">Buy tomatoes</li>
  <li>Boil the water</li>
  <li class="done">Slice the garlic</li>
  <li>Make the sauce</li>
</ul>
```

> [!PITFALL]
> Never remove the focus outline (`outline: none`) without putting something just as visible in its place. Keyboard users rely on it to see where they are, the way mouse users rely on the pointer. `:focus-visible` lets you style it for keyboard users without showing a ring every time someone clicks a button.

## Pseudo-elements

A **pseudo-element** (two colons) styles a *part* of an element, or adds content that isn't in the HTML:

| Pseudo-element | Selects |
|---|---|
| `::before`, `::after` | a box at the start or end of the element's content, made with `content` |
| `::marker` | a list item's bullet or number |
| `::placeholder` | an input's placeholder text |
| `::selection` | the text the visitor has selected |
| `::first-line`, `::first-letter` | the first line or letter of a block of text |

```html run
<style>
  ol li::marker { color: #c62828; font-weight: bold; }
  ul { list-style-type: "🍅 "; }                       /* a different bullet */
  .tip::before { content: "Tip: "; font-weight: bold; }
  input::placeholder { color: #767676; font-style: italic; }
  ::selection { background: #ffd400; color: #000; }
</style>
<ol><li>Boil the water.</li><li>Cook the pasta.</li></ol>
<ul><li>Tomatoes</li><li>Garlic</li></ul>
<p class="tip">Save a cup of the pasta water.</p>
<label for="q">Search recipes</label> <input id="q" placeholder="e.g. soup">
<p>Select some of this text to see <code>::selection</code>.</p>
```

`::before` and `::after` need a `content` property, even an empty one (`content: ""`), or they don't appear. Keep real information out of them: some assistive technology reads generated content and some doesn't, and it can't be selected or copied. "Tip:" as decoration is fine; a price is not. Only a few properties work on `::marker`, mainly colours and fonts; to change the bullet itself, set `list-style-type` on the list, which takes a string as well as names like `square` and `lower-roman`.

## The browser's default styles

Before any of your CSS, the browser applies its own **user agent stylesheet**: that's why `h1` is big and bold, `p` has space above and below, links are blue and underlined, and `ul` has bullets and an indent. Your rules build on those defaults. Most of the "why is there a gap here?" surprises in CSS are defaults: `body` has an 8-pixel margin, for example, which is why page content never quite touches the window edge.

## Reading styles in DevTools

Right-click any element and choose **Inspect**. The **Styles** pane (Chrome, Edge), **Rules** (Firefox) or **Styles** (Safari) shows every rule that applies to it, most important first, with the file and line it came from:

- A declaration with a line through it lost to another rule (H8 explains which wins).
- A declaration with a warning icon is invalid: a typo, or a value that property doesn't accept.
- Rules under **user agent stylesheet** are the browser's defaults.
- Click a value to change it and see the result at once (nothing is saved). Tick and untick the box next to a declaration to switch it off.
- The **:hov** button (Chrome, Edge and Firefox) forces states like `:hover` and `:focus-visible`, so you can style them without holding the mouse still.

The **Computed** tab shows the final value of every property, after every rule has been applied.

## Practice

**1. Selector match.** For each selector, say which elements it selects in this HTML: (a) `li` (b) `.done` (c) `ul > li` (d) `li + li` (e) `[data-due]` (f) `li:not(.done)`

```html
<ul id="todo">
  <li class="done">Shop</li>
  <li data-due="today">Cook</li>
  <li>Eat
    <ol><li>Starter</li><li class="done">Main</li></ol>
  </li>
</ul>
```

:::answer
(a) All five `li`s: Shop, Cook, Eat, Starter, Main. (b) Shop and Main. (c) Shop, Cook and Eat: Starter and Main are children of the `ol`, not the `ul`. (d) Cook, Eat and Main: each is an `li` straight after another `li` in the same list. (e) Cook. (f) Cook, Eat and Starter.
:::

**2. Zebra table.** Give the rows of a table's body alternating backgrounds, highlight the row under the mouse, and make the header row bold and white on dark blue, without adding any classes to the HTML.

```html run
<table>
  <thead><tr><th>Team</th><th>Points</th></tr></thead>
  <tbody>
    <tr><td>Byte Club</td><td>42</td></tr>
    <tr><td>Null Pointers</td><td>38</td></tr>
    <tr><td>The Semicolons</td><td>35</td></tr>
    <tr><td>Stack Overflowers</td><td>31</td></tr>
  </tbody>
</table>
```

:::hint
`tbody tr:nth-child(even)` picks every second row of the body only. `tr:hover` works on table rows like anything else.
:::

:::solution
```html run
<style>
  table { border-collapse: collapse; }
  th, td { padding: 0.4rem 0.8rem; text-align: left; }
  thead th { background: #0b1f3a; color: #fff; font-weight: bold; }
  tbody tr:nth-child(even) { background: #f1f4f8; }
  tbody tr:hover { background: #ffe9a8; }
</style>
<table>
  <thead><tr><th>Team</th><th>Points</th></tr></thead>
  <tbody>
    <tr><td>Byte Club</td><td>42</td></tr>
    <tr><td>Null Pointers</td><td>38</td></tr>
    <tr><td>The Semicolons</td><td>35</td></tr>
    <tr><td>Stack Overflowers</td><td>31</td></tr>
  </tbody>
</table>
```

The hover rule comes after the zebra rule, so on an even row both apply and the later one wins. That's the cascade's last tie-breaker, and the subject of H8.
:::

**3. Mark the current page.** H6 marked the current link in a menu with `aria-current="page"`. Write one rule that makes that link bold with a thick underline, without adding a class.

:::answer
An attribute selector: `nav a[aria-current="page"] { font-weight: bold; text-decoration-thickness: 3px; }`. Styling by the same attribute that tells screen readers "current page" means the two can never disagree.
:::

## Project: Style the recipe

> [!PROJECT]
> Give your recipe page from H2 a readable style, in a separate `~/CodingLab/html-css/h07/style.css` linked from the page:
>
> - a font for headings and one for text, a comfortable line height, and lines no wider than about 65 characters
> - ingredients and steps with coloured `::marker`s, and the steps' numbers bold
> - the prep/cook/serves `dl` set apart with a background
> - links with `:hover` and `:focus-visible` states (a visible focus ring)
> - the quote styled as a quote
>
> Use only type and class selectors (and pseudo-classes and pseudo-elements on them): no IDs, no `style` attributes. Check in DevTools that nothing you wrote is crossed out or flagged invalid.

:::hint
`max-width: 65ch` on `body` keeps lines readable: `ch` is the width of a "0" in the current font. Add `margin: 0 auto` and the column sits in the middle of wide windows.
:::

:::solution Project solution
The H2 page gets one line in its `head`, `<link rel="stylesheet" href="style.css">`, and three classes: `class="facts"` on the `dl`, `class="ingredients"` on the outer `ul` and `class="steps"` on the `ol`. Here they are together; in the project, the CSS is in `style.css`:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Weeknight tomato pasta</title>
  <style>
    /* style.css */
    body {
      max-width: 65ch;
      margin: 0 auto;
      padding: 1rem;
      font-family: system-ui, sans-serif;
      line-height: 1.6;
      color: #222;
    }
    h1, h2 {
      font-family: Georgia, "Times New Roman", serif;
      color: #8e2b1d;
      line-height: 1.2;
    }

    .facts {
      background: #fdf3e7;
      padding: 0.75rem 1rem;
      border-radius: 8px;
    }
    .facts dt { font-weight: bold; }
    .facts dd { margin: 0 0 0.5rem; }

    .ingredients li::marker { color: #c0392b; }
    .steps li::marker { color: #8e2b1d; font-weight: bold; }
    .steps li + li { margin-top: 0.5rem; }

    a { color: #0b5394; }
    a:hover { text-decoration-thickness: 3px; }
    a:focus-visible { outline: 3px solid #ffb300; outline-offset: 2px; }

    blockquote {
      margin: 1rem 0;
      padding: 0.5rem 1rem;
      border-left: 4px solid #c0392b;
      font-style: italic;
    }
    blockquote + p { margin-top: 0; font-size: 0.9rem; }
  </style>
</head>
<body>
  <h1>Weeknight tomato pasta</h1>
  <p>A twenty-minute dinner from cupboard ingredients. The sauce cooks while the pasta boils. Based on <a href="https://en.wikipedia.org/wiki/Spaghetti">the classic</a>.</p>

  <dl class="facts">
    <dt>Prep time</dt>
    <dd><time datetime="PT5M">5 minutes</time></dd>
    <dt>Cook time</dt>
    <dd><time datetime="PT15M">15 minutes</time></dd>
    <dt>Serves</dt>
    <dd>2</dd>
  </dl>

  <h2>Ingredients</h2>
  <ul class="ingredients">
    <li>200&nbsp;g spaghetti</li>
    <li>Salt</li>
    <li>For the sauce:
      <ul>
        <li>2 tablespoons olive oil</li>
        <li>2 garlic cloves, sliced</li>
        <li>1 can (400&nbsp;g) chopped tomatoes</li>
        <li>A pinch of chili flakes</li>
      </ul>
    </li>
  </ul>

  <h2>Steps</h2>
  <ol class="steps">
    <li>Boil a large pot of salted water and cook the spaghetti.</li>
    <li>Warm the oil and garlic over low heat. <strong>Don't let the garlic brown</strong>; it turns bitter.</li>
    <li>Add the tomatoes and chili, and simmer for 10 minutes.</li>
    <li>Toss the drained pasta in the sauce with a splash of the pasta water.</li>
  </ol>

  <h2>Notes</h2>
  <p>For baked pasta, put it in an oven at 180&nbsp;°C for 15 minutes with cheese on top. It's <em>much</em> better the next day.</p>
  <blockquote>
    <p>Save a cup of the pasta water before you drain it. The starch makes the sauce cling.</p>
  </blockquote>
  <p>— from <cite>My grandmother's recipe cards</cite></p>
</body>
</html>
```
:::

> [!CHALLENGE]
> Add a "print" look: in a `@media print { ... }` block at the end of the stylesheet, hide the links' colour, remove the `dl`'s background, and add each link's address after it with `a[href]::after { content: " (" attr(href) ")"; }`. Check it with the browser's print preview.

## Quick reference

| You want | Selector |
|---|---|
| every `p` | `p` |
| by class / by ID | `.price` / `#main` |
| has an attribute / with a value | `[disabled]` / `[type="email"]` |
| value starts / ends with | `[href^="https"]` / `[href$=".pdf"]` |
| several selectors | `h1, h2, h3` |
| both at once | `p.note`, `.note.warning` |
| inside, at any depth / directly | `nav a` / `ul > li` |
| right after / any later sibling | `h2 + p` / `h2 ~ p` |
| states | `:hover`, `:focus-visible`, `:visited`, `:checked`, `:disabled`, `:invalid` |
| positions | `:first-child`, `:last-child`, `:nth-child(odd)`, `:nth-child(3n+1)` |
| not matching | `:not(.done)` |
| parts | `::marker`, `::placeholder`, `::selection`, `::first-line` |
| a different bullet | `list-style-type: "→ "` on the list |
| added content | `::before`, `::after` with `content: "..."` |

## Self-check

**Q1.** Name the parts of `h2 { color: navy; }`.

:::answer
`h2` is the selector; `{ color: navy; }` is the declaration block, holding one declaration, in which `color` is the property and `navy` is the value.
:::

**Q2.** Why is a linked stylesheet better than `style` attributes?

:::answer
One file styles every page, so a change is made once and applies everywhere, and the browser downloads it once and caches it. `style` attributes repeat the look on every element, can't use selectors, pseudo-classes or media queries, and are hard to override.
:::

**Q3.** What's the difference between `nav a` and `nav > a`?

:::answer
`nav a` selects every link anywhere inside the `nav`, including links inside its `ul` and `li`s. `nav > a` selects only links that are direct children of the `nav`, which, in a menu built as a list, is none of them.
:::

**Q4.** What's the difference between a pseudo-class and a pseudo-element?

:::answer
A pseudo-class (one colon, `:hover`) selects whole elements in a certain state or position. A pseudo-element (two colons, `::marker`) selects a part of an element, or content generated for it, that isn't a separate element in the HTML.
:::

**Q5.** A declaration in DevTools has a line through it. What does that mean?

:::answer
It's valid, but another rule set the same property on that element and won: one with more specific selectors, or later in the stylesheet (H8 has the full order). A warning icon instead means the declaration itself is invalid.
:::

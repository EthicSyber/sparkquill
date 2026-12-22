---
title: "H8: The cascade, specificity and inheritance"
group: "Part 2: CSS foundations"
summary: How the browser decides which rule wins: origin and importance, specificity, order, inheritance, initial and inherit, :is() and :where(), and why !important is a last resort.
decks: [web-dev]
---
## What you'll learn

- The **cascade**: the order of tests the browser uses when rules disagree
- **Specificity**: how to work out which selector is stronger, as three numbers
- Why ID selectors and `!important` make CSS hard to change
- **Inheritance**: which properties pass from parent to child, and which don't
- The keywords `inherit`, `initial`, `unset` and `revert`
- `:is()` and `:where()`, two tools for controlling specificity
- Debugging "my style doesn't apply"

Two rules can both set `color` on the same paragraph. Only one can win. The cascade is how the browser decides, and once you know its tests, CSS stops feeling random.

## The cascade

For each property of each element, the browser collects every declaration that applies, then runs these tests in order. The first test that separates them decides:

1. **Origin and importance.** Your styles beat the browser's defaults. A declaration marked `!important` beats normal ones.
2. **Cascade layers.** Styles in `@layer` blocks are ordered by layer; H20 covers them. This module doesn't use layers, so this test never decides here.
3. **Specificity.** The more specific selector wins.
4. **Order.** If everything else is equal, the declaration that comes **last** wins.

A `style` attribute counts as more specific than any selector, which is one more reason H7 said to avoid it.

Most of the time, the decision comes down to specificity, then order:

```html run
<style>
  p { color: blue; }
  .intro { color: green; }      /* more specific than p: wins on the first paragraph */
  p { color: purple; }          /* same specificity as the first rule, but later: wins over blue */
</style>
<p class="intro">Green: a class beats a type, wherever it is.</p>
<p>Purple: two type selectors tie, and the later one wins.</p>
```

## Specificity

Write a selector's specificity as three numbers, **(IDs, classes, types)**:

- **IDs**: each `#id`
- **classes**: each `.class`, `[attribute]` and pseudo-class (`:hover`, `:nth-child()`)
- **types**: each element name (`p`, `li`) and pseudo-element (`::marker`)

`*` and combinators (a space, `>`, `+`, `~`) count nothing. Compare from the left, like version numbers: the first number that differs decides, so **(1,0,0) beats (0,99,99)**. One ID outweighs any number of classes.

| Selector | IDs | classes | types | Specificity |
|---|---|---|---|---|
| `p` | 0 | 0 | 1 | (0,0,1) |
| `main p` | 0 | 0 | 2 | (0,0,2) |
| `.lead` | 0 | 1 | 0 | (0,1,0) |
| `p.lead` | 0 | 1 | 1 | (0,1,1) |
| `nav a.active` | 0 | 1 | 2 | (0,1,2) |
| `a:hover` | 0 | 1 | 1 | (0,1,1) |
| `.card .title` | 0 | 2 | 0 | (0,2,0) |
| `input[type="email"]` | 0 | 1 | 1 | (0,1,1) |
| `li::marker` | 0 | 0 | 2 | (0,0,2) |
| `#menu a` | 1 | 0 | 1 | (1,0,1) |
| `#menu .menu-link.active` | 1 | 2 | 0 | (1,2,0) |

DevTools shows any selector's specificity: in Chrome and Edge, hover over the selector in the Styles pane.

> [!PITFALL]
> **IDs make CSS hard to change.** Once a menu is styled with `#menu a`, every later rule for menu links needs an ID too, or it loses, so people add more IDs, then `!important`. Style with classes and the playing field stays level: rules of equal weight, where order decides.

## `!important`

`!important` after a value lifts that declaration above every normal one, whatever its specificity:

```css
.title { color: red !important; }
```

It feels like a fix, but it only starts a new contest on a higher floor: the next person to change that colour needs another `!important`, with more specificity. Use it only when you can't change the other rule (a third-party widget's inline styles), or for small utility classes that must always win (`.visually-hidden`). If you're reaching for it to fix your own CSS, lower the other rule's specificity instead.

## Inheritance

Some properties **inherit**: if an element doesn't set them, it takes its parent's value. Mostly, these are about **text**: `color`, `font-family`, `font-size`, `font-weight`, `line-height`, `text-align`, `letter-spacing`, `list-style`, `visibility`. Properties about the **box** don't inherit: `border`, `margin`, `padding`, `background`, `width`, `height`, `display`. A border on a `div` doesn't put a border on every paragraph inside it.

That's why setting `font-family` and `color` on `body` styles the whole page. But inheritance is the weakest way to get a value: **any rule that targets the element itself wins over an inherited value**, even a rule from the browser's defaults:

```html run
<div style="color: #0b5394; border: 2px solid #c62828; font-family: Georgia, serif;">
  <p>The paragraph inherits the colour and the font, but not the border.
    <a href="#">The link stays blue</a>: the browser's default link colour targets the link itself.
    <button>The button</button> keeps its own font.
  </p>
</div>
```

Here's what Chrome computed for each element inside that `div`:

| Element | `color` | `border-top-width` | `font-family` |
|---|---|---|---|
| `p` | `rgb(11, 83, 148)`, inherited | `0px` | `Georgia`, inherited |
| `a` | `rgb(0, 0, 238)`, the browser's link colour | `0px` | `Georgia`, inherited |
| `button` | `rgb(0, 0, 0)`, the browser's button colour | `2px`, the browser's button border | `Arial`, the browser's button font |

The button's border is its own default, not the `div`'s. Form controls don't inherit fonts, which is why many stylesheets start with `button, input, select, textarea { font: inherit; }`.

## `inherit`, `initial`, `unset` and `revert`

Four keywords work on any property:

| Keyword | Means |
|---|---|
| `inherit` | take the parent's value, even for a property that doesn't normally inherit |
| `initial` | the property's starting value from the CSS specification (for `display`, that's `inline`, even on a `div`) |
| `unset` | `inherit` for inheriting properties, `initial` for the others: as if nothing had set it |
| `revert` | go back to the browser's default for this element (`display: block` for a `div`) |

```html run
<style>
  .box { border: 2px solid #0b5394; padding: 0.5rem; color: #0b5394; }
  .box a { color: inherit; }                 /* links in the box match its text */
  .box p { border: inherit; }                /* borders don't inherit, unless you ask */
  .reset h2 { all: revert; }                 /* `all` sets every property at once */
  .initial { display: initial; }             /* inline, not block */
</style>
<div class="box">
  <p>A paragraph with the box's border, and <a href="#">a link in the text colour</a>.</p>
</div>
<div class="reset"><h2>A heading with the browser's own heading styles</h2></div>
<div class="initial">A div with display: initial,</div> <div class="initial">sits on one line with this one.</div>
```

`color: inherit` on links inside a coloured component is the one you'll use most. `initial` surprises people, because the specification's starting value isn't the browser's default for that element; `revert` is usually what you meant.

## `:is()` and `:where()`

Both take a list of selectors and match any of them, which shortens long selector lists:

```css
/* Instead of: article h1, article h2, article h3, section h1, section h2, section h3 */
:is(article, section) :is(h1, h2, h3) { line-height: 1.2; }
```

They differ in specificity, and that makes them tools:

- `:is(...)` counts as its **most specific** argument: `:is(#menu, .nav) a` is (1,0,1).
- `:where(...)` always counts **zero**: `:where(#menu, .nav) a` is (0,0,1).

So `:where()` is how you write a rule that's easy to override. A base style for every paragraph in the content area, which any class should beat, goes in `:where()`:

```html run
<style>
  :where(main) p { color: #555; }   /* (0,0,1): just a default */
  .lead { color: #000; font-size: 1.2rem; }   /* (0,1,0): wins, as you'd expect */
</style>
<main>
  <p class="lead">The lead paragraph is black.</p>
  <p>Other paragraphs are grey.</p>
</main>
```

Without `:where()`, `main p` (0,0,2) still loses to `.lead` (0,1,0), but `.content p` (0,1,1) would beat it, and the lead paragraph would come out grey. The project runs into exactly that.

## Debugging "my style doesn't apply"

Inspect the element, and look at the Styles pane:

1. **Your rule isn't listed at all.** The selector doesn't match the element. Check the class name's spelling in both places, and whether the element is where the combinator says.
2. **Your declaration is crossed out.** It lost. The winning declaration of the same property is higher up in the pane; compare their specificity, then their order.
3. **It has a warning icon.** It's invalid: a misspelled property, a missing unit (`width: 10`), or a value that property doesn't accept.
4. **The value is there, but it looks wrong.** It might be inherited rather than set; the **Computed** tab shows the final value and, when you expand it, where it came from.
5. **The stylesheet isn't there.** Check the **Network** tab for a 404 on the CSS file, and the `href` in the `link`.

## Practice

**1. Score them.** Write the specificity of each selector, then sort them from strongest to weakest: `ul li`, `#nav .item`, `.item:hover`, `li.item.active`, `*`, `nav > ul > li > a`, `:where(#nav) .item`.

:::answer
`#nav .item` (1,1,0); `li.item.active` (0,2,1); `.item:hover` (0,2,0); `:where(#nav) .item` (0,1,0); `nav > ul > li > a` (0,0,4); `ul li` (0,0,2); `*` (0,0,0).
:::

**2. Why is it blue?** A developer writes this and the button stays blue. Explain, and fix it without `!important`.

```html run
<style>
  #signup button { background: #0b5394; color: #fff; }
  .danger { background: #c62828; }
</style>
<form id="signup">
  <button>Sign up</button>
  <button class="danger">Cancel my account</button>
</form>
```

:::answer
`#signup button` is (1,0,1) and `.danger` is (0,1,0): the ID wins, whatever the order. Remove the ID from the first rule, for example `.signup-form button` (0,1,1), and make the danger rule at least as specific and later: `.signup-form .danger` (0,2,0). Or keep both at one class: give the buttons a class (`.btn` and `.btn.danger`).
:::

**3. Make the links fit.** Links inside a `.callout` box (dark background, white text) come out the browser's dark blue, which is unreadable. Fix it with one declaration that keeps working if the callout's text colour changes.

:::answer
`.callout a { color: inherit; }`. The links take the callout's text colour, whatever it is, and keep their underline, so they still look like links.
:::

## Project: Specificity detective

> [!PROJECT]
> Here's a page with twelve conflicting rules. For each element, A to J, write down the colour you expect, with the rule that wins and why. Then run it and check every one, with DevTools for any you got wrong.
>
> Then refactor it in `~/CodingLab/html-css/h08/index.html`: no IDs in selectors, no `style` attributes, no `!important`, as few rules as possible, and every element the colour the author meant. (The author meant **B to be purple**: it's the active link.)

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Specificity detective</title>
  <style>
    /* 1 */ #menu a { color: green; }
    /* 2 */ nav a.active { color: purple; }
    /* 3 */ .menu-link { color: orange; }
    /* 4 */ a { color: blue; }
    /* 5 */ main p { color: gray; }
    /* 6 */ .lead { color: black; }
    /* 7 */ p.lead { color: brown; }
    /* 8 */ .card .title { color: teal; }
    /* 9 */ .title { color: red !important; }
    /* 10 */ article h2 { color: navy; }
    /* 11 */ .price { color: inherit; }
    /* 12 */ .note p { color: olive; }
  </style>
</head>
<body>
  <nav id="menu">
    <a class="menu-link" href="#">A: Home</a>
    <a class="menu-link active" href="#">B: Recipes</a>
  </nav>
  <main>
    <p class="lead">C: The lead paragraph.</p>
    <p>D: A plain paragraph.</p>
    <article class="card">
      <h2 class="title">E: Card title</h2>
      <h2>F: Another heading</h2>
      <p>G: Price <span class="price">£4.50</span></p>
    </article>
    <div class="note" style="color: maroon">
      <p>H: A note paragraph.</p>
      <span>I: A span in the note.</span>
    </div>
  </main>
  <p class="lead" id="footer-lead">J: A lead paragraph outside main.</p>
</body>
</html>
```

:::hint
Start with B. Its rule `nav a.active` looks specific, but count both selectors that match it: `#menu a` is (1,0,1), `nav a.active` is (0,1,2), and the ID wins. Then look at I: no rule targets that span at all.
:::

:::solution Project solution
Here's what Chrome computed, and why:

| | Colour | Why |
|---|---|---|
| A | green | `#menu a` (1,0,1) beats `.menu-link` (0,1,0) and `a` (0,0,1) |
| B | green | `#menu a` (1,0,1) beats `nav a.active` (0,1,2): one ID beats any number of classes |
| C | brown | `p.lead` (0,1,1) beats `.lead` (0,1,0) and `main p` (0,0,2) |
| D | gray | `main p` (0,0,2): the only rule |
| E | red | `!important` beats `.card .title` (0,2,0), and specificity doesn't matter |
| F | navy | `article h2` (0,0,2): the only rule |
| G | gray | `main p` (0,0,2); the price span has `color: inherit`, so it's gray too |
| H | olive | `.note p` (0,1,1) beats `main p` (0,0,2); the `div`'s maroon style attribute doesn't matter, because the `p` has its own rules |
| I | maroon | no rule matches the span, so it inherits from the `div`'s `style` attribute |
| J | brown | `p.lead` (0,1,1); `main p` doesn't match outside `main` |

The refactor gives the HTML classes instead of IDs and a `style` attribute, and uses `:where()` for the base rules, so that single classes beat them. Every element comes out the same colour as before, except B, which is now purple as intended:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Specificity detective, refactored</title>
  <style>
    /* Base: :where() keeps these at the specificity of one type selector, so any class beats them. */
    :where(.content) p { color: gray; }
    :where(.card) h2 { color: navy; }

    /* Components and states: one class each, two for a state. */
    .menu-link { color: green; }
    .menu-link.active { color: purple; }
    .lead { color: brown; }
    .card-title { color: red; }
    .note { color: maroon; }
    .note p { color: olive; }
  </style>
</head>
<body>
  <nav class="menu" aria-label="Main">
    <a class="menu-link" href="#">A: Home</a>
    <a class="menu-link active" href="#" aria-current="page">B: Recipes</a>
  </nav>
  <main class="content">
    <p class="lead">C: The lead paragraph.</p>
    <p>D: A plain paragraph.</p>
    <article class="card">
      <h2 class="card-title">E: Card title</h2>
      <h2>F: Another heading</h2>
      <p>G: Price <span class="price">£4.50</span></p>
    </article>
    <div class="note">
      <p>H: A note paragraph.</p>
      <span>I: A span in the note.</span>
    </div>
  </main>
  <p class="lead">J: A lead paragraph outside main.</p>
</body>
</html>
```

Checked in Chrome: A green, B purple, C brown, D gray, E red, F navy, G gray (and the price), H olive, I maroon, J brown. The `.price { color: inherit; }` rule is gone, because `color` inherits anyway; so is the `a` rule, which no link needed.
:::

> [!CHALLENGE]
> Add one rule to the refactored version that makes *every* link in the page turn orange on `:hover`, including the active one, without `!important`. What's the lowest specificity that works, and where in the stylesheet must it go?

## Quick reference

| Question | Answer |
|---|---|
| Which wins? | importance, then layers, then specificity, then the later rule |
| Specificity | (IDs, classes + attributes + pseudo-classes, types + pseudo-elements) |
| Counts nothing | `*`, combinators, `:where(...)` |
| `:is(...)`, `:not(...)` | count as their most specific argument |
| A `style` attribute | beats every selector |
| `!important` | beats every normal declaration; a last resort |
| Inherits | text: `color`, `font-*`, `line-height`, `text-align`, `list-style`, `visibility` |
| Doesn't inherit | boxes: `margin`, `padding`, `border`, `background`, `width`, `display` |
| Take the parent's value | `inherit` |
| The browser's default for this element | `revert` |
| As if nothing set it | `unset` |
| Form controls use the page font | `button, input, select, textarea { font: inherit; }` |

## Self-check

**Q1.** Two rules set the same property on the same element and have the same specificity. Which wins?

:::answer
The one that comes later in the stylesheet (or in a later stylesheet), unless one of them is `!important` or they're in different cascade layers.
:::

**Q2.** What's the specificity of `nav ul li.active a:hover`?

:::answer
(0,2,4): two classes-level parts (`.active` and `:hover`) and four types (`nav`, `ul`, `li`, `a`).
:::

**Q3.** Why does one ID beat twenty classes?

:::answer
Specificity is compared column by column from the left, like version numbers, not added up. (1,0,0) has more in the first column than (0,20,0), so it wins before the classes are even compared.
:::

**Q4.** A `div` has `border: 1px solid` and `color: navy`. Which of these does a paragraph inside it get, and why?

:::answer
Only the colour. `color` is a text property, which inherits; `border` is a box property, which doesn't. The paragraph would need `border: inherit` or its own rule to get a border.
:::

**Q5.** When is `:where()` more useful than `:is()`?

:::answer
When you want a rule to be easy to override. `:where()` counts as zero specificity whatever is inside it, so base or default styles written with it lose to any single class. `:is()` keeps the specificity of its strongest argument.
:::

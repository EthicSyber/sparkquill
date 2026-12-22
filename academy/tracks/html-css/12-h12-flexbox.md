---
title: "H12: Flexbox"
group: "Part 3: Layout"
summary: One-dimensional layout: flex containers and items, main and cross axes, justify-content, align-items, gap, wrapping, flex-grow, flex-shrink and flex-basis, and ordering.
decks: [web-dev]
---
## What you'll learn

- Flex containers and flex items, and the **main** and **cross** axes
- `flex-direction` and `flex-wrap`
- Aligning with `justify-content`, `align-items`, `align-self` and `align-content`
- `gap` for space between items
- What `flex-grow`, `flex-shrink` and `flex-basis` do, and what `flex: 1` really means
- The `min-width: 0` fix for flex items that won't shrink
- Patterns: centring, a navbar, the media object, a footer at the bottom
- Why `order` can confuse keyboard and screen reader users

**Flexbox** lays out items in one direction, a row or a column, and shares out the space between them. It's the tool for toolbars, navbars, buttons with icons, cards in a row, and centring anything.

## Containers and items

`display: flex` on an element makes it a **flex container**, and its direct children **flex items**. Only the children: grandchildren lay out normally, unless their parent is a flex container too.

```html run
<style>
  .row { display: flex; gap: 0.5rem; padding: 0.5rem; border: 2px dashed gray; }
  .row div { padding: 0.5rem 1rem; background: lightsteelblue; }
  .column { flex-direction: column; }
</style>
<div class="row"><div>One</div><div>Two</div><div>Three</div></div>
<p>flex-direction: column</p>
<div class="row column"><div>One</div><div>Two</div><div>Three</div></div>
```

Items line up along the **main axis**: a row from left to right by default (`flex-direction: row`), or top to bottom with `flex-direction: column`. The **cross axis** runs the other way. Everything in flexbox is named after the axes, not left, right, top and bottom, which is why the same properties work for rows and columns.

`gap` puts space *between* items, never at the ends, so you don't need margins with a special case for the last one.

## Aligning

- **`justify-content`** places items along the **main** axis: `flex-start` (the default), `center`, `flex-end`, `space-between` (first and last at the ends, the rest spread out), `space-around`, `space-evenly`.
- **`align-items`** places them along the **cross** axis: `stretch` (the default: as tall as the row), `flex-start`, `center`, `flex-end`, `baseline` (lines up the first line of text).
- **`align-self`** on one item overrides `align-items` for it.

```html run
<style>
  .row { display: flex; gap: 0.5rem; height: 5rem; margin-bottom: 0.5rem; padding: 0.25rem; border: 2px dashed gray; }
  .row div { padding: 0.25rem 0.75rem; background: lightsteelblue; }
  .a { justify-content: space-between; align-items: center; }
  .b { justify-content: center; align-items: flex-end; }
  .c { justify-content: flex-end; align-items: stretch; }
</style>
<div class="row a"><div>space-between</div><div>align-items:</div><div>center</div></div>
<div class="row b"><div>center</div><div>flex-end</div></div>
<div class="row c"><div>flex-end</div><div>stretch (the default)</div></div>
```

The last row shows why flex items are often all the same height: the default `align-items: stretch` makes every item as tall as the row.

## Wrapping

By default, flex items stay on one line, shrinking to fit and then overflowing. `flex-wrap: wrap` lets them move onto new lines:

```html run
<style>
  .tags { display: flex; flex-wrap: wrap; gap: 0.5rem; width: 16rem; padding: 0.5rem; border: 2px dashed gray; }
  .tags span { padding: 0.25rem 0.75rem; border-radius: 1rem; background: lavender; }
</style>
<div class="tags">
  <span>html</span><span>css</span><span>flexbox</span><span>layout</span>
  <span>responsive</span><span>accessibility</span>
</div>
```

The six tags wrap onto three lines in a 16rem box. `gap` takes two values, row then column, for different spacing between lines and between items. With several lines, `align-content` places the lines themselves along the cross axis.

## Growing and shrinking

Each item has three numbers, usually set together with the `flex` shorthand:

- **`flex-basis`**: the size it starts from, before space is shared out. `auto` (the default) means its `width` (or `height`, in a column), or its content's size if it has none.
- **`flex-grow`**: how many shares of any **extra** space it gets. The default `0` means none.
- **`flex-shrink`**: how many shares of any **missing** space it gives up. The default `1` means all items shrink equally, in proportion to their size.

```html run
<style>
  .row { display: flex; gap: 0.5rem; width: 30rem; margin-bottom: 0.5rem; padding: 0.25rem; border: 2px dashed gray; }
  .row div { padding: 0.25rem 0.5rem; background: lightsteelblue; }
  .grow > :nth-child(2) { flex-grow: 1; }
  .equal > * { flex: 1; }
  .auto > * { flex: auto; }
</style>
<div class="row"><div>No flex</div><div>set: as wide</div><div>as content</div></div>
<div class="row grow"><div>Fixed</div><div>flex-grow: 1 takes the rest</div><div>Fixed</div></div>
<div class="row equal"><div>flex: 1</div><div>flex: 1, with longer text</div><div>flex: 1</div></div>
<div class="row auto"><div>flex: auto</div><div>flex: auto, with longer text</div><div>flex: auto</div></div>
```

Chrome measured each row in a 30rem box:

1. With no `flex` set, the items are as wide as their content (64, 91 and 80px), and the rest of the row is empty.
2. `flex-grow: 1` on the middle item gives it all the extra space: 359px, with 52px for each of the others.
3. `flex: 1` on all three makes them **exactly equal**, 155px each, even though the middle one has more text.
4. `flex: auto` on all three gives 118, 228 and 118px: everyone gets an equal share of the *extra* space, on top of their content's size.

The difference between 3 and 4 is the basis. `flex: 1` is short for `1 1 0%`: every item starts from zero, so all the space is shared out equally. `flex: auto` is `1 1 auto`: items start from their content size, and only what's left over is shared. Use `flex: 1` for equal columns, `flex: auto` for items that should grow from their natural size. `flex: none` (`0 0 auto`) stops an item growing or shrinking at all.

### When an item won't shrink

A flex item won't shrink below the width of its content by default (its minimum width is `auto`, meaning "the content's minimum size"). That's usually right: it stops text being crushed. But it breaks one common layout:

```html run
<style>
  .file { display: flex; gap: 0.5rem; align-items: center; width: 18rem; padding: 0.5rem; border: 1px solid gray; margin-bottom: 0.5rem; }
  .file .name { margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .file .size { margin: 0; color: dimgray; font-size: 0.875rem; }
  .fixed .info { min-width: 0; }      /* let this flex item shrink below its content's width */
</style>
<div class="file">
  <span>📄</span>
  <div class="info"><p class="name">quarterly-financial-report-final-version-2-really-final.pdf</p><p class="size">2.4 MB</p></div>
</div>
<div class="file fixed">
  <span>📄</span>
  <div class="info"><p class="name">quarterly-financial-report-final-version-2-really-final.pdf</p><p class="size">2.4 MB</p></div>
</div>
```

Both file names have `text-overflow: ellipsis`. In the first row, the `.info` item refused to shrink below its 365px of content, the row overflowed its 304px box to 401px, and there was nothing for the ellipsis to cut. In the second, `min-width: 0` on `.info` let it shrink to 260px, and the name ends in "...". When text overflows a flex layout, look for an item that needs `min-width: 0` (or `min-height: 0` in a column).

## Patterns

**Centring**, both ways, the job flexbox made easy:

```html run
<style>
  .center { display: flex; justify-content: center; align-items: center; height: 8rem; border: 2px dashed gray; }
  .center p { margin: 0; padding: 0.5rem 1rem; background: khaki; }
</style>
<div class="center"><p>Centred both ways</p></div>
```

**The media object**: something fixed on one side, text on the other. `flex: none` stops the avatar from being squeezed when the text is long:

```html run
<style>
  .media { display: flex; gap: 1rem; align-items: flex-start; max-width: 32rem; }
  .media .avatar { flex: none; width: 3rem; height: 3rem; border-radius: 50%; background: teal; }
  .media p { margin: 0; }
</style>
<div class="media">
  <div class="avatar"></div>
  <div>
    <p><strong>Sam Okafor</strong></p>
    <p>The media object: something fixed on one side, text on the other. The avatar never
      shrinks, and the text wraps beside it instead of underneath.</p>
  </div>
</div>
```

**A footer at the bottom**, however short the page: make the page a column, and let the main part grow.

```html run
<style>
  .page { display: flex; flex-direction: column; min-height: 16rem; border: 2px dashed gray; }
  .page header, .page footer { padding: 0.5rem; background: lightsteelblue; }
  .page main { flex: 1; padding: 0.5rem; }
</style>
<div class="page">
  <header>Header</header>
  <main>Only a little content, but the footer still sits at the bottom.</main>
  <footer>Footer</footer>
</div>
```

The footer ended 2px from the bottom of the 16rem box: exactly the box's border. On a real page, use `min-height: 100vh` (or `100dvh`) on `body`.

**Pushing one item away**: `margin-left: auto` on a flex item takes all the free space to its left (practice 1). Auto margins in flexbox absorb free space, which is also how the pricing cards' buttons reach the bottom of each card in the project.

## `order`, and why to be careful

`order` changes the order items are *drawn* in, without changing the HTML. Items have `order: 0` by default and are drawn from lowest to highest. `flex-direction: row-reverse` and `column-reverse` reverse the drawing order too.

```html run
<style>
  .row { display: flex; gap: 0.5rem; }
  .row a { padding: 0.5rem 1rem; background: lightsteelblue; }
  .row a:first-child { order: 3; }
</style>
<nav class="row" aria-label="Order demo">
  <a href="#one">One</a>
  <a href="#two">Two</a>
  <a href="#three">Three</a>
</nav>
<p>"One" is drawn last, but it's still first in the HTML: press Tab in the preview, and focus
  goes to it first, on the right, then jumps back to the left.</p>
```

The trap: keyboard focus and screen readers follow the **HTML** order. In Chrome, pressing Tab went to "One" first, drawn on the right at 154px, then jumped back to "Two" at 8px and "Three" at 76px. Someone using a keyboard sees focus bounce around the page. Only reorder things that aren't interactive and don't change the meaning (practice 3); otherwise, change the HTML.

## Practice

**1. Sign in on the right.** In a navbar of four links, put the first three on the left and "Sign in" at the far right, with one CSS rule beyond `display: flex`.

:::hint
An auto margin on a flex item takes all the free space on that side.
:::

:::solution
```html run
<style>
  .bar { display: flex; gap: 1rem; align-items: center; padding: 0.5rem 1rem; background: #1e293b; }
  .bar a { color: white; }
  .bar .sign-in { margin-left: auto; }   /* takes all the free space on its left */
</style>
<nav class="bar" aria-label="Practice">
  <a href="#home">Home</a>
  <a href="#notes">Notes</a>
  <a href="#help">Help</a>
  <a class="sign-in" href="#sign-in">Sign in</a>
</nav>
```

"Help" ends at 164px and "Sign in" starts at 730px, flush with the right padding. It's also a better choice than `justify-content: space-between`, which would spread the first three links apart too.
:::

**2. Why no "..."?** A file name inside a flex item has `white-space: nowrap; overflow: hidden; text-overflow: ellipsis;` but it pushes the layout wider instead of being cut. Why, and what's the fix?

:::answer
The flex item holding the name has the default `min-width: auto`, so it won't shrink below its content: the whole name. The item never gets narrower than the text, so there's nothing to cut. `min-width: 0` on that item lets it shrink, and then the name's own `overflow: hidden` cuts it with "...". (If the `overflow: hidden` element *is* the flex item, it works without the fix: an item with `overflow` other than `visible` has a minimum width of 0 already.)
:::

**3. Picture first, title first.** A card shows a picture above its title, but screen reader users should hear the title before the picture's description. How do you draw them in one order and read them in the other, safely?

:::solution
Put the title first in the HTML, and draw the picture first with `order: -1`:

```html run
<style>
  .card { display: flex; flex-direction: column; max-width: 16rem; border: 1px solid gray; padding: 0.75rem; }
  .card h1 { font-size: 1.25rem; margin: 0.5rem 0 0; }
  .card .picture { order: -1; height: 6rem; background: lightseagreen; }   /* drawn first, read after */
  .card p { margin: 0.25rem 0 0; }
</style>
<article class="card">
  <h1>Rock pools</h1>
  <p>What lives where the tide goes out.</p>
  <div class="picture" role="img" aria-label="A rock pool"></div>
</article>
```

Chrome drew the picture at the top (21px), above the title (125px). It's safe here because the picture can't be focused, so keyboard order isn't affected, and reading the title first is what the HTML order says.
:::

## Project: Responsive navbar and pricing cards

> [!PROJECT]
> In `~/CodingLab/html-css/h12/index.html`, build a pricing page:
> 1. A navbar: the logo on the left, four links on the right, vertically centred. On a narrow screen, the links wrap below the logo instead of overflowing.
> 2. Three pricing cards side by side, each with a name, a price, a list of features and a button. The cards have **equal heights**, and the **buttons line up at the bottom**, however many features each plan has.
> 3. On narrow screens, the cards stack.
> 4. One card is "featured", with a stronger border, without moving anything.

:::hint
Two flex containers inside each other: the row of cards, and each card as a column. An auto margin on the button pushes it to the bottom of its card. For a border that doesn't change the size, look back at outlines in H9, or try `box-shadow`.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lantern Notes: pricing</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; line-height: 1.5; color: #1f2937; background: #f8fafc; }
    a { color: inherit; }

    /* The navbar: logo on the left, links on the right; wraps when there isn't room. */
    .navbar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem 1.5rem;
      padding: 0.75rem 1.25rem;
      background: #1e293b;
      color: white;
    }
    .logo { font-weight: 800; font-size: 1.25rem; text-decoration: none; }
    .nav-links {
      display: flex;
      flex-wrap: wrap;
      gap: 0.25rem 1rem;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .nav-links a { display: block; padding: 0.25rem 0; text-decoration: none; }
    .nav-links a:hover, .nav-links a[aria-current="page"] { text-decoration: underline; text-underline-offset: 0.3em; }

    main { max-width: 64rem; margin-inline: auto; padding: 2rem 1.25rem; }
    h1 { text-align: center; margin: 0 0 2rem; }

    /* Three plans side by side when there's room, wrapping when there isn't. */
    .plans {
      display: flex;
      flex-wrap: wrap;
      gap: 1.25rem;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .plan {
      flex: 1 1 15rem;               /* start at 15rem, share the extra space equally */
      display: flex;                 /* a column inside each card... */
      flex-direction: column;
      padding: 1.5rem;
      border: 1px solid #cbd5e1;
      border-radius: 0.75rem;
      background: white;
    }
    .plan h2 { margin: 0; font-size: 1.25rem; }
    .price { margin: 0.25rem 0 1rem; font-size: 2rem; font-weight: 800; }
    .price small { font-size: 1rem; font-weight: 400; color: #475569; }
    .plan ul { margin: 0 0 1.5rem; padding-left: 1.25rem; }
    .plan .button {
      margin-top: auto;              /* ...so the button takes all the space above it: bottom-aligned */
      display: block;
      padding: 0.65rem 1rem;
      border-radius: 0.5rem;
      background: #0f766e;
      color: white;
      font-weight: 600;
      text-align: center;
      text-decoration: none;
    }
    .plan.featured { border-color: #0f766e; box-shadow: 0 0 0 1px #0f766e; }   /* looks 2px, takes 1px */
  </style>
</head>
<body>
  <header class="navbar">
    <a class="logo" href="#top">Lantern Notes</a>
    <nav aria-label="Main">
      <ul class="nav-links">
        <li><a href="#features">Features</a></li>
        <li><a href="#pricing" aria-current="page">Pricing</a></li>
        <li><a href="#help">Help</a></li>
        <li><a href="#sign-in">Sign in</a></li>
      </ul>
    </nav>
  </header>

  <main id="pricing">
    <h1>Pick a plan</h1>
    <ul class="plans">
      <li class="plan">
        <h2>Free</h2>
        <p class="price">$0 <small>a month</small></p>
        <ul>
          <li>100 notes</li>
          <li>One device</li>
        </ul>
        <a class="button" href="#sign-up-free">Start free</a>
      </li>
      <li class="plan featured">
        <h2>Personal</h2>
        <p class="price">$4 <small>a month</small></p>
        <ul>
          <li>Unlimited notes</li>
          <li>All your devices</li>
          <li>Search inside photos and PDFs</li>
          <li>Version history for a year</li>
        </ul>
        <a class="button" href="#sign-up-personal">Choose Personal</a>
      </li>
      <li class="plan">
        <h2>Team</h2>
        <p class="price">$9 <small>a person, a month</small></p>
        <ul>
          <li>Everything in Personal</li>
          <li>Shared notebooks</li>
          <li>Admin controls</li>
        </ul>
        <a class="button" href="#sign-up-team">Choose Team</a>
      </li>
    </ul>
  </main>
</body>
</html>
```

Checked in Chrome:

- **1000px:** the links are on the same line as the logo. The cards are 307px wide and 313px tall, all three, and the three buttons' tops are all at 411px.
- **640px:** two cards fit on the first line. The third wraps onto its own line and grows to 600px wide, because `flex-grow` shares that line's space with nobody. That's flexbox working as designed: it lays out each line on its own. Grid, next module, can keep the columns the same.
- **360px:** the links wrap below the logo, the cards stack at 320px wide, and the page never scrolls sideways.

The first version gave the featured card `border: 2px`, and its button sat 1px higher than the others (436px against 437px), because the thicker border took 1px more space. `box-shadow: 0 0 0 1px` draws the extra pixel outside the box, so the three buttons line up exactly.
:::

> [!CHALLENGE]
> Add a "Monthly / Yearly" switch above the cards, made of two buttons joined into one pill shape, centred, with the selected one highlighted. Use flexbox for the switch, and make sure it's still usable with the keyboard alone.

## Quick reference

| You want | Write |
|---|---|
| Items in a row | `display: flex` on the parent |
| Items in a column | `flex-direction: column` |
| Space between items | `gap: 1rem` (row and column: `gap: 0.5rem 1rem`) |
| Wrap onto new lines | `flex-wrap: wrap` |
| Spread along the row | `justify-content: space-between` |
| Centre both ways | `justify-content: center; align-items: center;` |
| Equal columns | `flex: 1` on each item |
| Grow from natural size | `flex: auto` |
| Never grow or shrink | `flex: none` |
| Start at a size, then share | `flex: 1 1 15rem` |
| Push one item to the end | `margin-left: auto` (or `margin-top: auto` in a column) |
| Let an item shrink below its content | `min-width: 0` |
| Draw in another order (carefully) | `order: -1` |

## Self-check

**1.** Which property aligns items along the main axis, and which along the cross axis?

:::answer
`justify-content` for the main axis; `align-items` (and `align-self` for one item) for the cross axis.
:::

**2.** What's the difference between `flex: 1` and `flex: auto`?

:::answer
`flex: 1` starts every item from a basis of 0, so all the space is shared equally and the items end up the same size. `flex: auto` starts from each item's content size and shares only the extra space, so bigger content stays bigger.
:::

**3.** Why are flex items in a row often the same height?

:::answer
The default `align-items: stretch` stretches every item to the height of the row (the cross axis).
:::

**4.** Text in a flex item overflows instead of being cut with an ellipsis. What do you check?

:::answer
Whether the flex item holding it needs `min-width: 0`. By default flex items won't shrink below their content's minimum size.
:::

**5.** Why can `order` be a problem?

:::answer
It changes what's drawn, not the HTML order that keyboard focus and screen readers follow, so focus can jump around the screen and the reading order can differ from what's seen.
:::

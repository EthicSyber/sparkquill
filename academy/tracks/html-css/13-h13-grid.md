---
title: "H13: Grid"
group: "Part 3: Layout"
summary: Two-dimensional layout: grid-template-columns and rows, fr, repeat, minmax, auto-fill vs auto-fit, line placement, named areas, subgrid, and choosing grid or flexbox.
decks: [web-dev]
---
## What you'll learn

- Grid containers, **tracks**, **lines** and **cells**
- `grid-template-columns` and rows, the `fr` unit, `repeat()` and `minmax()`
- Placing items by line numbers and spans
- Page layouts with named `grid-template-areas`
- Card grids that fit any width with `repeat(auto-fit, minmax(...))`, and no media queries
- `subgrid`, to line up content across cards
- Grid or flexbox? A practical rule
- The DevTools grid overlay

Flexbox (H12) lays things out in one direction. **Grid** lays them out in two at once: rows *and* columns, with items lined up both ways. It's the tool for page layouts, card grids, galleries and forms.

## Tracks, lines and cells

`display: grid` makes a **grid container**, and `grid-template-columns` defines its columns. Each column (or row) is a **track**; tracks are separated by numbered **lines**; one row crossed with one column is a **cell**. Items fill the cells in order, one per cell, starting new rows as needed.

```html run
<style>
  .grid { display: grid; grid-template-columns: 8rem 1fr 2fr; gap: 0.5rem; width: 36rem; }
  .grid div { padding: 0.5rem; background: lightsteelblue; }
</style>
<div class="grid">
  <div>8rem</div><div>1fr</div><div>2fr</div>
  <div>row 2</div><div>row 2</div><div>row 2, with more text that wraps onto two lines</div>
</div>
```

**`fr`** is a fraction of the *free* space: what's left after fixed tracks and gaps. In a 36rem (576px) grid, Chrome made the columns 128px (8rem), 144px and 288px: the 432px left after the first column and the two gaps, split 1 to 2. Rows are as tall as their tallest item, and every cell in a row shares that height, so the second row lines up.

**In DevTools:** in the Elements panel, a grid container has a small `grid` badge. Click it to draw the grid's lines over the page, with line numbers and track sizes. The **Layout** pane has the same switch for every grid on the page, and options to show area names.

## `repeat()` and `minmax()`

`repeat(4, 1fr)` is four equal columns. `minmax(min, max)` sets a range: at least `min`, at most `max`.

```html run
<style>
  .grid { display: grid; grid-template-columns: repeat(4, minmax(5rem, 1fr)); gap: 0.5rem; }
  .grid div { padding: 0.5rem; background: lavender; }
</style>
<div class="grid">
  <div>1</div><div>2</div><div>3</div><div>4</div>
  <div>5</div><div>6</div>
</div>
```

At 800px wide, each column is 190px. But in a 320px window, the four columns can't go below their 5rem (80px) minimum: 4 × 80 plus gaps is 344px, and the page scrolls sideways (Chrome measured it at 352px wide). A fixed number of columns doesn't adapt; practice 3 fixes this one.

`grid-auto-rows` sets the height of rows that grid makes as it needs them (rows you didn't list in `grid-template-rows`).

## Placing items

Items can be placed by line numbers. `grid-column: 1 / 3` runs from line 1 to line 3 (two columns). Negative numbers count from the end, so `1 / -1` is "the whole width". `span 2` means "two tracks, starting wherever you'd have gone":

```html run
<style>
  .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.5rem; }
  .grid div { padding: 0.5rem; background: lightsteelblue; }
  .wide { grid-column: 1 / -1; background: khaki !important; }   /* from the first line to the last */
  .two { grid-column: span 2; background: lightpink !important; }
  .tall { grid-row: span 2; background: palegreen !important; }
</style>
<div class="grid">
  <div class="wide">grid-column: 1 / -1</div>
  <div class="tall">grid-row: span 2</div>
  <div class="two">grid-column: span 2</div>
  <div>a</div>
  <div>b</div><div>c</div><div>d</div>
</div>
```

Items you don't place fill the gaps left over, in order. As with `order` in flexbox (H12), placing items away from their HTML order changes what's drawn, not what's read: keep the HTML order meaningful.

## Named areas

For page layouts, you can draw the layout as text. `grid-template-areas` names each cell, one string per row, and `grid-area` puts an item in a named area:

```html run
<style>
  .page {
    display: grid;
    grid-template-columns: 10rem 1fr;
    grid-template-rows: auto 1fr auto;
    grid-template-areas:
      "header header"
      "nav    main"
      "footer footer";
    gap: 0.5rem;
    min-height: 16rem;
  }
  .page > * { padding: 0.5rem; background: lightsteelblue; }
  .page header { grid-area: header; }
  .page nav    { grid-area: nav; }
  .page main   { grid-area: main; background: white; border: 1px dashed gray; }
  .page footer { grid-area: footer; }
</style>
<div class="page">
  <header>header</header>
  <nav aria-label="Demo">nav</nav>
  <main>main: the only area that grows</main>
  <footer>footer</footer>
</div>
```

The picture in the CSS *is* the layout: header across the top, nav beside main, footer across the bottom. To change the layout on a different screen size, redraw the picture in a media query (H14), without touching the HTML. Every area must be a rectangle, and a `.` marks an empty cell.

## Card grids without media queries

The most useful line in grid: **as many columns as fit, each at least a minimum width**.

```css
grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
```

`repeat(auto-fill, ...)` and `repeat(auto-fit, ...)` work out how many tracks fit. They differ when there are fewer items than columns:

```html run
<style>
  .grid { display: grid; gap: 0.5rem; margin-bottom: 1rem; padding: 0.25rem; border: 2px dashed gray; }
  .fill { grid-template-columns: repeat(auto-fill, minmax(8rem, 1fr)); }
  .fit  { grid-template-columns: repeat(auto-fit, minmax(8rem, 1fr)); }
  .grid div { padding: 0.5rem; background: lightsteelblue; }
</style>
<p>auto-fill: keeps empty columns</p>
<div class="grid fill"><div>1</div><div>2</div></div>
<p>auto-fit: empty columns collapse, and the items stretch</p>
<div class="grid fit"><div>1</div><div>2</div></div>
```

In a 784px-wide space, both made room for five 8rem columns. **`auto-fill`** kept all five: two items at 148px, and three empty columns. **`auto-fit`** collapsed the empty columns to 0px, and the two items stretched to 382px each. Use `auto-fit` when items should fill the row; `auto-fill` when they should keep the same size whether there are two or twenty.

One more guard: in a container narrower than the minimum, `minmax(14rem, 1fr)` still makes a 14rem column, and overflows. `minmax(min(14rem, 100%), 1fr)` uses the container's width when that's smaller. At 240px wide, the project's dashboard overflowed to 272px without it, and fitted with it.

## `subgrid`

Cards in a grid row are the same height, but each lays out its *own* insides, so titles of different lengths push the rest out of line. **`subgrid`** makes an item use its parent's tracks for its own children:

```html run
<style>
  .cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
  .card { display: grid; gap: 0.5rem; padding: 0.75rem; border: 1px solid gray; }
  .card h1 { margin: 0; font-size: 1.1rem; }
  .card p { margin: 0; }
  .sub .card { grid-row: span 3; grid-template-rows: subgrid; }   /* the card's rows are the grid's rows */
</style>
<p>Without subgrid: each card lays out its own rows.</p>
<div class="cards">
  <article class="card"><h1>Short</h1><p>One line.</p><a href="#a">Open</a></article>
  <article class="card"><h1>A much longer title that wraps</h1><p>Two lines of text in this card's body.</p><a href="#b">Open</a></article>
  <article class="card"><h1>Medium title</h1><p>Text.</p><a href="#c">Open</a></article>
</div>
<p>With subgrid: titles, text and links line up across the cards.</p>
<div class="cards sub">
  <article class="card"><h1>Short</h1><p>One line.</p><a href="#d">Open</a></article>
  <article class="card"><h1>A much longer title that wraps</h1><p>Two lines of text in this card's body.</p><a href="#e">Open</a></article>
  <article class="card"><h1>Medium title</h1><p>Text.</p><a href="#f">Open</a></article>
</div>
```

Each card spans three rows of the outer grid (`grid-row: span 3`) and uses them as its own (`grid-template-rows: subgrid`). Without subgrid, the three "Open" links sat at 144px, 157px and 144px from the top. With it, all three are at 345px: every title row is as tall as the longest title.

## Grid or flexbox?

Both do a lot of the same things. A rule that works:

- **Flexbox** when you're laying out items **in one direction**, and their content should decide their size: a navbar, a row of buttons, a tag list, a media object.
- **Grid** when you want items **lined up in two directions**, and the layout should decide their size: a page, a card grid, a gallery, a form with labels and inputs in columns.

They nest freely: a grid of cards, each a flex column; a grid page with a flex navbar. H12's pricing cards are a case for grid: at 640px, flexbox stretched the third card across a line of its own, where a grid would have kept it one column wide.

## Practice

**1. A featured photo.** Make a 4-column gallery with 5rem rows, where the first photo takes up two columns and two rows, and the others fill in around it.

:::hint
`grid-column: span 2` and `grid-row: span 2` on the first item.
:::

:::solution
```html run
<style>
  .gallery { display: grid; grid-template-columns: repeat(4, 1fr); grid-auto-rows: 5rem; gap: 0.5rem; }
  .gallery div { background: lightseagreen; color: white; padding: 0.25rem 0.5rem; }
  .gallery .feature { grid-column: span 2; grid-row: span 2; background: teal; }
</style>
<div class="gallery">
  <div class="feature">Featured</div>
  <div>2</div><div>3</div><div>4</div><div>5</div><div>6</div><div>7</div>
</div>
```

At 600px wide, the featured item is 288 × 168px (two 140px columns plus a gap, two 80px rows plus a gap). Items 2 to 5 fill the two cells beside it in each of its rows, and 6 and 7 start the next row.
:::

**2. Which one?** For each, would you reach for grid or flexbox first? (a) A toolbar of buttons; (b) a photo gallery; (c) a sign-up form with labels in one column and inputs in another; (d) a site header with a logo and links.

:::answer
(a) **Flexbox**: one row, buttons sized by their content. (b) **Grid**: rows and columns lined up. (c) **Grid**: two columns that line up across every row, which flexbox can't do across separate rows. (d) **Flexbox**: one row, logo at one end, links at the other.
:::

**3. Four columns that don't overflow.** Change the `repeat(4, minmax(5rem, 1fr))` example so that it never scrolls sideways, using as many 5rem-or-wider columns as fit.

:::solution
```html run
<style>
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(5rem, 1fr)); gap: 0.5rem; }
  .grid div { padding: 0.5rem; background: lavender; }
</style>
<div class="grid">
  <div>1</div><div>2</div><div>3</div><div>4</div>
  <div>5</div><div>6</div>
</div>
```

At 320px wide: 3 columns, and the page is 320px wide. At 800px: 9 columns (with the six items in the first six; `auto-fill` keeps the rest empty).
:::

## Project: Dashboard layout

> [!PROJECT]
> In `~/CodingLab/html-css/h13/index.html`, build a dashboard:
> 1. A page made with **named areas**: header, sidebar, main and footer. On small screens, everything stacks in one column; on wider ones, the sidebar sits beside the main area. The footer stays at the bottom of the window on short pages.
> 2. In the main area, a grid of eight cards that goes from **one column on a phone to four on a wide screen**, without a media query.
> 3. In each card: a name, a reading and a note, lined up across each row of cards with **subgrid**, however long the names are.
> 4. Nothing scrolls sideways, down to 240px.

:::hint
The page needs one media query to move the sidebar (H14 covers them properly). The cards need `auto-fit`, `minmax()` and the `min()` guard. Use the DevTools grid overlay to see what's happening.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Garden sensors: dashboard</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; line-height: 1.5; color: #1f2937; background: #f1f5f9; }

    /* The page: one column on small screens... */
    .shell {
      display: grid;
      grid-template-areas:
        "header"
        "sidebar"
        "main"
        "footer";
      grid-template-rows: auto auto 1fr auto;
      min-height: 100vh;
      max-width: 80rem;
      margin-inline: auto;
    }
    /* ...and a sidebar beside the main area once there's room (media queries: H14). */
    @media (min-width: 48rem) {
      .shell {
        grid-template-columns: 14rem 1fr;
        grid-template-rows: auto 1fr auto;
        grid-template-areas:
          "header  header"
          "sidebar main"
          "footer  footer";
      }
    }

    .shell > header { grid-area: header; padding: 1rem 1.5rem; background: #14532d; color: white; }
    .shell > header h1 { margin: 0; font-size: 1.25rem; }
    .sidebar { grid-area: sidebar; padding: 1rem 1.5rem; background: #e2e8f0; }
    .sidebar ul { margin: 0; padding: 0; list-style: none; display: grid; gap: 0.25rem; }
    .sidebar a { color: inherit; }
    main { grid-area: main; padding: 1.5rem; }
    main h2 { margin: 0 0 1rem; font-size: 1.1rem; }
    .shell > footer { grid-area: footer; padding: 0.75rem 1.5rem; background: #e2e8f0; font-size: 0.875rem; }

    /* The cards: as many 14rem-or-wider columns as fit. No media queries. */
    .cards {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr));
      gap: 1rem;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .card {
      display: grid;
      grid-row: span 3;
      grid-template-rows: subgrid;     /* name, reading and note line up across a row of cards */
      gap: 0.25rem;
      padding: 1rem;
      border: 1px solid #cbd5e1;
      border-radius: 0.5rem;
      background: white;
    }
    .card h3 { margin: 0; font-size: 1rem; }
    .reading { margin: 0; font-size: 2rem; font-weight: 700; line-height: 1.1; }
    .note { margin: 0; font-size: 0.875rem; color: #475569; }
    .card.alert { border-color: #b91c1c; box-shadow: 0 0 0 1px #b91c1c; }
  </style>
</head>
<body>
  <div class="shell">
    <header><h1>Garden sensors</h1></header>

    <nav class="sidebar" aria-label="Sections">
      <ul>
        <li><a href="#now" aria-current="page">Now</a></li>
        <li><a href="#history">History</a></li>
        <li><a href="#alerts">Alerts</a></li>
        <li><a href="#settings">Settings</a></li>
      </ul>
    </nav>

    <main id="now">
      <h2>Readings now</h2>
      <ul class="cards">
        <li class="card"><h3>Greenhouse temperature</h3><p class="reading">24.5 °C</p><p class="note">Steady for 2 hours</p></li>
        <li class="card"><h3>Soil moisture, vegetable bed</h3><p class="reading">41%</p><p class="note">Watered at 07:00</p></li>
        <li class="card alert"><h3>Soil moisture, pots by the back door</h3><p class="reading">12%</p><p class="note">Below 20%: needs water</p></li>
        <li class="card"><h3>Rain today</h3><p class="reading">3.2 mm</p><p class="note">Light showers this morning</p></li>
        <li class="card"><h3>Light</h3><p class="reading">18,400 lx</p><p class="note">Bright cloud</p></li>
        <li class="card"><h3>Water butt</h3><p class="reading">65%</p><p class="note">About 130 litres</p></li>
        <li class="card"><h3>Wind</h3><p class="reading">11 km/h</p><p class="note">From the south-west</p></li>
        <li class="card"><h3>Shed temperature</h3><p class="reading">9.8 °C</p><p class="note">Frost-free</p></li>
      </ul>
    </main>

    <footer>Sensor data is made up for this lesson.</footer>
  </div>
</body>
</html>
```

Checked in Chrome at five widths:

| Width | Card columns | Sidebar | Readings in each row |
|---|---|---|---|
| 320px | 1 | above the main area | (one card per row) |
| 600px | 2 | above the main area | lined up |
| 800px | 2 | beside the main area | lined up |
| 1100px | 3 | beside | lined up |
| 1600px | 4 | beside | lined up: all four at 197px, even with the two-line names |

The `.shell` is at most 80rem wide, which is what keeps the cards at four columns on very wide screens. The footer ends exactly at the bottom of the window whenever the page is shorter than the window, and at 240px nothing overflows.
:::

> [!CHALLENGE]
> Make the alert card span two columns when the grid has three or more, and one column otherwise. Try `grid-column: span 2` first, and see what it does to a one-column grid at 320px. A grid can't ask how many columns it has, but a container query on the card list can ask how wide it is: H14 shows how.

## Quick reference

| You want | Write |
|---|---|
| A grid | `display: grid` |
| Columns | `grid-template-columns: 12rem 1fr 2fr` |
| Equal columns | `repeat(3, 1fr)` |
| A size range | `minmax(8rem, 1fr)` |
| As many columns as fit, stretching | `repeat(auto-fit, minmax(min(14rem, 100%), 1fr))` |
| As many columns as fit, same size | `repeat(auto-fill, minmax(14rem, 1fr))` |
| Height of rows grid adds | `grid-auto-rows: 5rem` |
| Gaps | `gap: 1rem` (or `row-gap`, `column-gap`) |
| The whole width | `grid-column: 1 / -1` |
| Two cells wide | `grid-column: span 2` |
| A layout as a picture | `grid-template-areas: "header header" "nav main";` and `grid-area: header` |
| Children on the parent's tracks | `grid-row: span 3; grid-template-rows: subgrid;` |

## Self-check

**1.** What does `fr` divide up?

:::answer
The free space in the grid: what's left after fixed-size tracks and gaps have been taken out.
:::

**2.** What's the difference between `auto-fill` and `auto-fit`?

:::answer
Both create as many tracks as fit. With fewer items than tracks, `auto-fill` keeps the empty tracks (items stay their minimum-ish size), while `auto-fit` collapses them, so the items stretch to fill the row.
:::

**3.** Why use `minmax(min(14rem, 100%), 1fr)` instead of `minmax(14rem, 1fr)`?

:::answer
In a container narrower than 14rem, the plain version still makes a 14rem column, which overflows. `min(14rem, 100%)` uses the container's width when that's smaller.
:::

**4.** What problem does `subgrid` solve for cards?

:::answer
Cards in a row are the same height, but each lays out its own content, so different-length titles push the rest out of line. With subgrid, the cards' children use the outer grid's rows, so titles, text and buttons line up across all the cards.
:::

**5.** When would you choose flexbox over grid?

:::answer
For items in one direction whose content should decide their size, like a navbar, toolbar or tag list. Grid is for lining things up in two directions, where the layout decides the sizes.
:::

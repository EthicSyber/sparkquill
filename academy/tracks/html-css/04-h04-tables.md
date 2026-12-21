---
title: "H4: Tables"
group: "Part 1: HTML foundations"
summary: Tabular data with table, caption, thead, tbody, tfoot, th scope, colspan and rowspan, and why tables are never for layout.
decks: [web-dev]
---
## What you'll learn

- When a table is right (data with rows and columns) and when it isn't (layout)
- `table`, `caption`, `thead`, `tbody`, `tfoot`, `tr`, `th` and `td`
- Header cells with `scope="col"` and `scope="row"`, so screen readers can announce them
- `colspan` and `rowspan`, and keeping complex tables readable
- Numbers in tables: alignment, and units in the headers
- Wide tables on small screens

## When to use a table

A table is for **data with two dimensions**: every row is one thing (a team, a month, a product) and every column is one property of it (points, income, price). If you could sensibly put it in a spreadsheet, a table is right.

Tables are **not** for layout. In the early web, whole pages were built from invisible tables to put a menu beside the content. Don't: a screen reader announces "table, 3 columns, 12 rows" and reads your page cell by cell, it falls apart on phones, and CSS Grid and Flexbox (H12, H13) do layout properly.

## A first table

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    table { border-collapse: collapse; }
    th, td { border: 1px solid #999; padding: 0.3rem 0.6rem; }
  </style>
</head>
<body>
  <table>
    <caption>Opening hours</caption>
    <thead>
      <tr>
        <th scope="col">Day</th>
        <th scope="col">Opens</th>
        <th scope="col">Closes</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <th scope="row">Monday to Friday</th>
        <td>09:00</td>
        <td>17:30</td>
      </tr>
      <tr>
        <th scope="row">Saturday</th>
        <td>10:00</td>
        <td>16:00</td>
      </tr>
      <tr>
        <th scope="row">Sunday</th>
        <td colspan="2">Closed</td>
      </tr>
    </tbody>
  </table>
</body>
</html>
```

The pieces:

| Element | Meaning |
|---|---|
| `table` | the whole table |
| `caption` | its title: the first child of `table`, and what a screen reader announces first |
| `thead`, `tbody`, `tfoot` | the header rows, the data rows, and summary rows such as totals |
| `tr` | a table row |
| `th` | a **header** cell: it labels other cells |
| `td` | a **data** cell |

Without the CSS, a table has no borders at all; that's styling, not HTML. `border-collapse: collapse` merges the double borders between cells into one line.

## Header cells and `scope`

A sighted reader finds "Saturday, closes" by looking along the row and up the column. A screen reader user can't, so the browser has to work out which headers belong to each cell. `scope` says which way a header points:

- `<th scope="col">` labels the cells **below** it;
- `<th scope="row">` labels the cells **to its right**.

Now, when a screen reader user moves to the cell "16:00", it can announce "Saturday, Closes, 16:00". Give every table a header row, use `th` for the first cell of each row when it names the row, and add `scope` to every `th`.

> [!HINT]
> Use `th` because a cell *is* a header, never because you want bold, centred text. That's what CSS is for. Likewise, don't use `td` for a header just because you want it to look plain.

## Merging cells: `colspan` and `rowspan`

`colspan="2"` makes a cell two columns wide, as "Closed" is above. `rowspan` makes a cell taller. A header can also span columns to group them:

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    table { border-collapse: collapse; }
    th, td { border: 1px solid #999; padding: 0.3rem 0.6rem; }
    td { text-align: right; font-variant-numeric: tabular-nums; }
  </style>
</head>
<body>
  <table>
    <caption>Rainfall (mm), first half of 2026</caption>
    <thead>
      <tr>
        <td></td>
        <th scope="colgroup" colspan="3">Winter and spring</th>
        <th scope="colgroup" colspan="3">Summer</th>
      </tr>
      <tr>
        <th scope="col">City</th>
        <th scope="col">Jan</th><th scope="col">Feb</th><th scope="col">Mar</th>
        <th scope="col">Apr</th><th scope="col">May</th><th scope="col">Jun</th>
      </tr>
    </thead>
    <tbody>
      <tr><th scope="row">Lisbon</th><td>99</td><td>88</td><td>62</td><td>65</td><td>45</td><td>13</td></tr>
      <tr><th scope="row">Seattle</th><td>142</td><td>105</td><td>96</td><td>73</td><td>51</td><td>40</td></tr>
    </tbody>
  </table>
</body>
</html>
```

(Yes, April isn't summer. The grouping is there to show the syntax.) `scope="colgroup"` says the header covers a group of columns. The empty top-left cell is a `td`, because it labels nothing.

> [!PITFALL]
> Every row must add up to the same number of columns, counting each `colspan` and any `rowspan` from rows above. Get it wrong and cells shift sideways in ways that are hard to spot. Count them, and look at the table in the browser after every change. If a table needs many merged cells, consider whether it's really two simpler tables.

## Numbers in tables

Tables of numbers are easier to read when:

- **numbers are right-aligned**, so units line up under units and tens under tens (`text-align: right` on those cells);
- digits all have the same width: `font-variant-numeric: tabular-nums` makes "111" and "888" equally wide, even in fonts where they normally aren't;
- **units are in the header**, not repeated in every cell: "Rainfall (mm)", "Price (€)";
- totals and averages go in a `tfoot` row.

## Wide tables on small screens

A table with eight columns doesn't fit on a phone. The simplest fix that keeps the table a table is a scrolling wrapper:

```html
<div class="table-scroll" role="region" aria-labelledby="results-caption" tabindex="0">
  <table>
    <caption id="results-caption">Season results</caption>
    …
  </table>
</div>
```

```css
.table-scroll { overflow-x: auto; }
```

`tabindex="0"` lets keyboard users focus the region and scroll it with the arrow keys, and `role="region"` with a label tells screen readers what it is. H14 has more ways to make tables responsive.

## Practice

**1.** Write a table of three products with their price and stock, a caption, a header row and row headers.

:::solution
```html
<table>
  <caption>Keyboard shop</caption>
  <thead>
    <tr>
      <th scope="col">Product</th>
      <th scope="col">Price (€)</th>
      <th scope="col">In stock</th>
    </tr>
  </thead>
  <tbody>
    <tr><th scope="row">Mechanical keyboard</th><td>89.00</td><td>12</td></tr>
    <tr><th scope="row">Wrist rest</th><td>19.50</td><td>40</td></tr>
    <tr><th scope="row">Keycap set</th><td>34.99</td><td>0</td></tr>
  </tbody>
</table>
```

The currency is in the header, so the cells hold plain numbers that line up.
:::

**2.** What's wrong with this table?

```html
<table>
  <tr><td><b>Name</b></td><td><b>Score</b></td></tr>
  <tr><td>Ada</td><td>98</td></tr>
  <tr><td>Lin</td><td colspan="2">87</td></tr>
</table>
```

:::answer
- There's no `caption`, so nothing says what the table is about.
- The headers are `td` with `<b>`: they look like headers but aren't. Use `<th scope="col">` in a `thead`.
- The names would be better as `<th scope="row">`.
- Lin's score spans two columns in a two-column table, so that row is three columns wide. Remove the `colspan`.
:::

**3.** A colleague wants a two-column page layout: menu on the left, content on the right. They suggest a table "because it's easy". What do you say?

:::answer
A table tells browsers and assistive technology that the content is data in rows and columns, so screen readers announce it as a table and read it cell by cell. It also can't rearrange itself for small screens. Use semantic elements (`nav`, `main`; H6) and CSS Grid or Flexbox for the layout (H12, H13).
:::

## Project: League table

> [!PROJECT]
> Create `~/CodingLab/html-css/h04/index.html`: the standings of a sports league, a quiz league, or the Pocket Quest leaderboard. It needs:
>
> - a `caption` that says what and when ("Pocket Quest league, week 6")
> - a `thead` with two header rows: the top one groups columns with `colspan` (for example "Games" over played, won, drawn and lost)
> - at least five rows in `tbody`, with the team or player name as a row header
> - a `tfoot` with a totals row
> - `scope` on every `th`, and units in the headers where there are any
> - right-aligned number columns, in a small `style` block
> - a scrolling wrapper so it works on a phone
>
> Validate it, then check it with a screen reader: on a Mac, turn on VoiceOver (⌘F5), move into the table with Control-Option-arrow keys, and listen to what it says for a cell in the middle.

:::hint
Count the columns in every row, including the totals row and both header rows. With a name column and seven data columns, every row must add up to eight.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Pocket Quest league</title>
  <style>
    .table-scroll { overflow-x: auto; }
    table { border-collapse: collapse; }
    caption { font-weight: bold; padding: 0.4rem; }
    th, td { border: 1px solid #999; padding: 0.3rem 0.6rem; }
    td { text-align: right; font-variant-numeric: tabular-nums; }
    tbody th { text-align: left; }
    tfoot { font-weight: bold; }
  </style>
</head>
<body>
  <h1>League standings</h1>
  <div class="table-scroll" role="region" aria-labelledby="league-caption" tabindex="0">
    <table>
      <caption id="league-caption">Pocket Quest league, week 6</caption>
      <thead>
        <tr>
          <td></td>
          <th scope="colgroup" colspan="4">Games</th>
          <th scope="colgroup" colspan="2">Gold</th>
          <td></td>
        </tr>
        <tr>
          <th scope="col">Player</th>
          <th scope="col">Played</th>
          <th scope="col">Won</th>
          <th scope="col">Drawn</th>
          <th scope="col">Lost</th>
          <th scope="col">Won (g)</th>
          <th scope="col">Spent (g)</th>
          <th scope="col">Points</th>
        </tr>
      </thead>
      <tbody>
        <tr><th scope="row">Ada</th><td>6</td><td>5</td><td>1</td><td>0</td><td>1,240</td><td>310</td><td>16</td></tr>
        <tr><th scope="row">Lin</th><td>6</td><td>4</td><td>1</td><td>1</td><td>980</td><td>415</td><td>13</td></tr>
        <tr><th scope="row">Sam</th><td>6</td><td>2</td><td>1</td><td>3</td><td>655</td><td>120</td><td>7</td></tr>
        <tr><th scope="row">Raj</th><td>6</td><td>1</td><td>2</td><td>3</td><td>402</td><td>388</td><td>5</td></tr>
        <tr><th scope="row">Mo</th><td>6</td><td>0</td><td>1</td><td>5</td><td>150</td><td>95</td><td>1</td></tr>
      </tbody>
      <tfoot>
        <tr><th scope="row">Total</th><td>30</td><td>12</td><td>6</td><td>12</td><td>3,427</td><td>1,328</td><td>42</td></tr>
      </tfoot>
    </table>
  </div>
  <p>Three points for a win, one for a draw.</p>
</body>
</html>
```

The totals row doubles as a check on the data: when players only play each other, every win is someone else's loss, so the Won and Lost totals must be equal, and every draw is counted twice, so the Drawn total must be even.
:::

> [!CHALLENGE]
> Add a "Form" column showing each player's last five results as letters (W, D, L). Then think about sorting: HTML alone can't sort a table. Note which columns a reader would want to sort by, and come back to it in J15 (events), where clicking a column header sorts the rows.

## Quick reference

| Task | Code |
|---|---|
| table with a title | `<table><caption>…</caption>…</table>` |
| header / body / footer rows | `<thead>`, `<tbody>`, `<tfoot>` |
| column header | `<th scope="col">Price (€)</th>` |
| row header | `<th scope="row">Ada</th>` |
| header over a group | `<th scope="colgroup" colspan="3">` |
| merge cells | `colspan="2"`, `rowspan="2"` |
| one border between cells | `table { border-collapse: collapse; }` |
| aligned numbers | `td { text-align: right; font-variant-numeric: tabular-nums; }` |
| scroll on small screens | `<div class="table-scroll" role="region" aria-labelledby="…" tabindex="0">` + `overflow-x: auto` |

## Self-check

**Q1.** What does `scope="row"` tell a screen reader?

:::answer
That the header cell labels the cells to its right in the same row. When the user moves to one of those cells, the screen reader can announce the row header along with the column header and the value.
:::

**Q2.** Why put units in the header ("Price (€)") rather than in every cell ("€19.50")?

:::answer
The cells hold plain numbers, so they line up, are easier to compare and are less cluttered, and the unit is said once. Screen readers announce the header with each cell anyway.
:::

**Q3.** Where does `caption` go, and why is it better than a heading above the table?

:::answer
It must be the first child of `table`. It's tied to the table, so assistive technology announces it as the table's name when the user reaches the table, and it moves with the table. A separate heading isn't connected to it.
:::

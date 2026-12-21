---
title: Grid
group: CSS
summary: Two-dimensional layout: tracks with fr, repeat and minmax, auto-fill galleries, placing items by line or area, implicit rows, alignment, and subgrid.
---
## Tracks

```css
.grid {
  display: grid;
  grid-template-columns: 200px 1fr 1fr;      /* fixed, then two equal shares of the rest */
  grid-template-rows: auto 1fr auto;
  gap: 1rem 2rem;                            /* row gap, column gap */
}
```

`fr` is a fraction of the **free** space. `repeat(3, 1fr)` is three equal columns. `minmax(12rem, 1fr)` is "at least 12rem, at most a share".

## The responsive gallery (no media queries)

```html run
<style>
  body { font: 14px system-ui; color: #e6f1ff; background: #0b1020; }
  .gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(9rem, 1fr)); gap: .75rem; }
  .gallery div { background: #12203a; border: 1px solid #00e5ff44; border-radius: .5rem; padding: 1rem; aspect-ratio: 4 / 3; }
</style>
<div class="gallery">
  <div>1</div><div>2</div><div>3</div><div>4</div><div>5</div><div>6</div><div>7</div>
</div>
```

Drag the preview narrower: columns drop from many to one on their own. `auto-fill` keeps empty tracks; `auto-fit` collapses them so items stretch.

## Named areas

```css
.page {
  display: grid;
  grid-template-areas:
    "head head"
    "nav  main"
    "foot foot";
  grid-template-columns: 14rem 1fr;
  grid-template-rows: auto 1fr auto;
  min-height: 100dvh;
}
.page > header { grid-area: head; }
.page > nav    { grid-area: nav; }
.page > main   { grid-area: main; }
.page > footer { grid-area: foot; }

@media (width < 40rem) {
  .page { grid-template-areas: "head" "main" "nav" "foot"; grid-template-columns: 1fr; }
}
```

## Placing items by line

```css
.feature { grid-column: 1 / -1; }          /* from the first line to the last: full width */
.wide    { grid-column: span 2; }          /* take two columns */
.tall    { grid-row: 2 / 4; }
```

Lines are numbered from 1; negative numbers count from the end.

## Implicit rows

Items beyond the defined rows create **implicit** ones:

```css
.feed { display: grid; grid-auto-rows: minmax(8rem, auto); grid-auto-flow: dense; }
```

`dense` back-fills gaps left by big items (the visual order can then differ from the DOM order).

## Alignment

| Property | Aligns |
|---|---|
| `justify-items` / `align-items` | every item inside its cell (horizontal / vertical) |
| `justify-self` / `align-self` | one item |
| `justify-content` / `align-content` | the whole grid inside the container |
| `place-items: center` | both axes at once |

## Subgrid

Let a child grid line up with its parent's tracks, so card titles, text and buttons align across a row of cards:

```css
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.card { display: grid; grid-row: span 3; grid-template-rows: subgrid; }
```

> [!TIP]
> DevTools draws grid lines and area names: in Chrome or Firefox, click the `grid` badge next to the element in the Elements panel.

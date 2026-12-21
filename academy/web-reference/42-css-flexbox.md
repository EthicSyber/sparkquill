---
title: Flexbox
group: CSS
summary: One-dimensional layout: main and cross axes, justify-content and align-items, gap, wrapping, flex-grow/shrink/basis, ordering, and the patterns you'll use daily.
---
## The two axes

`display: flex` lays children out along a **main axis** (a row by default) and aligns them on the **cross axis**.

```css
.row {
  display: flex;
  flex-direction: row;            /* or column, row-reverse, column-reverse */
  justify-content: space-between; /* main axis: start | center | end | space-between | space-around | space-evenly */
  align-items: center;            /* cross axis: stretch (default) | start | center | end | baseline */
  gap: 1rem;                      /* space between items */
  flex-wrap: wrap;                /* allow new lines */
}
```

## Try the alignment

```html run
<style>
  body { font: 14px system-ui; color: #e6f1ff; background: #0b1020; }
  .bar { display: flex; gap: .5rem; align-items: center; justify-content: space-between; padding: .75rem; border: 1px solid #00e5ff55; border-radius: .5rem; }
  .bar .logo { font-weight: 700; }
  .bar nav { display: flex; gap: .75rem; }
  .bar .grow { flex: 1; }
  .item { background: #12203a; padding: .5rem .75rem; border-radius: .4rem; }
</style>
<div class="bar">
  <span class="logo">⚡ Brand</span>
  <span class="grow"></span>
  <nav><span class="item">Home</span><span class="item">Docs</span><span class="item">Blog</span></nav>
</div>
```

Edit `justify-content` or remove the `.grow` spacer and run it again.

## Sizing items: grow, shrink, basis

```css
.item { flex: 1; }               /* = 1 1 0%: share free space equally */
.sidebar { flex: 0 0 16rem; }    /* don't grow, don't shrink, start at 16rem */
.main { flex: 1 1 0; min-width: 0; }   /* min-width: 0 lets long content shrink instead of overflowing */
```

| Property | Meaning |
|---|---|
| `flex-grow` | share of **extra** space this item takes (0 = none) |
| `flex-shrink` | share of **missing** space it gives up (0 = never shrink) |
| `flex-basis` | starting size before growing or shrinking (`auto`, `0`, `16rem`) |

## Per-item alignment and order

```css
.special { align-self: flex-end; }    /* override align-items for one item */
.push-right { margin-left: auto; }    /* eats the free space: pushes itself and later items right */
.first { order: -1; }                 /* visual only: keyboard and screen readers keep DOM order */
```

## Everyday patterns

```css
/* centre anything */
.center { display: flex; justify-content: center; align-items: center; min-height: 100dvh; }

/* media object: image + text */
.media { display: flex; gap: 1rem; align-items: flex-start; }
.media > img { flex: none; width: 4rem; }

/* wrapping tags / chips */
.tags { display: flex; flex-wrap: wrap; gap: .5rem; }

/* sticky footer */
body { display: flex; flex-direction: column; min-height: 100dvh; }
main { flex: 1; }

/* equal-width buttons */
.actions { display: flex; gap: .5rem; }
.actions > * { flex: 1; }
```

## Flex or grid?

| Flexbox | Grid |
|---|---|
| one direction (a row **or** a column) | two directions (rows **and** columns) |
| content decides sizes | the container defines tracks |
| navbars, toolbars, chips, centring | page layouts, card galleries, forms in columns |

They combine well: a grid page whose header is a flex row.

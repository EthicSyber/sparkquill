---
title: The box model and sizing
group: CSS
summary: Content, padding, border and margin, box-sizing, margin collapse, width and height with min/max/clamp, overflow, logical properties and display types.
---
## Four boxes

Every element is a rectangle made of **content**, **padding** (inside the border), **border**, and **margin** (outside, transparent).

```html run
<style>
  .box { width: 200px; padding: 20px; border: 5px solid #00e5ff; margin: 20px; background: #12203a; color: #e6f1ff; font: 14px system-ui; }
  .content { box-sizing: content-box; }   /* default: width is the content only → 250px wide in total */
  .border { box-sizing: border-box; }     /* width includes padding and border → 200px in total */
</style>
<div class="box content">content-box: 200 + 2×20 + 2×5 = 250px</div>
<div class="box border">border-box: exactly 200px</div>
```

Almost every project starts with:

```css
*, *::before, *::after { box-sizing: border-box; }
```

## Shorthands

```css
padding: 1rem;                  /* all four */
padding: 1rem 2rem;             /* top/bottom  left/right */
padding: 1rem 2rem 0.5rem;      /* top  left/right  bottom */
padding: 1rem 2rem 0.5rem 0;    /* top right bottom left (clockwise) */
margin: 0 auto;                 /* centre a block that has a width */
border: 1px solid currentColor;
border-radius: 0.5rem;          /* 50% makes a circle */
```

## Margin collapse

Vertical margins between **block** siblings collapse: `margin-bottom: 20px` above `margin-top: 30px` leaves a 30px gap, not 50. It doesn't happen inside flex or grid containers, which is one reason `gap` is easier.

> [!TIP]
> Space siblings with `gap` on a flex or grid parent, or with one rule like `.stack > * + * { margin-top: 1rem; }`, rather than margins on every element.

## Sizing

```css
.card {
  width: 100%;
  max-width: 40rem;                     /* never wider than this */
  min-height: 10rem;
  inline-size: min(100%, 40rem);        /* the same idea in one line */
  padding: clamp(1rem, 3vw, 2rem);      /* fluid between a min and a max */
}
.prose { max-width: 65ch; }             /* comfortable reading width */
.hero { min-height: 100dvh; }           /* full screen, mobile-toolbar aware */
```

`min()`, `max()` and `clamp(min, preferred, max)` mix units freely, and `calc()` does arithmetic: `calc(100% - 2rem)`.

## Overflow

```css
.scroll { overflow: auto; }            /* scrollbars only when needed */
.clip { overflow: hidden; }            /* cut off (careful: can hide focus outlines) */
.one-line { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.long-words { overflow-wrap: anywhere; }   /* break long URLs instead of overflowing */
```

## Logical properties

Use `inline` (the text direction) and `block` (the stacking direction) instead of left/right/top/bottom, and layouts flip correctly for right-to-left languages:

| Physical | Logical |
|---|---|
| `margin-left` / `margin-right` | `margin-inline-start` / `margin-inline-end` |
| `padding-top` / `padding-bottom` | `padding-block` |
| `width` / `height` | `inline-size` / `block-size` |
| `top/right/bottom/left: 0` | `inset: 0` |

## display

| Value | Behaves like |
|---|---|
| `block` | starts a new line, fills the width (`div`, `p`) |
| `inline` | flows in text; width/height and vertical margins ignored (`span`, `a`) |
| `inline-block` | flows in text but respects width, height and padding |
| `flex` / `grid` | a block that lays out its children (see [flexbox](/web-reference/css-flexbox), [grid](/web-reference/css-grid)) |
| `none` | removed from the page and from screen readers |
| `contents` | the box disappears; its children act as the parent's children |

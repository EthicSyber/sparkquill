---
title: "How to: center anything"
group: How to
summary: The right way to center text, a block, an item in a box, something over the page, and an image, with grid, flexbox, margin auto and inset.
---
## Text inside its box

```css
.title { text-align: center; }
```

## A block with a width, horizontally

```css
.container { max-width: 60rem; margin-inline: auto; }
```

## One thing in the middle of a box (both directions)

```css
.box { display: grid; place-items: center; min-height: 20rem; }
```

That's usually all you need. The flexbox version, when the box already uses flex for something else:

```css
.box { display: flex; justify-content: center; align-items: center; }
```

## Over the whole page (a modal, a loader)

```css
.overlay { position: fixed; inset: 0; display: grid; place-items: center; background: rgb(0 0 0 / .6); }
```

For real modals, use `<dialog>` with `showModal()`: it's centred, traps focus and closes on Escape for free.

## An absolutely positioned child

```css
.parent { position: relative; }
.child  { position: absolute; inset: 0; margin: auto; width: 10rem; height: 4rem; }
/* or, when the size is unknown: */
.child2 { position: absolute; left: 50%; top: 50%; translate: -50% -50%; }
```

## Icon next to text, vertically

```css
.label { display: inline-flex; align-items: center; gap: .4em; }
.label svg { width: 1em; height: 1em; }
```

## Try them

```html run
<style>
  body { font: 14px system-ui; color: #e6f1ff; background: #0b1020; display: grid; gap: .75rem; }
  .demo { border: 1px dashed #00e5ff66; min-height: 6rem; border-radius: .5rem; }
  .grid { display: grid; place-items: center; }
  .flex { display: flex; justify-content: center; align-items: center; }
  .abs { position: relative; }
  .abs > span { position: absolute; left: 50%; top: 50%; translate: -50% -50%; }
  span { background: #12203a; padding: .5rem .75rem; border-radius: .4rem; }
</style>
<div class="demo grid"><span>grid + place-items</span></div>
<div class="demo flex"><span>flex + justify + align</span></div>
<div class="demo abs"><span>absolute + translate</span></div>
```

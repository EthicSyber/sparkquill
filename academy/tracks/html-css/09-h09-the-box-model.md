---
title: "H9: The box model"
group: "Part 2: CSS foundations"
summary: Content, padding, border and margin; box-sizing: border-box; block vs inline boxes; margin collapsing; overflow; and the Computed pane's box diagram.
decks: [web-dev]
---
## What you'll learn

- Every element is a box: **content, padding, border and margin**
- `box-sizing: border-box`, and why almost every project turns it on
- Block, inline and inline-block boxes
- `width`, `height`, `min-` and `max-`, and why fixed heights break
- **Margin collapsing**, and when it doesn't happen
- `overflow`, scrolling areas and `text-overflow: ellipsis`
- Centring a block with `margin-inline: auto`
- Outlines and borders
- Reading all of this in DevTools

H7 and H8 were about *which* styles apply. This module is about the most common thing those styles do: size and space boxes.

## Every element is a box

The browser draws every element as a rectangle with four layers, from the inside out:

1. **Content**: the text or image itself. `width` and `height` set this part (until `box-sizing` changes that, below).
2. **Padding**: space inside the border. The background fills it.
3. **Border**: a line around the padding.
4. **Margin**: clear space outside the border, separating this box from others. Always transparent.

```html run
<style>
  .box {
    width: 200px;
    padding: 20px;
    border: 5px solid teal;
    margin: 30px;
    background: lightyellow;
  }
</style>
<div class="box">width: 200px</div>
<p>The yellow area is the content plus the padding. The margin is the clear space outside the border.</p>
```

The box says `width: 200px`, but Chrome measures it at **250px** wide: 200 of content, 20 of padding on each side, and 5 of border on each side. The margin isn't part of that; it's space around it.

**In DevTools:** select the box in the Elements panel and open the **Computed** pane. At the top is a diagram of nested rectangles labelled margin, border and padding, with the content size in the middle and every number filled in. Hovering over the element in the Elements panel also shades the page: content blue, padding green, margin orange.

## `box-sizing: border-box`

Adding up content, padding and border every time is tedious, and it makes widths hard to change: add padding, and the box gets wider. `box-sizing: border-box` changes what `width` means: it's the width of the **whole box, border included**, and the content gets whatever is left.

```html run
<style>
  .box {
    width: 200px;
    padding: 20px;
    border: 5px solid teal;
    margin-block: 10px;
    background: lightyellow;
  }
  .border-box { box-sizing: border-box; }
</style>
<div class="box">content-box</div>
<div class="box border-box">border-box</div>
```

Both say `width: 200px`. The first (`content-box`, the default) measures 250px. The second measures exactly 200px, and its content shrank to 150px to make room for the padding and border.

That's almost always what you mean, so nearly every stylesheet starts with this rule:

```css
*, *::before, *::after { box-sizing: border-box; }
```

`*` matches every element, and `::before` and `::after` are generated content (H17), which `*` doesn't include. Every example from here on can assume it's in your own projects.

## Block, inline and inline-block

Elements have a default **display type**, which decides how their box behaves:

- **Block** (`div`, `p`, `h1`, `section`, `ul`, ...): starts on a new line and takes the full width available. Width, height, padding and margin all work.
- **Inline** (`span`, `a`, `strong`, `em`, `code`, ...): sits inside a line of text, as wide as its content. `width` and `height` are **ignored**. Padding and borders are drawn, but only horizontal padding and margin push other things away; vertically, they spill over the lines above and below.
- **Inline-block**: sits in a line like a word, but is a real box inside: width, height and vertical padding all work, and the line grows to fit it.

```html run
<style>
  p { line-height: 1.6; max-width: 32rem; }
  span { padding: 8px; border: 2px solid crimson; background: mistyrose; width: 8rem; }
  .inline-block { display: inline-block; }
</style>
<p>An inline <span>span</span> flows in the line. Its width is ignored, and its padding
  and border spill over the lines above and below without moving them.</p>
<p>An <span class="inline-block">inline-block</span> sits in the line like a word, but it's a
  real box: its width works, and the line grows taller to make room.</p>
```

Both spans have `width: 8rem`. Chrome measures the inline one at 49px (its text plus padding and border; the width is ignored) and the inline-block one at 148px (128px of content, plus padding and border). `display` (H11) changes an element's type, so a link can become a block or a `div` can become inline.

## Width, height, min and max

- `width` and `height` set a size. On block boxes, `width` is often best left alone: `auto` fills the available space.
- `max-width` sets a limit: "this wide, but no wider than the space". `max-width: 40rem` is how you stop a column of text getting too wide on big screens, while it still shrinks on small ones.
- `min-height` sets a floor: "at least this tall, but taller if the content needs it".
- **A fixed `height` on something with text in it is a bug waiting to happen.** Text can be longer than expected, translated, or shown bigger because the reader zoomed in.

```html run
<style>
  .note { width: 14rem; height: 3rem; padding: 0.5rem; border: 2px solid teal; }
  .grows { height: auto; min-height: 3rem; }
</style>
<div class="note">A short note.</div>
<div class="note">This note has much more text in it than the designer expected when they
  gave the box a fixed height, so it spills out.</div>
<p>This paragraph comes next, and the text above runs into it.</p>
<div class="note grows">With min-height instead of height, the box grows to fit its text,
  however much there is.</div>
```

Every note has a content height of `3rem` (48px). The second note's text is 71px tall, so it spills out over the next paragraph. The third uses `min-height: 3rem` instead, and grows to fit. Use `min-height`, or no height at all, for anything that holds text.

## Margin collapsing

When two block boxes are stacked, their vertical margins don't add up. They **collapse** into one margin, as big as the bigger of the two:

```html run
<style>
  .one { margin-bottom: 24px; background: lightblue; }
  .two { margin-top: 16px; background: lightyellow; }
  .card { background: lavender; }
  .card h1 { margin-top: 32px; font-size: 1.25rem; }
  .flow-root { display: flow-root; }
</style>
<p class="one">margin-bottom: 24px</p>
<p class="two">margin-top: 16px. The gap above is 24px, not 40px.</p>
<div class="card"><h1>The heading's margin escapes the card</h1></div>
<div class="card flow-root"><h1>With display: flow-root it stays inside</h1></div>
```

The first paragraph has `margin-bottom: 24px`, the second `margin-top: 16px`, and the gap between them is **24px**, not 40px. It's designed for text: a heading's bottom margin and a paragraph's top margin shouldn't double the space between them.

It surprises people in one case: when a child's top margin touches its parent's top edge, with nothing in between, the margin **escapes the parent**. In the first card, the heading's 32px margin ends up above the lavender background, not inside it (Chrome measures the card's top and the heading's top at the same position). The gap is there, just outside the box you expected.

Margins don't collapse when something separates them, or the parent starts a new layout:

- the parent has padding or a border at that edge
- the parent is `display: flow-root` (the second card: its top is now 32px above the heading's), or a flex or grid container (H12, H13)
- one of the boxes is `inline-block`, floated or absolutely positioned
- the margins are horizontal: left and right margins never collapse

Negative margins collapse too: the result is the largest positive margin plus the most negative one.

## Overflow

When content is bigger than its box, it **overflows**: by default it's drawn outside the box anyway (`overflow: visible`), as the fixed-height note showed. The `overflow` property changes that:

| Value | Content that doesn't fit |
|---|---|
| `visible` | is drawn outside the box (the default) |
| `hidden` | is cut off, with no way to see it |
| `auto` | can be scrolled to; scroll bars appear only when needed |
| `scroll` | can be scrolled to; scroll bars always shown |

`overflow-x` and `overflow-y` set each direction separately. `text-overflow: ellipsis` shows "..." where one line of text is cut off; it needs `white-space: nowrap` (one line) and `overflow: hidden` (cut it) to have anything to work on.

```html run
<style>
  .files { width: 16rem; padding: 0.5rem 0.5rem 0.5rem 1.5rem; border: 1px solid gray; }
  .files li { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .log { height: 5rem; overflow: auto; border: 1px solid gray; padding: 0.25rem 0.5rem; }
  .log p { margin: 0; }
</style>
<ul class="files">
  <li>notes.txt</li>
  <li>quarterly-report-final-version-2-really-final.pdf</li>
  <li>photo.jpg</li>
</ul>
<div class="log">
  <p>09:00 Started</p><p>09:01 Loaded 3 files</p><p>09:02 Checked links</p>
  <p>09:03 Built pages</p><p>09:04 Uploaded</p><p>09:05 Done</p>
</div>
```

The long file name is 303px wide in a 256px line, so it ends in "...". The log's content is 116px tall in an 88px box, and `overflow: auto` makes it scroll. Cutting text off hides information, so keep it for things like file names in a list, and show the full text somewhere (a `title` attribute, or the item's own page).

## Centring a block

A block with a width narrower than its parent can be centred with **equal automatic margins** on its left and right. `margin-inline` sets both at once (the inline direction is left to right in English):

```html run
<style>
  .page {
    max-width: 40rem;
    margin-inline: auto;        /* equal margins left and right: centred */
    padding-inline: 1rem;
    background: honeydew;
  }
</style>
<div class="page">
  <p>This column is at most 40rem wide, and centred in whatever space it has. Make the
    preview narrower and it shrinks with it; there's never a sideways scroll bar.</p>
</div>
```

At 800px wide, Chrome put the column 64px from each side. It's 672px wide: 40rem (640px) of content plus 1rem of padding each side, since this example doesn't use `border-box`. In a 400px window it's 384px wide (the space there is, after the page's default 8px body margin), and the page has no sideways scrolling. `max-width` plus `margin-inline: auto` is the standard centred column. It only centres the box; `text-align: center` centres the text inside it.

## Outlines and borders

An **outline** looks like a border, but it's drawn outside the box and **takes no space**: adding one moves nothing.

```html run
<style>
  button { font: inherit; padding: 0.5rem 1rem; border: 2px solid teal; background: white; }
  .bordered { border-width: 6px; }
  .outlined { outline: 4px solid orange; outline-offset: 2px; }
</style>
<p>
  <button>Save</button>
  <button class="bordered">Save</button>
  <button class="outlined">Save</button>
</p>
<p>The second button has a thicker border, which makes it bigger and pushes the third along.
  The third has an outline, which is drawn outside the box and takes no space at all.</p>
```

The plain button is 67px wide. The thick border makes the second 75px, and moves the third button along. The outline adds nothing to the third button's width.

That's why browsers use outlines for **keyboard focus**: the ring appears without shifting the page. Never remove focus outlines (`outline: none`) without putting something just as visible in their place, or keyboard users can't see where they are. `:focus-visible` (H18) styles focus for keyboard users only.

## Practice

**1. Doing the sums.** A panel has `width: 300px; padding: 1rem 2rem; border: 4px solid teal;`. How wide is it on the screen? How wide is its content if you add `box-sizing: border-box`?

:::answer
Without `border-box`: 300 + 32 + 32 + 4 + 4 = **372px**. With it: the whole box is **300px**, and the content gets 300 - 64 - 8 = **228px**. Chrome measures exactly those.

```html run
<style>
  .panel { width: 300px; padding: 1rem 2rem; border: 4px solid teal; }
  .panel.border-box { box-sizing: border-box; }
</style>
<div class="panel">content-box</div>
<div class="panel border-box">border-box</div>
```
:::

**2. Mind the gap.** For each pair, how big is the gap between the two paragraphs? (1) `margin-bottom: 40px` above `margin-top: 24px`; (2) `40px` above `-10px`; (3) `40px` above `24px`, where the second is `display: inline-block`.

:::answer
(1) **40px**: the margins collapse to the larger. (2) **30px**: a negative margin collapses too, 40 + (-10). (3) **64px**: inline-block boxes don't collapse their margins, so both apply. Measured in Chrome:

```html run
<style>
  .a { margin: 0 0 40px; background: lightblue; }
  .b { margin: 24px 0 0; background: lightyellow; }
  .c { margin: -10px 0 0; background: lightyellow; }
  .d { margin: 24px 0 0; background: lightyellow; display: inline-block; }
  .pair { border-bottom: 1px dashed gray; }
</style>
<div class="pair"><p class="a">1. margin-bottom: 40px</p><p class="b">margin-top: 24px</p></div>
<div class="pair"><p class="a">2. margin-bottom: 40px</p><p class="c">margin-top: -10px</p></div>
<div class="pair"><p class="a">3. margin-bottom: 40px</p><p class="d">margin-top: 24px, inline-block</p></div>
```
:::

**3. The URL that broke the sidebar.** This sidebar is 12rem wide, but a long web address sticks out of it. Fix it without making the sidebar wider or hiding any of the text.

```html run
<style>
  aside { width: 12rem; padding: 0.75rem; border: 1px solid gray; }
  aside h1 { margin: 0; font-size: 1.1rem; }
</style>
<aside>
  <h1>Sources</h1>
  <p>Read more at https://example.com/articles/2026/the-box-model-explained-with-diagrams</p>
</aside>
```

:::hint
Words wrap at spaces, and a URL has none. One property lets the browser break a word anywhere, but only if it would otherwise overflow.
:::

:::solution
```html run
<style>
  aside { width: 12rem; padding: 0.75rem; border: 1px solid gray; }
  aside h1 { margin: 0; font-size: 1.1rem; }
  aside p { overflow-wrap: anywhere; }   /* break long words only when they would overflow */
</style>
<aside>
  <h1>Sources</h1>
  <p>Read more at https://example.com/articles/2026/the-box-model-explained-with-diagrams</p>
</aside>
```

The paragraph's content was 247px wide in a 192px space; with `overflow-wrap: anywhere` it's 192px. Normal words still wrap at spaces; only the URL is broken, where it has to be.
:::

## Project: Profile card

> [!PROJECT]
> In `~/CodingLab/html-css/h09/index.html`, build a profile card to this spec:
> - The card: at most 20rem wide, centred, 1.5rem of padding, a 1px border, rounded corners (0.75rem), a white background, centred text.
> - An avatar: a 5rem circle with the person's initials centred in it, 1rem above the name.
> - The name (a heading, 1.25rem) and their role underneath (muted, 0.25rem above and 1.25rem below).
> - Two full-width buttons, "Message" and "Follow", 0.5rem apart; the second with a white background.
> - A visible focus outline on the buttons that doesn't move anything.
>
> Then the **long-name test**: a second card with a very long name and a very long role. Nothing may stick out of the card, at any window width.

:::hint
Start with `border-box` everywhere. A circle is a square box with `border-radius: 50%`. To centre one line of text vertically in a box of known height, give it a `line-height` equal to that height. For the long-name test, use one approach from practice 3 and one from the overflow section.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Profile cards</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; }

    body {
      margin: 0;
      padding: 2rem 1rem;
      font-family: system-ui, sans-serif;
      line-height: 1.5;
      background: #f3f4f6;
      color: #1f2937;
    }

    .page-title {
      margin: 0 0 1.5rem;
      text-align: center;
    }

    .card {
      max-width: 20rem;               /* 320px, but never wider than the screen */
      margin: 0 auto 2rem;            /* centred, 2rem below */
      padding: 1.5rem;
      border: 1px solid #d1d5db;
      border-radius: 0.75rem;
      background: white;
      text-align: center;
    }

    .avatar {
      width: 5rem;
      height: 5rem;                   /* a fixed height is fine here: the content is always 2 letters */
      margin: 0 auto 1rem;
      border-radius: 50%;
      background: #0f766e;
      color: white;
      font-size: 1.75rem;
      font-weight: 700;
      line-height: 5rem;              /* one line, as tall as the circle: centred vertically */
    }

    .name {
      margin: 0;
      font-size: 1.25rem;
      overflow-wrap: anywhere;        /* a very long name wraps instead of overflowing */
    }

    .role {
      margin: 0.25rem 0 1.25rem;
      color: #4b5563;
      white-space: nowrap;            /* one line, cut short with "..." if it's too long */
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .button {
      display: block;                 /* full width, one above the other */
      width: 100%;
      margin-top: 0.5rem;
      padding: 0.625rem 1rem;
      border: 2px solid #0f766e;
      border-radius: 0.5rem;
      background: #0f766e;
      color: white;
      font: inherit;
      font-weight: 600;
    }

    .button.secondary {
      background: white;
      color: #0f766e;
    }

    .button:focus-visible {
      outline: 3px solid #f59e0b;     /* an outline takes no space, so nothing moves on focus */
      outline-offset: 2px;
    }
  </style>
</head>
<body>
  <h1 class="page-title">Our team</h1>

  <article class="card">
    <div class="avatar" aria-hidden="true">AL</div>
    <h2 class="name">Ada Lovelace</h2>
    <p class="role">Analyst, Engine Programme</p>
    <button class="button" type="button">Message</button>
    <button class="button secondary" type="button">Follow</button>
  </article>

  <!-- The long-name test: nothing may stick out of the card. -->
  <article class="card">
    <div class="avatar" aria-hidden="true">WW</div>
    <h2 class="name">Wolfeschlegelsteinhausenbergerdorff Wilhelmina-Margarethe</h2>
    <p class="role">Principal Distinguished Senior Staff Engineer, Platform Reliability</p>
    <button class="button" type="button">Message</button>
    <button class="button secondary" type="button">Follow</button>
  </article>
</body>
</html>
```

Checked in Chrome:

- At 800px wide, both cards are 320px wide with 240px either side. At 320px, they're 288px wide with 16px either side (the body's padding), and the page never scrolls sideways.
- In the long-name card, no element is wider than its box. Without `overflow-wrap: anywhere`, the name was 373px wide in a 270px space. The long role ends in "...".
- Tabbing to "Message" draws the orange outline, and nothing moves.

The avatar is the one place a fixed `height` is right: it holds two letters, never more.
:::

> [!CHALLENGE]
> Show the full role when the reader wants it, without JavaScript: give the role a `title` attribute, then try making it wrap to at most two lines instead of one. (Look up `line-clamp`.) Which do you prefer, and why?

## Quick reference

| You want | Write |
|---|---|
| Widths that include padding and border | `*, *::before, *::after { box-sizing: border-box; }` |
| Space inside the border | `padding: 1rem` (or `padding-block`, `padding-inline`) |
| Space outside the border | `margin: 1rem` (or `margin-block`, `margin-inline`) |
| As wide as possible, up to a limit | `max-width: 40rem` |
| At least this tall, taller if needed | `min-height: 3rem` |
| A centred block | `max-width: ...; margin-inline: auto;` |
| A box in a line of text | `display: inline-block` |
| Stop margins escaping a parent | `display: flow-root` (or padding on the parent) |
| A scrolling area | `overflow: auto` with a height or `max-height` |
| One line, cut with "..." | `white-space: nowrap; overflow: hidden; text-overflow: ellipsis;` |
| Break long words only when needed | `overflow-wrap: anywhere` |
| A ring that takes no space | `outline: 3px solid ...; outline-offset: 2px;` |

## Self-check

**1.** A box has `width: 100px; padding: 10px; border: 1px solid;` and the default `box-sizing`. How wide is it?

:::answer
122px: 100 of content, 10 + 10 of padding, 1 + 1 of border.
:::

**2.** Why do stylesheets set `box-sizing: border-box` on everything?

:::answer
So that `width` and `height` mean the size of the whole box, border included. Adding padding or a border then doesn't change the box's size, and widths like `100%` don't overflow.
:::

**3.** Two stacked paragraphs have margins of 30px (bottom) and 20px (top). How big is the gap, and why?

:::answer
30px. Vertical margins between block boxes collapse into one, the size of the larger.
:::

**4.** Why is `height: 5rem` on a box of text risky, and what should you use instead?

:::answer
The text can be longer than you planned (other languages, bigger fonts, a reader zooming in), and it then overflows the box. `min-height` sets a minimum and lets the box grow.
:::

**5.** Why do browsers draw focus rings as outlines rather than borders?

:::answer
An outline takes no space, so showing it doesn't change the element's size or move anything on the page. A border would.
:::

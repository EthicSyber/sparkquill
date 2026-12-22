---
title: "H11: Normal flow, display and positioning"
group: "Part 3: Layout"
summary: How normal flow lays out boxes, the display property, position static/relative/absolute/fixed/sticky, z-index and stacking contexts, and floats for wrapping text.
decks: [web-dev]
---
## What you'll learn

- **Normal flow**: how the browser lays out boxes when you don't tell it otherwise
- The `display` property: `block`, `inline`, `inline-block`, `none` and more
- `position`: `relative`, `absolute` and the containing block, `fixed` and `sticky`
- `z-index` and **stacking contexts**, and why `z-index: 9999` sometimes does nothing
- Floats for wrapping text around an image, and `display: flow-root`
- Three ways to hide things, and what each means for screen readers

This is the first module about layout. Flexbox (H12) and grid (H13) do most page layout today, but they work on top of everything here, and positioning is still how you pin a badge to a corner or a header to the top.

## Normal flow

With no layout CSS at all, the browser lays boxes out in **normal flow**:

- **Block** boxes stack from top to bottom, each starting on a new line and as wide as its container.
- **Inline** boxes sit inside blocks, flowing from left to right like words and wrapping onto new lines.

```html run
<style>
  .demo * { outline: 1px dashed crimson; }
</style>
<div class="demo">
  <h1>A heading: block</h1>
  <p>A paragraph is block too, with <strong>inline</strong> and <a href="#top">inline link</a>
    boxes flowing inside it, wrapping from line to line like words.</p>
  <p>Each block starts on a new line and is as wide as its container.</p>
</div>
```

The dashed outlines show every box: the heading and paragraphs are blocks, stacked; the `strong` and the link are inline, inside the lines. Normal flow is a good default. Write the HTML in a sensible order, and the page already reads well on any screen, before any layout CSS.

## `display`

`display` sets how an element's box takes part in layout:

| Value | The box |
|---|---|
| `block` | starts a new line, fills the width |
| `inline` | flows in a line of text; width and height are ignored |
| `inline-block` | flows in a line, but width, height and padding work (H9) |
| `none` | isn't drawn at all, takes no space, and is hidden from screen readers |
| `flex`, `grid` | lays out its *children* with flexbox or grid (H12, H13) |
| `flow-root` | a block that contains its floats and its children's margins |
| `contents` | the element's own box disappears, and its children take its place |

```html run
<style>
  .menu { list-style: none; padding: 0; }
  .menu li { display: inline-block; margin-right: 0.5rem; }
  .menu a { display: block; padding: 0.5rem 0.75rem; background: lightsteelblue; }
  .hidden { display: none; }
</style>
<ul class="menu">
  <li><a href="#top">Home</a></li>
  <li><a href="#top">Articles</a></li>
  <li class="hidden"><a href="#top">Drafts</a></li>
  <li><a href="#top">About</a></li>
</ul>
<p>The list items are inline-block, so they sit side by side. Each link is a block inside its
  item, so the whole padded area is clickable. "Drafts" has <code>display: none</code>: it
  isn't drawn, takes no space, and isn't there for screen readers either.</p>
```

`display` changes how an element *looks*, not what it *is*: a `ul` styled as a row of links is still a list, and screen readers still announce "list, 3 items". Choose elements for their meaning (H6) and `display` for their layout.

## `position`

Every element starts as `position: static`: in normal flow, where flow puts it. The other values take it out of that, in different ways:

| Value | Placed relative to | Space in the flow |
|---|---|---|
| `relative` | where it would have been | kept, as if it hadn't moved |
| `absolute` | its **containing block**: the nearest ancestor that isn't `static` | none: others close up the gap |
| `fixed` | the window | none |
| `sticky` | where it would have been, until it reaches an edge of its scrolling container, then it sticks | kept |

`top`, `right`, `bottom` and `left` say where. `inset: 0` is short for all four at once.

### Relative and absolute

The most common use of both together: a badge in the corner of a card. The card is `position: relative`, which on its own moves nothing, but makes it the **containing block** for anything absolutely positioned inside it:

```html run
<style>
  .card { position: relative; width: 16rem; padding: 1rem; margin: 1.5rem 0; border: 1px solid gray; }
  .badge {
    position: absolute;
    top: -0.75rem;               /* measured from the card's padding edge */
    right: -0.75rem;
    padding: 0.125rem 0.5rem;
    background: crimson;
    color: white;
    font-size: 0.75rem;
    font-weight: bold;
    border-radius: 1rem;
  }
  .nudged { position: relative; top: 0.5rem; left: 1rem; background: khaki; }
</style>
<div class="card">
  <span class="badge">New</span>
  <h1>Card title</h1>
  <p>The badge is positioned against the card, because the card is <code>position: relative</code>.</p>
</div>
<p><span class="nudged">This span is relative, moved down and right.</span> Its old place is
  still kept for it: nothing else moved to fill it.</p>
```

Chrome put the badge's top-right corner 12px (`0.75rem`) above and to the right of the card's padding edge: 11px past the card's outside edge, because the 1px border is in between. The nudged span moved down and right, and its old space stayed empty.

Without `position: relative` on the card, the badge has no positioned ancestor, so it's placed against the page itself (the **initial containing block**, the size of the window):

```html run
<style>
  .card { width: 16rem; padding: 1rem; margin: 1.5rem 0; border: 1px solid gray; }
  .badge {
    position: absolute;
    top: -0.75rem;               /* measured from the card's padding edge */
    right: -0.75rem;
    padding: 0.125rem 0.5rem;
    background: crimson;
    color: white;
    font-size: 0.75rem;
    font-weight: bold;
    border-radius: 1rem;
  }
</style>
<div class="card">
  <span class="badge">New</span>
  <h1>Card title</h1>
  <p>Without position: relative on the card, the badge is positioned against the page instead.</p>
</div>
```

In an 800px window, the badge ended up 12px *above* the top of the page and 12px past its right edge: half off the screen, nowhere near its card. If an absolutely positioned element is in the wrong place, first check which ancestor is its containing block.

### Sticky

A sticky element scrolls with the page until it reaches the edge you gave it, then stays there while its container scrolls on:

```html run
<style>
  .scroller { height: 12rem; overflow: auto; border: 1px solid gray; }
  .scroller header { position: sticky; top: 0; padding: 0.5rem; background: teal; color: white; }
  .scroller p { margin: 0.75rem 0.5rem; }
</style>
<div class="scroller">
  <header>I stick to the top of this box</header>
  <p>Scroll this box.</p>
  <p>The header scrolls with the text until it reaches the top...</p>
  <p>...then it stays there, while the text keeps going underneath.</p>
  <p>Sticky is relative positioning until a threshold, then fixed within its scrolling container.</p>
  <p>Its threshold here is <code>top: 0</code>.</p>
  <p>Without a top (or bottom, left or right) value, sticky does nothing.</p>
  <p>The end.</p>
</div>
```

After scrolling the box 120px, Chrome had the header 1px below the box's top: right under its 1px border, where it stuck. Three things to know:

- It needs a threshold: `top: 0` (or `bottom`, `left`, `right`). Without one, `sticky` does nothing.
- It sticks within its **nearest scrolling ancestor**, and only while its parent is on screen. A sticky header inside a short `div` stops sticking when that `div` scrolls away.
- An ancestor with `overflow: hidden`, `auto` or `scroll` *is* a scrolling container, even if it never scrolls. Practice 1 shows what that does.

### Fixed

`position: fixed` places an element against the **window**: it stays put when the page scrolls. Floating buttons and cookie banners use it. Fixed elements cover whatever is under them, so leave room (padding at the bottom of the page, for a bottom bar) and keep them small on phones.

## `z-index` and stacking contexts

When positioned boxes overlap, later ones in the HTML are drawn on top. `z-index` changes that, for positioned elements (and flex and grid items): higher numbers are drawn on top of lower ones.

But z-index only compares elements **in the same stacking context**. An element with `position` and a `z-index` other than `auto` creates a new stacking context for its descendants: everything inside it is drawn together, as one layer, at that element's level. (So do `opacity` below 1, `transform`, `filter`, `isolation: isolate` and a few others.)

```html run
<style>
  .layer { position: relative; width: 12rem; padding: 0.5rem; color: white; }
  .a { z-index: 1; background: steelblue; }
  .b { z-index: 2; background: seagreen; margin-top: -1.5rem; margin-left: 4rem; }
  .menu {
    position: absolute;
    top: 1.5rem;
    left: 1rem;
    z-index: 9999;          /* huge, but only inside .a's stacking context */
    width: 10rem;
    padding: 0.5rem;
    background: gold;
    color: black;
  }
</style>
<div class="layer a">Layer A (z-index 1)
  <div class="menu">A's menu (z-index 9999)</div>
</div>
<div class="layer b">Layer B (z-index 2)</div>
```

A's menu has `z-index: 9999`, and still layer B, with `z-index: 2`, is drawn over it: Chrome's `elementFromPoint` where they overlap finds layer B. The 9999 only counts *inside* layer A, and layer A as a whole is at level 1, below B. No number on the menu can fix it; the fix is in its ancestors (practice 2).

When a `z-index` "doesn't work": find the element's nearest ancestor that creates a stacking context (DevTools' **Layers** panel and the Computed pane help), and compare at that level.

## Floats

`float: left` or `right` takes a box out of the flow and pushes it to one side; text and inline content **wrap around** it. That's what floats are for today: an image or a drop cap with text flowing beside it. (Before flexbox and grid, whole page layouts were built from floats, which is why old CSS is full of them.)

```html run
<style>
  .avatar {
    float: left;
    width: 4rem;
    height: 4rem;
    margin: 0.25rem 1rem 0.5rem 0;
    border-radius: 50%;
    background: teal;
  }
  .box { border: 2px solid gray; padding: 0.5rem; margin-bottom: 1rem; }
  .contained { display: flow-root; }
</style>
<div class="box">
  <div class="avatar"></div>
  <p>A floated box sits on the left, and text flows around it.</p>
</div>
<p>This paragraph flows around the float too: the float poked out of the box above, because
  floats don't make their container taller.</p>
<div class="box contained">
  <div class="avatar"></div>
  <p>With display: flow-root, the box grows to contain its float.</p>
</div>
```

A float doesn't make its container taller: in the first box, the avatar sticks out of the bottom by 8px, and the next paragraph wraps around it too. `display: flow-root` on the container makes it contain its floats; the second box grows to fit. `clear: both` on an element makes it start below any floats before it.

## Hiding things

Three different meanings of "hidden":

| | Drawn | Takes space | Screen readers |
|---|---|---|---|
| `display: none` (and the `hidden` attribute) | no | no | skip it |
| `visibility: hidden` | no | yes | skip it |
| A "visually hidden" class | no | no | **read it** |

```html run
<style>
  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
    border: 0;
  }
  .gone { display: none; }
  .invisible { visibility: hidden; }
</style>
<button type="button"><span aria-hidden="true">✕</span><span class="visually-hidden">Close</span></button>
<p>Before <span class="gone">display: none</span> after: no gap, and screen readers skip it.</p>
<p>Before <span class="invisible">visibility: hidden</span> after: a gap, and screen readers skip it.</p>
```

The `display: none` span is 0px wide; the `visibility: hidden` one still takes 109px. The close button shows only "✕" (hidden from screen readers with `aria-hidden="true"`), while its text "Close" is visually hidden. Playwright's accessibility snapshot of the page lists `button "Close"`: the name a screen reader announces. The visually hidden class clips the element to nothing without `display: none`, so it stays in the accessibility tree. Use it for text that only screen readers need, like labels for icon buttons.

`opacity: 0` is a fourth way, and the trap: the element is invisible but still there, still clickable and still read out.

## Practice

**1. The header that wouldn't stick.** This header has `position: sticky; top: 0`, but scrolls away with the page. Find out why, and fix it without losing what the other rule was for.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Sticky test</title>
  <style>
    body { margin: 0; }
    .page { overflow-x: hidden; }      /* added to stop a wide image causing a sideways scroll bar */
    header { position: sticky; top: 0; padding: 1rem; background: teal; color: white; }
    main { padding: 1rem; height: 3000px; }
  </style>
</head>
<body>
  <div class="page">
    <header>Site header</header>
    <main><h1>A long page</h1><p>Scroll down. The header should stay at the top.</p></main>
  </div>
</body>
</html>
```

:::hint
Sticky sticks within its nearest scrolling container. Look at the header's ancestors' `overflow`.
:::

:::solution
`.page` has `overflow-x: hidden`, which makes it a scrolling container (one that never scrolls, here). The header sticks within `.page`, which scrolls away with the window, so the header does too. Chrome measured it at -800px after scrolling 800px down.

`overflow-x: clip` cuts off overflow just like `hidden`, but doesn't make a scrolling container:

```css
.page { overflow-x: clip; }        /* clips like hidden, but isn't a scrolling container */
```

With that, the header is at 0px after scrolling 800px: stuck to the top.
:::

**2. Above B.** In the stacking context example, make A's menu appear above layer B, without changing the menu's rules or the order of the HTML.

:::hint
The menu's 9999 is trapped inside A's stacking context. What creates that context?
:::

:::solution
Remove `z-index: 1` from `.a`. A positioned element with `z-index: auto` doesn't create a stacking context, so the menu's `z-index: 9999` is compared with B's `z-index: 2` directly, and wins:

```html run
<style>
  .layer { position: relative; width: 12rem; padding: 0.5rem; color: white; }
  .a { background: steelblue; }          /* no z-index: no stacking context of its own */
  .b { z-index: 2; background: seagreen; margin-top: -1.5rem; margin-left: 4rem; }
  .menu {
    position: absolute;
    top: 1.5rem;
    left: 1rem;
    z-index: 9999;          /* huge, but only inside .a's stacking context */
    width: 10rem;
    padding: 0.5rem;
    background: gold;
    color: black;
  }
</style>
<div class="layer a">Layer A (z-index 1)
  <div class="menu">A's menu (z-index 9999)</div>
</div>
<div class="layer b">Layer B (z-index 2)</div>
```

`elementFromPoint` in the overlap now finds the menu. (A stays below B, because its `z-index` is `auto` and B's is 2.)
:::

**3. Which hiding?** For each, pick `display: none`, `visibility: hidden` or visually hidden: (a) a "Skip to content" link that should only be read out; (b) a menu that's closed; (c) a placeholder that keeps its space while content loads.

:::answer
(a) **Visually hidden** (and shown when it's focused, so keyboard users can see it). (b) **`display: none`** (or the `hidden` attribute): a closed menu shouldn't be read out or take space. (c) **`visibility: hidden`**: invisible, but it holds its space so the page doesn't jump when the content appears.
:::

## Project: Sticky-header article

> [!PROJECT]
> In `~/CodingLab/html-css/h11/index.html`, build a long article page with:
> 1. A **sticky header** with the site name, which stays at the top as you scroll.
> 2. A figure (an image, or an inline SVG drawing) **floated left**, with the introduction's text wrapping around it, and the next section starting below it.
> 3. Several cards, each with a **badge pinned to its top-right corner**, half above the card's border.
> 4. A "Back to top" link **fixed** in the bottom-right corner of the window.
>
> Check: scroll down, and the header stays put, above the badges as they pass under it. Click "Back to top", and you're at the top.

:::hint
The badge needs a containing block. The header needs a `z-index` once something positioned scrolls under it. For the link, the URL fragment `#top` means "the top of the page" when no element has the id `top`.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tide pools: a field guide</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }

    body {
      margin: 0;
      font-family: system-ui, sans-serif;
      font-size: 1.125rem;
      line-height: 1.6;
      color: #1f2937;
      background: #f8fafc;
    }

    /* The header sticks to the top of the window once you scroll past it. */
    .site-header {
      position: sticky;
      top: 0;
      z-index: 10;                     /* above the cards' badges as they scroll under it */
      padding: 0.75rem 1.25rem;
      background: #0f766e;
      color: white;
      font-weight: 700;
    }

    main {
      max-width: 44rem;
      margin-inline: auto;
      padding: 1.5rem 1.25rem 6rem;
    }

    /* A figure floated left: the text wraps around it. */
    .figure {
      float: left;
      width: 9rem;
      margin: 0.35rem 1.25rem 0.75rem 0;
    }
    .figure svg { display: block; width: 100%; height: auto; }
    .figure figcaption { font-size: 0.8rem; color: #4b5563; }

    .intro { display: flow-root; }     /* contains the float, so the next section starts below it */

    /* Cards with a badge pinned to the top-right corner. */
    .card {
      position: relative;              /* the badge's containing block */
      margin: 1.75rem 0;
      padding: 1rem 1.25rem;
      border: 1px solid #cbd5e1;
      border-radius: 0.5rem;
      background: white;
    }
    .card h3 { margin: 0 0 0.25rem; }
    .card p { margin: 0; }
    .badge {
      position: absolute;
      top: -0.7rem;
      right: 1rem;
      padding: 0.1rem 0.6rem;
      border-radius: 1rem;
      background: #b91c1c;
      color: white;
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }

    /* Always in the bottom-right corner of the window. */
    .to-top {
      position: fixed;
      right: 1rem;
      bottom: 1rem;
      z-index: 20;
      padding: 0.5rem 0.9rem;
      border-radius: 2rem;
      background: #1f2937;
      color: white;
      text-decoration: none;
      font-size: 0.9rem;
    }
    .to-top:focus-visible { outline: 3px solid #f59e0b; outline-offset: 2px; }
  </style>
</head>
<body>
  <header class="site-header">Tide pools: a field guide</header>

  <main>
    <h1>What lives in a tide pool</h1>

    <div class="intro">
      <figure class="figure">
        <svg viewBox="0 0 120 90" role="img" aria-labelledby="pool-title">
          <title id="pool-title">A drawing of a rock pool with a starfish</title>
          <rect width="120" height="90" rx="10" fill="#bae6fd"/>
          <ellipse cx="60" cy="78" rx="58" ry="14" fill="#a8a29e"/>
          <path d="M60 30 L66 45 L82 46 L69 55 L74 71 L60 62 L46 71 L51 55 L38 46 L54 45 Z" fill="#f97316"/>
        </svg>
        <figcaption>A starfish in a rock pool.</figcaption>
      </figure>
      <p>When the tide goes out, water stays behind in hollows in the rock. These tide pools are
        small worlds of their own, flooded with fresh seawater twice a day and left alone in
        between, warmed by the sun and diluted by rain.</p>
      <p>Everything that lives in them has to survive both: crashing waves at high tide, and
        hours of still, warm water at low tide. Here are some of the animals you're most likely
        to find, and how they manage it.</p>
    </div>

    <h2>Common residents</h2>

    <article class="card">
      <span class="badge">Common</span>
      <h3>Starfish</h3>
      <p>Hundreds of tiny tube feet let a starfish cling to rock through the strongest waves,
        and pull open a mussel's shell, slowly, over hours.</p>
    </article>

    <article class="card">
      <span class="badge">Look closely</span>
      <h3>Hermit crabs</h3>
      <p>A hermit crab has a soft body and borrows an empty snail shell for armour. As it grows,
        it has to find a bigger one, and crabs sometimes queue up to swap.</p>
    </article>

    <article class="card">
      <span class="badge">Don't touch</span>
      <h3>Sea anemones</h3>
      <p>At low tide, anemones fold their stinging tentacles inside and look like blobs of jelly.
        Underwater, they open like flowers to catch passing food.</p>
    </article>

    <article class="card">
      <span class="badge">Common</span>
      <h3>Limpets</h3>
      <p>Each limpet grinds a scar into the rock that fits its shell exactly, and returns to the
        same spot after grazing, sealing itself in until the tide comes back.</p>
    </article>

    <h2>Visiting safely</h2>
    <p>Check the tide times before you go, and keep an eye on the water: tides come back faster
      than you'd expect. Wear shoes with grip, because wet rock and seaweed are slippery. Look,
      and put back any rock you turn over, the way you found it.</p>
    <p>Leave animals where they are. A starfish or an anemone taken out of its pool, even for a
      minute, can be harmed, and the pool is its home.</p>
  </main>

  <!-- "#top" with no element of that id means the top of the page. -->
  <a class="to-top" href="#top">Back to top</a>
</body>
</html>
```

Checked in Chrome at 900px and 375px wide:

- After scrolling 900px down, the header is at 0px, and "Back to top" is 16px from the right and bottom edges of the window.
- Every badge is 17px in from its card's right edge (1rem plus the 1px border) and 10px above its top edge.
- At 900px, the first paragraph's lines all start at 282px, beside the figure (which ends at 262px). At 375px, the first lines wrap beside the figure and the rest return to the left edge, below it.

Two things went wrong on the way, both caught by checking:

- **The badges covered the header.** Scrolled so a badge was under the header, `elementFromPoint` found the badge, not the header: both are positioned, and the badges come later in the HTML. `z-index: 10` on the header fixed it.
- **"Back to top" did nothing.** The first version linked to `id="top"` on the header. But the header is sticky, so it's always on screen, and the browser saw nothing to scroll to: after clicking, the page was still 889px down. With no element called `top`, the fragment `#top` means the top of the document, and clicking it scrolled to 0.
:::

> [!CHALLENGE]
> Make the header shrink once you've scrolled: smaller padding and font size. You can't detect "stuck" in CSS alone yet, so look up `animation-timeline: scroll()` (H16 covers animations), or add a class with a few lines of JavaScript. Whichever you use, make sure nothing below the header jumps when it changes size.

## Quick reference

| You want | Write |
|---|---|
| A box in a line that takes a width | `display: inline-block` |
| Gone: not drawn, no space, not read | `display: none` or the `hidden` attribute |
| Invisible but keeping its space | `visibility: hidden` |
| Read out but not shown | a visually hidden class (clip-path, 1px, absolute) |
| Pin something to a corner of its parent | parent `position: relative`; child `position: absolute; top: ...; right: ...;` |
| Stay in the window as the page scrolls | `position: fixed; bottom: 1rem; right: 1rem;` |
| Stick to the top once scrolled to | `position: sticky; top: 0;` |
| Clip overflow without breaking sticky | `overflow: clip` |
| Draw on top | `z-index` on a positioned element, compared within its stacking context |
| Text wrapping around an image | `float: left` with a margin |
| Contain floats | `display: flow-root` on the container |
| A link to the top of the page | `href="#top"`, with no element of that id |

## Self-check

**1.** What's an absolutely positioned element positioned against?

:::answer
Its containing block: the nearest ancestor with a `position` other than `static`. If there isn't one, the initial containing block, which is the size of the window at the top of the page.
:::

**2.** What's the difference between `relative` and `absolute` positioning, for the space the element takes?

:::answer
A relatively positioned element keeps its space in the flow, and only its drawing moves. An absolutely positioned element takes no space, and other elements close up as if it weren't there.
:::

**3.** Why can an element with `z-index: 9999` be behind one with `z-index: 2`?

:::answer
z-index only compares elements in the same stacking context. If the 9999 element is inside an ancestor that creates a stacking context with a lower z-index than the other element's, the whole ancestor, with everything inside it, is drawn below.
:::

**4.** A sticky header stopped sticking after someone added `overflow: hidden` to a wrapper. Why?

:::answer
`overflow: hidden` makes the wrapper a scrolling container, and sticky elements stick within their nearest scrolling container. The wrapper itself scrolls away with the page, taking the header with it. `overflow: clip` clips without creating a scrolling container.
:::

**5.** What are floats still used for?

:::answer
Wrapping text around something, like an image or a pull quote. Page layout is done with flexbox and grid.
:::

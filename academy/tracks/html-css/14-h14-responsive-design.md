---
title: "H14: Responsive design"
group: "Part 3: Layout"
summary: Mobile-first CSS, media queries, breakpoints from content, container queries, fluid type with clamp(), responsive images in CSS, and testing with the device toolbar.
decks: [web-dev]
---
## What you'll learn

- The viewport meta tag, and why every page needs it
- **Mobile first**: base styles for small screens, `min-width` queries to add to them
- Choosing breakpoints from your **content**, not from a list of devices
- Media features: `prefers-color-scheme`, `prefers-reduced-motion`, `hover` and `pointer`
- **Container queries**, for components that adapt to the space they're given
- Fluid sizes with `clamp()`
- Images, tables and code blocks that don't break small screens
- Testing with the DevTools device toolbar, and on a real phone

People will read your pages on a 320px phone, a 1600px monitor, and everything in between. **Responsive design** means one page, one set of HTML, that works well at all of those widths. Grid and flexbox (H12, H13) already do a lot of it; this module adds the tools for the rest.

## The viewport meta tag

In H6, every page's `head` had this line:

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

Without it, phone browsers assume the page was designed for a desktop: they lay it out about 980px wide and shrink the result to fit the screen, so the text is tiny and your media queries see a 980px window. With it, the layout width is the phone's real width in CSS pixels (often 360 to 430). Leave out anything that stops zooming, such as `maximum-scale=1` or `user-scalable=no`: people who need bigger text rely on it.

## Mobile first, and media queries

A **media query** applies CSS only when a condition about the screen is true. **Mobile first** means writing the base styles for the narrowest screen, which are usually the simplest (one column), then adding layout with `min-width` queries as space appears:

```html run
<style>
  /* Mobile first: one column for everyone... */
  .layout { display: grid; gap: 0.5rem; }
  .layout > * { padding: 0.75rem; background: lightsteelblue; }
  /* ...then two, once there's room for them. */
  @media (min-width: 40rem) {
    .layout { grid-template-columns: 2fr 1fr; }
  }
</style>
<div class="layout">
  <main>Main content</main>
  <aside>Sidebar: below the main content on a narrow screen, beside it on a wide one.
    Drag the preview narrower or wider to see it switch at 40rem (640px).</aside>
</div>
```

At 400px wide, the aside sits below the main content; at 900px, beside it. Working this way, small screens get the simple CSS, and each query only *adds*. The opposite, desktop first with `max-width` queries, means undoing wide layouts for every small screen.

Use `rem` in media queries (`40rem` rather than `640px`): if someone has set a bigger default font, the layout switches earlier, to suit their bigger text.

### Breakpoints come from the content

There's no list of "phone, tablet, desktop" widths worth designing for: there are hundreds of screen sizes. Instead, **make the window narrower until the design looks wrong**, then add a breakpoint just before that point. Start at 320px and widen: when lines of text get too long, or a column has room for two, that's a breakpoint. Most pages need two or three at most, and with `auto-fit` grids and wrapping flexbox, many components need none.

## Other media features

Width is only one thing a media query can ask about:

```html run
<style>
  .panel { padding: 1rem; background: white; color: #1f2937; border: 1px solid #cbd5e1; }
  .spinner { display: inline-block; width: 1rem; height: 1rem; border: 3px solid teal; border-right-color: transparent; border-radius: 50%; animation: spin 1s linear infinite; vertical-align: middle; }
  @keyframes spin { to { transform: rotate(1turn); } }
  .tip::after { content: " (tap)"; }

  @media (prefers-color-scheme: dark) {
    .panel { background: #0f172a; color: #e2e8f0; border-color: #334155; }
  }
  @media (prefers-reduced-motion: reduce) {
    .spinner { animation: none; }
  }
  @media (hover: hover) and (pointer: fine) {
    .tip::after { content: " (hover)"; }
  }
</style>
<div class="panel">
  <p><span class="spinner"></span> Loading...</p>
  <p class="tip">Details on demand</p>
</div>
```

- **`prefers-color-scheme: dark`**: the person has chosen a dark theme for their system. H15 shows how to build a full light and dark theme with custom properties.
- **`prefers-reduced-motion: reduce`**: the person has asked for less motion (moving things can make some people feel ill). Stop or reduce animations.
- **`hover: hover` and `pointer: fine`**: the main input is a mouse or trackpad, which can hover and point precisely. On a touch screen, both are false. Never hide things behind hover only: touch screens can't hover.

In Chrome with no preferences set, the panel was white, the spinner spun, and the tip said "(hover)". With dark mode and reduced motion turned on, the panel turned dark blue (`rgb(15, 23, 42)`) and the spinner stopped. On an emulated touch phone, the tip said "(tap)". You can try all of these in DevTools: open the **Rendering** panel (in the ⋮ menu, under More tools) and use "Emulate CSS media feature".

## Container queries

A media query asks about the *window*. But a component often lives in places of different widths: a card might be in a wide main column on one page and a narrow sidebar on another. A **container query** asks about the width of the element the component is *in*:

```html run
<style>
  .wide { width: 34rem; }
  .narrow { width: 14rem; }
  .slot { container-type: inline-size; margin-bottom: 1rem; }   /* "my children may ask how wide I am" */

  .note { display: grid; gap: 0.5rem; padding: 0.75rem; border: 1px solid gray; }
  .note .icon { width: 3rem; height: 3rem; border-radius: 0.5rem; background: teal; }
  .note h1 { margin: 0; font-size: 1rem; }
  .note p { margin: 0; }

  @container (min-width: 22rem) {             /* when the slot is at least 22rem wide */
    .note { grid-template-columns: 3rem 1fr; align-items: start; }
    .note .icon { grid-row: span 2; }
  }
</style>
<div class="slot wide">
  <article class="note"><div class="icon"></div><h1>In a wide slot</h1><p>The icon sits beside the text.</p></article>
</div>
<div class="slot narrow">
  <article class="note"><div class="icon"></div><h1>In a narrow slot</h1><p>The same component stacks.</p></article>
</div>
```

Two steps:

1. Mark the parent as a **container** with `container-type: inline-size` ("my children may ask how wide I am").
2. Write `@container (min-width: ...)` rules for the children.

The same `.note` component put its icon beside the text in the 34rem slot, and stacked in the 14rem slot, in the same window. A container can't style itself from its own query, only what's inside it, which is why each note sits inside a `.slot`. You can name containers (`container-name: card`, then `@container card (min-width: ...)`) when they're nested.

Use media queries for page layout (how many columns the page has), and container queries for components (how a card lays out in whatever column it's put in).

## Fluid sizes with `clamp()`

`clamp(min, preferred, max)` (from H10) picks the preferred value, kept between the min and max. With a preferred value that mixes `rem` and `vw` (a percentage of the window's width), sizes grow smoothly with the window instead of jumping at breakpoints:

```css
h1 { font-size: clamp(1.75rem, 1.2rem + 2.5vw, 2.75rem); }
```

In the project, this heading is 28px at 320px wide, 38.4px at 768px, and stops at 44px from about 1000px. Always include a `rem` part in the preferred value: `vw` alone doesn't grow when someone zooms, which can stop text from getting bigger.

## Images, tables and code

Three things that most often make a page scroll sideways on a phone:

**Images.** An image is its own size by default, so a 1200px photo is 1200px wide on a 360px phone. The fix goes in every stylesheet:

```css
img { max-width: 100%; height: auto; }
```

Keep the `width` and `height` attributes in the HTML: the browser uses them to reserve the right space before the image loads (H3). To fill a box of a set shape without stretching, add `aspect-ratio` and `object-fit`:

```html run
<style>
  img { display: block; max-width: 100%; height: auto; }    /* never wider than its container */
  .frame { width: 10rem; aspect-ratio: 1; border: 2px solid gray; margin-bottom: 0.5rem; }
  .frame img { width: 100%; height: 100%; }
  .fill { object-fit: fill; }                               /* the default: stretched */
  .cover { object-fit: cover; }                             /* fills the box, crops the rest */
  .contain { object-fit: contain; }                         /* fits inside, with gaps */
</style>
<img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="Hills under a blue sky, with a yellow sun" width="400" height="200">
<p>A 400 × 200 image in a square box, three ways:</p>
<div class="frame"><img class="fill" src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="Stretched: hills squashed out of shape"></div>
<div class="frame"><img class="cover" src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="Cover: the middle of the hills, cropped"></div>
<div class="frame"><img class="contain" src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="Contain: the whole picture, with space above and below"></div>
```

In a 300px window, the first image shrank from 400 × 200 to 284 × 142, keeping its shape. In the 160px squares, `fill` stretched the picture, `cover` filled the square and cropped the sides, and `contain` showed all of it with space above and below.

**Tables and code** can't shrink the way text can. Let them scroll inside their own box:

```html run
<style>
  .table-wrap { overflow-x: auto; max-width: 100%; border: 1px solid gray; }
  table { border-collapse: collapse; min-width: 32rem; }
  th, td { padding: 0.4rem 0.75rem; border-bottom: 1px solid #ccc; text-align: left; white-space: nowrap; }
  pre { overflow-x: auto; padding: 0.75rem; background: #1e293b; color: #e2e8f0; }
</style>
<div class="table-wrap" role="region" aria-labelledby="sizes-caption" tabindex="0">
  <table>
    <caption id="sizes-caption">Screen widths people use (examples)</caption>
    <thead><tr><th>Device</th><th>Width in CSS pixels</th><th>Orientation</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td>Small phone</td><td>320</td><td>portrait</td><td>the narrowest to design for</td></tr>
      <tr><td>Tablet</td><td>768</td><td>portrait</td><td>also small laptops in split view</td></tr>
    </tbody>
  </table>
</div>
<pre><code>const message = "A long line of code scrolls inside its own box instead of widening the page";</code></pre>
```

At 360px, the page stayed 360px wide; the table scrolled inside its 591px-wide region, and the code inside the `pre`. The wrapper has `role="region"`, a label and `tabindex="0"` so that keyboard users can reach it and scroll it with the arrow keys.

## Testing

- **The device toolbar.** In DevTools, press the phone and tablet icon (or Ctrl+Shift+M, Cmd+Shift+M on a Mac). Pick a device, or choose "Responsive" and drag the width. Start at 320px and widen slowly, watching for overflow and lines that get too long.
- **Find what overflows.** If the page scrolls sideways, paste this into the Console to list the elements that reach past the right edge: `[...document.querySelectorAll("body *")].filter(e => e.getBoundingClientRect().right > innerWidth)`. The first element in the list is usually the culprit; the rest are often its children. Or add `* { outline: 1px solid red; }` for a moment to see every box.
- **Zoom.** Zoom the desktop browser to 200%: the layout should still work, as a narrower one (WCAG asks for this).
- **A real phone.** Emulation doesn't show everything: touch targets that are too small, text you need to squint at, or the on-screen keyboard covering a form. Open the page on a phone too. To reach a page from your computer, put both on the same Wi-Fi and serve the folder with `python3 -m http.server`, then visit your computer's address on port 8000.

## Practice

**1. No viewport tag.** Your page looks fine in the device toolbar but tiny on your phone. What's the most likely cause?

:::answer
The page is missing `<meta name="viewport" content="width=device-width, initial-scale=1">`. Without it, the phone lays the page out about 980px wide and shrinks it to fit, and media queries see 980px.
:::

**2. The alert card, done properly.** In H13's dashboard, make the alert card span two columns when there's room for three or more, and one column otherwise. A `grid-column: span 2` on its own doesn't work: in the one-column grid at 320px, it made grid add a second column, and the page scrolled to 407px.

:::hint
Make `main` a container, and work out how wide it must be to hold three 14rem columns and their gaps.
:::

:::solution
Add to the H13 dashboard's CSS:

```css
    /* Practice 2: main reports its width to the cards inside it */
    main { container-type: inline-size; }
    @container (min-width: 44rem) {      /* room for three 14rem columns and two gaps */
      .card.alert { grid-column: span 2; }
    }
```

Three 14rem columns and two 1rem gaps need 44rem. Measured: at 320px and 800px (one and two columns), the alert card is the same width as the others; at 1100px (three columns) it's 547px to the others' 265px; at 1600px (four columns), 496px to 240px. Nothing scrolls sideways at any width.
:::

**3. A sidebar that waits for room.** Look at the project solution below. At 768px, the featured card is still stacked; at 1000px, its picture moves beside its text. Why, when the media query for the aside switches at 48rem?

:::answer
The card responds to its *container's* width, not the window's. At 768px the aside takes 16rem beside the main column, so the featured card's slot is only 424px, less than the 30rem (480px) its container query needs. At 1000px, the slot is 656px.
:::

## Project: Make it responsive

> [!PROJECT]
> Take your H6 personal site (`~/CodingLab/html-css/h06/`), copy it to `~/CodingLab/html-css/h14/`, and make it work from **320px** to a wide desktop:
> 1. Mobile first: one column on a phone, with the `aside` beside `main` when there's room.
> 2. A header whose links stay big enough to tap, and wrap rather than overflow.
> 3. Project cards (your `article`s) in a grid, where **each card lays itself out with a container query**: picture above the text when narrow, beside it when wide. Make the newest project a featured card across the whole row.
> 4. Fluid heading and body sizes with `clamp()`, fluid images, and no sideways scrolling at any width.
> 5. Animations or transitions only when the person hasn't asked for reduced motion.

:::hint
Start with the H6 HTML, and add only `div`s that the layout needs (a wrapper for the page grid, one slot for each card's container). Test at 320, 400, 768, 1000 and 1400px.
:::

:::solution Project solution
`index.html`, with the H6 `head` (which already has the viewport tag) and this body. The pictures are small inline SVGs here so the example works on its own; yours can be files in `images/`.

```html run
<style>
  *, *::before, *::after { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, sans-serif; line-height: 1.5;
         font-size: clamp(1rem, 0.9rem + 0.4vw, 1.125rem); background: #f8fafc; color: #1e293b; }
  img { display: block; max-width: 100%; height: auto; }
  a { color: #0f5f8a; }
  .skip { position: absolute; left: -9999px; }
  .skip:focus { left: 1rem; top: 1rem; padding: 0.5rem 1rem; background: #ffd400; color: #000; }

  /* Header: logo and links wrap onto two lines when there isn't room for one */
  .site-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
                 gap: 0.5rem 1.5rem; padding: 0.75rem 1rem; background: #0b1220; }
  .site-header a { color: #e2e8f0; }
  .site-header p { margin: 0; font-weight: 700; }
  .site-header ul { display: flex; flex-wrap: wrap; gap: 0.25rem 1rem; margin: 0; padding: 0; list-style: none; }
  .site-header nav a { display: inline-block; padding: 0.5rem 0.25rem; }   /* tall enough to tap */
  .site-header [aria-current="page"] { text-decoration-thickness: 3px; }

  /* Page: one column, then main beside the aside from 48rem */
  .page { display: grid; gap: 1.5rem; max-width: 70rem; margin: 0 auto; padding: 1rem; }
  @media (min-width: 48rem) {
    .page { grid-template-columns: 1fr 16rem; padding: 2rem; }
    .page footer { grid-column: 1 / -1; }
  }
  h1 { font-size: clamp(1.75rem, 1.2rem + 2.5vw, 2.75rem); line-height: 1.15; margin: 0 0 0.5rem; }

  /* Each article card lays itself out by the width IT has, wherever it is */
  .projects { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(min(18rem, 100%), 1fr)); }
  .card-slot { container-type: inline-size; }
  .card-slot.featured { grid-column: 1 / -1; }   /* the newest project gets the whole row */
  .card { display: grid; gap: 0.75rem; padding: 1rem; background: white; border: 1px solid #cbd5e1; border-radius: 0.5rem; }
  .card img { width: 100%; aspect-ratio: 2 / 1; object-fit: cover; border-radius: 0.25rem; }
  .card h2, .card p { margin: 0; }
  .card h2 { line-height: 1.2; }
  @container (min-width: 30rem) {
    .card { grid-template-columns: 10rem 1fr; align-items: start; }
    .card img { grid-row: span 3; aspect-ratio: 1; }
  }
  aside { padding: 1rem; background: #e0f2fe; border-radius: 0.5rem; align-self: start; }
  aside h2 { margin-top: 0; }

  @media (prefers-reduced-motion: no-preference) {
    a { transition: color 0.2s; }
  }
</style>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <p><a href="index.html">Sam Rivera</a></p>
  <nav aria-label="Main">
    <ul>
      <li><a href="index.html" aria-current="page">Home</a></li>
      <li><a href="about.html">About</a></li>
    </ul>
  </nav>
</header>
<div class="page">
  <main id="main" tabindex="-1">
    <h1>Learning web development</h1>
    <p>I'm working through HTML and CSS. Here's what I've made so far.</p>
    <div class="projects">
      <div class="card-slot featured">
        <article class="card">
          <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="" width="400" height="200">
          <h2>A recipe page</h2>
          <p>My grandmother's tomato pasta, marked up with lists, a definition list for the timings, and a quote. <a href="recipe.html">See the recipe</a></p>
        </article>
      </div>
      <div class="card-slot">
        <article class="card">
          <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="" width="400" height="200">
          <h2>An event sign-up form</h2>
          <p>Every input type I could find, with labels, help text and validation. <a href="form.html">Try the form</a></p>
        </article>
      </div>
    </div>
  </main>
  <aside aria-labelledby="next">
    <h2 id="next">Up next</h2>
    <p>JavaScript, starting with values and variables.</p>
  </aside>
  <footer>
    <p>© 2026 Sam Rivera. Made by hand, in HTML and CSS.</p>
  </footer>
</div>
```

Checked in Chrome:

| Width | Aside | Featured card | Other card | Heading | Body text |
|---|---|---|---|---|---|
| 320px | below main | stacked, 288px | stacked, 288px | 28px | 16px |
| 768px | beside main | stacked, 424px | stacked, 424px | 38.4px | 17.5px |
| 1000px | beside | picture beside text, 656px | stacked, 320px | 44px | 18px |
| 1400px | beside | beside, 776px | stacked, 380px | 44px | 18px |

The page is never wider than the window, and the header's links are 40px or more tall at every width. The `.page` stops growing at 70rem, so lines don't get too long on very wide screens.
:::

> [!CHALLENGE]
> Add a dark theme with `prefers-color-scheme: dark`. Check every colour pair for contrast (H10) in both themes, and test it with the Rendering panel's emulation.

## Quick reference

| You want | Write |
|---|---|
| Real phone widths | `<meta name="viewport" content="width=device-width, initial-scale=1">` |
| Add layout from a width up | `@media (min-width: 48rem) { ... }` |
| Dark mode | `@media (prefers-color-scheme: dark) { ... }` |
| Less motion | `@media (prefers-reduced-motion: reduce) { ... }` |
| Mouse or trackpad only | `@media (hover: hover) and (pointer: fine) { ... }` |
| A container | `container-type: inline-size` (and `container-name: x`) |
| Style by the container's width | `@container (min-width: 30rem) { ... }` |
| Fluid size | `font-size: clamp(1rem, 0.9rem + 0.4vw, 1.125rem)` |
| Images that shrink | `img { max-width: 100%; height: auto; }` |
| Fill a shape without stretching | `aspect-ratio: 1; object-fit: cover;` |
| Wide table or code | wrapper with `overflow-x: auto` |

## Self-check

**1.** What does "mobile first" mean in CSS?

:::answer
Writing the base styles for the smallest screens, then adding layout for wider ones with `min-width` media queries.
:::

**2.** How should you choose breakpoints?

:::answer
From the content: make the window narrower (or wider) until the design stops working, and add a breakpoint there. Not from a list of device sizes.
:::

**3.** What's the difference between a media query and a container query?

:::answer
A media query asks about the window (or the person's settings). A container query asks about the size of an ancestor marked with `container-type`, so a component can adapt to whatever space it's placed in.
:::

**4.** Why include a `rem` part in a `clamp()` that uses `vw`?

:::answer
`vw` alone doesn't change when someone zooms in, so text sized only in `vw` may not get bigger. The `rem` part grows with zoom and with the person's font size setting.
:::

**5.** A table makes the page scroll sideways on a phone. What's a good fix?

:::answer
Put it in a wrapper with `overflow-x: auto` (with `role="region"`, a label and `tabindex="0"` for keyboard users), so it scrolls inside its own box and the page stays the width of the window.
:::

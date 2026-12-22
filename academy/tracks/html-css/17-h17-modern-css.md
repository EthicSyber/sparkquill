---
title: "H17: Modern CSS"
group: "Part 4: Polish and modern CSS"
summary: The features that changed how CSS is written: :has(), :is() and :where(), native nesting, logical properties, aspect-ratio, cascade layers, scroll snap, and checking browser support.
decks: [web-dev]
---
## What you'll learn

- `:has()`: style an element by what it contains
- `:is()` and `:where()`, for shorter selectors and softer specificity
- Native CSS **nesting**
- **Logical properties** (`margin-inline`, `padding-block`, `inset`) and right-to-left languages
- **Cascade layers** with `@layer`
- **Scroll snap**: a carousel with no JavaScript
- Checking support with MDN, caniuse.com and `@supports`

CSS has changed more since 2020 than in the ten years before. Things that once needed JavaScript or a tool such as Sass are now built in, and work in every current browser. You'll meet older CSS in real projects, so it helps to know both: this module shows each modern feature, and what it replaces.

## `:has()`

`:has()` matches an element if something inside it matches. It's often called the "parent selector", but it can look at any descendant, or even at later siblings (`h2:has(+ p)`):

```html run
<style>
  .card { display: grid; gap: 0.5rem; padding: 1rem; border: 1px solid #94a3b8; border-radius: 0.5rem; margin-bottom: 1rem; max-width: 30rem; }
  .card h1, .card p { margin: 0; font-size: 1rem; }
  .card img { width: 100%; height: auto; }
  /* Only cards that contain an image get two columns */
  .card:has(img) { grid-template-columns: 8rem 1fr; }
  .card:has(img) img { grid-row: span 2; }

  /* A field whose input is invalid, after the person has typed: red label and border */
  .field:has(input:user-invalid) label { color: #b91c1c; }
  .field:has(input:user-invalid) input { border-color: #b91c1c; }
  input { border: 2px solid #64748b; padding: 0.25rem; font: inherit; }
</style>
<article class="card"><img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="" width="400" height="200"><h1>With a picture</h1><p>Two columns.</p></article>
<article class="card"><h1>Without one</h1><p>One column, same class.</p></article>
<div class="field">
  <label for="email">Email</label>
  <input id="email" type="email" autocomplete="email">
  <p>Type <kbd>sam@</kbd> and press Tab, then finish the address.</p>
</div>
```

- The two cards have the same class. Chrome gave the one with an image two columns (128px and 344px) and the other one column, from `.card:has(img)`.
- `.field:has(input:user-invalid) label` colours the *label* when the input inside the same field is invalid. Before `:has()`, that needed JavaScript. `:user-invalid` only matches after the person has interacted: in Chrome, the label stayed black while "sam@" was being typed, turned red (`rgb(185, 28, 28)`) when they pressed Tab, and went back to black as soon as the address was complete. (`:invalid` would have made an empty required field red before anyone had touched it.)

## `:is()` and `:where()`

Both take a list of selectors and match any of them, which shortens long lists:

```html run
<style>
  /* :is() matches any of the list, so these two rules are the same */
  article h1, article h2, aside h1, aside h2 { font-family: Georgia, serif; }
  :is(article, aside) :is(h1, h2) { font-family: Georgia, serif; }

  /* Specificity: :is() takes its strongest item; :where() counts for nothing */
  :is(#intro, .lead) a { color: purple; }     /* (1, 0, 1): as strong as an id */
  :where(#intro, .lead) a { color: green; }   /* (0, 0, 1): easy to override */
  a { color: #0c4f75; }                       /* (0, 0, 1) and later, so it wins over :where() */
</style>
<p class="lead"><a href="#">A link in the lead paragraph</a></p>
```

The difference is **specificity** (H8):

- `:is()` counts as its *most specific* item. `:is(#intro, .lead) a` counts as an id selector, even when it matched `.lead`. That's why the link is purple (Chrome: `rgb(128, 0, 128)`): the plain `a` rule later on can't beat it.
- `:where()` always counts as **zero**. `:where(#intro, .lead) a` is as weak as `a` alone, so it's easy to override. Use it for defaults that you expect to change: resets, and styles in a shared library.

## Nesting

Rules can now go inside other rules, as in Sass:

```html run
<style>
  .card {
    padding: 1rem;
    border: 1px solid #94a3b8;

    & h1 { margin: 0 0 0.5rem; font-size: 1.1rem; }   /* .card h1 */
    & a { color: #0c4f75; }                           /* .card a */
    &:hover { border-color: #0c4f75; }                 /* .card:hover */
    &.featured { border-width: 3px; }                  /* .card.featured */

    @media (min-width: 40rem) {                        /* a media query, inside the rule */
      padding: 2rem;
    }
  }
</style>
<article class="card featured">
  <h1>Nested CSS</h1>
  <p>Every rule for the card in one block. <a href="#">A link</a></p>
</article>
```

`&` stands for the outer selector: `& h1` inside `.card` is `.card h1`, `&:hover` is `.card:hover`, and `&.featured` is `.card.featured`. Media queries can go inside a rule too. Chrome gave the card 32px of padding at 800px wide and 16px at 400px.

Nest a level or two, not more: `.page { & main { & .card { & h1 { ... } } } }` makes `.page main .card h1`, a very specific selector that's hard to override (H8). Nesting is for keeping one component's rules together, not for copying the HTML's structure.

## Logical properties

`margin-left` and `padding-right` assume text runs left to right. In Arabic, Hebrew or Persian, it runs right to left, and in some Chinese and Japanese layouts, top to bottom. **Logical properties** are named after the direction of the text instead:

- **inline**: the direction text runs in a line (left to right in English). `-inline-start` is where lines begin.
- **block**: the direction lines stack in (top to bottom). `-block-start` is the top in English.

```html run
<style>
  .note {
    border-inline-start: 4px solid teal;      /* the side where lines start */
    padding-inline: 1rem 0.5rem;              /* start, end */
    padding-block: 0.5rem;                    /* top and bottom, in horizontal text */
    margin-block-end: 1rem;
    text-align: start;
  }
</style>
<p class="note">English starts on the left, so the border is on the left.</p>
<p class="note" dir="rtl" lang="ar">العربية تبدأ من اليمين، لذلك الحد على اليمين.</p>
```

The same class gave the English note a 4px border on the left with 16px padding on the left and 8px on the right; in the `dir="rtl"` note, Chrome put the border and the 16px on the right. Useful ones: `margin-inline: auto` (centring), `padding-block`, `inline-size` and `block-size` (width and height), `inset: 0` (top, right, bottom and left at once), `text-align: start`. Use them by default; there's no cost, and your layout works if your site is ever translated.

## `aspect-ratio`

Covered in H14 for images, and useful anywhere: `aspect-ratio: 16 / 9` on a video embed or a placeholder keeps its shape at any width, with no padding tricks.

## Cascade layers

**Layers** put your CSS into ordered groups. A rule in a later layer beats a rule in an earlier one, *whatever the specificity*:

```html run
<style>
  @layer base, components;                     /* the order: later layers win */

  @layer components {
    .button { background: teal; color: white; }
  }
  @layer base {
    #main .button { background: gray; }       /* much more specific, but in an earlier layer */
  }
  .button { border-radius: 999px; }            /* not in a layer: beats every layer */
  button { padding: 0.5rem 1rem; border: 0; font: inherit; }
</style>
<div id="main"><button class="button">Which colour?</button></div>
```

`#main .button` is far more specific than `.button`, but it's in the `base` layer, which comes before `components` in the `@layer base, components;` line, so the button is teal (Chrome: `rgb(0, 128, 128)`). CSS that isn't in any layer beats every layer, which is how the plain `.button` rule rounded the corners.

The usual order is low to high: a reset, base styles for elements, components, then utilities. A third-party stylesheet can go into an early layer, so your own CSS beats it without fighting its specificity. H20 organises a whole stylesheet with them.

## Scroll snap

**Scroll snap** makes a scrolling box come to rest at set points: the start of each slide in a carousel, for example. The project uses it:

```css
.carousel { overflow-x: auto; scroll-snap-type: x mandatory; }
.slide { scroll-snap-align: start; }
```

`mandatory` always snaps to a point; `proximity` only snaps when the scroll ends near one. `scroll-padding` on the box adjusts where the snap points sit.

## Checking support

Before using a new feature, check that it works where your visitors are:

- **MDN** (developer.mozilla.org): each feature's page ends with a browser compatibility table, and shows a **Baseline** badge. "Baseline widely available" means it has worked in all the main browsers for at least two and a half years; "newly available" means it works in all of them now, but recently.
- **caniuse.com**: support by browser version, and a percentage of web users who have it.

In CSS, `@supports` applies rules only where a feature works:

```html run
<style>
  .panel { padding: 1rem; border: 2px solid gray; }
  @supports selector(:has(*)) {
    .panel:has(:checked) { border-color: green; }
  }
  @supports not (text-wrap: pretty) {
    .note::after { content: " (this browser doesn't support text-wrap: pretty)"; }
  }
</style>
<div class="panel"><label><input type="checkbox" checked> The border turns green where :has() works.</label></div>
<p class="note">A paragraph.</p>
```

`@supports (property: value)` tests a property, `@supports selector(...)` a selector, and `not`, `and` and `or` combine them. In Chrome, the border turned green, and the `not` message didn't show. Most of the time you don't need it: a browser ignores CSS it doesn't understand, so plan for the feature being missing (the page should still work, just a little plainer) and add `@supports` when the fallback needs its own rules.

## Practice

**1. Checked options.** Make a list of checkbox options where the label of each checked option is bold, with a coloured border and background, using no JavaScript.

:::solution
```html run
<style>
  .option { display: block; padding: 0.5rem; border: 1px solid #cbd5e1; border-radius: 0.25rem; margin-block-end: 0.5rem; }
  .option:has(input:checked) { font-weight: 700; border-color: #0c4f75; background: #e0f2fe; }
</style>
<fieldset>
  <legend>Toppings</legend>
  <label class="option"><input type="checkbox" checked> Tomato</label>
  <label class="option"><input type="checkbox"> Basil</label>
  <label class="option"><input type="checkbox"> Olives</label>
</fieldset>
```

Chrome computed a font weight of 700 for the checked option and 400 for the others. Ticking or unticking a box updates it straight away.
:::

**2. A modern refactor.** Rewrite this CSS with nesting and logical properties, so that the alert works in right-to-left text too:

```html run
<style>
  .alert { padding-left: 1rem; padding-right: 0.5rem; border-left: 4px solid #b45309; margin-bottom: 1rem; }
  .alert h1 { margin-top: 0; font-size: 1rem; }
  .alert p { margin-bottom: 0; }
  .alert a { color: #92400e; }
  .alert a:hover { text-decoration: none; }
</style>
<div class="alert"><h1>Heads up</h1><p>Old-style CSS. <a href="#">Details</a></p></div>
<div class="alert" dir="rtl"><h1>Heads up</h1><p>Right to left. <a href="#">Details</a></p></div>
```

:::solution
```html run
<style>
  .alert {
    padding-inline: 1rem 0.5rem;
    border-inline-start: 4px solid #b45309;
    margin-block-end: 1rem;

    & h1 { margin-block-start: 0; font-size: 1rem; }
    & p { margin-block-end: 0; }
    & a {
      color: #92400e;
      &:hover { text-decoration: none; }
    }
  }
</style>
<div class="alert"><h1>Heads up</h1><p>Modern CSS. <a href="#">Details</a></p></div>
<div class="alert" dir="rtl"><h1>Heads up</h1><p>Right to left. <a href="#">Details</a></p></div>
```

For the left-to-right alert, Chrome computed the same values before and after: 16px padding on the left, 8px on the right, a 4px left border, 16px below, and the same link colour. For the right-to-left alert, the old CSS kept the border on the left (the wrong side, where lines end); the new CSS moved the border and the 16px to the right.
:::

**3. Which wins?** `@layer base, theme;`, then in `theme`: `a { color: green; }`, and in `base`: `nav#main a.link { color: red; }`. What colour are links in `nav#main`?

:::answer
**Green**. Layers are compared before specificity, and `theme` comes after `base` in the `@layer` list, so its rule wins however specific the `base` rule is.
:::

## Project: Modern refactor and carousel

> [!PROJECT]
> In `~/CodingLab/html-css/h17/index.html`, build a photo carousel with no JavaScript, written in modern CSS:
> 1. A row of photos that scrolls sideways and **snaps** to each one, with the next photo peeking in so people can tell there's more.
> 2. Keyboard access: the carousel can be focused and scrolled with the arrow keys, and a list of links jumps to each photo.
> 3. Smooth scrolling to a photo from its link, except under reduced motion.
> 4. Captions are optional; only photos that have one get an accent line under it, using `:has()`.
> 5. The CSS uses **layers** (reset, base, components), **nesting**, and **logical properties** throughout, and nothing scrolls sideways except the carousel.

:::hint
`display: grid; grid-auto-flow: column; grid-auto-columns: 85%` puts the slides in a row, each 85% of the carousel's width. Give the carousel `tabindex="0"`, `role="region"` and an `aria-label` so it can be focused and is announced. Links to `#slide-3` scroll the carousel to that slide, and `:target` can mark it.
:::

:::solution Project solution
```html run
<style>
  @layer reset, base, components;          /* later layers win; anything unlayered beats them all */

  @layer reset {
    *, *::before, *::after { box-sizing: border-box; }
    img { display: block; max-width: 100%; height: auto; }
    figure { margin: 0; }
  }

  @layer base {
    body { font-family: system-ui, sans-serif; line-height: 1.5; color: #1e293b; }
    a { color: #0c4f75; }
    :focus-visible { outline: 3px solid #0c4f75; outline-offset: 2px; }
  }

  @layer components {
    .gallery {
      max-inline-size: 40rem;
      margin-inline: auto;

      & h1 { font-size: 1.5rem; margin-block: 0 0.5rem; }
    }

    .carousel {
      display: grid;
      grid-auto-flow: column;
      grid-auto-columns: 85%;                /* the next slide peeks in: a hint there's more */
      gap: 1rem;
      overflow-x: auto;
      overscroll-behavior-x: contain;        /* don't swipe the browser back a page */
      scroll-snap-type: x mandatory;         /* always come to rest on a slide */
      scroll-padding-inline: 0.5rem;
      padding-block-end: 0.75rem;            /* room for the scrollbar */

      @media (prefers-reduced-motion: no-preference) {
        scroll-behavior: smooth;             /* glide to a slide from the links below */
      }
    }

    .slide {
      scroll-snap-align: start;
      border-radius: 0.5rem;
      overflow: clip;
      background: #f1f5f9;

      & img { inline-size: 100%; aspect-ratio: 3 / 2; object-fit: cover; }
      & figcaption { padding: 0.5rem 1rem; }
      &:target { outline: 3px solid #0c4f75; outline-offset: -3px; }   /* the slide a link went to */
    }

    /* Captions are optional: only slides that have one get the accent line under it */
    .slide:has(figcaption) { border-block-end: 4px solid #0c4f75; }

    .slide-links {
      display: flex; flex-wrap: wrap; gap: 0.25rem 1rem;
      padding: 0; margin-block: 0.5rem 0; list-style: none;

      & a { display: inline-block; padding-block: 0.5rem; }
    }
  }
</style>
<section class="gallery" aria-labelledby="gallery-title">
  <h1 id="gallery-title">The same hills, four ways</h1>
  <div class="carousel" role="region" aria-label="Photos, scroll sideways" tabindex="0">
      <figure class="slide" id="slide-1">
        <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27600%27%20height%3D%27400%27%20viewBox%3D%270%200%20600%20400%27%3E%3Crect%20width%3D%27600%27%20height%3D%27400%27%20fill%3D%27%230ea5e9%27/%3E%3Ccircle%20cx%3D%27470%27%20cy%3D%27100%27%20r%3D%2745%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M0%20300%20L150%20170%20L300%20300%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M200%20300%20L380%20130%20L560%20300%20Z%27%20fill%3D%27%23166534%27%20opacity%3D%270.8%27/%3E%3Crect%20y%3D%27300%27%20width%3D%27600%27%20height%3D%27100%27%20fill%3D%27%233f2a14%27/%3E%3C/svg%3E" alt="Hills under a blue morning sky" width="600" height="400">
        <figcaption>Morning</figcaption>
      </figure>
      <figure class="slide" id="slide-2">
        <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27600%27%20height%3D%27400%27%20viewBox%3D%270%200%20600%20400%27%3E%3Crect%20width%3D%27600%27%20height%3D%27400%27%20fill%3D%27%23f97316%27/%3E%3Ccircle%20cx%3D%27470%27%20cy%3D%27100%27%20r%3D%2745%27%20fill%3D%27%23fef08a%27/%3E%3Cpath%20d%3D%27M0%20300%20L150%20170%20L300%20300%20Z%27%20fill%3D%27%237c2d12%27/%3E%3Cpath%20d%3D%27M200%20300%20L380%20130%20L560%20300%20Z%27%20fill%3D%27%237c2d12%27%20opacity%3D%270.8%27/%3E%3Crect%20y%3D%27300%27%20width%3D%27600%27%20height%3D%27100%27%20fill%3D%27%233f2a14%27/%3E%3C/svg%3E" alt="The same hills in orange sunset light" width="600" height="400">
        <figcaption>Sunset</figcaption>
      </figure>
      <figure class="slide" id="slide-3">
        <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27600%27%20height%3D%27400%27%20viewBox%3D%270%200%20600%20400%27%3E%3Crect%20width%3D%27600%27%20height%3D%27400%27%20fill%3D%27%231e1b4b%27/%3E%3Ccircle%20cx%3D%27470%27%20cy%3D%27100%27%20r%3D%2745%27%20fill%3D%27%23e2e8f0%27/%3E%3Cpath%20d%3D%27M0%20300%20L150%20170%20L300%20300%20Z%27%20fill%3D%27%23312e81%27/%3E%3Cpath%20d%3D%27M200%20300%20L380%20130%20L560%20300%20Z%27%20fill%3D%27%23312e81%27%20opacity%3D%270.8%27/%3E%3Crect%20y%3D%27300%27%20width%3D%27600%27%20height%3D%27100%27%20fill%3D%27%233f2a14%27/%3E%3C/svg%3E" alt="The hills as dark shapes under a pale moon" width="600" height="400">
        <figcaption>Night</figcaption>
      </figure>
      <figure class="slide" id="slide-4">
        <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27600%27%20height%3D%27400%27%20viewBox%3D%270%200%20600%20400%27%3E%3Crect%20width%3D%27600%27%20height%3D%27400%27%20fill%3D%27%2394a3b8%27/%3E%3Ccircle%20cx%3D%27470%27%20cy%3D%27100%27%20r%3D%2745%27%20fill%3D%27%23cbd5e1%27/%3E%3Cpath%20d%3D%27M0%20300%20L150%20170%20L300%20300%20Z%27%20fill%3D%27%23334155%27/%3E%3Cpath%20d%3D%27M200%20300%20L380%20130%20L560%20300%20Z%27%20fill%3D%27%23334155%27%20opacity%3D%270.8%27/%3E%3Crect%20y%3D%27300%27%20width%3D%27600%27%20height%3D%27100%27%20fill%3D%27%233f2a14%27/%3E%3C/svg%3E" alt="Grey hills under a cloudy sky" width="600" height="400">
      </figure>
  </div>
  <nav aria-label="Photos">
    <ul class="slide-links">
      <li><a href="#slide-1">Morning</a></li>
      <li><a href="#slide-2">Sunset</a></li>
      <li><a href="#slide-3">Night</a></li>
      <li><a href="#slide-4">Rain</a></li>
    </ul>
  </nav>
</section>
```

Checked in Chrome:

| | 360px wide | 700px wide |
|---|---|---|
| Page width | 360px (no sideways scroll) | 700px |
| Slide width | 292px, with the next one peeking in | 544px |
| Scrolled 100px, let go | comes to rest at 300px, the start of slide 2 | 552px, slide 2 |
| Scrolled 200px more | 609px, slide 3 | 1112px, slide 3 |
| Arrow key, with the carousel focused | moves to the next snap point | the same |

The "Night" link scrolled the carousel to slide 3 and outlined it. With no motion preference it glided there (0.1 seconds in, it had gone 93px of 1112); with reduced motion, it jumped straight there. The three photos with captions have a 4px accent line under them, and the uncaptioned "Rain" photo has none. The page itself didn't scroll vertically when a link was used.
:::

> [!CHALLENGE]
> Make the slide links show which photo is in view as you scroll. CSS alone can't do this in every browser yet: look up "scroll-driven animations" and "scroll markers" on MDN, check their support, and decide whether to build it with them, with a small script (J-track), or not at all.

## Quick reference

| You want | Write |
|---|---|
| A card that contains an image | `.card:has(img)` |
| A field with an invalid input (after typing) | `.field:has(input:user-invalid)` |
| Any of several | `:is(article, aside) h2` |
| A default that's easy to override | `:where(.prose) a` |
| A nested rule | `.card { & h1 { ... } &:hover { ... } }` |
| Margin at the start of lines | `margin-inline-start` |
| Top and bottom padding | `padding-block: 1rem` |
| Width | `inline-size` |
| All four sides | `inset: 0` |
| Ordered layers | `@layer reset, base, components;` and `@layer base { ... }` |
| Snap a carousel | `scroll-snap-type: x mandatory` and `scroll-snap-align: start` |
| Only where supported | `@supports (text-wrap: pretty) { ... }` |

## Self-check

**1.** What does `article:has(img)` match?

:::answer
Any `article` with an `img` somewhere inside it.
:::

**2.** What's the difference in specificity between `:is(#a, .b)` and `:where(#a, .b)`?

:::answer
`:is()` takes the specificity of its most specific item, here an id. `:where()` always has zero specificity.
:::

**3.** In a right-to-left page, which side does `padding-inline-start` apply to?

:::answer
The right, because that's where lines start in right-to-left text.
:::

**4.** A very specific rule is in an earlier layer, and a simple rule in a later one. Which wins?

:::answer
The rule in the later layer. Layer order is compared before specificity. (And CSS outside any layer beats both.)
:::

**5.** What does "Baseline widely available" mean on MDN?

:::answer
The feature has worked in all the main browsers for at least two and a half years, so it's safe to use without a fallback for most sites.
:::

---
title: "H16: Transitions, transforms and animation"
group: "Part 4: Polish and modern CSS"
summary: transform (translate, scale, rotate), transitions and timing functions, @keyframes animations, performance (transform and opacity), and respecting prefers-reduced-motion.
decks: [web-dev]
---
## What you'll learn

- `transform`: `translate`, `scale`, `rotate`, and `transform-origin`
- `transition`: which property, how long, what timing, and any delay
- `@keyframes` and the `animation` properties
- What animates cheaply (`transform` and `opacity`) and what makes the browser redo the layout
- `prefers-reduced-motion`: making motion optional
- Small, useful motion: hover feedback, a loading spinner, an attention cue
- View transitions, briefly

Motion helps when it explains something: a card lifting shows it's clickable, a spinner says "wait", a panel sliding in shows where it came from. Motion that's only decoration gets in the way, and for some people (with vestibular disorders, for example) it can cause dizziness or nausea. This module covers how to animate, and how to make every animation optional.

## Transforms

`transform` changes how an element is **drawn**: moved, scaled or rotated. It doesn't change the layout:

```html run
<style>
  .row { display: flex; gap: 1rem; align-items: center; padding: 2rem 1rem; }
  .tile { width: 4rem; height: 4rem; background: teal; color: white; display: grid; place-items: center; }
  .moved   { transform: translate(1rem, -1rem); }
  .bigger  { transform: scale(1.25); }
  .turned  { transform: rotate(20deg); }
  .corner  { transform: rotate(20deg); transform-origin: top left; }
  .both    { transform: translateX(1rem) rotate(20deg); }   /* applied right to left: rotate, then move */
</style>
<div class="row">
  <div class="tile">none</div>
  <div class="tile moved">move</div>
  <div class="tile bigger">scale</div>
  <div class="tile turned">rotate</div>
  <div class="tile corner">origin</div>
  <div class="tile both">both</div>
</div>
```

Chrome measured each tile's layout position (`offsetLeft`) at 24, 104, 184, 264, 344 and 424px: exactly 80px apart, as if nothing were transformed. Where they're *drawn* is different: the "move" tile appears 16px right and 16px up, and the scaled one is 80px wide instead of 64. Nothing around a transformed element moves to make room. That's what makes transforms good for animation.

- `translate(x, y)` moves; percentages are of the element's own size, so `translate(-50%, -50%)` moves it back by half its width and height.
- `scale(1.25)` grows; `scale(1, 0.5)` squashes.
- `rotate(20deg)` turns. `1turn` is 360deg.
- `transform-origin` is the point it turns or scales around: the centre by default. "origin" turns around its top-left corner.
- Several functions apply **right to left**: `translateX(1rem) rotate(20deg)` rotates first, then moves.

There are also separate `translate`, `scale` and `rotate` properties (`rotate: 20deg`), which can be changed and animated independently.

## Transitions

A **transition** animates a property from its old value to its new one when it changes, for example on hover:

```html run
<style>
  .button {
    background: #0f766e; color: white; border: 0; border-radius: 0.5rem; padding: 0.75rem 1.25rem; font: inherit;
    transition: background-color 0.2s ease-out, transform 0.2s ease-out;
  }
  .button:hover { background: #115e59; transform: translateY(-2px); }
  .button:active { transform: translateY(0); }

  .track { position: relative; height: 2rem; background: #e2e8f0; margin: 0.5rem 0; }
  .dot { position: absolute; left: 0; width: 2rem; height: 2rem; border-radius: 50%; background: teal;
         transition: transform 2s; }
  .track:hover .dot { transform: translateX(14rem); }
  .linear { transition-timing-function: linear; }
  .ease-in { transition-timing-function: ease-in; }
  .ease-out { transition-timing-function: ease-out; }
</style>
<p><button class="button">Hover me</button></p>
<p>Hover over each track. All three take 2 seconds:</p>
<div class="track"><div class="dot linear"></div></div>
<div class="track"><div class="dot ease-in"></div></div>
<div class="track"><div class="dot ease-out"></div></div>
<p>Top: <code>linear</code>. Middle: <code>ease-in</code> (starts slow). Bottom: <code>ease-out</code> (ends slow).</p>
```

`transition: background-color 0.2s ease-out, transform 0.2s ease-out` lists, for each property: its name, how long, and the **timing function**, which sets the speed along the way. List the properties you mean; `transition: all` also animates things you didn't plan to, and costs more.

One second into the two-second hover, Chrome measured the three dots at about 112px (`linear`: exactly half of 224), 71px (`ease-in`: starts slow) and 153px (`ease-out`: starts fast, ends slow). For things that appear or respond to the person, `ease-out` usually feels best: quick to react, gentle to finish. 0.15 to 0.3 seconds is right for most interface feedback; slower feels sluggish.

Transitions only run when a value changes, so they need a trigger: `:hover`, `:focus-visible`, a class added by JavaScript, or `[open]` on a `details`.

## Keyframe animations

An **animation** runs by itself, as many times as you ask, from a set of **keyframes**:

```html run
<style>
  @keyframes pop-in {
    from { opacity: 0; transform: translateY(1rem) scale(0.95); }
    to   { opacity: 1; transform: none; }
  }
  @keyframes pulse {
    0%, 100% { box-shadow: 0 0 0 0 rgb(185 28 28 / 0.6); }
    50%      { box-shadow: 0 0 0 0.5rem rgb(185 28 28 / 0); }
  }
  .card { padding: 1rem; border: 1px solid #94a3b8; border-radius: 0.5rem; margin-bottom: 1rem;
          animation: pop-in 0.6s ease-out both; }   /* both: hold the first frame before, the last after */
  .card:nth-child(2) { animation-delay: 0.15s; }
  .alert { display: inline-block; width: 0.75rem; height: 0.75rem; border-radius: 50%; background: #b91c1c;
           animation: pulse 2s ease-in-out infinite; }
</style>
<div class="card">First card</div>
<div class="card">Second card, 0.15s later</div>
<p><span class="alert"></span> Live</p>
```

- `@keyframes name` lists the steps: `from` and `to`, or percentages.
- `animation: pop-in 0.6s ease-out both` gives the name, duration, timing function and **fill mode**. `both` applies the first keyframe before the animation starts (during a delay) and keeps the last one after it ends. Without it, the delayed second card would flash into view, vanish, then animate.
- `animation-delay` staggers items; `infinite` (or a number) sets how many times it runs.

Keep looping animations small and rare: one pulsing dot draws the eye, ten of them is noise.

## What animates cheaply

To show each frame, the browser can do up to three kinds of work: **layout** (work out sizes and positions), **paint** (draw pixels), and **composite** (put the drawn layers together). Changing `width`, `height`, `top`, `left` or `margin` means layout, for the element *and* everything it pushes around, every frame:

```html run
<style>
  .row { display: flex; gap: 0.5rem; margin-bottom: 1rem; }
  .row div { width: 4rem; height: 3rem; background: lightsteelblue; }
  .grow-width { width: 6rem !important; }          /* changes layout: the boxes beside it move */
  .grow-scale { transform: scaleX(1.5); }          /* drawn bigger: nothing else moves */
</style>
<div class="row"><div class="grow-width"></div><div class="next1"></div></div>
<div class="row"><div class="grow-scale"></div><div class="next2"></div></div>
```

The box made wider with `width` pushed its neighbour from 80px to 112px; the one made wider with `transform: scaleX(1.5)` didn't move its neighbour at all. **`transform` and `opacity`** can usually be animated by compositing alone, often on the graphics card, so they stay smooth even on a slow phone. Animate those, and fake the rest: grow with `scale`, move with `translate`, fade with `opacity`.

To see the work in DevTools, open the **Rendering** panel and turn on "Paint flashing": areas that are repainted flash green. The **Performance** panel records each frame, with layout shown in purple.

## Respecting reduced motion

`prefers-reduced-motion: reduce` means the person has asked their system for less motion. The safest pattern is to put motion *inside* a media query, so it's only added for people who haven't asked for less:

```css
@media (prefers-reduced-motion: no-preference) {
  .card { transition: transform 0.2s ease-out; }
  .card:hover { transform: translateY(-4px); }
}
```

Then a new animation can't be forgotten. Reduced motion doesn't have to mean *no* change: a colour change or a quick fade is usually fine, while sliding, zooming, spinning and parallax are what cause problems. A spinner that stops should still say what's happening in text.

On a Mac, the setting is System Settings, Accessibility, Display, Reduce motion; on Windows, Settings, Accessibility, Visual effects, Animation effects. DevTools' Rendering panel can emulate it.

## View transitions

**View transitions** animate between two states of a page, or between two pages, with the browser taking a snapshot of each and crossfading or morphing them. For pages on the same site, one rule turns on a crossfade between them, in browsers that support it:

```css
@view-transition { navigation: auto; }
```

Others simply change page as normal. Within a page, JavaScript calls `document.startViewTransition()` around a change. They're newer than the rest of this module; treat them as an extra, and respect reduced motion there too.

## Practice

**1. A turning marker.** Make a `details` whose marker (▶) turns to point down when it's open, smoothly, but only for people who haven't asked for reduced motion.

:::solution
```html run
<style>
  summary { cursor: pointer; list-style: none; }            /* hide the browser's own marker */
  summary::-webkit-details-marker { display: none; }
  summary::before { content: "▶"; display: inline-block; margin-right: 0.5rem; font-size: 0.75em; }
  details[open] > summary::before { transform: rotate(90deg); }
  @media (prefers-reduced-motion: no-preference) {
    summary::before { transition: transform 0.2s ease-out; }
  }
</style>
<details>
  <summary>What's in the box?</summary>
  <p>A marker that turns to point down when this opens.</p>
</details>
```

Closed, the marker has no transform; open, Chrome computed `matrix(0, 1, -1, 0, 0, 0)`, which is a 90-degree turn. Under reduced motion it still turns, just without the transition.
:::

**2. Which is smoother?** A menu slides in by animating `left` from `-20rem` to `0`. Another uses `transform: translateX(-100%)` to `none`. Which is likely to be smoother on a slow phone, and why?

:::answer
The `transform` one. Changing `left` means layout work on every frame; `transform` changes only how the menu is drawn, which the browser can usually do by compositing alone.
:::

**3. A cue that stops.** Make a "3 new" badge that grows and shrinks three times when the page loads, then stops.

:::solution
```html run
<style>
  .badge { display: inline-block; padding: 0.125rem 0.5rem; border-radius: 999px;
           background: #b91c1c; color: white; font-size: 0.875rem; }
  @media (prefers-reduced-motion: no-preference) {
    .badge { animation: nudge 0.6s ease-in-out 3; }       /* three times, then stop */
  }
  @keyframes nudge {
    0%, 100% { transform: scale(1); }
    50%      { transform: scale(1.15); }
  }
</style>
<p>Inbox <span class="badge">3 new</span></p>
```

The badge's `animation-iteration-count` is 3. Chrome had one animation running at the start, and none two seconds later (three runs of 0.6 seconds). With reduced motion, it never runs.
:::

## Project: Interactive cards

> [!PROJECT]
> In `~/CodingLab/html-css/h16/index.html`, build a grid of project cards (use your own projects from this course) with:
> 1. A whole-card click area, and a **lift on hover and on keyboard focus**: the card rises a few pixels and its shadow grows.
> 2. A **loading spinner** made only with CSS, beside text that says what's loading.
> 3. An **entrance animation**: the cards rise and fade in one after another.
> 4. Only `transform` and `opacity` animated.
> 5. Under **reduced motion**, no movement at all, but hover and focus still change the shadow and border, and the spinner's text still shows.

:::hint
For the stagger, give each card a custom property (`style="--i: 2"`) and use `animation-delay: calc(var(--i) * 80ms)`. For the whole-card click area, put an `::after` on the link with `position: absolute; inset: 0` inside a `position: relative` card. `:focus-within` matches the card when its link has focus.
:::

:::solution Project solution
```html run
<style>
  :root {
    --color-surface: #ffffff; --color-border: #cbd5e1; --color-text: #1e293b; --color-accent: #0c4f75;
    --shadow-rest: 0 1px 2px rgb(15 23 42 / 0.12);
    --shadow-lift: 0 0.75rem 1.5rem rgb(15 23 42 / 0.18);
  }
  body { font-family: system-ui, sans-serif; color: var(--color-text); background: #f1f5f9; }
  h1 { font-size: 1.5rem; }
  .status { display: flex; align-items: center; gap: 0.5rem; }

  /* The spinner: a ring with one side see-through, turning */
  .spinner { width: 1.25rem; height: 1.25rem; border-radius: 50%;
             border: 3px solid var(--color-accent); border-right-color: transparent; }

  .cards { display: grid; gap: 1rem; padding: 0; margin: 0; list-style: none;
           grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr)); }
  .card { position: relative; padding: 1rem; background: var(--color-surface);
          border: 1px solid var(--color-border); border-radius: 0.5rem; box-shadow: var(--shadow-rest); }
  .card h2 { margin: 0 0 0.25rem; font-size: 1.1rem; }
  .card p { margin: 0; }
  .card a { color: var(--color-accent); }
  .card a::after { content: ""; position: absolute; inset: 0; }   /* the whole card is the link's click area */
  .card:hover, .card:focus-within { box-shadow: var(--shadow-lift); border-color: var(--color-accent); }
  .card a:focus-visible { outline: none; }
  .card:focus-within { outline: 3px solid var(--color-accent); outline-offset: 2px; }

  /* All motion lives here: people who ask for less motion get none of it */
  @media (prefers-reduced-motion: no-preference) {
    .spinner { animation: spin 0.8s linear infinite; }
    .card { transition: transform 0.2s ease-out, box-shadow 0.2s ease-out;
            animation: rise 0.5s ease-out both; animation-delay: calc(var(--i, 0) * 80ms); }
    .card:hover, .card:focus-within { transform: translateY(-4px); }
  }
  @keyframes spin { to { transform: rotate(1turn); } }
  @keyframes rise { from { opacity: 0; transform: translateY(1rem); } }
</style>
<h1>Projects</h1>
<p class="status" role="status"><span class="spinner"></span> Checking for new projects...</p>
<ul class="cards">
  <li class="card" style="--i: 0"><h2><a href="#recipe">A recipe page</a></h2><p>Lists, timings and a quote.</p></li>
  <li class="card" style="--i: 1"><h2><a href="#form">Event sign-up form</a></h2><p>Every input type, with validation.</p></li>
  <li class="card" style="--i: 2"><h2><a href="#dashboard">Garden dashboard</a></h2><p>Grid, subgrid and no media queries.</p></li>
  <li class="card" style="--i: 3"><h2><a href="#site">Themeable site</a></h2><p>Tokens, dark mode and high contrast.</p></li>
</ul>
```

Checked in Chrome, with and without reduced motion:

| | No preference | Reduced motion |
|---|---|---|
| 0.25 seconds after loading | cards fading in at 0.68, 0.50, 0.28 and 0.03 opacity | all at 1 |
| Spinner | turning | still (the text stays) |
| Hover on a card | rises 4px, bigger shadow, accent border | bigger shadow and accent border, no movement |
| Tab to a card's link | the same lift, plus a focus outline round the card | outline, shadow and border |
| Click on a card, away from its link | follows the link | follows the link |

The `::after` makes the whole card clickable without wrapping block content in the link, so screen readers still read the heading as a link name, not the whole card.
:::

> [!CHALLENGE]
> Make the spinner use `opacity` pulses instead of turning when reduced motion is on, so it still shows activity without movement. Is a gentle fade within what people asking for reduced motion want? Read the "Animation from Interactions" success criterion in WCAG 2.2 and decide.

## Quick reference

| You want | Write |
|---|---|
| Move, grow or turn | `transform: translate(1rem, 0) scale(1.1) rotate(5deg)` |
| Turn around a corner | `transform-origin: top left` |
| Animate a change | `transition: transform 0.2s ease-out` |
| An animation | `@keyframes name { from { ... } to { ... } }` and `animation: name 0.5s ease-out both` |
| Repeat | `animation-iteration-count: 3` (or `infinite`) |
| Stagger | `animation-delay: calc(var(--i) * 80ms)` |
| Cheap to animate | `transform` and `opacity` |
| Motion only for those who want it | `@media (prefers-reduced-motion: no-preference) { ... }` |
| Crossfade between pages | `@view-transition { navigation: auto; }` |

## Self-check

**1.** Does `transform: scale(2)` make the elements around it move?

:::answer
No. Transforms change how the element is drawn, not the layout, so its neighbours stay where they were.
:::

**2.** What does `ease-out` do, and when is it a good choice?

:::answer
It starts fast and slows down at the end. It suits interface feedback, because it responds quickly and settles gently.
:::

**3.** What does `animation-fill-mode: both` do?

:::answer
It applies the first keyframe during any delay before the animation starts, and keeps the last keyframe after it ends.
:::

**4.** Why prefer animating `transform` and `opacity`?

:::answer
They can usually be animated by compositing alone, without layout or paint work on every frame, so they stay smooth.
:::

**5.** Why put animations inside `@media (prefers-reduced-motion: no-preference)` rather than turning them off in a `reduce` query?

:::answer
Motion is then only added for people who haven't asked for less, so a new animation can't be forgotten in the "turn it off" list.
:::

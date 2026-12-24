---
title: "B5: Motion, and a story you scroll through"
group: "Part 2: Pages people need"
summary: "Three good reasons to move something, how fast and how far, and motion that follows the scroll bar without JavaScript. You build a dive to the bottom of the ocean, and it works just as well when nothing moves."
---
## What you'll build

A dive. The page starts in blue water and ends 3,700 metres down in the black. A small yellow boat comes along, and its lamp gets brighter as the water gets darker. There are fish, a jellyfish, and something with teeth.

There's no JavaScript in it, and no library. And when a reader's device asks for less motion, or the browser is older, it's still a beautiful page.

## What you'll learn

- The three good reasons for motion
- How long, how far, and with which curve
- Animations that use the scroll bar as their clock
- Building the still page first
- `prefers-reduced-motion`, and what it's for

[H16](/tracks/html-css/h16-transitions-transforms-and-animation) explains transitions and keyframes. Here you decide when to use them.

## Three reasons to move

| Reason | Example here | How long |
|---|---|---|
| **an answer** to something the person did | the button gives way when it's pressed | 100 to 200 ms |
| **life**, very small and slow | the boat bobs up and down | 3 to 8 seconds, forever |
| **a story** or an explanation | the lamp comes on as it gets dark | as long as the reader scrolls |

If a movement has none of these reasons, leave it out. A title that flies in from the left answers nobody and explains nothing. It only makes people wait.

## Step 1: the still page

Start with the page that everyone gets. The water isn't an animation at all:

```css
/* The water is one gradient over the whole page. It needs no animation: people move through it */
main {
  position: relative;
  z-index: 0;
  overflow-x: clip;
  padding-inline: max(1.25rem, 50vw - 32rem);
  background: linear-gradient(#0a6488, #075070 18%, #04304a 42%, #02121f 66%, #01050a 88%);
}
```

It's **one gradient over the whole length of the page**. You see it getting darker because you move through it. That works in every browser, costs nothing, and can't stutter. Before you animate something, ask whether the reader's scrolling already does it for you.

Each stop on the way is at least as high as the window: `min-height: 100svh`. `svh` is the height of the window on a phone while its bars are showing, so nothing hides behind them.

The large numbers do the same as the title in [B0](/tracks/web-templates/b00-from-ugly-to-good): one glance, and you know how deep you are.

> [!PITFALL]
> The text is always light, so the gradient must be dark enough at every point, also at the very top. If you start with a pretty light blue, the white title can't be read. Measure at the lightest place.

## Step 2: the boat

```css
/* The boat floats on the first screen. Where there's room beside the text, it comes along */
.boat { position: absolute; z-index: -1; top: calc(100svh - 9rem); right: 1.25rem; width: 9rem; }
.boat svg { display: block; width: 100%; height: auto; overflow: visible; }
.beam { opacity: 0.55; }
```

On a wide screen, `position: fixed` keeps the boat in the window while the page goes by. On a phone there's no free place for it. Fixed there, it would lie under the text and make it unreadable. So it stays on the first screen, and you dive without it.

That's a rule for anything fixed: **it needs a place where nothing else ever is.**

`z-index: -1` puts it behind the text, but still in front of the water. That only works because `main` has `z-index: 0` and so keeps its children to itself. `overflow-x: clip` on `main` makes sure that the light, which reaches far to the left, never makes the page wider.

## Step 3: an answer

```css
/* 1. An answer to a hand: fast, small, always there */
.button { transition: scale 150ms var(--out), background-color 150ms; }
.button:hover { background: #fff4cf; }
.button:active { scale: 0.97; }
```

150 milliseconds is short enough to feel immediate. The curve `--out` starts fast and arrives gently: `cubic-bezier(0.2, 0.7, 0.2, 1)`. Real things behave like that, because they slow down before they stop. Things that move at an even speed look like machines.

## Step 4: life

Everything from here on is inside `@media (prefers-reduced-motion: no-preference)`:

```css
/* 2. Life: slow, small, for as long as you look */
.boat svg { animation: bob 6s ease-in-out infinite alternate; }
.jelly { animation: bob 4s ease-in-out infinite alternate; }
.lure { animation: glow 3s ease-in-out infinite alternate; }
```

`alternate` runs the animation forwards and then backwards, so there's never a jump. The distance is less than half a `rem` in each direction. You feel it more than you see it.

> [!NOTE]
> Movement that starts by itself and goes on for more than five seconds, next to text people should read, needs a way to stop it (WCAG 2.2.2). Decoration this small is usually accepted, but if you make it bigger, add a pause button.

## Step 5: the scroll bar is the clock

An animation normally runs with time. You can give it another clock:

```css
/* 3. A story: the scroll bar is the clock */
@supports (animation-timeline: view()) {
  .stop > * {
    animation: arrive linear both;
    animation-timeline: view();
    animation-range: entry 10% entry 90%;
  }
  .shoal {
    animation: swim linear both;
    animation-timeline: view();
    animation-range: cover;
  }
  .beam {
    animation: light-up linear both;
    animation-timeline: scroll(root);
  }
}
```

There are two such clocks:

- **`scroll(root)`** is the whole page. At the top the animation is at 0%, at the bottom at 100%. The lamp uses it: it's off in daylight and fully on near the ground.
- **`view()`** is the way of *this element* through the window. It starts when its top edge appears at the bottom. The text and the fish use it.

`animation-range` says which part of the way counts. `entry 10% entry 90%` means: while it's coming in, and it's finished just before the whole element is visible. So text is never half transparent in the middle of the screen, where people read it.

No `animation-duration`, no script, no listening for scroll events. Scroll back, and it runs backwards.

```css
@keyframes arrive { from { opacity: 0; translate: 0 2.5rem; } }
@keyframes swim { from { translate: 30% 0; } to { translate: -10% 0; } }
@keyframes light-up { from { opacity: 0; } 35% { opacity: 0.1; } 80%, to { opacity: 1; } }
```

`arrive` has only a `from`. The end is the normal look of the element. So if the animation doesn't run at all, everything is simply there. **Never write the hidden state into the normal CSS** and count on an animation to show it. When something goes wrong then, the page is empty.

### Which browsers?

Scroll-driven animations have worked in Chrome and Edge since 2023 and in Safari since version 26. Firefox joined in October 2026 with version 159. `@supports (animation-timeline: view())` keeps the rules away from older ones. Without it, they'd ignore the clock and jump to the end of every animation at once. The lamp would shine in broad daylight.

## Why "reduce motion" matters

On a phone or a computer, people can ask for less motion. Many who do get dizzy or sick from things that slide and zoom, and it isn't a matter of taste. In this page they get:

- the same water, the same text and the same pictures
- the button that changes its colour
- a boat that hangs still, with its lamp at half strength

They don't get a worse page. Test it: in Chrome's DevTools press ⌘⇧P (Ctrl+Shift+P elsewhere), type `reduced`, and choose **Emulate CSS prefers-reduced-motion: reduce**.

## The whole page

Use **Full screen** for this one, and scroll slowly.

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Going down: what's under the waves, metre by metre</title>
  <meta name="description" content="A dive from the surface to the floor of the open ocean, on one long page.">
  <style>
    :root {
      color-scheme: dark;
      --text: #f2f8fa;
      --quiet: #c5dbe3;
      --lamp: #ffe9a8;
      --out: cubic-bezier(0.2, 0.7, 0.2, 1);   /* starts fast, arrives gently */
      --sans: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    html { background: #01050a; }
    body { color: var(--text); font: 1.1875rem/1.6 var(--sans); overflow-wrap: anywhere; }
    h1, h2 { line-height: 1.05; text-wrap: balance; }
    h1 { font-size: clamp(3.5rem, 2rem + 8vw, 8rem); font-weight: 800; letter-spacing: -0.04em; }
    h2 { font-size: clamp(1.75rem, 1.4rem + 1.6vw, 2.5rem); letter-spacing: -0.02em; }
    a { color: var(--lamp); text-underline-offset: 0.2em; }
    :focus-visible { outline: 3px solid var(--lamp); outline-offset: 4px; }

    /* The water is one gradient over the whole page. It needs no animation: people move through it */
    main {
      position: relative;
      z-index: 0;
      overflow-x: clip;
      padding-inline: max(1.25rem, 50vw - 32rem);
      background: linear-gradient(#0a6488, #075070 18%, #04304a 42%, #02121f 66%, #01050a 88%);
    }

    .stop { display: grid; align-content: center; gap: 1.25rem; min-height: 100svh; padding-block: 6rem; }
    .stop > p { max-width: 30rem; }
    .depth { font: 800 clamp(3rem, 2rem + 5vw, 6rem)/1 var(--sans); letter-spacing: -0.04em; font-variant-numeric: tabular-nums; color: var(--quiet); }
    .lead { font-size: 1.375rem; color: var(--quiet); }
    .stop svg { width: min(100%, 22rem); height: auto; overflow: visible; }
    .stop .jelly { width: 11rem; }

    /* The boat floats on the first screen. Where there's room beside the text, it comes along */
    .boat { position: absolute; z-index: -1; top: calc(100svh - 9rem); right: 1.25rem; width: 9rem; }
    .boat svg { display: block; width: 100%; height: auto; overflow: visible; }
    .beam { opacity: 0.55; }
    @media (width >= 64rem) { .boat { position: fixed; top: auto; bottom: 12svh; right: max(1.25rem, 50vw - 32rem); width: 17rem; } }

    .button { justify-self: start; padding: 0.875rem 1.5rem; border: 0; border-radius: 2rem; background: var(--lamp); color: #1d1703; font: 700 1rem/1.4 var(--sans); text-decoration: none; }

    /* ---- Motion starts here. Take all of it away, and the page still works ---- */

    /* 1. An answer to a hand: fast, small, always there */
    .button { transition: scale 150ms var(--out), background-color 150ms; }
    .button:hover { background: #fff4cf; }
    .button:active { scale: 0.97; }

    @media (prefers-reduced-motion: no-preference) {
      html { scroll-behavior: smooth; }

      /* 2. Life: slow, small, for as long as you look */
      .boat svg { animation: bob 6s ease-in-out infinite alternate; }
      .jelly { animation: bob 4s ease-in-out infinite alternate; }
      .lure { animation: glow 3s ease-in-out infinite alternate; }

      /* 3. A story: the scroll bar is the clock */
      @supports (animation-timeline: view()) {
        .stop > * {
          animation: arrive linear both;
          animation-timeline: view();
          animation-range: entry 10% entry 90%;
        }
        .shoal {
          animation: swim linear both;
          animation-timeline: view();
          animation-range: cover;
        }
        .beam {
          animation: light-up linear both;
          animation-timeline: scroll(root);
        }
      }
    }

    @keyframes bob { from { translate: 0 -0.4rem; } to { translate: 0 0.4rem; } }
    @keyframes glow { from { opacity: 0.6; } to { opacity: 1; } }
    @keyframes arrive { from { opacity: 0; translate: 0 2.5rem; } }
    @keyframes swim { from { translate: 30% 0; } to { translate: -10% 0; } }
    @keyframes light-up { from { opacity: 0; } 35% { opacity: 0.1; } 80%, to { opacity: 1; } }
  </style>
</head>
<body>
  <main>
    <div class="boat" aria-hidden="true">
      <svg viewBox="0 0 260 150">
        <defs><linearGradient id="light" x1="1" x2="0"><stop stop-color="#ffe9a8" stop-opacity="0.75"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></linearGradient></defs>
        <path class="beam" d="M92 84 L-330 -10 V210 L92 104Z" fill="url(#light)"/>
        <path d="M150 34v-20h26v20" fill="none" stroke="#ffb23e" stroke-width="8"/>
        <rect x="80" y="34" width="150" height="92" rx="46" fill="#ffb23e"/>
        <path d="M226 62l26-18v72l-26-18z" fill="#d98a14"/>
        <circle cx="128" cy="80" r="25" fill="#06263a" stroke="#fff4cf" stroke-width="7"/>
        <circle cx="188" cy="80" r="13" fill="#06263a" stroke="#fff4cf" stroke-width="5"/>
        <rect x="78" y="82" width="16" height="24" rx="4" fill="#fff4cf"/>
      </svg>
    </div>

    <header class="stop" id="top">
      <h1>Going down</h1>
      <p class="lead">From the waves to the floor of the open ocean is about 3,700 metres. Mind your ears.</p>
      <p><a class="button" href="#forty">Dive</a></p>
    </header>

    <section class="stop" id="forty">
      <p class="depth">40 m</p>
      <h2>Here, most divers turn round</h2>
      <p>This is the limit for people who dive for fun. The water presses five times as hard as the air at the beach, and red has gone: a cut on your finger would bleed green.</p>
      <svg class="shoal" viewBox="0 0 300 110" fill="#9fd3e6" aria-hidden="true">
        <defs><path id="fish" d="M0 10C10 0 28 0 38 9l12-8v18l-12-8C28 20 10 20 0 10z"/></defs>
        <use href="#fish" x="20" y="40"/><use href="#fish" x="80" y="12"/><use href="#fish" x="92" y="66"/><use href="#fish" x="156" y="38"/><use href="#fish" x="222" y="14"/><use href="#fish" x="216" y="80"/>
      </svg>
    </section>

    <section class="stop">
      <p class="depth">200 m</p>
      <h2>The last plants</h2>
      <p>About one hundredth of the daylight is left. Hardly anything can grow on that, so from here on, everything that's eaten has to fall down or swim down.</p>
      <svg class="jelly" viewBox="0 0 160 200" fill="none" stroke="#f3b8e0" stroke-width="5" stroke-linecap="round" aria-hidden="true">
        <path d="M20 84C20 30 48 12 80 12s60 18 60 72c-14 10-26-6-40 2-14 7-26 7-40 0-14-8-26 8-40-2z" fill="#f3b8e0" fill-opacity="0.25"/>
        <path d="M46 98c-12 26 12 38 0 72M70 100c-10 30 12 44 2 86M92 100c10 30-12 44-2 86M114 98c12 26-12 38 0 72"/>
      </svg>
    </section>

    <section class="stop">
      <p class="depth">1,000 m</p>
      <h2>Night, all year</h2>
      <p>No sunlight has ever been here. The water is about 4&nbsp;°C, and the only lights are alive. This one belongs to something with a lot of teeth.</p>
      <svg viewBox="0 0 260 150" fill="none" stroke-linecap="round" aria-hidden="true">
        <g class="lure"><circle cx="40" cy="42" r="30" fill="#8ff5e0" fill-opacity="0.15"/><circle cx="40" cy="42" r="9" fill="#8ff5e0"/></g>
        <path d="M46 36C74-6 120 4 128 40" stroke="#3f7f86" stroke-width="4"/>
        <path d="M66 92c10-40 50-56 92-50 44 6 72 28 92 50-24 34-66 50-108 44-38-5-66-18-76-44z" stroke="#3f7f86" stroke-width="4"/>
        <path d="M66 92l14-8 6 14 10-16 8 18 10-18 8 18 10-16" stroke="#8ff5e0" stroke-width="3" stroke-linejoin="round"/>
        <circle cx="136" cy="70" r="5" fill="#8ff5e0"/>
      </svg>
    </section>

    <section class="stop">
      <p class="depth">3,700 m</p>
      <h2>The floor</h2>
      <p>Mud, as far as the lamp reaches. It's made of what has been falling from above, flake by flake, for millions of years. The water presses 370 times as hard as the air at the beach.</p>
      <p>Two thirds of our planet lie deeper than the last plants. Almost nobody has ever seen any of it.</p>
      <p><a class="button" href="#top">Back up, slowly</a></p>
    </section>
  </main>
</body>
</html>
```

## What moves cheaply

The browser can move, turn, scale and fade a finished picture of an element without drawing it again. So animate `translate`, `rotate`, `scale` and `opacity`. If you animate `height`, `top` or `margin`, it has to work out the whole page again, sixty times a second. That's when it stutters.

## Practice

**1. A depth meter.** Put a thin line at the left edge of the window that gets longer the deeper you are.

:::hint
`position: fixed`, the full height, and `transform-origin: top`. Which property is cheap to animate here, and which clock do you need?
:::

:::answer
```html
<div class="meter" aria-hidden="true"></div>
```

```css
.meter { display: none; }

@supports (animation-timeline: scroll()) {
  .meter { display: block; position: fixed; inset: 0 auto 0 0; z-index: 1; width: 4px; background: var(--lamp); transform-origin: top; animation: deeper linear both; animation-timeline: scroll(root); }
}

@keyframes deeper { from { scale: 1 0; } }
```

The `div` goes right after `<body>`, and without the `z-index` the water would lie on top of it. This one may stay for people who want less motion, because it only follows their own hand, like the scroll bar does.
:::

**2. Another journey.** The same page can go up instead of down: from a street, over the clouds, into space. What do you change, and what stays?

:::answer
The gradient (from a dark enough blue to black again), the numbers, the texts and the drawings change. The stops, the clocks and the rules for motion stay. If you want people to scroll *up* for it, don't: a page starts at its top. Let "up" be a matter of the story.
:::

**3. Find the mistake.** Someone wrote this. What happens in a browser that doesn't know `view()`?

```css
.card { opacity: 0; }
.card { animation: show linear forwards; animation-timeline: view(); }
@keyframes show { to { opacity: 1; } }
```

:::answer
The second line falls back to an animation with a duration of zero, which jumps to its end at once, so there you're lucky. But with reduced motion, if a rule switches off `animation`, or in print, or if one word in the line is wrong, all cards stay invisible. Turn it round: normal is visible, and the keyframes have a `from` with `opacity: 0`.
:::

## Quick reference

| Question | Answer |
|---|---|
| May it move? | only as an answer, as a little life, or to tell something |
| How long? | answers 100 to 200 ms, a panel 200 to 350 ms |
| Which curve? | arriving: fast, then gentle. Leaving: the other way round, and shorter |
| How far? | small. 1 to 3 rem for something that comes in |
| Which properties? | `translate`, `scale`, `rotate`, `opacity` |
| Clock: the page | `animation-timeline: scroll(root)` |
| Clock: the element | `animation-timeline: view()` with `animation-range` |
| Always | build it still first, and put motion in `prefers-reduced-motion: no-preference` |

## Self-check

> [!CHECK]
> - Name the three reasons for motion, with an example from a site you know.
> - Why does the water need no animation?
> - Why do the keyframes have a `from` and no `to`?
> - What does someone see who asked for less motion?

**Next:** [B6](/tracks/web-templates/b06-density-and-a-dashboard) is the opposite: a page that people look at all day long, where nothing should distract them.

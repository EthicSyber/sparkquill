---
title: Transitions, transforms and animations
group: CSS
summary: transition on state changes, transform and why it's fast, keyframe animations, easing, animating height and display, scroll-driven effects, and respecting reduced motion.
---
## Transitions

Smoothly animate between two states (like hover):

```css
.button {
  transition: background-color 150ms ease, transform 150ms ease;
}
.button:hover { background-color: #33ecff; transform: translateY(-2px); }
.button:active { transform: translateY(0) scale(0.98); }
```

List the properties you animate; `transition: all` animates things you didn't mean to.

## Transforms

```css
transform: translate(10px, -5px);     /* move */
transform: scale(1.05);               /* grow */
transform: rotate(45deg);
transform: translateX(-50%) rotate(3deg);   /* combine; order matters */
transform-origin: top left;
```

`transform` and `opacity` are cheap to animate (the GPU handles them). Animating `width`, `height`, `top` or `margin` forces layout every frame and can stutter.

## Keyframe animations

```html run
<style>
  body { background: #0b1020; color: #e6f1ff; font: 14px system-ui; display: grid; place-items: center; min-height: 8rem; }
  .dot { width: 1rem; height: 1rem; border-radius: 50%; background: #00e5ff; display: inline-block; margin: 0 .25rem;
         animation: bounce 900ms ease-in-out infinite; }
  .dot:nth-child(2) { animation-delay: 150ms; }
  .dot:nth-child(3) { animation-delay: 300ms; }
  @keyframes bounce { 0%, 100% { transform: translateY(0); opacity: .5; } 50% { transform: translateY(-1rem); opacity: 1; } }
  @media (prefers-reduced-motion: reduce) { .dot { animation: none; } }
</style>
<div><span class="dot"></span><span class="dot"></span><span class="dot"></span></div>
```

`animation: name duration timing-function delay iteration-count direction fill-mode;`

## Easing

| Value | Feels |
|---|---|
| `ease-out` | fast then gentle: good for things **entering** |
| `ease-in` | gentle then fast: good for things **leaving** |
| `ease-in-out` | smooth both ends |
| `linear` | mechanical (spinners, progress) |
| `cubic-bezier(.2, .8, .2, 1)` | custom; DevTools has an editor |

Keep UI motion short: 100–300 ms.

## Animating height and display

```css
/* height: auto can now animate (Chromium 131+ for this example) */
:root { interpolate-size: allow-keywords; }
details::details-content { transition: height 200ms, content-visibility 200ms allow-discrete; height: 0; overflow: clip; }
details[open]::details-content { height: auto; }

/* fade a dialog in and out, including display */
dialog { opacity: 0; transition: opacity 200ms, display 200ms allow-discrete, overlay 200ms allow-discrete; }
dialog[open] { opacity: 1; }
@starting-style { dialog[open] { opacity: 0; } }
```

These are recent features; browsers without them simply skip the animation, which is fine.

## Respect reduced motion

Some people get dizzy or sick from motion. Always provide:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; }
}
```

In JavaScript: `matchMedia('(prefers-reduced-motion: reduce)').matches`.

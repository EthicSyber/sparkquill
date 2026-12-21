---
title: Responsive design
group: CSS
summary: The viewport meta tag, mobile-first media queries with range syntax, container queries, fluid type with clamp, responsive images, and user preference queries.
---
## Start here

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

Without it, phones pretend to be a 980px-wide desktop and shrink everything.

## Mobile first

Write the small-screen layout first (it's usually simpler: one column), then **add** complexity as space grows:

```css
.layout { display: grid; gap: 1rem; }

@media (width >= 48rem) {                       /* range syntax: tablets and up */
  .layout { grid-template-columns: 16rem 1fr; }
}
@media (width >= 75rem) {                       /* wide screens */
  .layout { grid-template-columns: 16rem 1fr 20rem; }
}
```

Use `rem` breakpoints so they scale with the user's font size. Pick breakpoints where **your content** breaks, not at device sizes.

## Container queries

Components respond to the space **they're given**, not the whole screen, so the same card works in a sidebar and in the main column:

```css
.card-slot { container-type: inline-size; }

.card { display: grid; gap: .5rem; }
@container (width >= 28rem) {
  .card { grid-template-columns: 8rem 1fr; }    /* image beside the text when the slot is wide */
}
```

## Fluid sizes

```css
h1 { font-size: clamp(1.75rem, 1.2rem + 2.5vw, 3rem); }   /* grows with the screen, within limits */
.section { padding-block: clamp(2rem, 6vw, 5rem); }
.container { width: min(100% - 2rem, 72rem); margin-inline: auto; }
```

## Responsive images

```html
<img src="photo-800.jpg"
     srcset="photo-400.jpg 400w, photo-800.jpg 800w, photo-1600.jpg 1600w"
     sizes="(width >= 48rem) 50vw, 100vw"
     alt="Harbour at sunset" width="800" height="533" loading="lazy">
```

```css
img { max-width: 100%; height: auto; }      /* never overflow the container */
.cover { width: 100%; aspect-ratio: 16 / 9; object-fit: cover; }
```

## User preferences

```css
@media (prefers-color-scheme: dark) { :root { --bg: #0b1020; --fg: #e6f1ff; } }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; }
}
@media (prefers-contrast: more) { :root { --border: #fff; } }
@media (hover: hover) and (pointer: fine) { .card:hover { transform: translateY(-2px); } }   /* real hover devices only */
@media print { nav, .no-print { display: none; } }
```

## Test it

- DevTools device toolbar (Ctrl+Shift+M / ⌘⇧M) to try widths and touch.
- Zoom to 200%: nothing should be cut off or need sideways scrolling.
- Try a real phone: hover doesn't exist, and the on-screen keyboard covers half the page.

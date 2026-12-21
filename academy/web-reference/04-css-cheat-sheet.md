---
title: CSS cheat sheet
group: Start here
summary: Selectors, the box model, units, colours, typography, flexbox, grid, responsive rules, variables and animation on one page.
---
## Rules and selectors

```css
selector { property: value; }

p { }                  /* every <p> */
.card { }              /* class="card" */
#main { }              /* id="main" (avoid for styling: too specific) */
nav a { }              /* a inside nav, any depth */
ul > li { }            /* direct children only */
h2 + p { }             /* p right after an h2 */
a:hover, a:focus-visible { }
li:nth-child(odd) { }  input:invalid { }   p:not(.intro) { }
.card:has(img) { }     /* a card that contains an image */
p::first-line { }      .tag::before { content: '#'; }
[type="email"] { }     a[href^="https"] { }
```

More: [selectors and specificity](/web-reference/css-selectors-and-specificity).

## Box model

```css
*, *::before, *::after { box-sizing: border-box; }   /* width includes padding and border */

.box {
  width: min(100%, 40rem);
  padding: 1rem 1.5rem;          /* top/bottom left/right */
  border: 1px solid #334;
  margin: 0 auto;                /* centre a block horizontally */
  border-radius: 0.5rem;
}
```

## Units

| Unit | Relative to | Use for |
|---|---|---|
| `px` | nothing (a CSS pixel) | borders, shadows |
| `rem` | the root font size (usually 16px) | spacing, font sizes |
| `em` | the element's font size | padding that scales with text |
| `%` | the parent | widths |
| `vw`, `vh`, `dvh` | the viewport (`dvh` handles mobile toolbars) | full-screen sections |
| `ch` | width of "0" | readable line length: `max-width: 65ch` |
| `fr` | free space in a grid | grid tracks |

## Colour and text

```css
color: #e6f1ff;   color: rgb(230 241 255 / 0.9);   color: oklch(70% 0.15 200);
background: linear-gradient(135deg, #0b1020, #12203a);
font-family: system-ui, sans-serif;
font-size: clamp(1rem, 0.9rem + 0.5vw, 1.25rem);   /* fluid type */
font-weight: 600;  line-height: 1.5;  letter-spacing: 0.02em;
text-align: center;  text-wrap: balance;
```

## Display and position

```css
display: block | inline | inline-block | flex | grid | none;
position: static | relative | absolute | fixed | sticky;
.badge { position: absolute; inset: 0.5rem 0.5rem auto auto; }   /* top right */
header { position: sticky; top: 0; z-index: 10; }
```

## Flexbox

```css
.row {
  display: flex;
  gap: 1rem;
  justify-content: space-between;   /* main axis */
  align-items: center;              /* cross axis */
  flex-wrap: wrap;
}
.row > .grow { flex: 1; }           /* take remaining space */
```

More: [flexbox](/web-reference/css-flexbox).

## Grid

```css
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));   /* responsive with no media query */
  gap: 1.5rem;
}
.layout {
  display: grid;
  grid-template: "head head" auto "side main" 1fr / 14rem 1fr;
}
.layout > header { grid-area: head; }
```

More: [grid](/web-reference/css-grid).

## Responsive

```css
@media (width >= 48rem) { .layout { grid-template-columns: 16rem 1fr; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
@media (prefers-color-scheme: light) { :root { --bg: #fff; } }

.card-list { container-type: inline-size; }
@container (width >= 30rem) { .card { display: flex; } }       /* respond to the parent's width */
```

## Variables

```css
:root { --accent: #00e5ff; --space: 1rem; }
.button { background: var(--accent); padding: var(--space) calc(var(--space) * 2); }
.danger { --accent: #ff3860; }      /* override for one component */
```

## Transitions and animation

```css
.button { transition: background-color 150ms ease, transform 150ms ease; }
.button:hover { transform: translateY(-2px); }

@keyframes pulse { 50% { opacity: 0.4; } }
.loading { animation: pulse 1.2s ease-in-out infinite; }
```

## Modern extras

```css
.card { aspect-ratio: 16 / 9; }
img { object-fit: cover; }
.parent { & .child { color: red; } &:hover { outline: 1px solid; } }   /* native nesting */
@layer reset, base, components;                                      /* control the cascade */
.title { color: color-mix(in oklch, var(--accent) 70%, white); }
```

Try it:

```html run
<style>
  .demo { display: grid; grid-template-columns: repeat(auto-fill, minmax(8rem, 1fr)); gap: .75rem; font: 14px system-ui; }
  .demo div { background: #12203a; color: #e6f1ff; padding: 1rem; border-radius: .5rem; border: 1px solid #00e5ff55; }
  .demo div:hover { border-color: #00e5ff; }
</style>
<div class="demo"><div>One</div><div>Two</div><div>Three</div><div>Four</div><div>Five</div></div>
```

Drag the preview narrower to watch the grid reflow.

---
title: Custom properties and theming
group: CSS
summary: CSS variables, fallbacks and scope, design tokens, light and dark themes with a toggle, changing variables from JavaScript, @property, and color-mix.
---
## Variables

```css
:root {
  --accent: #00e5ff;
  --space: 1rem;
  --radius: .5rem;
}
.button {
  background: var(--accent);
  padding: calc(var(--space) / 2) var(--space);
  border-radius: var(--radius);
  color: var(--button-text, #05060a);        /* fallback if --button-text isn't set */
}
```

Custom properties **inherit** and can be overridden anywhere below:

```css
.danger { --accent: #ff3860; }               /* every .button inside .danger turns red */
```

## Design tokens

Name variables by **role**, not by colour, so themes can swap them:

```css
:root {
  --color-bg: #05060a;
  --color-surface: #0b1020;
  --color-text: #e6f1ff;
  --color-muted: #8892b0;
  --color-accent: #00e5ff;
  --color-danger: #ff3860;
  --font-body: system-ui, sans-serif;
  --font-code: ui-monospace, 'Cascadia Code', monospace;
}
```

## Light and dark themes

```html run
<style>
  :root { color-scheme: light dark; --bg: #f6f8fb; --fg: #111827; --card: #fff; --accent: #0077b6; }
  @media (prefers-color-scheme: dark) { :root { --bg: #0b1020; --fg: #e6f1ff; --card: #12203a; --accent: #00e5ff; } }
  :root[data-theme="light"] { --bg: #f6f8fb; --fg: #111827; --card: #fff; --accent: #0077b6; }
  :root[data-theme="dark"] { --bg: #0b1020; --fg: #e6f1ff; --card: #12203a; --accent: #00e5ff; }
  body { background: var(--bg); color: var(--fg); font: 15px system-ui; transition: background .2s, color .2s; }
  .card { background: var(--card); border: 1px solid var(--accent); border-radius: .5rem; padding: 1rem; }
  button { background: var(--accent); color: var(--bg); border: 0; padding: .5rem 1rem; border-radius: .4rem; }
</style>
<div class="card">
  <p>The theme follows your system until you choose.</p>
  <button id="toggle" type="button">Toggle theme</button>
</div>
<script>
  const root = document.documentElement;
  document.getElementById('toggle').addEventListener('click', () => {
    const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
  });
</script>
```

On a real site, save the choice in `localStorage` and apply it before the first paint. See [How to add a dark mode toggle](/web-reference/how-to-dark-mode-toggle).

## From JavaScript

```js
document.documentElement.style.setProperty('--accent', '#ff9f1c');
getComputedStyle(document.documentElement).getPropertyValue('--accent');
progressBar.style.setProperty('--progress', `${percent}%`);    /* .bar { width: var(--progress); } */
```

Setting variables from JS is a clean way to pass numbers to CSS without inline style attributes.

## Typed and animatable: @property

```css
@property --angle { syntax: '<angle>'; inherits: false; initial-value: 0deg; }
.spinner { background: conic-gradient(from var(--angle), var(--accent), transparent); animation: spin 2s linear infinite; }
@keyframes spin { to { --angle: 360deg; } }
```

## Mixing colours

```css
.button:hover { background: color-mix(in oklch, var(--accent) 85%, white); }
.subtle { border-color: color-mix(in srgb, var(--accent) 30%, transparent); }
```

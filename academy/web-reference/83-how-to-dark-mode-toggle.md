---
title: "How to: add a dark mode toggle"
group: How to
summary: Follow the system theme by default, let users override it with a button, remember the choice without a flash of the wrong theme, and keep it accessible.
---
## 1. Tokens for both themes

```css
:root {
  color-scheme: light dark;                       /* native form controls and scrollbars follow */
  --bg: #f6f8fb; --fg: #111827; --surface: #ffffff; --accent: #0077b6;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { --bg: #0b1020; --fg: #e6f1ff; --surface: #12203a; --accent: #00e5ff; }
}
:root[data-theme="dark"] { --bg: #0b1020; --fg: #e6f1ff; --surface: #12203a; --accent: #00e5ff; }
:root[data-theme="light"] { color-scheme: light; }
:root[data-theme="dark"] { color-scheme: dark; }

body { background: var(--bg); color: var(--fg); }
```

With no `data-theme`, the system preference decides. Setting `data-theme` overrides it.

## 2. The button

```html
<button id="theme-toggle" type="button" aria-pressed="false">
  <span aria-hidden="true">🌙</span> Dark mode
</button>
```

`aria-pressed` makes it a toggle button for screen readers ("Dark mode, toggle button, not pressed").

## 3. Apply the saved choice before the page paints

To avoid a flash of the wrong theme, the saved choice must be applied **before** the body renders. With a strict CSP (no inline scripts), load a tiny classic script in the `<head>`, without `defer` or `type="module"`:

```html
<head>
  <script src="/js/theme-init.js"></script>
  <link rel="stylesheet" href="/css/site.css">
</head>
```

```js
// theme-init.js: tiny, blocking on purpose
try {
  const saved = localStorage.getItem('theme');
  if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved;
} catch { /* storage blocked: follow the system */ }
```

## 4. The toggle logic

```js
// theme.js  (a module)
const root = document.documentElement;
const button = document.getElementById('theme-toggle');
const media = matchMedia('(prefers-color-scheme: dark)');

const current = () => root.dataset.theme ?? (media.matches ? 'dark' : 'light');

function render() {
  const dark = current() === 'dark';
  button.setAttribute('aria-pressed', String(dark));
  button.lastChild.textContent = dark ? ' Light mode' : ' Dark mode';
  button.firstElementChild.textContent = dark ? '☀️' : '🌙';
}

button.addEventListener('click', () => {
  const next = current() === 'dark' ? 'light' : 'dark';
  root.dataset.theme = next;
  try { localStorage.setItem('theme', next); } catch { /* fine: it just won't be remembered */ }
  render();
});

media.addEventListener('change', render);    // system changed and the user hasn't chosen
render();
```

## Checklist

- [ ] Text contrast passes in **both** themes (4.5:1).
- [ ] Images with white backgrounds look acceptable on dark (or swap them with `<picture>` and `prefers-color-scheme`).
- [ ] Focus outlines are visible in both themes.
- [ ] A "Use system setting" option (remove `data-theme` and the saved key) is a nice extra.

Try the idea live on [custom properties and theming](/web-reference/css-variables-and-theming).

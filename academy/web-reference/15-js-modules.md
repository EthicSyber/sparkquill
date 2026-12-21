---
title: Modules
group: JavaScript
summary: ES modules in the browser, named and default exports, import forms, dynamic import, top-level await, import maps, and how modules differ from classic scripts.
---
## Loading a module

```html
<script type="module" src="js/main.js"></script>
```

Module scripts are **deferred** (they run after the HTML is parsed), run in **strict mode**, have their **own scope** (no accidental globals), and run **once** however many times they're imported. They must be served over HTTP: opening the file with `file://` blocks them, so use a local server (`npx serve`, `python -m http.server`, or `sparkquill serve` for this site).

## Exporting

```js
// cart.js
export const TAX = 0.2;                         // named export
export function total(items) {                  // named export
  return items.reduce((t, i) => t + i.price * i.qty, 0) * (1 + TAX);
}
export default class Cart {                     // one default export per module
  items = [];
  add(item) { this.items.push(item); return this; }
}
const internal = 'not exported';                // private to this file
```

## Importing

```js
import Cart, { total, TAX } from './cart.js';      // default + named
import { total as cartTotal } from './cart.js';    // rename
import * as cart from './cart.js';                 // namespace: cart.total, cart.default
import './analytics.js';                           // run for side effects only
```

Paths need the **extension** and a leading `./` or `../` (or `/`). Bare names like `'lodash'` only work with a bundler or an import map.

## Dynamic import

Load code only when it's needed:

```js
button.addEventListener('click', async () => {
  const { openEditor } = await import('./editor.js');   // fetched on first click
  openEditor();
});
```

## Top-level await

Inside a module you can `await` at the top level; importers wait for it:

```js
// config.js
const res = await fetch('/config.json');
export const config = await res.json();
```

## Import maps

Give bare names to URLs without a bundler:

```html
<script type="importmap">
{ "imports": { "confetti": "https://cdn.example.com/confetti@1.9.3/dist/confetti.module.mjs" } }
</script>
<script type="module">
  import confetti from 'confetti';
</script>
```

## Organising a small app

```text
js/
  main.js          ← entry: wires things up, nothing else
  core/            ← pure logic, no DOM: easy to test in Node
    cart.js
  ui/              ← DOM helpers and components
    render.js
  pages/
    checkout.js
```

Keep logic in modules that don't touch `document`, so you can test them with `node --test`.

> [!NOTE]
> `import { total } from './cart.js'` takes one named export; `import * as cart from './cart.js'` gathers every export onto one object, used as `cart.total`. Only what a module `export`s is visible outside it; everything else stays private to the file.

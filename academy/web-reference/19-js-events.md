---
title: Events
group: JavaScript
summary: addEventListener and its options, the event object, preventDefault, bubbling and delegation, keyboard and pointer events, form events, custom events and removing listeners.
---
## Listening

```js
button.addEventListener('click', (event) => {
  console.log(event.type, event.target, event.currentTarget);
});

input.addEventListener('input', onInput);                     // every keystroke
form.addEventListener('submit', onSubmit);
window.addEventListener('resize', onResize, { passive: true });
dialog.addEventListener('close', onClose, { once: true });    // auto-removed after one call
```

Never use `onclick="…"` attributes in HTML: they need inline script, which a strict CSP blocks.

## The event object

| Property / method | Meaning |
|---|---|
| `event.target` | the element the event started on (maybe a child) |
| `event.currentTarget` | the element this listener is attached to |
| `event.preventDefault()` | stop the browser's default (following a link, submitting a form) |
| `event.stopPropagation()` | stop bubbling to ancestors (rarely needed) |
| `event.key`, `event.code` | keyboard: `'Enter'`, `'a'` / physical key `'KeyA'` |
| `event.ctrlKey`, `metaKey`, `shiftKey`, `altKey` | modifier keys |
| `event.clientX`, `clientY` | pointer position in the viewport |

## Bubbling and delegation

Most events **bubble**: after firing on the target, they fire on each ancestor up to `document`. So one listener on a parent can handle every child, including children added later:

```html run
<ul id="todo">
  <li>Buy milk <button data-action="done">Done</button> <button data-action="delete">Delete</button></li>
  <li>Walk dog <button data-action="done">Done</button> <button data-action="delete">Delete</button></li>
</ul>
<script>
  document.getElementById('todo').addEventListener('click', (e) => {
    const button = e.target.closest('button[data-action]');
    if (!button) return;                              // a click somewhere else in the list
    const li = button.closest('li');
    if (button.dataset.action === 'done') li.style.textDecoration = 'line-through';
    if (button.dataset.action === 'delete') li.remove();
    console.log(button.dataset.action, li.firstChild.textContent.trim());
  });
</script>
```

## Keyboard

```js
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeMenu();
  if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); save(); }   // Ctrl/⌘+S
});
```

Ignore shortcuts while the user is typing: `if (e.target.closest('input, textarea, [contenteditable]')) return;`.

## Pointer and focus

| Event | Fires when |
|---|---|
| `click` | primary click or tap, **and** Enter/Space on buttons (so it's keyboard-accessible) |
| `pointerdown` / `pointermove` / `pointerup` | mouse, pen and touch in one API |
| `focus` / `blur` | an element gains / loses focus (don't bubble) |
| `focusin` / `focusout` | the same, but they bubble (good for delegation) |
| `mouseenter` / `mouseleave` | hover in and out (don't bubble) |

## Forms

| Event | Fires when |
|---|---|
| `input` | the value changes (every keystroke) |
| `change` | the value is committed (blur, select a radio, pick a file) |
| `submit` | the form is submitted (Enter in a field, or a submit button) |
| `invalid` | a field fails built-in validation on submit |
| `reset` | the form is reset |

```js
form.addEventListener('submit', (e) => {
  e.preventDefault();                                       // stay on the page
  const data = Object.fromEntries(new FormData(form));      // { email: '…', plan: 'pro' }
  console.log(data);
});
```

## Page lifecycle

```js
document.addEventListener('DOMContentLoaded', init);   // HTML parsed (modules already run after this)
window.addEventListener('load', afterImages);          // everything, including images, loaded
document.addEventListener('visibilitychange', () => { if (document.hidden) pauseGame(); });
window.addEventListener('beforeunload', (e) => { if (unsaved) e.preventDefault(); });
```

## Custom events

```js
const cart = new EventTarget();
cart.addEventListener('change', (e) => updateBadge(e.detail.count));
cart.dispatchEvent(new CustomEvent('change', { detail: { count: 3 } }));
```

## Removing listeners

```js
const controller = new AbortController();
window.addEventListener('scroll', onScroll, { signal: controller.signal });
window.addEventListener('resize', onResize, { signal: controller.signal });
controller.abort();                    // removes both at once

button.removeEventListener('click', handler);   // needs the same function reference
```

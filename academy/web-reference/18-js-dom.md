---
title: The DOM
group: JavaScript
summary: Finding elements, reading and changing text, attributes, classes and styles, creating and removing elements safely, data attributes, templates, and performance tips.
---
## Finding elements

```js
document.querySelector('#cart')              // first match or null
document.querySelector('.item.active')
document.querySelectorAll('li')              // static NodeList: use for…of or [...]
cart.querySelector('button')                 // search inside an element
document.getElementById('cart')              // fastest for ids
btn.closest('.card')                         // nearest ancestor matching (or itself)
```

`querySelector` takes any CSS selector. Check for `null` before using the result.

## Text, attributes, classes and styles

```js
el.textContent = 'Safe text';                // sets text; HTML in it is shown literally ✅
el.innerHTML = userInput;                    // ❌ parses HTML: script injection risk (XSS)

el.getAttribute('href');   el.setAttribute('aria-expanded', 'true');   el.removeAttribute('hidden');
el.hidden = true;          input.value;      checkbox.checked;          link.href

el.classList.add('active');   el.classList.remove('active');
el.classList.toggle('open');  el.classList.toggle('open', isOpen);   el.classList.contains('open')

el.style.setProperty('--progress', '40%');   // set a CSS variable; prefer classes for styling
el.dataset.id;                               // reads data-id="…"
```

## Creating elements

```html run
<ul id="list"></ul>
<script>
  const people = [{ name: 'Ada', role: 'admin' }, { name: '<b>Mallory</b>', role: 'guest' }];
  const list = document.getElementById('list');

  function item({ name, role }) {
    const li = document.createElement('li');
    const strong = document.createElement('strong');
    strong.textContent = name;                 // even "<b>…</b>" stays plain text
    li.append(strong, ` (${role})`);           // append takes elements and strings
    li.dataset.role = role;
    return li;
  }

  list.replaceChildren(...people.map(item));   // swap all children in one go
</script>
```

A tiny helper keeps creation readable:

```js
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  el.append(...children);
  return el;
}
document.body.append(h('button', { class: 'btn', onclick: () => alert('hi') }, 'Say hi'));
```

## Moving and removing

```js
parent.append(child);        parent.prepend(child);
ref.before(newEl);           ref.after(newEl);
el.replaceWith(newEl);       el.remove();
parent.replaceChildren();    // remove all children
const copy = el.cloneNode(true);
```

Appending an element that's already in the page **moves** it.

## Templates

```html
<template id="row-tpl">
  <tr><td class="name"></td><td class="score"></td></tr>
</template>
```

```js
const tpl = document.getElementById('row-tpl');
const row = tpl.content.cloneNode(true);
row.querySelector('.name').textContent = 'Ada';
row.querySelector('.score').textContent = '93';
tbody.append(row);
```

## Reading layout

```js
const box = el.getBoundingClientRect();     // x, y, width, height relative to the viewport
el.scrollIntoView({ behavior: 'smooth', block: 'center' });
el.focus();
getComputedStyle(el).color;
```

## Performance tips

- Build many elements off-page (in an array or a `DocumentFragment`), then insert once.
- Don't read layout (`offsetHeight`, `getBoundingClientRect`) and write styles in the same loop; batch reads, then writes.
- Use [event delegation](/web-reference/js-events) instead of a listener per item.
- For lists of thousands of rows, render only what's visible.

> [!PITFALL]
> Code that runs before the HTML is parsed finds nothing. Use `<script type="module">` (deferred automatically) or put scripts at the end of `<body>`.

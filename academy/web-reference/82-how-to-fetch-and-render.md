---
title: "How to: fetch data and render a list"
group: How to
summary: Load JSON from an API, show loading, empty and error states, render items safely with the DOM, add search with debounce, and cancel stale requests.
---
Every data screen has four states: **loading**, **error**, **empty** and **loaded**. Handle all four and the page never looks broken.

## The HTML

```html
<label for="q">Search users</label>
<input id="q" type="search" autocomplete="off">
<p id="status" role="status"></p>
<ul id="results"></ul>
```

## The module

```js
// users.js  (<script type="module" src="users.js">)
const input = document.getElementById('q');
const status = document.getElementById('status');
const results = document.getElementById('results');
let controller;                                     // cancels the previous request

async function search(term) {
  controller?.abort();                              // a newer search supersedes the old one
  controller = new AbortController();
  status.textContent = 'Loading…';
  results.setAttribute('aria-busy', 'true');

  try {
    const url = new URL('https://jsonplaceholder.typicode.com/users');
    const res = await fetch(url, { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const users = await res.json();

    const q = term.trim().toLowerCase();
    const matches = users.filter((u) => u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q));

    results.replaceChildren(...matches.map(renderUser));
    status.textContent = matches.length ? `${matches.length} found` : `No users match “${term}”.`;
  } catch (err) {
    if (err.name === 'AbortError') return;          // replaced by a newer search: say nothing
    results.replaceChildren();
    status.textContent = err.name === 'TimeoutError'
      ? 'The server is taking too long. Try again.'
      : 'Could not load users. Check your connection.';
    console.error(err);
  } finally {
    results.removeAttribute('aria-busy');
  }
}

function renderUser(user) {
  const li = document.createElement('li');
  const name = document.createElement('strong');
  name.textContent = user.name;                     // textContent: API data can't inject HTML
  const email = document.createElement('a');
  email.href = `mailto:${user.email}`;
  email.textContent = user.email;
  li.append(name, ' · ', email);
  return li;
}

function debounce(fn, ms) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

input.addEventListener('input', debounce((e) => search(e.target.value), 250));
search('');
```

The Run sandbox on this site blocks network access, so try this in a local file served with `npx serve` or `python -m http.server`.

## The ideas

| Problem | Solution here |
|---|---|
| a slow request finishing after a newer one | `AbortController`: abort the old request |
| the server hangs | `AbortSignal.timeout(8000)`, combined with `AbortSignal.any` |
| 404/500 treated as success | check `res.ok` and throw |
| hostile text in the data | `textContent`, never `innerHTML` |
| a request per keystroke | `debounce` |
| screen readers don't notice updates | `role="status"` on the message, `aria-busy` while loading |
| blank screen on failure | a clear message, plus the details in the console |

## Going further

- Cache responses in a `Map` keyed by URL so going back is instant.
- Page through large results with `?page=` and a "Load more" button.
- Search on the server (`?q=`) instead of filtering everything in the browser once data gets big.

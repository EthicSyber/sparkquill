---
title: Fetch, JSON and APIs
group: JavaScript
summary: GET and POST with fetch, checking res.ok, reading JSON, sending JSON and forms, headers, query strings with URLSearchParams, timeouts, CORS in plain words, and JSON gotchas.
---
## GET some JSON

```js
async function getUser(id) {
  const res = await fetch(`/api/users/${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error(`HTTP ${res.status} ${res.statusText}`);   // fetch doesn't throw on 404/500!
  return res.json();
}
```

`fetch` only rejects on **network** failure. A 404 or 500 is a successful fetch with `res.ok === false`, so always check it.

## POST JSON

```js
const res = await fetch('/api/todos', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ title: 'Buy milk', done: false }),
});
const created = await res.json();
```

## Send a form

```js
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const res = await fetch(form.action, { method: 'POST', body: new FormData(form) });   // multipart, files included
  if (!res.ok) return showError(await res.text());
});
```

## The response

| Member | Gives |
|---|---|
| `res.ok`, `res.status`, `res.statusText` | `true` for 200–299, the code, the phrase |
| `res.headers.get('content-type')` | a header |
| `await res.json()` | parsed JSON |
| `await res.text()` | the body as text |
| `await res.blob()` | binary (images, files) |

A body can only be read **once**.

## Query strings

```js run
const params = new URLSearchParams({ q: 'dragon fang', page: 2 });
params.append('tag', 'rare');
console.log(`/api/search?${params}`);                     // spaces and & are encoded for you

const url = new URL('https://example.com/search?q=cats&page=3');
console.log(url.searchParams.get('page'), url.hostname);
url.searchParams.set('page', '4');
console.log(url.href);
```

## Timeouts and cancellation

```js
try {
  const res = await fetch(url, { signal: AbortSignal.timeout(8000) });
} catch (err) {
  if (err.name === 'TimeoutError') showError('The server took too long.');
  else if (err.name === 'AbortError') { /* cancelled on purpose */ }
  else showError('Network problem. Are you online?');
}
```

## CORS in plain words

A page on `https://my.site` can **send** a request to `https://api.other.com`, but the browser only lets your code **read** the response if the API answers with an `Access-Control-Allow-Origin` header that allows your site. If you see "blocked by CORS policy":

- it's the **server's** setting, not your JavaScript;
- call your own backend, which calls the API (no CORS between servers), or use an API that enables CORS;
- never "fix" it with a random public proxy that sees all your traffic.

## JSON

```js run
const data = { name: 'Ada', joined: new Date(Date.UTC(2026, 0, 2)), tags: new Set(['a']), skip: undefined, n: NaN };
const text = JSON.stringify(data, null, 2);
console.log(text);       // Date → string, Set → {}, undefined dropped, NaN → null
const back = JSON.parse(text, (k, v) => (k === 'joined' ? new Date(v) : v));
console.log(back.joined instanceof Date);
try { JSON.parse("{ name: 'Ada' }"); } catch (e) { console.log(e.name); }   // keys need "double quotes"
```

| JSON can hold | It can't hold |
|---|---|
| objects, arrays, strings, numbers, `true`/`false`, `null` | `undefined`, functions, `Date` (becomes a string), `Map`/`Set`, `NaN`/`Infinity` (become `null`), comments, trailing commas |

> [!PYTHON]
> `fetch` + `res.json()` is `requests.get(url).json()` (or `httpx`), and `JSON.stringify`/`JSON.parse` are `json.dumps`/`json.loads`. Unlike `raise_for_status()`, you check `res.ok` yourself.

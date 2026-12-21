---
title: Storage in the browser
group: JavaScript
summary: localStorage and sessionStorage, storing objects as JSON safely, quotas and errors, syncing between tabs, IndexedDB for more data, cookies, and what never to store.
---
## localStorage and sessionStorage

| | `localStorage` | `sessionStorage` |
|---|---|---|
| Lasts | until cleared | until the tab closes |
| Shared between tabs | yes (same origin) | no |
| Size | about 5 MB per origin | about 5 MB |
| Holds | strings only | strings only |

```js
localStorage.setItem('theme', 'dark');
localStorage.getItem('theme');          // 'dark', or null if missing
localStorage.removeItem('theme');
localStorage.clear();                   // everything for this origin
```

## Objects as JSON, safely

Storage holds strings, and anything stored may be missing, old or corrupted (or edited by the user). Wrap it:

```js run
const store = {
  get(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw === null ? fallback : JSON.parse(raw);
    } catch {
      return fallback;                    // bad JSON, or storage blocked
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (err) {                       // QuotaExceededError, private mode, blocked
      console.warn('Could not save', key, err.name);
      return false;
    }
  },
};

store.set('settings', { volume: 0.8, theme: 'dark' });
console.log(store.get('settings', {}));
console.log(store.get('missing', { fresh: true }));
```

In the sandboxed Run frame storage is blocked, so this demo shows the fallback path; on a real page it saves.

Validate what you load: check types and ranges, and keep a `version` field so you can migrate old data.

## Syncing between tabs

```js
window.addEventListener('storage', (e) => {
  if (e.key === 'theme') applyTheme(e.newValue);    // fires in OTHER tabs of the same origin
});
```

## IndexedDB for more data

For more than a few megabytes, many records, or binary data (images, audio), use **IndexedDB**: an async database in the browser. Its API is verbose; small wrappers like `idb-keyval` make it a one-liner (`await set('key', value)`).

## Cookies

Cookies are sent to the server with **every** request, which is what makes them right for sessions and wrong for app data.

```js
document.cookie = 'lang=pt; Max-Age=31536000; Path=/; SameSite=Lax; Secure';
```

Login session cookies should be set by the server with `HttpOnly` (unreadable from JavaScript), `Secure` and `SameSite`.

## Never store

- passwords, or long-lived access tokens, in `localStorage`: any script on the page (including an injected one) can read it;
- personal data you don't need;
- anything you can't afford to lose: users clear storage, and browsers evict it under pressure.

> [!TIP]
> Give users an **export** (download JSON) and **import** for anything valuable stored locally, like this site does for Academy notes.

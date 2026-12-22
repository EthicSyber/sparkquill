---
title: "J17: Browser storage"
group: "Part 3: JavaScript in the browser"
summary: localStorage and sessionStorage, serializing state, cookies at a glance, and what never to store in the browser.
decks: [web-dev]
---
## What you'll learn

- `localStorage` and `sessionStorage`: saving small amounts of data in the browser
- Storing objects and arrays as JSON, and loading them safely
- Versioning what you store, so a new version of your page can read old data
- Cookies, and when they're the right tool instead
- What must **never** go in browser storage
- A theme switch that remembers the choice (the one H15 prepared for)

So far, everything a page knew was lost on reload. Browser storage keeps small amounts of data on the person's own device, for your site only.

## Storage can be missing

First, something every page that uses storage must handle: it isn't always there. Run this:

```js run
function storageWorks(kind) {
  try {
    const store = window[kind];          // just reading the property can throw
    store.setItem("__test__", "1");
    store.removeItem("__test__");
    return true;
  } catch (error) {
    console.log(`${kind} is blocked here: ${error.name}`);
    return false;
  }
}

console.log(storageWorks("localStorage"));
console.log(storageWorks("sessionStorage"));
```

The Academy runs examples in a locked-down frame with no origin of its own, so the browser refuses storage, and even **reading** `localStorage` throws a `SecurityError`. Real pages can hit the same thing: some privacy settings and embedded frames block storage, and a full store throws `QuotaExceededError` when you save. A page that assumes storage works will break for those people; a page that checks can carry on without saving.

To try the API itself, run your own page from VS Code's preview or Live Server (J0), which give it a proper `http://` origin, and use the DevTools console. In Chrome and Edge, **Application → Storage** shows what a page has saved; in Firefox it's **Storage**, and in Safari **Storage** in the Web Inspector.

## `localStorage` and `sessionStorage`

Both have the same small API: text keys and text values.

```js
localStorage.setItem("name", "Sam");
console.log(localStorage.getItem("name"));       // Sam
console.log(localStorage.getItem("missing"));    // null

localStorage.setItem("visits", 3);
console.log(typeof localStorage.getItem("visits"), localStorage.getItem("visits"));   // string 3

localStorage.setItem("prefs", { size: "large" });
console.log(localStorage.getItem("prefs"));      // [object Object]: not what you meant

console.log(localStorage.length, localStorage.key(0) !== null);   // 3 true
localStorage.removeItem("name");
console.log(localStorage.getItem("name"));       // null
localStorage.clear();                            // everything this site stored, gone
console.log(localStorage.length);                // 0
```

(Run on a page served from `http://localhost`; the comments show what Chrome printed.)

- **Everything is stored as a string.** `3` came back as `"3"`, and an object became the useless `"[object Object]"`.
- `getItem` returns `null` for a key that was never set.
- `localStorage` lasts until it's cleared, by your code or the person. `sessionStorage` lasts only while that **tab** is open: it survives a reload, but each tab has its own, and closing the tab deletes it.
- Storage belongs to an **origin**: the scheme, host and port together. So `http://localhost:5500` and `http://localhost:8000` have separate storage, and no other site can read yours.
- There's room for about 5 MB per origin. That's plenty for settings and notes, not for files or images.
- The calls are **synchronous**: the page waits for them. Fine for small data; don't save on every keystroke of a huge document.

## Objects and arrays: JSON

To store anything other than text, turn it into JSON with `JSON.stringify` and back with `JSON.parse` (J9). Loading needs care, because saved data can be missing, damaged, or from an older version of your page. This example uses real storage where it can, and a stand-in otherwise, so it runs here too:

```js run
// Real storage if this page is allowed it; otherwise a stand-in that keeps data in memory.
function openStorage() {
  try {
    localStorage.setItem("__test__", "1");
    localStorage.removeItem("__test__");
    return localStorage;
  } catch {
    console.log("(storage is blocked here, so this example keeps data in memory)");
    const data = new Map();
    return {
      getItem: key => (data.has(key) ? data.get(key) : null),
      setItem: (key, value) => data.set(key, String(value)),
      removeItem: key => data.delete(key),
    };
  }
}

const store = openStorage();

const settings = { size: "large", sounds: false, seen: ["j14", "j15"], saved: new Date("2026-12-22T09:30:00Z") };
store.setItem("settings", JSON.stringify(settings));
const back = JSON.parse(store.getItem("settings"));
console.log(back.seen, back.sounds);              // ["j14", "j15"] false
console.log(typeof back.saved, back.saved);       // string 2026-12-22T09:30:00.000Z: dates come back as text

function load(key, fallback) {
  const text = store.getItem(key);
  if (text === null) return fallback;             // never saved
  try {
    return JSON.parse(text);
  } catch {
    console.log(`"${key}" couldn't be read, so starting fresh`);
    return fallback;
  }
}

store.setItem("settings", "{oops");                // damaged, by a bug or by hand in DevTools
console.log(load("settings", { size: "medium" }));
console.log(load("never-saved", []));
```

- JSON keeps strings, numbers, booleans, `null`, arrays and plain objects. **Dates come back as strings**: turn them back with `new Date(text)` when you load. `Map`, `Set`, functions and `undefined` don't survive at all.
- `load` handles the three cases: never saved (`null` from `getItem`), damaged (`JSON.parse` throws), and fine. Data in storage can be edited in DevTools by anyone using the page, so treat it as input, not as something your code wrote.
- The `openStorage` stand-in has the same `getItem` and `setItem` methods as the real thing, so the rest of the code doesn't care which it got.

## Versioning what you store

Your page will change, but data saved by last month's version is still sitting in people's browsers. Store a **version number** with your data, and upgrade old data when you load it:

```js run
// An older version of the app saved notes as a bare array of strings.
const store = new Map();
store.set("notes", JSON.stringify(["Buy seeds", "Water the tomatoes"]));

const VERSION = 2;

function upgrade(saved) {
  if (Array.isArray(saved)) {
    saved = { version: 1, notes: saved };          // version 1 had no wrapper
  }
  if (saved.version === 1) {
    saved = { version: 2, notes: saved.notes.map((text, i) => ({ id: i + 1, text, done: false })) };
  }
  if (saved.version !== VERSION) {
    throw new Error(`Saved notes are version ${saved.version}, newer than this app`);
  }
  return saved;
}

const notes = upgrade(JSON.parse(store.get("notes")));
console.log(notes.version, notes.notes[1]);        // 2 { id: 2, text: "Water the tomatoes", done: false }
store.set("notes", JSON.stringify(notes));          // save in the new shape straight away

try {
  upgrade({ version: 3, notes: [] });
} catch (error) {
  console.log(error.message);
}
```

Each step upgrades one version to the next, so data from any older version passes through every step in order. Save the upgraded data straight away, and refuse data from a *newer* version than the code knows (someone who opened a newer copy of the page, then an older one) instead of guessing.

Name your keys after your app (`garden-notes.notes`, not `notes`): every page on an origin shares one storage, and on `localhost` that includes every project you've ever run there.

## Other tabs

When one tab changes `localStorage`, every *other* tab of the same origin gets a `storage` event, so they can stay in step:

```js
window.addEventListener("storage", event => {
  console.log(event.key, event.oldValue, "→", event.newValue);
});
```

The tab that made the change doesn't get the event. `sessionStorage` changes don't send it at all, since no other tab can see them.

## Cookies

Cookies are older, and different in an important way: **the browser sends them to the server with every request** to that site. That's what they're for: the server sets a cookie when you sign in, and recognises you on every later request (A11).

```js
document.cookie = "theme=dark; max-age=31536000; path=/; SameSite=Lax";
document.cookie = "size=large; max-age=31536000; path=/; SameSite=Lax";
console.log(document.cookie);                         // theme=dark; size=large
document.cookie = "theme=; max-age=0; path=/";        // deleting = expiring it
console.log(document.cookie);                         // size=large
```

`document.cookie` is an odd API: reading it gives every cookie as one string, and assigning to it sets or replaces *one* cookie. For data only your JavaScript needs, use `localStorage`: it's simpler, holds more, and doesn't add weight to every request.

| | `localStorage` | `sessionStorage` | Cookies |
|---|---|---|---|
| Lasts | until cleared | until the tab closes | until they expire |
| Sent to the server | no | no | **yes**, with every request |
| Size | about 5 MB | about 5 MB | about 4 KB each |
| Readable by JavaScript | yes | yes | yes, unless `HttpOnly` |
| Use it for | settings, drafts, saved work | one tab's state | sign-in sessions (set by the server) |

## Never store secrets

Any JavaScript running on your page can read `localStorage`: yours, a library's, and **an attacker's** if they find an XSS hole (J14). So never put these in browser storage:

- passwords, or anything that could rebuild one;
- sign-in tokens and API keys (a stolen token is as good as a password until it expires);
- other people's personal data.

Sign-in belongs in a cookie the **server** sets with `HttpOnly` (JavaScript can't read it at all), `Secure` (HTTPS only) and `SameSite`, as A11 and A13 did. Also remember that storage is on a shared device in plain text: anything you save there, the next person to use that browser profile can read.

## Practice

**1. `[object Object]`.** Someone saves `localStorage.setItem("cart", cart)` and loads it with `localStorage.getItem("cart")`. What goes wrong, and what's the fix?

:::answer
Storage only holds strings, so the object is turned into `"[object Object]"` and the data is lost. Save `JSON.stringify(cart)` and load with `JSON.parse(...)`, handling `null` and damaged data.
:::

**2. Visit counter.** Count how many times this page has been loaded, and greet first-time visitors differently. Make it work even when storage is blocked, and when the saved value isn't a number.

:::solution
```js run
function openStorage() {
  try {
    localStorage.setItem("__test__", "1");
    localStorage.removeItem("__test__");
    return localStorage;
  } catch {
    console.log("(storage is blocked here, so this example keeps data in memory)");
    const data = new Map();
    return { getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, String(value)) };
  }
}

const store = openStorage();
const KEY = "visit-count";
const saved = Number(store.getItem(KEY));                 // Number(null) is 0
const visits = (Number.isInteger(saved) && saved > 0 ? saved : 0) + 1;
store.setItem(KEY, visits);
console.log(visits === 1 ? "Welcome!" : `Welcome back: this is visit ${visits}.`);
```

Here, storage is blocked, so every run is a first visit. On a served page, three reloads printed `Welcome!`, then `Welcome back: this is visit 2.` and `this is visit 3.`
:::

**3. Which one?** Where should each go: a half-written comment; the person's chosen text size; a sign-in session?

:::answer
The half-written comment in `sessionStorage` (it should survive a reload, but not live forever), or `localStorage` if it should survive closing the tab. The text size in `localStorage`. The sign-in session in an `HttpOnly` cookie set by the server, never in storage.
:::

## Project: Garden notes

> [!PROJECT]
> In `~/CodingLab/javascript/j17/`, build a notes widget:
> 1. Add notes from a text box, newest first, each with the date and time and a Delete button. Show the count.
> 2. Notes survive a reload: store them as JSON with a version number, and cope with missing or damaged data.
> 3. A half-written note survives a reload of the tab (but not closing it).
> 4. A **theme switch** with three choices, "Same as my device", Light and Dark, that sets `data-theme` on `html` (H15) and is remembered.
> 5. Other open tabs update when the notes or theme change.
> 6. If storage is blocked or full, say so instead of failing quietly.
>
> Open it from VS Code's preview or Live Server so it has an `http://` origin.

:::hint
Keep the notes in an array and write one `render()` function that rebuilds the list from it, as in J14. After any change: update the array, save, render. Use the key names `garden-notes.notes`, `garden-notes.theme` and `garden-notes.draft`. For the theme, `document.documentElement.dataset.theme = "dark"` sets the attribute and `delete document.documentElement.dataset.theme` removes it.
:::

:::solution Project solution
```html run
<style>
  :root {
    color-scheme: light dark;
    --bg: light-dark(#ffffff, #0f172a);
    --text: light-dark(#1e293b, #e2e8f0);
    --muted: light-dark(#475569, #94a3b8);
    --line: light-dark(#94a3b8, #475569);
    --accent: light-dark(#0c4f75, #7dd3fc);
    --accent-text: light-dark(#ffffff, #0f172a);
  }
  :root[data-theme="light"] { color-scheme: light; }
  :root[data-theme="dark"] { color-scheme: dark; }
  body { background: var(--bg); color: var(--text); font-family: system-ui, sans-serif; }
  .notes { max-width: 32rem; }
  .notes fieldset { border: 1px solid var(--line); border-radius: 0.375rem; display: flex; gap: 1rem; }
  .notes textarea { font: inherit; inline-size: 100%; min-block-size: 4rem; box-sizing: border-box; padding: 0.4rem;
                    background: var(--bg); color: var(--text); border: 1px solid var(--line); border-radius: 0.25rem; }
  .notes button { font: inherit; padding: 0.4rem 0.9rem; border-radius: 0.25rem; cursor: pointer;
                  border: 1px solid var(--accent); background: var(--accent); color: var(--accent-text); }
  .notes button.quiet { background: transparent; color: var(--accent); }
  .note-list { list-style: none; padding: 0; }
  .note-list li { display: flex; justify-content: space-between; align-items: start; gap: 1rem;
                  padding: 0.5rem 0; border-block-end: 1px solid var(--line); }
  .note-list p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
  .note-list time { color: var(--muted); font-size: 0.875rem; }
  .warning { border-inline-start: 4px solid #b45309; padding-inline-start: 0.75rem; }
</style>
<section class="notes" aria-labelledby="notes-title">
  <h1 id="notes-title">Garden notes</h1>

  <fieldset>
    <legend>Theme</legend>
    <label><input type="radio" name="theme" value="system" checked> Same as my device</label>
    <label><input type="radio" name="theme" value="light"> Light</label>
    <label><input type="radio" name="theme" value="dark"> Dark</label>
  </fieldset>

  <p id="storage-warning" class="warning" role="status"></p>

  <form id="add">
    <label for="text">New note</label>
    <textarea id="text" name="text" required maxlength="500"></textarea>
    <button>Add note</button>
  </form>

  <h2 id="list-title">Your notes</h2>
  <p id="count" role="status"></p>
  <ul id="list" class="note-list" aria-labelledby="list-title"></ul>
</section>
<script>
  const KEYS = { notes: "garden-notes.notes", theme: "garden-notes.theme", draft: "garden-notes.draft" };
  const VERSION = 1;

  // ----- storage that may not be there -----
  function openStorage(kind) {
    try {
      const store = window[kind];
      store.setItem("__test__", "1");
      store.removeItem("__test__");
      return store;
    } catch {
      return null;
    }
  }
  const local = openStorage("localStorage");
  const session = openStorage("sessionStorage");
  const warning = document.querySelector("#storage-warning");
  warning.hidden = local !== null;
  if (!local) warning.textContent = "This browser isn't letting the page save, so notes will be lost when you close it.";

  function save(key, value) {
    if (!local) return;
    try {
      local.setItem(key, JSON.stringify(value));
    } catch (error) {                                  // usually QuotaExceededError: storage is full
      warning.hidden = false;
      warning.textContent = `Couldn't save (${error.name}). Delete some notes and try again.`;
    }
  }

  function loadNotes() {
    const text = local?.getItem(KEYS.notes);
    if (!text) return [];
    try {
      const saved = JSON.parse(text);
      if (saved.version !== VERSION || !Array.isArray(saved.notes)) throw new Error("unexpected shape");
      return saved.notes.filter(n => typeof n.id === "string" && typeof n.text === "string");
    } catch {
      warning.hidden = false;
      warning.textContent = "Saved notes couldn't be read, so the list starts empty.";
      return [];
    }
  }

  // ----- theme -----
  function applyTheme(theme) {
    if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;
    else delete document.documentElement.dataset.theme;          // follow the device
    document.querySelector(`input[name="theme"][value="${theme}"]`).checked = true;
  }
  const savedTheme = local ? JSON.parse(local.getItem(KEYS.theme) ?? '"system"') : "system";
  applyTheme(["light", "dark"].includes(savedTheme) ? savedTheme : "system");

  document.querySelector("fieldset").addEventListener("change", event => {
    applyTheme(event.target.value);
    save(KEYS.theme, event.target.value);
  });

  // ----- notes -----
  let notes = loadNotes();
  const list = document.querySelector("#list");
  const dateFormat = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" });

  function render() {
    const items = notes.map(note => {
      const li = document.createElement("li");
      const body = document.createElement("div");
      const p = document.createElement("p");
      p.textContent = note.text;                                   // text, never HTML
      const time = document.createElement("time");
      time.dateTime = note.created;
      time.textContent = dateFormat.format(new Date(note.created));
      body.append(p, time);
      const del = document.createElement("button");
      del.className = "quiet";
      del.dataset.id = note.id;
      del.textContent = "Delete";
      del.setAttribute("aria-label", `Delete note: ${note.text.slice(0, 40)}`);
      li.append(body, del);
      return li;
    });
    list.replaceChildren(...items);
    document.querySelector("#count").textContent =
      notes.length === 0 ? "No notes yet." : `${notes.length} note${notes.length === 1 ? "" : "s"}.`;
  }

  const form = document.querySelector("#add");
  const textarea = document.querySelector("#text");

  form.addEventListener("submit", event => {
    event.preventDefault();
    const text = textarea.value.trim();
    if (!text) return;
    notes = [{ id: crypto.randomUUID(), text, created: new Date().toISOString() }, ...notes];
    save(KEYS.notes, { version: VERSION, notes });
    textarea.value = "";
    session?.removeItem(KEYS.draft);
    render();
    textarea.focus();
  });

  list.addEventListener("click", event => {
    const button = event.target.closest("button[data-id]");
    if (!button) return;
    notes = notes.filter(note => note.id !== button.dataset.id);
    save(KEYS.notes, { version: VERSION, notes });
    render();
    textarea.focus();                                              // the button is gone; don't lose focus
  });

  // A half-written note survives a reload of this tab, but not closing it.
  textarea.value = session?.getItem(KEYS.draft) ?? "";
  textarea.addEventListener("input", () => session?.setItem(KEYS.draft, textarea.value));

  // Another tab changed the notes or the theme: catch up.
  window.addEventListener("storage", event => {
    if (event.key === KEYS.notes) { notes = loadNotes(); render(); }
    if (event.key === KEYS.theme) applyTheme(JSON.parse(event.newValue ?? '"system"'));
  });

  render();
</script>
```

Running here, storage is blocked, so you'll see the warning and the notes last only until you leave the page. Served from `http://localhost` in Chrome:

| Done | Result |
|---|---|
| Add "Sow basil on Friday", then a note of `<img src=x onerror=alert(1)>` | "2 notes.", newest first; the second shows as text, with no image created |
| Choose Dark, type "half a thought", reload | both notes still there, dark theme and the Dark button still chosen, "half a thought" back in the box |
| Open the page in a second tab | same notes, but an empty box: the draft belongs to the first tab |
| In the second tab, delete a note and choose Light | the first tab switches to "1 note." and the light theme straight away |
| Delete a note with the keyboard | focus moves to the text box, not lost with the button |
| Damage the saved notes in DevTools, reload | "Saved notes couldn't be read, so the list starts empty." |
| Fill storage almost to the limit, add a note | "Couldn't save (QuotaExceededError). Delete some notes and try again." |

axe found no problems in either theme. On a real site, the line that applies the saved theme goes in a small `<script>` in the `<head>`, so the page doesn't flash in the wrong theme before the rest loads.
:::

> [!CHALLENGE]
> Add **Export** and **Import** buttons: export downloads the notes as a `.json` file, and import reads one back (with `<input type="file">` and `await file.text()`), checking its shape and version before replacing anything.

## Quick reference

| You want | Write |
|---|---|
| Save / load text | `localStorage.setItem(key, text)` / `localStorage.getItem(key)` |
| Save / load data | `setItem(key, JSON.stringify(value))` / `JSON.parse(getItem(key))` |
| Remove one / all | `removeItem(key)` / `clear()` |
| Only for this tab | `sessionStorage`, same methods |
| Hear other tabs | `window.addEventListener("storage", ...)` |
| Safe loading | check for `null`, `try` the `JSON.parse`, check the version |
| Storage may be blocked or full | `try`/`catch` around access and `setItem` |
| Sign-in | an `HttpOnly`, `Secure`, `SameSite` cookie, set by the server |

## Self-check

**1.** What does `localStorage.getItem("x")` return if `x` was never saved?

:::answer
`null`.
:::

**2.** What's the difference between `localStorage` and `sessionStorage`?

:::answer
`localStorage` lasts until it's cleared and is shared by every tab of the origin; `sessionStorage` belongs to one tab and is deleted when that tab closes.
:::

**3.** Why store a version number with your data?

:::answer
So a later version of your page can recognise data saved by an earlier one and upgrade it, instead of misreading it.
:::

**4.** Why must sign-in tokens never go in `localStorage`?

:::answer
Any script on the page can read it, so an XSS attack could steal the token and use it. A server-set `HttpOnly` cookie can't be read by JavaScript at all.
:::

**5.** What happens to a `Date` saved with `JSON.stringify`?

:::answer
It's saved as an ISO string, and comes back from `JSON.parse` as a string, not a `Date`; convert it with `new Date(text)`.
:::

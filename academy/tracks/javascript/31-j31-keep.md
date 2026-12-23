---
title: "J31: Keep, a form that never loses your words"
group: "Part 5: Real-world JavaScript"
summary: "Build a report form for the real world: a connection that drops, a server that's down, a reply that gets lost, storage that's full and drafts from an older version. The text is never lost, the report arrives exactly once, and fast-check tries to prove you wrong."
decks: [web-dev, http-status-codes]
---
## What you'll build

You've written a long message in a web form. You press Send on a train, in a tunnel. The page says "Error", and your text is gone. Everybody knows that feeling, and it's always the page's fault.

**keep** is a small "Report a problem" page that treats bad connections as normal:

- What you type is saved as you go. Close the tab, come back, and it's still there.
- When the server can't be reached, it says so in plain words, and nothing is lost.
- Press Send as often as you like: the report arrives **once**.
- When there's a bug in somebody else's browser, you hear about it.

[J22](/tracks/javascript/j22-errors-and-debugging) covered errors, [J24](/tracks/javascript/j24-fetch-and-apis) `fetch`, and [J29](/tracks/javascript/j29-testing) testing. This module puts them to work on the question behind all three: *what does the person see when it goes wrong?*

## What you'll learn

- Why "did it work?" has three answers and not two
- Requests that can be repeated without harm
- Reading saved data that may be old, damaged or not yours
- Storage that's full or blocked
- Hearing about errors from other people's browsers
- **Property-based tests** with fast-check, which look for the case you forgot

You need Node 24 or later for the server and the tests:

```bash
mkdir keep && cd keep
npm init -y && npm pkg set type=module scripts.test="node --test" scripts.start="node server.js"
npm install --save-dev fast-check
```

## Three answers

Here's how most forms send their text:

```js
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  await fetch("/reports", { method: "POST", body: JSON.stringify({ title: title.value, details: details.value }) });
  form.reset();
  status.textContent = "Thank you!";
});
```

`fetch` only rejects when there's **no answer at all**. For a 503 or a 422 it's content, so this page says "Thank you!" and wipes the text while the server has nothing. And without a connection, the rejection isn't caught: nothing happens on the page, and people press Send again.

Checking `response.ok` helps, but one case remains, and it's the interesting one:

```text
page    ── the report ──▶  server saves it
page       ✗ ◀── "OK" ──   the connection breaks here
```

The page gets an error. The server has the report. From the page, this looks **exactly the same** as a request that never arrived. So there are three outcomes:

| Outcome | What it means | What to do |
|---|---|---|
| **sent** | the server said yes | clear the form |
| **refused** | the server read it and said no | show why, keep the text |
| **unreachable** | we don't know | keep the text, let them try again |

If you treat "don't know" as "no", the user sends it again and you have it twice. If you treat it as "yes", you may have nothing.

## Safe to repeat

The way out is to make repeating harmless. The **page** gives each report an id before it's sent, and uses the same id for every attempt:

```js
async function sendOnce(report, fetch) {
  try {
    const response = await fetch("/reports/" + encodeURIComponent(report.id), {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: report.title, details: report.details }),
      signal: AbortSignal.timeout(5000),
    });
    if (response.ok) return { state: "sent" };
    if (response.status === 422) {
      const { problems } = await response.json();
      if (Array.isArray(problems)) return { state: "refused", problems: problems.map(String) };
    }
    if (response.status >= 400 && response.status < 500 && ![408, 429].includes(response.status)) {
      return { state: "refused", problems: [`The server refused it (${response.status}).`] };
    }
  } catch {
    // no connection, too slow, or a reply that makes no sense
  }
  return { state: "unreachable" };
}
```

`PUT /reports/<id>` means "this is what report `<id>` should be". Say it once or five times, and the result is the same. A request like that is **idempotent**. A `POST` means "make a new one", and does so every time.

On the server, that costs one line, because the id is the key:

```js
reports.set(id, { title: report.title, details: report.details });   // the same id again: the same report
```

With that in place, trying again is easy. Two short pauses, three attempts, and then an honest answer:

```js
export async function send(report, { fetch, wait }) {
  for (let attempt = 0; ; attempt++) {
    const result = await sendOnce(report, fetch);
    if (result.state !== "unreachable" || attempt === PAUSES.length) return result;
    await wait(PAUSES[attempt]);
  }
}
```

Look at what `sendOnce` does with strange answers. A 422 without a list of problems, or a 503 page in HTML, ends up as "unreachable" and not as a crash. A 429 or 408 means "not now", so those may be repeated. Other 4xx answers won't get better, so they aren't.

> [!NOTE]
> `fetch` and `wait` are passed in as parameters. The page gives the real ones, and the tests give pretend ones, so no test needs a network or a pause.

## A draft that survives

While someone types, the page saves a draft in `localStorage` ([J17](/tracks/javascript/j17-storage)). What it reads back later may be anything: a draft from last year's version of your page, something half-edited in the developer tools, or a value from another script on the same site. Reading it is **parsing untrusted input**:

```js
/** Reads a saved draft. Returns null for anything that isn't one, and never throws. */
export function parseDraft(text) {
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    return null;
  }
  if (data?.version === 1) data = { ...data, version: 2, details: data.text, title: "" };   // saved by the first release
  if (data?.version !== 2) return null;
  const { id, title, details } = data;                      // only these, whatever else is in there
  if (!isText(id, 64) || id === "" || !isText(title, LIMITS.title) || !isText(details, LIMITS.details)) return null;
  return { id, title, details };
}
```

- **It returns a draft or `null`.** The rest of the page never sees anything in between. A page that crashes on a bad draft would crash on **every** visit, and the visitor can't repair it.
- **It takes the three fields it knows** and ignores the rest.
- **It has a version number.** The first release saved `{ version: 1, text }`. Those drafts are still out there, so they're converted. Put a version in everything you save, from day one.

And storage itself can fail. Some browsers block it in private windows or by policy, and then even *touching* `localStorage` throws. It can also be full.

```js
/** Keeps one draft in the browser. `getStorage` is a function, because just touching localStorage can throw. */
export function createDraftStore(getStorage, key = "report-draft") {
  const attempt = (action) => {
    try {
      return { ok: true, value: action(getStorage()) };
    } catch {
      return { ok: false, value: null };                    // blocked by the browser, or full
    }
  };
  return {
    load: () => parseDraft(attempt((s) => s.getItem(key)).value),
    save: (draft) => attempt((s) => s.setItem(key, formatDraft(draft))).ok,
    clear: () => attempt((s) => s.removeItem(key)).ok,
  };
}
```

`getStorage` is a function for that reason: `createDraftStore(window.localStorage)` would already throw, outside the `try`. `save` returns whether it worked, and the page tells the user. "Send before you leave" is useful. Silence isn't.

## Putting it on the page

```js
let id = crypto.randomUUID();
const current = () => ({ id, title: title.value, details: details.value });

const draft = store.load();
if (draft) {
  id = draft.id;                                            // the same report as before, so the same id
  title.value = draft.title;
  details.value = draft.details;
  saved.textContent = "We kept what you typed last time.";
}

let timer;
form.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(saveNow, 300);
});
addEventListener("pagehide", saveNow);                      // the last chance before the page goes away

function saveNow() {
  clearTimeout(timer);
  if (title.value === "" && details.value === "") {
    store.clear();
    saved.textContent = "";
    return;
  }
  saved.textContent = store.save(current()) ? "Draft saved on this device." : "This browser can't save drafts. Send before you leave.";
}
```

The draft contains the **id**. That's easy to miss: if the page made a new id after a reload, a report whose reply got lost would arrive a second time.

`pagehide` is the last moment you can count on when someone leaves. Don't use `beforeunload` for saving: phones often skip it.

```js
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (button.disabled) return;
  button.disabled = title.readOnly = details.readOnly = true;   // nothing can be typed that would then be thrown away
  status.textContent = "Sending…";
  try {
    saveNow();
    const result = await send(current(), {
      fetch: (...args) => window.fetch(...args),
      wait: (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
    });
    if (result.state === "sent") {
      form.reset();
      store.clear();
      id = crypto.randomUUID();
      saved.textContent = "";
      status.textContent = "Thank you. We have your report.";
    } else if (result.state === "refused") {
      status.textContent = "Please check: " + result.problems.join(" ");
    } else {
      status.textContent = "We can't reach the server. Nothing is lost: try again in a moment.";
    }
  } catch (error) {
    status.textContent = "Something went wrong on our side. Your text is still here.";
    throw error;                                            // so that errors.js hears about it
  } finally {
    button.disabled = title.readOnly = details.readOnly = false;
  }
});
```

- **`readOnly` while sending.** Otherwise someone adds a sentence during the wait, and `form.reset()` throws it away.
- **`finally`** switches everything back on, whatever happened. A button that stays disabled after an error is a dead end.
- **The messages** say what happened to the *text*, because that's what people worry about.
- **`throw error`** at the end: something nobody expected happened, so let it continue to the next section.

## Hear about the bugs

An error in someone's browser is written to a console that nobody looks at. Two events catch what nothing else did, and a few lines send it home:

```js
const MAX_PER_VISIT = 5;

export function watchForErrors(target, report) {
  let sent = 0;
  const seen = new Set();
  const note = (error) => {
    const text = String(error?.stack ?? error).slice(0, 2000);
    if (sent >= MAX_PER_VISIT || seen.has(text)) return;
    seen.add(text);
    sent++;
    report(text);
  };
  target.addEventListener("error", (event) => note(event.error ?? event.message));
  target.addEventListener("unhandledrejection", (event) => note(event.reason));
}
```

An error in a loop or a timer can happen a thousand times a minute, for every visitor. Without the limit and the `Set`, your own site attacks your server. `navigator.sendBeacon` is made for this: it doesn't wait for an answer and still works while the page is closing.

> [!WARNING]
> Error texts can contain what people typed. Don't add the form's contents, cut the text off, and don't keep it for ever. The server must treat it as hostile too: anyone can send anything to `/client-errors`. That's why it's cut again there, and written with `JSON.stringify`, so that a line break can't fake a second log entry.

## The server doesn't trust the page

`maxlength` and `required` are a service to honest users. Anyone else sends requests without your page. So the server checks everything again, and limits how much it reads **while** it reads:

```js
async function readBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY) return null;
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}
```

It also only serves files from a fixed list, instead of turning an address into a file path, and an unexpected error becomes a 500 without details. The page itself has a strict `Content-Security-Policy`, so a script that somehow got into it wouldn't run.

## Try it

The server can misbehave on request:

```bash
MODE=down node server.js            # Windows PowerShell: $env:MODE="down"; node server.js
```

Open `http://localhost:3000`, type something and press Send:

```text
Sending…
We can't reach the server. Nothing is lost: try again in a moment.
```

Stop it, and start it with `MODE=lost-reply`. This one saves the report and then cuts the connection before answering. Reload the page: "We kept what you typed last time." Press Send, watch it fail, and press Send again:

```text
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
report 12ae577e-a62c-47d1-8a37-fab7bf031d4e saved, 1 in all
```

Six arrivals, one report. Start it once more without `MODE`, press Send, and the page says "Thank you."

## Tests that look for trouble

You could write a test for "the reply is lost", one for "down, then good", and one for "down, reply lost, good". How many do you need? [fast-check](https://fast-check.dev/) turns it round: you state the **rule**, and it invents the bad days.

The rule: *whatever the network does, once the page says "sent", the server has the report exactly once.*

```js
/** A pretend server and network. `days` says what happens to each request, one after the other. */
function network(days) {
  const stored = [];                                        // the id of every report the server has written down
  let requests = 0;
  const fetch = async (url, options) => {
    const day = days[requests++] ?? "good";
    if (day === "no connection") throw new TypeError("fetch failed");
    if (day === "down") return new Response("", { status: 503 });
    const id = url.split("/").at(-1);
    if (options.method !== "PUT" || !stored.includes(id)) stored.push(id);
    if (day === "reply lost") throw new TypeError("connection reset");
    if (day === "nonsense") return new Response("<html>", { status: 422 });
    return new Response("{}");
  };
  return { stored, tools: { fetch, wait: async () => {} } };
}
```

```js
test("whatever the network does, the report arrives once", async () => {
  const day = fc.constantFrom("good", "no connection", "down", "reply lost");
  await fc.assert(fc.asyncProperty(fc.array(day, { maxLength: 12 }), async (days) => {
    const { stored, tools } = network(days);
    let result;
    do result = await send(report, tools);                  // the user keeps pressing Send
    while (result.state === "unreachable");
    assert.equal(result.state, "sent");
    assert.deepEqual(stored, ["a1"]);
  }));
});
```

Does it notice a mistake? Here's one that's easy to make: a new id for each attempt, instead of one per report.

```text
Property failed after 1 tests
{ seed: -1494882357, path: "0:3", endOnFailure: true }
Counterexample: [["reply lost"]]
Shrunk 1 time(s)
```

It found a failing case at the first try, and then **shrank** it to the smallest one that still fails: a single lost reply. That's the whole story of this module in one line, and nobody had to think of it.

`parseDraft` gets two rules as well: what's saved comes back the same, and *anything at all* gives a draft or `null`:

```js
test("what is saved is what is loaded", () => {
  fc.assert(fc.property(drafts, (draft) => {
    assert.deepEqual(parseDraft(formatDraft(draft)), draft);
  }));
});

test("anything at all gives a draft or null", () => {
  const almost = fc.record({
    version: fc.constantFrom(0, 1, 2, 3, "2", null),
    id: fc.anything(), title: fc.anything(), details: fc.anything(), text: fc.anything(),
  }, { requiredKeys: [] }).map((x) => JSON.stringify(x));
  fc.assert(fc.property(fc.oneof(fc.string(), fc.json(), almost, fc.constantFrom(null, undefined)), (text) => {
    const draft = parseDraft(text);
    if (draft === null) return;
    assert.deepEqual(Object.keys(draft), ["id", "title", "details"]);
    assert.ok(Object.values(draft).every((v) => typeof v === "string"));
  }), { numRuns: 5000 });
```

> [!PITFALL]
> Don't change the random value inside the test. The first version of `network` used `days.shift()`, which emptied the array while the test ran, and then fast-check reported `Counterexample: [[]]`. The failure was real, but the case it showed was the leftovers. Count with an index, or copy the array first.

## Practice

**1.** The user presses Send, gets "unreachable", corrects a typing mistake and sends again. The first version had arrived after all. What does the server have now?

:::answer
One report, with the corrected text. The id is the same, so the second `PUT` replaces the first. That's another advantage over `POST`. If the server started working on a report as soon as it arrived, it would have to decide what a later change means.
:::

**2.** Someone has the form open in two tabs. What goes wrong, and what could you do?

:::answer
Both tabs save under the same key, so the last one to save wins. After a reload, both may even have the same id, and then sending the second replaces the first on the server. Losing text is what we promised not to do. One way out: keep drafts under a key per id (`report-draft:<id>`) and list the unfinished ones when the page opens. The `storage` event ([J17](/tracks/javascript/j17-storage)) tells a tab when another one has saved something.
:::

**3.** Add a button "Discard draft". Which three things have to be reset, and what should happen first?

:::solution
```js
discard.addEventListener("click", () => {
  if (!confirm("Throw away what you typed?")) return;       // it can't be undone
  clearTimeout(timer);                                      // or a waiting save brings it back
  form.reset();
  store.clear();
  id = crypto.randomUUID();                                 // the next report is a different one
  saved.textContent = "";
});
```

The fields, the saved draft and the id. The forgotten one is usually the timer: a save that was already waiting would write the draft again 300 milliseconds later.
:::

## Project: keep

> [!PROJECT]
> Build the form, the server and the tests.
> 1. Text survives a reload, a crash of the tab and a server that's down.
> 2. A lost reply never creates a second report, not even after a reload.
> 3. A damaged or old draft never breaks the page.
> 4. With storage blocked, the form still works and says that it can't save.
> 5. The server refuses bad and oversized reports whatever the page does.
> 6. Errors in the browser reach the server's log, five per visit at most.

:::hint
Start with `draft.js` and `send.js` and their tests. Neither touches the page, so you can finish both before there's any HTML. `app.js` then only connects them.
:::

:::solution The page
`public/index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'">
  <title>Report a problem</title>
  <link rel="stylesheet" href="style.css">
  <script type="module" src="app.js"></script>
</head>
<body>
  <main>
    <h1>Report a problem</h1>
    <noscript><p>This form needs JavaScript. You can also mail help@example.com.</p></noscript>
    <form id="report">
      <label for="title">What's wrong?</label>
      <input id="title" name="title" required maxlength="100">
      <label for="details">Details</label>
      <textarea id="details" name="details" rows="8" maxlength="5000"></textarea>
      <p id="saved" class="quiet"></p>
      <button>Send</button>
      <p id="status" role="status"></p>
    </form>
  </main>
</body>
</html>
```

`public/style.css`:

```css
body { font: 1.1rem/1.5 system-ui, sans-serif; margin: 0; padding: 1rem; }
main { max-width: 36rem; margin: auto; }
label { display: block; margin-top: 1rem; font-weight: 600; }
input, textarea { box-sizing: border-box; width: 100%; font: inherit; padding: .5rem; }
button { font: inherit; padding: .5rem 1.5rem; }
.quiet { color: #555; font-size: .9rem; min-height: 1.5em; }
```

`public/app.js`:

```js
// app.js - connects the page to the parts that do the work
import { createDraftStore } from "./draft.js";
import { watchForErrors } from "./errors.js";
import { send } from "./send.js";

watchForErrors(window, (text) => navigator.sendBeacon("/client-errors", text));

const form = document.querySelector("#report");
const { title, details } = form.elements;
const saved = document.querySelector("#saved");
const status = document.querySelector("#status");
const button = form.querySelector("button");
const store = createDraftStore(() => window.localStorage);

let id = crypto.randomUUID();
const current = () => ({ id, title: title.value, details: details.value });

const draft = store.load();
if (draft) {
  id = draft.id;                                            // the same report as before, so the same id
  title.value = draft.title;
  details.value = draft.details;
  saved.textContent = "We kept what you typed last time.";
}

let timer;
form.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(saveNow, 300);
});
addEventListener("pagehide", saveNow);                      // the last chance before the page goes away

function saveNow() {
  clearTimeout(timer);
  if (title.value === "" && details.value === "") {
    store.clear();
    saved.textContent = "";
    return;
  }
  saved.textContent = store.save(current()) ? "Draft saved on this device." : "This browser can't save drafts. Send before you leave.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (button.disabled) return;
  button.disabled = title.readOnly = details.readOnly = true;   // nothing can be typed that would then be thrown away
  status.textContent = "Sending…";
  try {
    saveNow();
    const result = await send(current(), {
      fetch: (...args) => window.fetch(...args),
      wait: (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
    });
    if (result.state === "sent") {
      form.reset();
      store.clear();
      id = crypto.randomUUID();
      saved.textContent = "";
      status.textContent = "Thank you. We have your report.";
    } else if (result.state === "refused") {
      status.textContent = "Please check: " + result.problems.join(" ");
    } else {
      status.textContent = "We can't reach the server. Nothing is lost: try again in a moment.";
    }
  } catch (error) {
    status.textContent = "Something went wrong on our side. Your text is still here.";
    throw error;                                            // so that errors.js hears about it
  } finally {
    button.disabled = title.readOnly = details.readOnly = false;
  }
});
```
:::

:::solution draft.js, send.js and errors.js
```js
// draft.js - what has been typed but not sent yet
export const LIMITS = { title: 100, details: 5000 };

const isText = (value, max) => typeof value === "string" && value.length <= max;

/** Reads a saved draft. Returns null for anything that isn't one, and never throws. */
export function parseDraft(text) {
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    return null;
  }
  if (data?.version === 1) data = { ...data, version: 2, details: data.text, title: "" };   // saved by the first release
  if (data?.version !== 2) return null;
  const { id, title, details } = data;                      // only these, whatever else is in there
  if (!isText(id, 64) || id === "" || !isText(title, LIMITS.title) || !isText(details, LIMITS.details)) return null;
  return { id, title, details };
}

export const formatDraft = ({ id, title, details }) => JSON.stringify({ version: 2, id, title, details });

/** Keeps one draft in the browser. `getStorage` is a function, because just touching localStorage can throw. */
export function createDraftStore(getStorage, key = "report-draft") {
  const attempt = (action) => {
    try {
      return { ok: true, value: action(getStorage()) };
    } catch {
      return { ok: false, value: null };                    // blocked by the browser, or full
    }
  };
  return {
    load: () => parseDraft(attempt((s) => s.getItem(key)).value),
    save: (draft) => attempt((s) => s.setItem(key, formatDraft(draft))).ok,
    clear: () => attempt((s) => s.removeItem(key)).ok,
  };
}
```

```js
// send.js - get one report to the server, exactly once
const PAUSES = [500, 1500];                                 // so three attempts

/**
 * Sends a report. The result is one of
 *   { state: "sent" }                    the server has it
 *   { state: "refused", problems }       the server has read it and says no: the user must change something
 *   { state: "unreachable" }             we don't know: keep the draft and let the user try again
 */
export async function send(report, { fetch, wait }) {
  for (let attempt = 0; ; attempt++) {
    const result = await sendOnce(report, fetch);
    if (result.state !== "unreachable" || attempt === PAUSES.length) return result;
    await wait(PAUSES[attempt]);
  }
}

async function sendOnce(report, fetch) {
  try {
    const response = await fetch("/reports/" + encodeURIComponent(report.id), {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: report.title, details: report.details }),
      signal: AbortSignal.timeout(5000),
    });
    if (response.ok) return { state: "sent" };
    if (response.status === 422) {
      const { problems } = await response.json();
      if (Array.isArray(problems)) return { state: "refused", problems: problems.map(String) };
    }
    if (response.status >= 400 && response.status < 500 && ![408, 429].includes(response.status)) {
      return { state: "refused", problems: [`The server refused it (${response.status}).`] };
    }
  } catch {
    // no connection, too slow, or a reply that makes no sense
  }
  return { state: "unreachable" };
}
```

```js
// errors.js - tell us about bugs that happen in other people's browsers
const MAX_PER_VISIT = 5;

export function watchForErrors(target, report) {
  let sent = 0;
  const seen = new Set();
  const note = (error) => {
    const text = String(error?.stack ?? error).slice(0, 2000);
    if (sent >= MAX_PER_VISIT || seen.has(text)) return;
    seen.add(text);
    sent++;
    report(text);
  };
  target.addEventListener("error", (event) => note(event.error ?? event.message));
  target.addEventListener("unhandledrejection", (event) => note(event.reason));
}
```
:::

:::solution server.js
```js
// server.js - serves the page and takes reports. MODE makes it misbehave: down, lost-reply or slow
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";

const TYPES = { "/index.html": "text/html", "/style.css": "text/css", "/app.js": "text/javascript", "/draft.js": "text/javascript", "/send.js": "text/javascript", "/errors.js": "text/javascript" };
const MAX_BODY = 20_000;

/** The problems with a report, for a person to read. */
export function check(report) {
  const problems = [];
  if (typeof report?.title !== "string" || report.title.trim() === "" || report.title.length > 100) problems.push("The title needs 1 to 100 characters.");
  if (typeof report?.details !== "string" || report.details.length > 5000) problems.push("The details can have 5,000 characters.");
  return problems;
}

async function readBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY) return null;
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

export function createApp(reports = new Map(), mode = { name: "good" }) {
  return createServer(async (request, response) => {
    const reply = (status, body = {}) => {
      response.writeHead(status, { "Content-Type": "application/json" });
      response.end(JSON.stringify(body));
    };
    try {
      const path = request.url === "/" ? "/index.html" : request.url;
      if (request.method === "GET" && Object.hasOwn(TYPES, path)) {
        const file = await readFile(new URL("./public" + path, import.meta.url));
        response.writeHead(200, { "Content-Type": TYPES[path] + "; charset=utf-8", "X-Content-Type-Options": "nosniff" });
        return response.end(file);
      }
      if (request.method === "POST" && path === "/client-errors") {
        console.error("browser error:", JSON.stringify((await readBody(request))?.slice(0, 2000)));
        return reply(204);
      }
      const id = /^\/reports\/([0-9a-f-]{36})$/.exec(path)?.[1];
      if (request.method !== "PUT" || !id) return reply(404);
      if (mode.name === "down") return reply(503);

      const body = await readBody(request);
      if (body === null) return reply(413);
      let report;
      try { report = JSON.parse(body); } catch { return reply(400); }
      const problems = check(report);
      if (problems.length > 0) return reply(422, { problems });

      reports.set(id, { title: report.title, details: report.details });   // the same id again: the same report
      console.log(`report ${id} saved, ${reports.size} in all`);
      if (mode.name === "lost-reply") return request.socket.destroy();
      return reply(200);
    } catch (error) {
      console.error(error);                                 // the details are for us, not for the visitor
      if (!response.headersSent) reply(500);
      else response.destroy();
    }
  });
}

if (import.meta.main) {
  createApp(new Map(), { name: process.env.MODE ?? "good" }).listen(3000, "127.0.0.1", () => console.log("http://localhost:3000"));
}
```

`reports` lives in memory here, so it's empty after a restart. A real server writes to a database, with the id as the primary key.
:::

:::solution The tests
`test/draft.test.js`:

```js
import assert from "node:assert/strict";
import { test } from "node:test";
import fc from "fast-check";
import { LIMITS, createDraftStore, formatDraft, parseDraft } from "../public/draft.js";

const drafts = fc.record({
  id: fc.uuid(),
  title: fc.string({ unit: "binary", maxLength: LIMITS.title }).filter((s) => s.length <= LIMITS.title),
  details: fc.string({ maxLength: 200 }),
}, { noNullPrototype: true });

test("what is saved is what is loaded", () => {
  fc.assert(fc.property(drafts, (draft) => {
    assert.deepEqual(parseDraft(formatDraft(draft)), draft);
  }));
});

test("anything at all gives a draft or null", () => {
  const almost = fc.record({
    version: fc.constantFrom(0, 1, 2, 3, "2", null),
    id: fc.anything(), title: fc.anything(), details: fc.anything(), text: fc.anything(),
  }, { requiredKeys: [] }).map((x) => JSON.stringify(x));
  fc.assert(fc.property(fc.oneof(fc.string(), fc.json(), almost, fc.constantFrom(null, undefined)), (text) => {
    const draft = parseDraft(text);
    if (draft === null) return;
    assert.deepEqual(Object.keys(draft), ["id", "title", "details"]);
    assert.ok(Object.values(draft).every((v) => typeof v === "string"));
  }), { numRuns: 5000 });
});

test("a draft from the first release still opens", () => {
  assert.deepEqual(parseDraft('{"version":1,"id":"a1","text":"The lift is stuck"}'), { id: "a1", title: "", details: "The lift is stuck" });
});

test("a full or blocked storage is reported, not thrown", () => {
  const full = createDraftStore(() => ({ setItem() { throw new DOMException("full", "QuotaExceededError"); }, getItem: () => null }));
  const blocked = createDraftStore(() => { throw new DOMException("no", "SecurityError"); });
  const draft = { id: "a1", title: "x", details: "" };
  for (const store of [full, blocked]) {
    assert.equal(store.save(draft), false);
    assert.equal(store.load(), null);
  }
});
```

`test/send.test.js`:

```js
import assert from "node:assert/strict";
import { test } from "node:test";
import fc from "fast-check";
import { send } from "../public/send.js";

const report = { id: "a1", title: "Lift", details: "" };

/** A pretend server and network. `days` says what happens to each request, one after the other. */
function network(days) {
  const stored = [];                                        // the id of every report the server has written down
  let requests = 0;
  const fetch = async (url, options) => {
    const day = days[requests++] ?? "good";
    if (day === "no connection") throw new TypeError("fetch failed");
    if (day === "down") return new Response("", { status: 503 });
    const id = url.split("/").at(-1);
    if (options.method !== "PUT" || !stored.includes(id)) stored.push(id);
    if (day === "reply lost") throw new TypeError("connection reset");
    if (day === "nonsense") return new Response("<html>", { status: 422 });
    return new Response("{}");
  };
  return { stored, tools: { fetch, wait: async () => {} } };
}

test("whatever the network does, the report arrives once", async () => {
  const day = fc.constantFrom("good", "no connection", "down", "reply lost");
  await fc.assert(fc.asyncProperty(fc.array(day, { maxLength: 12 }), async (days) => {
    const { stored, tools } = network(days);
    let result;
    do result = await send(report, tools);                  // the user keeps pressing Send
    while (result.state === "unreachable");
    assert.equal(result.state, "sent");
    assert.deepEqual(stored, ["a1"]);
  }));
});

test("it stops after three attempts and says it doesn't know", async () => {
  const { stored, tools } = network(Array(3).fill("reply lost"));
  assert.deepEqual(await send(report, tools), { state: "unreachable" });
  assert.equal(stored.length, 1);
});

test("a refusal is passed on and not repeated", async () => {
  let calls = 0;
  const fetch = async () => { calls++; return Response.json({ problems: ["Too long."] }, { status: 422 }); };
  assert.deepEqual(await send(report, { fetch }), { state: "refused", problems: ["Too long."] });
  assert.equal(calls, 1);
});
```

`test/server.test.js`:

```js
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { watchForErrors } from "../public/errors.js";
import { createApp } from "../server.js";

const reports = new Map();
const app = createApp(reports);
const id = "0b9f0c3e-5a53-4c5e-9d3c-7f3a0f3b2a11";
let base;
before(async () => {
  await new Promise((resolve) => app.listen(0, "127.0.0.1", resolve));
  base = `http://127.0.0.1:${app.address().port}`;
});
after(() => app.close());

const put = (path, body) => fetch(base + path, { method: "PUT", body });

test("the same report twice is one report", async () => {
  const body = JSON.stringify({ title: "Lift", details: "" });
  assert.equal((await put(`/reports/${id}`, body)).status, 200);
  assert.equal((await put(`/reports/${id}`, body)).status, 200);
  assert.equal(reports.size, 1);
});

test("the server checks for itself", async () => {
  for (const [body, status] of [["{", 400], ["null", 422], ['{"title":"","details":""}', 422], ['{"title":["x"],"details":""}', 422], ["x".repeat(20_001), 413]]) {
    assert.equal((await put(`/reports/${id}`, body)).status, status, body.slice(0, 30));
  }
  assert.equal((await put("/reports/../secret", "{}")).status, 404);
  assert.equal((await fetch(base + "/server.js")).status, 404);
});

test("a storm of errors becomes five reports", () => {
  const page = new EventTarget();
  const sent = [];
  watchForErrors(page, (text) => sent.push(text));
  for (let i = 0; i < 100; i++) {
    page.dispatchEvent(Object.assign(new Event("error"), { message: `bug ${i % 10}` }));
  }
  assert.deepEqual(sent, ["bug 0", "bug 1", "bug 2", "bug 3", "bug 4"]);
});
```

```text
$ npm test
ℹ tests 10
ℹ pass 10
ℹ fail 0
```
:::

> [!CHALLENGE]
> Give your [weather explorer from J24](/tracks/javascript/j24-fetch-and-apis) the same treatment. What does it show without a connection? Save the last good answer with its time, and show it with "from 14:05" when a new one can't be had. Then write one fast-check test for the function that reads the saved answer.

## Quick reference

| Need | Use |
|---|---|
| Safe to send twice | `PUT` with an id made by the page (`crypto.randomUUID()`, on HTTPS or localhost) |
| Not wait for ever | `signal: AbortSignal.timeout(5000)` |
| Read saved data | a function that returns a valid value or `null` |
| Survive blocked storage | call `localStorage` inside `try`, and return whether it worked |
| Save before the page goes | the `pagehide` event |
| Send while closing | `navigator.sendBeacon(url, text)` |
| Errors nobody caught | `"error"` and `"unhandledrejection"` on `window` |
| Test a rule | `fc.assert(fc.property(values, check))`, `fc.asyncProperty` for async |

## Self-check

**Q1.** Why isn't "the request failed" the same as "the server doesn't have it"?

:::answer
The connection can break after the server has saved the report and before its answer arrives. The page only knows that no answer came.
:::

**Q2.** Why is the id made in the browser, and not by the server?

:::answer
If the server made it, the page would only learn it from the answer, and the lost answer is exactly the problem. The page needs the id before the first attempt, so that every later attempt can say "this is the same one".
:::

**Q3.** Why does `parseDraft` return `null` instead of throwing?

:::answer
A bad draft isn't something the visitor or the page can act on. There's one sensible reaction, starting with an empty form, and `null` says that. Throwing would only add a way to forget the `catch`, and then the page would break on every visit.
:::

**Q4.** All ten tests pass. What do they not cover?

:::answer
`app.js`, the part that connects everything to the page: whether the button comes back, whether a draft really appears after a reload. For that you need a browser test ([J29](/tracks/javascript/j29-testing)), or at least the "Try it" section by hand, in every mode.
:::

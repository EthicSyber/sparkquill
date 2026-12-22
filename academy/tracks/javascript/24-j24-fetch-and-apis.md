---
title: "J24: fetch and web APIs"
group: "Part 4: Deeper JavaScript"
summary: HTTP from the browser: fetch, JSON, status codes, headers, errors, CORS, and loading/error states in the UI.
decks: [web-dev, http-status-codes]
---
## What you'll learn

- What a request and a response are made of
- Reading JSON from a server with `fetch`, and why `response.ok` matters
- Creating, changing and deleting things with POST, PUT and DELETE
- Timeouts, cancelling, and ignoring replies that arrive too late
- CORS: what that error means, and who can fix it
- Showing loading, empty and error states

Everything so far has lived inside one page. This module connects your page to a **server**: a program that answers requests over the network. A server that sends data instead of pages is called a **web API**.

## Requests and responses

The browser and the server talk in **HTTP**. Each exchange is one request and one response:

| Request | Example |
|---|---|
| **Method**: what to do | `GET` read, `POST` create, `PUT` replace, `DELETE` remove |
| **URL**: what to do it to | `https://api.example.com/plants/2?units=cm` |
| **Headers**: details | `Content-Type: application/json` |
| **Body**: the data, if any | `{"name":"Thyme","price":275}` |

| Response | Example |
|---|---|
| **Status**: how it went | `200 OK`, `404 Not Found` |
| **Headers** | `Content-Type: application/json` |
| **Body** | the data, or details of the problem |

Status codes come in groups: **2xx** worked, **3xx** look somewhere else, **4xx** the request was wrong, **5xx** the server failed. [The status code deck](/decks/http-status-codes) drills the common ones.

## `fetch`

`fetch(url)` sends a request and returns a promise (J23) of the response:

```js
const response = await fetch("http://127.0.0.1:3001/plants");
if (!response.ok) throw new Error(`The server answered ${response.status}`);
const plants = await response.json();
```

There are two waits: `await fetch(...)` for the status and headers, and `await response.json()` for the body, which may still be on its way.

The middle line is the one people forget. The examples on this page can't use the network, because the Academy runs them in a sandbox, but you can make a `Response` yourself to see how one behaves:

```js run
const found = new Response('{"name":"Basil","price":250}', { status: 200 });
const missing = new Response('{"title":"No plant 99"}', { status: 404 });

async function look() {
  console.log(found.status, found.ok);             // ok is true for 200 to 299
  console.log(missing.status, missing.ok);
  console.log((await found.json()).name);
  console.log((await missing.json()).name);        // the wrong shape, and no error at all
  try {
    await found.json();                            // a body can be read only once
  } catch (error) {
    console.log(error.name);
  }
}
look();
```

```text
200 true
404 false
Basil
undefined
TypeError
```

> [!PITFALL]
> `fetch` rejects only when there's **no response**: you're offline, the address is wrong, or CORS blocked it. A `404` or a `500` is a response, so `fetch` succeeds and your code carries on with an error message where the data should be. Always check `response.ok`.

## A server to practise on

Save this as `plants.mjs` in `~/CodingLab/javascript/j24/`. It's a small API that keeps its plants in memory, so restarting it resets them. You don't need to follow every line; it uses only Node's own `http` module:

:::details plants.mjs
```js
// A small API to practise on. Run it with: node plants.mjs
import { createServer } from "node:http";

let plants = [
  { id: 1, name: "Basil", price: 250 },
  { id: 2, name: "Mint", price: 300 },
];
let nextId = 3;

const PAGE_ORIGIN = "http://127.0.0.1:5500";          // where Live Server serves your page

function send(response, status, body) {
  const headers = { "Access-Control-Allow-Origin": PAGE_ORIGIN };
  if (body === undefined) return response.writeHead(status, headers).end();
  response.writeHead(status, { ...headers, "Content-Type": "application/json" }).end(JSON.stringify(body));
}

async function readJson(request) {
  let text = "";
  for await (const chunk of request) {
    text += chunk;
    if (text.length > 10_000) return null;            // far more than a plant needs
  }
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

const problemsWith = plant => {
  const errors = {};
  if (typeof plant?.name !== "string" || plant.name.trim() === "") errors.name = "Give the plant a name.";
  if (!Number.isInteger(plant?.price) || plant.price < 0) errors.price = "The price must be in whole pence.";
  return errors;
};

createServer(async (request, response) => {
  const url = new URL(request.url, "http://localhost");
  console.log(request.method, url.pathname + url.search);

  if (request.method === "OPTIONS") {                 // the browser asking permission first
    return response.writeHead(204, {
      "Access-Control-Allow-Origin": PAGE_ORIGIN,
      "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE",
      "Access-Control-Allow-Headers": "Content-Type",
    }).end();
  }
  if (url.pathname === "/broken") return send(response, 500, { title: "Something broke" });
  if (url.pathname === "/slow") return setTimeout(() => send(response, 200, { ok: true }), 5000);

  const match = /^\/plants(?:\/(\d+))?$/.exec(url.pathname);
  if (!match) return send(response, 404, { title: "No such address" });
  const id = match[1] === undefined ? null : Number(match[1]);

  if (id === null && request.method === "GET") {
    const search = (url.searchParams.get("search") ?? "").toLowerCase();
    return send(response, 200, plants.filter(p => p.name.toLowerCase().includes(search)));
  }

  let input;
  if (request.method === "POST" || request.method === "PUT") {
    input = await readJson(request);
    const errors = problemsWith(input);
    if (Object.keys(errors).length > 0) return send(response, 400, { title: "Check the plant", errors });
  }

  if (id === null && request.method === "POST") {
    const plant = { id: nextId++, name: input.name.trim(), price: input.price };
    plants.push(plant);
    return send(response, 201, plant);
  }

  const plant = plants.find(p => p.id === id);
  if (id !== null && !plant) return send(response, 404, { title: `No plant ${id}` });
  if (id !== null && request.method === "GET") return send(response, 200, plant);
  if (id !== null && request.method === "PUT") {
    Object.assign(plant, { name: input.name.trim(), price: input.price });
    return send(response, 200, plant);
  }
  if (id !== null && request.method === "DELETE") {
    plants = plants.filter(p => p.id !== id);
    return send(response, 204);
  }
  send(response, 405, { title: "Method not allowed" });
}).listen(3001, "127.0.0.1", () => console.log("Plants API on http://127.0.0.1:3001"));
```
:::

```bash
node plants.mjs
```

Open <http://127.0.0.1:3001/plants> in the browser to see its JSON. Then make a page beside it and open it with **Live Server**. The page's address must start with `http://127.0.0.1:5500`, because that's the only page the server allows. If yours differs, change `PAGE_ORIGIN` and restart the server.

In that page's console, try a plant that exists, one that doesn't, and an address where nothing is running:

```js
const API = "http://127.0.0.1:3001";
let response = await fetch(`${API}/plants`);
console.log(response.status, response.ok, await response.json());

response = await fetch(`${API}/plants/99`);
console.log(response.status, response.ok, await response.json());

await fetch("http://127.0.0.1:3999/");
```

```text
200 true [{"id":1,"name":"Basil","price":250},{"id":2,"name":"Mint","price":300}]
404 false {"title":"No plant 99"}
Uncaught TypeError: Failed to fetch
```

Watch the **Network** panel in DevTools while you do it. Click a request to see its method, status, headers and body. When something goes wrong with an API, look there first.

## Building URLs

Text from a person can contain spaces, `&` or `?`, which mean something in a URL. Let the browser escape it:

```js run
const search = "salt & pepper";
console.log(`/plants?search=${search}`);                       // broken: & starts a new parameter
console.log(`/plants?${new URLSearchParams({ search, page: 2 })}`);
console.log(`/plants/${encodeURIComponent("50/50 mix")}`);     // for one part of the path
```

```text
/plants?search=salt & pepper
/plants?search=salt+%26+pepper&page=2
/plants/50%2F50%20mix
```

## Sending data

To send JSON, set the method, say what the body is, and turn it into text:

```js
const response = await fetch(`${API}/plants`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ name: "Thyme", price: 275 }),
});
```

Leave out `JSON.stringify` and the server gets the text `[object Object]`. Leave out the header and many servers refuse the request with `415 Unsupported Media Type`.

Those lines are the same for every call, so put them in one function, and turn every bad status into an error in one place:

```js
class ApiError extends Error {
  constructor(status, body) {
    super(body?.title ?? `The server answered ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.errors = body?.errors ?? {};
  }
}

async function api(path, { method = "GET", body, signal } = {}) {
  const response = await fetch(`${API}${path}`, {
    method,
    signal,
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return null;                 // no body to read
  const data = await response.json().catch(() => null);     // an error page may not be JSON
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}
```

Now each call is one line, and a failure can't be missed:

```js
const added = await api("/plants", { method: "POST", body: { name: "Thyme", price: 275 } });
await api(`/plants/${added.id}`, { method: "PUT", body: { name: "Lemon thyme", price: 325 } });
await api("/plants");
await api(`/plants/${added.id}`, { method: "DELETE" });
await api("/plants", { method: "POST", body: { name: "", price: 2.5 } });     // throws
```

| Call | Result |
|---|---|
| POST | `{"id":3,"name":"Thyme","price":275}`: the server chose the id |
| PUT | `{"id":3,"name":"Lemon thyme","price":325}` |
| GET | Basil, Mint and Lemon thyme |
| DELETE | `null`: the server answered `204 No Content`, so there's no body to read |
| POST, bad data | `ApiError 400 Check the plant`, with `errors` holding a message for `name` and one for `price` |

`error.errors` is ready to show beside J16's form fields. The server checks everything again even if your form already did, because anyone can send a request without your form.

## Timeouts and late replies

`fetch` has no short time limit of its own. Give it a signal (J23):

```js
await fetch(`${API}/slow`, { signal: AbortSignal.timeout(500) });     // rejects with TimeoutError
```

A second timing problem is easy to miss. Someone searches for "ba", then "basil". If the first reply is slower, it arrives **last**, and overwrites the right results with old ones. Cancel the old request when a new one starts:

```js run
// A pretend server: short searches are slow.
const pretendFetch = (text, signal) => new Promise((resolve, reject) => {
  const timer = setTimeout(() => resolve(`results for ${text}`), text.length < 3 ? 80 : 20);
  signal?.addEventListener("abort", () => { clearTimeout(timer); reject(signal.reason); });
});

let shown = "";
async function careless(text) {
  shown = await pretendFetch(text);
}

let controller;
async function careful(text) {
  controller?.abort();                             // the last search doesn't matter any more
  controller = new AbortController();
  try {
    shown = await pretendFetch(text, controller.signal);
  } catch (error) {
    if (error.name !== "AbortError") throw error;
  }
}

async function demo() {
  await Promise.all([careless("ba"), careless("basil")]);
  console.log("careless:", shown);
  await Promise.all([careful("ba"), careful("basil")]);
  console.log("careful:", shown);
}
demo();
// wait 300
```

```text
careless: results for ba
careful: results for basil
```

## CORS

A page's **origin** is its scheme, host and port: `http://127.0.0.1:5500`. By default, a page may only read replies from its own origin. That protects you: without it, any site you visit could read your email using your signed-in browser.

A server can allow other origins by adding a header to its replies. That system is called **CORS** (cross-origin resource sharing). The plants server allows port 5500. Open the same page from port 5501 and the console shows:

```text
Access to fetch at 'http://127.0.0.1:3001/plants' from origin 'http://127.0.0.1:5501' has been blocked by
CORS policy: The 'Access-Control-Allow-Origin' header has a value 'http://127.0.0.1:5500' that is not equal
to the supplied origin. Have the server send the header with a valid value.
```

- Your code only gets `TypeError: Failed to fetch`. The reason is in the console, and only there.
- The **server** decides, so the fix is on the server. Nothing in your JavaScript can switch it off.
- The server's log showed `GET /plants` even for the blocked page. CORS stops the page **reading** the reply; it doesn't stop the request arriving. It isn't a security check for your server.
- Before a `PUT`, a `DELETE`, or a `POST` of JSON, the browser asks permission first with an `OPTIONS` request, called a **preflight**. You'll see both in the Network panel.

> [!PITFALL]
> `mode: "no-cors"` makes the error go away, and the data with it: you get a reply you aren't allowed to read. And don't send your traffic through a stranger's "CORS proxy", which can read and change all of it.

## Never put secrets in a page

Anyone can open the Network panel and read every URL, header and body your page sends. If an API needs a secret key, the page can't keep it. Call your own server instead, and let it add the key.

## Four states, not one

A page that loads data is always in one of these states, and each needs a design:

| State | Show |
|---|---|
| **loading** | say so, and keep the space it will fill, so the page doesn't jump |
| **error** | what went wrong in plain words, and a way to try again |
| **empty** | "No plants match", not a blank space that looks broken |
| **loaded** | the data |

Use one variable for the state, and draw the page from it, as in J18. Separate `isLoading` and `hasError` variables end up both true sooner or later. Put the message in an element with `role="status"`, so screen readers announce it.

## Practice

**1. What's missing?** This page shows "undefined" when a plant doesn't exist. Why?

```js
const plant = await (await fetch(`/plants/${id}`)).json();
heading.textContent = plant.name;
```

:::answer
It never checks `response.ok`. A `404` still has a JSON body, such as `{ "title": "No plant 99" }`, which has no `name`.
:::

**2. Which kind of failure?** For each, say whether `fetch` rejects: a) the Wi-Fi is off, b) the server answers `500`, c) the server answers `200` with HTML instead of JSON.

:::answer
a) Yes, with a `TypeError`. b) No: check `response.ok`. c) No, but `response.json()` rejects with a `SyntaxError`.
:::

**3. Retry politely.** Write `getWithRetry(send, tries)`, where `send()` returns a promise of a `Response`. Try again after a `503` or a network failure, but not after a `404`. Test it with made-up responses.

:::solution
```js run
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

async function getWithRetry(send, tries = 3) {
  for (let attempt = 1; ; attempt += 1) {
    const last = attempt === tries;
    try {
      const response = await send();
      if (response.ok || response.status < 500 || last) return response;   // a 4xx won't get better by asking again
    } catch (error) {
      if (last) throw error;
    }
    await pause(10 * 2 ** attempt);
  }
}

function sender(...replies) {                      // each call uses the next reply; null means no network
  let calls = 0;
  const send = async () => {
    const status = replies[calls++];
    if (status === null) throw new TypeError("Failed to fetch");
    return new Response("{}", { status });
  };
  return { send, calls: () => calls };
}

async function test() {
  for (const replies of [[503, null, 200], [404, 200], [503, 503, 503]]) {
    const { send, calls } = sender(...replies);
    const { status } = await getWithRetry(send);
    console.log(`ended with ${status} after ${calls()} tries`);
  }
}
test();
// wait 500
```

Only retry requests that are safe to repeat. `GET`, `PUT` and `DELETE` are meant to be: doing them twice leaves things as they were after once. A repeated `POST` may create two orders.
:::

## Project: Weather explorer

> [!PROJECT]
> In `~/CodingLab/javascript/j24/weather/`, build a page that finds a town and shows its forecast, using [Open-Meteo](https://open-meteo.com/). It's free for non-commercial use, needs no key, and allows requests from any page.
> 1. Search for a town by name, and list up to five matches to choose from.
> 2. Show the weather now, and a five-day table.
> 3. Handle loading, no matches, and errors, with a "Try again" button that repeats exactly what failed.
> 4. Time out after ten seconds. A new search replaces one still running.
> 5. Put everything about the API in `api.js`, everything about the page in `view.js`, and join them in `main.js`.

Look at the raw replies first, by opening these in the browser:

```text
https://geocoding-api.open-meteo.com/v1/search?name=Lisbon&count=5
https://api.open-meteo.com/v1/forecast?latitude=38.72&longitude=-9.13&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_min,temperature_2m_max&forecast_days=5&timezone=auto
```

:::hint
The first URL turns a name into coordinates; the second turns coordinates into a forecast. The first leaves out `results` completely when nothing matches. In the second, `daily` holds one array per measurement, so day 2 is `time[2]`, `weather_code[2]` and so on. Turn that into an array of days before it reaches the page.
:::

:::hint
Write one function, `load(message, work)`, that every request goes through. It cancels the previous request, shows the loading state, runs `work(signal)`, and shows either the state that `work` returns or an error. "Try again" is then just `load(message, work)` with the same arguments.
:::

:::solution Project solution
`api.js`:

```js
// Talking to Open-Meteo. Knows URLs and reply shapes; knows nothing about the page.
export class WeatherError extends Error {
  constructor(message, options) {
    super(message, options);
    this.name = "WeatherError";
  }
}

async function getJson(url, signal) {
  let response;
  try {
    response = await fetch(url, { signal: AbortSignal.any([signal, AbortSignal.timeout(10_000)]) });
  } catch (error) {
    if (signal.aborted) throw error;                  // we cancelled it ourselves: not a failure
    if (error.name === "TimeoutError") {
      throw new WeatherError("The weather service took too long to answer.", { cause: error });
    }
    throw new WeatherError("Couldn't reach the weather service. Are you online?", { cause: error });
  }
  if (!response.ok) throw new WeatherError(`The weather service answered with an error (${response.status}).`);
  try {
    return await response.json();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new WeatherError("The weather service sent something unreadable.", { cause: error });
  }
}

export async function findPlaces(name, signal) {
  const query = new URLSearchParams({ name, count: 5 });
  const data = await getJson(`https://geocoding-api.open-meteo.com/v1/search?${query}`, signal);
  // "results" is left out completely when nothing matches.
  return (data.results ?? []).map(place => ({
    label: [place.name, place.admin1, place.country].filter(Boolean).join(", "),
    latitude: place.latitude,
    longitude: place.longitude,
  }));
}

export async function getForecast({ latitude, longitude }, signal) {
  const query = new URLSearchParams({
    latitude,
    longitude,
    current: "temperature_2m,weather_code",
    daily: "weather_code,temperature_2m_min,temperature_2m_max",
    forecast_days: 5,
    timezone: "auto",
  });
  return toForecast(await getJson(`https://api.open-meteo.com/v1/forecast?${query}`, signal));
}

const SKY = [
  [0, "Clear sky"], [2, "Partly cloudy"], [3, "Overcast"], [48, "Fog"], [57, "Drizzle"], [67, "Rain"],
  [77, "Snow"], [82, "Rain showers"], [86, "Snow showers"], [99, "Thunderstorm"],
];
export const describeSky = code => SKY.find(([highest]) => code <= highest)?.[1] ?? "Unknown";

// The API sends one array per measurement. The page wants one object per day.
export function toForecast({ current, daily }) {
  return {
    now: { temperature: current.temperature_2m, sky: describeSky(current.weather_code) },
    days: daily.time.map((date, i) => ({
      date,
      sky: describeSky(daily.weather_code[i]),
      low: daily.temperature_2m_min[i],
      high: daily.temperature_2m_max[i],
    })),
  };
}
```

`view.js`:

```js
// Draws one state of the page: idle, loading, error, places, or forecast.
const status = document.querySelector("#status");
const output = document.querySelector("#output");

const dayName = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
const degrees = value => `${Math.round(value)} °C`;

function element(tag, text, properties = {}) {
  const el = document.createElement(tag);
  el.textContent = text;                              // names from the API are text, never HTML
  return Object.assign(el, properties);
}

function forecastTable(days) {
  const table = document.createElement("table");
  const head = table.createTHead().insertRow();
  head.append(...["Day", "Sky", "Low", "High"].map(text => element("th", text, { scope: "col" })));
  const body = table.createTBody();
  for (const day of days) {
    const row = body.insertRow();
    row.append(
      element("th", dayName.format(new Date(day.date)), { scope: "row" }),
      ...[day.sky, degrees(day.low), degrees(day.high)].map(text => element("td", text)),
    );
  }
  return table;
}

export function render(state, { onChoose, onRetry }) {
  const hadFocus = output.contains(document.activeElement);     // the button is about to go (J18)
  output.setAttribute("aria-busy", String(state.kind === "loading"));
  status.className = state.kind;

  switch (state.kind) {
    case "loading":
      status.textContent = state.message;
      output.replaceChildren();
      break;
    case "error":
      status.textContent = state.message;
      output.replaceChildren(element("button", "Try again", { type: "button", onclick: onRetry }));
      break;
    case "places": {
      const { places, name } = state;
      status.textContent = places.length === 0
        ? `No places called "${name}". Check the spelling.`
        : "Which one?";
      const list = document.createElement("ul");
      list.append(...places.map(place => {
        const item = document.createElement("li");
        item.append(element("button", place.label, { type: "button", onclick: () => onChoose(place) }));
        return item;
      }));
      output.replaceChildren(...(places.length > 0 ? [list] : []));
      break;
    }
    case "forecast": {
      const { place, forecast } = state;
      status.textContent = `${place.label}: ${degrees(forecast.now.temperature)}, ${forecast.now.sky.toLowerCase()}.`;
      output.replaceChildren(forecastTable(forecast.days));
      break;
    }
  }
  if (hadFocus) status.focus();
}
```

`main.js`:

```js
import { findPlaces, getForecast, WeatherError } from "./api.js";
import { render } from "./view.js";

let controller = new AbortController();

// Every request goes through here, so every request has the same states.
async function load(message, work) {
  controller.abort();                                 // a new request replaces the one before
  controller = new AbortController();
  const { signal } = controller;
  const show = state => render(state, { onChoose: choose, onRetry: () => load(message, work) });

  show({ kind: "loading", message });
  try {
    const state = await work(signal);
    if (!signal.aborted) show(state);
  } catch (error) {
    if (signal.aborted) return;                       // replaced by a newer request: say nothing
    if (!(error instanceof WeatherError)) {
      show({ kind: "error", message: "Something went wrong." });
      throw error;                                    // a bug: let the console show it
    }
    show({ kind: "error", message: error.message });
  }
}

function choose(place) {
  return load(`Getting the forecast for ${place.label}...`, async signal => ({
    kind: "forecast", place, forecast: await getForecast(place, signal),
  }));
}

document.querySelector("#search").addEventListener("submit", event => {
  event.preventDefault();
  const name = new FormData(event.target).get("name").trim();
  if (name === "") return;
  load(`Looking for ${name}...`, async signal => ({
    kind: "places", name, places: await findPlaces(name, signal),
  }));
});
```

`index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Weather explorer</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 36rem; margin: 2rem auto; padding-inline: 1rem; color: #1e293b; }
    form { display: flex; gap: 0.5rem; align-items: end; flex-wrap: wrap; }
    label { display: grid; gap: 0.25rem; flex: 1; }
    input, button { font: inherit; padding: 0.45rem 0.8rem; border: 1px solid #0c4f75; border-radius: 0.25rem; }
    button { background: #0c4f75; color: white; }
    ul { list-style: none; padding: 0; display: grid; gap: 0.5rem; }
    li button { width: 100%; text-align: start; background: white; color: #0c4f75; }
    #output { min-height: 13rem; }
    .error { color: #a61b1b; }
    table { border-collapse: collapse; width: 100%; }
    th, td { text-align: start; padding: 0.4rem; border-block-end: 1px solid #cbd5e1; }
  </style>
  <script type="module" src="main.js"></script>
</head>
<body>
  <main>
    <h1>Weather explorer</h1>
    <form id="search">
      <label>Town or city <input name="name" required minlength="2" autocomplete="off"></label>
      <button>Search</button>
    </form>
    <p id="status" role="status" tabindex="-1"></p>
    <div id="output"></div>
    <p><small>Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a></small></p>
  </main>
</body>
</html>
```

- `api.js` turns every kind of failure into a `WeatherError` with a sentence for the person, and keeps the original in `cause` (J22).
- `toForecast` is the only place that knows the names Open-Meteo uses. If the API changes, you change one function.
- `load` treats "cancelled by us" separately, by checking `signal.aborted`. A replaced search says nothing.
- `onclick` is fine here, because each button is new and has one job. When a button with focus is replaced, focus moves to the status message, so keyboard users aren't sent back to the top.

Checked in Chrome with stand-in replies, in the shapes Open-Meteo documents, so that each case could be forced:

| Case | Result |
|---|---|
| Lisbon, then the first match | "Lisbon, Lisbon District, Portugal: 17 °C, partly cloudy." and five days |
| São Paulo | sent as `name=S%C3%A3o+Paulo` |
| A name with no matches | `No places called "Xyzzy". Check the spelling.` |
| No network, then Try again | "Couldn't reach the weather service. Are you online?", then the results |
| Status 400; a reply that isn't JSON | a clear message for each, and Try again |
| A second search while the first was waiting | only the second one's results |
| A place named `<img src=x onerror=alert(1)>` | shown as text; no image |

axe found no problems in any state, and nothing scrolled sideways at 320px wide.
:::

> [!CHALLENGE]
> Remember the last chosen place in `localStorage` (J17) and load its forecast when the page opens. Then keep each forecast in memory for ten minutes, so choosing the same place again is instant and doesn't bother the server.

## Quick reference

| You want | Write |
|---|---|
| Read JSON | `const r = await fetch(url); if (!r.ok) throw ...; const data = await r.json();` |
| Send JSON | `{ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) }` |
| Remove something | `await fetch(url, { method: "DELETE" })`; expect `204` and no body |
| Safe query text | `` `${url}?${new URLSearchParams({ search, page })}` `` |
| Safe path text | `encodeURIComponent(text)` |
| Time limit | `{ signal: AbortSignal.timeout(10_000) }` |
| Cancel | `{ signal: controller.signal }`, then `controller.abort()` |
| Time limit and cancel | `{ signal: AbortSignal.any([a, b]) }` |
| A response header | `response.headers.get("content-type")` |
| See what really happened | DevTools, **Network** |

## Self-check

**1.** When does `fetch` reject?

:::answer
When there's no response at all: no network, a wrong address, a block by CORS, or an aborted signal. A `404` or `500` is still a response.
:::

**2.** What are the two things you wait for when reading JSON?

:::answer
`await fetch(...)` for the status and headers, then `await response.json()` for the body.
:::

**3.** The console says "blocked by CORS policy". Where is the fix?

:::answer
On the server, which must allow your page's origin with `Access-Control-Allow-Origin`. If it isn't your server, call it from your own server instead.
:::

**4.** Why cancel the previous search when a new one starts?

:::answer
Replies can arrive in any order, so an old, slow reply could overwrite the newer results.
:::

**5.** Why can't a page keep an API key secret?

:::answer
Everything the page sends is visible in the Network panel, and its code can be read. Keep the key on your own server.
:::

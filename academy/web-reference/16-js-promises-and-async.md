---
title: Promises and async/await
group: JavaScript
summary: The event loop in one picture, promises, async/await, error handling, running work in parallel with Promise.all and friends, timeouts with AbortController, and common mistakes.
---
## The event loop in one picture

JavaScript runs your code on **one thread**. Slow things (timers, network, files) are handed to the browser, and their callbacks are queued to run later, when the current code has finished.

```js run
console.log('1: start');
setTimeout(() => console.log('4: timer (macrotask)'), 0);
Promise.resolve().then(() => console.log('3: promise (microtask)'));
console.log('2: end');
```

Promise callbacks (microtasks) run before timers (macrotasks), but only after the current code finishes.

## Promises

A **promise** is a placeholder for a value that arrives later. It's *pending*, then either *fulfilled* with a value or *rejected* with an error.

```js run
const wait = (ms, value) => new Promise((resolve) => setTimeout(() => resolve(value), ms));

wait(200, 'done')
  .then((v) => v.toUpperCase())
  .then((v) => console.log(v))
  .catch((err) => console.error('failed', err))
  .finally(() => console.log('tidy up'));
```

## async / await

`async` functions return a promise; `await` pauses **that function** (not the page) until a promise settles.

```js run
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function brew() {
  console.log('boiling…');
  await wait(300);
  console.log('steeping…');
  await wait(300);
  return 'tea ☕';
}

brew().then(console.log);
console.log('(the page stays responsive meanwhile)');
```

## Errors

A rejected promise becomes a thrown error at the `await`:

```js run
async function mightFail(ok) {
  await null;
  if (!ok) throw new Error('Server said no');
  return 'yes';
}

async function main() {
  try {
    console.log(await mightFail(true));
    console.log(await mightFail(false));
  } catch (err) {
    console.log('Caught:', err.message);
  }
}
main();
```

> [!PITFALL]
> An async call you don't `await` or `.catch` can fail silently ("unhandled rejection"). Every promise should end in an `await` inside `try`, or a `.catch`.

## Parallel vs sequential

```js run
const wait = (ms, v) => new Promise((r) => setTimeout(() => r(v), ms));

async function demo() {
  let t = performance.now();
  await wait(300, 'a'); await wait(300, 'b');                       // one after another
  console.log('sequential', Math.round(performance.now() - t), 'ms');

  t = performance.now();
  const [a, b] = await Promise.all([wait(300, 'a'), wait(300, 'b')]);   // both at once
  console.log('parallel', Math.round(performance.now() - t), 'ms', a, b);
}
demo();
```

| Combinator | Settles when | Use for |
|---|---|---|
| `Promise.all(ps)` | all fulfil, or the first rejects | independent work that must all succeed |
| `Promise.allSettled(ps)` | all settle; gives each result or error | "do all, report failures" |
| `Promise.race(ps)` | the first settles | timeouts (prefer `AbortSignal.timeout`) |
| `Promise.any(ps)` | the first fulfils | try several mirrors, take the fastest |

## Timeouts and cancelling

```js
const res = await fetch(url, { signal: AbortSignal.timeout(5000) });   // aborts after 5 s

const controller = new AbortController();
cancelButton.onclick = () => controller.abort();
await fetch(url, { signal: controller.signal });                       // throws AbortError when cancelled
```

## Classic mistakes

| Mistake | Fix |
|---|---|
| `items.forEach(async (i) => await save(i))` (doesn't wait) | `for (const i of items) await save(i);` or `await Promise.all(items.map(save))` |
| `await` in a loop for independent requests | start them all, then `Promise.all` |
| forgetting `await`: `const data = res.json();` | `const data = await res.json();` |
| `return await` missing inside `try` | `return await work();` so the `catch` sees errors |

> [!NOTE]
> The browser already runs an event loop, so any `async` function can `await` without you starting anything. `Promise.all` waits for several promises at once, and `fetch(url, { signal: AbortSignal.timeout(5000) })` gives up after five seconds.

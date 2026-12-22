---
title: "J23: Asynchronous JavaScript"
group: "Part 4: Deeper JavaScript"
summary: The event loop, callbacks, promises, async/await, Promise.all/allSettled/race, timers, and error handling in async code.
decks: [web-dev]
---
## What you'll learn

- How JavaScript does one thing at a time and still waits for many: the **event loop**
- Callbacks, and why promises replaced most of them
- Promises: their three states, `then`, `catch` and `finally`
- `async` and `await`, with ordinary `try`/`catch`
- Running things together with `Promise.all`, `allSettled`, `race` and `any`
- Stopping work that's no longer wanted, with `AbortController`

Some things take time: a reply from a server, a timer, a file. JavaScript doesn't stop and wait for them. It starts them, carries on, and comes back when they're ready. Code written that way is called **asynchronous**, and this module explains how it works before J24 uses it to talk to servers.

## One thing at a time

JavaScript runs your code on a single **thread**: only one piece of it runs at any moment. When a timer finishes or a button is clicked, its callback joins a queue, and waits until the code that's running now has finished. The part that takes the next job from the queue is the **event loop**:

```js run
console.log("1: start");
setTimeout(() => console.log("4: timer"), 0);
Promise.resolve().then(() => console.log("3: promise"));
console.log("2: end");
// wait 100
```

```text
1: start
2: end
3: promise
4: timer
```

There are two queues, and the order is always the same:

1. The code running now finishes completely.
2. Then every waiting **microtask** runs: promise callbacks, including any new ones they add.
3. Then the browser may redraw the page, and one **task** runs: a timer, a click, a message.
4. Back to step 2.

So a timer of `0` doesn't mean "now". It means "as soon as everything before it is done". The same goes for every timer: the delay is the *earliest* it can run.

```js run
const start = performance.now();
setTimeout(() => {
  const waited = performance.now() - start;
  console.log("asked for 10 ms, waited at least 200:", waited >= 200);
}, 10);

while (performance.now() - start < 200) { /* busy for 200 ms */ }
console.log("the loop has finished");
// wait 400
```

```text
the loop has finished
asked for 10 ms, waited at least 200: true
```

While that loop runs, *nothing* else can: no timers, no clicks, no redrawing. That's a **blocked** page. Waiting asynchronously is different, because the thread is free in the meantime.

## Callbacks

The oldest way to say "do this when it's ready" is to pass a function, as `setTimeout` and `addEventListener` do. It works well for one step. With several steps that depend on each other, each goes inside the last, and every step needs its own error handling:

```js
getUser(id, (error, user) => {
  if (error) return showError(error);
  getOrders(user, (error, orders) => {
    if (error) return showError(error);
    getDelivery(orders[0], (error, delivery) => {
      if (error) return showError(error);
      showDelivery(delivery);
    });
  });
});
```

Forget one `if (error)` and a failure disappears. Promises were made to fix this.

## Promises

A **promise** is an object that stands for a result you don't have yet. It's in one of three states:

| State | Means |
|---|---|
| **pending** | not finished yet |
| **fulfilled** | it worked, and has a value |
| **rejected** | it failed, and has a reason (an error) |

Once it's fulfilled or rejected, it's **settled** and never changes again. `then` says what to do with the value, `catch` what to do with an error, and `finally` runs either way:

```js run
function wait(ms, value) {
  return new Promise(resolve => setTimeout(() => resolve(value), ms));
}

const promise = wait(20, "kettle");
console.log(promise instanceof Promise);           // true: you get the promise at once

promise
  .then(what => `${what} boiled`)                  // its result goes to the next then
  .then(text => wait(20, `${text}, tea made`))     // return a promise, and the chain waits for it
  .then(text => {
    console.log(text);
    throw new Error("no milk");
  })
  .then(() => console.log("never printed"))        // skipped: something failed
  .catch(error => console.log("caught:", error.message))
  .finally(() => console.log("done"));
// wait 200
```

```text
true
kettle boiled, tea made
caught: no milk
done
```

- Each `then` returns a **new** promise, so they chain in a flat line instead of nesting.
- An error anywhere skips ahead to the next `catch`, so one `catch` at the end covers every step.
- `new Promise(...)` is for wrapping something that takes a callback, like `setTimeout` here. Call `resolve(value)` or `reject(error)` once. Most of the time you'll use promises that `fetch` and other browser features give you, and never write `new Promise` at all.

## `async` and `await`

`await` pauses a function until a promise settles, then gives you its value, or throws its error. The code reads from top to bottom, and `try`/`catch` works again:

```js run
const wait = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms));

async function boil(litres) {
  await wait(20);
  if (litres > 2) throw new RangeError(`${litres} litres won't fit`);
  return `${litres} litres boiled`;
}

async function makeTea(litres) {
  try {
    const water = await boil(litres);
    console.log(water);
    return "tea";
  } catch (error) {
    console.log("caught:", error.message);
    return "no tea";
  } finally {
    console.log("kettle off");
  }
}

const result = makeTea(1);
console.log(result instanceof Promise);            // true, and it's printed first
result.then(async first => {
  console.log(first);
  console.log(await makeTea(5));
});
// wait 300
```

```text
true
1 litres boiled
kettle off
tea
caught: 5 litres won't fit
kettle off
no tea
```

- `await` only works inside an `async` function, or at the top level of a module (J21).
- An `async` function **always** returns a promise. `return "tea"` fulfils it, and an error thrown inside rejects it.
- Only that function pauses. The code that called it carries on, which is why `true` came out first.

### Forgetting `await`

This is the most common mistake with promises, and there's no error message:

```js run
const getStock = async () => 0;

async function check() {
  if (getStock()) console.log("in stock?");        // a promise is an object, so always truthy
  if (await getStock()) console.log("in stock!");
  else console.log("sold out");
  console.log(`Stock: ${getStock()}`);
}
check();
```

```text
in stock?
sold out
Stock: [object Promise]
```

If you see `[object Promise]` on a page, an `await` is missing. A forgotten `await` also breaks `try`/`catch`: the `try` block finishes before the promise fails, and the console shows `Uncaught (in promise)`.

## One after another, or together?

Each `await` waits for the one before. When the steps don't depend on each other, that's wasted time:

```js run
const wait = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms));
const about = ms => Math.round(ms / 50) * 50;      // rounded, so the output is steady

async function compare() {
  let start = performance.now();
  await wait(100, "weather");
  await wait(100, "news");
  await wait(100, "messages");
  console.log("one after another: about", about(performance.now() - start), "ms");

  start = performance.now();
  const all = await Promise.all([wait(100, "weather"), wait(60, "news"), wait(30, "messages")]);
  console.log("together: about", about(performance.now() - start), "ms");
  console.log(all);                                // in the order you asked, not the order they finished
}
compare();
// wait 700
```

```text
one after another: about 300 ms
together: about 100 ms
["weather", "news", "messages"]
```

Calling an async function **starts** it; `await` only waits for it. `Promise.all` takes an array of promises that are already running and waits for them all.

There are four of these, and they differ in what counts as finished:

```js run
const wait = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms));
const fail = (ms, text) => new Promise((_, reject) => setTimeout(() => reject(new Error(text)), ms));

async function demo() {
  const jobs = () => [wait(60, "slow"), fail(20, "broken"), wait(40, "quick")];

  await Promise.all(jobs()).catch(error => console.log("all: rejected,", error.message));

  const results = await Promise.allSettled(jobs());
  console.log("allSettled:", results.map(r => r.status === "fulfilled" ? r.value : r.reason.message));

  await Promise.race(jobs()).catch(error => console.log("race: rejected,", error.message));

  console.log("any:", await Promise.any(jobs()));

  await Promise.any([fail(5, "a"), fail(5, "b")])
    .catch(error => console.log(error.name, error.errors.map(e => e.message)));
}
demo();
// wait 500
```

```text
all: rejected, broken
allSettled: ["slow", "broken", "quick"]
race: rejected, broken
any: quick
AggregateError ["a", "b"]
```

| Use | Finishes when | Good for |
|---|---|---|
| `Promise.all` | all succeed, or **one** fails | you need every result |
| `Promise.allSettled` | all have settled; never rejects | show what worked, report what didn't |
| `Promise.race` | the **first** settles, either way | "this, or a timeout" |
| `Promise.any` | the first **succeeds** | several sources for the same thing |

When `Promise.all` rejects, the other jobs carry on running; you only stop hearing about them. To stop them, you need the next section.

> [!PITFALL]
> `array.forEach(async item => { await save(item); })` starts every save at once and waits for none of them, because `forEach` ignores the promises. Use `for (const item of items) await save(item);` to go one at a time, or `await Promise.all(items.map(save))` to run them together.

## Stopping: `AbortController`

A promise has no "cancel" button. Instead, you hand the work a **signal**, and the work agrees to stop when the signal is aborted. `fetch` accepts a signal (J24), and so can your own functions:

```js run
function wait(ms, signal) {
  return new Promise((resolve, reject) => {
    signal?.throwIfAborted();                      // stopped before we began?
    const onAbort = () => {
      clearTimeout(timer);
      reject(signal.reason);
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve("finished");
    }, ms);
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

async function demo() {
  const controller = new AbortController();
  setTimeout(() => controller.abort(), 30);        // a Cancel button would call this
  try {
    await wait(1000, controller.signal);
  } catch (error) {
    console.log(error.name);                       // AbortError
  }

  try {
    await wait(1000, AbortSignal.timeout(30));     // aborts itself after 30 ms
  } catch (error) {
    console.log(error.name);                       // TimeoutError
  }

  console.log(await wait(10));                     // finished: no signal, no problem
}
demo();
// wait 300
```

- `controller.abort()` tells everything holding `controller.signal` to stop. One controller can stop many jobs.
- Being cancelled arrives as a rejection named `AbortError`. It's something the person asked for, so don't show it as a failure.
- `addEventListener` takes a `signal` too: aborting it removes the listener.

## Practice

**1. Predict the order.**

```js
console.log("A");
setTimeout(() => console.log("B"), 0);
(async () => {
  console.log("C");
  await null;
  console.log("D");
})();
console.log("E");
```

:::answer
`A C E D B`. An async function runs normally until its first `await`, so `C` comes straight after `A`. The rest of it is a microtask, which runs after `E` but before the timer.
:::

**2. Timeout.** Write `withTimeout(promise, ms)`, which gives the promise's result, or rejects with an error saying "Took longer than 50 ms" if it isn't ready in time. Don't leave the timer running afterwards.

:::solution
```js run
const wait = (ms, value) => new Promise(resolve => setTimeout(() => resolve(value), ms));

function withTimeout(promise, ms) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`Took longer than ${ms} ms`)), ms);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

withTimeout(wait(10, "quick"), 50).then(console.log);
withTimeout(wait(200, "slow"), 50).catch(error => console.log(error.message));
// wait 300
```

This stops *waiting*, but the slow work carries on. When the work accepts a signal, `AbortSignal.timeout(ms)` is better, because it really stops it.
:::

**3. Find the bug.** This always says "Saved!", even when `save` fails. Why?

```js
async function onSave() {
  try {
    save(form);
    showMessage("Saved!");
  } catch {
    showMessage("Couldn't save.");
  }
}
```

:::answer
`save(form)` has no `await`, so the function carries on before the save has finished, and its error happens after the `try` block is over. Write `await save(form);`.
:::

## Project: Task runner

> [!PROJECT]
> In `~/CodingLab/javascript/j23/`, build a runner for slow jobs. Real ones might upload photos or resize images; yours are simulated with timers.
> 1. `runAll(jobs, { limit, retries, signal, onChange })` runs at most `limit` jobs at a time, and starts the next one as soon as one finishes.
> 2. A job that fails is tried again up to `retries` times, waiting twice as long before each new try.
> 3. One failed job never stops the others. The result has one entry per job, in the original order: `{ name, status, value or error, tries }`.
> 4. Aborting the signal stops running jobs, and jobs that haven't started never do.
> 5. The page shows a progress bar, the state of each job, and Start and Cancel buttons.

:::hint
You don't need a queue library. Start `limit` **workers**: each is an async function with a loop that takes the next job number (`next++`) and awaits it, until there are none left. `await Promise.all(workers)` then waits for everything. Because JavaScript runs one thing at a time, two workers can never take the same number.
:::

:::hint
Put the retries in their own function, `runOne`, with a loop around `try`/`catch`. In the `catch`, first ask whether the signal was aborted: if so, the status is `"cancelled"` and there's no retry. The pause before a retry must take the signal too, or Cancel has to wait for it.
:::

:::solution Project solution
```html run
<style>
  .runner { font-family: system-ui, sans-serif; max-width: 34rem; color: #1e293b; }
  .runner button { font: inherit; padding: 0.4rem 1rem; border: 1px solid #0c4f75; border-radius: 0.25rem; background: white; color: #0c4f75; }
  .runner button:disabled { border-color: #94a3b8; color: #64748b; }
  .runner progress { width: 100%; height: 1.25rem; accent-color: #0c4f75; }
  .runner ul { list-style: none; padding: 0; }
  .runner li { display: flex; justify-content: space-between; gap: 1rem; padding: 0.35rem 0; border-block-end: 1px solid #cbd5e1; }
  .runner .failed { color: #a61b1b; }
</style>
<section class="runner">
  <h1>Photo uploads</h1>
  <button type="button" id="start">Start</button>
  <button type="button" id="cancel" disabled>Cancel</button>
  <p><label for="bar">Progress</label> <progress id="bar" value="0" max="1"></progress></p>
  <p id="summary" role="status"></p>
  <ul id="jobs"></ul>
</section>
<script>
  // ----- the runner: no DOM -----
  function wait(ms, signal) {
    return new Promise((resolve, reject) => {
      signal?.throwIfAborted();
      const onAbort = () => {
        clearTimeout(timer);
        reject(signal.reason);
      };
      const timer = setTimeout(() => {
        signal?.removeEventListener("abort", onAbort);
        resolve();
      }, ms);
      signal?.addEventListener("abort", onAbort, { once: true });
    });
  }

  // Runs one job, trying again if it fails. Never throws: always returns a result.
  async function runOne(job, { retries, signal, pauseMs, onState }) {
    for (let tries = 1; ; tries += 1) {
      if (signal?.aborted) return { name: job.name, status: "cancelled", tries: tries - 1 };
      try {
        onState(tries === 1 ? "running" : `running, try ${tries}`);
        const value = await job.run(signal);
        return { name: job.name, status: "done", value, tries };
      } catch (error) {
        if (signal?.aborted) return { name: job.name, status: "cancelled", tries };
        if (tries > retries) return { name: job.name, status: "failed", error, tries };
        onState("waiting to try again");
        // 1, 2, 4... times the pause. If it's cancelled meanwhile, the check at the top of the loop sees it.
        await wait(pauseMs * 2 ** (tries - 1), signal).catch(() => {});
      }
    }
  }

  async function runAll(jobs, { limit = 3, retries = 2, signal, pauseMs = 100, onChange = () => {} } = {}) {
    const results = new Array(jobs.length);
    let next = 0;
    async function worker() {
      while (next < jobs.length) {
        const index = next++;                       // no other code can run between these two steps
        results[index] = await runOne(jobs[index], {
          retries, signal, pauseMs,
          onState: state => onChange(index, state),
        });
        onChange(index, results[index].status);
      }
    }
    await Promise.all(Array.from({ length: Math.min(limit, jobs.length) }, worker));
    return results;
  }

  // A pretend job: takes ms, and fails the first `failures` times.
  function pretendJob(name, ms, failures = 0) {
    let calls = 0;
    return {
      name,
      async run(signal) {
        calls += 1;
        await wait(ms, signal);
        if (calls <= failures) throw new Error("connection lost");
        return `${name} uploaded`;
      },
    };
  }

  // ----- page -----
  const $ = selector => document.querySelector(selector);
  const FINISHED = ["done", "failed", "cancelled"];
  let controller = null;

  $("#start").addEventListener("click", async () => {
    const jobs = [
      pretendJob("beach.jpg", 900), pretendJob("harbour.jpg", 1400, 1), pretendJob("lighthouse.jpg", 700),
      pretendJob("damaged.jpg", 400, 99), pretendJob("sunset.jpg", 1100), pretendJob("picnic.jpg", 600),
    ];
    const rows = jobs.map(job => {
      const li = document.createElement("li");
      const state = document.createElement("span");
      state.textContent = "waiting";
      li.append(job.name, state);
      return li;
    });
    $("#jobs").replaceChildren(...rows);
    $("#bar").max = jobs.length;
    $("#bar").value = 0;
    $("#summary").textContent = "Uploading...";
    controller = new AbortController();
    $("#cancel").disabled = false;
    $("#cancel").focus();                           // Start is about to be disabled, so don't lose focus
    $("#start").disabled = true;
    try {
      const results = await runAll(jobs, {
        limit: 2, signal: controller.signal, pauseMs: 300,
        onChange(index, state) {
          const label = rows[index].querySelector("span");
          label.textContent = state;
          label.className = state;
          if (FINISHED.includes(state)) $("#bar").value += 1;
        },
      });
      const count = status => results.filter(r => r.status === status).length;
      $("#summary").textContent = `${count("done")} done, ${count("failed")} failed, ${count("cancelled")} cancelled.`;
    } finally {
      $("#start").disabled = false;
      $("#start").focus();
      $("#cancel").disabled = true;
    }
  });
  $("#cancel").addEventListener("click", () => controller.abort());

  // ----- checks -----
  async function check() {
    let running = 0, most = 0;
    const counted = Array.from({ length: 7 }, (_, i) => ({
      name: `job ${i + 1}`,
      async run() {
        running += 1;
        most = Math.max(most, running);
        await wait(20 - i * 2);                     // later jobs are quicker
        running -= 1;
        return i + 1;
      },
    }));
    const ordered = await runAll(counted, { limit: 3 });
    console.log("most at once:", most, "| in order:", ordered.map(r => r.value));

    const mixed = await runAll([pretendJob("ok", 5), pretendJob("shaky", 5, 2), pretendJob("bad", 5, 99)], { pauseMs: 5 });
    for (const r of mixed) console.log(r.name, r.status, `tries ${r.tries}`, r.value ?? r.error.message);

    const stop = new AbortController();
    setTimeout(() => stop.abort(), 30);
    const cut = await runAll([pretendJob("a", 5), pretendJob("b", 500), pretendJob("c", 5)], { limit: 1, signal: stop.signal });
    console.log(cut.map(r => `${r.name} ${r.status}`).join(", "));
    console.log("no jobs:", await runAll([]));
  }
  check();
  // wait 600
</script>
```

The checks at the bottom print this. They don't touch the page:

```text
most at once: 3 | in order: [1, 2, 3, 4, 5, 6, 7]
ok done tries 1 ok uploaded
shaky done tries 3 shaky uploaded
bad failed tries 3 connection lost
a done, b cancelled, c cancelled
no jobs: []
```

- `limit` workers share one counter, `next`. The seven test jobs never had more than three running, and the results came back in the original order although the later jobs were quicker.
- `runOne` never throws, so `Promise.all(workers)` can't stop early because of one bad job.
- Cancelling works in all three places a job can be: running, pausing before a retry, and not started yet.

Checked in Chrome, using only the keyboard: Start ran the six uploads two at a time in 4.8 seconds and ended with "5 done, 1 failed, 0 cancelled.", with `damaged.jpg` given up after three tries. Pressing Cancel a second into another run gave "1 done, 0 failed, 5 cancelled." Focus moved to Cancel while it ran and back to Start afterwards, because a disabled button can't keep focus. axe found no problems.
:::

> [!CHALLENGE]
> Add a **random** part to each retry pause, such as between 50% and 100% of the full wait. When many people's browsers lose a server at the same moment, equal pauses make them all come back at the same moment too, and knock it over again. This is called **jitter**. Pass the random function in as an option, so your checks can use a fixed one.

## Quick reference

| You want | Write |
|---|---|
| Wait for a promise | `const value = await promise;` in an `async` function |
| Handle its failure | `try { await ... } catch (error) { ... }` |
| Pause | `await new Promise(resolve => setTimeout(resolve, ms))` |
| Run together, need all | `await Promise.all([a(), b()])` |
| Run together, keep failures | `await Promise.allSettled([...])`, then check `status` |
| First to finish / first to work | `Promise.race([...])` / `Promise.any([...])` |
| One after another | `for (const x of list) await work(x);` |
| Let someone cancel | `const c = new AbortController();` pass `c.signal`, call `c.abort()` |
| Give up after a time | `AbortSignal.timeout(ms)` |
| Either reason to stop | `AbortSignal.any([c.signal, AbortSignal.timeout(ms)])` |

## Self-check

**1.** Why does `setTimeout(fn, 0)` run after a promise's `then`?

:::answer
Promise callbacks are microtasks, and all of them run as soon as the current code finishes. A timer is a task, and waits until the microtasks are done.
:::

**2.** What does an `async` function return?

:::answer
Always a promise: fulfilled with what the function returns, or rejected with what it throws.
:::

**3.** Three requests don't depend on each other. Why not `await` them one by one?

:::answer
Each would wait for the one before, so the times add up. Start them all and `await Promise.all([...])`, and it takes only as long as the slowest.
:::

**4.** What's the difference between `Promise.all` and `Promise.allSettled`?

:::answer
`all` rejects as soon as one fails; `allSettled` waits for every one and tells you which worked and which didn't.
:::

**5.** How do you cancel an asynchronous job?

:::answer
Give it the `signal` of an `AbortController` when it starts, and call `abort()` on the controller. The job must be written to listen to the signal; `fetch` is.
:::

---
title: "F2.3: Hand it on"
group: "Level 2: Running (cinderpost)"
summary: Deliver every event to everybody who wants it - a lane for each target so that one that's down can't block the others, retries over two days, and a test that runs through them in a second.
decks: [web-dev, http-status-codes]
tags: [javascript, web]
---
## What you'll build

Two targets want the events of the shop. `chat` isn't running at the moment:

```text
$ node lab/send.ts '{"order": 1}' evt_1
202 taken
$ node src/main.ts list
1  2026-12-24T10:14:40.115Z  shop  evt_1  12 bytes
      books: sent, tries: 1
      chat: waiting, tries: 1, ECONNREFUSED, next at 2026-12-24T10:14:45.230Z
```

Somebody starts `chat`, and a few seconds later:

```text
1  2026-12-24T10:14:40.115Z  shop  evt_1  12 bytes
      books: sent, tries: 1
      chat: sent, tries: 2
```

## What you'll learn

- A **queue** in the database, so that it survives a restart
- **Lanes**: why one slow target mustn't hold up the others
- When to try again, for how long, and when to leave somebody alone
- "At least once", and why "exactly once" can't be promised
- A clock that the test moves by itself

## Break it: one after another

```ts
/** The obvious way: one event after another, to one target after another. */
import { readFileSync } from "node:fs";
import { setTimeout as pause } from "node:timers/promises";
import { parseConfig } from "../src/core/config.ts";
import { createIntake, type Delivery } from "../src/intake.ts";
import { send } from "../src/send.ts";
import { Store } from "../src/store.ts";

const config = parseConfig(readFileSync("cinderpost.json", "utf8"), process.env);
const store = new Store("cinderpost.db");
const inbox = { accept: (delivery: Delivery) => store.accept(delivery, [...config.targets.keys()]) };
createIntake(config, inbox, () => undefined).listen(8080, "127.0.0.1");

for (;;) {
  for (const [name, target] of config.targets) {
    for (const job of store.due(name, Date.now(), 1, new Set())) {
      let answer = await send(target, job);
      while (!("status" in answer)) answer = await send(target, job); // until it works
      await store.finish(job.seq, { state: "sent" }, Date.now());
    }
  }
  await pause(10);
}
```

It never forgets anything, and it even tries again. Now `books` is fine, and `chat` accepts connections but never answers. A hundred events come in. After 11 seconds:

```text
one after another     books got   1 of 100
a lane for each       books got 100 of 100
```

`books` has done nothing wrong. It gets nothing because **somebody else** is broken. That's how a small problem becomes a large one: the slowest target sets the pace for all.

## Step 1: a job for each target

An event with two targets is two pieces of work, and each one can go well or badly by itself. So there's a second table, as a second step in the schema:

```ts
`CREATE TABLE jobs (
   seq INTEGER PRIMARY KEY,
   event INTEGER NOT NULL REFERENCES events (seq),
   target TEXT NOT NULL,
   state TEXT NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'sent', 'dead')),
   tries INTEGER NOT NULL DEFAULT 0,
   due_at INTEGER NOT NULL,
   problem TEXT,
   UNIQUE (event, target)
 ) STRICT;
 CREATE INDEX jobs_due ON jobs (target, due_at) WHERE state = 'waiting'`,
```

- The event and its jobs are written in **one** transaction. There's never an event that nobody has to deliver.
- `due_at` makes the table a queue: what's due is a question to the database, not a timer in memory. After a restart, everything is still there.
- The index only has what's `waiting`. After a year, there are millions of old jobs, and the question "what's due?" is still answered at once.

## Step 2: what now?

After each try there are three possibilities. The decision is a plain function without a clock and without a network:

```ts
/** tries counts this one too. chance is a number from 0 to 1, so that not everybody comes back at once. */
export function next(answer: Answer, tries: number, chance: number): Next {
  if ("status" in answer && answer.status >= 200 && answer.status < 300) return { state: "sent" };
  const problem = "status" in answer ? `it answered ${answer.status}` : answer.problem;
  if ("status" in answer && answer.status === 410) return { state: "dead", problem }; // "gone, and stop asking"
  const usual = PAUSES[tries - 1];
  if (usual === undefined) return { state: "dead", problem };
  const wanted = "status" in answer ? secondsIn(answer.retryAfter) * SECOND : 0;
  const pause = Math.round(usual * (0.75 + chance / 2));
  return { state: "waiting", problem, pause: Math.max(pause, Math.min(wanted, HOUR)) };
}
```

- **Nine pauses, from 5 seconds to a day.** A restart is over in a moment, and somebody finds that quickly. A server that died on Friday night comes back on Sunday. Both are covered.
- **After ten tries it's `dead`**, but still there. `cinderpost retry 17` gives it a new life. Throwing it away in silence is the only thing that we must never do.
- **Some chance in the pause.** When a target comes back, not everybody should be at the door in the same second.
- **410 Gone** is the answer of somebody who wants to be left alone. Everything else could be a mistake that gets repaired, even a 404.

## Step 3: a lane

```ts
/** Starts whatever can start now. Call it when something has changed: it's never wrong to call it. */
look(): void {
  clearTimeout(this.#timer);
  if (this.#stopped) return;
  const now = Date.now();
  if (now < this.#restUntil) {
    this.#lookAgain(this.#restUntil - now);
    return;
  }
  const atOnce = rest(this.#failures) > 0 ? 1 : this.#target.atOnce;
  const free = atOnce - this.#busy.size;
  if (free <= 0) return; // whoever finishes next calls look()
  const jobs = this.#tools.store.due(this.#name, now, free, this.#busy);
  for (const job of jobs) this.#busy.set(job.seq, this.#deliver(job));
  if (jobs.length < free) {
    const at = this.#tools.store.nextDue(this.#name, now) ?? Infinity;
    this.#lookAgain(Math.min(at - now, AT_LEAST_EVERY));
  }
}
```

The whole thing has no loop. `look()` starts what can be started, sets an alarm for the next thing that's due, and is done. It's called when a new event arrives, when a delivery is over, and when the alarm rings.

**It's never wrong to call it.** Twice in a row or without a reason, it looks at the facts and does what's needed, possibly nothing. That makes such code calm: you don't have to think about who calls it when.

`#busy` has what's on its way. The database still says `waiting` for these, and that's on purpose: if we crash now, they're simply due again after the start.

That also means that an event can arrive **twice**: the target has it, and we crash before we've written that down. The other order would be worse, since we'd write "sent" and crash before sending. You can have "at least once" or "at most once". For orders, twice is better than never. And each event has the same `webhook-id` for every try, so the target can notice.

## Step 4: leave them alone

A target is down, and 10,000 events are waiting for it. Each one is tried on time, and that's 10,000 requests to somebody who's just trying to get up again. So the lane remembers how many failed in a row. After five, it makes a pause, and then sends only **one**. If that works, everything goes on as before.

My first version of it was wrong, and I only saw it when I ran it. Nine deliveries were on their way when `chat` went down. All nine failed at about the same moment. The lane counted nine failures in a row, and since the pause doubles each time, it rested for 80 seconds instead of 5. `chat` was back after two.

```ts
#count(arrived: boolean, started: number): void {
  if (arrived) {
    this.#failures = 0;
    this.#restUntil = 0;
  } else if (started >= this.#restUntil) {
    // Started before the rest? Then it's part of the same trouble, and it doesn't make the rest longer.
    this.#failures++;
    this.#restUntil = Date.now() + rest(this.#failures);
  }
}
```

What had started before the rest belongs to the same trouble. Only a try that comes **after** the rest says something new. With that, all hundred events were delivered within ten seconds of `chat` coming back. There's a test for it now: "many failures at the same moment are one trouble, not many".

> [!TIP]
> Each part was tested, and each one was right. The mistake was in how they work together. That's why this level has a `lab` folder: run the real thing, break something, and look at what it does.

## Step 5: send

```ts
/** Sends one event to one target, and always comes back with an answer. */
import { createHash } from "node:crypto";
import type { Target } from "./core/config.ts";
import type { Answer } from "./core/retry.ts";
import { sign } from "./core/signature.ts";
import type { Job } from "./store.ts";

export type Send = (target: Target, job: Job) => Promise<Answer>;

const PATIENCE = 10_000;

export const send: Send = async (target, job) => {
  try {
    const response = await fetch(target.url, {
      method: "POST",
      headers: headersFor(target.secret, job, Date.now()),
      body: new Uint8Array(job.body),
      redirect: "manual", // the secret and the event are for this address, not for another one
      signal: AbortSignal.timeout(PATIENCE),
    });
    await response.body?.cancel(); // the status is all we need
    return { status: response.status, retryAfter: response.headers.get("retry-after") };
  } catch (error) {
    return { problem: reason(error) };
  }
};

export function headersFor(secret: string, job: Job, now: number): Record<string, string> {
  // The same for every try, so that the target can see that it has this event already.
  const id = `evt_${createHash("sha256").update(`${job.source} ${job.id}`).digest("hex").slice(0, 32)}`;
  const seconds = Math.floor(now / 1000);
  return {
    "content-type": job.contentType,
    "webhook-id": id,
    "webhook-timestamp": String(seconds),
    "webhook-signature": sign(secret, id, seconds, job.body),
  };
}

function reason(error: unknown): string {
  if (!(error instanceof Error)) throw error;
  if (error.name === "TimeoutError") return `no answer in ${PATIENCE / 1000} seconds`;
  const cause = error.cause;
  if (cause instanceof Error) return "code" in cause ? String(cause.code) : cause.message;
  throw error; // not from the network, so it's a bug of ours
}
```

- **Bytes in, bytes out.** The body leaves as it came, with a signature of our own.
- **10 seconds.** `fetch` alone would wait for five minutes, and all places in the lane would be taken.
- **`redirect: "manual"`**: a 302 counts as a failure. The event is for this address and not for wherever it points.
- An error from the network becomes a value, as in F1.3. An error that isn't from the network is a bug, and it's thrown.

## Step 6: two days in a second

How do you test that the tenth try comes after two days? With a clock that only moves when the test says so. Node's test runner has one built in:

```ts
test("two days with a target that's down take a second, and end after ten tries", async (t) => {
  const { store, lane, sent } = setUp(t, () => DOWN);
  await store.accept(delivery({ id: "a" }), ["chat"]);
  lane.look();
  await settle();
  await pass(t, 3 * 86_400, 30);
  const hours = sent.map((s) => Number(s.split(" ")[0]) / 3600);
  assert.equal(sent.length, 10);
  assert.ok(
    (hours.at(-1) ?? 0) > 48 && (hours.at(-1) ?? 0) < 49,
    `the last one was after ${hours.at(-1)} hours`,
  );
  const job = store.jobs(1)[0];
  assert.deepEqual([job?.state, job?.tries, job?.problem], ["dead", 10, "ECONNREFUSED"]);
});
```

`t.mock.timers` replaces `Date` and `setTimeout`, and `pass` moves them forward in small steps. In between, `settle` lets everything run that doesn't wait for the clock. The database in this test is a real one.

```text
$ npm run check
...
ℹ tests 63
ℹ pass 63
```

## Practice

**1.** Two events of the same order come in: "created" and "cancelled". Can `books` get them the wrong way round?

:::answer
Yes. If the first one fails, the second one overtakes it. Keeping the order would mean that one event that fails holds up all the others behind it. Most services don't promise an order, and neither does this one. Whoever needs it looks at the time inside the event, or uses the event only as a hint and asks for the current state.
:::

**2.** Add `cinderpost dead`, which lists everything that was given up, with the reason.

:::solution
```ts
  dead(): { seq: number; target: string; problem: string }[] {
    const rows = this.#db.prepare(
      `SELECT events.seq, target, problem FROM jobs JOIN events ON events.seq = event
       WHERE state = 'dead' ORDER BY events.seq`,
    );
    return rows.all() as unknown as ReturnType<Store["dead"]>;
  }
```

And in `main.ts`, one more branch that prints the lines. It should say which command brings them back.
:::

**3.** What happens if you start cinderpost twice by accident, with the same database?

:::answer
The second one can't open the port, because the first one has it, and it ends with `EADDRINUSE`. That happens **before** the lanes start, so nothing is sent twice. With another port in a second config, this protection would be gone.
:::

## The files

:::solution cinderpost.json
```json
{
  "port": 8080,
  "sources": {
    "github": { "scheme": "github", "secret": "GITHUB_SECRET" },
    "shop": { "scheme": "standard", "secret": "SHOP_SECRET" }
  },
  "targets": {
    "books": { "url": "http://127.0.0.1:9001/", "from": ["shop"], "secret": "BOOKS_SECRET" },
    "chat": { "url": "http://127.0.0.1:9002/", "from": ["shop", "github"], "secret": "CHAT_SECRET" }
  }
}
```
:::

:::solution src/core/config.ts
```ts
/** What cinderpost should do, read from cinderpost.json. Secrets are only named there, never written. */
import { SCHEMES } from "./signature.ts";
import {
  between,
  dictionary,
  type Infer,
  list,
  name,
  object,
  oneOf,
  optional,
  parseJson,
  type Shape,
  ShapeError,
  text,
} from "./shape.ts";

export type Environment = Readonly<Record<string, string | undefined>>;

/** The name of an environment variable goes in, and the secret comes out. */
function secretFrom(environment: Environment): Shape<string> {
  return (value, where) => {
    if (typeof value !== "string" || !/^[A-Z][A-Z0-9_]*$/.test(value)) {
      throw new ShapeError(where, "should be the name of an environment variable, such as SHOP_SECRET");
    }
    const secret = environment[value] ?? "";
    if (secret.length < 16)
      throw new ShapeError(where, `needs ${value} to be set, with 16 characters or more`);
    return secret;
  };
}

const address: Shape<string> = (value, where) => {
  const url = URL.parse(text(value, where));
  if (url?.protocol !== "https:" && url?.protocol !== "http:") {
    throw new ShapeError(where, "should be an address that starts with https:// or http://");
  }
  return url.href;
};

const config = (environment: Environment) =>
  object({
    port: optional(between(0, 65535), 8080),
    database: optional(text, "cinderpost.db"),
    largestBody: optional(between(1, 25_000_000), 1_000_000),
    sources: dictionary(name, object({ scheme: oneOf(...SCHEMES), secret: secretFrom(environment) })),
    targets: optional(
      dictionary(
        name,
        object({
          url: address,
          from: list(name), // the sources whose events it gets
          secret: secretFrom(environment),
          atOnce: optional(between(1, 100), 5),
        }),
      ),
      new Map(),
    ),
  });

export type Config = Infer<ReturnType<typeof config>>;
export type Source = Config["sources"] extends Map<string, infer S> ? S : never;
export type Target = Config["targets"] extends Map<string, infer T> ? T : never;

export function parseConfig(json: string, environment: Environment): Config {
  const read = parseJson(json, config(environment));
  for (const [target, { from }] of read.targets) {
    for (const source of from) {
      if (!read.sources.has(source))
        throw new ShapeError(`targets.${target}.from`, `has no such source: ${source}`);
    }
  }
  return read;
}
```
:::

:::solution src/core/retry.ts
```ts
/** What happens after a try: it arrived, it gets another chance, or it's over. */
const SECOND = 1_000;
const MINUTE = 60 * SECOND;
const HOUR = 60 * MINUTE;

/** How long to wait after the first failure, after the second, and so on. All together, that's about two days. */
const PAUSES = [
  5 * SECOND,
  30 * SECOND,
  2 * MINUTE,
  10 * MINUTE,
  HOUR,
  3 * HOUR,
  8 * HOUR,
  12 * HOUR,
  24 * HOUR,
];

export type Answer =
  { readonly status: number; readonly retryAfter: string | null } | { readonly problem: string };

export type Next =
  | { readonly state: "sent" }
  | { readonly state: "waiting"; readonly problem: string; readonly pause: number }
  | { readonly state: "dead"; readonly problem: string };

/** tries counts this one too. chance is a number from 0 to 1, so that not everybody comes back at once. */
export function next(answer: Answer, tries: number, chance: number): Next {
  if ("status" in answer && answer.status >= 200 && answer.status < 300) return { state: "sent" };
  const problem = "status" in answer ? `it answered ${answer.status}` : answer.problem;
  if ("status" in answer && answer.status === 410) return { state: "dead", problem }; // "gone, and stop asking"
  const usual = PAUSES[tries - 1];
  if (usual === undefined) return { state: "dead", problem };
  const wanted = "status" in answer ? secondsIn(answer.retryAfter) * SECOND : 0;
  const pause = Math.round(usual * (0.75 + chance / 2));
  return { state: "waiting", problem, pause: Math.max(pause, Math.min(wanted, HOUR)) };
}

function secondsIn(retryAfter: string | null): number {
  return retryAfter !== null && /^\d{1,9}$/.test(retryAfter) ? Number(retryAfter) : 0;
}

const TROUBLE = 5;

/** A target that failed this many times in a row gets one try at a time, with a pause after each. */
export function rest(failuresInARow: number): number {
  if (failuresInARow < TROUBLE) return 0;
  return Math.min(5 * SECOND * 2 ** (failuresInARow - TROUBLE), 5 * MINUTE);
}
```
:::

:::solution src/core/shape.ts
```ts
/** Turns unknown data into data with a type, or says exactly where it isn't what it should be. */
export type Shape<T> = (value: unknown, where: string) => T;
export type Infer<S> = S extends Shape<infer T> ? T : never;

export class ShapeError extends Error {
  override name = "ShapeError";
  constructor(where: string, problem: string) {
    super(`${where === "" ? "the file" : where} ${problem}`);
  }
}

export const text: Shape<string> = (value, where) => {
  if (typeof value !== "string" || value.trim() === "") throw new ShapeError(where, "should be a text");
  return value;
};

/** For names that end up in addresses and in the log. */
export const name: Shape<string> = (value, where) => {
  if (typeof value !== "string" || !/^[a-z][a-z0-9-]{0,39}$/.test(value)) {
    throw new ShapeError(where, "should be a name of small letters, digits and -");
  }
  return value;
};

export function between(least: number, most: number): Shape<number> {
  return (value, where) => {
    if (typeof value !== "number" || !Number.isInteger(value) || value < least || value > most) {
      throw new ShapeError(where, `should be a whole number from ${least} to ${most}`);
    }
    return value;
  };
}

export function oneOf<const T extends string>(...allowed: readonly T[]): Shape<T> {
  return (value, where) => {
    const found = allowed.find((a) => a === value);
    if (found === undefined) {
      throw new ShapeError(where, `is ${JSON.stringify(value)}, and it can be ${allowed.join(", ")}`);
    }
    return found;
  };
}

export function list<T>(item: Shape<T>): Shape<T[]> {
  return (value, where) => {
    if (!Array.isArray(value)) throw new ShapeError(where, "should be a list");
    return value.map((v, i) => item(v, `${where}[${i}]`));
  };
}

/** An object with any number of entries, such as one for each source. */
export function dictionary<K, V>(key: Shape<K>, value: Shape<V>): Shape<Map<K, V>> {
  return (given, where) =>
    new Map(
      Object.entries(plainObject(given, where)).map(([k, v]) => [
        key(k, `${where}: "${k}"`),
        value(v, `${where}.${k}`),
      ]),
    );
}

export function optional<T>(shape: Shape<T>, fallback: NoInfer<T>): Shape<T> {
  return (value, where) => (value === undefined ? fallback : shape(value, where));
}

type Fields = Record<string, Shape<unknown>>;
type Read<F extends Fields> = { [K in keyof F]: Infer<F[K]> };

/** An object with exactly these keys. One that we don't know is a mistake, not something to skip. */
export function object<F extends Fields>(fields: F): Shape<Read<F>> {
  return (value, where) => {
    const given = new Map(Object.entries(plainObject(value, where)));
    for (const key of given.keys()) {
      if (Object.hasOwn(fields, key)) continue;
      throw new ShapeError(
        where,
        `has an unknown key "${key}". It can have ${Object.keys(fields).join(", ")}`,
      );
    }
    const read = Object.entries(fields).map(([key, shape]) => [
      key,
      shape(given.get(key), where === "" ? key : `${where}.${key}`),
    ]);
    return Object.fromEntries(read) as Read<F>;
  };
}

function plainObject(value: unknown, where: string): object {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new ShapeError(where, "should be an object");
  }
  return value;
}

export function parseJson<T>(json: string, shape: Shape<T>): T {
  let data: unknown;
  try {
    data = JSON.parse(json);
  } catch (error) {
    throw new ShapeError("", `isn't JSON: ${error instanceof Error ? error.message : String(error)}`);
  }
  return shape(data, "");
}
```
:::

:::solution src/lane.ts
```ts
/** One lane for each target: what happens in one never holds up another. */
import type { Target } from "./core/config.ts";
import { next, rest } from "./core/retry.ts";
import type { Log } from "./log.ts";
import type { Send } from "./send.ts";
import type { Job, Store } from "./store.ts";

/** Even when nothing seems to be due, have a look this often. Somebody may have revived an event. */
const AT_LEAST_EVERY = 60_000;

export interface Tools {
  readonly store: Pick<Store, "due" | "nextDue" | "finish">;
  readonly send: Send;
  readonly log: Log;
  readonly chance?: () => number;
}

export class Lane {
  readonly #name: string;
  readonly #target: Target;
  readonly #tools: Tools;
  readonly #busy = new Map<number, Promise<void>>(); // the jobs that are on their way
  #stopped = false;
  #failures = 0; // in a row
  #restUntil = 0;
  #timer: NodeJS.Timeout | undefined;

  constructor(name: string, target: Target, tools: Tools) {
    this.#name = name;
    this.#target = target;
    this.#tools = tools;
  }

  /** Starts whatever can start now. Call it when something has changed: it's never wrong to call it. */
  look(): void {
    clearTimeout(this.#timer);
    if (this.#stopped) return;
    const now = Date.now();
    if (now < this.#restUntil) {
      this.#lookAgain(this.#restUntil - now);
      return;
    }
    const atOnce = rest(this.#failures) > 0 ? 1 : this.#target.atOnce;
    const free = atOnce - this.#busy.size;
    if (free <= 0) return; // whoever finishes next calls look()
    const jobs = this.#tools.store.due(this.#name, now, free, this.#busy);
    for (const job of jobs) this.#busy.set(job.seq, this.#deliver(job));
    if (jobs.length < free) {
      const at = this.#tools.store.nextDue(this.#name, now) ?? Infinity;
      this.#lookAgain(Math.min(at - now, AT_LEAST_EVERY));
    }
  }

  /** Starts nothing new, and is fulfilled when everything that's on its way has an answer. */
  async stop(): Promise<void> {
    this.#stopped = true;
    clearTimeout(this.#timer);
    await Promise.all(this.#busy.values());
  }

  async #deliver(job: Job): Promise<void> {
    const { store, send, log, chance = Math.random } = this.#tools;
    const started = Date.now();
    try {
      const result = next(await send(this.#target, job), job.tries + 1, chance());
      await store.finish(job.seq, result, Date.now());
      this.#count(result.state === "sent", started);
      log(result.state, {
        target: this.#name,
        source: job.source,
        id: job.id,
        try: job.tries + 1,
        ...result,
      });
    } catch (error) {
      // We couldn't write down how it went. The job is still due, so don't rush into it again.
      this.#restUntil = Date.now() + 5_000;
      log("bug", { target: this.#name, error: error instanceof Error ? error.stack : error });
    }
    this.#busy.delete(job.seq);
    this.look();
  }

  #count(arrived: boolean, started: number): void {
    if (arrived) {
      this.#failures = 0;
      this.#restUntil = 0;
    } else if (started >= this.#restUntil) {
      // Started before the rest? Then it's part of the same trouble, and it doesn't make the rest longer.
      this.#failures++;
      this.#restUntil = Date.now() + rest(this.#failures);
    }
  }

  #lookAgain(pause: number): void {
    this.#timer = setTimeout(() => {
      this.look();
    }, pause);
  }
}
```
:::

:::solution src/main.ts
```ts
/** The command line, and the place where the service is put together. */
import { once } from "node:events";
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import type { AddressInfo } from "node:net";
import { parseArgs } from "node:util";
import { type Config, parseConfig } from "./core/config.ts";
import { ShapeError } from "./core/shape.ts";
import { createIntake } from "./intake.ts";
import { toStdout as log } from "./log.ts";
import { PostOffice } from "./post-office.ts";
import { send } from "./send.ts";
import { Store } from "./store.ts";

const HELP = `cinderpost serve        take in webhooks, and hand them on
cinderpost list         the latest events, and how far they are
cinderpost show SEQ     the body of one event, byte for byte
cinderpost retry SEQ    send an event again that was given up

  --config FILE   another file than cinderpost.json
  --last N        how many events to list, 20 if you don't say`;

class UsageError extends Error {}

async function serve(config: Config): Promise<void> {
  const store = new Store(config.database);
  const office = new PostOffice(config.targets, { store, send, log });
  const intake = createIntake(config, office, log);
  // The port is also a lock: a second cinderpost fails here, before it has sent anything twice.
  intake.listen(config.port, "127.0.0.1");
  await once(intake, "listening");
  log("ready", {
    port: (intake.address() as AddressInfo).port,
    sources: [...config.sources.keys()],
    targets: [...config.targets.keys()],
  });
  office.look(); // what was left when we stopped
}

/** For the commands that don't serve. The service can go on running at the same time. */
function open<T>(config: Config, at: (store: Store) => T): T {
  if (!existsSync(config.database)) throw new UsageError(`there's no ${config.database} yet`);
  const store = new Store(config.database);
  try {
    return at(store);
  } finally {
    store.close();
  }
}

function list(store: Store, many: number): void {
  for (const { seq, source, id, receivedAt, bytes } of store.latest(many)) {
    console.log(`${seq}  ${new Date(receivedAt).toISOString()}  ${source}  ${id}  ${bytes} bytes`);
    for (const { target, state, tries, dueAt, problem } of store.jobs(seq)) {
      const when = state === "waiting" && tries > 0 ? `, next at ${new Date(dueAt).toISOString()}` : "";
      console.log(`      ${target}: ${state}, tries: ${tries}${problem ? `, ${problem}` : ""}${when}`);
    }
  }
}

function show(store: Store, seq: number): void {
  const body = store.body(seq);
  if (!body) throw new UsageError(`there's no event ${seq}`);
  process.stdout.write(body);
}

async function run(): Promise<void> {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      config: { type: "string", default: "cinderpost.json" },
      last: { type: "string", default: "20" },
    },
  });
  const [command, seq] = positionals;
  const config = async () => parseConfig(await readFile(values.config, "utf8"), process.env);
  if (command === "serve") {
    await serve(await config());
  } else if (command === "list") {
    const many = whole(values.last);
    open(await config(), (store) => {
      list(store, many);
    });
  } else if (command === "show" && seq !== undefined) {
    open(await config(), (store) => {
      show(store, whole(seq));
    });
  } else if (command === "retry" && seq !== undefined) {
    open(await config(), (store) => {
      if (store.revive(whole(seq), Date.now()) === 0)
        throw new UsageError(`event ${seq} has nothing to retry`);
    });
    console.log(`event ${seq} goes out within a minute`);
  } else {
    console.log(HELP);
    process.exitCode = 2;
  }
}

function whole(text: string): number {
  if (!/^\d{1,15}$/.test(text)) throw new UsageError(`"${text}" isn't a whole number`);
  return Number(text);
}

try {
  await run();
} catch (error) {
  const expected =
    error instanceof ShapeError || error instanceof UsageError || (error instanceof Error && "code" in error); // from the system, such as a file that isn't there
  if (!expected) throw error; // a bug of ours: show all of it
  console.error(`cinderpost: ${error.message}`);
  process.exitCode = 2;
}
```
:::

:::solution src/post-office.ts
```ts
/** Knows which event goes where, and has a lane for each target. */
import type { Target } from "./core/config.ts";
import type { Delivery, Inbox } from "./intake.ts";
import { Lane, type Tools } from "./lane.ts";
import type { Store } from "./store.ts";

export class PostOffice implements Inbox {
  readonly #store: Store;
  readonly #routes = new Map<string, { readonly target: Target; readonly lane: Lane }>();

  constructor(targets: ReadonlyMap<string, Target>, tools: Tools & { readonly store: Store }) {
    this.#store = tools.store;
    for (const [name, target] of targets) {
      this.#routes.set(name, { target, lane: new Lane(name, target, tools) });
    }
  }

  async accept(delivery: Delivery): Promise<"new" | "known"> {
    const routes = [...this.#routes].filter(([, { target }]) => target.from.includes(delivery.source));
    const names = routes.map(([name]) => name);
    const outcome = await this.#store.accept(delivery, names);
    if (outcome === "new") for (const [, { lane }] of routes) lane.look();
    return outcome;
  }

  look(): void {
    for (const { lane } of this.#routes.values()) lane.look();
  }

  async stop(): Promise<void> {
    await Promise.all([...this.#routes.values()].map(({ lane }) => lane.stop()));
  }
}
```
:::

:::solution src/schema.ts
```ts
/** The tables, as a list of steps. A step that has been released is never changed, only followed by another. */
import type { DatabaseSync } from "node:sqlite";

const STEPS = [
  `CREATE TABLE events (
     seq INTEGER PRIMARY KEY,
     source TEXT NOT NULL,
     id TEXT NOT NULL,
     content_type TEXT NOT NULL,
     body BLOB NOT NULL,
     received_at INTEGER NOT NULL,
     UNIQUE (source, id)
   ) STRICT`,

  `CREATE TABLE jobs (
     seq INTEGER PRIMARY KEY,
     event INTEGER NOT NULL REFERENCES events (seq),
     target TEXT NOT NULL,
     state TEXT NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'sent', 'dead')),
     tries INTEGER NOT NULL DEFAULT 0,
     due_at INTEGER NOT NULL,
     problem TEXT,
     UNIQUE (event, target)
   ) STRICT;
   CREATE INDEX jobs_due ON jobs (target, due_at) WHERE state = 'waiting'`,
];

export function migrate(db: DatabaseSync): void {
  const { user_version: done } = db.prepare("PRAGMA user_version").get() as { user_version: number };
  if (done > STEPS.length) throw new Error(`this database is from a newer cinderpost (step ${done})`);
  for (const [i, step] of STEPS.entries()) {
    if (i < done) continue;
    db.exec(`BEGIN IMMEDIATE; ${step}; PRAGMA user_version = ${i + 1}; COMMIT`);
  }
}
```
:::

:::solution src/store.ts
```ts
/** Keeps every event in one SQLite file. What's accepted here survives a crash. */
import { DatabaseSync, type StatementSync } from "node:sqlite";
import type { Next } from "./core/retry.ts";
import type { Delivery } from "./intake.ts";
import { migrate } from "./schema.ts";

export interface EventRow {
  readonly seq: number;
  readonly source: string;
  readonly id: string;
  readonly receivedAt: number;
  readonly bytes: number;
}

/** One event on its way to one target. */
export interface Job {
  readonly seq: number;
  readonly source: string;
  readonly id: string;
  readonly contentType: string;
  readonly body: Buffer;
  readonly tries: number;
}

export interface JobRow {
  readonly target: string;
  readonly state: Next["state"];
  readonly tries: number;
  readonly dueAt: number;
  readonly problem: string | null;
}

interface Change {
  readonly make: () => void;
  readonly failed: (error: unknown) => void;
  readonly done: () => void;
}

export class Store {
  readonly #db: DatabaseSync;
  readonly #insert: StatementSync;
  readonly #insertJob: StatementSync;
  readonly #due: StatementSync;
  readonly #nextDue: StatementSync;
  readonly #finish: StatementSync;
  #changes: Change[] = [];

  constructor(path: string) {
    this.#db = new DatabaseSync(path, { timeout: 5_000 });
    // FULL: a commit is only over when the disk has it, so it also survives a power cut.
    this.#db.exec("PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL");
    migrate(this.#db);
    this.#insert = this.#db.prepare(
      `INSERT INTO events (source, id, content_type, body, received_at) VALUES (?, ?, ?, ?, ?)
       ON CONFLICT (source, id) DO NOTHING`,
    );
    this.#insertJob = this.#db.prepare("INSERT INTO jobs (event, target, due_at) VALUES (?, ?, ?)");
    this.#due = this.#db.prepare(
      `SELECT jobs.seq, source, id, content_type AS contentType, body, tries
       FROM jobs JOIN events ON events.seq = event
       WHERE target = ? AND state = 'waiting' AND due_at <= ? ORDER BY due_at, jobs.seq LIMIT ?`,
    );
    this.#nextDue = this.#db.prepare(
      "SELECT min(due_at) AS at FROM jobs WHERE target = ? AND state = 'waiting' AND due_at > ?",
    );
    this.#finish = this.#db.prepare(
      "UPDATE jobs SET state = ?, tries = tries + 1, due_at = ?, problem = ? WHERE seq = ?",
    );
  }

  /** Keeps the event, together with a job for each target. */
  accept(delivery: Delivery, targets: readonly string[]): Promise<"new" | "known"> {
    const { source, id, contentType, body, receivedAt } = delivery;
    return this.#soon(() => {
      const { changes, lastInsertRowid } = this.#insert.run(source, id, contentType, body, receivedAt);
      if (changes === 0) return "known";
      for (const target of targets) this.#insertJob.run(lastInsertRowid, target, receivedAt);
      return "new";
    });
  }

  /** The jobs that are due, the oldest first, without those that are on their way already. */
  due(target: string, now: number, many: number, busy: Pick<ReadonlySet<number>, "has" | "size">): Job[] {
    const rows = this.#due.all(target, now, many + busy.size) as unknown as Job[];
    return rows.filter((job) => !busy.has(job.seq)).slice(0, many);
  }

  nextDue(target: string, now: number): number | null {
    return (this.#nextDue.get(target, now) as { at: number | null }).at;
  }

  finish(seq: number, next: Next, now: number): Promise<void> {
    const dueAt = next.state === "waiting" ? now + next.pause : now;
    return this.#soon(() => {
      this.#finish.run(next.state, dueAt, next.state === "sent" ? null : next.problem, seq);
    });
  }

  /** Gives an event that's dead a new life, with all its tries. */
  revive(event: number, now: number): number {
    const sql = "UPDATE jobs SET state = 'waiting', tries = 0, due_at = ? WHERE event = ? AND state = 'dead'";
    return Number(this.#db.prepare(sql).run(now, event).changes);
  }

  jobs(event: number): JobRow[] {
    const sql =
      "SELECT target, state, tries, due_at AS dueAt, problem FROM jobs WHERE event = ? ORDER BY seq";
    return this.#db.prepare(sql).all(event) as unknown as JobRow[];
  }

  /** Makes a change, and is fulfilled when it's on the disk. All changes of the same moment share one commit. */
  #soon<T>(change: () => T): Promise<T> {
    return new Promise((resolve, reject) => {
      let result: T;
      this.#changes.push({
        make: () => (result = change()),
        done: () => {
          resolve(result);
        },
        failed: reject,
      });
      if (this.#changes.length === 1) {
        setImmediate(() => {
          this.#commit();
        });
      }
    });
  }

  #commit(): void {
    const group = this.#changes;
    this.#changes = [];
    try {
      this.#together(() => {
        for (const { make } of group) make();
      });
    } catch (error) {
      for (const { failed } of group) failed(error);
      return;
    }
    for (const { done } of group) done();
  }

  /** All of it or nothing. */
  #together(work: () => void): void {
    this.#db.exec("BEGIN IMMEDIATE");
    try {
      work();
      this.#db.exec("COMMIT");
    } catch (error) {
      if (this.#db.isTransaction) this.#db.exec("ROLLBACK");
      throw error;
    }
  }

  latest(many: number): EventRow[] {
    const rows = this.#db.prepare(
      `SELECT seq, source, id, received_at AS receivedAt, length(body) AS bytes
       FROM events ORDER BY seq DESC LIMIT ?`,
    );
    return rows.all(many) as unknown as EventRow[];
  }

  body(seq: number): Buffer | null {
    const row = this.#db.prepare("SELECT body FROM events WHERE seq = ?").get(seq);
    return row ? Buffer.from(row.body as Uint8Array) : null;
  }

  close(): void {
    this.#db.close();
  }
}
```
:::

:::solution lab/receiver.ts
```ts
/** Two targets to try things with: node lab/receiver.ts PORT MODE, where MODE is ok, slow, down or flaky */
import { createServer } from "node:http";

const [port = "9001", mode = "ok"] = process.argv.slice(2);
const seen = new Set<string>();
let calls = 0;

createServer((request, response) => {
  request.resume().on("end", () => {
    calls++;
    const fails = mode === "down" || (mode === "flaky" && Math.random() < 0.3);
    if (!fails && mode !== "slow") seen.add(String(request.headers["webhook-id"]));
    setTimeout(() => response.writeHead(fails ? 503 : 200).end(), mode === "slow" ? 60_000 : 0);
  });
}).listen(Number(port), "127.0.0.1");

setInterval(() => {
  console.log(`${mode} on ${port}: ${calls} calls, ${seen.size} different events`);
}, 5_000);
```
:::

:::solution test/config.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { parseConfig } from "../src/core/config.ts";

const SHOP = { scheme: "standard", secret: "SHOP" };
const ENVIRONMENT = { SHOP: "0123456789abcdef", SHORT: "123" };

test("the secret comes from the environment, and the rest has defaults", () => {
  const config = parseConfig(JSON.stringify({ sources: { shop: SHOP } }), ENVIRONMENT);
  assert.equal(config.port, 8080);
  assert.deepEqual(config.sources.get("shop"), { scheme: "standard", secret: "0123456789abcdef" });
});

const CHAT = { url: "https://chat.example/in", from: ["shop"], secret: "SHOP" };
const wrong: [object, string][] = [
  [{}, "sources should be an object"],
  [
    { sources: {}, prot: 1 },
    'the file has an unknown key "prot". It can have port, database, largestBody, sources, targets',
  ],
  [{ sources: {}, port: 70_000 }, "port should be a whole number from 0 to 65535"],
  [{ sources: { "My Shop": SHOP } }, 'sources: "My Shop" should be a name of small letters, digits and -'],
  [
    { sources: { shop: { ...SHOP, scheme: "md5" } } },
    'sources.shop.scheme is "md5", and it can be github, standard',
  ],
  [
    { sources: { shop: { ...SHOP, secret: "hunter2" } } },
    "sources.shop.secret should be the name of an environment variable, such as SHOP_SECRET",
  ],
  [
    { sources: { shop: { ...SHOP, secret: "SHORT" } } },
    "sources.shop.secret needs SHORT to be set, with 16 characters or more",
  ],
  [
    { sources: {}, targets: { chat: { ...CHAT, url: "chat.example" } } },
    "targets.chat.url should be an address that starts with https:// or http://",
  ],
  [{ sources: {}, targets: { chat: CHAT } }, "targets.chat.from has no such source: shop"],
];
for (const [file, message] of wrong) {
  test(message, () => {
    assert.throws(() => parseConfig(JSON.stringify(file), ENVIRONMENT), { message });
  });
}
```
:::

:::solution test/keep-forever.ts
```ts
/** Keeps events until somebody kills it, and prints the id of each one that's safe. */
import { Store } from "../src/store.ts";
import { delivery } from "./helpers.ts";

const store = new Store(process.argv[2] ?? "");
for (let i = 0; ; i++) {
  const id = `evt-${i}`;
  await store.accept(delivery({ id }), []);
  process.stdout.write(`${id}\n`);
}
```
:::

:::solution test/lane.test.ts
```ts
import assert from "node:assert/strict";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import type { Answer } from "../src/core/retry.ts";
import { Lane } from "../src/lane.ts";
import type { Job } from "../src/store.ts";
import { Store } from "../src/store.ts";
import { delivery, folder } from "./helpers.ts";

const OK: Answer = { status: 200, retryAfter: null };
const DOWN: Answer = { problem: "ECONNREFUSED" };
const TARGET = { url: "http://x/", from: ["shop"], secret: "", atOnce: 2 };

interface Setup {
  readonly store: Store;
  readonly lane: Lane;
  readonly sent: string[]; // the time in seconds, and the id
}

/** A lane with a real database, a pretend target, and a clock that only moves when the test says so. */
function setUp(t: TestContext, answer: (job: Job) => Promise<Answer> | Answer): Setup {
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: 0 });
  const store = new Store(join(folder(t), "a.db"));
  t.after(() => {
    store.close();
  });
  const sent: string[] = [];
  const send = async (_: unknown, job: Job) => {
    sent.push(`${Date.now() / 1000} ${job.id}`);
    return answer(job);
  };
  const lane = new Lane("chat", TARGET, { store, send, log: () => undefined, chance: () => 0.5 });
  return { store, lane, sent };
}

/** Everything that doesn't wait for the clock gets its turn. */
async function settle(): Promise<void> {
  for (let i = 0; i < 6; i++) await new Promise((later) => setImmediate(later));
}

async function pass(t: TestContext, seconds: number, step = 1): Promise<void> {
  for (let s = 0; s < seconds; s += step) {
    t.mock.timers.tick(step * 1000);
    await settle();
  }
}

test("an event goes out once, and never again", async (t) => {
  const { store, lane, sent } = setUp(t, () => OK);
  await store.accept(delivery({ id: "a" }), ["chat"]);
  lane.look();
  await pass(t, 200);
  assert.deepEqual(sent, ["0 a"]);
  assert.equal(store.jobs(1)[0]?.state, "sent");
});

test("two days with a target that's down take a second, and end after ten tries", async (t) => {
  const { store, lane, sent } = setUp(t, () => DOWN);
  await store.accept(delivery({ id: "a" }), ["chat"]);
  lane.look();
  await settle();
  await pass(t, 3 * 86_400, 30);
  const hours = sent.map((s) => Number(s.split(" ")[0]) / 3600);
  assert.equal(sent.length, 10);
  assert.ok(
    (hours.at(-1) ?? 0) > 48 && (hours.at(-1) ?? 0) < 49,
    `the last one was after ${hours.at(-1)} hours`,
  );
  const job = store.jobs(1)[0];
  assert.deepEqual([job?.state, job?.tries, job?.problem], ["dead", 10, "ECONNREFUSED"]);
});

test("never more at once than the target can take, however often we look", async (t) => {
  let open = 0;
  let most = 0;
  const { store, lane, sent } = setUp(t, async () => {
    most = Math.max(most, ++open);
    await settle();
    open--;
    return OK;
  });
  await Promise.all(Array.from({ length: 20 }, (_, i) => store.accept(delivery({ id: `${i}` }), ["chat"])));
  for (let i = 0; i < 10; i++) lane.look();
  for (let i = 0; i < 40; i++) await settle();
  assert.equal(most, 2);
  assert.equal(new Set(sent).size, 20);
  assert.equal(sent.length, 20);
});

test("a hundred events for a target that's down cost only a few calls", async (t) => {
  let up = false;
  const { store, lane, sent } = setUp(t, () => (up ? OK : DOWN));
  await Promise.all(Array.from({ length: 100 }, (_, i) => store.accept(delivery({ id: `${i}` }), ["chat"])));
  lane.look();
  await settle();
  await pass(t, 3600);
  assert.ok(sent.length < 25, `${sent.length} calls`);
  up = true;
  await pass(t, 4 * 3600, 10);
  assert.ok(Array.from({ length: 100 }, (_, i) => store.jobs(i + 1)[0]?.state).every((s) => s === "sent"));
});

test("many failures at the same moment are one trouble, not many", async (t) => {
  let up = false;
  const wide = { ...TARGET, atOnce: 50 };
  const { store, sent } = setUp(t, () => OK);
  const send = async (_: unknown, job: Job) => {
    sent.push(job.id);
    await settle();
    return up ? OK : DOWN;
  };
  await Promise.all(Array.from({ length: 50 }, (_, i) => store.accept(delivery({ id: `${i}` }), ["chat"])));
  new Lane("chat", wide, { store, send, log: () => undefined, chance: () => 0.5 }).look();
  await settle();
  await settle();
  assert.equal(sent.length, 50);
  up = true;
  await pass(t, 10, 0.1);
  const again = sent.slice(50);
  assert.ok(again.length > 40, `after ten seconds, ${again.length} have gone out again`);
});

test("an event that was given up can be revived", async (t) => {
  let up = false;
  const { store, lane, sent } = setUp(t, () => (up ? OK : { status: 410, retryAfter: null }));
  await store.accept(delivery({ id: "a" }), ["chat"]);
  lane.look();
  await settle();
  assert.equal(store.jobs(1)[0]?.state, "dead");
  up = true;
  assert.equal(store.revive(1, Date.now()), 1);
  await pass(t, 61); // nobody calls look(), so the lane finds it by itself
  assert.equal(sent.length, 2);
  assert.equal(store.jobs(1)[0]?.state, "sent");
  assert.equal(store.revive(1, Date.now()), 0);
});

test("when the result can't be written down, the lane doesn't go mad", async (t) => {
  const { store, sent } = setUp(t, () => OK);
  await store.accept(delivery({ id: "a" }), ["chat"]);
  const full = {
    due: store.due.bind(store),
    nextDue: store.nextDue.bind(store),
    finish: () => Promise.reject(new Error("disk full")),
  };
  const logged: string[] = [];
  const send = (_: unknown, job: Job) => {
    sent.push(job.id);
    return Promise.resolve(OK);
  };
  new Lane("chat", TARGET, { store: full, send, log: (event) => logged.push(event) }).look();
  await settle();
  await pass(t, 60);
  assert.ok(sent.length >= 10 && sent.length <= 13, `${sent.length} tries in a minute`);
  assert.equal(logged[0], "bug");
});
```
:::

:::solution test/post-office.test.ts
```ts
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { PostOffice } from "../src/post-office.ts";
import { Store } from "../src/store.ts";
import { delivery, folder } from "./helpers.ts";

test("an event goes to those who want it, and only once", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  t.after(() => {
    store.close();
  });
  const sent: string[] = [];
  const target = (url: string, ...from: string[]) => ({ url, from, secret: "", atOnce: 5 });
  const targets = new Map([
    ["books", target("http://books/", "shop")],
    ["chat", target("http://chat/", "shop", "github")],
  ]);
  const office = new PostOffice(targets, {
    store,
    log: () => undefined,
    send: ({ url }, job) => {
      sent.push(`${job.id} to ${url}`);
      return Promise.resolve({ status: 200, retryAfter: null });
    },
  });
  await office.accept(delivery({ id: "a", source: "shop" }));
  await office.accept(delivery({ id: "a", source: "shop" }));
  await office.accept(delivery({ id: "b", source: "github" }));
  assert.deepEqual(sent, ["a to http://books/", "a to http://chat/", "b to http://chat/"]);
  await office.stop();
  assert.deepEqual(
    [1, 2].flatMap((seq) => store.jobs(seq).map((job) => job.state)),
    ["sent", "sent", "sent"],
  );
});
```
:::

:::solution test/retry.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { type Answer, next, rest } from "../src/core/retry.ts";

const status = (status: number, retryAfter: string | null = null): Answer => ({ status, retryAfter });

test("200 and 204 mean that it arrived", () => {
  assert.deepEqual(next(status(200), 1, 0), { state: "sent" });
  assert.deepEqual(next(status(204), 1, 0), { state: "sent" });
});

test("a redirect, an error and silence get another try", () => {
  assert.deepEqual(next(status(302), 1, 0.5), { state: "waiting", problem: "it answered 302", pause: 5_000 });
  assert.deepEqual(next(status(503), 2, 0.5), {
    state: "waiting",
    problem: "it answered 503",
    pause: 30_000,
  });
  assert.equal(next({ problem: "ECONNREFUSED" }, 3, 0.5).state, "waiting");
});

test("410 is over at once, and everything else after ten tries", () => {
  assert.deepEqual(next(status(410), 1, 0), { state: "dead", problem: "it answered 410" });
  assert.equal(next(status(500), 9, 0).state, "waiting");
  assert.equal(next(status(500), 10, 0).state, "dead");
});

const pauses: [string, string | null, number, number][] = [
  ["the earliest", null, 0, 3_750],
  ["the latest", null, 1, 6_250],
  ["what the target asks for", "120", 0, 120_000],
  ["never sooner than usual", "1", 0, 3_750],
  ["never longer than an hour", "999999999", 0, 3_600_000],
  ["a text that isn't seconds", "soon", 0, 3_750],
];
for (const [name, retryAfter, chance, pause] of pauses) {
  test(`the pause: ${name}`, () => {
    const result = next(status(503, retryAfter), 1, chance);
    assert.ok(result.state === "waiting");
    assert.equal(result.pause, pause);
  });
}

test("a target rests after five failures in a row, and longer each time, up to five minutes", () => {
  assert.deepEqual([0, 4, 5, 6, 7, 50].map(rest), [0, 0, 5_000, 10_000, 20_000, 300_000]);
});
```
:::

:::solution test/send.test.ts
```ts
import assert from "node:assert/strict";
import { once } from "node:events";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { buffer } from "node:stream/consumers";
import { test, type TestContext } from "node:test";
import { verify } from "../src/core/signature.ts";
import { send } from "../src/send.ts";
import { SECRET } from "./helpers.ts";

type Reply = (request: IncomingMessage, response: ServerResponse) => unknown;

async function targetOf(t: TestContext, reply: Reply) {
  const server = createServer((request, response) => void reply(request, response)).listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => {
    server.close();
    server.closeAllConnections();
  });
  const url = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
  return { url, from: [], secret: SECRET, atOnce: 1 };
}

const JOB = { seq: 1, source: "shop", id: "a", contentType: "text/x", body: Buffer.from([0, 255]), tries: 0 };

test("the target can check who sent it, and the id stays the same", async (t) => {
  const ids = new Set<string>();
  const target = await targetOf(t, async (request, response) => {
    const verdict = verify(
      { scheme: "standard", secret: SECRET },
      request.headers,
      await buffer(request),
      Date.now(),
    );
    if (verdict.ok) ids.add(verdict.id);
    assert.equal(request.headers["content-type"], "text/x");
    response.writeHead(verdict.ok ? 200 : 401).end();
  });
  assert.deepEqual(await send(target, JOB), { status: 200, retryAfter: null });
  assert.deepEqual(await send(target, JOB), { status: 200, retryAfter: null });
  assert.equal(ids.size, 1);
});

test("a redirect isn't followed", async (t) => {
  const target = await targetOf(t, (_, response) =>
    response.writeHead(307, { location: "http://127.0.0.1:1/", "retry-after": "7" }).end(),
  );
  assert.deepEqual(await send(target, JOB), { status: 307, retryAfter: "7" });
});

test("nobody's there", async () => {
  const target = { url: "http://127.0.0.1:1/", from: [], secret: SECRET, atOnce: 1 };
  assert.match(JSON.stringify(await send(target, JOB)), /ECONNREFUSED|bad port/);
});
```
:::

:::solution test/store.test.ts
```ts
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";
import { Store } from "../src/store.ts";
import { delivery, folder } from "./helpers.ts";

test("an event is kept with every byte, and the second time it's known", async (t) => {
  const path = join(folder(t), "a.db");
  const store = new Store(path);
  const body = Buffer.from([0, 255, 10]);
  assert.equal(await store.accept(delivery({ id: "a", body }), []), "new");
  assert.equal(await store.accept(delivery({ id: "a" }), []), "known");
  assert.equal(await store.accept(delivery({ id: "a", source: "github" }), []), "new"); // ids are per source
  store.close();
  const again = new Store(path);
  assert.deepEqual(again.body(1), body);
  assert.equal(again.latest(10).length, 2);
  again.close();
});

test("the same event twice in one group is new only once", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  const outcomes = await Promise.all([store.accept(delivery(), []), store.accept(delivery(), [])]);
  assert.deepEqual(outcomes, ["new", "known"]);
  store.close();
});

test("if the group can't be kept, nobody is told that it was", async (t) => {
  const path = join(folder(t), "a.db");
  const store = new Store(path);
  const other = new DatabaseSync(path);
  other.exec(
    "CREATE TRIGGER t BEFORE INSERT ON events WHEN new.id = 'bad' BEGIN SELECT RAISE(ABORT, 'no'); END",
  );
  const outcomes = await Promise.allSettled(
    ["a", "bad", "c"].map((id) => store.accept(delivery({ id }), [])),
  );
  assert.deepEqual(
    outcomes.map((o) => o.status),
    ["rejected", "rejected", "rejected"],
  );
  assert.deepEqual(store.latest(10), []);
  assert.equal(await store.accept(delivery({ id: "c" }), []), "new"); // and it goes on working
  other.close();
  store.close();
});

test("a database from a newer version isn't touched", (t) => {
  const path = join(folder(t), "a.db");
  const db = new DatabaseSync(path);
  db.exec("PRAGMA user_version = 99");
  db.close();
  assert.throws(() => new Store(path), /newer cinderpost/);
});

test("what was taken is there after kill -9", async (t) => {
  const path = join(folder(t), "a.db");
  const child = spawn(process.execPath, [join(import.meta.dirname, "keep-forever.ts"), path]);
  let out = "";
  for await (const part of child.stdout) {
    out += String(part);
    if (out.split("\n").length > 300) break;
  }
  child.kill("SIGKILL");
  await once(child, "exit");
  const taken = out.split("\n").slice(0, -1);
  const store = new Store(path);
  const kept = new Set(store.latest(1_000_000).map((e) => e.id));
  store.close();
  assert.ok(taken.length >= 300);
  assert.deepEqual(
    taken.filter((id) => !kept.has(id)),
    [],
  );
});
```
:::

`accept` in the store now gets the names of the targets, so some tests got `[]` or `["chat"]` as well. The two targets need secrets too: `BOOKS_SECRET` and `CHAT_SECRET`. For trying things out, `node lab/receiver.ts 9001 ok` and `node lab/receiver.ts 9002 slow` play the targets.

## Self-check

> [!CHECK]
> - Why does each target have a lane of its own?
> - What happens to a delivery that's on its way when the program crashes?
> - Why is it good that `look()` can be called at any time?
> - What tells you more after a rest: nine failures from before, or one from after?

## Checkpoint

Everything gets where it should, even if it takes two days. So far, we've written the targets into the config ourselves. Next, others may do that, and this is more dangerous than it sounds: [F2.4: Where strangers point](/tracks/javascript-full-scale/f2-4-where-strangers-point).

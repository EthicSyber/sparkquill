---
title: "F2.5: What's it doing?"
group: "Level 2: Running (cinderpost)"
summary: Measure a running service - counters, histograms and one number that matters most, find a memory leak by comparing two heap snapshots, and delete old data without anybody noticing.
decks: [web-dev]
tags: [javascript, web, troubleshooting]
---
## What you'll build

After 20,000 events, with one target that says no to every third request:

```text
$ curl -H "authorization: Bearer $OFFICE_TOKEN" localhost:8081/metrics
cinderpost_taken_total{source="shop",outcome="new"} 20000
cinderpost_refused_total{status="404"} 3000
cinderpost_tries_total{target="books",outcome="sent"} 4328
cinderpost_tries_total{target="chat",outcome="sent"} 3000
cinderpost_tries_total{target="chat",outcome="waiting"} 1351
cinderpost_waiting{target="books"} 15672
cinderpost_waiting{target="chat"} 17000
cinderpost_oldest_waiting_seconds{target="books"} 2.807
cinderpost_oldest_waiting_seconds{target="chat"} 3.397
...
```

This is the form that **Prometheus** reads, a program that asks every few seconds, keeps the numbers and draws curves.

## What you'll learn

- Counters, gauges and histograms, and what each is for
- The one number that tells you whether all is well
- How monitoring itself can kill a service
- **Heap snapshots**: finding what's growing
- The event loop: what blocks it, and how to measure that
- Deleting 200,000 rows without a pause

## Step 1: count what's logged

Everything interesting already goes through `log`: taken, refused, sent, waiting, dead. So nobody has to learn about metrics. We just listen in:

```ts
readonly log: Log = (event, details = {}) => {
  const label = (name: string) => String(details[name]);
  if (event === "taken") this.#taken.add({ source: label("source"), outcome: label("outcome") });
  else if (event === "refused") this.#refused.add({ status: label("status") });
  else if (event === "sent" || event === "waiting" || event === "dead") {
    this.#tries.add({ target: label("target"), outcome: event });
    if (typeof details.took === "number") this.#took.add({ target: label("target") }, details.took / 1000);
  } else if (event === "bug") this.#bugs.add({});
};

text(now: number): string {
  const backlog = this.#store.backlog();
  const memory = process.memoryUsage();
  const slowest = this.#heartbeat.take() / 1000; // since somebody asked the last time
  return [
    ...this.#taken.lines(),
    ...this.#refused.lines(),
    ...this.#tries.lines(),
    ...this.#bugs.lines(),
    ...this.#took.lines(),
    ...gauge(
      "cinderpost_waiting",
      backlog.map(({ target, waiting }) => [{ target }, waiting]),
    ),
    ...gauge(
      "cinderpost_oldest_waiting_seconds",
      backlog.map(({ target, oldest }) => [{ target }, Math.max(0, now - oldest) / 1000]),
    ),
    ...gauge("cinderpost_loop_delay_max_seconds", [[{}, slowest]]),
    ...gauge("cinderpost_heap_bytes", [[{}, memory.heapUsed]]),
    ...gauge("cinderpost_memory_bytes", [[{}, memory.rss]]),
    "",
  ].join("\n");
}
```

Three kinds of numbers:

| Kind | Example | Good for |
|---|---|---|
| **Counter**: only goes up | events taken | how many per minute? Prometheus calculates the difference |
| **Gauge**: goes up and down | jobs waiting | how is it right now? |
| **Histogram**: counts in classes | how long a try took | how slow are the slow ones? |

Why not simply the average time? If 99 requests take 10 ms and one takes 10 seconds, the average is 110 ms. That's a number that nobody has experienced. The histogram says: 99 under 50 ms, 1 over 5 seconds.

**The most important line is `cinderpost_oldest_waiting_seconds`.** `waiting` can be 15,000 and all is well, after a rush. Or it can be 3, and these three have been waiting since yesterday. The age of the oldest one tells you in both cases what the people out there notice. If you only want one alarm, take this one.

## Break it: helpful numbers

Somebody would like to know which addresses are asked for the most. That's one more line:

```ts
/** cinderpost, with one line more: it counts the requests for each address. */
import { readFileSync } from "node:fs";
import { parseConfig } from "../src/core/config.ts";
import { createIntake } from "../src/intake.ts";

class RequestCount {
  readonly path: string;
  count = 0;
  constructor(path: string) {
    this.path = path;
  }
}
const perPath = new Map<string, RequestCount>();

const config = parseConfig(readFileSync("cinderpost.json", "utf8"), process.env);
const inbox = { accept: () => Promise.resolve("new" as const) };
createIntake(config, inbox, () => undefined)
  .on("request", (request) => {
    const path = request.url ?? "";
    const known = perPath.get(path) ?? new RequestCount(path);
    known.count++;
    perPath.set(path, known);
  })
  .listen(8080, "127.0.0.1");

setInterval(() => {
  console.log(`${Math.round(process.memoryUsage().heapUsed / 1e6)} MB, ${perPath.size} addresses`);
}, 5_000);
```

At every open port, programs come by that try things: `/wp-admin/`, `/.env`, `/backup.zip`. `lab/strangers.ts` plays them:

```text
$ node lab/strangers.ts 100000
100000 requests for nothing
```

```text
23 MB, 57944 addresses
30 MB, 100000 addresses
```

Every request gets a 404, as it should. But each address stays in the `Map`, **forever**. After a few weeks, the service is out of memory. And it's worse than that: strangers decide how fast.

This is the most common leak in services: a `Map` that somebody puts things into and nobody takes anything out of.

## Step 2: find out what's growing

You usually don't know the line. You only see a curve that goes up. Node can write down everything that's in its memory, a **heap snapshot**, and a signal is enough to ask for it:

```bash
node --heapsnapshot-signal=SIGUSR2 lab/leaky.ts
kill -USR2 <pid>      # a first one, and a second one after some traffic
```

One snapshot tells you what's large. **Two** tell you what's growing. You can compare them in Chrome's developer tools. But the file is only JSON, so we can do it ourselves:

```ts
/** What's in the second heap snapshot that wasn't in the first? node lab/heap-diff.ts FIRST SECOND */
import { readFileSync } from "node:fs";

interface Snapshot {
  readonly snapshot: { readonly meta: { node_fields: string[]; node_types: [string[]] } };
  readonly nodes: number[]; // all fields of all objects, one after the other
  readonly strings: string[];
}

/** For each kind of object: how many there are, and how many bytes they take. */
function kinds(file: string): Map<string, { count: number; bytes: number }> {
  const { snapshot, nodes, strings } = JSON.parse(readFileSync(file, "utf8")) as Snapshot;
  const { node_fields: fields, node_types: types } = snapshot.meta;
  const [type, name, size] = ["type", "name", "self_size"].map((field) => fields.indexOf(field));
  const found = new Map<string, { count: number; bytes: number }>();
  for (let at = 0; at < nodes.length; at += fields.length) {
    const read = (field = 0) => nodes[at + field] ?? 0;
    const kind = types[0][read(type)] ?? "";
    const key = kind === "object" ? (strings[read(name)] ?? "") : `(${kind})`;
    const one = found.get(key) ?? { count: 0, bytes: 0 };
    one.count++;
    one.bytes += read(size);
    found.set(key, one);
  }
  return found;
}

const [first = "", second = ""] = process.argv.slice(2);
const before = kinds(first);
const grown = [...kinds(second)].map(([kind, { count, bytes }]) => ({
  kind,
  "more of them": count - (before.get(kind)?.count ?? 0),
  "more bytes": bytes - (before.get(kind)?.bytes ?? 0),
}));
console.table(grown.sort((a, b) => b["more bytes"] - a["more bytes"]).slice(0, 5));
```

`nodes` is a long list of numbers: a few for each object, always in the same order. `meta` says what the order is. That's how you write down a million small things without a million small objects.

```text
$ node lab/heap-diff.ts Heap...001.heapsnapshot Heap...002.heapsnapshot
┌─────────┬────────────────┬──────────────┬────────────┐
│ (index) │ kind           │ more of them │ more bytes │
├─────────┼────────────────┼──────────────┼────────────┤
│ 0       │ '(string)'     │ 100193       │ 13492640   │
│ 1       │ 'RequestCount' │ 99000        │ 3960000    │
│ 2       │ '(array)'      │ -3           │ 3640736    │
│ 3       │ '(code)'       │ 230          │ 66088      │
│ 4       │ '(hidden)'     │ 36           │ 23744      │
└─────────┴────────────────┴──────────────┴────────────┘
```

99,000 more requests, and exactly 99,000 more `RequestCount`. That's the culprit, with its name.

> [!TIP]
> This only works so nicely because it's a class with a name. A plain `{ path, count }` would be one `Object` among thousands. For things that there are many of, a small class pays off.

> [!WARNING]
> A snapshot has **everything** that's in memory, secrets and events of customers too. While it's being written, the service stands still. Don't send the file to anybody, and delete it afterwards.

The cure is in our own metrics: only labels that we know ourselves, such as the names of our targets. And in case somebody forgets that one day, there's a limit:

```ts
/** Every new combination of labels is kept forever. So there's a limit, whatever happens. */
const MOST_SERIES = 1_000;
const OTHER = "other";

class Series<T> {
  readonly #values = new Map<string, T>();
  readonly #empty: () => T;
  constructor(empty: () => T) {
    this.#empty = empty;
  }

  change(labels: Labels, how: (old: T) => T): void {
    let key = written(labels);
    if (!this.#values.has(key) && this.#values.size >= MOST_SERIES) {
      key = written(Object.fromEntries(Object.keys(labels).map((name) => [name, OTHER])));
    }
    this.#values.set(key, how(this.#values.get(key) ?? this.#empty()));
  }
```

## Step 3: is anybody getting a turn?

JavaScript does one thing at a time. While a piece of code runs, no request is read and no alarm rings. If something takes a second, everybody waits for a second, and no error tells you.

Node has a tool for this, `monitorEventLoopDelay`. I used it at first. Then I deleted 200,000 rows in one go, and it said that nobody had to wait longer than **1 ms**. That couldn't be true, so I tested the tool. I blocked everything for 500 ms, in two different places:

```text
             in a timer    in setImmediate
Node 24      501 ms        500 ms
Node 26      501 ms          1 ms
```

On Node 26, it doesn't notice what happens in `setImmediate`. And that's exactly where our store writes. So here's one of our own, in twenty lines:

```ts
/** Measures how long the program had no time for anything else. */
const BEAT = 20;

export class Heartbeat {
  #slowest = 0;
  #expected = performance.now() + BEAT;
  readonly #timer = setInterval(() => {
    this.#look();
  }, BEAT).unref(); // measuring alone is no reason to stay

  /** The longest delay in milliseconds since the last call. */
  take(): number {
    this.#look(); // a delay that isn't over yet counts too
    const slowest = this.#slowest;
    this.#slowest = 0;
    return slowest;
  }

  #look(): void {
    const now = performance.now();
    this.#slowest = Math.max(this.#slowest, now - this.#expected);
    this.#expected = now + BEAT;
  }

  stop(): void {
    clearInterval(this.#timer);
  }
}
```

It wants to be called every 20 ms. If it's late, somebody was in the way, no matter who and where.

> [!NOTE]
> **Measure your measuring tool.** Before you trust a number that says "all is well", cause the problem on purpose, and see if the number goes up. This goes for alarms too: one that has never rung may not be connected.

## Step 4: forget

Events are kept for 30 days. After that, they have to go, or the disk is full one day. The obvious way is one line of SQL, and it does what it should:

```text
$ node lab/forget.ts all
1.1 s, and nobody had to wait longer than 1119 ms
$ node lab/forget.ts bites
3.4 s, and nobody had to wait longer than 7 ms
```

`bites` deletes 500 at a time and lets everybody else have a turn in between. All in all it takes **three times as long**, and nobody notices it. In a service, that's the better deal nearly always: it doesn't matter when the clean-up is done. It matters that nobody has to wait for it.

```ts
/** Runs until it's told to stop. */
export async function clean(
  store: Pick<Store, "forget">,
  keepDays: number,
  log: Log,
  stop: AbortSignal,
): Promise<void> {
  let forgotten = 0;
  while (!stop.aborted) {
    const bite = await store.forget(Date.now() - keepDays * 24 * HOUR, BITE);
    forgotten += bite;
    const done = bite < BITE;
    if (done && forgotten > 0) {
      log("forgotten", { events: forgotten });
      forgotten = 0;
    }
    // Between two bites, the others have their turn. The only way that this fails is being told to stop.
    await pause(done ? HOUR : 5, undefined, { signal: stop }).catch(() => undefined);
  }
}
```

What hasn't been delivered yet stays, no matter how old it is. And don't be surprised that the file doesn't get smaller afterwards: SQLite keeps the free space and uses it for the next events.

```text
$ npm run check
...
ℹ tests 117
ℹ pass 117
```

## Practice

**1.** Which of these should wake somebody at night? (a) The memory is at 80%. (b) The oldest waiting event for `books` is 20 minutes old. (c) 3,000 requests were refused with 404 in one hour.

:::answer
Only (b), and maybe not even that at 20 minutes, since nothing is lost for two days. (a) may be normal for this program. (c) is the internet. An alarm should mean that somebody out there notices something **and** that you can do something about it. If it rings for less, nobody gets up any more after a week.
:::

**2.** The people who wanted to know the most popular addresses still want to. Write a `Map` that never has more than a fixed number of entries, and that forgets what hasn't been used for the longest time.

:::hint
A `Map` remembers the order in which its keys were added. Deleting a key and adding it again moves it to the end.
:::

:::solution
```ts
class Recent<K, V> {
  readonly #entries = new Map<K, V>();
  readonly #most: number;
  constructor(most: number) {
    this.#most = most;
  }

  get(key: K): V | undefined {
    const value = this.#entries.get(key);
    if (value !== undefined) this.set(key, value); // now it's the youngest again
    return value;
  }

  set(key: K, value: V): void {
    this.#entries.delete(key);
    this.#entries.set(key, value);
    if (this.#entries.size > this.#most) {
      const [oldest] = this.#entries.keys();
      this.#entries.delete(oldest as K);
    }
  }
}
```

This is called an LRU cache (least recently used). It's not exact for counting, since something popular could be thrown out and start again at 1. For "what's going on right now?" it's good enough.
:::

**3.** Why does `text()` start the measurement of the slowest moment again each time?

:::answer
Otherwise, one bad moment on Monday would be there until the next restart, and you wouldn't see whether today is fine. This way, each value belongs to the time since the last question. The price: only one program should ask. If two do, each sees only half of it.
:::

## The files

:::solution src/core/config.ts
```ts
/** What cinderpost should do, read from cinderpost.json. Secrets are only named there, never written. */
import { SCHEMES } from "./signature.ts";
import {
  between,
  dictionary,
  type Infer,
  list,
  maybe,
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

/** For the fields that a file can't decide. */
function always<T>(answer: T): Shape<T> {
  return (value, where) => {
    if (value !== undefined) throw new ShapeError(where, "can't be set here");
    return answer;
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
    keepDays: optional(between(3, 3650), 30), // a day more than all the tries together, at least
    sources: dictionary(name, object({ scheme: oneOf(...SCHEMES), secret: secretFrom(environment) })),
    targets: optional(
      dictionary(
        name,
        object({
          url: address,
          from: list(name), // the sources whose events it gets
          secret: secretFrom(environment),
          atOnce: optional(between(1, 100), 5),
          trusted: always(true),
        }),
      ),
      new Map(),
    ),
    office: maybe(object({ port: between(0, 65535), token: secretFrom(environment) })),
  });

export type Config = Infer<ReturnType<typeof config>>;
export type Source = Config["sources"] extends Map<string, infer S> ? S : never;

export interface Target {
  readonly url: string;
  readonly from: readonly string[];
  readonly secret: string;
  readonly atOnce: number;
  /** Written into the config by us. Everybody else's targets have to be out on the internet. */
  readonly trusted: boolean;
}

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

/** What a stranger sends to register a target. The secret is ours to choose. */
const registration = object({
  url: (value, where) => {
    const url = new URL(address(value, where));
    if (url.protocol !== "https:") throw new ShapeError(where, "should start with https://");
    if (url.username !== "" || url.password !== "")
      throw new ShapeError(where, "can't have a password in it");
    return url.href;
  },
  from: list(name),
});

export function parseRegistration(json: string, sources: ReadonlyMap<string, unknown>) {
  const read = parseJson(json, registration);
  const missing = read.from.find((source) => !sources.has(source));
  if (missing !== undefined) throw new ShapeError("from", `has no such source: ${missing}`);
  return read;
}
```
:::

:::solution src/core/metrics.ts
```ts
/** Numbers about the service, in the text form that Prometheus reads. */
export type Labels = Readonly<Record<string, string>>;

/** Every new combination of labels is kept forever. So there's a limit, whatever happens. */
const MOST_SERIES = 1_000;
const OTHER = "other";

class Series<T> {
  readonly #values = new Map<string, T>();
  readonly #empty: () => T;
  constructor(empty: () => T) {
    this.#empty = empty;
  }

  change(labels: Labels, how: (old: T) => T): void {
    let key = written(labels);
    if (!this.#values.has(key) && this.#values.size >= MOST_SERIES) {
      key = written(Object.fromEntries(Object.keys(labels).map((name) => [name, OTHER])));
    }
    this.#values.set(key, how(this.#values.get(key) ?? this.#empty()));
  }

  [Symbol.iterator]() {
    return this.#values.entries();
  }
}

/** Something that only goes up, such as the events so far. */
export class Counter {
  readonly #series = new Series(() => 0);
  readonly #name: string;
  constructor(name: string) {
    this.#name = name;
  }
  add(labels: Labels): void {
    this.#series.change(labels, (old) => old + 1);
  }
  lines(): string[] {
    const lines = [...this.#series].map(([labels, value]) => `${this.#name}${braces(labels)} ${value}`);
    return [`# TYPE ${this.#name} counter`, ...lines];
  }
}

/** How long something took: for each limit, how many were at most that slow. */
export class Histogram {
  readonly #series: Series<{ readonly under: readonly number[]; readonly sum: number }>;
  readonly #name: string;
  readonly #limits: readonly number[];
  constructor(name: string, limits: readonly number[]) {
    this.#name = name;
    this.#limits = [...limits, Infinity];
    this.#series = new Series(() => ({ under: this.#limits.map(() => 0), sum: 0 }));
  }
  add(labels: Labels, value: number): void {
    this.#series.change(labels, ({ under, sum }) => ({
      under: under.map((n, i) => (value <= (this.#limits[i] ?? 0) ? n + 1 : n)),
      sum: sum + value,
    }));
  }
  lines(): string[] {
    const lines = [...this.#series].flatMap(([labels, { under, sum }]) => [
      ...under.map((n, i) => {
        const le = `le="${this.#limits[i] === Infinity ? "+Inf" : this.#limits[i]}"`;
        return `${this.#name}_bucket${braces(labels === "" ? le : `${labels},${le}`)} ${n}`;
      }),
      `${this.#name}_sum${braces(labels)} ${Number(sum.toFixed(6))}`,
      `${this.#name}_count${braces(labels)} ${under.at(-1) ?? 0}`,
    ]);
    return [`# TYPE ${this.#name} histogram`, ...lines];
  }
}

/** Something that goes up and down, and is only looked at when somebody asks. */
export function gauge(name: string, values: Iterable<readonly [Labels, number]>): string[] {
  return [
    `# TYPE ${name} gauge`,
    ...[...values].map(([labels, value]) => `${name}${braces(written(labels))} ${value}`),
  ];
}

function braces(labels: string): string {
  return labels === "" ? "" : `{${labels}}`;
}

function written(labels: Labels): string {
  const escape = (value: string) => value.replace(/[\\"\n]/g, (c) => (c === "\n" ? "\\n" : `\\${c}`));
  return Object.entries(labels)
    .map(([name, value]) => `${name}="${escape(value)}"`)
    .join(",");
}
```
:::

:::solution src/cleaner.ts
```ts
/** Forgets old events, in small bites, so that nobody has to wait for it. */
import { setTimeout as pause } from "node:timers/promises";
import type { Log } from "./log.ts";
import type { Store } from "./store.ts";

const HOUR = 3_600_000;
const BITE = 500;

/** Runs until it's told to stop. */
export async function clean(
  store: Pick<Store, "forget">,
  keepDays: number,
  log: Log,
  stop: AbortSignal,
): Promise<void> {
  let forgotten = 0;
  while (!stop.aborted) {
    const bite = await store.forget(Date.now() - keepDays * 24 * HOUR, BITE);
    forgotten += bite;
    const done = bite < BITE;
    if (done && forgotten > 0) {
      log("forgotten", { events: forgotten });
      forgotten = 0;
    }
    // Between two bites, the others have their turn. The only way that this fails is being told to stop.
    await pause(done ? HOUR : 5, undefined, { signal: stop }).catch(() => undefined);
  }
}
```
:::

:::solution src/intake.ts
```ts
/** The front door: takes webhooks from the network, and lets nobody hold it open. */
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { readBody, Refusal } from "./body.ts";
import type { Config } from "./core/config.ts";
import { verify } from "./core/signature.ts";
import type { Log } from "./log.ts";

export interface Delivery {
  readonly source: string;
  readonly id: string; // chosen by the sender, and the same when it sends the event again
  readonly contentType: string;
  readonly body: Buffer;
  readonly receivedAt: number;
}

/** Where deliveries go. When the promise is fulfilled, the delivery is safe. */
export interface Inbox {
  accept(delivery: Delivery): Promise<"new" | "known">;
}

export interface Patience {
  readonly headers: number; // for all headers
  readonly request: number; // for the whole request
  readonly check: number; // how often Node looks for requests that took too long
}

export const PATIENCE: Patience = { headers: 5_000, request: 15_000, check: 1_000 };

export function createIntake(
  config: Pick<Config, "sources" | "largestBody">,
  inbox: Inbox,
  log: Log,
  patience = PATIENCE,
): Server {
  const server = createServer(
    {
      headersTimeout: patience.headers,
      requestTimeout: patience.request,
      connectionsCheckingInterval: patience.check,
    },
    (request, response) => {
      void handle(request, response);
    },
  );
  server.maxConnections = 250; // at a megabyte each, all of them together still fit into memory
  return server;

  async function handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
    try {
      await take(request);
      answer(response, 202, "taken");
    } catch (error) {
      if (request.destroyed && !request.complete) return; // they hung up: nobody's left to answer
      if (error instanceof Refusal) {
        const { status, message: problem } = error;
        log("refused", { status, problem, from: request.socket.remoteAddress });
      } else log("bug", { error: error instanceof Error ? error.stack : error });
      const refusal = error instanceof Refusal ? error : new Refusal(500, "that's our fault");
      if (!request.complete) response.setHeader("connection", "close"); // the rest of the body can stay there
      answer(response, refusal.status, refusal.message);
    }
  }

  async function take(request: IncomingMessage): Promise<void> {
    const name = /^\/in\/([a-z0-9-]+)$/.exec(request.url ?? "")?.[1];
    const source = name === undefined ? undefined : config.sources.get(name);
    if (name === undefined || source === undefined) throw new Refusal(404, "there's nothing here");
    if (request.method !== "POST") throw new Refusal(405, "send it with POST");
    const body = await readBody(request, config.largestBody);
    const verdict = verify(source, request.headers, body, Date.now());
    if (!verdict.ok) throw new Refusal(401, verdict.problem);
    const contentType = request.headers["content-type"] ?? "application/octet-stream";
    const delivery = { source: name, id: verdict.id, contentType, body, receivedAt: Date.now() };
    const outcome = await inbox.accept(delivery);
    log("taken", { source: name, id: verdict.id, bytes: body.length, outcome });
  }
}

export function answer(response: ServerResponse, status: number, message: string): void {
  response.writeHead(status, { "content-type": "text/plain; charset=utf-8" }).end(`${message}\n`);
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
      const answer = await send(this.#target, job);
      const took = Date.now() - started;
      const result = next(answer, job.tries + 1, chance());
      await store.finish(job.seq, result, Date.now());
      this.#count(result.state === "sent", started);
      log(result.state, {
        target: this.#name,
        source: job.source,
        id: job.id,
        try: job.tries + 1,
        took,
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
import type { AddressInfo, Server } from "node:net";
import { parseArgs } from "node:util";
import { type Config, parseConfig } from "./core/config.ts";
import { ShapeError } from "./core/shape.ts";
import { clean } from "./cleaner.ts";
import { createIntake } from "./intake.ts";
import { type Log, toStdout } from "./log.ts";
import { createOffice } from "./office.ts";
import { PostOffice } from "./post-office.ts";
import { createSend } from "./send.ts";
import { Store } from "./store.ts";
import { Watch } from "./watch.ts";

const HELP = `cinderpost serve        take in webhooks, and hand them on
cinderpost list         the latest events, and how far they are
cinderpost show SEQ     the body of one event, byte for byte
cinderpost retry SEQ    send an event again that was given up

  --config FILE   another file than cinderpost.json
  --last N        how many events to list, 20 if you don't say`;

class UsageError extends Error {}

async function serve(config: Config): Promise<void> {
  const store = new Store(config.database);
  const watch = new Watch(store);
  const log: Log = (event, details) => {
    toStdout(event, details);
    watch.log(event, details);
  };
  const post = new PostOffice(config.targets, { store, send: createSend(), log });
  const intake = createIntake(config, post, log);
  const openOffice = (token: string) =>
    createOffice(token, config.sources, post, () => watch.text(Date.now()), log);
  // The port is also a lock: a second cinderpost fails here, before it has sent anything twice.
  const port = await listen(intake, config.port);
  const officePort = config.office && (await listen(openOffice(config.office.token), config.office.port));
  log("ready", {
    port,
    officePort,
    sources: [...config.sources.keys()],
    targets: [...post.targets.keys()],
  });
  post.look(); // what was left when we stopped
  void clean(store, config.keepDays, log, new AbortController().signal);
}

async function listen(server: Server, port: number): Promise<number> {
  server.listen(port, "127.0.0.1");
  await once(server, "listening");
  return (server.address() as AddressInfo).port;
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

:::solution src/office.ts
```ts
/** The back office: where people with the token register targets and see how it's going. It's never open to the internet. */
import { createHash, randomBytes, timingSafeEqual } from "node:crypto";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { readBody, Refusal } from "./body.ts";
import { parseRegistration, type Target } from "./core/config.ts";
import { ShapeError } from "./core/shape.ts";
import { answer } from "./intake.ts";
import type { Log } from "./log.ts";
import type { PostOffice } from "./post-office.ts";

export function createOffice(
  token: string,
  sources: ReadonlyMap<string, unknown>,
  post: Pick<PostOffice, "targets" | "add" | "remove">,
  metrics: () => string,
  log: Log,
): Server {
  return createServer((request, response) => {
    handle(request, response).catch((error: unknown) => {
      if (error instanceof Refusal) answer(response, error.status, error.message);
      else if (error instanceof ShapeError) answer(response, 400, error.message);
      else {
        log("bug", { error: error instanceof Error ? error.stack : error });
        answer(response, 500, "that's our fault");
      }
    });
  });

  async function handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
    if (!same(request.headers.authorization ?? "", `Bearer ${token}`)) throw new Refusal(401, "who are you?");
    const what = `${request.method} ${request.url}`;
    if (what === "GET /targets") {
      json(
        response,
        200,
        [...post.targets].map(([name, { url, from }]) => ({ name, url, from })),
      );
      return;
    }
    if (what === "GET /metrics") {
      response.writeHead(200, { "content-type": "text/plain; version=0.0.4; charset=utf-8" }).end(metrics());
      return;
    }
    const [, method, name] = /^(PUT|DELETE) \/targets\/([a-z][a-z0-9-]{0,39})$/.exec(what) ?? [];
    if (name === undefined) throw new Refusal(404, "there's nothing here");
    const there = post.targets.get(name);
    if (method === "PUT") {
      const read = parseRegistration((await readBody(request, 10_000)).toString(), sources);
      // Asked again after the body has arrived: somebody else may have been faster.
      if (post.targets.has(name)) throw new Refusal(409, `there's a target ${name} already`);
      const secret = `whsec_${randomBytes(24).toString("base64")}`;
      const target: Target = { ...read, secret, atOnce: 2, trusted: false };
      await post.add(name, target);
      log("target added", { target: name, url: target.url });
      json(response, 201, { name, secret }); // the only time that we show it
    } else {
      if (!there) throw new Refusal(404, `there's no target ${name}`);
      if (there.trusted) throw new Refusal(409, `${name} is in the config, so it can only be removed there`);
      await post.remove(name);
      log("target removed", { target: name });
      answer(response, 200, "removed");
    }
  }
}

function json(response: ServerResponse, status: number, data: unknown): void {
  response.writeHead(status, { "content-type": "application/json" }).end(`${JSON.stringify(data)}\n`);
}

/** Hashed first, so that not even the length of the token shows. */
function same(given: string, right: string): boolean {
  const hash = (text: string) => createHash("sha256").update(text).digest();
  return timingSafeEqual(hash(given), hash(right));
}
```
:::

:::solution src/store.ts
```ts
/** Keeps every event in one SQLite file. What's accepted here survives a crash. */
import { DatabaseSync, type StatementSync } from "node:sqlite";
import type { Target } from "./core/config.ts";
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

  /** For each target with something to do: how much it is, and since when the oldest has been here. */
  backlog(): { readonly target: string; readonly waiting: number; readonly oldest: number }[] {
    const rows = this.#db.prepare(
      `SELECT target, count(*) AS waiting, min(received_at) AS oldest
       FROM jobs JOIN events ON events.seq = event WHERE state = 'waiting' GROUP BY target`,
    );
    return rows.all() as unknown as ReturnType<Store["backlog"]>;
  }

  /** Deletes up to so many events from before that moment, and says how many. What's still waiting stays. */
  forget(before: number, many: number): Promise<number> {
    const old = this.#db.prepare(
      `SELECT seq FROM events WHERE received_at < ? AND NOT EXISTS
         (SELECT 1 FROM jobs WHERE event = events.seq AND state = 'waiting')
       ORDER BY seq LIMIT ?`,
    );
    const jobs = this.#db.prepare("DELETE FROM jobs WHERE event = ?");
    const event = this.#db.prepare("DELETE FROM events WHERE seq = ?");
    return this.#soon(() => {
      const rows = old.all(before, many) as { seq: number }[];
      for (const { seq } of rows) {
        jobs.run(seq);
        event.run(seq);
      }
      return rows.length;
    });
  }

  /** The targets that were registered while we were running. */
  targets(): Map<string, Target> {
    const rows = this.#db.prepare("SELECT name, url, sources, secret FROM targets ORDER BY name").all();
    return new Map(
      (rows as Record<string, string>[]).map(({ name = "", url = "", sources = "", secret = "" }) => [
        name,
        { url, from: JSON.parse(sources) as string[], secret, atOnce: 2, trusted: false },
      ]),
    );
  }

  addTarget(name: string, { url, from, secret }: Target): Promise<void> {
    const insert = this.#db.prepare("INSERT INTO targets (name, url, sources, secret) VALUES (?, ?, ?, ?)");
    return this.#soon(() => {
      insert.run(name, url, JSON.stringify(from), secret);
    });
  }

  /** What was still waiting for it is given up. */
  removeTarget(name: string, now: number): Promise<void> {
    const sql =
      "UPDATE jobs SET state = 'dead', due_at = ?, problem = ? WHERE target = ? AND state = 'waiting'";
    return this.#soon(() => {
      this.#db.prepare("DELETE FROM targets WHERE name = ?").run(name);
      this.#db.prepare(sql).run(now, "the target was removed", name);
    });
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

:::solution src/watch.ts
```ts
/** Makes numbers out of what's logged, so that nobody else has to know that anything is counted. */
import { Counter, gauge, Histogram } from "./core/metrics.ts";
import { Heartbeat } from "./heartbeat.ts";
import type { Log } from "./log.ts";
import type { Store } from "./store.ts";

export class Watch {
  readonly #store: Pick<Store, "backlog">;
  readonly #taken = new Counter("cinderpost_taken_total");
  readonly #refused = new Counter("cinderpost_refused_total");
  readonly #tries = new Counter("cinderpost_tries_total");
  readonly #bugs = new Counter("cinderpost_bugs_total");
  readonly #took = new Histogram("cinderpost_try_seconds", [0.05, 0.25, 1, 5, 10]);
  readonly #heartbeat = new Heartbeat();

  constructor(store: Pick<Store, "backlog">) {
    this.#store = store;
  }

  readonly log: Log = (event, details = {}) => {
    const label = (name: string) => String(details[name]);
    if (event === "taken") this.#taken.add({ source: label("source"), outcome: label("outcome") });
    else if (event === "refused") this.#refused.add({ status: label("status") });
    else if (event === "sent" || event === "waiting" || event === "dead") {
      this.#tries.add({ target: label("target"), outcome: event });
      if (typeof details.took === "number") this.#took.add({ target: label("target") }, details.took / 1000);
    } else if (event === "bug") this.#bugs.add({});
  };

  text(now: number): string {
    const backlog = this.#store.backlog();
    const memory = process.memoryUsage();
    const slowest = this.#heartbeat.take() / 1000; // since somebody asked the last time
    return [
      ...this.#taken.lines(),
      ...this.#refused.lines(),
      ...this.#tries.lines(),
      ...this.#bugs.lines(),
      ...this.#took.lines(),
      ...gauge(
        "cinderpost_waiting",
        backlog.map(({ target, waiting }) => [{ target }, waiting]),
      ),
      ...gauge(
        "cinderpost_oldest_waiting_seconds",
        backlog.map(({ target, oldest }) => [{ target }, Math.max(0, now - oldest) / 1000]),
      ),
      ...gauge("cinderpost_loop_delay_max_seconds", [[{}, slowest]]),
      ...gauge("cinderpost_heap_bytes", [[{}, memory.heapUsed]]),
      ...gauge("cinderpost_memory_bytes", [[{}, memory.rss]]),
      "",
    ].join("\n");
  }

  stop(): void {
    this.#heartbeat.stop();
  }
}
```
:::

:::solution lab/forget.ts
```ts
/** Deletes 200,000 old events, and measures how long everything else has to wait. node lab/forget.ts all|bites */
import { rmSync } from "node:fs";
import { setTimeout as pause } from "node:timers/promises";
import { Heartbeat } from "../src/heartbeat.ts";
import { Store } from "../src/store.ts";

const bite = process.argv[2] === "all" ? 200_000 : 500;
const store = new Store("lab.db");
const body = Buffer.from("x".repeat(500));
const old = { source: "shop", contentType: "text/plain", body, receivedAt: 0 };
await Promise.all(Array.from({ length: 200_000 }, (_, i) => store.accept({ ...old, id: `${i}` }, ["chat"])));
await Promise.all(Array.from({ length: 200_000 }, (_, i) => store.finish(i + 1, { state: "sent" }, 0)));

await pause(100);
const heartbeat = new Heartbeat();
const start = performance.now();
while ((await store.forget(1, bite)) === bite) await pause(5);
const seconds = (performance.now() - start) / 1000;
console.log(`${seconds.toFixed(1)} s, and nobody had to wait longer than ${Math.round(heartbeat.take())} ms`);
heartbeat.stop();
store.close();
for (const end of ["", "-wal", "-shm"]) rmSync(`lab.db${end}`, { force: true });
```
:::

:::solution lab/strangers.ts
```ts
/** What's going on at every open port: many requests for things that aren't there. node lab/strangers.ts HOW_MANY */
import { Agent, request } from "node:http";

const agent = new Agent({ keepAlive: true, maxSockets: 50 });
const many = Number(process.argv[2] ?? "100000");
let next = 0;

async function worker(): Promise<void> {
  while (next < many) {
    const path = `/wp-admin/${next++}.php?${"x".repeat(100)}`;
    await new Promise((done) => {
      request({ port: 8080, path, agent }, (response) => response.resume().on("end", done)).end();
    });
  }
}

await Promise.all(Array.from({ length: 50 }, worker));
console.log(`${many} requests for nothing`);
agent.destroy();
```
:::

:::solution test/config.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { parseConfig, parseRegistration } from "../src/core/config.ts";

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
    'the file has an unknown key "prot". It can have port, database, largestBody, keepDays, sources, targets, office',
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
  [{ sources: {}, targets: { chat: { ...CHAT, trusted: false } } }, "targets.chat.trusted can't be set here"],
  [{ sources: {}, targets: { chat: CHAT } }, "targets.chat.from has no such source: shop"],
];
for (const [file, message] of wrong) {
  test(message, () => {
    assert.throws(() => parseConfig(JSON.stringify(file), ENVIRONMENT), { message });
  });
}

const register = (url: string, from = ["shop"]) =>
  parseRegistration(JSON.stringify({ url, from }), new Map([["shop", 1]]));

test("a stranger can register an https address, and nothing else", () => {
  assert.deepEqual(register("https://a.example/hook"), { url: "https://a.example/hook", from: ["shop"] });
  assert.throws(() => register("http://a.example/"), /url should start with https/);
  assert.throws(() => register("file:///etc/passwd"), /url should be an address/);
  assert.throws(() => register("https://me:secret@a.example/"), /can't have a password/);
  assert.throws(() => register("https://a.example/", ["bank"]), /no such source: bank/);
});
```
:::

:::solution test/metrics.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { Counter, gauge, Histogram } from "../src/core/metrics.ts";

test("a counter counts each combination of labels", () => {
  const counter = new Counter("taken_total");
  counter.add({ source: "shop" });
  counter.add({ source: "shop" });
  counter.add({ source: 'a "b"\n\\' });
  assert.deepEqual(counter.lines(), [
    "# TYPE taken_total counter",
    'taken_total{source="shop"} 2',
    'taken_total{source="a \\"b\\"\\n\\\\"} 1',
  ]);
});

test("whoever invents labels can't fill our memory", () => {
  const counter = new Counter("n");
  for (let i = 0; i < 5_000; i++) counter.add({ path: `/${i}` });
  assert.equal(counter.lines().length, 1 + 1_000 + 1);
  assert.equal(counter.lines().at(-1), 'n{path="other"} 4000');
});

test("a histogram says how many were at most that slow", () => {
  const histogram = new Histogram("took", [1, 5]);
  for (const value of [0.5, 1, 3, 100]) histogram.add({}, value);
  assert.deepEqual(histogram.lines().slice(1), [
    'took_bucket{le="1"} 2',
    'took_bucket{le="5"} 3',
    'took_bucket{le="+Inf"} 4',
    "took_sum 104.5",
    "took_count 4",
  ]);
});

test("a gauge without anything to show is only its type", () => {
  assert.deepEqual(gauge("waiting", []), ["# TYPE waiting gauge"]);
});
```
:::

:::solution test/office.test.ts
```ts
import assert from "node:assert/strict";
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import { createOffice } from "../src/office.ts";
import { PostOffice } from "../src/post-office.ts";
import { Store } from "../src/store.ts";
import { delivery, folder } from "./helpers.ts";

const TOKEN = "a-token-for-the-tests";
const CRM = { url: "https://crm.example/hook", from: ["shop"] };

async function officeOf(t: TestContext) {
  const path = join(folder(t), "a.db");
  const store = new Store(path);
  const books = { url: "http://10.0.0.7/", from: ["shop"], secret: "x", atOnce: 5, trusted: true };
  const sent: string[] = [];
  const post = new PostOffice(new Map([["books", books]]), {
    store,
    log: () => undefined,
    send: ({ url }) => {
      sent.push(url);
      return Promise.resolve(
        url === CRM.url ? { problem: "ECONNREFUSED" } : { status: 200, retryAfter: null },
      );
    },
  });
  const server = createOffice(
    TOKEN,
    new Map([["shop", 1]]),
    post,
    () => "a_total 1\n",
    () => undefined,
  ).listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(async () => {
    server.close();
    server.closeAllConnections();
    await post.stop();
    store.close();
  });
  const { port } = server.address() as AddressInfo;
  const ask = async (method: string, path: string, body?: object, token = TOKEN) => {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, {
      method,
      headers: { authorization: `Bearer ${token}` },
      ...(body && { body: JSON.stringify(body) }),
    });
    return { status: response.status, text: await response.text() };
  };
  return { ask, post, store, sent };
}

test("without the token, there's nothing to see", async (t) => {
  const { ask } = await officeOf(t);
  for (const path of ["/targets", "/nothing"])
    assert.equal((await ask("GET", path, undefined, "?")).status, 401);
});

test("a target is added, gets events, and is removed again", async (t) => {
  const { ask, post, store, sent } = await officeOf(t);
  const added = await ask("PUT", "/targets/crm", CRM);
  assert.equal(added.status, 201);
  assert.match(added.text, /"secret":"whsec_[A-Za-z0-9+/]{32}"/);
  assert.equal(store.targets().get("crm")?.url, CRM.url);

  const { text } = await ask("GET", "/targets");
  assert.match(text, /crm\.example/);
  assert.doesNotMatch(text, /whsec/);
  assert.equal((await ask("GET", "/metrics")).text, "a_total 1\n");

  await post.accept(delivery());
  assert.deepEqual(sent.toSorted(), ["http://10.0.0.7/", CRM.url]);

  assert.equal((await ask("DELETE", "/targets/crm")).status, 200);
  assert.equal((await ask("DELETE", "/targets/crm")).status, 404);
  assert.deepEqual(
    store
      .jobs(1)
      .map((job) => job.state)
      .toSorted(),
    ["dead", "sent"],
  );
  assert.equal(store.targets().size, 0);
});

test("what the office refuses", async (t) => {
  const { ask } = await officeOf(t);
  assert.equal((await ask("PUT", "/targets/crm", { ...CRM, url: "http://crm.example/" })).status, 400);
  assert.equal((await ask("PUT", "/targets/crm", { ...CRM, trusted: true })).status, 400);
  assert.equal((await ask("PUT", "/targets/CRM", CRM)).status, 404);
  assert.equal((await ask("PUT", "/targets/books", CRM)).status, 409);
  assert.equal((await ask("DELETE", "/targets/books")).status, 409);
  const both = await Promise.all([ask("PUT", "/targets/crm", CRM), ask("PUT", "/targets/crm", CRM)]);
  assert.deepEqual(both.map(({ status }) => status).toSorted(), [201, 409]);
});
```
:::

:::solution test/watch.test.ts
```ts
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { clean } from "../src/cleaner.ts";
import { Heartbeat } from "../src/heartbeat.ts";
import { Store } from "../src/store.ts";
import { Watch } from "../src/watch.ts";
import { delivery, folder } from "./helpers.ts";

test("what's logged can be read as numbers", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  const watch = new Watch(store);
  t.after(() => {
    watch.stop();
    store.close();
  });
  await store.accept(delivery({ receivedAt: 1_000 }), ["chat"]);
  watch.log("taken", { source: "shop", outcome: "new" });
  watch.log("waiting", { target: "chat", took: 300 });
  const text = watch.text(61_000);
  for (const line of [
    'cinderpost_taken_total{source="shop",outcome="new"} 1',
    'cinderpost_tries_total{target="chat",outcome="waiting"} 1',
    'cinderpost_try_seconds_bucket{target="chat",le="0.25"} 0',
    'cinderpost_try_seconds_bucket{target="chat",le="1"} 1',
    'cinderpost_waiting{target="chat"} 1',
    'cinderpost_oldest_waiting_seconds{target="chat"} 60',
  ]) {
    assert.ok(text.split("\n").includes(line), `${line} isn't in\n${text}`);
  }
});

test("old events are forgotten, but not those that still have to go out", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  const days = (n: number) => Date.now() - n * 86_400_000;
  for (let i = 0; i < 1_200; i++) void store.accept(delivery({ id: `${i}`, receivedAt: days(31) }), []);
  await store.accept(delivery({ id: "waiting", receivedAt: days(31) }), ["chat"]);
  await store.accept(delivery({ id: "young", receivedAt: days(29) }), []);
  const stop = new AbortController();
  await clean(
    store,
    30,
    (event, details) => {
      assert.deepEqual([event, details], ["forgotten", { events: 1_200 }]);
      stop.abort();
    },
    stop.signal,
  );
  assert.deepEqual(
    store.latest(10).map(({ id }) => id),
    ["young", "waiting"],
  );
  store.close();
});

test("the heartbeat notices when nobody else had a turn, wherever it happened", async (t) => {
  const heartbeat = new Heartbeat();
  t.after(() => {
    heartbeat.stop();
  });
  await new Promise<void>((done) => {
    setImmediate(() => {
      const end = performance.now() + 200;
      while (performance.now() < end);
      done();
    });
  });
  assert.ok(heartbeat.take() >= 170);
  assert.ok(heartbeat.take() < 100);
});
```
:::

The two files in `lab` from the last lesson are gone, and `.gitignore` gets the line `*.heapsnapshot`.

## Self-check

> [!CHECK]
> - Why is the age of the oldest event a better sign than how many there are?
> - Why do you need two snapshots?
> - Which labels may a metric have, and which mustn't it have?
> - Why is the slower way to delete the better one?

## Checkpoint

You know how it's doing. One thing is left: every update means stopping it, and that's when things get lost. Next: [F2.6: Stop, start, survive](/tracks/javascript-full-scale/f2-6-stop-start-survive).

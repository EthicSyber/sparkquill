---
title: "F2.6: Stop, start, survive"
group: "Level 2: Running (cinderpost)"
summary: Shut down without cutting anybody off, say no when it gets too much, survive a full disk, and prove it with a program that stops the service again and again while events pour in.
decks: [web-dev, http-status-codes]
tags: [javascript, web, hardening]
---
## What you'll build

A program that sends events all the time, and stops and starts cinderpost every second:

```text
$ node lab/chaos.ts SIGKILL
23 times SIGKILL, 729 requests found nobody
6582 events were taken: 0 are lost, and 129 arrived more than once

$ node lab/chaos.ts SIGTERM
23 times SIGTERM, 838 requests found nobody
6613 events were taken: 0 are lost, and 0 arrived more than once
```

## What you'll learn

- Signals, and the right order to stop things
- A last deadline, for when stopping doesn't work
- **Backpressure**: saying no in time
- What to do when the disk is full
- Testing promises with chaos
- Running it with systemd, with as few rights as possible

## Step 1: what does "stop" mean?

For every update, systemd or Docker sends your program a `SIGTERM`: "please stop". If it's still there after a while, `SIGKILL` follows, and nobody can refuse that one.

If you do nothing about `SIGTERM`, Node ends the program at once, in the middle of everything. That's the first line above. **Nothing is lost**, and that's what F2.2 was for. But 129 events arrived twice: the target had them, and we were gone before we could write that down. If you update five times a day, you can spare your targets that.

```ts
async function stop(): Promise<void> {
  stopping.abort();
  await Promise.all([...servers.map((server) => closed(server, grace)), post.stop(), cleaning]);
  watch.stop();
  store.close();
}
```

The order is the whole trick:

1. **No new visitors.** `server.close()` gives the port back. Whoever is in the middle of a request still gets an answer.
2. **No new deliveries**, but those on their way may finish. That's `lane.stop()` from F2.3.
3. **The database comes last.** Both of the others still need it.

What's waiting stays in the table. The next start calls `look()` and goes on.

The first step has a trap. `server.close()` waits for everybody who's still connected, and from that moment on, Node **doesn't enforce the time limits** from F2.1 any more. I didn't know that. The chaos at the end of this lesson showed it: most stops took a few milliseconds, and suddenly one took 25 seconds. A single connection with half a request is enough. So we count for ourselves:

```ts
/** Fulfilled when the last visitor has left.
    A server that's closing doesn't enforce its time limits any more, so that's our job until then. */
function closed(server: Server, grace: number): Promise<void> {
  return new Promise((done) => {
    const idle = setInterval(() => {
      server.closeIdleConnections(); // they have their answer, and only keep the line open
    }, 50);
    const late = setTimeout(() => {
      server.closeAllConnections();
    }, grace);
    server.close(() => {
      clearInterval(idle);
      clearTimeout(late);
      done();
    });
  });
}
```

## Step 2: if stopping doesn't work

```ts
/** A little less than systemd and Docker wait before they pull the plug. */
const LAST_CALL = 25_000;

async function serve(config: Config): Promise<void> {
  const service = await startService(config, log);
  const signal = await new Promise<string>((done) => {
    // Only the first one. The second one does what it always does, for people in a hurry.
    for (const name of ["SIGTERM", "SIGINT"] as const) process.once(name, done);
  });
  setTimeout(() => {
    log("gave up", { problem: "something didn't stop in time" });
    process.exit(1);
  }, LAST_CALL).unref();
  log("told to stop", { signal });
  await service.stop();
}
```

- **A last deadline.** Something may hang that nobody has thought of. After 25 seconds we go, and say so in the log. systemd waits for 30. That way it's our own decision, with a line in the log, and not a `SIGKILL` that leaves you guessing.
- **`unref()`**: this timer alone doesn't keep the program running.
- **`once`**: if you press Ctrl+C a second time, you mean it. Then Node does what it always does and ends at once.

There's no `process.exit(0)` at the end. When all servers, timers and connections are closed, Node ends by itself. If it doesn't, something is still open, and that's a mistake that you want to know about.

I made exactly this mistake. When I started a second cinderpost by accident, it said `EADDRINUSE`, as it should, and then it **stayed**. The port was taken, but two timers were already running. systemd would have seen a program that's alive and well. So `startService` has a `catch` that takes everything down again if the start fails halfway, and there's a test for it.

## Step 3: say no in time

A target is down for a day, and events keep coming in. The table grows and grows. At some point the disk is full or everything is slow, and then it fails for everybody. It's better to stop earlier, on purpose:

```ts
/** Is there more to do than this? Counting stops as soon as that's clear. */
isBehind(most: number): boolean {
  const sql = "SELECT count(*) AS n FROM (SELECT 1 FROM jobs WHERE state = 'waiting' LIMIT ?)";
  return (this.#db.prepare(sql).get(most + 1) as { n: number }).n > most;
}
```

Every two seconds, the post office looks whether there's more waiting than `mostWaiting`. If so, the front door says 503 with `Retry-After: 60`, and it does that **before** it has read anything. Saying no has to be cheap, or it won't help when things get tight.

That isn't rude. The sender still has the event, and it will try again. We've only promised something for what we've said yes to. A service that takes everything and then breaks down has broken its promise to everybody.

## Step 4: the disk is full

This one is easy to try. On Linux, you can have a disk of 3 MB that lives in memory:

```bash
sudo mount -t tmpfs -o size=3m tmpfs /mnt/tiny
```

With the database in there:

```text
$ node lab/flood.ts 6000 20
504 taken in 0.2 s, 3358 per second
$ node lab/send.ts
503 we can't keep it at the moment
```

It took 504 events, then it was full. All 504 are in the database, I checked. The rest got a 503, and the program is still running. In the log it says `database or disk is full`. As soon as there's space again, it goes on.

It works because nobody says yes before the commit, and because an error in a group reaches everybody in it. There's no special code for a full disk. **If the order is right, many disasters are the same disaster.**

## Step 5: chaos

Each part has its tests. But the promise is about the whole: "202 means that it arrives". So here's a program that knows nothing about the inside. It only compares what was promised with what arrived:

```ts
/** Stops and starts cinderpost under load, again and again, and then counts what arrived.
    node lab/chaos.ts SIGKILL|SIGTERM */
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as pause } from "node:timers/promises";
import { headersFor } from "../src/send.ts";

const signal = process.argv[2] === "SIGTERM" ? "SIGTERM" : "SIGKILL";
const SECRET = "whsec_Y2hhb3MtY2hhb3MtY2hhb3M=";
const SECONDS = 25;

// A target that needs a moment, and says no to one event in ten the first time.
const arrived = new Map<string, number>();
const saidNo = new Set<string>();
createServer((request, response) => {
  request.resume().on("end", () => {
    const id = String(request.headers["webhook-id"]);
    const fails = !saidNo.has(id) && Math.random() < 0.1;
    if (fails) saidNo.add(id);
    else arrived.set(id, (arrived.get(id) ?? 0) + 1);
    setTimeout(() => response.writeHead(fails ? 503 : 200).end(), 20);
  });
}).listen(9001, "127.0.0.1");

const folder = mkdtempSync(join(tmpdir(), "chaos-"));
const source = { scheme: "standard", secret: "CHAOS" };
const target = { url: "http://127.0.0.1:9001/", from: ["shop"], secret: "CHAOS", atOnce: 20 };
writeFileSync(
  join(folder, "cinderpost.json"),
  JSON.stringify({
    sources: { shop: source },
    targets: { books: target },
    office: { port: 8081, token: "CHAOS" },
  }),
);

async function start(): Promise<ChildProcess> {
  const main = join(import.meta.dirname, "../src/main.ts");
  const child = spawn(process.execPath, [main, "serve"], {
    cwd: folder,
    env: { CHAOS: SECRET },
    stdio: ["ignore", "pipe", "inherit"],
  });
  for await (const line of createInterface(child.stdout)) if (line.includes('"ready"')) break;
  child.stdout.resume();
  return child;
}

// Senders that write down what they were promised.
const promised = new Set<string>();
let refused = 0;
let sending = true;
async function sender(name: number): Promise<void> {
  for (let i = 0; sending; i++) {
    const job = {
      seq: 0,
      source: "shop",
      id: `${name}-${i}`,
      contentType: "a/b",
      body: Buffer.from("{}"),
      tries: 0,
    };
    const headers = headersFor(SECRET, job, Date.now());
    const response = await fetch("http://127.0.0.1:8080/in/shop", {
      method: "POST",
      headers,
      body: "{}",
    }).catch(() => null);
    await response?.body?.cancel();
    if (response?.status === 202) {
      // On its way out, the event gets an id made from the one that it came with.
      promised.add(headersFor(SECRET, { ...job, id: headers["webhook-id"] ?? "" }, 0)["webhook-id"] ?? "");
    } else refused++;
    await pause(40);
  }
}

let service = await start();
const senders = Array.from({ length: 12 }, (_, name) => sender(name));
let stops = 0;
for (const end = Date.now() + SECONDS * 1000; Date.now() < end; stops++) {
  await pause(1_000);
  service.kill(signal);
  await once(service, "exit");
  service = await start();
}
sending = false;
await Promise.all(senders);

for (;;) {
  const headers = { authorization: `Bearer ${SECRET}` };
  const metrics = await (await fetch("http://127.0.0.1:8081/metrics", { headers })).text();
  if (!metrics.includes("cinderpost_waiting{")) break;
  await pause(500);
}
const lost = [...promised].filter((id) => !arrived.has(id)).length;
const twice = [...promised].filter((id) => (arrived.get(id) ?? 0) > 1).length;
console.log(`${stops} times ${signal}, ${refused} requests found nobody`);
console.log(`${promised.size} events were taken: ${lost} are lost, and ${twice} arrived more than once`);
service.kill("SIGTERM");
await once(service, "exit");
process.exit();
```

Twelve senders write down everything that got a 202. The target says no to every tenth event the first time. And every second, cinderpost is gone in the middle of it all.

The 729 and 838 requests that found nobody are fine too: a connection that was refused is a clear answer. A real sender comes back later.

If the target didn't say no now and then, the test would be too kind. And run the chaos with both signals. `SIGTERM` tests how well you say goodbye, and `SIGKILL` tests whether you'd need to.

## Step 6: run it

On a Linux machine, systemd starts it, watches it, and starts it again if it ever falls over:

```ini
[Unit]
Description=cinderpost takes in webhooks and hands them on
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/node /opt/cinderpost/src/main.ts serve --config /etc/cinderpost/cinderpost.json
WorkingDirectory=/var/lib/cinderpost
EnvironmentFile=/etc/cinderpost/secrets
Restart=always
RestartSec=1
# More than the 25 seconds that the program gives itself
TimeoutStopSec=30

# A user of its own that exists only while it runs, and one folder that it can write to
DynamicUser=yes
StateDirectory=cinderpost
StateDirectoryMode=0700
UMask=0077
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
NoNewPrivileges=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
MemoryMax=600M

[Install]
WantedBy=multi-user.target
```

There's no build and no `npm install` on the server. Node runs the TypeScript directly, and there are no dependencies. You copy the folder, and that's it.

The second half takes rights away. If somebody finds a hole in our program one day, they'll be a user without a name, who can write to one single folder and can't see any home directories. `MemoryMax` makes sure that a leak ends in a restart, and not with the whole machine.

> [!NOTE]
> `systemd-analyze verify` has no complaints about this file, apart from the path to Node on my computer. I haven't run it on a real server. Look at `journalctl -u cinderpost` after the first start, and at `systemd-analyze security cinderpost` if you want to know what else you could take away.

In front of it, there's Caddy with two lines, which also gets the certificate:

```text
hooks.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

## Step 7: write down the promises

The most important file for somebody who runs this isn't code. It's the README. It has two parts: **what cinderpost promises**, and what it doesn't. And a table that starts with what you **see**, not with what's broken, because at three in the morning, that's all you know:

```markdown
## What it promises

- **202 means safe.** The event is on the disk before the sender hears it.
- **At least once.** Every event reaches every target that wants it, or it's marked as dead after ten tries in two days. After a crash, an event can arrive twice, with the same `webhook-id`.
- **No order.** An event that failed comes later than the ones after it.
- **Targets don't disturb each other**, and targets of strangers can't reach our own network.
```

```text
$ npm run check
...
ℹ tests 123
ℹ pass 123
```

## Practice

**1.** Why does `stop()` abort the cleaner, but not the deliveries that are on their way?

:::answer
The cleaner can go on tomorrow at the same place, and nobody notices. A delivery that's cut off may have arrived already, so it would be sent again. Ask for each piece of work: what does it cost to stop here?
:::

**2.** During a restart, the port is closed for about half a second. How could you get rid of that too?

:::answer
Let somebody else hold the port. systemd can open it itself and hand it over (socket activation), so new connections wait until the program is there. Or Caddy tries again for a moment: `lb_try_duration 5s` in `reverse_proxy`. For webhooks you need neither, since the senders come back. For a web page, you'd want it.
:::

**3.** One machine isn't enough any more. Three cinderposts should share one database, on a server such as PostgreSQL. What breaks, and what do you need instead of `#busy`?

:::hint
`#busy` lives in the memory of one process. The others can't see it.
:::

:::solution
All three would send the same jobs. So whoever takes a job writes that into the table, with an end:

```sql
UPDATE jobs SET taken_until = :now + 30000
 WHERE seq IN (
   SELECT seq FROM jobs
   WHERE target = :target AND state = 'waiting' AND due_at <= :now AND taken_until < :now
   ORDER BY due_at LIMIT :many
 )
 RETURNING seq
```

This is called a **lease**. If one of them crashes, its lease runs out after 30 seconds, and somebody else takes the job. The pause has to be longer than a delivery can take, or two would have it at the same time after all. In SQLite, this query already works, and in PostgreSQL you'd add `FOR UPDATE SKIP LOCKED`, so that they don't wait for each other.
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
    mostWaiting: optional(between(1, 10_000_000), 100_000), // more than this, and we take no more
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
  /** Why it can't take anything at the moment, if that's so. */
  problem?(): string | null;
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
      if (request.url === "/health") {
        checkInbox();
        answer(response, 200, "fine");
      } else {
        await take(request);
        answer(response, 202, "taken");
      }
    } catch (error) {
      if (request.destroyed && !request.complete) return; // they hung up: nobody's left to answer
      if (error instanceof Refusal) {
        const { status, message: problem } = error;
        log("refused", { status, problem, from: request.socket.remoteAddress });
      } else log("bug", { error: error instanceof Error ? error.stack : error });
      const refusal = error instanceof Refusal ? error : new Refusal(500, "that's our fault");
      if (refusal.status === 503) response.setHeader("retry-after", "60");
      if (!request.complete) response.setHeader("connection", "close"); // the rest of the body can stay there
      answer(response, refusal.status, refusal.message);
    }
  }

  function checkInbox(): void {
    const problem = inbox.problem?.() ?? null;
    if (problem !== null) throw new Refusal(503, problem);
  }

  async function take(request: IncomingMessage): Promise<void> {
    const name = /^\/in\/([a-z0-9-]+)$/.exec(request.url ?? "")?.[1];
    const source = name === undefined ? undefined : config.sources.get(name);
    if (name === undefined || source === undefined) throw new Refusal(404, "there's nothing here");
    if (request.method !== "POST") throw new Refusal(405, "send it with POST");
    checkInbox(); // before we read anything: refusing has to be cheap
    const body = await readBody(request, config.largestBody);
    const verdict = verify(source, request.headers, body, Date.now());
    if (!verdict.ok) throw new Refusal(401, verdict.problem);
    const contentType = request.headers["content-type"] ?? "application/octet-stream";
    const delivery = { source: name, id: verdict.id, contentType, body, receivedAt: Date.now() };
    const outcome = await inbox.accept(delivery).catch((error: unknown) => {
      log("bug", { error: error instanceof Error ? error.stack : error }); // such as a full disk
      throw new Refusal(503, "we can't keep it at the moment");
    });
    log("taken", { source: name, id: verdict.id, bytes: body.length, outcome });
  }
}

export function answer(response: ServerResponse, status: number, message: string): void {
  response.writeHead(status, { "content-type": "text/plain; charset=utf-8" }).end(`${message}\n`);
}
```
:::

:::solution src/main.ts
```ts
/** The command line. */
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import { type Config, parseConfig } from "./core/config.ts";
import { ShapeError } from "./core/shape.ts";
import { toStdout as log } from "./log.ts";
import { startService } from "./service.ts";
import { Store } from "./store.ts";

const HELP = `cinderpost serve        take in webhooks, and hand them on
cinderpost list         the latest events, and how far they are
cinderpost show SEQ     the body of one event, byte for byte
cinderpost retry SEQ    send an event again that was given up

  --config FILE   another file than cinderpost.json
  --last N        how many events to list, 20 if you don't say`;

class UsageError extends Error {}

/** A little less than systemd and Docker wait before they pull the plug. */
const LAST_CALL = 25_000;

async function serve(config: Config): Promise<void> {
  const service = await startService(config, log);
  const signal = await new Promise<string>((done) => {
    // Only the first one. The second one does what it always does, for people in a hurry.
    for (const name of ["SIGTERM", "SIGINT"] as const) process.once(name, done);
  });
  setTimeout(() => {
    log("gave up", { problem: "something didn't stop in time" });
    process.exit(1);
  }, LAST_CALL).unref();
  log("told to stop", { signal });
  await service.stop();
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
  readonly #tools: Tools & { readonly store: Store };
  readonly #routes = new Map<string, { readonly target: Target; readonly lane: Lane }>();

  readonly #checking: NodeJS.Timeout;
  #behind = false;

  constructor(
    targets: ReadonlyMap<string, Target>,
    tools: Tools & { readonly store: Store },
    mostWaiting = 100_000,
  ) {
    this.#tools = tools;
    for (const [name, target] of targets) this.#open(name, target);
    for (const [name, target] of tools.store.targets()) {
      if (targets.has(name)) throw new Error(`the target ${name} is in the config and in the database`);
      this.#open(name, target);
    }
    this.#behind = tools.store.isBehind(mostWaiting);
    this.#checking = setInterval(() => {
      this.#behind = tools.store.isBehind(mostWaiting);
    }, 2_000);
  }

  problem(): string | null {
    return this.#behind ? "too much is waiting already" : null;
  }

  async accept(delivery: Delivery): Promise<"new" | "known"> {
    const routes = [...this.#routes].filter(([, { target }]) => target.from.includes(delivery.source));
    const names = routes.map(([name]) => name);
    const outcome = await this.#tools.store.accept(delivery, names);
    if (outcome === "new") for (const [, { lane }] of routes) lane.look();
    return outcome;
  }

  get targets(): ReadonlyMap<string, Target> {
    return new Map([...this.#routes].map(([name, { target }]) => [name, target]));
  }

  async add(name: string, target: Target): Promise<void> {
    this.#open(name, target); // first, so that a second one with the same name can't slip in while we write
    try {
      await this.#tools.store.addTarget(name, target);
    } catch (error) {
      this.#routes.delete(name);
      throw error;
    }
  }

  async remove(name: string): Promise<void> {
    const route = this.#routes.get(name);
    if (!route) return;
    // It gets no new events, but the name stays taken until everything is done.
    this.#routes.set(name, { ...route, target: { ...route.target, from: [] } });
    await route.lane.stop();
    await this.#tools.store.removeTarget(name, Date.now());
    this.#routes.delete(name);
  }

  #open(name: string, target: Target): void {
    this.#routes.set(name, { target, lane: new Lane(name, target, this.#tools) });
  }

  look(): void {
    for (const { lane } of this.#routes.values()) lane.look();
  }

  async stop(): Promise<void> {
    clearInterval(this.#checking);
    await Promise.all([...this.#routes.values()].map(({ lane }) => lane.stop()));
  }
}
```
:::

:::solution src/service.ts
```ts
/** Puts all the parts together, and takes them apart again in the right order. */
import { once } from "node:events";
import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import { clean } from "./cleaner.ts";
import type { Config } from "./core/config.ts";
import { createIntake } from "./intake.ts";
import type { Log } from "./log.ts";
import { createOffice } from "./office.ts";
import { PostOffice } from "./post-office.ts";
import { createSend } from "./send.ts";
import { Store } from "./store.ts";
import { Watch } from "./watch.ts";

export interface Service {
  /** Takes nothing new, finishes what it has begun, and closes the database at the very end. */
  stop(): Promise<void>;
}

/** How long a visitor may take to finish a request when we want to go. */
const GRACE = 5_000;

export async function startService(config: Config, print: Log, grace = GRACE): Promise<Service> {
  const store = new Store(config.database);
  const watch = new Watch(store);
  const log: Log = (event, details) => {
    print(event, details);
    watch.log(event, details);
  };
  const post = new PostOffice(config.targets, { store, send: createSend(), log }, config.mostWaiting);
  const stopping = new AbortController();
  const servers: Server[] = [];
  let cleaning = Promise.resolve();
  try {
    // The port is also a lock: a second cinderpost fails here, before it has sent anything twice.
    const port = await open(createIntake(config, post, log), config.port);
    const metrics = () => watch.text(Date.now());
    const officePort =
      config.office &&
      (await open(createOffice(config.office.token, config.sources, post, metrics, log), config.office.port));
    cleaning = clean(store, config.keepDays, log, stopping.signal);
    post.look(); // what was left when we stopped
    const [sources, targets] = [[...config.sources.keys()], [...post.targets.keys()]];
    log("ready", { port, officePort, sources, targets });
  } catch (error) {
    await stop(); // half a service would never end by itself
    throw error;
  }
  return {
    async stop() {
      log("stopping");
      await stop();
      log("stopped");
    },
  };

  async function stop(): Promise<void> {
    stopping.abort();
    await Promise.all([...servers.map((server) => closed(server, grace)), post.stop(), cleaning]);
    watch.stop();
    store.close();
  }

  async function open(server: Server, port: number): Promise<number> {
    server.listen(port, "127.0.0.1");
    await once(server, "listening");
    servers.push(server);
    return (server.address() as AddressInfo).port;
  }
}

/** Fulfilled when the last visitor has left.
    A server that's closing doesn't enforce its time limits any more, so that's our job until then. */
function closed(server: Server, grace: number): Promise<void> {
  return new Promise((done) => {
    const idle = setInterval(() => {
      server.closeIdleConnections(); // they have their answer, and only keep the line open
    }, 50);
    const late = setTimeout(() => {
      server.closeAllConnections();
    }, grace);
    server.close(() => {
      clearInterval(idle);
      clearTimeout(late);
      done();
    });
  });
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

  /** Is there more to do than this? Counting stops as soon as that's clear. */
  isBehind(most: number): boolean {
    const sql = "SELECT count(*) AS n FROM (SELECT 1 FROM jobs WHERE state = 'waiting' LIMIT ?)";
    return (this.#db.prepare(sql).get(most + 1) as { n: number }).n > most;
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
    'the file has an unknown key "prot". It can have port, database, largestBody, keepDays, mostWaiting, sources, targets, office',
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

:::solution test/helpers.ts
```ts
/** What several tests need: a running intake, and a sender that signs. */
import { once } from "node:events";
import { mkdtempSync, rmSync } from "node:fs";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { TestContext } from "node:test";
import { type Config, parseConfig } from "../src/core/config.ts";
import { sign } from "../src/core/signature.ts";
import { createIntake, type Delivery, type Inbox, type Patience } from "../src/intake.ts";

export const SECRET = "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw";

export function configOf(more: object = {}): Config {
  const sources = { shop: { scheme: "standard", secret: "SHOP" } };
  return parseConfig(JSON.stringify({ port: 0, sources, ...more }), { SHOP: SECRET });
}

export interface Running {
  readonly port: number;
  readonly address: string;
  readonly taken: Delivery[];
  readonly logged: string[];
}

/** A real server on a free port, which stops when the test is over. */
export async function startIntake(
  t: TestContext,
  { config = configOf(), patience, inbox }: { config?: Config; patience?: Patience; inbox?: Inbox } = {},
): Promise<Running> {
  const taken: Delivery[] = [];
  const logged: string[] = [];
  const pretend = {
    accept(delivery: Delivery) {
      taken.push(delivery);
      return Promise.resolve("new" as const);
    },
  };
  const server = createIntake(config, inbox ?? pretend, (event) => logged.push(event), patience);
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => {
    server.close();
    server.closeAllConnections();
  });
  const { port } = server.address() as AddressInfo;
  return { port, address: `http://127.0.0.1:${port}`, taken, logged };
}

export function signed(body: string | Buffer, id = "evt_1", at = Date.now()): Record<string, string> {
  const seconds = Math.floor(at / 1000);
  return {
    "content-type": "application/json",
    "webhook-id": id,
    "webhook-timestamp": String(seconds),
    "webhook-signature": sign(SECRET, id, seconds, Buffer.from(body)),
  };
}

export function post(
  url: string,
  body: string | Buffer,
  headers?: Record<string, string>,
  id?: string,
): Promise<Response> {
  return fetch(url, {
    method: "POST",
    body: new Uint8Array(Buffer.from(body)),
    headers: headers ?? signed(body, id),
  });
}

/** A folder of its own for one test. */
export function folder(t: TestContext): string {
  const path = mkdtempSync(join(tmpdir(), "cinderpost-"));
  t.after(() => {
    rmSync(path, { recursive: true });
  });
  return path;
}

export function delivery(more: Partial<Delivery> = {}): Delivery {
  const body = Buffer.from("{}");
  return { source: "shop", id: "evt_1", contentType: "application/json", body, receivedAt: 0, ...more };
}
```
:::

:::solution test/intake.test.ts
```ts
import assert from "node:assert/strict";
import { once } from "node:events";
import { connect, type Socket } from "node:net";
import { test } from "node:test";
import { text } from "node:stream/consumers";
import { configOf, post, signed, startIntake } from "./helpers.ts";

test("a signed event is taken, byte for byte", async (t) => {
  const { address, taken } = await startIntake(t);
  const body = Buffer.concat([Buffer.from('{"name": "Zoë"}'), Buffer.from([0, 255])]);
  const response = await post(`${address}/in/shop`, body);
  assert.equal(response.status, 202);
  assert.deepEqual(taken[0]?.body, body);
  assert.equal(taken[0].id, "evt_1");
});

test("letters that are cut in half on the way arrive whole", async (t) => {
  const { port, taken } = await startIntake(t);
  const body = Buffer.from('{"name": "Zoë"}');
  const cut = body.indexOf("ë") + 1; // ë has two bytes
  const socket = await raw(port, "/in/shop", signed(body), body.length);
  socket.write(body.subarray(0, cut));
  await new Promise((later) => setTimeout(later, 50));
  socket.end(body.subarray(cut));
  assert.match(await text(socket), /^HTTP\/1.1 202/);
  assert.equal(taken[0]?.body.toString(), '{"name": "Zoë"}');
});

const refused: [number, string, RequestInit][] = [
  [404, "/", {}],
  [404, "/in/nobody", { method: "POST", body: "{}" }],
  [404, "/in/../in/shop?x=1", { method: "POST", body: "{}" }],
  [405, "/in/shop", {}],
  [401, "/in/shop", { method: "POST", body: "{}" }],
];
for (const [status, path, how] of refused) {
  test(`${how.method ?? "GET"} ${path} gets ${status}`, async (t) => {
    const { address, taken } = await startIntake(t);
    assert.equal((await fetch(address + path, how)).status, status);
    assert.equal(taken.length, 0);
  });
}

test("a body that says it's too large is refused before it's read", async (t) => {
  const { port } = await startIntake(t);
  const socket = await raw(port, "/in/shop", {}, 5_000_000_000);
  assert.match(await text(socket), /^HTTP\/1.1 413.*a body can have 1000000 bytes/s);
});

test("a body that doesn't say how large it is gets cut off at the limit", async (t) => {
  const { port, taken } = await startIntake(t, { config: configOf({ largestBody: 1_000 }) });
  const socket = await raw(port, "/in/shop", { "transfer-encoding": "chunked" }, null);
  socket.write(`800\r\n${"a".repeat(0x800)}\r\n`); // 2,048 bytes, and there's more to come
  assert.match(await text(socket), /^HTTP\/1.1 413/);
  assert.equal(taken.length, 0);
});

test("whoever is too slow is cut off, and the others don't notice", async (t) => {
  const { port, address } = await startIntake(t, { patience: { headers: 200, request: 400, check: 50 } });
  const slow = await raw(port, "/in/shop", {}, 1_000);
  const drip = setInterval(() => slow.write("a"), 50);
  t.after(() => {
    clearInterval(drip);
  });
  const cutOff = text(slow);
  assert.equal((await post(`${address}/in/shop`, "{}")).status, 202);
  assert.match(await cutOff, /^HTTP\/1.1 408/);
});

test("a sender that hangs up in the middle isn't a bug of ours", async (t) => {
  const { port, address, logged } = await startIntake(t);
  const socket = await raw(port, "/in/shop", {}, 1_000);
  socket.write("the start");
  await new Promise((later) => setTimeout(later, 50));
  socket.destroy();
  assert.equal((await post(`${address}/in/shop`, "{}")).status, 202);
  assert.deepEqual(logged, ["taken"]);
});

test("when it can't be kept, the sender hears that it should come back", async (t) => {
  const broken = { accept: () => Promise.reject(new Error("disk full")) };
  const full = { ...broken, problem: () => "too much is waiting already" };
  const one = await startIntake(t, { inbox: broken });
  const two = await startIntake(t, { inbox: full });
  for (const { address } of [one, two]) {
    const response = await post(`${address}/in/shop`, "{}");
    assert.deepEqual([response.status, response.headers.get("retry-after")], [503, "60"]);
  }
  assert.deepEqual([one.logged, two.logged], [["bug", "refused"], ["refused"]]);
  assert.equal((await fetch(`${one.address}/health`)).status, 200);
  assert.equal((await fetch(`${two.address}/health`)).status, 503);
});

/** A connection on which a test decides about every byte. */
async function raw(
  port: number,
  path: string,
  headers: Record<string, string>,
  length: number | null,
): Promise<Socket> {
  const socket = connect(port, "127.0.0.1");
  await once(socket, "connect");
  socket.on("error", () => undefined); // being cut off is what some tests want
  const all = {
    host: "test",
    connection: "close",
    ...headers,
    ...(length !== null && { "content-length": length }),
  };
  socket.write(
    `POST ${path} HTTP/1.1\r\n${Object.entries(all)
      .map(([k, v]) => `${k}: ${v}\r\n`)
      .join("")}\r\n`,
  );
  return socket;
}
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
  const target = (url: string, ...from: string[]) => ({ url, from, secret: "", atOnce: 5, trusted: true });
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

test("when too much is waiting, it says so", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  await store.accept(delivery({ id: "a" }), ["gone"]);
  await store.accept(delivery({ id: "b" }), ["gone"]);
  const tools = { store, log: () => undefined, send: () => Promise.reject(new Error("nobody to send to")) };
  const [enough, tooMuch] = [new PostOffice(new Map(), tools, 2), new PostOffice(new Map(), tools, 1)];
  assert.deepEqual([enough.problem(), tooMuch.problem()], [null, "too much is waiting already"]);
  await Promise.all([enough.stop(), tooMuch.stop()]);
  store.close();
});
```
:::

:::solution test/service.test.ts
```ts
import assert from "node:assert/strict";
import { once } from "node:events";
import { createServer } from "node:http";
import { type AddressInfo, connect } from "node:net";
import { join } from "node:path";
import { test } from "node:test";
import { startService } from "../src/service.ts";
import { Store } from "../src/store.ts";
import { configOf, folder, post, SECRET } from "./helpers.ts";

test("stopping waits for what's on its way, and leaves the rest for the next start", async (t) => {
  let calls = 0;
  let answerNow = (): void => undefined;
  const target = createServer((_, response) => {
    calls++;
    answerNow = () => response.end();
  }).listen(0, "127.0.0.1");
  await once(target, "listening");
  t.after(() => {
    target.close();
    target.closeAllConnections();
  });
  const url = `http://127.0.0.1:${(target.address() as AddressInfo).port}/`;
  const config = {
    ...configOf(),
    database: join(folder(t), "a.db"),
    targets: new Map([["chat", { url, from: ["shop"], secret: SECRET, atOnce: 1, trusted: true }]]),
  };
  const logged: string[] = [];
  let port = 0;
  const service = await startService(config, (event, details) => {
    logged.push(event);
    if (event === "ready") port = Number(details?.port);
  });
  for (const id of ["one", "two"]) {
    assert.equal(
      (await post(`http://127.0.0.1:${port}/in/shop`, JSON.stringify({ id }), undefined, id)).status,
      202,
    );
  }
  while (calls === 0) await new Promise((later) => setTimeout(later, 5));

  const stopped = service.stop();
  await new Promise((later) => setTimeout(later, 50));
  assert.ok(!logged.includes("stopped"));
  await assert.rejects(fetch(`http://127.0.0.1:${port}/health`));
  answerNow();
  await stopped;

  const store = new Store(config.database);
  assert.deepEqual(
    [1, 2].map((seq) => store.jobs(seq)[0]?.state),
    ["sent", "waiting"],
  );
  assert.equal(calls, 1);
  store.close();
});

for (const start of ["", "POST /in/sh", "POST /in/shop HTTP/1.1\r\nHost: x\r\nContent-Length: 9\r\n\r\na"]) {
  test(`somebody who stops after ${start.length} letters can't keep us from stopping`, async (t) => {
    let port = 0;
    const config = { ...configOf(), database: join(folder(t), "a.db") };
    const print = (_: string, details?: Readonly<Record<string, unknown>>) => {
      port ||= Number(details?.port);
    };
    const service = await startService(config, print, 200);
    const socket = connect(port, "127.0.0.1").on("error", () => undefined);
    await once(socket, "connect");
    socket.write(start);
    await new Promise((later) => setTimeout(later, 50));
    const began = performance.now();
    await service.stop();
    assert.ok(performance.now() - began < 1_000);
  });
}
```
:::

:::solution README.md
````markdown
# cinderpost

Takes in webhooks, keeps them, and hands them on until they arrive.

## What it promises

- **202 means safe.** The event is on the disk before the sender hears it.
- **At least once.** Every event reaches every target that wants it, or it's marked as dead after ten tries in two days. After a crash, an event can arrive twice, with the same `webhook-id`.
- **No order.** An event that failed comes later than the ones after it.
- **Targets don't disturb each other**, and targets of strangers can't reach our own network.

## Run it

Node 24.2 or newer, and nothing to install. Put the program into `/opt/cinderpost`, the config and the secrets into `/etc/cinderpost`, and `deploy/cinderpost.service` into `/etc/systemd/system`. Both ports only listen on this computer: a web server such as Caddy goes in front of 8080 and brings https. Port 8081 stays inside.

## When something's wrong

| You see                                                          | It means                                 | Do this                                                                       |
| ---------------------------------------------------------------- | ---------------------------------------- | ----------------------------------------------------------------------------- |
| `cinderpost_oldest_waiting_seconds` keeps growing for one target | that target is down or too slow          | tell its owner. Nothing is lost for two days                                  |
| it grows for all targets                                         | we're too slow, or have no network       | look at `cinderpost_loop_delay_max_seconds` and at the log                    |
| `cinderpost_tries_total{outcome="dead"}` goes up                 | events were given up                     | find them with `list`, and send them again with `retry` when the target works |
| senders get 503                                                  | too much is waiting, or the disk is full | `/health` and the log say which one                                           |
| `cinderpost_bugs_total` goes up                                  | something happened that we didn't expect | the log has the whole story under `bug`                                       |
````
:::

What's left in `lab` is `send.ts`, `flood.ts` and `chaos.ts`. The others belong to their lessons.

## Self-check

> [!CHECK]
> - In what order do you stop things, and why is the database last?
> - Why is a 503 sometimes the most honest answer?
> - What does chaos with `SIGKILL` show that a test of a single function can't?
> - Which promises does cinderpost make, and which one does it explicitly not make?

## Checkpoint

Level 2 is done. You've built a service of about 1,500 lines that strangers can reach, that keeps its promises when it's shot, and that can tell you how it's doing. Along the way, you've found mistakes that no single test had shown: a rest that was much too long, and a measuring tool that saw nothing.

In level 3, you'll build something that others import: **smeltpack**, a bundler, with a parser for JavaScript, a graph of modules, and source maps.

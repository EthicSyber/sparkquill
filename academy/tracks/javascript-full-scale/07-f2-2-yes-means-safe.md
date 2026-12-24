---
title: "F2.2: Yes means safe"
group: "Level 2: Running (cinderpost)"
summary: Keep every event in SQLite before you say yes - see what kill -9 does to a clever shortcut, share one commit among many requests, and change tables without losing data.
decks: [web-dev, sql]
tags: [javascript, web, sql]
---
## What you'll build

```text
$ node lab/flood.ts 20000 50
20000 taken in 1.2 s, 16862 per second
half in 2.4 ms, 99 of 100 in 11.1 ms

$ node src/main.ts list --last 2
20000  2026-12-24T09:56:45.666Z  shop  my1e0aww-19999  533 bytes
19999  2026-12-24T09:56:45.666Z  shop  my1e0aww-19998  533 bytes

$ node src/main.ts show 20000
{"id":"my1e0aww-19999","note":"xxxxx...
```

And if you kill it in the middle, with no warning at all, not a single event that it said yes to is missing.

## What you'll learn

- What "yes" means between two computers
- SQLite in Node, without installing anything
- `fsync`: when data is really on the disk
- **Group commit**: 16,000 safe answers per second instead of 5,000
- A test with `kill -9`
- Tables that change while the data stays

## Step 1: who has the event now?

A sender keeps an event until you answer with 2xx. If you don't, it tries again later, often for days. **The moment you say yes, it forgets the event.** From then on, you're the only one who has it.

So the order is: write, make sure, say yes. Everything in this lesson follows from this one sentence.

## Break it: say yes first

Writing takes time, so here's a clever version. It says yes at once, collects the events, and writes them once a second:

```ts
/** Looks clever: says yes at once, and writes to the disk once a second. */
import { readFileSync } from "node:fs";
import { parseConfig } from "../src/core/config.ts";
import { createIntake, type Delivery } from "../src/intake.ts";
import { Store } from "../src/store.ts";

const store = new Store("cinderpost.db");
let later: Delivery[] = [];
setInterval(() => {
  for (const delivery of later) void store.accept(delivery);
  later = [];
}, 1_000);

const inbox = {
  accept(delivery: Delivery) {
    later.push(delivery);
    return Promise.resolve("new" as const);
  },
};
const config = parseConfig(readFileSync("cinderpost.json", "utf8"), process.env);
createIntake(config, inbox, () => undefined).listen(8080, "127.0.0.1");
```

`lab/flood.ts` sends signed events as fast as it can, and writes down which ones were taken. After three seconds, we end the service with `kill -9`. The program doesn't get a chance to clean up. That's how it ends when the memory is full, when the machine crashes, or when somebody pulls the plug:

```text
$ node lab/flood.ts 200000 50
74534 taken in 3.4 s, 22193 per second
$ node lab/missing.ts
74534 were taken, and 818 of them are missing
```

818 orders that a shop has sent, that we've said yes to, and that nobody will ever hear of again. No error, no line in the log.

The version from this lesson, killed in the same way:

```text
$ node lab/flood.ts 200000 50
62323 taken in 3.4 s, 18541 per second
$ node lab/missing.ts
62323 were taken, and 0 of them are missing
```

The clever version was faster by a fifth. That's what 818 lost orders have bought.

## Step 2: a database that's one file

Node comes with SQLite: `import { DatabaseSync } from "node:sqlite"`. It's a whole database, in one file, inside our process. For a service on one machine, that's all you need, and there's no second server that can be down.

```ts
constructor(path: string) {
  this.#db = new DatabaseSync(path, { timeout: 5_000 });
  // FULL: a commit is only over when the disk has it, so it also survives a power cut.
  this.#db.exec("PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL");
  migrate(this.#db);
  this.#insert = this.#db.prepare(
    `INSERT INTO events (source, id, content_type, body, received_at) VALUES (?, ?, ?, ?, ?)
     ON CONFLICT (source, id) DO NOTHING`,
  );
}
```

- **WAL** (write-ahead log): changes go to the end of a second file first. Reading and writing don't get in each other's way, so `cinderpost list` works while the service is running.
- **`synchronous = FULL`**: "written" usually only means that the system has it in memory. If the power goes, it's gone. With `FULL`, SQLite calls `fsync` for each commit, and that only returns when the disk says that it's there.
- **`UNIQUE (source, id)`** with `ON CONFLICT DO NOTHING`: senders send again whenever they didn't hear our yes, even if we have the event already. The database notices. Asking first ("do we have it?") and inserting afterwards would leave a gap between the two.

`DatabaseSync` means that JavaScript stands still during each call. That sounds bad, and for a slow query it is. But a small insert takes some millionths of a second. What takes time is the `fsync`, and that's the next step.

> [!NOTE]
> `kill -9` tests that the **program** can end at any moment. It doesn't test a power cut, since the system goes on and writes out what it has. For that, we rely on SQLite, which is tested for exactly this, and on `FULL`.

## Step 3: share the commit

One commit for each event is safe, and slow:

```text
one commit each     20000 taken in 3.7 s, 5342 per second
                    half in 8.2 ms, 99 of 100 in 20.6 ms

shared commits      20000 taken in 1.2 s, 16862 per second
                    half in 2.4 ms, 99 of 100 in 11.1 ms
```

Shared commits are three times faster, and **just as safe**. When 50 requests are in the house at the same time, they don't need 50 times "make sure it's on the disk". Once is enough for all of them, as long as nobody hears yes before that:

```ts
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
```

`setImmediate` means "when everything that has arrived by now has had its turn". All changes until then get into one group. Nobody waits for a fixed time: if there's only one event, it's a group of one. The more there's to do, the larger the groups become, and so it gets more efficient just when it has to.

On this computer, the disk confirms quickly. On a slower one, the difference is much larger.

**All or nothing**: if one change in the group fails, nobody gets a yes, and all of them are rolled back. That's a bit unfair to the others. But their senders try again, and "maybe" isn't an answer that you can work with.

## Step 4: tables change

In the next lesson, we'll need another table. By then, there may be a database out there with a million events. So the schema isn't a file that you change. It's a list of steps that only gets longer:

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

`user_version` is a number that SQLite keeps in the file for us. Each step and its number are in **one** transaction. If the program ends in the middle, the step hasn't happened, and the next start does it again.

And if the file comes from a **newer** version? Then somebody has gone back to an old program. It doesn't know what the new tables mean, so it refuses to start instead of guessing.

## Step 5: kill it in a test

```ts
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

A second process keeps events and prints the id of each one that's safe. After 300, it's shot. Then we open the file and look: everything that was printed has to be there.

There may be **more** in the file than was printed, and that's fine: kept, but the yes didn't get through any more. The sender will send it again, and we'll say "known". The other way round must never happen.

```text
$ npm run check
...
ℹ tests 40
ℹ pass 40
```

## Practice

**1.** `lab/missing.ts` asks for `source = 'shop' AND id = ?`. My first version only asked for `id = ?`. It gave the same answer, but with 62,000 events it hadn't finished after a minute. Why?

:::answer
There's an index on `(source, id)`, from the `UNIQUE`. It's sorted by source first. Without a source, it's like a phone book when you only know the first name: you have to read all of it, 62,000 times. With `EXPLAIN QUERY PLAN` in front of a query, SQLite tells you whether it says `SEARCH` or `SCAN`.
:::

**2.** You'd like to find events by the time they arrived, so you want an index on `received_at`. What do you do, and why don't you simply add it to the first step?

:::solution
```ts
const STEPS = [
  `CREATE TABLE events (...) STRICT`, // exactly as it was
  `CREATE INDEX events_received ON events (received_at)`,
];
```

Whoever has the program already has done step 1, and it's never done again. They'd run without the index, and you'd never find out why it's slow for them only.
:::

**3.** A sender uses the same id again for **another** body, by mistake. What happens, and what would you want to happen?

:::answer
We say 202 and "known", and the second body is gone. Saying no would be more honest: 409, "this id has another body". You'd compare the two bodies in case of a conflict. Whether you do it depends on whether your senders look at your answers.
:::

## The files

:::solution package.json
```json
{
  "name": "cinderpost",
  "version": "0.2.0",
  "description": "Takes in webhooks, keeps them, and hands them on until they arrive",
  "license": "MIT",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "scripts": {
    "start": "node src/main.ts serve",
    "test": "node --test \"test/*.test.ts\"",
    "check": "prettier --check . && eslint . && tsc && npm test"
  },
  "devDependencies": {
    "@types/node": "^24.19.5",
    "eslint": "^10.17.0",
    "prettier": "^3.10.3",
    "typescript": "^6.0.3",
    "typescript-eslint": "^8.77.0"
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

const config = (environment: Environment) =>
  object({
    port: optional(between(0, 65535), 8080),
    database: optional(text, "cinderpost.db"),
    largestBody: optional(between(1, 25_000_000), 1_000_000),
    sources: dictionary(name, object({ scheme: oneOf(...SCHEMES), secret: secretFrom(environment) })),
  });

export type Config = Infer<ReturnType<typeof config>>;
export type Source = Config["sources"] extends Map<string, infer S> ? S : never;

export function parseConfig(json: string, environment: Environment): Config {
  return parseJson(json, config(environment));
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
import { Store } from "./store.ts";

const HELP = `cinderpost serve        take in webhooks
cinderpost list         the latest events, the newest first
cinderpost show SEQ     the body of one event, byte for byte

  --config FILE   another file than cinderpost.json
  --last N        how many events to list, 20 if you don't say`;

class UsageError extends Error {}

async function serve(config: Config): Promise<void> {
  const store = new Store(config.database);
  const intake = createIntake(config, store, log);
  intake.listen(config.port, "127.0.0.1");
  await once(intake, "listening");
  log("ready", { port: (intake.address() as AddressInfo).port, sources: [...config.sources.keys()] });
}

/** For the commands that only look. The service can go on running at the same time. */
function look<T>(config: Config, at: (store: Store) => T): T {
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
    look(await config(), (store) => {
      list(store, many);
    });
  } else if (command === "show" && seq !== undefined) {
    look(await config(), (store) => {
      show(store, whole(seq));
    });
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

:::solution src/store.ts
```ts
/** Keeps every event in one SQLite file. What's accepted here survives a crash. */
import { DatabaseSync, type StatementSync } from "node:sqlite";
import type { Delivery, Inbox } from "./intake.ts";
import { migrate } from "./schema.ts";

export interface EventRow {
  readonly seq: number;
  readonly source: string;
  readonly id: string;
  readonly receivedAt: number;
  readonly bytes: number;
}

interface Change {
  readonly make: () => void;
  readonly failed: (error: unknown) => void;
  readonly done: () => void;
}

export class Store implements Inbox {
  readonly #db: DatabaseSync;
  readonly #insert: StatementSync;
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
  }

  accept({ source, id, contentType, body, receivedAt }: Delivery): Promise<"new" | "known"> {
    return this.#soon(() => {
      const { changes } = this.#insert.run(source, id, contentType, body, receivedAt);
      return changes === 1 ? "new" : "known";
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

:::solution lab/flood.ts
```ts
/** Sends signed events as fast as it can, and writes down which ones were taken.
    node lab/flood.ts HOW_MANY AT_ONCE FILE */
import { writeFileSync } from "node:fs";
import { Agent, request } from "node:http";
import { sign } from "../src/core/signature.ts";

const [many = "10000", atOnce = "50", file = "taken.txt"] = process.argv.slice(2);
const secret = process.env.SHOP_SECRET ?? "";
const agent = new Agent({ keepAlive: true, maxSockets: Number(atOnce) });
const run = Date.now().toString(36);
const taken: string[] = [];
const took: number[] = [];
let next = 0;
let failed = 0;

function send(id: string): Promise<number> {
  const seconds = Math.floor(Date.now() / 1000);
  const body = Buffer.from(JSON.stringify({ id, note: "x".repeat(500) }));
  const headers = {
    "content-length": body.length,
    "webhook-id": id,
    "webhook-timestamp": String(seconds),
    "webhook-signature": sign(secret, id, seconds, body),
  };
  return new Promise((done, failed) => {
    request({ port: 8080, method: "POST", path: "/in/shop", agent, headers }, (response) => {
      response.resume().on("end", () => {
        done(response.statusCode ?? 0);
      });
    })
      .on("error", failed)
      .end(body);
  });
}

async function worker(): Promise<void> {
  while (next < Number(many) && failed < 100) {
    const id = `${run}-${next++}`;
    const start = performance.now();
    if ((await send(id).catch(() => 0)) === 202) {
      taken.push(id);
      took.push(performance.now() - start);
    } else failed++;
  }
}

const start = performance.now();
await Promise.all(Array.from({ length: Number(atOnce) }, worker));
const seconds = (performance.now() - start) / 1000;
took.sort((a, b) => a - b);
const at = (share: number) => (took[Math.floor(took.length * share)] ?? 0).toFixed(1);
writeFileSync(file, taken.join("\n"));
console.log(
  `${taken.length} taken in ${seconds.toFixed(1)} s, ${Math.round(taken.length / seconds)} per second`,
);
console.log(`half in ${at(0.5)} ms, 99 of 100 in ${at(0.99)} ms`);
agent.destroy();
```
:::

:::solution lab/missing.ts
```ts
/** Which of the events that were taken aren't in the database? node lab/missing.ts FILE DATABASE */
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";

const [file = "taken.txt", database = "cinderpost.db"] = process.argv.slice(2);
const find = new DatabaseSync(database).prepare("SELECT 1 FROM events WHERE source = 'shop' AND id = ?");
const taken = readFileSync(file, "utf8").split("\n");
const missing = taken.filter((id) => !find.get(id));
console.log(`${taken.length} were taken, and ${missing.length} of them are missing`);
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

const wrong: [object, string][] = [
  [{}, "sources should be an object"],
  [
    { sources: {}, prot: 1 },
    'the file has an unknown key "prot". It can have port, database, largestBody, sources',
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
];
for (const [file, message] of wrong) {
  test(message, () => {
    assert.throws(() => parseConfig(JSON.stringify(file), ENVIRONMENT), { message });
  });
}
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
import { createIntake, type Delivery, type Patience } from "../src/intake.ts";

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
  { config = configOf(), patience }: { config?: Config; patience?: Patience } = {},
): Promise<Running> {
  const taken: Delivery[] = [];
  const logged: string[] = [];
  const inbox = {
    accept(delivery: Delivery) {
      taken.push(delivery);
      return Promise.resolve("new" as const);
    },
  };
  const server = createIntake(config, inbox, (event) => logged.push(event), patience);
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

export function post(url: string, body: string | Buffer, headers = signed(body)): Promise<Response> {
  return fetch(url, { method: "POST", body: new Uint8Array(Buffer.from(body)), headers });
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

:::solution test/keep-forever.ts
```ts
/** Keeps events until somebody kills it, and prints the id of each one that's safe. */
import { Store } from "../src/store.ts";
import { delivery } from "./helpers.ts";

const store = new Store(process.argv[2] ?? "");
for (let i = 0; ; i++) {
  const id = `evt-${i}`;
  await store.accept(delivery({ id }));
  process.stdout.write(`${id}\n`);
}
```
:::

:::solution test/main.test.ts
```ts
import assert from "node:assert/strict";
import { execFile, spawn } from "node:child_process";
import { once } from "node:events";
import { writeFileSync } from "node:fs";
import { type AddressInfo, createServer } from "node:net";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { test } from "node:test";
import { folder, post, SECRET } from "./helpers.ts";

const MAIN = join(import.meta.dirname, "../src/main.ts");

function cinderpost(cwd: string, ...args: string[]): Promise<{ code: unknown; out: string; err: string }> {
  return new Promise((done) => {
    const child = execFile(
      process.execPath,
      [MAIN, ...args],
      { cwd, env: { SHOP: SECRET } },
      (_, out, err) => {
        done({ code: child.exitCode, out, err });
      },
    );
  });
}

test("the whole program: serve, send, list, show", async (t) => {
  const cwd = folder(t);
  const config = { port: 0, sources: { shop: { scheme: "standard", secret: "SHOP" } } };
  writeFileSync(join(cwd, "cinderpost.json"), JSON.stringify(config));
  assert.match((await cinderpost(cwd, "list")).err, /there's no cinderpost.db yet/);

  const service = spawn(process.execPath, [MAIN, "serve"], { cwd, env: { SHOP: SECRET } });
  t.after(() => service.kill());
  const lines = createInterface(service.stdout)[Symbol.asyncIterator]();
  const { value: first } = await lines.next();
  const { port } = JSON.parse(first ?? "") as { port: number };
  assert.equal((await post(`http://127.0.0.1:${port}/in/shop`, '{"order": 1}')).status, 202);

  assert.match((await cinderpost(cwd, "list")).out, /^1 {2}\S+Z {2}shop {2}evt_1 {2}12 bytes\n$/);
  assert.equal((await cinderpost(cwd, "show", "1")).out, '{"order": 1}');
  assert.deepEqual(await cinderpost(cwd, "show", "2"), {
    code: 2,
    out: "",
    err: "cinderpost: there's no event 2\n",
  });
});

test("a missing config is one line, not a stack", async (t) => {
  const { code, err } = await cinderpost(folder(t), "serve");
  assert.equal(code, 2);
  assert.match(err, /^cinderpost: ENOENT.*cinderpost.json'\n$/);
});

test("a second one with the same port says so, and ends", async (t) => {
  const cwd = folder(t);
  const other = createServer().listen(0, "127.0.0.1");
  await once(other, "listening");
  t.after(() => other.close());
  const { port } = other.address() as AddressInfo;
  writeFileSync(join(cwd, "cinderpost.json"), JSON.stringify({ port, sources: {} }));
  const { code, err } = await cinderpost(cwd, "serve");
  assert.equal(code, 2);
  assert.match(err, /^cinderpost: listen EADDRINUSE/);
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
  assert.equal(await store.accept(delivery({ id: "a", body })), "new");
  assert.equal(await store.accept(delivery({ id: "a" })), "known");
  assert.equal(await store.accept(delivery({ id: "a", source: "github" })), "new"); // ids are per source
  store.close();
  const again = new Store(path);
  assert.deepEqual(again.body(1), body);
  assert.equal(again.latest(10).length, 2);
  again.close();
});

test("the same event twice in one group is new only once", async (t) => {
  const store = new Store(join(folder(t), "a.db"));
  const outcomes = await Promise.all([store.accept(delivery()), store.accept(delivery())]);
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
  const outcomes = await Promise.allSettled(["a", "bad", "c"].map((id) => store.accept(delivery({ id }))));
  assert.deepEqual(
    outcomes.map((o) => o.status),
    ["rejected", "rejected", "rejected"],
  );
  assert.deepEqual(store.latest(10), []);
  assert.equal(await store.accept(delivery({ id: "c" })), "new"); // and it goes on working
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

`lab/naive.js` and `lab/slow.ts` have done their job. In `package.json`, `start` is now `node src/main.ts serve`.

## Self-check

> [!CHECK]
> - When may you say yes, and what does the sender do then?
> - What's the difference between "written" and "on the disk"?
> - Why are shared commits just as safe as single ones?
> - What may be different between what was printed and what's in the file, and what may not?

## Checkpoint

What we've taken, we have. Now it has to get to those who want it, and they won't always be there. Next: [F2.3: Hand it on](/tracks/javascript-full-scale/f2-3-hand-it-on).

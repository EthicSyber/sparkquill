---
title: "F2.1: The front door"
group: "Level 2: Running (cinderpost)"
summary: Start a service that takes in webhooks from strangers - read bodies as bytes with a limit, check signatures without giving anything away, and cut off whoever is too slow.
decks: [web-dev, http-status-codes]
tags: [javascript, web, hardening]
---
## What you'll build

Level 2 is one program: **cinderpost**. When something happens in a shop, on GitHub or at your bank, they can tell you with a **webhook**: they send a POST request to an address of yours. cinderpost takes these in and hands them on to everybody who wants them. It runs for weeks, on a port that the whole internet can reach.

```text
$ node lab/send.ts '{"order": 1}' evt_1
202 taken
$ node lab/send.ts '{"order": 1}' evt_1
202 taken
$ curl -d '{}' localhost:8080/in/shop
a header is missing: webhook-id, webhook-timestamp or webhook-signature
```

And on the side of the service, one line of JSON for each thing that happened:

```text
{"at":"2026-12-24T09:52:21.284Z","event":"ready","port":8080,"sources":["github","shop"]}
{"at":"2026-12-24T09:52:22.287Z","event":"taken","source":"shop","id":"evt_1","bytes":12,"outcome":"new"}
{"at":"2026-12-24T09:52:22.365Z","event":"taken","source":"shop","id":"evt_1","bytes":12,"outcome":"known"}
```

## What you'll learn

- What changes when a program never ends, and strangers decide what it gets
- Bodies are **bytes**, not text
- Signatures: HMAC, a time limit, and comparing without a hint
- Limits for everything: size, time and connections
- Tests that decide about every single byte on the wire

## The plan for level 2

| Lesson | cinderpost can now... |
|---|---|
| F2.1 | take in signed webhooks, and not be brought down by a stranger |
| F2.2 | keep them, even if somebody pulls the plug |
| F2.3 | hand them on, and try again for two days |
| F2.4 | let strangers choose where to, without letting them inside |
| F2.5 | tell you how it's doing, and run for weeks without growing |
| F2.6 | be stopped and started under load without losing anything |

It has **no** dependencies at all when it runs. Everything it needs comes with Node, and the tools for development are the same as in level 1.

A program that you start, use and close can be a bit careless. If it eats too much memory, it's over in a second anyway. A service has nobody who starts it again with a sigh. And an open port gets visitors within minutes that nobody has invited.

## Break it: the obvious version

This is about what you find when you search for "node webhook signature":

```js
import { createHmac } from "node:crypto";
import { createServer } from "node:http";

createServer((request, response) => {
  let body = "";
  request.on("data", (part) => (body += part));
  request.on("end", () => {
    const right = createHmac("sha256", process.env.GITHUB_SECRET).update(body).digest("hex");
    const good = request.headers["x-hub-signature-256"] === `sha256=${right}`;
    if (good) console.log("taken", JSON.parse(body));
    response.writeHead(good ? 200 : 401).end();
  });
}).listen(8081);
```

It works. Try it with a real webhook, and it says 200. Now send the event `{"customer": "Zoë"}` twice, with a right signature. The first time in one piece, the second time in two, with a short pause:

```text
in one part: HTTP/1.1 200 OK
in two parts: HTTP/1.1 401 Unauthorized
```

`ë` has two bytes in UTF-8. The cut went right through it. `body += part` turns each part into text by itself, and half a letter becomes `�`. So the text isn't what was signed any more. In real life, this happens for one customer in a few thousand, and only sometimes. Good luck finding it.

Now somebody sends 400 MB. They don't know the secret, and they don't need it:

```text
memory before: 64 MB
memory after:  573 MB
```

With 600 MB it's over, for everybody:

```text
RangeError: Invalid string length
```

**A stranger without a password has switched off your service with one request.** The check of the signature came too late: to check, you have to read first.

## Step 1: read bytes, and not too many

```ts
export async function readBody(request: IncomingMessage, largest: number): Promise<Buffer> {
  const tooLarge = new Refusal(413, `a body can have ${largest} bytes`);
  if (Number(request.headers["content-length"] ?? 0) > largest) throw tooLarge;
  const parts: Buffer[] = [];
  let size = 0;
  // Leaving the loop would normally close the connection, and we still want to answer.
  for await (const part of request.iterator({ destroyOnReturn: false }) as AsyncIterable<Buffer>) {
    size += part.length;
    if (size > largest) throw tooLarge;
    parts.push(part);
  }
  return Buffer.concat(parts);
}
```

- `Buffer.concat` puts the parts together **as bytes**. Nobody turns anything into text here. What was signed is what's checked, and later it's what's handed on.
- `content-length` is what they **say**. If that's too much already, we don't read at all. But they can also leave it out, or send something else, so we count for ourselves too.
- `destroyOnReturn: false`: leaving a `for await` loop closes the thing that's being read. Here that's the connection, and then nobody would hear our 413.

The same 600 MB again: `status 413`, and the memory stays at 83 MB.

> [!NOTE]
> Always calculate the worst case. 250 connections with 1 MB each are 250 MB. That's why `intake.ts` sets `maxConnections` to 250. A limit for each request isn't enough if nobody limits the requests.

## Step 2: who's there?

Anybody can send something to an open address. So the sender signs: both sides know a secret, and the sender calculates an **HMAC** of the body with it. That's a checksum that you can only calculate if you have the secret.

There are two ways to do it here. GitHub has its own headers, and many others follow [Standard Webhooks](https://www.standardwebhooks.com):

```ts
function standard(secret: string, headers: Headers, body: Buffer, now: number): Verdict {
  const id = only(headers, "webhook-id");
  const at = only(headers, "webhook-timestamp");
  const given = only(headers, "webhook-signature");
  if (!id || !at || !given)
    return no("a header is missing: webhook-id, webhook-timestamp or webhook-signature");
  if (id.includes(".")) return no("webhook-id can't have a dot in it"); // see below: dots separate the parts
  if (!/^\d{1,12}$/.test(at)) return no("webhook-timestamp should be in whole seconds");
  if (Math.abs(now - Number(at) * 1000) > TOLERANCE) return no("webhook-timestamp is too far from now");
  const right = sign(secret, id, Number(at), body);
  // While a sender changes its secret, it signs with both, so there can be several.
  return given.split(" ").some((one) => same(one, right)) ? { ok: true, id } : no("the signature is wrong");
}
```

Three attacks are stopped in these few lines:

1. **Another body.** The signature doesn't fit.
2. **The same one again.** Somebody records a real webhook, "pay 100 to Sam", and sends it a hundred times. The time is part of what's signed, so after five minutes it's worthless. Within these five minutes, the id gives it away: the next lesson remembers all of them.
3. **Guessing letter by letter.** `===` stops at the first difference, so a nearly right signature takes a tiny bit longer. Somebody who measures often enough can find it out, one letter after another. `timingSafeEqual` always takes the same time.

```ts
/** Takes as long for a nearly right one as for a wrong one. */
function same(given: string, right: string): boolean {
  const [a, b] = [Buffer.from(given), Buffer.from(right)];
  return a.length === b.length && timingSafeEqual(a, b);
}
```

`only` is about something else: the id will be written into the log and shown in a terminal. So it has to be short, and made of plain signs. A line break in there could write a second line into the log that looks like one of ours.

The test uses the examples from the documentation of GitHub and from the Standard Webhooks libraries. If you test your signature only against your own function, two equal mistakes look like a success.

> [!PITFALL]
> `JSON.parse(body)` and then `JSON.stringify(...)` to check the signature? That gives you other bytes: other spaces, other escapes. The signature has to be checked on exactly what arrived, before anybody looks inside.

## Step 3: whoever is too slow has to go

A request doesn't have to be large to be a problem. This program opens 300 connections, says that 1,000 bytes are coming, and then sends one per second:

```ts
/** Opens many connections and says very little on each: node lab/slow.ts PORT HOW_MANY */
import { connect } from "node:net";

const [port = "8080", many = "300"] = process.argv.slice(2);
let open = 0;
for (let i = 0; i < Number(many); i++) {
  const socket = connect(Number(port), "127.0.0.1", () => {
    open++;
    socket.write("POST /in/shop HTTP/1.1\r\nHost: x\r\nContent-Length: 1000\r\n\r\n");
  });
  const drip = setInterval(() => socket.write("a"), 1_000);
  socket.on("error", () => undefined);
  socket.on("close", () => {
    open--;
    clearInterval(drip);
  });
}
const started = Date.now();
setInterval(() => {
  console.log(`${Math.round((Date.now() - started) / 1000)} s: ${open} connections open`);
}, 5_000);
```

Each open connection needs a **file descriptor**, and the system only gives a program so many. On this computer, both services were allowed 200 files. Then somebody with a normal request came by:

```text
         the obvious version        cinderpost
 5 s     178 connections open       178 connections open
15 s     178 connections open       178 connections open
20 s     178 connections open         0 connections open
25 s     178 connections open         0 connections open
```

For the first 15 seconds, nobody else got through on either one. But then cinderpost closed them all, and answered again. The other one stays unreachable. The slow ones cost the attacker nothing: no computing time, no bandwidth.

It's three numbers:

```ts
export const PATIENCE: Patience = { headers: 5_000, request: 15_000, check: 1_000 };
```

Node has such limits by itself, but they're generous: 60 seconds for the headers and 5 minutes for the request. You know your visitors better. A webhook has a few kilobytes, so 15 seconds are plenty.

> [!NOTE]
> An attacker with patience connects again. A single program can't fully defend itself against that. In front of cinderpost there's a web server such as Caddy, which brings https. That's also the right place for a limit per visitor.

## Step 4: one way in

```ts
  async function take(request: IncomingMessage): Promise<void> {
    const name = /^\/in\/([a-z0-9-]+)$/.exec(request.url ?? "")?.[1];
    const source = name === undefined ? undefined : config.sources.get(name);
    if (name === undefined || source === undefined) throw new Refusal(404, "there's nothing here");
    if (request.method !== "POST") throw new Refusal(405, "send it with POST");
    const body = await readBody(request, config.largestBody);
    const verdict = verify(source, request.headers, body, Date.now());
    if (!verdict.ok) {
      log("refused", { source: name, problem: verdict.problem, from: request.socket.remoteAddress });
      throw new Refusal(401, verdict.problem);
    }
    const contentType = request.headers["content-type"] ?? "application/octet-stream";
    const delivery = { source: name, id: verdict.id, contentType, body, receivedAt: Date.now() };
    const outcome = await inbox.accept(delivery);
    log("taken", { source: name, id: verdict.id, bytes: body.length, outcome });
  }
}
```

The order isn't a coincidence. The cheap questions come first: is there such an address? Is it a POST? Only then do we read, and only then do we calculate.

Every "no" is a `Refusal` with a status. `handle` is the only place that turns errors into answers:

```ts
async function handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
  try {
    await take(request);
    answer(response, 202, "taken");
  } catch (error) {
    if (request.destroyed && !request.complete) return; // they hung up: nobody's left to answer
    if (!(error instanceof Refusal)) log("bug", { error: error instanceof Error ? error.stack : error });
    const refusal = error instanceof Refusal ? error : new Refusal(500, "that's our fault");
    if (!request.complete) response.setHeader("connection", "close"); // the rest of the body can stay there
    answer(response, refusal.status, refusal.message);
  }
}
```

- They hung up in the middle? That's not an error of ours. There's nobody left to answer.
- It isn't a `Refusal`? Then it's a bug. The log gets everything, and the stranger gets "that's our fault". A stack trace would tell them about our files.
- **No request may bring the service down.** An error that nobody catches ends the whole process, and with it all the other requests.

`Inbox` is only an interface with one method. In this lesson, a small class keeps the ids in memory. The next one puts a database there, and `intake.ts` won't notice.

## Step 5: secrets have names

```json
{
  "port": 8080,
  "sources": {
    "github": { "scheme": "github", "secret": "GITHUB_SECRET" },
    "shop": { "scheme": "standard", "secret": "SHOP_SECRET" }
  }
}
```

`GITHUB_SECRET` isn't the secret. It's the name of an **environment variable** that has it. So the config can go into Git. And somebody who writes the secret itself in there is stopped at the start:

```text
cinderpost: sources.shop.secret should be the name of an environment variable, such as SHOP_SECRET
```

A service should check everything at the start, and then either run or say why not. If a secret is missing, you want to know now, and not when the first webhook arrives at night.

## Step 6: test the wire

`fetch` is too polite for these tests. It sends everything properly and in one go. So `raw` opens a plain connection, and the test decides about every byte:

```ts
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
```

The patience is a parameter. So the test doesn't wait for 15 seconds, only for 400 ms.

```text
$ npm run check
...
ℹ tests 32
ℹ pass 32
```

## Practice

**1.** GitLab does it more simply: it sends the secret itself in the header `X-Gitlab-Token`, and an id in `X-Gitlab-Event-UUID`. Add the scheme `gitlab`. What's worse about this way?

:::solution
```ts
function gitlab(secret: string, headers: Headers): Verdict {
  const id = only(headers, "x-gitlab-event-uuid");
  const given = only(headers, "x-gitlab-token");
  if (!id || !given) return no("a header is missing: x-gitlab-event-uuid or x-gitlab-token");
  return same(given, secret) ? { ok: true, id } : no("the token is wrong");
}
```

It also needs `"gitlab"` in `SCHEMES`, and a third case in `verify`. The compiler doesn't notice if you forget the second one, because of the `? :`. With a `switch`, it would.

What's worse: the token says who's talking, but nothing about the body. Whoever sees one request, in a log for example, can send whatever they like from then on.
:::

**2.** In GitHub's way, neither the time nor the id is part of the signature. What can somebody do who got hold of one single real request?

:::answer
Send it again, also next year, and with a new id every time. It looks new, and the signature is right. What's left is to look into the body, where most events have an id and a time of their own. That's a job for whoever uses the event, and the documentation of your service should say so.
:::

**3.** Why does `standard` refuse ids with a dot?

:::hint
What's signed is `id.time.body`. Find two different webhooks that give the same text.
:::

:::answer
The id `a` with the time `1700000000` and the body `1700000099.pay` gives the same text as the id `a.1700000000` with the time `1700000099` and the body `pay`. One signature would be right for both. Whenever you join parts before you sign them, make sure that there's only one way to take them apart.
:::

## The files

:::solution package.json
```json
{
  "name": "cinderpost",
  "version": "0.1.0",
  "description": "Takes in webhooks, keeps them, and hands them on until they arrive",
  "license": "MIT",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "scripts": {
    "start": "node src/main.ts",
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

:::solution tsconfig.json
```json
{
  "compilerOptions": {
    "target": "es2024",
    "module": "nodenext",
    "types": ["node"],
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "erasableSyntaxOnly": true,
    "verbatimModuleSyntax": true,
    "allowImportingTsExtensions": true,
    "skipLibCheck": true,
    "noEmit": true
  },
  "include": ["src", "test", "lab"]
}
```
:::

:::solution eslint.config.js
```js
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

const decides = "The core gets values and returns values. Do this at the edge, and hand the result in.";

export default defineConfig(
  {
    files: ["**/*.ts"],
    extends: [tseslint.configs.strictTypeChecked],
    languageOptions: { parserOptions: { projectService: true } },
    rules: {
      // node:test returns a promise from test(), and the runner waits for it by itself
      "@typescript-eslint/no-floating-promises": [
        "error",
        { allowForKnownSafeCalls: [{ from: "package", package: "node:test", name: ["test"] }] },
      ],
      "@typescript-eslint/restrict-template-expressions": ["error", { allowNumber: true }],
    },
  },
  {
    files: ["src/core/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["node:*", "!node:crypto", "!node:util"], message: decides },
            { group: ["../*"], message: decides },
          ],
        },
      ],
      "no-restricted-globals": [
        "error",
        ...["fetch", "process", "console", "setTimeout", "performance"].map((name) => ({
          name,
          message: decides,
        })),
      ],
      "no-restricted-properties": [
        "error",
        { object: "Date", property: "now", message: decides },
        { object: "Math", property: "random", message: decides },
      ],
    },
  },
);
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

:::solution src/core/signature.ts
```ts
/** Who sent this? Two common ways to sign a webhook, checked without giving anything away. */
import { createHmac, timingSafeEqual } from "node:crypto";

export const SCHEMES = ["github", "standard"] as const;
export type Scheme = (typeof SCHEMES)[number];

/** One value for each name, which is what Node makes of the headers that we need. */
export type Headers = Readonly<Record<string, string | readonly string[] | undefined>>;

export type Verdict =
  { readonly ok: true; readonly id: string } | { readonly ok: false; readonly problem: string };

const TOLERANCE = 5 * 60_000;

export function verify(
  { scheme, secret }: { readonly scheme: Scheme; readonly secret: string },
  headers: Headers,
  body: Buffer,
  now: number,
): Verdict {
  return scheme === "github" ? github(secret, headers, body) : standard(secret, headers, body, now);
}

function github(secret: string, headers: Headers, body: Buffer): Verdict {
  const id = only(headers, "x-github-delivery");
  const given = only(headers, "x-hub-signature-256");
  if (!id || !given) return no("a header is missing: x-github-delivery or x-hub-signature-256");
  const right = `sha256=${createHmac("sha256", secret).update(body).digest("hex")}`;
  return same(given, right) ? { ok: true, id } : no("the signature is wrong");
}

function standard(secret: string, headers: Headers, body: Buffer, now: number): Verdict {
  const id = only(headers, "webhook-id");
  const at = only(headers, "webhook-timestamp");
  const given = only(headers, "webhook-signature");
  if (!id || !at || !given)
    return no("a header is missing: webhook-id, webhook-timestamp or webhook-signature");
  if (id.includes(".")) return no("webhook-id can't have a dot in it"); // see below: dots separate the parts
  if (!/^\d{1,12}$/.test(at)) return no("webhook-timestamp should be in whole seconds");
  if (Math.abs(now - Number(at) * 1000) > TOLERANCE) return no("webhook-timestamp is too far from now");
  const right = sign(secret, id, Number(at), body);
  // While a sender changes its secret, it signs with both, so there can be several.
  return given.split(" ").some((one) => same(one, right)) ? { ok: true, id } : no("the signature is wrong");
}

/** The signature of https://www.standardwebhooks.com. The time is in seconds. */
export function sign(secret: string, id: string, seconds: number, body: Buffer): string {
  const key = secret.startsWith("whsec_") ? Buffer.from(secret.slice(6), "base64") : secret;
  return `v1,${createHmac("sha256", key).update(`${id}.${seconds}.`).update(body).digest("base64")}`;
}

/** Takes as long for a nearly right one as for a wrong one. */
function same(given: string, right: string): boolean {
  const [a, b] = [Buffer.from(given), Buffer.from(right)];
  return a.length === b.length && timingSafeEqual(a, b);
}

/** Ids are kept and printed, so they have to be short and plain. */
function only(headers: Headers, name: string): string | null {
  const value = headers[name];
  return typeof value === "string" && /^[\x21-\x7e][\x20-\x7e]{0,499}$/.test(value) ? value : null;
}

function no(problem: string): Verdict {
  return { ok: false, problem };
}
```
:::

:::solution src/body.ts
```ts
/** Reads the body of a request as bytes, and never more than we want. */
import type { IncomingMessage } from "node:http";

/** A request that we don't take, with the status that says why. */
export class Refusal extends Error {
  override name = "Refusal";
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function readBody(request: IncomingMessage, largest: number): Promise<Buffer> {
  const tooLarge = new Refusal(413, `a body can have ${largest} bytes`);
  if (Number(request.headers["content-length"] ?? 0) > largest) throw tooLarge;
  const parts: Buffer[] = [];
  let size = 0;
  // Leaving the loop would normally close the connection, and we still want to answer.
  for await (const part of request.iterator({ destroyOnReturn: false }) as AsyncIterable<Buffer>) {
    size += part.length;
    if (size > largest) throw tooLarge;
    parts.push(part);
  }
  return Buffer.concat(parts);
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
      if (!(error instanceof Refusal)) log("bug", { error: error instanceof Error ? error.stack : error });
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
    if (!verdict.ok) {
      log("refused", { source: name, problem: verdict.problem, from: request.socket.remoteAddress });
      throw new Refusal(401, verdict.problem);
    }
    const contentType = request.headers["content-type"] ?? "application/octet-stream";
    const delivery = { source: name, id: verdict.id, contentType, body, receivedAt: Date.now() };
    const outcome = await inbox.accept(delivery);
    log("taken", { source: name, id: verdict.id, bytes: body.length, outcome });
  }
}

function answer(response: ServerResponse, status: number, message: string): void {
  response.writeHead(status, { "content-type": "text/plain; charset=utf-8" }).end(`${message}\n`);
}
```
:::

:::solution src/log.ts
```ts
/** One line of JSON for each thing that happened. */
export type Log = (event: string, details?: Readonly<Record<string, unknown>>) => void;

export const toStdout: Log = (event, details = {}) => {
  process.stdout.write(`${JSON.stringify({ at: new Date().toISOString(), event, ...details })}\n`);
};
```
:::

:::solution src/main.ts
```ts
/** Starts the service. Everything it needs is put together here. */
import { once } from "node:events";
import { readFile } from "node:fs/promises";
import type { AddressInfo } from "node:net";
import { parseArgs } from "node:util";
import { parseConfig } from "./core/config.ts";
import { ShapeError } from "./core/shape.ts";
import { createIntake, type Inbox } from "./intake.ts";
import { toStdout as log } from "./log.ts";

/** Good enough for one lesson: it's all gone when the program ends. */
class Memory implements Inbox {
  readonly #seen = new Set<string>();
  accept({ source, id }: { source: string; id: string }): Promise<"new" | "known"> {
    const key = `${source} ${id}`;
    const outcome = this.#seen.has(key) ? "known" : "new";
    this.#seen.add(key);
    return Promise.resolve(outcome);
  }
}

const { values } = parseArgs({ options: { config: { type: "string", default: "cinderpost.json" } } });

try {
  const config = parseConfig(await readFile(values.config, "utf8"), process.env);
  const intake = createIntake(config, new Memory(), log);
  intake.listen(config.port, "127.0.0.1");
  await once(intake, "listening");
  log("ready", { port: (intake.address() as AddressInfo).port, sources: [...config.sources.keys()] });
} catch (error) {
  const expected = error instanceof ShapeError || (error instanceof Error && "code" in error);
  if (!expected) throw error; // a bug of ours: show all of it
  console.error(`cinderpost: ${error.message}`);
  process.exitCode = 2;
}
```
:::

:::solution lab/send.ts
```ts
/** Sends one signed webhook, as a shop would: node lab/send.ts '{"order": 1}' */
import { randomUUID } from "node:crypto";
import { sign } from "../src/core/signature.ts";

const [text = '{"order": 1}', id = randomUUID()] = process.argv.slice(2);
const seconds = Math.floor(Date.now() / 1000);
const body = Buffer.from(text);
const response = await fetch("http://127.0.0.1:8080/in/shop", {
  method: "POST",
  headers: {
    "content-type": "application/json",
    "webhook-id": id,
    "webhook-timestamp": String(seconds),
    "webhook-signature": sign(process.env.SHOP_SECRET ?? "", id, seconds, body),
  },
  body,
});
console.log(response.status, (await response.text()).trim());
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
  [{ sources: {}, prot: 1 }, 'the file has an unknown key "prot". It can have port, largestBody, sources'],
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
import type { AddressInfo } from "node:net";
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

:::solution test/signature.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { type Headers, sign, verify } from "../src/core/signature.ts";
import { SECRET } from "./helpers.ts";

const HELLO = Buffer.from("Hello, World!");
const GITHUB = { scheme: "github", secret: "It's a Secret to Everybody" } as const;
const GITHUB_HEADERS = {
  "x-github-delivery": "72d3162e",
  "x-hub-signature-256": "sha256=757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17",
};

test("the example from GitHub's documentation passes", () => {
  assert.deepEqual(verify(GITHUB, GITHUB_HEADERS, HELLO, 0), { ok: true, id: "72d3162e" });
});

const BODY = Buffer.from('{"test": 2432232314}');
const ID = "msg_p5jXN8AQM9LWM0D4loKWxJek";
const AT = 1_614_265_330;
const STANDARD = { scheme: "standard", secret: SECRET } as const;
const HEADERS = {
  "webhook-id": ID,
  "webhook-timestamp": String(AT),
  "webhook-signature": "v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE=",
};

test("the example from the Standard Webhooks libraries passes, and we sign the same way", () => {
  assert.deepEqual(verify(STANDARD, HEADERS, BODY, AT * 1000), { ok: true, id: ID });
  assert.equal(sign(SECRET, ID, AT, BODY), HEADERS["webhook-signature"]);
});

test("one right signature among several is enough", () => {
  const both = { ...HEADERS, "webhook-signature": `v1,AAAA ${HEADERS["webhook-signature"]}` };
  assert.ok(verify(STANDARD, both, BODY, AT * 1000).ok);
});

const refused: [string, Headers, Buffer, number, RegExp][] = [
  ["another body", HEADERS, Buffer.from('{"test": 1}'), 0, /signature is wrong/],
  ["another id", { ...HEADERS, "webhook-id": "msg_2" }, BODY, 0, /signature is wrong/],
  ["another time", { ...HEADERS, "webhook-timestamp": String(AT + 1) }, BODY, 0, /signature is wrong/],
  ["an old one", HEADERS, BODY, 5 * 60_000 + 1, /too far from now/],
  ["one from the future", HEADERS, BODY, -5 * 60_000 - 1, /too far from now/],
  ["a time that's no number", { ...HEADERS, "webhook-timestamp": "NaN" }, BODY, 0, /whole seconds/],
  ["no signature", { ...HEADERS, "webhook-signature": undefined }, BODY, 0, /missing/],
  ["an id with a dot", { ...HEADERS, "webhook-id": "a.1" }, BODY, 0, /dot/],
  ["an id with a line break", { ...HEADERS, "webhook-id": "a\nb" }, BODY, 0, /missing/],
];
for (const [name, headers, body, late, problem] of refused) {
  test(`refused: ${name}`, () => {
    const verdict = verify(STANDARD, headers, body, AT * 1000 + late);
    assert.ok(!verdict.ok);
    assert.match(verdict.problem, problem);
  });
}

test("a GitHub signature for another body is refused", () => {
  assert.ok(!verify(GITHUB, GITHUB_HEADERS, Buffer.from("Hello, World?"), 0).ok);
});
```
:::

`.prettierrc` is `{ "printWidth": 110 }`, `.prettierignore` has the line `package-lock.json`, and `.gitignore` has `node_modules` and `*.db*`. Then `npm install`, and start it with two secrets of 16 characters or more:

```bash
export GITHUB_SECRET=... SHOP_SECRET=...
npm start
```

## Self-check

> [!CHECK]
> - Why is `body += part` wrong, although it nearly always works?
> - What does a stranger need to crash the obvious version?
> - What does the time in the signature protect you from, and what does the id do?
> - What's the difference between a limit for the size and a limit for the time?

## Checkpoint

The door is solid. But whatever comes in is gone when the program ends, and we've already told the sender "taken". Next: [F2.2: Yes means safe](/tracks/javascript-full-scale/f2-2-yes-means-safe) makes that a promise.

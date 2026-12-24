---
title: "F2.4: Where strangers point"
group: "Level 2: Running (cinderpost)"
summary: Let others choose where events go without opening your network to them - server-side request forgery, why checking the text of an address fails, and a guard at the only place that counts.
decks: [web-dev]
tags: [javascript, web, hardening]
---
## What you'll build

Until now, only we could add a target. Now everybody who has a token can do it, and gets a secret for checking our signatures:

```text
$ curl -X PUT -H "authorization: Bearer $OFFICE_TOKEN" localhost:8081/targets/crm \
    -d '{"url": "https://crm.example/hook", "from": ["shop"]}'
{"name":"crm","secret":"whsec_VW9hRQK8dAtH7vj/ZInUzyFHVXlZ3qwA"}
```

And if somebody tries to send our events to a place **inside** our network, they get nowhere:

```text
$ node src/main.ts list
1  2026-12-24T10:03:58.153Z  shop  5cb6dca6-b023-4c2d-98a8-054605bcfc87  12 bytes
      ...
      crm: waiting, tries: 1, we don't send to this address, next at 2026-12-24T10:04:02.320Z
```

## What you'll learn

- **SSRF** (server-side request forgery): how a server becomes a tool for somebody else
- Why the text of an address says little about where it leads
- Which addresses are really on the internet
- Checking at the moment of use, not before
- An API that shows a secret exactly once

## The danger

cinderpost stands inside your network. It can reach things that the internet can't: the database, the admin page of the router, port 8081 with our own office. Many of these don't ask for a password, because "only we can get here anyway".

In a cloud there's one more. At `http://169.254.169.254/`, each machine can ask about itself, and with some settings the answer includes the keys to the whole account. In 2019, somebody got at the data of about 100 million customers of the bank Capital One like this: a server was talked into asking that address.

Whoever may tell our server "send something to this address" borrows its place in the network.

## Break it: read the address

The obvious guard looks at the address and refuses everything private:

```ts
/** Checks the text of the address, and then sends. */
import { hostname } from "node:os";

const PRIVATE = /^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.)/;

async function send(address: string): Promise<string> {
  if (PRIVATE.test(new URL(address).hostname)) return "refused";
  const response = await fetch(address, { method: "POST", body: "{}" });
  return `sent, and the answer is ${(await response.text()).trim()}`;
}

for (const address of [
  "http://127.0.0.1:9100/plain",
  "http://2130706433:9100/number",
  "http://0.0.0.0:9100/zero",
  `http://${hostname()}:9100/name`,
  `http://${hostname()}:9101/`,
]) {
  console.log(address, "->", await send(address));
}
```

On port 9100, there's something that trusts everybody who can reach it. On port 9101, there's a target of a stranger that answers with a redirect:

```ts
/** Pretends to be something inside our network that trusts everybody who can reach it. */
import { createServer } from "node:http";

createServer((request, response) => {
  console.log(`inside: ${request.method} ${request.url} from ${request.socket.remoteAddress}`);
  response.end('{"key": "the password of this machine"}\n');
}).listen(9100);

/** And a target of a stranger, which sends its visitors on. */
createServer((_, response) => {
  response.writeHead(302, { location: "http://127.0.0.1:9100/redirected" }).end();
}).listen(9101);
```

```text
http://127.0.0.1:9100/plain -> refused
http://2130706433:9100/number -> refused
http://0.0.0.0:9100/zero -> sent, and the answer is {"key": "the password of this machine"}
http://vm:9100/name -> sent, and the answer is {"key": "the password of this machine"}
http://vm:9101/ -> sent, and the answer is {"key": "the password of this machine"}
```

And on the inside:

```text
inside: POST /zero from 127.0.0.1
inside: POST /name from 127.0.0.1
inside: GET /redirected from 127.0.0.1
```

The first two are caught. `2130706433` is 127.0.0.1 as a single number, and `new URL` has turned it into the usual form. Then:

- **`0.0.0.0`** means "this computer" on Linux. It wasn't on the list. There's always one that isn't.
- **A name.** Here it's the name of my computer, `vm`. But it can be any name. Everybody can make `harmless.example` lead to 127.0.0.1. It's their domain.
- **A redirect.** The address was fine. The answer said "go over there", and `fetch` went. It even turned the POST into a GET.

You could look up the name first and check the result. But then `fetch` looks it up **again**, and the DNS server of the attacker may give another answer the second time. This is called DNS rebinding.

## Step 1: what's public?

```ts
/** From IANA's list of addresses with a special purpose: networks at home and at work, clouds' own, tests. */
const CLOSED = new BlockList();
for (const range of [
  ...["0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12"],
  ...["192.0.0.0/24", "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15"],
  ...["198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4"],
  ...["2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20"],
]) {
  const [start = "", bits] = range.split("/");
  CLOSED.addSubnet(start, Number(bits), isIPv6(start) ? "ipv6" : "ipv4");
}
/** For IPv6 it's the other way round: only this part is given out at all. */
const GIVEN_OUT = new BlockList();
GIVEN_OUT.addSubnet("2000::", 3, "ipv6");

export function isPublic(ip: string): boolean {
  if (isIPv6(ip)) return GIVEN_OUT.check(ip, "ipv6") && !CLOSED.check(ip, "ipv6");
  return isIP(ip) === 4 && !CLOSED.check(ip, "ipv4");
}
```

For IPv4, the list says what's closed. It comes from the [IANA registry of special addresses](https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry.xhtml), not from my memory: nobody thinks of `100.64.0.0/10`, which some clouds and VPNs use inside.

For IPv6 it's the other way round. Only `2000::/3` is given out at all, so everything else is closed, whatever it may be used for one day. An old address in a new dress, `::ffff:10.0.0.1`, isn't in there, so it's refused too.

## Step 2: check where it counts

```ts
/** Finds the addresses of a name, and refuses if any of them isn't public.
    Node connects to exactly what this returns, so nothing can change between the look and the connection. */
export function publicLookup(find: typeof lookup = lookup): LookupFunction {
  return (host, options, done) => {
    find(host, { ...options, all: true }, (error, found) => {
      if (error) done(error, []);
      else if (found.length === 0 || !found.every(({ address }) => isPublic(address))) {
        done(new ClosedAddress(), []);
      } else if (options.all) done(null, found);
      else done(null, found[0]?.address ?? "", found[0]?.family);
    });
  };
}
```

Whenever Node opens a connection to a name, it calls a `lookup` function. We give it ours. So there's only **one** look, and Node connects to exactly what we've checked. There's no gap between checking and using, so nobody can slip anything in.

Three more holes are closed in `send.ts`:

```ts
function post(target: Target, job: Job, lookup: ReturnType<typeof publicLookup>): Promise<Answer> {
  const url = new URL(target.url);
  const secure = url.protocol === "https:";
  const host = url.hostname.replace(/^\[|\]$/g, "");
  // Node only looks up names. An address in the URL has to be checked here.
  if (!target.trusted && isIP(host) !== 0 && !isPublic(host)) throw new ClosedAddress();
  return new Promise((answer, failed) => {
    const request = (secure ? https : http).request(url, {
      method: "POST",
      agent: (target.trusted ? TRUSTED : STRANGERS)[secure ? "https:" : "http:"],
      headers: { ...headersFor(target.secret, job, Date.now()), "content-length": job.body.length },
      signal: AbortSignal.timeout(PATIENCE),
      ...(!target.trusted && { lookup }),
    });
    request.on("error", failed);
    request.on("response", (response) => {
      // The status is all we need. The rest is only read so that the connection can be used again.
      let size = 0;
      response.on("error", () => undefined);
      response.on("data", (part: Buffer) => {
        size += part.length;
        if (size > ENOUGH) response.destroy();
      });
      answer({ status: response.statusCode ?? 0, retryAfter: response.headers["retry-after"] ?? null });
    });
    request.end(job.body);
  });
}
```

- If the URL has an address instead of a name, there's nothing to look up, and `lookup` is never called. This one is easy to miss, so it's checked by itself.
- `http.request` doesn't follow redirects. That's why it replaces `fetch` here. `fetch` also has no simple way to bring your own `lookup`.
- The answer is thrown away, and after 64 KB we hang up. A target could send forever otherwise.

And why two kinds of agents? An agent keeps connections open to use them again, and then nothing is looked up. If ours and those of strangers shared one agent, a stranger could get a connection that was never checked for them.

> [!WARNING]
> The error message is the same for all closed addresses, and it doesn't say which one it was. With "connection refused" here and "no answer" there, somebody could map your network from the outside, one address after another.

## Step 3: trusted or not

`books` and `chat` run on our own computer, and that's fine: we've written them into the config ourselves. So each target knows whether it's `trusted`. From the config it's always `true`, and from the API always `false`. **Nobody can set it**, neither in the config nor in a request:

```ts
/** For the fields that a file can't decide. */
function always<T>(answer: T): Shape<T> {
  return (value, where) => {
    if (value !== undefined) throw new ShapeError(where, "can't be set here");
    return answer;
  };
}
```

For strangers, the rules are stricter from the start. Only `https`, and no password in the address:

```ts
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
```

This check is only for a quick and friendly answer. The real guard is the one in step 2, since a name that's fine today can lead somewhere else tomorrow.

`https` helps as well: things on the inside rarely have a certificate for the name that the stranger has chosen. That's a second wall, and not a reason to leave out the first.

## Step 4: the back office

```ts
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
```

- It has a **port of its own**. The web server in front only leads to 8080, so the internet never sees it.
- **The token is compared like a signature**, always in the same time. Both sides are hashed first, since `timingSafeEqual` needs the same length, and even the length would be a hint.
- **The secret is shown once.** We have to keep it, because we sign with it. But no command and no list shows it again. Whoever loses it removes the target and adds it again.
- Between the first look and the write, other requests can come in. So `PUT` looks again **after** the body has arrived. The test sends two at the same moment, and exactly one gets 201.

Removing is the harder half:

```ts
async remove(name: string): Promise<void> {
  const route = this.#routes.get(name);
  if (!route) return;
  // It gets no new events, but the name stays taken until everything is done.
  this.#routes.set(name, { ...route, target: { ...route.target, from: [] } });
  await route.lane.stop();
  await this.#tools.store.removeTarget(name, Date.now());
  this.#routes.delete(name);
}
```

The order matters: no new events first, then wait until what's on its way is over, and only then delete. The name stays taken until the end, or somebody could add a new `crm` that loses its events to the clean-up of the old one.

```text
$ npm run check
...
ℹ tests 110
ℹ pass 110
```

## Practice

**1.** When a target is registered, you could look up its name and refuse it right away if it's private. Would that be enough?

:::answer
No. At that moment, the name leads to a public address. A minute later, its owner changes it to 127.0.0.1. What was checked and what's used have to be the same thing at the same time. As an extra, friendlier answer it's fine.
:::

**2.** The owner of a target wants a new secret, without losing a single event while they change over. How do you sign in the meantime?

:::hint
Look at how `standard` in `signature.ts` reads the header.
:::

:::solution
```ts
const signature = secrets.map((secret) => sign(secret, id, seconds, job.body)).join(" ");
```

You sign with both for a while. Our own check in F2.1 already accepts several signatures in one header, and that's what it's for. In the table, the secret would become a list, and an old one would run out after a day.
:::

**3.** The guard refuses if **any** address of a name is private. Wouldn't it be friendlier to take the public ones?

:::answer
It would work. But a name that leads outside and inside at the same time isn't an accident. Somebody is trying something, or their DNS is broken. In both cases you want to see it, and not make it work somehow.
:::

## The files

:::solution cinderpost.json
```json
{
  "port": 8080,
  "sources": {
    "github": {
      "scheme": "github",
      "secret": "GITHUB_SECRET"
    },
    "shop": {
      "scheme": "standard",
      "secret": "SHOP_SECRET"
    }
  },
  "targets": {
    "books": {
      "url": "http://127.0.0.1:9001/",
      "from": ["shop"],
      "secret": "BOOKS_SECRET"
    },
    "chat": {
      "url": "http://127.0.0.1:9002/",
      "from": ["shop", "github"],
      "secret": "CHAT_SECRET"
    }
  },
  "office": {
    "port": 8081,
    "token": "OFFICE_TOKEN"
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

/** null when it isn't there. */
export function maybe<T>(shape: Shape<T>): Shape<T | null> {
  return (value, where) => (value === undefined ? null : shape(value, where));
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

:::solution src/address.ts
```ts
/** Which addresses are out there on the internet, and which are ours. */
import { lookup } from "node:dns";
import { BlockList, isIP, isIPv6, type LookupFunction } from "node:net";

/** From IANA's list of addresses with a special purpose: networks at home and at work, clouds' own, tests. */
const CLOSED = new BlockList();
for (const range of [
  ...["0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12"],
  ...["192.0.0.0/24", "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15"],
  ...["198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4"],
  ...["2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20"],
]) {
  const [start = "", bits] = range.split("/");
  CLOSED.addSubnet(start, Number(bits), isIPv6(start) ? "ipv6" : "ipv4");
}
/** For IPv6 it's the other way round: only this part is given out at all. */
const GIVEN_OUT = new BlockList();
GIVEN_OUT.addSubnet("2000::", 3, "ipv6");

export function isPublic(ip: string): boolean {
  if (isIPv6(ip)) return GIVEN_OUT.check(ip, "ipv6") && !CLOSED.check(ip, "ipv6");
  return isIP(ip) === 4 && !CLOSED.check(ip, "ipv4");
}

export class ClosedAddress extends Error {
  override name = "ClosedAddress";
  constructor() {
    super("we don't send to this address"); // and not which one it was: that's ours to know
  }
}

/** Finds the addresses of a name, and refuses if any of them isn't public.
    Node connects to exactly what this returns, so nothing can change between the look and the connection. */
export function publicLookup(find: typeof lookup = lookup): LookupFunction {
  return (host, options, done) => {
    find(host, { ...options, all: true }, (error, found) => {
      if (error) done(error, []);
      else if (found.length === 0 || !found.every(({ address }) => isPublic(address))) {
        done(new ClosedAddress(), []);
      } else if (options.all) done(null, found);
      else done(null, found[0]?.address ?? "", found[0]?.family);
    });
  };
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

export function answer(response: ServerResponse, status: number, message: string): void {
  response.writeHead(status, { "content-type": "text/plain; charset=utf-8" }).end(`${message}\n`);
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
import { createIntake } from "./intake.ts";
import { toStdout as log } from "./log.ts";
import { createOffice } from "./office.ts";
import { PostOffice } from "./post-office.ts";
import { createSend } from "./send.ts";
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
  const post = new PostOffice(config.targets, { store, send: createSend(), log });
  const intake = createIntake(config, post, log);
  // The port is also a lock: a second cinderpost fails here, before it has sent anything twice.
  const port = await listen(intake, config.port);
  const officePort =
    config.office &&
    (await listen(createOffice(config.office.token, config.sources, post, log), config.office.port));
  log("ready", {
    port,
    officePort,
    sources: [...config.sources.keys()],
    targets: [...post.targets.keys()],
  });
  post.look(); // what was left when we stopped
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
/** The back office: where people with the token register targets. It's never open to the internet. */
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

  constructor(targets: ReadonlyMap<string, Target>, tools: Tools & { readonly store: Store }) {
    this.#tools = tools;
    for (const [name, target] of targets) this.#open(name, target);
    for (const [name, target] of tools.store.targets()) {
      if (targets.has(name)) throw new Error(`the target ${name} is in the config and in the database`);
      this.#open(name, target);
    }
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

  `CREATE TABLE targets (
     name TEXT PRIMARY KEY,
     url TEXT NOT NULL,
     sources TEXT NOT NULL, -- a JSON list
     secret TEXT NOT NULL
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
:::

:::solution src/send.ts
```ts
/** Sends one event to one target, and always comes back with an answer. */
import { createHash } from "node:crypto";
import * as http from "node:http";
import * as https from "node:https";
import { isIP } from "node:net";
import { ClosedAddress, isPublic, publicLookup } from "./address.ts";
import type { Target } from "./core/config.ts";
import type { Answer } from "./core/retry.ts";
import { sign } from "./core/signature.ts";
import type { Job } from "./store.ts";

export type Send = (target: Target, job: Job) => Promise<Answer>;

const PATIENCE = 10_000;
const ENOUGH = 64 * 1024; // more than this we don't read, whatever they say
const KEEP = { keepAlive: true, maxFreeSockets: 10, timeout: 30_000 };

/** A connection that's kept open was checked for one kind of target, so the two kinds don't share any. */
function agents() {
  return { "http:": new http.Agent(KEEP), "https:": new https.Agent(KEEP) };
}
const TRUSTED = agents();
const STRANGERS = agents();

export function createSend(lookup = publicLookup()): Send {
  return async (target, job) => {
    try {
      return await post(target, job, lookup);
    } catch (error) {
      return { problem: reason(error) };
    }
  };
}

function post(target: Target, job: Job, lookup: ReturnType<typeof publicLookup>): Promise<Answer> {
  const url = new URL(target.url);
  const secure = url.protocol === "https:";
  const host = url.hostname.replace(/^\[|\]$/g, "");
  // Node only looks up names. An address in the URL has to be checked here.
  if (!target.trusted && isIP(host) !== 0 && !isPublic(host)) throw new ClosedAddress();
  return new Promise((answer, failed) => {
    const request = (secure ? https : http).request(url, {
      method: "POST",
      agent: (target.trusted ? TRUSTED : STRANGERS)[secure ? "https:" : "http:"],
      headers: { ...headersFor(target.secret, job, Date.now()), "content-length": job.body.length },
      signal: AbortSignal.timeout(PATIENCE),
      ...(!target.trusted && { lookup }),
    });
    request.on("error", failed);
    request.on("response", (response) => {
      // The status is all we need. The rest is only read so that the connection can be used again.
      let size = 0;
      response.on("error", () => undefined);
      response.on("data", (part: Buffer) => {
        size += part.length;
        if (size > ENOUGH) response.destroy();
      });
      answer({ status: response.statusCode ?? 0, retryAfter: response.headers["retry-after"] ?? null });
    });
    request.end(job.body);
  });
}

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
  if (error instanceof ClosedAddress) return error.message;
  if (!(error instanceof Error) || !("code" in error)) throw error; // not from the network: a bug of ours
  return error.code === "ABORT_ERR" ? `no answer in ${PATIENCE / 1000} seconds` : String(error.code);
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

:::solution test/address.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { isPublic } from "../src/address.ts";

const outside = ["1.1.1.1", "8.8.8.8", "172.32.0.1", "100.128.0.1", "2606:4700:4700::1111", "2a00:1450::1"];
const inside = [
  ...["127.0.0.1", "10.1.2.3", "172.16.0.1", "172.31.255.255", "192.168.1.1", "100.64.0.1", "0.0.0.0"],
  "169.254.169.254", // where clouds keep the passwords of their machines
  ...["224.0.0.1", "255.255.255.255", "::1", "::", "fe80::1", "fc00::1", "fd12::1", "ff02::1"],
  ...["::ffff:10.0.0.1", "::ffff:8.8.8.8", "64:ff9b::7f00:1", "2002:7f00:1::", "2001:db8::1", "::127.0.0.1"],
  ...["", "localhost", "1.2.3", "8.8.8.8 "],
];

for (const ip of outside)
  test(`${ip} is public`, () => {
    assert.ok(isPublic(ip));
  });
for (const ip of inside)
  test(`"${ip}" isn't public`, () => {
    assert.ok(!isPublic(ip));
  });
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
    'the file has an unknown key "prot". It can have port, database, largestBody, sources, targets, office',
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
const TARGET = { url: "http://x/", from: ["shop"], secret: "", atOnce: 2, trusted: true };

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
  const server = createOffice(TOKEN, new Map([["shop", 1]]), post, () => undefined).listen(0, "127.0.0.1");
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
import { publicLookup } from "../src/address.ts";
import { verify } from "../src/core/signature.ts";
import { createSend } from "../src/send.ts";
import { SECRET } from "./helpers.ts";

const send = createSend();
type Reply = (request: IncomingMessage, response: ServerResponse) => unknown;

async function targetOf(t: TestContext, reply: Reply) {
  const server = createServer((request, response) => void reply(request, response)).listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => {
    server.close();
    server.closeAllConnections();
  });
  const url = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
  return { url, from: [], secret: SECRET, atOnce: 1, trusted: true };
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
  const target = { url: "http://127.0.0.1:1/", from: [], secret: SECRET, atOnce: 1, trusted: true };
  assert.match(JSON.stringify(await send(target, JOB)), /ECONNREFUSED/);
});

const inside = [
  "http://127.0.0.1:PORT/",
  "http://127.1:PORT/", // the same address, in other ways to write it
  "http://2130706433:PORT/",
  "http://0x7f.0.0.1:PORT/",
  "http://0.0.0.0:PORT/",
  "http://[::1]:PORT/",
  "http://[::ffff:127.0.0.1]:PORT/",
  "http://localhost:PORT/",
];
for (const url of inside) {
  test(`a stranger's target can't be ${url}`, async (t) => {
    let calls = 0;
    const target = await targetOf(t, (_, response) => {
      calls++;
      response.end();
    });
    const address = url.replace("PORT", new URL(target.url).port);
    const answer = await send({ ...target, url: address, trusted: false }, JOB);
    assert.deepEqual(answer, { problem: "we don't send to this address" });
    assert.equal(calls, 0);
  });
}

test("a name that leads inside is refused, even if it leads outside as well", async (t) => {
  let calls = 0;
  const target = await targetOf(t, (_, response) => {
    calls++;
    response.end();
  });
  let looks = 0;
  const find = (_host: unknown, _options: unknown, done: (error: null, found: object[]) => void) => {
    looks++;
    done(
      null,
      ["1.1.1.1", "127.0.0.1"].map((address) => ({ address, family: 4 })),
    );
  };
  const url = `http://both.example:${new URL(target.url).port}/`;
  const guarded = createSend(publicLookup(find as unknown as Parameters<typeof publicLookup>[0]));
  const answer = await guarded({ ...target, url, trusted: false }, JOB);
  assert.deepEqual(answer, { problem: "we don't send to this address" });
  assert.deepEqual([looks, calls], [1, 0]);
});

test("a target that never stops talking doesn't fill our memory", async (t) => {
  let written = 0;
  const target = await targetOf(t, (_, response) => {
    response.writeHead(200);
    const more = () => {
      while (!response.destroyed && response.write(Buffer.alloc(64 * 1024))) written += 64 * 1024;
    };
    response.on("drain", more);
    more();
  });
  assert.deepEqual(await send(target, JOB), { status: 200, retryAfter: null });
  await new Promise((later) => setTimeout(later, 100));
  const soFar = written;
  await new Promise((later) => setTimeout(later, 100));
  assert.equal(written, soFar);
});
```
:::

`lab/one-line.ts` is gone. For the office, set `OFFICE_TOKEN`.

## Self-check

> [!CHECK]
> - What does a stranger win if our server sends one request for them?
> - Name three ways to write or reach 127.0.0.1 that a check of the text misses.
> - Why is the check in `lookup`, and not before the request?
> - Why do trusted targets and those of strangers have separate connections?

## Checkpoint

cinderpost is useful to others now, and it can't be used against you. Next, it runs for weeks, and you want to know how it's doing without looking all the time: [F2.5: What's it doing?](/tracks/javascript-full-scale/f2-5-whats-it-doing)

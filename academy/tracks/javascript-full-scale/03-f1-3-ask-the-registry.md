---
title: "F1.3: Ask the registry"
group: "Level 1: Solid (tinderlock)"
summary: Ask npm about hundreds of packages at once without being thrown out - a limit on requests, timeouts, retries, a cache with ETags, and failures as values.
decks: [web-dev, http-status-codes]
labs: [javascript-repl-basics]
tags: [javascript, web]
---
## What you'll build

```text
$ tinderlock check --online
high    form-data 2.3.3 has known holes: form-data uses unsafe random function in form-data for choosing boundary (https://github.com/advisories/GHSA-fjxv-7rqg-78g4); form-data: CRLF injection in form-data via unescaped multipart field names and filenames (https://github.com/advisories/GHSA-hmw2-7cc7-3qxx)
        way:  request > form-data
        fix:  use a version outside of <2.5.4 and <2.5.6  [vulnerable]
medium  request 2.88.2 has known holes: Server-Side Request Forgery in Request (https://github.com/advisories/GHSA-p8p7-x288-28g6)
        fix:  use a version outside of <=2.88.2  [vulnerable]
...
256 packages: 6 open, 3 accepted, 0 unknown
```

It asks 249 questions, and it needs about two seconds.

## What you'll learn

- Doing many things at once, but not too many
- `AbortSignal`: timeouts, and stopping with Ctrl+C
- When to try again, when to wait, and when to give up
- A cache that asks "has it changed?"
- Failures as **values**, so one dead answer doesn't stop 248 good ones
- An `interface` as the border to the outside world

## Step 1: what only the registry knows

| Rule | What it finds |
|---|---|
| `vulnerable` | a version with holes that somebody has reported |
| `gone` | a version that isn't there any more. Malware is taken down like this |
| `replaced` | another checksum than the registry has |
| `too-new` | a version that's only a few days old |
| `lost-origin` | no proof of where it was built, although the version before had one |

The last two come from how real attacks go. On 31 March 2026, somebody took over the account of a maintainer of **axios** and published two bad versions. They were [removed about three hours later](https://snyk.io/de/blog/axios-npm-package-compromised-supply-chain-attack-delivers-cross-platform/). Whoever waits for three days before using a new version never sees such an attack. (npm has this built in as well: `min-release-age` in `.npmrc`.)

**Origin**: a package that's published from GitHub Actions can carry a proof of which source code it was built from, called provenance. Somebody with a stolen password publishes from their own computer and has no such proof. If a project always had one and now it's missing, that's a question worth asking.

These rules live in `core/online.ts` and look like the others. They get what we know as a value:

```ts
"lost-origin": {
  severity: "high",
  check: (p, { published }) => {
    const ours = release(p, published);
    if (!ours || ours.provenance) return null;
    const older = published.filter((r) => semver.valid(r.version) && semver.lt(r.version, ours.version));
    const before = older.sort((a, b) => semver.compare(a.version, b.version)).at(-1);
    if (!before?.provenance) return null;
    return {
      problem: `doesn't prove which source code it was built from, and ${before.version} did`,
      fix: "ask the authors. A stolen account publishes from a laptop and not from their pipeline",
    };
  },
},
```

The first package we use ourselves is here: `semver`, for comparing versions and ranges. It's written by the people who make npm, it needs no other packages, and its rules have corners that you don't want to discover yourself. That's when a dependency is worth it.

```bash
npm install semver
npm install --save-dev @types/semver
```

## Step 2: take only what you need

`GET https://registry.npmjs.org/vite` answers with **39 MB** of JSON: every version ever, with everything about each. We need four fields per version. So the shape for data from others is different from the one for your own policy:

```ts
/** An object with at least these keys, for data from others. The rest is none of our business. */
export function part<F extends Fields>(fields: F): Shape<Read<F>> {
  return (value, where) => {
    const given = new Map(Object.entries(plainObject(value, where)));
    const read = Object.entries(fields).map(([key, shape]) => [
      key,
      shape(given.get(key), where === "" ? key : `${where}.${key}`),
    ]);
    return Object.fromEntries(read) as Read<F>;
  };
}
```

```ts
const packument = part({
  versions: maybe(
    dictionary(text, part({ dist: part({ integrity: maybe(text), attestations: maybe(anything) }) })),
  ),
  time: maybe(dictionary(text, anything)),
});
```

`object` refuses unknown keys, because in **your** file they're mistakes. `part` ignores them, because in **their** answer they're new features. But what we do use is checked just as strictly.

## Break it: all at once

248 names, 248 requests. With `Promise.all` that's one expression:

```ts
import { readFileSync } from "node:fs";

const lock = JSON.parse(readFileSync("example/package-lock.json", "utf8"));
const names = new Set(Object.keys(lock.packages).map((path) => path.split("node_modules/").at(-1)!));
names.delete("");

const answers = await Promise.all(
  [...names].map(async (name) => {
    const response = await fetch(`http://localhost:4873/${name}`);
    const { time } = await response.json();
    return [name, time];
  }),
);
console.log(`${answers.length} answers`);
```

To try it without annoying anybody, here's a registry of our own. Like a real one, it defends itself: when more than 40 requests are open, it says 429, "too many requests".

```ts
/** A registry that answers after 20 ms, and says 429 when more than 40 requests are open. */
import { createServer } from "node:http";
import { packument } from "./test/fake-registry.ts";

let open = 0;
let most = 0;
let refused = 0;
const server = createServer((request, response) => {
  most = Math.max(most, ++open);
  response.on("close", () => open--);
  if (open > 40) {
    refused++;
    response.writeHead(429, { "retry-after": "1" }).end();
  } else {
    setTimeout(() => response.end(packument("1.0.0")), 20);
  }
});
server.listen(4873, () => console.log("listening on http://localhost:4873/"));
process.on("SIGTERM", () => {
  console.log(`most at once: ${most}, refused: ${refused}`);
  process.exit();
});
```

```text
$ node naive.ts
SyntaxError: Unexpected end of JSON input
    at JSON.parse (<anonymous>)
    ...
```

And on the other side:

```text
most at once: 41, refused: 208
```

208 of 248 requests were refused, and we see **none** of the 40 good answers. Three mistakes are in there:

1. **No limit.** Everything starts at the same moment.
2. **No look at the status.** The program tried to read a 429 as JSON, so even the error message is about the wrong thing.
3. **`Promise.all` is all or nothing.** The first failure throws away everything else.

## Step 3: a limit

Imagine eight people at one stack of forms. Whoever is done takes the next one:

```ts
/** Do something with every item, but only so many at the same time. The results keep the order of the items. */
export async function mapLimit<T, R>(
  items: Iterable<T>,
  limit: number,
  work: (item: T) => Promise<R>,
): Promise<R[]> {
  const results: R[] = [];
  const queue = [...items].entries(); // one iterator for all workers: whoever is free takes the next
  const worker = async () => {
    for (const [index, item] of queue) results[index] = await work(item);
  };
  await Promise.all(Array.from({ length: limit }, worker));
  return results;
}
```

`queue` is an iterator, and an iterator remembers where it is. All eight workers loop over **the same one**, so no item is taken twice. There's no lock, and none is needed: JavaScript runs one piece of code at a time, and "take the next" is one piece.

`results[index]` keeps the order, no matter who's faster.

How many should it be? Against the same registry, with the retries from the next step:

```text
8 at once: 248 answers, 0 without, 839 ms
32 at once: 248 answers, 0 without, 264 ms
250 at once: 248 answers, 0 without, 4088 ms
```

**The largest number is the slowest**, by far. Most requests are refused, and then they wait for the second chance that the server asked for. tinderlock uses 8. We don't know the limit of a server that isn't ours, and nobody minds waiting for a second.

## Step 4: a request that doesn't give up too early or too late

```ts
export async function request(
  url: string,
  init: RequestInit,
  signal: AbortSignal,
  patience: Patience = PATIENCE,
): Promise<Answer> {
  for (let attempt = 1; ; attempt++) {
    let problem: string;
    let asked = 0;
    try {
      const response = await fetch(url, {
        ...init,
        signal: AbortSignal.any([signal, AbortSignal.timeout(patience.timeout)]),
      });
      const body = await response.text(); // also in time, and also when we don't want it: this frees the connection
      if (!TRY_AGAIN.has(response.status))
        return { status: response.status, headers: response.headers, body };
      problem = `the server answered ${response.status}`;
      asked = retryAfter(response.headers.get("retry-after"));
    } catch (error) {
      signal.throwIfAborted(); // we were told to stop, so this isn't a failure
      problem = reason(error);
    }
    if (attempt >= patience.tries) throw new HttpError(`${problem} (tried ${attempt} times)`);
    const pause = patience.pause * 2 ** (attempt - 1) * (0.5 + Math.random() / 2);
    await sleep(Math.min(Math.max(pause, asked), patience.longest), undefined, { signal });
  }
}
```

There's a decision behind every line:

- **A time limit for the whole try.** `fetch` alone waits for minutes. The signal also covers reading the body, since a server can send half an answer and then fall silent.
- **`AbortSignal.any`** joins two reasons to stop: the time is up, or the user has had enough. Only for the second we stop for good, and that's why `throwIfAborted` comes first in the `catch`.
- **Not every failure is worth another try.** 503 may be gone in a second. 404 is an answer, and asking again won't change it.
- **The pause doubles**, and it has some chance in it. Without that, all eight workers would come back at the same moment, and so would everybody else's.
- **`Retry-After`**: if the server says how long, we wait that long. But never longer than we want, or a broken server could put us to sleep for a year.

> [!PITFALL]
> `fetch` only rejects when there was **no** answer. A 500 is a success as far as `fetch` is concerned. And when it does reject, the message is always "fetch failed". The useful part, such as `ECONNREFUSED`, is in `error.cause`.

## Step 5: has it changed?

Asking the second time shouldn't cost 39 MB. The registry sends an `ETag` with every answer, a short text that stands for this exact content. Send it back as `If-None-Match`, and if nothing has changed, the answer is 304 with no body at all:

```ts
async published(name: string, signal: AbortSignal): Promise<Published> {
  const url = this.#address + name.replace("/", "%2f"); // "@types/node" is one name, not two folders
  const old = readKept(await this.#cache.read(url));
  const headers: Record<string, string> = old ? { "if-none-match": old.etag } : {};
  const answer = await request(url, { headers }, signal, this.#patience);
  if (old && answer.status === 304) return old.published; // "not changed", without a body
  if (answer.status === 404) return [];
  if (answer.status !== 200) throw new HttpError(`the server answered ${answer.status}`);
  const published = parsePublished(answer.body);
  const etag = answer.headers.get("etag");
  if (etag !== null) await this.#cache.write(url, JSON.stringify({ etag, published }));
  return published;
}
```

We don't keep the 39 MB. We keep what we took out of them: 3.7 MB for all 248 packages together.

Two details of the cache itself:

```ts
  /** The whole text or the old one, never half: rename puts it in place in a single step. */
  async write(key: string, text: string): Promise<void> {
    await mkdir(this.#folder, { recursive: true });
    const temporary = join(this.#folder, `${randomUUID()}.tmp`);
    try {
      await writeFile(temporary, text);
      await rename(temporary, this.#file(key));
    } catch (error) {
      await rm(temporary, { force: true });
      throw error;
    }
  }

  /** A key can hold anything, such as "../". A hash of it is always a good file name. */
  #file(key: string): string {
    return join(this.#folder, `${createHash("sha256").update(key).digest("hex")}.json`);
  }
}
```

The file is written under another name first, and `rename` puts it in place in one step. If the program is stopped in the middle, there's never half a file. And the key becomes a hash, so that a package named `../../something` can't choose where we write.

**A cache is allowed to be lost.** If a file is damaged, `readKept` returns `null`, and we ask again. That's one of the few places in this program where an error is swallowed, and it's on purpose.

## Step 6: failures as values

```ts
/** The answer, or a text that says why there's none. Everything we didn't expect is still thrown. */
export async function orReason<T>(answer: Promise<T>): Promise<T | string> {
  try {
    return await answer;
  } catch (error) {
    if (error instanceof HttpError || error instanceof ShapeError) return error.message;
    throw error;
  }
}
```

After this, "no answer" isn't an exception any more. It's a normal value, with a reason. The type says so: `Published | string`. Whoever wants to use the versions has to deal with the text first, and the compiler insists.

Only the errors that we expect are turned into values. If there's a bug of ours in there, a `TypeError` for example, it's still thrown.

And at the end, what couldn't be checked is counted and shown. The exit code is 2 then, even if nothing bad was found. These are three of them, from the test with a broken registry:

```text
known holes: the server answered 503 (tried 2 times)
broken: the server answered 500 (tried 2 times)
strange: the file isn't JSON: Unexpected token '<', "<html>Plea"... is not valid JSON
```

The last one is what a hotel's Wi-Fi does to your requests: it answers everything with its own login page.

> [!NOTE]
> That's the same thought as in F1.2: "I didn't look" must never look like "all is well". Think of every program you know that's silent when it can't reach its server.

## Step 7: the border

The rest of the program doesn't know that there's HTTP. It knows this:

```ts
export interface Registry {
  /** Every version of this package that was ever published and is still there. None: there's no such package. */
  published(name: string, signal: AbortSignal): Promise<Published>;
  /** Known holes, by the name of the package. */
  advisories(
    versions: ReadonlyMap<string, string[]>,
    signal: AbortSignal,
  ): Promise<ReadonlyMap<string, Advisory[]>>;
}
```

`NpmRegistry` is one way to answer. `gather` takes any `Registry`, so a company with another kind of server writes one class and changes nothing else.

The tests don't replace `fetch` with a fake. They start a **real server** on this computer, which can be slow, busy or broken when a test wants it to be. That's 20 lines of code, and it finds the mistakes that a fake `fetch` would hide, such as a body that never ends:

```ts
const half = await fakeRegistry(t, (_, response) => {
  response.writeHead(200, { "content-length": "100" }).write("only the start");
});
await assert.rejects(request(half.address, {}, never, HASTY), /no answer in time/);
```

`t.after` stops the server when the test is over, whether it passed or not. And port `0` means "any free one", so tests can run side by side.

```text
$ npm run check
...
ℹ tests 74
ℹ pass 74
```

Try it on tinderlock itself. On the day of writing, it found that `typescript-eslint` was only 2.7 days old.

## Practice

**1.** Why is `now` handed to `audit` as a text, when `too-new` could simply call `Date.now()`?

:::answer
A test for "2.5 days old" needs a fixed now. And within one run, all packages are compared with the same moment. If each asked the clock itself, two packages of the same age could get different answers.
:::

**2.** Two seconds is fine, but the first run on a slow connection takes longer, and there's no sign of life. Show the progress, without `mapLimit` or `gather` knowing about printing.

:::hint
Wrap the work: a function that takes the work and returns work that also counts.
:::

:::solution
```ts
/** Wraps the work, and calls `show` after each item: 1 of 248, 2 of 248, ... */
export function counted<T, R>(
  total: number,
  work: (item: T) => Promise<R>,
  show: (done: number, total: number) => void,
): (item: T) => Promise<R> {
  let done = 0;
  return async (item) => {
    try {
      return await work(item);
    } finally {
      show(++done, total);
    }
  };
}
```

With `finally`, failures count too, or the numbers would stop at 247. `show` belongs in `cli.ts`, and it should write to `stderr`, so that `tinderlock check > list.txt` still gets only the list.
:::

**3.** If you run `check --online` twice in a minute, the second run still asks 248 times whether anything has changed. The registry says `Cache-Control: max-age=300`. What would you have to store, and what would you lose?

:::answer
The time of the last answer, next to the `etag`. If it's younger than five minutes, return it without asking. You'd lose that a version taken down four minutes ago is noticed now. For your own computer that's a good trade. In CI, where the cache is usually empty, it makes no difference.
:::

## The files

:::solution package.json
```json
{
  "name": "tinderlock",
  "version": "0.1.0",
  "description": "Checks what npm is about to put into your project, against your own rules",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "bin": {
    "tinderlock": "src/cli.ts"
  },
  "scripts": {
    "test": "node --test \"test/*.test.ts\"",
    "check": "prettier --check . && eslint . && tsc && npm test"
  },
  "devDependencies": {
    "@types/node": "^24.19.5",
    "@types/semver": "^7.8.0",
    "eslint": "^10.17.0",
    "prettier": "^3.10.3",
    "typescript": "^6.0.3",
    "typescript-eslint": "^8.77.0"
  },
  "dependencies": {
    "semver": "^7.8.6"
  }
}
```
:::

:::solution src/core/shape.ts
```ts
/** Turns unknown data into data with a type, or says exactly where it isn't what it should be. */
import { closest } from "./distance.ts";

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

export const flag: Shape<boolean> = (value, where) => {
  if (typeof value !== "boolean") throw new ShapeError(where, "should be true or false");
  return value;
};

export const anything: Shape<unknown> = (value) => value;

export const count: Shape<number> = (value, where) => {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    throw new ShapeError(where, "should be a whole number, 0 or more");
  }
  return value;
};

/** A day such as "2027-03-31". Days in this form sort like text, so no Date is needed to compare them. */
export const day: Shape<string> = (value, where) => {
  const date = typeof value === "string" && /^\d{4}-\d\d-\d\d$/.test(value) ? new Date(value) : null;
  if (!date || Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== value) {
    throw new ShapeError(where, 'should be a day such as "2027-03-31"');
  }
  return value;
};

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

/** An object with any number of entries, such as { "license": "off" }. */
export function dictionary<K, V>(key: Shape<K>, value: Shape<V>): Shape<Map<K, V>> {
  return (given, where) =>
    new Map(
      Object.entries(plainObject(given, where)).map(([k, v]) => [key(k, where), value(v, `${where}.${k}`)]),
    );
}

export function optional<T>(shape: Shape<T>, fallback: NoInfer<T>): Shape<T> {
  return (value, where) => (value === undefined ? fallback : shape(value, where));
}

/** null when it isn't there. */
export function maybe<T>(shape: Shape<T>): Shape<T | null> {
  return (value, where) => (value === undefined || value === null ? null : shape(value, where));
}

type Fields = Record<string, Shape<unknown>>;
type Read<F extends Fields> = { [K in keyof F]: Infer<F[K]> };

/** An object with at least these keys, for data from others. The rest is none of our business. */
export function part<F extends Fields>(fields: F): Shape<Read<F>> {
  return (value, where) => {
    const given = new Map(Object.entries(plainObject(value, where)));
    const read = Object.entries(fields).map(([key, shape]) => [
      key,
      shape(given.get(key), where === "" ? key : `${where}.${key}`),
    ]);
    return Object.fromEntries(read) as Read<F>;
  };
}

/** An object with exactly these keys. One that we don't know is a mistake, not something to skip. */
export function object<F extends Fields>(fields: F): Shape<Read<F>> {
  const read = part(fields);
  return (value, where) => {
    for (const key of Object.keys(plainObject(value, where))) {
      if (Object.hasOwn(fields, key)) continue;
      const meant = closest(key, Object.keys(fields));
      throw new ShapeError(where, `has an unknown key "${key}"${meant ? `. Did you mean "${meant}"?` : ""}`);
    }
    return read(value, where);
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

:::solution src/core/facts.ts
```ts
/** What the registry knows: the few things we need, taken out of its very long answers. */
import { anything, dictionary, type Infer, list, maybe, oneOf, parseJson, part, text } from "./shape.ts";

export interface Release {
  readonly version: string;
  readonly at: string; // when it was published, such as "2026-12-10T00:32:27.503Z"
  readonly integrity: string | null;
  readonly provenance: boolean; // it proves which source code it was built from
}

export type Published = readonly Release[];

const packument = part({
  versions: maybe(
    dictionary(text, part({ dist: part({ integrity: maybe(text), attestations: maybe(anything) }) })),
  ),
  time: maybe(dictionary(text, anything)),
});

/** The answer to GET /<name>: everything about every version, up to 40 MB of it. */
export function parsePublished(json: string): Published {
  const { versions, time } = parseJson(json, packument);
  const releases = [...(versions ?? [])].map(([version, { dist }]) => ({
    version,
    at: text(time?.get(version), `time.${version}`),
    integrity: dist.integrity,
    provenance: dist.attestations !== null,
  }));
  return releases.sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
}

const advisory = part({
  title: text,
  url: text,
  severity: oneOf("critical", "high", "moderate", "low", "info"),
  vulnerable_versions: text,
});

export type Advisory = Infer<typeof advisory>;

const advisories = dictionary(text, list(advisory));

/** The answer to the question which of our versions have known holes, by the name of the package. */
export function parseAdvisories(json: string): ReadonlyMap<string, Advisory[]> {
  return parseJson(json, advisories);
}
```
:::

:::solution src/core/online.ts
```ts
/** Rules that need to know what the registry says today. Like rules.ts, they only look at values. */
import semver from "semver";
import type { Advisory, Published } from "./facts.ts";
import type { Package } from "./lockfile.ts";
import type { Problem, Severity } from "./rules.ts";

/** What the registry says about the name of this package. */
export interface Known {
  readonly published: Published;
  readonly advisories: readonly Advisory[];
}

export interface OnlineRule {
  readonly severity: Severity;
  readonly check: (p: Package, known: Known, limits: { cooldown: number }, now: string) => Problem | null;
}

const DAY = 24 * 60 * 60 * 1000;

export const onlineRules = {
  vulnerable: {
    severity: "high",
    check: (p, { advisories }) => {
      const found = advisories.filter((a) =>
        semver.satisfies(p.version, a.vulnerable_versions, { includePrerelease: true }),
      );
      if (found.length === 0) return null;
      const weights = found.map((a) => WEIGHT[a.severity]);
      return {
        severity: weights.includes("high") ? "high" : weights.includes("medium") ? "medium" : "low",
        problem: `has known holes: ${found.map((a) => `${a.title} (${a.url})`).join("; ")}`,
        fix: `use a version outside of ${found.map((a) => a.vulnerable_versions).join(" and ")}`,
      };
    },
  },
  gone: {
    severity: "high",
    check: (p, { published }) =>
      release(p, published)
        ? null
        : {
            problem:
              "isn't in the registry any more, or never was. Versions with malware are taken down like this",
            fix: "treat a computer that has installed it as broken into, until you know better",
          },
  },
  replaced: {
    severity: "high",
    check: (p, { published }) => {
      const theirs = release(p, published)?.integrity;
      if (!theirs || !p.integrity || !differ(p.integrity, theirs)) return null;
      return {
        problem: "has another checksum in the lockfile than in the registry",
        fix: "find out who changed this line",
      };
    },
  },
  "too-new": {
    severity: "medium",
    check: (p, { published }, { cooldown }, now) => {
      const ours = release(p, published);
      if (!ours) return null;
      const age = (Date.parse(now) - Date.parse(ours.at)) / DAY;
      if (age >= cooldown) return null;
      return {
        problem: `is only ${age < 1 ? `${Math.floor(age * 24)} hours` : `${age.toFixed(1)} days`} old`,
        fix: `wait until it's ${cooldown} days old. Bad versions are mostly found in the first days`,
      };
    },
  },
  "lost-origin": {
    severity: "high",
    check: (p, { published }) => {
      const ours = release(p, published);
      if (!ours || ours.provenance) return null;
      const older = published.filter((r) => semver.valid(r.version) && semver.lt(r.version, ours.version));
      const before = older.sort((a, b) => semver.compare(a.version, b.version)).at(-1);
      if (!before?.provenance) return null;
      return {
        problem: `doesn't prove which source code it was built from, and ${before.version} did`,
        fix: "ask the authors. A stolen account publishes from a laptop and not from their pipeline",
      };
    },
  },
} satisfies Record<string, OnlineRule>;

const WEIGHT = { critical: "high", high: "high", moderate: "medium", low: "low", info: "low" } as const;

function release(p: Package, published: Published) {
  return published.find((r) => r.version === p.version);
}

/** Checksums can only be compared when they were made in the same way, such as sha512. */
function differ(a: string, b: string): boolean {
  const theirs = new Map(b.split(/\s+/).map((one) => [one.split("-")[0], one]));
  return a.split(/\s+/).some((one) => (theirs.get(one.split("-")[0]) ?? one) !== one);
}
```
:::

:::solution src/core/audit.ts
```ts
/** Every rule on every package, with your exceptions. */
import type { Advisory, Published } from "./facts.ts";
import type { Lockfile, Package } from "./lockfile.ts";
import { type OnlineRule, onlineRules } from "./online.ts";
import type { Policy, RuleName, Waiver } from "./policy.ts";
import { type Problem, type Rule, rules, SEVERITIES, type Severity } from "./rules.ts";

export interface Finding extends Problem {
  readonly rule: RuleName;
  readonly severity: Severity;
  readonly package: Package;
  readonly accepted: Waiver | null;
}

/** What we learned from the registry. A package that we couldn't ask about has a text that says why. */
export interface Facts {
  readonly published: ReadonlyMap<string, Published | string>;
  readonly advisories: ReadonlyMap<string, Advisory[]> | string;
}

export interface Audit {
  readonly findings: readonly Finding[]; // the worst first
  readonly unused: readonly Waiver[]; // exceptions that have run out, or that nothing needs any more
  readonly unknown: readonly string[]; // what we couldn't check, and why
}

export function audit(lock: Lockfile, policy: Policy, now: string, facts: Facts | null): Audit {
  const findings: Finding[] = [];
  const used = new Set<Waiver>();
  const packages = strangers(lock);

  const run = (name: RuleName, usual: Severity, check: (p: Package) => Problem | null) => {
    const chosen = policy.severity.get(name);
    if (chosen === "off") return;
    for (const p of packages) {
      const problem = check(p);
      if (!problem) continue;
      const accepted = policy.waivers.find((w) => w.rule === name && covers(w, p, now)) ?? null;
      if (accepted) used.add(accepted);
      const severity = chosen ?? problem.severity ?? usual;
      findings.push({ ...problem, rule: name, severity, package: p, accepted });
    }
  };

  for (const [name, rule] of entries<Rule>(rules)) run(name, rule.severity, (p) => rule.check(p, policy));
  if (facts) {
    for (const [name, rule] of entries<OnlineRule>(onlineRules)) {
      run(name, rule.severity, (p) => {
        const published = facts.published.get(p.name);
        if (published === undefined || typeof published === "string") return null; // it's in `unknown`
        const advisories = typeof facts.advisories === "string" ? [] : (facts.advisories.get(p.name) ?? []);
        return rule.check(p, { published, advisories }, policy, now);
      });
    }
  }

  const rank = (f: Finding) => SEVERITIES.indexOf(f.severity);
  findings.sort((a, b) => rank(a) - rank(b) || compare(a.package.path, b.package.path));
  const unknown = facts ? gaps(facts) : [];
  // an exception for a rule that couldn't run may well be needed, so we say nothing about it
  const ran = (w: Waiver) => w.rule in rules || (facts !== null && unknown.length === 0);
  return { findings, unused: policy.waivers.filter((w) => ran(w) && !used.has(w)), unknown };
}

/** The packages of others. Our own workspaces aren't checked. */
export function strangers(lock: Lockfile): Package[] {
  return [...lock.packages.values()].filter((p) => p.link === null && p.path.includes("node_modules/"));
}

function gaps(facts: Facts): string[] {
  const missing = [...facts.published].flatMap(([name, p]) =>
    typeof p === "string" ? [`${name}: ${p}`] : [],
  );
  return typeof facts.advisories === "string" ? [`known holes: ${facts.advisories}`, ...missing] : missing;
}

/** "qs" covers every version, and "qs@6.5.6" only that one. The last day still counts. */
function covers(w: Waiver, p: Package, now: string): boolean {
  return now.slice(0, 10) <= w.until && (w.package === p.name || w.package === `${p.name}@${p.version}`);
}

/** Object.entries forgets which keys there are. These objects have no others, so we may say it again. */
const entries = <R>(all: Partial<Record<RuleName, R>>) => Object.entries(all) as [RuleName, R][];

/** The same order on every computer. localeCompare would depend on the language of the system. */
const compare = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
```
:::

:::solution src/core/policy.ts
```ts
/** Your rules for this project, read from tinderlock.json. */
import { onlineRules } from "./online.ts";
import { rules, SEVERITIES } from "./rules.ts";
import {
  count,
  day,
  dictionary,
  type Infer,
  list,
  object,
  oneOf,
  optional,
  parseJson,
  type Shape,
  ShapeError,
  text,
} from "./shape.ts";

/** Without https, anybody on the way can change the answers. Only this computer is close enough. */
const address: Shape<string> = (value, where) => {
  const url = text(value, where);
  if (!/^(https:\/\/|http:\/\/localhost:).*\/$/.test(url)) {
    throw new ShapeError(where, 'should start with "https://" and end with "/"');
  }
  return url;
};

const names = <T extends object>(o: T) => Object.keys(o) as (keyof T & string)[];
export const RULE_NAMES = [...names(rules), ...names(onlineRules)];
export type RuleName = (typeof RULE_NAMES)[number];

const waiver = object({
  rule: oneOf(...RULE_NAMES),
  package: text,
  until: day,
  reason: text,
});

const policy = object({
  registry: optional(address, "https://registry.npmjs.org/"),
  licenses: optional(list(text), []), // empty: every licence is fine
  scripts: optional(list(text), []), // these may run something when they're installed
  cooldown: optional(count, 3), // days that a version has to be public before we use it
  severity: optional(dictionary(oneOf(...RULE_NAMES), oneOf(...SEVERITIES)), new Map()),
  waivers: optional(list(waiver), []),
});

export type Waiver = Infer<typeof waiver>;
export type Policy = Infer<typeof policy>;

export function parsePolicy(json: string): Policy {
  return parseJson(json, policy);
}

export const DEFAULT_POLICY: Policy = parsePolicy("{}");
```
:::

:::solution src/limit.ts
```ts
/** Do something with every item, but only so many at the same time. The results keep the order of the items. */
export async function mapLimit<T, R>(
  items: Iterable<T>,
  limit: number,
  work: (item: T) => Promise<R>,
): Promise<R[]> {
  const results: R[] = [];
  const queue = [...items].entries(); // one iterator for all workers: whoever is free takes the next
  const worker = async () => {
    for (const [index, item] of queue) results[index] = await work(item);
  };
  await Promise.all(Array.from({ length: limit }, worker));
  return results;
}
```
:::

:::solution src/http.ts
```ts
/** Requests that give up in time, try again when it makes sense, and can be stopped. */
import { setTimeout as sleep } from "node:timers/promises";

export interface Answer {
  readonly status: number;
  readonly headers: Headers;
  readonly body: string;
}

export interface Patience {
  readonly timeout: number; // milliseconds for one try, with the body
  readonly tries: number;
  readonly pause: number; // before the second try; it doubles every time
  readonly longest: number; // we never wait longer than this, whatever the server asks for
}

export const PATIENCE: Patience = { timeout: 60_000, tries: 4, pause: 500, longest: 30_000 };

/** There's no usable answer, also after trying again. */
export class HttpError extends Error {
  override name = "HttpError";
}

const TRY_AGAIN = new Set([408, 429, 500, 502, 503, 504]);

export async function request(
  url: string,
  init: RequestInit,
  signal: AbortSignal,
  patience: Patience = PATIENCE,
): Promise<Answer> {
  for (let attempt = 1; ; attempt++) {
    let problem: string;
    let asked = 0;
    try {
      const response = await fetch(url, {
        ...init,
        signal: AbortSignal.any([signal, AbortSignal.timeout(patience.timeout)]),
      });
      const body = await response.text(); // also in time, and also when we don't want it: this frees the connection
      if (!TRY_AGAIN.has(response.status))
        return { status: response.status, headers: response.headers, body };
      problem = `the server answered ${response.status}`;
      asked = retryAfter(response.headers.get("retry-after"));
    } catch (error) {
      signal.throwIfAborted(); // we were told to stop, so this isn't a failure
      problem = reason(error);
    }
    if (attempt >= patience.tries) throw new HttpError(`${problem} (tried ${attempt} times)`);
    const pause = patience.pause * 2 ** (attempt - 1) * (0.5 + Math.random() / 2);
    await sleep(Math.min(Math.max(pause, asked), patience.longest), undefined, { signal });
  }
}

/** The header has seconds, or a date. */
function retryAfter(header: string | null): number {
  if (header === null) return 0;
  const seconds = Number(header);
  const wait = Number.isNaN(seconds) ? Date.parse(header) - Date.now() : seconds * 1000;
  return Number.isNaN(wait) ? 0 : Math.max(0, wait);
}

/** fetch only says "fetch failed". What really happened is in the cause. */
function reason(error: unknown): string {
  if (!(error instanceof Error)) return String(error);
  if (error.name === "TimeoutError") return "no answer in time";
  return error.cause instanceof Error && error.cause.message !== "" ? error.cause.message : error.message;
}
```
:::

:::solution src/cache.ts
```ts
/** Small texts on the disk, by key. Losing them costs time and nothing else. */
import { createHash, randomUUID } from "node:crypto";
import { mkdir, readFile, rename, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";

export class Cache {
  readonly #folder: string;

  constructor(folder: string) {
    this.#folder = folder;
  }

  async read(key: string): Promise<string | null> {
    try {
      return await readFile(this.#file(key), "utf8");
    } catch {
      return null; // not there, or not readable: then we ask the registry
    }
  }

  /** The whole text or the old one, never half: rename puts it in place in a single step. */
  async write(key: string, text: string): Promise<void> {
    await mkdir(this.#folder, { recursive: true });
    const temporary = join(this.#folder, `${randomUUID()}.tmp`);
    try {
      await writeFile(temporary, text);
      await rename(temporary, this.#file(key));
    } catch (error) {
      await rm(temporary, { force: true });
      throw error;
    }
  }

  /** A key can hold anything, such as "../". A hash of it is always a good file name. */
  #file(key: string): string {
    return join(this.#folder, `${createHash("sha256").update(key).digest("hex")}.json`);
  }
}
```
:::

:::solution src/registry.ts
```ts
/** The two questions we ask, and the npm registry as somebody who answers them. */
import type { Cache } from "./cache.ts";
import { type Advisory, parseAdvisories, parsePublished, type Published } from "./core/facts.ts";
import { flag, type Infer, list, maybe, object, parseJson, text } from "./core/shape.ts";
import { HttpError, type Patience, PATIENCE, request } from "./http.ts";

export interface Registry {
  /** Every version of this package that was ever published and is still there. None: there's no such package. */
  published(name: string, signal: AbortSignal): Promise<Published>;
  /** Known holes, by the name of the package. */
  advisories(
    versions: ReadonlyMap<string, string[]>,
    signal: AbortSignal,
  ): Promise<ReadonlyMap<string, Advisory[]>>;
}

export class NpmRegistry implements Registry {
  readonly #address: string;
  readonly #cache: Cache;
  readonly #patience: Patience;

  constructor(address: string, cache: Cache, patience: Patience = PATIENCE) {
    this.#address = address;
    this.#cache = cache;
    this.#patience = patience;
  }

  async published(name: string, signal: AbortSignal): Promise<Published> {
    const url = this.#address + name.replace("/", "%2f"); // "@types/node" is one name, not two folders
    const old = readKept(await this.#cache.read(url));
    const headers: Record<string, string> = old ? { "if-none-match": old.etag } : {};
    const answer = await request(url, { headers }, signal, this.#patience);
    if (old && answer.status === 304) return old.published; // "not changed", without a body
    if (answer.status === 404) return [];
    if (answer.status !== 200) throw new HttpError(`the server answered ${answer.status}`);
    const published = parsePublished(answer.body);
    const etag = answer.headers.get("etag");
    if (etag !== null) await this.#cache.write(url, JSON.stringify({ etag, published }));
    return published;
  }

  async advisories(versions: ReadonlyMap<string, string[]>, signal: AbortSignal) {
    const url = `${this.#address}-/npm/v1/security/advisories/bulk`;
    const init = {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(Object.fromEntries(versions)),
    };
    const answer = await request(url, init, signal, this.#patience);
    if (answer.status !== 200) throw new HttpError(`the server answered ${answer.status}`);
    return parseAdvisories(answer.body);
  }
}

const kept = object({
  etag: text,
  published: list(object({ version: text, at: text, integrity: maybe(text), provenance: flag })),
});

/** Our own file, but an older version of this program may have written it. */
function readKept(json: string | null): Infer<typeof kept> | null {
  if (json === null) return null;
  try {
    return parseJson(json, kept);
  } catch {
    return null;
  }
}
```
:::

:::solution src/gather.ts
```ts
/** Ask the registry about every package. One question without an answer never stops the others. */
import type { Facts } from "./core/audit.ts";
import { HttpError } from "./http.ts";
import { mapLimit } from "./limit.ts";
import type { Package } from "./core/lockfile.ts";
import type { Registry } from "./registry.ts";
import { ShapeError } from "./core/shape.ts";

export async function gather(
  packages: readonly Package[],
  registry: Registry,
  limit: number,
  signal: AbortSignal,
): Promise<Facts> {
  const versions = new Map<string, string[]>();
  for (const [name, same] of Map.groupBy(packages, (p) => p.name)) {
    versions.set(name, [...new Set(same.map((p) => p.version))]);
  }
  const [advisories, published] = await Promise.all([
    orReason(registry.advisories(versions, signal)),
    mapLimit(
      versions.keys(),
      limit,
      async (name) => [name, await orReason(registry.published(name, signal))] as const,
    ),
  ]);
  return { advisories, published: new Map(published) };
}

/** The answer, or a text that says why there's none. Everything we didn't expect is still thrown. */
export async function orReason<T>(answer: Promise<T>): Promise<T | string> {
  try {
    return await answer;
  } catch (error) {
    if (error instanceof HttpError || error instanceof ShapeError) return error.message;
    throw error;
  }
}
```
:::

:::solution src/cli.ts
```ts
#!/usr/bin/env node
/** The command line: the only module that reads arguments and files, and prints. */
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { audit, type Finding, strangers } from "./core/audit.ts";
import { Cache } from "./cache.ts";
import { gather } from "./gather.ts";
import { chain, duplicates, reach } from "./core/graph.ts";
import { type Lockfile, LockfileError, parseLockfile } from "./core/lockfile.ts";
import { DEFAULT_POLICY, parsePolicy, type Policy } from "./core/policy.ts";
import { NpmRegistry } from "./registry.ts";
import { ShapeError } from "./core/shape.ts";

const HELP = `tinderlock list [--lock FILE]          what's in the lockfile
tinderlock why PACKAGE [--lock FILE]   what leads to a package
tinderlock check [--lock FILE]         what's wrong with them, by the rules in tinderlock.json

  --policy FILE   other rules than those in tinderlock.json
  --online        also ask the registry: known holes, age, origin
  --all           also show what you've accepted`;

const CACHE = process.env.TINDERLOCK_CACHE ?? join(homedir(), ".cache", "tinderlock");

class UsageError extends Error {}

export async function main(args: string[], stop: AbortSignal): Promise<number> {
  try {
    return await run(args, stop);
  } catch (error) {
    if (stop.aborted) return 130; // what a shell expects after Ctrl+C
    if (!isExpected(error)) throw error; // a bug of ours: show all of it
    console.error(`tinderlock: ${error.message}`);
    return 2;
  }
}

async function run(args: string[], stop: AbortSignal): Promise<number> {
  const { values, positionals } = readArguments(args);
  const [command, ...names] = positionals;
  if (values.help) {
    console.log(HELP);
    return 0;
  }
  const readLock = async () => parseLockfile(await readFile(values.lock, "utf8"));
  if (command === "list" && names.length === 0) return list(await readLock());
  if (command === "why" && names[0] !== undefined && names.length === 1)
    return why(await readLock(), names[0]);
  if (command === "check" && names.length === 0) {
    return check(await readLock(), await readPolicy(values.policy), values, stop);
  }
  throw new UsageError(`I don't understand that.\n${HELP}`);
}

function readArguments(args: string[]) {
  try {
    return parseArgs({
      args,
      allowPositionals: true,
      options: {
        lock: { type: "string", default: "package-lock.json" },
        policy: { type: "string" },
        online: { type: "boolean", default: false },
        all: { type: "boolean", default: false },
        help: { type: "boolean", short: "h" },
      },
    });
  } catch (error) {
    throw new UsageError(error instanceof Error ? error.message : String(error));
  }
}

/** Without --policy, a missing tinderlock.json is fine. A file that you name has to be there. */
async function readPolicy(file: string | undefined): Promise<Policy> {
  const path = file ?? "tinderlock.json";
  try {
    return parsePolicy(await readFile(path, "utf8"));
  } catch (error) {
    if (file === undefined && isSystemError(error) && error.code === "ENOENT") return DEFAULT_POLICY;
    if (error instanceof ShapeError) throw new UsageError(`${path}: ${error.message}`);
    throw error;
  }
}

function list(lock: Lockfile): number {
  const packages = [...lock.packages.values()].filter((p) => p.link === null);
  const steps = [...reach(lock).values()];
  const asked = steps.filter((s) => s.from === null).length;
  const development = packages.filter((p) => p.development).length;
  console.log(`${lock.project.name}: ${packages.length} packages, and you asked for ${asked} of them`);
  console.log(`  ${packages.length - development} for production, ${development} only for development`);
  console.log(`  ${packages.filter((p) => p.installScript).length} run a script when they're installed`);
  const deepest = steps.map(chain).reduce((a, b) => (b.length > a.length ? b : a), []);
  console.log(`  the longest way: ${deepest.map((s) => s.package.name).join(" > ")}`);
  for (const [name, versions] of duplicates(lock)) {
    console.log(`  ${name} is here as ${[...versions].join(" and ")}`);
  }
  return 0;
}

function why(lock: Lockfile, name: string): number {
  const found = [...reach(lock).values()].filter((s) => s.package.name === name);
  if (found.length === 0) {
    console.log(`${name} isn't in this project`);
    return 1;
  }
  for (const step of found) {
    console.log(`${name} ${step.package.version}`);
    for (const { needs, package: p } of chain(step)) {
      console.log(`  ${needs.kind.padEnd(11)} ${needs.name} ${needs.range}  ->  ${p.version}`);
    }
  }
  return 0;
}

interface CheckOptions {
  readonly online: boolean;
  readonly all: boolean;
}

async function check(
  lock: Lockfile,
  policy: Policy,
  options: CheckOptions,
  stop: AbortSignal,
): Promise<number> {
  const registry = new NpmRegistry(policy.registry, new Cache(CACHE));
  const facts = options.online ? await gather(strangers(lock), registry, 8, stop) : null;
  const { findings, unused, unknown } = audit(lock, policy, new Date().toISOString(), facts);
  const steps = reach(lock);
  const show = (f: Finding) => {
    const step = steps.get(f.package.path);
    const way = step ? chain(step).map((s) => s.package.name) : ["(nothing needs it)"];
    console.log(`${f.severity.padEnd(8)}${f.package.name} ${f.package.version} ${plain(f.problem)}`);
    if (way.length > 1) console.log(`        way:  ${way.join(" > ")}`);
    if (f.accepted) console.log(`        accepted until ${f.accepted.until}: ${f.accepted.reason}`);
    else console.log(`        fix:  ${plain(f.fix)}  [${f.rule}]`);
  };
  const open = findings.filter((f) => !f.accepted);
  (options.all ? findings : open).forEach(show);
  for (const w of unused)
    console.log(`note    the exception for ${w.package} (${w.rule}) isn't used any more`);
  for (const u of unknown) console.log(`unknown ${plain(u)}`);
  const counts = [
    `${open.length} open`,
    `${findings.length - open.length} accepted`,
    `${unknown.length} unknown`,
  ];
  console.log(`${lock.packages.size} packages: ${counts.join(", ")}`);
  return unknown.length > 0 ? 2 : open.length > 0 ? 1 : 0;
}

/** Text from strangers could hold codes that recolour, clear or rewrite your terminal. */
const plain = (text: string) => text.replaceAll(/\p{Cc}+/gu, " ");

function isExpected(error: unknown): error is Error {
  return error instanceof UsageError || error instanceof LockfileError || isSystemError(error);
}

function isSystemError(error: unknown): error is NodeJS.ErrnoException {
  return error instanceof Error && "syscall" in error;
}

if (import.meta.main) {
  const stop = new AbortController();
  process.once("SIGINT", () => {
    stop.abort();
  });
  process.exitCode = await main(process.argv.slice(2), stop.signal);
}
```
:::

:::solution test/fake-registry.ts
```ts
/** A registry of our own, on this computer, that can be slow, busy or broken when a test wants it to be. */
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import type { TestContext } from "node:test";

type Handler = (request: IncomingMessage, response: ServerResponse) => void;

export interface FakeRegistry {
  readonly address: string;
  readonly requests: string[]; // what it was asked, such as "GET /qs"
}

export async function fakeRegistry(t: Pick<TestContext, "after">, handler: Handler): Promise<FakeRegistry> {
  const requests: string[] = [];
  const server = createServer((request, response) => {
    requests.push(`${request.method} ${request.url}`);
    handler(request, response);
  });
  await new Promise<void>((ready) => server.listen(0, "127.0.0.1", ready));
  t.after(() => {
    server.closeAllConnections();
    server.close();
  });
  return { address: `http://127.0.0.1:${(server.address() as AddressInfo).port}/`, requests };
}

/** What the registry says about a package with these versions, all published on one day. */
export function packument(...versions: string[]): string {
  return JSON.stringify({
    name: "whatever",
    readme: "long text that we don't need",
    versions: Object.fromEntries(
      versions.map((v) => [v, { version: v, dist: { integrity: `sha512-${v}` } }]),
    ),
    time: {
      created: "2026-01-01",
      ...Object.fromEntries(versions.map((v) => [v, "2026-06-01T12:00:00.000Z"])),
    },
  });
}
```
:::

:::solution test/http.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { type Patience, request } from "../src/http.ts";
import { fakeRegistry } from "./fake-registry.ts";

const QUICK: Patience = { timeout: 5000, tries: 3, pause: 1, longest: 40 };
const HASTY: Patience = { ...QUICK, timeout: 80 }; // for servers that never answer
const never = new AbortController().signal;

test("a busy server is asked again", async (t) => {
  const { address, requests } = await fakeRegistry(t, (_, response) => {
    response.statusCode = requests.length < 3 ? 503 : 200;
    response.end("hello");
  });
  assert.equal((await request(address, {}, never, QUICK)).body, "hello");
  assert.equal(requests.length, 3);
});

test("404 is an answer, so nobody asks twice", async (t) => {
  const { address, requests } = await fakeRegistry(t, (_, response) => {
    response.writeHead(404).end();
  });
  assert.equal((await request(address, {}, never, QUICK)).status, 404);
  assert.equal(requests.length, 1);
});

test("gives up after the last try, and says why", async (t) => {
  const busy = await fakeRegistry(t, (_, response) => {
    response.writeHead(429).end();
  });
  await assert.rejects(request(busy.address, {}, never, QUICK), {
    name: "HttpError",
    message: "the server answered 429 (tried 3 times)",
  });
  assert.equal(busy.requests.length, 3);

  const silent = await fakeRegistry(t, () => undefined);
  await assert.rejects(request(silent.address, {}, never, HASTY), /no answer in time \(tried 3 times\)/);

  const half = await fakeRegistry(t, (_, response) => {
    response.writeHead(200, { "content-length": "100" }).write("only the start");
  });
  await assert.rejects(request(half.address, {}, never, HASTY), /no answer in time/);

  await assert.rejects(request("http://127.0.0.1:1/", {}, never, QUICK), /ECONNREFUSED|bad port/);
});

test("waits as long as the server asks, but not longer than we want", async (t) => {
  for (const header of ["3600", new Date(Date.now() + 3_600_000).toUTCString()]) {
    const { address, requests } = await fakeRegistry(t, (_, response) => {
      response.writeHead(requests.length === 1 ? 429 : 200, { "retry-after": header }).end();
    });
    const start = performance.now();
    await request(address, {}, never, QUICK);
    const waited = performance.now() - start;
    assert.ok(waited >= 39 && waited < 1000, `waited ${waited} ms`);
  }
});

test("stopping works during a request and during a pause", async (t) => {
  for (const status of [null, 503]) {
    const stop = new AbortController();
    const { address, requests } = await fakeRegistry(t, (_, response) => {
      if (status !== null) response.writeHead(status).end();
      setTimeout(() => {
        stop.abort();
      }, 30);
    });
    const patient = { ...QUICK, pause: 5000, longest: 5000 };
    await assert.rejects(request(address, {}, stop.signal, patient), { name: "AbortError" });
    assert.equal(requests.length, 1);
  }
});
```
:::

:::solution test/limit.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { mapLimit } from "../src/limit.ts";

test("never more than the limit at once, and the results in order", async () => {
  let now = 0;
  let most = 0;
  const results = await mapLimit([5, 1, 4, 2, 3, 0], 3, async (n) => {
    most = Math.max(most, ++now);
    await sleep(n * 2);
    now--;
    return n * 10;
  });
  assert.deepEqual(results, [50, 10, 40, 20, 30, 0]);
  assert.equal(most, 3);
});

test("fewer items than workers, and none at all", async () => {
  assert.deepEqual(await mapLimit(["a"], 8, (x) => Promise.resolve(x + x)), ["aa"]);
  assert.deepEqual(await mapLimit([], 8, (x) => Promise.resolve(x)), []);
});
```
:::

:::solution test/registry.test.ts
```ts
import assert from "node:assert/strict";
import { mkdtemp, readdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import { audit, strangers } from "../src/core/audit.ts";
import { Cache } from "../src/cache.ts";
import { gather } from "../src/gather.ts";
import { DEFAULT_POLICY } from "../src/core/policy.ts";
import { NpmRegistry } from "../src/registry.ts";
import { fakeRegistry, packument } from "./fake-registry.ts";
import { lockOf } from "./helpers.ts";

const QUICK = { timeout: 1000, tries: 2, pause: 1, longest: 5 };
const never = new AbortController().signal;

async function folder(t: TestContext): Promise<string> {
  const path = await mkdtemp(join(tmpdir(), "tinderlock-"));
  t.after(() => rm(path, { recursive: true }));
  return path;
}

test("the second time, the registry only says that nothing has changed", async (t) => {
  const answers: number[] = [];
  const { address, requests } = await fakeRegistry(t, (request, response) => {
    const same = request.headers["if-none-match"] === '"v1"';
    answers.push(same ? 304 : 200);
    response.writeHead(same ? 304 : 200, { etag: '"v1"' }).end(same ? "" : packument("1.0.0"));
  });
  const path = await folder(t);
  const registry = new NpmRegistry(address, new Cache(path), QUICK);
  const first = await registry.published("@types/node", never);
  assert.deepEqual(first, [
    { version: "1.0.0", at: "2026-06-01T12:00:00.000Z", integrity: "sha512-1.0.0", provenance: false },
  ]);
  assert.deepEqual(await registry.published("@types/node", never), first);
  assert.deepEqual(requests, ["GET /@types%2fnode", "GET /@types%2fnode"]);

  for (const name of await readdir(path)) await writeFile(join(path, name), '{"etag": "\\"v1\\""}');
  assert.deepEqual(await registry.published("@types/node", never), first); // a damaged cache is no cache
  assert.deepEqual(answers, [200, 304, 200]);
});

test("one package without an answer doesn't stop the others", async (t) => {
  const { address } = await fakeRegistry(t, (request, response) => {
    if (request.url === "/broken") response.writeHead(500).end();
    else if (request.url === "/strange") response.end("<html>Please log in to the hotel Wi-Fi</html>");
    else if (request.url === "/removed") response.writeHead(404).end();
    else if (request.method === "POST") response.writeHead(503).end();
    else response.end(packument("1.0.0"));
  });
  const entry = { integrity: "sha512-1.0.0" };
  const lock = lockOf(
    {},
    {
      "node_modules/fine": entry,
      "node_modules/broken": entry,
      "node_modules/strange": entry,
      "node_modules/removed": entry,
    },
  );
  const facts = await gather(
    strangers(lock),
    new NpmRegistry(address, new Cache(await folder(t)), QUICK),
    2,
    never,
  );
  const { findings, unknown } = audit(lock, DEFAULT_POLICY, "2026-12-24T09:00:00.000Z", facts);
  assert.deepEqual(
    findings.map((f) => `${f.rule} ${f.package.name}`),
    ["gone removed"],
  );
  assert.equal(unknown.length, 3);
  assert.equal(unknown[0], "known holes: the server answered 503 (tried 2 times)");
  assert.equal(unknown[1], "broken: the server answered 500 (tried 2 times)");
  assert.match(unknown[2] ?? "", /^strange: the file isn't JSON/);
});
```
:::

:::solution test/online.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { type Advisory, parseAdvisories, parsePublished, type Release } from "../src/core/facts.ts";
import { type OnlineRule, onlineRules } from "../src/core/online.ts";
import { lockOf } from "./helpers.ts";

const NOW = "2026-12-24T09:00:00.000Z";
const release = (version: string, more: Partial<Release> = {}): Release => ({
  version,
  at: "2026-06-01T12:00:00.000Z",
  integrity: "sha512-same",
  provenance: false,
  ...more,
});
const hole = (range: string, severity: Advisory["severity"] = "high"): Advisory => ({
  title: "a hole",
  url: "https://example.com/1",
  severity,
  vulnerable_versions: range,
});

/** What the rule says about version 2.0.0, when the registry knows this. */
function check(name: keyof typeof onlineRules, releases: Release[], advisories: Advisory[] = []) {
  const lock = lockOf({}, { "node_modules/a": { version: "2.0.0", integrity: "sha512-same" } });
  const [p] = lock.packages.values();
  assert.ok(p);
  const rule: OnlineRule = onlineRules[name];
  return rule.check(p, { published: releases, advisories }, { cooldown: 3 }, NOW);
}

test("vulnerable: only holes that fit our version count, and the worst one decides", () => {
  assert.equal(check("vulnerable", [], [hole("<2.0.0")]), null);
  assert.equal(check("vulnerable", [], [hole("<3", "low"), hole("<=2.0.0", "moderate")])?.severity, "medium");
  assert.equal(check("vulnerable", [], [hole("*", "critical")])?.severity, "high");
});

test("gone: this version, not just the name", () => {
  assert.ok(check("gone", []));
  assert.ok(check("gone", [release("1.0.0")]));
  assert.equal(check("gone", [release("2.0.0")]), null);
});

test("replaced: compares checksums of the same kind", () => {
  assert.ok(check("replaced", [release("2.0.0", { integrity: "sha512-other" })]));
  assert.equal(check("replaced", [release("2.0.0")]), null);
  assert.equal(check("replaced", [release("2.0.0", { integrity: "sha1-other" })]), null);
  assert.equal(check("replaced", [release("2.0.0", { integrity: null })]), null);
});

test("too-new: by the hour", () => {
  const at = (day: string) => check("too-new", [release("2.0.0", { at: day })]);
  assert.match(at("2026-12-24T03:00:00.000Z")?.problem ?? "", /only 6 hours old/);
  assert.match(at("2026-12-21T21:00:00.000Z")?.problem ?? "", /only 2\.5 days old/);
  assert.equal(at("2026-12-21T09:00:00.000Z"), null);
});

test("lost-origin: the version before had a proof, and ours has none", () => {
  const before = release("1.9.0", { provenance: true });
  assert.match(check("lost-origin", [release("2.0.0"), before])?.problem ?? "", /and 1\.9\.0 did/);
  assert.equal(check("lost-origin", [before, release("2.0.0", { provenance: true })]), null);
  assert.equal(
    check("lost-origin", [release("1.8.0", { provenance: true }), release("1.9.0"), release("2.0.0")]),
    null,
  );
  assert.equal(check("lost-origin", [release("2.0.0"), release("2.1.0", { provenance: true })]), null);
  assert.equal(check("lost-origin", [release("2.0.0")]), null);
});

test("reads what we need, and nothing else has to be right", () => {
  const json = JSON.stringify({
    versions: { "1.0.0": { dist: { integrity: "sha512-x", attestations: { url: "u" } } } },
    time: { "1.0.0": "2026-06-01T12:00:00.000Z", unpublished: { by: "somebody" } },
    maintainers: 7,
  });
  assert.deepEqual(parsePublished(json), [
    { version: "1.0.0", at: "2026-06-01T12:00:00.000Z", integrity: "sha512-x", provenance: true },
  ]);
  assert.deepEqual(parsePublished('{"time": {"unpublished": {}}}'), []); // taken down completely
  assert.throws(
    () => parsePublished('{"versions": {"1.0.0": {"dist": {}}}}'),
    /time\.1\.0\.0 should be a text/,
  );
  assert.throws(() => parseAdvisories('{"qs": [{"title": "x"}]}'), /qs\[0\]\.url should be a text/);
});
```
:::

:::solution test/audit.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { audit } from "../src/core/audit.ts";
import { DEFAULT_POLICY, type Policy } from "../src/core/policy.ts";
import { lockOf } from "./helpers.ts";

const lock = lockOf(
  {},
  {
    "node_modules/b": { integrity: "x", deprecated: "old" },
    "node_modules/a": { integrity: "x", deprecated: "old" },
    "node_modules/a/node_modules/b": {
      version: "2.0.0",
      integrity: "x",
      deprecated: "old",
      hasInstallScript: true,
    },
    "packages/ours": { name: "raect" },
  },
);

const seen = (changes: Partial<Policy>, now = "2026-12-24T09:00:00.000Z") => {
  const { findings, unused } = audit(lock, { ...DEFAULT_POLICY, ...changes }, now, null);
  return {
    open: findings.filter((f) => !f.accepted).map((f) => `${f.rule} ${f.package.name}@${f.package.version}`),
    unused: unused.length,
  };
};

const waive = (pattern: string) => [
  { rule: "deprecated", package: pattern, until: "2026-12-31", reason: "r" } as const,
];

test("the worst first, then by path; our own workspaces are left out", () => {
  assert.deepEqual(seen({}).open, [
    "install-script b@2.0.0",
    "deprecated a@1.0.0",
    "deprecated b@2.0.0",
    "deprecated b@1.0.0",
  ]);
});

test("the policy can switch a rule off, or make it more important", () => {
  assert.deepEqual(seen({ severity: new Map([["deprecated", "off"]]) }).open, ["install-script b@2.0.0"]);
  assert.equal(seen({ severity: new Map([["deprecated", "high"]]) }).open[0], "deprecated a@1.0.0");
});

test("an exception covers a name, or one version of it", () => {
  assert.equal(seen({ waivers: waive("b") }).open.length, 2);
  assert.equal(seen({ waivers: waive("b@2.0.0") }).open.length, 3);
});

test("an exception counts on its last day, and not on the next", () => {
  assert.deepEqual(
    [seen({ waivers: waive("b") }, "2026-12-31T23:59:59.000Z")].map((s) => [s.open.length, s.unused]),
    [[2, 0]],
  );
  assert.deepEqual(
    [seen({ waivers: waive("b") }, "2027-01-01T00:00:00.000Z")].map((s) => [s.open.length, s.unused]),
    [[4, 1]],
  );
});

test("offline, nobody knows whether an exception for an online rule is still needed", () => {
  const waivers = [{ rule: "vulnerable", package: "b", until: "2026-12-31", reason: "r" } as const];
  const policy = { ...DEFAULT_POLICY, waivers };
  const facts = { published: new Map(), advisories: new Map() };
  assert.equal(audit(lock, policy, "2026-12-24", null).unused.length, 0);
  assert.equal(audit(lock, policy, "2026-12-24", facts).unused.length, 1);
  assert.equal(audit(lock, policy, "2026-12-24", { ...facts, advisories: "no answer" }).unused.length, 0);
});
```
:::

`src/core/rules.ts` loses `RuleName` and `RULE_NAMES`, which moved to `policy.ts` since there are two tables now. `Problem` gets one more line:

```ts
export interface Problem {
  readonly problem: string;
  readonly fix: string;
  readonly severity?: Severity; // when this case is worse or milder than the rule usually is
}
```

In `test/rules.test.ts`, `CAUGHT` now ends with `satisfies Record<keyof typeof rules, Record<string, Entry>>`, and the test loops over `Object.entries(CAUGHT)`. `test/policy.test.ts` expects `cooldown: 3`, and `test/cli.test.ts` expects `0 unknown` at the end.

## Self-check

> [!CHECK]
> - Why was 250 at once slower than 8?
> - Which failures are worth another try, and which aren't?
> - What does the server send for `If-None-Match` when nothing has changed?
> - What's the type of an answer that may have failed, and what do you gain by it?

## Checkpoint

tinderlock knows what the world says about your packages. But a brand-new attack isn't in any list yet. Next: [F1.4: Open it without touching it](/tracks/javascript-full-scale/f1-4-open-the-package) looks at the code itself.

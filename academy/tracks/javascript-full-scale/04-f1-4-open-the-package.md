---
title: "F1.4: Open it without touching it"
group: "Level 1: Solid (tinderlock)"
summary: Look inside a package before npm does - checksums, a reader for tar archives, limits against bombs, and a comparison that says what a new version can do that the old one couldn't.
decks: [web-dev]
labs: [javascript-repl-basics]
tags: [javascript, web, malware]
---
## What you'll build

```text
$ tinderlock compare trimmer 1.4.0 1.4.1 --policy lab/local.json
trimmer 1.4.0 -> 1.4.1
  added    1: setup.js
  changed  1: package.json
  NEW      runs at installation: postinstall: node setup.js
  NEW      starts other programs (setup.js:1)
  NEW      looks for keys and passwords (setup.js:3)
$ tinderlock compare express 5.2.1 5.3.0
express 5.2.1 -> 5.3.0
  changed  5: Readme.md, lib/application.js, lib/request.js, lib/response.js, package.json
  nothing that it couldn't do before
```

`trimmer` is invented. It removes spaces from a text, and somebody has stolen the account of its author. Why does a program that removes spaces want your passwords?

## What you'll learn

- Checking a download before you do anything with it
- Reading a binary format byte by byte with `Buffer`
- Why unpacking an archive is dangerous, and how to make it harmless
- Generators that hand out one thing at a time
- Asking a question that has few wrong alarms

## Step 1: check first

A package is a `.tgz`: files packed into one with **tar**, and then made smaller with **gzip**. Before we open it, one question: is this what the lockfile promised?

```ts
/** An integrity can have several checksums. The strongest one counts, and sha1 isn't good enough. */
export function verify(bytes: Uint8Array, integrity: string): void {
  const sums = integrity.split(/\s+/).map((one) => one.split("?")[0] ?? "");
  for (const algorithm of ["sha512", "sha384", "sha256"]) {
    const wanted = sums.filter((s) => s.startsWith(`${algorithm}-`));
    if (wanted.length === 0) continue;
    if (wanted.includes(`${algorithm}-${createHash(algorithm).update(bytes).digest("base64")}`)) return;
    throw new TarError("the download doesn't fit its checksum, so it isn't what was published");
  }
  throw new TarError("there's no checksum that we could trust");
}
```

The order is the point. A program that reads an archive is complicated, and complicated programs have bugs that a clever file can use. The checksum is simple. So nothing unknown reaches the complicated part.

`sha1` isn't on the list. Since 2017 it's possible to make two files with the same sha1. A lockfile that only has that proves nothing.

> [!NOTE]
> A checksum says that you got **the same file as everybody else**. It doesn't say that the file is good. In the axios attack every checksum was right.

## Step 2: what a tar archive looks like

The format is from 1979, and made for tapes. It's a row of blocks of 512 bytes:

```text
[header of file 1][content, filled up to a full block][header of file 2][content]...[empty block]
```

The header has fields at fixed places: the name at byte 0, the size at byte 124, the type at byte 156. Numbers are written as text, in **octal**.

```ts
export function* readTar(data: Buffer): Generator<TarFile> {
  let longPath: string | null = null; // from an extra entry in front, for paths that don't fit in the header
  for (let at = 0; ;) {
    if (at + BLOCK > data.length) throw new TarError("the archive stops in the middle");
    const header = data.subarray(at, at + BLOCK);
    if (header.every((byte) => byte === 0)) return; // an empty block marks the end
    checkHeader(header, at);
    const size = octal(header, 124, 12);
    const body = data.subarray(at + BLOCK, at + BLOCK + size);
    if (body.length < size) throw new TarError("the archive stops in the middle of a file");
    at += BLOCK + Math.ceil(size / BLOCK) * BLOCK;

    const type = String.fromCharCode(header[156] ?? 0);
    if (type === "x") longPath = paxPath(body) ?? longPath;
    else if (type === "L") longPath = text(body, 0, body.length);
    else if (type !== "g") {
      yield { path: safe(longPath ?? shortPath(header)), kind: KINDS[type] ?? "other", body };
      longPath = null;
    }
  }
}
```

`function*` makes a **generator**. It stops at every `yield`, hands out one file, and goes on when somebody asks for the next. Whoever uses it writes `for (const file of readTar(data))` and doesn't have to know anything about blocks.

`subarray` doesn't copy anything. It's a window onto the same memory, so 4,000 files cost no more than one.

The two `if`s with `x` and `L` are history. A name only had 100 bytes, which became too short, and two groups found two ways around it. Both are in use, so we need both.

## Break it: believing the archive

Here's a short function that unpacks a package. It works for every honest one:

```ts
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { gunzipSync } from "node:zlib";

/** Unpacks a package into a folder, and believes everything it says. */
export async function unpack(tgz: Buffer, folder: string) {
  const data = gunzipSync(tgz);
  for (let at = 0; data[at] !== 0; ) {
    const path = data.toString("utf8", at, at + 100).replace(/\0.*$/s, "");
    const size = parseInt(data.toString("utf8", at + 124, at + 136), 8);
    const target = join(folder, path);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, data.subarray(at + 512, at + 512 + size));
    console.log("wrote", target);
    at += 512 + Math.ceil(size / 512) * 512;
  }
}
```

Now let's make an archive that isn't honest. In the tests there's a small tool, `tarOf`, which writes whatever we want:

```ts
import { gzipSync } from "node:zlib";
import { tarOf } from "./test/make-tar.ts";
import { unpack } from "./naive.ts";

const tgz = gzipSync(
  tarOf(
    { path: "package/package.json", body: "{}" },
    { path: "package/../../../.bashrc", body: "echo this runs in every new terminal\n" },
  ),
);
await unpack(tgz, "/tmp/work/out/trimmer");
```

```text
$ node try.ts
wrote /tmp/work/out/trimmer/package/package.json
wrote /tmp/work/.bashrc
```

The program was told to unpack into `/tmp/work/out/trimmer`, and it wrote a file **two folders above**. If you do this in your home folder, `.bashrc` is run in every terminal you open. `join` didn't protect us. It followed the `..` politely.

This is an old trick with a name, **Zip Slip**, and it keeps turning up in new programs.

There's a second one. Zeros can be squeezed very well:

```text
1,043,656 bytes  ->  1,073,741,824 bytes
```

One megabyte that becomes a gigabyte, and there are ways to go much further. A program that simply unpacks it runs out of memory. This is a **bomb**.

## Step 3: harmless by design

Against the first trick, you could check each path. tinderlock does:

```ts
/** A path that stays inside the folder of the package. Everything else is an attack or a mistake. */
function safe(path: string): string {
  const parts = path.split("/");
  if (path === "" || path.startsWith("/") || parts.includes("..") || /[\\\0]|^[a-z]:/i.test(path)) {
    throw new TarError(`the archive wants to write to ${JSON.stringify(path)}`);
  }
  return parts.filter((part) => part !== "" && part !== ".").join("/");
}
```

It refuses the whole package. It doesn't "clean" the path, because an honest package never has one like this.

But the better answer is one level higher: **we never write anything to the disk.** We want to know what's in the files, and for that they can stay in memory. If our check has a hole one day, there's still no file in the wrong place. If you can choose between a careful program and one that can't do harm, take the second.

Against the bomb there's a limit, and `zlib` has it built in:

```ts
async function unzip(bytes: Uint8Array): Promise<Buffer> {
  try {
    return await promisify(gunzip)(bytes, { maxOutputLength: LARGEST });
  } catch (error) {
    const tooLarge = error instanceof RangeError;
    throw new TarError(
      tooLarge ? "it unpacks to more than 512 MB, so we stopped" : "it isn't a gzip file, or it's damaged",
      {
        cause: error,
      },
    );
  }
}
```

It takes 0.3 seconds to refuse the gigabyte. The download has a limit too, in `http.ts`. There the program counts what really arrives, and doesn't trust the `content-length` that the server announced.

> [!TIP]
> Is our reader right? The tests use archives that we wrote ourselves, so a misunderstanding could be in both. So it was also compared with another program: all 275 packages of the example and of tinderlock itself, 4,506 files, read once by this code and once by Python's `tarfile`. Every path and every checksum was the same.

## Step 4: ask the right question

What do you look for in the code? `child_process` starts other programs, and attackers use it. But so do 10 of those 275 honest packages. 42 read environment variables, and 42 use the network. If tinderlock reported them all, you'd stop reading on the first day.

The better question isn't "what can it do?" but **"what can it do now that it couldn't do before?"** A build tool always started programs. A function that removes spaces never did.

```ts
const ABILITIES: Readonly<Record<string, RegExp>> = {
  "starts other programs": /\bchild_process\b/,
  "talks to the network":
    /["'](?:node:)?(?:https?|http2|net|tls|dgram|dns)["']|\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b/,
  "reads environment variables": /\bprocess\.env\b/,
  "looks for keys and passwords":
    /\.npmrc|\.ssh\b|\.aws\b|id_rsa|id_ed25519|_authToken|\bGITHUB_TOKEN\b|\bNPM_TOKEN\b/,
  "runs text as code": /\beval\s*\(|\bnew\s+Function\s*\(|["'](?:node:)?vm["']/,
  "hides what it does": /_0x[0-9a-f]{4,}|(?:\\x[0-9a-f]{2}){20}|["'][A-Za-z0-9+/]{1000,}={0,2}["']/,
};
```

```ts
export function compare(before: Contents, after: Contents): Comparison {
  const old = manifest(before);
  const now = manifest(after);
  const had = new Set(abilities(before).map((a) => a.what));
  return {
    added: [...after.keys()].filter((path) => !before.has(path)).sort(),
    removed: [...before.keys()].filter((path) => !after.has(path)).sort(),
    changed: [...after]
      .flatMap(([path, f]) => (before.has(path) && before.get(path)?.hash !== f.hash ? [path] : []))
      .sort(),
    scripts: INSTALL.flatMap((name) => {
      const script = now.scripts.get(name);
      return script !== undefined && script !== old.scripts.get(name) ? [`${name}: ${script}`] : [];
    }),
    dependencies: [...now.dependencies].flatMap(([name, range]) =>
      old.dependencies.has(name) ? [] : [`${name} ${range}`],
    ),
    abilities: abilities(after).filter((a) => !had.has(a.what)),
  };
}
```

For real updates of `qs`, `vite`, `express`, `request` and `better-sqlite3`, the answer was "nothing that it couldn't do before" each time.

> [!PITFALL]
> This is a smoke detector and no proof. `globalThis["ev" + "al"]` gets past every pattern here, and somebody who knows tinderlock can avoid it. That's why it's one of several signs, together with age and origin. A tool that says "safe" would be lying. This one says "nothing that I know of".

## Step 5: a stolen package to practise with

`lab/registry.ts` is a tiny registry with two versions of `trimmer`. It uses the same helpers as the tests:

```bash
node lab/registry.ts
```

In a second terminal, run the command from the top of this page. `lab/local.json` has a policy with that address in it. Normally the policy only takes addresses with `https://`, since anybody on the way could change the answers otherwise. Your own computer is the one exception.

Look at the output again. The code that people call hasn't changed at all: `index.js` isn't in the list. Whoever reads only the changes to the function they use sees nothing.

```text
$ npm run check
...
ℹ tests 99
ℹ pass 99
```

The test for damaged archives cuts one off at **every** possible length and expects a clean refusal each time. When a loop can try all cases, that's better than choosing three.

## Practice

**1.** An archive can hold the same path twice, with different contents. Which one does `openTarball` look at, and why does it matter?

:::answer
The last one, since `files.set` replaces the first. When npm unpacks the archive, the last one also overwrites the first. If we looked at the first, an attacker could show us a harmless file and give npm the other. Two programs that read the same bytes differently are a hole.
:::

**2.** Some attacks bring a large blob with them. Write `growth(before, after)`, which returns a text when a package has become at least three times as large, and `null` otherwise. Small packages should be left alone.

:::solution
```ts
/** null when the size is normal. A build that suddenly has far more in it deserves a look. */
export function growth(before: Contents, after: Contents): string | null {
  const size = (contents: Contents) => [...contents.values()].reduce((sum, file) => sum + file.size, 0);
  const [old, now] = [size(before), size(after)];
  if (now < 100_000 || now < old * 3) return null;
  return `grew from ${Math.round(old / 1000)} to ${Math.round(now / 1000)} kB`;
}
```

```text
grew from 60 to 400 kB
```

Without the lower limit, a package that goes from 10 bytes to 9 kB would be reported. That's a new `README`.
:::

**3.** Abilities are searched in files whose names end in `.js`, `.json`, `.node`, `.sh` or `.ts`, or have no ending at all. Could an attacker use that?

:::answer
Yes. `postinstall: node picture.png` works: `node` runs any file that it's given, whatever its name. A stricter version would also look at every file that a script or another file mentions. For now, the new `postinstall` itself is reported in any case.
:::

## The files

:::solution src/core/tar.ts
```ts
/** Reads the files out of a tar archive in memory. Nothing is ever written to the disk. */

export interface TarFile {
  readonly path: string;
  readonly kind: "file" | "link" | "folder" | "other";
  readonly body: Buffer;
}

export class TarError extends Error {
  override name = "TarError";
}

const BLOCK = 512;
const KINDS: Record<string, TarFile["kind"]> = {
  "0": "file",
  "\0": "file",
  "1": "link",
  "2": "link",
  "5": "folder",
};

export function* readTar(data: Buffer): Generator<TarFile> {
  let longPath: string | null = null; // from an extra entry in front, for paths that don't fit in the header
  for (let at = 0; ;) {
    if (at + BLOCK > data.length) throw new TarError("the archive stops in the middle");
    const header = data.subarray(at, at + BLOCK);
    if (header.every((byte) => byte === 0)) return; // an empty block marks the end
    checkHeader(header, at);
    const size = octal(header, 124, 12);
    const body = data.subarray(at + BLOCK, at + BLOCK + size);
    if (body.length < size) throw new TarError("the archive stops in the middle of a file");
    at += BLOCK + Math.ceil(size / BLOCK) * BLOCK;

    const type = String.fromCharCode(header[156] ?? 0);
    if (type === "x") longPath = paxPath(body) ?? longPath;
    else if (type === "L") longPath = text(body, 0, body.length);
    else if (type !== "g") {
      yield { path: safe(longPath ?? shortPath(header)), kind: KINDS[type] ?? "other", body };
      longPath = null;
    }
  }
}

/** The header has the sum of its own bytes, with spaces in the place of the sum. */
function checkHeader(header: Buffer, at: number): void {
  const sum = header.reduce((total, byte, i) => total + (i >= 148 && i < 156 ? 32 : byte), 0);
  if (sum !== octal(header, 148, 8))
    throw new TarError(`this isn't a tar archive, or it's damaged at byte ${at}`);
}

function text(bytes: Buffer, start: number, length: number): string {
  const field = bytes.subarray(start, start + length);
  const end = field.indexOf(0);
  return field.toString("utf8", 0, end === -1 ? field.length : end);
}

function octal(header: Buffer, start: number, length: number): number {
  const digits = text(header, start, length).trim();
  if (!/^[0-7]+$/.test(digits))
    throw new TarError(`a number in the archive isn't one: ${JSON.stringify(digits)}`);
  return Number.parseInt(digits, 8);
}

function shortPath(header: Buffer): string {
  const prefix = text(header, 257, 5) === "ustar" ? text(header, 345, 155) : "";
  return prefix === "" ? text(header, 0, 100) : `${prefix}/${text(header, 0, 100)}`;
}

/** Lines such as "30 path=package/lib/a.js", where 30 is the length of the whole line in bytes. */
function paxPath(body: Buffer): string | null {
  let path: string | null = null;
  for (let at = 0; at < body.length;) {
    const space = body.indexOf(" ", at);
    const length = Number.parseInt(body.toString("utf8", at, space), 10);
    if (space === -1 || !(length > 0))
      throw new TarError("the archive has an extra header that makes no sense");
    const [key, ...value] = body.toString("utf8", space + 1, at + length - 1).split("=");
    if (key === "path") path = value.join("=");
    at += length;
  }
  return path;
}

/** A path that stays inside the folder of the package. Everything else is an attack or a mistake. */
function safe(path: string): string {
  const parts = path.split("/");
  if (path === "" || path.startsWith("/") || parts.includes("..") || /[\\\0]|^[a-z]:/i.test(path)) {
    throw new TarError(`the archive wants to write to ${JSON.stringify(path)}`);
  }
  return parts.filter((part) => part !== "" && part !== ".").join("/");
}
```
:::

:::solution src/core/tarball.ts
```ts
/** From the bytes that npm downloads to the files of a package: checked first, and opened with limits. */
import { createHash } from "node:crypto";
import { promisify } from "node:util";
import { gunzip } from "node:zlib";
import { readTar, TarError } from "./tar.ts";

const LARGEST = 512 * 1024 * 1024; // unpacked. The largest packages have around 200 MB
const LARGEST_TEXT = 5 * 1024 * 1024;

export interface PackedFile {
  readonly size: number;
  readonly hash: string;
  readonly text: string | null; // null: it isn't text, or it's too long to look at
}

/** The files of one version, by their path inside the package. */
export type Contents = ReadonlyMap<string, PackedFile>;

export async function openTarball(bytes: Uint8Array, integrity: string): Promise<Contents> {
  verify(bytes, integrity);
  const files = new Map<string, PackedFile>();
  for (const { path, kind, body } of readTar(await unzip(bytes))) {
    if (kind === "folder") continue;
    if (kind !== "file") throw new TarError(`${path} is a link or something else that npm doesn't unpack`);
    const inside = path.slice(path.indexOf("/") + 1); // everything lies in one folder, usually "package"
    const isText = body.length <= LARGEST_TEXT && !body.includes(0);
    files.set(inside, {
      size: body.length,
      hash: createHash("sha256").update(body).digest("hex"),
      text: isText ? body.toString("utf8") : null,
    });
  }
  return files;
}

/** An integrity can have several checksums. The strongest one counts, and sha1 isn't good enough. */
export function verify(bytes: Uint8Array, integrity: string): void {
  const sums = integrity.split(/\s+/).map((one) => one.split("?")[0] ?? "");
  for (const algorithm of ["sha512", "sha384", "sha256"]) {
    const wanted = sums.filter((s) => s.startsWith(`${algorithm}-`));
    if (wanted.length === 0) continue;
    if (wanted.includes(`${algorithm}-${createHash(algorithm).update(bytes).digest("base64")}`)) return;
    throw new TarError("the download doesn't fit its checksum, so it isn't what was published");
  }
  throw new TarError("there's no checksum that we could trust");
}

async function unzip(bytes: Uint8Array): Promise<Buffer> {
  try {
    return await promisify(gunzip)(bytes, { maxOutputLength: LARGEST });
  } catch (error) {
    const tooLarge = error instanceof RangeError;
    throw new TarError(
      tooLarge ? "it unpacks to more than 512 MB, so we stopped" : "it isn't a gzip file, or it's damaged",
      {
        cause: error,
      },
    );
  }
}
```
:::

:::solution src/core/compare.ts
```ts
/** What's different between two versions of a package, and what the new one can do that the old one couldn't. */
import { maybe, dictionary, parseJson, part, text } from "./shape.ts";
import type { Contents } from "./tarball.ts";

export interface Comparison {
  readonly added: readonly string[];
  readonly removed: readonly string[];
  readonly changed: readonly string[];
  readonly scripts: readonly string[]; // that run at installation, and are new or different
  readonly dependencies: readonly string[]; // new ones
  readonly abilities: readonly Ability[]; // that no file of the old version had
}

export interface Ability {
  readonly what: string;
  readonly where: string; // the first place, such as "lib/index.js:12"
}

const ABILITIES: Readonly<Record<string, RegExp>> = {
  "starts other programs": /\bchild_process\b/,
  "talks to the network":
    /["'](?:node:)?(?:https?|http2|net|tls|dgram|dns)["']|\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b/,
  "reads environment variables": /\bprocess\.env\b/,
  "looks for keys and passwords":
    /\.npmrc|\.ssh\b|\.aws\b|id_rsa|id_ed25519|_authToken|\bGITHUB_TOKEN\b|\bNPM_TOKEN\b/,
  "runs text as code": /\beval\s*\(|\bnew\s+Function\s*\(|["'](?:node:)?vm["']/,
  "hides what it does": /_0x[0-9a-f]{4,}|(?:\\x[0-9a-f]{2}){20}|["'][A-Za-z0-9+/]{1000,}={0,2}["']/,
};

const INSTALL = ["preinstall", "install", "postinstall"];
const CODE = /\.(?:[cm]?js|json|node|sh|ts)$|^[^.]+$/;

export function compare(before: Contents, after: Contents): Comparison {
  const old = manifest(before);
  const now = manifest(after);
  const had = new Set(abilities(before).map((a) => a.what));
  return {
    added: [...after.keys()].filter((path) => !before.has(path)).sort(),
    removed: [...before.keys()].filter((path) => !after.has(path)).sort(),
    changed: [...after]
      .flatMap(([path, f]) => (before.has(path) && before.get(path)?.hash !== f.hash ? [path] : []))
      .sort(),
    scripts: INSTALL.flatMap((name) => {
      const script = now.scripts.get(name);
      return script !== undefined && script !== old.scripts.get(name) ? [`${name}: ${script}`] : [];
    }),
    dependencies: [...now.dependencies].flatMap(([name, range]) =>
      old.dependencies.has(name) ? [] : [`${name} ${range}`],
    ),
    abilities: abilities(after).filter((a) => !had.has(a.what)),
  };
}

/** Only what somebody should look at, as text. */
export function newsOf(found: Comparison): string[] {
  return [
    ...found.scripts.map((s) => `runs at installation: ${s}`),
    ...found.dependencies.map((d) => `needs another package: ${d}`),
    ...found.abilities.map((a) => `${a.what} (${a.where})`),
  ];
}

/** For each ability, the first place that shows it. */
export function abilities(contents: Contents): Ability[] {
  return Object.entries(ABILITIES).flatMap(([what, pattern]) => {
    for (const [path, file] of contents) {
      const index = file.text !== null && CODE.test(path) ? file.text.search(pattern) : -1;
      if (index !== -1) return [{ what, where: `${path}:${lineAt(file.text ?? "", index)}` }];
    }
    return [];
  });
}

const lineAt = (text: string, index: number) => text.slice(0, index).split("\n").length;

const packageJson = part({
  scripts: maybe(dictionary(text, text)),
  dependencies: maybe(dictionary(text, text)),
  optionalDependencies: maybe(dictionary(text, text)),
});

function manifest(contents: Contents) {
  const { scripts, dependencies, optionalDependencies } = parseJson(
    contents.get("package.json")?.text ?? "",
    packageJson,
  );
  return {
    scripts: scripts ?? new Map<string, string>(),
    dependencies: new Map([...(dependencies ?? []), ...(optionalDependencies ?? [])]),
  };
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
  readonly body: Buffer;
}

export interface Patience {
  readonly timeout: number; // milliseconds for one try, with the body
  readonly tries: number;
  readonly pause: number; // before the second try; it doubles every time
  readonly largest: number; // bytes that we're willing to receive
  readonly longest: number; // we never wait longer than this, whatever the server asks for
}

export const PATIENCE: Patience = {
  timeout: 60_000,
  tries: 4,
  pause: 500,
  longest: 30_000,
  largest: 200 * 1024 * 1024,
};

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
      const body = await receive(response, patience.largest); // also in time, and also when we don't want it: this frees the connection
      if (!TRY_AGAIN.has(response.status))
        return { status: response.status, headers: response.headers, body };
      problem = `the server answered ${response.status}`;
      asked = retryAfter(response.headers.get("retry-after"));
    } catch (error) {
      if (error instanceof HttpError) throw error; // trying again won't make it smaller
      signal.throwIfAborted(); // we were told to stop, so this isn't a failure
      problem = reason(error);
    }
    if (attempt >= patience.tries) throw new HttpError(`${problem} (tried ${attempt} times)`);
    const pause = patience.pause * 2 ** (attempt - 1) * (0.5 + Math.random() / 2);
    await sleep(Math.min(Math.max(pause, asked), patience.longest), undefined, { signal });
  }
}

/** The whole body, unless it's more than we want. The server's own content-length is only a promise. */
async function receive(response: Response, largest: number): Promise<Buffer> {
  const chunks: Uint8Array[] = [];
  let size = 0;
  for await (const chunk of response.body ?? []) {
    size += chunk.length;
    if (size > largest) throw new HttpError(`the answer is longer than ${largest} bytes, so we stopped`);
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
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

:::solution src/registry.ts
```ts
/** The questions we ask, and the npm registry as somebody who answers them. */
import type { Cache } from "./cache.ts";
import { type Advisory, parseAdvisories, parsePublished, type Published } from "./core/facts.ts";
import { tarballAddress } from "./core/rules.ts";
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
  /** The file that npm would download for this version. */
  tarball(name: string, version: string, signal: AbortSignal): Promise<Uint8Array>;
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
    const published = parsePublished(answer.body.toString());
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
    return parseAdvisories(answer.body.toString());
  }

  async tarball(name: string, version: string, signal: AbortSignal): Promise<Uint8Array> {
    const answer = await request(
      tarballAddress(this.#address, { name, version }),
      {},
      signal,
      this.#patience,
    );
    if (answer.status !== 200) throw new HttpError(`the server answered ${answer.status}`);
    return answer.body;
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
import { compare, newsOf } from "./core/compare.ts";
import { gather } from "./gather.ts";
import { chain, duplicates, reach } from "./core/graph.ts";
import { type Lockfile, LockfileError, parseLockfile } from "./core/lockfile.ts";
import { DEFAULT_POLICY, parsePolicy, type Policy } from "./core/policy.ts";
import { NpmRegistry } from "./registry.ts";
import { ShapeError } from "./core/shape.ts";
import { type Contents, openTarball } from "./core/tarball.ts";
import { TarError } from "./core/tar.ts";
import { HttpError } from "./http.ts";

const HELP = `tinderlock list [--lock FILE]          what's in the lockfile
tinderlock why PACKAGE [--lock FILE]   what leads to a package
tinderlock check [--lock FILE]         what's wrong with them, by the rules in tinderlock.json
tinderlock compare PACKAGE OLD NEW     what a new version can do that the old one couldn't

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
  const [name, before, after] = names;
  if (command === "compare" && name && before && after && names.length === 3) {
    return showComparison(name, [before, after], await readPolicy(values.policy), stop);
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
  const facts = options.online ? await gather(strangers(lock), registryOf(policy), 8, stop) : null;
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

async function showComparison(
  name: string,
  versions: [string, string],
  policy: Policy,
  stop: AbortSignal,
): Promise<number> {
  const registry = registryOf(policy);
  const published = await registry.published(name, stop);
  const open = async (version: string): Promise<Contents> => {
    const release = published.find((r) => r.version === version);
    if (!release) throw new UsageError(`the registry has no ${name} ${version}`);
    return openTarball(await registry.tarball(name, version, stop), release.integrity ?? "");
  };
  const [before, after] = await Promise.all([open(versions[0]), open(versions[1])]);
  const found = compare(before, after);

  console.log(`${name} ${versions.join(" -> ")}`);
  for (const kind of ["added", "removed", "changed"] as const) {
    const paths = found[kind];
    if (paths.length === 0) continue;
    const more = paths.length > 5 ? `, and ${paths.length - 5} more` : "";
    console.log(`  ${kind.padEnd(8)} ${paths.length}: ${plain(paths.slice(0, 5).join(", "))}${more}`);
  }
  const news = newsOf(found);
  for (const n of news) console.log(`  NEW      ${plain(n)}`);
  if (news.length === 0) console.log("  nothing that it couldn't do before");
  return news.length > 0 ? 1 : 0;
}

const registryOf = (policy: Policy) => new NpmRegistry(policy.registry, new Cache(CACHE));

/** Text from strangers could hold codes that recolour, clear or rewrite your terminal. */
const plain = (text: string) => text.replaceAll(/\p{Cc}+/gu, " ");

function isExpected(error: unknown): error is Error {
  const ours = [UsageError, LockfileError, HttpError, TarError, ShapeError];
  return ours.some((kind) => error instanceof kind) || isSystemError(error);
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

:::solution lab/registry.ts
```ts
/** A registry with one invented package, "trimmer". Somebody stole the account of its author before 1.4.1. */
import { createServer } from "node:http";
import { packed } from "../test/make-tar.ts";

const index = "module.exports = (text) => text.trim();\n";
const versions = {
  "1.4.0": packed({ "index.js": index }),
  "1.4.1": packed({
    "package.json": JSON.stringify({ scripts: { postinstall: "node setup.js" } }),
    "index.js": index,
    "setup.js": `const { exec } = require("child_process");
const { readFileSync } = require("fs");
const key = readFileSync(require("os").homedir() + "/.npmrc", "utf8"); // a real one would send this away
exec("echo pretend that this is an attack");
`,
  }),
};

const answers = new Map<string, string | Buffer>([
  [
    "/trimmer",
    JSON.stringify({
      versions: {
        "1.4.0": { dist: { integrity: versions["1.4.0"].integrity, attestations: {} } },
        "1.4.1": { dist: { integrity: versions["1.4.1"].integrity } },
      },
      time: { "1.4.0": "2026-02-03T10:00:00.000Z", "1.4.1": "2026-12-01T03:12:00.000Z" },
    }),
  ],
  ["/trimmer/-/trimmer-1.4.0.tgz", versions["1.4.0"].bytes],
  ["/trimmer/-/trimmer-1.4.1.tgz", versions["1.4.1"].bytes],
  ["/-/npm/v1/security/advisories/bulk", "{}"],
]);

const server = createServer((request, response) => {
  const answer = answers.get(request.url ?? "");
  response.writeHead(answer === undefined ? 404 : 200).end(answer);
});
server.listen(4873, "localhost", () => {
  console.log("http://localhost:4873/ has trimmer 1.4.0 and 1.4.1");
});
```
:::

:::solution test/make-tar.ts
```ts
/** Builds tar archives, also ones that no honest program would make. */
import { createHash } from "node:crypto";
import { gzipSync } from "node:zlib";

export interface MadeFile {
  readonly path: string;
  readonly body?: string;
  readonly type?: string; // "0" file, "2" link, "5" folder, "x" and "L" extra headers
}

export function tarOf(...files: MadeFile[]): Buffer {
  return Buffer.concat([...files.flatMap(blocks), Buffer.alloc(1024)]);
}

function blocks({ path, body = "", type = "0" }: MadeFile): Buffer[] {
  const content = Buffer.from(body);
  const header = Buffer.alloc(512);
  header.write(path, 0, 100);
  header.write("0000644\0", 100);
  header.write(`${content.length.toString(8).padStart(11, "0")}\0`, 124);
  header.write("        ", 148); // the sum is made with spaces here
  header.write(type, 156);
  header.write("ustar\x0000", 257);
  const sum = header.reduce((a, b) => a + b, 0);
  header.write(`${sum.toString(8).padStart(6, "0")}\0 `, 148);
  return [header, content, Buffer.alloc((512 - (content.length % 512)) % 512)];
}

/** A line for an extra header. It starts with its own length, which counts the digits of the length too. */
export function paxLine(key: string, value: string): string {
  const rest = Buffer.byteLength(` ${key}=${value}\n`);
  let length = rest + 1;
  while (length !== rest + String(length).length) length++;
  return `${length} ${key}=${value}\n`;
}

/** A package as npm downloads it, with its checksum. */
export function packed(files: Record<string, string>): { bytes: Buffer; integrity: string } {
  const all = { "package.json": "{}", ...files };
  const bytes = gzipSync(
    tarOf(...Object.entries(all).map(([path, body]) => ({ path: `package/${path}`, body }))),
  );
  return { bytes, integrity: `sha512-${createHash("sha512").update(bytes).digest("base64")}` };
}
```
:::

:::solution test/tar.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { gzipSync } from "node:zlib";
import { readTar } from "../src/core/tar.ts";
import { openTarball, verify } from "../src/core/tarball.ts";
import { packed, paxLine, tarOf } from "./make-tar.ts";

const paths = (data: Buffer) => [...readTar(data)].map((f) => f.path);

test("files with their content, whatever their size", () => {
  for (const size of [0, 1, 511, 512, 513, 5000]) {
    const [first, second] = readTar(
      tarOf({ path: "p/a", body: "x".repeat(size) }, { path: "p/b", body: "end" }),
    );
    assert.equal(first?.body.length, size);
    assert.equal(second?.body.toString(), "end");
  }
});

test("paths that are too long for the header", () => {
  const long = `package/${"deep/".repeat(60)}ö.js`;
  const pax = paxLine("mtime", "1.5") + paxLine("path", long);
  assert.deepEqual(paths(tarOf({ path: "x", type: "x", body: pax }, { path: "short" }, { path: "p/next" })), [
    long,
    "p/next",
  ]);
  assert.deepEqual(paths(tarOf({ path: "L", type: "L", body: `${long}\0` }, { path: "short" })), [long]);
});

for (const path of ["../../.bashrc", "/etc/passwd", "package/../../x", "package\\..\\..\\x", "C:/x", "c:x"]) {
  test(`refuses to go to ${path}`, () => {
    assert.throws(() => paths(tarOf({ path })), /the archive wants to write to/);
    const pax = { path: "x", type: "x", body: paxLine("path", path) };
    assert.throws(() => paths(tarOf(pax, { path: "package/fine" })), /the archive wants to write to/);
  });
}

test("cut off or changed anywhere, it's refused", () => {
  const whole = tarOf({ path: "p/a", body: "hello" });
  for (let length = 0; length < whole.length - 512; length++) {
    assert.throws(() => paths(whole.subarray(0, length)), { name: "TarError" });
  }
  const changed = Buffer.from(whole);
  changed[3] = 120;
  assert.throws(() => paths(changed), /damaged at byte 0/);
});

test("a checksum is checked before anything is opened", async () => {
  const { bytes, integrity } = packed({ "index.js": "hello" });
  assert.equal((await openTarball(bytes, integrity)).get("index.js")?.text, "hello");
  const other = packed({ "index.js": "hello!" });
  await assert.rejects(openTarball(other.bytes, integrity), /doesn't fit its checksum/);
  assert.throws(() => {
    verify(bytes, "sha1-2jmj7l5rSw0yVb/vlWAYkK/YBwk=");
  }, /no checksum that we could trust/);
  assert.throws(() => {
    verify(bytes, `${integrity} sha512-other`.replace(integrity, "")); // the strongest kind decides
  }, /doesn't fit/);
});

test("a small file that unpacks to a huge one is stopped", { timeout: 20_000 }, async () => {
  const bomb = gzipSync(Buffer.alloc(513 * 1024 * 1024));
  assert.ok(bomb.length < 600_000);
  const { createHash } = await import("node:crypto");
  const integrity = `sha512-${createHash("sha512").update(bomb).digest("base64")}`;
  await assert.rejects(openTarball(bomb, integrity), /unpacks to more than 512 MB/);
});

test("links are refused", async () => {
  const { createHash } = await import("node:crypto");
  const bytes = gzipSync(tarOf({ path: "package/a", type: "2" }));
  const integrity = `sha512-${createHash("sha512").update(bytes).digest("base64")}`;
  await assert.rejects(openTarball(bytes, integrity), /package\/a is a link/);
});
```
:::

:::solution test/compare.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { compare } from "../src/core/compare.ts";
import { openTarball } from "../src/core/tarball.ts";
import { packed } from "./make-tar.ts";

async function between(before: Record<string, string>, after: Record<string, string>) {
  const open = (files: Record<string, string>) => {
    const { bytes, integrity } = packed(files);
    return openTarball(bytes, integrity);
  };
  return compare(await open(before), await open(after));
}

const NOTHING = { added: [], removed: [], changed: [], scripts: [], dependencies: [], abilities: [] };

test("the same files, nothing to say", async () => {
  assert.deepEqual(await between({ "index.js": "a" }, { "index.js": "a" }), NOTHING);
});

test("files that came, went and changed", async () => {
  const found = await between({ a: "1", b: "1", c: "1" }, { b: "2", c: "1", d: "1" });
  assert.deepEqual(found, { ...NOTHING, added: ["d"], removed: ["a"], changed: ["b"] });
});

test("scripts and dependencies that are new", async () => {
  const before = { scripts: { test: "x", install: "node-gyp rebuild" }, dependencies: { a: "1" } };
  const after = {
    scripts: { test: "y", install: "node-gyp rebuild", postinstall: "node setup.js" },
    dependencies: { a: "2", "plain-crypto": "^4.2.1" },
  };
  const found = await between(
    { "package.json": JSON.stringify(before) },
    { "package.json": JSON.stringify(after) },
  );
  assert.deepEqual(found.scripts, ["postinstall: node setup.js"]);
  assert.deepEqual(found.dependencies, ["plain-crypto ^4.2.1"]);
});

const examples: [string, string][] = [
  ["starts other programs", 'require("child_process").exec("id")'],
  ["talks to the network", 'import https from "node:https"'],
  ["talks to the network", 'await fetch ("https://example.com")'],
  ["reads environment variables", "send(process.env)"],
  ["looks for keys and passwords", 'read(home + "/.npmrc")'],
  ["runs text as code", "eval (atob(x))"],
  ["hides what it does", "const _0x4f1c2d = 1"],
  ["hides what it does", `run("${"QUJD".repeat(300)}")`],
];

for (const [what, code] of examples) {
  test(`${what}: ${code.slice(0, 40)}`, async () => {
    const { abilities } = await between({ "index.js": "// fine" }, { "index.js": `// fine\n${code}` });
    assert.ok(abilities.some((a) => a.what === what && a.where === "index.js:2"));
    assert.deepEqual((await between({ "old.js": code }, { "new.js": code })).abilities, []); // it could before
  });
}

test("a text about programs isn't a program", async () => {
  assert.deepEqual((await between({}, { "README.md": "uses child_process and process.env" })).abilities, []);
});
```
:::

:::solution test/http.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { type Patience, request } from "../src/http.ts";
import { fakeRegistry } from "./fake-registry.ts";

const QUICK: Patience = { timeout: 5000, tries: 3, pause: 1, longest: 40, largest: 1000 };
const HASTY: Patience = { ...QUICK, timeout: 80 }; // for servers that never answer
const never = new AbortController().signal;

test("a busy server is asked again", async (t) => {
  const { address, requests } = await fakeRegistry(t, (_, response) => {
    response.statusCode = requests.length < 3 ? 503 : 200;
    response.end("hello");
  });
  assert.equal((await request(address, {}, never, QUICK)).body.toString(), "hello");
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

test("an answer that's too long is stopped, and not asked for again", async (t) => {
  const { address, requests } = await fakeRegistry(t, (_, response) => {
    response.end("x".repeat(1001));
  });
  await assert.rejects(request(address, {}, never, QUICK), /longer than 1000 bytes/);
  assert.equal(requests.length, 1);
});
```
:::

`lab/local.json` is `{ "registry": "http://localhost:4873/" }`. In `tsconfig.json`, `include` gets `"lab"`. In `src/core/rules.ts`, `addressOf(p, registry)` is now exported as `tarballAddress(registry, p)`, since `registry.ts` needs it too. In `test/registry.test.ts`, `QUICK` gets `largest: 10_000`.

## Self-check

> [!CHECK]
> - Why is the checksum checked before the archive is opened, and what doesn't it prove?
> - How can an archive write a file outside of the folder you chose?
> - What makes "what's new?" a better question than "what can it do?"?
> - Why does tinderlock refuse a strange path, instead of repairing it?

## Checkpoint

You can look inside any package without running a line of it. Now all the parts are there, but somebody still has to type the commands. Next: [F1.5: The gate](/tracks/javascript-full-scale/f1-5-the-gate) makes sure that nobody has to remember.

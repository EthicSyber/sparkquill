---
title: "F4.3: Sealed envelopes"
group: "Level 4: Expert (hearthpad)"
summary: Lock every change so that the server can carry it but can't read, change, swap or invent anything - and find out where encryption alone isn't enough.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

Two people share a link. The server between them sees this, and nothing else:

```text
$ node src/main.ts
the link:  https://pad.example/#JWSHdMmqiv-_SzhA92tu3U_byNgsXZuhRo6w68yJ1Gg

the server gets this for the room EqwtUOazPiez-hCwv-WyEw:
  by         ClfuHhOBgTcPhpQjO139DGcUpDnvoNGxNGluzqIbzis
  seq        0
  before     -
  body       wcWdkAMfChqxY4twho-xqKUuCRWCxy8IGrPHTudIWllUt4Kgt5zBGbVv2fYP... (1403)
  signature  7CwCEl8IY-QclDt4nkn6jkCaK98R5n-R9QBVxnV23j2FhN9I6RFwaAMIMjoq... (86)

Ben sees:  The key is under the mat. (0 problems)
changed on its way: envelope 0 isn't signed by its author
```

## What you'll learn

- Web Crypto: AES-GCM, Ed25519 and HKDF, without a library
- That "encrypted" doesn't mean "unchanged"
- To make a list of what a **dishonest server** could do, and to close each point
- What the size and the number of messages still tell

> [!WARNING]
> We use finished, well-known building blocks, and put them together carefully. Never invent a cipher of your own. And also with good blocks, a program for people whose safety depends on it has to be checked by somebody else who does this for a living. Nobody has done that for hearthpad.

## Step 1: the secret in the link

Who may read the document? Everybody who has the link. For this, the link has to contain a secret that the server never gets to see. There's a place for that: **what's behind the `#` is never sent by a browser.** It was meant for jumping to a chapter.

From this one secret, we need several things: a name for the document on the server, a proof that we know the secret, and keys. They mustn't tell anything about each other. HKDF makes them:

```ts
export async function openRoom(secret: string): Promise<Room> {
  const bytes = toBytes(secret);
  if (bytes.length !== 32) throw new Error("this link isn't complete");
  const root = await crypto.subtle.importKey("raw", bytes, "HKDF", false, ["deriveBits", "deriveKey"]);
  /** Different keys for different purposes. None of them tells anything about the others, or the secret. */
  const from = (purpose: string) =>
    ({
      name: "HKDF",
      hash: "SHA-256",
      salt: new Uint8Array(),
      info: utf8(`hearthpad 1 ${purpose}`),
    }) as const;
  const text = async (purpose: string): Promise<string> =>
    toText(new Uint8Array(await crypto.subtle.deriveBits(from(purpose), root, 128)));
  const keys = new Map<string, Promise<CryptoKey>>();
  return {
    id: await text("room"),
    token: await text("token"),
    keyFor: (author) => {
      let key = keys.get(author);
      if (!key) {
        const algorithm = { name: "AES-GCM", length: 256 };
        key = crypto.subtle.deriveKey(from(`key ${author}`), root, algorithm, false, ["encrypt", "decrypt"]);
        keys.set(author, key);
      }
      return key;
    },
  };
}
```

The server knows the name of the room and the token. It can calculate for as long as it likes, neither of them leads back to the secret.

## Break it: encrypted, and changed anyway

```ts
/** Encrypted, but nobody checks whether it has been changed: AES-CTR. */
const key = await crypto.subtle.generateKey({ name: "AES-CTR", length: 256 }, false, ["encrypt", "decrypt"]);
const counter = crypto.getRandomValues(new Uint8Array(16));
const settings = { name: "AES-CTR", counter, length: 64 };

const text = "Please pay 100 euros to Ada";
const sealed = new Uint8Array(await crypto.subtle.encrypt(settings, key, new TextEncoder().encode(text)));
console.log("the server sees: ", Buffer.from(sealed).toString("hex").slice(0, 40), "...");

// The server has no key. But it guesses that there's a 1 at place 11, and it would prefer a 9.
sealed[11] = (sealed[11] ?? 0) ^ "1".charCodeAt(0) ^ "9".charCodeAt(0);

const opened = await crypto.subtle.decrypt(settings, key, sealed);
console.log("the reader sees: ", new TextDecoder().decode(opened));
```

```text
$ node lab/no-check.ts
the server sees:  6007c6fdab38e3f78e60970f91a3b5236c16a34d ...
the reader sees:  Please pay 900 euros to Ada
```

The server doesn't have the key, and couldn't read a word. But it knew what such a message looks like, and turned one letter into another. AES-CTR lays a random pattern over the text. Whoever changes one bit of the result changes the same bit of the text.

AES-**GCM** does the same, and adds a checksum that only somebody with the key can make. So: always use a mode that checks as well. The word for that is *authenticated encryption*.

## Step 2: signed

GCM isn't enough for us, though. All members have the same secret. So Eve, who's also in the document, could make an envelope that says "from Ada", and the checksum would be right.

That's why each author gets a pair of keys for signing, and **the public key is the author's name**. There's no list of who has which key, and nobody to believe. If the signature fits the name, it's from this author.

And the pair is new each time that somebody opens the document. The simulator asked for that in the last lesson: after each start, a new name. Now it's done by itself, since the private key is never saved anywhere.

```ts
async #seal(content: Content): Promise<Envelope> {
  const { by } = this;
  const [seq, before] = [this.#seq, this.#before];
  const json = utf8(JSON.stringify(content));
  const padded = new Uint8Array(Math.ceil((json.length + 1) / BLOCK) * BLOCK).fill(32); // spaces
  padded.set(json);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const additionalData = utf8(label(this.#room, { by, seq, before }));
  const settings = { name: "AES-GCM", iv, additionalData };
  const locked = await crypto.subtle.encrypt(settings, await this.#room.keyFor(by), padded);
  const body = toText(new Uint8Array([...iv, ...new Uint8Array(locked)]));
  const signed = utf8(`${label(this.#room, { by, seq, before })} ${body}`);
  const signature = toText(new Uint8Array(await crypto.subtle.sign("Ed25519", this.#privateKey, signed)));
  const envelope = { by, seq, before, body, signature };
  this.#seq++;
  this.#before = await hashOf(envelope);
  return envelope;
}
```

Three details in there:

- **`iv`** has to be new for each envelope. With GCM, two texts with the same key and the same `iv` are a catastrophe: whoever sees both learns something about each of them, and can forge others. 96 random bits are enough for that, as long as a key isn't used for billions of envelopes. And ours is only for one author in one session.
- **Padding.** Encryption doesn't hide the length. An envelope with 3 letters more is 3 letters longer, and from this, others have guessed what was typed. We fill it up to the next 1,024 bytes.
- **`additionalData`**: what isn't secret, but has to be right. If the room, the author, the number or the hash is changed, the envelope doesn't open any more.

## Step 3: one belongs to the next

Each envelope is locked and signed now. What could a dishonest server still do? It could **leave one out**, or show them in a different order. Each single envelope would be genuine.

So each one has a number and the hash of the one before it. It's a chain, as in Git, one for each author:

```ts
/** null if we've had this envelope already. */
async open(envelope: Envelope): Promise<Content | null> {
  const { by, seq, before, body, signature } = envelope;
  const hashes = this.#hashes.get(by) ?? [];
  const hash = await hashOf(envelope);
  if (seq < hashes.length) {
    if (hashes[seq] === hash) return null;
    throw new TamperError(`there are two different envelopes ${seq} of one author`);
  }
  if (seq > hashes.length) throw new TamperError(`envelope ${hashes.length} is missing before ${seq}`);
  if (before !== (hashes.at(-1) ?? "")) throw new TamperError(`envelope ${seq} belongs to another row`);

  if (!(await isSigned(by, signature, `${label(this.#room, envelope)} ${body}`))) {
    throw new TamperError(`envelope ${seq} isn't signed by its author`);
  }
  let opened: ArrayBuffer;
  try {
    const bytes = toBytes(body);
    const additionalData = utf8(label(this.#room, envelope));
    const settings = { name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData };
    opened = await crypto.subtle.decrypt(settings, await this.#room.keyFor(by), bytes.subarray(12));
  } catch {
    throw new TamperError(`envelope ${seq} can't be opened with this link`);
  }
  // Whoever has the link can write, and may write nonsense. So the content is checked like any other input.
  const content = checkContent(JSON.parse(new TextDecoder().decode(opened)), by);
  hashes.push(hash);
  this.#hashes.set(by, hashes);
  return content;
}
```

The test goes through the whole list of tricks, and each one has to be noticed:

```ts
const attacks: Record<string, [Envelope[], RegExp]> = {
  "changes a letter": [[{ ...one, body: flip(one.body) }], /isn't signed/],
  "changes the signature": [[{ ...one, signature: flip(one.signature) }], /isn't signed/],
  "sends rubbish": [[{ ...one, by: "?", signature: "?" }], /isn't signed/],
  "gives it another author": [[{ ...one, by: ben.by }], /isn't signed/],
  "leaves one out": [[one, three], /envelope 1 is missing before 2/],
  "leaves one out and gives a new number": [[one, { ...three, seq: 1 }], /belongs to another row/],
  "turns the order around": [[two, one], /envelope 0 is missing before 1/],
  "takes one from another document": [[elsewhere], /isn't signed/],
  "puts another one in its place": [[fromBen, { ...one, by: ben.by, seq: 0 }], /two different envelopes 0/],
};
```

> [!TIP]
> Write such a list **before** the code. "What could somebody do who controls this part?" For each line, there's a test. What you can't close belongs in the README.

One is still missing: the server simply doesn't show us the **latest** envelopes. There's no gap then, and nothing is wrong. We can't notice that alone, but we can together. In each envelope, there's what its author knew at that moment. If Ben has seen 17 numbers from Ada, and we've only got 12, then the server is keeping something from us. That's what `behind` in `pad.ts` is for.

If it keeps everything back from everybody, nobody notices. Then it's just a server that doesn't work.

## Step 4: a member who lies

The envelope is genuine, it's signed, and it opens. Is what's inside all right now?

No. Eve has the link and can lock whatever she wants: a change in Ada's name, a number of -1, a deletion of 10³⁰⁰ letters that keeps our loop busy forever. **A signature says who it's from, and not that it's sensible.**

```ts
function checkChange(value: unknown, by: string): Change {
  const change = fields(value, "a change");
  const own = id(change.id);
  if (own.by !== by) fail("a change in the name of somebody else");
  if (change.type === "delete") {
    const length = count(change.length, "a length");
    if (length === 0) fail("a length");
    return { type: "delete", id: own, target: id(change.target), length };
  }
  if (change.type !== "insert") fail("a kind of change");
  const { side, parent } = change;
  if (side !== "left" && side !== "right") fail("a side");
  if (change.text === "") fail("an empty text");
  return {
    type: "insert",
    id: own,
    text: text(change.text, "a text"),
    parent: parent === null ? null : id(parent),
    side,
  };
}
```

That's the same idea as `readLockfile` in F1.1. There, it was a file from the internet, and here it's a message from a friend.

## Step 5: all together

`Pad` connects the text, the author and the reader. The rest of the program only sees this one:

```ts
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
```

`known` only has what's new since our last envelope. My first version sent the whole list each time. With a new name at each start, a document in which people have written on 500 occasions would've had 500 names in every single envelope.

## What the server still sees

- which rooms there are, and from which address somebody connects
- when somebody writes, and roughly how much, in steps of 1,024 bytes
- how many sessions there have been, as each one has its own key

You can read a lot from that. "These two write to each other at three in the morning" is a message as well, without a single word. Whoever wants to hide that needs different tools, such as Tor.

## Practice

**1.** A name such as "Ada" is only a claim in our program. Two people want to be sure, and call each other. Write `safetyNumber(by)`, which turns the public key into six groups of five digits that they can read to each other.

:::solution
```ts
/** Six groups of digits that two people can read to each other on the phone. */
export async function safetyNumber(by: string): Promise<string> {
  const bytes = new TextEncoder().encode(`hearthpad safety number ${by}`);
  const hash = new DataView(await crypto.subtle.digest("SHA-256", bytes));
  const groups = Array.from({ length: 6 }, (_, i) => hash.getUint32(i * 4) % 100_000);
  return groups.map((group) => String(group).padStart(5, "0")).join(" ");
}
```

```text
30231 46949 02423 56815 70856 88173
```

Signal shows such numbers as well. It's important that you compare them over **another** channel. If the server showed you the number, it could show you a wrong one.
:::

**2.** Why doesn't the server's room name reveal anything, although it comes directly from the secret?

:::answer
HKDF is a one-way street, built on SHA-256. From the name back to the secret, there's only trying out, and with 256 random bits nobody gets anywhere. With a **password** instead of a random secret, it'd be different: people choose "summer2026", and a computer tries billions of these. Then you'd need a function that's slow on purpose, such as Argon2 or PBKDF2.
:::

**3.** Eve leaves the group. How do you take the link away from her?

:::answer
You can't. She has the secret, and may have saved everything that she's read so far. For the future, make a new document with a new link, copy the text, and give it to the others. Large systems such as Signal's groups change the keys automatically when somebody leaves, and that's a large part of what makes them complicated.
:::

## The files

`lab/no-check.ts` won't be needed again.

:::solution src/core/check.ts
```ts
/** Turns unknown JSON into something that the rest of the program can rely on. */
import type { Content } from "./vault.ts";
import type { Change, Id } from "./text.ts";

type Fields = Readonly<Record<string, unknown>>;

function fail(what: string): never {
  throw new Error(`this content isn't valid: ${what}`);
}

function fields(value: unknown, what: string): Fields {
  if (typeof value !== "object" || value === null || Array.isArray(value)) fail(what);
  return value as Fields;
}
function text(value: unknown, what: string): string {
  return typeof value === "string" ? value : fail(what);
}
function count(value: unknown, what: string): number {
  return Number.isSafeInteger(value) && (value as number) >= 0 ? (value as number) : fail(what);
}
function id(value: unknown): Id {
  const { by, n } = fields(value, "an id");
  return { by: text(by, "an author"), n: count(n, "a number") };
}

/** All changes have to be by the author of the envelope, so nobody can write in the name of somebody else. */
export function checkContent(value: unknown, by: string): Content {
  const { changes, known, name } = fields(value, "the content");
  if (!Array.isArray(changes)) fail("the changes");
  return {
    name: text(name, "the name").slice(0, 40),
    known: Object.fromEntries(
      Object.entries(fields(known, "what's known")).map(([key, n]) => [key, count(n, "a number")]),
    ),
    changes: changes.map((change) => checkChange(change, by)),
  };
}

function checkChange(value: unknown, by: string): Change {
  const change = fields(value, "a change");
  const own = id(change.id);
  if (own.by !== by) fail("a change in the name of somebody else");
  if (change.type === "delete") {
    const length = count(change.length, "a length");
    if (length === 0) fail("a length");
    return { type: "delete", id: own, target: id(change.target), length };
  }
  if (change.type !== "insert") fail("a kind of change");
  const { side, parent } = change;
  if (side !== "left" && side !== "right") fail("a side");
  if (change.text === "") fail("an empty text");
  return {
    type: "insert",
    id: own,
    text: text(change.text, "a text"),
    parent: parent === null ? null : id(parent),
    side,
  };
}
```
:::

:::solution src/core/pad.ts
```ts
/** One open document: text, keys and envelopes together. It knows nothing about networks and disks. */
import { Replica } from "./replica.ts";
import { sizeOf, type Change } from "./text.ts";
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
    for (const envelope of envelopes) {
      try {
        const content = await this.#reader.open(envelope);
        if (content === null) continue;
        this.#replica.receive(content.changes);
        this.names.set(envelope.by, content.name);
        for (const change of content.changes) raise(this.#arrived, envelope.by, change.id.n + sizeOf(change));
        for (const [by, n] of Object.entries(content.known)) raise(this.#mentioned, by, n);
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
    return [...this.#mentioned].filter(isMissing).map(([by]) => by);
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

:::solution src/core/vault.ts
```ts
/** Locks changes so that the server can carry them, but can't read, change, swap or invent any. */
import type { Known } from "./replica.ts";
import type { Change } from "./text.ts";
import { checkContent } from "./check.ts";

/** What's inside of an envelope. */
export interface Content {
  readonly changes: readonly Change[];
  /** What the author has learned since their last envelope. So the others know what they should have, too. */
  readonly known: Known;
  /** How the author would like to be called. */
  readonly name: string;
}

/** What the server gets to see. */
export interface Envelope {
  /** The author's public key. It's new each time that somebody opens the document. */
  readonly by: string;
  /** 0, 1, 2... for each author, without a gap. */
  readonly seq: number;
  /** The hash of the author's envelope before this one. */
  readonly before: string;
  readonly body: string;
  readonly signature: string;
}

/** Everything that comes from the secret in the link. */
export interface Room {
  /** The server knows the document under this name. */
  readonly id: string;
  /** Shows the server that we know the secret, without telling it. */
  readonly token: string;
  readonly keyFor: (author: string) => Promise<CryptoKey>;
}

export const newSecret = (): string => toText(crypto.getRandomValues(new Uint8Array(32)));

export async function openRoom(secret: string): Promise<Room> {
  const bytes = toBytes(secret);
  if (bytes.length !== 32) throw new Error("this link isn't complete");
  const root = await crypto.subtle.importKey("raw", bytes, "HKDF", false, ["deriveBits", "deriveKey"]);
  /** Different keys for different purposes. None of them tells anything about the others, or the secret. */
  const from = (purpose: string) =>
    ({
      name: "HKDF",
      hash: "SHA-256",
      salt: new Uint8Array(),
      info: utf8(`hearthpad 1 ${purpose}`),
    }) as const;
  const text = async (purpose: string): Promise<string> =>
    toText(new Uint8Array(await crypto.subtle.deriveBits(from(purpose), root, 128)));
  const keys = new Map<string, Promise<CryptoKey>>();
  return {
    id: await text("room"),
    token: await text("token"),
    keyFor: (author) => {
      let key = keys.get(author);
      if (!key) {
        const algorithm = { name: "AES-GCM", length: 256 };
        key = crypto.subtle.deriveKey(from(`key ${author}`), root, algorithm, false, ["encrypt", "decrypt"]);
        keys.set(author, key);
      }
      return key;
    },
  };
}

/** Sizes tell a lot. With this, one letter looks the same as a whole sentence. */
const BLOCK = 1024;

/** The writing side: one author, from opening the document to closing it. */
export class Author {
  readonly by: string;
  readonly #room: Room;
  readonly #privateKey: CryptoKey;
  #seq = 0;
  #before = "";
  /** One envelope after the other, since each one has the hash of the one before. */
  #last: Promise<unknown> = Promise.resolve();

  private constructor(room: Room, by: string, privateKey: CryptoKey) {
    this.#room = room;
    this.by = by;
    this.#privateKey = privateKey;
  }

  static async create(room: Room): Promise<Author> {
    const pair = await crypto.subtle.generateKey("Ed25519", false, ["sign", "verify"]);
    const by = toText(new Uint8Array(await crypto.subtle.exportKey("raw", pair.publicKey)));
    return new Author(room, by, pair.privateKey);
  }

  seal(content: Content): Promise<Envelope> {
    const envelope = this.#last.then(() => this.#seal(content));
    this.#last = envelope.catch(() => undefined);
    return envelope;
  }

  async #seal(content: Content): Promise<Envelope> {
    const { by } = this;
    const [seq, before] = [this.#seq, this.#before];
    const json = utf8(JSON.stringify(content));
    const padded = new Uint8Array(Math.ceil((json.length + 1) / BLOCK) * BLOCK).fill(32); // spaces
    padded.set(json);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const additionalData = utf8(label(this.#room, { by, seq, before }));
    const settings = { name: "AES-GCM", iv, additionalData };
    const locked = await crypto.subtle.encrypt(settings, await this.#room.keyFor(by), padded);
    const body = toText(new Uint8Array([...iv, ...new Uint8Array(locked)]));
    const signed = utf8(`${label(this.#room, { by, seq, before })} ${body}`);
    const signature = toText(new Uint8Array(await crypto.subtle.sign("Ed25519", this.#privateKey, signed)));
    const envelope = { by, seq, before, body, signature };
    this.#seq++;
    this.#before = await hashOf(envelope);
    return envelope;
  }
}

/** Something in an envelope isn't as its author made it. */
export class TamperError extends Error {
  override name = "TamperError";
}

/** The reading side: checks everything, and remembers how far each author has got. */
export class Reader {
  readonly #room: Room;
  readonly #hashes = new Map<string, string[]>();

  constructor(room: Room) {
    this.#room = room;
  }

  /** The number of the next envelope that we need from an author. */
  next(by: string): number {
    return this.#hashes.get(by)?.length ?? 0;
  }

  /** null if we've had this envelope already. */
  async open(envelope: Envelope): Promise<Content | null> {
    const { by, seq, before, body, signature } = envelope;
    const hashes = this.#hashes.get(by) ?? [];
    const hash = await hashOf(envelope);
    if (seq < hashes.length) {
      if (hashes[seq] === hash) return null;
      throw new TamperError(`there are two different envelopes ${seq} of one author`);
    }
    if (seq > hashes.length) throw new TamperError(`envelope ${hashes.length} is missing before ${seq}`);
    if (before !== (hashes.at(-1) ?? "")) throw new TamperError(`envelope ${seq} belongs to another row`);

    if (!(await isSigned(by, signature, `${label(this.#room, envelope)} ${body}`))) {
      throw new TamperError(`envelope ${seq} isn't signed by its author`);
    }
    let opened: ArrayBuffer;
    try {
      const bytes = toBytes(body);
      const additionalData = utf8(label(this.#room, envelope));
      const settings = { name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData };
      opened = await crypto.subtle.decrypt(settings, await this.#room.keyFor(by), bytes.subarray(12));
    } catch {
      throw new TamperError(`envelope ${seq} can't be opened with this link`);
    }
    // Whoever has the link can write, and may write nonsense. So the content is checked like any other input.
    const content = checkContent(JSON.parse(new TextDecoder().decode(opened)), by);
    hashes.push(hash);
    this.#hashes.set(by, hashes);
    return content;
  }
}

/** Everything that the server could swap is part of what's locked and signed. */
const label = (room: Room, { by, seq, before }: Pick<Envelope, "by" | "seq" | "before">): string =>
  `${room.id} ${by} ${seq} ${before}`;

/** A broken key or a broken signature is the same as a wrong one. */
async function isSigned(by: string, signature: string, text: string): Promise<boolean> {
  try {
    const publicKey = await crypto.subtle.importKey("raw", toBytes(by), "Ed25519", true, ["verify"]);
    return await crypto.subtle.verify("Ed25519", publicKey, toBytes(signature), utf8(text));
  } catch {
    return false;
  }
}

async function hashOf({ by, seq, before, body, signature }: Envelope): Promise<string> {
  const text = utf8([by, seq, before, body, signature].join(" "));
  return toText(new Uint8Array(await crypto.subtle.digest("SHA-256", text)));
}

const utf8 = (text: string): Uint8Array<ArrayBuffer> => new TextEncoder().encode(text);

/** Bytes as text that can stand in a link: base64 without + / and =. */
function toText(bytes: Uint8Array): string {
  let text = "";
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

function toBytes(text: string): Uint8Array<ArrayBuffer> {
  const binary = atob(text.replaceAll("-", "+").replaceAll("_", "/"));
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}
```
:::

:::solution src/main.ts
```ts
/** What two people see, and what the server in the middle sees. */
import { Pad } from "./core/pad.ts";
import { newSecret } from "./core/vault.ts";

const secret = newSecret();
console.log(`the link:  https://pad.example/#${secret}\n`);
const ada = await Pad.open(secret, "Ada");
const ben = await Pad.open(secret, "Ben");

ada.insert(0, "The key is under the mat.");
const envelope = await ada.seal();
if (envelope) {
  console.log(`the server gets this for the room ${ada.room.id}:`);
  for (const [name, value] of Object.entries(envelope)) {
    const text = String(value);
    console.log(
      `  ${name.padEnd(10)} ${text.length > 60 ? `${text.slice(0, 60)}... (${text.length})` : text || "-"}`,
    );
  }
  const problems = await ben.take([envelope]);
  console.log(`\nBen sees:  ${ben.toString()} (${problems.length} problems)`);
  const eve = await Pad.open(secret, "Eve");
  const changed = {
    ...envelope,
    body: envelope.body.replace(/^./, (letter) => (letter === "A" ? "B" : "A")),
  };
  console.log(`changed on its way: ${(await eve.take([changed])).join()}`);
}
```
:::

:::solution lab/no-check.ts
```ts
/** Encrypted, but nobody checks whether it has been changed: AES-CTR. */
const key = await crypto.subtle.generateKey({ name: "AES-CTR", length: 256 }, false, ["encrypt", "decrypt"]);
const counter = crypto.getRandomValues(new Uint8Array(16));
const settings = { name: "AES-CTR", counter, length: 64 };

const text = "Please pay 100 euros to Ada";
const sealed = new Uint8Array(await crypto.subtle.encrypt(settings, key, new TextEncoder().encode(text)));
console.log("the server sees: ", Buffer.from(sealed).toString("hex").slice(0, 40), "...");

// The server has no key. But it guesses that there's a 1 at place 11, and it would prefer a 9.
sealed[11] = (sealed[11] ?? 0) ^ "1".charCodeAt(0) ^ "9".charCodeAt(0);

const opened = await crypto.subtle.decrypt(settings, key, sealed);
console.log("the reader sees: ", new TextDecoder().decode(opened));
```
:::

:::solution test/vault.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { Pad } from "../src/core/pad.ts";
import { Author, newSecret, openRoom, Reader, type Content, type Envelope } from "../src/core/vault.ts";

const nothing: Content = { changes: [], known: {}, name: "Ada" };
const sealed = async (pad: Pad): Promise<Envelope> => {
  const envelope = await pad.seal();
  assert.ok(envelope);
  return envelope;
};

test("two people with the same link see the same text", async () => {
  const secret = newSecret();
  const [ada, ben] = [await Pad.open(secret, "Ada"), await Pad.open(secret, "Ben")];
  ada.insert(0, "meet at noon");
  assert.deepEqual(await ben.take([await sealed(ada)]), []);
  ben.delete(8, 4);
  ben.insert(8, "one");
  ada.insert(0, "Let's ");
  const [fromAda, fromBen] = [await sealed(ada), await sealed(ben)];
  await ada.take([fromBen]);
  await ben.take([fromAda, fromAda]);
  assert.equal(ada.toString(), "Let's meet at one");
  assert.equal(ben.toString(), "Let's meet at one");
  assert.equal(ben.names.get(ada.author.by), "Ada");
});

test("the server sees neither the text nor its exact length", async () => {
  const pad = await Pad.open(newSecret(), "Ada");
  pad.insert(0, "secret plan");
  const short = await sealed(pad);
  pad.insert(0, "x");
  const shorter = await sealed(pad);
  assert.doesNotMatch(JSON.stringify(short), /secret|plan|Ada/);
  assert.equal(short.body.length, shorter.body.length);
});

test("everything that a dishonest server could try is noticed", async () => {
  const secret = newSecret();
  const room = await openRoom(secret);
  const ada = await Author.create(room);
  const ben = await Author.create(room);
  const [one, two, three] = [await ada.seal(nothing), await ada.seal(nothing), await ada.seal(nothing)];
  const fromBen = await ben.seal(nothing);
  const flip = (text: string): string => `${text.startsWith("A") ? "B" : "A"}${text.slice(1)}`;
  const elsewhere = await (await Author.create(await openRoom(newSecret()))).seal(nothing);

  const attacks: Record<string, [Envelope[], RegExp]> = {
    "changes a letter": [[{ ...one, body: flip(one.body) }], /isn't signed/],
    "changes the signature": [[{ ...one, signature: flip(one.signature) }], /isn't signed/],
    "sends rubbish": [[{ ...one, by: "?", signature: "?" }], /isn't signed/],
    "gives it another author": [[{ ...one, by: ben.by }], /isn't signed/],
    "leaves one out": [[one, three], /envelope 1 is missing before 2/],
    "leaves one out and gives a new number": [[one, { ...three, seq: 1 }], /belongs to another row/],
    "turns the order around": [[two, one], /envelope 0 is missing before 1/],
    "takes one from another document": [[elsewhere], /isn't signed/],
    "puts another one in its place": [[fromBen, { ...one, by: ben.by, seq: 0 }], /two different envelopes 0/],
  };
  for (const [name, [envelopes, problem]] of Object.entries(attacks)) {
    const reader = new Reader(room);
    const check = async (): Promise<void> => {
      for (const envelope of envelopes) await reader.open(envelope);
    };
    await assert.rejects(check, problem, name);
  }
  const reader = new Reader(room);
  for (const envelope of [one, one, two, fromBen, three]) await reader.open(envelope); // and this is fine
});

test("a server that keeps something back is found out as soon as others have seen it", async () => {
  const secret = newSecret();
  const [ada, ben, cleo] = [
    await Pad.open(secret, "Ada"),
    await Pad.open(secret, "Ben"),
    await Pad.open(secret, "Cleo"),
  ];
  ada.insert(0, "no");
  const hidden = await sealed(ada);
  await ben.take([hidden]);
  ben.insert(0, "yes");
  assert.deepEqual(await cleo.take([await sealed(ben)]), []);
  assert.deepEqual(cleo.behind, [ada.author.by]);
  await cleo.take([hidden]);
  assert.deepEqual(cleo.behind, []);
});

test("another member can't write in my name, or break my program", async () => {
  const secret = newSecret();
  const room = await openRoom(secret);
  const [ada, eve] = [await Pad.open(secret, "Ada"), await Author.create(room)];
  const insert = { type: "insert", text: "x", parent: null, side: "right" } as const;
  const contents: [unknown, RegExp][] = [
    [
      { ...nothing, changes: [{ ...insert, id: { by: ada.author.by, n: 0 } }] },
      /in the name of somebody else/,
    ],
    [{ ...nothing, changes: [{ ...insert, id: { by: eve.by, n: -1 } }] }, /a number/],
    [{ ...nothing, changes: [{ ...insert, id: { by: eve.by, n: 0 }, side: "up" }] }, /a side/],
    [{ ...nothing, changes: [{ type: "delete", id: { by: eve.by, n: 0 }, length: 1e300 }] }, /a length/],
    [{ ...nothing, known: null }, /what's known/],
    [null, /the content/],
  ];
  for (const [content, problem] of contents) {
    const mallory = await Author.create(room);
    const text = JSON.stringify(content).replaceAll(eve.by, mallory.by);
    const [found] = await ada.take([await mallory.seal(JSON.parse(text) as Content)]);
    assert.match(found ?? "", problem);
  }
  assert.equal(ada.toString(), "");
});

test("without the whole secret, nothing opens", async () => {
  const secret = newSecret();
  await assert.rejects(openRoom(secret.slice(1)), /isn't complete/);
  const ada = await Pad.open(secret, "Ada");
  ada.insert(0, "a");
  const stranger = await Pad.open(newSecret(), "Eve");
  assert.match((await stranger.take([await sealed(ada)])).join(), /isn't signed/);
  assert.notEqual(stranger.room.id, ada.room.id);
});
```
:::

## Self-check

> [!CHECK]
> - What can somebody do to a text that's encrypted with AES-CTR, without the key?
> - Why isn't the shared key enough to know who wrote something?
> - How do we notice that the third of five envelopes is missing? And the fifth?
> - Why do we check the content of an envelope with a valid signature?

## Checkpoint

The changes are locked, signed and in a row. In [F4.4](/tracks/javascript-full-scale/f4-4-the-blind-courier), they go on their way: over a server that doesn't understand anything, and a connection that breaks all the time.

---
title: "F4.6: Fast, large, honest"
group: "Level 4: Expert (hearthpad)"
summary: Load a real paper with 259,778 edits, make the text hundreds of times faster with the old version as the judge, and write down what you promise and what you don't.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

```text
$ node lab/trace.ts automerge-paper.json.gz
259,778 edits, 182,315 letters remembered, 104,852 visible
typing 1,036 ms, the whole text 7 ms, for somebody else 191 ms
memory 239 MB, the same for both: true
the paper is right: true
```

Somebody recorded every key while writing a scientific paper. That's 259,778 edits, and hearthpad types all of them again in one second. At the start of this lesson, it'd have taken the better part of an hour.

## What you'll learn

- To measure with **real** data, and to see from a few numbers where it's going
- To replace the heart of a program without fear: the old version is the judge
- To do slow things at the same time, and still in order
- To write down what your program does **not** promise

## Break it: a real paper

The recording is from the authors of Automerge, and it's what most libraries of this kind measure themselves with. It's in the repository [editing-traces](https://github.com/josephg/editing-traces) (0.9 MB):

```bash
curl -LO https://raw.githubusercontent.com/josephg/editing-traces/master/sequential_traces/automerge-paper.json.gz
```

```ts
/** Types a real paper again, key by key: node lab/trace.ts FILE.json.gz [HOW-MANY] */
import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { SharedText } from "../src/core/text.ts";

interface Trace {
  readonly endContent: string;
  /** Each patch: the place, how many letters go, and what comes. */
  readonly txns: readonly { readonly patches: readonly (readonly [number, number, string])[] }[];
}
const [file = "", most = "Infinity"] = process.argv.slice(2);
const trace = JSON.parse(gunzipSync(await readFile(file)).toString()) as Trace;
const patches = trace.txns.flatMap((step) => step.patches).slice(0, Number(most));

const text = new SharedText("me");
const other = new SharedText("other");
const start = performance.now();
const changes = patches.flatMap(([at, removed, added]) => [
  ...text.delete(at, removed),
  ...text.insert(at, added),
]);
const typed = performance.now();
const result = text.toString();
const read = performance.now();
other.receive(changes);
const received = performance.now();

const ms = (from: number, to: number): string => `${Math.round(to - from).toLocaleString("en")} ms`;
console.log(
  `${patches.length.toLocaleString("en")} edits, ${text.size.toLocaleString("en")} letters remembered, ${result.length.toLocaleString("en")} visible`,
);
console.log(
  `typing ${ms(start, typed)}, the whole text ${ms(typed, read)}, for somebody else ${ms(read, received)}`,
);
console.log(
  `memory ${Math.round(process.memoryUsage().heapUsed / 1e6)} MB, the same for both: ${other.toString() === result}`,
);
if (patches.length === trace.txns.length) console.log(`the paper is right: ${result === trace.endContent}`);
```

With the text from F4.1, I didn't even try all of it, but took the first edits only:

```text
edits      typing
1,000       74 ms
2,000      213 ms
4,000      658 ms
8,000    2,714 ms
```

Twice as many edits take three to four times as long. That's all you need to know. For each key, we walk through **all** letters to find the place, and the more letters there are, the longer each walk is. For the whole paper, it'd be about 45 minutes.

You don't notice this with a shopping list. You notice it after three weeks, in the document that's most important to you.

## Step 1: pieces

What takes so long? "Which letter is at place 80,000?" and "where do I put the new one?" Both can be answered faster if we don't have to look at each letter.

So we keep the letters in their order, in **pieces** of up to 1,024. Each piece knows how many visible letters it has:

```text
place 1,500?

piece 1    700 visible   skip it
piece 2    650 visible   skip it
piece 3    800 visible   in here,
                         the 150th
```

For the paper, that's a few hundred pieces, and one piece to go through. It's not the best possible solution. A tree of pieces would be faster for a million letters. But this one fits on a page, and it's fast enough by far.

```ts
slice(place: number, length: number): Letter[] {
  const found: Letter[] = [];
  for (const { letters, visible } of this.#pieces) {
    if (found.length >= length) break;
    if (place >= visible) {
      place -= visible; // the whole piece is in front of what we look for
      continue;
    }
    for (const letter of letters) {
      if (letter.isDeleted) continue;
      if (place > 0) place--;
      else if (found.push(letter) >= length) break;
    }
  }
  return found;
}
```

If a piece gets too long, it's cut into two. And each letter knows its piece, so the way back is short, too: "where's this letter now?"

And the tree? It's still there, because it decides **where** something belongs. But nobody walks through it any more. The question for a new letter is only: which letter is directly in front of it, or behind it?

```ts
const next = add((parent[side] ??= []), letter);
// Where's that in the text? In front of the next one's family, or at the end of the parent's side.
if (next) this.#order.putBefore(outermost(next, "left"), letter);
else if (side === "left") this.#order.putBefore(parent, letter);
else this.#order.putAfter(lastBefore(parent), letter);
```

If the new letter has a neighbour that competes with it for the same place, it goes in front of the neighbour's whole family. That's rare. Nearly always, somebody simply writes on, and the answer is "directly behind the parent".

There's one more thing that's gone: names such as `"ada 17"` as keys in a `Map`. For each author, there's a list now, and the 17 is the place in it. Building a text for each question is slower than the question.

## Step 2: the judge

That's a completely new text class, and it's the heart of everything. How do you know that it does the same?

You have a version that's slow, but short, and tested with 20,000 stories. **Don't throw it away.** It moves to `test/slow-text.ts`, and from now on it's the judge. Everything that's done to one is done to the other as well, and both have to give the same answer, down to the last name in the last change:

```ts
/** One person with two texts: everything is done to both, and both have to answer the same. */
function both(name: string) {
  const [fast, slow] = [new SharedText(name), new SlowText(name)];
  return {
    fast,
    slow,
    do(work: (text: SharedText | SlowText) => unknown): unknown {
      const result = work(fast);
      assert.deepEqual(result, work(slow));
      return result;
    },
  };
}
```

There are two kinds of stories: 1,500 short ones, where a lot happens at the same place, and 12 long ones, so that the pieces are cut.

When I ran it for the first time, the two disagreed immediately. The judge was asked for the place of a letter that this person **hadn't received yet**. The slow one said "at the end", and the fast one said "0". Which one is right? Neither, since the question makes no sense. The editor only ever asks about letters that it has seen. So I changed the test, and not the program.

> [!TIP]
> If a comparison finds a difference, there are three possibilities: the new one is wrong, the old one is wrong, or nobody has ever decided what should happen. The third one is more frequent than you'd think.

After that, there was no difference any more. The stories from F4.2 run with the fast text as well, and the simulator doesn't know that anything has changed:

```text
$ node lab/stories.ts 1 20000
20000 stories, 0 broke a promise, 2.8 s
```

In F3.6, we said "measure first". Here's the second half of it: **first have something that's right, then make it fast.** The slow version wasn't a waste of time. Without it, there'd be no judge.

## Step 3: opening it

The next question is how long it takes to open the document. Every envelope has to be checked and unlocked. If somebody saves after every 20 edits, the paper consists of 12,990 envelopes:

```text
$ node lab/open.ts automerge-paper.json.gz
12,990 envelopes, 74.4 MB
opened in 4.4 s, 0 problems
```

74 MB for a paper of 105,000 letters? For each letter, there was a change of its own, with the names of the author and of the letter in front of it. But whoever types "hello" writes five letters that hang on each other, and there's a short form for this: **one** change with the text "hello". The format has been able to do this from the beginning, we just haven't used it for typing:

```ts
export function joined(changes: readonly Change[]): Change[] {
  const result: Change[] = [];
  for (const change of changes) {
    const last = result.at(-1);
    const isNext =
      last?.type === "insert" &&
      change.type === "insert" &&
      change.side === "right" &&
      change.parent?.by === last.id.by &&
      change.parent.n === last.id.n + last.text.length - 1 &&
      change.id.n === last.id.n + last.text.length;
    if (isNext) result[result.length - 1] = { ...last, text: last.text + change.text };
    else result.push(change);
  }
  return result;
}
```

That's half the size, 37.2 MB. And without it, the paper wouldn't have fit onto our server, which ends at 50 million characters for a room.

The time didn't get much better, 3.8 seconds. It isn't the size, then, but the number: for each envelope a hash, a signature and a decryption, one after the other.

But they don't depend on each other. Whether a signature is right has nothing to do with the envelope before it. **Only the chain needs an order.** So `open` becomes two parts: `unlock` does the slow work, for 200 envelopes at a time, and `open` goes through the results in order.

```ts
/** The slow part. It doesn't depend on other envelopes, so many can be done at the same time. */
async unlock(envelope: Envelope): Promise<Unlocked> {
  const [hash, isFromAuthor, opened] = await Promise.all([
    hashOf(envelope),
    isSigned(this.#room.id, envelope),
    this.#decrypt(envelope).catch(() => null),
  ]);
  return { hash, isFromAuthor, opened };
}
```

```text
12,990 envelopes, 37.2 MB
opened in 1.3 s, 0 problems
```

`crypto.subtle` works on other threads by itself, and my computer has four cores. JavaScript only has one thread, but it can keep others busy.

Did anything get lost on the way? The test with the nine tricks of the dishonest server still passes, without a change. That's what you've written it for.

## Step 4: say what you don't promise

The program is finished. The last file is the most honest one:

````markdown
# hearthpad

An editor for many people at once. It works without a connection, and the server can't read a word.

```bash
npm install
npm start                       # http://127.0.0.1:8787
```

Everybody who has the link can read and write. The part after `#` is the key, and browsers never send it.

For the internet, put a server with HTTPS in front of it, such as Caddy. Without HTTPS, browsers switch off the functions for encryption.

## What it promises

1. Whoever has received the same changes sees the same text, in whatever order they came.
2. A letter that was typed is never lost once the page says "saved", and a deleted one never comes back.
3. Without a connection, everything still works, and it's sent later.
4. The server can't read the text or the names, and it can't change, swap, repeat or invent anything without being noticed.

`npm test` checks these with random stories, a dishonest server and connections that break.

## What it doesn't promise

- **The server delivers the page itself.** If it's taken over, it can deliver one that gives the key away. If that matters, deliver the page from somewhere else than the data.
- The server sees who's connected from where, when somebody writes, and roughly how much.
- It can hold back things or delete everything. The page says so if somebody else mentions what's missing, but it can't get it back.
- If the server goes back to an old backup, what was sent since then can be missing there, and nobody sends it again.
- A name is only a claim. Whoever has the link can call themselves anything.
- A link can't be taken back. If it got into wrong hands, copy the text into a new document.
- Nothing is ever forgotten: deleted letters stay in the history, and whoever has the link can dig them out.
- "Undo" of the browser doesn't work any more after somebody else has written.
````

Such a list is uncomfortable. But it's exactly what tells a serious program from an advertisement. Whoever reads it can decide whether it's good enough **for them**. For the plan of a birthday party: certainly. For a journalist and her source: no, and now they both know.

> [!NOTE]
> How do you find this list? Go through all parts, one by one, and ask: what if this one lies, breaks or comes back from yesterday? What you've closed goes to the top, with a test. Everything else goes to the bottom.

## What we have, and what we don't

hearthpad has 1,876 lines, 35 tests and a test with two real browsers. No dependencies when it runs. It's tested on Linux, with Node 24 and 26 and with Chrome. Firefox and Safari should work, as everything that it uses is standard, but I haven't tried them. And nobody from outside has checked the encryption.

## Practice

**1.** 23 of the 37 MB would be enough. In each change, there's the author's name, a key with 43 letters, two or three times. But it's on the envelope already. Write `shorten(changes, from, to)`, which replaces it with `""`, and back again when opening.

:::hint
A change has two names in it: its own, and that of the letter that it hangs on or that it deletes. `parent` may also be `null`.
:::

:::solution
```ts
/** The author's own key is already on the envelope. So inside, "" is enough. */
export function shorten(changes: readonly Change[], from: string, to: string): Change[] {
  const swap = <T extends { by: string } | null>(id: T): T => (id?.by === from ? { ...id, by: to } : id);
  return changes.map((change) =>
    change.type === "insert"
      ? { ...change, id: swap(change.id), parent: swap(change.parent) }
      : { ...change, id: swap(change.id), target: swap(change.target) },
  );
}
```

By my calculation with the paper, about 34 MB become 23 MB. When sealing, it's `shorten(changes, by, "")`, and when opening `shorten(changes, "", by)`, **before** the content is checked. If you built this into a program that's in use, old envelopes would still have the long names. That's fine here, since both can be told apart. But think about it first, and not when somebody can't open their document any more.
:::

**2.** The list of envelopes only ever grows. How could a new member open the document without going through the whole past?

:::answer
With a **snapshot**: some member puts the whole state into one envelope, with all letters and tombstones, and new ones start from there. But then they have to believe this member that the state is right, while up to now every single letter was signed by the person who wrote it. If one member lies, they could put words into the mouths of others. You can lessen that: several members sign the same snapshot, or the old envelopes stay available for checking. A better speed costs trust, and you have to decide which one you need.
:::

**3.** Could a member with bad intentions still make our fast text slow?

:::answer
Yes. The good case is that hardly anybody competes for the same place. Somebody could hang 100,000 single letters on the same one, and then `add` goes through all brothers and sisters each time. Whoever has the link can also simply fill the document up to its limit. A sorted list with a binary search would help against the first one. Against the second one, there's only a new document without this person. For a program that's open to the whole world, that wouldn't be enough.
:::

## The files

`lab/evil.ts` was an experiment and isn't needed any more. `lab/stories.ts` is the command from F4.2, and `lab/trace.ts` is above.

:::solution src/core/pad.ts
```ts
/** One open document: text, keys and envelopes together. It knows nothing about networks and disks. */
import { Replica } from "./replica.ts";
import { joined, sizeOf, type Change, type Id } from "./text.ts";
import { Author, openRoom, Reader, type Envelope, type Room } from "./vault.ts";

/** So many envelopes are unlocked at the same time. */
const AT_ONCE = 200;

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
    const changes = joined(this.#unsealed);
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
    for (let i = 0; i < envelopes.length; i += AT_ONCE) {
      problems.push(...(await this.#takeSome(envelopes.slice(i, i + AT_ONCE))));
    }
    return problems;
  }

  async #takeSome(envelopes: readonly Envelope[]): Promise<string[]> {
    const problems: string[] = [];
    const unlocked = new Map(envelopes.map((envelope) => [envelope, this.#reader.unlock(envelope)]));
    const list = [...envelopes];
    for (const envelope of list) {
      const { by, seq } = envelope;
      if (seq > this.#reader.next(by)) {
        this.#early.set(`${by} ${seq}`, envelope);
        continue;
      }
      try {
        const content = await this.#reader.open(envelope, unlocked.get(envelope));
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

/**
 * Typing a word makes one change for each letter. If each hangs on the one before, one change can say it all.
 * Only for changes of one author that haven't been sent yet.
 */
export function joined(changes: readonly Change[]): Change[] {
  const result: Change[] = [];
  for (const change of changes) {
    const last = result.at(-1);
    const isNext =
      last?.type === "insert" &&
      change.type === "insert" &&
      change.side === "right" &&
      change.parent?.by === last.id.by &&
      change.parent.n === last.id.n + last.text.length - 1 &&
      change.id.n === last.id.n + last.text.length;
    if (isNext) result[result.length - 1] = { ...last, text: last.text + change.text };
    else result.push(change);
  }
  return result;
}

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
  /** Most letters have nothing on their left, and a list for each of them would be a waste. */
  left?: Letter[];
  right?: Letter[];
  piece: Piece;
}

export class SharedText {
  readonly me: string;
  readonly #order = new Order();
  readonly #start: Letter = {
    id: { by: "", n: -1 },
    letter: "",
    isDeleted: true,
    piece: this.#order.first,
  };
  /** For each author, their letters by number. Numbers that were used for deleting stay empty. */
  readonly #letters = new Map<string, (Letter | undefined)[]>();
  #size = 0;
  /** For each author, how many numbers we know. */
  readonly #known = new Map<string, number>();
  /** Changes that came before the ones that they need. */
  #waiting: Change[] = [];

  constructor(me: string) {
    this.me = me;
    this.#order.first.letters.push(this.#start);
  }

  toString(): string {
    return this.#order.toString();
  }

  /** Places count like in every JavaScript string. Changes the text here, and returns what the others need to know. */
  insert(at: number, text: string): Change[] {
    if (text === "") return [];
    const before = at === 0 ? this.#start : this.#order.at(at - 1);
    if (!before || isHalf(before.letter)) throw new RangeError(`nothing can be inserted at ${at}`);
    // Behind a letter that already has something on its right side, we're on the left side of that.
    const after = before.right ? this.#order.after(before) : undefined;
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
    const letters = this.#order.slice(at, length);
    if (
      letters.length < length ||
      (at > 0 && isHalf(this.#order.at(at - 1)?.letter)) ||
      isHalf(letters.at(-1)?.letter)
    ) {
      throw new RangeError(`can't delete ${length} letters at ${at}`);
    }
    const changes: Change[] = [];
    for (let i = 0; i < letters.length;) {
      const first = letters[i] as Letter;
      // Letters that were typed one after the other can go in one change.
      let count = 1;
      while (letters[i + count]?.id.by === first.id.by && letters[i + count]?.id.n === first.id.n + count)
        count++;
      changes.push(...this.#mine({ type: "delete", id: this.#next(), target: first.id, length: count }));
      i += count;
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
    return this.#order.slice(0, Infinity).map(({ id: { by, n } }) => `${by} ${n}`);
  }

  /** The letter in front of this place. The place may move, but the letter stays the same one. */
  letterBefore(at: number): Id | null {
    return at === 0 ? null : (this.#order.at(at - 1)?.id ?? null);
  }

  /** The place behind this letter. If it's been deleted, that's where it was. */
  placeBehind(id: Id | null): number {
    const letter = id && this.#find(id);
    return letter ? this.#order.countUpTo(letter) : 0;
  }

  /** How many changes can't be used yet. */
  get waiting(): number {
    return this.#waiting.length;
  }

  /** How many letters we remember, with the invisible ones. */
  get size(): number {
    return this.#size;
  }

  #find({ by, n }: Id): Letter | undefined {
    return this.#letters.get(by)?.[n];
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
    if (change.type === "insert") return change.parent === null || this.#find(change.parent) !== undefined;
    const { by, n } = change.target;
    return this.#count(by) >= n + change.length;
  }

  #apply(change: Change): void {
    const { by, n } = change.id;
    if (change.type === "delete") {
      this.#known.set(by, n + 1);
      for (let i = 0; i < change.length; i++) {
        const letter = this.#find({ by: change.target.by, n: change.target.n + i });
        if (letter) this.#order.hide(letter);
      }
      return;
    }
    let mine = this.#letters.get(by);
    if (!mine) this.#letters.set(by, (mine = []));
    let { side } = change;
    let parent = (change.parent && this.#find(change.parent)) ?? this.#start;
    for (let i = 0; i < change.text.length; i++) {
      const id = { by, n: n + i };
      const letter: Letter = {
        id,
        letter: change.text.charAt(i),
        isDeleted: false,
        piece: parent.piece,
      };
      const next = add((parent[side] ??= []), letter);
      // Where's that in the text? In front of the next one's family, or at the end of the parent's side.
      if (next) this.#order.putBefore(outermost(next, "left"), letter);
      else if (side === "left") this.#order.putBefore(parent, letter);
      else this.#order.putAfter(lastBefore(parent), letter);
      mine[id.n] = letter;
      this.#size++;
      parent = letter; // each further letter hangs on the right side of the one before
      side = "right";
    }
    this.#known.set(by, n + change.text.length);
  }
}

/** Some letters, such as 🔥, are two places in a string. Nobody may get between them. */
const isHalf = (letter = ""): boolean => /^[\ud800-\udbff]$/.test(letter);

/**
 * Two letters at the same place: everybody has to put them in the same order, no matter who came first.
 * Returns the one that comes after the new one.
 */
function add(letters: Letter[], letter: Letter): Letter | undefined {
  const at = letters.findIndex(({ id }) => compare(letter.id, id) < 0);
  const next = letters[at];
  letters.splice(next ? at : letters.length, 0, letter);
  return next;
}

/** The first or the last letter of everything that hangs on this one, with itself. */
function outermost(letter: Letter, side: "left" | "right"): Letter {
  for (;;) {
    const further = side === "left" ? letter[side]?.[0] : letter[side]?.at(-1);
    if (!further) return letter;
    letter = further;
  }
}

/** The new letter is the last one on the right side of its parent. So what's in front of it? */
function lastBefore(parent: Letter): Letter {
  const sibling = parent.right?.at(-2);
  return sibling ? outermost(sibling, "right") : parent;
}

export function compare(a: Id, b: Id): number {
  if (a.by !== b.by) return a.by < b.by ? -1 : 1;
  return a.n - b.n;
}

/** A part of the text. It keeps what would take long to find out again. */
interface Piece {
  letters: Letter[];
  visible: number;
  /** null if something has changed since the last time. */
  text: string | null;
}

/** With more letters than this, a piece becomes two. */
const LARGEST = 1024;

/** All letters in the order of the text, in pieces, so that no step has to look at all of them. */
class Order {
  readonly first: Piece = { letters: [], visible: 0, text: null };
  readonly #pieces: Piece[] = [this.first];

  toString(): string {
    let text = "";
    for (const piece of this.#pieces) {
      piece.text ??= piece.letters.map(({ isDeleted, letter }) => (isDeleted ? "" : letter)).join("");
      text += piece.text;
    }
    return text;
  }

  /** The visible letter at this place. */
  at(place: number): Letter | undefined {
    return this.slice(place, 1)[0];
  }

  slice(place: number, length: number): Letter[] {
    const found: Letter[] = [];
    for (const { letters, visible } of this.#pieces) {
      if (found.length >= length) break;
      if (place >= visible) {
        place -= visible; // the whole piece is in front of what we look for
        continue;
      }
      for (const letter of letters) {
        if (letter.isDeleted) continue;
        if (place > 0) place--;
        else if (found.push(letter) >= length) break;
      }
    }
    return found;
  }

  /** The letter behind this one, visible or not. */
  after(letter: Letter): Letter | undefined {
    const { piece } = letter;
    return (
      piece.letters[piece.letters.indexOf(letter) + 1] ??
      this.#pieces[this.#pieces.indexOf(piece) + 1]?.letters[0]
    );
  }

  /** How many visible letters there are up to this one, with itself. */
  countUpTo(letter: Letter): number {
    let count = 0;
    for (const piece of this.#pieces) {
      if (piece === letter.piece) break;
      count += piece.visible;
    }
    for (const other of letter.piece.letters) {
      if (!other.isDeleted) count++;
      if (other === letter) break;
    }
    return count;
  }

  putBefore(place: Letter, letter: Letter): void {
    this.#put(place.piece, place.piece.letters.indexOf(place), letter);
  }

  putAfter(place: Letter, letter: Letter): void {
    this.#put(place.piece, place.piece.letters.indexOf(place) + 1, letter);
  }

  hide(letter: Letter): void {
    if (letter.isDeleted) return;
    letter.isDeleted = true;
    letter.piece.visible--;
    letter.piece.text = null;
  }

  #put(piece: Piece, at: number, letter: Letter): void {
    piece.letters.splice(at, 0, letter);
    piece.visible++;
    piece.text = null;
    letter.piece = piece;
    if (piece.letters.length <= LARGEST) return;
    const letters = piece.letters.splice(LARGEST / 2);
    const visible = letters.filter(({ isDeleted }) => !isDeleted).length;
    const second: Piece = { letters, visible, text: null };
    for (const moved of letters) moved.piece = second;
    piece.visible -= visible;
    this.#pieces.splice(this.#pieces.indexOf(piece) + 1, 0, second);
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
    const additionalData = utf8(label(this.#room.id, { by, seq, before }));
    const settings = { name: "AES-GCM", iv, additionalData };
    const locked = await crypto.subtle.encrypt(settings, await this.#room.keyFor(by), padded);
    const body = toText(new Uint8Array([...iv, ...new Uint8Array(locked)]));
    const signed = utf8(`${label(this.#room.id, { by, seq, before })} ${body}`);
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

/** What the keys say about an envelope. Whether it fits to the others is another question. */
interface Unlocked {
  readonly hash: string;
  readonly isFromAuthor: boolean;
  /** null if it can't be opened. */
  readonly opened: ArrayBuffer | null;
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

  /** The slow part. It doesn't depend on other envelopes, so many can be done at the same time. */
  async unlock(envelope: Envelope): Promise<Unlocked> {
    const [hash, isFromAuthor, opened] = await Promise.all([
      hashOf(envelope),
      isSigned(this.#room.id, envelope),
      this.#decrypt(envelope).catch(() => null),
    ]);
    return { hash, isFromAuthor, opened };
  }

  async #decrypt(envelope: Envelope): Promise<ArrayBuffer> {
    const bytes = toBytes(envelope.body);
    const additionalData = utf8(label(this.#room.id, envelope));
    const settings = { name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData };
    return crypto.subtle.decrypt(settings, await this.#room.keyFor(envelope.by), bytes.subarray(12));
  }

  /** null if we've had this envelope already. */
  async open(envelope: Envelope, unlocked = this.unlock(envelope)): Promise<Content | null> {
    const { by, seq, before } = envelope;
    const { hash, isFromAuthor, opened } = await unlocked;
    const hashes = this.#hashes.get(by) ?? [];
    if (seq < hashes.length) {
      if (hashes[seq] === hash) return null;
      throw new TamperError(`there are two different envelopes ${seq} of one author`);
    }
    if (seq > hashes.length) throw new TamperError(`envelope ${hashes.length} is missing before ${seq}`);
    if (before !== (hashes.at(-1) ?? "")) throw new TamperError(`envelope ${seq} belongs to another row`);

    if (!isFromAuthor) throw new TamperError(`envelope ${seq} isn't signed by its author`);
    if (!opened) throw new TamperError(`envelope ${seq} can't be opened with this link`);
    // Whoever has the link can write, and may write nonsense. So the content is checked like any other input.
    const content = checkContent(JSON.parse(new TextDecoder().decode(opened)), by);
    hashes.push(hash);
    this.#hashes.set(by, hashes);
    return content;
  }
}

/** Everything that the server could swap is part of what's locked and signed. */
const label = (room: string, { by, seq, before }: Pick<Envelope, "by" | "seq" | "before">): string =>
  `${room} ${by} ${seq} ${before}`;

/**
 * Has this really been written by its author? That takes no secret, so the server can check it too.
 * A broken key or a broken signature is the same as a wrong one.
 */
export async function isSigned(room: string, envelope: Envelope): Promise<boolean> {
  const { by, body, signature } = envelope;
  const text = `${label(room, envelope)} ${body}`;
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

:::solution lab/open.ts
```ts
/** How long does it take to open a document with a long past? node lab/open.ts FILE.json.gz [EDITS-PER-ENVELOPE] */
import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { Pad } from "../src/core/pad.ts";
import { newSecret, type Envelope } from "../src/core/vault.ts";

const [file = "", each = "20"] = process.argv.slice(2);
type Patch = readonly [number, number, string];
const trace = JSON.parse(gunzipSync(await readFile(file)).toString()) as { txns: { patches: Patch[] }[] };
const patches = trace.txns.flatMap((step) => step.patches);
const secret = newSecret();
const writer = await Pad.open(secret, "Ada");
const envelopes: Envelope[] = [];
for (const [i, [at, removed, added]] of patches.entries()) {
  writer.delete(at, removed);
  writer.insert(at, added);
  if (i % Number(each) !== 0 && i < patches.length - 1) continue;
  const envelope = await writer.seal();
  if (envelope) envelopes.push(envelope);
}
const size = envelopes.reduce((sum, envelope) => sum + JSON.stringify(envelope).length, 0);
console.log(`${envelopes.length.toLocaleString("en")} envelopes, ${(size / 1e6).toFixed(1)} MB`);
const start = performance.now();
const reader = await Pad.open(secret, "Ben");
const problems = await reader.take(envelopes);
console.log(`opened in ${((performance.now() - start) / 1000).toFixed(1)} s, ${problems.length} problems`);
console.log(`the same text: ${reader.toString() === writer.toString()}`);
```
:::

:::solution lab/stories.ts
```ts
/** Plays random stories, and shows the shortest one that breaks a promise: node lab/stories.ts FROM TO [MISTAKE] */
import { randomFrom } from "../src/core/random.ts";
import { play, randomStory, SAFE, shrink, type World } from "../src/core/simulation.ts";

const [from = "1", to = "2000", mode] = process.argv.slice(2);
/** Two mistakes that look harmless. */
const mistakes: Record<string, Partial<World>> = {
  "same-name": { author: (who) => "abcdef".charAt(who), savesFirst: false },
  "send-first": { savesFirst: false },
};
const world: World = { ...SAFE, ...mistakes[mode ?? ""] };

const start = performance.now();
let broken = 0;
for (let seed = Number(from); seed <= Number(to); seed++) {
  const story = randomStory(randomFrom(seed), 60, world.people);
  const problem = play(story, world);
  if (problem === null) continue;
  if (broken++ > 0) continue;
  console.log(`seed ${seed}, ${story.length} steps: ${problem}`);
  const short = shrink(story, (shorter) => play(shorter, world) !== null);
  console.log(`the same with ${short.length} steps: ${play(short, world) ?? ""}`);
  for (const step of short) console.log(`  ${JSON.stringify(step)}`);
}
const seconds = ((performance.now() - start) / 1000).toFixed(1);
console.log(`${Number(to) - Number(from) + 1} stories, ${broken} broke a promise, ${seconds} s`);
process.exitCode = broken > 0 ? 1 : 0;
```
:::

:::solution lab/trace.ts
```ts
/** Types a real paper again, key by key: node lab/trace.ts FILE.json.gz [HOW-MANY] */
import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { SharedText } from "../src/core/text.ts";

interface Trace {
  readonly endContent: string;
  /** Each patch: the place, how many letters go, and what comes. */
  readonly txns: readonly { readonly patches: readonly (readonly [number, number, string])[] }[];
}
const [file = "", most = "Infinity"] = process.argv.slice(2);
const trace = JSON.parse(gunzipSync(await readFile(file)).toString()) as Trace;
const patches = trace.txns.flatMap((step) => step.patches).slice(0, Number(most));

const text = new SharedText("me");
const other = new SharedText("other");
const start = performance.now();
const changes = patches.flatMap(([at, removed, added]) => [
  ...text.delete(at, removed),
  ...text.insert(at, added),
]);
const typed = performance.now();
const result = text.toString();
const read = performance.now();
other.receive(changes);
const received = performance.now();

const ms = (from: number, to: number): string => `${Math.round(to - from).toLocaleString("en")} ms`;
console.log(
  `${patches.length.toLocaleString("en")} edits, ${text.size.toLocaleString("en")} letters remembered, ${result.length.toLocaleString("en")} visible`,
);
console.log(
  `typing ${ms(start, typed)}, the whole text ${ms(typed, read)}, for somebody else ${ms(read, received)}`,
);
console.log(
  `memory ${Math.round(process.memoryUsage().heapUsed / 1e6)} MB, the same for both: ${other.toString() === result}`,
);
if (patches.length === trace.txns.length) console.log(`the paper is right: ${result === trace.endContent}`);
```
:::

:::solution test/fast.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { randomFrom, shuffled } from "../src/core/random.ts";
import { SharedText, type Change, type Id } from "../src/core/text.ts";
import { SlowText } from "./slow-text.ts";

/** One person with two texts: everything is done to both, and both have to answer the same. */
function both(name: string) {
  const [fast, slow] = [new SharedText(name), new SlowText(name)];
  return {
    fast,
    slow,
    do(work: (text: SharedText | SlowText) => unknown): unknown {
      const result = work(fast);
      assert.deepEqual(result, work(slow));
      return result;
    },
  };
}

function story(seed: number, steps: number, longest: number): void {
  const random = randomFrom(seed);
  const people = ["ada", "ben", "cleo"].map(both);
  const all: Change[] = [];
  const cursors = new Map<unknown, Id | null>();
  for (let i = 0; i < steps; i++) {
    const person = people[random(3)] as ReturnType<typeof both>;
    const { length } = person.slow.toString();
    const at = random(length + 1);
    const what = random(5);
    if (what < 3) {
      const added = "x🔥yz".repeat(longest).slice(5 * random(longest));
      person.do((text) => {
        try {
          const changes = text.insert(at, added);
          if (text === person.fast) all.push(...changes);
          return changes;
        } catch (error) {
          return String(error);
        }
      });
    } else if (what === 3) person.do((text) => text.receive(shuffled(all, randomFrom(seed + i))));
    else {
      const count = random(Math.min(length - at, longest * 5) + 1);
      // Half letters are refused, by both or by none.
      person.do((text) => {
        try {
          const changes = text.delete(at, count);
          if (text === person.fast) all.push(...changes);
          return changes;
        } catch (error) {
          return String(error);
        }
      });
    }
    // A cursor that was set some time ago, and one for later
    const cursor = cursors.get(person) ?? null;
    person.do((text) => text.placeBehind(cursor));
    if (random(3) === 0) cursors.set(person, person.do((text) => text.letterBefore(at)) as Id | null);
    person.do(String);
  }
  for (const person of people) {
    person.do((text) => text.receive(all));
    person.do((text) => text.visible);
    person.do((text) => [text.size, text.waiting, Object.fromEntries(text.known)]);
  }
  assert.equal(new Set(people.map(({ fast }) => String(fast))).size, 1);
}

test("the fast text does the same as the slow one", () => {
  for (let seed = 1; seed <= 1500; seed++) story(seed, 30, 2);
});

test("also when it's long enough for many pieces", () => {
  for (let seed = 1; seed <= 12; seed++) story(seed, 60, 150);
});
```
:::

:::solution test/slow-text.ts
```ts
/** The text of F4.1, as it was: slow, but short enough to be believed. The fast one has to do the same. */
import { compare, type Change, type Id } from "../src/core/text.ts";

interface Letter {
  readonly id: Id;
  readonly letter: string;
  /** A deleted letter stays as an invisible one, since others may still hang something on it. */
  isDeleted: boolean;
  readonly left: Letter[];
  readonly right: Letter[];
}

export class SlowText {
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

:::solution test/text.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { joined, SharedText, type Change } from "../src/core/text.ts";
import { randomFrom, shuffled } from "../src/core/random.ts";

test("alone, it's a normal text", () => {
  for (let seed = 1; seed <= 200; seed++) {
    const random = randomFrom(seed);
    const text = new SharedText("me");
    let expected = "";
    for (let i = 0; i < 40; i++) {
      const at = random(expected.length + 1);
      if (random(3) > 0) {
        const what = "abcdefgh".slice(random(8));
        text.insert(at, what);
        expected = expected.slice(0, at) + what + expected.slice(at);
      } else {
        const length = random(Math.min(5, expected.length - at + 1));
        text.delete(at, length);
        expected = expected.slice(0, at) + expected.slice(at + length);
      }
      assert.equal(text.toString(), expected, `seed ${seed}`);
    }
  }
});

test("the same changes give the same text, in whatever order they come", () => {
  for (let seed = 1; seed <= 200; seed++) {
    const random = randomFrom(seed);
    const people = ["ada", "ben", "cleo"].map((name) => new SharedText(name));
    const all: Change[] = [];
    for (let i = 0; i < 30; i++) {
      const person = people[random(3)] as SharedText;
      const { length } = person.toString();
      if (random(3) > 0) all.push(...person.insert(random(length + 1), "xyz".slice(random(3))));
      else if (length > 0) all.push(...person.delete(random(length), 1));
      if (random(4) === 0) person.receive(shuffled(all, random).slice(random(all.length)));
    }
    for (const person of people) person.receive(shuffled([...all, ...all.slice(5)], random));
    const texts = new Set(people.map(String));
    assert.equal(texts.size, 1, `seed ${seed}: ${[...texts].join(" | ")}`);
    assert.deepEqual(new Set(people.map(({ waiting }) => waiting)), new Set([0]));
  }
});

test("two sentences at the same place don't get mixed up", () => {
  const [ada, ben] = [new SharedText("ada"), new SharedText("ben")];
  // Letter by letter, as people type, once forwards and once from the back
  const fromAda = ["h", "e", "l", "l", "o"].flatMap((letter, i) => ada.insert(i, letter));
  const fromBen = ["d", "l", "r", "o", "w"].flatMap((letter) => ben.insert(0, letter));
  ada.receive(fromBen);
  ben.receive(fromAda);
  assert.equal(ada.toString(), ben.toString());
  assert.match(ada.toString(), /^(helloworld|worldhello)$/);
});

test("a change waits for the ones that it needs", () => {
  const [ada, ben] = [new SharedText("ada"), new SharedText("ben")];
  const first = ada.insert(0, "ab");
  const second = [...ada.insert(1, "x"), ...ada.delete(0, 1)];
  ben.receive(second);
  assert.deepEqual([ben.toString(), ben.waiting], ["", 2]);
  ben.receive(first);
  assert.deepEqual([ben.toString(), ben.waiting], ["xb", 0]);
});

test("letters that are longer than one place stay whole", () => {
  const text = new SharedText("me");
  text.insert(0, "a🔥b");
  assert.throws(() => text.delete(1, 1), RangeError);
  assert.throws(() => text.insert(2, "x"), RangeError);
  text.delete(1, 2);
  assert.equal(text.toString(), "ab");
});

test("places that don't exist are refused", () => {
  const text = new SharedText("me");
  assert.throws(() => text.insert(1, "a"), RangeError);
  assert.throws(() => text.delete(0, 1), RangeError);
});

test("typing becomes one change, and it still means the same", () => {
  const [ada, ben] = [new SharedText("ada"), new SharedText("ben")];
  const typed = ["h", "e", "l", "l", "o"].flatMap((letter, i) => ada.insert(i, letter));
  const jumped = [...ada.insert(0, "a"), ...ada.insert(6, "!"), ...ada.delete(2, 1), ...ada.insert(6, "?")];
  const short = joined([...typed, ...jumped]);
  assert.equal(short.length, 5); // hello, a, !, the deletion, ?
  ben.receive(short);
  assert.equal(ben.toString(), ada.toString());
  assert.deepEqual(ben.known, ada.known);
});
```
:::

:::solution README.md
````markdown
# hearthpad

An editor for many people at once. It works without a connection, and the server can't read a word.

```bash
npm install
npm start                       # http://127.0.0.1:8787
```

Everybody who has the link can read and write. The part after `#` is the key, and browsers never send it.

For the internet, put a server with HTTPS in front of it, such as Caddy. Without HTTPS, browsers switch off the functions for encryption.

## What it promises

1. Whoever has received the same changes sees the same text, in whatever order they came.
2. A letter that was typed is never lost once the page says "saved", and a deleted one never comes back.
3. Without a connection, everything still works, and it's sent later.
4. The server can't read the text or the names, and it can't change, swap, repeat or invent anything without being noticed.

`npm test` checks these with random stories, a dishonest server and connections that break.

## What it doesn't promise

- **The server delivers the page itself.** If it's taken over, it can deliver one that gives the key away. If that matters, deliver the page from somewhere else than the data.
- The server sees who's connected from where, when somebody writes, and roughly how much.
- It can hold back things or delete everything. The page says so if somebody else mentions what's missing, but it can't get it back.
- If the server goes back to an old backup, what was sent since then can be missing there, and nobody sends it again.
- A name is only a claim. Whoever has the link can call themselves anything.
- A link can't be taken back. If it got into wrong hands, copy the text into a new document.
- Nothing is ever forgotten: deleted letters stay in the history, and whoever has the link can dig them out.
- "Undo" of the browser doesn't work any more after somebody else has written.
````
:::

## Self-check

> [!CHECK]
> - What do the four times for 1,000 to 8,000 edits tell you, before you look at the code?
> - Why did the slow version stay in the project?
> - Which part of opening an envelope can be done in any order, and which can't?
> - Name three things that hearthpad doesn't promise.

## Checkpoint

That was the last lesson, and the end of the way from "solid" to "expert".

You've built a checker that distrusts packages, a service that loses nothing, a bundler that packs itself, and an editor whose server can't read a word. Together, that's almost 9,000 lines without a framework. You know now what's inside of the things that others import.

But the most important thing isn't in any of the files. In level 1, you wrote tests for what you could think of. In level 2, you pulled the plug. In level 3, you compared yourself with the best. And in level 4, you said what you promise, and set a machine on it. This way of working fits everything that you'll build from now on, in every language.

Where to now?

- Put one of the four on the internet, for yourself and three friends. Nothing teaches as much as people who really use it.
- Read the code of the large ones: [Yjs](https://github.com/yjs/yjs), [Rollup](https://github.com/rollup/rollup), [undici](https://github.com/nodejs/undici). You'll recognize a lot.
- Go down a level: [Build a compiler](/tracks/compilers), or [assembly](/tracks/assembly).

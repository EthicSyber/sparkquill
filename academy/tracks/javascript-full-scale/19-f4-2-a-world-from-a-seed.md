---
title: "F4.2: A world from a seed"
group: "Level 4: Expert (hearthpad)"
summary: Build a little world with crashing computers and lost messages, let a machine write 20,000 stories in it, and get the shortest one that breaks your promise.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

A simulator. It plays random stories with a few people, a bad network and computers that crash. After each one, it checks whether all promises were kept:

```text
$ node src/main.ts 1 20000
20000 stories, 0 broke a promise, 4.1 s
```

And if there's a mistake, it doesn't only say so. It looks for the shortest story that shows it:

```text
$ node src/main.ts 1 2000 same-name
seed 1, 60 steps: not the same text: "ooozffuuuuuuppbsap" and "ooozffuuuuuurrbsap"
the same with 5 steps: not the same text: "b" and "ppp"
  {"type":"write","who":1,"at":0.94,"text":"ppp"}
  {"type":"send","who":1,"to":2}
  {"type":"crash","who":1}
  {"type":"write","who":1,"at":0.75,"text":"b"}
  {"type":"arrive","which":841,"again":false}
2000 stories, 925 broke a promise, 0.4 s
```

## What you'll learn

- To write down promises so that a machine can check them
- **Deterministic simulation**: a whole network in one process, from one number
- To **shrink** a failure until you can understand it
- Why "save" has to come before "send"

FoundationDB, a database that Apple uses, was built in such a simulator for years before it ever ran on real machines. TigerBeetle does the same. It's the strongest tool that I know for programs that have to be right.

## Step 1: a copy that remembers

So that people can exchange changes, each copy needs a log of what has led to it:

```ts
/** One copy of the document: the text, and all changes that have led to it. */
import { SharedText, type Change } from "./text.ts";

/** "From ada I know 17 numbers, from ben 4." */
export type Known = Readonly<Record<string, number>>;

export class Replica {
  readonly text: SharedText;
  readonly #log: Change[] = [];

  /** The author has to be new each time. Nobody may ever use the same number for two letters. */
  constructor(author: string, saved: readonly Change[] = []) {
    this.text = new SharedText(author);
    this.receive(saved);
  }

  insert(at: number, what: string): Change[] {
    return this.#keep(this.text.insert(at, what));
  }

  delete(at: number, length: number): Change[] {
    return this.#keep(this.text.delete(at, length));
  }

  receive(changes: readonly Change[]): Change[] {
    return this.#keep(this.text.receive(changes));
  }

  get known(): Known {
    return Object.fromEntries(this.text.known);
  }

  /** What somebody else doesn't have yet, in an order in which it can be used. */
  missingFor(known: Known): Change[] {
    return this.#log.filter(({ id }) => id.n >= (Object.hasOwn(known, id.by) ? (known[id.by] ?? 0) : 0));
  }

  get log(): readonly Change[] {
    return this.#log;
  }

  #keep(changes: Change[]): Change[] {
    for (const change of changes) this.#log.push(change);
    return changes;
  }
}
```

`missingFor` answers the question from the last lesson: "you know 17 numbers from ada, so here's everything from 17 on". And because the log is in an order that works, a saved log is also a saved document. Whoever opens it plays it again.

## Step 2: what can happen?

```ts
/** Everything that can happen. A story is a list of these, and the same story always ends in the same way. */
export type Step =
  /** "at" and "size" are parts of the text, from 0 to 1. So a step still makes sense if others are taken out. */
  | { readonly type: "write"; readonly who: number; readonly at: number; readonly text: string }
  | { readonly type: "erase"; readonly who: number; readonly at: number; readonly size: number }
  /** Sends everything that the other one hadn't got when we last heard of them. */
  | { readonly type: "send"; readonly who: number; readonly to: number }
  /** One of the messages on their way arrives. It may be an old one, and it may stay for a second time. */
  | { readonly type: "arrive"; readonly which: number; readonly again: boolean }
  | { readonly type: "lose"; readonly which: number }
  | { readonly type: "save"; readonly who: number }
  /** The computer starts again with what was saved last. */
  | { readonly type: "crash"; readonly who: number };
```

That's the whole world. Seven kinds of steps, and a story is a list of them. Look at `at`: it's a **part** of the text, 0.5 for the middle, and no place. Later, we'll take steps out of a story, and then the text may be shorter. "In the middle" still makes sense then, and "at place 17" doesn't.

A few of these are nastier than they look:

- `arrive` takes **any** message on its way. So a new one can come before an old one.
- With `again`, it stays on its way, and may arrive a second time much later.
- After a `crash`, the computer starts again with what was **saved** last. What came after that is gone.

There's no network and no disk in it. A message is an object in a list. That's why a story takes less than a millisecond, and why the same seed always gives the same story. If story 1069 fails, it fails tomorrow as well, and on your colleague's computer.

> [!NOTE]
> This only works because `src/core` doesn't know the time, has no `Math.random` and never waits. Since level 1, an ESLint rule has been guarding that. It looked like a matter of taste there. Here's what it was good for.

## Step 3: what did we promise?

At the end of a story, the network is fine again, and everybody talks to everybody. Then these have to be true:

1. **All have the same text.**
2. **Nobody still waits** for a change that never comes.
3. **No letter is lost, and none comes back.** All that were typed minus all that were deleted, that's exactly what has to be there.
4. **No two letters have ever changed places.** If somebody has seen `a` in front of `b`, it stays like that.

```ts
// What the text has to consist of can be said without knowing how it's built: all letters minus the deleted.
const expected = new Set<string>();
for (const { log } of replicas) {
  for (const change of log) {
    if (change.type === "insert") {
      for (let i = 0; i < change.text.length; i++) expected.add(`${change.id.by} ${change.id.n + i}`);
    }
  }
}
for (const { log } of replicas) {
  for (const change of log) {
    if (change.type !== "delete") continue;
    for (let i = 0; i < change.length; i++) expected.delete(`${change.target.by} ${change.target.n + i}`);
  }
}
const visible = new Map(replica.text.visible.map((id, place) => [id, place]));
for (const id of expected) if (!visible.has(id)) return `letter ${id} is lost`;
for (const id of visible.keys())
  if (!expected.has(id)) return `letter ${id} was deleted, and is there again`;
```

The third one is the most important. "All have the same text" would also be true if the text was always empty! This one is calculated in a completely different way, only from the logs and without the tree. If you check a program with its own logic, it'll always agree with itself.

> [!TIP]
> Ask about each of your tests: what's the laziest program that would pass it? If that's an empty one, there's a promise missing.

## Break it: twice the same name

Here's the first version that I had. When the program starts, it reads the log from the disk, and goes on as "ben". What else would he be called?

That's the mode `same-name`, and 925 of 2,000 stories break. Sixty steps are too many to understand, though. So `shrink` takes parts out, first half of the story, then a quarter, down to single steps. If it's still broken without them, they weren't needed:

```ts
/** Makes a story shorter, as long as a promise is still broken. What's left is the reason. */
export function shrink(story: readonly Step[], isBroken: (story: readonly Step[]) => boolean): Step[] {
  let best = [...story];
  for (let size = Math.floor(best.length / 2); size > 0;) {
    let isShorter = false;
    for (let from = 0; from < best.length;) {
      const shorter = best.toSpliced(from, size);
      if (isBroken(shorter)) {
        best = shorter;
        isShorter = true;
      } else from += size;
    }
    // Something else can often go after a step has gone, so try single steps until nothing changes.
    if (size > 1) size = Math.floor(size / 2);
    else if (!isShorter) break;
  }
  return best;
}
```

Five steps are left, and you can read them like a police report:

1. Ben writes `ppp`. The letters are called ben 0, 1 and 2.
2. He sends that to Cleo.
3. His computer crashes, before anything was saved.
4. He writes `b`. His program doesn't know any letters of ben, so this one is called ben 0.
5. The message arrives at Cleo.

Now there are two letters with the name ben 0. Each of them believes to have it already, and never asks for it. That can't be repaired.

This happens in real life: a backup that's restored, a phone that's copied to a new one, a browser that's killed before it could save.

## Step 4: the second mistake

The way out seemed clear to me: after each start, there's a **new name**. "ben, second time". The letters of the old one stay as they are. I was satisfied, and only ran it to see the zero.

```text
$ node src/main.ts 1 2000 send-first
seed 1069, 60 steps: 3 changes wait forever
the same with 15 steps: 1 changes wait forever
  {"type":"write","who":1,"at":0.84,"text":"u"}
  {"type":"send","who":1,"to":0}
  {"type":"arrive","which":313,"again":false}
  {"type":"send","who":0,"to":1}
  {"type":"crash","who":0}
  ...
2000 stories, 3 broke a promise, 0.5 s
```

Three of 2,000. I wouldn't have found this one by thinking, and in a test by hand it'd have been "strange, now it works again".

Here's what happens. Ada gets the letter `u` from Ben. She tells him "I know one number from you". Then she crashes, and hadn't saved the `u`. But Ben remembers what she said, and never sends it again. Later he writes something that hangs on this `u`, crashes himself and has lost it too. Now there's a change in the world that waits for a letter that nobody has any more.

So the rule is: **first save, then speak.** That goes for "here's something new", and just as much for "I've got it".

```ts
const send = (from: Person, who: number, to: number): void => {
  if (world.savesFirst) from.saved = [...from.replica.log];
  const known = { ...from.replica.known };
  messages.push({ from: who, to, changes: from.replica.missingFor(from.heard.get(to) ?? {}), known });
};
```

You know this from cinderpost: a 200 may only go out when the event is on the disk. It's the same rule, and I still had to be told by a machine.

With both of them, a new name for each start and saving before sending, 20,000 stories don't find anything.

> [!PITFALL]
> 0 of 20,000 isn't a proof. It says that there's no mistake that this world can show **often enough**. That's why the mistakes stay in the program as modes, and a test checks that the simulator still finds them. A search that finds nothing is only worth something if you know that it can find something.

## Practice

**1.** After a crash, the letters of one person have several names. Write `lettersBy(text)`, which counts how many visible letters come from which author. `text.visible` gives you names such as `"ada 17"`.

:::solution
```ts
/** How many visible letters are from whom? */
export function lettersBy(text: SharedText): Map<string, number> {
  const counts = new Map<string, number>();
  for (const name of text.visible) {
    const by = name.slice(0, name.lastIndexOf(" ")); // "ada 17", and an author may have a space as well
    counts.set(by, (counts.get(by) ?? 0) + 1);
  }
  return counts;
}
```

`split(" ")[0]` would be wrong for an author with a space in the name. In F4.3, the names are keys and have none, but this function doesn't know that.
:::

**2.** In `add`, letters at the same place are sorted by name. What do you think: how many of 2,000 stories break if you simply put the new letter at the end? Guess first, then try it.

:::answer
1,981 of 2,000, and the shortest story has two steps: Ada writes `uu`, Cleo writes `p`. Each one has their own letters first, and the text of the other behind them.

```text
the same with 2 steps: not the same text: "uup" and "puu"
```

A mistake that happens nearly always is a friendly one. You'd have noticed it on the first day. Those with 3 of 2,000 are the reason for the simulator.
:::

**3.** Which mistakes can this simulator never find?

:::answer
Everything outside of its world. It believes that a saved log is always complete, while a real disk can be full. It doesn't know what `fetch` does if the server answers after a timeout. And nobody in it lies. For the last one, there's the next lesson, and for the real network F4.4 has tests with a real server. A simulator doesn't replace these. It takes the hardest part away from them.
:::

## The files

`test/random.ts` moves to `src/core/random.ts`, since the program needs it as well. The two files in `lab` were experiments.

:::solution src/core/random.ts
```ts
/** The same seed always gives the same numbers, so every failure can be repeated. */
export function randomFrom(seed: number): (below: number) => number {
  let state = seed;
  return (below) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * below);
  };
}

export function shuffled<T>(list: readonly T[], random: (below: number) => number): T[] {
  const result = [...list];
  for (let i = result.length - 1; i > 0; i--) {
    const j = random(i + 1);
    [result[i], result[j]] = [result[j] as T, result[i] as T];
  }
  return result;
}
```
:::

:::solution src/core/replica.ts
```ts
/** One copy of the document: the text, and all changes that have led to it. */
import { SharedText, type Change } from "./text.ts";

/** "From ada I know 17 numbers, from ben 4." */
export type Known = Readonly<Record<string, number>>;

export class Replica {
  readonly text: SharedText;
  readonly #log: Change[] = [];

  /** The author has to be new each time. Nobody may ever use the same number for two letters. */
  constructor(author: string, saved: readonly Change[] = []) {
    this.text = new SharedText(author);
    this.receive(saved);
  }

  insert(at: number, what: string): Change[] {
    return this.#keep(this.text.insert(at, what));
  }

  delete(at: number, length: number): Change[] {
    return this.#keep(this.text.delete(at, length));
  }

  receive(changes: readonly Change[]): Change[] {
    return this.#keep(this.text.receive(changes));
  }

  get known(): Known {
    return Object.fromEntries(this.text.known);
  }

  /** What somebody else doesn't have yet, in an order in which it can be used. */
  missingFor(known: Known): Change[] {
    return this.#log.filter(({ id }) => id.n >= (Object.hasOwn(known, id.by) ? (known[id.by] ?? 0) : 0));
  }

  get log(): readonly Change[] {
    return this.#log;
  }

  #keep(changes: Change[]): Change[] {
    for (const change of changes) this.#log.push(change);
    return changes;
  }
}
```
:::

:::solution src/core/simulation.ts
```ts
/** A little world in one process: a few people, a bad network and computers that crash. All from one seed. */
import { Replica } from "./replica.ts";
import type { Change } from "./text.ts";

/** Everything that can happen. A story is a list of these, and the same story always ends in the same way. */
export type Step =
  /** "at" and "size" are parts of the text, from 0 to 1. So a step still makes sense if others are taken out. */
  | { readonly type: "write"; readonly who: number; readonly at: number; readonly text: string }
  | { readonly type: "erase"; readonly who: number; readonly at: number; readonly size: number }
  /** Sends everything that the other one hadn't got when we last heard of them. */
  | { readonly type: "send"; readonly who: number; readonly to: number }
  /** One of the messages on their way arrives. It may be an old one, and it may stay for a second time. */
  | { readonly type: "arrive"; readonly which: number; readonly again: boolean }
  | { readonly type: "lose"; readonly which: number }
  | { readonly type: "save"; readonly who: number }
  /** The computer starts again with what was saved last. */
  | { readonly type: "crash"; readonly who: number };

export interface World {
  readonly people: number;
  /** Which name a person's changes get after a number of crashes. */
  readonly author: (who: number, crashes: number) => string;
  /** Is everything on the disk before it's sent? */
  readonly savesFirst: boolean;
}

export const SAFE: World = {
  people: 3,
  author: (who, crashes) => `${"abcdef".charAt(who)}${crashes}`,
  savesFirst: true,
};

interface Person {
  replica: Replica;
  saved: readonly Change[];
  crashes: number;
  /** What they've seen each other person to have. */
  readonly heard: Map<number, Record<string, number>>;
}

interface Message {
  readonly from: number;
  readonly to: number;
  readonly changes: readonly Change[];
  readonly known: Record<string, number>;
}

export function randomStory(random: (below: number) => number, length: number, people = 3): Step[] {
  const story: Step[] = [];
  while (story.length < length) {
    const who = random(people);
    const kind = random(100);
    if (kind < 30) {
      const text = String.fromCharCode(97 + random(26)).repeat(1 + random(3));
      story.push({ type: "write", who, at: random(101) / 100, text });
    } else if (kind < 40) story.push({ type: "erase", who, at: random(100) / 100, size: random(50) / 100 });
    else if (kind < 60) story.push({ type: "send", who, to: (who + 1 + random(people - 1)) % people });
    else if (kind < 85) story.push({ type: "arrive", which: random(1000), again: random(5) === 0 });
    else if (kind < 90) story.push({ type: "lose", which: random(1000) });
    else if (kind < 97) story.push({ type: "save", who });
    else story.push({ type: "crash", who });
  }
  return story;
}

/** Plays a story to its end, and returns the first promise that was broken. null means that all were kept. */
export function play(story: readonly Step[], world: World = SAFE): string | null {
  const people: Person[] = Array.from({ length: world.people }, (_, who) => ({
    replica: new Replica(world.author(who, 0)),
    saved: [],
    crashes: 0,
    heard: new Map(),
  }));
  const messages: Message[] = [];
  /** Letters in the order in which somebody has seen them. This order may never turn around. */
  const seen: string[][] = [];

  const send = (from: Person, who: number, to: number): void => {
    if (world.savesFirst) from.saved = [...from.replica.log];
    const known = { ...from.replica.known };
    messages.push({ from: who, to, changes: from.replica.missingFor(from.heard.get(to) ?? {}), known });
  };
  const arrive = ({ from, to, changes, known }: Message): void => {
    const person = people[to];
    if (!person) return;
    person.replica.receive(changes);
    person.heard.set(from, known);
    seen.push(person.replica.text.visible);
  };

  for (const step of story) {
    if (step.type === "arrive" || step.type === "lose") {
      const which = step.which % Math.max(messages.length, 1);
      const message = messages[which];
      if (message && step.type === "arrive") arrive(message);
      if (step.type === "lose" || !step.again) messages.splice(which, 1);
      continue;
    }
    const person = people[step.who];
    if (!person) continue;
    const { length } = person.replica.text.toString();
    if (step.type === "write") person.replica.insert(Math.floor(step.at * length), step.text);
    else if (step.type === "erase") {
      const at = Math.floor(step.at * length);
      person.replica.delete(at, Math.min(length - at, Math.ceil(step.size * length)));
    } else if (step.type === "send") send(person, step.who, step.to);
    else if (step.type === "save") person.saved = [...person.replica.log];
    else {
      person.crashes++;
      person.replica = new Replica(world.author(step.who, person.crashes), person.saved);
      person.heard.clear();
    }
    seen.push(person.replica.text.visible);
  }

  // The network is fine again. Everybody asks everybody twice, and that has to be enough.
  for (let round = 0; round < 2; round++) {
    for (const one of people) {
      for (const other of people) one.replica.receive(other.replica.missingFor(one.replica.known));
    }
  }
  return brokenPromise(
    people.map(({ replica }) => replica),
    seen,
  );
}

function brokenPromise(replicas: readonly Replica[], seen: readonly (readonly string[])[]): string | null {
  const texts = new Set(replicas.map(({ text }) => text.toString()));
  if (texts.size > 1)
    return `not the same text: ${[...texts].map((text) => JSON.stringify(text)).join(" and ")}`;
  const [replica] = replicas;
  if (!replica) return null;
  if (replica.text.waiting > 0) return `${replica.text.waiting} changes wait forever`;

  // What the text has to consist of can be said without knowing how it's built: all letters minus the deleted.
  const expected = new Set<string>();
  for (const { log } of replicas) {
    for (const change of log) {
      if (change.type === "insert") {
        for (let i = 0; i < change.text.length; i++) expected.add(`${change.id.by} ${change.id.n + i}`);
      }
    }
  }
  for (const { log } of replicas) {
    for (const change of log) {
      if (change.type !== "delete") continue;
      for (let i = 0; i < change.length; i++) expected.delete(`${change.target.by} ${change.target.n + i}`);
    }
  }
  const visible = new Map(replica.text.visible.map((id, place) => [id, place]));
  for (const id of expected) if (!visible.has(id)) return `letter ${id} is lost`;
  for (const id of visible.keys())
    if (!expected.has(id)) return `letter ${id} was deleted, and is there again`;

  for (const order of seen) {
    let last = -1;
    for (const id of order) {
      const place = visible.get(id);
      if (place === undefined) continue; // deleted since then
      if (place < last) return `letter ${id} has moved`;
      last = place;
    }
  }
  return null;
}

/** Makes a story shorter, as long as a promise is still broken. What's left is the reason. */
export function shrink(story: readonly Step[], isBroken: (story: readonly Step[]) => boolean): Step[] {
  let best = [...story];
  for (let size = Math.floor(best.length / 2); size > 0;) {
    let isShorter = false;
    for (let from = 0; from < best.length;) {
      const shorter = best.toSpliced(from, size);
      if (isBroken(shorter)) {
        best = shorter;
        isShorter = true;
      } else from += size;
    }
    // Something else can often go after a step has gone, so try single steps until nothing changes.
    if (size > 1) size = Math.floor(size / 2);
    else if (!isShorter) break;
  }
  return best;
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

:::solution src/main.ts
```ts
/** Plays random stories, and shows the shortest one that breaks a promise: node src/main.ts FROM TO [MISTAKE] */
import { randomFrom } from "./core/random.ts";
import { play, randomStory, SAFE, shrink, type World } from "./core/simulation.ts";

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

:::solution test/replica.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { Replica } from "../src/core/replica.ts";

test("only sends what the other one doesn't have", () => {
  const [ada, ben] = [new Replica("ada"), new Replica("ben")];
  ada.insert(0, "hello");
  ben.receive(ada.missingFor(ben.known));
  ada.insert(5, " world");
  const missing = ada.missingFor(ben.known);
  assert.deepEqual(
    missing.map((change) => (change.type === "insert" ? change.text : "")),
    [" world"],
  );
  assert.deepEqual(ben.receive([...missing, ...missing]), missing); // twice, but only new once
  assert.equal(ben.text.toString(), "hello world");
  assert.deepEqual(ada.missingFor(ben.known), []);
  assert.deepEqual(ben.missingFor(ada.known), []);
});

test("a saved copy is the same copy", () => {
  const before = new Replica("ada");
  before.insert(0, "abc");
  before.delete(1, 1);
  const saved = JSON.stringify(before.log);
  const after = new Replica("ada, later", JSON.parse(saved) as typeof before.log);
  assert.equal(after.text.toString(), "ac");
  after.insert(2, "d");
  before.receive(after.missingFor(before.known));
  assert.equal(before.text.toString(), "acd");
});

test("an author with a strange name isn't mistaken for something of the language", () => {
  const replica = new Replica("constructor");
  replica.insert(0, "a");
  assert.equal(replica.missingFor({}).length, 1);
  assert.equal(replica.missingFor(replica.known).length, 0);
});
```
:::

:::solution test/simulation.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { randomFrom } from "../src/core/random.ts";
import { play, randomStory, SAFE, shrink, type Step } from "../src/core/simulation.ts";

test("2000 random stories break no promise", () => {
  for (let seed = 1; seed <= 2000; seed++) {
    const people = 2 + (seed % 3);
    const problem = play(randomStory(randomFrom(seed), 60, people), { ...SAFE, people });
    assert.equal(problem, null, `seed ${seed}`);
  }
});

test("the same seed is the same story", () => {
  assert.deepEqual(randomStory(randomFrom(7), 50), randomStory(randomFrom(7), 50));
});

test("the simulator finds what we know to be wrong", () => {
  const sameName = { ...SAFE, author: String, savesFirst: false };
  const isBroken = (story: readonly Step[]): boolean => play(story, sameName) !== null;
  const story = Array.from({ length: 50 }, (_, seed) => randomStory(randomFrom(seed), 60)).find(isBroken);
  assert.ok(story);
  const short = shrink(story, isBroken);
  assert.ok(isBroken(short) && short.length <= 8, JSON.stringify(short));
  assert.equal(play(short), null); // and it isn't wrong with our rules
});
```
:::

:::solution test/text.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { SharedText, type Change } from "../src/core/text.ts";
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
```
:::

## Self-check

> [!CHECK]
> - Why is `at` a part of the text and not a place?
> - Why isn't "all have the same text" enough as a promise?
> - What goes wrong if somebody uses the same name after a crash?
> - Why does "I've got it" need to wait for the disk?

## Checkpoint

You have four promises, and a machine that attacks them. In [F4.3](/tracks/javascript-full-scale/f4-3-sealed-envelopes), somebody comes in who isn't clumsy but dishonest: the server.

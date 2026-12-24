---
title: "F4.1: Two people, one text"
group: "Level 4: Expert (hearthpad)"
summary: Start an editor for many people at once with its heart - a text that everybody can change without asking anybody, and that ends up the same for all of them.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

In this level, you'll build **hearthpad**, an editor in which many people write in the same text. It works on a train without a connection. And the server in the middle can't read a word.

The first lesson is about the text alone. Three people have the same one, lose their connection, and go on writing:

```text
$ node src/main.ts
ada   offline: Let's meet at noon
ben   offline: meet at noon sharp
cleo  offline: meet at one
ada   online:  Let's meet at one sharp
ben   online:  Let's meet at one sharp
cleo  online:  Let's meet at one sharp
```

Each one gets the changes of the others in a different order, and one of them even arrives twice. Nobody is in charge, nobody asks "which version would you like to keep?", and yet all three have the same text.

## What you'll learn

- Why "at place 17" is the wrong way to talk about a text
- What a **CRDT** is, and the one promise that it makes
- A tree that keeps sentences together
- To deal with changes that come too early, too late or twice

## The plan for this level

| Lesson | hearthpad can now... |
|---|---|
| F4.1 | bring the changes of many people together |
| F4.2 | prove it, in thousands of random stories with crashes |
| F4.3 | lock everything, so that the server can only carry it |
| F4.4 | send it over a connection that breaks all the time |
| F4.5 | be used, in the browser, also offline |
| F4.6 | deal with a long paper, and say honestly what it doesn't promise |

At the end, it has less than 1,900 lines. That's half of smeltpack, but every one of them had to be thought about. In smeltpack, you could ask Node what's right. Here, there's nobody to ask. **You have to say yourself what you promise**, and then look for the case that breaks it.

No libraries again. There are very good ones for this, Yjs and Automerge above all, and for a product you should take one of them. After this level, you'll know what they do for you.

## Break it: "at place 12"

The obvious way: when Ada types something, her computer tells the others where and what.

```js
// Two people change the same text, and send each other "at place 7, there's an x now".
const insert = (text, { at, what }) => text.slice(0, at) + what + text.slice(at);

let ada = "meet at noon";
let ben = "meet at noon";

const fromAda = { at: 0, what: "Let's " };
const fromBen = { at: 12, what: " sharp" };
ada = insert(ada, fromAda);
ben = insert(ben, fromBen);

ada = insert(ada, fromBen);
ben = insert(ben, fromAda);
console.log("Ada sees:", ada);
console.log("Ben sees:", ben);
```

```text
$ node lab/places.js
Ada sees: Let's meet a sharpt noon
Ben sees: Let's meet at noon sharp
```

Ben meant "behind `noon`". When his message arrives, Ada's text has six more letters in front, and place 12 is somewhere else now.

You could correct the number: "Ada has added 6 letters in front of it, so 12 becomes 18". That's called *operational transformation*, and Google Docs was built on it. With two people, it's easy. With many, and with changes that arrive in different orders, there are so many cases that several published papers had mistakes in them. It becomes manageable if a server decides on the order. But our server can't read the text, and it may not be there at all.

## Step 1: letters with names

So we don't say "place 12". We say **which letter** it goes next to. For this, each letter gets a name that no other letter in the world has: who wrote it, and how many they had written before.

```ts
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
```

The name never changes, wherever the letter goes. And everybody can give new names without asking anybody. That's the whole secret behind working offline.

Two things follow from it:

- **A deleted letter can't simply go.** Perhaps Ben is on a train, and is just writing something behind it. So it stays as an invisible one. That's called a *tombstone*.
- **To delete is a change like any other.** If two people delete the same letter, it's just deleted. Nothing can go wrong.

Such a data structure is called a **CRDT**, *conflict-free replicated data type*. The name is bulky, but the promise is short: *whoever has received the same changes has the same state, no matter in which order they came.*

## Step 2: whose letter comes first?

Ada and Ben both write something behind the same letter, at the same time. Which one comes first? It doesn't matter at all, but **everybody has to answer in the same way**. We sort by name. "ada" is in front of "ben" on every computer.

That's enough for single letters. But people write sentences. Here's a well-known simple idea: give each letter a number between its two neighbours, 0.5 and then 0.75 and so on, and sort by that. Ada writes "Bring cake!" and Ben "I'll be late", both offline, both at the same place:

```text
$ node lab/mixed.ts
BIrin'llg  cbea klea!te
```

Everybody sees the same text. The promise of the CRDT is kept, and still it's useless.

> [!PITFALL]
> "All have the same" isn't the same as "it's good". Write down what people expect, before you're happy that a promise is kept. Here, it's a second promise: *what was typed in one go stays together.*

## Step 3: a tree

The solution comes from a paper with the name [Fugue](https://arxiv.org/abs/2305.00583). Every letter hangs on another one, on its **left** or its **right** side. The text is a walk through this tree: first what's on the left, then the letter itself, then what's on the right.

If you type "hey", then `e` hangs on the right of `h`, and `y` on the right of `e`. When Ada writes "hey" and Ben "you" at the start, it looks like this:

```text
start
 ├─ right: h (ada 0)
 │          └─ right: e (ada 1)
 │                     └─ right: y
 └─ right: y (ben 0)
            └─ right: o (ben 1)
                       └─ right: u
```

Only `h` and `y` compete for the same place. All others hang on their own word, and so "heyyou" can never become "hyeoyu".

What's the left side for? If you put something between `h` and `e`, then `h` already has something on its right. So the new letter hangs on the left of `e`. This way, it also works for somebody who writes from the back to the front.

```ts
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
```

The caller still says "at place 12", as every editor does. The place is translated into a name immediately, and what leaves the computer only has names.

The walk itself is a **generator** without recursion:

```ts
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

Each letter that you type hangs on the last one. A text of 100,000 letters is a tree that's 100,000 deep, and a function that calls itself would end with `Maximum call stack size exceeded`.

## Step 4: too early, too late, twice

A network doesn't keep things in order. Ben's change may hang on a letter of Ada's that hasn't arrived here yet. So there's a waiting room:

```ts
receive(changes: readonly Change[]): void {
  this.#waiting.push(...changes);
  for (let isNew = true; isNew;) {
    isNew = false;
    const waiting = this.#waiting;
    this.#waiting = [];
    for (const change of waiting) {
      const known = this.#count(change.id.by);
      if (change.id.n < known) continue; // we have it
      if (change.id.n === known && this.#hasAll(change)) {
        this.#apply(change);
        isNew = true;
      } else this.#waiting.push(change);
    }
  }
}
```

The rule: from each author, we take the numbers in order, without a gap. And a change has to wait until the letter is there that it hangs on. If something arrives twice, its number is already known, and we skip it.

Now nobody needs to keep a list of what's been received. **One number for each author** says everything: "from ada I know 17, from ben 4". In the next lesson, that's how two people find out what the other one is missing.

## Step 5: half a letter

For JavaScript, `"🔥".length` is 2. Each half has a name of its own here, and both of them stay side by side, since they were typed together. But if somebody inserted something between the two halves, the fire would be broken for good, for everybody. So `insert` and `delete` refuse a place in the middle of it:

```ts
/** Some letters, such as 🔥, are two places in a string. Nobody may get between them. */
const isHalf = (letter = ""): boolean => /^[\ud800-\udbff]$/.test(letter);
```

Whoever calls them has to take care of it. In F4.5, that's the editor.

## Step 6: a random test

It's hard to think of all the orders in which changes can arrive. So we don't try to:

```ts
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
```

Three people, 30 random changes, 200 times. At the end, everybody gets everything, shuffled, and some of it twice. That's already a strong test. But it only knows a friendly world: nobody's computer ever crashes. The next lesson is about the other one.

## Practice

**1.** A program often has a new version of the whole text, and not a list of changes. Write `become(text, wanted)`, which returns the changes and touches as little as possible.

:::hint
What's the same at the start, and what's the same at the end? Take care that the two don't overlap, as in "aa" and "aaa".
:::

:::solution
```ts
/** Makes the text say what "wanted" says, and touches as little as possible. */
export function become(text: SharedText, wanted: string): Change[] {
  const now = text.toString();
  const most = Math.min(now.length, wanted.length);
  let start = 0;
  while (start < most && now[start] === wanted[start]) start++;
  let end = 0;
  while (end < most - start && now.at(-1 - end) === wanted.at(-1 - end)) end++;
  return [
    ...text.delete(start, now.length - end - start),
    ...text.insert(start, wanted.slice(start, wanted.length - end)),
  ];
}
```

If Ada makes "meet at one" out of "meet at noon" with it, while Ben adds " sharp", you get "meet at one sharp". If you'd deleted everything and written it again, Ben's word would still be there, but what if he'd changed a letter in the middle? His letter would stand alone next to the new text. In F4.5, we'll need this function again, and improve it.
:::

**2.** Why don't we sort letters at the same place by the time at which they were typed? That would be fairer than the alphabet.

:::answer
Clocks are wrong, sometimes by minutes. And they can be the same for two letters, so you'd need a second rule anyway. But the promise wouldn't break: the time would be a part of the change, and everybody would see the same one. It'd just have no use, because nobody can say who *should* come first. Where time does matter, for example in "the last one wins", a wrong clock means that somebody's change has no effect, and they won't know why.
:::

**3.** When could a tombstone be thrown away?

:::answer
When everybody has seen the deletion, **and** nobody can still send something that hangs on this letter. For that, you'd have to know who "everybody" is. Somebody may have opened the document in spring, and come back from the train in autumn. That's why most systems keep the tombstones, and pack them tightly.
:::

## The files

:::solution package.json
```json
{
  "name": "hearthpad",
  "version": "0.1.0",
  "description": "An editor for many people at once, also offline, over a server that can't read a word",
  "license": "MIT",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "scripts": {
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

  /** Takes in changes of others, in any order, and also twice. */
  receive(changes: readonly Change[]): void {
    this.#waiting.push(...changes);
    for (let isNew = true; isNew;) {
      isNew = false;
      const waiting = this.#waiting;
      this.#waiting = [];
      for (const change of waiting) {
        const known = this.#count(change.id.by);
        if (change.id.n < known) continue; // we have it
        if (change.id.n === known && this.#hasAll(change)) {
          this.#apply(change);
          isNew = true;
        } else this.#waiting.push(change);
      }
    }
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
/** A small demonstration: three people write offline, and then exchange their changes in different orders. */
import { SharedText } from "./core/text.ts";

const [ada, ben, cleo] = ["ada", "ben", "cleo"].map((name) => new SharedText(name)) as [
  SharedText,
  SharedText,
  SharedText,
];
const start = ada.insert(0, "meet at noon");
ben.receive(start);
cleo.receive(start);

// Nobody has a connection now.
const fromAda = ada.insert(0, "Let's ");
const fromBen = ben.insert(12, " sharp");
const fromCleo = [...cleo.delete(8, 4), ...cleo.insert(8, "one")];
for (const text of [ada, ben, cleo]) console.log(`${text.me.padEnd(5)} offline: ${text.toString()}`);

ada.receive([...fromCleo, ...fromBen]);
ben.receive([...fromAda, ...fromCleo]);
cleo.receive([...fromBen, ...fromAda, ...fromBen]); // one of them arrives twice
for (const text of [ada, ben, cleo]) console.log(`${text.me.padEnd(5)} online:  ${text.toString()}`);
```
:::

:::solution lab/mixed.ts
```ts
/** A simpler idea: a number between the two neighbours is the place. What happens to two sentences? */
type Letter = { readonly place: number; readonly letter: string };

function type(start: number, end: number, text: string, random: () => number): Letter[] {
  const letters: Letter[] = [];
  let before = start;
  for (let i = 0; i < text.length; i++) {
    before += (end - before) * random() * 0.3; // somewhere behind the last one
    letters.push({ place: before, letter: text.charAt(i) });
  }
  return letters;
}

let seed = 7;
const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
const ada = type(0, 1, "Bring cake!", random);
const ben = type(0, 1, "I'll be late", random);
const all = [...ada, ...ben].sort((a, b) => a.place - b.place);
console.log(all.map(({ letter }) => letter).join(""));
```
:::

:::solution lab/places.js
```js
// Two people change the same text, and send each other "at place 7, there's an x now".
const insert = (text, { at, what }) => text.slice(0, at) + what + text.slice(at);

let ada = "meet at noon";
let ben = "meet at noon";

const fromAda = { at: 0, what: "Let's " };
const fromBen = { at: 12, what: " sharp" };
ada = insert(ada, fromAda);
ben = insert(ben, fromBen);

ada = insert(ada, fromBen);
ben = insert(ben, fromAda);
console.log("Ada sees:", ada);
console.log("Ben sees:", ben);
```
:::

:::solution test/random.ts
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

:::solution test/text.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { SharedText, type Change } from "../src/core/text.ts";
import { randomFrom, shuffled } from "./random.ts";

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
> - Why does the change say "next to this letter" and not "at place 12"?
> - What does a CRDT promise, and what doesn't it promise?
> - Why does a deleted letter have to stay?
> - What does "from ada I know 17" save us from keeping?

## Checkpoint

You have a text that belongs to nobody and works for everybody. In [F4.2](/tracks/javascript-full-scale/f4-2-a-world-from-a-seed), you'll build a little world with crashing computers and lost messages, and it'll find a mistake that I'd have sworn wasn't there.

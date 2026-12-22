---
title: "J25: Map, Set, iterators and generators"
group: "Part 4: Deeper JavaScript"
summary: Map and Set, WeakMap, the iteration protocol, generators, and spread/destructuring with iterables.
decks: [web-dev]
---
## What you'll learn

- `Map`: a lookup table, and when it beats an object
- `Set`: a collection without duplicates, and comparing two of them
- What `for...of` and `...` really ask of a value: the **iteration protocol**
- **Generators**: functions that hand out one value at a time
- Lazy sequences, which do only the work that's asked for
- `WeakMap`, for attaching data to objects without keeping them alive

Arrays and objects can hold anything, so it's tempting to use nothing else. This module adds two collections that fit some jobs better, then shows the small set of rules that makes all of them work with `for...of`.

## `Map`

A `Map` stores pairs: a **key**, and the **value** you look up with it.

```js run
const stock = new Map([
  ["Basil", 4],
  ["Mint", 0],
]);

stock.set("Thyme", 7);                         // add
stock.set("Basil", 3);                         // replace
console.log(stock.get("Basil"), stock.get("Mint"), stock.get("Sage"));   // 3 0 undefined
console.log(stock.has("Mint"), stock.has("Sage"));                       // true false
stock.delete("Mint");
console.log(stock.size);                       // 2

for (const [name, count] of stock) {           // in the order they were added
  console.log(`${name}: ${count}`);
}
console.log([...stock.keys()], [...stock.values()]);
```

```text
3 0 undefined
true false
2
Basil: 3
Thyme: 7
["Basil", "Thyme"] [3, 7]
```

Use `has` to ask whether a key is there. `get` gives `undefined` for a missing key, and a value like `0` is falsy, so `if (stock.get("Mint"))` gets it wrong.

### `Map` or object?

Objects can look things up by name too. Here's where they go wrong:

```js run
const counts = {};
for (const word of ["apple", "constructor", "apple"]) {
  counts[word] = (counts[word] ?? 0) + 1;
}
console.log(counts.apple);                     // 2
console.log(typeof counts.constructor);        // string! Every object inherits a "constructor"

const map = new Map();
for (const word of ["apple", "constructor", "apple"]) {
  map.set(word, (map.get(word) ?? 0) + 1);
}
console.log(map.get("apple"), map.get("constructor"));   // 2 1

const seats = new Map();
const ada = { name: "Ada" };
seats.set(ada, "12A");                         // any value can be a key, even an object
seats.set(1, "a number").set("1", "a string"); // 1 and "1" are different keys
console.log(seats.get(ada), seats.get(1), seats.get("1"));
console.log(seats.get({ name: "Ada" }));       // undefined: a different object (J9)
```

```text
2
string
2 1
12A a number a string
undefined
```

| | Object | `Map` |
|---|---|---|
| Best for | one thing with known fields: `{ name, email }` | many entries, with keys that come from data |
| Keys | text (and symbols) | anything |
| Built-in names | inherits `constructor`, `toString`... | none |
| How many? | `Object.keys(o).length` | `map.size` |
| Order | as added, but number-like keys come first | as added |
| JSON | works directly | convert it: `JSON.stringify([...map])` |

The rule of thumb: if you'd write the keys in your code, use an object. If they come from a person or a file, use a `Map`.

`Map` and `Object` can both group a list. `Map.groupBy` allows any kind of key:

```js run
const plants = [
  { name: "Basil", height: 40 }, { name: "Mint", height: 60 }, { name: "Thyme", height: 20 },
];
const byTall = Map.groupBy(plants, plant => plant.height >= 40);
console.log(byTall.get(true).map(p => p.name));

console.log(Object.fromEntries(new Map([["a", 1], ["b", 2]])));     // Map to object
console.log(new Map(Object.entries({ a: 1, b: 2 })).get("b"));      // object to Map
```

```text
["Basil", "Mint"]
{ a: 1, b: 2 }
2
```

> [!NOTE]
> Counting needs `map.get(key) ?? 0` because a new key has no value yet. Browsers have a shortcut since early 2026, `map.getOrInsert(key, 0)`, which adds the value if the key is missing and returns what's there. Node.js 22 doesn't have it, so this course uses `??`.

## `Set`

A `Set` holds values, each at most once:

```js run
const tags = new Set(["herb", "shade", "herb"]);
tags.add("shade");                             // already there: nothing changes
tags.add("edible");
console.log(tags.size, tags.has("herb"));      // 3 true
console.log([...tags]);

const unique = [...new Set([3, 1, 3, 2, 1])];  // the usual way to remove duplicates
console.log(unique);

const spring = new Set(["Pea", "Kale", "Leek"]);
const autumn = new Set(["Kale", "Leek", "Garlic"]);
console.log([...spring.intersection(autumn)]);         // in both
console.log([...spring.difference(autumn)]);           // only in spring
console.log([...spring.union(autumn)]);                // in either
console.log(new Set(["Kale"]).isSubsetOf(spring));     // true
```

```text
3 true
["herb", "shade", "edible"]
[3, 1, 2]
["Kale", "Leek"]
["Pea"]
["Pea", "Kale", "Leek", "Garlic"]
true
```

`has` is the reason to reach for a `Set`. `array.includes(x)` reads the array from the start each time; `set.has(x)` goes straight to the answer however big the set is:

```js run
const items = Array.from({ length: 20_000 }, (_, i) => `item ${i}`);
const lookups = items.toReversed();

let start = performance.now();
let found = lookups.filter(x => items.includes(x)).length;
const withArray = performance.now() - start;

start = performance.now();
const set = new Set(items);
found = lookups.filter(x => set.has(x)).length;
const withSet = performance.now() - start;

console.log(found, "found. The Set was over 20 times faster:", withArray > withSet * 20);
// wait 3000
```

```text
20000 found. The Set was over 20 times faster: true
```

For ten items it makes no difference. For thousands of lookups it's the difference between instant and a frozen page.

## How `for...of` works

`for...of` works on arrays, strings, `Map`s, `Set`s and lists of page elements. It can, because they all follow the same small agreement, the **iteration protocol**:

1. An **iterable** has a method named `[Symbol.iterator]`, which returns an **iterator**.
2. An iterator has a `next()` method. Each call returns `{ value, done }`.
3. When `done` is `true`, there's nothing left.

You can do by hand what `for...of` does for you:

```js run
const letters = ["a", "b"];
const iterator = letters[Symbol.iterator]();
console.log(iterator.next());
console.log(iterator.next());
console.log(iterator.next());

// Anything that follows the agreement works with for...of, spread and destructuring.
const countdown = {
  from: 3,
  [Symbol.iterator]() {
    let n = this.from;
    return { next: () => (n > 0 ? { value: n--, done: false } : { value: undefined, done: true }) };
  },
};
console.log([...countdown]);
const [first, second] = countdown;
console.log(first, second, Math.max(...countdown));
```

```text
{ value: "a", done: false }
{ value: "b", done: false }
{ value: undefined, done: true }
[3, 2, 1]
3 2 3
```

A `Symbol` is a value that's guaranteed to be unique. `Symbol.iterator` is one that the language itself knows, so it can't clash with a property of yours.

Plain objects aren't iterable. Use `Object.entries(obj)`, which gives an array of pairs.

## Generators

Writing `next()` by hand is fiddly. A **generator** writes it for you. It's a function with a `*`, and each `yield` hands out one value and **pauses** the function there until the next one is asked for:

```js run
function* steps() {
  console.log("(started)");
  yield "dig";
  console.log("(carried on)");
  yield "plant";
  yield "water";
}

const job = steps();                           // nothing has run yet
console.log("made the generator");
console.log(job.next().value);
console.log(job.next().value);
console.log(...job);                           // the rest
console.log(...job);                           // nothing: a generator runs only once

function* countdown(from) {                    // the object from before, in three lines
  for (let n = from; n > 0; n--) yield n;
}
console.log([...countdown(3)]);
```

```text
made the generator
(started)
dig
(carried on)
plant
water

[3, 2, 1]
```

- Calling a generator function doesn't run it. It returns an iterator, which is also iterable.
- All its variables are kept while it's paused, like a closure (J19).
- It can be used **once**. To start again, call the function again.

## Lazy sequences

Because a generator only runs when asked, it can describe something endless, and you take what you need:

```js run
function* ids(prefix) {
  for (let n = 1; ; n++) yield `${prefix}-${n}`;       // never ends, and that's fine
}
console.log([...ids("job").take(3)]);

let checked = 0;
function* numbers(limit) {
  for (let n = 1; n <= limit; n++) { checked += 1; yield n; }
}

const firstThree = numbers(1_000_000)
  .filter(n => n % 7 === 0)
  .map(n => n * n)
  .take(3)
  .toArray();
console.log(firstThree, "after checking", checked);
```

```text
["job-1", "job-2", "job-3"]
[49, 196, 441] after checking 21
```

`take`, `drop`, `filter`, `map` and `toArray` here are **iterator helpers**, which all current browsers and Node.js 22 have. They look like the array methods, but each value goes through the whole chain before the next one is made. The array version would build a million numbers, then filter them all, to keep three. This one stopped after 21.

> [!PITFALL]
> `[...ids("job")]` without `take` never finishes, and freezes the page. An endless generator needs something that stops: `take`, or a `break` in the loop.

## `WeakMap`

Sometimes you want to note something about an object you don't own, such as a page element. A `Map` works, but it keeps every key alive: remove the element from the page, and the `Map` still holds it, so its memory is never freed. A `WeakMap` doesn't hold on:

```js run
const clicks = new WeakMap();                  // element -> how often it was clicked

function track(element) {
  clicks.set(element, (clicks.get(element) ?? 0) + 1);
  return clicks.get(element);
}

const button = document.createElement("button");
track(button);
console.log(track(button));                    // 2
console.log(clicks.size, typeof clicks[Symbol.iterator]);   // undefined undefined
```

When nothing else uses the button, its entry goes too. The price is that you can't count or loop over a `WeakMap`, because entries can vanish at any moment, and keys must be objects. You won't need it often. Before `#private` fields (J20), it was also the way to hide data belonging to an object, and you may meet that in older code.

## Practice

**1. Map or object?** Choose for each: a) one customer's name and address, b) how many times each visitor's search was made, c) which page element belongs to which todo.

:::answer
a) An object: the fields are known. b) A `Map`: the keys come from people, and someone will search for "constructor". c) A `Map` or `WeakMap`: the keys are objects.
:::

**2. Missing guests.** Given an array of people invited and an array who replied, list who hasn't replied, and anyone who replied without an invitation.

:::solution
```js run
const invited = new Set(["Ada", "Lin", "Sam", "Omar"]);
const replied = new Set(["Lin", "Omar", "Zoe"]);

console.log("No reply:", [...invited.difference(replied)]);
console.log("Not invited:", [...replied.difference(invited)]);
```
:::

**3. Chunks.** Write a generator `chunks(items, size)` that yields arrays of up to `size` items. It should work on any iterable, not only arrays.

:::solution
```js run
function* chunks(items, size) {
  let chunk = [];
  for (const item of items) {
    chunk.push(item);
    if (chunk.length === size) {
      yield chunk;
      chunk = [];
    }
  }
  if (chunk.length > 0) yield chunk;           // what's left over
}

console.log([...chunks([1, 2, 3, 4, 5], 2)]);
console.log([...chunks(new Set("aabbc"), 2)]);  // a string is iterable, and so is a Set
```
:::

## Project: Word frequency analyzer

> [!PROJECT]
> In `~/CodingLab/javascript/j25/`, build a page that analyses pasted text:
> 1. `words(text)`: a generator that yields each word in lower case. "Don't" is one word, accents are kept, and digits and punctuation aren't words.
> 2. `countWords(words, ignore)`: a `Map` from word to count, skipping the words in the `ignore` set.
> 3. A ranking, most frequent first, with ties in alphabetical order.
> 4. `pages(items, size)`: a generator, used by a "Show more" button that adds ten words at a time until there are none left.
> 5. Show the number of words, the number of different words, and a tick box to ignore common words such as "the" and "and".

:::hint
To find words, use `text.matchAll(/\p{L}+(?:['’]\p{L}+)*/gu)`: `\p{L}` means "any letter in any language", and the second part allows an apostrophe followed by more letters. J26 explains patterns in full. `matchAll` gives an iterator, so the words are found one at a time.
:::

:::hint
Keep the paging generator in a variable outside the click handler. Each click calls `next()` on it. To know whether to hide the button, compare how many rows are shown with how many there are.
:::

:::solution Project solution
```html run
<style>
  .words { font-family: system-ui, sans-serif; max-width: 36rem; color: #1e293b; }
  .words textarea { width: 100%; box-sizing: border-box; height: 8rem; font: inherit; border: 1px solid #64748b; }
  .words button { font: inherit; padding: 0.4rem 1rem; border: 1px solid #0c4f75; border-radius: 0.25rem; background: #0c4f75; color: white; }
  .words table { border-collapse: collapse; width: 100%; margin-block: 1rem; }
  .words th, .words td { text-align: start; padding: 0.3rem 0.5rem; border-block-end: 1px solid #cbd5e1; overflow-wrap: anywhere; }
  .words meter { width: 100%; }
</style>
<section class="words">
  <h1>Word counter</h1>
  <form id="form">
    <label for="text">Text</label>
    <textarea id="text">The garden was quiet. The bees had gone, and the light was going; even the wind didn't stir the leaves. "Don't wait," said Ada, "the garden won't."</textarea>
    <p><label><input type="checkbox" id="ignore" checked> Ignore common words</label> <button>Count</button></p>
  </form>
  <p id="summary" role="status"></p>
  <table hidden>
    <thead><tr><th scope="col">Word</th><th scope="col">Times</th><th scope="col">Compared with the top word</th></tr></thead>
    <tbody></tbody>
  </table>
  <button type="button" id="more" hidden>Show more</button>
</section>
<script>
  // ----- logic: no DOM -----
  const COMMON = new Set("a an and are as at be but by for from had has have he her his i in is it its of on or said she that the they this to was were with you".split(" "));

  function* words(text) {
    for (const [word] of text.matchAll(/\p{L}+(?:['’]\p{L}+)*/gu)) {
      yield word.toLowerCase().replaceAll("’", "'");      // curly and straight apostrophes count as the same
    }
  }

  function countWords(source, ignore = new Set()) {
    const counts = new Map();
    for (const word of source) {
      if (!ignore.has(word)) counts.set(word, (counts.get(word) ?? 0) + 1);
    }
    return counts;
  }

  const ranked = counts => [...counts].toSorted(([wordA, a], [wordB, b]) => b - a || wordA.localeCompare(wordB));

  function* pages(items, size) {
    for (let start = 0; start < items.length; start += size) yield items.slice(start, start + size);
  }

  // ----- page -----
  const $ = selector => document.querySelector(selector);
  const rows = $("tbody");
  let ranking = [];
  let paging = pages([], 10);

  function showMore() {
    const { value: page = [] } = paging.next();
    for (const [word, count] of page) {
      const row = rows.insertRow();
      const meter = document.createElement("meter");
      meter.max = ranking[0][1];
      meter.value = count;
      meter.setAttribute("aria-label", `${word}: ${count}`);
      row.append(Object.assign(document.createElement("th"), { scope: "row", textContent: word }));
      row.insertCell().textContent = count;
      row.insertCell().append(meter);
    }
    $("table").hidden = ranking.length === 0;
    $("#more").hidden = rows.rows.length === ranking.length;
  }

  $("#form").addEventListener("submit", event => {
    event.preventDefault();
    const text = $("#text").value;
    ranking = ranked(countWords(words(text), $("#ignore").checked ? COMMON : undefined));
    paging = pages(ranking, 10);
    rows.replaceChildren();
    const total = ranking.reduce((sum, [, count]) => sum + count, 0);
    $("#summary").textContent = `${total} words counted, ${ranking.length} different.`;
    showMore();
  });

  $("#more").addEventListener("click", () => {
    const firstNew = rows.rows.length;
    showMore();
    if ($("#more").hidden) {                              // the button had focus and has gone
      const cell = rows.rows[firstNew].cells[0];
      cell.tabIndex = -1;
      cell.focus();
    }
  });

  // ----- checks -----
  console.log([...words("Don't stop: café, 24 Don’t—STOP!")]);
  const counts = countWords(words("b a constructor b c a"), new Set(["c"]));
  console.log(counts, ranked(counts).map(([word]) => word));
  console.log([...pages([1, 2, 3, 4, 5], 2)], [...pages([], 2)]);
  console.log(countWords(words("")).size);
</script>
```

The checks print:

```text
["don't", "stop", "café", "don't", "stop"]
Map(3) {"b" => 2, "a" => 2, "constructor" => 1} ["a", "b", "constructor"]
[[1, 2], [3, 4], [5]] []
0
```

- `words` hands its words to `countWords` one at a time, so the whole list never exists in memory. In Chrome, half a million words took under half a second, including drawing the first page of the table.
- `ranked` spreads the `Map` into an array of pairs, because a `Map` can't be sorted.
- The click handler only calls `paging.next()`. The generator remembers where it was.

Checked in Chrome: the sample text gave 16 words, 15 of them different, with "garden" first. "Show more" added the last five and hid itself, and focus moved to the first new row instead of being lost. Empty text gave "0 words counted, 0 different." and no table. axe found no problems, and nothing scrolled sideways at 320px wide.
:::

> [!CHALLENGE]
> Compare two texts. Add a second box and use the set methods to show the words used only in the first, only in the second, and in both. Then find the most common *pairs* of words with a generator `pairs(words)` that yields each word joined to the one before it.

## Quick reference

| You want | Write |
|---|---|
| A lookup table | `const m = new Map(); m.set(k, v); m.get(k); m.has(k); m.delete(k)` |
| Count things | `m.set(k, (m.get(k) ?? 0) + 1)` |
| Loop over a Map | `for (const [key, value] of m)` |
| Sort a Map | `[...m].toSorted((a, b) => b[1] - a[1])` |
| Remove duplicates | `[...new Set(list)]` |
| Compare sets | `a.intersection(b)`, `a.difference(b)`, `a.union(b)`, `a.isSubsetOf(b)` |
| Group a list | `Map.groupBy(list, x => key)` |
| A sequence | `function* name() { yield value; }` |
| Part of a sequence | `sequence.drop(10).take(10).toArray()` |
| Notes about objects | `new WeakMap()` |

## Self-check

**1.** Why is a `Map` safer than an object for counting words from a text?

:::answer
An object inherits names such as `constructor`, so a word with that name finds something that isn't a count. A `Map` starts out empty.
:::

**2.** Why is `set.has(x)` better than `array.includes(x)` for many lookups?

:::answer
`includes` reads through the array each time, so it slows down as the array grows. `has` goes straight to the answer.
:::

**3.** What makes a value work with `for...of`?

:::answer
A `[Symbol.iterator]` method that returns an iterator: an object whose `next()` returns `{ value, done }`.
:::

**4.** When does the code inside a generator run?

:::answer
Only when a value is asked for. It runs up to the next `yield`, then pauses there with its variables kept.
:::

**5.** You spread a generator twice and the second time it's empty. Why?

:::answer
A generator can be used only once. Call the generator function again to get a fresh one.
:::

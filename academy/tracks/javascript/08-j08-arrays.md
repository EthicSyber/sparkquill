---
title: "J8: Arrays and array methods"
group: "Part 1: Language foundations"
summary: Creating and changing arrays, mutating vs non-mutating methods, map, filter, reduce, find, some, every, sort, spread and destructuring.
decks: [web-dev]
---
## What you'll learn

- Creating arrays, reading items with `[i]` and `at()`, and `length`
- Adding and removing items: `push`, `pop`, `shift`, `unshift` and `splice`
- Which methods change the array (**mutate**) and which return a copy
- Searching: `includes`, `indexOf`, `find`, `findIndex`, `some` and `every`
- The big three: `map`, `filter` and `reduce`, plus `forEach` and `flatMap`
- Sorting numbers and objects correctly
- Spread, destructuring and `Array.from`
- Shallow and deep copies, and `structuredClone`

## Creating and reading arrays

An array is an ordered list of values. The values can be of any type, even mixed, though in practice an array usually holds one kind of thing:

```js run
const fruits = ["apple", "banana", "cherry"];
const empty = [];
const mixed = [1, "two", true, null, [5, 6]];

console.log(fruits.length, empty.length, mixed.length);   // 3 0 5
console.log(fruits[0], fruits.at(-1));                    // apple cherry
console.log(fruits[5]);                                   // undefined: no error
console.log(mixed[4][1]);                                 // 6: an array inside an array

fruits[1] = "blueberry";          // replace an item
console.log(fruits);
console.log(Array.isArray(fruits), typeof fruits);        // true object
```

`typeof` says `"object"` for arrays, so check with `Array.isArray`. And `const` doesn't stop you changing the items: it only stops the name `fruits` from pointing at a different array (J2).

To make an array of a given length, use `Array.from`:

```js run
console.log(Array.from({ length: 5 }, (_, i) => i + 1));    // [1, 2, 3, 4, 5]
console.log(Array.from({ length: 3 }, () => 0));            // [0, 0, 0]
console.log(Array.from("hey"));                              // ["h", "e", "y"]
console.log(Array.from(new Set([3, 1, 3, 2, 1])));           // [3, 1, 2]: duplicates removed
```

`Array.from` takes anything list-like and an optional function to fill each position. The `_` is a common name for a parameter you don't use (here, the item, which is `undefined`).

## Adding and removing items

```js run
const queue = ["Ada", "Lin"];
queue.push("Sam");           // add to the end
queue.unshift("Kai");        // add to the start
console.log(queue);          // ["Kai", "Ada", "Lin", "Sam"]

console.log(queue.pop());    // Sam: removed from the end
console.log(queue.shift());  // Kai: removed from the start
console.log(queue);          // ["Ada", "Lin"]

const letters = ["a", "b", "c", "d", "e"];
const removed = letters.splice(1, 2);          // at position 1, remove 2
console.log(removed, letters);                 // ["b", "c"] ["a", "d", "e"]
letters.splice(1, 0, "X", "Y");                // at position 1, remove 0, insert two
console.log(letters);                          // ["a", "X", "Y", "d", "e"]
```

`splice(start, deleteCount, ...newItems)` is the all-purpose tool: it removes, inserts or replaces anywhere, and returns what it removed.

## Mutating versus copying

Some methods **change the array in place**; others leave it alone and **return a new one**. Mixing them up is one of the most common sources of bugs:

```js run
const scores = [40, 100, 1, 5, 25];

const sorted = scores.toSorted((a, b) => a - b);   // a sorted copy
console.log(sorted, scores);                       // [1, 5, 25, 40, 100] [40, 100, 1, 5, 25]

const result = scores.sort((a, b) => a - b);       // sorts scores itself...
console.log(scores, result === scores);            // [1, 5, 25, 40, 100] true: ...and returns the same array

const prices = [10, 20, 30];
const updated = prices.with(1, 25);                // a copy with one item changed
console.log(prices, updated);                      // [10, 20, 30] [10, 25, 30]
console.log(prices.slice(1), prices.toReversed()); // [20, 30] [30, 20, 10]
```

| Changes the array | Returns a new array instead |
|---|---|
| `push`, `pop`, `shift`, `unshift` | `[...arr, x]`, `arr.slice(1)` |
| `splice(i, n, …)` | `toSpliced(i, n, …)` |
| `sort(fn)` | `toSorted(fn)` |
| `reverse()` | `toReversed()` |
| `arr[i] = x` | `with(i, x)` |
| `fill`, `copyWithin` | `map`, `filter`, `concat`, `slice` |

> [!PITFALL]
> `sort` and `reverse` both change the array **and** return it, so `const sorted = scores.sort()` looks like it made a copy, but `scores` is now sorted too. When other code still uses the original order (the order things were added, say), sort a copy with `toSorted`.

## Searching

```js run
const tags = ["js", "css", "html", "css"];
console.log(tags.includes("css"), tags.indexOf("css"), tags.lastIndexOf("css"), tags.indexOf("py"));
// true 1 3 -1

const users = [
  { name: "Ada", age: 36, admin: true },
  { name: "Lin", age: 17, admin: false },
  { name: "Sam", age: 52, admin: false },
];
console.log(users.find((u) => u.age > 40));          // { name: "Sam", age: 52, admin: false }
console.log(users.findIndex((u) => u.name === "Lin")); // 1
console.log(users.find((u) => u.age > 99));          // undefined: nothing matched
console.log(users.some((u) => u.admin));             // true: at least one
console.log(users.every((u) => u.age >= 18));        // false: not all
```

- `includes` and `indexOf` compare with `===`, so they find numbers and strings but not "the object whose name is Lin". For that, give `find` or `findIndex` a test function.
- `find` returns the first matching **item** (or `undefined`); `findIndex` returns its **position** (or `-1`). `findLast` and `findLastIndex` search from the end.
- `some` asks "does any item pass?"; `every` asks "do all pass?". Both stop as soon as they know the answer.

## map, filter and reduce

These three replace most of the loops you'd otherwise write. Each takes a function and calls it with every item:

```js run
const prices = [4.5, 12, 7.25, 30];

// map: transform each item; the new array has the same length
const forTwo = prices.map((p) => p * 2);
console.log(forTwo);                         // [9, 24, 14.5, 60]

// filter: keep the items that pass a test
const cheap = prices.filter((p) => p < 10);
console.log(cheap);                          // [4.5, 7.25]

// reduce: combine all items into one value
const total = prices.reduce((sum, p) => sum + p, 0);
console.log(total);                          // 53.75

// chain them: two of each cheap item, in total
console.log(prices.filter((p) => p < 10).map((p) => p * 2).reduce((sum, p) => sum + p, 0));   // 23.5
```

`reduce(fn, start)` walks the array carrying an **accumulator**: it begins as `start`, and on each step becomes whatever `fn(accumulator, item)` returns. Here's what happens step by step:

```js run
const total = [4.5, 12, 7.25, 30].reduce((sum, p) => {
  console.log(`sum ${sum} + ${p} = ${sum + p}`);
  return sum + p;
}, 0);
```

The accumulator can be anything, not just a number. Here it's an object that counts words:

```js run
const words = "the cat and the hat and the bat".split(" ");
const counts = words.reduce((acc, word) => {
  acc[word] = (acc[word] ?? 0) + 1;
  return acc;
}, {});
console.log(counts);           // { the: 3, cat: 1, and: 2, hat: 1, bat: 1 }
```

> [!TIP]
> Always give `reduce` a start value. Without one it starts with the first item, which works for a sum, but throws a `TypeError` on an empty array and gives odd results when the accumulator should be a different type from the items.

### The callback's other arguments

Every one of these methods calls your function with three arguments: the item, its **index** and the whole array. You'll mostly use the first, sometimes the second:

```js run
const podium = ["Ada", "Lin", "Sam"].map((name, i) => `${i + 1}. ${name}`);
console.log(podium.join("  "));          // 1. Ada  2. Lin  3. Sam

console.log(["1", "2", "3"].map(Number));          // [1, 2, 3]
console.log(["1", "2", "3"].map(parseInt));        // [1, NaN, NaN]
```

`map(Number)` works, but `map(parseInt)` doesn't: `parseInt` takes a second argument (the number base), and `map` passes the index there, so it calls `parseInt("2", 1)` and `parseInt("3", 2)`. When in doubt, write the arrow out: `map((s) => parseInt(s, 10))`.

### forEach, flat and flatMap

```js run
["a", "b"].forEach((letter, i) => console.log(i, letter));   // for side effects; returns undefined

const nested = [[1, 2], [3], [4, [5, 6]]];
console.log(nested.flat());         // [1, 2, 3, 4, [5, 6]]: one level
console.log(nested.flat(Infinity)); // [1, 2, 3, 4, 5, 6]

const sentences = ["hello world", "good morning"];
console.log(sentences.flatMap((s) => s.split(" ")));   // ["hello", "world", "good", "morning"]
```

`forEach` is a loop in method form: use it for side effects such as printing. It can't be stopped with `break`, and it returns nothing, so if you're building a new array, use `map` or `filter` instead. Many people simply use `for…of` for side effects.

## Sorting properly

`sort()` with no compare function converts items to **strings** and sorts those, which is wrong for numbers:

```js run
console.log([10, 9, 1, 100].toSorted());                    // [1, 10, 100, 9]
console.log([10, 9, 1, 100].toSorted((a, b) => a - b));     // [1, 9, 10, 100]
console.log([10, 9, 1, 100].toSorted((a, b) => b - a));     // [100, 10, 9, 1]
```

The compare function gets two items and returns a negative number if `a` should come first, positive if `b` should, and `0` if it doesn't matter. `a - b` does exactly that for numbers.

To sort objects, compare a property. To break ties, compare a second property when the first is equal:

```js run
const players = [
  { name: "Sam", score: 90 },
  { name: "ada", score: 75 },
  { name: "Lin", score: 90 },
  { name: "Kai", score: 60 },
];
const ranked = players.toSorted((a, b) => b.score - a.score || a.name.localeCompare(b.name));
console.log(ranked.map((p) => `${p.name} ${p.score}`).join(", "));
// Lin 90, Sam 90, ada 75, Kai 60
```

`b.score - a.score` puts the highest score first. When the scores are equal it's `0`, which is falsy, so `||` moves on to compare the names. (Sorting is **stable**: items that compare equal keep their original order.)

## Spread and destructuring

```js run
const a = [1, 2];
const b = [3, 4];
console.log([...a, ...b], [0, ...a, 99]);   // [1, 2, 3, 4] [0, 1, 2, 99]: join and insert
const copy = [...a];                        // a new array with the same items
copy.push(3);
console.log(a, copy);                       // [1, 2] [1, 2, 3]

const [first, second, ...others] = ["gold", "silver", "bronze", "fourth", "fifth"];
console.log(first, second, others);         // gold silver ["bronze", "fourth", "fifth"]

const [, , third = "none"] = ["x", "y"];    // skip items; default if missing
console.log(third);                         // none

let left = "L";
let right = "R";
[left, right] = [right, left];              // swap two variables
console.log(left, right);                   // R L
```

## Shallow and deep copies

`[...arr]` and `slice()` make a **shallow** copy: a new array, but any objects inside are shared, not copied. `structuredClone` makes a **deep** copy:

```js run
const team = [{ name: "Ada", points: 1 }];

const shallow = [...team];
shallow[0].points = 99;                 // changes the shared object
console.log(team[0].points);            // 99: the original changed too!

const deep = structuredClone(team);
deep[0].points = 0;
console.log(team[0].points, deep[0].points);   // 99 0: separate objects
```

For an array of numbers or strings, a shallow copy is all you need. When the array holds objects you intend to change, either deep-copy it, or (better) build changed copies of just the objects you change, which J9 shows.

## Practice

**1.** Predict, then run:

```js run
const n = [3, 1, 2];
const m = n;
m.push(4);
const s = n.toSorted();
console.log(n, s, n.length);
console.log([1, 2, 3, 4].filter((x) => x % 2).map((x) => x * 10));
console.log([].reduce((a, b) => a + b, 0), [5].some((x) => x > 9), [].every((x) => x > 9));
```

:::answer
`[3, 1, 2, 4] [1, 2, 3, 4] 4`: `m` is the same array as `n`, not a copy, so `push` changes both, while `toSorted` makes a new one. Then `[10, 30]`: `x % 2` is `1` (truthy) for odd numbers. Finally `0 false true`: `every` on an empty array is `true`, because no item fails the test.
:::

**2.** Write `unique(words)` that removes duplicates, ignoring case, but keeps the first spelling and the original order: `unique(["Apple", "pear", "apple", "PEAR", "fig"])` gives `["Apple", "pear", "fig"]`.

:::hint
Use `filter` with the index: keep a word if it's the first position where its lower-case form appears. `findIndex` can find that first position.
:::

:::solution
```js run
function unique(words) {
  return words.filter((word, i) =>
    words.findIndex((w) => w.toLowerCase() === word.toLowerCase()) === i);
}
console.log(unique(["Apple", "pear", "apple", "PEAR", "fig"]));
```

```text
["Apple", "pear", "fig"]
```

That searches the array once per word, which is fine for hundreds of words but slow for millions. J25's `Set` remembers what it has seen, so each check is instant.
:::

**3.** Given a list of orders, use array methods (no loops) to find: the total revenue, the best-selling product by quantity, and the customers who spent over $50, sorted A to Z.

```js
const orders = [
  { customer: "Lin", product: "tea", qty: 3, price: 4 },
  { customer: "Ada", product: "coffee", qty: 10, price: 6 },
  { customer: "Sam", product: "tea", qty: 12, price: 4 },
  { customer: "Lin", product: "cake", qty: 2, price: 22 },
  { customer: "Kai", product: "coffee", qty: 1, price: 6 },
];
```

:::hint
For the best seller, `reduce` the orders into an object of totals per product, then turn it into pairs with `Object.entries(totals)` (J9) and sort them.
:::

:::solution
```js run
const orders = [
  { customer: "Lin", product: "tea", qty: 3, price: 4 },
  { customer: "Ada", product: "coffee", qty: 10, price: 6 },
  { customer: "Sam", product: "tea", qty: 12, price: 4 },
  { customer: "Lin", product: "cake", qty: 2, price: 22 },
  { customer: "Kai", product: "coffee", qty: 1, price: 6 },
];

const revenue = orders.reduce((sum, o) => sum + o.qty * o.price, 0);

const qtyByProduct = orders.reduce((acc, o) => {
  acc[o.product] = (acc[o.product] ?? 0) + o.qty;
  return acc;
}, {});
const [bestProduct, bestQty] = Object.entries(qtyByProduct).toSorted((a, b) => b[1] - a[1])[0];

const spentBy = orders.reduce((acc, o) => {
  acc[o.customer] = (acc[o.customer] ?? 0) + o.qty * o.price;
  return acc;
}, {});
const bigSpenders = Object.keys(spentBy).filter((c) => spentBy[c] > 50).toSorted();

console.log(revenue, qtyByProduct);
console.log(bestProduct, bestQty, bigSpenders);
```

```text
170 { tea: 15, coffee: 11, cake: 2 }
tea 15 ["Ada", "Lin"]
```

Lin's two orders (12 + 44 = 56) take her over $50 only when added together, which is why you total per customer before filtering.
:::

## Project: Grade book

> [!PROJECT]
> Store a class's marks as an array of students, each with a name and an array of scores out of 100. Using array methods instead of loops, produce a report:
>
> - each student's average (one decimal place), letter grade (A 90+, B 80+, C 70+, D 60+, else F) and best score
> - the class average, and the top student (ties broken alphabetically)
> - how many students got each grade
> - students who have a score under 50 on any test, as a "needs support" list
>
> Show it as a table in the page, sorted by average, highest first, and print the report in the console too. Students with no scores yet should appear with a dash instead of crashing the maths.

:::hint
Write small helpers first: `average(scores)` (return `null` for an empty array), and `letter(avg)` using a list of `[minimum, letter]` pairs and `find`.
:::

:::hint
Turn the students into report rows with one `map`, then do everything else (sorting, counting, filtering) on the rows. Filter out the `null` averages before working out the class average.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    table { border-collapse: collapse; }
    th, td { border: 1px solid #ccc; padding: 4px 10px; text-align: left; }
    td.num { text-align: right; font-variant-numeric: tabular-nums; }
    caption { font-weight: 600; text-align: left; margin-bottom: 6px; }
  </style>
</head>
<body>
  <table>
    <caption>Grade book</caption>
    <thead><tr><th scope="col">Student</th><th scope="col">Average</th><th scope="col">Grade</th><th scope="col">Best</th></tr></thead>
    <tbody id="rows"></tbody>
  </table>
  <p id="summary"></p>

  <script>
    const students = [
      { name: "Ada", scores: [92, 88, 95, 100] },
      { name: "Lin", scores: [75, 64, 81, 70] },
      { name: "Sam", scores: [58, 45, 72, 61] },
      { name: "Kai", scores: [88, 97, 91, 96] },
      { name: "Mira", scores: [81, 79, 85, 88] },
      { name: "Noor", scores: [] },
    ];

    const GRADES = [[90, "A"], [80, "B"], [70, "C"], [60, "D"], [0, "F"]];

    const average = (nums) => (nums.length ? nums.reduce((a, b) => a + b, 0) / nums.length : null);
    const letter = (avg) => (avg === null ? "-" : GRADES.find(([min]) => avg >= min)[1]);
    const oneDp = (n) => (n === null ? "-" : n.toFixed(1));

    function buildReport(students) {
      const rows = students.map((s) => {
        const avg = average(s.scores);
        return {
          name: s.name,
          avg,
          grade: letter(avg),
          best: s.scores.length ? Math.max(...s.scores) : null,
          lowest: s.scores.length ? Math.min(...s.scores) : null,
        };
      });

      // Highest average first; ties A to Z; students without scores last.
      rows.sort((a, b) => (b.avg ?? -1) - (a.avg ?? -1) || a.name.localeCompare(b.name));

      const graded = rows.filter((r) => r.avg !== null);
      const classAvg = average(graded.map((r) => r.avg));
      const gradeCounts = graded.reduce((acc, r) => {
        acc[r.grade] = (acc[r.grade] ?? 0) + 1;
        return acc;
      }, {});
      const needsSupport = rows.filter((r) => r.lowest !== null && r.lowest < 50).map((r) => r.name);

      return { rows, classAvg, top: graded[0]?.name ?? "nobody yet", gradeCounts, needsSupport };
    }

    const report = buildReport(students);

    // Console report:
    for (const r of report.rows) {
      console.log(`${r.name.padEnd(5)} ${oneDp(r.avg).padStart(5)}  ${r.grade}  best ${r.best ?? "-"}`);
    }
    console.log(`class average ${oneDp(report.classAvg)}, top student ${report.top}`);
    console.log("grades:", report.gradeCounts);
    console.log("needs support:", report.needsSupport);

    // Page table (DOM comes in J14):
    const tbody = document.getElementById("rows");
    for (const r of report.rows) {
      const tr = tbody.insertRow();
      for (const [value, isNum] of [[r.name, false], [oneDp(r.avg), true], [r.grade, false], [r.best ?? "-", true]]) {
        const td = tr.insertCell();
        td.textContent = value;
        if (isNum) td.className = "num";
      }
    }
    document.getElementById("summary").textContent =
      `Class average ${oneDp(report.classAvg)}. Top student: ${report.top}. ` +
      `Needs support: ${report.needsSupport.join(", ") || "nobody"}.`;
  </script>
</body>
</html>
```

The console prints:

```text
Ada    93.8  A  best 100
Kai    93.0  A  best 97
Mira   83.3  B  best 88
Lin    72.5  C  best 81
Sam    59.0  F  best 72
Noor      -  -  best -
class average 80.3, top student Ada
grades: { A: 2, B: 1, C: 1, F: 1 }
needs support: ["Sam"]
```

Each step is one array method: `map` builds a row per student, `sort` ranks the rows, `filter` drops students with no scores before averaging, `reduce` counts the grades and `filter` with `map` lists who needs support. `average` returns `null` for an empty array instead of dividing by zero (which would give `NaN`), and every later step checks for that `null`, so Noor appears with dashes instead of breaking the report. `GRADES.find(([min]) => avg >= min)` works because the list goes from the highest minimum down: the first band the average reaches is the right one.
:::

> [!CHALLENGE]
> Let teachers drop each student's lowest score before averaging (but only when they have at least three). Then add a "most improved" line: the student whose last score is furthest above their first.

## Quick reference

| Task | Code |
|---|---|
| last item | `arr.at(-1)` |
| add / remove at the end | `arr.push(x)`, `arr.pop()` |
| add / remove at the start | `arr.unshift(x)`, `arr.shift()` |
| remove or insert anywhere | `arr.splice(i, count, ...items)` or the copy `toSpliced` |
| is it in there? | `arr.includes(x)`, `arr.some((x) => …)` |
| first match | `arr.find((x) => …)`, `arr.findIndex((x) => …)` |
| transform each | `arr.map((x) => …)` |
| keep some | `arr.filter((x) => …)` |
| combine into one | `arr.reduce((acc, x) => …, start)` |
| sort numbers (copy) | `arr.toSorted((a, b) => a - b)` |
| sort objects with a tie-break | `(a, b) => b.score - a.score \|\| a.name.localeCompare(b.name)` |
| join arrays | `[...a, ...b]` |
| numbers 1 to n | `Array.from({ length: n }, (_, i) => i + 1)` |
| deep copy | `structuredClone(arr)` |

## Self-check

**Q1.** What's the difference between `arr.sort()` and `arr.toSorted()`?

:::answer
`sort` changes the array itself (and returns it); `toSorted` leaves the array unchanged and returns a sorted copy. Both sort as strings unless you pass a compare function.
:::

**Q2.** Why does `[10, 9, 1].sort()` give `[1, 10, 9]`, and how do you fix it?

:::answer
Without a compare function, items are converted to strings and compared character by character, and `"10"` comes before `"9"`. Pass `(a, b) => a - b`.
:::

**Q3.** When should you use `map`, `filter` and `reduce`?

:::answer
`map` to transform every item into a new array of the same length; `filter` to keep only the items that pass a test; `reduce` to combine all the items into a single value, such as a total or an object of counts.
:::

**Q4.** After `const copy = [...people]; copy[0].name = "X";`, why has `people[0].name` changed too?

:::answer
Spread makes a shallow copy: a new array, but the objects inside are the same objects. Changing one through `copy` changes it for `people` too. Use `structuredClone` for a deep copy, or build a changed copy of the object.
:::

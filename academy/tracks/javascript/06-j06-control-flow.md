---
title: "J6: Decisions and loops"
group: "Part 1: Language foundations"
summary: if/else, switch, for, while, do/while, for...of vs for...in, break and continue, labels.
decks: [web-dev]
---
## What you'll learn

- `if`, `else if` and `else`, and how truthiness decides a condition
- Guard clauses: handling the odd cases first so the main path stays flat
- `switch`, and the fall-through that catches everyone once
- Counting loops with `for`, and condition loops with `while` and `do…while`
- `for…of` for values, `for…in` for keys, and why `for…in` on an array is a trap
- Leaving a loop early with `break`, skipping with `continue`, and labelled loops
- How to avoid (and escape) an infinite loop

## if, else if, else

```js run
const temperature = 17;

if (temperature >= 25) {
  console.log("Shorts weather");
} else if (temperature >= 15) {
  console.log("A light jacket");
} else {
  console.log("Coat and scarf");
}
```

JavaScript checks each condition from the top and runs the **first** block whose condition is true, then skips the rest. Order matters: if the `>= 15` test came first, 30 degrees would also get "A light jacket".

Always use braces `{ }`, even around one line. Without them only the next statement belongs to the `if`, and adding a second line later quietly breaks the logic.

### Truthiness in conditions

A condition doesn't have to be `true` or `false`; any value works, and JavaScript converts it to a boolean (J3). The falsy values are `false`, `0`, `-0`, `0n`, `""`, `null`, `undefined` and `NaN`. Everything else is truthy, including `"0"`, `"false"`, `[]` and `{}`:

```js run
const examples = [["0", 0], ['""', ""], ['"0"', "0"], ['"false"', "false"], ["[]", []], ["{}", {}], ["null", null], ["NaN", NaN], ["-1", -1]];
for (const [label, value] of examples) {
  console.log(label, value ? "truthy" : "falsy");
}
```

That makes some checks pleasantly short, such as `if (name)` for "a name was typed". But be careful when `0` or `""` is a real answer: `if (quantity)` is false for a quantity of zero. Then say what you mean: `if (quantity !== undefined)` or `if (Number.isFinite(quantity))`.

## Guard clauses

When a function has several "this input is no good" cases, deal with them first and `return` early. The main work then sits at the left margin instead of deep inside nested `if`s:

```js run
// Nested: the real work is three levels deep.
function shippingNested(order) {
  if (order) {
    if (order.items > 0) {
      if (order.country === "US") {
        return order.total >= 50 ? 0 : 5;
      } else {
        return 15;
      }
    } else {
      return null;
    }
  } else {
    return null;
  }
}

// Guard clauses: odd cases out first, then the normal path.
function shipping(order) {
  if (!order || order.items === 0) return null;
  if (order.country !== "US") return 15;
  return order.total >= 50 ? 0 : 5;
}

for (const o of [null, { items: 0 }, { items: 2, country: "FR", total: 80 }, { items: 1, country: "US", total: 20 }, { items: 3, country: "US", total: 75 }]) {
  console.log(shippingNested(o), shipping(o));
}
```

Both functions give the same answers; the second is easier to read and to change.

## switch

`switch` compares one value against several cases with `===`:

```js run
function describe(day) {
  switch (day) {
    case "Sat":
    case "Sun":
      return "weekend";
    case "Fri":
      return "almost the weekend";
    default:
      return "a weekday";
  }
}
console.log(describe("Sun"), "|", describe("Fri"), "|", describe("Tue"));
```

Two cases on top of each other (`"Sat"` and `"Sun"`) share one block. `default` runs when nothing matches. Here each case ends with `return`, which leaves the function, and with it the `switch`.

### Fall-through

When a case doesn't `return`, it needs `break`. Without it, JavaScript carries on into the **next** case's code, whether that case matches or not:

```js run
function priceFor(size) {
  let price = 0;
  switch (size) {
    case "small":
      price = 2;
    case "medium":       // forgot the break above!
      price = 3;
      break;
    case "large":
      price = 4;
      break;
  }
  return price;
}
console.log(priceFor("small"), priceFor("medium"), priceFor("large"));   // 3 3 4
```

`"small"` sets the price to 2, falls into the `"medium"` code and gets 3. Every case that doesn't `return` should end with `break`.

> [!TIP]
> When a `switch` only picks a value, an object lookup is often shorter and can't fall through: `const PRICES = { small: 2, medium: 3, large: 4 }; const price = PRICES[size] ?? 0;`. You'll use this pattern a lot from J7 on.

## for loops

The classic `for` loop has three parts: start, keep-going condition, and the step after each pass:

```js run
for (let i = 1; i <= 5; i++) {
  console.log(`${i} × 7 = ${i * 7}`);
}

let line = "";
for (let i = 10; i > 0; i -= 3) line += i + " ";
console.log(line);           // 10 7 4 1
```

1. `let i = 1` runs once, before the loop.
2. `i <= 5` is checked **before every pass**; when it's false, the loop ends.
3. `i++` runs **after** every pass.

Use `let` for the counter. It's a fresh variable inside the loop, so it doesn't leak out or clash with another `i`.

## while and do…while

Use `while` when you don't know in advance how many passes you'll need, only when to stop:

```js run
// How many years until savings double at 5% a year?
let balance = 1000;
let years = 0;
while (balance < 2000) {
  balance *= 1.05;
  years++;
}
console.log(years, balance.toFixed(2));   // 15 2078.93

// Collatz: halve evens, triple-and-add-one odds, until you reach 1.
let n = 27;
let steps = 0;
while (n !== 1) {
  n = n % 2 === 0 ? n / 2 : 3 * n + 1;
  steps++;
}
console.log(`27 reaches 1 after ${steps} steps`);
```

`do…while` checks the condition **after** the body, so the body always runs at least once:

```js run
let roll;
let rolls = 0;
do {
  roll = Math.floor(Math.random() * 6) + 1;
  rolls++;
} while (roll !== 6);
console.log(`Rolled a 6 after ${rolls} roll(s)`);
```

It fits "do something, then decide whether to do it again", such as asking a question until the answer is valid. It's rarer than `while`, but that's when you reach for it.

> [!PITFALL]
> If the condition never becomes false, the loop never ends and the page freezes. Check that every `while` loop changes something its condition depends on. If a preview here does hang, reload the lesson page; in your own browser, close the tab. A safety limit helps while you're developing: `while (n !== 1 && steps < 10_000)`.

## for…of and for…in

`for…of` gives you each **value** of an array, a string or anything else you can step through:

```js run
const colours = ["red", "green", "blue"];
for (const colour of colours) console.log(colour);

for (const ch of "hi!") console.log(ch);

for (const [i, colour] of colours.entries()) console.log(i, colour);   // when you need the index too
```

`for…in` gives you the **keys** (property names) of an object:

```js run
const stock = { apples: 4, pears: 0, plums: 12 };
for (const fruit in stock) {
  console.log(fruit, stock[fruit]);
}
```

### Why for…in on an array is a trap

```js run
const scores = [10, 20, 30];
scores.label = "round 1";      // arrays are objects, so this is allowed

for (const i in scores) console.log(i, typeof i);   // "0" "1" "2" and "label": strings, plus the extra key
for (const s of scores) console.log(s);             // 10 20 30: just the values
```

`for…in` on an array gives you the indexes as **strings**, and any extra property too. Use `for…of` for arrays and strings, and `for…in` (or `Object.entries`, J9) for objects.

| Loop | Gives you | Use it for |
|---|---|---|
| `for (let i = 0; …; i++)` | a counter | counting, stepping by more than 1, going backwards |
| `while (cond)` | nothing; you check | "until something happens" |
| `do { } while (cond)` | nothing; runs once first | "at least once, then maybe again" |
| `for (const x of list)` | each value | arrays, strings, Maps, Sets |
| `for (const k in obj)` | each key | plain objects |

## break, continue and labels

`break` leaves the loop at once. `continue` skips the rest of this pass and goes on to the next:

```js run
const readings = [12, 15, -1, 14, 999, 13];
let total = 0;
let count = 0;
for (const r of readings) {
  if (r < 0) continue;        // a faulty reading: skip it
  if (r === 999) break;       // 999 marks the end of the data
  total += r;
  count++;
}
console.log(count, total / count);   // 3 13.666666666666666
```

In nested loops, `break` leaves only the **innermost** loop. A **label** names an outer loop so you can leave it from inside:

```js run
const grid = [
  [1, 4, 7],
  [2, 9, 3],
  [8, 5, 6],
];
let found = null;
search: for (const [row, cells] of grid.entries()) {
  for (const [col, value] of cells.entries()) {
    if (value === 9) {
      found = { row, col };
      break search;           // leaves both loops
    }
  }
}
console.log(found);           // { row: 1, col: 1 }
```

Labels are rare; often the clearer fix is to put the loops in a function and `return` from it. But they're the right tool when you meet a search like this one.

## Practice

**1.** Predict, then run:

```js run
let out = "";
for (let i = 0; i < 10; i++) {
  if (i % 2 === 0) continue;
  if (i > 7) break;
  out += i;
}
console.log(out);

let k = 5;
while (k > 5) k--;
do { k--; } while (k > 5);
console.log(k);
```

:::answer
`1357`: even numbers are skipped, and the loop stops at 9, which is greater than 7. Then `4`: the `while` loop never runs because `5 > 5` is false, but the `do…while` body runs once, before its check.
:::

**2.** FizzBuzz: print the numbers 1 to 15, but `Fizz` for multiples of 3, `Buzz` for multiples of 5 and `FizzBuzz` for multiples of both. Put them on one line, separated by spaces.

:::hint
Test "multiple of both" first (or of 15). If you test 3 first, 15 never reaches the `FizzBuzz` case.
:::

:::solution
```js run
const words = [];
for (let n = 1; n <= 15; n++) {
  if (n % 15 === 0) words.push("FizzBuzz");
  else if (n % 3 === 0) words.push("Fizz");
  else if (n % 5 === 0) words.push("Buzz");
  else words.push(n);
}
console.log(words.join(" "));
```

```text
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
```
:::

**3.** Write `isPrime(n)` and use it to list the primes below 50. Stop checking divisors as soon as you find one, and don't check beyond the square root of `n`.

:::hint
A number below 2 isn't prime. Try divisors `d` from 2 while `d * d <= n`; if `n % d === 0`, it's not prime, so return `false` straight away.
:::

:::solution
```js run
function isPrime(n) {
  if (!Number.isInteger(n) || n < 2) return false;
  for (let d = 2; d * d <= n; d++) {
    if (n % d === 0) return false;
  }
  return true;
}
const primes = [];
for (let n = 0; n < 50; n++) if (isPrime(n)) primes.push(n);
console.log(primes.join(" "));
```

```text
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47
```

If `n` had a divisor bigger than its square root, it would also have one smaller, which the loop would already have found. That cuts the work for a number near a million from a million tries to a thousand.
:::

## Project: Number guessing game

> [!PROJECT]
> Build a guessing game in the page: the computer picks a whole number from 1 to 100, and the player types guesses into a box. After each guess, say "Too high", "Too low" or "Correct!", and count the guesses. Reject anything that isn't a whole number from 1 to 100 without counting it. Allow at most 7 guesses, show the number when the player runs out, and offer a "New game" button.

:::hint
Keep the game in a few variables: `secret`, `guesses` and `over`. A `checkGuess(text)` function can use guard clauses: game over? not a whole number? out of range? Then compare.
:::

:::hint
`Math.floor(Math.random() * 100) + 1` gives a whole number from 1 to 100. `Number("42")` is `42`, and `Number.isInteger` rejects `"4.5"`, `"abc"` (which is `NaN`) and the empty box (but check for `""` yourself first, because `Number("")` is `0`).
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    input, button { font: inherit; padding: 6px 8px; }
    input { width: 6rem; }
    #feedback { font-weight: 600; margin-top: 12px; min-height: 1.5em; }
    #history { color: #555; }
  </style>
</head>
<body>
  <p>I'm thinking of a whole number from 1 to 100. You have 7 guesses.</p>
  <form id="form">
    <label for="guess">Your guess</label>
    <input id="guess" inputmode="numeric" autocomplete="off">
    <button>Guess</button>
    <button type="button" id="new">New game</button>
  </form>
  <p id="feedback" role="status"></p>
  <p id="history"></p>

  <script>
    const MAX_GUESSES = 7;
    let secret, guesses, over, history;

    function newGame(fixedSecret) {
      secret = fixedSecret ?? Math.floor(Math.random() * 100) + 1;
      guesses = 0;
      over = false;
      history = [];
    }

    // Returns the message to show; changes the game state.
    function checkGuess(text) {
      if (over) return "The game is over: press New game.";
      const trimmed = text.trim();
      if (trimmed === "") return "Type a number first.";
      const n = Number(trimmed);
      if (!Number.isInteger(n)) return `"${trimmed}" isn't a whole number.`;
      if (n < 1 || n > 100) return "Pick a number from 1 to 100.";

      guesses++;
      history.push(n);
      if (n === secret) {
        over = true;
        return `Correct! ${secret} in ${guesses} ${guesses === 1 ? "guess" : "guesses"}.`;
      }
      if (guesses === MAX_GUESSES) {
        over = true;
        return `Out of guesses: it was ${secret}.`;
      }
      const left = MAX_GUESSES - guesses;
      return `${n < secret ? "Too low" : "Too high"}. ${left} ${left === 1 ? "guess" : "guesses"} left.`;
    }

    // Self-test in the console, with a known secret:
    newGame(37);
    for (const g of ["50", "", "abc", "4.5", "200", "25", "37", "40"]) {
      console.log(`${JSON.stringify(g).padEnd(7)} → ${checkGuess(g)}`);
    }

    // Page wiring (DOM and events come in J14 and J15):
    const input = document.getElementById("guess");
    const feedback = document.getElementById("feedback");
    const shown = document.getElementById("history");
    document.getElementById("form").addEventListener("submit", (event) => {
      event.preventDefault();               // don't reload the page
      feedback.textContent = checkGuess(input.value);
      shown.textContent = history.length ? `Your guesses: ${history.join(", ")}` : "";
      input.value = "";
      input.focus();
    });
    document.getElementById("new").addEventListener("click", () => {
      newGame();
      feedback.textContent = "New number chosen. Good luck!";
      shown.textContent = "";
      input.focus();
    });
    newGame();
  </script>
</body>
</html>
```

The console self-test prints:

```text
"50"    → Too high. 6 guesses left.
""      → Type a number first.
"abc"   → "abc" isn't a whole number.
"4.5"   → "4.5" isn't a whole number.
"200"   → Pick a number from 1 to 100.
"25"    → Too low. 5 guesses left.
"37"    → Correct! 37 in 3 guesses.
"40"    → The game is over: press New game.
```

`checkGuess` is a chain of guard clauses: each odd case returns its message straight away, so the real comparison at the end deals only with valid guesses. Bad input doesn't use up a guess, because `guesses++` comes after all the checks. Passing a fixed secret to `newGame` makes the self-test give the same answers every time, which is how you test code that uses randomness.

Seven guesses is enough if you play well: always guess the middle of what's left (50, then 25 or 75, and so on). Each guess halves the range, and 2⁷ = 128 is more than 100. That's **binary search**, and it's how computers find things in sorted lists.
:::

> [!CHALLENGE]
> Turn it around: you think of a number and the computer guesses, using binary search, with "Too high", "Too low" and "Correct" buttons. It should never need more than 7 guesses, and should notice if you cheat (when the range becomes empty, say so).

## Quick reference

| Task | Code |
|---|---|
| choose between paths | `if (a) { … } else if (b) { … } else { … }` |
| leave a function early | `if (!input) return null;` |
| match one value against many | `switch (x) { case 1: …; break; default: … }` |
| count | `for (let i = 0; i < n; i++)` |
| repeat until | `while (cond) { … }` |
| at least once | `do { … } while (cond);` |
| each value of an array or string | `for (const x of list)` |
| value and index | `for (const [i, x] of list.entries())` |
| each key of an object | `for (const key in obj)` |
| leave a loop / skip a pass | `break` / `continue` |
| leave an outer loop | `outer: for (…) { for (…) { break outer; } }` |

## Self-check

**Q1.** Why does `if (count)` misbehave when `count` can be `0`?

:::answer
`0` is falsy, so the condition is false even though a count of zero is a real value. Test what you mean, such as `count !== undefined` or `Number.isFinite(count)`.
:::

**Q2.** What happens when a `switch` case has no `break` or `return`?

:::answer
It falls through: the code of the following case runs too, whether or not that case matches, until a `break`, a `return` or the end of the `switch`.
:::

**Q3.** What's the difference between `for…of` and `for…in`?

:::answer
`for…of` gives each value of something you can step through (an array, string, Map or Set). `for…in` gives the keys of an object, as strings. On arrays, `for…in` gives string indexes plus any extra properties, so use `for…of`.
:::

**Q4.** When does a `do…while` loop run its body when a `while` loop wouldn't?

:::answer
When the condition is false from the start: `do…while` runs its body once before checking, while `while` checks first and runs zero times.
:::

---
title: "J3: Type conversion and coercion"
group: "Part 1: Language foundations"
summary: Explicit conversion with Number, String, Boolean, parseInt and parseFloat; implicit coercion with +, comparisons and templates; truthy and falsy; == vs ===; rounding and money; validating numeric input.
decks: [web-dev]
---
## What you'll learn

- Converting on purpose: `Number()`, `parseInt()`, `parseFloat()`, `String()`, `Boolean()`
- Why `Number("")` is `0` and `parseInt("12px")` is `12`
- How JavaScript converts types **behind your back** (coercion)
- Truthy and falsy values: the complete list
- `==` vs `===`, and why you'll always use `===`
- Rounding, `toFixed`, and handling money
- A safe way to turn user input into a number

## Why this matters more than in C#

In C#, `"5" * 2` doesn't compile. In JavaScript it's `10`, and `"5" + 2` is `"52"`. JavaScript converts types automatically (**coercion**) to "help" you, and most JavaScript bugs that come from that help happen at the boundaries: form inputs, URL parameters, JSON and `localStorage`, which all give you **strings**.

> [!HINT]
> The rule that prevents most of these bugs: **convert explicitly, as soon as data enters your program**, and compare with `===`. Then coercion almost never gets a chance to surprise you.

## Converting to numbers

```js run
console.log(Number("42"), Number("3.14"), Number("  7  "));   // 42 3.14 7
console.log(Number("12px"), Number("abc"));                    // NaN NaN: the whole string must be a number
console.log(Number(""), Number("   "), Number(null));          // 0 0 0  ⚠️
console.log(Number(undefined), Number(true), Number(false));   // NaN 1 0
console.log(+"42");                                            // 42: unary plus does the same as Number()
```

### parseInt and parseFloat

These read a number **from the start** of a string and stop at the first character that doesn't fit:

```js run
console.log(parseInt("12px", 10), parseFloat("3.5kg"));   // 12 3.5
console.log(parseInt("abc", 10), parseInt("", 10));      // NaN NaN
console.log(parseInt("3.99", 10));                       // 3: stops at the "."
console.log(parseInt("ff", 16), parseInt("1010", 2));    // 255 10: other bases
console.log(parseInt(0.0000005, 10));                    // 5 ?! (the number becomes "5e-7" first)
```

| Input | `Number(x)` | `parseInt(x, 10)` | `parseFloat(x)` |
|---|---|---|---|
| `"42"` | 42 | 42 | 42 |
| `"3.99"` | 3.99 | 3 | 3.99 |
| `"12px"` | NaN | 12 | 12 |
| `""` | **0** | NaN | NaN |
| `"  "` | **0** | NaN | NaN |
| `null` | **0** | NaN | NaN |
| `"1e3"` | 1000 | 1 | 1000 |

> [!PITFALL]
> `Number("")` is `0`. An empty form field silently becomes zero instead of "no value". Always check for an empty string **before** converting user input.

> [!HINT]
> Always pass the radix (base) to `parseInt`: `parseInt(s, 10)`. And use `parseInt` only for what it's good at: pulling a number off the front of text like `"12px"`. For "is this whole string a valid number?", use `Number()` plus a check.

## Converting to strings

```js run
const n = 255;
console.log(String(n), n.toString(), `${n}`, n + "");   // four ways to get "255"
console.log(n.toString(2), n.toString(16));             // "11111111" "ff"
console.log(String(null), String(undefined));           // "null" "undefined"
console.log(String([1, 2, 3]), String({ a: 1 }));       // "1,2,3" "[object Object]"
console.log(JSON.stringify({ a: 1 }));                  // '{"a":1}': use this to print objects as text
// null.toString() would throw; String(null) never does
```

## Converting to booleans

```js run
console.log(Boolean(1), Boolean(0), Boolean("hi"), Boolean(""));   // true false true false
console.log(!!"text");   // true: !! is the short way to convert to boolean
```

### Truthy and falsy

In an `if`, `while`, `&&`, `||` or `!`, any value is converted to a boolean. Exactly **eight** values are **falsy**:

| Falsy value | Type |
|---|---|
| `false` | boolean |
| `0`, `-0` | number |
| `0n` | bigint |
| `""` | string (empty) |
| `null` | null |
| `undefined` | undefined |
| `NaN` | number |

**Everything else is truthy**, including some surprises:

```js run
const surprises = [
  ['"0"', "0"], ['"false"', "false"], ['" "', " "], ["[]", []], ["{}", {}],
  ["-1", -1], ["Infinity", Infinity], ["new Boolean(false)", new Boolean(false)],
];
for (const [label, value] of surprises) {
  console.log(label, "is", value ? "truthy" : "falsy");
}
```

> [!PYTHON]
> Python also has truthiness, but an empty list `[]` and empty dict `{}` are falsy in Python and **truthy** in JavaScript. To check for an empty array, write `arr.length === 0`. And C# has no truthiness at all.

> [!PITFALL]
> `if (count)` is `false` when `count` is `0`, which is often a perfectly valid value. When 0 or `""` are meaningful, test what you mean: `if (count !== undefined)` or `if (count != null)`.

## Implicit coercion

### The + operator

`+` adds numbers, but if **either side is a string**, it concatenates:

```js run
console.log(1 + 2);          // 3
console.log("1" + 2);        // "12"
console.log(1 + "2");        // "12"
console.log(1 + 2 + "3");    // "33": left to right, 1 + 2 first
console.log("3" + 1 + 2);    // "312"
console.log("5" - 2, "5" * "2", "10" / "4");   // 3 10 2.5: other math operators convert to numbers
console.log([] + [], [] + {}, 1 + null, 1 + undefined);   // "" "[object Object]" 1 NaN
```

This is the classic form bug: two input values `"10"` and `"5"` "added" give `"105"`.

### Comparisons

```js run
console.log("10" < "9");     // true: both strings, so compared alphabetically
console.log("10" < 9);       // false: one number, so "10" becomes 10
console.log(null >= 0, null > 0, null == 0);   // true false false (!)
```

## == vs ===

`===` (**strict equality**) compares value **and** type, with no conversion. `==` (**loose equality**) converts types first, using rules almost nobody remembers:

```js run
console.log(1 === "1", 1 == "1");          // false true
console.log(0 === "", 0 == "");            // false true
console.log(null == undefined);            // true
console.log(null == 0);                    // false
console.log("" == false, "0" == false);    // true true
console.log(NaN == NaN, NaN === NaN);      // false false
console.log(Object.is(NaN, NaN));          // true: Object.is treats NaN as equal to itself
```

> [!HINT]
> Use `===` and `!==` **always**. The one widely accepted exception is `x == null`, which is true for both `null` and `undefined`, a handy shorthand. Most teams' linters enforce this rule.

## Rounding and money

```js run
console.log(Math.round(2.5), Math.round(-2.5));    // 3 -2 (rounds half toward +∞)
console.log(Math.floor(-2.5), Math.ceil(-2.5), Math.trunc(-2.5));   // -3 -2 -2
console.log((1.005).toFixed(2));                   // "1.00" ⚠️ 1.005 is really 1.00499999...
console.log((19.999).toFixed(2), typeof (19.999).toFixed(2));   // "20.00" "string"
```

`toFixed` returns a **string**: use it only for display. For money, compute in integer **cents** and format at the end:

```js run
const priceCents = 1999;
const qty = 3;
const totalCents = priceCents * qty;
const formatted = (totalCents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
console.log(formatted);   // $59.97
```

## Validating numeric input

Put the rules together into one function you can reuse every time text becomes a number:

```js run
function toNumber(text) {
  if (typeof text !== "string") return null;
  const trimmed = text.trim();
  if (trimmed === "") return null;            // Number("") would be 0
  const n = Number(trimmed);
  return Number.isFinite(n) ? n : null;       // rejects NaN and Infinity
}

for (const input of ["42", " 3.5 ", "", "12px", "1e3", "abc", "Infinity", "0"]) {
  console.log(JSON.stringify(input), "→", toNumber(input));
}
```

Returning `null` for "not a number" makes the caller deal with it explicitly, like C#'s `TryParse`.

## Practice

**1.** Predict, then run:

```js run
console.log("3" + 4 + 5);
console.log(3 + 4 + "5");
console.log("3" * "4");
console.log(true + 1);
console.log([] == false);
console.log(!!"0");
```

:::answer
`"345"`; `"75"`; `12`; `2` (`true` becomes 1); `true` (both convert to 0, which is exactly why you avoid `==`); `true` (`"0"` is a non-empty string).
:::

**2.** This "sum" returns `"105"` instead of `15`. Fix it, and make it ignore inputs that aren't numbers.

```js run
function sum(a, b) {
  return a + b;
}
console.log(sum("10", "5"));
```

:::solution
```js run
function sum(a, b) {
  const x = Number(a);
  const y = Number(b);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  return x + y;
}
console.log(sum("10", "5"));    // 15
console.log(sum("10", "abc"));  // null
```
:::

**3.** Write `isEmpty(value)` that's `true` for `null`, `undefined`, `""`, whitespace-only strings, empty arrays and empty objects, and `false` for `0` and `false`.

:::hint
Check `value == null` first, then strings with `trim()`, arrays with `length`, and plain objects with `Object.keys(value).length`.
:::

:::solution
```js run
function isEmpty(value) {
  if (value == null) return true;                       // null or undefined
  if (typeof value === "string") return value.trim() === "";
  if (Array.isArray(value)) return value.length === 0;
  if (typeof value === "object") return Object.keys(value).length === 0;
  return false;                                          // numbers, booleans, etc. are values
}
for (const v of [null, undefined, "", "  ", [], {}, 0, false, "x", [1], { a: 1 }]) {
  console.log(JSON.stringify(v) ?? String(v), isEmpty(v));
}
```
:::

## Project: Unit converter (in the browser)

> [!PROJECT]
> The JavaScript twin of C# Guide M3, with a real page this time. Build a small form with a number input, a conversion picker (km → miles, °C → °F, kg → lb, USD → EUR at a fixed 0.92) and a Convert button. Validate the input with the `toNumber` rules from this module: show a friendly error for empty or invalid input, never `NaN`. Format distances and weights to 2 decimals, temperatures to 1, and money in cents, shown as currency.
>
> You haven't learned the DOM yet (J14). The solution keeps the page code tiny and commented, so you can focus on the conversion logic.

:::hint
Put each conversion in an object: `{ label, fn, digits }`. Then the click handler just looks up the selected one. Objects come properly in J9.
:::

:::hint
For USD → EUR: convert dollars to cents with `Math.round(n * 100)`, multiply by the rate, round again, then format with `toLocaleString("de-DE", { style: "currency", currency: "EUR" })`.
:::

:::solution Project solution
```html run
<!doctype html>
<html>
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    input, select, button { font: inherit; padding: 6px 8px; margin-right: 6px; }
    #result { margin-top: 14px; font-size: 1.2rem; }
    .error { color: #b3261e; }
  </style>
</head>
<body>
  <input id="value" placeholder="Value" inputmode="decimal">
  <select id="kind">
    <option value="km">km → miles</option>
    <option value="c">°C → °F</option>
    <option value="kg">kg → lb</option>
    <option value="usd">USD → EUR</option>
  </select>
  <button id="go">Convert</button>
  <div id="result"></div>

  <script>
    const USD_TO_EUR = 0.92;

    function toNumber(text) {
      const trimmed = text.trim();
      if (trimmed === "") return null;
      const n = Number(trimmed);
      return Number.isFinite(n) ? n : null;
    }

    const conversions = {
      km:  { from: "km", to: "miles", digits: 2, fn: (n) => n * 0.621371 },
      c:   { from: "°C", to: "°F",    digits: 1, fn: (n) => n * 9 / 5 + 32 },
      kg:  { from: "kg", to: "lb",    digits: 2, fn: (n) => n * 2.20462 },
    };

    function convert(kind, text) {
      const n = toNumber(text);
      if (n === null) return { error: "Please enter a number, like 12.5" };

      if (kind === "usd") {
        if (n < 0) return { error: "Amounts can't be negative" };
        const cents = Math.round(n * 100);
        const euroCents = Math.round(cents * USD_TO_EUR);
        const usd = (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
        const eur = (euroCents / 100).toLocaleString("de-DE", { style: "currency", currency: "EUR" });
        return { text: `${usd} = ${eur}` };
      }

      if (kind === "c" && n < -273.15) return { error: "That's below absolute zero!" };
      const c = conversions[kind];
      return { text: `${n} ${c.from} = ${c.fn(n).toFixed(c.digits)} ${c.to}` };
    }

    // Page wiring (DOM and events are covered in J14 and J15):
    const result = document.getElementById("result");
    document.getElementById("go").addEventListener("click", () => {
      const kind = document.getElementById("kind").value;
      const text = document.getElementById("value").value;
      const outcome = convert(kind, text);
      result.textContent = outcome.error ?? outcome.text;
      result.className = outcome.error ? "error" : "";
      console.log(kind, JSON.stringify(text), "→", outcome.error ?? outcome.text);
    });

    // Quick self-test in the console:
    for (const [k, t] of [["km", "10"], ["c", "37"], ["usd", "19.99"], ["kg", ""], ["c", "abc"]]) {
      console.log(k, JSON.stringify(t), "→", convert(k, t).error ?? convert(k, t).text);
    }
  </script>
</body>
</html>
```
`input.value` is **always a string**, even with `type="number"`. That's exactly why the `toNumber` step exists. The separation matters too: `convert` is plain logic with no DOM, so it's easy to test (J29).
:::

> [!CHALLENGE]
> Add a "swap direction" button (miles → km, and so on), and convert live as the user types using the `input` event instead of a button.

## Quick reference

| Task | Code |
|---|---|
| whole string → number | `Number(s)` (check `""` first) |
| number from the start of text | `parseInt(s, 10)`, `parseFloat(s)` |
| valid finite number? | `Number.isFinite(n)` |
| to string | `String(x)`, `` `${x}` ``, `n.toString(16)` |
| object to text | `JSON.stringify(obj)` |
| to boolean | `Boolean(x)`, `!!x` |
| equality | `===`, `!==` (and `x == null` for null-or-undefined) |
| display 2 decimals | `n.toFixed(2)` (returns a string) |
| money | integer cents + `toLocaleString(locale, { style: "currency", currency })` |

## Self-check

**Q1.** What are the eight falsy values?

:::answer
`false`, `0`, `-0`, `0n`, `""`, `null`, `undefined`, `NaN`. Everything else is truthy, including `"0"`, `"false"`, `[]` and `{}`.
:::

**Q2.** Why is `"10" + 5` `"105"` but `"10" - 5` `5`?

:::answer
`+` concatenates when either operand is a string. The other arithmetic operators only work on numbers, so they convert both sides to numbers first.
:::

**Q3.** What's wrong with `const n = Number(input.value); if (n) ...` for a quantity field?

:::answer
An empty field becomes `0` instead of "no value", invalid text becomes `NaN`, and a valid `0` is falsy so it fails the `if`. Check for an empty string first, use `Number.isFinite(n)`, and compare explicitly.
:::

**Q4.** When is `==` acceptable?

:::answer
Practically only as `x == null`, a deliberate shorthand for `x === null || x === undefined`. Everywhere else, use `===`.
:::

---
title: "J5: Strings and template literals"
group: "Part 1: Language foundations"
summary: String methods, template literals, slicing, searching, splitting and joining, Unicode and emoji, and tagged templates.
decks: [web-dev]
---
## What you'll learn

- The three kinds of quotes, escapes, and template literals with `${}`
- Reading characters with `[i]` and `at(-1)`, and cutting pieces out with `slice`
- Searching with `includes`, `startsWith`, `endsWith` and `indexOf`
- Cleaning and shaping text: `trim`, `toUpperCase`, `padStart`, `repeat`
- `split` and `join`, and `replace` versus `replaceAll`
- Why strings never change, and what that means for your code
- Comparing and sorting text with `localeCompare`
- Unicode and emoji: why `"👍".length` is 2, and how to count what people see
- Tagged templates (a first look)

## Writing strings

A string is a piece of text. You can write one with double quotes, single quotes or backticks:

```js run
const a = "double quotes";
const b = 'single quotes';
const c = `backticks: a template literal`;
console.log(a, "|", b, "|", c);

console.log("She said \"hi\"", 'It\'s fine', "It's easier to pick the other quote");
console.log("line one\nline two");          // \n is a new line
console.log("tab\tseparated", "back\\slash");  // \t is a tab, \\ is one backslash
```

Double and single quotes behave exactly the same; pick one and stay consistent (this course uses double quotes). Inside a string, a backslash starts an **escape**: `\n` is a new line, `\t` a tab, `\\` a backslash and `\"` a quote.

### Template literals

Backticks make a **template literal**. Anything inside `${ }` is evaluated and turned into text, and the string can span several lines:

```js run
const item = "coffee";
const price = 3.5;
const qty = 2;

console.log(`${qty} × ${item} = $${(price * qty).toFixed(2)}`);
console.log(`Is it more than $5? ${price * qty > 5 ? "yes" : "no"}`);

const receipt = `
Item:  ${item}
Total: $${(price * qty).toFixed(2)}
`;
console.log(receipt.trim());
```

`$${…}` looks odd but is simply a literal `$` followed by an expression. Template literals replace long chains of `+`, which are easy to get wrong: `"Total: " + price * qty + "!"` works, but `"Total: " + price + qty` gives `"Total: 3.52"`, because `+` with a string on the left joins instead of adding.

> [!TIP]
> A multi-line template literal keeps every space and new line, including the indentation of your code and the new line right after the opening backtick. That's why the example calls `trim()`.

## Length and characters

```js run
const word = "JavaScript";
console.log(word.length);            // 10
console.log(word[0], word[4]);       // J S: positions start at 0
console.log(word[word.length - 1]);  // t: the last character, the old way
console.log(word.at(-1), word.at(-2));   // t p: at() counts back from the end
console.log(word[99], word.at(99));  // undefined undefined: no error
```

Positions (indexes) start at **0**, so the last character is at `length - 1`. `at()` accepts negative numbers to count from the end, which is much easier to read than `word[word.length - 1]`.

## Cutting pieces out: slice

`slice(start, end)` returns the part from `start` up to, **but not including**, `end`:

```js run
const path = "/home/ada/notes/todo.txt";
console.log(path.slice(1, 5));      // home
console.log(path.slice(6));         // ada/notes/todo.txt: no end means "to the end"
console.log(path.slice(-8));        // todo.txt: negative counts from the end
console.log(path.slice(-8, -4));    // todo

const fileName = path.slice(path.lastIndexOf("/") + 1);
const dot = fileName.lastIndexOf(".");
console.log(fileName.slice(0, dot), fileName.slice(dot + 1));   // todo txt
```

Think of the positions as falling **between** the characters: `slice(1, 5)` cuts at the gaps numbered 1 and 5, so it returns `5 - 1 = 4` characters.

You'll also see `substring(start, end)`. It's like `slice`, except that it treats negative numbers as 0 and quietly swaps the arguments if `start` is bigger than `end`. Use `slice`: it does what you'd expect with negative numbers. (Avoid `substr`, which is deprecated.)

## Searching

```js run
const email = "Ada.Lovelace@Example.com";
console.log(email.includes("@"));            // true
console.log(email.startsWith("Ada"));        // true
console.log(email.endsWith(".com"));         // true
console.log(email.indexOf("@"));             // 12: the position of the first match
console.log(email.indexOf("#"));             // -1: not found
console.log(email.includes("example"));      // false: searching is case-sensitive
console.log(email.toLowerCase().includes("example"));   // true

const at = email.indexOf("@");
console.log(email.slice(0, at), email.slice(at + 1));   // Ada.Lovelace Example.com
```

- `includes`, `startsWith` and `endsWith` answer yes-or-no questions; prefer them when that's all you need.
- `indexOf` gives the position of the first match, or `-1`. `lastIndexOf` searches from the end.
- Every search is **case-sensitive**. To ignore case, lower-case both sides first.

> [!PITFALL]
> `indexOf` returns `0` when the text is found at the very start, and `0` is falsy. So `if (name.indexOf("A"))` is **false** for `"Ada"`, even though `"A"` is there. Use `includes`, or compare with `!== -1`.

## Cleaning and shaping text

```js run
const raw = "   ada@example.com \n";
console.log(`[${raw.trim()}]`);                  // [ada@example.com]
console.log(JSON.stringify(raw.trimStart()), JSON.stringify(raw.trimEnd()));   // "ada@example.com \n" "   ada@example.com"

console.log("hello".toUpperCase(), "HeLLo".toLowerCase());   // HELLO hello

console.log("7".padStart(3, "0"), "42".padEnd(6, "."), "|");  // 007 42.... |
console.log("ab".repeat(3), "-".repeat(10));                    // ababab ----------

const name = "ada";
console.log(name[0].toUpperCase() + name.slice(1));   // Ada
```

`trim` removes spaces, tabs and new lines from both ends; always trim what people type before you check it. `padStart` and `padEnd` add characters until the string reaches a length, which is handy for lining up columns and for leading zeros.

## Splitting and joining

`split` cuts a string into an **array** of pieces; `join` glues an array back into one string:

```js run
const csvLine = "Ada,Lovelace,1815,London";
const parts = csvLine.split(",");
console.log(parts);              // ["Ada", "Lovelace", "1815", "London"]
console.log(parts.length, parts[2]);   // 4 1815

console.log(parts.join(" | "));                // Ada | Lovelace | 1815 | London
console.log("a  b   c".split(" "));            // ["a", "", "b", "", "", "c"]
console.log("a  b   c".split(/\s+/));          // ["a", "b", "c"]: split on runs of spaces
console.log("hello".split(""));                // ["h", "e", "l", "l", "o"]
console.log("one\ntwo\nthree".split("\n").length);   // 3 lines
```

`split(" ")` gives you empty strings when words are separated by more than one space. `/\s+/` is a **regular expression** meaning "one or more whitespace characters"; it's the one pattern worth learning now, and J26 covers the rest.

Arrays are the subject of J8; for now, `split` then `join` is a quick way to transform words:

```js run
const title = "the quick brown fox";
const titleCase = title.split(" ").map((w) => w[0].toUpperCase() + w.slice(1)).join(" ");
console.log(titleCase);          // The Quick Brown Fox

const slug = "  Hello, World! Strings in JS  ".trim().toLowerCase()
  .replaceAll(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
console.log(slug);               // hello-world-strings-in-js
```

## replace and replaceAll

```js run
const text = "cat, cat, cat";
console.log(text.replace("cat", "dog"));      // dog, cat, cat: only the first!
console.log(text.replaceAll("cat", "dog"));   // dog, dog, dog
console.log("2026-12-22".replaceAll("-", "/"));   // 2026/12/22
```

`replace` with a plain string changes only the **first** match. That surprises nearly everyone, so reach for `replaceAll` when you mean "every one".

## Strings never change

Strings are **immutable**: no method changes the string it's called on. Each one returns a **new** string:

```js run
let greeting = "hello";
greeting.toUpperCase();          // returns "HELLO"... which is thrown away
console.log(greeting);           // hello

greeting[0] = "J";               // silently ignored
console.log(greeting);           // hello

greeting = greeting.toUpperCase();   // keep the result by assigning it
console.log(greeting);               // HELLO
```

If a string method "didn't work", check that you kept its result.

## Comparing and sorting

`===` compares strings exactly, character by character. `<` and `>` compare **character codes**, so all capital letters come before all lower-case ones. For text that people will read, use `localeCompare`:

```js run
console.log("apple" === "Apple");              // false
console.log("Zebra" < "apple");                // true: "Z" has a lower code than "a"

const names = ["émile", "Zoe", "adam", "Ömer", "ben"];
console.log([...names].sort());                // ["Zoe", "adam", "ben", "Ömer", "émile"]
console.log([...names].sort((a, b) => a.localeCompare(b)));   // ["adam", "ben", "émile", "Ömer", "Zoe"]

// Equal "ignoring case and accents"?
const same = (a, b) => a.localeCompare(b, undefined, { sensitivity: "base" }) === 0;
console.log(same("resume", "Résumé"), same("cat", "dog"));   // true false

// Numbers inside text: "file10" after "file9"
const files = ["file10.txt", "file9.txt", "file1.txt"];
console.log(files.sort((a, b) => a.localeCompare(b, undefined, { numeric: true })));
```

`a.localeCompare(b)` returns a negative number if `a` comes first, a positive number if `b` does, and `0` if they're equal, which is exactly what `sort` wants. The options turn it into a toolkit: `sensitivity: "base"` ignores case and accents, and `numeric: true` sorts `file9` before `file10`.

## Unicode and emoji

JavaScript strings are sequences of **UTF-16 code units**. Most characters take one unit, but emoji and many rarer characters take two, and some things you see as one symbol are several characters joined together:

```js run
console.log("A".length, "é".length, "👍".length);       // 1 1 2
console.log([..."👍"].length);                            // 1: spreading splits by character

const family = "👨‍👩‍👧";
console.log(family.length, [...family].length);          // 8 5: three people, joined by two invisible joiners

// What a person sees as one character is a "grapheme". Intl.Segmenter counts those:
const graphemes = (s) => [...new Intl.Segmenter("en", { granularity: "grapheme" }).segment(s)].length;
console.log(graphemes(family), graphemes("héllo 👍🏽"));  // 1 7

console.log("👍".slice(0, 1) === "\uD83D");               // true: slicing can cut an emoji in half
```

- `.length` counts code units, not characters. For plain English text they're the same, so you'll rarely notice, until someone types an emoji.
- `[...str]` splits by **code point**, which handles most emoji.
- `Intl.Segmenter` counts what a person would call characters, including flags, skin tones and families. Use it when a limit like "20 characters" must feel right.

Accented letters have a second trap: `"é"` can be stored as one character or as `e` followed by a combining accent. They look identical but aren't `===`:

```js run
const one = "caf\u00e9";       // é as one character
const two = "cafe\u0301";      // e + combining acute accent
console.log(one, two, one === two, one.length, two.length);   // café café false 4 5
console.log(one.normalize() === two.normalize());               // true
```

Call `normalize()` on both sides before comparing text that came from different places, such as user input and a database.

## Tagged templates (a first look)

Put a function name in front of a template literal and the function receives the fixed parts and the values separately, so it can decide how to join them. A classic use is escaping values before they go into HTML:

```js run
function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}

// strings: the fixed text pieces; values: what was inside each ${ }
function html(strings, ...values) {
  return strings.reduce((out, piece, i) => out + escapeHtml(values[i - 1]) + piece);
}

const name = '<img src=x onerror="alert(1)">';
console.log(`<p>Hello, ${name}</p>`);     // dangerous if put into a page
console.log(html`<p>Hello, ${name}</p>`);  // safe: the value is escaped
```

The `...values` and `reduce` parts are explained in J7 and J8; the idea to take away now is that the **tag** gets to process every value. Libraries use tags for HTML, SQL queries and styles. And `escapeHtml` matters on its own: text someone typed must never go into a page as HTML. Doing so lets an attacker run their own script in your page, an attack called cross-site scripting (XSS). J14 shows the safe way to put text on a page: `textContent`.

## Practice

**1.** Predict, then run:

```js run
const s = "Hello, World";
console.log(s.slice(7), s.slice(-5, -1), s.at(-1), s.indexOf("o"), s.lastIndexOf("o"));
console.log(s.replace("l", "L"), s.split(", ").length, "ab".padStart(5, "*"));
console.log("5" + 3, `${5 + 3}`, "abc"[3]);
```

:::answer
`World Worl d 4 8`: `slice(7)` runs to the end, `slice(-5, -1)` stops before the last character, and the two `o`s are at positions 4 and 8. Then `HeLlo, World` (only the first `l` changes), `2` and `***ab`. Finally `53` (`+` with a string joins), `8` (the expression is worked out first) and `undefined` (there's no position 3 in `"abc"`).
:::

**2.** Write `initials(fullName)` that returns `"A.L."` for `"ada lovelace"` and `"G.M.H."` for `"  grace   murray hopper "`.

:::hint
Trim, then split on runs of spaces with `/\s+/`. Take each word's first character, upper-case it and add a dot.
:::

:::solution
```js run
function initials(fullName) {
  return fullName.trim().split(/\s+/).map((word) => word[0].toUpperCase() + ".").join("");
}
console.log(initials("ada lovelace"));
console.log(initials("  grace   murray hopper "));
```

```text
A.L.
G.M.H.
```
:::

**3.** Write `maskCard(number)` that keeps only the last four digits of a card number and replaces the rest with `•`, so `"4111 1111 1111 1234"` becomes `"•••• •••• •••• 1234"`. Keep the spaces where they were.

:::hint
Count the digits first. Then go through the characters: a space stays a space, and each digit before the last four becomes `•`.
:::

:::solution
```js run
function maskCard(number) {
  const digits = number.replaceAll(" ", "").length;
  let seen = 0;
  let out = "";
  for (const ch of number) {
    if (ch === " ") {
      out += " ";
    } else {
      seen += 1;
      out += seen <= digits - 4 ? "•" : ch;
    }
  }
  return out;
}
console.log(maskCard("4111 1111 1111 1234"));
console.log(maskCard("378282246310005"));
```

```text
•••• •••• •••• 1234
•••••••••••0005
```

`for (const ch of number)` visits each character in turn; J6 covers loops properly. Masking like this is for **display** only: a real app shouldn't keep the full number at all.
:::

## Project: Password strength checker

> [!PROJECT]
> Build a page with a password box that shows a live strength meter as you type: a bar, a label (Very weak to Strong) and a list of tips. Score the password mostly on **length**, add a little for variety (lower case, upper case, digits, symbols), and mark it very weak if it's on a short list of common passwords or is one character repeated.
>
> The password must never leave the page: no network requests, no storage.

> [!NOTE]
> Current guidance, such as NIST's SP 800-63B, says length matters far more than a mix of character types, and that sites shouldn't force rules like "one capital and one symbol". A long passphrase of ordinary words beats a short jumble. That's why length carries most of the score here.

:::hint
Start with `const length = [...password].length` so an emoji counts as one character. Points for length can be something like `Math.min(length, 20) * 4`.
:::

:::hint
Test each kind of character with a regular expression: `/[a-z]/.test(password)` is `true` if there's at least one lower-case letter. `/[^A-Za-z0-9]/` matches anything that isn't a letter or a digit.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; max-width: 30rem; }
    input { font: inherit; padding: 6px 8px; width: 100%; box-sizing: border-box; }
    .meter { height: 10px; background: #e5e7eb; border-radius: 5px; margin-top: 10px; overflow: hidden; }
    .bar { height: 100%; width: 0; transition: width 0.2s; }
    #label { font-weight: 600; margin-top: 6px; }
    ul { padding-left: 1.2rem; color: #444; }
  </style>
</head>
<body>
  <label for="pw">Password</label>
  <input id="pw" type="password" autocomplete="new-password" value="correct horse battery">
  <div class="meter"><div class="bar" id="bar"></div></div>
  <div id="label" role="status"></div>
  <ul id="tips"></ul>

  <script>
    const COMMON = ["password", "123456", "12345678", "qwerty", "letmein", "iloveyou", "admin", "welcome", "monkey", "dragon"];
    const LEVELS = [
      { min: 0, label: "Very weak", color: "#b3261e" },
      { min: 30, label: "Weak", color: "#e8710a" },
      { min: 50, label: "Fair", color: "#c9a400" },
      { min: 70, label: "Good", color: "#5e9e2f" },
      { min: 85, label: "Strong", color: "#1e7e34" },
    ];

    function checkPassword(password) {
      const length = [...password].length;           // emoji count as one
      const kinds = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/].filter((re) => re.test(password)).length;
      const tips = [];

      let score = Math.min(length, 20) * 4 + kinds * 5;   // length carries most of the score
      if (length < 12) tips.push("Use at least 12 characters; a few ordinary words make a good start.");
      if (length >= 12 && kinds < 2) tips.push("Mix in a digit, a capital or a symbol for a little extra.");

      const lower = password.toLowerCase();
      if (COMMON.some((word) => lower.includes(word))) {
        score = Math.min(score, 10);
        tips.push("It contains a very common password, which attackers try first.");
      }
      if (length > 0 && new Set(password).size === 1) {
        score = Math.min(score, 10);
        tips.push("It's one character repeated.");
      }
      score = Math.min(score, 100);
      const level = LEVELS.findLast((l) => score >= l.min);
      return { score, label: length ? level.label : "", color: level.color, tips };
    }

    // Page wiring (DOM and events come in J14 and J15):
    const input = document.getElementById("pw");
    function update() {
      const result = checkPassword(input.value);
      const bar = document.getElementById("bar");
      bar.style.width = result.score + "%";
      bar.style.background = result.color;
      document.getElementById("label").textContent = result.label;
      document.getElementById("tips").replaceChildren(...result.tips.map((t) => {
        const li = document.createElement("li");
        li.textContent = t;
        return li;
      }));
    }
    input.addEventListener("input", update);
    update();

    // Self-test in the console:
    for (const pw of ["abc", "password123", "aaaaaaaaaaaaaaaa", "Tr0ub4dor&3", "correct horse battery", "🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱"]) {
      const r = checkPassword(pw);
      console.log(pw.padEnd(24), String(r.score).padStart(3), r.label);
    }
  </script>
</body>
</html>
```

The console self-test prints:

```text
abc                       17 Very weak
password123               10 Very weak
aaaaaaaaaaaaaaaa          10 Very weak
Tr0ub4dor&3               64 Fair
correct horse battery     90 Strong
🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱🐱  10 Very weak
```

Notice that `Tr0ub4dor&3`, with all four kinds of character, scores lower than `correct horse battery`: length wins. The twelve cats count as twelve characters thanks to `[...password]` (but notice that `padEnd` didn't pad their line: it counts code units, and twelve cats are already 24 of them). They're also one character repeated, and `new Set(password)` (a collection with no duplicates, from J25) spots that. The meter's label sits in a `role="status"` region so screen readers announce it.
:::

> [!CHALLENGE]
> Real checkers also catch keyboard runs and sequences. Lower the score when the password contains `"qwerty"`, `"asdf"` or three letters or digits in a row such as `"abc"` or `"789"`. Then think about a bigger defence: how could a site check a new password against the billions leaked in past breaches without sending the password anywhere? (Look up "k-anonymity" and Have I Been Pwned's range API.)

## Quick reference

| Task | Code |
|---|---|
| put values in text | `` `Total: ${n}` `` |
| new line / tab in a string | `"\n"`, `"\t"` |
| last character | `s.at(-1)` |
| part of a string | `s.slice(start, end)` (end not included; negatives count from the end) |
| does it contain…? | `s.includes(x)`, `s.startsWith(x)`, `s.endsWith(x)` |
| where is it? | `s.indexOf(x)` (`-1` if missing), `s.lastIndexOf(x)` |
| case | `s.toUpperCase()`, `s.toLowerCase()` |
| tidy input | `s.trim()` |
| fixed width | `s.padStart(n, "0")`, `s.padEnd(n)` |
| to and from arrays | `s.split(",")`, `s.split(/\s+/)`, `arr.join(", ")` |
| replace every match | `s.replaceAll("a", "b")` |
| sort for people | `a.localeCompare(b)`, with `{ numeric: true }` or `{ sensitivity: "base" }` |
| count characters | `[...s].length`; graphemes with `Intl.Segmenter` |
| compare accented text | `a.normalize() === b.normalize()` |

## Self-check

**Q1.** What does `"banana".replace("a", "o")` return, and how do you change every `a`?

:::answer
`"bonana"`: `replace` with a string changes only the first match. Use `"banana".replaceAll("a", "o")` to get `"bonono"`.
:::

**Q2.** After `let s = "hi"; s.toUpperCase();`, why is `s` still `"hi"`?

:::answer
Strings are immutable: `toUpperCase` returns a new string and leaves `s` alone. The result was thrown away; write `s = s.toUpperCase()` to keep it.
:::

**Q3.** Why is `if (text.indexOf("A"))` a bug?

:::answer
`indexOf` returns `0` when the match is at the very start, and `0` is falsy, so the condition is false even though `"A"` is there. It's also truthy for `-1` (not found). Use `text.includes("A")`.
:::

**Q4.** Why can `"👍".length` be 2, and how do you count what a person sees?

:::answer
`.length` counts UTF-16 code units, and most emoji need two. `[...s].length` counts code points, which handles most emoji; `Intl.Segmenter` with `granularity: "grapheme"` counts what people see as single characters, including families and flags.
:::

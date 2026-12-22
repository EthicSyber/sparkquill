---
title: "J26: Regular expressions"
group: "Part 4: Deeper JavaScript"
summary: Regex syntax, flags, groups and named groups, test/match/replace/matchAll, and when not to use regex.
decks: [web-dev]
---
## What you'll learn

- Describing the shape of text with a **pattern**
- Character classes, quantifiers and anchors
- Groups, named groups and alternatives
- `test`, `match`, `matchAll`, `replace` and `split`
- Flags, and the `g` flag's nasty surprise
- Keeping patterns readable, and spotting one that can freeze your page
- When not to use a pattern at all

A **regular expression**, or regex, is a small language for describing text: "four digits, a dash, two digits". You've used a few already, in J21's money module and J25's word counter. They look like noise until you can read the pieces, and there aren't many pieces.

## A first pattern

A pattern is written between slashes. `test` asks whether text contains a match:

```js run
const postcodeEnd = /\d[A-Z][A-Z]/;            // a digit, then two capital letters
console.log(postcodeEnd.test("SW1A 1AA"));     // true
console.log(postcodeEnd.test("SW1A"));         // false

console.log(/cat/.test("concatenate"));        // true: found anywhere in the text
console.log(/^cat$/.test("concatenate"));      // false: ^ is the start, $ is the end
console.log(/^cat$/.test("cat"));              // true
```

Letters and digits stand for themselves. These stand for something else:

| Piece | Matches |
|---|---|
| `.` | any one character, except a line break |
| `\d` | a digit, 0 to 9 |
| `\w` | a letter a to z, a digit or `_` |
| `\s` | a space, tab or line break |
| `\D` `\W` `\S` | anything *except* those |
| `[aeiou]` | one of these characters |
| `[a-f0-9]` | one character in these ranges |
| `[^,]` | one character that is not a comma |
| `^` and `$` | the start and the end of the text |
| `\b` | the edge of a word |

To match a character that has a meaning of its own, put `\` before it: `\.` is a real dot. The ones to escape are `. * + ? ^ $ { } ( ) [ ] | \ /`.

> [!PITFALL]
> Checking a whole value needs both `^` and `$`. `/\d{4}/.test("abc12345xyz")` is `true`, because four digits are in there somewhere.

## How many

A **quantifier** says how often the piece before it may appear:

| Quantifier | Means |
|---|---|
| `?` | 0 or 1 |
| `*` | 0 or more |
| `+` | 1 or more |
| `{3}` | exactly 3 |
| `{2,4}` | 2 to 4 |

```js run
const time = /^\d{1,2}:\d{2}$/;
console.log(["9:30", "14:05", "9:5", "930"].map(t => time.test(t)));

const html = '<b>one</b> and <b>two</b>';
console.log(html.match(/<b>.+<\/b>/)[0]);      // greedy: takes as much as it can
console.log(html.match(/<b>.+?<\/b>/)[0]);     // lazy: a ? after the quantifier takes as little as it can
console.log(html.match(/<b>[^<]+<\/b>/)[0]);   // clearer still: anything but a <
```

```text
[true, true, false, false]
<b>one</b> and <b>two</b>
<b>one</b>
<b>one</b>
```

Quantifiers are **greedy**: they take as much as they can. When a match runs on too far, say what the text *can't* contain, as `[^<]+` does.

## Groups

Round brackets do two jobs: they group pieces, so `(ab)+` repeats the pair, and they **capture** what matched, so you can use it. Name a group with `(?<name>...)`:

```js run
const datePattern = /^(?<year>\d{4})-(?<month>\d{2})-(?<day>\d{2})$/;

const match = datePattern.exec("2026-12-22");
console.log(match[0], match[1]);                    // the whole match, then group 1
const { year, month, day } = match.groups;          // much easier to read than numbers
console.log(day, month, year);

console.log(datePattern.exec("22/12/2026"));        // null: always check before using it

console.log(/^(?:mon|tues|wednes)day$/i.test("Tuesday"));   // | means or; (?:...) groups without capturing
```

```text
2026-12-22 2026
22 12 2026
null
true
```

A pattern checks the shape, not the meaning: `2026-99-99` matches `datePattern`. Pull the parts out with the pattern, then check the values with ordinary code.

## Finding, replacing and splitting

```js run
const text = "Call 555-0100 or 555-0199 before 5.";

console.log(text.match(/\d{3}-\d{4}/)[0]);              // the first
console.log(text.match(/\d{3}-\d{4}/g));                // g finds them all, but without groups
for (const m of text.matchAll(/(?<area>\d{3})-(?<line>\d{4})/g)) {
  console.log(m.groups.line, "at", m.index);            // all of them, with groups and positions
}

console.log(text.replace(/\d{4}/g, "****"));
console.log("Lovelace, Ada".replace(/^(?<last>\w+), (?<first>\w+)$/, "$<first> $<last>"));
console.log("3 kg and 12 kg".replace(/(\d+) kg/g, (whole, n) => `${n * 1000} g`));   // a function works it out

console.log("basil, mint;thyme ,  sage".split(/\s*[,;]\s*/));
```

```text
555-0100
["555-0100", "555-0199"]
0100 at 5
0199 at 17
Call 555-**** or 555-**** before 5.
Ada Lovelace
3000 g and 12000 g
["basil", "mint", "thyme", "sage"]
```

| You have | Use |
|---|---|
| A yes or no question | `pattern.test(text)` |
| One match, with its groups | `pattern.exec(text)` or `text.match(pattern)` |
| Every match, with groups | `text.matchAll(pattern)`, with the `g` flag |
| Something to change | `text.replace(pattern, textOrFunction)`, with `g` for all of them |
| A messy separator | `text.split(pattern)` |

## Flags

Letters after the last slash change how the pattern works:

| Flag | Effect |
|---|---|
| `i` | ignore upper and lower case |
| `g` | all matches, not only the first |
| `m` | `^` and `$` match at every line, not only at the ends of the text |
| `s` | `.` matches line breaks too |
| `u` | full Unicode, and `\p{...}` classes; also turns quiet mistakes into errors |

```js run
console.log("Émile, 東京, Zoë!".match(/\w+/g));          // \w knows only a to z
console.log("Émile, 東京, Zoë!".match(/\p{L}+/gu));      // \p{L}: a letter in any language

const lines = "INFO start\nERROR disk\nERROR net";
console.log(lines.match(/^ERROR .+$/gm));

const digit = /\d/g;                                    // the surprise
console.log(digit.test("7"), digit.test("7"), digit.test("7"));
```

```text
["mile", "Zo"]
["Émile", "東京", "Zoë"]
["ERROR disk", "ERROR net"]
true false true
```

The last line isn't a mistake in the page. A pattern with `g` **remembers where it stopped**, in `lastIndex`, and `test` carries on from there. The second call starts after the 7, finds nothing, and resets. Leave `g` off any pattern you use with `test`.

## Patterns from text

When part of a pattern comes from a person, build it with `new RegExp`, and escape their text first. Otherwise a search for `c++` or `(` is an error, and `.` matches everything:

```js run
function highlight(text, search) {
  const pattern = new RegExp(RegExp.escape(search), "gi");
  return text.replace(pattern, found => `[${found}]`);
}
console.log(highlight("C++ and c++ aren't C.", "c++"));

try {
  new RegExp("c++");
} catch (error) {
  console.log(error.name);
}
console.log(new RegExp("\\d+").test("42"));    // in text, a backslash needs a backslash
```

```text
[C++] and [c++] aren't C.
SyntaxError
true
```

`RegExp.escape` arrived in browsers in 2025, and in Node.js 24. For plain text with no pattern, you don't need any of this: `text.replaceAll("c++", "C++")` and `text.includes("c++")` treat it as ordinary characters.

## Patterns that freeze

A few innocent-looking patterns take *exponentially* longer with each extra character. It happens when the same text can be split up in many ways, usually from a quantifier inside a quantified group:

```js run
function time(pattern, text) {
  const start = performance.now();
  pattern.test(text);
  return performance.now() - start;
}
const text = "a".repeat(25) + "!";             // almost matches, then fails at the end

const bad = time(/^(a+)+$/, text);
const good = time(/^a+$/, text);               // matches exactly the same text
console.log("over 100 times slower:", bad > good * 100);
// wait 3000
```

```text
over 100 times slower: true
```

With 25 letters it's a pause you can measure. Each letter you add roughly doubles it, so at 40 the page is stuck. On a server, one such pattern lets anyone stop it with one line of text, an attack called **ReDoS**. To stay safe:

- never put `+` or `*` directly around a group that itself ends in `+` or `*`
- limit the length of the text before you test it
- prefer precise classes like `[^,]+` over `.*`

## When not to use one

- **Emails.** The full rules are absurd. Check for something on both sides of an `@` (J16's `type="email"` does), then send a message to it. That's the only real test.
- **HTML, JSON, CSV with quotes.** These nest, and patterns can't follow nesting. Use `DOMParser`, `JSON.parse`, or a proper parser.
- **Simple jobs.** `startsWith`, `includes`, `split(",")` and `trim` are clearer.

## Keeping them readable

Build a long pattern from named pieces, and test it on text that should match *and* text that shouldn't:

```js run
const DATE = String.raw`(?<date>\d{4}-\d{2}-\d{2})`;       // String.raw keeps backslashes as they are
const LEVEL = String.raw`(?<level>INFO|WARN|ERROR)`;
const LINE = new RegExp(`^${DATE} ${LEVEL} (?<message>.+)$`);

const good = ["2026-12-22 INFO started", "2026-12-22 ERROR disk full: /var"];
const bad = ["2026-12-22 DEBUG x", "INFO started", "2026-12-22 INFO ", ""];
console.log(good.every(line => LINE.test(line)), bad.some(line => LINE.test(line)));   // true false
```

## Practice

**1. Read them.** What does each pattern match?
a) `/^\d{5}$/` b) `/^#[0-9a-f]{6}$/i` c) `/\bthe\b/gi`

:::answer
a) Text that is exactly five digits. b) A colour such as `#0C4F75`, in either case. c) Every "the" as a whole word, in any case, but not the one inside "other".
:::

**2. Tidy phone numbers.** People type `020 7946 0958`, `(020) 7946-0958` and `02079460958`. Write `tidy(text)`, which gives `020 7946 0958` for all three, and `null` if there aren't exactly 11 digits starting with 0.

:::solution
```js run
function tidy(text) {
  const digits = text.replace(/[\s()-]/g, "");       // remove only what we expect
  const parts = /^(0\d{2})(\d{4})(\d{4})$/.exec(digits);
  return parts ? parts.slice(1).join(" ") : null;
}
console.log(["020 7946 0958", "(020) 7946-0958", "02079460958", "7946 0958", "020 7946 095x"].map(tidy));
```

Removing the separators first makes the pattern simple. One pattern that allows for every way of typing it would be much harder to read.
:::

**3. Hide card numbers.** Replace all but the last four digits of any 16-digit card number, with or without spaces between the groups of four, with `•`.

:::solution
```js run
const hide = text => text.replace(/\b(?:\d{4} ?){3}(\d{4})\b/g, "•••• •••• •••• $1");
console.log(hide("Paid with 4111 1111 1111 1234, order 20261222."));
console.log(hide("Card 4111111111111234"));
```

It's a safety net for logs and screenshots. The better plan is not to have the number there at all.
:::

## Project: Log line parser

> [!PROJECT]
> In `~/CodingLab/javascript/j26/`, write `parseLog(text)` for the log of a small web server. Lines look like this:
>
> ```text
> 2026-12-22T09:14:03Z INFO [web] 192.0.2.10 GET /plants 200 12ms
> 2026-12-22T09:14:09Z WARN [auth] 203.0.113.45 failed sign-in for "sam"
> 2026-12-22T09:15:00Z ERROR [db] connection lost, trying again in 5s
> ```
>
> 1. Give each line's time (as a `Date`), level, part of the system, IP address (or `null`), and message.
> 2. Reject IP addresses like `999.1.1.1`, and dates like `2026-13-45` or `2026-02-30`, with a reason.
> 3. Lines that don't fit are reported with their line number, never thrown away silently and never thrown as errors.
> 4. For lines about requests, also give the method, path, status and time taken.
> 5. Print a summary: lines per level, failed sign-ins per address, and the slowest request.

:::hint
Use two patterns: one for what every line has, ending in `(?<rest>.*)`, and one for requests, tried on the message. For the address, let the pattern find four groups of one to three digits, then check in code that each is at most 255. For dates, `Number.isNaN(date.getTime())` finds month 13, but `new Date` turns 30 February into 2 March without complaint. Turn the date back into text with `toISOString()` and compare it with the original.
:::

:::solution Project solution
```js run
const LINE = new RegExp([
  String.raw`^(?<time>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)`,
  String.raw`(?<level>INFO|WARN|ERROR)`,
  String.raw`\[(?<part>[a-z]+)\]`,
  String.raw`(?:(?<ip>\d{1,3}(?:\.\d{1,3}){3}) )?(?<message>\S.*)$`,     // the address is optional
].join(" "));

const REQUEST = /^(?<method>GET|POST|PUT|DELETE) (?<path>\/\S*) (?<status>\d{3}) (?<ms>\d+)ms$/;

const MAX_LINE = 2000;                               // longer than any real line

// Month 13 gives an invalid date, but 30 February quietly becomes 2 March, so compare with what was written.
const sameMoment = (date, time) =>
  !Number.isNaN(date.getTime()) && date.toISOString() === time.replace("Z", ".000Z");

// Returns { entry } or { problem }.
function parseLine(line) {
  if (line.length > MAX_LINE) return { problem: "too long" };
  const match = LINE.exec(line);
  if (!match) return { problem: "not in the expected format" };
  const { time, level, part, ip = null, message } = match.groups;

  const date = new Date(time);
  if (!sameMoment(date, time)) return { problem: `impossible date ${time}` };
  if (ip && ip.split(".").some(n => Number(n) > 255)) return { problem: `impossible address ${ip}` };

  const entry = { time: date, level, part, ip, message };
  const request = REQUEST.exec(message)?.groups;
  if (request) {
    const { method, path, status, ms } = request;
    entry.request = { method, path, status: Number(status), ms: Number(ms) };
  }
  return { entry };
}

function parseLog(text) {
  const entries = [];
  const problems = [];
  for (const [index, line] of text.split(/\r?\n/).entries()) {      // Windows files end lines with \r\n
    if (line.trim() === "") continue;
    const { entry, problem } = parseLine(line);
    if (entry) entries.push(entry);
    else problems.push({ line: index + 1, problem, text: line.slice(0, 60) });
  }
  return { entries, problems };
}

function countBy(items, keyOf) {                    // J25
  const counts = new Map();
  for (const item of items) counts.set(keyOf(item), (counts.get(keyOf(item)) ?? 0) + 1);
  return counts;
}

// ----- try it -----
const log = `2026-12-22T09:14:03Z INFO [web] 192.0.2.10 GET /plants 200 12ms
2026-12-22T09:14:09Z WARN [auth] 203.0.113.45 failed sign-in for "sam"
2026-12-22T09:14:11Z WARN [auth] 203.0.113.45 failed sign-in for "admin"
2026-12-22T09:14:12Z WARN [auth] 198.51.100.7 failed sign-in for "lin"
2026-12-22T09:15:00Z ERROR [db] connection lost, trying again in 5s
2026-12-22T09:15:20Z INFO [web] 192.0.2.10 GET /plants?search=basil 200 840ms
2026-13-45T09:15:21Z INFO [web] started
2026-02-30T09:15:21Z INFO [web] started
2026-12-22T09:15:22Z INFO [web] 999.1.1.1 GET / 200 3ms

    at Server.listen (server.js:10)`;

const { entries, problems } = parseLog(log);
console.log(countBy(entries, e => e.level));
console.log(countBy(entries.filter(e => e.message.startsWith("failed sign-in")), e => e.ip));

const slowest = entries.filter(e => e.request).toSorted((a, b) => b.request.ms - a.request.ms)[0];
console.log(slowest.time.toISOString(), slowest.request);

for (const p of problems) console.log(`line ${p.line}: ${p.problem}`);
```

```text
Map(3) {"INFO" => 2, "WARN" => 3, "ERROR" => 1}
Map(2) {"203.0.113.45" => 2, "198.51.100.7" => 1}
2026-12-22T09:15:20.000Z { method: "GET", path: "/plants?search=basil", status: 200, ms: 840 }
line 7: impossible date 2026-13-45T09:15:21Z
line 8: impossible date 2026-02-30T09:15:21Z
line 9: impossible address 999.1.1.1
line 11: not in the expected format
```

- Building `LINE` from pieces keeps each one short, and `join(" ")` puts in the single spaces between them.
- The pattern finds the *shape* of an address or a date, and code checks the *values*. A pattern for "0 to 255" exists, but it's far harder to read than `Number(n) > 255`.
- The last line is part of a stack trace. Real logs are full of lines like that, so a parser must report them and carry on.
- `text.slice(0, 60)` and `MAX_LINE` stop one enormous line from filling the report.

[Sentinel](/tracks/sentinel) builds a complete security log analyzer around this idea, in C#.
:::

> [!CHALLENGE]
> Join stack trace lines to the entry before them, as `entry.details`, instead of reporting them. Then add a check that warns when one address has three or more failed sign-ins within a minute.

## Quick reference

| You want | Write |
|---|---|
| Exactly this shape | `/^...$/` |
| Digits, letters, spaces | `\d`, `\p{L}` with `u`, `\s` |
| One of, or none of | `[abc]`, `[^abc]` |
| How many | `?` `*` `+` `{3}` `{2,4}`; add `?` for as few as possible |
| This or that | `(?:cat\|dog)` |
| Take a part out | `(?<name>...)`, then `match.groups.name` |
| Yes or no | `pattern.test(text)`, without `g` |
| Every match | `text.matchAll(/.../g)` |
| Swap parts around | `text.replace(/(?<a>..)(?<b>..)/, "$<b>$<a>")` |
| Work out the replacement | `text.replace(/\d+/g, n => n * 2)` |
| Use someone's text | `new RegExp(RegExp.escape(text), "i")` |

## Self-check

**1.** Why does `/\d{4}/.test("123456")` give `true`?

:::answer
The pattern can match anywhere in the text. Add `^` and `$` to check the whole value.
:::

**2.** What's the difference between `.+` and `.+?`

:::answer
`.+` takes as much text as it can and still match; `.+?` takes as little as it can.
:::

**3.** A pattern with the `g` flag gives `true`, then `false`, for the same text. Why?

:::answer
With `g`, `test` starts from where the last match ended. Leave `g` off when you use `test`.
:::

**4.** Why not check for valid dates with only a pattern?

:::answer
A pattern sees characters, not meaning. It can check for digits in the right places, but month 13 or 30 February needs ordinary code.
:::

**5.** What makes a pattern like `/^(a+)+$/` dangerous?

:::answer
The same text can be divided between the two quantifiers in a huge number of ways, and when the match fails, all of them are tried. Time doubles with each character, which can freeze a page or a server.
:::

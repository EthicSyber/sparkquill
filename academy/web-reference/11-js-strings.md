---
title: Strings and text
group: JavaScript
summary: Template literals, the everyday string methods, searching and replacing, splitting and joining, padding, Unicode and emoji, and formatting with Intl.
---
## Making strings

```js
const single = 'It\'s';
const double = "Say \"hi\"";
const name = 'Ada';
const tmpl = `Hello, ${name}! 2 + 2 = ${2 + 2}`;     // template literal
const multi = `Line one
Line two`;
```

## Everyday methods

Strings are immutable: every method returns a **new** string.

| Method | Example | Result |
|---|---|---|
| `length` | `'hello'.length` | `5` |
| `at(i)` | `'hello'.at(-1)` | `'o'` |
| `slice(start, end)` | `'hello'.slice(1, 3)` | `'el'` |
| `toUpperCase()` / `toLowerCase()` | `'Hi'.toUpperCase()` | `'HI'` |
| `trim()` / `trimStart()` / `trimEnd()` | `'  x '.trim()` | `'x'` |
| `includes` / `startsWith` / `endsWith` | `'hello'.includes('ell')` | `true` |
| `indexOf` / `lastIndexOf` | `'banana'.indexOf('a')` | `1` (or `-1`) |
| `split(sep)` | `'a,b'.split(',')` | `['a', 'b']` |
| `replace` / `replaceAll` | `'a-b-c'.replaceAll('-', '+')` | `'a+b+c'` |
| `padStart` / `padEnd` | `'7'.padStart(3, '0')` | `'007'` |
| `repeat(n)` | `'ab'.repeat(3)` | `'ababab'` |
| `localeCompare` | `'a'.localeCompare('b')` | `-1` |

```js run
const csv = ' Ada , Grace,Linus ';
const names = csv.split(',').map((s) => s.trim()).filter(Boolean);
console.log(names);                                     // ['Ada', 'Grace', 'Linus']
console.log(names.join(' · '));
console.log('Title Case'.split(' ').map((w) => w[0]).join(''));   // 'TC'
console.log(`${'Item'.padEnd(10)}|${'42'.padStart(6)}`);
```

## Searching with regular expressions

```js run
const log = 'ERROR 2026-12-20 disk full; WARN 2026-12-21 slow';
console.log(/ERROR/.test(log));                                    // true
console.log(log.match(/\d{4}-\d{2}-\d{2}/g));                       // all dates
for (const m of log.matchAll(/(?<level>[A-Z]+) (?<date>\S+)/g))
  console.log(m.groups.level, m.groups.date);
console.log(log.replace(/\d{4}-(\d{2})-(\d{2})/g, '$2/$1'));        // swap to dd/mm
```

## Unicode and emoji

```js run
const s = 'café 👍🏽';
console.log(s.length);                    // 9: length counts UTF-16 units, not characters
console.log([...s].length);               // 7: code points (the emoji is still 2: thumb + skin tone)
const seg = new Intl.Segmenter('en', { granularity: 'grapheme' });
console.log([...seg.segment(s)].length);  // 6 visible characters → correct for "characters left" counters
console.log('é' === 'e\u0301', 'é'.normalize() === 'e\u0301'.normalize());
```

## Formatting for people

```js run
const n = 1234567.891;
console.log(new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n));
console.log(new Intl.NumberFormat('de-DE').format(n));
console.log(new Intl.DateTimeFormat('en-GB', { dateStyle: 'long' }).format(new Date(2026, 11, 20)));
console.log(new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(-1, 'day'));   // 'yesterday'
console.log(new Intl.ListFormat('en', { type: 'conjunction' }).format(['Ada', 'Grace', 'Linus']));
```

> [!PITFALL]
> Never build HTML by gluing strings with user input (`el.innerHTML = '<b>' + name + '</b>'`). Set `textContent`, or create elements; see [the DOM](/web-reference/js-dom).

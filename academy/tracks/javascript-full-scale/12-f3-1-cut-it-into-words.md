---
title: "F3.1: Cut it into words"
group: "Level 3: Engine (smeltpack)"
summary: Start a bundler of your own with a lexer that reads JavaScript exactly like the tools that everybody uses - checked against 5,297 real files and 9.3 million words.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

In this level, you'll build **smeltpack**, a bundler. It reads a program made of many modules, finds out what's needed, and writes one file. At the end, it can do this with real packages, and also with itself:

```text
$ smeltpack demo/src/main.js -m -o demo/dist/app.js
644 modules, 8.8 kB in demo/dist/app.js, 168 ms
```

A bundler has to understand JavaScript. The first step is to cut a text into words:

```text
$ node src/main.ts words lab/demo.js
1:1    name        const
1:7    name        rate
1:12   punctuator  =
1:14   name        total
1:20   punctuator  /
1:22   name        count
1:27   punctuator  ;
2:1    name        const
2:7    name        parts
2:13   punctuator  =
2:15   name        text
2:19   punctuator  .
2:20   name        split
2:25   punctuator  (
2:26   regex       /[/,]/g
2:33   punctuator  )
2:34   punctuator  ;
...
```

## What you'll learn

- What a **lexer** is, and why it comes before everything else
- Sticky regular expressions: "match exactly here"
- The one question that a lexer for JavaScript can't answer
- How to test against a program that's known to be right
- Error messages that show the place

## The plan for this level

| Lesson | smeltpack can now... |
|---|---|
| F3.1 | cut a file into words |
| F3.2 | turn the words into a tree |
| F3.3 | find all modules, and connect their names |
| F3.4 | write them into one file |
| F3.5 | leave out what nobody uses |
| F3.6 | lead an error back to its place, be fast, and be published |

At the end, it has about 3,700 lines, and no dependencies when it runs. That's more than in the last two levels, but most of it is one large file, the parser, with many small and similar parts.

**A bundler is an engine**: others build on it. If it makes a mistake, the mistake appears in somebody else's program, and they'd never look for it here. So there's one rule for the whole level: we don't believe that our code is right, we compare it. With acorn (the parser that many tools use), with Node, and with other bundlers.

## Break it: one regular expression

How hard can it be? One pattern for all kinds of words:

```js
const WORD = /\s+|\/\/.*|\/\*[^]*?\*\/|"[^"]*"|'[^']*'|`[^`]*`|\/[^/\n]+\/\w*|[\w$]+|[^\s\w$]/g;
```

It works for the first line that you try. Here are five more:

```text
a = b / c       a  =  b  /  c
a = b / c / d   a  =  b  / c /  d
"say \"hi\""    "say \"  hi  \  ""
/[/,]/          /[/  ,  ]  /
`${`x`}`        `${`  x  `}`
```

Only the first one is right. In the second, two divisions have become the regular expression `/ c /`. In the last, a template inside a template is cut in the middle.

You could repair each of them. But the second one is special. `/ c /` **is** a regular expression in `x = / c /`, and two divisions in `b / c / d`. The letters are the same, so no pattern can tell them apart. Keep that in mind for step 3.

## Step 1: one word at a time

Our lexer is one function. It gets the text and a place, and returns the word at this place:

```ts
export type Kind =
  "name" | "private" | "number" | "bigint" | "string" | "regex" | "template" | "punctuator" | "end";

export interface Token {
  readonly kind: Kind;
  readonly start: number;
  readonly end: number;
  /** A name without escapes, a string without quotes, a punctuator as it is. */
  readonly value: string;
  /** Is there a new line between this token and the one before? Sometimes that's as good as a semicolon. */
  readonly newLine: boolean;
  /** Written with an escape, such as \u0061wait. It's never a keyword then. */
  readonly escaped: boolean;
}
```

It doesn't remember anything, there's no "current state". That will be useful in the next lesson, since the parser can look at a word, change its mind, and look again.

The names, numbers and spaces are found by regular expressions, but with the flag `y`, for "sticky". Normally, a pattern searches from a place **onwards**. With `y`, it only matches **at** the place:

```ts
/** What the pattern finds at exactly this place. */
function match(pattern: RegExp, text: string, at: number): string | null {
  pattern.lastIndex = at;
  return pattern.exec(text)?.[0] ?? null;
}
```

> [!NOTE]
> `lastIndex` is part of the pattern object. Two callers that share a pattern can get in each other's way with it. Here it's safe, because we always set it right before we use it, and nothing can come between these two lines.

Three details that you only find in the specification, or by comparing:

- **`a?.5:1`** isn't optional chaining. `?.` followed by a digit is a `?` and the number `.5`.
- **`3in x`** is a mistake, and not "3" and "in". Right after a number, there may be no name.
- **Names aren't only a to z.** `ünïcode` is a fine name, and so is `\u0069f`: that's `if`, written with an escape. `\p{ID_Start}` and `\p{ID_Continue}` with the flag `u` are exactly the letters that the language allows.

```ts
const plain = match(PLAIN_NAME, text, start);
if (plain !== null) {
  const next = text.charCodeAt(start + plain.length);
  // Nearly all names end here. Only an escape or a letter from outside of ASCII needs a closer look.
  if (next < 128 && next !== 92) return token("name", start + plain.length, plain);
  if (Number.isNaN(next)) return token("name", start + plain.length, plain);
}
```

This part isn't needed for a right answer. It's for speed: nearly every name in the world consists of a to z and digits, and the pattern for these is much simpler. Only when something unusual follows do we take the slow way.

## Step 2: strings, templates and escapes

A string is more than what's between the quotes. `"\x41\u0042"` is `AB`, and a backslash at the end of a line means nothing at all. We need the real value later: `import "./\x61.js"` is an import of `./a.js`.

```ts
/** Reads an escape that starts with the backslash at this place. */
function readEscape(text: string, at: number): { end: number; value: string } | null {
  const c = text.charAt(at + 1);
  if (c === "\r" && text.charAt(at + 2) === "\n") return { end: at + 3, value: "" };
  if (NEW_LINE.test(c)) return { end: at + 2, value: "" };
  if (c === "0" && !/\d/.test(text.charAt(at + 2))) return { end: at + 2, value: "\0" };
  if (c === "u" || c === "x") {
    const code = match(CODE, text, at + 1);
    if (code === null) return null;
    const value = parseInt(code.replace(/[^\da-fA-F]/g, ""), 16);
    return value > 0x10ffff ? null : { end: at + 1 + code.length, value: String.fromCodePoint(value) };
  }
  if (/\d/.test(c)) return null; // the old octal way, which modules don't have
  const whole = String.fromCodePoint(text.codePointAt(at + 1) ?? 0);
  return { end: at + 1 + whole.length, value: SHORT[c] ?? whole };
}
```

It returns `null` when an escape isn't allowed, and doesn't throw. That's because of templates. `` `\unicorn` `` is a mistake, but in `` tag`\unicorn` `` it's allowed, as the tag may want to see the raw text. The lexer doesn't know whether there was a tag, so it leaves the decision to those who do.

A template also is several words. `` `a${b}c` `` has the pieces `` `a${ ``, then `b`, then `` }c` ``. In between, there can be anything, even another template.

## Step 3: guess, and know that you're guessing

So is a `/` a division or the start of a regular expression? **It depends on what the grammar expects.** After a value, only an operator can follow. Everywhere else, a value has to come.

`lex` doesn't know the grammar, so it always says "punctuator". Then there are two functions for whoever knows better: `lexRegex` reads a regular expression at this place, and `templatePart` goes on in a template after a `}`.

To look at the words of a file, we have no parser yet, and we have to guess from the word before:

```ts
/** All tokens of a file, for looking at them. Without a parser, / and } can only be guessed. */
import { lex, lexRegex, templatePart, type Token } from "./lexer.ts";

const BEFORE_A_VALUE = new Set(
  "return typeof instanceof in of new delete void throw case do else yield await default extends".split(" "),
);

export function* words(text: string): Generator<Token> {
  const open: string[] = []; // the brackets that are open, to find the end of ${ }
  let before: Token | null = null;
  for (let at = 0; ;) {
    let token = lex(text, at);
    if (token.kind === "end") return;
    if (token.value === "}" && token.kind === "punctuator" && open.pop() === "${") {
      token = templatePart(text, token.start, token.newLine);
    } else if (token.kind === "punctuator" && token.value.startsWith("/") && !endsValue(before)) {
      token = lexRegex(text, token.start);
    }
    if (token.kind === "punctuator" && token.value === "{") open.push("{");
    if (token.kind === "template" && text.endsWith("${", token.end)) open.push("${");
    yield token;
    before = token;
    at = token.end;
  }
}

/** After a value, a slash divides. After anything else, it starts a regular expression. */
function endsValue(before: Token | null): boolean {
  if (before === null) return false;
  if (before.kind === "name") return !BEFORE_A_VALUE.has(before.value);
  if (before.kind === "punctuator") return [")", "]", "}", "++", "--"].includes(before.value);
  return true;
}
```

This is what most syntax highlighters do. And it's wrong here:

```js
if (ok) /[/]/.test(text);
```

```text
1:7    punctuator  )
1:9    punctuator  /
1:10   punctuator  [
1:11   regex       /]/
```

After `)`, there's usually a division, as in `(a + b) / 2`. After the `)` of an `if`, it's a new statement. **In the next lesson, the parser will answer this question instead of guessing**, and `words.ts` can go.

## Step 4: compare with a million words

Example tests are good for the cases that you've thought of. For the others, there's a **reference**: acorn has been reading JavaScript for more than ten years. If both cut a file in the same places, then either both are right, or they make the same mistake.

```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { tokenizer } from "acorn";
import { words } from "../src/core/words.ts";
import { realFiles } from "./files.ts";

test("the same words as acorn in real code", () => {
  let compared = 0;
  for (const { file, text } of realFiles()) {
    // acorn cuts templates into smaller pieces, so only compare what's outside of them
    const theirs = new Set<string>();
    for (const { start, end } of tokenizer(text, { ecmaVersion: 2025, sourceType: "module" })) {
      theirs.add(`${start}-${end}`);
    }
    for (const { kind, start, end } of words(text)) {
      if (kind === "template") continue;
      if (!theirs.has(`${start}-${end}`)) {
        assert.fail(`${file}: acorn has nothing like ${text.slice(start, end)} at ${start}`);
      }
      compared++;
    }
  }
  assert.ok(compared > 100_000, `${compared} words`);
});
```

The files are the packages that we've installed anyway, 2.4 MB of code. I've also let it run over 5,297 files of lodash, date-fns, three.js, zod, Vue, React, Svelte and others:

```text
files: 5297, different: 0, words: 9304728
acorn needs 1.5 s, and smeltpack 1.4 s, for 52 MB
```

9.3 million words, and the guess from step 3 was right each time. That's worth a thought. "It works with all the code that I have" was true for the guess, and it's wrong nevertheless. `if (ok) /[/]/` is allowed, somebody will write it, and then they'll get a message that makes no sense.

The comparison also didn't find a bug that I had. I'd read `\u0069f` as one long code, `\u69f`, which is a letter in Arabic. None of the 5,297 files has an escape in a name. A small example test has found it. **You need both**: examples for the strange cases, and a reference for the sheer mass.

## Step 5: errors with a place

```ts
/** What a person needs to find the place: file, line, and the line itself with a mark under it. */
export function describe(error: CodeError, file: string, text: string): string {
  const { line, column } = placeOf(text, error.at);
  const code = text.split(/\r\n|[\n\r\u2028\u2029]/)[line - 1] ?? "";
  const from = Math.max(0, column - 60);
  const shown = code.slice(from, from + 100);
  return `${file}:${line}:${column + 1}: ${error.problem}\n\n  ${shown}\n  ${" ".repeat(column - from)}^`;
}
```

```text
$ node src/main.ts words bad.js
bad.js:1:9: this string has no end

  let b = "oops;
          ^
```

The lexer only knows a number: "the problem is at 8". The line, the column and the text are worked out when there's really something to show. So the fast way doesn't pay for the rare one.

## Practice

**1.** Write `colored(text)`, which returns the same text with colors for the terminal: keywords, strings, numbers and regular expressions. Nothing may be missing, also no space and no comment. How do you test that?

:::hint
The comments aren't in the words. But you know where each word starts and where the last one has ended.
:::

:::solution
```ts
const KEYWORDS = new Set("const let var function return if else for while import export class new".split(" "));
const COLORS = { string: 32, template: 32, number: 33, bigint: 33, regex: 35 } as const;

export function colored(text: string): string {
  let result = "";
  let end = 0;
  for (const token of words(text)) {
    const code = text.slice(token.start, token.end);
    const color = KEYWORDS.has(code) ? 36 : COLORS[token.kind as keyof typeof COLORS];
    result += `\x1b[90m${text.slice(end, token.start)}\x1b[0m`; // spaces and comments
    result += color ? `\x1b[${color}m${code}\x1b[0m` : code;
    end = token.end;
  }
  return result + text.slice(end);
}
```

The test is one line: take the colors out again, and it has to be the text you started with. Try it with a whole folder of files.
:::

**2.** `>>>=` is in the list of punctuators before `>>>`, and that one before `>>`. What happens if somebody sorts the list by the alphabet?

:::answer
`>` would come first and win every time, so `a >>>= b` would be `>`, `>`, `>=`. The test "longest wins" would fail. If you don't want to depend on the order of a list, sort it by length in the program.
:::

**3.** Why does a token have `newLine`? The spaces are thrown away, so why not the new lines?

:::answer
Because they have a meaning. `return` and `a` on two lines are two statements, and on one line they're one. The parser needs to know it. Whether it was one new line or ten makes no difference, so yes or no is enough.
:::

## The files

You'll need these packages. None of them are needed when smeltpack runs, they're for checking and comparing. Some of them only get their turn in later lessons:

```text
npm install --save-dev typescript@6 @types/node@24 eslint typescript-eslint prettier acorn rollup esbuild zod lodash-es d3 date-fns test262-parser-tests @jridgewell/trace-mapping
```

:::solution package.json
```json
{
  "name": "smeltpack",
  "version": "0.1.0",
  "description": "A bundler: reads JavaScript modules, throws away what's unused, and writes one file",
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
    "@jridgewell/trace-mapping": "^0.3.31",
    "@types/node": "^24.19.5",
    "acorn": "^8.19.2",
    "d3": "^7.9.2",
    "date-fns": "^4.4.0",
    "esbuild": "^0.28.2",
    "eslint": "^10.17.0",
    "lodash-es": "^4.18.1",
    "prettier": "^3.10.3",
    "rollup": "^5.2.1",
    "test262-parser-tests": "^0.0.5",
    "typescript": "^6.0.3",
    "typescript-eslint": "^8.77.0",
    "zod": "^4.6.7"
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

:::solution src/core/lexer.ts
```ts
/** Cuts JavaScript into its words. Each call looks at one place in the text and remembers nothing. */
import { CodeError } from "./problem.ts";

export type Kind =
  "name" | "private" | "number" | "bigint" | "string" | "regex" | "template" | "punctuator" | "end";

export interface Token {
  readonly kind: Kind;
  readonly start: number;
  readonly end: number;
  /** A name without escapes, a string without quotes, a punctuator as it is. */
  readonly value: string;
  /** Is there a new line between this token and the one before? Sometimes that's as good as a semicolon. */
  readonly newLine: boolean;
  /** Written with an escape, such as \u0061wait. It's never a keyword then. */
  readonly escaped: boolean;
}

/** The longest ones first, so that >>>= isn't read as > > >=. */
const PUNCTUATORS = (
  ">>>= ... === !== **= <<= >>= >>> &&= ||= ??= => == != <= >= && || ?? ?. ++ -- += -= *= /= %= &= |= ^= " +
  "<< >> ** { } ( ) [ ] ; , < > + - * / % & | ^ ! ~ ? : = . @"
).split(" ");
const BY_FIRST = new Map<string, string[]>();
for (const p of PUNCTUATORS) BY_FIRST.set(p.charAt(0), [...(BY_FIRST.get(p.charAt(0)) ?? []), p]);

const SPACE = /(?:[\t\v\f \u00a0\ufeff\p{Zs}]|\/\/[^\n\r\u2028\u2029]*)+/uy;
const NEW_LINE = /[\n\r\u2028\u2029]/;
const NAME =
  /(?:[\p{ID_Start}$_]|\\u(?:[\da-fA-F]{4}|\{[\da-fA-F]+\}))(?:[\p{ID_Continue}$\u200c\u200d]|\\u(?:[\da-fA-F]{4}|\{[\da-fA-F]+\}))*/uy;
const PLAIN_NAME = /[A-Za-z$_][\w$]*/y;
const DIGITS = String.raw`\d(?:_?\d)*`;
const NUMBER = new RegExp(
  [
    String.raw`0[xX][\da-fA-F](?:_?[\da-fA-F])*n?`,
    String.raw`0[oO][0-7](?:_?[0-7])*n?`,
    String.raw`0[bB][01](?:_?[01])*n?`,
    String.raw`(?:0|[1-9](?:_?\d)*)n`,
    String.raw`(?:(?:0|[1-9](?:_?\d)*)(?:\.(?:${DIGITS})?)?|\.${DIGITS})(?:[eE][+-]?${DIGITS})?`,
  ].join("|"),
  "y",
);

/** The next token at or after this place. A slash is always a punctuator here: only the parser knows better. */
export function lex(text: string, from: number): Token {
  const { at: start, newLine } = skip(text, from);
  const token = (kind: Kind, end: number, value: string, escaped = false): Token => ({
    kind,
    start,
    end,
    value,
    newLine,
    escaped,
  });
  if (start >= text.length) return token("end", start, "");
  const first = text.charAt(start);

  const plain = match(PLAIN_NAME, text, start);
  if (plain !== null) {
    const next = text.charCodeAt(start + plain.length);
    // Nearly all names end here. Only an escape or a letter from outside of ASCII needs a closer look.
    if (next < 128 && next !== 92) return token("name", start + plain.length, plain);
    if (Number.isNaN(next)) return token("name", start + plain.length, plain);
  }
  if ((first >= "0" && first <= "9") || (first === "." && /\d/.test(text.charAt(start + 1)))) {
    const number = match(NUMBER, text, start) ?? "";
    const end = start + number.length;
    if (number === "" || match(NAME, text, end) !== null || /\d/.test(text.charAt(end))) {
      throw new CodeError("this isn't a number", start);
    }
    return token(number.endsWith("n") ? "bigint" : "number", end, number.replaceAll("_", ""));
  }
  if (first === '"' || first === "'") {
    const { end, value } = quoted(text, start + 1, first);
    return token("string", end, value);
  }
  if (first === "`") return templatePart(text, start, newLine);
  const punctuator = BY_FIRST.get(first)?.find((p) => text.startsWith(p, start));
  if (punctuator !== undefined) {
    // a?.5:1 is a question with .5 in it
    const question = punctuator === "?." && /\d/.test(text.charAt(start + 2));
    return token("punctuator", start + (question ? 1 : punctuator.length), question ? "?" : punctuator);
  }
  const isPrivate = first === "#";
  const name = match(NAME, text, start + (isPrivate ? 1 : 0));
  if (name === null) throw new CodeError(`this character has no place here: ${JSON.stringify(first)}`, start);
  const value = unescapeName(name, start);
  return token(
    isPrivate ? "private" : "name",
    start + name.length + (isPrivate ? 1 : 0),
    value,
    value !== name,
  );
}

/** Goes past spaces and comments. */
function skip(text: string, from: number): { at: number; newLine: boolean } {
  let at = from;
  let newLine = false;
  if (at === 0 && text.startsWith("#!")) at += /^.*/.exec(text)?.[0].length ?? 0;
  for (;;) {
    const c = text.charCodeAt(at);
    if (c === 32) at++;
    else if (c === 10 || c === 13 || c === 0x2028 || c === 0x2029) {
      newLine = true;
      at++;
    } else if (c === 47 && text.charCodeAt(at + 1) === 42) {
      const end = text.indexOf("*/", at + 2);
      if (end === -1) throw new CodeError("this comment has no end", at);
      newLine ||= NEW_LINE.test(text.slice(at, end));
      at = end + 2;
    } else if (c === 9 || c === 47 || c === 11 || c === 12 || c > 127) {
      const space = match(SPACE, text, at);
      if (space === null) return { at, newLine };
      at += space.length;
    } else return { at, newLine };
  }
}

/** The parser has seen a / where a value has to be, so it's the start of a regular expression. */
export function lexRegex(text: string, start: number): Token {
  let inClass = false;
  for (let at = start + 1; ; at++) {
    const c = text.charAt(at);
    if (c === "" || NEW_LINE.test(c)) throw new CodeError("this regular expression has no end", start);
    if (c === "\\") at++;
    else if (c === "[") inClass = true;
    else if (c === "]") inClass = false;
    else if (c === "/" && !inClass) {
      const flags = match(PLAIN_NAME, text, at + 1) ?? "";
      const end = at + 1 + flags.length;
      return { kind: "regex", start, end, value: text.slice(start, end), newLine: false, escaped: false };
    }
  }
}

/** A piece of a template: from ` or } up to the next \${ or the last `. The value is the text as it's written. */
export function templatePart(text: string, start: number, newLine = false): Token {
  for (let at = start + 1; at < text.length; at++) {
    const c = text.charAt(at);
    if (c === "\\") at++;
    else if (c === "`" || (c === "$" && text.charAt(at + 1) === "{")) {
      const value = text.slice(start + 1, at).replace(/\r\n?/g, "\n");
      return { kind: "template", start, end: at + (c === "`" ? 1 : 2), value, newLine, escaped: false };
    }
  }
  throw new CodeError("this template has no end", start);
}

const SHORT: Readonly<Record<string, string>> = { n: "\n", t: "\t", r: "\r", b: "\b", v: "\v", f: "\f" };

function quoted(text: string, from: number, quote: string): { end: number; value: string } {
  let value = "";
  let plainFrom = from;
  for (let at = from; ;) {
    const c = text.charAt(at);
    if (c === quote) return { end: at + 1, value: value + text.slice(plainFrom, at) };
    if (c === "" || c === "\n" || c === "\r") throw new CodeError("this string has no end", from - 1);
    if (c !== "\\") at++;
    else {
      const escape = readEscape(text, at);
      if (escape === null) throw new CodeError("this escape isn't allowed", at);
      value += text.slice(plainFrom, at) + escape.value;
      plainFrom = at = escape.end;
    }
  }
}

/** What a piece of a template means. null if there's an escape that only a tag may see. */
export function cook(raw: string): string | null {
  let value = "";
  for (let at = 0; at < raw.length;) {
    if (raw.charAt(at) !== "\\") value += raw.charAt(at++);
    else {
      const escape = readEscape(raw, at);
      if (escape === null) return null;
      value += escape.value;
      at = escape.end;
    }
  }
  return value;
}

const CODE = /u\{([\da-fA-F]+)\}|u([\da-fA-F]{4})|x([\da-fA-F]{2})/y;

/** Reads an escape that starts with the backslash at this place. */
function readEscape(text: string, at: number): { end: number; value: string } | null {
  const c = text.charAt(at + 1);
  if (c === "\r" && text.charAt(at + 2) === "\n") return { end: at + 3, value: "" };
  if (NEW_LINE.test(c)) return { end: at + 2, value: "" };
  if (c === "0" && !/\d/.test(text.charAt(at + 2))) return { end: at + 2, value: "\0" };
  if (c === "u" || c === "x") {
    const code = match(CODE, text, at + 1);
    if (code === null) return null;
    const value = parseInt(code.replace(/[^\da-fA-F]/g, ""), 16);
    return value > 0x10ffff ? null : { end: at + 1 + code.length, value: String.fromCodePoint(value) };
  }
  if (/\d/.test(c)) return null; // the old octal way, which modules don't have
  const whole = String.fromCodePoint(text.codePointAt(at + 1) ?? 0);
  return { end: at + 1 + whole.length, value: SHORT[c] ?? whole };
}

function unescapeName(name: string, start: number): string {
  if (!name.includes("\\")) return name;
  const value = name.replace(/\\u(?:\{([^}]+)\}|(.{4}))/g, (_, long?: string, short?: string) =>
    String.fromCodePoint(Math.min(parseInt(long ?? short ?? "", 16), 0x10ffff)),
  );
  if (!/^[\p{ID_Start}$_][\p{ID_Continue}$\u200c\u200d]*$/u.test(value)) {
    throw new CodeError("this escape isn't a letter", start);
  }
  return value;
}

/** What the pattern finds at exactly this place. */
function match(pattern: RegExp, text: string, at: number): string | null {
  pattern.lastIndex = at;
  return pattern.exec(text)?.[0] ?? null;
}
```
:::

:::solution src/core/problem.ts
```ts
/** A mistake in somebody's code, with the place where it is. */
export class CodeError extends Error {
  override name = "CodeError";
  readonly problem: string;
  readonly at: number;
  constructor(problem: string, at: number) {
    super(`${problem} (at ${at})`);
    this.problem = problem;
    this.at = at;
  }
}

/** Lines count from 1, and columns from 0, as in all tools for JavaScript. */
export function placeOf(text: string, at: number): { line: number; column: number } {
  const before = text.slice(0, at).split(/\r\n|[\n\r\u2028\u2029]/);
  return { line: before.length, column: before.at(-1)?.length ?? 0 };
}

/** What a person needs to find the place: file, line, and the line itself with a mark under it. */
export function describe(error: CodeError, file: string, text: string): string {
  const { line, column } = placeOf(text, error.at);
  const code = text.split(/\r\n|[\n\r\u2028\u2029]/)[line - 1] ?? "";
  const from = Math.max(0, column - 60);
  const shown = code.slice(from, from + 100);
  return `${file}:${line}:${column + 1}: ${error.problem}\n\n  ${shown}\n  ${" ".repeat(column - from)}^`;
}
```
:::

:::solution src/core/words.ts
```ts
/** All tokens of a file, for looking at them. Without a parser, / and } can only be guessed. */
import { lex, lexRegex, templatePart, type Token } from "./lexer.ts";

const BEFORE_A_VALUE = new Set(
  "return typeof instanceof in of new delete void throw case do else yield await default extends".split(" "),
);

export function* words(text: string): Generator<Token> {
  const open: string[] = []; // the brackets that are open, to find the end of ${ }
  let before: Token | null = null;
  for (let at = 0; ;) {
    let token = lex(text, at);
    if (token.kind === "end") return;
    if (token.value === "}" && token.kind === "punctuator" && open.pop() === "${") {
      token = templatePart(text, token.start, token.newLine);
    } else if (token.kind === "punctuator" && token.value.startsWith("/") && !endsValue(before)) {
      token = lexRegex(text, token.start);
    }
    if (token.kind === "punctuator" && token.value === "{") open.push("{");
    if (token.kind === "template" && text.endsWith("${", token.end)) open.push("${");
    yield token;
    before = token;
    at = token.end;
  }
}

/** After a value, a slash divides. After anything else, it starts a regular expression. */
function endsValue(before: Token | null): boolean {
  if (before === null) return false;
  if (before.kind === "name") return !BEFORE_A_VALUE.has(before.value);
  if (before.kind === "punctuator") return [")", "]", "}", "++", "--"].includes(before.value);
  return true;
}
```
:::

:::solution src/main.ts
```ts
/** The command line. */
import { readFile } from "node:fs/promises";
import { CodeError, describe, placeOf } from "./core/problem.ts";
import { words } from "./core/words.ts";

const HELP = "smeltpack words FILE     every word of a file, with its place";

const [command, file] = process.argv.slice(2);
if (command === "words" && file !== undefined) await show(file);
else {
  console.log(HELP);
  process.exitCode = 2;
}

async function show(file: string): Promise<void> {
  const text = await readFile(file, "utf8");
  try {
    for (const token of words(text)) {
      const { line, column } = placeOf(text, token.start);
      const code = text.slice(token.start, token.end);
      console.log(`${`${line}:${column + 1}`.padEnd(7)}${token.kind.padEnd(12)}${code}`);
    }
  } catch (error) {
    if (!(error instanceof CodeError)) throw error;
    console.error(describe(error, file, text));
    process.exitCode = 1;
  }
}
```
:::

:::solution lab/demo.js
```js
const rate = total / count; // not a regular expression
const parts = text.split(/[/,]/g);
const label = `${parts.length} of ${count}`;
```
:::

:::solution lab/one-regex.js
```js
// One regular expression that cuts JavaScript into words. Nearly.
const WORD = /\s+|\/\/.*|\/\*[^]*?\*\/|"[^"]*"|'[^']*'|`[^`]*`|\/[^/\n]+\/\w*|[\w$]+|[^\s\w$]/g;

for (const code of ["a = b / c", "a = b / c / d", '"say \\"hi\\""', "/[/,]/", "`${`x`}`"]) {
  console.log(
    code.padEnd(15),
    code
      .match(WORD)
      .filter((w) => w.trim())
      .join("  "),
  );
}
```
:::

:::solution test/files.ts
```ts
/** Real code to test with: the modules of the tools that we've installed anyway. */
import { globSync, readFileSync } from "node:fs";
import { join } from "node:path";

const HERE = join(import.meta.dirname, "../node_modules");

export function* realFiles(): Generator<{ file: string; text: string }> {
  for (const file of globSync(["acorn/dist/*.mjs", "rollup/dist/es/**/*.js", "prettier/*.mjs"], {
    cwd: HERE,
  })) {
    yield { file, text: readFileSync(join(HERE, file), "utf8") };
  }
}
```
:::

:::solution test/lexer.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { cook, lex, type Token } from "../src/core/lexer.ts";
import { CodeError, describe } from "../src/core/problem.ts";
import { words } from "../src/core/words.ts";

const cut = (text: string) => [...words(text)].map(({ start, end }) => text.slice(start, end));
const one = (text: string): Token => lex(text, 0);

const examples: [string, string[]][] = [
  ["a>>>=b", ["a", ">>>=", "b"]],
  ["a?.b", ["a", "?.", "b"]],
  ["a?.5:1", ["a", "?", ".5", ":", "1"]],
  ["x = a / b / c", ["x", "=", "a", "/", "b", "/", "c"]],
  ["x = /b/ / c", ["x", "=", "/b/", "/", "c"]],
  ["return /[/]/g", ["return", "/[/]/g"]],
  ["`a${`b${{}}`}c`", ["`a${", "`b${", "{", "}", "}`", "}c`"]],
  ["#!/usr/bin/env node\na", ["a"]],
  ["a /* b\n */ c // d", ["a", "c"]],
  ["1..toString()", ["1.", ".", "toString", "(", ")"]],
  ["#secret in ünïcode", ["#secret", "in", "ünïcode"]],
];
for (const [text, expected] of examples) {
  test(`words of ${JSON.stringify(text)}`, () => {
    assert.deepEqual(cut(text), expected);
  });
}

test("numbers of all kinds", () => {
  for (const text of ["0", "1_000", ".5", "5.", "1e-7", "0xFF", "0b1_0", "0o17"]) {
    assert.deepEqual([one(text).kind, one(text).end], ["number", text.length]);
  }
  assert.equal(one("9_007n").kind, "bigint");
  for (const text of ["3in", "1__0", "1_", "0x", "08", "1e", "0b2", "1.5n"]) {
    assert.throws(() => one(text), /isn't a number/, text);
  }
});

test("strings and their escapes", () => {
  assert.equal(
    one(String.raw`"\x41\u0042\u{1F525}\n\q\
!"`).value,
    "AB🔥\nq!",
  );
  for (const text of ['"a', '"a\nb"', String.raw`"\u{110000}"`, String.raw`"\8"`]) {
    assert.throws(() => one(text), CodeError);
  }
  assert.equal(cook(String.raw`a\tb`), "a\tb");
  assert.equal(cook(String.raw`\unicorn`), null); // a tag may see it, everybody else may not
});

test("a new line is remembered, also one inside of a comment", () => {
  assert.equal(lex("a\nb", 1).newLine, true);
  assert.equal(lex("a /*\n*/ b", 1).newLine, true);
  assert.equal(lex("a b", 1).newLine, false);
});

test("a name with an escape is the same name, but never a keyword", () => {
  const token = one(String.raw`\u0069f`);
  assert.deepEqual([token.value, token.escaped], ["if", true]);
});

test("a mistake is shown where it is", () => {
  const text = 'let a = 1;\nlet b = "oops;\n';
  try {
    cut(text);
    assert.fail();
  } catch (error) {
    assert.ok(error instanceof CodeError);
    assert.equal(
      describe(error, "a.js", text),
      'a.js:2:9: this string has no end\n\n  let b = "oops;\n          ^',
    );
  }
});
```
:::

:::solution test/reference.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { tokenizer } from "acorn";
import { words } from "../src/core/words.ts";
import { realFiles } from "./files.ts";

test("the same words as acorn in real code", () => {
  let compared = 0;
  for (const { file, text } of realFiles()) {
    // acorn cuts templates into smaller pieces, so only compare what's outside of them
    const theirs = new Set<string>();
    for (const { start, end } of tokenizer(text, { ecmaVersion: 2025, sourceType: "module" })) {
      theirs.add(`${start}-${end}`);
    }
    for (const { kind, start, end } of words(text)) {
      if (kind === "template") continue;
      if (!theirs.has(`${start}-${end}`)) {
        assert.fail(`${file}: acorn has nothing like ${text.slice(start, end)} at ${start}`);
      }
      compared++;
    }
  }
  assert.ok(compared > 100_000, `${compared} words`);
});
```
:::

`.prettierrc` is `{ "printWidth": 110 }`, as before. `.gitignore` has four lines: `node_modules`, `dist`, `bin` and `out`. Prettier and Git both leave these folders alone, and later we'll write our bundles there.

## Self-check

> [!CHECK]
> - Why can't a lexer know whether a `/` is a division?
> - What does the flag `y` change?
> - What does a reference find that examples don't, and the other way round?
> - Why does the lexer return places, and not lines and columns?

## Checkpoint

A text has become words. But `a + b * c` is still five words in a row, and nobody knows what belongs together. Next: [F3.2: Grow a tree](/tracks/javascript-full-scale/f3-2-grow-a-tree).

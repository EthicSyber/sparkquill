---
title: "F1.2: Rules, and a policy you can trust"
group: "Level 1: Solid (tinderlock)"
summary: Find what's wrong with a package - a table of rules checked by the compiler, a small library that turns JSON into types, licence expressions, and exceptions that run out.
decks: [web-dev]
labs: [javascript-repl-basics]
tags: [javascript, web]
---
## What you'll build

```text
$ tinderlock check
medium  better-sqlite3 12.11.1 runs a script on your computer when it's installed
        fix:  read the script, and add the name to "scripts" if you agree with it  [install-script]
medium  fsevents 2.3.3 runs a script on your computer when it's installed
        way:  vite > fsevents
        fix:  read the script, and add the name to "scripts" if you agree with it  [install-script]
low     har-validator 5.1.5 was given up by its authors: this library is no longer supported
        way:  request > har-validator
        fix:  look for a newer version or a successor  [deprecated]
...
256 packages: 6 open, 0 accepted
```

You decide what's fine, in a file called `tinderlock.json`. Every exception needs a reason and a last day.

## What you'll learn

- A table of rules that the compiler keeps complete, with `satisfies`
- **Shapes**: a hundred lines that turn JSON into data with a type, and the type comes for free
- Reading a small language with one function per level
- Measuring how similar two words are
- Testing a rule in both directions

## Step 1: what can go wrong?

These are the ways in which a line of a lockfile can hurt you:

| Rule | What it finds | Why it matters |
|---|---|---|
| `checksum` | no `integrity` | nobody notices if the content is replaced |
| `source` | a download from an unexpected address | a changed line in a file that nobody reads in a review |
| `install-script` | code that runs at installation | it runs before you've used the package even once |
| `license` | a licence you can't use | expensive later |
| `deprecated` | authors who've given up | nobody will fix the next hole |
| `lookalike` | `expres`, `raect` | names made for people who mistype |

The second deserves a closer look. Your lockfile changes in nearly every update, by hundreds of lines, and people scroll past. A contributor could change one `resolved` to their own server and put the fitting checksum below it. The name still says `qs`, and `npm ci` downloads something else. So the rule works out the **one** right address and compares:

```ts
source: {
  severity: "high",
  check: (p, { registry }) => {
    if (p.resolved === null || p.resolved === addressOf(p, registry)) return null;
    return {
      problem: `is downloaded from ${p.resolved}`,
      fix: `find out who changed this line. The registry has it at ${addressOf(p, registry)}`,
    };
  },
},
```

There's no list of bad servers. The rule knows the good answer, and everything else is a finding. That's shorter, and nobody can think of a way around it.

## Step 2: a table that can't have holes

A rule is a function that gets a package, and returns a problem or `null`:

```ts
export interface Problem {
  readonly problem: string;
  readonly fix: string;
}

export interface Rule {
  readonly severity: Severity; // unless the policy says otherwise
  readonly check: (p: Package, limits: Limits) => Problem | null;
}
```

All rules are in one object:

```ts
export const rules = {
  checksum: { severity: "high", check: (p) => ... },
  source: { severity: "high", check: (p, { registry }) => ... },
  ...
} satisfies Record<string, Rule>;

export type RuleName = keyof typeof rules;
```

`satisfies` checks that every entry is a `Rule`, and then **forgets nothing**. If you'd written `const rules: Record<string, Rule>`, the type would only know that there are some names. This way `RuleName` is exactly `"checksum" | "source" | "install-script" | ...`, and it grows by itself with every rule.

That pays off in the tests. Each rule needs examples that it has to catch:

```ts
const CAUGHT: Record<RuleName, Record<string, Entry>> = {
  checksum: { "node_modules/qs": { ...GOOD, integrity: undefined } },
  ...
```

Write a rule and forget its example, and the test file doesn't compile. A rule that never finds anything looks exactly like a project without problems. An example is the only way to tell the two apart.

The other direction is as important. `FINE` has entries that **no** rule may complain about, such as a scoped package, a bundled one without a checksum, and `preact`, which is one letter away from `react`. A tool that cries wolf gets switched off.

## Break it: the promise nobody checks

Now the policy. It's a JSON file, so this is quickly done:

```ts
import { readFileSync } from "node:fs";

interface Policy {
  licenses?: string[];
}
const policy = JSON.parse(readFileSync("policy.json", "utf8")) as Policy;
const lock = JSON.parse(readFileSync("example/package-lock.json", "utf8")) as {
  packages: Record<string, { license?: string }>;
};

let problems = 0;
for (const [path, { license }] of Object.entries(lock.packages)) {
  if (policy.licenses && license && !policy.licenses.includes(license)) {
    console.log(path, "has the licence", license);
    problems++;
  }
}
console.log(problems, "problems");
```

With `{ "licenses": ["MIT", "ISC"] }` it reports 49 problems. Now the same policy with the British spelling, `"licences"`:

```text
$ node naive.ts
0 problems
$ npx tsc --noEmit naive.ts && echo fine
fine
```

**Zero problems.** The program found no list, so it checked nothing. The type checker is happy too, because of `as Policy`: you promised that the data has this shape, and it believed you. It never saw the file.

A program that checks things must not do that. "All is well" and "I didn't look" have to be different answers.

```text
$ tinderlock check --policy policy.json
tinderlock: policy.json: the file has an unknown key "licences". Did you mean "licenses"?
$ echo $?
2
```

## Step 3: shapes

In F1.1 you looked at every field by hand. For a second file format, let's build the tool once. A **shape** is a function that takes something unknown and either returns it with a type, or throws:

```ts
export type Shape<T> = (value: unknown, where: string) => T;
export type Infer<S> = S extends Shape<infer T> ? T : never;
```

The small ones look at one value:

```ts
export const text: Shape<string> = (value, where) => {
  if (typeof value !== "string" || value.trim() === "") throw new ShapeError(where, "should be a text");
  return value;
};
```

And the big ones are **made from other shapes**. `list(text)` is a function that returns a shape for a list of texts:

```ts
export function list<T>(item: Shape<T>): Shape<T[]> {
  return (value, where) => {
    if (!Array.isArray(value)) throw new ShapeError(where, "should be a list");
    return value.map((v, i) => item(v, `${where}[${i}]`));
  };
}
```

Look at how `where` grows on the way down: `waivers`, then `waivers[1]`, then `waivers[1].reason`. The innermost function throws, and the message has the full address.

`object` is the one that catches the wrong spelling:

```ts
export function object<F extends Record<string, Shape<unknown>>>(
  fields: F,
): Shape<{ [K in keyof F]: Infer<F[K]> }> {
  return (value, where) => {
    const given = new Map(Object.entries(plainObject(value, where)));
    for (const key of given.keys()) {
      if (Object.hasOwn(fields, key)) continue;
      const meant = closest(key, Object.keys(fields));
      throw new ShapeError(where, `has an unknown key "${key}"${meant ? `. Did you mean "${meant}"?` : ""}`);
    }
    const read = Object.entries(fields).map(([key, shape]) => [
      key,
      shape(given.get(key), where === "" ? key : `${where}.${key}`),
    ]);
    return Object.fromEntries(read) as { [K in keyof F]: Infer<F[K]> };
  };
}
```

Now the policy reads like a description:

```ts
const waiver = object({
  rule: oneOf(...RULE_NAMES),
  package: text,
  until: day,
  reason: text,
});

const policy = object({
  registry: optional(address, "https://registry.npmjs.org/"),
  licenses: optional(list(text), []), // empty: every licence is fine
  scripts: optional(list(text), []), // these may run something when they're installed
  severity: optional(dictionary(oneOf(...RULE_NAMES), oneOf(...SEVERITIES)), new Map()),
  waivers: optional(list(waiver), []),
});

export type Waiver = Infer<typeof waiver>;
export type Policy = Infer<typeof policy>;
```

The best part is the last two lines. **Nobody wrote the type `Policy`.** `Infer` takes it out of the shape. The check and the type can't drift apart, because there's only one of them.

> [!NOTE]
> Libraries such as Zod do this, with much more in them. After this lesson you know what's inside. For a tool whose job is to distrust packages, a hundred lines of our own are a fair price for one package less.

## Step 4: did you mean...?

"Did you mean `licenses`?" and "`expres` looks like `express`" are the same question: how many typing mistakes lie between two words? A mistake is a letter too many, one missing, a wrong one, or two swapped.

The trick is to solve it for the beginnings of the words first. If you know the distance for `licen` and `licen`, the next letter is a small step. So the program fills a table row by row, and each cell only looks at its neighbours:

```ts
/** How many typing mistakes lie between two words: a letter too many, missing, wrong, or two swapped. */
export function distance(a: string, b: string): number {
  let before: number[] = [];
  let last = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      const same = a[i - 1] === b[j - 1] ? 0 : 1;
      let best = Math.min(at(last, j) + 1, at(row, j - 1) + 1, at(last, j - 1) + same);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        best = Math.min(best, at(before, j - 2) + 1);
      }
      row.push(best);
    }
    before = last;
    last = row;
  }
  return at(last, b.length);
}
```

`lookalike` uses it against a list of about 100 well-known names, and also compares without hyphens and dots, since `crossenv` was a real attack on `cross-env`. Names shorter than five letters are left out: `ms`, `qs` and `ws` are all one mistake apart.

> [!PITFALL]
> This doesn't only happen to people who can't type. In a folder without TypeScript, `npx tsc` offers to install a package named `tsc`. That's not the compiler. It's an old package by somebody else, and today it only prints "This is not the tsc command you are looking for". It could do anything.

## Step 5: a very small language

Most licences are one word. Some packages let you choose, though: `(MIT OR WTFPL)`. The standard for this is called SPDX, and it has `AND`, `OR`, `WITH` and brackets. A test for `includes("MIT")` would say yes to `MIT AND GPL-3.0-only`, where you have to follow both.

For a language with levels, write one function per level:

```ts
export function licenseAllowed(expression: string, allowed: ReadonlySet<string>): boolean {
  const words = expression.match(/[()]|[^\s()]+/g) ?? [];
  let next = 0;

  // One function per level. AND binds more tightly than OR, so `either` is built from `both`.
  const either = (): boolean => {
    let result = both();
    while (take("OR")) result = both() || result; // both() first: the words must be read in any case
    return result;
  };
  const both = (): boolean => {
    let result = single();
    while (take("AND")) result = single() && result;
    return result;
  };
  const single = (): boolean => {
    if (take("(")) {
      const result = either();
      return take(")") && result;
    }
    const name = words[next++];
    if (take("WITH")) return allowed.has(`${name} WITH ${words[next++]}`);
    return name !== undefined && allowed.has(name);
  };
  const take = (word: string): boolean => {
    if (words[next] !== word) return false;
    next++;
    return true;
  };

  return either() && next === words.length; // words left over: we didn't understand it, so no
}
```

`either` handles `OR` and asks `both` for its parts. `both` handles `AND` and asks `single`. And `single` meets a bracket and starts again with `either`. Since `both` is deeper, `AND` binds more tightly, just as `*` does before `+`. This way of reading is called **recursive descent**, and large compilers use it too.

> [!PITFALL]
> In `result = both() || result`, the order isn't a matter of taste. With `result || both()`, JavaScript wouldn't call `both()` once the result is true. The words would stay unread, and the rest of the text would be taken for a mistake.

And if there's anything left at the end, the answer is no. For something we don't understand, no is the safe answer.

## Step 6: exceptions that run out

Every real project has a finding that it can't solve today. Without a proper place for it, people switch the whole rule off. So there's a list:

```json
{
  "licenses": ["MIT", "ISC", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "BlueOak-1.0.0", "MPL-2.0", "Unlicense"],
  "scripts": ["better-sqlite3", "fsevents"],
  "waivers": [
    {
      "rule": "deprecated",
      "package": "request",
      "until": "2027-03-31",
      "reason": "the old shipping API needs it, and SHOP-212 replaces it"
    },
    { "rule": "deprecated", "package": "har-validator", "until": "2027-03-31", "reason": "goes with request" },
    { "rule": "deprecated", "package": "uuid@3.4.0", "until": "2027-03-31", "reason": "goes with request" }
  ]
}
```

- `reason` is required. In half a year, nobody knows any more.
- `until` is required. On the day after, the finding is back, and somebody has to decide again.
- An exception that nothing needs any more is reported, so the list doesn't grow forever.

`audit` applies all rules and all exceptions. Look at what it's given:

```ts
export function audit(lock: Lockfile, policy: Policy, today: string): Audit
```

`today` is a parameter. The core doesn't look at the clock, so a test can choose the day, and in 2030 it still gives the same result.

```ts
test("an exception counts on its last day, and not on the next", () => {
```

Days are texts such as `"2027-03-31"`. In this form, comparing them as text is the same as comparing them as days, and there's no time zone that could move one.

## Step 7: text from strangers

One of the findings prints a message that the authors of the package wrote. Whoever writes to your terminal can do more than write letters: there are codes that change colours, clear the screen, or overwrite the line above. A nasty package could remove its own finding from what you see. So text from outside loses its control characters on the way out:

```ts
/** Text from strangers could hold codes that recolour, clear or rewrite your terminal. */
const plain = (text: string) => text.replaceAll(/\p{Cc}+/gu, " ");
```

```text
$ npm run check
...
ℹ tests 57
ℹ pass 57
```

## Practice

**1.** The rule `source` compares with one address. Why doesn't it check that the address **starts with** `https://registry.npmjs.org`?

:::answer
Then `https://registry.npmjs.org.example.net/...` would be fine, and that server belongs to somebody else. And so would `https://registry.npmjs.org/qs-helper/...`, which is the right server with the wrong package. Both are in the examples of the test.
:::

**2.** Your company has its own packages, `shop-auth` and `shop-mail`, on a private server. If somebody publishes a `shop-auth` on npm, a computer with the wrong settings installs that one. This is called **dependency confusion**. Write a rule `our-name`, with a list `ours` of beginnings in the policy.

:::hint
Three places change: the policy gets a field, `Limits` gets it too, and `rules` gets an entry. The compiler will then tell you about a fourth.
:::

:::solution
In `policy.ts`, `ours: optional(list(text), [])`, and in `Limits`, `readonly ours: readonly string[]`. The rule:

```ts
  "our-name": {
    severity: "high",
    check: (p, { ours }) => {
      const prefix = ours.find((start) => p.name.startsWith(start));
      if (prefix === undefined) return null;
      return {
        problem: `has a name of ours (${prefix}...), but comes from the public registry`,
        fix: "use a scope that belongs to you, such as @shop/, so nobody else can publish under the name",
      };
    },
  },
```

The fourth place is `CAUGHT` in the test, which doesn't compile without an example.
:::

**3.** If a name is in `scripts` twice, somebody made a mistake. Write a shape `distinct`, so that you can say `distinct(list(text))`.

:::solution
```ts
/** A list in which nothing appears twice. */
export function distinct<T>(items: Shape<T[]>): Shape<T[]> {
  return (value, where) => {
    const found = items(value, where);
    const twice = found.find((item, i) => found.indexOf(item) !== i);
    if (twice !== undefined) throw new ShapeError(where, `has ${JSON.stringify(twice)} twice`);
    return found;
  };
}
```

```text
ShapeError: scripts has "a" twice
```

It takes a shape and returns a shape, like `list` and `optional`. It works for lists of anything that `===` can compare.
:::

## The files

:::solution src/core/shape.ts
```ts
/** Turns unknown data into data with a type, or says exactly where it isn't what it should be. */
import { closest } from "./distance.ts";

export type Shape<T> = (value: unknown, where: string) => T;
export type Infer<S> = S extends Shape<infer T> ? T : never;

export class ShapeError extends Error {
  override name = "ShapeError";
  constructor(where: string, problem: string) {
    super(`${where === "" ? "the file" : where} ${problem}`);
  }
}

export const text: Shape<string> = (value, where) => {
  if (typeof value !== "string" || value.trim() === "") throw new ShapeError(where, "should be a text");
  return value;
};

export const count: Shape<number> = (value, where) => {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    throw new ShapeError(where, "should be a whole number, 0 or more");
  }
  return value;
};

/** A day such as "2027-03-31". Days in this form sort like text, so no Date is needed to compare them. */
export const day: Shape<string> = (value, where) => {
  const date = typeof value === "string" && /^\d{4}-\d\d-\d\d$/.test(value) ? new Date(value) : null;
  if (!date || Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== value) {
    throw new ShapeError(where, 'should be a day such as "2027-03-31"');
  }
  return value;
};

export function oneOf<const T extends string>(...allowed: readonly T[]): Shape<T> {
  return (value, where) => {
    const found = allowed.find((a) => a === value);
    if (found === undefined) {
      throw new ShapeError(where, `is ${JSON.stringify(value)}, and it can be ${allowed.join(", ")}`);
    }
    return found;
  };
}

export function list<T>(item: Shape<T>): Shape<T[]> {
  return (value, where) => {
    if (!Array.isArray(value)) throw new ShapeError(where, "should be a list");
    return value.map((v, i) => item(v, `${where}[${i}]`));
  };
}

/** An object with any number of entries, such as { "license": "off" }. */
export function dictionary<K, V>(key: Shape<K>, value: Shape<V>): Shape<Map<K, V>> {
  return (given, where) =>
    new Map(
      Object.entries(plainObject(given, where)).map(([k, v]) => [key(k, where), value(v, `${where}.${k}`)]),
    );
}

export function optional<T>(shape: Shape<T>, fallback: NoInfer<T>): Shape<T> {
  return (value, where) => (value === undefined ? fallback : shape(value, where));
}

/** An object with exactly these keys. One that we don't know is a mistake, not something to skip. */
export function object<F extends Record<string, Shape<unknown>>>(
  fields: F,
): Shape<{ [K in keyof F]: Infer<F[K]> }> {
  return (value, where) => {
    const given = new Map(Object.entries(plainObject(value, where)));
    for (const key of given.keys()) {
      if (Object.hasOwn(fields, key)) continue;
      const meant = closest(key, Object.keys(fields));
      throw new ShapeError(where, `has an unknown key "${key}"${meant ? `. Did you mean "${meant}"?` : ""}`);
    }
    const read = Object.entries(fields).map(([key, shape]) => [
      key,
      shape(given.get(key), where === "" ? key : `${where}.${key}`),
    ]);
    return Object.fromEntries(read) as { [K in keyof F]: Infer<F[K]> };
  };
}

function plainObject(value: unknown, where: string): object {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new ShapeError(where, "should be an object");
  }
  return value;
}

export function parseJson<T>(json: string, shape: Shape<T>): T {
  let data: unknown;
  try {
    data = JSON.parse(json);
  } catch (error) {
    throw new ShapeError("", `isn't JSON: ${error instanceof Error ? error.message : String(error)}`);
  }
  return shape(data, "");
}
```
:::

:::solution src/core/distance.ts
```ts
/** How many typing mistakes lie between two words: a letter too many, missing, wrong, or two swapped. */
export function distance(a: string, b: string): number {
  let before: number[] = [];
  let last = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      const same = a[i - 1] === b[j - 1] ? 0 : 1;
      let best = Math.min(at(last, j) + 1, at(row, j - 1) + 1, at(last, j - 1) + same);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        best = Math.min(best, at(before, j - 2) + 1);
      }
      row.push(best);
    }
    before = last;
    last = row;
  }
  return at(last, b.length);
}

const at = (row: number[], index: number) => row[index] ?? Infinity;

/** The word that was probably meant, if one is close enough. */
export function closest(word: string, words: Iterable<string>): string | undefined {
  const [best] = [...words].map((w) => ({ w, d: distance(word, w) })).sort((a, b) => a.d - b.d);
  return best && best.d <= Math.max(1, word.length / 4) ? best.w : undefined;
}
```
:::

:::solution src/core/license.ts
```ts
/** Licence expressions, such as "(MIT OR GPL-3.0-only) AND CC-BY-4.0" (the standard is called SPDX). */

/** May we use something with this licence, if these are the ones we allow? */
export function licenseAllowed(expression: string, allowed: ReadonlySet<string>): boolean {
  const words = expression.match(/[()]|[^\s()]+/g) ?? [];
  let next = 0;

  // One function per level. AND binds more tightly than OR, so `either` is built from `both`.
  const either = (): boolean => {
    let result = both();
    while (take("OR")) result = both() || result; // both() first: the words must be read in any case
    return result;
  };
  const both = (): boolean => {
    let result = single();
    while (take("AND")) result = single() && result;
    return result;
  };
  const single = (): boolean => {
    if (take("(")) {
      const result = either();
      return take(")") && result;
    }
    const name = words[next++];
    if (take("WITH")) return allowed.has(`${name} WITH ${words[next++]}`);
    return name !== undefined && allowed.has(name);
  };
  const take = (word: string): boolean => {
    if (words[next] !== word) return false;
    next++;
    return true;
  };

  return either() && next === words.length; // words left over: we didn't understand it, so no
}
```
:::

:::solution src/core/rules.ts
```ts
/** What can be wrong with a package. Each rule looks at one package, and knows nothing of the others. */
import { distance } from "./distance.ts";
import { licenseAllowed } from "./license.ts";
import type { Package } from "./lockfile.ts";
import { WELL_KNOWN } from "./well-known.ts";

export const SEVERITIES = ["high", "medium", "low", "off"] as const;
export type Severity = (typeof SEVERITIES)[number];

/** The part of the policy that rules may look at. */
export interface Limits {
  readonly registry: string;
  readonly licenses: readonly string[];
  readonly scripts: readonly string[];
}

export interface Problem {
  readonly problem: string;
  readonly fix: string;
}

export interface Rule {
  readonly severity: Severity; // unless the policy says otherwise
  readonly check: (p: Package, limits: Limits) => Problem | null;
}

export const rules = {
  checksum: {
    severity: "high",
    check: (p) =>
      p.integrity !== null || p.bundled
        ? null
        : {
            problem: "has no checksum, so nobody would notice if its content was replaced",
            fix: "remove its entry from the lockfile and run npm install",
          },
  },
  source: {
    severity: "high",
    check: (p, { registry }) => {
      if (p.resolved === null || p.resolved === addressOf(p, registry)) return null;
      return {
        problem: `is downloaded from ${p.resolved}`,
        fix: `find out who changed this line. The registry has it at ${addressOf(p, registry)}`,
      };
    },
  },
  "install-script": {
    severity: "medium",
    check: (p, { scripts }) =>
      !p.installScript || scripts.includes(p.name)
        ? null
        : {
            problem: "runs a script on your computer when it's installed",
            fix: 'read the script, and add the name to "scripts" if you agree with it',
          },
  },
  license: {
    severity: "low",
    check: (p, { licenses }) => {
      if (licenses.length === 0) return null; // no list, no opinion
      if (p.license !== null && licenseAllowed(p.license, new Set(licenses))) return null;
      return {
        problem: p.license === null ? "doesn't say which licence it has" : `has the licence ${p.license}`,
        fix: 'choose another package, or add the licence to "licenses"',
      };
    },
  },
  deprecated: {
    severity: "low",
    check: (p) =>
      p.deprecated === null
        ? null
        : {
            problem: `was given up by its authors: ${p.deprecated}`,
            fix: "look for a newer version or a successor",
          },
  },
  lookalike: {
    severity: "high",
    check: (p) => {
      if (WELL_KNOWN.has(p.name)) return null;
      const plain = p.name.replaceAll(/[-_.]/g, "");
      for (const known of WELL_KNOWN) {
        if (known.length < 5) continue; // short names are all close to each other
        if (plain === known.replaceAll(/[-_.]/g, "") || distance(p.name, known) === 1) {
          return {
            problem: `has nearly the same name as ${known}`,
            fix: `make sure that you didn't mean ${known}`,
          };
        }
      }
      return null;
    },
  },
} satisfies Record<string, Rule>;

export type RuleName = keyof typeof rules;
export const RULE_NAMES = Object.keys(rules) as RuleName[];

/** Where the registry keeps this version. "@types/node" is at @types/node/-/node-1.0.0.tgz. */
function addressOf(p: Package, registry: string): string {
  return `${registry}${p.name}/-/${p.name.split("/").at(-1)}-${p.version.split("+")[0]}.tgz`;
}
```
:::

:::solution src/core/well-known.ts
```ts
/** Names that attackers like to imitate. Add those of your own company. */
export const WELL_KNOWN: ReadonlySet<string> = new Set(
  `angular ansi-styles async aws-sdk axios babel-core bcrypt bcryptjs body-parser bootstrap browserslist chalk
  cheerio chokidar classnames color colors commander cookie cookie-parser core-js cors cross-env cross-spawn
  crypto-js date-fns dayjs debug discord.js dotenv electron enquirer esbuild eslint express fast-glob form-data formik
  framer-motion fs-extra glob graphql helmet immer inquirer ioredis jest jquery jsonwebtoken knex lodash marked
  minimatch minimist moment mongodb mongoose morgan multer mysql2 next node-fetch nodemailer nodemon passport
  playwright postcss preact prettier prisma prop-types puppeteer react react-dom react-router redis redux request
  rimraf rollup rxjs semver sequelize sharp socket.io styled-components supports-color svelte tailwindcss three
  typescript underscore undici uuid validator vite vitest vue webpack winston yargs yarn zod`.split(/\s+/),
);
```
:::

:::solution src/core/policy.ts
```ts
/** Your rules for this project, read from tinderlock.json. */
import { RULE_NAMES, SEVERITIES } from "./rules.ts";
import {
  day,
  dictionary,
  type Infer,
  list,
  object,
  oneOf,
  optional,
  parseJson,
  type Shape,
  ShapeError,
  text,
} from "./shape.ts";

const address: Shape<string> = (value, where) => {
  const url = text(value, where);
  if (!url.startsWith("https://") || !url.endsWith("/")) {
    throw new ShapeError(where, 'should start with "https://" and end with "/"');
  }
  return url;
};

const waiver = object({
  rule: oneOf(...RULE_NAMES),
  package: text,
  until: day,
  reason: text,
});

const policy = object({
  registry: optional(address, "https://registry.npmjs.org/"),
  licenses: optional(list(text), []), // empty: every licence is fine
  scripts: optional(list(text), []), // these may run something when they're installed
  severity: optional(dictionary(oneOf(...RULE_NAMES), oneOf(...SEVERITIES)), new Map()),
  waivers: optional(list(waiver), []),
});

export type Waiver = Infer<typeof waiver>;
export type Policy = Infer<typeof policy>;

export function parsePolicy(json: string): Policy {
  return parseJson(json, policy);
}

export const DEFAULT_POLICY: Policy = parsePolicy("{}");
```
:::

:::solution src/core/audit.ts
```ts
/** Every rule on every package, with your exceptions. */
import type { Lockfile, Package } from "./lockfile.ts";
import type { Policy, Waiver } from "./policy.ts";
import {
  type Problem,
  type Rule,
  RULE_NAMES,
  type RuleName,
  rules,
  SEVERITIES,
  type Severity,
} from "./rules.ts";

export interface Finding extends Problem {
  readonly rule: RuleName;
  readonly severity: Severity;
  readonly package: Package;
  readonly accepted: Waiver | null;
}

export interface Audit {
  readonly findings: readonly Finding[]; // the worst first
  readonly unused: readonly Waiver[]; // exceptions that have run out, or that nothing needs any more
}

export function audit(lock: Lockfile, policy: Policy, today: string): Audit {
  const used = new Set<Waiver>();
  const findings: Finding[] = [];
  for (const name of RULE_NAMES) {
    const rule: Rule = rules[name];
    const severity = policy.severity.get(name) ?? rule.severity;
    if (severity === "off") continue;
    for (const p of lock.packages.values()) {
      if (p.link !== null || !p.path.includes("node_modules/")) continue; // our own workspaces
      const problem = rule.check(p, policy);
      if (!problem) continue;
      const accepted =
        policy.waivers.find((w) => w.rule === name && covers(w.package, p) && today <= w.until) ?? null;
      if (accepted) used.add(accepted);
      findings.push({ ...problem, rule: name, severity, package: p, accepted });
    }
  }
  const rank = (f: Finding) => SEVERITIES.indexOf(f.severity);
  findings.sort((a, b) => rank(a) - rank(b) || compare(a.package.path, b.package.path));
  return { findings, unused: policy.waivers.filter((w) => !used.has(w)) };
}

/** "qs" covers every version, and "qs@6.5.6" only that one. */
function covers(pattern: string, p: Package): boolean {
  return pattern === p.name || pattern === `${p.name}@${p.version}`;
}

/** The same order on every computer. localeCompare would depend on the language of the system. */
const compare = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
```
:::

:::solution src/cli.ts
```ts
#!/usr/bin/env node
/** The command line: the only module that reads arguments and files, and prints. */
import { readFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import { audit, type Finding } from "./core/audit.ts";
import { chain, duplicates, reach } from "./core/graph.ts";
import { type Lockfile, LockfileError, parseLockfile } from "./core/lockfile.ts";
import { DEFAULT_POLICY, parsePolicy, type Policy } from "./core/policy.ts";
import { ShapeError } from "./core/shape.ts";

const HELP = `tinderlock list [--lock FILE]          what's in the lockfile
tinderlock why PACKAGE [--lock FILE]   what leads to a package
tinderlock check [--lock FILE]         what's wrong with them, by the rules in tinderlock.json

  --policy FILE   other rules than those in tinderlock.json
  --all           also show what you've accepted`;

class UsageError extends Error {}

export async function main(args: string[]): Promise<number> {
  try {
    return await run(args);
  } catch (error) {
    if (!isExpected(error)) throw error; // a bug of ours: show all of it
    console.error(`tinderlock: ${error.message}`);
    return 2;
  }
}

async function run(args: string[]): Promise<number> {
  const { values, positionals } = readArguments(args);
  const [command, ...names] = positionals;
  if (values.help) {
    console.log(HELP);
    return 0;
  }
  const readLock = async () => parseLockfile(await readFile(values.lock, "utf8"));
  if (command === "list" && names.length === 0) return list(await readLock());
  if (command === "why" && names[0] !== undefined && names.length === 1)
    return why(await readLock(), names[0]);
  if (command === "check" && names.length === 0) {
    return check(await readLock(), await readPolicy(values.policy), values.all);
  }
  throw new UsageError(`I don't understand that.\n${HELP}`);
}

function readArguments(args: string[]) {
  try {
    return parseArgs({
      args,
      allowPositionals: true,
      options: {
        lock: { type: "string", default: "package-lock.json" },
        policy: { type: "string" },
        all: { type: "boolean", default: false },
        help: { type: "boolean", short: "h" },
      },
    });
  } catch (error) {
    throw new UsageError(error instanceof Error ? error.message : String(error));
  }
}

/** Without --policy, a missing tinderlock.json is fine. A file that you name has to be there. */
async function readPolicy(file: string | undefined): Promise<Policy> {
  const path = file ?? "tinderlock.json";
  try {
    return parsePolicy(await readFile(path, "utf8"));
  } catch (error) {
    if (file === undefined && isSystemError(error) && error.code === "ENOENT") return DEFAULT_POLICY;
    if (error instanceof ShapeError) throw new UsageError(`${path}: ${error.message}`);
    throw error;
  }
}

function list(lock: Lockfile): number {
  const packages = [...lock.packages.values()].filter((p) => p.link === null);
  const steps = [...reach(lock).values()];
  const asked = steps.filter((s) => s.from === null).length;
  const development = packages.filter((p) => p.development).length;
  console.log(`${lock.project.name}: ${packages.length} packages, and you asked for ${asked} of them`);
  console.log(`  ${packages.length - development} for production, ${development} only for development`);
  console.log(`  ${packages.filter((p) => p.installScript).length} run a script when they're installed`);
  const deepest = steps.map(chain).reduce((a, b) => (b.length > a.length ? b : a), []);
  console.log(`  the longest way: ${deepest.map((s) => s.package.name).join(" > ")}`);
  for (const [name, versions] of duplicates(lock))
    console.log(`  ${name} is here as ${[...versions].join(" and ")}`);
  return 0;
}

function why(lock: Lockfile, name: string): number {
  const found = [...reach(lock).values()].filter((s) => s.package.name === name);
  if (found.length === 0) {
    console.log(`${name} isn't in this project`);
    return 1;
  }
  for (const step of found) {
    console.log(`${name} ${step.package.version}`);
    for (const { needs, package: p } of chain(step)) {
      console.log(`  ${needs.kind.padEnd(11)} ${needs.name} ${needs.range}  ->  ${p.version}`);
    }
  }
  return 0;
}

function check(lock: Lockfile, policy: Policy, all: boolean): number {
  const { findings, unused } = audit(lock, policy, new Date().toISOString().slice(0, 10));
  const steps = reach(lock);
  const show = (f: Finding) => {
    const step = steps.get(f.package.path);
    const way = step ? chain(step).map((s) => s.package.name) : ["(nothing needs it)"];
    console.log(`${f.severity.padEnd(8)}${f.package.name} ${f.package.version} ${plain(f.problem)}`);
    if (way.length > 1) console.log(`        way:  ${way.join(" > ")}`);
    if (f.accepted) console.log(`        accepted until ${f.accepted.until}: ${f.accepted.reason}`);
    else console.log(`        fix:  ${plain(f.fix)}  [${f.rule}]`);
  };
  const open = findings.filter((f) => !f.accepted);
  (all ? findings : open).forEach(show);
  for (const w of unused)
    console.log(`note    the exception for ${w.package} (${w.rule}) isn't used any more`);
  console.log(
    `${lock.packages.size} packages: ${open.length} open, ${findings.length - open.length} accepted`,
  );
  return open.length > 0 ? 1 : 0;
}

/** Text from strangers could hold codes that recolour, clear or rewrite your terminal. */
const plain = (text: string) => text.replaceAll(/\p{Cc}+/gu, " ");

function isExpected(error: unknown): error is Error {
  return error instanceof UsageError || error instanceof LockfileError || isSystemError(error);
}

function isSystemError(error: unknown): error is NodeJS.ErrnoException {
  return error instanceof Error && "syscall" in error;
}

if (import.meta.main) process.exitCode = await main(process.argv.slice(2));
```
:::

:::solution test/helpers.ts
```ts
/** What several tests need: small lockfiles, and the program run as a person would. */
import { execFile } from "node:child_process";
import { join } from "node:path";
import { type Lockfile, parseLockfile } from "../src/core/lockfile.ts";

export type Entry = Record<string, unknown>;

export function lockText(project: Entry, packages: Record<string, Entry>): string {
  const all: Record<string, Entry> = { "": { name: "app", version: "1.0.0", ...project } };
  for (const [path, entry] of Object.entries(packages)) all[path] = { version: "1.0.0", ...entry };
  return JSON.stringify({ lockfileVersion: 3, packages: all });
}

export function lockOf(project: Entry, packages: Record<string, Entry>): Lockfile {
  return parseLockfile(lockText(project, packages));
}

const ROOT = join(import.meta.dirname, "..");

/** Runs the program in a process of its own. */
export function tinderlock(...args: string[]): Promise<{ code: number; out: string; err: string }> {
  return new Promise((done) => {
    const child = execFile(
      process.execPath,
      [join(ROOT, "src/cli.ts"), ...args],
      { cwd: ROOT },
      (_, out, err) => {
        done({ code: child.exitCode ?? -1, out, err });
      },
    );
  });
}
```
:::

:::solution test/rules.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { DEFAULT_POLICY } from "../src/core/policy.ts";
import { type Rule, RULE_NAMES, type RuleName, rules } from "../src/core/rules.ts";
import { type Entry, lockOf } from "./helpers.ts";

const GOOD = {
  version: "6.17.2",
  resolved: "https://registry.npmjs.org/qs/-/qs-6.17.2.tgz",
  integrity: "sha512-example",
  license: "BSD-3-Clause",
};

/** For every rule, entries that it has to catch. A rule without one doesn't compile. */
const CAUGHT: Record<RuleName, Record<string, Entry>> = {
  checksum: { "node_modules/qs": { ...GOOD, integrity: undefined } },
  source: {
    "node_modules/qs": { ...GOOD, resolved: "https://registry.npmjs.org/qs-helper/-/qs-helper-6.17.2.tgz" },
    "node_modules/@types/qs": { ...GOOD, resolved: "git+ssh://git@github.com/someone/qs.git#4f1c2d" },
    "node_modules/a/node_modules/qs": {
      ...GOOD,
      resolved: "https://registry.npmjs.org.example.net/qs/-/qs-6.17.2.tgz",
    },
  },
  "install-script": { "node_modules/qs": { ...GOOD, hasInstallScript: true } },
  license: {
    "node_modules/qs": { ...GOOD, license: "GPL-3.0-only" },
    "node_modules/a": { license: undefined },
  },
  deprecated: { "node_modules/qs": { ...GOOD, deprecated: "use something else" } },
  lookalike: {
    "node_modules/expres": {},
    "node_modules/raect": {},
    "node_modules/crossenv": {},
    "node_modules/colours": { name: "loadsh" },
  },
};

/** Entries that no rule may complain about. */
const FINE: Record<string, Entry> = {
  "node_modules/qs": GOOD,
  "node_modules/@types/node": {
    ...GOOD,
    resolved: "https://registry.npmjs.org/@types/node/-/node-6.17.2.tgz",
  },
  "node_modules/preact": { ...GOOD, resolved: "https://registry.npmjs.org/preact/-/preact-6.17.2.tgz" },
  "node_modules/npm/node_modules/ms": { version: "2.1.3", inBundle: true, license: "MIT" },
};

const limits = { ...DEFAULT_POLICY, licenses: ["MIT", "BSD-3-Clause"] };

for (const name of RULE_NAMES) {
  const rule: Rule = rules[name];
  test(`${name}: catches what it's there for, and nothing else`, () => {
    for (const p of lockOf({}, CAUGHT[name]).packages.values()) assert.ok(rule.check(p, limits), p.path);
    for (const p of lockOf({}, FINE).packages.values()) assert.equal(rule.check(p, limits), null, p.path);
  });
}
```
:::

:::solution test/license.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { licenseAllowed } from "../src/core/license.ts";

const allowed = new Set(["MIT", "ISC", "Apache-2.0 WITH LLVM-exception"]);

const cases: [string, boolean][] = [
  ["MIT", true],
  ["GPL-3.0-only", false],
  ["(MIT OR GPL-3.0-only)", true],
  ["GPL-3.0-only OR MIT", true],
  ["MIT AND GPL-3.0-only", false],
  ["GPL-3.0-only AND GPL-2.0-only OR MIT", true], // AND first
  ["GPL-3.0-only AND (GPL-2.0-only OR MIT)", false],
  ["Apache-2.0 WITH LLVM-exception", true],
  ["Apache-2.0", false],
  ["SEE LICENSE IN license.txt", false],
  ["MIT ISC", false],
  ["(MIT", false],
  ["MIT)", false],
  ["MIT OR", false],
  ["OR MIT", false],
  ["", false],
];

for (const [expression, expected] of cases) {
  test(`${expression || "(nothing)"} is ${expected ? "" : "not "}allowed`, () => {
    assert.equal(licenseAllowed(expression, allowed), expected);
  });
}
```
:::

:::solution test/policy.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { closest, distance } from "../src/core/distance.ts";
import { DEFAULT_POLICY, parsePolicy } from "../src/core/policy.ts";

test("an empty policy is the default one", () => {
  assert.deepEqual(DEFAULT_POLICY, {
    registry: "https://registry.npmjs.org/",
    licenses: [],
    scripts: [],
    severity: new Map(),
    waivers: [],
  });
});

const waiver = { rule: "license", package: "a", until: "2027-03-31", reason: "for now" };

const wrong: [object, string][] = [
  [{ licences: ["MIT"] }, 'the file has an unknown key "licences". Did you mean "licenses"?'],
  [{ constructor: 1 }, 'the file has an unknown key "constructor"'],
  [{ licenses: "MIT" }, "licenses should be a list"],
  [{ scripts: ["sharp", 7] }, "scripts[1] should be a text"],
  [{ registry: "http://registry.npmjs.org/" }, 'registry should start with "https://" and end with "/"'],
  [{ severity: { license: "none" } }, 'severity.license is "none", and it can be high, medium, low, off'],
  [
    { waivers: [{ ...waiver, until: "2027-02-30" }] },
    'waivers[0].until should be a day such as "2027-03-31"',
  ],
  [{ waivers: [waiver, { ...waiver, reason: " " }] }, "waivers[1].reason should be a text"],
  [{ waivers: [{ ...waiver, reason: undefined }] }, "waivers[0].reason should be a text"],
];

for (const [policy, message] of wrong) {
  test(`refuses a policy: ${message}`, () => {
    assert.throws(() => parsePolicy(JSON.stringify(policy)), { name: "ShapeError", message });
  });
}

test("a file that isn't JSON", () => {
  assert.throws(() => parsePolicy("{ licenses: [] }"), /^ShapeError: the file isn't JSON/);
});

test("distance counts typing mistakes", () => {
  assert.deepEqual(
    [
      distance("react", "react"),
      distance("raect", "react"),
      distance("reactt", "react"),
      distance("", "abc"),
    ],
    [0, 1, 1, 3],
  );
  assert.equal(closest("licences", ["scripts", "licenses"]), "licenses");
  assert.equal(closest("zebra", ["scripts", "licenses"]), undefined);
});
```
:::

:::solution test/audit.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { audit } from "../src/core/audit.ts";
import { DEFAULT_POLICY, type Policy } from "../src/core/policy.ts";
import { lockOf } from "./helpers.ts";

const lock = lockOf(
  {},
  {
    "node_modules/b": { integrity: "x", deprecated: "old" },
    "node_modules/a": { integrity: "x", deprecated: "old" },
    "node_modules/a/node_modules/b": {
      version: "2.0.0",
      integrity: "x",
      deprecated: "old",
      hasInstallScript: true,
    },
    "packages/ours": { name: "raect" },
  },
);

const seen = (changes: Partial<Policy>, today = "2026-12-24") => {
  const { findings, unused } = audit(lock, { ...DEFAULT_POLICY, ...changes }, today);
  return {
    open: findings.filter((f) => !f.accepted).map((f) => `${f.rule} ${f.package.name}@${f.package.version}`),
    unused: unused.length,
  };
};

const waive = (pattern: string) => [
  { rule: "deprecated", package: pattern, until: "2026-12-31", reason: "r" } as const,
];

test("the worst first, then by path; our own workspaces are left out", () => {
  assert.deepEqual(seen({}).open, [
    "install-script b@2.0.0",
    "deprecated a@1.0.0",
    "deprecated b@2.0.0",
    "deprecated b@1.0.0",
  ]);
});

test("the policy can switch a rule off, or make it more important", () => {
  assert.deepEqual(seen({ severity: new Map([["deprecated", "off"]]) }).open, ["install-script b@2.0.0"]);
  assert.equal(seen({ severity: new Map([["deprecated", "high"]]) }).open[0], "deprecated a@1.0.0");
});

test("an exception covers a name, or one version of it", () => {
  assert.equal(seen({ waivers: waive("b") }).open.length, 2);
  assert.equal(seen({ waivers: waive("b@2.0.0") }).open.length, 3);
});

test("an exception counts on its last day, and not on the next", () => {
  assert.deepEqual(
    [seen({ waivers: waive("b") }, "2026-12-31")].map((s) => [s.open.length, s.unused]),
    [[2, 0]],
  );
  assert.deepEqual(
    [seen({ waivers: waive("b") }, "2027-01-01")].map((s) => [s.open.length, s.unused]),
    [[4, 1]],
  );
});
```
:::

:::solution test/cli.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { tinderlock } from "./helpers.ts";

const EXAMPLE = ["--lock", "example/package-lock.json"];

test("why: every version, with the way that leads to it", async () => {
  const { code, out } = await tinderlock("why", "qs", ...EXAMPLE);
  assert.equal(code, 0);
  assert.match(out, /^qs 6\.\d+\.\d+\n {2}production {2}express .*\n {2}production {2}qs /);
  assert.match(out, /\nqs 6\.5\.\d+\n {2}production {2}request /);
});

test("a package that isn't there is an answer (1), and a mistake is not (2)", async () => {
  assert.equal((await tinderlock("why", "nothing", ...EXAMPLE)).code, 1);
  const badPolicy = ["check", ...EXAMPLE, "--policy", "package.json"];
  for (const args of [
    badPolicy,
    ["why"],
    ["lost"],
    ["--bogus"],
    ["list", "--lock", "no-such-file"],
    ["list", "--lock", "README.md"],
  ]) {
    const { code, out, err } = await tinderlock(...args);
    assert.deepEqual([code, out], [2, ""]);
    assert.match(err, /^tinderlock: /);
    assert.doesNotMatch(err, /\n {4}at /); // no stack trace for things that aren't our bug
  }
});

test("check: 1 with something open, 0 when everything is accepted", async () => {
  const without = await tinderlock("check", ...EXAMPLE);
  assert.equal(without.code, 1);
  assert.match(without.out, /^low {5}request 2\.88\.2 was given up by its authors: /m);
  const policy = ["--policy", "example/tinderlock.json"];
  const { code, out } = await tinderlock("check", ...EXAMPLE, ...policy, "--all");
  assert.match(out, /accepted until 2027-03-31: goes with request/);
  assert.match(out, /1 open, 3 accepted\n$/); // prebuild-install is still to do
  assert.equal(code, 1);
});
```
:::

## Self-check

> [!CHECK]
> - What does `satisfies` keep that a type annotation on the variable would lose?
> - Why did the policy with the wrong spelling report zero problems, and why didn't TypeScript notice?
> - How does a shape know the full address of a mistake?
> - Why does an exception need a last day?

## Checkpoint

tinderlock has opinions now, and they're yours. But everything it knows comes from a file that anybody in the project can edit. Next: [F1.3: Ask the registry](/tracks/javascript-full-scale/f1-3-ask-the-registry) asks somebody else.

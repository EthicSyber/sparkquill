---
title: "F1.1: A lockfile is a graph"
group: "Level 1: Solid (tinderlock)"
summary: Start the supply chain checker - read package-lock.json into typed data, find packages the way Node does, and answer who brought this one in.
decks: [web-dev]
labs: [javascript-repl-basics]
tags: [javascript, web]
---
## What you'll build

You ask npm for five packages, and it installs 256. Each of them is code by somebody you've never met, and it runs on your computer. **tinderlock** looks at them before npm does. By the end of level 1 it checks every package against your own rules, opens the downloads without running them, and stops a bad update in CI.

Today it learns to read:

```text
$ tinderlock list
shop: 256 packages, and you asked for 5 of them
  146 for production, 110 only for development
  2 run a script when they're installed
  the longest way: better-sqlite3 > prebuild-install > tar-fs > tar-stream > bl > buffer > base64-js
  eslint-visitor-keys is here as 3.4.3 and 5.0.1
  hashery is here as 1.5.1 and 3.0.6
  hookified is here as 1.15.1 and 3.3.0
  mime-db is here as 1.52.0 and 1.54.0
  mime-types is here as 2.1.35 and 3.0.2
  qs is here as 6.17.2 and 6.5.6
$ tinderlock why qs
qs 6.17.2
  production  express ^5.0.0  ->  5.3.0
  production  qs ^6.16.0  ->  6.17.2
qs 6.5.6
  production  request ^2.88.0  ->  2.88.2
  production  qs ~6.5.2  ->  6.5.6
```

## What you'll learn

- Splitting a program into a **core** that decides and an **edge** that reads and prints
- Running TypeScript in Node without a build
- Turning `unknown` data into types, and refusing what doesn't fit
- Finding the shortest way through a graph
- Exit codes and error messages that other programs and tired people can use

## Step 1: the project

You need Node 24.2 or later. It runs TypeScript directly: it removes the types and runs what's left. It doesn't **check** them, so that's a job for `tsc`.

```bash
mkdir tinderlock && cd tinderlock && git init
npm init -y
npm install --save-dev typescript@6 eslint typescript-eslint prettier @types/node@24
mkdir -p src/core test example
```

Put `package.json` and the settings from [the files](#the-files) in place. Three of the settings matter most:

| Setting | What it does |
|---|---|
| `erasableSyntaxOnly` | refuses the parts of TypeScript that Node can't simply remove, such as `enum` |
| `noUncheckedIndexedAccess` | `list[3]` may be `undefined`, and the type says so |
| `strictTypeChecked` (ESLint) | finds a promise that nobody waits for, and `any` that spreads |

> [!NOTE]
> `typescript@6` is on purpose. TypeScript 7 is out, but in December 2026 typescript-eslint doesn't support it yet. Tools of a project have to fit each other, and the newest of each often don't.

Then you need something to look at. Save this as `example/package.json`:

```json
{
  "name": "shop",
  "version": "1.0.0",
  "private": true,
  "dependencies": { "express": "^5.0.0", "better-sqlite3": "^12.0.0", "request": "^2.88.0" },
  "devDependencies": { "vite": "^8.0.0", "eslint": "^10.0.0" }
}
```

```bash
cd example
npm install --package-lock-only --before=2026-12-20
cd ..
npm link
```

`--package-lock-only` writes the lockfile and installs nothing. `--before` pretends that it's an earlier day, so you get the same versions as this lesson. `npm link` puts your program on the path as `tinderlock`.

## Step 2: what's in the file

`package-lock.json` has one entry per folder that npm will make:

```json
"node_modules/request": {
  "version": "2.88.2",
  "resolved": "https://registry.npmjs.org/request/-/request-2.88.2.tgz",
  "integrity": "sha512-MsvtOrfG9ZcrOwAW+Qi+F6HbD0CWXEh9ou77uOb7FM2WPhwT7smM833PzanhJLsgXjN89Ir6V2PczXNnMpwKhw==",
  "deprecated": "request has been deprecated, see https://github.com/request/request/issues/3142",
  "license": "Apache-2.0",
  "dependencies": { "qs": "~6.5.2" }
},
"node_modules/request/node_modules/qs": {
  "version": "6.5.6"
}
```

`resolved` is where npm downloads it, and `integrity` is the checksum of that download. The entry with the empty key `""` is your own project.

Notice what's **missing**: the entry says that `request` needs a `qs`, and not which one it gets.

## Break it: a table by name

The first idea is a table of names and versions:

```js
import { readFileSync } from "node:fs";

const lock = JSON.parse(readFileSync("example/package-lock.json", "utf8"));
const versions = {};
for (const [path, entry] of Object.entries(lock.packages)) {
  versions[path.split("node_modules/").at(-1)] = entry.version;
}
console.log(Object.keys(versions).length, "packages");
console.log("qs is", versions["qs"]);
console.log("constructor is", versions["constructor"]);
```

```text
$ node naive.js
249 packages
qs is 6.5.6
constructor is [Function: Object]
```

Three answers, and all of them are wrong:

- **249 packages**: there are 256. Six names are there more than once, and the last one overwrites the others. And the project itself was counted as a package without a name.
- **qs is 6.5.6**: that's the one inside `request`. Your web server uses 6.17.2. If you were looking for a version with a security hole, you'd now have the wrong answer about the more important one.
- **constructor**: nobody installed that. Every plain object in JavaScript has it from its prototype. And there really is a package called `constructor` on npm.

The last one is easy to avoid: use a `Map` when the keys come from outside. The first two go deeper. The file describes **folders**, and the program treated it as a list of names.

## Step 3: decide what goes where

Before the first line of real code, the most important decision of the level. There are two kinds of modules:

```text
src/          the edge: reads arguments and files, prints, talks to the network
  cli.ts
     |
     v        text goes in, objects come out
src/core/     the core: decides
  lockfile.ts    text -> packages
  graph.ts       packages -> who needs whom
```

**Nothing in `core/` opens a file, prints, uses the network, or looks at the clock.** It gets values and returns values. So a test is a few lines with a text in it, and when the lockfile comes out of Git instead of a folder in F1.5, the core won't notice.

The imports go one way only: `cli.ts` imports from `core/`, never the reverse.

## Step 4: from unknown to typed

This is what the rest of the program wants to work with:

```ts
export type Kind = "production" | "development" | "optional" | "peer";

export interface Dependency {
  readonly name: string;
  readonly range: string;
  readonly kind: Kind;
}

export interface Package {
  readonly path: string; // where npm puts it, such as "node_modules/a/node_modules/b"; "" is the project
  readonly name: string;
  readonly version: string;
  readonly resolved: string | null; // where npm downloads it
  readonly integrity: string | null; // the checksum of that download
  readonly license: string | null;
  readonly deprecated: string | null; // the message of its authors, if they've given it up
  readonly installScript: boolean;
  readonly development: boolean; // only here because of a development dependency
  readonly bundled: boolean; // it arrives inside the package that needs it, not by itself
  readonly link: string | null; // a workspace: this entry only points to another path
  readonly dependencies: readonly Dependency[];
}

export interface Lockfile {
  readonly project: Package;
  readonly packages: ReadonlyMap<string, Package>; // by path, and without the project
}
```

Every field that can be missing is `string | null`, and not `string | undefined` with a `?`. The difference matters when you write it: a `?` lets you forget a field, and `null` makes you say that it isn't there.

`JSON.parse` returns `any`, and `any` switches the type checker off for everything it touches. So the first thing we do is to call the result `unknown`. Now TypeScript refuses to use it until we've looked at it:

```ts
export function parseLockfile(text: string): Lockfile {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch (error) {
    throw new LockfileError("this isn't JSON, or a part of it is missing", { cause: error });
  }
  const top = record(data, "the lockfile");
  if (top.lockfileVersion !== 2 && top.lockfileVersion !== 3) {
    throw new LockfileError(
      `can't read lockfileVersion ${JSON.stringify(top.lockfileVersion)}, only 2 and 3`,
    );
  }
  const all = Object.entries(record(top.packages, "packages")).map(([path, entry]) =>
    readPackage(path, entry),
  );
  const project = all.find((p) => p.path === "");
  if (!project) throw new LockfileError('there\'s no entry for the project itself (the one with the key "")');
  return { project, packages: new Map(all.filter((p) => p !== project).map((p) => [p.path, p])) };
}
```

And the two small functions that do the looking:

```ts
function record(value: unknown, where: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new LockfileError(`${where} should be an object`);
  }
  return value as Record<string, unknown>;
}

function optionalText(value: unknown, where: string): string | null {
  if (value === undefined) return null;
  if (typeof value !== "string") throw new LockfileError(`${where} should be a text`);
  return value;
}
```

Look at the error texts. `packages["node_modules/a"].version should be a text` tells you where to look in a file of 5,000 lines. It costs one parameter, `where`, that every function hands on.

> [!PITFALL]
> `JSON.parse(text) as Lockfile` compiles as well, and it's one line instead of forty. But `as` checks nothing. It's a promise from you to the compiler, about data that somebody else wrote. In F1.2 you'll see what such a promise is worth.

## Step 5: which one does Node find?

When code in `node_modules/request` says `require("qs")`, Node looks for a `node_modules/qs` in that folder. If there's none, it goes one folder up, and so on. The nearest wins. That's the whole rule, and with it the missing link in the file can be worked out:

```ts
/** What Node finds when code in the folder `from` imports `name`: the nearest one, looking upwards. */
export function resolve(lock: Lockfile, from: string, name: string): Package | undefined {
  for (let folder = from; ; folder = folderAbove(folder)) {
    const found = lock.packages.get(
      folder === "" ? `node_modules/${name}` : `${folder}/node_modules/${name}`,
    );
    if (found) return found.link === null ? found : lock.packages.get(found.link);
    if (folder === "") return undefined;
  }
}
```

For `request` the first try, `node_modules/request/node_modules/qs`, already exists. For `express` it doesn't, so it gets the one at the top.

An entry with `link` is a **workspace**: a package of your own, in another folder of the same project. The entry in `node_modules` only points to it.

## Step 6: the shortest way

Why is `qs` here? Because something needs it, and something else needs that. Often there are dozens of ways, and the most useful one is the shortest.

So we go in rounds. The first round is what the project asks for. The second is everything those packages need, and so on. A package that we've already seen is skipped. This is called a **breadth-first search**, and it has a pleasant property: the first time you meet a package, you've come by a shortest way.

```ts
export interface Step {
  readonly package: Package;
  readonly needs: Dependency; // the line that leads here
  readonly from: Step | null; // null: the project asks for it itself
}

/** The shortest way from the project to every package that it reaches, by path. */
export function reach(lock: Lockfile): Map<string, Step> {
  const steps = new Map<string, Step>();
  const visit = (from: Step | null) => {
    const { path, dependencies } = from?.package ?? lock.project;
    const next: Step[] = [];
    for (const needs of dependencies) {
      const found = resolve(lock, path, needs.name);
      if (!found || steps.has(found.path)) continue; // not installed (an optional one), or seen before
      const step = { package: found, needs, from };
      steps.set(found.path, step);
      next.push(step);
    }
    return next;
  };
  for (let round = visit(null); round.length > 0; round = round.flatMap(visit));
  return steps;
}
```

Each `Step` remembers the step before it. To get the whole chain, you walk backwards.

Skipping what we've seen isn't only for speed. Packages can need each other in a circle, and without the check the program would never stop.

> [!TIP]
> How do you know that `resolve` is right? The file itself can tell you. npm only puts packages there that something needs, so the search has to reach **all** of them. In the example it reaches 256 of 256. When a rule can be checked against the real world like this, do it once before you build on it.

## Step 7: the edge

The command line reads, calls the core, and prints. Two decisions are worth a look:

```ts
export async function main(args: string[]): Promise<number> {
  try {
    return await run(args);
  } catch (error) {
    if (!(error instanceof UsageError || error instanceof LockfileError || isSystemError(error))) throw error;
    console.error(`tinderlock: ${error.message}`);
    return 2;
  }
}
```

**Expected errors get one line, and bugs get everything.** A file that isn't there is not a bug, and nobody wants to see a stack trace for it. But if *we* made a mistake, hiding the trace would make it harder to find. So the three kinds of error that we expect are named, and everything else is thrown on.

**The exit code is an answer.** 0 is yes, 1 is no, and 2 is "I couldn't find out". `tinderlock why left-pad` returns 1 when it isn't there. A script can use that.

```text
$ tinderlock list --lock no-such-file
tinderlock: ENOENT: no such file or directory, open 'no-such-file'
$ echo $?
2
```

`import.meta.main` at the end of the file is true when the file was started directly, and not when something imports it.

## Step 8: tests

A helper makes small lockfiles, so that a test only says what it's about:

```ts
const lock = lockOf(
  { dependencies: { a: "1", b: "1" } },
  {
    "node_modules/a": { dependencies: { c: "2" } },
    "node_modules/a/node_modules/c": { version: "2.0.0", dependencies: { b: "1" } },
    "node_modules/b": { dependencies: { c: "1", a: "1" } }, // b needs a, and a needs b through c
    "node_modules/c": { version: "1.0.0" },
  },
);

test("the nearest package wins", () => {
  assert.equal(resolve(lock, "node_modules/a", "c")?.version, "2.0.0");
  assert.equal(resolve(lock, "node_modules/b", "c")?.version, "1.0.0");
  assert.equal(resolve(lock, "node_modules/a/node_modules/c", "b")?.version, "1.0.0");
  assert.equal(resolve(lock, "", "nothing"), undefined);
});
```

And the ways to be broken fit in a table:

```ts
const broken = [
  ["", /isn't JSON/],
  [lockText({}, {}).slice(0, -5), /a part of it is missing/],
  ["[]", /the lockfile should be an object/],
  ['{"lockfileVersion": 1, "dependencies": {}}', /can't read lockfileVersion 1/],
  ['{"lockfileVersion": 3, "packages": {}}', /no entry for the project/],
  [
    lockText({}, { "node_modules/a": { version: 7 } }),
    /packages\["node_modules\/a"\]\.version should be a text/,
  ],
  [
    lockText({}, { "node_modules/a": { version: undefined } }),
    /packages\["node_modules\/a"\] has no version/,
  ],
  [lockText({}, { "node_modules/a": { dependencies: ["b"] } }), /\.dependencies should be an object/],
] as const;

for (const [text, message] of broken) {
  test(`refuses a broken lockfile: ${message.source}`, () => {
    assert.throws(
      () => parseLockfile(text),
      (error) => error instanceof LockfileError && message.test(error.message),
    );
  });
}
```

```text
$ npm run check
...
ℹ tests 18
ℹ pass 18
ℹ fail 0
```

`check` runs Prettier, ESLint, the type checker and the tests, in this order: the cheapest first. Run it before every commit.

The tests for the command line start the program in a process of its own, as a person would. They're slower, so there are only two. They're also the only ones that would notice if the exit code was wrong.

## Practice

**1.** `reach` skips a dependency when `resolve` finds nothing. Shouldn't that be an error?

:::answer
No. Optional dependencies are left out when they don't fit your computer, and an optional peer dependency may simply not be there. If something needed is missing, `npm ci` will complain. That's its job, not ours.
:::

**2.** `why` shows one way to a package. Before you remove something, you want to know **everybody** who asks for it. Write `dependents(lock, path)`.

:::hint
Go through all packages and the project itself. For each dependency, `resolve` tells you which package it really gets.
:::

:::solution
```ts
/** Who asks for this package directly? Paths of packages, and "" for the project itself. */
export function dependents(lock: Lockfile, path: string): string[] {
  return [lock.project, ...lock.packages.values()].flatMap((p) =>
    p.dependencies.some((d) => resolve(lock, p.path, d.name)?.path === path) ? [p.path] : [],
  );
}
```

```text
> dependents(lock, "node_modules/qs")
[ 'node_modules/body-parser', 'node_modules/express' ]
```

`request` isn't in the list, since it has its own `qs`.
:::

**3.** Which of your five packages is the most expensive? Write `savings(lock)`: for each one that you ask for, how many packages would go if you stopped?

:::hint
You don't need a new search. What does `reach` return for a project that asks for one thing less?
:::

:::solution
```ts
/** For everything that you ask for: how many packages would go if you stopped asking for it? */
export function savings(lock: Lockfile): Map<string, number> {
  const before = reach(lock).size;
  return new Map(
    lock.project.dependencies.map(({ name }) => {
      const dependencies = lock.project.dependencies.filter((d) => d.name !== name);
      return [name, before - reach({ ...lock, project: { ...lock.project, dependencies } }).size];
    }),
  );
}
```

```text
Map(5) {
  'better-sqlite3' => 32,
  'express' => 59,
  'request' => 40,
  'eslint' => 69,
  'vite' => 41
}
```

That's 241 of 256. The other 15 are needed by more than one of the five. It works in three lines because `reach` is in the core: it takes a value, and you can hand it a changed one.
:::

## The files

:::solution package.json
```json
{
  "name": "tinderlock",
  "version": "0.1.0",
  "description": "Checks what npm is about to put into your project, against your own rules",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "bin": {
    "tinderlock": "src/cli.ts"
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
  "include": ["src", "test"]
}
```
:::

:::solution eslint.config.js
```js
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

export default defineConfig({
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
});
```
:::

:::solution src/core/lockfile.ts
```ts
/** package-lock.json as typed data. No files, no network, no printing. */

export type Kind = "production" | "development" | "optional" | "peer";

export interface Dependency {
  readonly name: string;
  readonly range: string;
  readonly kind: Kind;
}

export interface Package {
  readonly path: string; // where npm puts it, such as "node_modules/a/node_modules/b"; "" is the project
  readonly name: string;
  readonly version: string;
  readonly resolved: string | null; // where npm downloads it
  readonly integrity: string | null; // the checksum of that download
  readonly license: string | null;
  readonly deprecated: string | null; // the message of its authors, if they've given it up
  readonly installScript: boolean;
  readonly development: boolean; // only here because of a development dependency
  readonly bundled: boolean; // it arrives inside the package that needs it, not by itself
  readonly link: string | null; // a workspace: this entry only points to another path
  readonly dependencies: readonly Dependency[];
}

export interface Lockfile {
  readonly project: Package;
  readonly packages: ReadonlyMap<string, Package>; // by path, and without the project
}

export class LockfileError extends Error {
  override name = "LockfileError";
}

export function parseLockfile(text: string): Lockfile {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch (error) {
    throw new LockfileError("this isn't JSON, or a part of it is missing", { cause: error });
  }
  const top = record(data, "the lockfile");
  if (top.lockfileVersion !== 2 && top.lockfileVersion !== 3) {
    throw new LockfileError(
      `can't read lockfileVersion ${JSON.stringify(top.lockfileVersion)}, only 2 and 3`,
    );
  }
  const all = Object.entries(record(top.packages, "packages")).map(([path, entry]) =>
    readPackage(path, entry),
  );
  const project = all.find((p) => p.path === "");
  if (!project) throw new LockfileError('there\'s no entry for the project itself (the one with the key "")');
  return { project, packages: new Map(all.filter((p) => p !== project).map((p) => [p.path, p])) };
}

function readPackage(path: string, value: unknown): Package {
  const where = `packages[${JSON.stringify(path)}]`;
  const entry = record(value, where);
  const field = (key: string) => optionalText(entry[key], `${where}.${key}`);
  const link = entry.link === true ? field("resolved") : null;
  return {
    path,
    name: field("name") ?? nameFromPath(path),
    version: field("version") ?? (path.includes("node_modules/") && link === null ? missing(where) : "0.0.0"),
    resolved: field("resolved"),
    integrity: field("integrity"),
    license: field("license"),
    deprecated: field("deprecated"),
    installScript: entry.hasInstallScript === true,
    development: entry.dev === true,
    bundled: entry.inBundle === true,
    link,
    dependencies: readDependencies(entry, where),
  };
}

function readDependencies(entry: Record<string, unknown>, where: string): Dependency[] {
  const lists = [
    ["dependencies", "production"],
    ["devDependencies", "development"],
    ["optionalDependencies", "optional"],
    ["peerDependencies", "peer"],
  ] as const;
  return lists.flatMap(([key, kind]) =>
    Object.entries(record(entry[key] ?? {}, `${where}.${key}`)).map(([name, range]) => ({
      name,
      range: optionalText(range, `${where}.${key}.${name}`) ?? "*",
      kind,
    })),
  );
}

/** "node_modules/a/node_modules/@b/c" is the package "@b/c". */
function nameFromPath(path: string): string {
  return path.split("node_modules/").at(-1) || "(this project)";
}

function record(value: unknown, where: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new LockfileError(`${where} should be an object`);
  }
  return value as Record<string, unknown>;
}

function optionalText(value: unknown, where: string): string | null {
  if (value === undefined) return null;
  if (typeof value !== "string") throw new LockfileError(`${where} should be a text`);
  return value;
}

function missing(where: string): never {
  throw new LockfileError(`${where} has no version`);
}
```
:::

:::solution src/core/graph.ts
```ts
/** Who needs whom. The lockfile says where packages lie; this finds out what leads to them. */
import type { Dependency, Lockfile, Package } from "./lockfile.ts";

/** What Node finds when code in the folder `from` imports `name`: the nearest one, looking upwards. */
export function resolve(lock: Lockfile, from: string, name: string): Package | undefined {
  for (let folder = from; ; folder = folderAbove(folder)) {
    const found = lock.packages.get(
      folder === "" ? `node_modules/${name}` : `${folder}/node_modules/${name}`,
    );
    if (found) return found.link === null ? found : lock.packages.get(found.link);
    if (folder === "") return undefined;
  }
}

/** The next folder upwards that can have a node_modules of its own. */
function folderAbove(folder: string): string {
  return folder.slice(0, Math.max(0, folder.lastIndexOf("node_modules/") - 1));
}

export interface Step {
  readonly package: Package;
  readonly needs: Dependency; // the line that leads here
  readonly from: Step | null; // null: the project asks for it itself
}

/** The shortest way from the project to every package that it reaches, by path. */
export function reach(lock: Lockfile): Map<string, Step> {
  const steps = new Map<string, Step>();
  const visit = (from: Step | null) => {
    const { path, dependencies } = from?.package ?? lock.project;
    const next: Step[] = [];
    for (const needs of dependencies) {
      const found = resolve(lock, path, needs.name);
      if (!found || steps.has(found.path)) continue; // not installed (an optional one), or seen before
      const step = { package: found, needs, from };
      steps.set(found.path, step);
      next.push(step);
    }
    return next;
  };
  for (let round = visit(null); round.length > 0; round = round.flatMap(visit));
  return steps;
}

/** The steps from the project to this one, in order. */
export function chain(step: Step): Step[] {
  return step.from ? [...chain(step.from), step] : [step];
}

/** Names that are here in more than one version. */
export function duplicates(lock: Lockfile): Map<string, Set<string>> {
  const found = new Map<string, Set<string>>();
  for (const [name, packages] of Map.groupBy(lock.packages.values(), (p) => p.name)) {
    const versions = new Set(packages.map((p) => p.version));
    if (versions.size > 1) found.set(name, versions);
  }
  return found;
}
```
:::

:::solution src/cli.ts
```ts
#!/usr/bin/env node
/** The command line: the only module that reads arguments and files, and prints. */
import { readFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import { chain, duplicates, reach } from "./core/graph.ts";
import { type Lockfile, LockfileError, parseLockfile } from "./core/lockfile.ts";

const HELP = `tinderlock list [--lock FILE]          what's in the lockfile
tinderlock why PACKAGE [--lock FILE]   what leads to a package`;

class UsageError extends Error {}

export async function main(args: string[]): Promise<number> {
  try {
    return await run(args);
  } catch (error) {
    if (!(error instanceof UsageError || error instanceof LockfileError || isSystemError(error))) throw error;
    console.error(`tinderlock: ${error.message}`);
    return 2;
  }
}

async function run(args: string[]): Promise<number> {
  const { values, positionals } = readArguments(args);
  const [command, name] = positionals;
  if (values.help) {
    console.log(HELP);
    return 0;
  }
  const lock = parseLockfile(await readFile(values.lock, "utf8"));
  if (command === "list" && positionals.length === 1) return list(lock);
  if (command === "why" && name !== undefined && positionals.length === 2) return why(lock, name);
  throw new UsageError(`I don't understand that.\n${HELP}`);
}

function readArguments(args: string[]) {
  try {
    return parseArgs({
      args,
      allowPositionals: true,
      options: {
        lock: { type: "string", default: "package-lock.json" },
        help: { type: "boolean", short: "h" },
      },
    });
  } catch (error) {
    throw new UsageError(error instanceof Error ? error.message : String(error));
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

type Entry = Record<string, unknown>;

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

:::solution test/lockfile.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { LockfileError, parseLockfile } from "../src/core/lockfile.ts";
import { lockOf, lockText } from "./helpers.ts";

test("reads a package with its scope, checksum and kinds of dependency", () => {
  const lock = lockOf(
    {},
    {
      "node_modules/a/node_modules/@b/c": {
        version: "2.0.0",
        integrity: "sha512-x",
        dev: true,
        dependencies: { d: "^1.0.0" },
        optionalDependencies: { e: "2" },
      },
    },
  );
  const found = lock.packages.get("node_modules/a/node_modules/@b/c");
  assert.equal(found?.name, "@b/c");
  assert.equal(found.integrity, "sha512-x");
  assert.equal(found.development, true);
  assert.deepEqual(found.dependencies, [
    { name: "d", range: "^1.0.0", kind: "production" },
    { name: "e", range: "2", kind: "optional" },
  ]);
});

test("a package under another name keeps its real one", () => {
  const lock = lockOf({}, { "node_modules/colors": { name: "not-colors" } });
  assert.equal(lock.packages.get("node_modules/colors")?.name, "not-colors");
});

const broken = [
  ["", /isn't JSON/],
  [lockText({}, {}).slice(0, -5), /a part of it is missing/],
  ["[]", /the lockfile should be an object/],
  ['{"lockfileVersion": 1, "dependencies": {}}', /can't read lockfileVersion 1/],
  ['{"lockfileVersion": 3, "packages": {}}', /no entry for the project/],
  [
    lockText({}, { "node_modules/a": { version: 7 } }),
    /packages\["node_modules\/a"\]\.version should be a text/,
  ],
  [
    lockText({}, { "node_modules/a": { version: undefined } }),
    /packages\["node_modules\/a"\] has no version/,
  ],
  [lockText({}, { "node_modules/a": { dependencies: ["b"] } }), /\.dependencies should be an object/],
] as const;

for (const [text, message] of broken) {
  test(`refuses a broken lockfile: ${message.source}`, () => {
    assert.throws(
      () => parseLockfile(text),
      (error) => error instanceof LockfileError && message.test(error.message),
    );
  });
}
```
:::

:::solution test/graph.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { chain, duplicates, reach, resolve } from "../src/core/graph.ts";
import { lockOf } from "./helpers.ts";

const lock = lockOf(
  { dependencies: { a: "1", b: "1" } },
  {
    "node_modules/a": { dependencies: { c: "2" } },
    "node_modules/a/node_modules/c": { version: "2.0.0", dependencies: { b: "1" } },
    "node_modules/b": { dependencies: { c: "1", a: "1" } }, // b needs a, and a needs b through c
    "node_modules/c": { version: "1.0.0" },
  },
);

test("the nearest package wins", () => {
  assert.equal(resolve(lock, "node_modules/a", "c")?.version, "2.0.0");
  assert.equal(resolve(lock, "node_modules/b", "c")?.version, "1.0.0");
  assert.equal(resolve(lock, "node_modules/a/node_modules/c", "b")?.version, "1.0.0");
  assert.equal(resolve(lock, "", "nothing"), undefined);
});

test("every package is reached once, even when they need each other", () => {
  assert.deepEqual([...reach(lock).keys()].sort(), [...lock.packages.keys()].sort());
});

test("the chain is the shortest way from the project", () => {
  const step = reach(lock).get("node_modules/a/node_modules/c");
  assert.ok(step);
  assert.deepEqual(
    chain(step).map((s) => `${s.package.name}@${s.package.version}`),
    ["a@1.0.0", "c@2.0.0"],
  );
});

test("one name in two versions", () => {
  assert.deepEqual(duplicates(lock), new Map([["c", new Set(["2.0.0", "1.0.0"])]]));
});

test("a workspace is followed to its own folder", () => {
  const monorepo = lockOf(
    { workspaces: ["packages/*"], dependencies: { web: "*" } },
    {
      "node_modules/web": { version: undefined, resolved: "packages/web", link: true },
      "packages/web": { name: "web", dependencies: { a: "1", b: "1" } },
      "packages/web/node_modules/a": { version: "2.0.0" },
      "node_modules/b": {},
    },
  );
  assert.deepEqual(
    [...reach(monorepo).keys()],
    ["packages/web", "packages/web/node_modules/a", "node_modules/b"],
  );
});

test("a package that nothing needs isn't reached", () => {
  assert.equal(reach(lockOf({}, { "node_modules/left-over": {} })).size, 0);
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
  for (const args of [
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
```
:::

`.prettierrc` is `{ "printWidth": 110 }`. `.prettierignore` has the lines `example` and `package-lock.json`, and `.gitignore` has `node_modules`.

## Self-check

> [!CHECK]
> - Why can't a table by name describe what's in `node_modules`?
> - What may a module in `core/` not do, and what do you gain by it?
> - What's the difference between `unknown`, `any` and `as`?
> - Why does the first visit in a breadth-first search give you a shortest way?

## Checkpoint

You have a parser that refuses broken files, a graph that matches what Node does, and a program in two halves. Next: [F1.2: Rules, and a policy you can trust](/tracks/javascript-full-scale/f1-2-rules-and-policy) decides which of the 256 are a problem.

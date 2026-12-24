---
title: "F3.6: The way back"
group: "Level 3: Engine (smeltpack)"
summary: Finish the bundler - source maps that lead every word home, a profile that proves your guess wrong, a watch mode, and a package that was built by itself.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

```text
$ node src/main.ts demo/src/main.js -m -o demo/dist/app.js
644 modules, 8.8 kB in demo/dist/app.js, 185 ms

$ node demo/dist/app.js nofile
Error: ENOENT: no such file or directory, open 'nofile'
    at async file:///home/you/smeltpack/demo/dist/app.js:266:19

$ node --enable-source-maps demo/dist/app.js nofile
Error: ENOENT: no such file or directory, open 'nofile'
    at async <anonymous> (/home/you/smeltpack/demo/src/main.js:7:19)
```

The same error. In the second case, it points to the line that you wrote.

And at the end of the lesson, smeltpack packs itself. What comes out can pack smeltpack again, and the result is the same, byte for byte.

## What you'll learn

- **Source maps** from the inside
- Numbers with a variable length, for small files
- To **measure** where the time goes, and to be wrong about it
- A watch mode that survives editors and mistakes
- To publish a program that's a single file

## Step 1: a list of places

A source map is a JSON file next to the bundle:

```json
{
  "version": 3,
  "file": "app.js",
  "sources": ["../src/limits.js", "../src/log.js"],
  "sourcesContent": ["export const limits = ...", "..."],
  "names": ["format"],
  "mappings": ";;;AAAO,MAAM,..."
}
```

`mappings` says for places in the bundle: "this is from source 1, line 4, column 13, and it was called `format` there". Browsers and Node read it when they show an error, and the debugger does so too.

In F3.4, we made the bundle out of pieces, and each piece knows where it was. So everything's there already. We go through the pieces, count lines and columns, and write down a place for each word:

```ts
const add = (place: number): void => {
  // Mostly it's the same line as before or one of the next, so we needn't search from the top.
  if ((source.starts[source.line] ?? 0) > place) source.line = 0;
  while ((source.starts[source.line + 1] ?? Infinity) <= place) source.line++;
  const now = {
    column,
    source: source.index,
    line: source.line,
    from: place - (source.starts[source.line] ?? 0),
    name: last.name,
  };
  let mapping = vlq(now.column - last.column) + vlq(now.source - last.source);
  mapping += vlq(now.line - last.line) + vlq(now.from - last.from);
  if (was !== undefined) {
    now.name = names.get(was) ?? names.size;
    names.set(was, now.name);
    mapping += vlq(now.name - last.name);
  }
  mappings.push(isFirst ? mapping : `,${mapping}`);
  isFirst = false;
  last = now;
};
```

For **each word**, and not only for each line. An error says "column 19", and if the map only knows where the line starts, then you'd get the start of the line.

## Step 2: small numbers

A large bundle has hundreds of thousands of places, with four or five numbers each. Written as normal JSON, the map would be many times larger than the code. So there are two tricks:

1. **Only the difference** to the last one is written. The next word is mostly in the same source, in the same line, and a few columns further on: `0, 0, 7` instead of `2, 1043, 21`.
2. **Small numbers get few letters.** Each letter has 6 bits. One bit says "there's more", and the other five are the number.

```ts
/** A number in as few letters as possible. Each one has 5 bits of it, and a bit for "there's more". */
export function vlq(number: number): string {
  let rest = number < 0 ? (-number << 1) | 1 : number << 1; // the lowest bit is the sign
  let text = "";
  do {
    const digit = rest & 31;
    rest >>>= 5;
    text += DIGITS.charAt(rest > 0 ? digit | 32 : digit);
  } while (rest > 0);
  return text;
}
```

`AAAM` means "0, 0, 0, 6". This is called VLQ, *variable-length quantity*. You'll find the same idea in many formats, from MIDI files to the way in which SQLite stores numbers.

> [!WARNING]
> `sourcesContent` has your complete original code in it, with all comments. If you put `app.js.map` on a public server, everybody can read it. That may be fine, but decide it on purpose. Many upload the maps only to their error service, and not to the website.

## Step 3: check every word

It's easy to make a map that's off by one. It'd look good at first sight, and lead you to the wrong line at the worst moment. So the test asks about **every single word** of a bundle with all of lodash, and uses the library that most tools use for reading maps:

```ts
/** Every word of the bundle has to lead to the same word in the original, or to its old name. */
function checkWords(text: string, trace: TraceMap): { same: number; renamed: number } {
  const count = { same: 0, renamed: 0 };
  const sources = new Map(
    trace.sources.map((name, i) => [name, trace.sourcesContent?.[i]?.split("\n") ?? []]),
  );
  for (const [i, line] of text.split("\n").entries()) {
    for (const { 0: word, index } of line.matchAll(/[\p{ID_Continue}$#]+/gu)) {
      const { source, line: from, column, name } = originalPositionFor(trace, { line: i + 1, column: index });
      if (source === null) continue; // a word of ours
      const original = sources.get(source)?.[from - 1]?.slice(column) ?? "";
      if (original.startsWith(word)) count.same++;
      else {
        assert.ok(
          name === "default" || (name !== null && original.startsWith(name)),
          `${word} leads to ${original.slice(0, 30)}`,
        );
        count.renamed++;
      }
    }
  }
  return count;
}
```

23,592 words. Each one leads to the same word in the original, or to its old name. And one more test runs Node with a program that fails, and looks for `burn.js:2:9` in the output.

## Break it: guess what's slow

About 200 ms for the demo. For a build on a server, that's nothing. But in watch mode you wait for it after each change. So let's make it faster. What takes the time?

I was sure that it's the parser. It's the largest part, it goes through 630,000 characters one by one, and it creates an object for each word and each node. I already had ideas for how to speed it up. Then I measured each part by itself:

```text
$ node lab/speed.ts
644 modules, 630698 characters
only read the files          first    2 ms, best    2 ms
only parse                   first   23 ms, best   13 ms
parse, and find all names    first   31 ms, best   25 ms
read the graph               first  174 ms, best  151 ms
read it with a cache         first  118 ms, best  110 ms
bundle                       first   25 ms, best   10 ms
source map                   first    2 ms, best    0 ms
```

Parsing takes 13 ms. If I'd made the parser twice as fast, after a week of work, nobody would've noticed. "Read the graph" takes 151 ms, and it consists of reading, parsing, finding names, **and looking for files**. The first three are 27 ms together. So more than 120 ms go into finding out which file `./_baseGetTag.js` is.

A profiler shows it from the other side. `node --cpu-prof` writes a file that you can open in the developer tools of Chrome, under Performance. Here's where the time went in a dozen builds of two programs, one with lodash and one with three.js:

```text
14 %  children      src/core/walk.ts
 9 %  stat
 9 %  realpath
 3 %  lex           src/core/lexer.ts
```

There are 640 modules, but thousands of imports, and a popular module is imported by a hundred others. We've asked the disk each time whether it's there and what its real path is. Now `Disk` remembers it:

```ts
async #file(path: string, specifier: string): Promise<{ id: string; external: boolean }> {
  let real = this.#real.get(path);
  if (!real) {
    real = isFile(path).then((isThere) => (isThere ? realpath(path) : null));
    this.#real.set(path, real);
  }
  const id = await real;
  if (id === null) {
    const near = [`${path}.js`, `${path}.mjs`, join(path, "index.js"), `${path.replace(/\.js$/, "")}.ts`];
    const isThere = await Promise.all(near.map(isFile));
    const other = near[isThere.indexOf(true)];
    const hint = other ? `, but there's ${relative(dirname(path), other)}` : "";
    throw new Error(`can't find "${specifier}"${hint}`);
  }
  if (!/\.(m?js|json)$/.test(id)) {
    throw new Error(`"${specifier}" is ${this.show(id)}, and that's neither a module nor JSON`);
  }
  return { id, external: false };
}
```

It keeps the **promise**, not the result. A hundred modules ask at the same time, before there's an answer, and they all get the same promise. If it kept the result, all hundred would ask the disk.

The other one is `children`. It was a generator, a nice short one. But a generator has to be stopped and continued for each value, and this one is called for every node of every tree. As a normal function that returns a list, it's just as short, and finding names is a third faster:

```text
                             before    after
parse, and find all names     25 ms    17 ms
read the graph               151 ms    81 ms
read it with a cache         110 ms    48 ms
```

> [!TIP]
> Measure first, then change **one** thing, then measure again. And write down the numbers from before. Otherwise you'll believe that it got faster, because you've worked on it.

## Step 4: watch

With `-w`, smeltpack stays and builds again when a file changes. Most of the modules haven't changed, so there's a cache: if the text is the same as last time, we take the tree from last time.

```ts
const known = cache.get(id);
if (known?.text === text) return known;
```

That's safe, because nothing ever changes a module after it's been read. The new names are in the `Linker`, and not in the variables. In F3.4, it would have been easier to write `variable.newName = "a$1"`. Then the second build would've started with the names of the first.

The cache compares the **text**, not the time of the last change. Reading all files takes 2 ms, and a time can lie, for example after `git checkout`.

```ts
/** Builds again whenever one of the files changes. */
import { watch, type FSWatcher } from "node:fs";
import { dirname, join } from "node:path";
import type { BuildResult } from "./build.ts";

/** Editors often write a file in several steps, so wait until it's quiet for a moment. */
const QUIET = 50;

export interface WatchOptions {
  readonly run: () => Promise<BuildResult>;
  readonly onResult: (result: BuildResult) => void;
  readonly onError: (error: unknown) => void;
  /** These folders are watched from the start, so that a first mistake can be corrected too. */
  readonly folders: readonly string[];
}

/** Returns a function that ends it. */
export function watchFiles({ run, onResult, onError, folders }: WatchOptions): () => void {
  const watchers = new Map<string, FSWatcher>();
  let files: ReadonlySet<string> | null = null;
  let timer: NodeJS.Timeout | undefined;
  let isBuilding = false;
  let again = false;

  const watchFolder = (folder: string): void => {
    if (watchers.has(folder)) return;
    // We watch folders, not files: many editors replace a file by a new one, and then nobody watches that.
    const watcher = watch(folder, (_, name) => {
      if (name !== null && files !== null && !files.has(join(folder, name))) return;
      clearTimeout(timer);
      timer = setTimeout(() => void rebuild(), QUIET);
    });
    watcher.on("error", onError);
    watchers.set(folder, watcher);
  };
  const rebuild = async (): Promise<void> => {
    if (isBuilding) {
      again = true; // the running build may have read the old text
      return;
    }
    isBuilding = true;
    try {
      const result = await run();
      const ids = result.graph.order.map(({ id }) => id).filter((id) => !id.includes("node_modules"));
      files = new Set(ids);
      for (const id of ids) watchFolder(dirname(id));
      onResult(result);
    } catch (error) {
      files = null; // the missing file could be any
      onError(error);
    } finally {
      isBuilding = false;
    }
    if (again) {
      again = false;
      await rebuild();
    }
  };
  for (const folder of folders) watchFolder(folder);
  void rebuild();
  return () => {
    clearTimeout(timer);
    for (const watcher of watchers.values()) watcher.close();
  };
}
```

Four things that you only learn when you use it:

- **Watch folders, not files.** Many editors write a new file and put it in the place of the old one. If you watch the file, then you watch the old one, which is gone.
- **Wait until it's quiet.** One "save" can be three events.
- **A change during a build.** We may have read that file already. So `again` remembers that there has to be another one.
- **After a mistake, listen to everything.** If `./lgo.js` is missing, we can't know which file you'll create next.

```text
$ smeltpack src/main.js -o dist/app.js -w
644 modules, 8.8 kB in dist/app.js, 211 ms
644 modules, 8.8 kB in dist/app.js, 75 ms
src/limits.js:1:30: expected a value, but there's ","

  export const limits = { hot: , lines: 100 };
                               ^
644 modules, 8.8 kB in dist/app.js, 80 ms
```

`build.ts` writes to a temporary file first, and renames it. If a browser or a server reads `app.js` at this moment, it gets the old one or the new one, but never half of it.

## Step 5: pack yourself

For npm, the TypeScript has to become JavaScript, since Node doesn't run TypeScript inside of `node_modules`. `tsc` makes 17 files of it. And who could make one file out of these?

```json
"build": "tsc -p tsconfig.build.json && node dist/main.js dist/main.js -o bin/smeltpack.js"
```

```text
$ npm run build
17 modules, 135.1 kB in bin/smeltpack.js, 51 ms

$ node bin/smeltpack.js dist/main.js -o again.js
17 modules, 135.1 kB in again.js, 55 ms

$ cmp again.js bin/smeltpack.js && echo same
same
```

A program that builds itself is an old custom with compilers, and it's a hard test. The bundle contains the lexer, the parser and all rules for names. If one of them was wrong in it, the second run would crash or write something else.

`npm pack` shows what would be published: `bin/smeltpack.js` and `package.json`, 31 kB together. No dependencies, so there's nothing for tinderlock to complain about.

## What we have, and what we don't

smeltpack bundles real libraries, and we've compared every step with somebody who knows. It's **not** a replacement for esbuild or Rollup:

- no CommonJS, so no React without `--external`
- one output file, so no `import()` of your own modules
- it doesn't make names shorter, and it doesn't read TypeScript or CSS
- the parser doesn't find every mistake (F3.2)
- it's tested on Linux, with Node 24 and 26. Paths on Windows are thought of, but not tried

But when your bundler does something strange tomorrow, you'll know where to look. It's no magic. It's a list of words, a tree, a graph, and a lot of care.

## Practice

**1.** Write the way back for `vlq`: `numbersIn("kBAAM")` returns `[18, 0, 0, 6]`. How do you test it without writing down examples?

:::solution
```ts
const DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

/** The numbers in a mapping such as "kBAAM". */
export function numbersIn(text: string): number[] {
  const numbers: number[] = [];
  let value = 0;
  let shift = 0;
  for (const letter of text) {
    const digit = DIGITS.indexOf(letter);
    value |= (digit & 31) << shift;
    shift += 5;
    if (digit & 32) continue; // there's more
    numbers.push(value & 1 ? -(value >> 1) : value >> 1);
    value = shift = 0;
  }
  return numbers;
}
```

Take random numbers, turn them into letters and back again: the result has to be what you started with. Such a **round trip** is a good test wherever there are two directions.
:::

**2.** The cache holds the modules of the last build. After some hours in watch mode, you've deleted twenty files and removed a library. What about the cache?

:::answer
It only grows: nobody removes a module that isn't used any more. For a day's work, that's a few megabytes. If you want it clean, build a new `Map` in each `readGraph` that only has the modules of this graph, and swap it for the old one. In cinderpost, which runs for months, the same thing would be a leak. How long something lives decides how careful you have to be.
:::

**3.** "Read the graph" with a cache still takes 48 ms, although nothing is parsed. Where would you look next?

:::hint
What do we still do for each import of each module, even if its answer is in the `Map`?
:::

:::answer
There's still one `stat` and one `realpath` for each file, since every build has a new `Disk`. `realpath` goes through every folder above the file, and these are the same for all 640. You could remember the real path of each folder, and only ask about the file itself. Keeping the `Disk` between builds would be faster still, but then it wouldn't notice when a file appears or goes away. Profile first!
:::

## The files

`lab/size`, `lab/size.ts`, `lab/liar` and `lab/show.ts` aren't in the finished version any more.

:::solution package.json
```json
{
  "name": "smeltpack",
  "version": "1.0.0",
  "description": "A bundler: reads JavaScript modules, throws away what's unused, and writes one file",
  "license": "MIT",
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "bin": {
    "smeltpack": "bin/smeltpack.js"
  },
  "files": [
    "bin"
  ],
  "scripts": {
    "build": "tsc -p tsconfig.build.json && node dist/main.js dist/main.js -o bin/smeltpack.js",
    "prepack": "npm run build",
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

:::solution tsconfig.build.json
```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "noEmit": false,
    "outDir": "dist",
    "rootDir": "src",
    "rewriteRelativeImportExtensions": true
  },
  "include": ["src"]
}
```
:::

:::solution src/core/bundle.ts
```ts
/** Puts all modules into one file, one after the other. */
import type { ModuleItem, Statement } from "./ast.ts";
import { Edits, type Piece } from "./edits.ts";
import type { Graph, Target } from "./graph.ts";
import { lex } from "./lexer.ts";
import { allStars, Linker, type Use } from "./link.ts";
import type { Module } from "./module.ts";
import { Variable } from "./scope.ts";
import { keepAll, shake, type Kept } from "./shake.ts";

type Item = Statement | ModuleItem;

/** Pieces of modules, and texts of our own in between. */
export type Output = (string | (Piece & { readonly module: Module }))[];

export function bundle(graph: Graph, options: { readonly keepAll?: boolean | undefined } = {}): Output {
  checkWishes(graph);
  const linker = new Linker(graph);
  const exported = graph.exportsOf(graph.entry);
  const kept = options.keepAll ? keepAll(graph) : shake(graph, linker);
  const uses = linker.uses.filter(({ module, reference }) => kept.get(module)?.has(reference.item));
  linker.chooseNames(allTargets(graph, linker, kept, uses, exported), uses);

  const output: Output = [];
  const [hashbang] = /^#!.*\n/.exec(graph.entry.text) ?? [];
  if (hashbang) output.push(hashbang);
  output.push(...importLines(graph, linker));
  for (const module of linker.namespaces.keys()) output.push(namespaceObject(graph, linker, module));

  const edits = new Map(graph.order.map((module) => [module, new Edits(module.text)]));
  rename(linker, uses, edits);
  for (const module of graph.order) {
    const changes = edits.get(module) ?? new Edits(module.text);
    const code = moduleCode(module, kept.get(module), changes, linker);
    if (code.length > 0) output.push(`\n// ${graph.host.show(module.id)}\n`, ...code);
  }
  output.push(...exportLines(graph, linker, exported));
  return output;
}

/** Also what nobody uses has to exist, as in Node. */
function checkWishes(graph: Graph): void {
  for (const module of graph.order) {
    for (const wish of module.imports.values()) graph.follow(module, wish);
    for (const what of module.exports.values()) if (!(what instanceof Variable)) graph.follow(module, what);
  }
}

/** Everything that needs a name, in the order in which it gets one. */
function* allTargets(
  graph: Graph,
  linker: Linker,
  kept: Kept,
  uses: readonly Use[],
  exported: Map<string, Target>,
): Generator<Target> {
  for (const module of graph.order) {
    const items = kept.get(module);
    for (const variable of module.names.top.names.values()) {
      if (variable.declared.some(({ item }) => items?.has(item)) && variable.kind !== "import")
        yield { kind: "variable", module, variable };
    }
    const own = module.exports.get("default");
    if (own instanceof Variable && own.kind === "default" && items?.size)
      yield { kind: "variable", module, variable: own };
  }
  for (const { target } of uses) yield target;
  yield* exported.values();
  // An object for a module needs names for all that's in it, and that can be another module as an object.
  for (const module of linker.namespaces.keys()) yield* graph.exportsOf(module).values();
}

/** Writes the chosen names into all modules. */
function rename(linker: Linker, uses: readonly Use[], edits: ReadonlyMap<Module, Edits>): void {
  for (const { module, reference, target } of uses) {
    const { node, shorthand, member } = reference;
    const name = linker.name(target);
    const { start, end } = member ?? node;
    if (member || name !== node.name) {
      edits.get(module)?.replace(start, end, shorthand ? `${node.name}: ${name}` : name, node.name);
    }
  }
  for (const [module, changes] of edits) {
    for (const variable of module.names.top.names.values()) {
      if (variable.kind === "import") continue;
      const name = linker.name({ kind: "variable", module, variable });
      if (name === variable.name) continue;
      for (const { node, shorthand } of variable.declared) {
        changes.replace(node.start, node.end, shorthand ? `${node.name}: ${name}` : name, node.name);
      }
    }
  }
}

function moduleCode(
  module: Module,
  kept: ReadonlySet<number> | undefined,
  changes: Edits,
  linker: Linker,
): Output {
  const output: Output = [];
  let end = 0;
  for (const [i, item] of module.program.body.entries()) {
    const licence = licencesIn(module.text.slice(end, item.start));
    end = item.end;
    if (licence) output.push(licence);
    if (!hasCode(item) || !kept?.has(i)) continue;
    unwrap(module, item, changes, linker);
    for (const piece of changes.pieces(item.start, item.end)) output.push({ ...piece, module });
    output.push(needsSemicolon(item) && !module.text.endsWith(";", item.end) ? ";\n" : "\n");
  }
  return output;
}

/** Imports and lists of exports only connect modules, and that's done now. */
function hasCode(item: Item): boolean {
  if (item.type === "ImportDeclaration" || item.type === "ExportAllDeclaration") return false;
  if (item.type === "ExpressionStatement" && item.directive !== undefined) return false;
  return item.type !== "ExportNamedDeclaration" || item.declaration !== null;
}

/** Takes the export away from a declaration, and gives a name to a default without one. */
function unwrap(module: Module, item: Item, changes: Edits, linker: Linker): void {
  if (item.type === "ExportNamedDeclaration" && item.declaration) {
    changes.replace(item.start, item.declaration.start, "");
  }
  if (item.type !== "ExportDefaultDeclaration") return;
  const { declaration } = item;
  const variable = module.exports.get("default");
  if (!(variable instanceof Variable)) return;
  const name = linker.name({ kind: "variable", module, variable });
  if (declaration.type !== "FunctionDeclaration" && declaration.type !== "ClassDeclaration") {
    const { end } = lex(module.text, lex(module.text, item.start).end); // the word "default"
    changes.replace(item.start, end, `const ${name} =`, "default");
    return;
  }
  changes.replace(item.start, declaration.start, "");
  if (declaration.id) return;
  // The name goes in front of the ( of a function, and right behind the word "class".
  let token = lex(module.text, declaration.start);
  while (token.value !== "(" && token.value !== "class") token = lex(module.text, token.end);
  const at = token.value === "(" ? token.start : token.end;
  changes.replace(at, at, ` ${name}`, "default");
}

/**
 * "a = b" and "(c)()" on two lines are two statements only because of what's between them.
 * If that goes away, they'd become one, so we write the semicolon that was left out.
 */
function needsSemicolon(item: Item): boolean {
  switch (item.type) {
    case "FunctionDeclaration":
    case "ClassDeclaration":
    case "BlockStatement":
    case "SwitchStatement":
    case "TryStatement":
      return false;
    case "ExportNamedDeclaration":
      return item.declaration !== null && needsSemicolon(item.declaration);
    case "ExportDefaultDeclaration":
      return !["FunctionDeclaration", "ClassDeclaration"].includes(item.declaration.type);
    case "IfStatement":
      return needsSemicolon(item.alternate ?? item.consequent);
    case "ForStatement":
    case "ForInStatement":
    case "ForOfStatement":
    case "WhileStatement":
    case "LabeledStatement":
      return needsSemicolon(item.body);
    default:
      return true;
  }
}

/** Comments between the statements go away, except the ones that a licence wants us to keep. */
function licencesIn(gap: string): string {
  const comments = gap.match(/\/\*[^]*?\*\/|\/\/.*/g) ?? [];
  const kept = comments.filter((text) => /^\/[/*]!|@licen[sc]e|@preserve/.test(text));
  return kept.map((text) => `${text}\n`).join("");
}

function* importLines(graph: Graph, linker: Linker): Generator<string> {
  const ids = new Set(graph.order.flatMap((module) => graph.externals(module)));
  for (const id of ids) {
    const from = JSON.stringify(id);
    const list: string[] = [];
    for (const name of linker.externals.get(id)?.keys() ?? []) {
      const local = linker.name({ kind: "external", id, name });
      if (name === "*") yield `import * as ${local} from ${from};\n`;
      else list.push(name === local ? name : `${key(name)} as ${local}`);
    }
    if (list.length > 0) yield `import { ${list.join(", ")} } from ${from};\n`;
    else if (!linker.externals.get(id)?.has("*")) yield `import ${from};\n`;
  }
}

/** The object that import * as x gives. Its properties always show the newest value. */
function namespaceObject(graph: Graph, linker: Linker, module: Module): string {
  const name = linker.name({ kind: "namespace", module });
  const properties = [...graph.exportsOf(module)].map(
    ([exported, target]) => `  get ${key(exported)}() { return ${linker.name(target)}; },\n`,
  );
  return [
    `const ${name} = /* @__PURE__ */ Object.freeze({\n  __proto__: null,\n`,
    `  [Symbol.toStringTag]: "Module",\n${properties.join("")}});\n`,
  ].join("");
}

function* exportLines(graph: Graph, linker: Linker, exported: Map<string, Target>): Generator<string> {
  const names = [...exported].map(([name, target]) => {
    const local = linker.name(target);
    return local === name ? name : `${local} as ${key(name)}`;
  });
  if (names.length > 0) yield `\nexport { ${names.join(", ")} };\n`;
  for (const id of new Set(allStars(graph, graph.entry).map(({ from }) => from))) {
    yield `export * from ${JSON.stringify(id)};\n`;
  }
}

/** A name that can stand in { }, or else a string. */
const key = (name: string): string =>
  /^[\p{ID_Start}$_][\p{ID_Continue}$]*$/u.test(name) ? name : JSON.stringify(name);

export const textOf = (output: Output): string =>
  output.map((piece) => (typeof piece === "string" ? piece : piece.text)).join("");
```
:::

:::solution src/core/graph.ts
```ts
/** All modules of a program, and what's behind each name that they share. */
import { readModule, type Module, type Wish } from "./module.ts";
import { CodeError, describe } from "./problem.ts";
import { Variable } from "./scope.ts";

/** What the graph needs from outside. In tests, that's a few texts in memory. */
export interface Host {
  /** Finds a module. An external one stays outside of the bundle, such as node:fs. */
  resolve(specifier: string, from: string): Promise<{ readonly id: string; readonly external: boolean }>;
  /** The text of a module, always as JavaScript. */
  read(id: string): Promise<string>;
  /** Does the module do something when it's loaded, or does it only export? Its package can tell. */
  hasEffects(id: string): Promise<boolean>;
  /** How to call it when talking to a person. */
  show(id: string): string;
}

/** What a name means in the end. */
export type Target =
  | { readonly kind: "variable"; readonly module: Module; readonly variable: Variable }
  | { readonly kind: "namespace"; readonly module: Module }
  | { readonly kind: "external"; readonly id: string; readonly name: string };

/** A mistake that a person can fix. The message says where and what. */
export class BuildError extends Error {
  override name = "BuildError";
}

export class Graph {
  readonly host: Host;
  readonly entry: Module;
  /** In the order in which they run: first what a module needs, and then the module. */
  readonly order: readonly Module[];
  /** Pairs of modules that need each other, directly or not. */
  readonly cycles: readonly (readonly [Module, Module])[];
  readonly #targets: ReadonlyMap<Module, ReadonlyMap<string, Module | string>>;
  readonly #withoutEffects: ReadonlySet<Module>;

  constructor(
    host: Host,
    entry: Module,
    targets: Map<Module, Map<string, Module | string>>,
    withoutEffects: Set<Module>,
  ) {
    this.host = host;
    this.entry = entry;
    this.#targets = targets;
    this.#withoutEffects = withoutEffects;
    const order: Module[] = [];
    const cycles: [Module, Module][] = [];
    const state = new Map<Module, "open" | "done">();
    // A stack of our own: with recursion, a long chain of modules could be too deep.
    const stack = [{ module: entry, rest: this.needs(entry) }];
    state.set(entry, "open");
    for (let top = stack.at(-1); top; top = stack.at(-1)) {
      const next = top.rest.shift();
      if (next === undefined) {
        state.set(top.module, "done");
        order.push(top.module);
        stack.pop();
      } else if (!state.has(next)) {
        state.set(next, "open");
        stack.push({ module: next, rest: this.needs(next) });
      } else if (state.get(next) === "open") cycles.push([top.module, next]);
    }
    this.order = order;
    this.cycles = cycles;
  }

  hasEffects(module: Module): boolean {
    return !this.#withoutEffects.has(module);
  }

  /** The modules that this one asks for, without the external ones. */
  needs(module: Module): Module[] {
    return [...module.requests.keys()]
      .map((from) => this.target(module, from))
      .filter((target) => typeof target !== "string");
  }

  /** The external modules that this one asks for. */
  externals(module: Module): string[] {
    return [...module.requests.keys()]
      .map((from) => this.target(module, from))
      .filter((target) => typeof target === "string");
  }

  /** What an import leads to: a module, or the name of an external one. */
  target(module: Module, from: string): Module | string {
    const target = this.#targets.get(module)?.get(from);
    if (target === undefined) throw new Error(`nobody has looked for ${from}`);
    return target;
  }

  /** Follows a wish through all modules that only pass it on. */
  follow(module: Module, wish: Wish): Target {
    const { from, name, at } = wish;
    const target = this.target(module, from);
    if (typeof target === "string") return { kind: "external", id: target, name };
    if (name === "*") return { kind: "namespace", module: target };
    const found = this.#export(target, name, new Set());
    if (found === "unclear") {
      this.fail(module, `"${name}" comes from more than one "export *" in "${from}"`, at);
    }
    if (found === null) {
      const known = [...this.exportsOf(target).keys()];
      const some = known.slice(0, 8).join(", ") + (known.length > 8 ? ", ..." : "");
      this.fail(module, `"${from}" doesn't export "${name}". It has: ${some || "nothing"}`, at);
    }
    return found;
  }

  #export(module: Module, name: string, seen: Set<string>): Target | "unclear" | null {
    const key = `${name} ${module.id}`;
    if (seen.has(key)) return null; // a circle of modules that only pass it on
    seen.add(key);
    const own = module.exports.get(name);
    if (own instanceof Variable) return { kind: "variable", module, variable: own };
    if (own) {
      const target = this.target(module, own.from);
      if (typeof target === "string") return { kind: "external", id: target, name: own.name };
      return own.name === "*" ? { kind: "namespace", module: target } : this.#export(target, own.name, seen);
    }
    if (name === "default") return null; // export * leaves the default out
    let found: Target | null = null;
    let external: Target | null = null;
    for (const { from } of module.stars) {
      const target = this.target(module, from);
      if (typeof target === "string") {
        external ??= { kind: "external", id: target, name };
        continue;
      }
      const other = this.#export(target, name, seen);
      if (other === "unclear") return other;
      if (other && found && !same(other, found)) return "unclear";
      found ??= other;
    }
    return found ?? external;
  }

  /** Everything that a module exports, also through export *. */
  exportsOf(module: Module): Map<string, Target> {
    const names = new Set<string>();
    const seen = new Set<Module>();
    const collect = (from: Module, isTop: boolean): void => {
      if (seen.has(from)) return;
      seen.add(from);
      for (const name of from.exports.keys()) if (isTop || name !== "default") names.add(name);
      for (const star of from.stars) {
        const target = this.target(from, star.from);
        if (typeof target !== "string") collect(target, false);
      }
    };
    collect(module, true);
    const result = new Map<string, Target>();
    // Objects of modules have their names in the order of the alphabet.
    for (const name of [...names].sort()) {
      const target = this.#export(module, name, new Set());
      if (target && target !== "unclear") result.set(name, target);
    }
    return result;
  }

  fail(module: Module, problem: string, at: number): never {
    throw new BuildError(describe(new CodeError(problem, at), this.host.show(module.id), module.text));
  }
}

function same(a: Target, b: Target): boolean {
  if (a.kind === "variable" && b.kind === "variable") return a.variable === b.variable;
  if (a.kind === "namespace" && b.kind === "namespace") return a.module === b.module;
  return a.kind === "external" && b.kind === "external" && a.id === b.id && a.name === b.name;
}

/** Modules from an earlier time. Nothing ever changes in a module, so it can be used again. */
export type Cache = Map<string, Module>;

/** Reads the first module, and everything that it needs. */
export async function readGraph(entryId: string, host: Host, cache: Cache = new Map()): Promise<Graph> {
  const modules = new Map<string, Promise<Module>>();
  const targets = new Map<Module, Map<string, Module | string>>();
  const waiting: Promise<Module>[] = [];
  const withoutEffects = new Set<Module>();

  const load = (id: string): Promise<Module> => {
    let module = modules.get(id);
    if (!module) {
      module = read(id);
      modules.set(id, module);
      module.catch(() => undefined); // if it fails, that's reported below, when its turn comes
      waiting.push(module);
    }
    return module;
  };
  const read = async (id: string): Promise<Module> => {
    const text = await host.read(id);
    const known = cache.get(id);
    if (known?.text === text) return known;
    try {
      const module = onlyModule(readModule(id, text));
      cache.set(id, module);
      return module;
    } catch (error) {
      if (!(error instanceof CodeError)) throw error;
      throw new BuildError(describe(error, host.show(id), text), { cause: error });
    }
  };

  const entry = await load(entryId);
  // The list grows while we go through it, since every module can bring new ones.
  for (const promise of waiting) {
    const module = await promise;
    if (!(await host.hasEffects(module.id))) withoutEffects.add(module);
    const found = [...module.requests].map(async ([from, at]) => {
      try {
        const { id, external } = await host.resolve(from, module.id);
        return { from, target: external ? id : load(id) };
      } catch (error) {
        const place = describe(
          new CodeError((error as Error).message, at),
          host.show(module.id),
          module.text,
        );
        throw new BuildError(place, { cause: error });
      }
    });
    for (const { source } of module.names.dynamicImports) {
      if (source.type !== "Literal") continue; // only known when it runs
      const { external } = await host
        .resolve(String(source.value), module.id)
        .catch(() => ({ external: true }));
      if (external) continue;
      const problem = "a module that's loaded later needs a file of its own, and smeltpack only writes one";
      throw new BuildError(describe(new CodeError(problem, source.start), host.show(module.id), module.text));
    }
    const links = new Map<string, Module | string>();
    targets.set(module, links);
    for (const { from, target } of await Promise.all(found)) links.set(from, await target);
  }
  return new Graph(host, entry, targets, withoutEffects);
}

/** The old format of packages can't be checked like modules can, so we don't take it. */
function onlyModule(module: Module): Module {
  if (module.requests.size > 0 || module.exports.size > 0) return module;
  for (const name of ["module", "exports", "require"]) {
    const [first] = module.names.globals.get(name) ?? [];
    if (first)
      throw new CodeError(`this file is CommonJS, not a module: it uses "${name}"`, first.node.start);
  }
  return module;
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

/** Where each line of a text starts. */
export function lineStarts(text: string): number[] {
  return [
    0,
    ...Array.from(text.matchAll(/\r\n|[\n\r\u2028\u2029]/g), (found) => found.index + found[0].length),
  ];
}
```
:::

:::solution src/core/sourcemap.ts
```ts
/** Says where each word of the bundle comes from: https://tc39.es/ecma426/ */
import type { Module } from "./module.ts";
import type { Output } from "./bundle.ts";
import { lineStarts } from "./problem.ts";

export interface SourceMap {
  readonly version: 3;
  readonly file: string;
  readonly sources: readonly string[];
  readonly sourcesContent: readonly string[];
  readonly names: readonly string[];
  readonly mappings: string;
}

const WORD = /[\p{ID_Continue}$#]+/gu;

/** The nameOf function gives the path of a module as the map should show it. */
export function mapOf(output: Output, file: string, nameOf: (module: Module) => string): SourceMap {
  const sources = new Map<
    Module,
    { readonly index: number; readonly starts: readonly number[]; line: number }
  >();
  const names = new Map<string, number>();
  const mappings: string[] = [];
  let column = 0;
  /** Each number is only written as the difference to the one before it. */
  let last = { column: 0, source: 0, line: 0, from: 0, name: 0 };
  let isFirst = true;

  const newLines = (text: string): void => {
    const count = text.split("\n").length - 1;
    if (count === 0) {
      column += text.length;
      return;
    }
    mappings.push(";".repeat(count));
    column = text.length - text.lastIndexOf("\n") - 1;
    last = { ...last, column: 0 };
    isFirst = true;
  };

  for (const piece of output) {
    if (typeof piece === "string") {
      newLines(piece);
      continue;
    }
    const { module, text, at, was } = piece;
    let source = sources.get(module);
    if (!source) {
      source = { index: sources.size, starts: lineStarts(module.text), line: 0 };
      sources.set(module, source);
    }
    const add = (place: number): void => {
      // Mostly it's the same line as before or one of the next, so we needn't search from the top.
      if ((source.starts[source.line] ?? 0) > place) source.line = 0;
      while ((source.starts[source.line + 1] ?? Infinity) <= place) source.line++;
      const now = {
        column,
        source: source.index,
        line: source.line,
        from: place - (source.starts[source.line] ?? 0),
        name: last.name,
      };
      let mapping = vlq(now.column - last.column) + vlq(now.source - last.source);
      mapping += vlq(now.line - last.line) + vlq(now.from - last.from);
      if (was !== undefined) {
        now.name = names.get(was) ?? names.size;
        names.set(was, now.name);
        mapping += vlq(now.name - last.name);
      }
      mappings.push(isFirst ? mapping : `,${mapping}`);
      isFirst = false;
      last = now;
    };
    if (was !== undefined || text !== module.text.slice(at, at + text.length)) {
      add(at);
      newLines(text);
      continue;
    }
    let done = 0;
    for (const { index } of text.matchAll(WORD)) {
      newLines(text.slice(done, index));
      add(at + index);
      done = index;
    }
    newLines(text.slice(done));
  }
  return {
    version: 3,
    file,
    sources: [...sources.keys()].map(nameOf),
    sourcesContent: [...sources.keys()].map((module) => module.text),
    names: [...names.keys()],
    mappings: mappings.join("").replace(/;+$/, ""),
  };
}

const DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

/** A number in as few letters as possible. Each one has 5 bits of it, and a bit for "there's more". */
export function vlq(number: number): string {
  let rest = number < 0 ? (-number << 1) | 1 : number << 1; // the lowest bit is the sign
  let text = "";
  do {
    const digit = rest & 31;
    rest >>>= 5;
    text += DIGITS.charAt(rest > 0 ? digit | 32 : digit);
  } while (rest > 0);
  return text;
}
```
:::

:::solution src/core/walk.ts
```ts
/** Going through a tree without knowing what each node means. */
import type { Node } from "./ast.ts";

/** The nodes directly below this one, in the order of the text. */
export function children(node: Node): Node[] {
  const found: Node[] = [];
  for (const key in node) {
    const value: unknown = node[key as keyof Node];
    if (typeof value !== "object" || value === null) continue;
    if (Array.isArray(value)) {
      for (const item of value) if (isNode(item)) found.push(item);
    } else if (isNode(value)) found.push(value);
  }
  return found;
}

function isNode(value: unknown): value is Node {
  return typeof value === "object" && value !== null && "type" in value && "start" in value;
}

/** One line for each node, with the start of its text. */
export function* outline(node: Node, text: string, depth = 0): Generator<string> {
  const [first = ""] = text.slice(node.start, node.end).split("\n");
  const name = "  ".repeat(depth) + node.type;
  yield `${name.padEnd(38)} ${first.length > 36 ? `${first.slice(0, 33)}...` : first}`;
  for (const child of children(node)) yield* outline(child, text, depth + 1);
}
```
:::

:::solution src/build.ts
```ts
/** From a file to a bundle on the disk. */
import { mkdir, rename, writeFile } from "node:fs/promises";
import { basename, dirname, relative, resolve } from "node:path";
import { bundle, textOf } from "./core/bundle.ts";
import { readGraph, type Cache, type Graph } from "./core/graph.ts";
import { mapOf } from "./core/sourcemap.ts";
import { Disk } from "./resolve.ts";

export interface BuildOptions {
  /** Where to write it. The source map goes next to it. */
  readonly output: string;
  readonly external?: readonly string[];
  readonly keepAll?: boolean;
  readonly sourcemap?: boolean;
  /** Modules of the last time. What hasn't changed isn't parsed again. */
  readonly cache?: Cache;
}

export interface BuildResult {
  readonly graph: Graph;
  readonly size: number;
  readonly milliseconds: number;
}

export async function build(entry: string, options: BuildOptions): Promise<BuildResult> {
  const start = performance.now();
  const disk = new Disk(process.cwd(), options.external);
  const graph = await readGraph(resolve(entry), disk, options.cache);
  const output = bundle(graph, options);
  let text = textOf(output);
  const target = resolve(options.output);
  await mkdir(dirname(target), { recursive: true });
  if (options.sourcemap) {
    const nameOf = ({ id }: { id: string }): string => relative(dirname(target), id).replaceAll("\\", "/");
    const map = mapOf(output, basename(target), nameOf);
    await replace(`${target}.map`, JSON.stringify(map));
    text += `//# sourceMappingURL=${encodeURIComponent(basename(target))}.map\n`;
  }
  await replace(target, text);
  return { graph, size: Buffer.byteLength(text), milliseconds: performance.now() - start };
}

/** Whoever reads the file at this moment gets the old one or the new one, but never half of it. */
async function replace(file: string, text: string): Promise<void> {
  const temporary = `${file}.${process.pid}.tmp`;
  await writeFile(temporary, text);
  await rename(temporary, file);
}
```
:::

:::solution src/main.ts
```ts
#!/usr/bin/env node
/** The command line. */
import { realpath } from "node:fs/promises";
import { dirname } from "node:path";
import { parseArgs } from "node:util";
import { build, type BuildResult } from "./build.ts";
import { BuildError, readGraph, type Cache, type Graph } from "./core/graph.ts";
import { Disk } from "./resolve.ts";
import { watchFiles } from "./watch.ts";

const HELP = `smeltpack FILE -o FILE    all modules of a program in one file
smeltpack graph FILE      what a program is made of, in the order in which it runs

  -o, --output FILE       where to write it
  -m, --sourcemap         also write a map, so that errors show the original places
  -w, --watch             build again whenever a file changes
  --external NAME         leave a package out (can be repeated)
  --keep-all              also write what nobody uses`;

try {
  process.exitCode = await main();
} catch (error) {
  process.exitCode = 1;
  report(error);
}

async function main(): Promise<number> {
  const options = {
    output: { type: "string", short: "o" },
    sourcemap: { type: "boolean", short: "m" },
    watch: { type: "boolean", short: "w" },
    external: { type: "string", multiple: true },
    "keep-all": { type: "boolean" },
    help: { type: "boolean", short: "h" },
  } as const;
  const { values, positionals } = parseArgs({ options, allowPositionals: true });
  const isGraph = positionals[0] === "graph";
  const file = positionals[isGraph ? 1 : 0];
  const { output, external = [], sourcemap = false } = values;
  if (values.help || file === undefined || (output === undefined && !isGraph)) {
    console.log(HELP);
    return values.help ? 0 : 2;
  }
  const entry = await realpath(file);
  if (isGraph || output === undefined) {
    show(await readGraph(entry, new Disk(process.cwd(), external)));
    return 0;
  }
  const cache: Cache = new Map();
  const run = (): Promise<BuildResult> =>
    build(entry, { output, external, sourcemap, keepAll: values["keep-all"] ?? false, cache });
  const onResult = ({ graph, size, milliseconds }: BuildResult): void => {
    const time = `${milliseconds.toFixed(0)} ms`;
    console.log(`${graph.order.length} modules, ${(size / 1000).toFixed(1)} kB in ${output}, ${time}`);
  };
  if (values.watch) watchFiles({ run, onResult, onError: report, folders: [dirname(entry)] });
  else onResult(await run());
  return 0;
}

/** A mistake of the user gets one clear message, and a mistake of ours shows where it is. */
function report(error: unknown): void {
  const isTheirs = error instanceof BuildError || (error instanceof Error && "code" in error);
  console.error(isTheirs ? error.message : error);
}

function show(graph: Graph): void {
  const { host, order, cycles } = graph;
  for (const [i, module] of order.entries()) {
    const size = `${module.text.length}`.padStart(8);
    console.log(`${`${i + 1}`.padStart(4)} ${size}  ${host.show(module.id)}`);
  }
  const total = order.reduce((sum, { text }) => sum + text.length, 0);
  console.log(`${order.length} modules, ${total} characters`);
  for (const [a, b] of cycles) console.log(`a circle: ${host.show(a.id)} needs ${host.show(b.id)}`);
}
```
:::

:::solution src/resolve.ts
```ts
/** Finds modules on the disk, with the rules of Node: https://nodejs.org/api/esm.html#resolution-algorithm */
import { realpath, readFile, stat } from "node:fs/promises";
import { isBuiltin } from "node:module";
import { dirname, join, matchesGlob, relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { Host } from "./core/graph.ts";

/** Which entries of "exports" count for us. The order is the one in the package, not this one. */
const CONDITIONS = new Set(["node", "import", "module-sync", "node-addons", "default"]);

interface Package {
  readonly name?: string;
  readonly type?: string;
  readonly main?: string;
  readonly exports?: unknown;
  readonly imports?: unknown;
  readonly sideEffects?: unknown;
}

export class Disk implements Host {
  readonly #root: string;
  readonly #external: ReadonlySet<string>;
  readonly #packages = new Map<string, Promise<Package | null>>();
  /** The real path of each file that somebody has asked for. Popular modules are asked for a hundred times. */
  readonly #real = new Map<string, Promise<string | null>>();

  constructor(root: string, external: Iterable<string> = []) {
    this.#root = root;
    this.#external = new Set(external);
  }

  show(id: string): string {
    return relative(this.#root, id);
  }

  async read(id: string): Promise<string> {
    const text = await readFile(id, "utf8");
    if (id.endsWith(".json")) return `export default ${JSON.stringify(JSON.parse(text))};\n`;
    return text;
  }

  /** "sideEffects" in package.json is false, or a list of the files that do something. */
  async hasEffects(id: string): Promise<boolean> {
    const owner = await this.owner(id);
    if (!owner) return true;
    const list = owner.info.sideEffects;
    if (!Array.isArray(list)) return list !== false;
    const path = relative(owner.folder, id).replaceAll("\\", "/");
    return list.some((pattern: unknown) => {
      const wanted = String(pattern).replace(/^\.\//, "");
      return matchesGlob(path, wanted.includes("/") ? wanted : `**/${wanted}`);
    });
  }

  async resolve(specifier: string, from: string): Promise<{ id: string; external: boolean }> {
    if (isBuiltin(specifier)) return { id: specifier, external: true };
    if (/^\.{0,2}\//.test(specifier) || specifier === "." || specifier === "..") {
      const url = new URL(specifier, pathToFileURL(from)); // knows %20 and the like
      return this.#file(fileURLToPath(url), specifier);
    }
    if (specifier.startsWith("#")) return this.#import(specifier, from);
    if (/^[a-z][a-z\d+.-]+:/i.test(specifier)) return { id: specifier, external: true };
    const [, name = "", rest = ""] = /^((?:@[^/]+\/)?[^/]+)(.*)$/.exec(specifier) ?? [];
    if (this.#external.has(name)) return { id: specifier, external: true };
    return this.#package(name, `.${rest}`, from);
  }

  async #file(path: string, specifier: string): Promise<{ id: string; external: boolean }> {
    let real = this.#real.get(path);
    if (!real) {
      real = isFile(path).then((isThere) => (isThere ? realpath(path) : null));
      this.#real.set(path, real);
    }
    const id = await real;
    if (id === null) {
      const near = [`${path}.js`, `${path}.mjs`, join(path, "index.js"), `${path.replace(/\.js$/, "")}.ts`];
      const isThere = await Promise.all(near.map(isFile));
      const other = near[isThere.indexOf(true)];
      const hint = other ? `, but there's ${relative(dirname(path), other)}` : "";
      throw new Error(`can't find "${specifier}"${hint}`);
    }
    if (!/\.(m?js|json)$/.test(id)) {
      throw new Error(`"${specifier}" is ${this.show(id)}, and that's neither a module nor JSON`);
    }
    return { id, external: false };
  }

  /** The package.json in this folder, if there is one. */
  #read(folder: string): Promise<Package | null> {
    let found = this.#packages.get(folder);
    if (!found) {
      found = readFile(join(folder, "package.json"), "utf8").then(
        (text) => JSON.parse(text) as Package,
        () => null,
      );
      this.#packages.set(folder, found);
    }
    return found;
  }

  /** The nearest package.json, which says what kind of module a .js file is. */
  async owner(file: string): Promise<{ folder: string; info: Package } | null> {
    for (const folder of foldersAbove(file)) {
      if (folder.endsWith("node_modules")) return null;
      const info = await this.#read(folder);
      if (info) return { folder, info };
    }
    return null;
  }

  async #package(name: string, path: string, from: string): Promise<{ id: string; external: boolean }> {
    const own = await this.owner(from);
    if (own?.info.name === name && own.info.exports !== undefined) {
      return this.#exported(own.folder, own.info, name, path, from); // a package may import itself
    }
    for (const above of foldersAbove(from)) {
      const folder = join(above, "node_modules", name);
      const info = await this.#read(folder);
      if (!info && !(await isFolder(folder))) continue;
      if (info?.exports !== undefined) return this.#exported(folder, info, name, path, from);
      if (path !== ".") return this.#file(join(folder, path), name + path.slice(1));
      const main = info?.main ?? "index.js";
      for (const file of [main, `${main}.js`, join(main, "index.js"), "index.js"]) {
        if (await isFile(join(folder, file))) return this.#file(join(folder, file), name);
      }
      throw new Error(`the package "${name}" has nothing to import`);
    }
    throw new Error(`can't find the package "${name}". Is it installed?`);
  }

  async #exported(folder: string, info: Package, name: string, path: string, from: string) {
    const { exports } = info;
    const isMap = typeof exports === "object" && exports !== null && !Array.isArray(exports);
    const hasPaths = isMap && Object.keys(exports).some((key) => key.startsWith("."));
    const table = hasPaths ? (exports as Record<string, unknown>) : { ".": exports };
    const target = lookUp(table, path);
    if (target === null) throw new Error(`the package "${name}" doesn't export "${path}"`);
    return this.#target(folder, target, name + path.slice(1), from);
  }

  /** #names are the private shortcuts of a package. */
  async #import(specifier: string, from: string): Promise<{ id: string; external: boolean }> {
    const own = await this.owner(from);
    const target = own && lookUp((own.info.imports ?? {}) as Record<string, unknown>, specifier);
    if (!target) throw new Error(`"${specifier}" isn't in "imports" of the package.json`);
    return this.#target(own.folder, target, specifier, from);
  }

  #target(folder: string, target: string, specifier: string, from: string) {
    if (target.startsWith("./")) return this.#file(join(folder, target), specifier);
    if (target.startsWith("../")) throw new Error(`"${specifier}" leads out of its package`);
    return this.resolve(target, from);
  }
}

/** Finds a path in "exports" or "imports". An exact one wins, then the pattern with the longest start. */
function lookUp(table: Readonly<Record<string, unknown>>, path: string): string | null {
  if (!path.includes("*") && Object.hasOwn(table, path)) return choose(table[path], "");
  const patterns = Object.keys(table)
    .filter((key) => key.includes("*"))
    .sort((a, b) => b.indexOf("*") - a.indexOf("*") || b.length - a.length);
  for (const key of patterns) {
    const [before = "", after = ""] = key.split("*");
    if (path.length >= key.length && path.startsWith(before) && path.endsWith(after)) {
      return choose(table[key], path.slice(before.length, path.length - after.length));
    }
  }
  return null;
}

/** Goes through { import: ..., default: ... }, and takes the first one that's meant for us. */
function choose(target: unknown, star: string): string | null {
  if (typeof target === "string") return target.replaceAll("*", star);
  if (Array.isArray(target)) return choose(target[0], star);
  if (typeof target !== "object" || target === null) return null;
  for (const [condition, inner] of Object.entries(target)) {
    if (!CONDITIONS.has(condition)) continue;
    const found = choose(inner, star);
    if (found !== null || inner === null) return found;
  }
  return null;
}

function foldersAbove(path: string): string[] {
  const folders: string[] = [];
  for (let folder = dirname(resolve(path)); ; folder = dirname(folder)) {
    folders.push(folder);
    if (folder === dirname(folder)) return folders;
  }
}

const isFile = (path: string): Promise<boolean> =>
  stat(path).then(
    (info) => info.isFile(),
    () => false,
  );
const isFolder = (path: string): Promise<boolean> =>
  stat(path).then(
    (info) => info.isDirectory(),
    () => false,
  );
```
:::

:::solution src/watch.ts
```ts
/** Builds again whenever one of the files changes. */
import { watch, type FSWatcher } from "node:fs";
import { dirname, join } from "node:path";
import type { BuildResult } from "./build.ts";

/** Editors often write a file in several steps, so wait until it's quiet for a moment. */
const QUIET = 50;

export interface WatchOptions {
  readonly run: () => Promise<BuildResult>;
  readonly onResult: (result: BuildResult) => void;
  readonly onError: (error: unknown) => void;
  /** These folders are watched from the start, so that a first mistake can be corrected too. */
  readonly folders: readonly string[];
}

/** Returns a function that ends it. */
export function watchFiles({ run, onResult, onError, folders }: WatchOptions): () => void {
  const watchers = new Map<string, FSWatcher>();
  let files: ReadonlySet<string> | null = null;
  let timer: NodeJS.Timeout | undefined;
  let isBuilding = false;
  let again = false;

  const watchFolder = (folder: string): void => {
    if (watchers.has(folder)) return;
    // We watch folders, not files: many editors replace a file by a new one, and then nobody watches that.
    const watcher = watch(folder, (_, name) => {
      if (name !== null && files !== null && !files.has(join(folder, name))) return;
      clearTimeout(timer);
      timer = setTimeout(() => void rebuild(), QUIET);
    });
    watcher.on("error", onError);
    watchers.set(folder, watcher);
  };
  const rebuild = async (): Promise<void> => {
    if (isBuilding) {
      again = true; // the running build may have read the old text
      return;
    }
    isBuilding = true;
    try {
      const result = await run();
      const ids = result.graph.order.map(({ id }) => id).filter((id) => !id.includes("node_modules"));
      files = new Set(ids);
      for (const id of ids) watchFolder(dirname(id));
      onResult(result);
    } catch (error) {
      files = null; // the missing file could be any
      onError(error);
    } finally {
      isBuilding = false;
    }
    if (again) {
      again = false;
      await rebuild();
    }
  };
  for (const folder of folders) watchFolder(folder);
  void rebuild();
  return () => {
    clearTimeout(timer);
    for (const watcher of watchers.values()) watcher.close();
  };
}
```
:::

:::solution lab/speed.ts
```ts
/** Where does the time go? node lab/speed.ts FILE */
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { bundle, textOf } from "../src/core/bundle.ts";
import { readGraph, type Cache } from "../src/core/graph.ts";
import { readModule } from "../src/core/module.ts";
import { parse } from "../src/core/parser.ts";
import { mapOf } from "../src/core/sourcemap.ts";
import { Disk } from "../src/resolve.ts";

const entry = resolve(process.argv[2] ?? "demo/src/main.js");
const time = async (name: string, run: () => unknown): Promise<void> => {
  const times: number[] = [];
  for (let i = 0; i < 15; i++) {
    const start = performance.now();
    await run();
    times.push(performance.now() - start);
  }
  const [first = 0] = times;
  const best = Math.min(...times);
  console.log(
    `${name.padEnd(28)} first ${first.toFixed(0).padStart(4)} ms, best ${best.toFixed(0).padStart(4)} ms`,
  );
};

const graph = await readGraph(entry, new Disk(process.cwd()));
const texts = graph.order.map(({ id, text }) => ({ id, text }));
const output = bundle(graph);
const cache: Cache = new Map(graph.order.map((module) => [module.id, module]));
console.log(`${texts.length} modules, ${texts.reduce((sum, { text }) => sum + text.length, 0)} characters`);
await time("only read the files", () => Promise.all(texts.map(({ id }) => readFile(id, "utf8"))));
await time("only parse", () => {
  for (const { text } of texts) parse(text);
});
await time("parse, and find all names", () => {
  for (const { id, text } of texts) readModule(id, text);
});
await time("read the graph", () => readGraph(entry, new Disk(process.cwd())));
await time("read it with a cache", () => readGraph(entry, new Disk(process.cwd()), cache));
await time("bundle", () => textOf(bundle(graph)));
await time("source map", () => JSON.stringify(mapOf(output, "app.js", ({ id }) => id)));
```
:::

:::solution test/sourcemap.test.ts
```ts
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtemp, readFile, realpath, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { test } from "node:test";
import { promisify } from "node:util";
import { originalPositionFor, TraceMap } from "@jridgewell/trace-mapping";
import { build } from "../src/build.ts";
import { bundle, textOf } from "../src/core/bundle.ts";
import { readGraph } from "../src/core/graph.ts";
import { mapOf, vlq } from "../src/core/sourcemap.ts";
import { Disk } from "../src/resolve.ts";
import { graphOf } from "./memory.ts";

test("numbers as letters", () => {
  assert.deepEqual([0, 1, -1, 15, 16, -16, 1000].map(vlq), ["A", "C", "D", "e", "gB", "hB", "w+B"]);
});

/** Every word of the bundle has to lead to the same word in the original, or to its old name. */
function checkWords(text: string, trace: TraceMap): { same: number; renamed: number } {
  const count = { same: 0, renamed: 0 };
  const sources = new Map(
    trace.sources.map((name, i) => [name, trace.sourcesContent?.[i]?.split("\n") ?? []]),
  );
  for (const [i, line] of text.split("\n").entries()) {
    for (const { 0: word, index } of line.matchAll(/[\p{ID_Continue}$#]+/gu)) {
      const { source, line: from, column, name } = originalPositionFor(trace, { line: i + 1, column: index });
      if (source === null) continue; // a word of ours
      const original = sources.get(source)?.[from - 1]?.slice(column) ?? "";
      if (original.startsWith(word)) count.same++;
      else {
        assert.ok(
          name === "default" || (name !== null && original.startsWith(name)),
          `${word} leads to ${original.slice(0, 30)}`,
        );
        count.renamed++;
      }
    }
  }
  return count;
}

test("each word of a real bundle leads to its place", async () => {
  const graph = await readGraph(resolve("demo/src/main.js"), new Disk(process.cwd()));
  const output = bundle(graph, { keepAll: true });
  const map = mapOf(output, "app.js", ({ id }) => id);
  const { same, renamed } = checkWords(textOf(output), new TraceMap(JSON.stringify(map)));
  assert.ok(same > 15_000 && renamed > 4_000, `${same} and ${renamed}`);
});

test("a new name remembers the old one", async () => {
  const output = bundle(
    await graphOf({
      "a.js": 'import { x as y } from "./b.js";\nconst x = 1;\nf({ y }, x);',
      "b.js": "export const x = 2;",
    }),
  );
  const map = mapOf(output, "app.js", ({ id }) => id);
  assert.deepEqual(
    [map.sources, map.names],
    [
      ["b.js", "a.js"],
      ["x", "y"],
    ],
  );
  const text = textOf(output);
  const column = text.split("\n").at(-2)?.indexOf("y: x") ?? -1;
  const line = text.split("\n").length - 1;
  const found = originalPositionFor(new TraceMap(JSON.stringify(map)), { line, column });
  assert.deepEqual(found, { source: "a.js", line: 3, column: 4, name: "y" });
});

test("Node shows the original place of an error", async (t) => {
  const folder = await realpath(await mkdtemp(join(tmpdir(), "smeltpack-")));
  t.after(() => rm(folder, { recursive: true }));
  await writeFile(join(folder, "main.js"), 'import { burn } from "./burn.js";\n\nburn();\n');
  await writeFile(join(folder, "burn.js"), 'export const burn = () => {\n  throw new Error("hot");\n};\n');
  const output = join(folder, "out/app.mjs");
  await build(join(folder, "main.js"), { output, sourcemap: true });
  const run = promisify(execFile)("node", ["--enable-source-maps", output]);
  await assert.rejects(run, ({ stderr }: { stderr: string }) => {
    assert.match(stderr, /burn\.js:2:9/);
    assert.match(stderr, /main\.js:3:1/);
    return true;
  });
  assert.match(await readFile(output, "utf8"), /\n\/\/# sourceMappingURL=app\.mjs\.map\n$/);
});
```
:::

:::solution test/watch.test.ts
```ts
import assert from "node:assert/strict";
import { mkdtemp, readFile, realpath, rename, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { build } from "../src/build.ts";
import type { Cache } from "../src/core/graph.ts";
import { watchFiles } from "../src/watch.ts";

test("builds again after a change, also after a mistake", async (t) => {
  const folder = await realpath(await mkdtemp(join(tmpdir(), "smeltpack-")));
  const [entry, output] = [join(folder, "main.js"), join(folder, "out/app.js")];
  await writeFile(entry, 'import { a } from "./a.js";\nconsole.log(a);\n');
  await writeFile(join(folder, "a.js"), "export const a = 1;\n");

  const events: string[] = [];
  let wake = (): void => undefined;
  const next = async (count: number): Promise<string> => {
    while (events.length < count) await new Promise<void>((done) => (wake = done));
    return events[count - 1] ?? "";
  };
  const add = (event: string): void => {
    events.push(event);
    wake();
  };
  const cache: Cache = new Map();
  const stop = watchFiles({
    folders: [folder],
    run: () => build(entry, { output, cache }),
    onResult: () => void readFile(output, "utf8").then(add),
    onError: (error) => {
      add(String(error));
    },
  });
  t.after(async () => {
    stop();
    await rm(folder, { recursive: true });
  });

  assert.match(await next(1), /const a = 1;/);
  const main = cache.get(entry);
  await writeFile(join(folder, "a.js"), "export const a = ;\n");
  assert.match(await next(2), /a\.js:1:18: expected a value/);
  // The way in which many editors write: a new file takes the place of the old one.
  await writeFile(join(folder, "a.js.new"), "export const a = 3;\n");
  await rename(join(folder, "a.js.new"), join(folder, "a.js"));
  assert.match(await next(3), /const a = 3;/);
  assert.equal(cache.get(entry), main); // it wasn't parsed again
});
```
:::

## Self-check

> [!CHECK]
> - Why does a map store differences and not places?
> - What does somebody get who downloads your source map?
> - Why does `Disk` keep promises and not results?
> - What does it prove when a bundler can pack itself, and what doesn't it prove?

## Checkpoint

That was level 3. You've read a specification, built what others import, and compared it with Node, acorn, Rollup and esbuild until there was no difference left.

In level 4, there'll be nobody to compare with. **hearthpad** is an editor in which many people write at once, also without a connection, over a server that nobody trusts. There, you'll have to say yourself what's right, and let a machine look for the case that breaks it. It comes in one of the next releases. Until then: [the overview](/tracks/javascript-full-scale).

---
title: "F3.4: One file"
group: "Level 3: Engine (smeltpack)"
summary: Put hundreds of modules into one scope without a clash - new names that never hit the wrong variable, bindings that stay alive, and random programs that have to behave as in Node.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

```text
$ node src/main.ts demo/src/main.js -o demo/dist/app.js
644 modules, 288628 characters in demo/dist/app.js

$ node demo/dist/app.js
[1] 4 readings, on average 54.9 °C
[2] too hot: 84 °C
[3] too hot: 91 °C
[5] [4] done
```

One file, no `node_modules`, and the same output. With `--external lodash-es`, it's short enough to read:

```js
import { readFile } from "node:fs/promises";
import { round } from "lodash-es";

// demo/src/limits.js
const limits = { hot: 80, lines: 100 };

// demo/src/log.js
let count = 0;
const format = (text) => `[${++count}] ${text}`;
function log(text) {
  if (count < limits.lines) console.log(format(text));
}
function reset() {
  count = 0;
}

// demo/src/heat.js
const format$1 = (degrees) => `${degrees} °C`;
const average = (list) => list.reduce((sum, n) => sum + n, 0) / list.length;
...
```

There were two `format`, and one of them is `format$1` now, everywhere.

## What you'll learn

- **Scope hoisting**: why the modules needn't be functions
- How to rename a variable without hitting another one
- How to change a text without printing it from scratch
- **Live bindings**, and why they come for free here
- To find mistakes with thousands of random programs

## Break it: glue it together

The modules are in the right order. So take the imports and the word `export` away, and put them one after the other:

```js
// Puts modules together with find and replace: node lab/glue.js FILE... > out.js
import { readFileSync } from "node:fs";

for (const file of process.argv.slice(2)) {
  const text = readFileSync(file, "utf8");
  console.log(
    text
      .replace(/^import .*$/gm, "")
      .replace(/^export \{.*$/gm, "")
      .replace(/^export /gm, ""),
  );
}
```

```text
$ node lab/glue.js demo/src/limits.js demo/src/log.js demo/src/heat.js > glued.mjs
$ node glued.mjs
const format = (degrees) => `${degrees} °C`;
      ^

SyntaxError: Identifier 'format' has already been declared
```

And we were lucky here, because Node noticed it. If one of them had been a `function` and the other one a parameter somewhere, the wrong one would've been called without a word.

There are two ways out. You can put each module into a function of its own. The first bundlers did that, and it's simple. But then each access goes through an object, and it's hard to see what's unused. Or you put everything into **one** scope and rename what clashes. That's what we do, and Rollup and esbuild do it too.

## Step 1: a new name

When is a name free? It has to pass three tests, and only the first is obvious:

1. No other variable at the top of any module has it.
2. It's **not a global that somebody uses**. If one module has its own `name`, and another one means the `name` of the browser, then ours has to change, although there's only one declaration.
3. It isn't **hidden** at a place where we need it.

The third one is the nasty one:

```js
// a.js
export const a = 2;
// main.js
import { a as x } from "./a.js";
const f = (a) => a + x;
```

If we replace `x` with `a`, we get `(a) => a + a`. That's valid, it runs, and it's wrong. For each use, we have to look at all scopes between the use and the top:

```ts
/** Would another variable, further inside, be in the way of this name? */
function isHidden(name: string, from: Scope): boolean {
  for (let scope = from; scope.parent; scope = scope.parent) if (scope.names.has(name)) return true;
  return false;
}
```

```ts
/** Chooses all names. The modules come in their order, so the first one keeps its names. */
chooseNames(targets: Iterable<Target>): void {
  const { order } = this.graph;
  const taken = new Set(["Object", "Symbol", "arguments", "eval", "undefined", ...RESERVED]);
  for (const { names } of order) for (const name of names.globals.keys()) taken.add(name);
  const places = new Map<Variable, Scope[]>();
  for (const { reference, target } of this.uses) {
    getOr(places, this.variable(target), (): Scope[] => []).push(reference.scope);
  }
  const next = new Map<string, number>();
  const choose = (target: Target): void => {
    const variable = this.variable(target);
    if (this.#names.has(variable)) return;
    const wanted = this.#wanted(target);
    const scopes = places.get(variable) ?? [];
    let name = wanted;
    for (let i = next.get(wanted) ?? 1; taken.has(name) || scopes.some((s) => isHidden(name, s)); i++) {
      name = `${wanted}$${i}`;
      next.set(wanted, i + 1);
    }
    taken.add(name);
    this.#names.set(variable, name);
  };
  for (const target of targets) choose(target);
}
```

`next` remembers for each name which number was the last one. In lodash there are hundreds of modules with a `result` or an `index`, and counting from 1 each time would take longer and longer.

## Step 2: change the text, don't print it

We have a tree. You could go through it and print it as code again. But then you'd need a printer for each of the 70 kinds of nodes, and all comments and the whole formatting would be lost.

We only change a few words. So we keep the original text and a list of changes: "from 14 to 20, there's `format$1` now". Rollup works in the same way.

```ts
/** Changes to a text that stays as it is. All places are places in the original. */

/** A piece of the result. */
export interface Piece {
  readonly text: string;
  /** Where it was in the original. */
  readonly at: number;
  /** If it's a new name for something: the old one. */
  readonly was?: string;
}

interface Edit {
  readonly start: number;
  readonly end: number;
  readonly text: string;
  readonly was: string | undefined;
}

export class Edits {
  readonly #original: string;
  readonly #edits: Edit[] = [];
  #sorted = true;

  constructor(original: string) {
    this.#original = original;
  }

  /** Puts another text in this place. If start and end are the same, nothing goes away. */
  replace(start: number, end: number, text: string, was?: string): void {
    this.#edits.push({ start, end, text, was });
    this.#sorted = false;
  }

  /** The part between two places, with all changes. */
  *pieces(from: number, to: number): Generator<Piece> {
    if (!this.#sorted) this.#edits.sort((a, b) => a.start - b.start || a.end - b.end);
    this.#sorted = true;
    let at = from;
    for (let i = this.#firstFrom(from); ; i++) {
      const edit = this.#edits[i];
      if (!edit || edit.end > to) break;
      if (edit.start < at) throw new Error(`two changes at ${edit.start}`);
      if (edit.start > at) yield { text: this.#original.slice(at, edit.start), at };
      if (edit.text !== "") {
        yield { text: edit.text, at: edit.start, ...(edit.was !== undefined && { was: edit.was }) };
      }
      at = edit.end;
    }
    if (at < to) yield { text: this.#original.slice(at, to), at };
  }

  /** The index of the first change at or after a place. */
  #firstFrom(place: number): number {
    let [low, high] = [0, this.#edits.length];
    while (low < high) {
      const middle = (low + high) >> 1;
      if ((this.#edits[middle]?.start ?? 0) < place) low = middle + 1;
      else high = middle;
    }
    return low;
  }
}
```

It returns **pieces**, and each piece knows where it was in the original. Nobody needs that yet. In F3.6, the source map will be made of it, and by then it would be too late to begin with it.

The `shorthand` from the last lesson has its turn here. `{ a }` with a new name isn't `{ a$1 }`, but `{ a: a$1 }`.

## Step 3: import * as heat

`import * as heat` gives an object with everything that `heat.js` exports. But the demo only ever says `heat.format` and `heat.isHot`, and we know what these are. So `heat.format(1)` simply becomes `format$1(1)`, and the object isn't needed.

Only when somebody does something else with it, such as `console.log(heat)`, do we have to make one:

```js
const heat = /* @__PURE__ */ Object.freeze({
  __proto__: null,
  [Symbol.toStringTag]: "Module",
  get average() { return average; },
  get format() { return format$1; },
...
```

Why `get`? If a module says `count++` later, everybody who has imported `count` sees the new value. That's a **live binding**. For normal imports, we get this for free, since there's only one variable now. For the object, a getter asks again each time.

## Step 4: a semicolon that nobody missed

```js
let a = note
import "./b.js"
(a)(1)
```

Three statements, and each one is right. Now the import goes away:

```js
let a = note
(a)(1)
```

That's **one** statement: `let a = note(a)(1)`. A new line only ends a statement if the next word can't go on, and here it can. So the bundler writes the semicolon that the author has left out. `needsSemicolon` in `bundle.ts` decides where.

## Step 5: programs that nobody would write

By now, there are a lot of rules, and they influence each other. A new name and a default and a circle and an object for a module. Which combinations should we test?

All of them. `test/random.ts` writes programs. It takes only eight names, so that they clash all the time, and three of them are mean on purpose: `a$1` looks like one of our new names, `m2_default` like the name we give to a default, and `Map` is a global.

```ts
/** Few names, so that they get in each other's way all the time. */
const NAMES = ["a", "b", "c", "d", "a$1", "m1", "m2_default", "Map"];
```

Each program tells what it does with `note(...)`. We run it in Node as separate modules, we run our bundle, and compare the notes and the exports. We don't need to know what's *right*. It only has to be **the same**.

```text
$ node lab/fuzz.ts 1 5000
{
  same: 5000,
  different: 0,
  'stopped by an error': 79,
  'with a new name': 3135
}
```

> [!PITFALL]
> At first, it also said "5000 the same", and I was happy. Then I counted how many programs had stopped with an error: more than half of them, often in the second line. My generator had left out semicolons in places where it shouldn't, so nothing after that was ever tested. **Look at what your random tests really do**, not only at whether they pass.

Then there are the real libraries. For each of them, I've bundled `export * from "..."`, and compared all exports with the original:

| Library | Modules | Characters | Exports |
|---|---|---|---|
| lodash-es | 641 | 288,000 | 321, all there |
| date-fns | 305 | 204,000 | 250, all there |
| three | 3 | 2,019,000 | 443, all there |
| zod | 96 | 813,000 | 259, all there |
| d3 | 32 | 575,000 | 578, all there |

## Step 6: what's different

One file isn't many files. These things **aren't** the same in our bundle, and Rollup and esbuild have most of them as well:

- **`import.meta.url`** is the address of the bundle. The demo looks for `../readings.txt` from there. It works because `demo/dist` is just as deep as `demo/src`.
- **Names of functions.** `format$1.name` is `"format$1"`. If a program shows such names or makes decisions with them, you'll notice. See practice 1.
- **External modules run first.** In Node, they'd have their turn in between.
- **`import * as x`, used as an object**, is nearly the same as the original, but not in each detail. `Object.keys(x)` is an error in Node if a value isn't there yet, and it isn't with us.
- **`await import("./a.js")`** needs a second file, and we only write one. We say no, instead of loading it too early.

Such a list belongs in the documentation. Your users will find these things anyway. The question is only whether they find them in your text or at night in production.

## Practice

**1.** Give functions and classes that have a new name their old one back, so that `f$1.name` is `"f"` again.

:::hint
`name` can't simply be assigned. But it can be changed with `Object.defineProperty`.
:::

:::solution
```ts
/** Lines that give functions and classes with a new name their old one back. */
export function* oldNames(linker: Linker, module: Module): Generator<string> {
  for (const variable of module.names.top.names.values()) {
    if (variable.kind !== "function" && variable.kind !== "class") continue;
    const name = linker.name({ kind: "variable", module, variable });
    if (name === variable.name) continue;
    const value = JSON.stringify(variable.name);
    yield `Object.defineProperty(${name}, "name", { value: ${value}, configurable: true });\n`;
  }
}
```

Put these lines behind the code of the module. `configurable: true` is as in the original. esbuild has it as `--keep-names`. It's not on by default, because each line costs space.
:::

**2.** `const { a } = b` and `a` needs the name `a$1`. What does the line look like afterwards? And in `const { a: a } = b`?

:::answer
`const { a: a$1 } = b` in both cases. In the first one, name and property are the same word, so we have to write out both. In the second one, only the `a` on the right is the variable, and just that is replaced. If you changed both, you'd read another property and get `undefined`.
:::

**3.** Why do the random programs write down what they do, instead of comparing the exports alone?

:::answer
The order in which things happen is a part of what a program does. Two modules in the wrong order often lead to the same exports, but one has already printed something that the other one should've printed first.
:::

## The files

`lab/by-regex.ts` and `lab/resolve.ts` have done their work.

:::solution src/core/bundle.ts
```ts
/** Puts all modules into one file, one after the other. */
import type { ModuleItem, Statement } from "./ast.ts";
import { Edits, type Piece } from "./edits.ts";
import type { Graph, Target } from "./graph.ts";
import { lex } from "./lexer.ts";
import { allStars, Linker } from "./link.ts";
import type { Module } from "./module.ts";
import { Variable } from "./scope.ts";

type Item = Statement | ModuleItem;

/** Pieces of modules, and texts of our own in between. */
export type Output = (string | (Piece & { readonly module: Module }))[];

export function bundle(graph: Graph): Output {
  checkWishes(graph);
  const linker = new Linker(graph);
  const exported = graph.exportsOf(graph.entry);
  linker.chooseNames(allTargets(graph, linker, exported));

  const output: Output = [];
  const [hashbang] = /^#!.*\n/.exec(graph.entry.text) ?? [];
  if (hashbang) output.push(hashbang);
  output.push(...importLines(graph, linker));
  for (const module of linker.namespaces.keys()) output.push(namespaceObject(graph, linker, module));

  const edits = new Map(graph.order.map((module) => [module, new Edits(module.text)]));
  rename(linker, edits);
  for (const module of graph.order) {
    const changes = edits.get(module) ?? new Edits(module.text);
    const code = moduleCode(module, changes, linker);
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
function* allTargets(graph: Graph, linker: Linker, exported: Map<string, Target>): Generator<Target> {
  for (const module of graph.order) {
    for (const variable of module.names.top.names.values()) {
      if (variable.kind !== "import") yield { kind: "variable", module, variable };
    }
    const own = module.exports.get("default");
    if (own instanceof Variable) yield { kind: "variable", module, variable: own };
  }
  for (const { target } of linker.uses) yield target;
  yield* exported.values();
  // An object for a module needs names for all that's in it, and that can be another module as an object.
  for (const module of linker.namespaces.keys()) yield* graph.exportsOf(module).values();
}

/** Writes the chosen names into all modules. */
function rename(linker: Linker, edits: ReadonlyMap<Module, Edits>): void {
  for (const { module, reference, target } of linker.uses) {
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

function moduleCode(module: Module, changes: Edits, linker: Linker): Output {
  const output: Output = [];
  let end = 0;
  for (const item of module.program.body) {
    const licence = licencesIn(module.text.slice(end, item.start));
    end = item.end;
    if (licence) output.push(licence);
    if (!hasCode(item)) continue;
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
    changes.replace(item.start, end, `const ${name} =`);
    return;
  }
  changes.replace(item.start, declaration.start, "");
  if (declaration.id) return;
  // The name goes in front of the ( of a function, and right behind the word "class".
  let token = lex(module.text, declaration.start);
  while (token.value !== "(" && token.value !== "class") token = lex(module.text, token.end);
  const at = token.value === "(" ? token.start : token.end;
  changes.replace(at, at, ` ${name}`);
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

:::solution src/core/edits.ts
```ts
/** Changes to a text that stays as it is. All places are places in the original. */

/** A piece of the result. */
export interface Piece {
  readonly text: string;
  /** Where it was in the original. */
  readonly at: number;
  /** If it's a new name for something: the old one. */
  readonly was?: string;
}

interface Edit {
  readonly start: number;
  readonly end: number;
  readonly text: string;
  readonly was: string | undefined;
}

export class Edits {
  readonly #original: string;
  readonly #edits: Edit[] = [];
  #sorted = true;

  constructor(original: string) {
    this.#original = original;
  }

  /** Puts another text in this place. If start and end are the same, nothing goes away. */
  replace(start: number, end: number, text: string, was?: string): void {
    this.#edits.push({ start, end, text, was });
    this.#sorted = false;
  }

  /** The part between two places, with all changes. */
  *pieces(from: number, to: number): Generator<Piece> {
    if (!this.#sorted) this.#edits.sort((a, b) => a.start - b.start || a.end - b.end);
    this.#sorted = true;
    let at = from;
    for (let i = this.#firstFrom(from); ; i++) {
      const edit = this.#edits[i];
      if (!edit || edit.end > to) break;
      if (edit.start < at) throw new Error(`two changes at ${edit.start}`);
      if (edit.start > at) yield { text: this.#original.slice(at, edit.start), at };
      if (edit.text !== "") {
        yield { text: edit.text, at: edit.start, ...(edit.was !== undefined && { was: edit.was }) };
      }
      at = edit.end;
    }
    if (at < to) yield { text: this.#original.slice(at, to), at };
  }

  /** The index of the first change at or after a place. */
  #firstFrom(place: number): number {
    let [low, high] = [0, this.#edits.length];
    while (low < high) {
      const middle = (low + high) >> 1;
      if ((this.#edits[middle]?.start ?? 0) < place) low = middle + 1;
      else high = middle;
    }
    return low;
  }
}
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

  constructor(host: Host, entry: Module, targets: Map<Module, Map<string, Module | string>>) {
    this.host = host;
    this.entry = entry;
    this.#targets = targets;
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

/** Reads the first module, and everything that it needs. */
export async function readGraph(entryId: string, host: Host): Promise<Graph> {
  const modules = new Map<string, Promise<Module>>();
  const targets = new Map<Module, Map<string, Module | string>>();
  const waiting: Promise<Module>[] = [];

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
    try {
      return onlyModule(readModule(id, text));
    } catch (error) {
      if (!(error instanceof CodeError)) throw error;
      throw new BuildError(describe(error, host.show(id), text), { cause: error });
    }
  };

  const entry = await load(entryId);
  // The list grows while we go through it, since every module can bring new ones.
  for (const promise of waiting) {
    const module = await promise;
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
  return new Graph(host, entry, targets);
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

:::solution src/core/link.ts
```ts
/** Gives every variable of the program a name that nobody else has. */
import type { Graph, Target } from "./graph.ts";
import { Variable, type Reference, type Scope } from "./scope.ts";
import type { Module } from "./module.ts";
import { RESERVED } from "./parser.ts";

/** A use of a variable, maybe under another name, in the same module or in another one. */
export interface Use {
  readonly module: Module;
  readonly reference: Reference;
  readonly target: Target;
}

export class Linker {
  readonly graph: Graph;
  /** Every use of something that's declared at the top of a module. */
  readonly uses: readonly Use[];
  readonly #names = new Map<Variable, string>();
  /** Things that no module declares itself: imports from outside, and modules as objects. */
  readonly externals = new Map<string, Map<string, Variable>>();
  readonly namespaces = new Map<Module, Variable>();

  constructor(graph: Graph) {
    this.graph = graph;
    this.uses = graph.order.flatMap((module) => usesIn(graph, module));
  }

  /** The variable behind a target. The ones that no module declares are created here. */
  variable(target: Target): Variable {
    if (target.kind === "variable") return target.variable;
    if (target.kind === "namespace")
      return getOr(this.namespaces, target.module, () => this.#space(target.module));
    const names = getOr(this.externals, target.id, () => new Map<string, Variable>());
    return getOr(names, target.name, () => new Variable(target.name, "import"));
  }

  #space(module: Module): Variable {
    for (const star of allStars(this.graph, module)) {
      const problem = `the names in "${star.from}" aren't known, so this module can't be used as an object`;
      this.graph.fail(star.module, problem, star.at);
    }
    return new Variable("*", "import");
  }

  /** Chooses all names. The modules come in their order, so the first one keeps its names. */
  chooseNames(targets: Iterable<Target>): void {
    const { order } = this.graph;
    const taken = new Set(["Object", "Symbol", "arguments", "eval", "undefined", ...RESERVED]);
    for (const { names } of order) for (const name of names.globals.keys()) taken.add(name);
    const places = new Map<Variable, Scope[]>();
    for (const { reference, target } of this.uses) {
      getOr(places, this.variable(target), (): Scope[] => []).push(reference.scope);
    }
    const next = new Map<string, number>();
    const choose = (target: Target): void => {
      const variable = this.variable(target);
      if (this.#names.has(variable)) return;
      const wanted = this.#wanted(target);
      const scopes = places.get(variable) ?? [];
      let name = wanted;
      for (let i = next.get(wanted) ?? 1; taken.has(name) || scopes.some((s) => isHidden(name, s)); i++) {
        name = `${wanted}$${i}`;
        next.set(wanted, i + 1);
      }
      taken.add(name);
      this.#names.set(variable, name);
    };
    for (const target of targets) choose(target);
  }

  #wanted(target: Target): string {
    if (target.kind === "variable" && target.variable.kind !== "default") return target.variable.name;
    if (target.kind === "external" && !["default", "*"].includes(target.name) && isName(target.name)) {
      return target.name;
    }
    const id = target.kind === "external" ? target.id : target.module.id;
    const file = (id.split("/").pop() ?? "").replace(/\.\w+$/, "").replace(/[^\w$]+/g, "_");
    return `${/^\d/.test(file) ? "_" : ""}${file || "module"}${target.kind === "variable" ? "_default" : ""}`;
  }

  name(target: Target): string {
    return this.#names.get(this.variable(target)) ?? this.#wanted(target);
  }
}

/** Would another variable, further inside, be in the way of this name? */
function isHidden(name: string, from: Scope): boolean {
  for (let scope = from; scope.parent; scope = scope.parent) if (scope.names.has(name)) return true;
  return false;
}

function usesIn(graph: Graph, module: Module): Use[] {
  const uses: Use[] = [];
  for (const variable of module.names.top.names.values()) {
    const wish = module.imports.get(variable);
    const target: Target = wish ? graph.follow(module, wish) : { kind: "variable", module, variable };
    const inside = target.kind === "namespace" ? graph.exportsOf(target.module) : null;
    for (const reference of variable.references) {
      // With import * as a, we know what a.b is, so we don't need the object a.
      const { member } = reference;
      const known = member && !member.computed && member.property.type === "Identifier";
      const direct = known ? inside?.get((member.property as { name: string }).name) : undefined;
      if (direct) uses.push({ module, reference, target: direct });
      else uses.push({ module, reference: { ...reference, member: null }, target });
    }
  }
  return uses;
}

/** All export * from outside that a module passes on. */
export function allStars(graph: Graph, module: Module): { module: Module; from: string; at: number }[] {
  const seen = new Set([module]);
  const found: { module: Module; from: string; at: number }[] = [];
  for (const each of seen) {
    for (const { from, at } of each.stars) {
      const target = graph.target(each, from);
      if (typeof target === "string") found.push({ module: each, from: target, at });
      else seen.add(target);
    }
  }
  return found;
}

const isName = (text: string): boolean => /^[\p{ID_Start}$_][\p{ID_Continue}$]*$/u.test(text);

export function getOr<K, V>(map: Map<K, V>, key: K, make: () => V): V {
  let value = map.get(key);
  if (value === undefined) {
    value = make();
    map.set(key, value);
  }
  return value;
}
```
:::

:::solution src/core/scope.ts
```ts
/** Which name means which variable? Answers it for a whole module. */
import type {
  ClassDeclaration,
  ClassExpression,
  Identifier,
  MemberExpression,
  Node,
  NodeOf,
  Pattern,
  Program,
  Statement,
} from "./ast.ts";
import { CodeError } from "./problem.ts";
import { children } from "./walk.ts";

export type Kind = "import" | "var" | "let" | "const" | "function" | "class" | "param" | "default";

/** One use of a name. */
export interface Reference {
  readonly node: Identifier;
  readonly scope: Scope;
  /** { a } means { a: a }, so with a new name it has to be written out. */
  readonly shorthand: boolean;
  readonly writes: boolean;
  /** For a in a.b, that's a.b as a whole. */
  readonly member: MemberExpression | null;
  /** Which statement of the module is it in? */
  readonly item: number;
}

export class Variable {
  readonly name: string;
  readonly kind: Kind;
  /** Where it's declared. With var, there can be several places. */
  readonly declared: { readonly node: Identifier; readonly shorthand: boolean; readonly item: number }[] = [];
  readonly references: Reference[] = [];
  constructor(name: string, kind: Kind) {
    this.name = name;
    this.kind = kind;
  }
}

/** The names between two braces, or in a function, or at the top of a module. */
export class Scope {
  readonly parent: Scope | null;
  readonly names = new Map<string, Variable>();
  /** Does a var stay in here? */
  readonly holdsVar: boolean;
  constructor(parent: Scope | null, holdsVar = false) {
    this.parent = parent;
    this.holdsVar = holdsVar;
  }

  find(name: string): Variable | null {
    return this.names.get(name) ?? this.parent?.find(name) ?? null;
  }
}

export interface Names {
  readonly top: Scope;
  /** What isn't declared anywhere, such as console. */
  readonly globals: ReadonlyMap<string, readonly Reference[]>;
  /** import("./a.js"), as a call in the middle of the code. */
  readonly dynamicImports: readonly NodeOf<"ImportExpression">[];
}

export function analyze(program: Program): Names {
  const analysis = new Analysis();
  const top = new Scope(null, true);
  for (const [i, item] of program.body.entries()) {
    analysis.item = i;
    analysis.visit(item, top);
  }
  return { top, globals: analysis.connect(), dynamicImports: analysis.dynamicImports };
}

class Analysis {
  item = 0;
  readonly dynamicImports: NodeOf<"ImportExpression">[] = [];
  readonly #references: Reference[] = [];

  /** All declarations are known now, so each use can find its variable. A function may use what comes later. */
  connect(): Map<string, Reference[]> {
    const globals = new Map<string, Reference[]>();
    for (const reference of this.#references) {
      const { name, start } = reference.node;
      const variable = reference.scope.find(name);
      if (variable === null) globals.set(name, [...(globals.get(name) ?? []), reference]);
      else {
        if (reference.writes && variable.kind === "import") {
          throw new CodeError(`"${name}" is imported, and only its own module can change it`, start);
        }
        variable.references.push(reference);
      }
    }
    return globals;
  }

  visitAll(nodes: Iterable<Node>, scope: Scope): void {
    for (const node of nodes) this.visit(node, scope);
  }

  visit(node: Node, scope: Scope): void {
    switch (node.type) {
      case "Identifier":
        this.#use(node, scope);
        break;
      case "ImportDeclaration":
        for (const { local } of node.specifiers) this.#declare(local, "import", scope);
        break;
      case "ExportNamedDeclaration":
        if (node.declaration) this.visit(node.declaration, scope);
        // export { a } from "b" has nothing to do with a variable of ours
        if (!node.source) for (const { local } of node.specifiers) this.visit(local, scope);
        break;
      case "ExportAllDeclaration":
      case "MetaProperty":
      case "BreakStatement":
      case "ContinueStatement":
        break;
      case "LabeledStatement":
        this.visit(node.body, scope);
        break;
      case "MemberExpression":
        if (node.object.type === "Identifier") this.#use(node.object, scope, { member: node });
        else this.visit(node.object, scope);
        if (node.computed) this.visit(node.property, scope);
        break;
      case "UnaryExpression":
        // In delete a.b, the a.b has to stay what it is.
        if (node.operator === "delete" && node.argument.type === "MemberExpression") {
          this.visit(node.argument.object, scope);
          if (node.argument.computed) this.visit(node.argument.property, scope);
        } else this.visit(node.argument, scope);
        break;
      case "ImportExpression":
        this.dynamicImports.push(node);
        this.visitAll(children(node), scope);
        break;
      case "MethodDefinition":
      case "PropertyDefinition":
        if (node.computed) this.visit(node.key, scope);
        if (node.value) this.visit(node.value, scope);
        break;
      case "Property":
        if (node.computed) this.visit(node.key, scope);
        if (node.shorthand && node.value.type === "Identifier")
          this.#use(node.value, scope, { shorthand: true });
        else this.visit(node.value, scope);
        break;
      case "AssignmentExpression":
        this.#pattern(node.left as Pattern, scope, "write");
        this.visit(node.right, scope);
        break;
      case "UpdateExpression":
        this.#pattern(node.argument as Pattern, scope, "write");
        break;
      case "VariableDeclaration":
        for (const { id, init } of node.declarations) {
          this.#pattern(id, scope, node.kind);
          if (init) this.visit(init, scope);
        }
        break;
      case "FunctionDeclaration":
        if (node.id) this.#declare(node.id, "function", scope);
        this.#function(node.params, node.body, scope);
        break;
      case "FunctionExpression":
      case "ArrowFunctionExpression": {
        const outer = node.id ? new Scope(scope) : scope;
        if (node.id) this.#declare(node.id, "function", outer);
        this.#function(node.params, node.body, outer);
        break;
      }
      case "ClassDeclaration":
        if (node.id) this.#declare(node.id, "class", scope);
        this.#class(node, scope);
        break;
      case "ClassExpression": {
        const outer = node.id ? new Scope(scope) : scope;
        if (node.id) this.#declare(node.id, "class", outer);
        this.#class(node, outer);
        break;
      }
      case "StaticBlock":
        this.visitAll(node.body, new Scope(scope, true));
        break;
      case "ForInStatement":
      case "ForOfStatement": {
        const inner = new Scope(scope);
        if (node.left.type === "VariableDeclaration") this.visit(node.left, inner);
        else this.#pattern(node.left, inner, "write");
        this.visit(node.right, inner);
        this.visit(node.body, inner);
        break;
      }
      case "CatchClause": {
        const inner = new Scope(scope);
        if (node.param) this.#pattern(node.param, inner, "param");
        this.visitAll(node.body.body, new Scope(inner));
        break;
      }
      case "SwitchStatement": {
        this.visit(node.discriminant, scope);
        this.visitAll(node.cases, new Scope(scope));
        break;
      }
      case "BlockStatement":
      case "ForStatement":
        this.visitAll(children(node), new Scope(scope));
        break;
      default:
        this.visitAll(children(node), scope);
    }
  }

  /** Parameters and body have their own scopes: in f(a = () => b) { var b }, these are two different b. */
  #function(params: readonly Pattern[], body: Node, scope: Scope): void {
    const outer = new Scope(scope, true);
    for (const param of params) this.#pattern(param, outer, "param");
    if (body.type !== "BlockStatement") {
      this.visit(body, outer);
      return;
    }
    const inner = new Scope(outer, true);
    this.visitAll(body.body, inner);
    for (const [name, { kind, declared }] of inner.names) {
      if (outer.names.has(name) && ["let", "const", "class"].includes(kind)) twice(name, declared[0]?.node);
    }
  }

  #class(node: ClassDeclaration | ClassExpression, scope: Scope): void {
    if (node.superClass) this.visit(node.superClass, scope);
    this.visit(node.body, scope);
  }

  /** Goes to every name in a pattern. With "write", they get a value, and otherwise they're created. */
  #pattern(node: Pattern, scope: Scope, how: Kind | "write", shorthand = false): void {
    switch (node.type) {
      case "Identifier":
        if (how === "write") this.#use(node, scope, { shorthand, writes: true });
        else this.#declare(node, how, scope, shorthand);
        break;
      case "MemberExpression":
        this.visit(node.object, scope);
        if (node.computed) this.visit(node.property, scope);
        break;
      case "ObjectPattern":
        for (const property of node.properties) {
          if (property.type === "RestElement") this.#pattern(property, scope, how);
          else {
            if (property.computed) this.visit(property.key, scope);
            this.#pattern(property.value as Pattern, scope, how, property.shorthand);
          }
        }
        break;
      case "ArrayPattern":
        for (const element of node.elements) if (element) this.#pattern(element, scope, how);
        break;
      case "RestElement":
        this.#pattern(node.argument, scope, how);
        break;
      case "AssignmentPattern":
        this.#pattern(node.left, scope, how, shorthand);
        this.visit(node.right, scope);
    }
  }

  #use(node: Identifier, scope: Scope, more: Partial<Reference> = {}): void {
    const { item } = this;
    this.#references.push({ node, scope, shorthand: false, writes: false, member: null, item, ...more });
  }

  #declare(node: Identifier, kind: Kind, from: Scope, shorthand = false): void {
    let scope = from;
    while (kind === "var" && !scope.holdsVar && scope.parent) {
      const other = scope.names.get(node.name);
      if (other && other.kind !== "var" && other.kind !== "param") twice(node.name, node);
      scope = scope.parent;
    }
    let variable = scope.names.get(node.name);
    if (variable) {
      // In a function, the last one of several var and function wins. In a module, only var may repeat.
      const both = [variable.kind, kind];
      const loose = scope.parent && scope.holdsVar ? ["var", "function"] : ["var"];
      if (!both.every((k) => loose.includes(k)) && !both.every((k) => k === "param")) twice(node.name, node);
    } else {
      variable = new Variable(node.name, kind);
      scope.names.set(node.name, variable);
    }
    variable.declared.push({ node, shorthand, item: this.item });
  }
}

function twice(name: string, node: Identifier | undefined): never {
  throw new CodeError(`"${name}" is declared twice`, node?.start ?? 0);
}

/** The names that a declaration creates. */
export function declaredNames(node: Statement): string[] {
  if (node.type === "VariableDeclaration") return node.declarations.flatMap(({ id }) => namesIn(id));
  const named = node.type === "FunctionDeclaration" || node.type === "ClassDeclaration";
  return named && node.id ? [node.id.name] : [];
}

function namesIn(node: Pattern): string[] {
  switch (node.type) {
    case "Identifier":
      return [node.name];
    case "ObjectPattern":
      return node.properties.flatMap((p) => namesIn(p.type === "RestElement" ? p : (p.value as Pattern)));
    case "ArrayPattern":
      return node.elements.flatMap((element) => (element ? namesIn(element) : []));
    case "RestElement":
      return namesIn(node.argument);
    case "AssignmentPattern":
      return namesIn(node.left);
    case "MemberExpression":
      return [];
  }
}
```
:::

:::solution src/main.ts
```ts
/** The command line. */
import { mkdir, realpath, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { parseArgs } from "node:util";
import { bundle, textOf } from "./core/bundle.ts";
import { BuildError, readGraph, type Graph } from "./core/graph.ts";
import { Disk } from "./resolve.ts";

const HELP = `smeltpack FILE            all modules of a program in one file
smeltpack graph FILE      what a program is made of, in the order in which it runs

  -o, --output FILE       where to write it (otherwise on the screen)
  --external NAME         leave a package out (can be repeated)`;

try {
  process.exitCode = await main();
} catch (error) {
  if (!(error instanceof BuildError)) throw error;
  console.error(error.message);
  process.exitCode = 1;
}

async function main(): Promise<number> {
  const options = {
    output: { type: "string", short: "o" },
    external: { type: "string", multiple: true },
  } as const;
  const { values, positionals } = parseArgs({ options, allowPositionals: true });
  const isGraph = positionals[0] === "graph";
  const file = positionals[isGraph ? 1 : 0];
  if (file === undefined) {
    console.log(HELP);
    return 2;
  }
  const disk = new Disk(process.cwd(), values.external);
  const graph = await readGraph(await realpath(file), disk);
  if (isGraph) {
    show(graph);
    return 0;
  }
  const text = textOf(bundle(graph));
  if (values.output === undefined) process.stdout.write(text);
  else {
    await mkdir(dirname(values.output), { recursive: true });
    await writeFile(values.output, text);
    console.log(`${graph.order.length} modules, ${text.length} characters in ${values.output}`);
  }
  return 0;
}

function show(graph: Graph): void {
  const { host, order, cycles } = graph;
  for (const [i, module] of order.entries()) {
    const size = `${module.text.length}`.padStart(8);
    console.log(`${`${i + 1}`.padStart(4)} ${size}  ${host.show(module.id)}`);
    if (order.length > 20) continue; // only a small program needs all the details
    for (const wish of module.imports.values()) {
      const target = graph.follow(module, wish);
      const where = target.kind === "external" ? target.id : host.show(target.module.id);
      console.log(`${" ".repeat(15)}${wish.name} is in ${where}`);
    }
  }
  const total = order.reduce((sum, { text }) => sum + text.length, 0);
  console.log(`${order.length} modules, ${total} characters`);
  for (const [a, b] of cycles) console.log(`a circle: ${host.show(a.id)} needs ${host.show(b.id)}`);
}
```
:::

:::solution lab/fuzz.ts
```ts
/** More random programs than a test has time for: node lab/fuzz.ts FROM TO */
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { bundle, textOf } from "../src/core/bundle.ts";
import { graphOf, type Files } from "../test/memory.ts";
import { installHelpers, randomProgram } from "../test/random.ts";

const [from = 1, to = 3000] = process.argv.slice(2).map(Number);
const folder = await mkdtemp(join(tmpdir(), "smeltpack-"));
await writeFile(join(folder, "package.json"), '{ "type": "module" }');
const notes = installHelpers();

async function run(name: string, files: Files): Promise<string> {
  await mkdir(join(folder, name));
  for (const [file, text] of Object.entries(files)) await writeFile(join(folder, name, file), text);
  notes.length = 0;
  try {
    const url = pathToFileURL(join(folder, name, Object.keys(files)[0] ?? ""));
    notes.push(Object.keys((await import(url.href)) as object).join());
  } catch (error) {
    notes.push((error as Error).name);
  }
  return notes.join("\n");
}

const count = { same: 0, different: 0, "stopped by an error": 0, "with a new name": 0 };
for (let seed = from; seed <= to; seed++) {
  const files = randomProgram(seed);
  const text = textOf(bundle(await graphOf(files)));
  const [before, after] = [await run(`${seed}`, files), await run(`${seed}b`, { "bundle.js": text })];
  if (/Error$/.test(before)) count["stopped by an error"]++;
  if (/\$\d/.test(text.replaceAll("a$1", ""))) count["with a new name"]++;
  if (before === after) count.same++;
  else if (count.different++ < 3) console.log(`seed ${seed}\n${before}\n--- but the bundle:\n${after}`);
}
console.log(count);
await rm(folder, { recursive: true });
```
:::

:::solution lab/glue.js
```js
// Puts modules together with find and replace: node lab/glue.js FILE... > out.js
import { readFileSync } from "node:fs";

for (const file of process.argv.slice(2)) {
  const text = readFileSync(file, "utf8");
  console.log(
    text
      .replace(/^import .*$/gm, "")
      .replace(/^export \{.*$/gm, "")
      .replace(/^export /gm, ""),
  );
}
```
:::

:::solution test/bundle.test.ts
```ts
import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { pathToFileURL } from "node:url";
import { bundle, textOf } from "../src/core/bundle.ts";
import { graphOf, type Files } from "./memory.ts";
import { installHelpers, randomProgram } from "./random.ts";

let folder = "";
let runs = 0;
const notes = installHelpers();
before(async () => {
  folder = await mkdtemp(join(tmpdir(), "smeltpack-"));
  await writeFile(join(folder, "package.json"), '{ "type": "module" }');
});
after(() => rm(folder, { recursive: true }));

const pack = async (files: Files): Promise<string> => textOf(bundle(await graphOf(files)));

/** Runs the first file, and returns what it exports and everything that it noted. */
async function run(files: Files): Promise<{ exports: Record<string, unknown>; notes: string[] }> {
  const here = join(folder, String(++runs));
  await mkdir(here);
  for (const [name, text] of Object.entries(files)) await writeFile(join(here, name), text);
  notes.length = 0;
  let exports: Record<string, unknown> = {};
  try {
    exports = (await import(pathToFileURL(join(here, Object.keys(files)[0] ?? "")).href)) as typeof exports;
  } catch (error) {
    if (error instanceof SyntaxError) throw new Error(`${error.message}\n${Object.values(files).join("\n")}`);
    notes.push((error as Error).name);
  }
  return { exports, notes: [...notes] };
}

/** The bundle has to do the same as the modules in Node. */
async function same(files: Files): Promise<Record<string, unknown>> {
  const before = await run(files);
  const after = await run({ "bundle.js": await pack(files) });
  assert.deepEqual(after.notes, before.notes);
  assert.deepEqual(Object.keys(after.exports), Object.keys(before.exports));
  return after.exports;
}

test("two variables with the same name stay two", async () => {
  await same({
    "main.js": 'import { a as b } from "./a.js"; import c from "./b.js"; const a = 1; note({ a, b, c });',
    "a.js": "export const a = 2;",
    "b.js": "const a = 3; export default a;",
  });
});

test("a new name doesn't land in the middle of another variable", async () => {
  await same({
    "main.js":
      'import { a as x } from "./a.js"; const f = (a) => { const a$1 = 5; return a + x + a$1; }; note(f(1));',
    "a.js": "export const a = 2;",
  });
  const text = await pack({
    "main.js": 'import "./a.js"; console.log(name)', // name is a global of browsers
    "a.js": 'const name = "a"; note(name);',
  });
  assert.match(text, /const name\$1 = "a";\nnote\(name\$1\);/);
});

test("importers see the newest value", async () => {
  await same({
    "main.js":
      'import { n, up } from "./n.js"; import * as all from "./n.js"; up(); note(n); up(); note(show(all));',
    "n.js": "export let n = 0; export function up() { n++; }",
  });
});

test("an object for a module only exists when it's needed", async () => {
  const inside = { "a.js": "export const one = 1, two = 2; export default 3;" };
  const without = await pack({ "main.js": 'import * as a from "./a.js"; note(a.one + a.two)', ...inside });
  assert.match(without, /note\(one \+ two\)/);
  assert.doesNotMatch(without, /freeze/);
  await same({
    "main.js": 'import * as a from "./a.js"; note(a); note(a.three); note(String(a))',
    ...inside,
  });
});

test("a semicolon that was left out isn't missed", async () => {
  await same({ "main.js": 'let a = note\nimport "./b.js"\n(a)(1)', "b.js": "note(0)" });
});

test("defaults of all kinds", async () => {
  for (const what of [
    "(1, 2)",
    "() => 3",
    "function () { return 4 }",
    "function* () {}",
    "class {}",
    "async function(){}",
  ]) {
    await same({
      "main.js": 'import x from "./x.js"; note(typeof x); note(call(x))',
      "x.js": `export default ${what}`,
    });
  }
});

test("exports of the first module are the exports of the bundle", async () => {
  const exports = await same({
    "main.js": 'export { default as "a b", c } from "./a.js"; export * from "node:path"; export const d = 4;',
    "a.js": "export default 1; export let c = 3;",
  });
  assert.equal(exports["a b"], 1);
  assert.equal(typeof exports.join, "function");
});

test("licences stay, other comments between statements go", async () => {
  const text = await pack({ "main.js": "/*! MIT, by A */\n// a helper\nconst a = /* one */ 1;\nnote(a);" });
  assert.equal(text, "\n// main.js\n/*! MIT, by A */\nconst a = /* one */ 1;\nnote(a);\n");
});

test("modules that are loaded later can't be in one file", async () => {
  const files = { "main.js": 'await import("./a.js")', "a.js": "" };
  await assert.rejects(pack(files), /smeltpack only writes one/);
  await same({ "main.js": 'note(typeof (await import("node:fs")).readFile)' });
});

test("300 random programs do the same as in Node", async () => {
  for (let seed = 1; seed <= 300; seed++) {
    const files = randomProgram(seed);
    try {
      await same(files);
    } catch (error) {
      const shown = Object.entries(files).map(([name, text]) => `// ${name}\n${text}`);
      throw new Error(`seed ${seed}\n${shown.join("\n")}`, { cause: error });
    }
  }
});
```
:::

:::solution test/random.ts
```ts
/** Random programs of a few modules. The same seed always gives the same program. */
import type { Files } from "./memory.ts";

export function randomFrom(seed: number): (below: number) => number {
  let state = seed;
  return (below) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * below);
  };
}

/** Few names, so that they get in each other's way all the time. */
const NAMES = ["a", "b", "c", "d", "a$1", "m1", "m2_default", "Map"];

/** Every program tells what it does with note(...), which has to be there as a global. */
export function randomProgram(seed: number): Files {
  const random = randomFrom(seed);
  const pick = <T>(list: readonly T[]): T => list[random(list.length)] as T;
  const count = 2 + random(5);
  const exported: string[][] = [];
  const files: Record<string, string> = {};
  // From the last to the first, since a module mostly uses the ones after it.
  for (let i = count - 1; i >= 0; i--) {
    const lines: string[] = [];
    const names = new Set<string>(); // what a value can use
    const used = new Set<string>();
    const own: string[] = [];
    const changeable: string[] = []; // functions and classes, which can get more properties
    const spaces: [string, string[]][] = [];
    const fresh = (): string | undefined => {
      const name = pick(NAMES);
      if (used.has(name)) return undefined;
      used.add(name);
      names.add(name);
      return name;
    };
    const value = (depth = 0): string => {
      const all = [...names];
      const some = all.length > 0 ? pick(all) : "7";
      const other = pick(NAMES);
      switch (random(depth > 2 ? 3 : 10)) {
        case 0:
          return String(random(10));
        case 1:
        case 2:
          return some;
        case 3:
          return `show({ ${some === "7" ? "x: 7" : some}, y: ${value(depth + 1)} })`;
        case 4:
          return `((${other}) => show(${other}) + show(${some}))(${value(depth + 1)})`;
        case 5: {
          const [space, inside] = spaces.length > 0 ? pick(spaces) : ["Math", ["PI"]];
          return inside.length > 0
            ? `${space}.${pick(inside)}`
            : `Object.getOwnPropertyNames(${space}).join()`;
        }
        case 6:
          return random(3) === 0 ? `show(${some}?.extra)` : `call(${some})`;
        case 7:
          return `[${value(depth + 1)}, ${value(depth + 1)}].map(show).join()`;
        case 8:
          return `(function ${other}() { { let ${pick(NAMES)} = 1; } return show(${some}); })()`;
        default:
          return `show(${value(depth + 1)}) + show(${value(depth + 1)})`;
      }
    };
    // Imports, mostly of later modules. One of an earlier module makes a circle.
    for (let n = random(4); n > 0; n--) {
      const isCircle = random(6) === 0;
      const j = isCircle ? random(count) : i + 1 + random(count - i);
      const theirs = exported[j];
      if (!theirs || j === i) {
        if (j < i) lines.push(`import "./m${j}.js";`);
        continue;
      }
      const from = `"./m${j}.js"`;
      const kind = random(5);
      const local = fresh();
      if (!local) lines.push(`import ${from};`);
      else if (kind === 0 || theirs.length === 0) {
        lines.push(`import * as ${local} from ${from};`);
        names.delete(local);
        spaces.push([local, theirs.filter((name) => name !== "default")]);
        own.push(local);
      } else if (kind === 1 && theirs.includes("default")) lines.push(`import ${local} from ${from};`);
      else lines.push(`import { ${pick(theirs)} as ${local} } from ${from};`);
    }
    const imported = new Set([...names, ...own]);
    const theirs = i + 1 < count ? (exported[i + 1] ?? []) : [];
    const mine: string[] = [];
    for (let n = 2 + random(6); n > 0; n--) {
      const kind = random(10);
      const start = random(2) === 0 ? "export " : "";
      const name = kind < 6 ? fresh() : undefined;
      const semicolon = random(3) === 0 ? "" : ";";
      if (name) {
        names.delete(name); // can't be used in its own value
        const lineOf = [
          () => `const ${name} = ${value()}${semicolon}`,
          () =>
            `let ${name} = ${random(5)}; const change_${name} = () => ++${name}; note(change_${name}())${semicolon}`,
          () => `function ${name}(${pick(NAMES)} = 1) { return ${value()}; }`,
          () => `class ${name} { static x = ${value()}; toString() { return "${name}"; } }`,
          () => `var ${name} = note(${value()})${semicolon}`,
          () => `const { ${name} = ${value()} } = {}${semicolon}`,
        ][kind];
        lines.push(start + (lineOf?.() ?? ""));
        names.add(name);
        if (start) mine.push(name);
        if (kind === 2 || kind === 3) changeable.push(name);
      } else if (kind === 6 && !mine.includes("default")) {
        const what = [
          value(),
          `(${value()})`,
          `function () { return ${value()}; }`,
          `class { x = ${value()} }`,
        ];
        lines.push(`export default ${pick(what)}${semicolon}`);
        mine.push("default");
      } else if (kind === 9 && changeable.length > 0) {
        const target = `${pick(changeable)}${pick(["", ".prototype"])}.extra`;
        lines.push(`${target} = ${random(3) === 0 ? value() : random(9)}${semicolon || ";"}`);
        if (random(2) === 0) lines.push(`${start}const more_${n} = () => ${target}${semicolon || ";"}`);
        if (start && lines.at(-1)?.startsWith("export")) mine.push(`more_${n}`);
      } else lines.push(`(note)(${value()})${semicolon}`);
    }
    const [passed] = theirs.filter((name) => name !== "default" && !mine.includes(name));
    if (passed && random(3) === 0) {
      lines.push(`export { ${passed} } from "./m${i + 1}.js"`);
      mine.push(passed);
    } else if (random(4) === 0 && i + 1 < count) {
      lines.push(`export * from "./m${i + 1}.js"`);
      mine.push(...theirs.filter((name) => name !== "default" && !mine.includes(name)));
    }
    const [again] = [...names].filter(
      (name) => imported.has(name) && !own.includes(name) && !mine.includes(name),
    );
    if (again && random(3) === 0) {
      lines.push(`export { ${again} };`);
      mine.push(again);
    }
    exported[i] = mine;
    files[`m${i}.js`] = `${lines.map(separate).join("\n")}\n`;
  }
  return Object.fromEntries(Object.entries(files).reverse());
}

/** Without a semicolon, a line that starts with ( would belong to the line before. */
function separate(line: string, i: number, lines: readonly string[]): string {
  const before = lines[i - 1] ?? ";";
  const isOpen = !before.endsWith(";") && /^(export )?(default|const|let|var|\()/.test(before);
  return line.startsWith("(") && isOpen ? `;${line}` : line;
}

/** What the random programs use. Everything that they do ends up in the list. */
export function installHelpers(): string[] {
  const notes: string[] = [];
  let calls = 0;
  const show = (value: unknown): string => {
    if (typeof value === "function") return "function";
    if (typeof value !== "object" || value === null) return String(value);
    return `{${Object.entries(value)
      .map(([key, inner]) => `${key}: ${typeof inner === "object" ? "object" : show(inner)}`)
      .join()}}`;
  };
  const note = (value: unknown): unknown => {
    notes.push(show(value));
    return value;
  };
  const call = (value: unknown): unknown => {
    if (typeof value !== "function" || calls > 50) return show(value);
    calls++;
    try {
      return (value as () => unknown)();
    } catch (error) {
      if (!(error instanceof TypeError)) throw error;
      return "a class"; // which only works with new
    } finally {
      calls--;
    }
  };
  Object.assign(globalThis, { show, note, call });
  return notes;
}
```
:::

## Self-check

> [!CHECK]
> - Which three tests does a new name have to pass?
> - Why do we change the text and not print the tree?
> - What's a live binding, and why do normal imports have it without any work?
> - How can you test a program without knowing the right result?

## Checkpoint

It works, but there are 288,000 characters in the file, and the demo needs a single function of lodash. Next: [F3.5: Shake the tree](/tracks/javascript-full-scale/f3-5-shake-the-tree).

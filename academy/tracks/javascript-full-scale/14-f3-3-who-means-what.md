---
title: "F3.3: Who means what"
group: "Level 3: Engine (smeltpack)"
summary: Follow every import to the file and the variable behind it, with the same answers as Node for thousands of real imports - and find missing exports before the program runs.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

A little program with four modules, and everything that it's made of:

```text
$ node src/main.ts graph demo/src/main.js --external lodash-es
   1       47  demo/src/limits.js
   2      238  demo/src/log.js
               limits is in demo/src/limits.js
   3      330  demo/src/heat.js
               limits is in demo/src/limits.js
   4      530  demo/src/main.js
               readFile is in node:fs/promises
               round is in lodash-es
               format is in demo/src/log.js
               log is in demo/src/log.js
               * is in demo/src/heat.js
4 modules, 1145 characters
```

Without `--external`, it follows lodash too:

```text
   1      171  node_modules/lodash-es/_freeGlobal.js
   2      298  node_modules/lodash-es/_root.js
...
 643      330  demo/src/heat.js
 644      530  demo/src/main.js
644 modules, 630698 characters
```

644 modules, only to round a number. We'll do something about that in F3.5.

And a typing mistake is found without running anything:

```text
demo/src/typo.js:1:10: "./log.js" doesn't export "formt". It has: format, log, reset

  import { formt } from "./log.js"; formt()
           ^
```

## What you'll learn

- **Scopes**: which `a` is this `a`?
- How Node finds a package, with `exports`, conditions and patterns
- In which order modules run, also when they need each other
- To keep the disk out of the core, and to test with programs in memory
- To ask Node itself whether you're right

## Break it: find imports with a pattern

We have a parser now. But do we need it to find the imports? This does it in one line:

```js
const IMPORT = /^import .* from ["'](.*)["']/gm;
```

Here's how it does, next to the parser, with all files in `node_modules`:

```text
$ node lab/by-regex.ts
{ files: 7650, imports: 6013, missed: 1672, invented: 1 }
invented in typescript-eslint/dist/index.js: typescript-eslint
```

It misses more than a quarter: imports on several lines, `import "./a.js"` without names, and `export ... from`. You could improve the pattern for these. And the invented one? That's an example in a comment. No pattern helps there, as you'd have to know what a comment is. We have something that knows.

## Step 1: which a?

```js
const a = 1;
function f(b) { return a + b; }
function g(a) { return a; }
```

The `a` in `f` is the one at the top, and the `a` in `g` is the parameter. When we give the `a` at the top another name in the next lesson, we have to change the first one and leave the second one alone.

Each pair of braces, each function and each loop opens a **scope**, a set of names. To find a variable, you look into your own scope, then into the one around it, and so on:

```ts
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
```

`Analysis` goes through the tree twice, in a way. First, it collects all declarations and all uses. Then, each use looks for its variable. In one go, it wouldn't work, since a function may use a variable that's declared further down.

These are the places where I'd have got it wrong without the specification:

- **`var` leaves its block.** `{ var a = 1; }` declares an `a` for the whole function. That's why it's looking for a scope that `holdsVar`.
- **Not every name is a use.** In `x.a`, `{ a: 1 }` and `break a`, the `a` isn't a variable.
- **`{ a }` is two things in one**: the name of a property and the use of a variable. We remember that as `shorthand`.
- **Parameters and body are two scopes.** In `f(b = () => a) { var a }`, the `a` of the default is the one outside.

What isn't found in any scope is a **global**, such as `console`. We'll need this list, too.

## Step 2: what a module wants, and what it gives

For the rest of the program, a module is only this:

```ts
/** Something in another module. The name "*" means all of it, as one object. */
export interface Wish {
  /** The module as it's written in the code, such as "./log.js". */
  readonly from: string;
  readonly name: string;
  readonly at: number;
}
```

```ts
export interface Module {
  readonly id: string;
  readonly text: string;
  readonly program: Program;
  readonly names: Names;
  /** The other modules, in the order of the text. That's also the order in which they run. */
  readonly requests: ReadonlyMap<string, number>;
  readonly imports: ReadonlyMap<Variable, Wish>;
  readonly exports: ReadonlyMap<string, Variable | Wish>;
  /** export * from ... */
  readonly stars: readonly Wish[];
}
```

An import is a **wish**: "from `./log.js`, I'd like `format`". An export is either a variable of our own, or a wish that we pass on. The name `*` stands for the whole module as one object.

There are a dozen ways to write imports and exports, and they all end up as one of these. `import { a } from "b"; export { a }` becomes the same as `export { a } from "b"`. The more you reduce at the entrance, the less the rest of the program has to know.

## Step 3: find the file

`import { round } from "lodash-es"`. Which file is that? Node has [exact rules](https://nodejs.org/api/esm.html#resolution-algorithm) for it, and `src/resolve.ts` follows them:

1. A module of Node, such as `node:fs`? Then it stays outside.
2. Does it start with `./`, `../` or `/`? Then it's this file. Node doesn't guess an ending. If it's missing, we say so, and tell what's there: `can't find "./log", but there's log.js`.
3. Does it start with `#`? Then it's in `imports` of our own `package.json`.
4. Otherwise it's a package. We go up from folder to folder, and look for `node_modules/lodash-es`.

And then the package decides, with `exports` in its `package.json`:

```json
{
  "exports": {
    ".": { "types": "./x.d.ts", "require": "./x.cjs", "import": "./x.js" },
    "./parts/*": "./src/*.js",
    "./parts/secret/*": null
  }
}
```

The keys in the inner object are **conditions**. The first one that fits wins, in the order of the package:

```ts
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
```

Do we do it right? Node can tell us. There's `import.meta.resolve`, which answers the same question, and with a flag it even takes a second argument, "asked from this file":

```text
$ node --experimental-import-meta-resolve lab/resolve.ts
{ files: 4551, same: 1084, bothFail: 92, different: 0 }
```

I've also let it run over the larger collection from F3.1: 13,737 imports, and not one difference. In 1,869 of these cases, the right answer was "there's no such thing", mostly for packages that aren't installed.

> [!TIP]
> Is there somebody who already knows the answer? Then ask. For this file, that's worth more than any test that you could think of. I wouldn't have tested what happens with two patterns that both fit.

## Step 4: the core doesn't know the disk

`src/core/graph.ts` needs files, but it's in `src/core`, where nothing may touch the outside. So it says what it needs, and somebody else provides it:

```ts
/** What the graph needs from outside. In tests, that's a few texts in memory. */
export interface Host {
  /** Finds a module. An external one stays outside of the bundle, such as node:fs. */
  resolve(specifier: string, from: string): Promise<{ readonly id: string; readonly external: boolean }>;
  /** The text of a module, always as JavaScript. */
  read(id: string): Promise<string>;
  /** How to call it when talking to a person. */
  show(id: string): string;
}
```

`Disk` is one such host. In the tests, there's another one, which is a few texts in memory:

```ts
export function inMemory(files: Files): Host {
  return {
    show: (id) => id,
    read: (id) => Promise.resolve(files[id] ?? ""),
    resolve: (specifier) => {
      if (specifier.startsWith("node:")) return Promise.resolve({ id: specifier, external: true });
      const id = specifier.replace(/^\.\//, "");
      if (!(id in files)) return Promise.reject(new Error(`can't find "${specifier}"`));
      return Promise.resolve({ id, external: false });
    },
  };
}
```

And so a test can show a whole program in three lines, without any files.

`readGraph` starts with the first module and reads everything that turns up. All files are read at the same time, but there's a trap:

```ts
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
```

We wait for the modules one after the other. If the fifth fails while we're still waiting for the second, then nobody is listening to the fifth, and Node ends the program with "unhandled rejection". The line with `catch` tells Node that we'll look after it. The error isn't lost, as we still wait for the same promise later.

## Step 5: follow the wishes

`heat.js` exports `limits`, but it got it from `limits.js`. So `follow` goes from module to module until it finds the variable, an external module, or nothing:

```ts
#export(module: Module, name: string, seen: Set<string>): Target | "unclear" | null {
  const key = `${name} ${module.id}`;
  if (seen.has(key)) return null; // a circle of modules that only pass it on
  seen.add(key);
  const own = module.exports.get(name);
  if (own instanceof Variable) return { kind: "variable", module, variable: own };
  if (own) {
    const target = this.#target(module, own.from);
    if (typeof target === "string") return { kind: "external", id: target, name: own.name };
    return own.name === "*" ? { kind: "namespace", module: target } : this.#export(target, own.name, seen);
  }
  if (name === "default") return null; // export * leaves the default out
  let found: Target | null = null;
  let external: Target | null = null;
  for (const { from } of module.stars) {
    const target = this.#target(module, from);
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
```

`seen` is for a circle: a.js passes on `x` from b.js, and b.js passes on `x` from a.js. Without it, we'd run around forever.

`"unclear"` is for two `export *` that both have an `x`. Node doesn't choose either, and says that it's ambiguous.

## Step 6: the order

First what a module needs, and then the module itself. If two modules need each other, there's no such order. JavaScript then says: whoever is reached first starts, and when it asks for a module that's already on its way, it isn't loaded again. The constructor of `Graph` does exactly that.

Is it the same order as in Node? The test makes 100 programs of 8 modules, with random imports and a lot of circles. Each module notes its name. Then Node runs it, and the two lists have to be the same:

```ts
test("modules run in the same order as in Node, also with circles", async (t) => {
  const folder = await mkdtemp(join(tmpdir(), "smeltpack-"));
  t.after(() => rm(folder, { recursive: true }));
  const ran: string[] = [];
  Object.assign(globalThis, { ran });
  for (let seed = 1; seed <= 100; seed++) {
    const random = randomFrom(seed);
    const files: Record<string, string> = {};
    for (let i = 0; i < 8; i++) {
      const needs = Array.from({ length: random(4) }, () => `import "./${seed}-${random(8)}.mjs";\n`);
      files[`${seed}-${i}.mjs`] = `${needs.join("")}ran.push("${seed}-${i}.mjs");\n`;
    }
    for (const [name, text] of Object.entries(files)) await writeFile(join(folder, name), text);
    ran.length = 0;
    await import(pathToFileURL(join(folder, `${seed}-0.mjs`)).href);
    const { order } = await graphOf(files);
    assert.deepEqual(
      order.map(({ id }) => id),
      ran,
      `seed ${seed}`,
    );
  }
});
```

The random numbers come from a **seed**. When it fails for seed 57, it fails for seed 57 every time, and you can look at it.

```text
$ npm run check
...
ℹ tests 35
ℹ pass 35
```

## Practice

**1.** Why is `lodash.default.js` in the bundle at all? Write `why(graph, id)`: the shortest way from the first module to this one.

:::hint
You did this in F1.1, for packages. Breadth first, and for each module, remember who brought it in.
:::

:::solution
```ts
/** The shortest way from the first module to this one. */
export function why(graph: Graph, id: string): string[] {
  const from = new Map<Module, Module | null>([[graph.entry, null]]);
  for (const [module] of from) {
    if (module.id === id) {
      const way: string[] = [];
      for (let at: Module | null | undefined = module; at; at = from.get(at)) way.unshift(graph.host.show(at.id));
      return way;
    }
    for (const next of graph.needs(module)) if (!from.has(next)) from.set(next, module);
  }
  return [];
}
```

The `Map` is also the queue: `for ... of` over a `Map` also reaches the entries that are added on the way.
:::

**2.** `import "react"` ends with "this file is CommonJS, not a module". Rollup says something similar without a plugin, but esbuild can do it. What makes CommonJS so much harder?

:::answer
In a module, imports and exports are declarations. You can read them without running anything. In CommonJS, `require` is a function call, and `module.exports` is a variable. `if (production) module.exports = require("./a")` can only be known when it runs. esbuild puts such a file into a function and calls it at the first `require`. It works, but then nothing in that file can be left out. We say clearly that we don't do it. With `--external react`, the package stays outside.
:::

**3.** A module is asked for as `./log.js` by one, and as `../src/log.js` by another one. And with `npm link`, there's a package that's a link to another folder. How do we make sure that a module isn't in the program twice?

:::answer
The id is the real path of the file, after `realpath`, and never the text of the import. Otherwise there would be two `count` in `log.js`, and each half of the program would count by itself. Node does the same.
:::

## The files

`lab` has new files, `lenient.ts` and `speed.ts` have done their work. The demo needs its own `package.json`, as it's plain JavaScript.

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
      .map((from) => this.#target(module, from))
      .filter((target) => typeof target !== "string");
  }

  /** The external modules that this one asks for. */
  externals(module: Module): string[] {
    return [...module.requests.keys()]
      .map((from) => this.#target(module, from))
      .filter((target) => typeof target === "string");
  }

  #target(module: Module, from: string): Module | string {
    const target = this.#targets.get(module)?.get(from);
    if (target === undefined) throw new Error(`nobody has looked for ${from}`);
    return target;
  }

  /** Follows a wish through all modules that only pass it on. */
  follow(module: Module, wish: Wish): Target {
    const { from, name, at } = wish;
    const target = this.#target(module, from);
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
      const target = this.#target(module, own.from);
      if (typeof target === "string") return { kind: "external", id: target, name: own.name };
      return own.name === "*" ? { kind: "namespace", module: target } : this.#export(target, own.name, seen);
    }
    if (name === "default") return null; // export * leaves the default out
    let found: Target | null = null;
    let external: Target | null = null;
    for (const { from } of module.stars) {
      const target = this.#target(module, from);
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
        const target = this.#target(from, star.from);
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

:::solution src/core/module.ts
```ts
/** What one module wants from others, and what it gives to them. */
import type { Identifier, Literal, Program } from "./ast.ts";
import { parse } from "./parser.ts";
import { CodeError } from "./problem.ts";
import { analyze, declaredNames, Variable, type Names } from "./scope.ts";

/** Something in another module. The name "*" means all of it, as one object. */
export interface Wish {
  /** The module as it's written in the code, such as "./log.js". */
  readonly from: string;
  readonly name: string;
  readonly at: number;
}

export interface Module {
  readonly id: string;
  readonly text: string;
  readonly program: Program;
  readonly names: Names;
  /** The other modules, in the order of the text. That's also the order in which they run. */
  readonly requests: ReadonlyMap<string, number>;
  readonly imports: ReadonlyMap<Variable, Wish>;
  readonly exports: ReadonlyMap<string, Variable | Wish>;
  /** export * from ... */
  readonly stars: readonly Wish[];
}

const nameOf = (node: Identifier | Literal): string =>
  node.type === "Identifier" ? node.name : String(node.value);

export function readModule(id: string, text: string): Module {
  const program = parse(text);
  const names = analyze(program);
  const requests = new Map<string, number>();
  const imports = new Map<Variable, Wish>();
  const exports = new Map<string, Variable | Wish>();
  const stars: Wish[] = [];

  const variable = (name: string, at: number): Variable => {
    const found = names.top.names.get(name);
    if (!found) throw new CodeError(`"${name}" is exported, but it doesn't exist`, at);
    return found;
  };
  const give = (name: string, what: Variable | Wish, at: number): void => {
    if (exports.has(name)) throw new CodeError(`"${name}" is exported twice`, at);
    exports.set(name, what);
  };
  const ask = (source: Literal): string => {
    const from = String(source.value);
    if (!requests.has(from)) requests.set(from, source.start);
    return from;
  };

  for (const item of program.body) {
    switch (item.type) {
      case "ImportDeclaration": {
        const from = ask(item.source);
        for (const specifier of item.specifiers) {
          const { local, start } = specifier;
          let name = "*";
          if (specifier.type === "ImportDefaultSpecifier") name = "default";
          if (specifier.type === "ImportSpecifier") name = nameOf(specifier.imported);
          imports.set(variable(local.name, start), { from, name, at: start });
        }
        break;
      }
      case "ExportAllDeclaration": {
        const wish = { from: ask(item.source), name: "*", at: item.start };
        if (item.exported) give(nameOf(item.exported), wish, item.start);
        else stars.push(wish);
        break;
      }
      case "ExportDefaultDeclaration": {
        const { declaration, start } = item;
        const isNamed = declaration.type === "FunctionDeclaration" || declaration.type === "ClassDeclaration";
        const name = isNamed ? declaration.id?.name : undefined;
        give("default", name ? variable(name, start) : new Variable("default", "default"), start);
        break;
      }
      case "ExportNamedDeclaration": {
        const from = item.source ? ask(item.source) : null;
        for (const { local, exported, start } of item.specifiers) {
          const name = nameOf(local);
          give(nameOf(exported), from === null ? variable(name, start) : { from, name, at: start }, start);
        }
        for (const name of item.declaration ? declaredNames(item.declaration) : []) {
          give(name, variable(name, item.start), item.start);
        }
      }
    }
  }
  // import { a } from "b"; export { a } is the same as export { a } from "b"
  for (const [name, what] of exports) {
    const wish = what instanceof Variable ? imports.get(what) : undefined;
    if (wish) exports.set(name, wish);
  }
  return { id, text, program, names, requests, imports, exports, stars };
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
  Node,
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
}

export class Variable {
  readonly name: string;
  readonly kind: Kind;
  /** Where it's declared. With var, there can be several places. */
  readonly declared: { readonly node: Identifier; readonly shorthand: boolean }[] = [];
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
}

export function analyze(program: Program): Names {
  const analysis = new Analysis();
  const top = new Scope(null, true);
  analysis.visitAll(program.body, top);
  return { top, globals: analysis.connect() };
}

class Analysis {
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
        this.visit(node.object, scope);
        if (node.computed) this.visit(node.property, scope);
        break;
      case "MethodDefinition":
      case "PropertyDefinition":
        if (node.computed) this.visit(node.key, scope);
        if (node.value) this.visit(node.value, scope);
        break;
      case "Property":
        if (node.computed) this.visit(node.key, scope);
        if (node.shorthand && node.value.type === "Identifier") this.#use(node.value, scope, true);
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
        if (how === "write") this.#use(node, scope, shorthand, true);
        else this.#declare(node, how, scope, shorthand);
        break;
      case "MemberExpression":
        this.visit(node, scope);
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

  #use(node: Identifier, scope: Scope, shorthand = false, writes = false): void {
    this.#references.push({ node, scope, shorthand, writes });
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
    variable.declared.push({ node, shorthand });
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
import { realpath } from "node:fs/promises";
import { parseArgs } from "node:util";
import { BuildError, readGraph, type Graph } from "./core/graph.ts";
import { Disk } from "./resolve.ts";

const HELP = `smeltpack graph FILE      what a program is made of, in the order in which it runs

  --external NAME         leave a package out (can be repeated)`;

try {
  process.exitCode = await main();
} catch (error) {
  if (!(error instanceof BuildError)) throw error;
  console.error(error.message);
  process.exitCode = 1;
}

async function main(): Promise<number> {
  const options = { external: { type: "string", multiple: true } } as const;
  const { values, positionals } = parseArgs({ options, allowPositionals: true });
  const [command, file] = positionals;
  if (command !== "graph" || file === undefined) {
    console.log(HELP);
    return 2;
  }
  const disk = new Disk(process.cwd(), values.external);
  show(await readGraph(await realpath(file), disk));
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

:::solution src/resolve.ts
```ts
/** Finds modules on the disk, with the rules of Node: https://nodejs.org/api/esm.html#resolution-algorithm */
import { realpath, readFile, stat } from "node:fs/promises";
import { isBuiltin } from "node:module";
import { dirname, join, relative, resolve } from "node:path";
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
}

export class Disk implements Host {
  readonly #root: string;
  readonly #external: ReadonlySet<string>;
  readonly #packages = new Map<string, Promise<Package | null>>();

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
    if (!(await isFile(path))) {
      const near = [`${path}.js`, `${path}.mjs`, join(path, "index.js"), `${path.replace(/\.js$/, "")}.ts`];
      const isThere = await Promise.all(near.map(isFile));
      const other = near[isThere.indexOf(true)];
      const hint = other ? `, but there's ${relative(dirname(path), other)}` : "";
      throw new Error(`can't find "${specifier}"${hint}`);
    }
    const id = await realpath(path);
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

:::solution demo/package.json
```json
{
  "type": "module"
}
```
:::

:::solution demo/readings.txt
```text
21.5
84
23.25
91
```
:::

:::solution demo/src/heat.js
```js
import { limits } from "./limits.js";
export { limits } from "./limits.js";

export const format = (degrees) => `${degrees} °C`;
export const average = (list) => list.reduce((sum, n) => sum + n, 0) / list.length;
export const isHot = (degrees) => degrees > limits.hot;
export const toFahrenheit = (degrees) => degrees * 1.8 + 32;
```
:::

:::solution demo/src/limits.js
```js
export const limits = { hot: 80, lines: 100 };
```
:::

:::solution demo/src/log.js
```js
import { limits } from "./limits.js";

let count = 0;
export const format = (text) => `[${++count}] ${text}`;

export function log(text) {
  if (count < limits.lines) console.log(format(text));
}

export function reset() {
  count = 0;
}
```
:::

:::solution demo/src/main.js
```js
import { readFile } from "node:fs/promises";
import { round } from "lodash-es";
import { format, log } from "./log.js";
import * as heat from "./heat.js";

const file = new URL("../readings.txt", import.meta.url);
const readings = (await readFile(process.argv[2] ?? file, "utf8")).trim().split("\n").map(Number);

log(`${readings.length} readings, on average ${heat.format(round(heat.average(readings), 1))}`);
for (const degrees of readings) if (heat.isHot(degrees)) log(`too hot: ${heat.format(degrees)}`);
log(format("done"));
```
:::

:::solution lab/by-regex.ts
```ts
/** Finds imports with a regular expression, and with the parser: node lab/by-regex.ts FOLDER */
import { globSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { readModule } from "../src/core/module.ts";

const IMPORT = /^import .* from ["'](.*)["']/gm;
const root = process.argv[2] ?? "node_modules";
const count = { files: 0, imports: 0, missed: 0, invented: 0 };
const examples = new Set<string>();
for (const file of globSync("**/*.{js,mjs}", { cwd: root })) {
  const text = readFileSync(join(root, file), "utf8");
  let real: Set<string>;
  try {
    real = new Set(readModule(file, text).requests.keys());
  } catch {
    continue; // an old script, or a test with a mistake in it
  }
  const found = new Set([...text.matchAll(IMPORT)].map(([, from = ""]) => from));
  count.files++;
  count.imports += real.size;
  for (const from of real) if (!found.has(from)) count.missed++;
  for (const from of found) {
    if (real.has(from)) continue;
    count.invented++;
    if (examples.size < 3) examples.add(`${file}: ${from}`);
  }
}
console.log(count);
for (const example of examples) console.log(`invented in ${example}`);
```
:::

:::solution lab/resolve.ts
```ts
/** Asks Node the same questions: node --experimental-import-meta-resolve lab/resolve.ts [FOLDER] */
import { globSync, readFileSync, realpathSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { readModule } from "../src/core/module.ts";
import { Disk } from "../src/resolve.ts";

const root = resolve(process.argv[2] ?? "node_modules");
const disk = new Disk(root);
let [files, same, bothFail, different] = [0, 0, 0, 0];
for (const file of globSync("**/*.{js,mjs}", { cwd: root }).slice(0, 6000)) {
  const id = realpathSync(join(root, file));
  let requests: string[];
  try {
    requests = [...readModule(id, readFileSync(id, "utf8")).requests.keys()];
  } catch {
    continue; // not a module, but an old script
  }
  files++;
  for (const specifier of requests) {
    const ours = await disk.resolve(specifier, id).then(
      ({ id, external }) => (external ? id.replace(/^node:/, "") : id),
      () => "nothing",
    );
    let theirs: string;
    try {
      const url = import.meta.resolve(specifier, pathToFileURL(id));
      theirs = url.startsWith("file:") ? realpathSync(fileURLToPath(url)) : url.replace(/^node:/, "");
    } catch {
      theirs = "nothing";
    }
    if (ours !== theirs) {
      if (different++ < 5) console.log(`${file} wants ${specifier}: ${ours} instead of ${theirs}`);
    } else if (ours === "nothing") bothFail++;
    else same++;
  }
}
console.log({ files, same, bothFail, different });
```
:::

:::solution test/graph.test.ts
```ts
import assert from "node:assert/strict";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { graphOf, type Files } from "./memory.ts";

test("a name is followed to the module that really has it", async () => {
  const graph = await graphOf({
    "main.js":
      'import { b } from "./index.js"; import * as all from "./index.js"; import { join } from "node:path";',
    "index.js": 'export * from "./a.js"; export { default as b } from "./b.js";',
    "a.js": "export const a = 1; export default 2;",
    "b.js": "export default function hello() {}",
  });
  const targets = [...graph.entry.imports.values()].map((wish) => graph.follow(graph.entry, wish));
  assert.deepEqual(
    targets.map((target) =>
      target.kind === "external" ? [target.id, target.name] : [target.kind, target.module.id],
    ),
    [
      ["variable", "b.js"],
      ["namespace", "index.js"],
      ["node:path", "join"],
    ],
  );
  const index = graph.order.find(({ id }) => id === "index.js");
  assert.ok(index);
  assert.deepEqual([...graph.exportsOf(index).keys()], ["a", "b"]); // no default: export * leaves it out
});

test("mistakes are found before the program runs, with their place", async () => {
  const cases: [Files, RegExp][] = [
    [{ "a.js": 'import { x } from "./b.js"', "b.js": "export const y = 1, z = 2" }, /"x"\. It has: y, z/],
    [{ "a.js": 'import b from "./b.js"', "b.js": "" }, /doesn't export "default"\. It has: nothing/],
    [{ "a.js": '\nimport "./c.js"' }, /a\.js:2:8: can't find/],
    [{ "a.js": 'import "./b.js"', "b.js": "let 1" }, /b\.js:1:5: /],
    [{ "a.js": "export { a }" }, /"a" is exported, but it doesn't exist/],
    [
      { "a.js": 'import { a } from "./b.js"; a++', "b.js": "export let a" },
      /only its own module can change it/,
    ],
    [{ "a.js": 'const a = require("a")' }, /this file is CommonJS/],
    [
      {
        "a.js": 'import { x } from "./b.js"',
        "b.js": 'export * from "./c.js"; export * from "./d.js"',
        "c.js": "export const x = 1",
        "d.js": "export const x = 2",
      },
      /more than one "export \*"/,
    ],
  ];
  for (const [files, message] of cases) {
    const check = async (): Promise<void> => {
      const graph = await graphOf(files);
      for (const wish of graph.entry.imports.values()) graph.follow(graph.entry, wish);
    };
    await assert.rejects(check, message);
  }
});

test("a circle of modules that only pass a name on has an end", async () => {
  const graph = await graphOf({ "a.js": 'export { x } from "./b.js"', "b.js": 'export { x } from "./a.js"' });
  assert.throws(() => graph.follow(graph.entry, { from: "./b.js", name: "x", at: 0 }), /doesn't export "x"/);
  assert.equal(graph.cycles.length, 1);
});

/** The same seed always gives the same numbers, so a failure can be repeated. */
function randomFrom(seed: number): (below: number) => number {
  let state = seed;
  return (below) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * below);
  };
}

test("modules run in the same order as in Node, also with circles", async (t) => {
  const folder = await mkdtemp(join(tmpdir(), "smeltpack-"));
  t.after(() => rm(folder, { recursive: true }));
  const ran: string[] = [];
  Object.assign(globalThis, { ran });
  for (let seed = 1; seed <= 100; seed++) {
    const random = randomFrom(seed);
    const files: Record<string, string> = {};
    for (let i = 0; i < 8; i++) {
      const needs = Array.from({ length: random(4) }, () => `import "./${seed}-${random(8)}.mjs";\n`);
      files[`${seed}-${i}.mjs`] = `${needs.join("")}ran.push("${seed}-${i}.mjs");\n`;
    }
    for (const [name, text] of Object.entries(files)) await writeFile(join(folder, name), text);
    ran.length = 0;
    await import(pathToFileURL(join(folder, `${seed}-0.mjs`)).href);
    const { order } = await graphOf(files);
    assert.deepEqual(
      order.map(({ id }) => id),
      ran,
      `seed ${seed}`,
    );
  }
});
```
:::

:::solution test/memory.ts
```ts
/** A program in memory, so that a test can show all of its files. */
import { readGraph, type Graph, type Host } from "../src/core/graph.ts";

export type Files = Readonly<Record<string, string>>;

export function inMemory(files: Files): Host {
  return {
    show: (id) => id,
    read: (id) => Promise.resolve(files[id] ?? ""),
    resolve: (specifier) => {
      if (specifier.startsWith("node:")) return Promise.resolve({ id: specifier, external: true });
      const id = specifier.replace(/^\.\//, "");
      if (!(id in files)) return Promise.reject(new Error(`can't find "${specifier}"`));
      return Promise.resolve({ id, external: false });
    },
  };
}

export const graphOf = (files: Files): Promise<Graph> =>
  readGraph(Object.keys(files)[0] ?? "", inMemory(files));
```
:::

:::solution test/resolve.test.ts
```ts
import assert from "node:assert/strict";
import { mkdir, mkdtemp, realpath, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { Disk } from "../src/resolve.ts";

let root = "";
const files = {
  "package.json": { name: "app", imports: { "#own/*": "./src/*.js" }, exports: "./src/main.js" },
  "src/main.js": "",
  "src/log.js": "",
  "node_modules/plain/package.json": { main: "lib" },
  "node_modules/plain/lib/index.js": "",
  "node_modules/plain/extra.js": "",
  "node_modules/@big/one/package.json": {
    exports: {
      ".": { types: "./x.d.ts", require: "./x.cjs", import: "./x.js" },
      "./parts/*": "./src/*.js",
      "./parts/secret/*": null,
      "./old": "./old.cjs",
    },
  },
  "node_modules/@big/one/x.js": "",
  "node_modules/@big/one/old.cjs": "",
  "node_modules/@big/one/src/a/b.js": "",
  "node_modules/@big/one/src/secret/c.js": "",
};
before(async () => {
  root = await realpath(await mkdtemp(join(tmpdir(), "smeltpack-")));
  for (const [name, content] of Object.entries(files)) {
    await mkdir(dirname(join(root, name)), { recursive: true });
    await writeFile(join(root, name), typeof content === "string" ? content : JSON.stringify(content));
  }
});
after(() => rm(root, { recursive: true }));

const find = async (specifier: string): Promise<string> => {
  const disk = new Disk(root, ["left-out"]);
  const { id, external } = await disk.resolve(specifier, join(root, "src/main.js"));
  return external ? `external ${id}` : disk.show(id);
};

test("finds what Node finds", async () => {
  const cases = {
    "./log.js": "src/log.js",
    "../src/log.js": "src/log.js",
    "#own/log": "src/log.js",
    app: "src/main.js",
    plain: "node_modules/plain/lib/index.js",
    "plain/extra.js": "node_modules/plain/extra.js",
    "@big/one": "node_modules/@big/one/x.js",
    "@big/one/parts/a/b": "node_modules/@big/one/src/a/b.js",
    fs: "external fs",
    "node:fs/promises": "external node:fs/promises",
    "left-out/some/file.js": "external left-out/some/file.js",
    "https://example.com/a.js": "external https://example.com/a.js",
  };
  for (const [specifier, expected] of Object.entries(cases)) assert.equal(await find(specifier), expected);
});

test("says what's wrong when there's nothing", async () => {
  const cases: [string, RegExp][] = [
    ["./log", /can't find "\.\/log", but there's log\.js/],
    ["plain/extra", /but there's extra\.js/],
    ["nowhere", /can't find the package "nowhere"\. Is it installed\?/],
    ["@big/one/x.js", /doesn't export "\.\/x\.js"/],
    ["@big/one/parts/secret/c", /doesn't export/],
    ["@big/one/old", /neither a module nor JSON/],
    ["#nothing", /isn't in "imports"/],
  ];
  for (const [specifier, message] of cases) await assert.rejects(find(specifier), message);
});
```
:::

:::solution test/scope.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { parse } from "../src/core/parser.ts";
import { analyze } from "../src/core/scope.ts";

const names = (text: string) => {
  const { top, globals } = analyze(parse(text));
  const uses = [...top.names].map(([name, { references }]) => `${name}:${references.length}`);
  return { uses: uses.join(" "), globals: [...globals.keys()].join(" ") };
};

test("a use belongs to the nearest declaration", () => {
  const { uses, globals } = names(`
    let a = 1;
    function f(b) { return a + b + c; }
    { let a = 2; a++; }
    (function a() { a(); });
    for (const a of f(a)) console.log(a);
  `);
  assert.equal(uses, "a:1 f:1");
  assert.equal(globals, "c console");
});

test("var leaves its block, and a function may come later", () => {
  assert.deepEqual(names("{ var a = 1; } a; f(); function f() {}"), { uses: "a:1 f:1", globals: "" });
});

test("not everything that looks like a name is a use", () => {
  const { uses, globals } = names("let a; x.a; ({ a: 1 }); a: for (;;) break a; class B { a; get a() {} }");
  assert.deepEqual([uses, globals], ["a:0 B:0", "x"]);
});

test("a default can't see the variables of the body", () => {
  assert.equal(names("let a = 1; function f(b = () => a) { var a = 2; return a + b(); }").uses, "a:1 f:0");
});

test("names in patterns, both new ones and existing ones", () => {
  const { uses } = names("let { a, b: [c = a], ...d } = {}; ({ a, b: c.x, ...d } = {});");
  assert.equal(uses, "a:2 c:1 d:1");
});

test("a name can only be declared once", () => {
  for (const text of [
    "let a; let a",
    "var a; let a",
    "let a; { var a }",
    "function a() {} function a() {}",
    'import { a } from "b"; const a = 1',
    "(a) => { let a }",
    "class A {} class A {}",
  ]) {
    assert.throws(() => analyze(parse(text)), /is declared twice/, text);
  }
  for (const text of [
    "var a; var a",
    "() => { function a() {} var a }",
    "(a) => { var a }",
    "let a; { let a }",
  ]) {
    assert.doesNotThrow(() => analyze(parse(text)), text);
  }
});
```
:::

## Self-check

> [!CHECK]
> - Why does the analysis need two steps?
> - What are conditions, and who decides about their order?
> - What's a `Host` good for?
> - What happens when two modules need each other?

## Checkpoint

We know every module, every name and the order. Now we can write them down, one after the other. Next: [F3.4: One file](/tracks/javascript-full-scale/f3-4-one-file).

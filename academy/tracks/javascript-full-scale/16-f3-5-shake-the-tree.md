---
title: "F3.5: Shake the tree"
group: "Level 3: Engine (smeltpack)"
summary: Leave out what nobody uses, from 288,000 characters down to 8,700 - with a careful answer to "would somebody notice?", and sizes next to rollup and esbuild.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

```text
$ node src/main.ts demo/src/main.js --keep-all -o demo/dist/app.js
644 modules, 288628 characters in demo/dist/app.js

$ node src/main.ts demo/src/main.js -o demo/dist/app.js
644 modules, 8719 characters in demo/dist/app.js
```

3 percent are left, and the program does exactly the same. `toFahrenheit` and `reset` are gone, and so is nearly all of lodash.

## What you'll learn

- **Tree shaking**: start with nothing, and add what's needed
- **Side effects**: what a program does although nobody asks for the result
- Which harmless lines aren't harmless
- What `/* @__PURE__ */` and `"sideEffects": false` mean, and what happens when they lie
- To compare yourself with the best, and to be fair about it

## Step 1: start with nothing

You could look for things that nobody uses and remove them. But if `a` uses `b`, and `b` uses `a`, then both are used, and both would stay, even if nobody else needs them.

It's better the other way round. **Nothing is needed at first.** Then we begin with what has to be there, and add what that uses, and so on:

```ts
const keep = (module: Module, item: number): void => {
  const items = kept.get(module);
  if (!items || items.has(item)) return;
  items.add(item);
  activate(module);
  for (const { target } of usesOf.get(module)?.get(item) ?? []) need(target);
};
```

```ts
const need = (target: Target): void => {
  if (target.kind === "external") return;
  const what = target.kind === "variable" ? target.variable : target.module;
  if (seen.has(what)) return;
  seen.add(what);
  // Not right away but later, or else a long chain of functions could be too deep for the stack.
  waiting.push(() => {
    if (what instanceof Variable) {
      for (const item of itemsOf(target.module, what)) keep(target.module, item);
      for (const [module, item] of changes.get(what) ?? []) keep(module, item);
    } else for (const inside of graph.exportsOf(what).values()) need(inside);
  });
};
```

`keep` takes a statement, and `need` takes a variable or a whole module. They call each other until there's nothing new.

`need` doesn't do its work at once. It puts it into a list, `waiting`. In a large program, `a` needs `b`, which needs `c`, and that goes on for thousands of steps. As calls inside of calls, that would be too deep for the stack.

The unit is a **statement at the top** of a module. If one line in a function is never reached, it stays nevertheless. You have to draw a line somewhere.

## Step 2: what has to be there?

What the first module exports, of course. The demo doesn't export anything, though. It *does* something: it writes to the screen. That's a **side effect**.

So for each statement at the top, there's a question: **if we leave it out, and nobody uses its variables, could somebody notice?**

```js
const limits = { hot: 80 };          // no
const twice = (n) => n * 2;          // no, it isn't called
console.log("hello");                // yes
register("fire", Fire);              // yes, probably
```

A mistake in one direction makes the bundle larger. A mistake in the other direction breaks somebody's program. So the rule is: **when in doubt, it stays**. `#is` in `pure.ts` lists what's safe, and `default` is `return false`.

## Step 3: harmless lines that aren't

Which of these can go if nobody uses `a`?

```js
const a = window.name;
const { a } = settings;
const a = `${user}`;
const a = 1n + 1;
const a = b; const b = 1;
class a extends make() {}
```

None of them.

- `window.name` may be a **getter**, that's a function. And if there's no `window`, the program stops here. Leaving it out would mean that it doesn't stop.
- `{ a } = settings` asks for a property too, so it can call a getter as well.
- `${user}` calls `user.toString()`, whatever that does.
- `1n + 1` is an error: big and normal numbers don't mix.
- `const a = b` is an error too, as `b` has no value yet. In a circle of modules, this happens with imports.
- `make()` is a call, and could do anything.

The code asks four questions for this, and each one is stricter than the one before. `#is`: can the expression run unnoticed? `#isPrimitive`: is it surely a number or a text, so that `+` doesn't call anything? `#builtIn`: is it something of the language itself, such as `Math.PI`, and has nobody declared their own `Math`? `#isReady`: does the variable have its value already?

```ts
/** "Math.PI" for Math.PI, if Math is really the one of the language. */
#builtIn(node: Expression): string | null {
  if (node.type === "Identifier")
    return this.#globals.has(node) && BUILT_IN.has(node.name) ? node.name : null;
  if (node.type !== "MemberExpression" || node.computed || node.property.type !== "Identifier") return null;
  if (node.object.type === "Super" || node.optional) return null;
  const object = this.#builtIn(node.object);
  // Map.prototype.size is an error, since that getter wants a real map. These four have no such traps.
  const isSafe = object !== null && /^(\w+|(Object|Array|Function|String)\.prototype)$/.test(object);
  return isSafe && object !== "globalThis" ? `${object}.${node.property.name}` : null;
}
```

> [!PITFALL]
> `Map.prototype.size` looks as harmless as `Math.PI`. But it throws a `TypeError`, since `size` is a getter that wants a real map. I only noticed when I wrote the list of tests with "what could go wrong here?" on my mind.

## Step 4: old classes

```js
function Fire() {}
Fire.prototype.burn = function () {};
```

The second line is a side effect: it changes `Fire`. Whole libraries are written like this, and if each such line has to stay, everything stays.

But who could notice? Only somebody who has `Fire`. So there's a third answer next to "none" and "some": **it only matters if this variable matters.**

```ts
/** What a statement does when it runs. */
export type Effect =
  | "none"
  | "some"
  /** It only changes this variable, as in Fire.prototype.burn = ... Without Fire, nobody would notice. */
  | Variable;
```

These lines wait in `changes`. If `Fire` is needed, they come along, and otherwise nobody hears of them again.

It's only valid if the change doesn't start anything. With `class Fire { static set size(n) { alert(n); } }`, the line `Fire.size = 1` is a call in disguise. That's what `#isSimple` is for.

## Step 5: promises

For `const user = make()`, the bundler can't know whether `make` is harmless. But the author does, and can say it:

- **`/* @__PURE__ */ make()`** in the code: "you can leave out this call if you don't need the result". Compilers like TypeScript and Babel write it, too.
- **`"sideEffects": false`** in `package.json`: "loading a module of this package does nothing". If nobody needs anything from a module, it's skipped completely, with everything that it would load.

lodash-es, d3 and date-fns make the second promise. Without it, we'd have to keep every line that we aren't sure about, in all of the 640 modules.

## Break it: a promise that's a lie

`sideEffects` is quickly written, since it makes the bundle smaller. Here's a package that has it, although `last.js` does something when it's loaded:

```js
Array.prototype.last = function () {
  return this.at(-1);
};
```

```js
import "./last.js";

console.log([1, 2, 3].last());
```

```text
$ node lab/liar/main.js
3
$ node src/main.ts lab/liar/main.js -o out/liar.js
2 modules, 52 characters in out/liar.js
$ node out/liar.js
TypeError: [1,2,3].last is not a function
```

It works during development and breaks in the finished version. No bundler can protect you from that, as we were told that it's fine. But one can help. esbuild does the same thing, and says so:

```text
▲ [WARNING] Ignoring this import because "lab/liar/last.js" was marked as having no side effects

    lab/liar/main.js:1:7:
      1 │ import "./last.js";
        ╵        ~~~~~~~~~~~
```

That's much better than our silence, and it's practice 2. If a few files of your package do have effects, use a list: `"sideEffects": ["./last.js"]`.

## Step 6: as good as the others?

Five small programs with real libraries. Comments and spaces are taken out of all results, since everybody formats differently. And each bundle has to **run**, with the same output as the original:

```text
$ node lab/size.ts
d3.js
  everything  407.9 kB   226 ms  works
  smeltpack    37.9 kB   160 ms  works
  rollup       30.9 kB   263 ms  works
  esbuild      37.9 kB    37 ms  works
date-fns.js
  everything  134.7 kB   114 ms  works
  smeltpack    32.3 kB   110 ms  works
  rollup       31.6 kB   202 ms  works
  esbuild      32.1 kB    34 ms  works
lodash.js
  everything  213.4 kB   214 ms  works
  smeltpack     4.9 kB   211 ms  works
  rollup        3.9 kB   271 ms  works
  esbuild       4.8 kB    51 ms  works
zod-mini.js
  everything  568.5 kB   176 ms  works
  smeltpack    23.2 kB   132 ms  works
  rollup       19.4 kB   158 ms  works
  esbuild      19.8 kB    33 ms  works
zod.js
  everything  609.9 kB   146 ms  works
  smeltpack   138.2 kB   131 ms  works
  rollup      129.4 kB   252 ms  works
  esbuild     601.2 kB    33 ms  works
```

- **Rollup** always has the smallest one. It also looks into functions and objects, and follows which values can get there. That's many times our amount of code.
- We're about as good as **esbuild**. For `zod`, we're much better, because `z` is a whole module that's exported as an object, and esbuild keeps all of it. That's one program and one library, so don't make a rule out of it.
- **esbuild** is three to six times faster. It's written in Go, and uses all cores.

> [!NOTE]
> Such a comparison is easily unfair. They all run in the same process, so the first one also pays for warming up. And they can do much more than we can: plugins, CommonJS, several files. We only compare what all of them can do.

And the random programs? They have more to say now, since a line that's wrongly left out changes the notes:

```text
$ node lab/fuzz.ts 1 5000
{
  same: 5000,
  different: 0,
  'stopped by an error': 79,
  'with a new name': 2953
}
```

The programs that stop with an error are just as important here. If the bundle doesn't stop, we've left out a line that shouldn't have gone.

At one point, 1 of 4,000 was different. The program asked for `Object.keys` of a module as an object, while one of its values wasn't there yet. In Node, that's an error, and with our object it isn't. It wasn't the shaking at all, it was the last lesson. That's how it got onto the list in F3.4.

## Practice

**1.** What takes up the space? Write `largest(output)`, which returns the modules with the most characters in the bundle.

:::solution
```ts
/** The modules that take the most space, with the largest first. */
export function largest(output: Output, count = 5): [string, number][] {
  const sizes = new Map<string, number>();
  for (const piece of output) {
    if (typeof piece === "string") continue;
    const { id } = piece.module;
    sizes.set(id, (sizes.get(id) ?? 0) + piece.text.length);
  }
  return [...sizes].sort(([, a], [, b]) => b - a).slice(0, count);
}
```

For the `zod` program, it's `core/schemas.js` with 57,000 characters. Tools that draw this as a map of colored boxes do the same count.
:::

**2.** Give smeltpack the warning that esbuild has. Where's the right place for it?

:::answer
In `activate`, where it goes through `graph.needs(module)`: that's the place where a module without effects is skipped. But only an import **without names**, such as `import "./last.js"`, deserves a warning. Somebody who writes that wants the effect, as there's nothing else to get. For `import { a } from "./a.js"`, skipping is just what the promise is for. So the module has to remember which requests came without names.
:::

**3.** `const enabled = false; if (enabled) { loadEverything(); }`. We keep it all. What would you need to leave it out?

:::answer
You'd have to know the value of `enabled`: it's a `const`, and its value is `false`. Then the `if` can go, and with it the use of `loadEverything`. This is called **constant folding**, and it's how `process.env.NODE_ENV !== "production"` disappears from a bundle. It has to happen before the shaking, because it takes uses away.
:::

## The files

`lab/glue.js` is gone. The programs in `lab/size` only use a library and print a result.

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

export function bundle(graph: Graph, options: { readonly keepAll?: boolean } = {}): Output {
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

/** Reads the first module, and everything that it needs. */
export async function readGraph(entryId: string, host: Host): Promise<Graph> {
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
  chooseNames(targets: Iterable<Target>, uses: readonly Use[]): void {
    const { order } = this.graph;
    const taken = new Set(["Object", "Symbol", "arguments", "eval", "undefined", ...RESERVED]);
    for (const { names } of order) for (const name of names.globals.keys()) taken.add(name);
    const places = new Map<Variable, Scope[]>();
    for (const { reference, target } of uses) {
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

:::solution src/core/pure.ts
```ts
/** Can this code be thrown away if nobody uses its result? When in doubt, the answer is no. */
import type { ClassDeclaration, ClassExpression, Expression, Identifier, Node, Statement } from "./ast.ts";
import type { ModuleItem, SpreadElement } from "./ast.ts";
import type { Module } from "./module.ts";
import { Variable } from "./scope.ts";

/** Objects of the language itself. Looking at them does nothing, and neither do these calls. */
const BUILT_IN = new Set(
  (
    "Array ArrayBuffer BigInt Boolean Date Error EvalError Function Infinity Intl JSON Map Math NaN Number Object " +
    "Promise RangeError ReferenceError Reflect RegExp Set String Symbol SyntaxError TypeError URIError Uint8Array " +
    "WeakMap WeakSet globalThis undefined"
  ).split(" "),
);
const CLASSES = new Set(
  "Array Error EvalError Map Object Promise RangeError Set SyntaxError TypeError".split(" "),
);
/** These only make something new. */
const EMPTY = new Set(["Map", "Set", "WeakMap", "WeakSet", "Object", "Array", "Error"]);
const CALLS = new Set(["Symbol", "Symbol.for", "String", "Number", "Boolean", "BigInt.asIntN"]);

/** What a statement does when it runs. */
export type Effect =
  | "none"
  | "some"
  /** It only changes this variable, as in Fire.prototype.burn = ... Without Fire, nobody would notice. */
  | Variable;

export class Purity {
  readonly #module: Module;
  readonly #globals: ReadonlySet<Identifier>;
  /** Has this name already got its value when the statement runs? If not, using it is an error. */
  readonly #isReady: (name: string, item: number) => boolean;
  #item = 0;
  /** In const a = 1, b = a, these are the names that already have their value: a. */
  readonly #early = new Set<string>();

  constructor(module: Module, isReady: (name: string, item: number) => boolean) {
    this.#module = module;
    this.#globals = new Set([...module.names.globals.values()].flat().map(({ node }) => node));
    this.#isReady = isReady;
  }

  effectOf(statement: Statement | ModuleItem, item: number): Effect {
    this.#item = item;
    this.#early.clear();
    switch (statement.type) {
      case "FunctionDeclaration":
      case "EmptyStatement":
      case "ImportDeclaration":
      case "ExportAllDeclaration":
        return "none";
      case "ClassDeclaration":
        return this.#class(statement) ? "none" : "some";
      case "VariableDeclaration": {
        const { declarations } = statement;
        for (const { id, init } of declarations) {
          if (id.type !== "Identifier" || !this.#maybe(init)) return "some"; // { a } = b could call a getter
          this.#early.add(id.name);
        }
        return "none";
      }
      case "ExportNamedDeclaration":
        return statement.declaration ? this.effectOf(statement.declaration, item) : "none";
      case "ExportDefaultDeclaration": {
        const { declaration } = statement;
        if (declaration.type === "FunctionDeclaration" || declaration.type === "ClassDeclaration") {
          return this.effectOf(declaration, item);
        }
        return this.#is(declaration) ? "none" : "some";
      }
      case "ExpressionStatement":
        if (this.#is(statement.expression)) return "none";
        return this.#changesOnly(statement.expression) ?? "some";
      default:
        return "some";
    }
  }

  #maybe(node: Expression | null): boolean {
    return node === null || this.#is(node);
  }

  /** Can this expression run without anybody noticing? */
  #is(node: Expression | SpreadElement): boolean {
    switch (node.type) {
      case "Literal":
      case "FunctionExpression":
      case "ArrowFunctionExpression":
      case "ThisExpression":
      case "MetaProperty":
        return true;
      case "Identifier":
        return this.#globals.has(node)
          ? BUILT_IN.has(node.name)
          : this.#early.has(node.name) || this.#isReady(node.name, this.#item);
      case "TemplateLiteral":
        return node.expressions.every((inner) => this.#isPrimitive(inner));
      case "ArrayExpression":
        return node.elements.every((element) => element === null || this.#is(element));
      case "ObjectExpression":
        return node.properties.every(
          (property) =>
            property.type === "Property" &&
            (!property.computed || this.#isKey(property.key)) &&
            this.#is(property.value as Expression),
        );
      case "ClassExpression":
        return this.#class(node);
      case "UnaryExpression":
        if (node.operator === "typeof" && node.argument.type === "Identifier") {
          return this.#globals.has(node.argument) || this.#is(node.argument);
        }
        if (["typeof", "!", "void"].includes(node.operator)) return this.#is(node.argument);
        return this.#isPrimitive(node);
      case "BinaryExpression":
        if (node.operator !== "===" && node.operator !== "!==") return this.#isPrimitive(node);
        return this.#is(node.left as Expression) && this.#is(node.right);
      case "LogicalExpression":
        return this.#is(node.left) && this.#is(node.right);
      case "ConditionalExpression":
        return this.#is(node.test) && this.#is(node.consequent) && this.#is(node.alternate);
      case "SequenceExpression":
        return node.expressions.every((inner) => this.#is(inner));
      case "MemberExpression":
        return this.#builtIn(node) !== null;
      case "CallExpression":
      case "NewExpression":
        return this.#call(node);
      default:
        return false;
    }
  }

  /** Is it a number, a text or the like for sure? Then + and \${ } can't call anybody's toString. */
  #isPrimitive(node: Node): boolean {
    switch (node.type) {
      case "Literal":
        return !node.regex && node.bigint === undefined;
      case "TemplateLiteral":
        return this.#is(node);
      case "UnaryExpression":
        if (["typeof", "!", "void"].includes(node.operator)) return this.#is(node);
        return ["-", "+", "~"].includes(node.operator) && this.#isPrimitive(node.argument);
      case "BinaryExpression":
        if (["in", "instanceof"].includes(node.operator)) return false;
        if (node.operator === "===" || node.operator === "!==") return this.#is(node);
        return this.#isPrimitive(node.left) && this.#isPrimitive(node.right);
      case "MemberExpression":
        return /^(Math|Number)\.[A-Z]/.test(this.#builtIn(node) ?? "");
      case "CallExpression":
        return (
          this.#is(node) && /^(Math\.\w+|String|Number)$/.test(this.#builtIn(node.callee as Expression) ?? "")
        );
      default:
        return false;
    }
  }

  #isKey(node: Node): boolean {
    if (this.#isPrimitive(node)) return true;
    return node.type === "MemberExpression" && /^Symbol\.\w+$/.test(this.#builtIn(node) ?? "");
  }

  /** "Math.PI" for Math.PI, if Math is really the one of the language. */
  #builtIn(node: Expression): string | null {
    if (node.type === "Identifier")
      return this.#globals.has(node) && BUILT_IN.has(node.name) ? node.name : null;
    if (node.type !== "MemberExpression" || node.computed || node.property.type !== "Identifier") return null;
    if (node.object.type === "Super" || node.optional) return null;
    const object = this.#builtIn(node.object);
    // Map.prototype.size is an error, since that getter wants a real map. These four have no such traps.
    const isSafe = object !== null && /^(\w+|(Object|Array|Function|String)\.prototype)$/.test(object);
    return isSafe && object !== "globalThis" ? `${object}.${node.property.name}` : null;
  }

  #call(node: Extract<Expression, { type: "CallExpression" | "NewExpression" }>): boolean {
    if (!node.arguments.every((argument) => this.#is(argument))) return false;
    // People and tools can promise it with a comment.
    if (/[@#]__PURE__\s*\*\/\s*$/.test(this.#module.text.slice(Math.max(0, node.start - 40), node.start))) {
      return true;
    }
    if (node.callee.type === "Super") return false;
    const name = this.#builtIn(node.callee);
    if (name === null) return false;
    if (node.type === "NewExpression") return EMPTY.has(name) && node.arguments.length === 0;
    if (name === "Object.freeze") return node.arguments[0]?.type === "ObjectExpression";
    if (name === "Object.create")
      return node.arguments.length === 1 && this.#isPrimitive(node.arguments[0] as Node);
    return (CALLS.has(name) || name.startsWith("Math.")) && node.arguments.every((a) => this.#isPrimitive(a));
  }

  #class(node: ClassDeclaration | ClassExpression): boolean {
    return (
      this.#parent(node.superClass) &&
      node.body.body.every((member) => {
        if (member.type === "StaticBlock") return false;
        if (member.computed && !this.#isKey(member.key)) return false;
        return member.type === "MethodDefinition" || !member.static || this.#maybe(member.value);
      })
    );
  }

  /** extends is an error if there's no class behind it. */
  #parent(node: Expression | null): boolean {
    if (node === null) return true;
    if (node.type !== "Identifier" || !this.#is(node)) return false;
    if (this.#globals.has(node)) return CLASSES.has(node.name);
    return this.#module.names.top.names.get(node.name)?.kind === "class";
  }

  /** For Fire.x = 1 and Fire.prototype.x = 1, that's Fire. */
  #changesOnly(node: Expression): Variable | null {
    if (node.type !== "AssignmentExpression" || node.operator !== "=" || !this.#is(node.right)) return null;
    const { left } = node;
    if (left.type !== "MemberExpression" || left.computed || left.property.type !== "Identifier") return null;
    if (["__proto__", "prototype"].includes(left.property.name)) return null;
    let { object } = left;
    if (object.type === "MemberExpression" && !object.computed && object.property.type === "Identifier") {
      if (object.property.name !== "prototype") return null;
      ({ object } = object);
    }
    if (object.type !== "Identifier" || !this.#is(object)) return null;
    const variable = this.#module.names.top.names.get(object.name);
    return variable && this.#isSimple(variable) ? variable : null;
  }

  /** A function, or a class without anything that would run when a property gets a value. */
  #isSimple(variable: Variable): boolean {
    if (variable.references.some(({ writes }) => writes)) return false;
    if (variable.kind === "function") return true;
    if (variable.kind !== "class") return false;
    const item = this.#module.program.body[variable.declared[0]?.item ?? -1];
    const node = item && "declaration" in item ? item.declaration : item;
    if (node?.type !== "ClassDeclaration" || node.superClass) return false;
    return !node.body.body.some(
      ({ type, ...member }) => type === "StaticBlock" || ("kind" in member && member.kind === "set"),
    );
  }
}
```
:::

:::solution src/core/shake.ts
```ts
/** Decides which statements are needed. It starts with nothing, and adds what has to be there. */
import type { Graph, Target } from "./graph.ts";
import { getOr, type Linker, type Use } from "./link.ts";
import type { Module } from "./module.ts";
import { Purity } from "./pure.ts";
import { Variable } from "./scope.ts";

/** The needed statements of each module, by their index. */
export type Kept = ReadonlyMap<Module, ReadonlySet<number>>;

export function shake(graph: Graph, linker: Linker): Kept {
  const usesOf = new Map<Module, Map<number, Use[]>>();
  for (const use of linker.uses) {
    const items = getOr(usesOf, use.module, () => new Map<number, Use[]>());
    getOr(items, use.reference.item, (): Use[] => []).push(use);
  }
  const position = new Map(graph.order.map((module, i) => [module, i]));
  const kept = new Map(graph.order.map((module) => [module, new Set<number>()]));
  const active = new Set<Module>();
  const effects = new Map<Module, (readonly [number, "some" | Variable])[]>();
  /** Statements that change a variable, and are only needed if the variable is. */
  const changes = new Map<Variable, (readonly [Module, number])[]>();
  const seen = new Set<Variable | Module>();
  const waiting: (() => void)[] = [];

  /** Is there a value behind a name when this statement runs? In a circle of modules, maybe not. */
  const isReady = (module: Module, name: string, item: number): boolean => {
    const variable = module.names.top.names.get(name);
    if (!variable) return false;
    const wish = module.imports.get(variable);
    const target: Target = wish ? graph.follow(module, wish) : { kind: "variable", module, variable };
    if (target.kind !== "variable" || ["function", "var"].includes(target.variable.kind)) return true;
    if (target.module !== module) return (position.get(target.module) ?? 0) < (position.get(module) ?? 0);
    return target.variable.declared.every((place) => place.item < item);
  };

  const keep = (module: Module, item: number): void => {
    const items = kept.get(module);
    if (!items || items.has(item)) return;
    items.add(item);
    activate(module);
    for (const { target } of usesOf.get(module)?.get(item) ?? []) need(target);
  };

  /** The module runs, so everything in it that somebody could notice has to stay. */
  const activate = (module: Module): void => {
    if (active.has(module)) return;
    active.add(module);
    waiting.push(() => {
      for (const other of graph.needs(module)) if (graph.hasEffects(other)) activate(other);
      for (const [item, effect] of effects.get(module) ?? []) if (effect === "some") keep(module, item);
    });
  };

  const need = (target: Target): void => {
    if (target.kind === "external") return;
    const what = target.kind === "variable" ? target.variable : target.module;
    if (seen.has(what)) return;
    seen.add(what);
    // Not right away but later, or else a long chain of functions could be too deep for the stack.
    waiting.push(() => {
      if (what instanceof Variable) {
        for (const item of itemsOf(target.module, what)) keep(target.module, item);
        for (const [module, item] of changes.get(what) ?? []) keep(module, item);
      } else for (const inside of graph.exportsOf(what).values()) need(inside);
    });
  };

  for (const module of graph.order) {
    const purity = new Purity(module, (name, item) => isReady(module, name, item));
    for (const [item, statement] of module.program.body.entries()) {
      const effect = purity.effectOf(statement, item);
      if (effect === "some") getOr(effects, module, () => []).push([item, effect]);
      else if (effect !== "none") getOr(changes, effect, () => []).push([module, item]);
    }
  }
  activate(graph.entry);
  for (const target of graph.exportsOf(graph.entry).values()) need(target);
  for (let work = waiting.pop(); work; work = waiting.pop()) work();
  return kept;
}

/** The statements that create a variable. */
function itemsOf(module: Module, variable: Variable): number[] {
  if (variable.kind !== "default") return variable.declared.map(({ item }) => item);
  return [module.program.body.findIndex(({ type }) => type === "ExportDefaultDeclaration")];
}

export const keepAll = (graph: Graph): Kept =>
  new Map(graph.order.map((module) => [module, new Set(module.program.body.keys())]));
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
  --external NAME         leave a package out (can be repeated)
  --keep-all              also write what nobody uses`;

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
    "keep-all": { type: "boolean" },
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
  const text = textOf(bundle(graph, { keepAll: values["keep-all"] ?? false }));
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

:::solution lab/show.ts
```ts
/** One random program, and its bundle: node lab/show.ts SEED */
import { bundle, textOf } from "../src/core/bundle.ts";
import { graphOf } from "../test/memory.ts";
import { randomProgram } from "../test/random.ts";

const files = randomProgram(Number(process.argv[2]));
for (const [name, text] of Object.entries(files)) console.log(`// --- ${name}\n${text}`);
console.log(`// --- the bundle\n${textOf(bundle(await graphOf(files)))}`);
```
:::

:::solution lab/size.ts
```ts
/** The same programs, packed by three bundlers: how big, how fast, and does it still run? */
import { execFileSync } from "node:child_process";
import { globSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { build } from "esbuild";
import { rollup } from "rollup";
import { bundle, textOf } from "../src/core/bundle.ts";
import { readGraph } from "../src/core/graph.ts";
import { Disk } from "../src/resolve.ts";

const disk = new Disk(process.cwd());
const bundlers: Record<string, (file: string) => Promise<string>> = {
  everything: async (file) => textOf(bundle(await readGraph(file, disk), { keepAll: true })),
  smeltpack: async (file) => textOf(bundle(await readGraph(file, new Disk(process.cwd())))),
  rollup: async (file) => {
    const resolveId = async (id: string, from?: string) => {
      const found = await disk.resolve(id, from ?? file);
      return { ...found, moduleSideEffects: found.external || (await disk.hasEffects(found.id)) };
    };
    const result = await rollup({ input: file, plugins: [{ name: "disk", resolveId }], logLevel: "silent" });
    const { output } = await result.generate({ format: "es" });
    return output[0].code;
  },
  esbuild: async (file) => {
    const options = { bundle: true, format: "esm", platform: "node", write: false } as const;
    const { outputFiles } = await build({ entryPoints: [file], ...options });
    return outputFiles[0]?.text ?? "";
  },
};
/** Without comments and spaces, since each one formats in its own way. */
const { transform } = await import("esbuild");
const small = async (text: string) =>
  (await transform(text, { minifyWhitespace: true, legalComments: "none" })).code.length;

const out = join(import.meta.dirname, "out");
mkdirSync(out, { recursive: true });
for (const file of globSync(join(import.meta.dirname, "size/*.js")).sort()) {
  const expected = execFileSync("node", [file], { encoding: "utf8" });
  console.log(basename(file));
  for (const [name, run] of Object.entries(bundlers)) {
    const start = performance.now();
    const text = await run(resolve(file));
    const ms = performance.now() - start;
    writeFileSync(join(out, "bundle.mjs"), text);
    const works = execFileSync("node", [join(out, "bundle.mjs")], { encoding: "utf8" }) === expected;
    const size = `${((await small(text)) / 1000).toFixed(1)} kB`;
    console.log(
      `  ${name.padEnd(11)}${size.padStart(9)}${`${ms.toFixed(0)} ms`.padStart(9)}  ${works ? "works" : "BROKEN"}`,
    );
  }
}
rmSync(out, { recursive: true });
```
:::

:::solution lab/size/d3.js
```js
import { scaleLinear, max } from "d3";
const data = [3, 8, 5];
const scale = scaleLinear([0, max(data)], [0, 100]);
console.log(data.map(scale), scale.ticks(4));
```
:::

:::solution lab/size/date-fns.js
```js
import { addDays, format } from "date-fns";
console.log(format(addDays(new Date(2026, 1, 27), 3), "yyyy-MM-dd"));
```
:::

:::solution lab/size/lodash.js
```js
import { round } from "lodash-es";
console.log(round(3.14159, 2));
```
:::

:::solution lab/size/zod-mini.js
```js
import * as z from "zod/mini";
const user = z.object({ name: z.string(), age: z.number() });
console.log(user.parse({ name: "Ada", age: 36 }));
```
:::

:::solution lab/size/zod.js
```js
import { z } from "zod";
const user = z.object({ name: z.string(), age: z.number().min(0) });
console.log(user.parse({ name: "Ada", age: 36 }));
```
:::

:::solution lab/liar/last.js
```js
Array.prototype.last = function () {
  return this.at(-1);
};
```
:::

:::solution lab/liar/main.js
```js
import "./last.js";

console.log([1, 2, 3].last());
```
:::

:::solution lab/liar/package.json
```json
{
  "type": "module",
  "sideEffects": false
}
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
    hasEffects: (id) => Promise.resolve(!id.startsWith("quiet")),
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

:::solution test/shake.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { bundle, textOf } from "../src/core/bundle.ts";
import { graphOf, type Files } from "./memory.ts";

/** The code without the names of the files. */
const pack = async (files: Files): Promise<string[]> => {
  const text = textOf(bundle(await graphOf(files)));
  return text.split("\n").filter((line) => line !== "" && !line.startsWith("//"));
};
/** What's left of a module if only x is used. */
const left = (text: string): Promise<string[]> =>
  pack({ "main.js": 'import { x } from "./a.js"; x();', "a.js": `export function x() {}\n${text}` });
const NOTHING = ["function x() {}", "x();"];

test("only what's used stays, and what that uses", async () => {
  const lines = await pack({
    "main.js": 'import { a } from "./a.js"; console.log(a());',
    "a.js":
      'import { b, c } from "./b.js";\nexport const a = () => b();\nexport const unused = () => c();\nconst d = 1;',
    "b.js": "export const b = () => 1;\nexport const c = () => 2;",
  });
  assert.deepEqual(lines, ["const b = () => 1;", "const a = () => b();", "console.log(a());"]);
});

test("these can go", async () => {
  for (const text of [
    "const a = 1, b = [a, { a }], c = (() => { throw a; });",
    "const a = Math.PI * 2, b = `${a === 1}`, c = -Math.sqrt(2);",
    "const has = Object.prototype.hasOwnProperty;",
    "const a = typeof window !== 'undefined' ? 1 : 2;",
    "class A { b = c(); static d = 1; get [Symbol.iterator]() {} } class B extends A {} class C extends Error {}",
    "const all = new Map(), none = Object.create(null), id = Symbol('id');",
    "const a = /* @__PURE__ */ make(), b = /*#__PURE__*/ new Thing({ a: 1 });",
    "function Old() {} Old.prototype.go = function () {}; Old.version = 2;",
    "class A {} A.prototype.go = 1; export { A };",
    '"use strict"; ;',
  ]) {
    assert.deepEqual(await left(text), NOTHING, text);
  }
});

test("these have to stay, since somebody could notice", async () => {
  for (const text of [
    "call();",
    "const a = missing;",
    "const a = window.name;",
    "const a = {}.b.c;",
    "const { a } = {};",
    "const a = `${{}}`;",
    "const a = {} + 1;",
    "const a = 1n + 1;",
    "const a = /* @__PURE__ */ make(call());",
    "const a = b; const b = 1;",
    "class A { static { call(); } }",
    "class A { static b = call(); }",
    "class A extends call() {}",
    "class A { static set b(c) { call(); } } A.b = 1;",
    "const Math = { get PI() { call(); } }; const a = Math.PI;",
    "const a = Map.prototype.size;",
    "for (const a of []) {}",
    "const a = {}; a.b = 1;",
  ]) {
    const lines = await left(text);
    assert.ok(lines.length > NOTHING.length, `${text} became ${lines.join("\n")}`);
  }
});

test("a change to something needed is needed too", async () => {
  const lines = await pack({
    "main.js": 'import { A } from "./a.js"; new A().go();',
    "a.js":
      "export function A() {}\nA.prototype.go = () => help();\nfunction help() {}\nfunction B() {}\nB.go = 1;",
  });
  assert.deepEqual(lines, [
    "function A() {}",
    "A.prototype.go = () => help();",
    "function help() {}",
    "new A().go();",
  ]);
});

test("a package that promises to have no side effects isn't loaded for nothing", async () => {
  const files = {
    "main.js": 'import { a } from "./quiet.js"; import "./loud.js"; a();',
    "quiet.js": 'import "./loud2.js"; export { a } from "./quiet-a.js"; note("quiet");',
    "quiet-a.js": 'export function a() {} note("a");',
    "loud.js": 'note("loud");',
    "loud2.js": 'note("loud2");',
  };
  // quiet.js only passes a on, so it isn't needed itself, and neither is what it loads.
  assert.deepEqual(await pack(files), ["function a() {}", 'note("a");', 'note("loud");', "a();"]);
});

test("an object for a module keeps all of the module", async () => {
  const lines = await pack({
    "main.js": 'import * as a from "./a.js"; console.log(a);',
    "a.js": "export const b = 1, c = 2;\nexport const d = 3;\nconst e = 4;",
  });
  assert.ok(lines.includes("const d = 3;"));
  assert.ok(!lines.includes("const e = 4;"));
});
```
:::

## Self-check

> [!CHECK]
> - Why do we start with nothing, and not with everything?
> - Which mistake is worse: keeping too much, or leaving out too much?
> - Why can't `const a = window.name` simply go?
> - Who's to blame when `"sideEffects": false` is wrong?

## Checkpoint

The bundle is right, and it's small. But if something goes wrong in it, the error points into a file that nobody has written. Next: [F3.6: The way back](/tracks/javascript-full-scale/f3-6-the-way-back).

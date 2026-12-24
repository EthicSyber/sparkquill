---
title: "F3.2: Grow a tree"
group: "Level 3: Engine (smeltpack)"
summary: Write a parser for all of modern JavaScript by hand - precedence in ten lines, arrow functions that you only recognise at the end, and the same trees as acorn for 5,297 files.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

```text
$ node src/main.ts tree lab/demo.js
Program                                const area = 2 + 3 * 4;
  VariableDeclaration                  const area = 2 + 3 * 4;
    VariableDeclarator                 area = 2 + 3 * 4
      Identifier                       area
      BinaryExpression                 2 + 3 * 4
        Literal                        2
        BinaryExpression               3 * 4
          Literal                      3
          Literal                      4
  IfStatement                          if (area) /[/]/.test(area);
    Identifier                         area
    ExpressionStatement                /[/]/.test(area);
      CallExpression                   /[/]/.test(area)
...
```

`3 * 4` is one thing, and it's the right side of `+`. And the regular expression after `if (area)` is recognised, although it follows a `)`.

## What you'll learn

- **Recursive descent**: a parser that looks like the grammar
- **Precedence** with one number per operator
- What to do when you only find out at the end what something was
- A type for each kind of node, so that the compiler knows the grammar too
- To say honestly what your parser does *not* check

## Step 1: the shape of the tree

There's a standard for such trees, [ESTree](https://github.com/estree/estree). ESLint, Prettier and Rollup all work with it. We use it as well, for a simple reason: then we can compare ours with others.

In TypeScript, it's a **union**: a node is one of about seventy kinds, and `type` says which one.

```ts
interface At {
  readonly start: number;
  readonly end: number;
}
type Is<Type extends string, Fields = object> = At & { readonly type: Type } & Readonly<Fields>;

export type Identifier = Is<"Identifier", { name: string }>;
export type PrivateIdentifier = Is<"PrivateIdentifier", { name: string }>;
```

`start` and `end` are places in the text. We'll need them again and again: a bundler doesn't print a tree, it takes pieces of the original text.

When you write `if (node.type === "IfStatement")`, the compiler knows from there on that there's a `node.test`. Forget a case, or write `node.condition`, and it won't compile.

## Step 2: one method for each rule

The specification says: a `while` statement is the word `while`, an expression in parentheses, and a statement. The parser says the same:

```ts
case "while": {
  this.#next();
  const test = this.#inParens();
  return this.#node("WhileStatement", start, { test, body: this.#body() });
}
```

`#body` calls `#statement` again, and so a `while` can have a `while` in it. That's all there is to "recursive descent". There's one method for each thing, and they call each other in the way in which the things can contain each other. The whole parser has about 70 methods, and most of them are short.

At every place, one look at the next word is enough to decide where to go, with a few exceptions. The most famous one comes in step 4.

And now `/` isn't a guess any more. When a **value** has to come and there's a `/`, then it's a regular expression:

```ts
if (value.startsWith("/")) {
  this.#now = lexRegex(this.#text, start);
  return this.#regex();
}
```

Everywhere else, it's a division. The lexer didn't need to become any smarter. Somebody who knows is asking now.

## Step 3: what holds tighter?

`a + b * c` is `a + (b * c)`. There are 12 levels in JavaScript, from `??` up to `**`. You could write a method for each level. But one number per operator does it as well:

```ts
/** Everything with an operator in the middle that holds tighter than what's to the left of it. */
#binary(start: number, power: number): Expression {
  let left: Expression | PrivateIdentifier;
  if (this.#now.kind === "private") {
    const { value } = this.#next();
    left = this.#node("PrivateIdentifier", start, { name: value });
    if (!this.#is("in")) this.#unexpected('"in"');
  } else left = this.#unary();
  if (left.type === "ArrowFunctionExpression" && this.#parens.end !== this.#lastEnd) return left;
  let mixed = "";
  for (;;) {
    const { value: operator, kind, escaped } = this.#now;
    const own = kind === "punctuator" || (kind === "name" && !escaped) ? POWER.get(operator) : undefined;
    if (own === undefined || own <= power || (operator === "in" && this.#noIn)) return left as Expression;
    this.#checkValue();
    const { start: at } = this.#now;
    this.#next();
    const rightStart = this.#now.start;
    // ** starts on the right: 2 ** 3 ** 2 is 2 ** 9
    const right = this.#binary(rightStart, operator === "**" ? own - 1 : own);
    this.#checkValue();
    if (operator === "??" || operator === "||" || operator === "&&") {
      const isBare = right.type === "LogicalExpression" && this.#parens.end !== this.#lastEnd;
      const both = [mixed, operator, isBare ? right.operator : ""];
      if (both.includes("??") && both.some((o) => o === "||" || o === "&&")) {
        throw new CodeError("?? can't be mixed with || and && without parentheses", at);
      }
      mixed = operator;
      left = this.#node("LogicalExpression", start, { operator, left: left as Expression, right });
    } else left = this.#node("BinaryExpression", start, { operator, left, right });
  }
}
```

Read `#binary(start, power)` as: "give me a value, together with everything that holds **tighter** than `power`".

For `a + b * c`, it goes like this. We read `a`, and then there's `+`, with the power 10. For the right side, we call ourselves with 10. This inner call reads `b` and sees `*`. That's 11, which is tighter, so it takes `* c` as well and returns `b * c`. If there were a `-` instead of the `*`, with the power 10, then the inner call would stop at `b`, and the `-` would belong to us. So `a - b - c` becomes `(a - b) - c`, as it should.

For `**`, it's the other way round: `2 ** 3 ** 2` is `2 ** 9`. One smaller number, `own - 1`, and the inner call takes operators of the same level too.

The language has two traps closed on purpose. `-1 ** 2` and `a ?? b || c` are errors, because too many people would read them wrongly:

```text
bad.js:2:13: ?? can't be mixed with || and && without parentheses

  const b = a ?? 2 || 3;
              ^
```

## Break it: you only know at the end

```js
(a, b)
(a, b) => a + b
```

Up to the `)`, these two are the same. The first one is an expression, and the second one starts with parameters. You find out when the `=>` comes, and that can be a thousand lines further on. There's a version with `=` too:

```js
[a, b.c] = d
({ a = 1 } = d)
```

The list in the first line is a target. And `{ a = 1 }` in the second line isn't even allowed as an object.

The obvious solution is to **try**: read it as parameters, and if that fails, go back and read it as an expression. It works, until somebody has parentheses in parentheses. Each level tries both ways, and in each of those the next level does the same. 25 levels are 33 million attempts. Generated code has such things.

So we read it **once**, as a value, and change it afterwards when we find out that it was a target:

```ts
/** [a, b] = c starts like a list. When the = comes, what we've read as values becomes a pattern. */
#toPattern(node: Expression | SpreadElement | Pattern, onlyNames = false): Pattern {
  const { start, end } = node;
  switch (node.type) {
    case "ObjectExpression": {
      const properties = node.properties.map((property, i) => {
        if (property.type === "SpreadElement") {
          if (i !== node.properties.length - 1) throw new CodeError("the rest comes last", property.start);
          const argument = this.#simpleTarget(property.argument, onlyNames);
          return { type: "RestElement", start: property.start, end: property.end, argument } as const;
        }
        if (property.method || property.kind !== "init") {
          throw new CodeError("a pattern can't have a method", property.start);
        }
        return { ...property, value: this.#toPattern(property.value, onlyNames) };
      });
      this.#onlyPattern = -1;
      return { type: "ObjectPattern", start, end, properties };
    }
    case "ArrayExpression": {
      const elements = node.elements.map((element, i) => {
        if (element?.type === "SpreadElement" && i !== node.elements.length - 1) {
          throw new CodeError("the rest comes last", element.start);
        }
        return element && this.#toPattern(element, onlyNames);
      });
      this.#onlyPattern = -1;
      return { type: "ArrayPattern", start, end, elements };
    }
    case "SpreadElement":
      return { type: "RestElement", start, end, argument: this.#toPattern(node.argument, onlyNames) };
    case "AssignmentExpression":
      if (node.operator !== "=") throw new CodeError("only = is allowed in a pattern", start);
      return { type: "AssignmentPattern", start, end, left: node.left as Pattern, right: node.right };
    case "AssignmentPattern":
    case "ObjectPattern":
    case "ArrayPattern":
    case "RestElement":
      return node;
    default:
      return this.#simpleTarget(node, onlyNames);
  }
}
```

This also explains `#onlyPattern`. When we see `{ a = 1 }`, we don't complain at once. We only remember the place. If the thing becomes a pattern, it's forgotten. If it turns out to be a value, that's the place for the error.

## Step 4: where a statement ends

You may leave out semicolons in JavaScript, and the rule is shorter than its reputation:

```ts
/** A semicolon, or a place where it may be left out. */
#semicolon(): void {
  if (this.#eat(";") || this.#is("}") || this.#now.kind === "end" || this.#now.newLine) return;
  this.#unexpected('";" or a new line');
}
```

If the statement can't go on, then a new line, a `}` or the end of the file is as good as a semicolon. **But only if it can't go on.** In

```js
const a = b
(c || d).run()
```

there's no end after `b`, because `b (c || d)` is a perfectly good call. This will come back to us in F3.4, when we put files together.

## Step 5: is it right?

The same idea as in the last lesson, but now with whole trees. `difference` goes through both of them and returns the path to the first place where they differ:

```ts
/** The path to the first place where two trees differ. Much faster than deepEqual, and easier to read. */
function difference(ours: unknown, theirs: unknown, path = "Program"): string | null {
  if (ours instanceof RegExp) return String(ours) === String(theirs) ? null : path;
  if (typeof ours !== "object" || typeof theirs !== "object" || ours === null || theirs === null) {
    return Object.is(ours, theirs) ? null : `${path}: ${String(ours)} instead of ${String(theirs)}`;
  }
  const [a, b] = [ours as Record<string, unknown>, theirs as Record<string, unknown>];
  for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
    const found = difference(a[key], b[key], `${path}.${key}`);
    if (found !== null) return found;
  }
  return null;
}
```

There's another source of hard cases: **Test262**, the official tests for JavaScript. A part of them is made for parsers, with programs that no human would write.

```text
5,297 files of real packages:   5,297 trees are the same
1,785 strange programs:         1,785 trees are the same
```

And how fast is it? With the 1.4 MB of three.js:

```text
$ node lab/speed.ts three.core.js
smeltpack  first 96 ms, best 45.6 ms, 33 MB/s
acorn      first 113 ms, best 40.8 ms, 37 MB/s
```

About the same as acorn. The first time is always slower, since Node only makes code fast that has already run a few times.

## Step 6: what it doesn't do

Those were programs that are right. What about wrong ones? Test262 has these too, in two folders:

```text
$ node lab/lenient.ts
fail {
  'both take it': 9,
  'both refuse it': 696,
  'only acorn takes it': 1,
  'only we take it': 25
}
early {
  'both take it': 1,
  'both refuse it': 255,
  'only acorn takes it': 0,
  'only we take it': 412
}
```

We take 437 programs that acorn refuses. For example `break` outside of a loop, `((a)) => 0`, or two variables with the same name.

Is that bad? It depends on what the parser is for. If you write an engine that runs code, then every one of them is a bug. We write a bundler, and such a program **doesn't run anyway**: Node will refuse the bundle, just as it would've refused the original. What's important is that we never read a *right* program in a wrong way. "Declared twice" is an exception, since it matters for us. It comes in the next lesson.

So this isn't "a JavaScript parser". It's a parser that understands everything that's right, and finds *most* of what's wrong. Write such a sentence into the README of your parser. Otherwise somebody will use it for the other thing.

> [!NOTE]
> The one program that only acorn takes is `var 𫠞_ = 12`. The letter isn't in the list of the Unicode version that my Node has, and it seems to be in acorn's. We ask Node, so we're always as up to date as the Node that runs us.

## Practice

**1.** Write a small linter: find every `==` and `!=`, except for `a == null`, which is often used on purpose. `"x == y"` in a string must not be found.

:::hint
`children(node)` in `src/core/walk.ts` gives you the nodes below a node. You need a function that calls itself, and an `if`.
:::

:::solution
```ts
/** Finds == and !=, except the useful a == null. */
export function* looseComparisons(node: Node, text: string): Generator<string> {
  if (node.type === "BinaryExpression" && (node.operator === "==" || node.operator === "!=")) {
    const isNull = node.right.type === "Literal" && node.right.raw === "null";
    if (!isNull) {
      const { line } = placeOf(text, node.start);
      yield `line ${line}: ${text.slice(node.start, node.end)}`;
    }
  }
  for (const child of children(node)) yield* looseComparisons(child, text);
}
```

That's 12 lines, and it's never fooled by a string or a comment. With `grep`, you'd never get there.
:::

**2.** `(a, b) => a` in a deep nest costs nothing extra, as we read everything once. But is there something else that a deeply nested program can do to our parser? Try `"[".repeat(100_000)`.

:::answer
`RangeError: Maximum call stack size exceeded`. Each `[` is another call of the same methods, and the stack has a limit. With us, it ends somewhere between 500 and 700 levels. acorn stops at 749, with the better message "Not enough stack space to parse input". For a bundler that reads your own code, that's fine. In a service that parses the code of strangers, you'd catch the error and answer with "too deep".
:::

**3.** Why does `#class` read what comes after `extends` with `#leftSide`, and not with `#expression`?

:::answer
`class A extends b, c {}` isn't allowed, and `extends a + b` isn't either. The grammar says that there has to be a "left-hand side expression", such as `a`, `a.b` or `mixin(a)`. With `#expression`, `class A extends B {}` would still work, but we'd take wrong programs. It's also the kind of detail for which you look into the specification.
:::

## The files

`words.ts` is gone, and so are `lab/demo.js` and `lab/one-regex.js` from the last lesson. The parser is long. Read it from the top to the bottom, it goes from the large things to the small ones.

:::solution src/core/ast.ts
```ts
/** The tree of a program, in the form that all tools for JavaScript share: https://github.com/estree/estree */
interface At {
  readonly start: number;
  readonly end: number;
}
type Is<Type extends string, Fields = object> = At & { readonly type: Type } & Readonly<Fields>;

export type Identifier = Is<"Identifier", { name: string }>;
export type PrivateIdentifier = Is<"PrivateIdentifier", { name: string }>;
export type Literal = Is<
  "Literal",
  {
    value: string | number | boolean | null | bigint | RegExp;
    raw: string;
    regex?: { readonly pattern: string; readonly flags: string };
    bigint?: string;
  }
>;
export type TemplateElement = Is<
  "TemplateElement",
  { value: { readonly raw: string; readonly cooked: string | null }; tail: boolean }
>;
export type TemplateLiteral = Is<"TemplateLiteral", { expressions: Expression[]; quasis: TemplateElement[] }>;
export type SpreadElement = Is<"SpreadElement", { argument: Expression }>;

export type Property = Is<
  "Property",
  {
    method: boolean;
    shorthand: boolean;
    computed: boolean;
    kind: "init" | "get" | "set";
    key: Expression;
    value: Expression | Pattern;
  }
>;

interface FunctionParts {
  readonly generator: boolean;
  readonly async: boolean;
  readonly params: Pattern[];
}
export type FunctionExpression = Is<
  "FunctionExpression",
  FunctionParts & { id: Identifier | null; expression: false; body: BlockStatement }
>;
export type ArrowFunction = Is<
  "ArrowFunctionExpression",
  FunctionParts & { id: null; expression: boolean; body: BlockStatement | Expression }
>;
export type FunctionDeclaration = Is<
  "FunctionDeclaration",
  FunctionParts & { id: Identifier | null; expression: false; body: BlockStatement }
>;

export type MethodDefinition = Is<
  "MethodDefinition",
  {
    static: boolean;
    computed: boolean;
    kind: "constructor" | "method" | "get" | "set";
    key: Expression | PrivateIdentifier;
    value: FunctionExpression;
  }
>;
export type PropertyDefinition = Is<
  "PropertyDefinition",
  { static: boolean; computed: boolean; key: Expression | PrivateIdentifier; value: Expression | null }
>;
export type StaticBlock = Is<"StaticBlock", { body: Statement[] }>;
export type ClassBody = Is<"ClassBody", { body: (MethodDefinition | PropertyDefinition | StaticBlock)[] }>;
interface ClassParts {
  readonly id: Identifier | null;
  readonly superClass: Expression | null;
  readonly body: ClassBody;
}
export type ClassExpression = Is<"ClassExpression", ClassParts>;
export type ClassDeclaration = Is<"ClassDeclaration", ClassParts>;

export type MemberExpression = Is<
  "MemberExpression",
  {
    object: Expression | Super;
    property: Expression | PrivateIdentifier;
    computed: boolean;
    optional: boolean;
  }
>;
export type CallExpression = Is<
  "CallExpression",
  { callee: Expression | Super; arguments: (Expression | SpreadElement)[]; optional: boolean }
>;
export type Super = Is<"Super">;

export type Expression =
  | Identifier
  | Literal
  | TemplateLiteral
  | FunctionExpression
  | ArrowFunction
  | ClassExpression
  | MemberExpression
  | CallExpression
  | Is<"ThisExpression">
  | Is<"ArrayExpression", { elements: (Expression | SpreadElement | null)[] }>
  | Is<"ObjectExpression", { properties: (Property | SpreadElement)[] }>
  | Is<"TaggedTemplateExpression", { tag: Expression; quasi: TemplateLiteral }>
  | Is<"ChainExpression", { expression: Expression }>
  | Is<"NewExpression", { callee: Expression; arguments: (Expression | SpreadElement)[] }>
  | Is<"MetaProperty", { meta: Identifier; property: Identifier }>
  | Is<"ImportExpression", { source: Expression; options: Expression | null }>
  | Is<"UnaryExpression", { operator: string; prefix: true; argument: Expression }>
  | Is<"UpdateExpression", { operator: "++" | "--"; prefix: boolean; argument: Expression }>
  | Is<"BinaryExpression", { operator: string; left: Expression | PrivateIdentifier; right: Expression }>
  | Is<"LogicalExpression", { operator: "&&" | "||" | "??"; left: Expression; right: Expression }>
  | Is<"AssignmentExpression", { operator: string; left: Pattern | Expression; right: Expression }>
  | Is<"ConditionalExpression", { test: Expression; consequent: Expression; alternate: Expression }>
  | Is<"SequenceExpression", { expressions: Expression[] }>
  | Is<"AwaitExpression", { argument: Expression }>
  | Is<"YieldExpression", { argument: Expression | null; delegate: boolean }>;

export type Pattern =
  | Identifier
  | MemberExpression
  | Is<"ObjectPattern", { properties: (Property | RestElement)[] }>
  | Is<"ArrayPattern", { elements: (Pattern | null)[] }>
  | RestElement
  | AssignmentPattern;
export type RestElement = Is<"RestElement", { argument: Pattern }>;
export type AssignmentPattern = Is<"AssignmentPattern", { left: Pattern; right: Expression }>;

export type VariableDeclarator = Is<"VariableDeclarator", { id: Pattern; init: Expression | null }>;
export type VariableDeclaration = Is<
  "VariableDeclaration",
  { kind: "var" | "let" | "const"; declarations: VariableDeclarator[] }
>;
export type BlockStatement = Is<"BlockStatement", { body: Statement[] }>;
export type SwitchCase = Is<"SwitchCase", { test: Expression | null; consequent: Statement[] }>;
export type CatchClause = Is<"CatchClause", { param: Pattern | null; body: BlockStatement }>;
type Head = VariableDeclaration | Pattern;

export type Statement =
  | VariableDeclaration
  | FunctionDeclaration
  | ClassDeclaration
  | BlockStatement
  | Is<"ExpressionStatement", { expression: Expression; directive?: string }>
  | Is<"EmptyStatement">
  | Is<"DebuggerStatement">
  | Is<"IfStatement", { test: Expression; consequent: Statement; alternate: Statement | null }>
  | Is<
      "ForStatement",
      {
        init: VariableDeclaration | Expression | null;
        test: Expression | null;
        update: Expression | null;
        body: Statement;
      }
    >
  | Is<"ForInStatement", { left: Head; right: Expression; body: Statement }>
  | Is<"ForOfStatement", { await: boolean; left: Head; right: Expression; body: Statement }>
  | Is<"WhileStatement", { test: Expression; body: Statement }>
  | Is<"DoWhileStatement", { body: Statement; test: Expression }>
  | Is<"ReturnStatement", { argument: Expression | null }>
  | Is<"ThrowStatement", { argument: Expression }>
  | Is<"BreakStatement", { label: Identifier | null }>
  | Is<"ContinueStatement", { label: Identifier | null }>
  | Is<"LabeledStatement", { label: Identifier; body: Statement }>
  | Is<"SwitchStatement", { discriminant: Expression; cases: SwitchCase[] }>
  | Is<
      "TryStatement",
      { block: BlockStatement; handler: CatchClause | null; finalizer: BlockStatement | null }
    >;

export type ImportAttribute = Is<"ImportAttribute", { key: Identifier | Literal; value: Literal }>;
export type ImportSpecifier =
  | Is<"ImportSpecifier", { imported: Identifier | Literal; local: Identifier }>
  | Is<"ImportDefaultSpecifier", { local: Identifier }>
  | Is<"ImportNamespaceSpecifier", { local: Identifier }>;
export type ExportSpecifier = Is<
  "ExportSpecifier",
  { local: Identifier | Literal; exported: Identifier | Literal }
>;
export type ModuleItem =
  | Is<"ImportDeclaration", { specifiers: ImportSpecifier[]; source: Literal; attributes: ImportAttribute[] }>
  | Is<
      "ExportNamedDeclaration",
      {
        declaration: VariableDeclaration | FunctionDeclaration | ClassDeclaration | null;
        specifiers: ExportSpecifier[];
        source: Literal | null;
        attributes: ImportAttribute[];
      }
    >
  | Is<"ExportDefaultDeclaration", { declaration: FunctionDeclaration | ClassDeclaration | Expression }>
  | Is<
      "ExportAllDeclaration",
      { exported: Identifier | Literal | null; source: Literal; attributes: ImportAttribute[] }
    >;

export type Program = Is<"Program", { sourceType: "module"; body: (Statement | ModuleItem)[] }>;

export type Node =
  | Program
  | ModuleItem
  | Statement
  | Expression
  | Pattern
  | PrivateIdentifier
  | TemplateElement
  | SpreadElement
  | Property
  | MethodDefinition
  | PropertyDefinition
  | StaticBlock
  | ClassBody
  | Super
  | VariableDeclarator
  | SwitchCase
  | CatchClause
  | ImportAttribute
  | ImportSpecifier
  | ExportSpecifier;

export type NodeOf<Type extends Node["type"]> = Extract<Node, { readonly type: Type }>;
```
:::

:::solution src/core/parser.ts
```ts
/** Turns the text of a module into a tree. One method for each thing that the language knows. */
import type {
  ArrowFunction,
  BlockStatement,
  CallExpression,
  ClassBody,
  Expression,
  FunctionExpression,
  Identifier,
  ImportAttribute,
  ImportSpecifier,
  Literal,
  ModuleItem,
  Node,
  NodeOf,
  Pattern,
  PrivateIdentifier,
  Program,
  Property,
  SpreadElement,
  Statement,
  Super,
  TemplateLiteral,
  VariableDeclaration,
} from "./ast.ts";
import { cook, lex, lexRegex, templatePart, type Token } from "./lexer.ts";
import { CodeError } from "./problem.ts";

/** Words that can't be names in a module. */
export const RESERVED = new Set(
  (
    "await break case catch class const continue debugger default delete do else enum export extends false finally " +
    "for function if implements import in instanceof interface let new null package private protected public return " +
    "static super switch this throw true try typeof var void while with yield"
  ).split(" "),
);

/** How tightly an operator holds its two sides together. */
const POWER = new Map(
  [
    ["??"],
    ["||"],
    ["&&"],
    ["|"],
    ["^"],
    ["&"],
    ["==", "!=", "===", "!=="],
    ["<", ">", "<=", ">=", "in", "instanceof"],
    ["<<", ">>", ">>>"],
    ["+", "-"],
    ["*", "/", "%"],
    ["**"],
  ].flatMap((operators, i) => operators.map((operator) => [operator, i + 1] as const)),
);
const ASSIGN = new Set("= += -= *= /= %= **= <<= >>= >>>= &= |= ^= &&= ||= ??=".split(" "));
const BEFORE_VALUE = new Set("+ - ! ~ typeof void delete".split(" "));

export function parse(text: string): Program {
  return new Parser(text).program();
}

class Parser {
  readonly #text: string;
  #now: Token;
  #lastEnd = 0;
  #async = true; // a module may await at the top
  #generator = false;
  #function = false;
  /** In the head of a for loop, "in" belongs to the loop. */
  #noIn = false;
  /** { a = 1 } is only allowed if it turns out to be a pattern. This is the first one that hasn't yet. */
  #onlyPattern = -1;
  /** The last expression in parentheses, since (a, b) => c and (-1) ** 2 depend on them. */
  #parens = { start: -1, end: -1 };

  constructor(text: string) {
    this.#text = text;
    this.#now = lex(text, 0);
  }

  // --- Tokens

  #next(): Token {
    const token = this.#now;
    this.#lastEnd = token.end;
    this.#now = lex(this.#text, token.end);
    return token;
  }

  #peek(): Token {
    return lex(this.#text, this.#now.end);
  }

  /** Is this the next token? Punctuators and keywords are both only texts, and an escaped name is neither. */
  #is(value: string): boolean {
    const { kind, escaped } = this.#now;
    return this.#now.value === value && (kind === "punctuator" || (kind === "name" && !escaped));
  }

  #eat(value: string): boolean {
    if (!this.#is(value)) return false;
    this.#next();
    return true;
  }

  #expect(value: string): void {
    if (!this.#eat(value)) this.#unexpected(`"${value}"`);
  }

  #unexpected(wanted?: string): never {
    const { kind, start, end } = this.#now;
    const found = kind === "end" ? "the end of the file" : `"${this.#text.slice(start, end)}"`;
    throw new CodeError(
      wanted ? `expected ${wanted}, but there's ${found}` : `didn't expect ${found}`,
      start,
    );
  }

  /** A semicolon, or a place where it may be left out. */
  #semicolon(): void {
    if (this.#eat(";") || this.#is("}") || this.#now.kind === "end" || this.#now.newLine) return;
    this.#unexpected('";" or a new line');
  }

  /** Makes a node that ends with the last token. */
  #node<Type extends Node["type"]>(
    type: Type,
    start: number,
    fields: Omit<NodeOf<Type>, "type" | "start" | "end">,
  ): NodeOf<Type> {
    return { type, start, end: this.#lastEnd, ...fields } as unknown as NodeOf<Type>;
  }

  /** Runs something with other rules, and puts the old ones back afterwards. */
  #inFunction<T>(async: boolean, generator: boolean, work: () => T): T {
    const before = [this.#async, this.#generator, this.#function, this.#noIn] as const;
    [this.#async, this.#generator, this.#function, this.#noIn] = [async, generator, true, false];
    try {
      return work();
    } finally {
      [this.#async, this.#generator, this.#function, this.#noIn] = before;
    }
  }

  #withIn<T>(work: () => T): T {
    const before = this.#noIn;
    this.#noIn = false;
    try {
      return work();
    } finally {
      this.#noIn = before;
    }
  }

  // --- Modules

  program(): Program {
    const body: Program["body"] = [];
    let directives = true;
    while (this.#now.kind !== "end") {
      const item = this.#moduleItem();
      directives &&= isText(item);
      body.push(directives ? this.#asDirective(item as Statement) : item);
    }
    this.#lastEnd = this.#text.length;
    return this.#node("Program", 0, { sourceType: "module", body });
  }

  #moduleItem(): Statement | ModuleItem {
    if (this.#is("export")) return this.#export();
    if (this.#is("import") && !["(", "."].includes(this.#peek().value)) return this.#import();
    return this.#statement();
  }

  #import(): ModuleItem {
    const { start } = this.#next();
    const specifiers: ImportSpecifier[] = [];
    if (this.#now.kind !== "string") {
      if (this.#now.kind === "name") {
        const at = this.#now.start;
        const local = this.#name();
        specifiers.push(this.#node("ImportDefaultSpecifier", at, { local }));
        if (this.#eat(",") && !this.#is("{") && !this.#is("*")) this.#unexpected('"{" or "*"');
      }
      const at = this.#now.start;
      if (this.#eat("*")) {
        this.#expect("as");
        specifiers.push(this.#node("ImportNamespaceSpecifier", at, { local: this.#name() }));
      } else if (this.#eat("{")) {
        while (!this.#eat("}")) {
          const at = this.#now.start;
          const short = this.#now;
          const imported = this.#moduleName();
          let local: Identifier;
          if (this.#eat("as")) local = this.#name();
          else if (imported.type === "Literal") this.#unexpected('"as"');
          else local = this.#checkName(imported, short);
          specifiers.push(this.#node("ImportSpecifier", at, { imported, local }));
          if (!this.#is("}")) this.#expect(",");
        }
      }
      this.#expect("from");
    }
    const source = this.#source();
    const attributes = this.#attributes();
    this.#semicolon();
    return this.#node("ImportDeclaration", start, { specifiers, source, attributes });
  }

  #export(): ModuleItem {
    const { start } = this.#next();
    if (this.#eat("*")) {
      const exported = this.#eat("as") ? this.#moduleName() : null;
      this.#expect("from");
      const source = this.#source();
      const attributes = this.#attributes();
      this.#semicolon();
      return this.#node("ExportAllDeclaration", start, { exported, source, attributes });
    }
    if (this.#eat("default")) {
      const at = this.#now.start;
      let declaration: NodeOf<"ExportDefaultDeclaration">["declaration"];
      if (this.#is("function") || this.#isAsyncFunction()) {
        const isAsync = this.#eat("async");
        declaration = this.#function_("FunctionDeclaration", at, isAsync, true);
      } else if (this.#is("class")) declaration = this.#class("ClassDeclaration", true);
      else {
        declaration = this.#assignment();
        this.#semicolon();
      }
      return this.#node("ExportDefaultDeclaration", start, { declaration });
    }
    if (this.#eat("{")) {
      const names: Token[] = [];
      const specifiers: NodeOf<"ExportSpecifier">[] = [];
      while (!this.#eat("}")) {
        const at = this.#now.start;
        names.push(this.#now);
        const local = this.#moduleName();
        const exported = this.#eat("as") ? this.#moduleName() : local;
        specifiers.push(this.#node("ExportSpecifier", at, { local, exported }));
        if (!this.#is("}")) this.#expect(",");
      }
      const source = this.#eat("from") ? this.#source() : null;
      const attributes = source ? this.#attributes() : [];
      // Without "from", these are our own variables, and those can't be called "default" or "if".
      if (!source) for (const [i, { local }] of specifiers.entries()) this.#checkName(local, names[i]);
      this.#semicolon();
      return this.#node("ExportNamedDeclaration", start, {
        declaration: null,
        specifiers,
        source,
        attributes,
      });
    }
    const declaration = this.#statement();
    if (!["VariableDeclaration", "FunctionDeclaration", "ClassDeclaration"].includes(declaration.type)) {
      throw new CodeError("only a declaration can be exported like this", declaration.start);
    }
    return this.#node("ExportNamedDeclaration", start, {
      declaration: declaration as VariableDeclaration,
      specifiers: [],
      source: null,
      attributes: [],
    });
  }

  /** Between the braces of import and export, every word is allowed, and even a string. */
  #moduleName(): Identifier | Literal {
    if (this.#now.kind === "string") return this.#literal();
    return this.#anyName();
  }

  #source(): Literal {
    if (this.#now.kind !== "string") this.#unexpected("the name of a module in quotes");
    return this.#literal();
  }

  /** with { type: "json" } */
  #attributes(): ImportAttribute[] {
    const attributes: ImportAttribute[] = [];
    if (!this.#eat("with")) return attributes;
    this.#expect("{");
    while (!this.#eat("}")) {
      const at = this.#now.start;
      const key = this.#moduleName();
      this.#expect(":");
      attributes.push(this.#node("ImportAttribute", at, { key, value: this.#source() }));
      if (!this.#is("}")) this.#expect(",");
    }
    return attributes;
  }

  // --- Statements

  #statement(): Statement {
    const { start, kind, value, escaped } = this.#now;
    if (kind === "punctuator") {
      if (value === "{") return this.#block();
      if (this.#eat(";")) return this.#node("EmptyStatement", start, {});
    }
    if (kind !== "name" || escaped) return this.#expressionStatement();
    switch (value) {
      case "var":
      case "let":
      case "const": {
        const declaration = this.#variables(value);
        this.#semicolon();
        return { ...declaration, end: this.#lastEnd };
      }
      case "function":
        return this.#function_("FunctionDeclaration", start, false);
      case "class":
        return this.#class("ClassDeclaration");
      case "if":
        return this.#if();
      case "for":
        return this.#for();
      case "while": {
        this.#next();
        const test = this.#inParens();
        return this.#node("WhileStatement", start, { test, body: this.#body() });
      }
      case "do": {
        this.#next();
        const body = this.#body();
        this.#expect("while");
        const test = this.#inParens();
        this.#eat(";"); // after do while, it may always be left out
        return this.#node("DoWhileStatement", start, { body, test });
      }
      case "return": {
        if (!this.#function) throw new CodeError("return is only allowed in a function", start);
        const argument = this.#restOfLine();
        return this.#node("ReturnStatement", start, { argument });
      }
      case "throw": {
        const argument = this.#restOfLine();
        if (!argument) this.#unexpected("a value on the same line");
        return this.#node("ThrowStatement", start, { argument });
      }
      case "break":
      case "continue": {
        this.#next();
        const label = this.#now.kind === "name" && !this.#now.newLine ? this.#name() : null;
        this.#semicolon();
        return this.#node(value === "break" ? "BreakStatement" : "ContinueStatement", start, { label });
      }
      case "switch":
        return this.#switch();
      case "try":
        return this.#try();
      case "debugger":
        this.#next();
        this.#semicolon();
        return this.#node("DebuggerStatement", start, {});
      default:
        if (this.#isAsyncFunction()) {
          this.#next();
          return this.#function_("FunctionDeclaration", start, true);
        }
        return this.#expressionStatement();
    }
  }

  #block(): BlockStatement {
    const { start } = this.#now;
    this.#expect("{");
    return this.#node("BlockStatement", start, { body: this.#untilBrace() });
  }

  #untilBrace(): Statement[] {
    const body: Statement[] = [];
    while (!this.#eat("}")) {
      if (this.#now.kind === "end") this.#unexpected('"}"');
      body.push(this.#statement());
    }
    return body;
  }

  /** The body of a function, where the first strings can be directives such as "use strict". */
  #functionBody(): BlockStatement {
    const block = this.#block();
    let directives = true;
    const body = block.body.map((statement) => {
      directives &&= isText(statement);
      return directives ? this.#asDirective(statement) : statement;
    });
    return { ...block, body };
  }

  #asDirective(statement: Statement): Statement {
    if (statement.type !== "ExpressionStatement" || statement.expression.type !== "Literal") return statement;
    return { ...statement, directive: statement.expression.raw.slice(1, -1) };
  }

  /** What follows if and while. A declaration needs braces there. */
  #body(): Statement {
    const statement = this.#statement();
    if (
      statement.type === "FunctionDeclaration" ||
      statement.type === "ClassDeclaration" ||
      (statement.type === "VariableDeclaration" && statement.kind !== "var")
    ) {
      throw new CodeError("a declaration needs braces around it here", statement.start);
    }
    return statement;
  }

  #restOfLine(): Expression | null {
    this.#next();
    const nothing = this.#now.newLine || this.#is(";") || this.#is("}") || this.#now.kind === "end";
    const argument = nothing ? null : this.#expression();
    this.#semicolon();
    return argument;
  }

  #inParens(): Expression {
    this.#expect("(");
    const expression = this.#expression();
    this.#expect(")");
    return expression;
  }

  #expressionStatement(): Statement {
    const { start, kind } = this.#now;
    const expression = this.#expression();
    if (kind === "name" && expression.type === "Identifier" && this.#eat(":")) {
      return this.#node("LabeledStatement", start, { label: expression, body: this.#body() });
    }
    this.#semicolon();
    return this.#node("ExpressionStatement", start, { expression });
  }

  #variables(kind: "var" | "let" | "const"): VariableDeclaration {
    const { start } = this.#next();
    const declarations: NodeOf<"VariableDeclarator">[] = [];
    do {
      const at = this.#now.start;
      const id = this.#binding();
      const init = this.#eat("=") ? this.#assignment() : null;
      declarations.push(this.#node("VariableDeclarator", at, { id, init }));
      // In "for (const x of ...)" there's no value, and that's only right there.
      const loop = this.#is("of") || this.#is("in");
      if (!init && !loop && (kind === "const" || id.type !== "Identifier")) this.#unexpected('"="');
    } while (this.#eat(","));
    return this.#node("VariableDeclaration", start, { kind, declarations });
  }

  #if(): Statement {
    const { start } = this.#next();
    const test = this.#inParens();
    const consequent = this.#body();
    const alternate = this.#eat("else") ? this.#body() : null;
    return this.#node("IfStatement", start, { test, consequent, alternate });
  }

  #for(): Statement {
    const { start } = this.#next();
    const isAwait = this.#async && this.#eat("await");
    this.#expect("(");
    const at = this.#now;
    let init: VariableDeclaration | Expression | null = null;
    this.#noIn = true;
    if (this.#is("var") || this.#is("let") || this.#is("const")) {
      init = this.#variables(this.#now.value as "var" | "let" | "const");
    } else if (!this.#is(";")) init = this.#expression(true);
    this.#noIn = false;
    const isOf = this.#is("of");
    if (init && (isOf || (this.#is("in") && !isAwait))) {
      if (init.type === "VariableDeclaration" && init.declarations.length !== 1) this.#unexpected('";"');
      if (isOf && !isAwait && at.value === "async" && init.type === "Identifier") this.#unexpected("=>");
      if (init.type === "VariableDeclaration" && init.declarations[0]?.init) {
        throw new CodeError("the loop gives the variable its value", init.start);
      }
      const left = init.type === "VariableDeclaration" ? init : this.#toPattern(init);
      this.#next();
      const right = isOf ? this.#assignment() : this.#expression();
      this.#expect(")");
      const body = this.#body();
      return isOf
        ? this.#node("ForOfStatement", start, { await: isAwait, left, right, body })
        : this.#node("ForInStatement", start, { left, right, body });
    }
    if (isAwait) this.#unexpected('"of"');
    this.#checkValue();
    this.#expect(";");
    const test = this.#is(";") ? null : this.#expression();
    this.#expect(";");
    const update = this.#is(")") ? null : this.#expression();
    this.#expect(")");
    return this.#node("ForStatement", start, { init, test, update, body: this.#body() });
  }

  #switch(): Statement {
    const { start } = this.#next();
    const discriminant = this.#inParens();
    const cases: NodeOf<"SwitchCase">[] = [];
    this.#expect("{");
    while (!this.#eat("}")) {
      const at = this.#now.start;
      const test = this.#eat("default") ? null : (this.#expect("case"), this.#expression());
      this.#expect(":");
      const consequent: Statement[] = [];
      while (!this.#is("case") && !this.#is("default") && !this.#is("}")) consequent.push(this.#statement());
      cases.push(this.#node("SwitchCase", at, { test, consequent }));
    }
    return this.#node("SwitchStatement", start, { discriminant, cases });
  }

  #try(): Statement {
    const { start } = this.#next();
    const block = this.#block();
    const at = this.#now.start;
    let handler: NodeOf<"CatchClause"> | null = null;
    if (this.#eat("catch")) {
      const param = this.#eat("(") ? this.#binding() : null;
      if (param) this.#expect(")");
      handler = this.#node("CatchClause", at, { param, body: this.#block() });
    }
    const finalizer = this.#eat("finally") ? this.#block() : null;
    if (!handler && !finalizer) this.#unexpected('"catch" or "finally"');
    return this.#node("TryStatement", start, { block, handler, finalizer });
  }

  // --- Functions and classes

  #isAsyncFunction(): boolean {
    if (!this.#is("async")) return false;
    const next = this.#peek();
    return next.value === "function" && !next.newLine && !next.escaped;
  }

  #function_<Type extends "FunctionDeclaration" | "FunctionExpression">(
    type: Type,
    start: number,
    isAsync: boolean,
    nameless = type === "FunctionExpression",
  ): NodeOf<Type> {
    this.#expect("function");
    const generator = this.#eat("*");
    const own = type === "FunctionExpression";
    let id: Identifier | null = null;
    if (!nameless || !this.#is("(")) {
      // The name of an expression is inside of the function, and the name of a declaration is outside.
      id = own ? this.#inFunction(isAsync, generator, () => this.#name()) : this.#name();
    }
    const parts = this.#inFunction(isAsync, generator, () => ({
      params: this.#params(),
      body: this.#functionBody(),
    }));
    const fields = { id, expression: false, generator, async: isAsync, ...parts } as const;
    return this.#node<"FunctionDeclaration" | "FunctionExpression">(type, start, fields) as NodeOf<Type>;
  }

  #method(isAsync: boolean, generator: boolean, kind: "get" | "set" | null): FunctionExpression {
    const { start } = this.#now;
    return this.#inFunction(isAsync, generator, () => {
      const params = this.#params();
      if (kind === "get" && params.length > 0) throw new CodeError("get has no parameters", start);
      if (kind === "set" && (params.length !== 1 || params[0]?.type === "RestElement")) {
        throw new CodeError("set has exactly one parameter", start);
      }
      const body = this.#functionBody();
      return this.#node("FunctionExpression", start, {
        id: null,
        expression: false,
        generator,
        async: isAsync,
        params,
        body,
      });
    });
  }

  #params(): Pattern[] {
    const params: Pattern[] = [];
    this.#expect("(");
    while (!this.#eat(")")) {
      const { start } = this.#now;
      if (this.#eat("...")) {
        params.push(this.#node("RestElement", start, { argument: this.#binding() }));
        if (!this.#is(")")) this.#unexpected('")", since the rest comes last');
      } else {
        params.push(this.#withDefault(start, this.#binding()));
        if (!this.#is(")")) this.#expect(",");
      }
    }
    return params;
  }

  #arrow(start: number, params: Pattern[], isAsync: boolean): ArrowFunction {
    if (this.#now.newLine) this.#unexpected("no new line before =>");
    this.#expect("=>");
    const noIn = this.#noIn;
    const body = this.#inFunction(isAsync, false, () => {
      if (this.#is("{")) return this.#functionBody();
      this.#noIn = noIn;
      return this.#assignment();
    });
    const expression = body.type !== "BlockStatement";
    return this.#node("ArrowFunctionExpression", start, {
      id: null,
      expression,
      generator: false,
      async: isAsync,
      params,
      body,
    });
  }

  #class<Type extends "ClassDeclaration" | "ClassExpression">(
    type: Type,
    nameless = type === "ClassExpression",
  ): NodeOf<Type> {
    const { start } = this.#next();
    const id = nameless && (this.#is("{") || this.#is("extends")) ? null : this.#name();
    const superClass = this.#eat("extends") ? this.#leftSide() : null;
    const at = this.#now.start;
    this.#expect("{");
    const members: ClassBody["body"] = [];
    while (!this.#eat("}")) if (!this.#eat(";")) members.push(this.#member());
    const body = this.#node("ClassBody", at, { body: members });
    const fields = { id, superClass, body };
    return this.#node<"ClassDeclaration" | "ClassExpression">(type, start, fields) as NodeOf<Type>;
  }

  #member(): ClassBody["body"][number] {
    const { start } = this.#now;
    let isStatic = false;
    if (this.#is("static") && !this.#endsKey(this.#peek())) {
      this.#next();
      isStatic = true;
      if (this.#eat("{")) {
        const body = this.#inFunction(false, false, () => {
          this.#function = false;
          return this.#untilBrace();
        });
        return this.#node("StaticBlock", start, { body });
      }
    }
    const { isAsync, generator, kind, key, computed } = this.#key();
    if (this.#is("(")) {
      const named = key.type === "Identifier" ? key.name : key.type === "Literal" ? key.value : "";
      const isConstructor = !isStatic && !computed && named === "constructor";
      if (isConstructor && (isAsync || generator || kind)) {
        throw new CodeError("the constructor can't be a special method", key.start);
      }
      return this.#node("MethodDefinition", start, {
        static: isStatic,
        computed,
        kind: isConstructor ? "constructor" : (kind ?? "method"),
        key,
        value: this.#method(isAsync, generator, kind),
      });
    }
    if (isAsync || generator || kind) this.#unexpected('"("');
    const value = this.#eat("=")
      ? this.#inFunction(false, false, () => {
          this.#function = false;
          return this.#assignment();
        })
      : null;
    this.#semicolon();
    return this.#node("PropertyDefinition", start, { static: isStatic, computed, key, value });
  }

  /** After such a token, "get", "async" and "static" were names themselves, as in { get: 1 }. */
  #endsKey(token: Token): boolean {
    return (
      token.kind === "end" ||
      (token.kind === "punctuator" && ["(", ",", "}", ":", "=", ";"].includes(token.value))
    );
  }

  /** The name of a property, with everything that can stand in front of it. */
  #key(): {
    isAsync: boolean;
    generator: boolean;
    kind: "get" | "set" | null;
    key: Expression | PrivateIdentifier;
    computed: boolean;
  } {
    let isAsync = false;
    let kind: "get" | "set" | null = null;
    if (this.#is("async")) {
      const next = this.#peek();
      if (!this.#endsKey(next) && !next.newLine) isAsync = this.#eat("async");
    } else if (this.#is("get") || this.#is("set")) {
      const next = this.#peek();
      if (!this.#endsKey(next) && next.value !== "*") kind = this.#next().value as "get" | "set";
    }
    const generator = this.#eat("*");
    const { kind: found, start, value } = this.#now;
    if (this.#eat("[")) {
      const key = this.#withIn(() => this.#assignment());
      this.#expect("]");
      return { isAsync, generator, kind, key, computed: true };
    }
    let key: Expression | PrivateIdentifier;
    if (found === "private") {
      this.#next();
      key = this.#node("PrivateIdentifier", start, { name: value });
    } else if (found === "string" || found === "number" || found === "bigint") key = this.#literal();
    else key = this.#anyName();
    return { isAsync, generator, kind, key, computed: false };
  }

  // --- Expressions, from the loosest to the tightest

  /** One or more, with commas in between. */
  #expression(mayBePattern = false): Expression {
    const { start } = this.#now;
    const first = this.#assignment(mayBePattern);
    if (!this.#is(",")) return first;
    const expressions = [first];
    while (this.#eat(",")) expressions.push(this.#assignment());
    return this.#node("SequenceExpression", start, { expressions });
  }

  #assignment(mayBePattern = false): Expression {
    const { start } = this.#now;
    if (this.#is("yield") && this.#generator) return this.#yield();
    const pending = this.#onlyPattern;
    this.#onlyPattern = -1;
    const left = this.#conditional();
    if (this.#now.kind === "punctuator" && ASSIGN.has(this.#now.value)) {
      const inParens = this.#parens.start === start && this.#parens.end === this.#lastEnd;
      if (inParens && (left.type === "ObjectExpression" || left.type === "ArrayExpression")) {
        throw new CodeError("a pattern can't be in parentheses", start);
      }
      const { value: operator } = this.#now;
      const target = operator === "=" ? this.#toPattern(left) : this.#simpleTarget(left);
      this.#next();
      this.#onlyPattern = pending;
      const right = this.#assignment();
      return this.#node("AssignmentExpression", start, { operator, left: target, right });
    }
    if (!mayBePattern) this.#checkValue();
    if (this.#onlyPattern === -1) this.#onlyPattern = pending;
    return left;
  }

  /** From here on, it can't become a pattern any more. */
  #checkValue(): void {
    if (this.#onlyPattern !== -1)
      throw new CodeError('"=" is only allowed in a pattern here', this.#onlyPattern);
  }

  #yield(): Expression {
    const { start } = this.#next();
    const delegate = !this.#now.newLine && this.#eat("*");
    const ends =
      this.#now.newLine ||
      this.#now.kind === "end" ||
      [")", "]", "}", ",", ";", ":"].some((p) => this.#is(p)) ||
      this.#is("in") ||
      this.#is("of");
    const argument = delegate || !ends ? this.#assignment() : null;
    return this.#node("YieldExpression", start, { argument, delegate });
  }

  #conditional(): Expression {
    const { start } = this.#now;
    const test = this.#binary(start, 0);
    if (test.type === "ArrowFunctionExpression" && this.#parens.end !== this.#lastEnd) return test;
    if (!this.#eat("?")) return test;
    this.#checkValue();
    const consequent = this.#withIn(() => this.#assignment());
    this.#expect(":");
    const alternate = this.#assignment();
    return this.#node("ConditionalExpression", start, { test, consequent, alternate });
  }

  /** Everything with an operator in the middle that holds tighter than what's to the left of it. */
  #binary(start: number, power: number): Expression {
    let left: Expression | PrivateIdentifier;
    if (this.#now.kind === "private") {
      const { value } = this.#next();
      left = this.#node("PrivateIdentifier", start, { name: value });
      if (!this.#is("in")) this.#unexpected('"in"');
    } else left = this.#unary();
    if (left.type === "ArrowFunctionExpression" && this.#parens.end !== this.#lastEnd) return left;
    let mixed = "";
    for (;;) {
      const { value: operator, kind, escaped } = this.#now;
      const own = kind === "punctuator" || (kind === "name" && !escaped) ? POWER.get(operator) : undefined;
      if (own === undefined || own <= power || (operator === "in" && this.#noIn)) return left as Expression;
      this.#checkValue();
      const { start: at } = this.#now;
      this.#next();
      const rightStart = this.#now.start;
      // ** starts on the right: 2 ** 3 ** 2 is 2 ** 9
      const right = this.#binary(rightStart, operator === "**" ? own - 1 : own);
      this.#checkValue();
      if (operator === "??" || operator === "||" || operator === "&&") {
        const isBare = right.type === "LogicalExpression" && this.#parens.end !== this.#lastEnd;
        const both = [mixed, operator, isBare ? right.operator : ""];
        if (both.includes("??") && both.some((o) => o === "||" || o === "&&")) {
          throw new CodeError("?? can't be mixed with || and && without parentheses", at);
        }
        mixed = operator;
        left = this.#node("LogicalExpression", start, { operator, left: left as Expression, right });
      } else left = this.#node("BinaryExpression", start, { operator, left, right });
    }
  }

  #unary(): Expression {
    const { start, value, kind, escaped } = this.#now;
    if (this.#is("++") || this.#is("--")) {
      this.#next();
      const argument = this.#simpleTarget(this.#unary());
      const operator = value as "++" | "--";
      return this.#node("UpdateExpression", start, {
        operator,
        prefix: true,
        argument: argument as Expression,
      });
    }
    if (BEFORE_VALUE.has(value) && !escaped && (kind === "punctuator" || kind === "name")) {
      this.#next();
      const argument = this.#unary();
      this.#checkValue();
      if (value === "delete" && argument.type === "Identifier") {
        throw new CodeError("a variable can't be deleted", start);
      }
      this.#noPower();
      return this.#node("UnaryExpression", start, { operator: value, prefix: true, argument });
    }
    if (this.#is("await") && this.#async) {
      this.#next();
      const argument = this.#unary();
      this.#checkValue();
      this.#noPower();
      return this.#node("AwaitExpression", start, { argument });
    }
    const argument = this.#leftSide();
    if ((this.#is("++") || this.#is("--")) && !this.#now.newLine) {
      const operator = this.#now.value as "++" | "--";
      const target = this.#simpleTarget(argument) as Expression;
      this.#next();
      return this.#node("UpdateExpression", start, { operator, prefix: false, argument: target });
    }
    return argument;
  }

  /** Is -1 ** 2 the same as (-1) ** 2? Nobody knows, so the language doesn't allow it. */
  #noPower(): void {
    if (this.#is("**")) this.#unexpected("parentheses to make the order clear");
  }

  /** A value with everything that hangs on to it: a.b, a[b], a(b), a`b`, new a(b). */
  #leftSide(): Expression {
    const { start } = this.#now;
    if (this.#isAsyncArrowName()) {
      this.#next();
      const param = this.#inFunction(true, false, () => this.#name());
      return this.#arrow(start, [param], true);
    }
    const isAsync = this.#is("async");
    const { end: firstEnd } = this.#now;
    const first = this.#is("super") ? this.#super() : this.#primary();
    if (first.type === "ArrowFunctionExpression" && this.#parens.end !== this.#lastEnd) return first;
    return this.#tail(start, first, true, isAsync && firstEnd === this.#lastEnd);
  }

  #isAsyncArrowName(): boolean {
    if (!this.#is("async")) return false;
    const name = this.#peek();
    if (name.kind !== "name" || name.newLine || (!name.escaped && RESERVED.has(name.value))) return false;
    return lex(this.#text, name.end).value === "=>";
  }

  #super(): Super {
    const { start } = this.#next();
    if (!["(", ".", "["].some((p) => this.#is(p))) this.#unexpected('"(" or "." after super');
    return this.#node("Super", start, {});
  }

  #tail(start: number, first: Expression | Super, calls: boolean, maybeAsync = false): Expression {
    let node = first;
    let chain = false;
    for (;;) {
      const { value, kind, newLine } = this.#now;
      if (kind === "template") {
        if (chain) throw new CodeError("a template can't follow ?.", this.#now.start);
        this.#checkValue();
        const quasi = this.#template(true);
        node = this.#node("TaggedTemplateExpression", start, { tag: node as Expression, quasi });
        continue;
      }
      if (kind !== "punctuator") break;
      if (value === "?." && !calls) throw new CodeError("new can't be used with ?.", this.#now.start);
      const optional = calls && this.#eat("?.");
      if (optional || value === "." || value === "[" || (value === "(" && calls)) this.#checkValue();
      chain ||= optional;
      if (this.#eat("[")) {
        const property = this.#withIn(() => this.#expression());
        this.#expect("]");
        node = this.#node("MemberExpression", start, { object: node, property, computed: true, optional });
      } else if (calls && this.#is("(")) {
        const args = this.#arguments(maybeAsync && !newLine);
        if (maybeAsync && !newLine && !optional && this.#is("=>") && !this.#now.newLine) {
          const params = args.map((arg) => this.#toPattern(arg, true));
          this.#onlyPattern = -1;
          return this.#arrow(start, params, true);
        }
        this.#checkValue();
        node = this.#node("CallExpression", start, { callee: node, arguments: args, optional });
      } else if (optional || this.#eat(".")) {
        const { kind: found, start: at, value: name } = this.#now;
        let property: Identifier | PrivateIdentifier;
        if (found === "private") {
          this.#next();
          property = this.#node("PrivateIdentifier", at, { name });
        } else property = this.#anyName();
        node = this.#node("MemberExpression", start, { object: node, property, computed: false, optional });
      } else break;
      maybeAsync = false;
    }
    return chain
      ? this.#node("ChainExpression", start, { expression: node as Expression })
      : (node as Expression);
  }

  #arguments(mayBePattern = false): CallExpression["arguments"] {
    const args: CallExpression["arguments"] = [];
    this.#expect("(");
    this.#withIn(() => {
      while (!this.#eat(")")) {
        const { start } = this.#now;
        if (this.#eat("...")) {
          const argument = this.#assignment(mayBePattern);
          args.push(this.#node("SpreadElement", start, { argument }));
        } else args.push(this.#assignment(mayBePattern));
        if (!this.#is(")")) this.#expect(",");
      }
    });
    return args;
  }

  #primary(): Expression {
    const { start, kind, value, escaped } = this.#now;
    if (kind === "string" || kind === "number" || kind === "bigint") return this.#literal();
    if (kind === "template") return this.#template(false);
    if (kind === "punctuator") {
      if (value === "(") return this.#parenthesized();
      if (value === "[") return this.#array();
      if (value === "{") return this.#object();
      if (value.startsWith("/")) {
        this.#now = lexRegex(this.#text, start);
        return this.#regex();
      }
      this.#unexpected("a value");
    }
    if (kind !== "name") this.#unexpected("a value");
    if (!escaped) {
      switch (value) {
        case "function":
          return this.#function_("FunctionExpression", start, false);
        case "class":
          return this.#class("ClassExpression");
        case "new":
          return this.#new();
        case "this":
          this.#next();
          return this.#node("ThisExpression", start, {});
        case "null":
        case "true":
        case "false":
          this.#next();
          return this.#node("Literal", start, {
            value: value === "null" ? null : value === "true",
            raw: value,
          });
        case "import":
          return this.#importExpression();
      }
      if (this.#isAsyncFunction()) {
        this.#next();
        return this.#function_("FunctionExpression", start, true);
      }
    }
    const name = this.#name();
    return this.#is("=>") && !this.#now.newLine ? this.#arrow(start, [this.#notEval(name)], false) : name;
  }

  /** Either (a + b), or the parameters of an arrow function. That's only clear at the end. */
  #parenthesized(): Expression {
    const { start } = this.#next();
    const inside: { readonly start: number; readonly items: (Expression | SpreadElement)[] } = {
      start: this.#now.start,
      items: [],
    };
    const { items } = inside;
    let onlyParams = -1; // the place of something that only makes sense in front of =>
    let end = 0;
    const pending = this.#onlyPattern;
    this.#onlyPattern = -1;
    this.#withIn(() => {
      while (!this.#is(")")) {
        const at = this.#now.start;
        if (this.#eat("...")) {
          onlyParams = at;
          const argument = this.#assignment(true);
          items.push(this.#node("SpreadElement", at, { argument }));
          if (!this.#is(")")) this.#unexpected('")", since the rest comes last');
        } else items.push(this.#assignment(true));
        end = this.#lastEnd;
        if (!this.#is(")")) {
          const comma = this.#now.start;
          this.#expect(",");
          if (this.#is(")")) onlyParams = comma;
        }
      }
    });
    this.#next();
    if (this.#is("=>") && !this.#now.newLine) {
      const params = items.map((item) => this.#toPattern(item, true));
      this.#onlyPattern = pending;
      return this.#arrow(start, params, false);
    }
    const [first] = items;
    if (first === undefined) this.#unexpected('"=>"');
    if (onlyParams !== -1) throw new CodeError("this is only allowed in front of =>", onlyParams);
    this.#checkValue();
    this.#onlyPattern = pending;
    this.#parens = { start, end: this.#lastEnd };
    if (items.length === 1) return first as Expression;
    const expressions = items as Expression[];
    return { type: "SequenceExpression", start: inside.start, end, expressions };
  }

  #array(): Expression {
    const { start } = this.#next();
    const elements: (Expression | SpreadElement | null)[] = [];
    this.#withIn(() => {
      while (!this.#eat("]")) {
        const at = this.#now.start;
        if (this.#eat(",")) {
          elements.push(null);
          continue;
        }
        if (this.#eat("...")) {
          elements.push(this.#node("SpreadElement", at, { argument: this.#assignment(true) }));
        } else elements.push(this.#assignment(true));
        if (!this.#is("]")) this.#expect(",");
      }
    });
    return this.#node("ArrayExpression", start, { elements });
  }

  #object(): Expression {
    const { start } = this.#next();
    const properties: (Property | SpreadElement)[] = [];
    this.#withIn(() => {
      while (!this.#eat("}")) {
        const at = this.#now.start;
        if (this.#eat("...")) {
          properties.push(this.#node("SpreadElement", at, { argument: this.#assignment(true) }));
        } else properties.push(this.#property());
        if (!this.#is("}")) this.#expect(",");
      }
    });
    return this.#node("ObjectExpression", start, { properties });
  }

  #property(): Property {
    const token = this.#now;
    const { start } = token;
    const { isAsync, generator, kind, key, computed } = this.#key();
    if (key.type === "PrivateIdentifier") throw new CodeError("only a class can have private names", start);
    const common = { shorthand: false, computed, key };
    if (this.#is("(")) {
      const value = this.#method(isAsync, generator, kind);
      return this.#node("Property", start, { ...common, method: !kind, kind: kind ?? "init", value });
    }
    if (isAsync || generator || kind) this.#unexpected('"("');
    if (this.#eat(":")) {
      const value = this.#assignment(true);
      return this.#node("Property", start, { ...common, method: false, kind: "init", value });
    }
    const name = this.#checkName(key, token);
    let value: Expression | Pattern = name;
    if (this.#is("=")) {
      if (this.#onlyPattern === -1) this.#onlyPattern = this.#now.start;
      const pending = this.#onlyPattern;
      value = this.#withDefault(start, name);
      this.#onlyPattern = pending;
    }
    return this.#node("Property", start, { ...common, method: false, shorthand: true, kind: "init", value });
  }

  #new(): Expression {
    const { start, end } = this.#next();
    if (this.#eat(".")) {
      if (!this.#is("target")) this.#unexpected('"target"');
      const meta: Identifier = { type: "Identifier", start, end, name: "new" };
      return this.#node("MetaProperty", start, { meta, property: this.#anyName() });
    }
    const at = this.#now.start;
    if (this.#is("import")) this.#unexpected("a class");
    const first = this.#is("super") ? this.#super() : this.#primary();
    const callee = this.#tail(at, first, false);
    const args = this.#is("(") ? this.#arguments() : [];
    return this.#node("NewExpression", start, { callee, arguments: args });
  }

  #importExpression(): Expression {
    const { start, end } = this.#next();
    if (this.#eat(".")) {
      if (!this.#is("meta")) this.#unexpected('"meta"');
      const meta: Identifier = { type: "Identifier", start, end, name: "import" };
      return this.#node("MetaProperty", start, { meta, property: this.#anyName() });
    }
    return this.#withIn(() => {
      this.#expect("(");
      const source = this.#assignment();
      const options = this.#eat(",") && !this.#is(")") ? this.#assignment() : null;
      this.#eat(",");
      this.#expect(")");
      return this.#node("ImportExpression", start, { source, options });
    });
  }

  #template(tagged: boolean): TemplateLiteral {
    const { start } = this.#now;
    const quasis: TemplateLiteral["quasis"] = [];
    const expressions: Expression[] = [];
    for (;;) {
      const piece = this.#now;
      const tail = !this.#text.endsWith("${", piece.end) || this.#text.charAt(piece.end - 1) === "`";
      const cooked = cook(piece.value);
      if (cooked === null && !tagged)
        throw new CodeError("this template has an escape that isn't allowed", piece.start);
      const [from, end] = [piece.start + 1, piece.end - (tail ? 1 : 2)];
      quasis.push({ type: "TemplateElement", start: from, end, value: { raw: piece.value, cooked }, tail });
      this.#next();
      if (tail) return this.#node("TemplateLiteral", start, { expressions, quasis });
      expressions.push(this.#withIn(() => this.#expression()));
      if (!this.#is("}")) this.#unexpected('"}"');
      this.#now = templatePart(this.#text, this.#now.start);
    }
  }

  #literal(): Literal {
    const { kind, start, end, value } = this.#next();
    const raw = this.#text.slice(start, end);
    if (kind === "string") return this.#node("Literal", start, { value, raw });
    if (kind === "number") return this.#node("Literal", start, { value: Number(value), raw });
    const digits = value.slice(0, -1);
    return this.#node("Literal", start, { value: BigInt(digits), raw, bigint: digits });
  }

  #regex(): Literal {
    const { start, value: raw } = this.#next();
    const slash = raw.lastIndexOf("/");
    const [pattern, flags] = [raw.slice(1, slash), raw.slice(slash + 1)];
    let value: RegExp | null = null;
    try {
      value = new RegExp(pattern, flags);
    } catch {
      throw new CodeError("this regular expression has a mistake", start);
    }
    return this.#node("Literal", start, { value, raw, regex: { pattern, flags } });
  }

  // --- Names and patterns

  /** A name for something of ours, so it can't be a word of the language. */
  #name(): Identifier {
    const token = this.#now;
    return this.#checkName(this.#anyName(), token);
  }

  #anyName(): Identifier {
    const { kind, start, value } = this.#now;
    if (kind !== "name") this.#unexpected("a name");
    this.#next();
    return this.#node("Identifier", start, { name: value });
  }

  #checkName(node: Node, token: Token | undefined): Identifier {
    if (node.type !== "Identifier") throw new CodeError("expected a name", node.start);
    if (RESERVED.has(node.name)) {
      const how = token?.escaped ? ", and an escape doesn't change that" : "";
      throw new CodeError(`"${node.name}" can't be a name here${how}`, node.start);
    }
    return node;
  }

  /** What a declaration or a parameter creates: a name, or a pattern with names in it. */
  #binding(): Pattern {
    const { start } = this.#now;
    if (this.#eat("[")) {
      const elements: (Pattern | null)[] = [];
      while (!this.#eat("]")) {
        const at = this.#now.start;
        if (this.#eat(",")) elements.push(null);
        else if (this.#eat("...")) {
          elements.push(this.#node("RestElement", at, { argument: this.#binding() }));
          if (!this.#is("]")) this.#unexpected('"]", since the rest comes last');
        } else {
          elements.push(this.#withDefault(at, this.#binding()));
          if (!this.#is("]")) this.#expect(",");
        }
      }
      return this.#node("ArrayPattern", start, { elements });
    }
    if (!this.#eat("{")) return this.#bindingName();
    const properties: NodeOf<"ObjectPattern">["properties"] = [];
    while (!this.#eat("}")) {
      const token = this.#now;
      const at = token.start;
      if (this.#eat("...")) {
        properties.push(this.#node("RestElement", at, { argument: this.#bindingName() }));
        if (!this.#is("}")) this.#unexpected('"}", since the rest comes last');
        continue;
      }
      const computed = this.#is("[");
      const { key } = this.#keyOnly();
      const shorthand = !this.#eat(":");
      const from = this.#now.start;
      const target = shorthand ? this.#notEval(this.#checkName(key, token)) : this.#binding();
      const value = this.#withDefault(shorthand ? at : from, target);
      const fields = { method: false, shorthand, computed, kind: "init", key, value } as const;
      properties.push(this.#node("Property", at, fields));
      if (!this.#is("}")) this.#expect(",");
    }
    return this.#node("ObjectPattern", start, { properties });
  }

  /** In a pattern, "get" and "async" have no special meaning. */
  #keyOnly(): { key: Expression } {
    if (this.#eat("[")) {
      const key = this.#withIn(() => this.#assignment());
      this.#expect("]");
      return { key };
    }
    const { kind } = this.#now;
    return { key: ["string", "number", "bigint"].includes(kind) ? this.#literal() : this.#anyName() };
  }

  #bindingName(): Identifier {
    return this.#notEval(this.#name());
  }

  #notEval(name: Identifier): Identifier {
    if (name.name === "eval" || name.name === "arguments") {
      throw new CodeError(`"${name.name}" can't get another value in a module`, name.start);
    }
    return name;
  }

  #withDefault(start: number, left: Pattern): Pattern {
    if (!this.#eat("=")) return left;
    const right = this.#withIn(() => this.#assignment());
    return this.#node("AssignmentPattern", start, { left, right });
  }

  /** Parameters can only be names, while an assignment can also go to a.b. */
  #simpleTarget(node: Expression | Pattern, onlyNames = false): Pattern {
    if (node.type === "MemberExpression" && !onlyNames) return node;
    if (node.type !== "Identifier") throw new CodeError("this can't get a value", node.start);
    return this.#notEval(node);
  }

  /** [a, b] = c starts like a list. When the = comes, what we've read as values becomes a pattern. */
  #toPattern(node: Expression | SpreadElement | Pattern, onlyNames = false): Pattern {
    const { start, end } = node;
    switch (node.type) {
      case "ObjectExpression": {
        const properties = node.properties.map((property, i) => {
          if (property.type === "SpreadElement") {
            if (i !== node.properties.length - 1) throw new CodeError("the rest comes last", property.start);
            const argument = this.#simpleTarget(property.argument, onlyNames);
            return { type: "RestElement", start: property.start, end: property.end, argument } as const;
          }
          if (property.method || property.kind !== "init") {
            throw new CodeError("a pattern can't have a method", property.start);
          }
          return { ...property, value: this.#toPattern(property.value, onlyNames) };
        });
        this.#onlyPattern = -1;
        return { type: "ObjectPattern", start, end, properties };
      }
      case "ArrayExpression": {
        const elements = node.elements.map((element, i) => {
          if (element?.type === "SpreadElement" && i !== node.elements.length - 1) {
            throw new CodeError("the rest comes last", element.start);
          }
          return element && this.#toPattern(element, onlyNames);
        });
        this.#onlyPattern = -1;
        return { type: "ArrayPattern", start, end, elements };
      }
      case "SpreadElement":
        return { type: "RestElement", start, end, argument: this.#toPattern(node.argument, onlyNames) };
      case "AssignmentExpression":
        if (node.operator !== "=") throw new CodeError("only = is allowed in a pattern", start);
        return { type: "AssignmentPattern", start, end, left: node.left as Pattern, right: node.right };
      case "AssignmentPattern":
      case "ObjectPattern":
      case "ArrayPattern":
      case "RestElement":
        return node;
      default:
        return this.#simpleTarget(node, onlyNames);
    }
  }
}

/** Is it a statement that's only a string, without parentheses? */
function isText(node: Statement | ModuleItem): boolean {
  if (node.type !== "ExpressionStatement") return false;
  const { expression } = node;
  return (
    expression.type === "Literal" && typeof expression.value === "string" && node.start === expression.start
  );
}
```
:::

:::solution src/core/walk.ts
```ts
/** Going through a tree without knowing what each node means. */
import type { Node } from "./ast.ts";

/** The nodes directly below this one, in the order of the text. */
export function* children(node: Node): Generator<Node> {
  for (const key in node) {
    const value: unknown = node[key as keyof Node];
    if (Array.isArray(value)) {
      for (const item of value) if (isNode(item)) yield item;
    } else if (isNode(value)) yield value;
  }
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

:::solution src/main.ts
```ts
/** The command line. */
import { readFile } from "node:fs/promises";
import { parse } from "./core/parser.ts";
import { CodeError, describe } from "./core/problem.ts";
import { outline } from "./core/walk.ts";

const HELP = "smeltpack tree FILE      the tree of a file";

const [command, file] = process.argv.slice(2);
if (command === "tree" && file !== undefined) await show(file);
else {
  console.log(HELP);
  process.exitCode = 2;
}

async function show(file: string): Promise<void> {
  const text = await readFile(file, "utf8");
  try {
    for (const line of outline(parse(text), text)) console.log(line);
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
const area = 2 + 3 * 4;
if (area) /[/]/.test(area);
const twice = ({ n = 1 }) => n * 2;
```
:::

:::solution lab/lenient.ts
```ts
/** Which programs do we take, although they're wrong? The Test262 parser tests know 731 of them and more. */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parse as acorn } from "acorn";
import { parse } from "../src/core/parser.ts";

const TESTS = join(import.meta.dirname, "../node_modules/test262-parser-tests");
const works = (run: () => unknown): boolean => {
  try {
    run();
    return true;
  } catch {
    return false;
  }
};
for (const folder of ["pass", "fail", "early"]) {
  const count = { "both take it": 0, "both refuse it": 0, "only acorn takes it": 0, "only we take it": 0 };
  for (const file of readdirSync(join(TESTS, folder))) {
    const text = readFileSync(join(TESTS, folder, file), "utf8");
    const ours = works(() => parse(text));
    const theirs = works(() => acorn(text, { ecmaVersion: 2025, sourceType: "module" }));
    if (ours) count[theirs ? "both take it" : "only we take it"]++;
    else count[theirs ? "only acorn takes it" : "both refuse it"]++;
    if (ours && !theirs && folder === "fail" && process.argv[2] === "show") console.log(JSON.stringify(text));
  }
  console.log(folder, count);
}
```
:::

:::solution lab/speed.ts
```ts
/** How long do we need for a big file, next to acorn? node lab/speed.ts FILE */
import { readFileSync } from "node:fs";
import { parse as acorn } from "acorn";
import { parse } from "../src/core/parser.ts";

const text = readFileSync(process.argv[2] ?? "node_modules/acorn/dist/acorn.mjs", "utf8");
const parsers = {
  smeltpack: () => parse(text),
  acorn: () => acorn(text, { ecmaVersion: 2025, sourceType: "module" }),
};
for (const [name, run] of Object.entries(parsers)) {
  const times = Array.from({ length: 30 }, () => {
    const start = performance.now();
    run();
    return performance.now() - start;
  });
  const [best = 0] = times.toSorted((a, b) => a - b);
  const mb = (text.length / 1e6 / best) * 1000;
  console.log(
    `${name.padEnd(10)} first ${times[0]?.toFixed(0)} ms, best ${best.toFixed(1)} ms, ${mb.toFixed(0)} MB/s`,
  );
}
```
:::

:::solution test/lexer.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { cook, lex, type Token } from "../src/core/lexer.ts";
import { CodeError, describe } from "../src/core/problem.ts";
import { parse } from "../src/core/parser.ts";

const one = (text: string): Token => lex(text, 0);

test("the longest punctuator wins, except in a?.5:1", () => {
  assert.equal(one(">>>=").value, ">>>=");
  assert.equal(one("?.b").value, "?.");
  assert.equal(one("?.5:1").value, "?");
});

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
    parse(text);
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

:::solution test/parser.test.ts
```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import type { Expression } from "../src/core/ast.ts";
import { parse } from "../src/core/parser.ts";

/** Writes an expression with parentheses everywhere, so that the order can be seen. */
function order(node: Expression): string {
  switch (node.type) {
    case "BinaryExpression":
    case "LogicalExpression":
    case "AssignmentExpression":
      return `(${order(node.left as Expression)} ${node.operator} ${order(node.right)})`;
    case "UnaryExpression":
      return `(${node.operator} ${order(node.argument)})`;
    case "ConditionalExpression":
      return `(${order(node.test)} ? ${order(node.consequent)} : ${order(node.alternate)})`;
    case "Identifier":
      return node.name;
    case "Literal":
      return node.raw;
    default:
      return node.type;
  }
}
const expression = (text: string): Expression => {
  const [statement] = parse(text).body;
  assert.ok(statement?.type === "ExpressionStatement");
  return statement.expression;
};

const orders: [string, string][] = [
  ["a + b * c", "(a + (b * c))"],
  ["a - b - c", "((a - b) - c)"],
  ["a ** b ** c", "(a ** (b ** c))"],
  ["a = b = c", "(a = (b = c))"],
  ["a || b && c", "(a || (b && c))"],
  ["!a === b", "((! a) === b)"],
  ["a ? b : c ? d : e", "(a ? b : (c ? d : e))"],
  ["(a + b) * c", "((a + b) * c)"],
  ["a / b / c", "((a / b) / c)"],
  ["a = /b/ / c", "(a = (/b/ / c))"],
];
for (const [text, expected] of orders) {
  test(`order of ${text}`, () => {
    assert.equal(order(expression(text)), expected);
  });
}

test("a slash after ) or } is what the grammar says, not what the last word says", () => {
  assert.equal(order(expression("(a) / b / c")), "((a / b) / c)");
  assert.equal(parse("if (a) /b/.test(c)").body[0]?.type, "IfStatement");
  assert.equal(parse("{} /b/.test(c)").body.length, 2);
  assert.equal(order(expression("x = {} / b / c")), "(x = ((ObjectExpression / b) / c))");
});

test("a new line ends a statement only where the next word can't go on", () => {
  assert.equal(parse("a\nb").body.length, 2);
  assert.equal(parse("a\n(b)").body.length, 1);
  assert.equal(parse("a\n++b").body.length, 2);
  assert.equal(parse("() => { return\na }").body.length, 1);
  assert.throws(() => parse("a b"), /expected ";" or a new line/);
});

test("parentheses become parameters when => follows", () => {
  assert.equal(expression("(a, b)").type, "SequenceExpression");
  const arrow = expression("({ a = 1, ...b }, [c], ...d) => a");
  assert.ok(arrow.type === "ArrowFunctionExpression");
  assert.deepEqual(
    arrow.params.map(({ type }) => type),
    ["ObjectPattern", "ArrayPattern", "RestElement"],
  );
  for (const text of ["({ a = 1 })", "()", "(a, ...b)", "(a,)", "(a.b) => 1", "(a)\n=> 1"]) {
    assert.throws(() => parse(text), { name: "CodeError" }, text);
  }
});

test("words that are only sometimes keywords", () => {
  for (const text of [
    "async = 1; async(async); async\nfunction f() {}",
    "const of = 1, get = 2, set = 3, from = 4, as = 5",
    "({ get: 1, set: 2, async: 3, static: 4, get get() {}, async async() {}, async *gen() {} })",
    "class A { static; get; set; async; static static; static async *[a]() {} static { this.b; } #c = #c in d }",
    'import { default as a, "b c" as d } from "x"; export { a as default, d as "b c" }',
  ]) {
    assert.doesNotThrow(() => parse(text), text);
  }
});

test("mistakes are found, and said in words", () => {
  const mistakes: [string, RegExp][] = [
    ["let if = 1", /"if" can't be a name here/],
    ["-a ** b", /parentheses to make the order clear/],
    ["a ?? b || c", /can't be mixed/],
    ["1 = a", /can't get a value/],
    ["const a;", /expected "="/],
    ["f(a", /expected ",", but there's the end of the file/],
    ["`${a`", /this template has no end/],
    ["return 1", /only allowed in a function/],
    ["function f() { await a }", /"await" can't be a name|expected/],
    ["/(/", /regular expression has a mistake/],
    ["if (a) let b = 1", /needs braces/],
    ["for (let a = 1 of b) {}", /the loop gives/],
    ["`\\u`", /escape that isn't allowed/],
  ];
  for (const [text, message] of mistakes) assert.throws(() => parse(text), message, text);
  assert.doesNotThrow(() => parse("tag`\\u`")); // but a tag may have it
});
```
:::

:::solution test/reference.test.ts
```ts
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { parse as acorn } from "acorn";
import { parse } from "../src/core/parser.ts";
import { realFiles } from "./files.ts";

const reference = (text: string): unknown => acorn(text, { ecmaVersion: 2025, sourceType: "module" });

/** The path to the first place where two trees differ. Much faster than deepEqual, and easier to read. */
function difference(ours: unknown, theirs: unknown, path = "Program"): string | null {
  if (ours instanceof RegExp) return String(ours) === String(theirs) ? null : path;
  if (typeof ours !== "object" || typeof theirs !== "object" || ours === null || theirs === null) {
    return Object.is(ours, theirs) ? null : `${path}: ${String(ours)} instead of ${String(theirs)}`;
  }
  const [a, b] = [ours as Record<string, unknown>, theirs as Record<string, unknown>];
  for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
    const found = difference(a[key], b[key], `${path}.${key}`);
    if (found !== null) return found;
  }
  return null;
}

test("the same trees as acorn for real code", () => {
  let files = 0;
  for (const { file, text } of realFiles()) {
    assert.equal(difference(parse(text), reference(text)), null, file);
    files++;
  }
  assert.ok(files >= 10, `${files} files`);
});

test("the same trees as acorn for the strange programs of Test262", () => {
  const folder = join(import.meta.dirname, "../node_modules/test262-parser-tests/pass");
  let compared = 0;
  for (const file of readdirSync(folder)) {
    const text = readFileSync(join(folder, file), "utf8");
    let theirs: unknown;
    try {
      theirs = reference(text);
    } catch {
      continue; // only allowed in old scripts, such as "with"
    }
    assert.equal(difference(parse(text), theirs), null, `${file}: ${text}`);
    compared++;
  }
  assert.equal(compared, 1785);
});
```
:::

## Self-check

> [!CHECK]
> - What does `#binary(start, 10)` return for `b * c - d`?
> - Why is `(a, b)` read as a value first?
> - When does a new line end a statement, and when doesn't it?
> - Which mistakes may a parser for a bundler overlook, and which may it not?

## Checkpoint

One file is a tree now. A program is many files, and `format` in one of them isn't the `format` in another. Next: [F3.3: Who means what](/tracks/javascript-full-scale/f3-3-who-means-what).

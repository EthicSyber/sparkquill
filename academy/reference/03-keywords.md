---
title: C# keywords
group: Start here
summary: Every C# keyword and contextual keyword with a one-line meaning and a tiny example, grouped by what it's for.
---
**Reserved keywords** can't be used as names (unless you write `@class`). **Contextual keywords** only mean something in certain places, so `var`, `value` or `record` can still be variable names elsewhere.

## Types and literals

| Keyword | Meaning | Example |
|---|---|---|
| `bool` `byte` `sbyte` `char` `short` `ushort` `int` `uint` `long` `ulong` | built-in value types (aliases for `System.Int32` and so on) | `long big = 5_000_000_000;` |
| `nint` `nuint` | native-sized integers | `nint ptrSized = 0;` |
| `float` `double` `decimal` | floating point; `decimal` for money | `decimal p = 1.10m;` |
| `string` `object` | the text type and the root of all types | `object o = 42;` |
| `dynamic` | checked at run time, not compile time | `dynamic d = GetJson();` |
| `void` | "returns nothing" | `void Log(string m)` |
| `true` `false` `null` `default` | literals; `default` is the zero value of a type | `int z = default; // 0` |
| `var` | infer a local's type | `var list = new List<int>();` |

## Declaring types

| Keyword | Meaning | Example |
|---|---|---|
| `class` `struct` `interface` `enum` | declare a type | `struct Vec { }` |
| `record` | a type with value equality (class or struct) | `record Item(string Name);` |
| `union` | C# 15: one of several case types | `union Pet(Cat, Dog);` |
| `delegate` | a method-reference type, or an anonymous method | `delegate int Op(int a);` |
| `namespace` | group types | `namespace Game;` |
| `extension` | C# 14+: a block of extension members | `extension(string s) { }` |
| `partial` | split a type or member across files | `partial class Form1` |

## Modifiers

| Keyword | Meaning |
|---|---|
| `public` `private` `protected` `internal` `file` | access: everyone, this type, subclasses, this assembly, this file |
| `static` | belongs to the type, not an instance |
| `abstract` | must be implemented by a subclass; the class can't be created |
| `virtual` `override` | can be replaced / replaces a base member |
| `sealed` | can't be inherited (class) or overridden again (member) |
| `closed` | C# 15: only this assembly may derive from the class |
| `new` (modifier) | deliberately hides an inherited member |
| `readonly` | set only in a constructor or initializer; on a struct, nothing can change |
| `const` | compile-time constant |
| `required` | must be set in an object initializer |
| `volatile` | a field read fresh by every thread (rarely needed) |
| `extern` `unsafe` `fixed` | native interop and pointer code |
| `async` | the method may use `await` |
| `scoped` | a `ref` or span that can't escape the method |

## Members and parameters

| Keyword | Meaning | Example |
|---|---|---|
| `get` `set` `init` | property accessors | `{ get; init; }` |
| `value` | the incoming value inside `set` / `init` | `set => _hp = value;` |
| `field` | C# 14+: the compiler's backing field inside an accessor | `set => field = Math.Max(0, value);` |
| `this` | the current object; also starts an indexer or an extension parameter | `this[int i]` |
| `base` | the parent class's version | `base.ToString()` |
| `operator` `implicit` `explicit` | define operators and conversions | `public static Vec operator +(Vec a, Vec b)` |
| `params` | any number of arguments | `Sum(params int[] xs)` |
| `ref` `out` `in` | pass by reference | `int.TryParse(s, out int n)` |
| `add` `remove` | custom event accessors | `event Action E { add { } remove { } }` |
| `event` | a subscribable delegate | `public event Action? Died;` |

## Control flow

| Keyword | Meaning |
|---|---|
| `if` `else` `switch` `case` `when` | decisions; `when` adds a guard to a case or catch |
| `for` `foreach` `in` `while` `do` | loops |
| `break` `continue` `goto` `return` | jumps (C# 15 lets `break` and `continue` name a labeled loop) |
| `yield` | produce items from an iterator |
| `try` `catch` `finally` `throw` | exceptions |
| `using` | import a namespace, or dispose an object at the end of a scope |
| `lock` | one thread at a time |
| `checked` `unchecked` | turn integer overflow errors on or off |
| `await` | wait for a task without blocking |
| `stackalloc` | allocate a small buffer on the stack |

## Expressions and patterns

| Keyword | Meaning | Example |
|---|---|---|
| `new` | create an object | `new Hero("Ash")` |
| `is` `as` | type test / safe cast | `if (o is int n)` |
| `and` `or` `not` | combine patterns | `x is > 0 and < 10` |
| `typeof` `sizeof` `nameof` | a `Type`, a size in bytes, a name as a string | `nameof(Hero.Hp)` |
| `with` | copy a record with changes; C# 15 collection arguments | `h with { Hp = 1 }` |
| `default` | a type's zero value | `default(DateTime)` |
| `global` | the root namespace, or `global using` | `global using System.Text;` |

## Query keywords (LINQ query syntax)

`from` `where` `select` `group` `by` `into` `orderby` `ascending` `descending` `join` `on` `equals` `let`

```csharp
var names = from p in players
            where p.Score > 50
            orderby p.Score descending
            select p.Name;
```

---
title: C# and .NET glossary
group: Start here
summary: Every term you'll meet in C# and .NET, A to Z, in one plain sentence each, with a link to the page that goes deeper.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word. Links go to the reference page that explains it properly.

## A–B

| Term | Meaning |
|---|---|
| **abstract** | A class you can't create directly, or a member with no body that subclasses must supply. See [inheritance](/reference/inheritance-and-interfaces). |
| **access modifier** | `public`, `private`, `protected`, `internal`, `protected internal`, `private protected` or `file`: who may use a type or member. |
| **AOT (ahead-of-time)** | Compiling to native machine code at publish time (`PublishAot`), so the app starts fast and needs no JIT. See [publishing](/reference/how-to-publish-an-app). |
| **argument** | The value you pass when calling a method. The **parameter** is the name the method gives it. |
| **assembly** | The `.dll` (or `.exe`) a project builds: the unit you reference, version and ship. |
| **async / await** | Keywords for writing code that waits for I/O without blocking a thread. See [async and await](/reference/async-await). |
| **attribute** | Metadata in square brackets, like `[Obsolete]` or `[HttpGet]`, read by the compiler or by code at run time. See [attributes](/reference/attributes-and-reflection). |
| **auto-property** | `public int Hp { get; set; }`: a property whose backing field the compiler writes for you. |
| **backing field** | The private field that stores a property's value. In C# 14+ you can reach the compiler's one with the `field` keyword. |
| **BCL (Base Class Library)** | The standard library that ships with .NET: collections, I/O, text, networking, JSON and more. |
| **boxing** | Wrapping a value type in an `object` on the heap. It costs an allocation; generics avoid it. |
| **build configuration** | `Debug` (default, easy to debug) or `Release` (optimised): `dotnet build -c Release`. |

## C–D

| Term | Meaning |
|---|---|
| **cancellation token** | A `CancellationToken` passed into async work so callers can ask it to stop. |
| **cast** | Converting a value to another type explicitly: `(int)3.9` is `3`. |
| **class** | A reference type: a blueprint for objects with fields, properties and methods. See [classes](/reference/classes-and-properties). |
| **closed hierarchy** | C# 15: `closed` on a base class means only types in the same assembly may derive from it, so `switch` can be exhaustive. See [unions](/reference/unions-and-closed-hierarchies). |
| **closure** | A lambda that captures variables from the code around it. See [lambdas](/reference/lambdas-delegates-events). |
| **CLR (Common Language Runtime)** | The engine that runs .NET code: JIT compiler, garbage collector, type safety. |
| **collection expression** | C# 12+: `[1, 2, 3]` or `[.. a, .. b]` builds any collection type. C# 15 adds `with(...)` arguments. See [collections](/reference/collections). |
| **compile-time vs run-time** | Errors the compiler catches before you run (type mismatches) versus ones that only happen while running (a missing file). |
| **const** | A value fixed at compile time. Compare **readonly**, fixed when the object is built. |
| **constraint** | `where T : ...` rules on a generic type parameter. See [generics](/reference/generics). |
| **constructor** | The special method that runs when you write `new`. A **primary constructor** (C# 12+) puts parameters on the type line. |
| **CTS** | Common Type System: the shared rules that let C#, F# and VB types work together. |
| **deconstruction** | Splitting a tuple or record into variables: `var (x, y) = point;`. See [tuples](/reference/tuples-and-deconstruction). |
| **deferred execution** | A LINQ query does nothing until you loop over it or call `ToList()`, `Count()` and so on. |
| **delegate** | A type-safe reference to a method. `Func<>` and `Action<>` are the built-in ones. |
| **dependency injection (DI)** | Asking for what a class needs in its constructor and letting a container supply it. See [DI](/reference/dependency-injection). |
| **discard** | `_`: a value you deliberately ignore, as in `_ = Task.Run(...)` or `case _`. |
| **disposable** | A type that implements `IDisposable` to free files, sockets and other resources; use it with `using`. |
| **dynamic** | A type checked at run time instead of compile time. Rarely the right choice. |

## E–G

| Term | Meaning |
|---|---|
| **EF Core** | Entity Framework Core, the official ORM: maps classes to database tables. See [EF Core](/reference/ef-core). |
| **enum** | A set of named integer constants. See [enums](/reference/enums). |
| **event** | A delegate field others can subscribe to with `+=` but not invoke. |
| **exception** | An object thrown to signal an error, caught with `try`/`catch`. See [exceptions](/reference/exceptions). |
| **expression-bodied member** | A member written with `=>`: `public int Double(int x) => x * 2;`. |
| **extension member** | A method, property, operator or (C# 15) indexer added to an existing type from outside. See [extension members](/reference/extension-members). |
| **field** | A variable that belongs to an object or type. Keep fields `private` and expose properties. |
| **file-scoped namespace** | `namespace Game;` on one line, applying to the whole file. See [namespaces](/reference/namespaces-and-usings). |
| **finalizer** | `~MyType()`: runs before the garbage collector reclaims an object. Almost never needed; use `IDisposable`. |
| **framework (target)** | The .NET version a project builds for, set by `<TargetFramework>net11.0</TargetFramework>`. |
| **garbage collector (GC)** | Frees heap memory nobody references any more. You don't call `free`. |
| **generic** | A type or method with a type parameter: `List<T>`, `T Max<T>(...)`. |
| **global using** | `global using System.Text;` imports a namespace in every file of the project. |

## H–L

| Term | Meaning |
|---|---|
| **heap vs stack** | Reference-type objects live on the heap; locals and value types usually live on the stack or inline. |
| **host** | The object that wires up DI, configuration and logging for an app: `Host.CreateApplicationBuilder` or `WebApplication.CreateBuilder`. |
| **immutable** | Can't change after it's made: `string`, `init`-only properties, records with positional parameters. |
| **implicit usings** | `<ImplicitUsings>enable</ImplicitUsings>` imports `System`, `System.Linq`, `System.Collections.Generic` and friends automatically. |
| **indexer** | `this[...]` lets an object be used like an array. See [operators and indexers](/reference/operators-and-indexers). |
| **init accessor** | `{ get; init; }`: settable only in an object initializer. |
| **interface** | A contract of members a type promises to provide. A class can implement many. |
| **interpolated string** | `$"HP: {hp}"`. See [strings](/reference/strings). |
| **IQueryable vs IEnumerable** | `IQueryable` builds a query a database runs (EF Core); `IEnumerable` runs in memory. |
| **iterator** | A method using `yield return` to produce a sequence lazily. See [iterators](/reference/iterators-and-yield). |
| **JIT** | The just-in-time compiler that turns IL into machine code when a method first runs. |
| **IL (intermediate language)** | What the C# compiler produces inside an assembly; the runtime compiles it to machine code. |
| **lambda** | An inline function: `x => x * 2`. |
| **LINQ** | Language Integrated Query: `Where`, `Select`, `GroupBy` and friends over any sequence. See [LINQ](/reference/linq). |
| **local function** | A method declared inside another method. |
| **lock** | `lock (obj) { }` lets one thread at a time into a block. .NET 9+ has a dedicated `System.Threading.Lock` type. |

## M–O

| Term | Meaning |
|---|---|
| **managed code** | Code the CLR runs, with memory managed by the GC. |
| **method** | A named block of code on a type. See [methods](/reference/methods-and-parameters). |
| **middleware** | In ASP.NET Core, a step in the request pipeline (`app.UseAuthentication()` and so on). |
| **minimal API** | ASP.NET Core endpoints written as `app.MapGet("/path", handler)`. See [minimal APIs](/reference/minimal-apis). |
| **namespace** | A name that groups types, like `System.IO`. |
| **null-forgiving operator** | `value!` tells the compiler "this isn't null"; it adds no check at run time. |
| **nullable reference types (NRT)** | With `<Nullable>enable</Nullable>`, `string` can't be null but `string?` can, and the compiler warns. See [null handling](/reference/null-handling). |
| **nullable value type** | `int?`, short for `Nullable<int>`: a value type that may also be null. |
| **NuGet** | The package manager for .NET. See [NuGet and project files](/reference/nuget-and-project-files). |
| **object initializer** | `new Hero { Name = "Ash", Hp = 10 }`. |
| **options pattern** | Binding a config section to a class and injecting `IOptions<T>`. See [configuration](/reference/configuration-and-options). |
| **overload** | Several methods with the same name and different parameters. |
| **override** | Replacing a `virtual` or `abstract` member in a subclass. |

## P–R

| Term | Meaning |
|---|---|
| **partial** | A type or member split across files, often so generated code and your code can live side by side. |
| **pattern matching** | Testing a value's shape: `is`, `switch`, property and list patterns. See [pattern matching](/reference/pattern-matching). |
| **property** | A field-like member with `get`/`set` logic. |
| **record** | A type with value equality and a built-in `ToString`, `with` and deconstruction. See [records](/reference/records-and-structs). |
| **ref / out / in** | Pass a variable by reference: `ref` reads and writes, `out` must be assigned by the method, `in` is read-only. |
| **reflection** | Inspecting types and members at run time (`typeof(T).GetProperties()`). |
| **Roslyn** | The C# compiler, also behind analyzers and source generators. |
| **runtime** | The installed engine that runs apps (`Microsoft.NETCore.App`). The **SDK** includes it plus build tools. |

## S–T

| Term | Meaning |
|---|---|
| **scope (DI)** | Singleton (one for the app), scoped (one per request) or transient (new every time). |
| **sealed** | A class nobody can inherit from, or an override nobody can override again. |
| **SDK** | The .NET Software Development Kit: compiler, `dotnet` CLI, templates and a runtime. |
| **source generator** | Code that runs inside the compiler and adds C# to your build (used by System.Text.Json, regex, logging). |
| **Span<T>** | A window onto contiguous memory (array, string, stack) with no copying. |
| **static** | Belongs to the type, not an instance: `Math.Max`, `static class Helpers`. |
| **string interpolation** | See interpolated string. |
| **struct** | A value type: copied on assignment, good for small data. |
| **switch expression** | `x switch { 1 => "one", _ => "many" }`. |
| **Task / Task<T>** | An operation that finishes later, which you `await`. `ValueTask` is a cheaper variant for hot paths. |
| **ternary** | `cond ? a : b`. |
| **top-level statements** | A `Program.cs` with code straight away and no `Main` method. |
| **tuple** | A light group of values: `(int X, int Y)`. |
| **type inference** | `var` and generic calls let the compiler work out the type. |

## U–Z

| Term | Meaning |
|---|---|
| **union type** | C# 15: `union Pet(Cat, Dog);` is a value that is exactly one of the listed types, and `switch` must handle each. See [unions](/reference/unions-and-closed-hierarchies). |
| **unmanaged** | Code or memory outside the GC's control (native libraries, pointers in `unsafe` code). |
| **using directive** | `using System.Text;` imports a namespace. |
| **using statement / declaration** | `using var file = File.OpenRead(p);` disposes the object at the end of the scope. |
| **value type vs reference type** | Value types (`int`, `struct`, `enum`) are copied; reference types (`class`, `string`, arrays) share one object. |
| **var** | Let the compiler infer a local variable's type. The variable is still strongly typed. |
| **virtual** | A member subclasses may override. |
| **with expression** | `hero with { Hp = 5 }` copies a record (or struct) with some values changed. |
| **workload** | Optional SDK parts such as `maui` or `wasm-tools`: `dotnet workload install`. |
| **yield** | `yield return x;` produces the next item from an iterator; `yield break;` ends it. |

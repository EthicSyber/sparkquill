---
title: C# and .NET versions
group: Start here
summary: Which C# version shipped with which .NET, what each one added, and how to tell which features your project can use.
---
## How versions fit together

- **.NET** (the runtime and libraries) ships every November. Even numbers are **LTS** (3 years of support), odd numbers are **STS** (2 years).
- **C#** (the language) ships alongside it. Your project's `<TargetFramework>` picks the default C# version, so `net11.0` means C# 15.
- **The SDK** is what you install. One SDK can build for older targets.

```bash
dotnet --list-sdks          # what's installed
dotnet --version            # the SDK this folder uses (see global.json)
```

| .NET | Released | Support | C# |
|---|---|---|---|
| .NET 11 | Nov 2026 | STS | 15 |
| .NET 10 | Nov 2025 | LTS | 14 |
| .NET 9 | Nov 2024 | STS | 13 |
| .NET 8 | Nov 2023 | LTS | 12 |
| .NET 6 | Nov 2021 | LTS (ended) | 10 |

> [!TIP]
> Learning? Use the newest SDK. Shipping something that must run for years? Target the current LTS.

## C# 15 (.NET 11)

- **Union types**: `public union Pet(Cat, Dog, Bird);` and exhaustive `switch`. See [unions](/reference/unions-and-closed-hierarchies).
- **Closed hierarchies**: `public closed record class JobStatus;` so only your assembly can add cases.
- **Extension indexers** inside `extension(...)` blocks. See [extension members](/reference/extension-members).
- **Labeled `break` and `continue`**: `outer: foreach (...) { ... continue outer; }`.
- **Collection expression arguments**: `List<string> names = [with(capacity: 100), .. values];`.

## C# 14 (.NET 10)

- **Extension members**: `extension(T receiver) { ... }` blocks with extension properties, operators and static members.
- **The `field` keyword** in property accessors: `set => field = value.Trim();`.
- **Null-conditional assignment**: `hero?.Name = "Ash";` only assigns when `hero` isn't null.
- **`nameof` with unbound generics**: `nameof(List<>)`.
- **Implicit span conversions**: arrays convert to `Span<T>` / `ReadOnlySpan<T>` automatically.
- **Lambda parameter modifiers** without types: `(out result) => ...`.
- **Partial constructors and events.**

## C# 13 (.NET 9)

- `params` works with any collection type: `params ReadOnlySpan<int> xs`.
- The new `System.Threading.Lock` type with `lock`.
- `\e` escape for the ESC character; implicit index `^` in object initializers.

## C# 12 (.NET 8)

- **Primary constructors** for classes and structs: `class Hero(string name)`.
- **Collection expressions**: `[1, 2, 3]`, spread `..`.
- Default values for lambda parameters; alias any type with `using`.

## C# 11 and earlier, in one breath

- **11**: raw string literals `"""…"""`, list patterns `[1, .., 9]`, `required` members, generic math, UTF-8 literals `"hi"u8`, `file` types.
- **10**: file-scoped namespaces, `global using`, record structs, constant interpolated strings.
- **9**: records, `init`, top-level statements, pattern combinators `and`/`or`/`not`, target-typed `new()`.
- **8**: nullable reference types, switch expressions, `using` declarations, async streams, ranges `1..3`, default interface methods.
- **7.x**: tuples, `out var`, pattern matching with `is`, local functions, `ref` returns, `Span<T>`.

## Pinning a version

```xml
<!-- in the .csproj: normally leave LangVersion out and let the target pick -->
<TargetFramework>net11.0</TargetFramework>
<LangVersion>preview</LangVersion>   <!-- only to try next year's features early -->
```

```json
// global.json: pin the SDK for everyone who builds this folder
{ "sdk": { "version": "11.0.100", "rollForward": "latestFeature" } }
```

> [!PITFALL]
> "Feature X is not available in C# 12" means your `TargetFramework` (or `LangVersion`) is older than the feature. Raise the target rather than setting `LangVersion` to something the runtime doesn't support.

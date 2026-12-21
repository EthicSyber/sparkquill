---
title: Attributes and reflection
group: Types and objects
summary: The built-in attributes you'll meet, writing your own, reading them with reflection, inspecting types at run time, and when to use a source generator instead.
---
## Using attributes

Attributes are metadata in square brackets. They don't run by themselves; the compiler, a framework or your own code reads them.

```csharp
[Obsolete("Use LoadAsync instead.")]
public string Load() => "";

[Flags] public enum Perm { None = 0, Read = 1, Write = 2 }

public record Signup(
    [property: Required, EmailAddress] string Email,
    [property: Range(13, 120)] int Age);

[HttpGet("/heroes/{id}")]              // ASP.NET Core routing
[JsonPropertyName("hp")]               // System.Text.Json naming
[Fact]                                 // xUnit test
```

The `Attribute` suffix is optional: `[Obsolete]` is `ObsoleteAttribute`.

## Attributes you'll meet often

| Attribute | Namespace | What it does |
|---|---|---|
| `[Obsolete]` | `System` | compiler warning (or error) when used |
| `[Flags]` | `System` | enum values combine with `|` and print as `Read, Write` |
| `[Serializable]`, `[NonSerialized]` | `System` | legacy serialisers only |
| `[JsonPropertyName]`, `[JsonIgnore]` | `System.Text.Json.Serialization` | control JSON names and fields |
| `[Required]`, `[Range]`, `[StringLength]`, `[EmailAddress]` | `System.ComponentModel.DataAnnotations` | validation (ASP.NET Core, Blazor forms) |
| `[CallerMemberName]`, `[CallerArgumentExpression]` | `System.Runtime.CompilerServices` | the compiler fills in the caller's name or expression |
| `[NotNullWhen(true)]`, `[MemberNotNull]` | `System.Diagnostics.CodeAnalysis` | help the null checker |
| `[DebuggerDisplay]` | `System.Diagnostics` | what the debugger shows for an object |
| `[GeneratedRegex]`, `[LoggerMessage]`, `[JsonSerializable]` | various | trigger source generators |
| `[Fact]`, `[Theory]`, `[InlineData]` | `Xunit` | tests |

## Writing your own

```csharp
[AttributeUsage(AttributeTargets.Property, AllowMultiple = false)]
public sealed class CsvColumnAttribute(string name) : Attribute
{
    public string Name { get; } = name;
    public int Order { get; init; }
}

public class Row
{
    [CsvColumn("player", Order = 1)] public string Player { get; set; } = "";
    [CsvColumn("score", Order = 2)]  public int Score { get; set; }
}
```

Attribute arguments must be compile-time constants: numbers, strings, `typeof(...)`, enums or arrays of those.

## Reading them with reflection

```csharp
using System.Reflection;

var columns = typeof(Row).GetProperties()
    .Select(p => (Prop: p, Col: p.GetCustomAttribute<CsvColumnAttribute>()))
    .Where(x => x.Col is not null)
    .OrderBy(x => x.Col!.Order)
    .ToList();

string header = string.Join(",", columns.Select(c => c.Col!.Name));        // player,score
string Line(Row r) => string.Join(",", columns.Select(c => c.Prop.GetValue(r)));
```

## Reflection basics

```csharp
Type t = typeof(Row);              // from a type name
Type t2 = row.GetType();           // from an object at run time

t.Name                             // "Row"
t.FullName                         // "MyApp.Row"
t.GetProperties()                  // public instance properties
t.GetMethods(BindingFlags.Public | BindingFlags.Static)
t.IsAssignableTo(typeof(IDisposable))
Activator.CreateInstance(t)        // new Row() without knowing the type at compile time
t.GetMethod("Load")?.Invoke(obj, null)
```

> [!PITFALL]
> Reflection is slow compared with normal calls, skips compile-time checks (a renamed property breaks silently), and doesn't work well with trimming and Native AOT. Use it for tooling and start-up scanning, not in hot loops.

## Source generators instead

Many libraries now use attributes as **input to a source generator**, which writes normal C# at build time: no reflection at run time, AOT-friendly, and errors show up in the build.

```csharp
public partial class Patterns
{
    [GeneratedRegex(@"^\d{3}-\d{4}$")]
    public static partial Regex Phone();
}

[JsonSerializable(typeof(Row))]
public partial class AppJson : JsonSerializerContext;   // JsonSerializer.Serialize(row, AppJson.Default.Row)
```

> [!NOTE]
> Attributes don't wrap or run anything: they're labels that other code (a serializer, a test runner, your own reflection) can read. Reflection is how code inspects types, properties and attributes at run time.

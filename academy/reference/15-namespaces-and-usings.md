---
title: Namespaces, usings and Program.cs
group: Basics
summary: How namespaces organise code, using directives, global and implicit usings, aliases, static imports, and top-level statements versus Main.
---
## Namespaces

```csharp
namespace PocketQuest.Combat;            // file-scoped (C# 10+): applies to the whole file

public class Battle { }
```

The older block form still works: `namespace PocketQuest.Combat { ... }`. Use one namespace per file and match it to the folder: `Combat/Battle.cs` → `PocketQuest.Combat`.

The **full name** of the class above is `PocketQuest.Combat.Battle`.

## using directives

```csharp
using System.Text;                       // now StringBuilder works without System.Text.
using PocketQuest.Combat;
using static System.Math;                // call Max, Min, PI without "Math."
using Json = System.Text.Json.JsonSerializer;   // alias
using Point = (int X, int Y);            // C# 12+: alias any type, even a tuple

double r = Max(2.0, PI);
string s = Json.Serialize(new { A = 1 });
```

## global and implicit usings

```csharp
// GlobalUsings.cs: applies to every file in the project
global using System.Text.Json;
global using PocketQuest.Core;
```

With `<ImplicitUsings>enable</ImplicitUsings>` (on in new projects) the SDK adds these for a console app:

`System`, `System.Collections.Generic`, `System.IO`, `System.Linq`, `System.Net.Http`, `System.Threading`, `System.Threading.Tasks`

Web projects also get `Microsoft.AspNetCore.*` and `Microsoft.Extensions.*` namespaces. Add or remove some in the `.csproj`:

```xml
<ItemGroup>
  <Using Include="System.Text" />
  <Using Remove="System.Net.Http" />
</ItemGroup>
```

## Top-level statements vs Main

```csharp
// Program.cs, modern style: statements first, then types (if any)
var game = new Game();
await game.RunAsync(args);               // args, await and return all work
return 0;
```

```csharp
// Classic style, still valid and needed in some templates
namespace PocketQuest;

public static class Program
{
    public static async Task<int> Main(string[] args)
    {
        await new Game().RunAsync(args);
        return 0;
    }
}
```

Only **one** file per project may have top-level statements. Types you declare in that file must come after the statements.

## Access across projects

| Modifier | Visible to |
|---|---|
| `public` | any project that references this one |
| `internal` (the default for top-level types) | this project only |
| `file` | this file only (C# 11+) |

> [!PITFALL]
> CS0246 "The type or namespace name 'X' could not be found" usually means a missing `using`, a missing `<ProjectReference>`, or a missing NuGet package. See [compiler errors](/reference/compiler-errors).

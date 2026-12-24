---
title: "F1.2: Why is this package here?"
group: "Level 1: Solid (flarelock)"
summary: Read the lock files that NuGet writes, turn them into a graph, and find out which of your choices brought a package in - without trying every way through.
decks: [csharp]
labs: [csharp-linq-drills, dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

```text
$ flarelock list
Shop.Data/Shop.Data.csproj, net11.0: you chose 1 and got 23
Shop.Tools/Shop.Tools.csproj: not checked, has no packages.lock.json
Shop.Web/Shop.Web.csproj, net11.0: you chose 3 and got 26
$ flarelock why Azure.Identity
Shop.Data/Shop.Data.csproj, net11.0: Microsoft.Data.SqlClient > Azure.Identity 1.7.0
Shop.Tools/Shop.Tools.csproj: not checked, has no packages.lock.json
Shop.Web/Shop.Web.csproj, net11.0: shop.data > Microsoft.Data.SqlClient > Azure.Identity 1.7.0
$ echo $?
2
```

You chose one package and got 23. When one of the other 22 has a hole, the first thing you'll want to know is where it comes from.

## What you'll learn

- Reading JSON that somebody else writes, and that may be damaged
- C# 15 unions: a result that's one of several things, and a compiler that knows it
- Walking through a graph, and why "try everything" fails
- Exit codes that never lie to a script

## Step 1: a shop to practise on

You need something to look at. Make this next to the `flarelock` folder, or use your own projects:

`shop/Shop.Web/Shop.Web.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="log4net" Version="2.0.8" />
    <PackageReference Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="8.0.0" />
    <PackageReference Include="Newtonsoft.Json" Version="13.0.3" />
    <ProjectReference Include="../Shop.Data/Shop.Data.csproj" />
  </ItemGroup>
</Project>
```

`shop/Shop.Data/Shop.Data.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.Data.SqlClient" Version="5.1.0" />
  </ItemGroup>
</Project>
```

`shop/Shop.Tools/Shop.Tools.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Newtonsoft.Json" Version="9.0.1" />
  </ItemGroup>
</Project>
```

```console
$ cd shop
$ dotnet restore Shop.Web
```

These versions are old on purpose, and `restore` prints a page of warnings about it. Don't run a real shop on them.

Shop.Web and Shop.Data now have a `packages.lock.json`. Shop.Tools doesn't, because its project file doesn't ask for one. Leave it so.

This is a part of the one in Shop.Web:

```json
{
  "version": 1,
  "dependencies": {
    "net11.0": {
      "log4net": {
        "type": "Direct",
        "requested": "[2.0.8, )",
        "resolved": "2.0.8",
        "contentHash": "N41MQGHZImiCfn0cUuSBjZxrcNfIQCuCgQP0rpgB3J/NWponEh3lc1LxJEuIsPAR9Oc1jVvfkNNFCY1C5hf9LA=="
      },
      "System.IdentityModel.Tokens.Jwt": {
        "type": "Transitive",
        "resolved": "7.0.3",
        "contentHash": "caEe+OpQNYNiyZb+DJpUVROXoVySWBahko2ooNfUcllxa9ZQUM8CgM/mDjP6AoFn6cQU9xMmG+jivXWub8cbGg==",
        "dependencies": {
          "Microsoft.IdentityModel.JsonWebTokens": "7.0.3",
          "Microsoft.IdentityModel.Tokens": "7.0.3"
        }
      }
    }
  }
}
```

It says what you asked for (`requested`), what you got (`resolved`), and who needs whom. That's everything we want, and nobody has to build or run the project to read it.

## Step 2: a name is not a string

Is `log4net` the same package as `Log4Net`? For NuGet, yes. For `==` on two strings, no. If one place in the program forgets that, a hole gets lost.

You could write `StringComparison.OrdinalIgnoreCase` everywhere and never forget it. Or give the name a type that knows:

```csharp
public readonly record struct PackageId(string Name) : IComparable<PackageId>
{
    public bool Equals(PackageId other) => string.Equals(Name, other.Name, StringComparison.OrdinalIgnoreCase);

    public override int GetHashCode() => StringComparer.OrdinalIgnoreCase.GetHashCode(Name);
```

A record struct makes its own `Equals`, and we replace it. Now every dictionary, every `==` and every `GroupBy` does the right thing. There's a second gain: a method that wants a `PackageId` can't be given a version or a path by mistake.

It costs nothing at run time. The struct is exactly as big as the string reference inside it.

## Step 3: JSON from outside

Two layers again. First, records that look like the file. Everything in them can be missing, so everything is nullable:

```csharp
private sealed record FileJson(int? Version, Dictionary<string, Dictionary<string, EntryJson>>? Dependencies);

private sealed record EntryJson(string? Type, string? Resolved, Dictionary<string, string>? Dependencies);
```

They're `private`. No other class ever sees a half-checked entry. The method turns them into our own types, or refuses:

```csharp
private static LockedPackage ToPackage(string name, EntryJson entry)
{
    Origin origin = entry.Type switch
    {
        "Direct" => Origin.Chosen,
        "Transitive" or "CentralTransitive" => Origin.Pulled,
        "Project" => Origin.Project,
        _ => throw new LockFileException($"has an entry of an unknown type: {name}, {entry.Type ?? "(none)"}"),
    };
    PackageVersion? version = null;
    if (origin != Origin.Project && !PackageVersion.TryParse(entry.Resolved, out version))
    {
        throw new LockFileException($"has no readable version for {name}: {entry.Resolved ?? "(none)"}");
    }
    PackageId[] needs = [.. entry.Dependencies?.Keys.Select(id => new PackageId(id)) ?? []];
    return new LockedPackage(new PackageId(name), version, origin, needs);
}
```

Look at the last line of the `switch`. A type we've never heard of is an error. It would be easy to write `_ => Origin.Pulled` and move on. But NuGet will invent something new one day, and then a program that guesses would be wrong in silence.

The same goes for the version number at the top of the file. We know 1 and 2. For a 3 the answer is "I don't know that one", and not a try.

> [!PITFALL]
> Some projects are built for several systems, and then the file has sections such as `net11.0/win-x64`. Such a section only lists what's **different** on Windows. Read on its own, most of its packages have no visible reason to be there. `Parse` lays it over the common section, and a test makes sure of it. You only find this out by looking at real files, not at one example.

## Step 4: one of two things

What can come out of reading a project? Either its packages, or a reason why we can't say anything. How do you write that as a return type?

- `null` for "couldn't read it" loses the reason, and somebody will forget to check.
- An exception ends the loop, and the other 40 projects aren't looked at.
- A class with `Graphs` and `Error`, where one is always null, invites you to read the wrong one.

C# 15 has a type for it, a **union**. It's one of the types in the brackets, and nothing else:

```csharp
/// <summary>A project whose packages we know.</summary>
public sealed record LockedProject(string Name, string LockPath, IReadOnlyList<PackageGraph> Graphs);

/// <summary>A project we can say nothing about.</summary>
public sealed record UnreadProject(string Name, string Reason);

public union FoundProject(LockedProject, UnreadProject);
```

You return either record, and it becomes a `FoundProject` by itself:

```csharp
/// <summary>Every project in this folder and below, in the order of their paths.</summary>
public static IEnumerable<FoundProject> Find(string folder)
{
    foreach (string project in ProjectFiles(folder))
    {
        string name = Path.GetRelativePath(folder, project);
        string? lockPath = LockFor(project);
        if (lockPath is null)
        {
            yield return new UnreadProject(name, "has no packages.lock.json");
            continue;
        }
        yield return Read(name, lockPath);
    }
}

private static FoundProject Read(string name, string lockPath)
{
    try
    {
        return new LockedProject(name, lockPath, LockFile.Parse(File.ReadAllText(lockPath)));
    }
    catch (Exception problem) when (problem is LockFileException or IOException or UnauthorizedAccessException)
    {
        return new UnreadProject(name, $"its lock file {(problem is LockFileException ? problem.Message : "can't be read: " + problem.Message)}");
    }
}
```

`Read` catches exactly three kinds of exceptions: our own, and the two that the file system throws. It doesn't catch `Exception`. A mistake in our code shouldn't look like a damaged file.

And `Find` uses `yield return`. It hands out one project at a time, so the first result is on the screen while the program is still searching.

> [!NOTE]
> A project **without** a lock file is reported, too. That's the most important line in `Find`. A scanner that skips what it can't read tells you "all fine" about projects it never opened.

## Step 5: the graph

Packages that need packages are a **graph**: things, and arrows between them. This is a part of the real one:

```text
JwtBearer     -> OpenIdConnect
OpenIdConnect -> Protocols, Jwt
Protocols     -> Tokens
Jwt           -> JsonWebTokens, Tokens
JsonWebTokens -> Tokens
```

"Why is `Tokens` here?" has three answers already. The most useful one is the shortest, from something you chose to the package.

## Break it: try every way

The obvious solution follows each arrow, notes every way that arrives, and takes the shortest. With six packages that's fine. Here's a graph with 3 packages per layer, where each needs all 3 of the next layer:

```csharp
using System.Diagnostics;

// Every way through a graph with 3 packages per layer, where each needs all 3 of the next layer.
static IEnumerable<string[]> AllWays(int layer, int layers, string[] way)
{
    if (layer == layers) { yield return way; yield break; }
    for (int number = 0; number < 3; number++)
    {
        foreach (string[] longer in AllWays(layer + 1, layers, [.. way, $"P{layer}.{number}"])) yield return longer;
    }
}

foreach (int layers in (int[])[10, 12, 14, 16])
{
    long start = Stopwatch.GetTimestamp();
    int ways = AllWays(0, layers, []).Count();
    Console.WriteLine($"{layers * 3} packages: {ways,9:N0} ways, {Stopwatch.GetElapsedTime(start).TotalSeconds:F2} s");
}
```

```text
$ dotnet run -c Release ways.cs
30 packages:    59,049 ways, 0.07 s
36 packages:   531,441 ways, 0.58 s
42 packages: 4,782,969 ways, 1.10 s
48 packages: 43,046,721 ways, 10.74 s
```

Six more packages, and nine times the ways. With 60 packages you'd wait a quarter of an hour, and with 90 more than a year.

"But my projects don't look like that." I looked at a real one: a library for .NET Standard 2.0 that chooses a single package, `System.Net.Http`. With the settings that were usual for years, it gets 50 packages. There are **2,778 different ways** to one of them.

The way out is one observation: once you've reached a package on the shortest way, you never have to go there again. So look at everything one step away, then two steps, then three, and **remember where you've been**:

```csharp
/// <summary>The shortest way from something you chose to this package. Empty if the package isn't here.</summary>
public IReadOnlyList<PackageId> Why(PackageId wanted)
{
    var cameFrom = new Dictionary<PackageId, PackageId?>();
    var waiting = new Queue<PackageId>();
    foreach (LockedPackage start in _entries.Values.Where(entry => entry.Origin != Origin.Pulled).OrderBy(entry => entry.Origin).ThenBy(entry => entry.Id))
    {
        cameFrom[start.Id] = null;
        waiting.Enqueue(start.Id);
    }
    while (waiting.TryDequeue(out PackageId current))
    {
        if (current == wanted) return WayTo(current, cameFrom);
        foreach (PackageId next in _entries[current].Needs)
        {
            // Some needs aren't in the lock file, because .NET itself already has them.
            if (_entries.ContainsKey(next) && cameFrom.TryAdd(next, current)) waiting.Enqueue(next);
        }
    }
    return [];
}

private static List<PackageId> WayTo(PackageId end, Dictionary<PackageId, PackageId?> cameFrom)
{
    List<PackageId> way = [];
    for (PackageId? step = end; step is { } id; step = cameFrom[id]) way.Add(id);
    way.Reverse();
    return way;
}
```

This is called breadth-first search. `cameFrom` does two jobs. It says "I've been here", and it says from where, so the way can be read backwards at the end. `TryAdd` does both in one step: it returns `false` if the package is there already.

Every package enters the queue once, at most. This test has 3^40 ways through, a number with 20 digits, and it runs in a few milliseconds:

```csharp
[Fact]
public void A_big_graph_with_many_ways_is_no_problem()
{
    // 40 layers of 3 packages, and each needs all 3 of the next layer: 3^40 ways through.
    IEnumerable<LockedPackage> layers =
        from layer in Enumerable.Range(0, 40)
        from number in Enumerable.Range(0, 3)
        select new LockedPackage(new PackageId($"P{layer}.{number}"), PackageVersion.Parse("1.0.0"), layer == 0 ? Origin.Chosen : Origin.Pulled,
            layer == 39 ? [] : [.. Enumerable.Range(0, 3).Select(next => new PackageId($"P{layer + 1}.{next}"))]);

    Assert.Equal(40, new PackageGraph("net11.0", layers).Why(new PackageId("P39.2")).Count);
}
```

## Step 6: commands

`System.CommandLine` reads the arguments, writes the help, and checks what people type:

```console
$ dotnet add Flarelock package System.CommandLine
```

```csharp
var folder = new Argument<DirectoryInfo>("folder") { Description = "Where to look for projects", DefaultValueFactory = _ => new DirectoryInfo(".") };
folder.AcceptExistingOnly();
var list = new Command("list", "How many packages does each project get?") { folder };
list.SetAction(parsed => commands.List(parsed.GetRequiredValue(folder).FullName));
```

`Program.cs` only knows how commands are typed. What they do is in the class `Commands`, and that writes to a `TextWriter`. In the program it's the console. In a test it's a `StringWriter`, and the test can read what was "printed".

## Step 7: exit codes

A script sees only a number. Ours has three:

```csharp
namespace Flarelock;

/// <summary>What a script learns from us. The higher number wins.</summary>
public static class ExitCode
{
    public const int Ok = 0;
    public const int Found = 1;            // there's something to do
    public const int CouldNotCheck = 2;    // we don't know, and that's worse
}
```

**2 beats 1.** If one project couldn't be read, you don't know what's in it, and "I'm not sure" is worse than "I found something".

There's a trap here, and I walked into it. When you type a command wrong, `System.CommandLine` returns 1. In our program, 1 means "holes found". A CI job with a typing mistake would look like one that did its work. So `Program.cs` corrects it:

```csharp
ParseResult parsed = root.Parse(args);
int exitCode = await parsed.InvokeAsync(new InvocationConfiguration { EnableDefaultExceptionHandler = false });
// The library answers a typing mistake with 1. For us, 1 means that something was found.
return parsed.Errors.Count > 0 ? ExitCode.CouldNotCheck : exitCode;
```

> [!TIP]
> Typing `dotnet run --project ...` gets old. Publish the program to a folder with `dotnet publish Flarelock -o ~/tools` and put that folder in your `PATH`. In F1.5 you'll make a proper tool of it.

## Practice

**1.** Why does `Why` start with your own projects as well as the packages you chose?

:::answer
Shop.Web uses Shop.Data, and Shop.Data chose `Microsoft.Data.SqlClient`. In Shop.Web's lock file that package is "Transitive", and only `shop.data` needs it. If the search started with chosen packages alone, it would find no way there.
:::

**2.** Shop.Data uses version 6.24.0 of a package, and Shop.Web uses 7.0.3 of the same one. Write a command `twice` that lists packages with more than one version, and who uses which.

:::hint
Collect all packages of all projects with one LINQ query, and group them by `Id`. `found.Value as LockedProject` gives you the project, or null.
:::

:::solution
In `Commands`:

```csharp
public int Twice(string folder)
{
    var all =
        from found in ProjectFinder.Find(folder)
        let project = found.Value as LockedProject
        where project is not null
        from graph in project.Graphs
        from package in graph.Packages
        group (project.Name, package.Version) by package.Id into uses
        where uses.Select(use => use.Version).Distinct().Count() > 1
        orderby uses.Key
        select uses;
    foreach (var uses in all)
    {
        output.WriteLine(uses.Key);
        foreach (var version in uses.GroupBy(use => use.Version).OrderBy(version => version.Key))
        {
            output.WriteLine($"  {version.Key}: {string.Join(", ", version.Select(use => use.Name).Distinct())}");
        }
    }
    return ExitCode.Ok;
}
```

In `Program.cs`, and add `twice` to the root command:

```csharp
var twice = new Command("twice", "Which packages do you have in several versions?") { folder };
twice.SetAction(parsed => commands.Twice(parsed.GetRequiredValue(folder).FullName));
```

```text
$ flarelock twice
Microsoft.IdentityModel.Abstractions
  6.24.0: Shop.Data/Shop.Data.csproj
  7.0.3: Shop.Web/Shop.Web.csproj
...
```

Since `PackageVersion` sorts itself and works as a key, the query needs no special cases. That's what F1.1 was for.
:::

**3.** `ProjectFinder` doesn't follow links to other folders. What could happen if it did?

:::answer
A link can point to a folder further up. Then the search goes round in circles until the path is too long.
:::

## The files

:::solution Flarelock.Core/PackageId.cs
```csharp
namespace Flarelock.Core;

/// <summary>The name of a package. NuGet doesn't care about capitals: log4net and Log4Net are one package.</summary>
public readonly record struct PackageId(string Name) : IComparable<PackageId>
{
    public bool Equals(PackageId other) => string.Equals(Name, other.Name, StringComparison.OrdinalIgnoreCase);

    public override int GetHashCode() => StringComparer.OrdinalIgnoreCase.GetHashCode(Name);

    public int CompareTo(PackageId other) => string.Compare(Name, other.Name, StringComparison.OrdinalIgnoreCase);

    public override string ToString() => Name;

    public static bool operator <(PackageId a, PackageId b) => a.CompareTo(b) < 0;
    public static bool operator >(PackageId a, PackageId b) => a.CompareTo(b) > 0;
    public static bool operator <=(PackageId a, PackageId b) => a.CompareTo(b) <= 0;
    public static bool operator >=(PackageId a, PackageId b) => a.CompareTo(b) >= 0;
}
```
:::

:::solution Flarelock.Core/PackageGraph.cs
```csharp
namespace Flarelock.Core;

public enum Origin
{
    Chosen,        // written in the project file
    Pulled,        // came along with another package
    Project,       // not a package at all: another project of yours
}

public sealed record LockedPackage(PackageId Id, PackageVersion? Version, Origin Origin, IReadOnlyList<PackageId> Needs);

/// <summary>Everything one project gets for one framework, and who needs what.</summary>
public sealed class PackageGraph
{
    private readonly Dictionary<PackageId, LockedPackage> _entries;

    public PackageGraph(string framework, IEnumerable<LockedPackage> entries)
    {
        Framework = framework;
        _entries = entries.ToDictionary(entry => entry.Id);
    }

    public string Framework { get; }

    /// <summary>The packages, without your own projects.</summary>
    public IEnumerable<LockedPackage> Packages => _entries.Values.Where(entry => entry.Origin != Origin.Project).OrderBy(entry => entry.Id);

    /// <summary>The shortest way from something you chose to this package. Empty if the package isn't here.</summary>
    public IReadOnlyList<PackageId> Why(PackageId wanted)
    {
        var cameFrom = new Dictionary<PackageId, PackageId?>();
        var waiting = new Queue<PackageId>();
        foreach (LockedPackage start in _entries.Values.Where(entry => entry.Origin != Origin.Pulled).OrderBy(entry => entry.Origin).ThenBy(entry => entry.Id))
        {
            cameFrom[start.Id] = null;
            waiting.Enqueue(start.Id);
        }
        while (waiting.TryDequeue(out PackageId current))
        {
            if (current == wanted) return WayTo(current, cameFrom);
            foreach (PackageId next in _entries[current].Needs)
            {
                // Some needs aren't in the lock file, because .NET itself already has them.
                if (_entries.ContainsKey(next) && cameFrom.TryAdd(next, current)) waiting.Enqueue(next);
            }
        }
        return [];
    }

    private static List<PackageId> WayTo(PackageId end, Dictionary<PackageId, PackageId?> cameFrom)
    {
        List<PackageId> way = [];
        for (PackageId? step = end; step is { } id; step = cameFrom[id]) way.Add(id);
        way.Reverse();
        return way;
    }
}
```
:::

:::solution Flarelock.Core/LockFile.cs
```csharp
using System.Text.Json;

namespace Flarelock.Core;

/// <summary>The lock file is damaged, or it's one we don't understand.</summary>
public sealed class LockFileException(string message, Exception? inner = null) : Exception(message, inner);

/// <summary>Reads packages.lock.json, which NuGet writes next to a project.</summary>
public static class LockFile
{
    // What the JSON looks like. Anything can be missing, so everything can be null.
    private sealed record FileJson(int? Version, Dictionary<string, Dictionary<string, EntryJson>>? Dependencies);

    private sealed record EntryJson(string? Type, string? Resolved, Dictionary<string, string>? Dependencies);

    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web);

    public static IReadOnlyList<PackageGraph> Parse(string json)
    {
        FileJson? file;
        try
        {
            file = JsonSerializer.Deserialize<FileJson>(json, Options);
        }
        catch (JsonException problem)
        {
            throw new LockFileException($"isn't valid JSON (line {problem.LineNumber + 1})", problem);
        }
        if (file?.Version is not { } version) throw new LockFileException("doesn't say which version it is");
        if (version is not (1 or 2)) throw new LockFileException($"has version {version}, and this program knows 1 and 2");
        if (file.Dependencies is null) throw new LockFileException("has no dependencies section");

        List<PackageGraph> graphs = [];
        foreach ((string target, Dictionary<string, EntryJson> entries) in file.Dependencies)
        {
            // "net11.0/win-x64" only lists what's different on Windows. The rest is in "net11.0".
            Dictionary<string, EntryJson> all = target.Split('/') is [string framework, _] && file.Dependencies.TryGetValue(framework, out var common)
                ? new(common, StringComparer.OrdinalIgnoreCase)
                : [];
            foreach ((string name, EntryJson entry) in entries) all[name] = entry;
            graphs.Add(new PackageGraph(target, all.Select(pair => ToPackage(pair.Key, pair.Value))));
        }
        return graphs;
    }

    private static LockedPackage ToPackage(string name, EntryJson entry)
    {
        Origin origin = entry.Type switch
        {
            "Direct" => Origin.Chosen,
            "Transitive" or "CentralTransitive" => Origin.Pulled,
            "Project" => Origin.Project,
            _ => throw new LockFileException($"has an entry of an unknown type: {name}, {entry.Type ?? "(none)"}"),
        };
        PackageVersion? version = null;
        if (origin != Origin.Project && !PackageVersion.TryParse(entry.Resolved, out version))
        {
            throw new LockFileException($"has no readable version for {name}: {entry.Resolved ?? "(none)"}");
        }
        PackageId[] needs = [.. entry.Dependencies?.Keys.Select(id => new PackageId(id)) ?? []];
        return new LockedPackage(new PackageId(name), version, origin, needs);
    }
}
```
:::

:::solution Flarelock/ProjectFinder.cs
```csharp
using Flarelock.Core;

namespace Flarelock;

/// <summary>A project whose packages we know.</summary>
public sealed record LockedProject(string Name, string LockPath, IReadOnlyList<PackageGraph> Graphs);

/// <summary>A project we can say nothing about.</summary>
public sealed record UnreadProject(string Name, string Reason);

public union FoundProject(LockedProject, UnreadProject);

public static class ProjectFinder
{
    private static readonly HashSet<string> Skipped = new(StringComparer.OrdinalIgnoreCase) { "bin", "obj", "node_modules", ".git" };

    /// <summary>Every project in this folder and below, in the order of their paths.</summary>
    public static IEnumerable<FoundProject> Find(string folder)
    {
        foreach (string project in ProjectFiles(folder))
        {
            string name = Path.GetRelativePath(folder, project);
            string? lockPath = LockFor(project);
            if (lockPath is null)
            {
                yield return new UnreadProject(name, "has no packages.lock.json");
                continue;
            }
            yield return Read(name, lockPath);
        }
    }

    private static FoundProject Read(string name, string lockPath)
    {
        try
        {
            return new LockedProject(name, lockPath, LockFile.Parse(File.ReadAllText(lockPath)));
        }
        catch (Exception problem) when (problem is LockFileException or IOException or UnauthorizedAccessException)
        {
            return new UnreadProject(name, $"its lock file {(problem is LockFileException ? problem.Message : "can't be read: " + problem.Message)}");
        }
    }

    private static IEnumerable<string> ProjectFiles(string folder)
    {
        foreach (string file in Directory.EnumerateFiles(folder).Where(IsProject).Order(StringComparer.Ordinal)) yield return file;
        foreach (string child in Directory.EnumerateDirectories(folder).Order(StringComparer.Ordinal))
        {
            // A link to a folder further up would never end.
            if (Skipped.Contains(Path.GetFileName(child)) || new DirectoryInfo(child).LinkTarget is not null) continue;
            foreach (string file in ProjectFiles(child)) yield return file;
        }
    }

    private static bool IsProject(string file) => Path.GetExtension(file).ToUpperInvariant() is ".CSPROJ" or ".FSPROJ" or ".VBPROJ";

    // With several projects in one folder, NuGet puts the project's name into the file name.
    private static string? LockFor(string project)
    {
        string folder = Path.GetDirectoryName(project)!;
        string own = Path.Combine(folder, $"packages.{Path.GetFileNameWithoutExtension(project).Replace(' ', '_')}.lock.json");
        string shared = Path.Combine(folder, "packages.lock.json");
        return File.Exists(own) ? own : File.Exists(shared) ? shared : null;
    }
}
```
:::

:::solution Flarelock/Commands.cs
```csharp
using Flarelock.Core;

namespace Flarelock;

/// <summary>What the commands do. They write to `output`, so a test can read it.</summary>
public sealed class Commands(TextWriter output)
{
    public int Covers(string rangeText, IEnumerable<string> versions)
    {
        VersionRange range = VersionRange.Parse(rangeText);
        foreach (PackageVersion version in versions.Select(PackageVersion.Parse).Order())
        {
            output.WriteLine($"{version,-24} {(range.Contains(version) ? "yes" : "no")}");
        }
        return ExitCode.Ok;
    }

    public int List(string folder)
    {
        int result = ExitCode.Ok;
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            switch (found)
            {
                case LockedProject project:
                    foreach (PackageGraph graph in project.Graphs)
                    {
                        int all = graph.Packages.Count(), chosen = graph.Packages.Count(package => package.Origin == Origin.Chosen);
                        output.WriteLine($"{project.Name}, {graph.Framework}: you chose {chosen} and got {all}");
                    }
                    break;
                case UnreadProject project:
                    result = Unread(project);
                    break;
            }
        }
        return result;
    }

    public int Why(string packageName, string folder)
    {
        var wanted = new PackageId(packageName);
        int result = ExitCode.Ok;
        bool isFound = false;
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            switch (found)
            {
                case LockedProject project:
                    foreach (PackageGraph graph in project.Graphs)
                    {
                        IReadOnlyList<PackageId> way = graph.Why(wanted);
                        if (way.Count == 0) continue;
                        isFound = true;
                        PackageVersion? version = graph.Packages.FirstOrDefault(package => package.Id == wanted)?.Version;
                        output.WriteLine($"{project.Name}, {graph.Framework}: {string.Join(" > ", way)} {version}".TrimEnd());
                    }
                    break;
                case UnreadProject project:
                    result = Unread(project);
                    break;
            }
        }
        if (!isFound) output.WriteLine($"{wanted} isn't in any project that could be read");
        return result;
    }

    private int Unread(UnreadProject project)
    {
        output.WriteLine($"{project.Name}: not checked, {project.Reason}");
        return ExitCode.CouldNotCheck;
    }
}
```
:::

:::solution Flarelock/Program.cs (changed)
```csharp
using System.CommandLine;
using Flarelock;

var commands = new Commands(Console.Out);

var range = new Argument<string>("range") { Description = "For example \"[1.0.0, 2.0.0)\"" };
var versions = new Argument<string[]>("versions") { Arity = ArgumentArity.OneOrMore, Description = "The versions to look up" };
var covers = new Command("covers", "Which versions are in a range?") { range, versions };
covers.SetAction(parsed => commands.Covers(parsed.GetRequiredValue(range), parsed.GetRequiredValue(versions)));

var folder = new Argument<DirectoryInfo>("folder") { Description = "Where to look for projects", DefaultValueFactory = _ => new DirectoryInfo(".") };
folder.AcceptExistingOnly();
var list = new Command("list", "How many packages does each project get?") { folder };
list.SetAction(parsed => commands.List(parsed.GetRequiredValue(folder).FullName));

var package = new Argument<string>("package") { Description = "The name of a package" };
var why = new Command("why", "Which projects get this package, and through what?") { package, folder };
why.SetAction(parsed => commands.Why(parsed.GetRequiredValue(package), parsed.GetRequiredValue(folder).FullName));

var root = new RootCommand("Checks the packages of your .NET projects for known security holes") { covers, list, why };
try
{
    ParseResult parsed = root.Parse(args);
    int exitCode = await parsed.InvokeAsync(new InvocationConfiguration { EnableDefaultExceptionHandler = false });
    // The library answers a typing mistake with 1. For us, 1 means that something was found.
    return parsed.Errors.Count > 0 ? ExitCode.CouldNotCheck : exitCode;
}
catch (FormatException problem)
{
    Console.Error.WriteLine(problem.Message);
    return ExitCode.CouldNotCheck;
}
```
:::

:::solution Flarelock.Tests/Samples.cs
```csharp
namespace Flarelock.Tests;

/// <summary>Small lock files, written the way NuGet writes them.</summary>
public static class Samples
{
    // Web chose Auth and Log. Auth needs Tokens, and Tokens needs Json. Lib is another project, and it needs Json too.
    public const string Web = """
        {
          "version": 1,
          "dependencies": {
            "net11.0": {
              "Auth": { "type": "Direct", "requested": "[8.0.0, )", "resolved": "8.0.0", "dependencies": { "Tokens": "7.0.3" } },
              "Log": { "type": "Direct", "requested": "[2.0.8, )", "resolved": "2.0.8" },
              "Json": { "type": "Transitive", "resolved": "12.0.3" },
              "Tokens": { "type": "Transitive", "resolved": "7.0.3", "dependencies": { "Json": "12.0.3", "System.Runtime": "4.3.0" } },
              "lib": { "type": "Project" }
            },
            "net11.0/win-x64": {
              "Log": { "type": "Direct", "requested": "[2.0.8, )", "resolved": "2.0.8", "dependencies": { "Log.Windows": "1.0.0" } },
              "Log.Windows": { "type": "Transitive", "resolved": "1.0.0" }
            }
          }
        }
        """;
}

/// <summary>A folder that disappears with the test.</summary>
public sealed class TemporaryFolder : IDisposable
{
    public string Path { get; } = Directory.CreateTempSubdirectory("flarelock-").FullName;

    public string Write(string name, string text)
    {
        string file = System.IO.Path.Combine(Path, name);
        Directory.CreateDirectory(System.IO.Path.GetDirectoryName(file)!);
        File.WriteAllText(file, text);
        return file;
    }

    public void Dispose() => Directory.Delete(Path, recursive: true);
}
```
:::

:::solution Flarelock.Tests/GraphTests.cs
```csharp
using Flarelock.Core;

namespace Flarelock.Tests;

public class GraphTests
{
    private static string Why(PackageGraph graph, string id) => string.Join(" > ", graph.Why(new PackageId(id)));

    [Fact]
    public void The_lock_file_says_what_was_chosen_and_what_came_along()
    {
        PackageGraph graph = LockFile.Parse(Samples.Web)[0];

        Assert.Equal(["Auth Chosen 8.0.0", "Json Pulled 12.0.3", "Log Chosen 2.0.8", "Tokens Pulled 7.0.3"],
            graph.Packages.Select(package => $"{package.Id} {package.Origin} {package.Version}"));
    }

    [Fact]
    public void Why_shows_the_way_from_something_you_chose()
    {
        PackageGraph graph = LockFile.Parse(Samples.Web)[0];

        Assert.Equal("Auth > Tokens > Json", Why(graph, "json"));
        Assert.Equal("Log", Why(graph, "Log"));
        Assert.Equal("", Why(graph, "Nothing"));
        Assert.Equal("", Why(graph, "System.Runtime"));      // needed, but .NET itself has it
    }

    [Fact]
    public void A_platform_gets_the_common_packages_and_its_own()
    {
        PackageGraph windows = LockFile.Parse(Samples.Web)[1];

        Assert.Equal("net11.0/win-x64", windows.Framework);
        Assert.Equal("Auth > Tokens > Json", Why(windows, "Json"));
        Assert.Equal("Log > Log.Windows", Why(windows, "Log.Windows"));
    }

    [Fact]
    public void A_big_graph_with_many_ways_is_no_problem()
    {
        // 40 layers of 3 packages, and each needs all 3 of the next layer: 3^40 ways through.
        IEnumerable<LockedPackage> layers =
            from layer in Enumerable.Range(0, 40)
            from number in Enumerable.Range(0, 3)
            select new LockedPackage(new PackageId($"P{layer}.{number}"), PackageVersion.Parse("1.0.0"), layer == 0 ? Origin.Chosen : Origin.Pulled,
                layer == 39 ? [] : [.. Enumerable.Range(0, 3).Select(next => new PackageId($"P{layer + 1}.{next}"))]);

        Assert.Equal(40, new PackageGraph("net11.0", layers).Why(new PackageId("P39.2")).Count);
    }

    [Theory]
    [InlineData("""{ "version": 1, "dependencies": {""", "isn't valid JSON (line 1)")]
    [InlineData("""{ "version": 9, "dependencies": {} }""", "has version 9, and this program knows 1 and 2")]
    [InlineData("""{ "version": 1 }""", "has no dependencies section")]
    [InlineData("""{ "version": 1, "dependencies": { "net11.0": { "A": { "type": "Direct" } } } }""", "has no readable version for A: (none)")]
    [InlineData("""{ "version": 1, "dependencies": { "net11.0": { "A": { "type": "Odd", "resolved": "1.0.0" } } } }""", "has an entry of an unknown type: A, Odd")]
    [InlineData("null", "doesn't say which version it is")]
    public void A_file_we_do_not_understand_is_refused(string json, string message) =>
        Assert.Equal(message, Assert.Throws<LockFileException>(() => LockFile.Parse(json)).Message);
}
```
:::

:::solution Flarelock.Tests/CommandTests.cs
```csharp
namespace Flarelock.Tests;

public sealed class CommandTests : IDisposable
{
    private readonly TemporaryFolder _folder = new();
    private readonly StringWriter _output = new() { NewLine = "\n" };

    public void Dispose() => _folder.Dispose();

    [Fact]
    public void List_counts_and_says_what_it_could_not_read()
    {
        _folder.Write("Web/Web.csproj", "");
        _folder.Write("Web/packages.lock.json", Samples.Web);
        _folder.Write("Tool/Tool.csproj", "");
        _folder.Write("Web/obj/Copy.csproj", "");

        int exitCode = new Commands(_output).List(_folder.Path);

        Assert.Equal(ExitCode.CouldNotCheck, exitCode);
        Assert.Equal($"""
            {Path.Combine("Tool", "Tool.csproj")}: not checked, has no packages.lock.json
            {Path.Combine("Web", "Web.csproj")}, net11.0: you chose 2 and got 4
            {Path.Combine("Web", "Web.csproj")}, net11.0/win-x64: you chose 2 and got 5

            """.ReplaceLineEndings("\n"), _output.ToString());
    }

    [Fact]
    public void Two_projects_in_one_folder_have_their_own_lock_files()
    {
        _folder.Write("A One.csproj", "");
        _folder.Write("packages.A_One.lock.json", Samples.Web);
        _folder.Write("B.csproj", "");
        _folder.Write("packages.B.lock.json", """{ "version": 1, "dependencies": {} }""");

        Assert.Equal(ExitCode.Ok, new Commands(_output).Why("Json", _folder.Path));
        Assert.StartsWith("A One.csproj, net11.0: Auth > Tokens > Json 12.0.3\n", _output.ToString(), StringComparison.Ordinal);
    }
}
```
:::

## Self-check

> [!CHECK]
> - What does `PackageId` do that a string doesn't?
> - Why is an unknown type in the lock file an error?
> - What does a union say that a nullable return type can't?
> - What are the two jobs of `cameFrom`?
> - Why does exit code 2 beat 1?

## Checkpoint

flarelock knows every package in every project, and how it got there. Next: [F1.3: A list of every known hole](/tracks/csharp-full-scale/f1-3-advisories) finds out which of them are dangerous.

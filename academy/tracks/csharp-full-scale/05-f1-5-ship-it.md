---
title: "F1.5: Fix it, report it, ship it"
group: "Level 1: Solid (flarelock)"
summary: Print the commands that close the holes, write a report that GitHub can show, meet a bug that only happens in some countries, and publish flarelock as a tool.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding, hardening]
---
## What you'll build

```text
$ flarelock fix
Shop.Tools/Shop.Tools.csproj: not checked, has no packages.lock.json
dotnet add "Shop.Data/Shop.Data.csproj" package Microsoft.Data.SqlClient --version 5.1.3
dotnet add "Shop.Data/Shop.Data.csproj" package Azure.Identity --version 1.11.4
dotnet add "Shop.Data/Shop.Data.csproj" package Microsoft.IdentityModel.JsonWebTokens --version 6.34.0
dotnet add "Shop.Data/Shop.Data.csproj" package System.IdentityModel.Tokens.Jwt --version 6.34.0
dotnet add "Shop.Web/Shop.Web.csproj" package log4net --version 3.6.0    # a new major version: read what changed
dotnet add "Shop.Web/Shop.Web.csproj" package Microsoft.IdentityModel.JsonWebTokens --version 7.1.2
dotnet add "Shop.Web/Shop.Web.csproj" package System.IdentityModel.Tokens.Jwt --version 7.1.2
```

I ran these seven commands, and then asked flarelock and `dotnet package list --vulnerable` again. Both found nothing in Shop.Data and Shop.Web.

## What you'll learn

- Choosing an upgrade that breaks as little as possible
- A bug that you can't see on your own computer
- SARIF, a report format that other programs understand
- Packing a program as a .NET tool
- CI that also runs when nobody changes anything

## Step 1: which version should it be?

"The newest" is easy to say and often wrong. The newest log4net may need changes in your code, and then the upgrade waits until next month, with the hole open. What you want is **the smallest step that closes the hole**:

```csharp
/// <summary>The smallest step to a version without known holes, or null if there's none. The same major version if possible.</summary>
public static PackageVersion? Find(PackageId package, PackageVersion current, IEnumerable<PackageVersion> published, AdvisoryDatabase database)
{
    PackageVersion[] safe =
    [
        .. published.Where(version => version > current)
                    .Where(version => !version.IsPrerelease || current.IsPrerelease)
                    .Where(version => database.Find(package, version).Count == 0)
                    .Order(),
    ];
    return safe.FirstOrDefault(version => version.Major == current.Major) ?? safe.FirstOrDefault();
}
```

Read it as a list of wishes: newer than what you have, finished, without known holes. Of those, the first with the same major version. Only if there's none, the first with another one.

The major version is the first number. By a widely used convention, it goes up when something breaks. So `fix` warns you when it had to go there.

And it asks the database about the **new** version too. log4net 2.0.10 closed the critical hole, and it has nine others. Whoever only looks at one advisory upgrades from one hole into the next.

## Step 2: which versions exist?

```csharp
public async Task<IReadOnlyList<PackageVersion>> GetAsync(PackageId package, CancellationToken stop = default)
{
    // The address wants small letters, and the same ones in every country. That's what Invariant means.
    string name = Uri.EscapeDataString(package.Name.ToLowerInvariant());
    Answer? answer = await http.GetFromJsonAsync<Answer>($"https://api.nuget.org/v3-flatcontainer/{name}/index.json", stop);
    return [.. (answer?.Versions ?? throw new FormatException($"no versions of {package}")).Select(PackageVersion.Parse)];
}
```

The address needs the package's name in small letters. That looks like the most harmless line in the program.

## Break it: the bug that lives in Turkey

I'd write it like this, and so would you:

```csharp
string name = package.Name.ToLower();
```

It works on your computer, and in CI. Then somebody in Istanbul installs it:

```csharp
using System.Globalization;

string package = "Microsoft.IdentityModel.Tokens";
foreach (string country in (string[])["en-US", "tr-TR"])
{
    CultureInfo.CurrentCulture = new CultureInfo(country);
    Console.WriteLine($"{country}: {package.ToLower()} {package.ToLowerInvariant()}");
}
```

```text
$ dotnet run turkish.cs
en-US: microsoft.identitymodel.tokens microsoft.identitymodel.tokens
tr-TR: microsoft.ıdentitymodel.tokens microsoft.identitymodel.tokens
```

Look closely at the second line. Turkish has two letters, one with a dot (`i`, `İ`) and one without (`ı`, `I`). The small form of `I` is `ı`. `ToLower()` follows the settings of the computer, and that's right for text people read. But this is an address for a machine. nuget.org has no package of that name and answers 404.

The rule: **text for people follows the culture, text for machines is invariant.** That goes for names, addresses, file formats, and also for numbers. In Germany, `1.5` is written `1,5`, and a JSON file with that in it is broken.

You don't have to remember it, though. Put `ToLower()` into the code and build:

```text
error CA1311: Specify a culture or use an invariant version to avoid implicit dependency on current culture
```

That's what `AnalysisLevel` in F1.1 was for. And this test pretends to be in Turkey:

```csharp
[Fact]
public async Task The_address_is_the_same_in_every_country()
{
    CultureInfo before = CultureInfo.CurrentCulture;
    try
    {
        CultureInfo.CurrentCulture = new CultureInfo("tr-TR");        // where "I".ToLower() isn't "i"
        var web = new FakeWeb();
        web.Pages["https://api.nuget.org/v3-flatcontainer/microsoft.identitymodel/index.json"] = """{ "versions": ["1.0.0"] }""";
        using var http = new HttpClient(web);

        Assert.Single(await new NugetVersions(http).GetAsync(new PackageId("Microsoft.IdentityModel")));
    }
    finally
    {
        CultureInfo.CurrentCulture = before;
    }
}
```

## Step 3: repair it where it comes from

Shop.Web gets `Azure.Identity` through Shop.Data. Repair it in Shop.Data, and Shop.Web is fine as well. So my first `fix` left out everything that came through another project.

Then I ran all the commands it printed, and checked again:

```text
Shop.Web/Shop.Web.csproj: 2 packages with known holes
  MODERATE  Microsoft.IdentityModel.JsonWebTokens 7.0.3, through shop.data [1 new]
```

`check` found two holes, and `fix` had nothing to say about them. What happened? Shop.Data needs that package in version 6.34.0 **or newer**. Another package in Shop.Web needs 7.0.3. NuGet picks 7.0.3 for Shop.Web, and that's vulnerable, while 6.34.0 isn't. There's nothing left to repair in Shop.Data.

So the right question isn't "did it come through another project?" but "does that project have **the same version**?":

```csharp
// It came with another project of yours, in the same version. Then it's repaired there.
if (project.IsProject(finding.Way[0]) && all.Any(other => other.Project != project && other.Findings.Any(theirs => theirs.Package == finding.Package && theirs.Version == finding.Version))) continue;
```

I found this only by doing what the output says, on a real project, to the end. Tests check what you thought of. Using your own program finds the rest. The test for it was written afterwards, and it's called `Fix_repairs_a_package_where_it_comes_from`.

> [!NOTE]
> `fix` prints commands and doesn't run them. An upgrade can break your program, and no scanner can know that. You read, you run, you test. Start at the top, since a newer version of what you chose often brings newer packages along, and run `fix` again after each step.

## Step 4: a report for other programs

GitHub can show findings next to your code, and so can several editors. They all read one format, **SARIF**. It's JSON with fixed names:

```csharp
results.Add(new JsonObject
{
    ["ruleId"] = advisory.Id,
    ["level"] = advisory.Severity switch { Severity.Critical or Severity.High => "error", Severity.Moderate => "warning", _ => "note" },
    ["message"] = new JsonObject { ["text"] = $"{finding.Package} {finding.Version} has a known hole ({advisory.Severity}). It's here through {string.Join(" > ", finding.Way)}." },
    ["locations"] = new JsonArray(new JsonObject
    {
        ["physicalLocation"] = new JsonObject
        {
            ["artifactLocation"] = new JsonObject { ["uri"] = Uri.EscapeDataString(address).Replace("%2F", "/", StringComparison.Ordinal) },
            ["region"] = new JsonObject { ["startLine"] = Math.Max(line, 1) },
        },
    }),
});
```

Two things make it useful. Each finding has a `ruleId`, so GitHub recognises it tomorrow and doesn't open a second alert. And it points to a line. flarelock looks for the line in the lock file where the package starts.

The path must be relative and use `/`, on Windows too, and spaces become `%20`. The test puts a project into a folder called `My Web`, because spaces in paths are where such code breaks.

I checked a report with 22 findings against the official SARIF schema, and it's valid.

## Step 5: a tool that others can install

Five lines in the project file turn the program into a .NET tool:

```xml
<PackAsTool>true</PackAsTool>
<ToolCommandName>flarelock</ToolCommandName>
<PackageId>Flarelock</PackageId>
<Version>1.0.0</Version>
<Description>Checks the packages of your .NET projects for known security holes</Description>
```

```console
$ dotnet pack Flarelock -o packages
$ dotnet tool install Flarelock --global --add-source packages
$ flarelock --version
1.0.0
```

Now `flarelock` works in every folder. To share it, you'd put the package on nuget.org. Then the name must be free there, and you need an account.

## Step 6: every night, without you

```yaml
name: CI

on:
  push:
  pull_request:
  schedule:
    - cron: "17 4 * * *"      # holes are found while you sleep, in code you didn't touch

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      security-events: write  # to show the findings under Security
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-dotnet@v6
        with:
          dotnet-version: 11.0.x
      - run: dotnet restore --locked-mode
      - run: dotnet test --no-restore
      - run: dotnet run --project Flarelock --no-restore -- check --sarif flarelock.sarif
      - uses: github/codeql-action/upload-sarif@v4
        if: always() && hashFiles('flarelock.sarif') != ''
        with:
          sarif_file: flarelock.sarif
```

Three lines are worth a look:

- `restore --locked-mode` fails if the lock file doesn't fit the project. What was checked is what gets built.
- `schedule`: your code didn't change, and the world did. A hole that's published tonight should be known tomorrow, not at your next commit.
- `if: always()`: when holes are found, `check` returns 1, and the job stops there. The report must still be uploaded, because now it's needed most.

Note what's checked in this example: flarelock itself. A security tool with known holes would be embarrassing.

> [!TIP]
> I ran the restore, the tests and the check of this workflow on a fresh copy, with the same commands. The upload needs a repository on GitHub, so try that part in yours.

## What flarelock doesn't do

Every honest tool has this section.

- It only knows **published** holes. A package without findings isn't a safe package. It's one nobody has reported yet.
- It doesn't know whether your program uses the part with the hole.
- `fix` may name a version that its author has hidden on nuget.org, since the address we ask also lists those.
- It sees packages, and not the .NET runtime itself. Keep that up to date, too.

## Practice

**1.** Why does `fix` return exit code 1 when it found something to repair, although it did its job?

:::answer
Exit codes say what the caller should know: 0 means "nothing to do". A script can run `flarelock fix > todo.txt` and see from the number whether there's anything in it.
:::

**2.** `dotnet pack` says that the package has no readme. Add one, so that people see on nuget.org what the tool does.

:::hint
The project needs a property `PackageReadmeFile`, and the file itself must go into the package. An item `None` with `Pack="true"` does that.
:::

:::solution
Write a `README.md` next to the solution. In `Flarelock.csproj`, below `Description`:

```xml
<PackageReadmeFile>README.md</PackageReadmeFile>
```

And a new item group:

```xml
<ItemGroup>
  <None Include="..\README.md" Pack="true" PackagePath="/" />
</ItemGroup>
```

A `.nupkg` is a ZIP file. Look inside with `unzip -l packages/*.nupkg`.
:::

**3.** Think of your own projects. Which of the ideas from this level would have caught a bug you've had?

:::answer
There's no single right answer. Good candidates: a result that can say "I don't know", writing next to a file and renaming, one place that decides what "equal" means, a judge to test against, and using your own program to the end.
:::

## The files

:::solution Flarelock.Core/Upgrade.cs
```csharp
namespace Flarelock.Core;

public static class Upgrade
{
    /// <summary>The smallest step to a version without known holes, or null if there's none. The same major version if possible.</summary>
    public static PackageVersion? Find(PackageId package, PackageVersion current, IEnumerable<PackageVersion> published, AdvisoryDatabase database)
    {
        PackageVersion[] safe =
        [
            .. published.Where(version => version > current)
                        .Where(version => !version.IsPrerelease || current.IsPrerelease)
                        .Where(version => database.Find(package, version).Count == 0)
                        .Order(),
        ];
        return safe.FirstOrDefault(version => version.Major == current.Major) ?? safe.FirstOrDefault();
    }
}
```
:::

:::solution Flarelock.Core/PackageGraph.cs (changed)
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

    /// <summary>Your own projects that this one refers to.</summary>
    public IEnumerable<PackageId> Projects => _entries.Values.Where(entry => entry.Origin == Origin.Project).Select(entry => entry.Id);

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

:::solution Flarelock/NugetVersions.cs
```csharp
using System.Net.Http.Json;
using Flarelock.Core;

namespace Flarelock;

/// <summary>Asks nuget.org which versions of a package exist.</summary>
public sealed class NugetVersions(HttpClient http)
{
    private sealed record Answer(List<string>? Versions);

    public async Task<IReadOnlyList<PackageVersion>> GetAsync(PackageId package, CancellationToken stop = default)
    {
        // The address wants small letters, and the same ones in every country. That's what Invariant means.
        string name = Uri.EscapeDataString(package.Name.ToLowerInvariant());
        Answer? answer = await http.GetFromJsonAsync<Answer>($"https://api.nuget.org/v3-flatcontainer/{name}/index.json", stop);
        return [.. (answer?.Versions ?? throw new FormatException($"no versions of {package}")).Select(PackageVersion.Parse)];
    }
}
```
:::

:::solution Flarelock/SarifReport.cs
```csharp
using System.Text.Json.Nodes;
using Flarelock.Core;

namespace Flarelock;

/// <summary>Writes findings as SARIF 2.1.0, the format that GitHub and many editors can show.</summary>
public static class SarifReport
{
    public static string Write(string folder, IReadOnlyList<(LockedProject Project, IReadOnlyList<Finding> Findings)> projects)
    {
        var results = new JsonArray();
        var rules = new SortedDictionary<string, JsonNode>(StringComparer.Ordinal);
        foreach ((LockedProject project, IReadOnlyList<Finding> findings) in projects)
        {
            string[] lines = File.ReadAllLines(project.LockPath);
            string address = Path.GetRelativePath(folder, project.LockPath).Replace('\\', '/');
            foreach (Finding finding in findings)
            {
                int line = Array.FindIndex(lines, text => text.TrimStart().StartsWith($"\"{finding.Package}\": {{", StringComparison.OrdinalIgnoreCase)) + 1;
                foreach (Advisory advisory in finding.Advisories)
                {
                    rules.TryAdd(advisory.Id, new JsonObject { ["id"] = advisory.Id, ["helpUri"] = advisory.Url.AbsoluteUri });
                    results.Add(new JsonObject
                    {
                        ["ruleId"] = advisory.Id,
                        ["level"] = advisory.Severity switch { Severity.Critical or Severity.High => "error", Severity.Moderate => "warning", _ => "note" },
                        ["message"] = new JsonObject { ["text"] = $"{finding.Package} {finding.Version} has a known hole ({advisory.Severity}). It's here through {string.Join(" > ", finding.Way)}." },
                        ["locations"] = new JsonArray(new JsonObject
                        {
                            ["physicalLocation"] = new JsonObject
                            {
                                ["artifactLocation"] = new JsonObject { ["uri"] = Uri.EscapeDataString(address).Replace("%2F", "/", StringComparison.Ordinal) },
                                ["region"] = new JsonObject { ["startLine"] = Math.Max(line, 1) },
                            },
                        }),
                    });
                }
            }
        }
        var report = new JsonObject
        {
            ["$schema"] = "https://json.schemastore.org/sarif-2.1.0.json",
            ["version"] = "2.1.0",
            ["runs"] = new JsonArray(new JsonObject
            {
                ["tool"] = new JsonObject { ["driver"] = new JsonObject { ["name"] = "flarelock", ["rules"] = new JsonArray([.. rules.Values]) } },
                ["results"] = results,
            }),
        };
        return report.ToJsonString(new() { WriteIndented = true });
    }
}
```
:::

:::solution Flarelock/ProjectFinder.cs (changed)
```csharp
using Flarelock.Core;

namespace Flarelock;

/// <summary>A project whose packages we know.</summary>
public sealed record LockedProject(string Name, string Path, string LockPath, IReadOnlyList<PackageGraph> Graphs)
{
    /// <summary>Is this one of your own projects, and not a package?</summary>
    public bool IsProject(PackageId id) => Graphs.Any(graph => graph.Projects.Contains(id));
}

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
            yield return Read(name, project, lockPath);
        }
    }

    private static FoundProject Read(string name, string path, string lockPath)
    {
        try
        {
            return new LockedProject(name, path, lockPath, LockFile.Parse(File.ReadAllText(lockPath)));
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

:::solution Flarelock/Commands.cs (changed)
```csharp
using System.Globalization;
using System.Text.Json;
using Flarelock.Core;

namespace Flarelock;

/// <summary>What the commands do. They write to `output`, so a test can read it.</summary>
public sealed class Commands(TextWriter output, TimeProvider clock)
{
    private bool _isOutdated;      // the advisories are from an old copy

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

    public async Task<int> CheckAsync(string folder, NugetFeed feed, History history, FileInfo? sarif = null, CancellationToken stop = default)
    {
        AdvisoryDatabase? database = await AdvisoriesAsync(feed, stop);
        if (database is null) return ExitCode.CouldNotCheck;

        int projects = 0, unread = 0, packages = 0;
        List<(LockedProject, IReadOnlyList<Finding>)> all = [];
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            projects++;
            switch (found)
            {
                case LockedProject project:
                    IReadOnlyList<Finding> findings = Audit.Run(project.Graphs, database);
                    packages += findings.Count;
                    all.Add((project, findings));
                    output.WriteLine($"{project.Name}: {(findings.Count == 0 ? "ok" : $"{Count(findings.Count, "package")} with known holes")}");
                    HoleChanges changes = history.Record(project.Path, findings);
                    foreach (Finding finding in findings) Write(finding, changes);
                    foreach (var gone in changes.Gone.GroupBy(hole => hole.Hole.Package))
                    {
                        output.WriteLine($"  GONE      {gone.Key}, {Count(gone.Count(), "hole")}, known since {Time(gone.Min(hole => hole.FirstSeen))}");
                    }
                    break;
                case UnreadProject project:
                    unread++;
                    Unread(project);
                    break;
            }
        }
        output.WriteLine($"{Count(projects, "project")}, {unread} not checked. {Count(packages, "package")} with known holes, {database.Count} advisories.");
        if (sarif is not null) await File.WriteAllTextAsync(sarif.FullName, SarifReport.Write(folder, all), stop);
        if (_isOutdated || unread > 0 || projects == 0) return ExitCode.CouldNotCheck;
        return packages > 0 ? ExitCode.Found : ExitCode.Ok;
    }

    public async Task<int> FixAsync(string folder, NugetFeed feed, NugetVersions versions, CancellationToken stop = default)
    {
        AdvisoryDatabase? database = await AdvisoriesAsync(feed, stop);
        if (database is null) return ExitCode.CouldNotCheck;

        int result = _isOutdated ? ExitCode.CouldNotCheck : ExitCode.Ok;
        List<(LockedProject Project, IReadOnlyList<Finding> Findings)> all = [];
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            if (found is UnreadProject unread) result = Unread(unread);
            if (found is LockedProject project) all.Add((project, Audit.Run(project.Graphs, database)));
        }
        foreach ((LockedProject project, IReadOnlyList<Finding> findings) in all)
        {
            string path = Path.GetRelativePath(Environment.CurrentDirectory, project.Path);
            // Your own choices first: a newer one often brings newer packages along.
            foreach (Finding finding in findings.OrderBy(finding => finding.Way.Count))
            {
                // It came with another project of yours, in the same version. Then it's repaired there.
                if (project.IsProject(finding.Way[0]) && all.Any(other => other.Project != project && other.Findings.Any(theirs => theirs.Package == finding.Package && theirs.Version == finding.Version))) continue;
                result = Math.Max(result, ExitCode.Found);
                try
                {
                    PackageVersion? better = Upgrade.Find(finding.Package, finding.Version, await versions.GetAsync(finding.Package, stop), database);
                    output.WriteLine(better is null
                        ? $"# {finding.Package} {finding.Version}: there's no version without known holes"
                        : $"dotnet add \"{path}\" package {finding.Package} --version {better}{(better.Major != finding.Version.Major ? "    # a new major version: read what changed" : "")}");
                }
                catch (Exception problem) when (problem is HttpRequestException or FormatException or JsonException)
                {
                    result = ExitCode.CouldNotCheck;
                    output.WriteLine($"# {finding.Package}: can't find out which versions there are: {problem.Message}");
                }
            }
        }
        return result;
    }

    public int ShowHistory(string folder, History history)
    {
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            if (found is not LockedProject project) continue;
            foreach (KnownHole hole in history.For(project.Path))
            {
                string end = hole.GoneAt is { } gone ? $"gone after {Days(gone - hole.FirstSeen)}" : $"open for {Days(clock.GetUtcNow() - hole.FirstSeen)}";
                string back = hole.TimesBack == 0 ? "" : $", came back {Count(hole.TimesBack, "time")}";
                output.WriteLine($"{project.Name}: {hole.Severity.ToString().ToUpperInvariant(),-9} {hole.Hole.Package} {hole.Hole.Advisory}, {end}{back}");
            }
        }
        return ExitCode.Ok;
    }

    private async Task<AdvisoryDatabase?> AdvisoriesAsync(NugetFeed feed, CancellationToken stop)
    {
        // A switch expression on a union must have an answer for every case, or it doesn't compile.
        FeedAnswer answer = await feed.GetAsync(stop);
        (AdvisoryDatabase? database, string? warning) = answer switch
        {
            Current current => (current.Database, (string?)null),
            Outdated old => (old.Database, $"OLD DATA: {old.Reason}. This list of advisories is from {Time(old.CheckedAt)}."),
            Unavailable none => (null, $"Nothing was checked. The list of advisories can't be fetched: {none.Reason}"),
        };
        if (warning is not null) output.WriteLine(warning);
        _isOutdated = warning is not null;
        return database;
    }

    private void Write(Finding finding, HoleChanges changes)
    {
        int isNew = finding.Advisories.Count(advisory => changes.New.Contains(new Hole(finding.Package, advisory.Id)));
        int isBack = finding.Advisories.Count(advisory => changes.Back.Contains(new Hole(finding.Package, advisory.Id)));
        string news = (isNew, isBack) switch
        {
            (0, 0) => "",
            (_, 0) => $" [{isNew} new]",
            (0, _) => $" [{isBack} back]",
            _ => $" [{isNew} new, {isBack} back]",
        };
        string way = finding.Way.Count == 1 ? "you chose it" : $"through {string.Join(" > ", finding.Way.SkipLast(1))}";
        string more = finding.Advisories.Count == 1 ? "" : $" and {finding.Advisories.Count - 1} more";
        output.WriteLine($"  {finding.Worst.ToString().ToUpperInvariant(),-9} {finding.Package} {finding.Version}, {way}{news}");
        output.WriteLine($"            {finding.Advisories[0].Url}{more}");
    }

    private static string Count(int number, string thing) => number == 1 ? $"1 {thing}" : $"{number} {thing}s";

    private static string Days(TimeSpan time) => time.TotalDays < 1 ? "less than a day" : Count((int)time.TotalDays, "day");

    private static string Time(DateTimeOffset time) => time.ToString("yyyy-MM-dd HH:mm 'UTC'", CultureInfo.InvariantCulture);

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
using System.Net;
using Flarelock;
using Microsoft.Data.Sqlite;

var commands = new Commands(Console.Out, TimeProvider.System);
string dataFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData, Environment.SpecialFolderOption.Create), "flarelock");
using var http = new HttpClient(new SocketsHttpHandler { AutomaticDecompression = DecompressionMethods.All })
{
    Timeout = TimeSpan.FromSeconds(30),
    MaxResponseContentBufferSize = 50_000_000,
};
http.DefaultRequestHeaders.UserAgent.ParseAdd("flarelock/1.0");
var feed = new NugetFeed(http, Path.Combine(dataFolder, "advisories"), TimeProvider.System);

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

var sarif = new Option<FileInfo?>("--sarif") { Description = "Also write a report for GitHub or your editor to this file" };
var check = new Command("check", "Do your projects use packages with known holes?") { folder, sarif };
check.SetAction((parsed, stop) => commands.CheckAsync(parsed.GetRequiredValue(folder).FullName, feed, OpenHistory(), parsed.GetValue(sarif), stop));

var fix = new Command("fix", "Print the commands that get rid of the holes") { folder };
fix.SetAction((parsed, stop) => commands.FixAsync(parsed.GetRequiredValue(folder).FullName, feed, new NugetVersions(http), stop));

var history = new Command("history", "Since when do you have which holes?") { folder };
history.SetAction(parsed => commands.ShowHistory(parsed.GetRequiredValue(folder).FullName, OpenHistory()));

var root = new RootCommand("Checks the packages of your .NET projects for known security holes") { check, fix, history, list, why, covers };
try
{
    ParseResult parsed = root.Parse(args);
    int exitCode = await parsed.InvokeAsync(new InvocationConfiguration { EnableDefaultExceptionHandler = false });
    // The library answers a typing mistake with 1. For us, 1 means that something was found.
    return parsed.Errors.Count > 0 ? ExitCode.CouldNotCheck : exitCode;
}
catch (Exception problem) when (problem is FormatException or IOException or UnauthorizedAccessException or InvalidDataException or SqliteException)
{
    Console.Error.WriteLine(problem.Message);
    return ExitCode.CouldNotCheck;
}

// Only the commands that need it open the database.
History OpenHistory() => new(Path.Combine(dataFolder, "history.db"), TimeProvider.System);
```
:::

:::solution Flarelock/Flarelock.csproj (changed)
```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>flarelock</AssemblyName>
    <RootNamespace>Flarelock</RootNamespace>
  </PropertyGroup>

  <!-- dotnet pack turns the program into a tool that others can install -->
  <PropertyGroup>
    <PackAsTool>true</PackAsTool>
    <ToolCommandName>flarelock</ToolCommandName>
    <PackageId>Flarelock</PackageId>
    <Version>1.0.0</Version>
    <Description>Checks the packages of your .NET projects for known security holes</Description>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Data.Sqlite" Version="11.0.1" />
    <PackageReference Include="System.CommandLine" Version="3.0.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Flarelock.Core\Flarelock.Core.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Flarelock.Tests/UpgradeTests.cs
```csharp
using System.Globalization;
using Flarelock.Core;

namespace Flarelock.Tests;

public class UpgradeTests
{
    private readonly AdvisoryDatabase _database = AdvisoryDatabase.Parse(["""
        { "log": [
            { "url": "https://github.com/advisories/GHSA-1", "severity": 3, "versions": "(, 2.0.10)" },
            { "url": "https://github.com/advisories/GHSA-2", "severity": 1, "versions": "[2.0.12, 2.0.12]" } ] }
        """]);

    [Theory]
    [InlineData("2.0.8", "2.0.11", "1.0.0 2.0.8 2.0.9 2.0.12 3.0.0 2.0.11")]          // the smallest step, not the newest
    [InlineData("2.0.8", "3.0.0", "2.0.8 2.0.12 3.1.0 3.0.0")]                        // no good 2.x
    [InlineData("2.0.8", null, "2.0.8 2.0.9 2.0.12 3.0.0-rc.1")]                      // an unfinished version is no advice
    [InlineData("2.0.8-rc.1", "2.0.11-rc.1", "2.0.8-rc.1 2.0.11-rc.1 2.0.11")]        // unless you use one already
    public void Upgrade_finds_the_smallest_safe_step(string current, string? expected, string published)
    {
        PackageVersion? better = Upgrade.Find(new PackageId("log"), PackageVersion.Parse(current), published.Split(' ').Select(PackageVersion.Parse), _database);

        Assert.Equal(expected, better?.ToString());
    }

    [Fact]
    public async Task The_address_is_the_same_in_every_country()
    {
        CultureInfo before = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = new CultureInfo("tr-TR");        // where "I".ToLower() isn't "i"
            var web = new FakeWeb();
            web.Pages["https://api.nuget.org/v3-flatcontainer/microsoft.identitymodel/index.json"] = """{ "versions": ["1.0.0"] }""";
            using var http = new HttpClient(web);

            Assert.Single(await new NugetVersions(http).GetAsync(new PackageId("Microsoft.IdentityModel")));
        }
        finally
        {
            CultureInfo.CurrentCulture = before;
        }
    }
}
```
:::

:::solution Flarelock.Tests/CommandTests.cs (changed)
```csharp
using System.Text.Json.Nodes;
using Microsoft.Data.Sqlite;

namespace Flarelock.Tests;

public sealed class CommandTests : IDisposable
{
    private readonly TemporaryFolder _folder = new();
    private readonly StringWriter _output = new() { NewLine = "\n" };

    public void Dispose()
    {
        SqliteConnection.ClearAllPools();        // Windows can't delete a file that's still open
        _folder.Dispose();
    }

    private History NewHistory() => new(Path.Combine(_folder.Path, "history.db"), TimeProvider.System);

    [Fact]
    public void List_counts_and_says_what_it_could_not_read()
    {
        _folder.Write("Web/Web.csproj", "");
        _folder.Write("Web/packages.lock.json", Samples.Web);
        _folder.Write("Tool/Tool.csproj", "");
        _folder.Write("Web/obj/Copy.csproj", "");

        int exitCode = new Commands(_output, TimeProvider.System).List(_folder.Path);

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

        Assert.Equal(ExitCode.Ok, new Commands(_output, TimeProvider.System).Why("Json", _folder.Path));
        Assert.StartsWith("A One.csproj, net11.0: Auth > Tokens > Json 12.0.3\n", _output.ToString(), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(Samples.Web, false, ExitCode.Found, "2 packages with known holes, 5 advisories.")]
    [InlineData("""{ "version": 1, "dependencies": {} }""", false, ExitCode.Ok, "1 project, 0 not checked. 0 packages")]
    [InlineData("{", false, ExitCode.CouldNotCheck, "1 project, 1 not checked.")]
    [InlineData("""{ "version": 1, "dependencies": {} }""", true, ExitCode.CouldNotCheck, "Nothing was checked.")]
    public async Task Check_is_only_ok_when_it_could_look(string lockFile, bool isDown, int exitCode, string text)
    {
        _folder.Write("Web/Web.csproj", "");
        _folder.Write("Web/packages.lock.json", lockFile);
        using var http = new HttpClient(new FakeWeb { IsDown = isDown });
        var feed = new NugetFeed(http, Path.Combine(_folder.Path, "feed"), TimeProvider.System);

        Assert.Equal(exitCode, await new Commands(_output, TimeProvider.System).CheckAsync(Path.Combine(_folder.Path, "Web"), feed, NewHistory()));
        Assert.Contains(text, _output.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task Fix_prints_commands_and_starts_with_what_you_chose()
    {
        _folder.Write("Web.csproj", "");
        _folder.Write("packages.lock.json", Samples.Web);
        var web = new FakeWeb();
        web.Pages["https://api.nuget.org/v3-flatcontainer/log/index.json"] = """{ "versions": ["2.0.8", "2.0.10", "3.0.0-beta", "3.0.0"] }""";
        web.Pages["https://api.nuget.org/v3-flatcontainer/json/index.json"] = """{ "versions": ["12.0.3", "13.0.1", "13.0.2"] }""";
        using var http = new HttpClient(web);
        var feed = new NugetFeed(http, Path.Combine(_folder.Path, "feed"), TimeProvider.System);

        Assert.Equal(ExitCode.Found, await new Commands(_output, TimeProvider.System).FixAsync(_folder.Path, feed, new NugetVersions(http)));

        string project = Path.GetRelativePath(Environment.CurrentDirectory, Path.Combine(_folder.Path, "Web.csproj"));
        Assert.Equal($"""
            dotnet add "{project}" package Log --version 3.0.0    # a new major version: read what changed
            dotnet add "{project}" package Json --version 13.0.1    # a new major version: read what changed

            """.ReplaceLineEndings("\n"), _output.ToString());
    }

    // Lib has Json 12.0.3. Web gets it through Lib, and Old gets an even older one.
    [Fact]
    public async Task Fix_repairs_a_package_where_it_comes_from()
    {
        static string Lock(string version, string library) => $$"""
            { "version": 1, "dependencies": { "net11.0": { "Json": { "type": "Transitive", "resolved": "{{version}}" }, {{library}} } } }
            """;
        const string viaLib = """ "lib": { "type": "Project", "dependencies": { "Json": "[12.0.3, )" } } """;
        foreach ((string name, string text) in new[]
        {
            ("Lib", """{ "version": 1, "dependencies": { "net11.0": { "Json": { "type": "Direct", "resolved": "12.0.3" } } } }"""),
            ("Same", Lock("12.0.3", viaLib)),
            ("Other", Lock("11.0.1", viaLib)),
        })
        {
            _folder.Write($"{name}/{name}.csproj", "");
            _folder.Write($"{name}/packages.lock.json", text);
        }
        var web = new FakeWeb();
        web.Pages["https://api.nuget.org/v3-flatcontainer/json/index.json"] = """{ "versions": ["11.0.1", "12.0.3", "13.0.1"] }""";
        using var http = new HttpClient(web);
        var feed = new NugetFeed(http, Path.Combine(_folder.Path, "feed"), TimeProvider.System);

        await new Commands(_output, TimeProvider.System).FixAsync(_folder.Path, feed, new NugetVersions(http));

        Assert.Equal(["Lib.csproj", "Other.csproj"], _output.ToString().Trim().Split('\n').Select(line => Path.GetFileName(line.Split('"')[1])));
    }

    [Fact]
    public async Task The_report_points_to_the_line_in_the_lock_file()
    {
        _folder.Write("My Web/Web.csproj", "");
        _folder.Write("My Web/packages.lock.json", Samples.Web);
        using var http = new HttpClient(new FakeWeb());
        var feed = new NugetFeed(http, Path.Combine(_folder.Path, "feed"), TimeProvider.System);
        var file = new FileInfo(Path.Combine(_folder.Path, "report.sarif"));

        await new Commands(_output, TimeProvider.System).CheckAsync(_folder.Path, feed, NewHistory(), file);

        JsonNode results = JsonNode.Parse(await File.ReadAllTextAsync(file.FullName))!["runs"]![0]!["results"]!;
        Assert.Equal(["GHSA-logs-logs-crit error 6", "GHSA-logs-logs-low1 note 6", "GHSA-json-json-json error 7"], results.AsArray().Select(result =>
            $"{result!["ruleId"]} {result["level"]} {result["locations"]![0]!["physicalLocation"]!["region"]!["startLine"]}"));
        Assert.Equal("My%20Web/packages.lock.json", (string?)results[0]!["locations"]![0]!["physicalLocation"]!["artifactLocation"]!["uri"]);
    }

    [Fact]
    public async Task A_folder_without_projects_is_not_ok()
    {
        using var http = new HttpClient(new FakeWeb());
        var feed = new NugetFeed(http, _folder.Path, TimeProvider.System);

        Assert.Equal(ExitCode.CouldNotCheck, await new Commands(_output, TimeProvider.System).CheckAsync(_folder.Path, feed, NewHistory()));
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why does `fix` suggest the smallest step and not the newest version?
> - When is `ToLower()` wrong, and what does the compiler say about it?
> - How did using the program find a bug that the tests didn't?
> - Why does CI run at night when nothing changed?
> - What does "no findings" not mean?

## Checkpoint

That's level 1. You have a program of about a thousand lines and 74 tests, and you know why each part is where it is:

- a **core** that decides, and that the compiler keeps clean
- an **edge** that deals with files, the network and a database, and says when it couldn't
- tests that use a judge, a small fake internet and a clock you can move
- a package that others can install, and a job for every night

Level 2 follows in a later release. It leaves programs that run once behind, and starts with one that never stops.

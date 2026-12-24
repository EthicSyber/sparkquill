---
title: "F1.3: A list of every known hole"
group: "Level 1: Solid (flarelock)"
summary: Fetch nuget.org's list of security advisories, keep a copy that survives crashes and bad networks, and never say "all fine" when nobody looked.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

```text
$ flarelock check
Shop.Data/Shop.Data.csproj: 4 packages with known holes
  HIGH      Azure.Identity 1.7.0, through Microsoft.Data.SqlClient
            https://github.com/advisories/GHSA-5mfx-4wcx-rv27 and 2 more
  HIGH      Microsoft.Data.SqlClient 5.1.0, you chose it
            https://github.com/advisories/GHSA-98g6-xh36-x2p7
  MODERATE  Microsoft.IdentityModel.JsonWebTokens 6.24.0, through Microsoft.Data.SqlClient
            https://github.com/advisories/GHSA-59j7-ghrg-fj52
  MODERATE  System.IdentityModel.Tokens.Jwt 6.24.0, through Microsoft.Data.SqlClient > Microsoft.IdentityModel.Protocols.OpenIdConnect
            https://github.com/advisories/GHSA-59j7-ghrg-fj52
Shop.Tools/Shop.Tools.csproj: not checked, has no packages.lock.json
Shop.Web/Shop.Web.csproj: 5 packages with known holes
  CRITICAL  log4net 2.0.8, you chose it
            https://github.com/advisories/GHSA-2cwj-8chv-9pp9 and 9 more
  HIGH      Azure.Identity 1.7.0, through shop.data > Microsoft.Data.SqlClient
            https://github.com/advisories/GHSA-5mfx-4wcx-rv27 and 2 more
  HIGH      Microsoft.Data.SqlClient 5.1.0, through shop.data
            https://github.com/advisories/GHSA-98g6-xh36-x2p7
  MODERATE  Microsoft.IdentityModel.JsonWebTokens 7.0.3, through shop.data > Microsoft.Data.SqlClient
            https://github.com/advisories/GHSA-59j7-ghrg-fj52
  MODERATE  System.IdentityModel.Tokens.Jwt 7.0.3, through Microsoft.AspNetCore.Authentication.JwtBearer > Microsoft.IdentityModel.Protocols.OpenIdConnect
            https://github.com/advisories/GHSA-59j7-ghrg-fj52
3 projects, 1 not checked. 9 packages with known holes, 8398 advisories.
$ echo $?
2
```

That's from the real list, on 24 December 2026. Yours will show more, because new holes are found every week. Nine findings, and only two of them are about packages that you wrote down yourself.

## What you'll learn

- Using a public web API that wasn't made for you
- A cache on disk that's either right or not there
- Failures as values: current, outdated, unavailable
- Testing days of network trouble in milliseconds

## Break it: no news is good news

The list is public. Its index names the pages, and a page has the advisories. In twenty lines, for one package:

```csharp
#:property PublishAot=false
using System.Net.Http.Json;
using System.Text.Json;

// The obvious way: get the list, look, and "handle" the error.
using var http = new HttpClient();
int holes = 0;
try
{
    var index = await http.GetFromJsonAsync<JsonElement>("https://api.nuget.org/v3/vulnerabilities/index.json");
    var page = await http.GetFromJsonAsync<JsonElement>(index[0].GetProperty("@id").GetString());
    if (page.TryGetProperty("log4net", out JsonElement advisories)) holes = advisories.GetArrayLength();
}
catch (Exception)
{
    // no connection, never mind
}
Console.WriteLine($"{holes} known holes");
return holes == 0 ? 0 : 1;
```

```text
$ dotnet run quiet.cs
0 known holes
$ echo $?
0
```

Good, log4net is fine. Now pull out the network cable and run it again:

```text
$ dotnet run quiet.cs
0 known holes
```

The same answer without any network. That's the mistake I wanted to show you: the `catch` turns "I couldn't look" into "there's nothing".

But there's more. log4net **has** known holes, 11 entries of them. So the first answer was wrong too, with the network on! Print the exception, and you see why:

```text
'0x1F' is an invalid start of a value. Path: $ | LineNumber: 0 | BytePositionInLine: 0.
```

nuget.org always sends its answer compressed, and `HttpClient` only unpacks it if you ask. So this program has never worked, not once. And it said "all fine" every time.

**A broken scanner looks exactly like a safe project.** Keep that sentence in mind, because the whole lesson is about it.

## Step 1: the data

The index at `https://api.nuget.org/v3/vulnerabilities/index.json`:

```json
[
  { "@name": "base", "@id": "https://api.nuget.org/v3-vulnerabilities/2026.12.24.03.31.39/vulnerability.base.json" },
  { "@name": "update", "@id": "https://api.nuget.org/v3-vulnerabilities/2026.12.24.03.31.39/2026.12.24.03.31.39/vulnerability.update.json" }
]
```

And a page:

```json
{
  "newtonsoft.json": [
    { "url": "https://github.com/advisories/GHSA-5crp-9r3c-p9vr", "severity": 2, "versions": "(, 13.0.1)" }
  ]
}
```

There's the range from F1.1. The big page has 880 kB and changes now and then. The small one has what's new since. Every page has a date in its address, so **a page never changes**. When something is new, there's a new address.

`dotnet restore` uses the same list for its warnings. So why build our own? `restore` looks at one solution, when you happen to build it. flarelock looks at everything you have, without building anything, tells you where a package comes from, and from F1.4 on it remembers. And we get a second judge: both must find the same.

## Step 2: advisories in the core

```csharp
/// <summary>The holes in this version, the worst first.</summary>
public IReadOnlyList<Advisory> Find(PackageId package, PackageVersion version) =>
    !_byPackage.TryGetValue(package, out List<Advisory>? known) ? [] :
    [.. known.Where(advisory => advisory.Affected.Contains(version))
             .DistinctBy(advisory => advisory.Url)
             .OrderByDescending(advisory => advisory.Severity)
             .ThenBy(advisory => advisory.Id, StringComparer.Ordinal)];

private static Advisory ToAdvisory(PackageId package, AdvisoryJson entry)
{
    if (entry is not { Url: { IsAbsoluteUri: true } url, Severity: >= 0 and <= 3 and int severity, Versions: { } versions })
    {
        throw new FormatException($"an advisory for {package} can't be read");
    }
    return new Advisory(package, (Severity)severity, url, VersionRange.Parse(versions));
}
```

One entry that can't be read, and the whole list is refused. Isn't that harsh, with 8,400 entries? Think about the other choice. If you skip an entry, the program knows less than it says, and the missing one may be yours. The range could have a new form that all new entries use.

`DistinctBy` is there because the real list has the same advisory twice for some packages, with two ranges that overlap.

Bringing the two halves together takes one query:

```csharp
/// <summary>Everything that's wrong in one project, the worst first. A package that several frameworks share is reported once.</summary>
public static IReadOnlyList<Finding> Run(IEnumerable<PackageGraph> graphs, AdvisoryDatabase database)
{
    IEnumerable<Finding> findings =
        from graph in graphs
        from package in graph.Packages
        let advisories = database.Find(package.Id, package.Version!)
        where advisories.Count > 0
        select new Finding(package.Id, package.Version!, graph.Why(package.Id), advisories);

    return [.. findings.DistinctBy(finding => (finding.Package, finding.Version))
                       .OrderByDescending(finding => finding.Worst)
                       .ThenBy(finding => finding.Package)];
}
```

It has no idea that a network exists. The whole decision, "what's wrong in this project?", can be tested with two strings.

## Step 3: three answers, not two

What can happen when you ask for the list?

```csharp
/// <summary>We asked, or our copy is new enough.</summary>
public sealed record Current(AdvisoryDatabase Database, DateTimeOffset CheckedAt);

/// <summary>We couldn't ask, but we have an older copy.</summary>
public sealed record Outdated(AdvisoryDatabase Database, DateTimeOffset CheckedAt, string Reason);

/// <summary>We couldn't ask, and there's no copy.</summary>
public sealed record Unavailable(string Reason);

public union FeedAnswer(Current, Outdated, Unavailable);
```

Most programs only know "worked" and "failed". The one in the middle is what you want on a train: yesterday's list is much better than none, **as long as you're told**.

The command turns the three into what the user sees:

```csharp
FeedAnswer answer = await feed.GetAsync(stop);
(AdvisoryDatabase? database, string? warning) = answer switch
{
    Current current => (current.Database, (string?)null),
    Outdated old => (old.Database, $"OLD DATA: {old.Reason}. This list of advisories is from {Time(old.CheckedAt)}."),
    Unavailable none => (null, $"Nothing was checked. The list of advisories can't be fetched: {none.Reason}"),
};
if (warning is not null) output.WriteLine(warning);
if (database is null) return ExitCode.CouldNotCheck;
```

A `switch` **expression** on a union must cover every case. Take out the line with `Outdated`, and with our settings it doesn't compile. So nobody can add a fourth answer and forget to handle it here.

> [!PITFALL]
> Why the extra variable `answer`? I first wrote `await feed.GetAsync(stop) switch`, and the compiler complained that `null` isn't handled. With the value in a variable of its own, it knows that it isn't null.

With old data the exit code is 2, even if nothing was found. And look at the end of `CheckAsync`: a folder without any projects is a 2 as well. Somebody mistyped the path, and "0 holes in 0 projects" is no reason to celebrate.

## Step 4: asking politely

```csharp
public async Task<FeedAnswer> GetAsync(CancellationToken stop = default)
{
    Copy? copy = ReadCopy();
    if (copy is not null && clock.GetUtcNow() - copy.Manifest.CheckedAt < GoodFor) return new Current(copy.Database, copy.Manifest.CheckedAt);
    try
    {
        copy = await DownloadAsync(copy, stop);
        return new Current(copy.Database, copy.Manifest.CheckedAt);
    }
    catch (Exception problem) when (IsExpected(problem) && !stop.IsCancellationRequested)
    {
        return copy is null ? new Unavailable(problem.Message) : new Outdated(copy.Database, copy.Manifest.CheckedAt, problem.Message);
    }
}
```

In order:

1. **A copy that's younger than six hours is used without asking.** nuget.org says how long its index is good for, in the header `Cache-Control`. A check then takes 0.2 seconds, and works without a network.
2. **An older one: ask whether anything changed.** The server sent an `ETag` with the index, a kind of fingerprint. We send it back in `If-None-Match`. If nothing's new, the answer is an empty `304`.
3. **If something changed, fetch only pages we don't have.**
4. **If any of this fails, the old copy is still there.**

The clock is a `TimeProvider` that comes from outside. `DateTime.UtcNow` in the middle of this method would make "after six hours" untestable, unless you like waiting.

Which exceptions are "the network is down"?

```csharp
// The network, a timeout, or an answer we can't read. Anything else is a mistake of ours, and shall crash.
private static bool IsExpected(Exception problem) => problem is HttpRequestException or OperationCanceledException or IOException or JsonException or FormatException;
```

`JsonException` belongs in the list because of hotels. Their network answers every request with a sign-in page, and it says "200 OK". That's not an advisory list, so it counts as unavailable.

When you press Ctrl+C, an `OperationCanceledException` arrives as well. The condition `!stop.IsCancellationRequested` tells it apart from a timeout. You wanted to stop, so the program stops, and doesn't tell you about the weather on the internet.

## Step 5: a copy that's right or not there

What happens when the power fails while the file is being written? Half a file, and tomorrow the program reads it. Two habits prevent that.

**Write next to it, then rename.** Renaming is one step for the file system. Whoever reads the file sees the old one or the new one:

```csharp
// A file is either the old one or the new one, never half of it.
private static void WriteSafely(string path, string text)
{
    string unfinished = $"{path}.{Guid.NewGuid():N}.tmp";
    File.WriteAllText(unfinished, text);
    File.Move(unfinished, path, overwrite: true);
}
```

**Put the important file last.** The copy has several files, and they must fit together. So first the pages are written, and then `manifest.json`, which names them:

```csharp
// First the pages, then the manifest that names them. If we're stopped in between, the old copy is still complete.
private void Save(Manifest manifest, IEnumerable<string> pages)
{
    Directory.CreateDirectory(folder);
    foreach (string page in pages) WriteSafely(PagePath(Hash(page)), page);
    WriteSafely(ManifestPath, JsonSerializer.Serialize(manifest));
    foreach (string file in Directory.EnumerateFiles(folder, "page-*.json"))
    {
        if (!manifest.Pages.Values.Any(hash => PagePath(hash) == file)) File.Delete(file);
    }
}
```

If the program dies before the last step, the old manifest is still there, and so are the old pages it names. Old pages are deleted only after the new manifest is in place. You can go through it line by line: stop anywhere, and there's a complete copy.

And one more idea. A page's file name is the **hash of its content**. When reading, we hash it again and compare. A flipped bit, a half-restored backup, somebody who edited the file: they all make the copy count as missing. It's then fetched again, or the program says that it can't.

> [!NOTE]
> This isn't protection against an attacker. Whoever can write into your folder can change the manifest too. It's protection against accidents.

## Step 6: a small internet for tests

`HttpClient` gives the work to an `HttpMessageHandler`, and you can write your own:

```csharp
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (IsDown) throw new HttpRequestException("no route to host");
        string address = request.RequestUri!.AbsoluteUri;
        bool isKnown = request.Headers.NonValidated.TryGetValues("If-None-Match", out var tags) && tags.ToString() == ETag;
        Requests.Add(isKnown ? $"{address} (304)" : address);
        if (isKnown) return Task.FromResult(new HttpResponseMessage(HttpStatusCode.NotModified));
        if (!Pages.TryGetValue(address, out string? text)) return Task.FromResult(new HttpResponseMessage(HttpStatusCode.NotFound));
        var response = new HttpResponseMessage { Content = new StringContent(text) };
        response.Headers.TryAddWithoutValidation("ETag", ETag);
        return Task.FromResult(response);
    }
}
```

Now three days without a network take a few milliseconds:

```csharp
[Fact]
public async Task Without_a_network_the_old_copy_is_used_and_says_so()
{
    DateTimeOffset before = _clock.GetUtcNow();
    await GetAsync();
    _clock.Advance(TimeSpan.FromDays(3));
    _web.IsDown = true;

    var answer = Assert.IsType<Outdated>((await GetAsync()).Value);

    Assert.Equal((before, "no route to host"), (answer.CheckedAt, answer.Reason));
}
```

`FakeTimeProvider` is from Microsoft's package `Microsoft.Extensions.TimeProvider.Testing`. Its clock only moves when you say so.

The most important tests are about things that must **not** happen. A damaged copy isn't trusted. Nonsense from the network never replaces a good copy. And `check` returns 0 only when it could really look:

```csharp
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

    Assert.Equal(exitCode, await new Commands(_output).CheckAsync(Path.Combine(_folder.Path, "Web"), feed));
    Assert.Contains(text, _output.ToString(), StringComparison.Ordinal);
}
```

## Step 7: ask the second judge

```console
$ cd shop/Shop.Web
$ dotnet package list --vulnerable --include-transitive
```

It finds 5 packages with 16 advisories in Shop.Web, and 4 packages with 6 in Shop.Data. flarelock finds the same ones. If your numbers differ from each other, that's a bug worth hunting.

Then run flarelock on itself. It should say `ok` three times. If it doesn't, you know what to do.

## Practice

**1.** The page is written under its hash. What happens when two flarelocks run at the same time and write the same page?

:::answer
Nothing bad. Each writes to a temporary file with a random name, and both rename it to the same name. The content is the same, so it doesn't matter who's last.
:::

**2.** In a big old project you want CI to fail only for high and critical holes at first. Add an option `--at-least`.

:::hint
`Option<Severity>` understands the names of an enum by itself. The findings should still be printed. Only the exit code changes.
:::

:::solution
In `Program.cs`:

```csharp
var atLeast = new Option<Severity>("--at-least") { Description = "Only fail for holes that are this bad", DefaultValueFactory = _ => Severity.Low };
```

Add it to the command, and pass on `parsed.GetValue(atLeast)`. In `CheckAsync`, take a parameter `Severity atLeast = Severity.Low`, start with `Severity? worst = null`, and after each audit:

```csharp
if (findings.Count > 0 && (worst is null || findings[0].Worst > worst)) worst = findings[0].Worst;
```

The last line becomes:

```csharp
return worst >= atLeast ? ExitCode.Found : ExitCode.Ok;
```

If nothing was found, `worst` is null, and a comparison with null is `false`. For Shop.Data, `--at-least critical` now gives 0, and `--at-least high` gives 1. A misspelled word is refused, and you're shown the ones that exist.
:::

**3.** Why does `ReadCopy` return null for a damaged copy instead of throwing an exception?

:::answer
For the caller there's no difference between "no copy" and "a broken copy". In both cases it has to fetch a new one. And if that fails too, the answer is `Unavailable`, so nothing is hidden.
:::

## The files

:::solution Flarelock.Core/Advisories.cs
```csharp
using System.Text.Json;

namespace Flarelock.Core;

// The numbers are NuGet's.
public enum Severity { Low = 0, Moderate = 1, High = 2, Critical = 3 }

/// <summary>One known hole in one package.</summary>
public sealed record Advisory(PackageId Package, Severity Severity, Uri Url, VersionRange Affected)
{
    /// <summary>GitHub's number for it, such as GHSA-5crp-9r3c-p9vr.</summary>
    public string Id => Url.Segments[^1];
}

/// <summary>All known holes, found by the name of the package.</summary>
public sealed class AdvisoryDatabase
{
    private sealed record AdvisoryJson(Uri? Url, int? Severity, string? Versions);

    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web);

    private readonly Dictionary<PackageId, List<Advisory>> _byPackage = [];

    public int Count => _byPackage.Values.Sum(advisories => advisories.Count);

    /// <summary>Reads the pages of NuGet's vulnerability feed. One entry we can't read, and it refuses them all.</summary>
    public static AdvisoryDatabase Parse(IEnumerable<string> pages)
    {
        var database = new AdvisoryDatabase();
        foreach (string page in pages)
        {
            var packages = JsonSerializer.Deserialize<Dictionary<string, List<AdvisoryJson>>>(page, Options) ?? throw new FormatException("a page of advisories is empty");
            foreach ((string name, List<AdvisoryJson> entries) in packages)
            {
                var package = new PackageId(name);
                if (!database._byPackage.TryGetValue(package, out List<Advisory>? known)) database._byPackage[package] = known = [];
                known.AddRange(entries.Select(entry => ToAdvisory(package, entry)));
            }
        }
        return database;
    }

    /// <summary>The holes in this version, the worst first.</summary>
    public IReadOnlyList<Advisory> Find(PackageId package, PackageVersion version) =>
        !_byPackage.TryGetValue(package, out List<Advisory>? known) ? [] :
        [.. known.Where(advisory => advisory.Affected.Contains(version))
                 .DistinctBy(advisory => advisory.Url)
                 .OrderByDescending(advisory => advisory.Severity)
                 .ThenBy(advisory => advisory.Id, StringComparer.Ordinal)];

    private static Advisory ToAdvisory(PackageId package, AdvisoryJson entry)
    {
        if (entry is not { Url: { IsAbsoluteUri: true } url, Severity: >= 0 and <= 3 and int severity, Versions: { } versions })
        {
            throw new FormatException($"an advisory for {package} can't be read");
        }
        return new Advisory(package, (Severity)severity, url, VersionRange.Parse(versions));
    }
}
```
:::

:::solution Flarelock.Core/Audit.cs
```csharp
namespace Flarelock.Core;

/// <summary>A package with known holes, and how it got into the project.</summary>
public sealed record Finding(PackageId Package, PackageVersion Version, IReadOnlyList<PackageId> Way, IReadOnlyList<Advisory> Advisories)
{
    public Severity Worst => Advisories[0].Severity;
}

public static class Audit
{
    /// <summary>Everything that's wrong in one project, the worst first. A package that several frameworks share is reported once.</summary>
    public static IReadOnlyList<Finding> Run(IEnumerable<PackageGraph> graphs, AdvisoryDatabase database)
    {
        IEnumerable<Finding> findings =
            from graph in graphs
            from package in graph.Packages
            let advisories = database.Find(package.Id, package.Version!)
            where advisories.Count > 0
            select new Finding(package.Id, package.Version!, graph.Why(package.Id), advisories);

        return [.. findings.DistinctBy(finding => (finding.Package, finding.Version))
                           .OrderByDescending(finding => finding.Worst)
                           .ThenBy(finding => finding.Package)];
    }
}
```
:::

:::solution Flarelock/NugetFeed.cs
```csharp
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Flarelock.Core;

namespace Flarelock;

/// <summary>We asked, or our copy is new enough.</summary>
public sealed record Current(AdvisoryDatabase Database, DateTimeOffset CheckedAt);

/// <summary>We couldn't ask, but we have an older copy.</summary>
public sealed record Outdated(AdvisoryDatabase Database, DateTimeOffset CheckedAt, string Reason);

/// <summary>We couldn't ask, and there's no copy.</summary>
public sealed record Unavailable(string Reason);

public union FeedAnswer(Current, Outdated, Unavailable);

/// <summary>Gets the list of known holes from nuget.org, and keeps a copy on disk.</summary>
public sealed class NugetFeed(HttpClient http, string folder, TimeProvider clock)
{
    public static readonly Uri Index = new("https://api.nuget.org/v3/vulnerabilities/index.json");
    public static readonly TimeSpan GoodFor = TimeSpan.FromHours(6);      // nuget.org says so, in Cache-Control

    private sealed record IndexEntry([property: JsonPropertyName("@id")] Uri Id);

    /// <summary>What's in the copy. Pages are stored under the hash of their content.</summary>
    private sealed record Manifest(DateTimeOffset CheckedAt, string? ETag, Dictionary<string, string> Pages);

    private sealed record Copy(Manifest Manifest, AdvisoryDatabase Database);

    private string ManifestPath => Path.Combine(folder, "manifest.json");

    public async Task<FeedAnswer> GetAsync(CancellationToken stop = default)
    {
        Copy? copy = ReadCopy();
        if (copy is not null && clock.GetUtcNow() - copy.Manifest.CheckedAt < GoodFor) return new Current(copy.Database, copy.Manifest.CheckedAt);
        try
        {
            copy = await DownloadAsync(copy, stop);
            return new Current(copy.Database, copy.Manifest.CheckedAt);
        }
        catch (Exception problem) when (IsExpected(problem) && !stop.IsCancellationRequested)
        {
            return copy is null ? new Unavailable(problem.Message) : new Outdated(copy.Database, copy.Manifest.CheckedAt, problem.Message);
        }
    }

    // The network, a timeout, or an answer we can't read. Anything else is a mistake of ours, and shall crash.
    private static bool IsExpected(Exception problem) => problem is HttpRequestException or OperationCanceledException or IOException or JsonException or FormatException;

    private async Task<Copy> DownloadAsync(Copy? old, CancellationToken stop)
    {
        DateTimeOffset now = clock.GetUtcNow();
        using var request = new HttpRequestMessage(HttpMethod.Get, Index);
        if (old?.Manifest.ETag is { } known) request.Headers.TryAddWithoutValidation("If-None-Match", known);
        using HttpResponseMessage response = await http.SendAsync(request, stop);
        if (old is not null && response.StatusCode == HttpStatusCode.NotModified)
        {
            Copy same = old with { Manifest = old.Manifest with { CheckedAt = now } };
            WriteSafely(ManifestPath, JsonSerializer.Serialize(same.Manifest));
            return same;
        }
        response.EnsureSuccessStatusCode();

        IndexEntry[] index = JsonSerializer.Deserialize<IndexEntry[]>(await response.Content.ReadAsStringAsync(stop)) ?? [];
        if (index.Length == 0) throw new FormatException("the list of advisory pages is empty");
        Dictionary<string, string> pages = [], hashes = [];
        foreach (string address in index.Select(entry => entry.Id.AbsoluteUri))
        {
            string text = await PageAsync(address, old, stop);
            pages[address] = text;
            hashes[address] = Hash(text);
        }
        var copy = new Copy(new Manifest(now, response.Headers.ETag?.ToString() ?? RawETag(response), hashes), AdvisoryDatabase.Parse(pages.Values));
        Save(copy.Manifest, pages.Values);
        return copy;
    }

    // A page never changes under its address, so one that we have needn't be fetched again.
    private async Task<string> PageAsync(string address, Copy? old, CancellationToken stop) =>
        old?.Manifest.Pages.TryGetValue(address, out string? hash) == true
            ? await File.ReadAllTextAsync(PagePath(hash), stop)
            : await http.GetStringAsync(address, stop);

    // nuget.org sends its ETag without quotes. That's against the rules, so .NET doesn't parse it.
    private static string? RawETag(HttpResponseMessage response) => response.Headers.NonValidated.TryGetValues("ETag", out var values) ? values.ToString() : null;

    // First the pages, then the manifest that names them. If we're stopped in between, the old copy is still complete.
    private void Save(Manifest manifest, IEnumerable<string> pages)
    {
        Directory.CreateDirectory(folder);
        foreach (string page in pages) WriteSafely(PagePath(Hash(page)), page);
        WriteSafely(ManifestPath, JsonSerializer.Serialize(manifest));
        foreach (string file in Directory.EnumerateFiles(folder, "page-*.json"))
        {
            if (!manifest.Pages.Values.Any(hash => PagePath(hash) == file)) File.Delete(file);
        }
    }

    /// <summary>The copy, or null if there's none. A damaged one counts as none.</summary>
    private Copy? ReadCopy()
    {
        try
        {
            Manifest? manifest = JsonSerializer.Deserialize<Manifest>(File.ReadAllText(ManifestPath));
            if (manifest is not { Pages.Count: > 0 }) return null;
            List<string> pages = [];
            foreach (string hash in manifest.Pages.Values)
            {
                string page = File.ReadAllText(PagePath(hash));
                if (Hash(page) != hash) return null;
                pages.Add(page);
            }
            return new Copy(manifest, AdvisoryDatabase.Parse(pages));
        }
        catch (Exception problem) when (problem is IOException or JsonException or FormatException)
        {
            return null;
        }
    }

    private string PagePath(string hash) => Path.Combine(folder, $"page-{hash}.json");

    private static string Hash(string text) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

    // A file is either the old one or the new one, never half of it.
    private static void WriteSafely(string path, string text)
    {
        string unfinished = $"{path}.{Guid.NewGuid():N}.tmp";
        File.WriteAllText(unfinished, text);
        File.Move(unfinished, path, overwrite: true);
    }
}
```
:::

:::solution Flarelock/Commands.cs (changed)
```csharp
using System.Globalization;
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

    public async Task<int> CheckAsync(string folder, NugetFeed feed, CancellationToken stop = default)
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
        if (database is null) return ExitCode.CouldNotCheck;

        int projects = 0, unread = 0, packages = 0;
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            projects++;
            switch (found)
            {
                case LockedProject project:
                    IReadOnlyList<Finding> findings = Audit.Run(project.Graphs, database);
                    packages += findings.Count;
                    output.WriteLine($"{project.Name}: {(findings.Count == 0 ? "ok" : $"{Count(findings.Count, "package")} with known holes")}");
                    foreach (Finding finding in findings) Write(finding);
                    break;
                case UnreadProject project:
                    unread++;
                    Unread(project);
                    break;
            }
        }
        output.WriteLine($"{Count(projects, "project")}, {unread} not checked. {Count(packages, "package")} with known holes, {database.Count} advisories.");
        if (warning is not null || unread > 0 || projects == 0) return ExitCode.CouldNotCheck;
        return packages > 0 ? ExitCode.Found : ExitCode.Ok;
    }

    private void Write(Finding finding)
    {
        string way = finding.Way.Count == 1 ? "you chose it" : $"through {string.Join(" > ", finding.Way.SkipLast(1))}";
        string more = finding.Advisories.Count == 1 ? "" : $" and {finding.Advisories.Count - 1} more";
        output.WriteLine($"  {finding.Worst.ToString().ToUpperInvariant(),-9} {finding.Package} {finding.Version}, {way}");
        output.WriteLine($"            {finding.Advisories[0].Url}{more}");
    }

    private static string Count(int number, string thing) => number == 1 ? $"1 {thing}" : $"{number} {thing}s";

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

var commands = new Commands(Console.Out);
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

var check = new Command("check", "Do your projects use packages with known holes?") { folder };
check.SetAction((parsed, stop) => commands.CheckAsync(parsed.GetRequiredValue(folder).FullName, feed, stop));

var root = new RootCommand("Checks the packages of your .NET projects for known security holes") { check, covers, list, why };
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

:::solution Flarelock.Tests/Samples.cs (changed)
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

    public const string Advisories = """
        {
          "json": [ { "url": "https://github.com/advisories/GHSA-json-json-json", "severity": 2, "versions": "(, 13.0.1)" } ],
          "log": [
            { "url": "https://github.com/advisories/GHSA-logs-logs-low1", "severity": 0, "versions": "[2.0.0, 3.0.0)" },
            { "url": "https://github.com/advisories/GHSA-logs-logs-crit", "severity": 3, "versions": "(, 2.0.10)" },
            { "url": "https://github.com/advisories/GHSA-logs-logs-crit", "severity": 3, "versions": "[2.0.8, 2.0.8]" }
          ],
          "tokens": [ { "url": "https://github.com/advisories/GHSA-toke-toke-toke", "severity": 1, "versions": "[6.0.0, 6.9.0]" } ]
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

:::solution Flarelock.Tests/FakeWeb.cs
```csharp
using System.Net;

namespace Flarelock.Tests;

/// <summary>A small nuget.org without a network.</summary>
public sealed class FakeWeb : HttpMessageHandler
{
    public const string Page = "https://api.nuget.org/v3-vulnerabilities/1/vulnerability.base.json";

    /// <summary>What's behind each address.</summary>
    public Dictionary<string, string> Pages { get; } = new()
    {
        [NugetFeed.Index.AbsoluteUri] = $$"""[{ "@name": "base", "@id": "{{Page}}" }]""",
        [Page] = Samples.Advisories,
    };

    public string ETag { get; set; } = "0x1";

    public bool IsDown { get; set; }

    public List<string> Requests { get; } = [];

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (IsDown) throw new HttpRequestException("no route to host");
        string address = request.RequestUri!.AbsoluteUri;
        bool isKnown = request.Headers.NonValidated.TryGetValues("If-None-Match", out var tags) && tags.ToString() == ETag;
        Requests.Add(isKnown ? $"{address} (304)" : address);
        if (isKnown) return Task.FromResult(new HttpResponseMessage(HttpStatusCode.NotModified));
        if (!Pages.TryGetValue(address, out string? text)) return Task.FromResult(new HttpResponseMessage(HttpStatusCode.NotFound));
        var response = new HttpResponseMessage { Content = new StringContent(text) };
        response.Headers.TryAddWithoutValidation("ETag", ETag);
        return Task.FromResult(response);
    }
}
```
:::

:::solution Flarelock.Tests/AuditTests.cs and FeedTests.cs
First add the package with the test clock:

```console
$ dotnet add Flarelock.Tests package Microsoft.Extensions.TimeProvider.Testing
```

```csharp
using Flarelock.Core;

namespace Flarelock.Tests;

public class AuditTests
{
    private readonly AdvisoryDatabase _database = AdvisoryDatabase.Parse([Samples.Advisories]);

    [Fact]
    public void Findings_are_reported_once_with_the_worst_first()
    {
        IReadOnlyList<Finding> findings = Audit.Run(LockFile.Parse(Samples.Web), _database);

        Assert.Equal(["Log 2.0.8 Critical", "Json 12.0.3 High"], findings.Select(finding => $"{finding.Package} {finding.Version} {finding.Worst}"));
        Assert.Equal(["GHSA-logs-logs-crit", "GHSA-logs-logs-low1"], findings[0].Advisories.Select(advisory => advisory.Id));
        Assert.Equal(["Auth", "Tokens", "Json"], findings[1].Way.Select(id => id.Name));
    }

    [Theory]
    [InlineData("""{ "json": [ { "severity": 2, "versions": "(, 1.0)" } ] }""")]
    [InlineData("""{ "json": [ { "url": "https://x.example/1", "severity": 7, "versions": "(, 1.0)" } ] }""")]
    [InlineData("""{ "json": [ { "url": "https://x.example/1", "severity": 2, "versions": "old ones" } ] }""")]
    [InlineData("null")]
    public void One_advisory_we_cannot_read_is_one_too_many(string page) =>
        Assert.Throws<FormatException>(() => AdvisoryDatabase.Parse([page]));
}
```

```csharp
using Flarelock.Core;
using Microsoft.Extensions.Time.Testing;

namespace Flarelock.Tests;

public sealed class FeedTests : IDisposable
{
    private readonly TemporaryFolder _folder = new();
    private readonly FakeTimeProvider _clock = new(new DateTimeOffset(2026, 12, 24, 9, 0, 0, TimeSpan.Zero));
    private readonly FakeWeb _web = new();
    private readonly HttpClient _http;

    public FeedTests() => _http = new HttpClient(_web);

    public void Dispose()
    {
        _http.Dispose();
        _folder.Dispose();
    }

    // A new one each time, as if the program had been started again.
    private Task<FeedAnswer> GetAsync() => new NugetFeed(_http, _folder.Path, _clock).GetAsync();

    [Fact]
    public async Task A_new_copy_is_used_without_asking()
    {
        await GetAsync();
        _clock.Advance(TimeSpan.FromHours(5));

        var answer = Assert.IsType<Current>((await GetAsync()).Value);

        Assert.Equal(5, answer.Database.Count);
        Assert.Equal([NugetFeed.Index.AbsoluteUri, FakeWeb.Page], _web.Requests);
    }

    [Fact]
    public async Task After_six_hours_we_ask_whether_anything_changed()
    {
        await GetAsync();
        _clock.Advance(TimeSpan.FromHours(7));
        await GetAsync();
        _clock.Advance(TimeSpan.FromHours(5));      // the clock starts again when the answer is "nothing"
        await GetAsync();

        Assert.Equal([NugetFeed.Index.AbsoluteUri, FakeWeb.Page, $"{NugetFeed.Index} (304)"], _web.Requests);
    }

    [Fact]
    public async Task Only_new_pages_are_fetched()
    {
        await GetAsync();
        _clock.Advance(TimeSpan.FromDays(1));
        const string update = "https://api.nuget.org/v3-vulnerabilities/1/2/vulnerability.update.json";
        _web.ETag = "0x2";
        _web.Pages[NugetFeed.Index.AbsoluteUri] = $$"""[{ "@id": "{{FakeWeb.Page}}" }, { "@id": "{{update}}" }]""";
        _web.Pages[update] = """{ "auth": [ { "url": "https://github.com/advisories/GHSA-auth-auth-auth", "severity": 3, "versions": "(, 9.0.0)" } ] }""";
        _web.Requests.Clear();

        var answer = Assert.IsType<Current>((await GetAsync()).Value);

        Assert.Equal(6, answer.Database.Count);
        Assert.Equal([NugetFeed.Index.AbsoluteUri, update], _web.Requests);
    }

    [Fact]
    public async Task Without_a_network_the_old_copy_is_used_and_says_so()
    {
        DateTimeOffset before = _clock.GetUtcNow();
        await GetAsync();
        _clock.Advance(TimeSpan.FromDays(3));
        _web.IsDown = true;

        var answer = Assert.IsType<Outdated>((await GetAsync()).Value);

        Assert.Equal((before, "no route to host"), (answer.CheckedAt, answer.Reason));
    }

    [Theory]
    [InlineData("")]
    [InlineData("<html>Please sign in to the hotel's network</html>")]
    [InlineData("[]")]
    public async Task An_answer_that_makes_no_sense_never_replaces_the_copy(string nonsense)
    {
        await GetAsync();
        _clock.Advance(TimeSpan.FromDays(1));
        _web.ETag = "0x2";
        _web.Pages[NugetFeed.Index.AbsoluteUri] = nonsense;

        var answer = Assert.IsType<Outdated>((await GetAsync()).Value);

        Assert.Equal(5, answer.Database.Count);
    }

    [Fact]
    public async Task A_damaged_copy_counts_as_none()
    {
        await GetAsync();
        string page = Assert.Single(Directory.GetFiles(_folder.Path, "page-*.json"));
        await File.WriteAllTextAsync(page, "{}");        // valid JSON, and no advisories in it
        _web.IsDown = true;

        Assert.IsType<Unavailable>((await GetAsync()).Value);
    }

    [Fact]
    public async Task Stopping_is_not_a_failure_of_the_network()
    {
        using var stop = new CancellationTokenSource();
        await stop.CancelAsync();

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => new NugetFeed(_http, _folder.Path, _clock).GetAsync(stop.Token));
    }
}
```
:::

:::solution Flarelock.Tests/CommandTests.cs (changed)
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

        Assert.Equal(exitCode, await new Commands(_output).CheckAsync(Path.Combine(_folder.Path, "Web"), feed));
        Assert.Contains(text, _output.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_folder_without_projects_is_not_ok()
    {
        using var http = new HttpClient(new FakeWeb());
        var feed = new NugetFeed(http, _folder.Path, TimeProvider.System);

        Assert.Equal(ExitCode.CouldNotCheck, await new Commands(_output).CheckAsync(_folder.Path, feed));
    }
}
```
:::

## Self-check

> [!CHECK]
> - What was wrong with the twenty-line version, and why did nobody notice?
> - Which three answers can the feed give, and what does each mean for the exit code?
> - Why is the manifest written last?
> - What does an `ETag` save?
> - Why is one unreadable advisory a reason to refuse the list?

## Checkpoint

flarelock tells you the truth about your packages, and tells you when it can't. Next: [F1.4: What's new since yesterday](/tracks/csharp-full-scale/f1-4-history). After a week, you won't read a list that's always the same.

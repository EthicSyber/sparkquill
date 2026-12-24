---
title: "F1.1: Versions that sort themselves"
group: "Level 1: Solid (flarelock)"
summary: Start the package scanner with its smallest and most important part - versions and ranges that compare correctly, checked against NuGet's own library.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

Your program uses a handful of packages, and those use others. A small web project easily gets 26. When somebody finds a security hole in one of them, it's a hole in your program too, and nobody calls you.

The holes are published, though. nuget.org has a list of about 8,400. **flarelock** will compare that list with your projects. By the end of level 1 it checks everything you have in less than a second, remembers what it saw, and prints the commands that repair it.

It all rests on one question. The list says "versions `[8.0.0, 8.0.4]` are vulnerable". Is yours in there?

```text
$ flarelock covers "[8.0.0, 8.0.4]" 8.0.10 8.0.4 8.0.4-rc.1
8.0.4-rc.1               yes
8.0.4                    yes
8.0.10                   no
```

## What you'll learn

- Splitting a program into projects, so that the compiler guards your design
- A type of your own that compares, sorts and works as a key in a dictionary
- Refusing bad input at the door
- Testing against a judge: somebody else's correct program

## Break it: a version is text, isn't it?

It looks like text, and text can be compared:

```csharp
// The obvious way: a version is text, so compare it as text.
(string Package, string Version, string Below)[] questions =
[
    ("log4net",          "2.0.8",  "2.0.10"),
    ("log4net",          "2.0.17", "3.0.0"),
    ("System.Text.Json", "8.0.10", "8.0.5"),
    ("Newtonsoft.Json",  "9.0.1",  "13.0.1"),
];
foreach ((string package, string version, string below) in questions)
{
    bool isOld = string.CompareOrdinal(version, below) < 0;
    Console.WriteLine($"{package} {version}, holes below {below}: {(isOld ? "vulnerable" : "ok")}");
}
```

```text
$ dotnet run naive.cs
log4net 2.0.8, holes below 2.0.10: ok
log4net 2.0.17, holes below 3.0.0: vulnerable
System.Text.Json 8.0.10, holes below 8.0.5: vulnerable
Newtonsoft.Json 9.0.1, holes below 13.0.1: ok
```

Three of the four answers are wrong. Text is compared letter by letter, and `8` comes after `1`. So 2.0.8 is "later" than 2.0.10, and a critical hole is waved through.

How bad is that in practice? I took every version of three well-known packages, asked for every range on the real list from December 2026, and compared the two ways:

```text
Newtonsoft.Json:    86 questions, 55 holes missed,  0 false alarms
log4net:           539 questions, 20 holes missed,  2 false alarms
System.Text.Json: 1536 questions, 16 holes missed, 47 false alarms
```

.NET has a class `Version`, and it knows that 10 is more than 8. It isn't enough either. `new Version("8.0.0-rc.1")` throws an exception, and it says that 1.0 and 1.0.0 are different.

So we write our own type. It's about a hundred lines, and everything else stands on it.

## Step 1: three projects

```console
$ mkdir flarelock && cd flarelock
$ dotnet new sln -n Flarelock
$ dotnet new classlib -n Flarelock.Core
$ dotnet new console -n Flarelock
$ dotnet new xunit -n Flarelock.Tests
$ dotnet sln add Flarelock.Core Flarelock Flarelock.Tests
$ dotnet add Flarelock reference Flarelock.Core
$ dotnet add Flarelock.Tests reference Flarelock.Core Flarelock
$ dotnet add Flarelock.Tests package NuGet.Versioning
$ dotnet new gitignore
$ git init
```

Delete `Class1.cs` and `UnitTest1.cs`. Then put the project files from [the files](#the-files) in place.

Why three projects, for a program this small?

```text
Flarelock         the edge:  reads files, asks the internet, prints
    |
    v
Flarelock.Core    the core:  decides. No files, no network, no clock
```

**The core gets values and returns values.** A test for it is one line. When something is wrong, you know where to look: either a wrong value came in, or the core made a mistake with a right one.

Everybody agrees with such a rule, and then breaks it on a busy Friday. Here it can't happen quietly. `Flarelock.Core` has no reference to `Flarelock`, so the core can't call the edge. The compiler refuses.

## Step 2: settings for all projects

A file called `Directory.Build.props` applies to every project below its folder:

```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
</Project>
```

Two lines deserve a word:

- `TreatWarningsAsErrors`: a warning that doesn't stop you is one you'll get used to. After a month there are forty, and the important one is number 23.
- `AnalysisLevel` switches on many more checks. They'll catch real bugs in this level, among them one that only happens in Turkey.

`RestorePackagesWithLockFile` makes NuGet write down exactly which packages it chose. In the next lesson, that file is our input.

## Step 3: what is a version?

Take `8.0.4-rc.1+a7f3c2` apart:

```text
8.0.4     up to four numbers
-rc.1     labels: it isn't finished
+a7f3c2   build info: never matters
```

The rules for the order are few:

1. Compare the numbers, one after the other. A missing one counts as 0, so 1.0 is 1.0.0.0.
2. If they're the same, an unfinished version comes **before** the finished one. 8.0.4-rc.1 is older than 8.0.4.
3. Compare the labels, one after the other. Two numbers are compared as numbers, and a number comes before a word. Capitals don't matter.
4. If one runs out of labels first, it comes first.

A constructor can't say no politely, so ours is private. The only way to a version is through `Parse` or `TryParse`:

```csharp
public static bool TryParse(string? text, [NotNullWhen(true)] out PackageVersion? version)
{
    version = null;
    if (text is null) return false;
    string withoutBuild = text.Split('+', 2)[0];           // what follows a + never matters for the order
    string[] halves = withoutBuild.Split('-', 2);

    string[] parts = halves[0].Split('.');
    if (parts.Length > 4) return false;
    int[] numbers = new int[4];
    for (int i = 0; i < parts.Length; i++)
    {
        if (!int.TryParse(parts[i], NumberStyles.None, CultureInfo.InvariantCulture, out numbers[i])) return false;
    }

    string[] labels = halves.Length == 2 ? halves[1].Split('.') : [];
    if (!labels.All(IsLabel)) return false;
    version = new PackageVersion(numbers, labels);
    return true;
}
```

`[NotNullWhen(true)]` tells the compiler what we know: if the method returns `true`, `version` isn't null. Callers then need no `!`.

`NumberStyles.None` matters too. Without it, `int.TryParse` accepts `" 8"` and `"-8"`.

> [!NOTE]
> This is called **parse, don't validate**. A method `IsValidVersion(string)` answers a question, and then you still have a string, and the next method has to ask again. Whoever holds a `PackageVersion` holds a correct one. Nothing after this point ever checks it again.

## Step 4: the order

```csharp
public int CompareTo(PackageVersion? other)
{
    if (other is null) return 1;
    for (int i = 0; i < 4; i++)
    {
        if (_numbers[i] != other._numbers[i]) return _numbers[i].CompareTo(other._numbers[i]);
    }
    // 2.0.0-rc.1 comes before 2.0.0
    if (IsPrerelease != other.IsPrerelease) return IsPrerelease ? -1 : 1;
    foreach ((string mine, string theirs) in _labels.Zip(other._labels))
    {
        int order = CompareLabels(mine, theirs);
        if (order != 0) return order;
    }
    return _labels.Length.CompareTo(other._labels.Length);
}

private static int CompareLabels(string a, string b) => (IsNumber(a), IsNumber(b)) switch
{
    (true, true) => CompareDigits(a, b),
    (true, false) => -1,                                     // numbers come before words
    (false, true) => 1,
    _ => string.Compare(a, b, StringComparison.OrdinalIgnoreCase),
};

// Build numbers such as 20261224093015123 don't fit into an int. A longer number is a bigger one.
private static int CompareDigits(string a, string b) =>
    a.Length != b.Length ? a.Length.CompareTo(b.Length) : string.CompareOrdinal(a, b);
```

`CompareTo` returns a negative number, zero, or a positive one. That's all `Order()`, `Max()` and `SortedDictionary` need.

Look at `CompareDigits`. Some teams use the date and time as a label, such as `20261224093015123`. That doesn't fit into an `int`. So we don't convert it at all: of two numbers without leading zeros, the longer one is bigger, and if they have the same length, comparing them as text is right.

## Step 5: equal means equal everywhere

Two versions are equal when neither comes first. That's one line. But there's a second half that's easy to forget:

```csharp
public bool Equals(PackageVersion? other) => CompareTo(other) == 0;

// Whatever Equals ignores must be ignored here too.
public override int GetHashCode()
{
    var hash = new HashCode();
    foreach (int number in _numbers) hash.Add(number);
    foreach (string label in _labels) hash.Add(label, StringComparer.OrdinalIgnoreCase);
    return hash.ToHashCode();
}
```

A `HashSet` or a dictionary first asks for the hash code, to find the right drawer. Only then does it look inside with `Equals`. If `1.0.0-RC.1` and `1.0.0-rc.1` are equal and have different hash codes, they land in different drawers, and the set has both. No exception, no warning. It just finds nothing now and then.

So the rule is: **what `Equals` ignores, `GetHashCode` must ignore too.** This is the test for it:

```csharp
[Theory]
[InlineData("1.0", "1.0.0.0")]
[InlineData("1.0.0-RC.1", "1.0.0-rc.1")]
[InlineData("1.0.0+build.7", "1.0.0")]
public void Different_texts_can_be_the_same_version(string a, string b)
{
    HashSet<PackageVersion> set = [PackageVersion.Parse(a), PackageVersion.Parse(b)];
    Assert.Single(set);
}
```

## Step 6: ranges

NuGet writes ranges like in mathematics. `[` and `]` include the end, `(` and `)` don't:

| Range | Means |
|---|---|
| `[8.0.0, 8.0.4]` | from 8.0.0 up to and including 8.0.4 |
| `[7.0.0, 8.0.4)` | from 7.0.0 up to, but not including, 8.0.4 |
| `(, 13.0.1)` | everything before 13.0.1 |
| `[4.3.1]` | exactly 4.3.1 |

A record is enough here, since its four parts say everything. The question itself reads like the table:

```csharp
public bool Contains(PackageVersion version) =>
    (From is null || (IncludesFrom ? version >= From : version > From)) &&
    (To is null || (IncludesTo ? version <= To : version < To));
```

And a list pattern takes the brackets off:

```csharp
if (text is not ['[' or '(', .. string inside, ']' or ')']) return false;
```

In words: the text starts with one of these, ends with one of those, and what's between them is called `inside`. A text with a single letter doesn't match, so there's no index to get wrong.

What about `[2.0.0, 1.0.0]`? No version can be in it. Accepting it would mean "nothing is vulnerable", so it's refused like any other mistake.

## Step 7: ask a judge

You've written tests with the examples you thought of. The bugs are in the ones you didn't think of.

For this problem there's something better than examples: NuGet's own library, `NuGet.Versioning`. It's the judge, because what it says is by definition right. So make hundreds of random versions, and compare every pair in both programs:

```csharp
// NuGet's own library is the judge: random versions, and both must agree about every pair.
[Fact]
public void NuGet_agrees_about_random_versions()
{
    var random = new Random(20261224);
    List<(PackageVersion Ours, NuGetVersion Theirs)> versions = [];
    for (int i = 0; i < 500; i++)
    {
        string text = RandomVersion(random);
        bool isOurs = PackageVersion.TryParse(text, out PackageVersion? ours);
        Assert.True(NuGetVersion.TryParse(text, out NuGetVersion? theirs) == isOurs, $"only one of us can read {text}");
        if (isOurs) versions.Add((ours!, theirs!));
    }
    foreach ((PackageVersion ours, NuGetVersion theirs) in versions)
    {
        foreach ((PackageVersion ours2, NuGetVersion theirs2) in versions)
        {
            Assert.True(Math.Sign(theirs.CompareTo(theirs2)) == Math.Sign(ours.CompareTo(ours2)), $"we don't agree about {theirs} and {theirs2}");
        }
    }
}

// Small numbers, so that many versions are nearly the same.
private static string RandomVersion(Random random)
{
    string numbers = string.Join('.', Enumerable.Range(0, random.Next(1, 5)).Select(_ => random.Next(12)));
    string[] words = ["rc", "RC", "beta", "preview", "x-1", "0", "1", "9", "10", "01"];
    string labels = string.Join('.', random.GetItems(words, random.Next(4)));
    return labels == "" ? numbers : $"{numbers}-{labels}";
}
```

Three things make this a good test:

- **The numbers are small.** With random numbers up to a million, two versions would never share a beginning, and only the first rule would be tested.
- **The seed is fixed.** The same versions come every time, so a failure can be repeated.
- **It says which pair.** "False isn't true" would help nobody.

It found a mistake in my first version of this code. I had accepted `1.0-rc.01` and thought that was generous. NuGet refuses it, because the rules forbid zeros in front.

Why not use the library in the program, then? In a program for work, do. Here you want to know how it's made. And notice what a test project may do: it can use a package that the program itself never sees.

> [!CHALLENGE]
> Change `CompareLabels` so that words are compared with `string.CompareOrdinal`. That's a mistake people really make. Two tests fail, and one says `we don't agree about 10.0.0-rc.RC.10 and 10.0.0-RC.x-1`. Put it back.

## Practice

**1.** Why is `Equals` written with `CompareTo`, and not with its own rules?

:::answer
With two sets of rules, one day only one of them gets changed. Then two versions could be "equal" while one of them sorts first, and a sorted list and a set would disagree. One place decides, and the other asks it.
:::

**2.** The order of `versions.Order()` must not depend on the order you started with. Write a test that shuffles.

:::hint
`Random.Shuffle` mixes an array. Compare the texts, not the versions: two equal versions could swap places without anybody noticing.
:::

:::solution
```csharp
[Fact]
public void The_start_order_does_not_matter()
{
    string[] mixed = [.. InOrder];
    new Random(1).Shuffle(mixed);

    Assert.Equal(InOrder, mixed.Select(PackageVersion.Parse).Order().Select(version => version.ToString()));
}
```

`InOrder` has no two versions that are equal, so there's only one right result.
:::

**3.** `8.0.4-rc.1` is in `[7.0.0, 8.0.4)`. Is that good or bad for a security scanner?

:::answer
Good. The hole was closed in 8.0.4, and the release candidate came before it. Most likely it still has the hole. The order of versions gives the careful answer by itself.
:::

## The files

:::solution Directory.Build.props
```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
</Project>
```
:::

:::solution The three project files
`Flarelock.Core/Flarelock.Core.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk" />
```

`Flarelock/Flarelock.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>flarelock</AssemblyName>
    <RootNamespace>Flarelock</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="..\Flarelock.Core\Flarelock.Core.csproj" />
  </ItemGroup>

</Project>
```

`Flarelock.Tests/Flarelock.Tests.csproj`:

```xml
﻿<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <NoWarn>$(NoWarn);CA1707</NoWarn> <!-- underscores make test names readable -->
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="coverlet.collector" Version="6.0.4" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="NuGet.Versioning" Version="8.0.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Flarelock.Core\Flarelock.Core.csproj" />
    <ProjectReference Include="..\Flarelock\Flarelock.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Flarelock.Core/PackageVersion.cs
```csharp
using System.Diagnostics.CodeAnalysis;
using System.Globalization;

namespace Flarelock.Core;

/// <summary>A NuGet version: up to four numbers, and labels such as rc.1 if it isn't finished yet.</summary>
public sealed class PackageVersion : IComparable<PackageVersion>, IEquatable<PackageVersion>
{
    private readonly int[] _numbers;       // always four: 1.2 is 1.2.0.0
    private readonly string[] _labels;     // none for a finished release

    private PackageVersion(int[] numbers, string[] labels)
    {
        _numbers = numbers;
        _labels = labels;
    }

    public int Major => _numbers[0];

    public bool IsPrerelease => _labels.Length > 0;

    public static PackageVersion Parse(string text) =>
        TryParse(text, out PackageVersion? version) ? version : throw new FormatException($"'{text}' isn't a version");

    public static bool TryParse(string? text, [NotNullWhen(true)] out PackageVersion? version)
    {
        version = null;
        if (text is null) return false;
        string withoutBuild = text.Split('+', 2)[0];           // what follows a + never matters for the order
        string[] halves = withoutBuild.Split('-', 2);

        string[] parts = halves[0].Split('.');
        if (parts.Length > 4) return false;
        int[] numbers = new int[4];
        for (int i = 0; i < parts.Length; i++)
        {
            if (!int.TryParse(parts[i], NumberStyles.None, CultureInfo.InvariantCulture, out numbers[i])) return false;
        }

        string[] labels = halves.Length == 2 ? halves[1].Split('.') : [];
        if (!labels.All(IsLabel)) return false;
        version = new PackageVersion(numbers, labels);
        return true;
    }

    public int CompareTo(PackageVersion? other)
    {
        if (other is null) return 1;
        for (int i = 0; i < 4; i++)
        {
            if (_numbers[i] != other._numbers[i]) return _numbers[i].CompareTo(other._numbers[i]);
        }
        // 2.0.0-rc.1 comes before 2.0.0
        if (IsPrerelease != other.IsPrerelease) return IsPrerelease ? -1 : 1;
        foreach ((string mine, string theirs) in _labels.Zip(other._labels))
        {
            int order = CompareLabels(mine, theirs);
            if (order != 0) return order;
        }
        return _labels.Length.CompareTo(other._labels.Length);
    }

    public bool Equals(PackageVersion? other) => CompareTo(other) == 0;

    public override bool Equals(object? obj) => Equals(obj as PackageVersion);

    // Whatever Equals ignores must be ignored here too.
    public override int GetHashCode()
    {
        var hash = new HashCode();
        foreach (int number in _numbers) hash.Add(number);
        foreach (string label in _labels) hash.Add(label, StringComparer.OrdinalIgnoreCase);
        return hash.ToHashCode();
    }

    public override string ToString()
    {
        string numbers = string.Join('.', _numbers.Take(_numbers[3] == 0 ? 3 : 4));
        return IsPrerelease ? $"{numbers}-{string.Join('.', _labels)}" : numbers;
    }

    public static bool operator ==(PackageVersion? a, PackageVersion? b) => a is null ? b is null : a.Equals(b);
    public static bool operator !=(PackageVersion? a, PackageVersion? b) => !(a == b);
    public static bool operator <(PackageVersion a, PackageVersion b) => a.CompareTo(b) < 0;
    public static bool operator >(PackageVersion a, PackageVersion b) => a.CompareTo(b) > 0;
    public static bool operator <=(PackageVersion a, PackageVersion b) => a.CompareTo(b) <= 0;
    public static bool operator >=(PackageVersion a, PackageVersion b) => a.CompareTo(b) >= 0;

    private static int CompareLabels(string a, string b) => (IsNumber(a), IsNumber(b)) switch
    {
        (true, true) => CompareDigits(a, b),
        (true, false) => -1,                                     // numbers come before words
        (false, true) => 1,
        _ => string.Compare(a, b, StringComparison.OrdinalIgnoreCase),
    };

    // Build numbers such as 20261224093015123 don't fit into an int. A longer number is a bigger one.
    private static int CompareDigits(string a, string b) =>
        a.Length != b.Length ? a.Length.CompareTo(b.Length) : string.CompareOrdinal(a, b);

    private static bool IsNumber(string label) => label.All(char.IsAsciiDigit);

    private static bool IsLabel(string label) =>
        label.Length > 0 && label.All(c => char.IsAsciiLetterOrDigit(c) || c == '-') &&
        !(IsNumber(label) && label.Length > 1 && label[0] == '0');           // SemVer: no 01
}
```
:::

:::solution Flarelock.Core/VersionRange.cs
```csharp
using System.Diagnostics.CodeAnalysis;

namespace Flarelock.Core;

/// <summary>Versions from one to another. [ and ] include the end itself, ( and ) don't. No version means no limit.</summary>
public sealed record VersionRange(PackageVersion? From, bool IncludesFrom, PackageVersion? To, bool IncludesTo)
{
    public bool Contains(PackageVersion version) =>
        (From is null || (IncludesFrom ? version >= From : version > From)) &&
        (To is null || (IncludesTo ? version <= To : version < To));

    public static VersionRange Parse(string text) =>
        TryParse(text, out VersionRange? range) ? range : throw new FormatException($"'{text}' isn't a range of versions");

    public static bool TryParse(string? text, [NotNullWhen(true)] out VersionRange? range)
    {
        range = null;
        if (text is not ['[' or '(', .. string inside, ']' or ')']) return false;
        bool includesFrom = text[0] == '[', includesTo = text[^1] == ']';

        string[] ends = inside.Split(',');
        if (ends.Length == 1)
        {
            // [1.2.3] is exactly that version. (1.2.3) would be nothing at all.
            if (!includesFrom || !includesTo || !PackageVersion.TryParse(inside.Trim(), out PackageVersion? only)) return false;
            range = new VersionRange(only, true, only, true);
            return true;
        }
        if (ends.Length != 2 || !TryParseEnd(ends[0], out PackageVersion? from) || !TryParseEnd(ends[1], out PackageVersion? to)) return false;
        if (from is not null && to is not null && from > to) return false;
        range = new VersionRange(from, includesFrom && from is not null, to, includesTo && to is not null);
        return true;
    }

    public override string ToString() => $"{(IncludesFrom ? '[' : '(')}{From}, {To}{(IncludesTo ? ']' : ')')}";

    private static bool TryParseEnd(string text, out PackageVersion? end)
    {
        end = null;
        return text.Trim() == "" || PackageVersion.TryParse(text.Trim(), out end);
    }
}
```
:::

:::solution Flarelock/Program.cs
```csharp
using Flarelock.Core;

if (args is not ["covers", string rangeText, .. string[] versions] || versions.Length == 0)
{
    Console.Error.WriteLine("""Usage: flarelock covers "[1.0.0, 2.0.0)" 1.5.0 2.0.0""");
    return 2;
}

try
{
    VersionRange range = VersionRange.Parse(rangeText);
    foreach (PackageVersion version in versions.Select(PackageVersion.Parse).Order())
    {
        Console.WriteLine($"{version,-24} {(range.Contains(version) ? "yes" : "no")}");
    }
    return 0;
}
catch (FormatException problem)
{
    Console.Error.WriteLine(problem.Message);
    return 2;
}
```
:::

:::solution Flarelock.Tests/VersionTests.cs
```csharp
using Flarelock.Core;
using NuGetVersion = NuGet.Versioning.NuGetVersion;

namespace Flarelock.Tests;

public class VersionTests
{
    // In the right order. Most come from System.Text.Json and log4net.
    private static readonly string[] InOrder =
    [
        "1.2.9", "2.0.0", "2.0.0.1", "2.0.0.2", "2.0.0.11", "2.0.8", "2.0.10",
        "4.6.0-preview6.19259.10", "4.6.0-preview6.19264.9", "4.6.0-rc1.19456.4", "4.6.0",
        "8.0.4", "8.0.10", "10.0.0-preview.9", "10.0.0-preview.10", "10.0.0-preview.10.1", "10.0.0-preview.x", "10.0.0-rc.1", "10.0.0",
    ];

    [Fact]
    public void Versions_have_the_right_order()
    {
        PackageVersion[] versions = [.. InOrder.Select(PackageVersion.Parse)];
        for (int i = 0; i < versions.Length; i++)
        {
            for (int j = 0; j < versions.Length; j++)
            {
                Assert.True(Math.Sign(versions[i].CompareTo(versions[j])) == i.CompareTo(j), $"{versions[i]} and {versions[j]}");
            }
        }
    }

    [Theory]
    [InlineData("1.0", "1.0.0.0")]
    [InlineData("1.0.0-RC.1", "1.0.0-rc.1")]
    [InlineData("1.0.0+build.7", "1.0.0")]
    public void Different_texts_can_be_the_same_version(string a, string b)
    {
        HashSet<PackageVersion> set = [PackageVersion.Parse(a), PackageVersion.Parse(b)];
        Assert.Single(set);
    }

    [Theory]
    [InlineData("")]
    [InlineData("1..2")]
    [InlineData("1.2.3.4.5")]
    [InlineData("-1.0")]
    [InlineData("1.0-")]
    [InlineData("1.0-rc..1")]
    [InlineData("1.0-rc_1")]
    [InlineData("1.0-rc.01")]
    [InlineData("v1.0")]
    [InlineData("99999999999.0")]
    public void Nonsense_is_refused(string text) => Assert.False(PackageVersion.TryParse(text, out _));

    [Theory]
    [InlineData("[8.0.0, 8.0.4]", "8.0.0", true)]
    [InlineData("[8.0.0, 8.0.4]", "8.0.4", true)]
    [InlineData("[8.0.0, 8.0.4]", "8.0.10", false)]
    [InlineData("[7.0.0, 8.0.4)", "8.0.4", false)]
    [InlineData("[7.0.0, 8.0.4)", "8.0.4-rc.1", true)]
    [InlineData("(, 2.0.10)", "2.0.8", true)]
    [InlineData("(1.0.0, )", "1.0.0", false)]
    [InlineData("[4.3.1]", "4.3.1.0", true)]
    public void A_range_knows_what_is_in_it(string range, string version, bool expected) =>
        Assert.Equal(expected, VersionRange.Parse(range).Contains(PackageVersion.Parse(version)));

    [Theory]
    [InlineData("1.0.0")]
    [InlineData("(1.0.0)")]
    [InlineData("[1.0.0, 2.0.0")]
    [InlineData("[2.0.0, 1.0.0]")]
    [InlineData("[1.0, 2.0, 3.0]")]
    [InlineData("[")]
    public void A_broken_range_is_refused(string text) => Assert.False(VersionRange.TryParse(text, out _));

    // NuGet's own library is the judge: random versions, and both must agree about every pair.
    [Fact]
    public void NuGet_agrees_about_random_versions()
    {
        var random = new Random(20261224);
        List<(PackageVersion Ours, NuGetVersion Theirs)> versions = [];
        for (int i = 0; i < 500; i++)
        {
            string text = RandomVersion(random);
            bool isOurs = PackageVersion.TryParse(text, out PackageVersion? ours);
            Assert.True(NuGetVersion.TryParse(text, out NuGetVersion? theirs) == isOurs, $"only one of us can read {text}");
            if (isOurs) versions.Add((ours!, theirs!));
        }
        foreach ((PackageVersion ours, NuGetVersion theirs) in versions)
        {
            foreach ((PackageVersion ours2, NuGetVersion theirs2) in versions)
            {
                Assert.True(Math.Sign(theirs.CompareTo(theirs2)) == Math.Sign(ours.CompareTo(ours2)), $"we don't agree about {theirs} and {theirs2}");
            }
        }
    }

    // Small numbers, so that many versions are nearly the same.
    private static string RandomVersion(Random random)
    {
        string numbers = string.Join('.', Enumerable.Range(0, random.Next(1, 5)).Select(_ => random.Next(12)));
        string[] words = ["rc", "RC", "beta", "preview", "x-1", "0", "1", "9", "10", "01"];
        string labels = string.Join('.', random.GetItems(words, random.Next(4)));
        return labels == "" ? numbers : $"{numbers}-{labels}";
    }
}
```
:::

Run it all:

```console
$ dotnet test
$ dotnet run --project Flarelock -- covers "[8.0.0, 8.0.4]" 8.0.10
```

## Self-check

> [!CHECK]
> - Why does comparing versions as text miss real holes?
> - What does it mean that the compiler guards the design here?
> - What happens in a `HashSet` when equal things have different hash codes?
> - Why does the random test use small numbers and a fixed seed?

## Checkpoint

You have a type that's always valid, sorts correctly and agrees with NuGet about 500 random versions. Next: [F1.2: Why is this package here?](/tracks/csharp-full-scale/f1-2-lock-files) finds out which versions your projects really use. It's more than you wrote down.

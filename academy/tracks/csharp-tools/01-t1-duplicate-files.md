---
title: "T1: Find files you have twice"
group: "Part 1: Tools that look things over"
summary: A duplicate finder that reads only a quarter of the bytes, by asking the cheap questions first.
---
## Why

Photos copied "just in case", three downloads of the same PDF, a backup inside a backup. Folders fill up with files that are there twice, often under different names.

`dupes` finds them:

```text
$ dupes ~/Pictures
```

It only tells you. Deciding which copy to keep is your job.

## First, the obvious way

Two files are the same if their bytes are the same, whatever they're called. Comparing every file with every other is a lot of work: 465 files make 107,880 pairs.

A **hash** is better. It's a short fingerprint of the content: the same bytes always give the same hash, and with SHA-256 nobody has ever found two different files with the same one. So make a hash of each file, and group by it:

```csharp
var byHash = new Dictionary<string, List<string>>();
foreach (string path in Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories))
{
    byte[] content = File.ReadAllBytes(path);
    string hash = Convert.ToHexString(SHA256.HashData(content));
    if (!byHash.TryGetValue(hash, out List<string>? same)) byHash[hash] = same = [];
    same.Add(path);
}
```

It works. But on a folder with 465 files and 407 MB it reads all 407 MB, to find 26 groups. It also loads each file into memory as a whole, so one 30 GB video ends the program: `ReadAllBytes` can't do more than 2 GB.

Most of that reading is wasted. A file of 18,204 bytes can't be the same as a file of 18,205 bytes, and the size costs nothing: the file system knows it already.

## Pseudocode

- List all files with their sizes. Leave out links and empty files.
- **Sieve 1:** group by size. A file with a size of its own is out.
- **Sieve 2:** group what's left by the hash of the first 4 kB. That's one small read for each file.
- **Sieve 3:** group what's still left by the hash of the whole file.
- What stays together after sieve 3 is the same.
- Show the groups, with the biggest waste first.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Dupes && cd Dupes
$ dotnet new sln -n Dupes
$ dotnet new console -n Dupes
$ dotnet new xunit -n Dupes.Tests
$ dotnet sln add Dupes Dupes.Tests
$ dotnet add Dupes.Tests reference Dupes
```

In `Dupes/Dupes.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>dupes</AssemblyName>
```

Delete `UnitTest1.cs`.

### Step 2: `Dupes/DuplicateFinder.cs`

```csharp
using System.Collections.Concurrent;
using System.Security.Cryptography;

namespace Dupes;

public sealed record Skipped(string Path, string Reason);

public sealed record Result(
    IReadOnlyList<IReadOnlyList<string>> Groups,    // each group is a list of files with the same content
    IReadOnlyList<Skipped> Skipped,
    int FilesSeen,
    long BytesRead);

public sealed class DuplicateFinder
{
    private const int HeadSize = 4096;

    private readonly ConcurrentBag<Skipped> _skipped = [];
    private long _bytesRead;

    public async Task<Result> FindAsync(string folder, CancellationToken stop = default)
    {
        List<FileInfo> files = List(folder);

        // Three sieves, each finer and slower than the one before. A file that's alone falls through.
        List<List<FileInfo>> groups = Split([files], file => file.Length);
        groups = await SplitByHashAsync(groups, HeadSize, stop);
        groups = await SplitByHashAsync(groups, long.MaxValue, stop);

        List<IReadOnlyList<string>> found = groups
            .OrderByDescending(group => Wasted(group[0].Length, group.Count))
            .ThenBy(group => group[0].FullName, StringComparer.Ordinal)
            .Select(IReadOnlyList<string> (group) => group.Select(file => file.FullName).Order(StringComparer.Ordinal).ToList())
            .ToList();
        return new Result(found, [.. _skipped.OrderBy(file => file.Path, StringComparer.Ordinal)], files.Count, _bytesRead);
    }

    // The space you'd get back by keeping one.
    public static long Wasted(long size, int count) => size * (count - 1);

    private static List<FileInfo> List(string folder)
    {
        var options = new EnumerationOptions
        {
            RecurseSubdirectories = true,
            IgnoreInaccessible = true,
            // Links would lead to the same file twice, or round in circles.
            AttributesToSkip = FileAttributes.ReparsePoint | FileAttributes.System,
        };
        return new DirectoryInfo(folder).EnumerateFiles("*", options).Where(file => file.Length > 0).ToList();
    }

    private static List<List<FileInfo>> Split<TKey>(IEnumerable<List<FileInfo>> groups, Func<FileInfo, TKey> key) =>
        groups.SelectMany(group => group.GroupBy(key)).Select(group => group.ToList()).Where(group => group.Count > 1).ToList();

    private async Task<List<List<FileInfo>>> SplitByHashAsync(List<List<FileInfo>> groups, long limit, CancellationToken stop)
    {
        var hashes = new ConcurrentDictionary<string, string>();
        var options = new ParallelOptions { MaxDegreeOfParallelism = Environment.ProcessorCount, CancellationToken = stop };
        await Parallel.ForEachAsync(groups.SelectMany(group => group), options, async (file, token) =>
        {
            try
            {
                hashes[file.FullName] = await HashAsync(file, limit, token);
            }
            catch (Exception problem) when (problem is IOException or UnauthorizedAccessException)
            {
                _skipped.Add(new Skipped(file.FullName, problem.Message));
            }
        });
        return Split(groups.Select(group => group.Where(file => hashes.ContainsKey(file.FullName)).ToList()), file => hashes[file.FullName]);
    }

    // The hash of the first limit bytes.
    private async Task<string> HashAsync(FileInfo file, long limit, CancellationToken stop)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        await using FileStream stream = new(file.FullName, FileMode.Open, FileAccess.Read, FileShare.Read, bufferSize: 0, useAsync: true);
        byte[] buffer = new byte[(int)Math.Min(limit, 128 * 1024)];
        long left = limit;
        while (left > 0)
        {
            int read = await stream.ReadAsync(buffer.AsMemory(0, (int)Math.Min(left, buffer.Length)), stop);
            if (read == 0) break;
            hash.AppendData(buffer, 0, read);
            left -= read;
            Interlocked.Add(ref _bytesRead, read);
        }
        return Convert.ToHexString(hash.GetHashAndReset());
    }
}
```

### Step 3: `Dupes/Program.cs`

```csharp
using Dupes;

if (args is not [string folder])
{
    Console.Error.WriteLine("Usage: dupes FOLDER");
    return 2;
}
if (!Directory.Exists(folder))
{
    Console.Error.WriteLine($"There's no folder '{folder}'.");
    return 2;
}

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;    // don't end at once: let the program stop tidily
    stop.Cancel();
};

try
{
    Result result = await new DuplicateFinder().FindAsync(folder, stop.Token);
    long wasted = 0;
    foreach (IReadOnlyList<string> group in result.Groups)
    {
        long size = new FileInfo(group[0]).Length;
        wasted += DuplicateFinder.Wasted(size, group.Count);
        Console.WriteLine($"{group.Count} times {Size(size)}");
        foreach (string path in group) Console.WriteLine($"  {Path.GetRelativePath(folder, path)}");
        Console.WriteLine();
    }
    foreach (Skipped file in result.Skipped) Console.Error.WriteLine($"Skipped {file.Path}: {file.Reason}");
    Console.WriteLine($"{result.FilesSeen:N0} files, {result.Groups.Count:N0} groups of duplicates, {Size(wasted)} could be freed. Read {Size(result.BytesRead)}.");
    return 0;
}
catch (OperationCanceledException)
{
    Console.Error.WriteLine("Stopped.");
    return 130;
}

static string Size(long bytes) => bytes switch
{
    < 1_000 => $"{bytes} bytes",
    < 1_000_000 => $"{bytes / 1e3:0.0} kB",
    < 1_000_000_000 => $"{bytes / 1e6:0.0} MB",
    _ => $"{bytes / 1e9:0.0} GB",
};
```

The numbers a program ends with are part of how it's used: 0 is "all went well", 2 is "you used it wrong", and 130 is what shells expect after Ctrl+C.

### Step 4: `Dupes.Tests/DuplicateFinderTests.cs`

```csharp
namespace Dupes.Tests;

public sealed class DuplicateFinderTests : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("dupes-");

    public void Dispose() => _folder.Delete(recursive: true);

    private string Write(string name, byte[] content)
    {
        string path = Path.Combine(_folder.FullName, name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, content);
        return path;
    }

    private static byte[] Bytes(int length, byte last = 0)
    {
        byte[] bytes = new byte[length];
        bytes[^1] = last;
        return bytes;
    }

    [Fact]
    public async Task Same_content_is_found_whatever_the_name()
    {
        string first = Write("a.txt", Bytes(100)), second = Write("deep/down/b.jpg", Bytes(100));
        Write("other.txt", Bytes(101));

        Result result = await new DuplicateFinder().FindAsync(_folder.FullName);

        Assert.Equal([first, second], Assert.Single(result.Groups));
        Assert.Equal(3, result.FilesSeen);
    }

    [Fact]
    public async Task A_difference_in_the_last_byte_counts()
    {
        Write("a", Bytes(50_000, last: 1));
        Write("b", Bytes(50_000, last: 2));

        Assert.Empty((await new DuplicateFinder().FindAsync(_folder.FullName)).Groups);
    }

    [Fact]
    public async Task Files_with_a_size_of_their_own_are_not_read()
    {
        Write("a", Bytes(1_000));
        Write("b", Bytes(2_000));

        Assert.Equal(0, (await new DuplicateFinder().FindAsync(_folder.FullName)).BytesRead);
    }

    [Fact]
    public async Task The_group_that_wastes_most_comes_first()
    {
        foreach (string name in new[] { "a", "b", "c" }) Write(name, Bytes(100));
        foreach (string name in new[] { "x", "y" }) Write(name, Bytes(1_000));

        Result result = await new DuplicateFinder().FindAsync(_folder.FullName);

        Assert.Equal([2, 3], result.Groups.Select(group => group.Count));
    }

    [Fact]
    public async Task Links_and_empty_files_are_left_out()
    {
        string file = Write("a", Bytes(100));
        Write("empty1", []);
        Write("empty2", []);
        File.CreateSymbolicLink(Path.Combine(_folder.FullName, "link"), file);
        Directory.CreateSymbolicLink(Path.Combine(_folder.FullName, "round"), _folder.FullName);

        Result result = await new DuplicateFinder().FindAsync(_folder.FullName);

        Assert.Empty(result.Groups);
        Assert.Equal(1, result.FilesSeen);
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:     5, Skipped:     0, Total:     5
```

> [!NOTE]
> On Windows, making a symbolic link needs developer mode or an administrator window. Without it, the last test fails.

### Step 5: use it

```console
$ dotnet run --project Dupes -c Release -- ~/Pictures
```

On the test folder from above, the last line is:

```text
465 files, 26 groups of duplicates, 10.8 MB could be freed. Read 98.3 MB.
```

## How it works

### Cheap questions first

Both programs find the same 26 groups. The files were in the computer's memory already, so this is the best case for the obvious way:

| | Read | Time |
|---|---|---|
| Hash everything | 407.3 MB | 491 ms |
| Three sieves | 98.3 MB | 45 ms |

Two things help here. The sieves leave less to read, and `Parallel.ForEachAsync` reads several files at the same time. From a slow disk, the bytes you don't read count even more.

The order matters. Each sieve costs more than the one before it, and gets fewer files to look at. You'll see the same idea in databases, search engines and spam filters.

### A file that's bigger than your memory

`IncrementalHash` takes a file in pieces of 128 kB. A 30 GB video needs no more memory than a small one. The class doesn't have to be told which: `limit` is 4096 for the second sieve, and `long.MaxValue` for the third.

### Many at once, safely

Inside `Parallel.ForEachAsync`, several threads run the same code. So everything they share must be made for that:

- `ConcurrentDictionary` and `ConcurrentBag` can be written to from many threads.
- `_bytesRead += read` would lose counts, because it reads, adds and writes in three steps. `Interlocked.Add` does it in one.

> [!PITFALL]
> A plain `Dictionary` here would seem to work, and then lose an entry or throw once in a thousand runs. Such bugs don't show up in tests. Choose the right type from the start.

### One bad file doesn't stop the rest

A file can disappear while the program runs, or belong to somebody else. That's normal, so it's caught, kept in `Skipped` and reported at the end. A tool that silently leaves things out would be lying to you.

### Links

A symbolic link is a second name for a file, not a copy. Worse, a link to a folder further up sends you round in circles. `FileAttributes.ReparsePoint` is .NET's name for links on every system, and `AttributesToSkip` leaves them out.

## Challenge

> [!CHALLENGE]
> Add `--move-to OTHER_FOLDER`. It keeps the oldest file of each group where it is, and moves the others to the other folder, under the same relative path. Nothing is deleted, so you can look first, and then throw the folder away.
>
> It must never write over a file that's already there. And what if the other folder is inside the one you're looking through?

> [!CHECK]
> 1. Why is the size the first sieve?
> 2. Two files have the same first 4 kB. What do you know about them?
> 3. What would go wrong with `_bytesRead += read`?
> 4. Why are skipped files shown?

## Solution: move the copies

`Dupes/Mover.cs`:

```csharp
namespace Dupes;

public static class Mover
{
    // Keeps the oldest file of each group, and moves the others to target, under the same relative path.
    public static IReadOnlyList<(string From, string To)> Move(Result result, string folder, string target)
    {
        List<(string From, string To)> moved = [];
        foreach (IReadOnlyList<string> group in result.Groups)
        {
            string keep = group.MinBy(File.GetLastWriteTimeUtc)!;
            foreach (string from in group.Where(path => path != keep))
            {
                string to = Path.Combine(target, Path.GetRelativePath(folder, from));
                Directory.CreateDirectory(Path.GetDirectoryName(to)!);
                File.Move(from, to);    // refuses to write over a file that's there already
                moved.Add((from, to));
            }
        }
        return moved;
    }
}
```

`Program.cs` starts like this:

```csharp
(string folder, string? target) = args switch
{
    [var only] => (only, null),
    [var from, "--move-to", var to] => (from, to),
    _ => ("", null),
};
if (folder == "")
{
    Console.Error.WriteLine("Usage: dupes FOLDER [--move-to OTHER_FOLDER]");
    return 2;
}
if (target is not null && !Path.GetRelativePath(folder, target).StartsWith("..", StringComparison.Ordinal))
{
    Console.Error.WriteLine("The other folder can't be inside the first one: the files would be found again.");
    return 2;
}
```

And before `return 0`:

```csharp
if (target is not null)
{
    foreach ((string from, string to) in Mover.Move(result, folder, target)) Console.WriteLine($"{from} -> {to}");
}
```

Test it with two files, one of them made old on purpose:

```csharp
[Fact]
public async Task The_oldest_stays_and_the_others_move()
{
    string copy = Write("in/a", Bytes(100)), original = Write("in/deep/b", Bytes(100));
    File.SetLastWriteTimeUtc(original, new DateTime(2020, 1, 1, 0, 0, 0, DateTimeKind.Utc));
    string folder = Path.Combine(_folder.FullName, "in"), target = Path.Combine(_folder.FullName, "out");

    Mover.Move(await new DuplicateFinder().FindAsync(folder), folder, target);

    Assert.True(File.Exists(original));
    Assert.False(File.Exists(copy));
    Assert.True(File.Exists(Path.Combine(target, "a")));
}
```

`File.Move` throws if the target exists. That's what we want: better to stop halfway than to lose a photo.

## Self-check answers

1. The file system knows it already, so it costs no reading, and it sorts out most files.
2. Only that they might be the same. Many file types start alike, so the third sieve has to look at everything.
3. Two threads could read the same old value, and one of the two additions would be lost.
4. Otherwise you'd think everything had been checked.

## Checkpoint

- [ ] `dotnet test` passes.
- [ ] `dupes` on a folder of your own shows groups, and "Read" is less than the folder's size.
- [ ] You've opened two of the "same" files and seen that they are.
- [ ] Ctrl+C during a long run prints `Stopped.`

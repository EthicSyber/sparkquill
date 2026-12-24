---
title: "F4.1: Who changed the log?"
group: "Level 4: Expert (emberproof)"
summary: Build a log whose whole content fits into one short value. See why a chain of hashes looks safe and isn't, and check your tree against the roots that Certificate Transparency uses.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding, algorithms]
---
## What you'll build

After a break-in, everybody wants to see the log. So the first thing a careful intruder does is to **change** the log. And not every intruder comes from outside. Sometimes it's the person who runs the server.

In the last level, you'll build **emberproof**: a log that nobody can change without being caught. Not the thief with the password of the server, and not even its owner. It won't stop them. It makes sure that others **notice**, and can prove it.

Such logs exist. Each certificate that your browser accepts must be in a public log of this kind, so that nobody can secretly make one for your bank. It's called Certificate Transparency, and we'll use its tree, from RFC 9162.

```text
$ emberproof add safe.log \
    "08:14 anna opened the safe" \
    "09:30 ben opened the safe"
2 6d351fed7de0e0ac3163ca96e904ad24...
```

Two entries, and one value that stands for both of them.

## What you'll learn

- What a hash chain proves, and what it doesn't
- A Merkle tree: one short value for a log of any size
- A value type that can't be used in a wrong way
- Checking a fast version against a slow one that's obviously right

## Break it: a chain of hashes

This idea is in many products. Each line has a hash, and it's made of the text **and the hash before it**. Whoever changes a line breaks the chain:

```csharp
#:property PublishAot=false
using System.Security.Cryptography;
using System.Text;

// Each line: a hash, a space, a text. The hash covers the text and the hash before it.
const string Log = "chain.txt";
string[] lines = File.Exists(Log) ? File.ReadAllLines(Log) : [];
switch (args)
{
    case ["add", var text]:
        File.AppendAllText(Log, $"{Next(lines.LastOrDefault()?[..64] ?? "", text)} {text}\n");
        break;
    case ["verify"]:
        string last = "";
        for (int i = 0; i < lines.Length; i++)
        {
            if (Next(last, lines[i][65..]) != lines[i][..64]) { Console.WriteLine($"line {i} was changed!"); return; }
            last = lines[i][..64];
        }
        Console.WriteLine($"all {lines.Length} lines are right");
        break;
}

static string Next(string before, string text) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(before + text)));
```

```text
08:14 anna opened the safe
09:30 ben opened the safe
09:45 the safe is empty
```

Ben has a problem. He opens the file and writes `anna` instead of `ben`:

```text
$ dotnet run chain.cs -- verify
line 1 was changed!
```

It works! So Ben thinks for a minute. Then he takes the three texts, with his change in them, and simply adds them to a **new** log:

```text
$ dotnet run chain.cs -- verify
all 3 lines are right

08:14 anna opened the safe
09:30 anna opened the safe
09:45 the safe is empty
```

The chain is perfect. **A log that checks itself only proves that it fits to itself.** Everything you need to make a right chain is in the program, and Ben has the program.

What's missing isn't better mathematics. Somebody **else** has to remember something, somewhere Ben can't reach. And because nobody wants to remember the whole log, it should be something short.

## Step 1: a hash as a value

```console
$ mkdir emberproof && cd emberproof
$ dotnet new sln -n Emberproof
$ dotnet new classlib -n Emberproof.Core
$ dotnet new console -n Emberproof
$ dotnet new xunit -n Emberproof.Tests
$ dotnet sln add Emberproof.Core Emberproof
$ dotnet sln add Emberproof.Tests
$ dotnet add Emberproof reference Emberproof.Core
$ dotnet add Emberproof.Tests reference Emberproof
$ dotnet add Emberproof.Tests reference Emberproof.Core
$ dotnet new gitignore
```

A SHA-256 value has 32 bytes, and `byte[]` would be the obvious type. But two arrays with the same content aren't `==`, and anybody can change one while somebody else is using it. In a program that's all about comparing hashes, that's a mistake waiting to happen.

```csharp
using System.Buffers.Binary;
using System.Diagnostics.CodeAnalysis;
using System.Security.Cryptography;

namespace Emberproof.Core;

/// <summary>A SHA-256 value. As four numbers, two of them can be compared with ==, and nobody can change one.</summary>
public readonly record struct Digest(ulong A, ulong B, ulong C, ulong D)
{
    public const int Size = 32;

    /// <summary>What an entry becomes in the tree. The 0 in front says "entry".</summary>
    public static Digest OfEntry(ReadOnlySpan<byte> entry)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        hash.AppendData([0]);
        hash.AppendData(entry);
        Span<byte> bytes = stackalloc byte[Size];
        hash.GetHashAndReset(bytes);
        return Read(bytes);
    }

    /// <summary>Two halves become one. The 1 in front says "not an entry".</summary>
    public static Digest OfPair(Digest left, Digest right)
    {
        Span<byte> bytes = stackalloc byte[1 + 2 * Size];
        bytes[0] = 1;
        left.Write(bytes[1..]);
        right.Write(bytes[(1 + Size)..]);
        SHA256.HashData(bytes, bytes);
        return Read(bytes);
    }

    public static Digest Read(ReadOnlySpan<byte> bytes) => new(
        BinaryPrimitives.ReadUInt64BigEndian(bytes), BinaryPrimitives.ReadUInt64BigEndian(bytes[8..]),
        BinaryPrimitives.ReadUInt64BigEndian(bytes[16..]), BinaryPrimitives.ReadUInt64BigEndian(bytes[24..]));

    public void Write(Span<byte> target)
    {
        BinaryPrimitives.WriteUInt64BigEndian(target, A);
        BinaryPrimitives.WriteUInt64BigEndian(target[8..], B);
        BinaryPrimitives.WriteUInt64BigEndian(target[16..], C);
        BinaryPrimitives.WriteUInt64BigEndian(target[24..], D);
    }

    public static bool TryParse([NotNullWhen(true)] string? text, out Digest digest)
    {
        digest = default;
        if (text?.Length != 2 * Size || !text.All(char.IsAsciiHexDigitLower)) return false;
        digest = Read(Convert.FromHexString(text));
        return true;
    }

    public override string ToString()
    {
        Span<byte> bytes = stackalloc byte[Size];
        Write(bytes);
        return Convert.ToHexStringLower(bytes);
    }
}
```

Four numbers in a `record struct` compare correctly, can't be changed, and need no cleaning up.

`TryParse` only accepts small letters. If a value could be written in two ways, two texts could be different and mean the same, and some comparison somewhere would get it wrong.

Remember the `0` and the `1` in front. They look like a detail, and in the next lesson they'll decide whether anything here is worth something.

## Step 2: the tree

Put two neighbours together and hash them. Do the same with the results, until one is left:

```text
            root
          /      \
       h01        h23
      /   \      /   \
     h0   h1    h2   h3
     |    |     |    |
     e0   e1    e2   e3
```

The one at the top is the **root**. If a single letter in `e2` changes, then `h2` changes, then `h23`, and then the root. It's called a **Merkle tree**.

A chain would give us a short value for the whole log as well: its last hash. So why a tree? Because soon somebody will ask "is my entry in there?". With a chain, you'd have to send them all entries. With a tree of a million entries, it takes 20 hashes. That's the next lesson.

```csharp
using System.Numerics;
using System.Security.Cryptography;

namespace Emberproof.Core;

/// <summary>
/// The tree from RFC 9162, section 2.1. Two neighbours become one, again and again, until a single value is left: the root.
/// </summary>
public sealed class MerkleTree
{
    // _levels[0] has the entries, _levels[1] a value for each full pair, _levels[2] for each full group of four...
    private readonly List<List<Digest>> _levels = [[]];

    public long Size => _levels[0].Count;

    public void Add(Digest entry)
    {
        _levels[0].Add(entry);
        // Is a pair complete now? Then it may complete the pair above it, and so on.
        for (int level = 0; _levels[level].Count % 2 == 0; level++)
        {
            if (_levels.Count == level + 1) _levels.Add([]);
            _levels[level + 1].Add(Digest.OfPair(_levels[level][^2], _levels[level][^1]));
        }
    }

    public Digest Root() => Root(Size);

    /// <summary>The root as it was when the log had this many entries.</summary>
    public Digest Root(long size)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThan(size, Size);
        return size == 0 ? Digest.Read(SHA256.HashData([])) : Of(0, size);
    }

    /// <summary>The value for the entries from start on. Whatever is full has been computed already.</summary>
    private Digest Of(long start, long count)
    {
        if (BitOperations.IsPow2(count))
        {
            int level = BitOperations.Log2((ulong)count);
            return _levels[level][(int)(start >> level)];
        }
        long left = LeftPart(count);
        return Digest.OfPair(Of(start, left), Of(start + left, count - left));
    }

    /// <summary>The largest power of two that is smaller than the count. The left half is always full.</summary>
    internal static long LeftPart(long count) => 1L << BitOperations.Log2((ulong)count - 1);
}
```

The log only gets longer, and that helps us. A pair that's full **never changes again**. So we compute each one once and keep it. After a new entry, there's usually one hash to compute, sometimes a few more, and on average less than one.

What about five entries? The rule from the RFC: the left part is the largest power of two that fits, so four here, and the rest is on the right. That's `LeftPart`.

`Root(size)` can also tell what the root **was** when the log was smaller. The old tree is still in there, since nothing in it was touched.

## Step 3: is it the same tree as everybody else's?

A hash is either right or completely wrong, and you can't see which. Fortunately, others have published theirs. These entries and roots come from the tests of Certificate Transparency:

```csharp
// These entries and roots are used by the tests of Certificate Transparency.
[Theory]
[InlineData(0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")]
[InlineData(1, "6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d")]
[InlineData(2, "fac54203e7cc696cf0dfcb42c92a1d9dbaf70ad9e621f4bd8d98662f00e3c125")]
[InlineData(3, "aeb6bcfe274b70a14fb067a5e5578264db0fa9b51af5e0ba159158f329e06e77")]
[InlineData(7, "ddb89be403809e325750d3d263cd78929c2942b7942a34b77e122c9594a74c8c")]
[InlineData(8, "5dc9da79a70659a9ad559cb701ded9a2ab9d823aad2f4960cfe370eff4604328")]
public void The_same_roots_as_everybody_else(int size, string root)
{
    string[] entries = ["", "00", "10", "2021", "3031", "40414243", "5051525354555657", "606162636465666768696a6b6c6d6e6f"];
    Assert.Equal(root, TreeOf(entries.Take(size).Select(Convert.FromHexString)).Root().ToString());
}
```

And for all other sizes, there's a second version that copies the definition from the RFC, word for word:

```csharp
// The definition from the RFC, word for word. It's slow, and hard to get wrong.
private static byte[] Slow(ReadOnlySpan<byte[]> entries)
{
    if (entries.Length == 0) return SHA256.HashData([]);
    if (entries.Length == 1) return SHA256.HashData([0, .. entries[0]]);
    int left = 1;
    while (left * 2 < entries.Length) left *= 2;
    return SHA256.HashData([1, .. Slow(entries[..left]), .. Slow(entries[left..])]);
}

[Fact]
public void Fast_and_slow_agree_on_every_size_and_every_past()
{
    byte[][] entries = [.. Enumerable.Range(0, 70).Select(i => Encoding.UTF8.GetBytes($"entry {i}"))];
    MerkleTree tree = TreeOf(entries);
    for (int size = 0; size <= entries.Length; size++)
    {
        Digest expected = Digest.Read(Slow(entries.AsSpan(0, size)));
        Assert.Equal(expected, tree.Root(size));                              // the past of the big one
        Assert.Equal(expected, TreeOf(entries.Take(size)).Root());            // one that never got bigger
    }
}
```

The slow one computes everything again each time. Nobody would ship it. But it's six lines, and you can hold it against the RFC and **see** that it's right. Then the computer compares it with the fast one, for every size up to 70 and every past of it. You've done this with NuGet and Kestrel. Now you've written the judge yourself.

## Step 4: somebody remembers

The entries go into a file, each with its length in front. The program is small:

```csharp
// Is this still the log that somebody saw back then?
case ["check", var log, var sizeText, var rootText] when long.TryParse(sizeText, NumberStyles.None, CultureInfo.InvariantCulture, out long size) && Digest.TryParse(rootText, out Digest root):
    MerkleTree tree = new EntryFile(log).ReadTree();
    if (size > tree.Size) return Complain($"entries are missing: there were {size}, and now there are {tree.Size}");
    if (tree.Root(size) != root) return Complain($"somebody has changed the first {size} entries");
    Console.WriteLine($"the first {size} entries are what they were, and {tree.Size - size} are new");
    return 0;
```

Anna writes the size and the root into her notebook, in the evening of the first day:

```text
$ emberproof head safe.log
3 e9029d75e447cb427c442fc351ebddb3...
```

Next day, there's a new entry, and she looks:

```text
$ emberproof check safe.log 3 e9029d75...
the first 3 entries are what they were,
and 1 are new
```

And with the log that Ben has made:

```text
$ emberproof check forged.log 3 e9029d75...
somebody has changed the first 3 entries
```

He can write into the file whatever he wants. He can't write into Anna's notebook.

## Practice

**1.** Ben could also look for another text that gives the same hash as `09:30 ben opened the safe`. Then nobody would notice. Why don't we worry about that?

:::answer
For SHA-256, nobody knows a better way than trying. On average that takes about 2 to the power of 256 tries, and all computers on Earth together wouldn't get anywhere near it before the sun burns out.

It was different for older ones. For MD5 and SHA-1, there are real cases of two different files with the same hash. That's why the choice of the hash matters, and why nobody should use those two for this.
:::

**2.** You have two logs with a million entries each, and they aren't the same. Find the first entry that's different, without comparing a million entries.

:::hint
If the roots for the size 500,000 are the same, where's the difference?
:::

:::solution
```csharp
static long FirstDifference(MerkleTree one, MerkleTree other)
{
    long same = 0;
    long different = Math.Min(one.Size, other.Size) + 1;
    while (different - same > 1)
    {
        long middle = (same + different) / 2;
        if (one.Root(middle) == other.Root(middle)) same = middle;
        else different = middle;
    }
    return same;
}
```

It's binary search. After 20 comparisons, a million is down to one. If one log is just the beginning of the other, you get the size of the shorter one.

Databases that keep copies on several computers do the same thing to find out what's missing where.
:::

**3.** Anna's notebook says "3 entries", and the log has only one now. `check` complains about missing entries. Could it be harmless?

:::answer
For Anna it makes no difference. The log had promised three, and now it can't show them. Maybe somebody deleted them, or maybe the disk was damaged and an old backup was put back.

That's an uncomfortable thought: **our own mistakes look exactly like an attack**. If our program ever forgets an entry after a power cut, everybody will think we're cheating, and they'd be right not to believe our excuses. F4.3 is about that.
:::

## The files

:::solution The project files
`Directory.Build.props`:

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

`Emberproof.Core.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk" />
```

`Emberproof.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>emberproof</AssemblyName>
    <RootNamespace>Emberproof</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="..\Emberproof.Core\Emberproof.Core.csproj" />
  </ItemGroup>

</Project>
```

`Emberproof.Tests.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <NoWarn>$(NoWarn);CA1707</NoWarn> <!-- underscores make test names readable -->
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Emberproof.Core\Emberproof.Core.csproj" />
    <ProjectReference Include="..\Emberproof\Emberproof.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Emberproof/EntryFile.cs and Program.cs
```csharp
using System.Buffers.Binary;
using Emberproof.Core;

namespace Emberproof;

/// <summary>All entries in one file, one after the other, each with its length in front.</summary>
public sealed class EntryFile(string path)
{
    public const int LargestEntry = 64 * 1024;

    public void Add(IEnumerable<byte[]> entries)
    {
        using FileStream file = File.Open(path, FileMode.Append);
        Span<byte> length = stackalloc byte[4];
        foreach (byte[] entry in entries)
        {
            if (entry.Length > LargestEntry) throw new ArgumentException($"an entry has at most {LargestEntry} bytes", nameof(entries));
            BinaryPrimitives.WriteInt32BigEndian(length, entry.Length);
            file.Write(length);
            file.Write(entry);
        }
        file.Flush(flushToDisk: true);
    }

    public IEnumerable<byte[]> Read()
    {
        if (!File.Exists(path)) yield break;
        using FileStream file = File.OpenRead(path);
        var length = new byte[4];
        while (file.Position < file.Length)
        {
            file.ReadExactly(length);
            int count = BinaryPrimitives.ReadInt32BigEndian(length);
            if (count is < 0 or > LargestEntry) throw new InvalidDataException($"there's no entry at byte {file.Position - 4}");
            var entry = new byte[count];
            file.ReadExactly(entry);
            yield return entry;
        }
    }

    public MerkleTree ReadTree()
    {
        var tree = new MerkleTree();
        foreach (byte[] entry in Read()) tree.Add(Digest.OfEntry(entry));
        return tree;
    }
}
```

```csharp
using System.Globalization;
using System.Text;
using Emberproof;
using Emberproof.Core;

switch (args)
{
    case ["add", var log, .. var texts] when texts.Length > 0:
        new EntryFile(log).Add(texts.Select(Encoding.UTF8.GetBytes));
        return ShowHead(new EntryFile(log).ReadTree());

    case ["list", var log]:
        int number = 0;
        foreach (byte[] entry in new EntryFile(log).Read()) Console.WriteLine($"{number++,4}  {Encoding.UTF8.GetString(entry)}");
        return 0;

    case ["head", var log]:
        return ShowHead(new EntryFile(log).ReadTree());

    // Is this still the log that somebody saw back then?
    case ["check", var log, var sizeText, var rootText] when long.TryParse(sizeText, NumberStyles.None, CultureInfo.InvariantCulture, out long size) && Digest.TryParse(rootText, out Digest root):
        MerkleTree tree = new EntryFile(log).ReadTree();
        if (size > tree.Size) return Complain($"entries are missing: there were {size}, and now there are {tree.Size}");
        if (tree.Root(size) != root) return Complain($"somebody has changed the first {size} entries");
        Console.WriteLine($"the first {size} entries are what they were, and {tree.Size - size} are new");
        return 0;

    default:
        Console.Error.WriteLine("usage: emberproof add LOG TEXT... | list LOG | head LOG | check LOG SIZE ROOT");
        return 2;
}

static int ShowHead(MerkleTree tree)
{
    Console.WriteLine($"{tree.Size} {tree.Root()}");
    return 0;
}

static int Complain(string problem)
{
    Console.WriteLine(problem);
    return 1;
}
```
:::

:::solution Emberproof.Tests/MerkleTreeTests.cs and EntryFileTests.cs
```csharp
using System.Security.Cryptography;
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

public class MerkleTreeTests
{
    private static MerkleTree TreeOf(IEnumerable<byte[]> entries)
    {
        var tree = new MerkleTree();
        foreach (byte[] entry in entries) tree.Add(Digest.OfEntry(entry));
        return tree;
    }

    // The definition from the RFC, word for word. It's slow, and hard to get wrong.
    private static byte[] Slow(ReadOnlySpan<byte[]> entries)
    {
        if (entries.Length == 0) return SHA256.HashData([]);
        if (entries.Length == 1) return SHA256.HashData([0, .. entries[0]]);
        int left = 1;
        while (left * 2 < entries.Length) left *= 2;
        return SHA256.HashData([1, .. Slow(entries[..left]), .. Slow(entries[left..])]);
    }

    // These entries and roots are used by the tests of Certificate Transparency.
    [Theory]
    [InlineData(0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")]
    [InlineData(1, "6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d")]
    [InlineData(2, "fac54203e7cc696cf0dfcb42c92a1d9dbaf70ad9e621f4bd8d98662f00e3c125")]
    [InlineData(3, "aeb6bcfe274b70a14fb067a5e5578264db0fa9b51af5e0ba159158f329e06e77")]
    [InlineData(7, "ddb89be403809e325750d3d263cd78929c2942b7942a34b77e122c9594a74c8c")]
    [InlineData(8, "5dc9da79a70659a9ad559cb701ded9a2ab9d823aad2f4960cfe370eff4604328")]
    public void The_same_roots_as_everybody_else(int size, string root)
    {
        string[] entries = ["", "00", "10", "2021", "3031", "40414243", "5051525354555657", "606162636465666768696a6b6c6d6e6f"];
        Assert.Equal(root, TreeOf(entries.Take(size).Select(Convert.FromHexString)).Root().ToString());
    }

    [Fact]
    public void Fast_and_slow_agree_on_every_size_and_every_past()
    {
        byte[][] entries = [.. Enumerable.Range(0, 70).Select(i => Encoding.UTF8.GetBytes($"entry {i}"))];
        MerkleTree tree = TreeOf(entries);
        for (int size = 0; size <= entries.Length; size++)
        {
            Digest expected = Digest.Read(Slow(entries.AsSpan(0, size)));
            Assert.Equal(expected, tree.Root(size));                              // the past of the big one
            Assert.Equal(expected, TreeOf(entries.Take(size)).Root());            // one that never got bigger
        }
    }

    [Fact]
    public void Each_change_gives_another_root()
    {
        byte[][] entries = [.. Enumerable.Range(0, 13).Select(i => new[] { (byte)i })];
        var roots = new HashSet<Digest> { TreeOf(entries).Root() };
        for (int i = 0; i < entries.Length; i++)
        {
            Assert.True(roots.Add(TreeOf(entries.Select((entry, at) => at == i ? [99] : entry)).Root()));      // changed
            Assert.True(roots.Add(TreeOf(entries.Where((_, at) => at != i)).Root()));                          // removed
        }
        Assert.True(roots.Add(TreeOf(entries.Reverse()).Root()));
    }

    [Fact]
    public void A_digest_as_text_and_back()
    {
        Digest digest = Digest.OfEntry("a"u8);
        Assert.True(Digest.TryParse(digest.ToString(), out Digest same));
        Assert.Equal(digest, same);
        Assert.False(Digest.TryParse(digest.ToString().ToUpperInvariant(), out _));      // one way to write it is enough
        Assert.False(Digest.TryParse(digest.ToString()[1..], out _));
        Assert.False(Digest.TryParse(null, out _));
    }
}
```

```csharp
using System.Text;

namespace Emberproof.Tests;

public sealed class EntryFileTests : IDisposable
{
    private readonly string _path = Path.GetTempFileName();

    public void Dispose() => File.Delete(_path);

    [Fact]
    public void Entries_come_back_in_order_whatever_is_in_them()
    {
        var file = new EntryFile(_path);
        string[] texts = ["first", "", "two\nlines", "ë"];
        file.Add([Encoding.UTF8.GetBytes(texts[0])]);
        file.Add(texts.Skip(1).Select(Encoding.UTF8.GetBytes));
        Assert.Equal(texts, file.Read().Select(Encoding.UTF8.GetString));
        Assert.Equal(4, file.ReadTree().Size);
    }

    [Fact]
    public void Nonsense_is_not_read_as_an_entry()
    {
        File.WriteAllBytes(_path, [0xFF, 0xFF, 0xFF, 0xFF, 1]);
        Assert.Throws<InvalidDataException>(() => new EntryFile(_path).Read().ToList());
    }
}
```
:::

`Digest.cs` and `MerkleTree.cs` are in the steps above, complete.

## Self-check

> [!CHECK]
> - What does a chain of hashes prove, if the attacker can write the whole file?
> - Why does the root change if one letter in one entry changes?
> - Why don't we use `byte[]` for a hash?
> - Why does a full pair never need to be computed again?
> - What's a slow version good for that nobody will ever use?

## Checkpoint

11 tests, and one short value that stands for the whole log. But to check it, Anna needs all entries. And how does she know that the value comes from the log at all? Next: [F4.2: Proof without the log](/tracks/csharp-full-scale/f4-2-proofs).

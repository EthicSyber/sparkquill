---
title: "F4.3: The power goes out"
group: "Level 4: Expert (emberproof)"
summary: A promise must survive a crash. Build a simulated disk that's as mean as a real one may be, let 2,000 logs live and die on it, and find a mistake that you'd never have seen.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, storage, reliability]
---
## What you'll build

From the outside, emberproof stays the same. Inside, it gets a promise: **a head that anybody has seen will never be taken back**, whatever happens to the power. And you'll have a machine that tries to break this promise:

```text
$ dotnet test
0 of 2000 lives went wrong
```

It takes a few seconds. In that time, 2,000 logs were started, filled, crashed in the middle of a write, started again, and crashed while starting.

## What you'll learn

- What a disk really promises, and it's less than you think
- Building a simulation in which each accident can be repeated
- The order of writes, and why it's everything
- A mistake that needs two crashes in a row
- How to know that your test is any good

## Break it: only the order is different

In other programs, losing the last second is annoying. For us it's worse. We sign "5 entries, root X" and send it out. The power goes out, and the fifth entry is lost. We start again, somebody adds something else, and we sign "5 entries, root **Y**". Now there are two heads with our signature that can't both be true. We've convicted ourselves of cheating.

So the entries must be safe on the disk before we sign. This looks careful enough:

```csharp
_entries.Add(entries);
SignedHead head = Sign(...);
_heads.Add([...]);
_heads.Flush();
_entries.Flush();
return Head = head;
```

Everything is written, and everything is flushed, before anybody gets an answer. All normal tests pass. In the simulation that you'll build in a moment:

```text
1587 of 2000 lives went wrong
seed 0: event 34: the disk has lost entries:
  we've promised 64, and there are 61
```

If the power goes out **between** the two flushes, the promise is on the disk, and the entries aren't. After the next start, we'd have a signed head that we can't keep.

Could you have found that by thinking? Probably, this one. The next one took the machine.

## Step 1: what does a disk promise?

Three things surprise most people:

1. **A write isn't on the disk.** `Write` returns when the system has it in memory. Everybody can read it, so it looks fine. After a power cut, it's gone.
2. **Two writes may arrive in the other order.** The system and the disk write when and how it suits them.
3. **One write may arrive in parts.** A disk writes blocks. Some can be new and others old, with a hole in the middle.

Only `Flush` helps against all of them. It returns when everything before it is really there. And it's slow, from a fraction of a millisecond to many. That's why nobody does it for you.

## Step 2: a small door

The program gets a door between itself and the disk. It's as small as possible:

```csharp
/// <summary>What we need from a disk. It's so little that the tests can build one that loses power whenever they like.</summary>
public interface IDisk
{
    IDiskFile Open(string name);
}

public interface IDiskFile : IDisposable
{
    long Length { get; }

    void Read(long offset, Span<byte> target);

    /// <summary>After this, everybody can read it. But after a power cut it may be gone, or half of it, until somebody has called Flush.</summary>
    void Write(long offset, ReadOnlySpan<byte> bytes);

    void Cut(long length);

    /// <summary>Returns when everything is really on the disk.</summary>
    void Flush();
}
```

Behind it there's either the real one, which is short, or the one from the tests:

```csharp
namespace Emberproof.Tests;

/// <summary>The computer went off, right in the middle of something.</summary>
internal sealed class CrashException : Exception;

/// <summary>
/// A disk as mean as the rules allow. What wasn't flushed may be there after a power cut, or not, or half of it, and in any combination.
/// </summary>
internal sealed class SimulatedDisk(Random random) : IDisk
{
    private readonly Dictionary<string, SimulatedFile> _files = [];

    /// <summary>After so many more steps, there's a crash. Null: never.</summary>
    public int? StepsLeft { get; set; }

    public IDiskFile Open(string name)
    {
        if (!_files.TryGetValue(name, out SimulatedFile? file)) _files[name] = file = new SimulatedFile(this);
        return file;
    }

    /// <summary>Only a part of the last write may have happened, and nothing after it.</summary>
    private void Step()
    {
        if (StepsLeft is not { } left) return;
        if (left == 0) throw new CrashException();
        StepsLeft = left - 1;
    }

    /// <summary>The program is started again, and the computer was running all the time. The system still knows everything.</summary>
    public void RestartProgram() => StepsLeft = null;

    /// <summary>Now also the memory of the system is gone.</summary>
    public void CutPower()
    {
        StepsLeft = null;
        foreach (SimulatedFile file in _files.Values) file.CutPower(random);
    }

    private sealed class SimulatedFile(SimulatedDisk disk) : IDiskFile
    {
        private const int Block = 16;
        private byte[] _onDisk = [], _visible = [];
        private readonly List<(long Offset, byte[]? Bytes)> _waiting = [];      // without bytes: a cut

        public long Length => _visible.Length;

        public void Read(long offset, Span<byte> target) => _visible.AsSpan((int)offset, target.Length).CopyTo(target);

        public void Write(long offset, ReadOnlySpan<byte> bytes) => Do(offset, bytes.ToArray());

        public void Cut(long length) => Do(length, null);

        private void Do(long offset, byte[]? bytes)
        {
            disk.Step();
            _waiting.Add((offset, bytes));
            _visible = Apply(_visible, offset, bytes);
        }

        public void Flush()
        {
            disk.Step();
            _onDisk = _visible;
            _waiting.Clear();
        }

        public void CutPower(Random random)
        {
            foreach ((long offset, byte[]? bytes) in _waiting)
            {
                switch (random.Next(3))
                {
                    case 0: _onDisk = Apply(_onDisk, offset, bytes); break;
                    case 1 when bytes is not null:
                        // A disk writes in blocks, and in any order. (They're tiny here, so that it happens more often.)
                        for (int at = 0; at < bytes.Length; at += Block)
                        {
                            if (random.Next(2) == 0) _onDisk = Apply(_onDisk, offset + at, bytes[at..Math.Min(at + Block, bytes.Length)]);
                        }
                        break;
                }
            }
            _waiting.Clear();
            _visible = _onDisk;
        }

        // Always makes a new array, so that _onDisk and _visible never share one that changes.
        private static byte[] Apply(byte[] file, long offset, byte[]? bytes)
        {
            if (bytes is null) return file[..(int)Math.Min(offset, file.Length)];
            var result = new byte[Math.Max(file.Length, offset + bytes.Length)];
            file.CopyTo(result, 0);
            bytes.CopyTo(result, offset);
            return result;
        }

        public void Dispose()
        {
        }
    }
}
```

It keeps two versions of each file: what everybody sees (`_visible`), and what's really on the disk (`_onDisk`). Between them is the list of writes that wait. At a power cut, it rolls the dice for each: it arrived, or it didn't, or only some of its blocks did.

`StepsLeft` lets the crash happen in the middle of a method. After so many steps, there's an exception that no code catches, exactly as if the computer were gone.

And there are **two** kinds of crash. `CutPower` loses everything that waits. With `RestartProgram`, only the program died. The system is still running and knows all writes. This difference will matter.

All dice come from one `Random` with a seed. Seed 34 is the same life with the same accidents, today, tomorrow and on your computer.

## Step 3: records that notice

```csharp
using System.Buffers.Binary;
using System.IO.Hashing;

namespace Emberproof;

/// <summary>Records in one file, one after the other. In front of each: its length, and a checksum over the length and the content.</summary>
public sealed class RecordFile : IDisposable
{
    public const int LargestRecord = 64 * 1024;
    private const int Front = 8;

    private readonly IDiskFile _file;
    private readonly List<(long Offset, int Length)> _records = [];
    private long _end;

    /// <summary>Finds all whole records. The first one that isn't whole was being written when the power went out, so the rest is nothing.</summary>
    public RecordFile(IDiskFile file)
    {
        _file = file;
        long length = file.Length;
        var buffer = new byte[Front + LargestRecord];
        while (_end + Front <= length)
        {
            Span<byte> front = buffer.AsSpan(0, Front);
            file.Read(_end, front);
            int count = BinaryPrimitives.ReadInt32BigEndian(front);
            if (count is < 0 or > LargestRecord || _end + Front + count > length) break;
            file.Read(_end + Front, buffer.AsSpan(Front, count));
            if (Checksum(buffer.AsSpan(0, Front + count)) != BinaryPrimitives.ReadUInt32BigEndian(front[4..])) break;
            _records.Add((_end + Front, count));
            _end += Front + count;
        }
    }

    public int Count => _records.Count;

    public byte[] Read(int index)
    {
        var record = new byte[_records[index].Length];
        _file.Read(_records[index].Offset, record);
        return record;
    }

    /// <summary>Writes all of them in one go. They're only safe after Flush.</summary>
    public void Add(IReadOnlyList<byte[]> records)
    {
        if (records.Any(record => record.Length > LargestRecord)) throw new ArgumentException($"a record has at most {LargestRecord} bytes", nameof(records));
        var buffer = new byte[records.Sum(record => (long)Front + record.Length)];
        int at = 0;
        foreach (byte[] record in records)
        {
            Span<byte> target = buffer.AsSpan(at, Front + record.Length);
            BinaryPrimitives.WriteInt32BigEndian(target, record.Length);
            record.CopyTo(target[Front..]);
            BinaryPrimitives.WriteUInt32BigEndian(target[4..], Checksum(target));
            at += target.Length;
        }
        _file.Write(_end, buffer);
        foreach (byte[] record in records)
        {
            _records.Add((_end + Front, record.Length));
            _end += Front + record.Length;
        }
    }

    /// <summary>Forgets everything after the first records.</summary>
    public void Keep(int count)
    {
        if (count < Count) _records.RemoveRange(count, Count - count);
        _end = count == 0 ? 0 : _records[^1].Offset + _records[^1].Length;
        if (_file.Length > _end) _file.Cut(_end);
    }

    public void Flush() => _file.Flush();

    public void Dispose() => _file.Dispose();

    private static uint Checksum(ReadOnlySpan<byte> record)
    {
        var sum = new Crc32();
        sum.Append(record[..4]);
        sum.Append(record[Front..]);
        return sum.GetCurrentHashAsUInt32();
    }
}
```

Each record has its length and a checksum in front. When we open the file, we read as long as everything fits. The first record that doesn't fit was being written when the lights went out, and what's behind it is nothing.

This checksum isn't there against Ben. He can compute it as well. It's against holes. Against Ben we have the root.

## Step 4: three lines in the right order

```csharp
using System.Text.Json;
using Emberproof.Core;

namespace Emberproof;

/// <summary>The log on a disk. A head that has left this class is a promise, and it's kept whatever happens to the power.</summary>
public sealed class LogStore : IDisposable
{
    private readonly RecordFile _entries, _heads;
    private readonly SigningKey _key;
    private readonly MerkleTree _tree = new();

    public LogStore(IDisk disk, SigningKey key, string name)
    {
        _key = key;
        _entries = new RecordFile(disk.Open("entries"));
        _heads = new RecordFile(disk.Open("heads"));
        SignedHead? promised = _heads.Count == 0 ? null : JsonSerializer.Deserialize(_heads.Read(_heads.Count - 1), LogJson.Default.SignedHead);
        int size = checked((int)(promised?.Head.Size ?? 0));

        // Entries after the last head: somebody wanted to add them, but never got an answer. We may forget them.
        if (_entries.Count < size) throw new InvalidDataException($"the disk has lost entries: we've promised {size}, and there are {_entries.Count}");
        _entries.Keep(size);
        for (int i = 0; i < size; i++) _tree.Add(Digest.OfEntry(_entries.Read(i)));
        if (promised is not null && _tree.Root() != promised.Head.Root) throw new InvalidDataException("the entries on the disk aren't the ones that we've promised");

        // What we've just read may only be in the memory of the system. Before we repeat a promise, it must be on the disk.
        _entries.Flush();
        _heads.Flush();
        Head = promised ?? Sign(new Head(name, 0, _tree.Root()));
    }

    public SignedHead Head { get; private set; }

    public byte[] Entry(long index) => _entries.Read(checked((int)index));

    /// <summary>The order is everything here. Each line may be the last one before the power goes out.</summary>
    public SignedHead Add(IReadOnlyList<byte[]> entries)
    {
        if (entries.Count == 0) return Head;
        _entries.Add(entries);
        _entries.Flush();                                              // 1. the entries are safe

        foreach (byte[] entry in entries) _tree.Add(Digest.OfEntry(entry));
        SignedHead head = Sign(new Head(Head.Head.Log, _tree.Size, _tree.Root()));
        _heads.Add([JsonSerializer.SerializeToUtf8Bytes(head, LogJson.Default.SignedHead)]);
        _heads.Flush();                                                // 2. the promise is safe

        return Head = head;                                            // 3. only now, somebody may see it
    }

    /// <param name="from">How many entries the reader has seen before. 0 if it's the first time.</param>
    public ProofFile Prove(long index, long from) => new(Head, index, Entry(index), _tree.Inclusion(index, _tree.Size), from, from == 0 ? [] : _tree.Growth(from, _tree.Size));

    private SignedHead Sign(Head head) => new(head, _key.Sign(head));

    public void Dispose()
    {
        _entries.Dispose();
        _heads.Dispose();
    }
}
```

Read `Add` line by line, and ask after each line: "what if the power goes out **now**?"

- After writing the entries: maybe they're there, maybe not. No head knows about them, so they're cut off at the next start. Nobody got an answer, and nobody was promised anything.
- After the first flush: the entries are safe, but still without a head. The same.
- After writing the head: maybe it's there. Then it's right, because its entries are safe already.
- After the second flush: everything is safe, and only now does the caller see it.

At the start, the store trusts nobody, not even its own disk. It computes the root from the entries and compares it with the last head. If they don't fit, it **doesn't start**. A log that isn't running is a nuisance. One that signs something wrong is finished.

## Step 5: 2,000 lives

```csharp
/// <summary>A log lives through sixty events. Returns what went wrong, or null.</summary>
private string? Live(int seed)
{
    var random = new Random(seed);
    var disk = new SimulatedDisk(random);
    var seen = new List<Head>();                    // every head that anybody has ever seen
    var entries = new List<string>();               // what was added, with an answer
    LogStore log = new(disk, _key, "test");
    for (int i = 0; i < 60; i++)
    {
        if (random.Next(3) == 0) disk.StepsLeft = random.Next(6);
        string[] texts = [.. Enumerable.Range(0, random.Next(1, 4)).Select(j => $"{i}/{j} {new string('x', random.Next(30))}")];
        try
        {
            seen.Add(log.Add([.. texts.Select(Encoding.UTF8.GetBytes)]).Head);
            entries.AddRange(texts);
        }
        catch (CrashException)
        {
            bool isReady = false;
            while (!isReady)
            {
                if (random.Next(2) == 0) disk.CutPower();
                else disk.RestartProgram();
                if (random.Next(3) == 0) disk.StepsLeft = random.Next(4);      // and it may crash again while it's starting
                try
                {
                    log = new LogStore(disk, _key, "test");
                    seen.Add(log.Head.Head);
                    isReady = true;
                }
                catch (CrashException)
                {
                }
                catch (InvalidDataException problem)
                {
                    return $"event {i}: {problem.Message}";
                }
            }
            // Nobody got an answer. So it may be all there, or not at all, but nothing in between.
            if (log.Head.Head.Size == entries.Count + texts.Length) entries.AddRange(texts);
        }
        if (log.Head.Head.Size != entries.Count) return $"event {i}: {entries.Count} entries expected, and there are {log.Head.Head.Size}";
    }

    var tree = new MerkleTree();
    for (int i = 0; i < entries.Count; i++)
    {
        byte[] entry = log.Entry(i);
        if (Encoding.UTF8.GetString(entry) != entries[i]) return $"entry {i} is another one";
        tree.Add(Digest.OfEntry(entry));
    }
    return seen.Any(head => tree.Root(head.Size) != head.Root) ? "somebody has seen a head that doesn't belong to this log" : null;
}

[Fact]
public void Whatever_the_disk_does_a_promise_is_kept()
{
    (int Seed, string Problem)[] failures = [.. Enumerable.Range(0, 2000).AsParallel().AsOrdered().Select(seed => (seed, Live(seed))).Where(result => result.Item2 is not null).Select(result => (result.seed, result.Item2!))];
    output.WriteLine($"{failures.Length} of 2000 lives went wrong");
    foreach ((int seed, string problem) in failures.Take(5)) output.WriteLine($"seed {seed}: {problem}");
    Assert.Empty(failures);
}
```

The test remembers every head that anybody has ever seen. At the end, each of them must still fit to the log. It doesn't know how the store works, and only checks the promise. So you can rebuild the store as you like, and the test stays.

If a crash comes in the middle of `Add`, there are two right results: all the new entries, or none of them. But nothing in between.

## Step 6: the mistake with two crashes

Look at the constructor of the store again. At the end, it calls `Flush` on both files. But it hasn't written anything, or has it? It only reads what's there. So these two lines look like nonsense. Without them:

```text
584 of 2000 lives went wrong
seed 0: event 20: 32 entries expected,
  and there are 29
seed 5: event 34: 47 entries expected,
  and there are 44
```

This is what happens in those lives:

1. We write the new head, and before the flush, the **program** crashes. The computer goes on running.
2. The program starts again. It reads the head from the file. It's there, since the system still has it in memory. "I have 32 entries", it says, and somebody writes that down.
3. **Now** the power goes out. The head was never on the disk.
4. After the start, there are 29 entries.

We've repeated a promise without knowing whether it was safe. What you can read isn't necessarily on the disk. You'd never find this by hand, because it takes two accidents of different kinds, one right after the other. In real life, it would happen to somebody once in a few years, and nobody would ever find out why.

## Step 7: is the test any good?

A test that finds nothing has two possible reasons: there's nothing to find, or it's blind. So break the program on purpose, one line at a time, and count:

```text
change                  lives broken
entries never flushed           2000
heads never flushed             2000
nothing cut off at start        2000
entries flushed too late        1587
no flush at the start            584
no change                          0
```

The simulation finds every one of them. That's what makes the 0 in the last line worth something.

And if one isn't found, look at the test first. Remove the **checksum** from `RecordFile`, and let the disk only lose the **end** of a write: still 0 broken lives. The disk is too friendly, because a real one can also leave a hole in the middle. With blocks in any order, the log without a checksum soon doesn't start any more, since it reads a hole as a head.

> [!NOTE]
> This is called **deterministic simulation testing**. Some databases are built around it. Their makers run years of simulated trouble each night, and get a seed for everything that goes wrong.

## Practice

**1.** For each of these moments, what's in the log after the next start: all new entries, none, or can it be either?

```text
a) in the middle of writing the entries
b) after the first flush
c) after writing the head
d) after the second flush
```

:::answer
a) None. No head knows about them.

b) None. They're safely on the disk, but no head knows about them, so the start cuts them off.

c) Either. It depends on whether the head has made it to the disk.

d) All. That's the promise.
:::

**2.** Some cheap disks lie. They say "it's flushed" and haven't written anything. Teach the simulated disk to do that once in 100 times. What happens?

:::hint
One line in `Flush`. The disk needs its `Random` there.
:::

:::solution
Keep the `Random` in a field `_random` of `SimulatedDisk`, and in `Flush`, after `disk.Step()`:

```csharp
if (disk._random.Next(100) == 0) return;
```

Now 159 of 2,000 lives go wrong, and no program can do anything about it. If the disk lies, all promises that are built on it are worthless.

But look at the messages. Often it's "the disk has lost entries". The store has noticed and refused to start, instead of signing something wrong. In the next lesson, others will remember as well, and then even a log that has lost its memory gets caught.
:::

**3.** The store reads all entries at the start and computes all hashes. For a million entries, that's about two seconds. Would you save the hashes in a file, to start faster?

:::answer
You could, but then there's a third file that can be wrong after a crash, and one more thing to prove. If you do it, treat it as a cache: compute the root from it, compare it with the signed head, and if it doesn't fit, throw it away and read the entries.

For a billion entries, you'd have to. For a million, two seconds at each start are a good price for something that can't go wrong.
:::

## The files

`Emberproof/EntryFile.cs` and `EntryFileTests.cs` are gone. Delete them.

:::solution Emberproof/Disk.cs and Emberproof.csproj
```csharp
using Microsoft.Win32.SafeHandles;

namespace Emberproof;

/// <summary>What we need from a disk. It's so little that the tests can build one that loses power whenever they like.</summary>
public interface IDisk
{
    IDiskFile Open(string name);
}

public interface IDiskFile : IDisposable
{
    long Length { get; }

    void Read(long offset, Span<byte> target);

    /// <summary>After this, everybody can read it. But after a power cut it may be gone, or half of it, until somebody has called Flush.</summary>
    void Write(long offset, ReadOnlySpan<byte> bytes);

    void Cut(long length);

    /// <summary>Returns when everything is really on the disk.</summary>
    void Flush();
}

public sealed class RealDisk(string folder) : IDisk
{
    // Nobody else may open the file while we have it. Two programs that both add would ruin the log.
    public IDiskFile Open(string name) => new RealFile(File.OpenHandle(Path.Join(folder, name), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None));

    private sealed class RealFile(SafeFileHandle file) : IDiskFile
    {
        public long Length => RandomAccess.GetLength(file);

        public void Read(long offset, Span<byte> target)
        {
            while (!target.IsEmpty)
            {
                int count = RandomAccess.Read(file, target, offset);
                if (count == 0) throw new EndOfStreamException();
                offset += count;
                target = target[count..];
            }
        }

        public void Write(long offset, ReadOnlySpan<byte> bytes) => RandomAccess.Write(file, bytes, offset);

        public void Cut(long length) => RandomAccess.SetLength(file, length);

        public void Flush() => RandomAccess.FlushToDisk(file);

        public void Dispose() => file.Dispose();
    }
}
```

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>emberproof</AssemblyName>
    <RootNamespace>Emberproof</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="System.IO.Hashing" Version="11.0.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Emberproof.Core\Emberproof.Core.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Emberproof.Core/Head.cs (changed)
```csharp
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Emberproof.Core;

/// <summary>What a log says about itself: "I'm this one, I have so many entries, and this is my root."</summary>
public sealed record Head(string Log, long Size, Digest Root)
{
    // These bytes get signed. The first line makes sure that nobody can use the signature for something else.
    internal byte[] ToBytes() => Encoding.UTF8.GetBytes(string.Create(CultureInfo.InvariantCulture, $"emberproof head 1\n{Log}\n{Size}\n{Root}\n"));

    /// <summary>A name with a line break in it could pretend to be more than a name.</summary>
    public static bool IsName(string? text) => text is { Length: > 0 and <= 100 } && text.All(letter => char.IsAsciiLetterOrDigit(letter) || letter is '.' or '-');
}

public sealed record SignedHead(Head Head, byte[] Signature);

/// <summary>Signs heads. Whoever has this file can speak for the log.</summary>
public sealed class SigningKey : IDisposable
{
    private readonly ECDsa _key;

    private SigningKey(ECDsa key) => _key = key;

    public static SigningKey Create() => new(ECDsa.Create(ECCurve.NamedCurves.nistP256));

    public static SigningKey FromPem(string pem)
    {
        var key = ECDsa.Create();
        key.ImportFromPem(pem);
        return new SigningKey(key);
    }

    public string ToPem() => _key.ExportPkcs8PrivateKeyPem();

    public PublicKey Public => new(Convert.ToBase64String(_key.ExportSubjectPublicKeyInfo()));

    public byte[] Sign(Head head) => _key.SignData(head.ToBytes(), HashAlgorithmName.SHA256);

    public void Dispose() => _key.Dispose();
}

/// <summary>Checks signatures. Everybody may have it.</summary>
public sealed record PublicKey(string Text)
{
    public bool HasSigned(SignedHead head)
    {
        try
        {
            using var key = ECDsa.Create();
            key.ImportSubjectPublicKeyInfo(Convert.FromBase64String(Text), out _);
            return key.VerifyData(head.Head.ToBytes(), head.Signature, HashAlgorithmName.SHA256);
        }
        catch (Exception problem) when (problem is CryptographicException or FormatException)
        {
            return false;      // that's no key at all
        }
    }
}
```
:::

:::solution Emberproof/LogFolder.cs, ProofFile.cs and Program.cs (changed)
```csharp
using Emberproof.Core;

namespace Emberproof;

/// <summary>A log in a folder: its name, its key and its files.</summary>
public sealed class LogFolder : IDisposable
{
    private readonly SigningKey _key;
    private readonly LogStore _store;

    private LogFolder(string folder)
    {
        _key = SigningKey.FromPem(File.ReadAllText(Path.Join(folder, "key.pem")));
        _store = new LogStore(new RealDisk(folder), _key, File.ReadAllText(Path.Join(folder, "name")).Trim());
    }

    public static LogFolder Open(string folder) => new(folder);

    public static LogFolder Create(string folder, string name)
    {
        if (!Core.Head.IsName(name)) throw new ArgumentException("a name has letters, digits, dots and dashes", nameof(name));
        if (Directory.Exists(folder)) throw new IOException($"{folder} is already there");
        Directory.CreateDirectory(folder);
        File.WriteAllText(Path.Join(folder, "name"), name);

        var onlyMe = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
        if (!OperatingSystem.IsWindows()) onlyMe.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
        using SigningKey key = SigningKey.Create();
        using (var writer = new StreamWriter(Path.Join(folder, "key.pem"), onlyMe)) writer.Write(key.ToPem());
        return new LogFolder(folder);
    }

    public PublicKey Key => _key.Public;

    public SignedHead Head => _store.Head;

    public IEnumerable<byte[]> Entries
    {
        get
        {
            for (long i = 0; i < Head.Head.Size; i++) yield return _store.Entry(i);
        }
    }

    public SignedHead Add(IReadOnlyList<byte[]> entries) => _store.Add(entries);

    public ProofFile Prove(long index, long from) => _store.Prove(index, from);

    public void Dispose()
    {
        _store.Dispose();
        _key.Dispose();
    }
}
```

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;
using Emberproof.Core;

namespace Emberproof;

/// <summary>Everything somebody needs to check one entry, without access to the log.</summary>
public sealed record ProofFile(SignedHead Promise, long Index, byte[] Entry, IReadOnlyList<Digest> Path, long From, IReadOnlyList<Digest> Growth)
{
    public string ToJson() => JsonSerializer.Serialize(this, LogJson.Default.ProofFile);

    /// <summary>Null if it's something else.</summary>
    public static ProofFile? Parse(string json)
    {
        try
        {
            return JsonSerializer.Deserialize(json, LogJson.Default.ProofFile);
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>What's wrong with it? Null if everything is right.</summary>
    /// <param name="seen">The newest head that this reader has accepted before.</param>
    public string? Problem(PublicKey key, Head? seen)
    {
        Head head = Promise.Head;
        if (!key.HasSigned(Promise)) return "the log hasn't signed this";
        if (!Proofs.IsIncluded(Digest.OfEntry(Entry), Index, head.Size, head.Root, Path)) return "this entry isn't in the log";
        if (seen is null) return null;
        if (seen.Log != head.Log) return $"this is another log: {head.Log}";
        if (seen.Size > head.Size) return $"this is old: we've seen {seen.Size} entries already";
        if (seen.Size != From && seen.Size != head.Size) return $"we need a proof from {seen.Size} on";
        return Proofs.IsGrown(seen.Size, seen.Root, head.Size, head.Root, seen.Size == head.Size ? [] : Growth) ? null : "THE LOG HAS CHANGED ITS PAST. Keep both files, they prove it";
    }
}

[JsonSourceGenerationOptions(WriteIndented = true, RespectNullableAnnotations = true, RespectRequiredConstructorParameters = true, Converters = [typeof(DigestJson)])]
[JsonSerializable(typeof(ProofFile))]
[JsonSerializable(typeof(Head))]
[JsonSerializable(typeof(SignedHead))]
internal sealed partial class LogJson : JsonSerializerContext;

internal sealed class DigestJson : JsonConverter<Digest>
{
    public override Digest Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options) =>
        reader.TokenType == JsonTokenType.String && Digest.TryParse(reader.GetString(), out Digest digest) ? digest : throw new JsonException("that's not a digest");

    public override void Write(Utf8JsonWriter writer, Digest value, JsonSerializerOptions options) => writer.WriteStringValue(value.ToString());
}
```

```csharp
using System.Globalization;
using System.Text;
using System.Text.Json;
using Emberproof;
using Emberproof.Core;

try
{
    return Run(args);
}
catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or InvalidDataException or ArgumentException)
{
    Console.Error.WriteLine(problem.Message);
    return 2;
}

static int Run(string[] args)
{
    switch (args)
    {
        case ["init", var folder, var name]:
            using (LogFolder log = LogFolder.Create(folder, name)) Console.WriteLine(log.Key.Text);
            return 0;

        case ["add", var folder, .. var texts] when texts.Length > 0:
            using (LogFolder log = LogFolder.Open(folder))
            {
                log.Add([.. texts.Select(Encoding.UTF8.GetBytes)]);
                Console.WriteLine($"{log.Head.Head.Size} {log.Head.Head.Root}");
            }
            return 0;

        case ["list", var folder]:
            using (LogFolder log = LogFolder.Open(folder))
            {
                foreach ((int number, byte[] entry) in log.Entries.Index()) Console.WriteLine($"{number,4}  {Encoding.UTF8.GetString(entry)}");
            }
            return 0;

        case ["prove", var folder, var index, .. var from] when from.Length <= 1:
            using (LogFolder log = LogFolder.Open(folder)) Console.WriteLine(log.Prove(Number(index), from is [var size] ? Number(size) : 0).ToJson());
            return 0;

        case ["verify", var key, var proof, var seen]:
            return Verify(new PublicKey(key), proof, seen);

        default:
            Console.Error.WriteLine("""
                usage: emberproof init FOLDER NAME         make a new log, and print its public key
                       emberproof add FOLDER TEXT...
                       emberproof list FOLDER
                       emberproof prove FOLDER INDEX [FROM]
                       emberproof verify KEY PROOF SEEN     SEEN is a file that remembers the last head
                """);
            return 2;
    }
}

static long Number(string text) => long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out long number) ? number : throw new ArgumentException($"{text} isn't a number");

// The other side. It has the public key and a memory, and not the log.
static int Verify(PublicKey key, string proofPath, string seenPath)
{
    if (ProofFile.Parse(File.ReadAllText(proofPath)) is not { } proof) return Complain("that's not a proof");
    Head? seen = File.Exists(seenPath) ? JsonSerializer.Deserialize(File.ReadAllText(seenPath), LogJson.Default.Head) : null;
    if (proof.Problem(key, seen) is { } problem) return Complain(problem);

    File.WriteAllText(seenPath + ".new", JsonSerializer.Serialize(proof.Promise.Head, LogJson.Default.Head));
    File.Move(seenPath + ".new", seenPath, overwrite: true);
    Console.WriteLine($"entry {proof.Index} of {proof.Promise.Head.Size}: {Encoding.UTF8.GetString(proof.Entry)}");
    return 0;
}

static int Complain(string problem)
{
    Console.WriteLine(problem);
    return 1;
}
```
:::

:::solution Emberproof.Tests/LogStoreTests.cs and RealDiskTests.cs
```csharp
using System.Text;
using Emberproof.Core;
using Xunit.Abstractions;

namespace Emberproof.Tests;

public sealed class LogStoreTests(ITestOutputHelper output) : IDisposable
{
    private readonly SigningKey _key = SigningKey.Create();

    public void Dispose() => _key.Dispose();

    /// <summary>A log lives through sixty events. Returns what went wrong, or null.</summary>
    private string? Live(int seed)
    {
        var random = new Random(seed);
        var disk = new SimulatedDisk(random);
        var seen = new List<Head>();                    // every head that anybody has ever seen
        var entries = new List<string>();               // what was added, with an answer
        LogStore log = new(disk, _key, "test");
        for (int i = 0; i < 60; i++)
        {
            if (random.Next(3) == 0) disk.StepsLeft = random.Next(6);
            string[] texts = [.. Enumerable.Range(0, random.Next(1, 4)).Select(j => $"{i}/{j} {new string('x', random.Next(30))}")];
            try
            {
                seen.Add(log.Add([.. texts.Select(Encoding.UTF8.GetBytes)]).Head);
                entries.AddRange(texts);
            }
            catch (CrashException)
            {
                bool isReady = false;
                while (!isReady)
                {
                    if (random.Next(2) == 0) disk.CutPower();
                    else disk.RestartProgram();
                    if (random.Next(3) == 0) disk.StepsLeft = random.Next(4);      // and it may crash again while it's starting
                    try
                    {
                        log = new LogStore(disk, _key, "test");
                        seen.Add(log.Head.Head);
                        isReady = true;
                    }
                    catch (CrashException)
                    {
                    }
                    catch (InvalidDataException problem)
                    {
                        return $"event {i}: {problem.Message}";
                    }
                }
                // Nobody got an answer. So it may be all there, or not at all, but nothing in between.
                if (log.Head.Head.Size == entries.Count + texts.Length) entries.AddRange(texts);
            }
            if (log.Head.Head.Size != entries.Count) return $"event {i}: {entries.Count} entries expected, and there are {log.Head.Head.Size}";
        }

        var tree = new MerkleTree();
        for (int i = 0; i < entries.Count; i++)
        {
            byte[] entry = log.Entry(i);
            if (Encoding.UTF8.GetString(entry) != entries[i]) return $"entry {i} is another one";
            tree.Add(Digest.OfEntry(entry));
        }
        return seen.Any(head => tree.Root(head.Size) != head.Root) ? "somebody has seen a head that doesn't belong to this log" : null;
    }

    [Fact]
    public void Whatever_the_disk_does_a_promise_is_kept()
    {
        (int Seed, string Problem)[] failures = [.. Enumerable.Range(0, 2000).AsParallel().AsOrdered().Select(seed => (seed, Live(seed))).Where(result => result.Item2 is not null).Select(result => (result.seed, result.Item2!))];
        output.WriteLine($"{failures.Length} of 2000 lives went wrong");
        foreach ((int seed, string problem) in failures.Take(5)) output.WriteLine($"seed {seed}: {problem}");
        Assert.Empty(failures);
    }

    [Fact]
    public void It_does_not_start_with_entries_that_somebody_has_changed()
    {
        var disk = new SimulatedDisk(new Random(1));
        using (var log = new LogStore(disk, _key, "test")) log.Add(["one"u8.ToArray(), "two"u8.ToArray()]);

        using (var entries = new RecordFile(disk.Open("entries")))
        {
            entries.Keep(1);
            entries.Add(["TWO"u8.ToArray()]);      // a right checksum, but another entry
        }
        Assert.Throws<InvalidDataException>(() => new LogStore(disk, _key, "test"));

        using (var entries = new RecordFile(disk.Open("entries"))) entries.Keep(1);
        Assert.Throws<InvalidDataException>(() => new LogStore(disk, _key, "test"));
    }
}
```

```csharp
using Emberproof.Core;

namespace Emberproof.Tests;

public sealed class RealDiskTests : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("emberproof");
    private readonly SigningKey _key = SigningKey.Create();

    public void Dispose()
    {
        _key.Dispose();
        _folder.Delete(recursive: true);
    }

    [Fact]
    public void A_log_is_still_there_after_a_restart_and_belongs_to_one_program()
    {
        var disk = new RealDisk(_folder.FullName);
        Head before;
        using (var log = new LogStore(disk, _key, "test"))
        {
            log.Add(["one"u8.ToArray()]);
            before = log.Add([[], "three"u8.ToArray()]).Head;
            Assert.Throws<IOException>(() => new LogStore(disk, _key, "test"));
        }
        using var again = new LogStore(disk, _key, "test");
        Assert.Equal(before, again.Head.Head);
        Assert.Equal("three"u8.ToArray(), again.Entry(2));
        Assert.Throws<ArgumentException>(() => again.Add([new byte[RecordFile.LargestRecord + 1]]));
    }
}
```
:::

:::solution Emberproof.Tests/LogFolderTests.cs (changed)
```csharp
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

public sealed class LogFolderTests : IDisposable
{
    private readonly string _folder = Path.Join(Path.GetTempPath(), $"emberproof-{Guid.NewGuid():N}");

    public void Dispose()
    {
        if (Directory.Exists(_folder)) Directory.Delete(_folder, recursive: true);
    }

    private static byte[][] Texts(params string[] texts) => [.. texts.Select(Encoding.UTF8.GetBytes)];

    [Fact]
    public void Somebody_without_the_log_can_check_it()
    {
        PublicKey key;
        using (LogFolder log = LogFolder.Create(_folder, "safe.example"))
        {
            key = log.Key;
            log.Add(Texts("a", "b", "c"));
        }
        using LogFolder again = LogFolder.Open(_folder);
        ProofFile first = ProofFile.Parse(again.Prove(index: 1, from: 0).ToJson())!;
        Assert.Null(first.Problem(key, seen: null));
        Assert.Equal("b", Encoding.UTF8.GetString(first.Entry));

        again.Add(Texts("d", "e"));
        ProofFile second = ProofFile.Parse(again.Prove(index: 4, from: 3).ToJson())!;
        Assert.Null(second.Problem(key, first.Promise.Head));
        Assert.Equal("this is old: we've seen 5 entries already", first.Problem(key, second.Promise.Head));
        Assert.Equal("we need a proof from 3 on", again.Prove(4, from: 2).Problem(key, first.Promise.Head));
        Assert.Null(again.Prove(0, from: 0).Problem(key, second.Promise.Head));      // same size: nothing to prove
    }

    [Fact]
    public void Each_lie_is_found()
    {
        using LogFolder log = LogFolder.Create(_folder, "safe.example");
        log.Add(Texts("a", "b", "c"));
        ProofFile proof = log.Prove(1, 0);
        Head head = proof.Promise.Head;
        PublicKey key = log.Key;

        Assert.Equal("this entry isn't in the log", (proof with { Entry = "x"u8.ToArray() }).Problem(key, null));
        Assert.Equal("this entry isn't in the log", (proof with { Index = 0 }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", (proof with { Promise = proof.Promise with { Head = head with { Size = 4 } } }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", (proof with { Promise = proof.Promise with { Head = head with { Log = "other.example" } } }).Problem(key, null));
        using SigningKey stranger = SigningKey.Create();
        Assert.Equal("the log hasn't signed this", (proof with { Promise = new SignedHead(head, stranger.Sign(head)) }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", proof.Problem(new PublicKey("no key at all"), null));
        Assert.StartsWith("THE LOG HAS CHANGED ITS PAST", proof.Problem(key, head with { Root = Digest.OfEntry("x"u8) }), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("")]
    [InlineData("null")]
    [InlineData("{}")]
    [InlineData("""{"Promise":null,"Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    [InlineData("""{"Promise":{"Head":{"Log":"a","Size":1,"Root":"zz"},"Signature":""},"Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    public void What_is_no_proof_is_null(string json) => Assert.Null(ProofFile.Parse(json));

    [Theory]
    [InlineData("")]
    [InlineData("a\n5")]
    [InlineData("a b")]
    public void A_name_is_only_a_name(string name) => Assert.Throws<ArgumentException>(() => LogFolder.Create(_folder, name));
}
```
:::

`SimulatedDisk.cs`, `RecordFile.cs` and `LogStore.cs` are in the steps above, complete.

## Self-check

> [!CHECK]
> - Why is a lost entry worse for this log than for a normal program?
> - What's the difference between "I can read it" and "it's on the disk"?
> - Which two crashes in a row make the flush at the start necessary?
> - Why does the simulation need a seed?
> - How do you find out whether a test that never fails is any good?

## Checkpoint

28 tests, and an honest log that can't look like a cheat by accident. Now for a dishonest one. It has a trick left that no proof in the world can catch. Next: [F4.4: A log with two faces](/tracks/csharp-full-scale/f4-4-witnesses).

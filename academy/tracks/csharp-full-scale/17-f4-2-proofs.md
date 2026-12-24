---
title: "F4.2: Proof without the log"
group: "Level 4: Expert (emberproof)"
summary: Prove that an entry is in a log of a million with 20 hashes, and that a log has only grown since yesterday. Then find out how two missing bytes would ruin it all.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding, algorithms]
---
## What you'll build

Somebody who doesn't have the log gets a small file. With it, they can check for themselves that an entry is in there, and that nothing they saw before has been changed:

```text
$ emberproof verify $KEY proof1.json seen.json
entry 1 of 3: 09:30 ben opened the safe

$ emberproof verify $KEY proof2.json seen.json
entry 3 of 4: 10:02 anna called the police
```

And if somebody has rewritten the log in the meantime:

```text
$ emberproof verify $KEY proof3.json seen.json
THE LOG HAS CHANGED ITS PAST.
Keep both files, they prove it
```

## What you'll learn

- Inclusion proofs: "this entry is in the log"
- Growth proofs: "the old log is the beginning of the new one"
- Why hashes need a label
- Signatures, and what exactly gets signed
- Testing a checker by trying to cheat it

## Break it: two bytes less

Our tree puts a `0` in front of each entry and a `1` in front of each pair. Is that necessary? Here's a tree without it. It has four entries and a function that checks a proof:

```csharp
#:property PublishAot=false
using System.Security.Cryptography;
using System.Text;

// Four entries, two pairs, one root.
byte[][] entries = [.. new[] { "anna 08:14", "ben 09:30", "anna 09:45", "carl 11:02" }.Select(Encoding.UTF8.GetBytes)];
byte[][] leaves = [.. entries.Select(entry => SHA256.HashData(entry))];
byte[] left = Pair(leaves[0], leaves[1]), right = Pair(leaves[2], leaves[3]);
byte[] root = Pair(left, right);

Console.WriteLine($"ben 09:30:   {IsInLog(entries[1], [(leaves[0], true), (right, false)])}");
Console.WriteLine($"ben 23:59:   {IsInLog("ben 23:59"u8.ToArray(), [(leaves[0], true), (right, false)])}");

// And now something that nobody has ever added.
byte[] fake = [.. leaves[0], .. leaves[1]];
Console.WriteLine($"{Convert.ToHexStringLower(fake)[..9]}...: {IsInLog(fake, [(right, false)])}");

// Each step: the neighbour, and whether it's on the left.
bool IsInLog(byte[] entry, (byte[] Neighbour, bool IsLeft)[] path)
{
    byte[] result = SHA256.HashData(entry);
    foreach ((byte[] neighbour, bool isLeft) in path) result = isLeft ? Pair(neighbour, result) : Pair(result, neighbour);
    return result.SequenceEqual(root);
}

static byte[] Pair(byte[] left, byte[] right) => SHA256.HashData([.. left, .. right]);
```

```text
$ dotnet run tree.cs
ben 09:30:   True
ben 23:59:   False
1bf4f315b...: True
```

The first two answers are right. The third one is a disaster. **We've just proven that something is in the log that nobody ever added.**

How? The hashes of the first two entries, one after the other, are 64 bytes. Hash them, and you get the value of the pair. That's how the tree is made. But who says that these 64 bytes aren't an **entry**? If they were, their hash would be the same. So the proof is right, for an entry that doesn't exist.

You may say that nobody would mistake 64 strange bytes for an entry. But programs do. Bitcoin's tree has exactly this weakness, and wallets have to be careful with entries that are 64 bytes long.

With a label in front, an entry can never have the hash of a pair, since the first byte is different. It costs one byte. In the RFC it's called **domain separation**, and you'll need it whenever the same hash or key is used for two purposes.

## Step 1: is it in there?

Take a log with four entries. You have `e1` and the root. What else do you need to get from one to the other?

```text
            root
          /      \
       h01       [h23]
      /   \
    [h0]  h1
           |
           e1
```

Only the two in brackets. From `e1` you compute `h1`, with `h0` you get `h01`, and with `h23` the root. If it's the root that you know, `e1` is in the log. If only one bit were different anywhere, you'd get something else.

With each level, the log is twice as long, and the proof gets one hash longer. For a million entries, it's 20 hashes or 640 bytes.

The log walks down to the entry, and notes the half that it doesn't enter:

```csharp
/// <summary>The neighbours that somebody needs to get from this entry up to the root. From the bottom to the top.</summary>
public IReadOnlyList<Digest> Inclusion(long index, long size)
{
    ArgumentOutOfRangeException.ThrowIfGreaterThan(size, Size);
    ArgumentOutOfRangeException.ThrowIfNegative(index);
    ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(index, size);

    var path = new List<Digest>();
    long start = 0, count = size;
    while (count > 1)      // go down to the entry, and note the half that we don't enter
    {
        long left = LeftPart(count);
        if (index - start < left)
        {
            path.Add(Of(start + left, count - left));
            count = left;
        }
        else
        {
            path.Add(Of(start, left));
            (start, count) = (start + left, count - left);
        }
    }
    path.Reverse();
    return path;
}
```

And whoever checks it walks up again:

```csharp
/// <summary>Is this entry number index in the log with this root?</summary>
public static bool IsIncluded(Digest entry, long index, long size, Digest root, IReadOnlyList<Digest> path)
{
    if (index < 0 || index >= size) return false;
    long at = index, last = size - 1;      // where we are on this level, and where the level ends
    Digest result = entry;
    foreach (Digest neighbour in path)
    {
        if (last == 0) return false;       // we're at the top already, and there's still more in the proof
        if (at % 2 == 1 || at == last)
        {
            result = Digest.OfPair(neighbour, result);
            while (at % 2 == 0 && at != 0) (at, last) = (at / 2, last / 2);      // at the edge, some levels have no neighbour
        }
        else
        {
            result = Digest.OfPair(result, neighbour);
        }
        (at, last) = (at / 2, last / 2);
    }
    return last == 0 && result == root;
}
```

The proof doesn't say which neighbour is on the left. The checker **computes** that from the number of the entry. Otherwise, somebody could prove with other sides that entry 1 is entry 2. The checker decides everything that can be decided without the proof, and takes from it only what it can't know.

In a tree that isn't full, there are levels without a neighbour. That's the inner `while`. It's the hardest line in this lesson. Draw a tree with five entries on paper and follow entry 4 to the top, and you'll see why it's there.

## Step 2: has it only grown?

The more important question is the second one. Anna saw 3 entries yesterday, and today there are 4. Are the first 3 the same?

```csharp
/// <summary>Shows that the log with oldSize entries is the beginning of the one with size entries.</summary>
public IReadOnlyList<Digest> Growth(long oldSize, long size)
{
    ArgumentOutOfRangeException.ThrowIfGreaterThan(size, Size);
    ArgumentOutOfRangeException.ThrowIfNegativeOrZero(oldSize);
    ArgumentOutOfRangeException.ThrowIfGreaterThan(oldSize, size);

    var path = new List<Digest>();
    long start = 0, count = size;
    while (oldSize != start + count)      // go down to where the old log ended
    {
        long left = LeftPart(count);
        if (oldSize - start <= left)
        {
            path.Add(Of(start + left, count - left));
            count = left;
        }
        else
        {
            path.Add(Of(start, left));
            (start, count) = (start + left, count - left);
        }
    }
    if (start > 0) path.Add(Of(start, count));      // otherwise it's the whole old log, and its root is known
    path.Reverse();
    return path;
}
```

It walks down to the point where the old log ended, and again notes what it passes. The checker then does something clever:

```csharp
/// <summary>Is the old log the beginning of the new one, without any change?</summary>
public static bool IsGrown(long oldSize, Digest oldRoot, long size, Digest root, IReadOnlyList<Digest> path)
{
    if (oldSize < 0 || oldSize > size) return false;
    if (oldSize == size) return path.Count == 0 && oldRoot == root;
    if (oldSize == 0) return path.Count == 0 && oldRoot == new MerkleTree().Root();      // everything grows out of nothing

    long at = oldSize - 1, last = size - 1;
    while (at % 2 == 1) (at, last) = (at / 2, last / 2);
    bool startsWithOldRoot = at == 0;      // the old log was a full tree, so its root is the first part
    if (path.Count == 0 && !startsWithOldRoot) return false;

    // From the same parts, we compute both roots. The part that's in both can't be faked for only one of them.
    Digest first = startsWithOldRoot ? oldRoot : path[0];
    Digest oldResult = first, result = first;
    foreach (Digest neighbour in path.Skip(startsWithOldRoot ? 0 : 1))
    {
        if (last == 0) return false;
        if (at % 2 == 1 || at == last)
        {
            oldResult = Digest.OfPair(neighbour, oldResult);
            result = Digest.OfPair(neighbour, result);
            while (at % 2 == 0 && at != 0) (at, last) = (at / 2, last / 2);
        }
        else
        {
            result = Digest.OfPair(result, neighbour);
        }
        (at, last) = (at / 2, last / 2);
    }
    return last == 0 && oldResult == oldRoot && result == root;
}
```

From the **same** hashes, it computes **two** roots, the old one and the new one. Both must be right. If the log had changed something in the old part, it'd need hashes that give the old root and at the same time belong to the changed tree. That would be two different things with the same hash.

## Step 3: who said that?

Anyone can send Anna a root. So the log signs it:

```csharp
/// <summary>What a log says about itself: "I'm this one, I have so many entries, and this is my root."</summary>
public sealed record Head(string Log, long Size, Digest Root)
{
    // These bytes get signed. The first line makes sure that nobody can use the signature for something else.
    internal byte[] ToBytes() => Encoding.UTF8.GetBytes(string.Create(CultureInfo.InvariantCulture, $"emberproof head 1\n{Log}\n{Size}\n{Root}\n"));

    /// <summary>A name with a line break in it could pretend to be more than a name.</summary>
    public static bool IsName(string? text) => text is { Length: > 0 and <= 100 } && text.All(letter => char.IsAsciiLetterOrDigit(letter) || letter is '.' or '-');
}
```

Look at what's signed: the name of the log, the size, the root, and in front of them a line that says **what this is**. It's the same thought as the `0` and the `1`. If this key ever signs something else, nobody can use that signature as a head.

A name has only letters, digits, dots and dashes. With a line break in it, a name could contain a second size, and then two different heads would have the same bytes.

`PublicKey` checks, and `SigningKey` signs. They're two types, so nobody can send out the wrong one by mistake.

## Step 4: a proof in a file

```csharp
/// <summary>What's wrong with it? Null if everything is right.</summary>
/// <param name="seen">The newest head that this reader has accepted before.</param>
public string? Problem(PublicKey key, Head? seen)
{
    if (!key.HasSigned(Head, Signature)) return "the log hasn't signed this";
    if (!Proofs.IsIncluded(Digest.OfEntry(Entry), Index, Head.Size, Head.Root, Path)) return "this entry isn't in the log";
    if (seen is null) return null;
    if (seen.Log != Head.Log) return $"this is another log: {Head.Log}";
    if (seen.Size > Head.Size) return $"this is old: we've seen {seen.Size} entries already";
    if (seen.Size != From && seen.Size != Head.Size) return $"we need a proof from {seen.Size} on";
    return Proofs.IsGrown(seen.Size, seen.Root, Head.Size, Head.Root, seen.Size == Head.Size ? [] : Growth) ? null : "THE LOG HAS CHANGED ITS PAST. Keep both files, they prove it";
}
```

It's a list of questions, and the order is important. The signature comes first, since before that, nothing in the file means anything. The last one is about the reader's memory, a small file with the newest head that they've accepted.

That memory is their notebook. Without it, the log could show them something new every day.

> [!PITFALL]
> "This is old" is also a problem, and it's easy to forget. A log that wants to hide the last hour simply sends the head from two hours ago. It's correctly signed. Only somebody who remembers can notice.

## Step 5: try to cheat

For a function that says yes or no, tests that expect a "yes" are the smaller half. The interesting question is: is there any way to get a "yes" that's wrong?

```csharp
[Fact]
public void Every_entry_of_every_log_can_be_proven_and_at_no_other_place()
{
    for (int size = 1; size <= Most; size++)
    {
        for (int index = 0; index < size; index++)
        {
            IReadOnlyList<Digest> path = Tree.Inclusion(index, size);
            Assert.InRange(path.Count, 0, 6);      // 40 entries, and never more than 6 steps
            for (int claimed = -1; claimed <= size; claimed++)
            {
                Assert.Equal(claimed == index, Proofs.IsIncluded(Entries[index], claimed, size, Tree.Root(size), path));
            }
        }
    }
}

[Fact]
public void No_proof_survives_a_change()
{
    for (int size = 1; size <= Most; size++)
    {
        for (int old = 1; old <= size; old++)
        {
            IReadOnlyList<Digest> growth = Tree.Growth(old, size), path = Tree.Inclusion(old - 1, size);
            foreach (IReadOnlyList<Digest> wrong in Changes(growth)) Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, Tree.Root(size), wrong));
            foreach (IReadOnlyList<Digest> wrong in Changes(path)) Assert.False(Proofs.IsIncluded(Entries[old - 1], old - 1, size, Tree.Root(size), wrong));
        }
    }
}

// One value changed, one missing, one too many, two swapped.
private static IEnumerable<IReadOnlyList<Digest>> Changes(IReadOnlyList<Digest> path)
{
    for (int i = 0; i < path.Count; i++)
    {
        int at = i;
        yield return [.. path.Select((value, j) => j == at ? value with { D = value.D ^ 1 } : value)];
        yield return [.. path.Where((_, j) => j != at)];
        if (at > 0) yield return [.. path.Take(at - 1), path[at], path[at - 1], .. path.Skip(at + 1)];
    }
    yield return [.. path, Entries[0]];
    yield return [Entries[0], .. path];
}
```

All logs up to 40 entries, each entry, at each place. Then each proof with one bit changed, one hash missing, one too many, and two swapped. That's almost 50,000 attempts, and it takes less than half a second.

There's also a test that plays a log with a changed past and lets it try each proof that it could make:

```csharp
[Fact]
public void A_log_that_changed_its_past_cannot_prove_its_growth()
{
    for (int changed = 0; changed < 12; changed++)
    {
        MerkleTree other = TreeOf(Entries.Select((entry, i) => i == changed ? Digest.OfEntry("something else"u8) : entry));
        for (int old = changed + 1; old <= 12; old++)
        {
            for (int size = old; size <= 20; size++)
            {
                // It may try with any proof it can make: from its own tree, or from the one we saw.
                Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, other.Root(size), other.Growth(old, size)));
                Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, other.Root(size), Tree.Growth(old, size)));
            }
        }
    }
}
```

## Step 6: Ben has the key

Ben runs the server. He has the signing key and all files. He writes the log again, with `anna` instead of `ben`, adds an entry so that it's longer, and signs it. Anna asks for a proof that starts at the 4 entries she has seen. What she gets is the output from the beginning of this lesson.

And now it's Ben who has a problem. Anna has two heads with **his** signature that can't both be true. She doesn't have to be believed. Anybody with the public key can check it.

## Practice

**1.** How many hashes does a proof have for a log with a billion entries? And with two billion?

:::answer
30, since 2 to the power of 30 is a little more than a billion. And with two billion it's 31. That's 992 bytes, for a log that needs hundreds of gigabytes.
:::

**2.** Anna and Ben's boss both have a memory of the same log. Anna's has 3 entries, and the boss's has 5. How do they find out whether they've seen the same log?

:::hint
The one who saw more could have started from the one who saw less.
:::

:::solution
Anybody who has the log can make the proof, and the two of them check it:

```csharp
ProofFile proof = log.Prove(0, from: anna.Size);
bool isSameLog = Proofs.IsGrown(
    anna.Size, anna.Root, boss.Size, boss.Root, proof.Growth);
```

If the log can't give a proof that works, it has shown them two different stories. They don't need to compare a single entry for that, and they don't need to trust each other either. This will be the main idea of F4.4.
:::

**3.** `IsIncluded` returns false if `last == 0` and there's still a hash in the proof. What could go wrong without that line?

:::answer
At the top, there's nothing left to combine. The loop would go on and compute something, and the result would hardly be the root. So it's difficult to build an attack from that alone. But a checker should only accept proofs that have **exactly** the right form. Every freedom that's left is something you'd have to think through for all time, and a clear "no" is cheaper.

The test `No_proof_survives_a_change` adds one hash too many, so the line has a reason to be there.
:::

## The files

:::solution Emberproof.Core/MerkleTree.cs and Proofs.cs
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

    /// <summary>The neighbours that somebody needs to get from this entry up to the root. From the bottom to the top.</summary>
    public IReadOnlyList<Digest> Inclusion(long index, long size)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThan(size, Size);
        ArgumentOutOfRangeException.ThrowIfNegative(index);
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(index, size);

        var path = new List<Digest>();
        long start = 0, count = size;
        while (count > 1)      // go down to the entry, and note the half that we don't enter
        {
            long left = LeftPart(count);
            if (index - start < left)
            {
                path.Add(Of(start + left, count - left));
                count = left;
            }
            else
            {
                path.Add(Of(start, left));
                (start, count) = (start + left, count - left);
            }
        }
        path.Reverse();
        return path;
    }

    /// <summary>Shows that the log with oldSize entries is the beginning of the one with size entries.</summary>
    public IReadOnlyList<Digest> Growth(long oldSize, long size)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThan(size, Size);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(oldSize);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(oldSize, size);

        var path = new List<Digest>();
        long start = 0, count = size;
        while (oldSize != start + count)      // go down to where the old log ended
        {
            long left = LeftPart(count);
            if (oldSize - start <= left)
            {
                path.Add(Of(start + left, count - left));
                count = left;
            }
            else
            {
                path.Add(Of(start, left));
                (start, count) = (start + left, count - left);
            }
        }
        if (start > 0) path.Add(Of(start, count));      // otherwise it's the whole old log, and its root is known
        path.Reverse();
        return path;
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

```csharp
namespace Emberproof.Core;

/// <summary>Checks what a log claims. It needs no tree and no entries, and it believes nothing. See RFC 9162, 2.1.3.2 and 2.1.4.2.</summary>
public static class Proofs
{
    /// <summary>Is this entry number index in the log with this root?</summary>
    public static bool IsIncluded(Digest entry, long index, long size, Digest root, IReadOnlyList<Digest> path)
    {
        if (index < 0 || index >= size) return false;
        long at = index, last = size - 1;      // where we are on this level, and where the level ends
        Digest result = entry;
        foreach (Digest neighbour in path)
        {
            if (last == 0) return false;       // we're at the top already, and there's still more in the proof
            if (at % 2 == 1 || at == last)
            {
                result = Digest.OfPair(neighbour, result);
                while (at % 2 == 0 && at != 0) (at, last) = (at / 2, last / 2);      // at the edge, some levels have no neighbour
            }
            else
            {
                result = Digest.OfPair(result, neighbour);
            }
            (at, last) = (at / 2, last / 2);
        }
        return last == 0 && result == root;
    }

    /// <summary>Is the old log the beginning of the new one, without any change?</summary>
    public static bool IsGrown(long oldSize, Digest oldRoot, long size, Digest root, IReadOnlyList<Digest> path)
    {
        if (oldSize < 0 || oldSize > size) return false;
        if (oldSize == size) return path.Count == 0 && oldRoot == root;
        if (oldSize == 0) return path.Count == 0 && oldRoot == new MerkleTree().Root();      // everything grows out of nothing

        long at = oldSize - 1, last = size - 1;
        while (at % 2 == 1) (at, last) = (at / 2, last / 2);
        bool startsWithOldRoot = at == 0;      // the old log was a full tree, so its root is the first part
        if (path.Count == 0 && !startsWithOldRoot) return false;

        // From the same parts, we compute both roots. The part that's in both can't be faked for only one of them.
        Digest first = startsWithOldRoot ? oldRoot : path[0];
        Digest oldResult = first, result = first;
        foreach (Digest neighbour in path.Skip(startsWithOldRoot ? 0 : 1))
        {
            if (last == 0) return false;
            if (at % 2 == 1 || at == last)
            {
                oldResult = Digest.OfPair(neighbour, oldResult);
                result = Digest.OfPair(neighbour, result);
                while (at % 2 == 0 && at != 0) (at, last) = (at / 2, last / 2);
            }
            else
            {
                result = Digest.OfPair(result, neighbour);
            }
            (at, last) = (at / 2, last / 2);
        }
        return last == 0 && oldResult == oldRoot && result == root;
    }
}
```
:::

:::solution Emberproof.Core/Head.cs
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
    public bool HasSigned(Head head, byte[] signature)
    {
        try
        {
            using var key = ECDsa.Create();
            key.ImportSubjectPublicKeyInfo(Convert.FromBase64String(Text), out _);
            return key.VerifyData(head.ToBytes(), signature, HashAlgorithmName.SHA256);
        }
        catch (Exception problem) when (problem is CryptographicException or FormatException)
        {
            return false;      // that's no key at all
        }
    }
}
```
:::

:::solution Emberproof/ProofFile.cs, LogFolder.cs and Program.cs
```csharp
using System.Text.Json;
using System.Text.Json.Serialization;
using Emberproof.Core;

namespace Emberproof;

/// <summary>Everything somebody needs to check one entry, without access to the log.</summary>
public sealed record ProofFile(Head Head, byte[] Signature, long Index, byte[] Entry, IReadOnlyList<Digest> Path, long From, IReadOnlyList<Digest> Growth)
{
    public string ToJson() => JsonSerializer.Serialize(this, ProofJson.Default.ProofFile);

    /// <summary>Null if it's something else.</summary>
    public static ProofFile? Parse(string json)
    {
        try
        {
            return JsonSerializer.Deserialize(json, ProofJson.Default.ProofFile);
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
        if (!key.HasSigned(Head, Signature)) return "the log hasn't signed this";
        if (!Proofs.IsIncluded(Digest.OfEntry(Entry), Index, Head.Size, Head.Root, Path)) return "this entry isn't in the log";
        if (seen is null) return null;
        if (seen.Log != Head.Log) return $"this is another log: {Head.Log}";
        if (seen.Size > Head.Size) return $"this is old: we've seen {seen.Size} entries already";
        if (seen.Size != From && seen.Size != Head.Size) return $"we need a proof from {seen.Size} on";
        return Proofs.IsGrown(seen.Size, seen.Root, Head.Size, Head.Root, seen.Size == Head.Size ? [] : Growth) ? null : "THE LOG HAS CHANGED ITS PAST. Keep both files, they prove it";
    }
}

[JsonSourceGenerationOptions(WriteIndented = true, RespectNullableAnnotations = true, RespectRequiredConstructorParameters = true, Converters = [typeof(DigestJson)])]
[JsonSerializable(typeof(ProofFile))]
[JsonSerializable(typeof(Head))]
internal sealed partial class ProofJson : JsonSerializerContext;

internal sealed class DigestJson : JsonConverter<Digest>
{
    public override Digest Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options) =>
        reader.TokenType == JsonTokenType.String && Digest.TryParse(reader.GetString(), out Digest digest) ? digest : throw new JsonException("that's not a digest");

    public override void Write(Utf8JsonWriter writer, Digest value, JsonSerializerOptions options) => writer.WriteStringValue(value.ToString());
}
```

```csharp
using Emberproof.Core;

namespace Emberproof;

/// <summary>A log on the disk: its name, its key and its entries.</summary>
public sealed class LogFolder : IDisposable
{
    private readonly SigningKey _key;
    private readonly EntryFile _entries;
    private readonly string _name;
    private readonly MerkleTree _tree;

    private LogFolder(string folder)
    {
        _name = File.ReadAllText(Path.Join(folder, "name")).Trim();
        _key = SigningKey.FromPem(File.ReadAllText(Path.Join(folder, "key.pem")));
        _entries = new EntryFile(Path.Join(folder, "entries"));
        _tree = _entries.ReadTree();
    }

    public static LogFolder Open(string folder) => new(folder);

    public static LogFolder Create(string folder, string name)
    {
        if (!Head.IsName(name)) throw new ArgumentException("a name has letters, digits, dots and dashes", nameof(name));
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

    public Head Head => new(_name, _tree.Size, _tree.Root());

    public IEnumerable<byte[]> Entries => _entries.Read();

    public void Add(IReadOnlyList<byte[]> entries)
    {
        _entries.Add(entries);
        foreach (byte[] entry in entries) _tree.Add(Digest.OfEntry(entry));
    }

    /// <param name="from">How many entries the reader has seen before. 0 if it's the first time.</param>
    public ProofFile Prove(long index, long from)
    {
        Head head = Head;
        byte[] entry = _entries.Read().ElementAt((int)index);
        return new ProofFile(head, _key.Sign(head), index, entry, _tree.Inclusion(index, head.Size), from, from == 0 ? [] : _tree.Growth(from, head.Size));
    }

    public void Dispose() => _key.Dispose();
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
                Console.WriteLine($"{log.Head.Size} {log.Head.Root}");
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
    Head? seen = File.Exists(seenPath) ? JsonSerializer.Deserialize(File.ReadAllText(seenPath), ProofJson.Default.Head) : null;
    if (proof.Problem(key, seen) is { } problem) return Complain(problem);

    File.WriteAllText(seenPath + ".new", JsonSerializer.Serialize(proof.Head, ProofJson.Default.Head));
    File.Move(seenPath + ".new", seenPath, overwrite: true);
    Console.WriteLine($"entry {proof.Index} of {proof.Head.Size}: {Encoding.UTF8.GetString(proof.Entry)}");
    return 0;
}

static int Complain(string problem)
{
    Console.WriteLine(problem);
    return 1;
}
```
:::

:::solution Emberproof.Tests/ProofsTests.cs and LogFolderTests.cs
```csharp
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

public class ProofsTests
{
    private const int Most = 40;
    private static readonly Digest[] Entries = [.. Enumerable.Range(0, Most).Select(i => Digest.OfEntry(Encoding.UTF8.GetBytes($"entry {i}")))];
    private static readonly MerkleTree Tree = TreeOf(Entries);

    private static MerkleTree TreeOf(IEnumerable<Digest> entries)
    {
        var tree = new MerkleTree();
        foreach (Digest entry in entries) tree.Add(entry);
        return tree;
    }

    [Fact]
    public void Every_entry_of_every_log_can_be_proven_and_at_no_other_place()
    {
        for (int size = 1; size <= Most; size++)
        {
            for (int index = 0; index < size; index++)
            {
                IReadOnlyList<Digest> path = Tree.Inclusion(index, size);
                Assert.InRange(path.Count, 0, 6);      // 40 entries, and never more than 6 steps
                for (int claimed = -1; claimed <= size; claimed++)
                {
                    Assert.Equal(claimed == index, Proofs.IsIncluded(Entries[index], claimed, size, Tree.Root(size), path));
                }
            }
        }
    }

    [Fact]
    public void Every_past_of_every_log_can_be_proven()
    {
        for (int size = 1; size <= Most; size++)
        {
            for (int old = 1; old <= size; old++) Assert.True(Proofs.IsGrown(old, Tree.Root(old), size, Tree.Root(size), Tree.Growth(old, size)), $"{old} to {size}");
            Assert.True(Proofs.IsGrown(0, Tree.Root(0), size, Tree.Root(size), []));
        }
    }

    [Fact]
    public void No_proof_survives_a_change()
    {
        for (int size = 1; size <= Most; size++)
        {
            for (int old = 1; old <= size; old++)
            {
                IReadOnlyList<Digest> growth = Tree.Growth(old, size), path = Tree.Inclusion(old - 1, size);
                foreach (IReadOnlyList<Digest> wrong in Changes(growth)) Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, Tree.Root(size), wrong));
                foreach (IReadOnlyList<Digest> wrong in Changes(path)) Assert.False(Proofs.IsIncluded(Entries[old - 1], old - 1, size, Tree.Root(size), wrong));
            }
        }
    }

    // One value changed, one missing, one too many, two swapped.
    private static IEnumerable<IReadOnlyList<Digest>> Changes(IReadOnlyList<Digest> path)
    {
        for (int i = 0; i < path.Count; i++)
        {
            int at = i;
            yield return [.. path.Select((value, j) => j == at ? value with { D = value.D ^ 1 } : value)];
            yield return [.. path.Where((_, j) => j != at)];
            if (at > 0) yield return [.. path.Take(at - 1), path[at], path[at - 1], .. path.Skip(at + 1)];
        }
        yield return [.. path, Entries[0]];
        yield return [Entries[0], .. path];
    }

    [Fact]
    public void A_log_that_changed_its_past_cannot_prove_its_growth()
    {
        for (int changed = 0; changed < 12; changed++)
        {
            MerkleTree other = TreeOf(Entries.Select((entry, i) => i == changed ? Digest.OfEntry("something else"u8) : entry));
            for (int old = changed + 1; old <= 12; old++)
            {
                for (int size = old; size <= 20; size++)
                {
                    // It may try with any proof it can make: from its own tree, or from the one we saw.
                    Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, other.Root(size), other.Growth(old, size)));
                    Assert.False(Proofs.IsGrown(old, Tree.Root(old), size, other.Root(size), Tree.Growth(old, size)));
                }
            }
        }
    }

    [Fact]
    public void Two_hashes_are_not_an_entry()
    {
        // Without the 0 and the 1 in front, this would be a proof for an entry that nobody ever added.
        var pair = new byte[2 * Digest.Size];
        Entries[0].Write(pair);
        Entries[1].Write(pair.AsSpan(Digest.Size));
        Assert.False(Proofs.IsIncluded(Digest.OfEntry(pair), 0, 2, Tree.Root(4), [Digest.OfPair(Entries[2], Entries[3])]));
    }

    [Fact]
    public void Nonsense_is_refused_and_does_no_harm()
    {
        Assert.False(Proofs.IsIncluded(Entries[0], 0, 0, Tree.Root(0), []));
        Assert.False(Proofs.IsIncluded(Entries[0], long.MaxValue - 1, long.MaxValue, Tree.Root(1), []));
        Assert.False(Proofs.IsGrown(-1, Tree.Root(1), 5, Tree.Root(5), []));
        Assert.False(Proofs.IsGrown(6, Tree.Root(6), 5, Tree.Root(5), []));
        Assert.False(Proofs.IsGrown(3, Tree.Root(3), 5, Tree.Root(5), []));
        Assert.False(Proofs.IsGrown(0, Tree.Root(1), 5, Tree.Root(5), []));
        Assert.Throws<ArgumentOutOfRangeException>(() => Tree.Inclusion(5, 5));
        Assert.Throws<ArgumentOutOfRangeException>(() => Tree.Growth(1, Most + 1));
    }
}
```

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
        Assert.Null(second.Problem(key, first.Head));
        Assert.Equal("this is old: we've seen 5 entries already", first.Problem(key, second.Head));
        Assert.Equal("we need a proof from 3 on", again.Prove(4, from: 2).Problem(key, first.Head));
        Assert.Null(again.Prove(0, from: 0).Problem(key, second.Head));      // same size: nothing to prove
    }

    [Fact]
    public void Each_lie_is_found()
    {
        using LogFolder log = LogFolder.Create(_folder, "safe.example");
        log.Add(Texts("a", "b", "c"));
        ProofFile proof = log.Prove(1, 0);
        PublicKey key = log.Key;

        Assert.Equal("this entry isn't in the log", (proof with { Entry = "x"u8.ToArray() }).Problem(key, null));
        Assert.Equal("this entry isn't in the log", (proof with { Index = 0 }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", (proof with { Head = proof.Head with { Size = 4 } }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", (proof with { Head = proof.Head with { Log = "other.example" } }).Problem(key, null));
        using SigningKey stranger = SigningKey.Create();
        Assert.Equal("the log hasn't signed this", (proof with { Signature = stranger.Sign(proof.Head) }).Problem(key, null));
        Assert.Equal("the log hasn't signed this", proof.Problem(new PublicKey("no key at all"), null));
        Assert.StartsWith("THE LOG HAS CHANGED ITS PAST", proof.Problem(key, proof.Head with { Root = Digest.OfEntry("x"u8) }), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("")]
    [InlineData("null")]
    [InlineData("{}")]
    [InlineData("""{"Head":null,"Signature":"","Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    [InlineData("""{"Head":{"Log":"a","Size":1,"Root":"zz"},"Signature":"","Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    public void What_is_no_proof_is_null(string json) => Assert.Null(ProofFile.Parse(json));

    [Theory]
    [InlineData("")]
    [InlineData("a\n5")]
    [InlineData("a b")]
    public void A_name_is_only_a_name(string name) => Assert.Throws<ArgumentException>(() => LogFolder.Create(_folder, name));
}
```
:::

## Self-check

> [!CHECK]
> - How can 64 bytes that nobody added get a valid proof?
> - Why does a proof have only 20 hashes for a million entries?
> - Why does the checker compute the sides by itself?
> - What does a growth proof compute twice?
> - Why does the reader need a memory?

## Checkpoint

27 tests, and a reader who believes nothing without proof. But one thing could still make us look like cheats, although we're honest: a power cut at the wrong moment. Next: [F4.3: The power goes out](/tracks/csharp-full-scale/f4-3-power).

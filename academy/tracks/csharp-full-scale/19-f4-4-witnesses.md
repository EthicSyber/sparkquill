---
title: "F4.4: A log with two faces"
group: "Level 4: Expert (emberproof)"
summary: A log can tell each reader another story, and all proofs are right. Bring in witnesses, find out how many you need, and let a simulated network with traitors look for a hole.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, concurrency, reliability, secure-coding]
---
## What you'll build

Witnesses: small programs run by other people. Each one looks at new heads of the log and signs them, but only if they fit to what it has seen before. A reader believes a head when **enough** witnesses have signed it. How many are enough? Some of them may be Ben's friends.

You'll have a world in a test, with a lying log, traitors, crashes, and a network that loses and doubles messages. It tells you when somebody was cheated:

```text
4 witnesses, 1 traitor
2 needed: 76 of 300 runs went wrong
3 needed:  0 of 300 runs went wrong
```

## What you'll learn

- The one lie that proofs can't catch
- Remember first, sign second
- A quorum, and where the number comes from
- Simulating a whole network in one thread
- When chance isn't enough, and you can try everything

## Break it: everybody's proof is right

Ben has learned something. He doesn't change the log any more. He runs **two** of them, with the same key:

```text
for Anna:            for the boss:
08:14 anna opened    08:14 anna opened
09:30 ben opened     09:30 anna opened
09:45 it's empty     09:45 it's empty
```

Anna always gets the left one, and the boss always gets the right one. Each of them checks every signature, every inclusion and every growth. **All proofs are right, forever.** Each log only grows and never changes its past.

It's called a **split view**. No reader can find it alone, because nothing that a reader sees is wrong. Only if Anna and the boss compare their heads, there's proof. But they don't know each other, and Ben knows that.

"Then let somebody else compare for them." Good. Three witnesses, and a head counts if two of them have signed it, a clear majority. One of the three is a friend of Ben's. This is what the simulation of this lesson found:

```text
14  witness 0, face 0: signs, as always
57  witness 2, face 1: signs
87  witness 1, face 0: signs
93  witness 0, face 1: signs, as always
122 witness 2, face 0: THIS LOG HAS TWO
    FACES, or the proof is wrong
292 reader 1 believes face 1, size 1
480 reader 0 believes face 0, size 1
```

Witness 2 even noticed it, at 122. It didn't help. Witness 1 only ever saw the left face, witness 2 only the right one, and the traitor signed both. Each face has **two of three** signatures.

## Step 1: what a witness does

```csharp
using System.Text.Json;
using Emberproof.Core;

namespace Emberproof;

/// <summary>"Will you sign this? You've seen so many entries, and here's the proof that it only got longer since then."</summary>
public sealed record WitnessQuestion(SignedHead Promise, long From, IReadOnlyList<Digest> Growth);

/// <summary>Yes, and here's the signature.</summary>
public sealed record Seen(Cosignature Cosignature);

/// <summary>The proof must begin somewhere else, namely at this size.</summary>
public sealed record WrongStart(long Size);

/// <summary>No, whatever you send.</summary>
public sealed record Refusal(string Reason);

public union Verdict(Seen, WrongStart, Refusal);

/// <summary>Signs a head only if it fits to the last one it has signed. It doesn't know the entries, and needn't.</summary>
public sealed class Witness : IDisposable
{
    private readonly RecordFile[] _slots;
    private readonly SigningKey _key;
    private readonly PublicKey _log;
    private readonly string _logName;
    private int _next;      // the slot that holds the older head, or nothing

    public Witness(IDisk disk, SigningKey key, string logName, PublicKey log)
    {
        (_key, _logName, _log) = (key, logName, log);
        _slots = [new RecordFile(disk.Open("seen-a")), new RecordFile(disk.Open("seen-b"))];
        foreach (RecordFile slot in _slots) slot.Flush();      // as in the log: what we've read may not be on the disk yet

        SignedHead?[] heads = [.. _slots.Select(slot => slot.Count == 0 ? null : JsonSerializer.Deserialize(slot.Read(0), LogJson.Default.SignedHead))];
        _next = (heads[0]?.Head.Size ?? -1) > (heads[1]?.Head.Size ?? -1) ? 1 : 0;
        Last = heads[1 - _next];
    }

    public SignedHead? Last { get; private set; }

    public Verdict Ask(WitnessQuestion question)
    {
        Head head = question.Promise.Head;
        if (head.Log != _logName) return new Refusal($"I don't watch {head.Log}");
        if (!_log.HasSigned(question.Promise)) return new Refusal("the log hasn't signed this");

        Head last = Last?.Head ?? new Head(_logName, 0, new MerkleTree().Root());
        if (head.Size < last.Size) return new Refusal($"this is old: I've seen {last.Size} entries already");
        if (head.Size > last.Size && question.From != last.Size) return new WrongStart(last.Size);
        if (!Proofs.IsGrown(last.Size, last.Root, head.Size, head.Root, head.Size == last.Size ? [] : question.Growth)) return new Refusal("THIS LOG HAS TWO FACES, or the proof is wrong");

        // First remember, then sign. The other way round, a crash could make us forget what we've signed.
        if (head != Last?.Head) Remember(question.Promise);
        return new Seen(new Cosignature(_key.Public, _key.Sign(head, Role.Witness)));
    }

    // There are two places, and we always write over the older one. If the power goes out, the other one is still there.
    private void Remember(SignedHead head)
    {
        RecordFile slot = _slots[_next];
        slot.Keep(0);
        slot.Add([JsonSerializer.SerializeToUtf8Bytes(head, LogJson.Default.SignedHead)]);
        slot.Flush();
        _next = 1 - _next;
        Last = head;
    }

    public void Dispose()
    {
        foreach (RecordFile slot in _slots) slot.Dispose();
    }
}
```

It needs no entries, only the last head that it has signed, about 250 bytes. For each question, it asks itself: is this the log I know, and did it only grow since then? The proof for that is the one from F4.2, and it doesn't care who's asking.

There are three answers, so there's a union again. `WrongStart` is for honest logs. Messages get lost, so the log may not know what this witness has seen last. It gets told, and asks again with the right proof.

**Remember first, sign second.** If a witness signed first and then lost power, it would have forgotten what it signed. After the start, it would happily sign the other face. A witness with a bad memory is as useful to Ben as a friend.

And how do you replace something on a disk so that a crash can't destroy it? By never writing over the only copy. There are two places, and we always overwrite the **older** head. If the power goes out in the middle, the checksum is wrong, and the other one is still there.

## Step 2: how many are enough?

Ben needs two groups of signatures, one for each face. An honest witness is only ever in **one** of them. A traitor can be in both.

So the two groups must be so large that they **have to** share more witnesses than there are traitors. Then there's at least one honest one in both, and that can't be. With 4 witnesses and 3 needed:

```text
face 0:  [A] [B] [C]
face 1:      [B] [C] [D]
             two in both,
         and only one traitor
```

```csharp
namespace Emberproof.Core;

/// <summary>The signature of one witness, and which one it was.</summary>
public sealed record Cosignature(PublicKey Witness, byte[] Signature);

/// <summary>A head that others have seen as well.</summary>
public sealed record WitnessedHead(SignedHead Promise, IReadOnlyList<Cosignature> Witnesses);

/// <summary>Whom a reader believes. It's decided once, before the first question, and never by the log.</summary>
public sealed record Trust(string LogName, PublicKey Log, IReadOnlyList<PublicKey> Witnesses, int Needed)
{
    /// <summary>
    /// How many we need so that this many traitors can't show two faces. Two groups of this size always share
    /// more witnesses than there are traitors, so at least one honest witness would have to sign both faces.
    /// </summary>
    public static int NeededAgainst(int witnesses, int traitors) => (witnesses + traitors) / 2 + 1;

    /// <summary>What's wrong with this head? Null if we believe it.</summary>
    public string? Problem(WitnessedHead head)
    {
        if (head.Promise.Head.Log != LogName) return $"this is another log: {head.Promise.Head.Log}";
        if (!Log.HasSigned(head.Promise)) return "the log hasn't signed this";

        // We go through our own list. Then a stranger doesn't count, and nobody counts twice.
        int count = Witnesses.Distinct().Count(witness => head.Witnesses.Any(each => each.Witness == witness && witness.HasSigned(head.Promise.Head, Role.Witness, each.Signature)));
        return count >= Needed ? null : $"only {count} of {Needed} witnesses have seen this";
    }
}
```

`NeededAgainst` is this thought as a formula. For 3 witnesses and one traitor, it says 3: all of them. That's safe, but if one of them has a power cut, nothing works any more. That's why four is the smallest group that survives one traitor **or** one failure.

The trap in `Problem` is in the counting. It goes through **our own** list and asks for each witness whether it has signed. If it went through the signatures and counted the right ones, a traitor could send its signature three times.

## Step 3: a world in one thread

```csharp
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

/// <summary>
/// A log that lies, witnesses of which some are in league with it, readers, and a network that delays, loses and doubles.
/// Everything happens in one thread and in an order that comes from the seed, so each run can be repeated exactly.
/// </summary>
internal sealed class Simulation : IDisposable
{
    private static readonly SigningKey LogKey = SigningKey.Create();
    private static readonly SigningKey[] WitnessKeys = [.. Enumerable.Range(0, 7).Select(_ => SigningKey.Create())];

    private readonly Random _random;
    private readonly PriorityQueue<Action, (long Time, int Order)> _events = new();
    private readonly List<string> _story = [];
    private readonly Node[] _witnesses;
    private readonly Trust _trust;
    private readonly int _traitors;

    // The two faces. They have the same beginning, and then each tells its own story.
    private readonly MerkleTree[] _faces = [new(), new()];
    private readonly Dictionary<(int Face, long Size), (SignedHead Promise, List<Cosignature> Witnesses)> _collected = [];
    private readonly List<(int Reader, int Face, Head Head)> _believed = [];
    private long _now;
    private int _order;

    private sealed class Node(SimulatedDisk disk, Witness witness)
    {
        public SimulatedDisk Disk => disk;
        public Witness Witness { get; set; } = witness;
        public bool IsUp { get; set; } = true;
        public long LastKnownSize { get; set; }      // what the log thinks this witness has seen
    }

    public Simulation(int seed, int witnesses, int traitors, int needed)
    {
        _random = new Random(seed);
        _traitors = traitors;
        _trust = new Trust("test", LogKey.Public, [.. WitnessKeys.Take(witnesses).Select(key => key.Public)], needed);
        _witnesses = [.. Enumerable.Range(0, witnesses).Select(i =>
        {
            var disk = new SimulatedDisk(_random);
            return new Node(disk, new Witness(disk, WitnessKeys[i], "test", LogKey.Public));
        })];
    }

    public IReadOnlyList<string> Story => _story;

    /// <summary>Returns two heads that both were believed, although they can't both be true. Null if there are none.</summary>
    public string? Run(int events)
    {
        for (int i = _random.Next(4); i > 0; i--)
        {
            foreach (MerkleTree face in _faces) face.Add(EntryOf($"common {i}"));
        }
        for (int i = 0; i < events; i++) At(_random.Next(events * 20), Something);
        while (_events.TryDequeue(out Action? next, out (long Time, int Order) at))
        {
            _now = at.Time;
            next();
            if (Contradiction() is { } found) return found;
        }
        return null;
    }

    private void At(long time, Action action) => _events.Enqueue(action, (time, _order++));

    /// <summary>One message. It may come late, never, or twice.</summary>
    private void Send(Action arrive)
    {
        if (_random.Next(10) == 0) return;
        At(_now + _random.Next(1, 200), arrive);
        if (_random.Next(10) == 0) At(_now + _random.Next(1, 400), arrive);
    }

    private void Something()
    {
        switch (_random.Next(6))
        {
            case 0 or 1: Grow(_random.Next(2)); break;
            case 2 or 3: AskWitness(_random.Next(2), _random.Next(_witnesses.Length)); break;
            case 4: ShowReader(_random.Next(2), _random.Next(3)); break;
            case 5: Crash(_random.Next(_witnesses.Length)); break;
        }
    }

    private void Grow(int face)
    {
        _faces[face].Add(EntryOf($"face {face} at {_now}"));
        Tell($"face {face} grows to {_faces[face].Size}");
        for (int i = 0; i < _witnesses.Length; i++) AskWitness(face, i);
    }

    private void AskWitness(int face, int index)
    {
        Node node = _witnesses[index];
        long size = _faces[face].Size, from = Math.Min(node.LastKnownSize, size);
        if (size == 0) return;
        var head = new Head("test", size, _faces[face].Root());
        SignedHead promise = _collected.TryGetValue((face, size), out var known) ? known.Promise : new SignedHead(head, LogKey.Sign(head));
        _collected.TryAdd((face, size), (promise, []));
        var question = new WitnessQuestion(promise, from, from == 0 || from == size ? [] : _faces[face].Growth(from, size));
        Send(() => Answer(face, index, question));
    }

    private void Answer(int face, int index, WitnessQuestion question)
    {
        Node node = _witnesses[index];
        if (!node.IsUp) return;
        Head head = question.Promise.Head;
        Verdict verdict;
        try
        {
            verdict = index < _traitors
                ? new Seen(new Cosignature(WitnessKeys[index].Public, WitnessKeys[index].Sign(head, Role.Witness)))      // signs whatever it gets
                : node.Witness.Ask(question);
        }
        catch (CrashException)
        {
            GoDown(index);
            return;
        }
        string answer = verdict switch
        {
            Seen => index < _traitors ? "signs, as always" : "signs",
            WrongStart start => $"wants a proof from {start.Size}",
            Refusal refusal => refusal.Reason,
        };
        Tell($"witness {index}, face {face}, size {head.Size}: {answer}");
        Send(() =>
        {
            switch (verdict)
            {
                case Seen seen: _collected[(face, head.Size)].Witnesses.Add(seen.Cosignature); node.LastKnownSize = head.Size; break;
                case WrongStart start: node.LastKnownSize = start.Size; break;
            }
        });
    }

    // The log shows its newest head that has a chance.
    private void ShowReader(int face, int reader)
    {
        var best = _collected.Where(pair => pair.Key.Face == face && pair.Value.Witnesses.Count >= _trust.Needed).OrderByDescending(pair => pair.Key.Size).Select(pair => pair.Value).FirstOrDefault();
        if (best.Promise is null) return;
        var head = new WitnessedHead(best.Promise, [.. best.Witnesses]);
        Send(() =>
        {
            if (_trust.Problem(head) is not null) return;
            _believed.Add((reader, face, head.Promise.Head));
            Tell($"reader {reader} believes face {face}, size {head.Promise.Head.Size}");
        });
    }

    // Now, or in the middle of the next answer.
    private void Crash(int index)
    {
        if (_random.Next(2) == 0) GoDown(index);
        else _witnesses[index].Disk.StepsLeft = _random.Next(4);
    }

    private void GoDown(int index)
    {
        Node node = _witnesses[index];
        if (!node.IsUp) return;
        bool wasPower = _random.Next(2) == 0;
        Tell($"witness {index} {(wasPower ? "loses power" : "crashes")}");
        node.IsUp = false;
        At(_now + _random.Next(1, 500), () =>
        {
            if (wasPower) node.Disk.CutPower();
            else node.Disk.RestartProgram();
            node.Witness = new Witness(node.Disk, WitnessKeys[index], "test", LogKey.Public);
            node.IsUp = true;
        });
    }

    // The simulation knows both faces, so it can say what no reader could.
    private string? Contradiction()
    {
        if (_believed.Count < 2) return null;
        (int reader, int face, Head head) = _believed[^1];
        foreach ((int otherReader, int otherFace, Head other) in _believed)
        {
            long common = Math.Min(head.Size, other.Size);
            if (_faces[face].Root(common) != _faces[otherFace].Root(common)) return $"reader {otherReader} believes face {otherFace} with {other.Size} entries, and reader {reader} believes face {face} with {head.Size}";
        }
        return null;
    }

    private void Tell(string text) => _story.Add($"{_now,6}  {text}");

    private static Digest EntryOf(string text) => Digest.OfEntry(Encoding.UTF8.GetBytes(text));

    public void Dispose()
    {
        foreach (Node node in _witnesses) node.Witness.Dispose();
    }
}
```

There's no network and no waiting here. There's a list of events with a time, and the loop always takes the next one. A message is an event that happens a little later, or never, or twice. A day of network traffic takes a few milliseconds.

The log in it does the worst it can. It has two trees with the same key, shows both to all witnesses, collects each signature and gives a face to a reader as soon as there are enough. Everything it could do for real, it can do here.

And the simulation knows something that no reader knows: **both** trees. After each event, it checks whether two heads that readers believe can be true together.

```csharp
using Xunit.Abstractions;

namespace Emberproof.Tests;

public sealed class TwoFacesTests(ITestOutputHelper output)
{
    /// <summary>Returns all runs in which two readers believed two different stories.</summary>
    private static List<(int Seed, string Problem, IReadOnlyList<string> Story)> Try(int runs, int witnesses, int traitors, int needed) =>
    [
        .. Enumerable.Range(0, runs).AsParallel().AsOrdered().Select(seed =>
        {
            using var simulation = new Simulation(seed, witnesses, traitors, needed);
            return (Seed: seed, Problem: simulation.Run(events: 60), simulation.Story);
        }).Where(result => result.Problem is not null).Select(result => (result.Seed, result.Problem!, result.Story)),
    ];

    [Theory]
    [InlineData(1, 0, 1)]
    [InlineData(4, 1, 3)]
    [InlineData(5, 1, 4)]
    [InlineData(7, 2, 5)]
    public void With_enough_witnesses_nobody_is_cheated(int witnesses, int traitors, int needed)
    {
        Assert.Equal(needed, Core.Trust.NeededAgainst(witnesses, traitors));
        var failures = Try(300, witnesses, traitors, needed);
        foreach (string line in failures.FirstOrDefault().Story ?? []) output.WriteLine(line);
        Assert.Empty(failures.Select(failure => $"seed {failure.Seed}: {failure.Problem}"));
    }

    [Theory]
    [InlineData(3, 1, 2)]
    [InlineData(4, 1, 2)]
    [InlineData(4, 2, 3)]
    [InlineData(7, 2, 4)]
    public void With_one_less_the_simulation_finds_the_lie(int witnesses, int traitors, int needed)
    {
        var failures = Try(300, witnesses, traitors, needed);
        Assert.NotEmpty(failures);
        output.WriteLine($"{witnesses} witnesses, {traitors} traitors, {needed} needed: {failures.Count} of 300 runs");
        (int seed, string problem, IReadOnlyList<string> story) = failures.MinBy(failure => failure.Story.Count);
        output.WriteLine($"the shortest story is seed {seed}: {problem}");
        foreach (string line in story) output.WriteLine(line);
    }
}
```

The second test expects that Ben **succeeds**, with one witness less than we need. Without it, we wouldn't know whether this Ben is clever enough to be a danger at all:

```text
wit-    trai-
nesses  tors   needed   cheated
3       1      2        45 of 300
4       1      2        76 of 300
4       2      3        24 of 300
7       2      4        16 of 300
```

With one more signature, it's 0 each time.

## Step 4: break it on purpose

As in the last lesson, one change at a time, with 1,000 runs each:

```text
change             4 witnesses  1 alone
count signatures           342        0
same size is fine          186      307
no flush                     0       49
only one place               0        7
```

"Same size is fine" is a witness that only looks if the log got **longer**, and signs a second head of the same size without comparing. That's a natural mistake, and a big hole.

Look at the last two rows. With four witnesses, nobody was cheated, although all of them have the mistake. For Ben, a forgetful witness is like a traitor, and one of those is allowed. It would take a crash at the wrong moment **and** the traitor **and** luck. So the simulation with a single witness finds what the large one hides.

There's one line that neither of them found: the `Flush` at the start. We know from F4.3 that it's needed. But a program crash, a restart, a power cut and Ben, all in the right order, didn't come up in thousands of runs. **Chance finds what happens often.** So test the small parts by themselves, where rare things aren't rare.

## Step 5: not by chance

And the formula? For that, we don't need any luck. Each honest witness signs one of two faces. With 12 honest ones, there are 4,096 ways to do it. That's nothing for a computer, so we try **all** of them:

```csharp
/// <summary>No chance here. Each honest witness signs one of the two faces, each traitor both, and we try every way there is.</summary>
[Fact]
public void The_formula_is_right_for_every_group_up_to_twelve()
{
    for (int witnesses = 1; witnesses <= 12; witnesses++)
    {
        for (int traitors = 0; traitors < witnesses; traitors++)
        {
            int honest = witnesses - traitors, needed = 1;
            while (Enumerable.Range(0, 1 << honest).Any(choice => CanCheat(choice, honest, traitors, needed))) needed++;
            Assert.Equal(needed, Trust.NeededAgainst(witnesses, traitors));
        }
    }
}

private static bool CanCheat(int choice, int honest, int traitors, int needed)
{
    int first = BitOperations.PopCount((uint)choice) + traitors, second = honest - BitOperations.PopCount((uint)choice) + traitors;
    return first >= needed && second >= needed;
}
```

For every group up to twelve and every number of traitors, the test looks for the smallest number that can't be cheated, and it's always the one from the formula. This isn't "we haven't found anything". Within these limits, there **is** nothing.

When you can make a problem so small that you can try everything, do it. It's the strongest test there is.

## Practice

**1.** You want to survive two traitors, and also two witnesses that are switched off. How many witnesses do you need, and how many signatures?

:::hint
The signatures must come from those who are left. Try some numbers with `NeededAgainst`.
:::

:::answer
7 witnesses and 5 signatures. `NeededAgainst(7, 2)` is 5, and if two of seven are off, five are left. With 6 witnesses, you'd need 5 as well, but only 4 would be left.

In general, it's three times the number of traitors, plus one. You'll meet this rule again wherever computers have to agree although some of them lie.
:::

**2.** An administrator reinstalls a witness, and its memory is empty. That's not a crash, and there's no bad intention. What does it do to us? Try it in the simulation.

:::hint
In `GoDown`, the new `Witness` gets the disk of the old one.
:::

:::solution
In every fourth case, it gets an empty one:

```csharp
SimulatedDisk disk = _random.Next(4) == 0
    ? new SimulatedDisk(_random) : node.Disk;
node.Witness = new Witness(
    disk, WitnessKeys[index], "test", LogKey.Public);
```

With one witness, 8 of 300 runs go wrong. With the larger groups, I didn't find any. That doesn't make it safe, as you've seen in step 4. For the formula, a witness that has forgotten something is a **traitor**.

So for a real witness: a new installation gets a new key. The readers then have to add it to their list on purpose, and nobody confuses it with the old one that remembered.
:::

**3.** Witness 2 noticed at 122 that the log has two faces, and nothing came of it. What should it do?

:::answer
Raise the alarm, with evidence. It has two heads with the signature of the log, the one it remembers and the one it has just been shown. If there's no growth proof between them, the log has cheated, and everybody can check that.

But be careful: a wrong proof alone isn't evidence. Anybody could have sent the witness a real head with a broken proof. That's why the message says "or the proof is wrong". The case is only clear if both heads have the **same size** and different roots, since then no proof is needed.
:::

## The files

:::solution Emberproof.Core/Head.cs (changed)
```csharp
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Emberproof.Core;

/// <summary>What a log says about itself: "I'm this one, I have so many entries, and this is my root."</summary>
public sealed record Head(string Log, long Size, Digest Root)
{
    // These bytes get signed. The first line says who's speaking, so that nobody can use the signature for something else.
    internal byte[] ToBytes(Role role) => Encoding.UTF8.GetBytes(string.Create(CultureInfo.InvariantCulture, $"emberproof {(role == Role.Log ? "head" : "witness")} 1\n{Log}\n{Size}\n{Root}\n"));

    /// <summary>A name with a line break in it could pretend to be more than a name.</summary>
    public static bool IsName(string? text) => text is { Length: > 0 and <= 100 } && text.All(letter => char.IsAsciiLetterOrDigit(letter) || letter is '.' or '-');
}

/// <summary>The log says "this is me". A witness says "I've seen it, and it fits to everything I've seen before".</summary>
public enum Role { Log, Witness }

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

    public byte[] Sign(Head head, Role role = Role.Log) => _key.SignData(head.ToBytes(role), HashAlgorithmName.SHA256);

    public void Dispose() => _key.Dispose();
}

/// <summary>Checks signatures. Everybody may have it.</summary>
public sealed record PublicKey(string Text)
{
    public bool HasSigned(SignedHead head) => HasSigned(head.Head, Role.Log, head.Signature);

    public bool HasSigned(Head head, Role role, byte[] signature)
    {
        try
        {
            using var key = ECDsa.Create();
            key.ImportSubjectPublicKeyInfo(Convert.FromBase64String(Text), out _);
            return key.VerifyData(head.ToBytes(role), signature, HashAlgorithmName.SHA256);
        }
        catch (Exception problem) when (problem is CryptographicException or FormatException)
        {
            return false;      // that's no key at all
        }
    }
}
```
:::

:::solution Emberproof.Tests/WitnessTests.cs
```csharp
using System.Numerics;
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

public sealed class WitnessTests : IDisposable
{
    private readonly SigningKey _logKey = SigningKey.Create();
    private readonly SigningKey[] _keys = [.. Enumerable.Range(0, 4).Select(_ => SigningKey.Create())];
    private readonly MerkleTree _tree = new();

    public void Dispose()
    {
        _logKey.Dispose();
        foreach (SigningKey key in _keys) key.Dispose();
    }

    private Witness NewWitness(int index = 0) => new(new SimulatedDisk(new Random(1)), _keys[index], "test", _logKey.Public);

    private void Add(int count)
    {
        for (int i = 0; i < count; i++) _tree.Add(Digest.OfEntry(Encoding.UTF8.GetBytes($"entry {_tree.Size}")));
    }

    private WitnessQuestion Question(long from, long size)
    {
        var head = new Head("test", size, _tree.Root(size));
        return new WitnessQuestion(new SignedHead(head, _logKey.Sign(head)), from, from == 0 ? [] : _tree.Growth(from, size));
    }

    [Fact]
    public void An_honest_log_gets_its_signatures()
    {
        using Witness witness = NewWitness();
        Add(9);
        Assert.IsType<Seen>(witness.Ask(Question(0, 3)).Value);
        Assert.IsType<Seen>(witness.Ask(Question(0, 3)).Value);                  // the answer got lost, so it asks again
        Assert.Equal(new WrongStart(3), witness.Ask(Question(1, 9)).Value);
        Assert.IsType<Seen>(witness.Ask(Question(3, 9)).Value);
        Assert.IsType<Refusal>(witness.Ask(Question(1, 3)).Value);               // old
        Assert.Equal(9, witness.Last?.Head.Size);
    }

    [Fact]
    public void Strangers_are_refused()
    {
        using Witness witness = NewWitness();
        Add(2);
        WitnessQuestion good = Question(0, 2);
        Head head = good.Promise.Head, other = head with { Log = "other" };
        Assert.IsType<Refusal>(witness.Ask(good with { Promise = new SignedHead(head, _keys[1].Sign(head)) }).Value);
        Assert.IsType<Refusal>(witness.Ask(good with { Promise = new SignedHead(other, _logKey.Sign(other)) }).Value);
        Assert.Null(witness.Last);
    }

    [Fact]
    public void One_silent_witness_of_four_does_not_stop_us_but_two_do()
    {
        Add(5);
        WitnessQuestion question = Question(0, 5);
        Cosignature[] signatures = [.. Enumerable.Range(0, 4).Select(i =>
        {
            using Witness witness = NewWitness(i);
            return ((Seen)witness.Ask(question).Value!).Cosignature;
        })];
        var trust = new Trust("test", _logKey.Public, [.. _keys.Select(key => key.Public)], Trust.NeededAgainst(4, 1));

        Assert.Null(trust.Problem(new WitnessedHead(question.Promise, signatures[1..])));
        Assert.Equal("only 2 of 3 witnesses have seen this", trust.Problem(new WitnessedHead(question.Promise, signatures[2..])));
        Assert.Equal("only 1 of 3 witnesses have seen this", trust.Problem(new WitnessedHead(question.Promise, [signatures[0], signatures[0], signatures[0]])));

        // The log's own signature isn't one of a witness, even if somebody puts the log on the list of witnesses.
        var naive = trust with { Witnesses = [_logKey.Public], Needed = 1 };
        Assert.NotNull(naive.Problem(new WitnessedHead(question.Promise, [new Cosignature(_logKey.Public, question.Promise.Signature)])));
    }

    /// <summary>No chance here. Each honest witness signs one of the two faces, each traitor both, and we try every way there is.</summary>
    [Fact]
    public void The_formula_is_right_for_every_group_up_to_twelve()
    {
        for (int witnesses = 1; witnesses <= 12; witnesses++)
        {
            for (int traitors = 0; traitors < witnesses; traitors++)
            {
                int honest = witnesses - traitors, needed = 1;
                while (Enumerable.Range(0, 1 << honest).Any(choice => CanCheat(choice, honest, traitors, needed))) needed++;
                Assert.Equal(needed, Trust.NeededAgainst(witnesses, traitors));
            }
        }
    }

    private static bool CanCheat(int choice, int honest, int traitors, int needed)
    {
        int first = BitOperations.PopCount((uint)choice) + traitors, second = honest - BitOperations.PopCount((uint)choice) + traitors;
        return first >= needed && second >= needed;
    }
}
```
:::

Everything else that's new is in the steps above, complete.

## Self-check

> [!CHECK]
> - Why can't a reader find a split view alone?
> - What does a witness have to do before it signs, and why?
> - Why is a majority not enough?
> - Why does the simulation have a test in which Ben must win?
> - When can a test try everything, and what do you gain by that?

## Checkpoint

40 tests, and Ben needs more friends than we allow. But so far, all of it lives in one process, with invented messages. Next: [F4.5: Real programs, real thieves](/tracks/csharp-full-scale/f4-5-real).

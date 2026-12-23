---
title: "Extra: Hashing and IOC matching"
group: "Arc 6: Extras"
summary: SHA-256, HMAC and PBKDF2 with System.Security.Cryptography; matching indicators of compromise.
labs: [python-security-toolkit]
---
## Why

Harbor joins a sharing group with other credit unions. Every week the group sends a list of **indicators of compromise** (IOCs): fingerprints of malicious files and addresses seen attacking members. The IT team's questions are immediate: is any of this on our machines? Has any of these addresses logged in to our portal?

Answering them takes hashing, and hashing turns up in three more places once you look:

- **Files** are recognized by their SHA-256, whatever they're called. A threat feed doesn't say "watch out for `invoice.docm`"; it says "watch out for `7220bebb…`".
- **Reports** need proof that nobody changed them after Sentinel wrote them. A plain hash can't give that (anyone can recompute it); a keyed hash, an **HMAC**, can.
- **Passwords** must never be stored with SHA-256 at all, and the numbers show why.

And reading a 1.8-million-line log for IOC addresses is the moment to make Sentinel's parser stop creating garbage: `Span<T>`.

## Pseudocode

- `sentinel hash <paths>`: SHA-256 of files, in `sha256sum`'s format.
- An IOC list file (`sha256 <hash>` and `ip <address>` lines with notes), loaded like the address lists: every mistake named, the whole list refused.
- `sentinel ioc <list> --files <paths> --logs <logs>`: hashes against the list, and each log's login addresses against it, with what each address did.
- `sentinel sign <file>` and `sentinel verify <file>`: an HMAC-SHA256 with a key from the environment.
- A password demo: SHA-256 against PBKDF2, and storing a password properly.
- The portal parser rewritten with spans, measured before and after.

## Code

This extra starts from the end of S24, including its challenge. Run the commands in this lesson from the `Sentinel` folder.

### Step 1: something to hash

Some files collected from a workstation that clicked a phishing link: harmless text, standing in for the real thing. Create them with `printf` so the bytes are exactly these (a hash changes completely if even a line ending differs):

```text
$ mkdir -p data/samples/downloads
$ printf 'Harmless stand-in for a malicious attachment.\n' > data/samples/invoice-0412.docm.sample
$ printf 'Quarterly report, Q4. Nothing to see here.\n' > data/samples/q4-report.pdf.sample
$ printf 'Harmless stand-in for a fake browser update.\n' > data/samples/downloads/chrome-update.js.sample
$ printf 'Meeting notes: firewall review on Thursday.\n' > data/samples/downloads/notes.txt
```

And this week's IOC list, `data/iocs.txt`:

```text
# Harbor's indicators of compromise (IOCs), from the regional credit union sharing group.
# One per line: a type (sha256 or ip), the value, and a note after #.
sha256 7220bebb8f72758120a022395df78299413511b3ffb29f15199cd0721c4ef9b4   # invoice-0412.docm: macro dropper, phishing wave of 10 Dec
sha256 49edbc58020507c6baa073ce58375bee76ac9266e80d0f00019d7a70f5a6a194   # fake browser update, drops a password stealer
sha256 66b8056b04ed78444c5a01564ee337b0ead25c3f7eecc7415b40cd337730f04a   # loader seen at another credit union
ip 198.51.100.40     # account takeovers at three credit unions
ip 203.0.113.66      # password spraying, then logins with stolen passwords
ip 192.0.2.250       # phishing kit host
```

### Step 2: file hashes

`Sentinel.Core/FileHashing.cs`:

```csharp
using System.Security.Cryptography;

namespace Sentinel;

// Extra: fingerprints of files. Two files with the same SHA-256 have the same bytes; change one
// byte and the hash is completely different. That's how threat feeds name malware: by its hash,
// whatever the file is called.
public static class FileHashing
{
    // The SHA-256 of a file, as 64 lowercase hex characters (the format sha256sum and threat feeds use).
    // meaning: HashDataAsync reads the stream in small blocks, so a 4 GB file needs 4 GB of reading,
    // not 4 GB of memory.
    public static async Task<string> Sha256Async(string path, CancellationToken cancel = default)
    {
        await using FileStream file = File.OpenRead(path);
        byte[] hash = await SHA256.HashDataAsync(file, cancel);
        return Convert.ToHexStringLower(hash);
    }

    // A file is itself; a folder is every file under it, in a fixed order so output repeats exactly.
    // Links are skipped: a link out of the folder could make a scan wander the whole disk.
    public static IEnumerable<string> FilesUnder(string path) =>
        Directory.Exists(path)
            ? Directory.EnumerateFiles(path, "*", new EnumerationOptions
              {
                  RecurseSubdirectories = true,
                  IgnoreInaccessible = true,
                  AttributesToSkip = FileAttributes.ReparsePoint,
              }).Order(StringComparer.Ordinal)
            : [path];
}
```

### Step 3: the IOC list

`Sentinel.Core/IocList.cs`:

```csharp
using System.Net;

namespace Sentinel;

// Extra: a list of indicators of compromise, read from a text file:
//   sha256 7220bebb8f72...c4ef9b4   # invoice-0412.docm: macro dropper
//   ip 198.51.100.40                # account takeovers
// Each indicator keeps its note, so a match can say why it matters.
public sealed class IocList
{
    private readonly Dictionary<string, string> _hashes = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<IPAddress, string> _addresses = [];

    public int Hashes => _hashes.Count;
    public int Addresses => _addresses.Count;

    // The note for a known-bad file hash or address, or null if it isn't on the list.
    public string? MatchHash(string sha256) => _hashes.GetValueOrDefault(sha256);
    public string? MatchAddress(IPAddress ip) => _addresses.GetValueOrDefault(ip.Normalized);

    // Like AddressList (S11): one bad line and the whole list is refused, with every problem named.
    public static IocList? Load(string path, List<string> problems)
    {
        var list = new IocList();
        int lineNumber = 0;
        foreach (string raw in File.ReadLines(path))
        {
            lineNumber++;
            // meaning: a span is a view of part of the string. Slicing and trimming it moves the
            // view; no new strings are made until ToString() at the end, and only for good lines.
            ReadOnlySpan<char> line = raw;
            int hash = line.IndexOf('#');
            string note = hash < 0 ? "" : line[(hash + 1)..].Trim().ToString();
            if (hash >= 0) line = line[..hash];
            line = line.Trim();
            if (line.IsEmpty) continue;

            int space = line.IndexOfAny(' ', '\t');
            if (space < 0)
            {
                problems.Add($"{path}:{lineNumber}: expected a type and a value, such as 'ip 198.51.100.40'");
                continue;
            }
            ReadOnlySpan<char> type = line[..space];
            ReadOnlySpan<char> value = line[(space + 1)..].Trim();

            if (type.Equals("sha256", StringComparison.OrdinalIgnoreCase))
            {
                if (value.Length != 64 || value.ContainsAnyExcept(HexDigits))
                    problems.Add($"{path}:{lineNumber}: a SHA-256 is 64 hex characters");
                else if (!list._hashes.TryAdd(value.ToString(), note))
                    problems.Add($"{path}:{lineNumber}: {value} is listed twice");
            }
            else if (type.Equals("ip", StringComparison.OrdinalIgnoreCase))
            {
                // meaning: IPAddress.TryParse has an overload that reads a span directly.
                if (!IPAddress.TryParse(value, out IPAddress? ip))
                    problems.Add($"{path}:{lineNumber}: '{value}' is not an IP address");
                else if (!list._addresses.TryAdd(ip.Normalized, note))
                    problems.Add($"{path}:{lineNumber}: {ip} is listed twice");
            }
            else
                problems.Add($"{path}:{lineNumber}: unknown type '{type}' (use sha256 or ip)");
        }
        return problems.Count == 0 ? list : null;
    }

    // meaning: SearchValues = a set of characters prepared once for very fast searching.
    private static readonly System.Buffers.SearchValues<char> HexDigits =
        System.Buffers.SearchValues.Create("0123456789abcdefABCDEF");
}
```

### Step 4: signing reports

`Sentinel.Core/ReportSigner.cs`:

```csharp
using System.Buffers.Text;
using System.Security.Cryptography;

namespace Sentinel;

// Extra: proof that a report hasn't changed since Sentinel wrote it. The signature is an HMAC:
// a SHA-256 mixed with a secret key. Anyone can compute a plain SHA-256 of a changed file, so a
// hash alone proves nothing; without the key, nobody can compute the HMAC.
public static class ReportSigner
{
    // The key comes from the environment (or a secret store that sets it), never from a file next
    // to the reports: whoever could change a report could then re-sign it too.
    public const string KeyVariable = "SENTINEL_SIGNING_KEY";
    public const string Prefix = "hmac-sha256 ";

    public static byte[]? KeyFromEnvironment(List<string> problems)
    {
        string? text = Environment.GetEnvironmentVariable(KeyVariable);
        if (string.IsNullOrWhiteSpace(text))
        {
            problems.Add($"{KeyVariable} is not set. Make a key with: dotnet run --file tools/newkey.cs");
            return null;
        }
        // The same format as API keys (S21): 32 random bytes as 43 URL-safe characters.
        byte[] key = new byte[Base64Url.GetMaxDecodedLength(text.Length)];
        if (Base64Url.DecodeFromChars(text.Trim(), key, out _, out int length) != System.Buffers.OperationStatus.Done || length < 32)
        {
            problems.Add($"{KeyVariable} must be at least 32 random bytes in URL-safe Base64 (43 characters or more).");
            return null;
        }
        return key[..length];
    }

    public static string SignatureFile(string path) => path + ".sig";

    // The signature line for a file's current contents.
    public static string Sign(byte[] key, string path)
    {
        using FileStream file = File.OpenRead(path);
        return Prefix + Convert.ToHexStringLower(HMACSHA256.HashData(key, file));
    }

    // True only if the file is exactly what was signed, with this key.
    public static bool Verify(byte[] key, string path, string signatureLine)
    {
        if (!signatureLine.StartsWith(Prefix, StringComparison.Ordinal)) return false;
        byte[] expected;
        try { expected = Convert.FromHexString(signatureLine.AsSpan(Prefix.Length).Trim()); }
        catch (FormatException) { return false; }

        using FileStream file = File.OpenRead(path);
        byte[] actual = HMACSHA256.HashData(key, file);
        // Constant time, as for API keys (S21): no hint about how much of the signature was right.
        return CryptographicOperations.FixedTimeEquals(actual, expected);
    }
}
```

### Step 5: the commands

`Sentinel/Commands/HashCommand.cs`:

```csharp
using System.CommandLine;

namespace Sentinel.Cli;

// Extra: sentinel hash <paths>: the SHA-256 of files, in the format sha256sum prints.
internal static class HashCommand
{
    private static readonly Argument<string[]> Paths = new("paths")
    {
        Description = "Files, or folders to hash every file in",
        Arity = ArgumentArity.OneOrMore,
    };

    public static Command Create()
    {
        var command = new Command("hash", "Print the SHA-256 of files.") { Paths };
        command.SetAction(async (parsed, cancel) =>
        {
            int missing = 0;
            foreach (string path in parsed.GetRequiredValue(Paths))
            {
                if (!File.Exists(path) && !Directory.Exists(path))
                {
                    Console.Error.WriteLine($"{path}: no such file or folder");
                    missing++;
                    continue;
                }
                foreach (string file in FileHashing.FilesUnder(path))
                    Console.WriteLine($"{await FileHashing.Sha256Async(file, cancel)}  {file}");
            }
            return missing == 0 ? 0 : 1;
        });
        return command;
    }
}
```

`Sentinel/Commands/IocCommand.cs`:

```csharp
using System.CommandLine;
using System.Net;

namespace Sentinel.Cli;

// Extra: sentinel ioc <list> --files <paths> --logs <logs>: is anything here known to be bad?
// Files are matched by their SHA-256, logs by the addresses in their login events.
internal static class IocCommand
{
    private static readonly Argument<FileInfo> List = new Argument<FileInfo>("list")
    {
        Description = "The IOC list: lines of 'sha256 <hash>' or 'ip <address>', with # notes",
    }.AcceptExistingOnly();

    private static readonly Option<string[]> Files = new("--files")
    {
        Description = "Files, or folders, to check against the hashes",
        AllowMultipleArgumentsPerToken = true,
    };

    private static readonly Option<FileInfo[]> Logs = new Option<FileInfo[]>("--logs")
    {
        Description = "Logs whose login addresses to check against the addresses",
        AllowMultipleArgumentsPerToken = true,
    }.AcceptExistingOnly();

    public static Command Create()
    {
        var command = new Command("ioc", "Check files and logs against a list of indicators of compromise.")
        {
            List, Files, Logs,
        };
        command.SetAction(Run);
        return command;
    }

    // What one address did in one log.
    private sealed class Sighting
    {
        public int Failures, Successes;
        public DateTimeOffset First = DateTimeOffset.MaxValue, Last = DateTimeOffset.MinValue;
        public HashSet<string> Users { get; } = new(StringComparer.OrdinalIgnoreCase);
    }

    private static async Task<int> Run(CommandLineResult parsed, CancellationToken cancel)
    {
        List<string> problems = [];
        if (IocList.Load(parsed.GetRequiredValue(List).FullName, problems) is not { } iocs)
        {
            problems.ForEach(Console.Error.WriteLine);
            return 1;
        }
        Console.WriteLine($"IOC list: {iocs.Hashes} file hashes, {iocs.Addresses} addresses");
        int matches = 0;

        string[] paths = parsed.GetValue(Files) ?? [];
        if (paths.Length > 0)
        {
            int checkedFiles = 0;
            Console.WriteLine();
            foreach (string path in paths)
                foreach (string file in FileHashing.FilesUnder(path))
                {
                    checkedFiles++;
                    string sha256 = await FileHashing.Sha256Async(file, cancel);
                    if (iocs.MatchHash(sha256) is { } note)
                    {
                        matches++;
                        Console.WriteLine($"  MATCH  {file}\n         sha256 {sha256}\n         {note}");
                    }
                }
            Console.WriteLine($"Files: {checkedFiles} checked");
        }

        foreach (FileInfo log in parsed.GetValue(Logs) ?? [])
        {
            if (Settings.DetectFormat(log) is not { } parser) return 1;
            var seen = new Dictionary<IPAddress, Sighting>();
            int lines = 0;
            foreach (string line in File.ReadLines(log.FullName))
            {
                lines++;
                if (parser.Parse(line) is not ParseResult.Parsed(var evt) || iocs.MatchAddress(evt.SourceIp) is null)
                    continue;
                if (!seen.TryGetValue(evt.SourceIp, out Sighting? s)) seen.Add(evt.SourceIp, s = new Sighting());
                if (evt.IsFailure) s.Failures++; else s.Successes++;
                if (evt.Timestamp < s.First) s.First = evt.Timestamp;
                if (evt.Timestamp > s.Last) s.Last = evt.Timestamp;
                s.Users.Add(evt.User);
            }

            Console.WriteLine();
            foreach ((IPAddress ip, Sighting s) in seen.OrderByDescending(pair => pair.Value.Successes))
            {
                matches++;
                // A success from a known-bad address means someone they shouldn't be is logged in.
                string level = s.Successes > 0 ? "HIGH" : "MEDIUM";
                Console.WriteLine($"  MATCH  {ip} ({level}): {s.Failures:N0} failed, {s.Successes:N0} successful logins, {s.Users.Count:N0} accounts");
                Console.WriteLine($"         {s.First:yyyy-MM-dd HH:mm} to {s.Last:yyyy-MM-dd HH:mm}");
                Console.WriteLine($"         {iocs.MatchAddress(ip)}");
            }
            Console.WriteLine($"Log {log.Name}: {lines:N0} lines, {seen.Count} listed addresses seen");
        }

        // Like scan: 2 means "found something", for scripts.
        return matches > 0 ? 2 : 0;
    }
}
```

`Sentinel/Commands/SignCommands.cs`:

```csharp
using System.CommandLine;

namespace Sentinel.Cli;

// Extra: sentinel sign <file> and sentinel verify <file>. The signature goes in <file>.sig.
internal static class SignCommands
{
    public static Command Sign()
    {
        var file = new Argument<FileInfo>("file") { Description = "The report to sign" }.AcceptExistingOnly();
        var command = new Command("sign", $"Sign a report with the key in {ReportSigner.KeyVariable}.") { file };
        command.SetAction(parsed =>
        {
            List<string> problems = [];
            if (ReportSigner.KeyFromEnvironment(problems) is not { } key)
            {
                problems.ForEach(Console.Error.WriteLine);
                return 1;
            }
            string path = parsed.GetRequiredValue(file).FullName;
            File.WriteAllText(ReportSigner.SignatureFile(path), ReportSigner.Sign(key, path) + "\n");
            Console.WriteLine($"Signed {parsed.GetRequiredValue(file).Name}: {Path.GetFileName(ReportSigner.SignatureFile(path))}");
            return 0;
        });
        return command;
    }

    public static Command Verify()
    {
        var file = new Argument<FileInfo>("file") { Description = "The report to check" }.AcceptExistingOnly();
        var command = new Command("verify", "Check that a report is exactly what was signed.") { file };
        command.SetAction(parsed =>
        {
            List<string> problems = [];
            if (ReportSigner.KeyFromEnvironment(problems) is not { } key)
            {
                problems.ForEach(Console.Error.WriteLine);
                return 1;
            }
            FileInfo report = parsed.GetRequiredValue(file);
            string signature = ReportSigner.SignatureFile(report.FullName);
            if (!File.Exists(signature))
            {
                Console.Error.WriteLine($"{report.Name}: no signature ({Path.GetFileName(signature)} is missing)");
                return 1;
            }
            if (ReportSigner.Verify(key, report.FullName, File.ReadAllText(signature)))
            {
                Console.WriteLine($"{report.Name}: signature OK");
                return 0;
            }
            Console.WriteLine($"{report.Name}: does NOT match its signature. It changed after signing, or was signed with another key.");
            return 1;
        });
        return command;
    }
}
```

and in `Sentinel/Program.cs`:

```csharp
var root = new RootCommand("Sentinel: finds attacks in authentication logs.")
{
    ScanCommand.Create(),
    FollowCommand.Create(),
    ReportCommand.Create(),
    RulesCommand.Create(),
    HashCommand.Create(),        // Extra: hashing and IOC matching
    IocCommand.Create(),
    SignCommands.Sign(),
    SignCommands.Verify(),
};
```

### Step 6: tests

`Sentinel.Tests/HashingTests.cs`:

```csharp
using System.Net;

namespace Sentinel.Tests;

// Extra: the IOC list and report signatures.
public sealed class HashingTests : IDisposable
{
    private readonly string _dir = Directory.CreateTempSubdirectory("sentinel-").FullName;
    private static readonly byte[] Key = Enumerable.Range(1, 32).Select(i => (byte)i).ToArray();

    public void Dispose() => Directory.Delete(_dir, recursive: true);

    private string Write(string name, string text)
    {
        string path = Path.Combine(_dir, name);
        File.WriteAllText(path, text);
        return path;
    }

    [Fact]
    public async Task A_file_hash_matches_sha256sum()
    {
        // printf 'abc' | sha256sum
        string path = Write("abc.txt", "abc");
        Assert.Equal("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            await FileHashing.Sha256Async(path, TestContext.Current.CancellationToken));
    }

    [Fact]
    public void Iocs_match_by_hash_in_any_case_and_by_address()
    {
        string path = Write("iocs.txt", """
            # a comment line
            sha256 BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD   # abc dropper
            ip 198.51.100.40 # takeovers

            """);
        List<string> problems = [];
        IocList? iocs = IocList.Load(path, problems);
        Assert.Empty(problems);
        Assert.Equal("abc dropper", iocs!.MatchHash("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
        Assert.Equal("takeovers", iocs.MatchAddress(IPAddress.Parse("::ffff:198.51.100.40")));
        Assert.Null(iocs.MatchAddress(IPAddress.Parse("198.51.100.41")));
    }

    [Fact]
    public void A_list_with_mistakes_is_refused_with_every_one_named()
    {
        string path = Write("bad.txt", """
            sha256 1234
            ip 198.51.100.400
            md5 0cc175b9c0f1b6a831c399e269772661
            ip 198.51.100.40
            ip 198.51.100.40
            just-a-word
            """);
        List<string> problems = [];
        Assert.Null(IocList.Load(path, problems));
        Assert.Equal(5, problems.Count);
        Assert.Contains(problems, p => p.EndsWith(":1: a SHA-256 is 64 hex characters"));
        Assert.Contains(problems, p => p.EndsWith(":3: unknown type 'md5' (use sha256 or ip)"));
        Assert.Contains(problems, p => p.EndsWith(":5: 198.51.100.40 is listed twice"));
    }

    [Fact]
    public void A_signed_report_verifies_until_one_byte_changes()
    {
        string report = Write("alerts.json", """[{"severity":"High"}]""");
        string signature = ReportSigner.Sign(Key, report);
        Assert.True(ReportSigner.Verify(Key, report, signature));

        File.WriteAllText(report, """[{"severity":"Low!"}]""");
        Assert.False(ReportSigner.Verify(Key, report, signature));
    }

    [Fact]
    public void Another_key_or_a_mangled_signature_never_verifies()
    {
        string report = Write("alerts.json", "[]");
        string signature = ReportSigner.Sign(Key, report);
        byte[] otherKey = [.. Key.Reverse()];
        Assert.False(ReportSigner.Verify(otherKey, report, signature));
        Assert.False(ReportSigner.Verify(Key, report, "hmac-sha256 not-hex"));
        Assert.False(ReportSigner.Verify(Key, report, signature[..^2]));   // one byte short
    }
}
```

89 tests pass.

### Step 7: passwords

Not part of Sentinel: a script to run and read. `tools/passwords.cs` (in the solution folder, next to `newkey.cs`):

```csharp
// Extra: why passwords need a slow hash, and how to store one.
// Run with: dotnet run --file tools/passwords.cs
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;

const int Iterations = 600_000;   // OWASP's recommendation for PBKDF2 with HMAC-SHA256
const double CommonPasswords = 10_000_000;

// 1. An attacker has a stolen database of SHA-256 password hashes. How fast can they guess?
byte[] digest = new byte[32];
var clock = Stopwatch.StartNew();
long sha = 0;
while (clock.ElapsedMilliseconds < 1000)
    SHA256.HashData(Encoding.UTF8.GetBytes($"guess{sha++}"), digest);
double shaPerSecond = sha / clock.Elapsed.TotalSeconds;

// 2. The same with PBKDF2: SHA-256 repeated 600,000 times, with a salt.
byte[] salt = RandomNumberGenerator.GetBytes(16);
clock.Restart();
long slow = 0;
while (clock.ElapsedMilliseconds < 3000)
    Rfc2898DeriveBytes.Pbkdf2($"guess{slow++}", salt, Iterations, HashAlgorithmName.SHA256, 32);
double slowPerSecond = slow / clock.Elapsed.TotalSeconds;

Console.WriteLine($"SHA-256:           {shaPerSecond,12:N0} guesses a second (one CPU core)");
Console.WriteLine($"PBKDF2, {Iterations:N0}: {slowPerSecond,12:N1} guesses a second");
Console.WriteLine($"10 million common passwords: {Describe(CommonPasswords / shaPerSecond)} against SHA-256, " +
                  $"{Describe(CommonPasswords / slowPerSecond)} against PBKDF2, for EACH stolen hash");

// 3. Storing a password: a new random salt every time, so equal passwords get different hashes.
string first = HashPassword("correct horse battery staple");
string second = HashPassword("correct horse battery staple");
Console.WriteLine();
Console.WriteLine(first);
Console.WriteLine(second);
Console.WriteLine($"Right password: {VerifyPassword("correct horse battery staple", first)}");
Console.WriteLine($"Wrong password: {VerifyPassword("correct horse battery stapler", first)}");

// Everything needed to check the password later, in one string: method, rounds, salt, hash.
static string HashPassword(string password)
{
    byte[] salt = RandomNumberGenerator.GetBytes(16);
    byte[] hash = Rfc2898DeriveBytes.Pbkdf2(password, salt, Iterations, HashAlgorithmName.SHA256, 32);
    return $"pbkdf2-sha256${Iterations}${Convert.ToBase64String(salt)}${Convert.ToBase64String(hash)}";
}

static bool VerifyPassword(string password, string stored)
{
    string[] parts = stored.Split('$');
    if (parts is not ["pbkdf2-sha256", var rounds, var salt, var hash]) return false;
    byte[] expected = Convert.FromBase64String(hash);
    // The stored round count, not today's: old hashes keep working after you raise it.
    byte[] actual = Rfc2898DeriveBytes.Pbkdf2(password, Convert.FromBase64String(salt), int.Parse(rounds),
                                              HashAlgorithmName.SHA256, expected.Length);
    return CryptographicOperations.FixedTimeEquals(actual, expected);
}

static string Describe(double seconds) =>
    seconds < 120 ? $"{seconds:N0} seconds"
    : seconds < 2 * 86400 ? $"{seconds / 3600:N1} hours"
    : $"{seconds / 86400:N0} days";
```

### Step 8: a parser that makes less garbage

First, a way to measure. `tools/parsebench.cs`:

```csharp
// Extra: how fast is AuthEvent.Parse, and how much memory does it allocate?
// Run with: dotnet run --file tools/parsebench.cs -- Sentinel/data/month.log
#:project ../Sentinel.Core/Sentinel.Core.csproj
#:property Configuration=Release
using System.Diagnostics;
using Sentinel;

string[] lines = File.ReadAllLines(args[0]);
foreach (string line in lines.AsSpan(0, Math.Min(lines.Length, 100_000)))   // warm up first
    AuthEvent.Parse(line);

for (int round = 1; round <= 5; round++)
{
    long allocatedBefore = GC.GetAllocatedBytesForCurrentThread();
    int collectionsBefore = GC.CollectionCount(0);
    var clock = Stopwatch.StartNew();
    int parsed = 0;
    foreach (string line in lines)
        if (AuthEvent.Parse(line) is ParseResult.Parsed) parsed++;
    clock.Stop();
    long allocated = GC.GetAllocatedBytesForCurrentThread() - allocatedBefore;
    Console.WriteLine($"Round {round}: {parsed:N0} events in {clock.Elapsed.TotalMilliseconds:N0} ms, " +
                      $"{allocated / lines.Length:N0} bytes allocated per line, {GC.CollectionCount(0) - collectionsBefore} garbage collections");
}
```

`#:project` lets a one-file program use a project, here `Sentinel.Core`. Run it on the month log from S14 before changing anything:

```text
$ dotnet run --file ../tools/parsebench.cs -- data/month.log
Round 1: 1,792,110 events in 1,507 ms, 856 bytes allocated per line, 11 garbage collections
Round 2: 1,792,110 events in 1,135 ms, 856 bytes allocated per line, 11 garbage collections
Round 3: 1,792,110 events in 1,062 ms, 856 bytes allocated per line, 12 garbage collections
Round 4: 1,792,110 events in 1,081 ms, 856 bytes allocated per line, 11 garbage collections
Round 5: 1,792,110 events in 1,158 ms, 856 bytes allocated per line, 11 garbage collections
```

Then replace `AuthEvent.Parse` and `EmptyToNull` in `Sentinel.Core/AuthEvent.cs`:

```csharp
    // Parses one portal line and says why when it can't. Never throws: bad lines are normal input.
    // Extra: rewritten with spans. The old version split the line into an array of strings, then
    // split each key=value into two more: about a dozen strings per line, all thrown away at once.
    // This one looks at the line through spans and only makes the strings the event keeps.
    public static ParseResult Parse(string? line)
    {
        if (string.IsNullOrWhiteSpace(line)) return new ParseResult.Ignored("blank line");
        if (line.StartsWith('#')) return new ParseResult.Ignored("comment");

        ReadOnlySpan<char> text = line;
        DateTimeOffset timestamp = default;
        AuthOutcome? outcome = null;
        string? user = null, method = null, userAgent = null, country = null;
        IPAddress? ip = null;
        int field = 0;
        ParseResult.Malformed? problem = null;   // the first problem; reported once we know there are enough fields

        // meaning: Split on a span gives Ranges (start..end positions), not strings. text[range]
        // is another view of the same characters.
        foreach (Range range in text.Split(' '))
        {
            ReadOnlySpan<char> part = text[range].Trim();
            if (part.IsEmpty) continue;              // two spaces in a row: skip the empty field
            if (problem is not null) { field++; continue; }   // already broken: only count what's left
            switch (field++)
            {
                case 0:
                    // InvariantCulture: parse the same way on every machine, whatever its regional settings.
                    if (!DateTimeOffset.TryParse(part, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out timestamp))
                        problem = new ParseResult.Malformed("bad timestamp", part.ToString());
                    break;
                case 1:
                    // meaning: a span can be matched against constant strings in a switch.
                    outcome = part switch
                    {
                        "OK" => AuthOutcome.Success,
                        "FAIL" => AuthOutcome.Failure,
                        _ => null
                    };
                    if (outcome is null) problem = new ParseResult.Malformed("unknown result", part.ToString());
                    break;
                default:
                    int equals = part.IndexOf('=');
                    if (equals < 0) continue;            // not a key=value: ignore it, don't fail the whole line
                    ReadOnlySpan<char> value = part[(equals + 1)..];
                    switch (part[..equals])
                    {
                        case "user": user = value.ToString(); break;
                        case "method": method = EmptyToNull(value); break;
                        case "ua": userAgent = EmptyToNull(value); break;
                        case "country":
                            // Only a real two-letter code counts. Anything else stays null: unknown, not wrong.
                            if (value is [var a, var b] && char.IsAsciiLetter(a) && char.IsAsciiLetter(b))
                                country = value.ToString().ToUpperInvariant();
                            break;
                        case "ip":
                            if (IPAddress.TryParse(value, out ip)) ip = ip.Normalized;
                            else problem = new ParseResult.Malformed("bad IP address", value.ToString());
                            break;
                    }
                    break;
            }
        }

        // The same order of checks as before: too few fields first, then the first bad field.
        if (field < 4) return new ParseResult.Malformed("too few fields", line);
        if (problem is not null) return problem;
        if (string.IsNullOrEmpty(user)) return new ParseResult.Malformed("no user");
        if (ip is null) return new ParseResult.Malformed("no IP address");

        var evt = new AuthEvent(timestamp, outcome!.Value, user, ip, method) { UserAgent = userAgent, Country = country };
        return new ParseResult.Parsed(evt);
    }

    // "method=" with nothing after it says no more than a missing method, so both become null.
    private static string? EmptyToNull(ReadOnlySpan<char> value) => value.IsEmpty ? null : value.ToString();
}
```

and measure again. `--no-cache` makes `dotnet run` rebuild the script and the project it uses:

```text
$ dotnet run --no-cache --file ../tools/parsebench.cs -- data/month.log
Round 1: 1,792,110 events in 1,783 ms, 216 bytes allocated per line, 4 garbage collections
Round 2: 1,792,110 events in 1,344 ms, 216 bytes allocated per line, 3 garbage collections
Round 3: 1,792,110 events in 1,067 ms, 216 bytes allocated per line, 3 garbage collections
Round 4: 1,792,110 events in 1,073 ms, 216 bytes allocated per line, 3 garbage collections
Round 5: 1,792,110 events in 822 ms, 216 bytes allocated per line, 3 garbage collections
```

## Run it

```text
$ dotnet run -- hash data/samples
49edbc58020507c6baa073ce58375bee76ac9266e80d0f00019d7a70f5a6a194  data/samples/downloads/chrome-update.js.sample
08f683ea0f311069d66022b779496896a98322333bdb310ddd24f8660a2ac17f  data/samples/downloads/notes.txt
7220bebb8f72758120a022395df78299413511b3ffb29f15199cd0721c4ef9b4  data/samples/invoice-0412.docm.sample
bed6b324f096b5e1788cfca06173eddb7ee85140660e588b92cf7d3b114828d4  data/samples/q4-report.pdf.sample

$ sha256sum data/samples/invoice-0412.docm.sample
7220bebb8f72758120a022395df78299413511b3ffb29f15199cd0721c4ef9b4  data/samples/invoice-0412.docm.sample

$ dotnet run -- ioc data/iocs.txt --files data/samples --logs data/month.log; echo "exit code $?"
IOC list: 3 file hashes, 3 addresses

  MATCH  data/samples/downloads/chrome-update.js.sample
         sha256 49edbc58020507c6baa073ce58375bee76ac9266e80d0f00019d7a70f5a6a194
         fake browser update, drops a password stealer
  MATCH  data/samples/invoice-0412.docm.sample
         sha256 7220bebb8f72758120a022395df78299413511b3ffb29f15199cd0721c4ef9b4
         invoice-0412.docm: macro dropper, phishing wave of 10 Dec
Files: 4 checked

  MATCH  198.51.100.40 (HIGH): 120 failed, 960 successful logins, 4 accounts
         2026-11-17 03:34 to 2026-12-16 23:54
         account takeovers at three credit unions
  MATCH  203.0.113.66 (HIGH): 30 failed, 780 successful logins, 6 accounts
         2026-11-17 00:00 to 2026-12-16 23:58
         password spraying, then logins with stolen passwords
  MATCH  192.0.2.250 (MEDIUM): 900 failed, 0 successful logins, 30 accounts
         2026-11-17 14:05 to 2026-12-16 14:05
         phishing kit host
Log month.log: 1,792,110 lines, 3 listed addresses seen
exit code 2

$ export SENTINEL_SIGNING_KEY=$(dotnet run --file ../tools/newkey.cs)

$ dotnet run -- scan data/auth.log > /dev/null

$ dotnet run -- sign alerts.json
Signed alerts.json: alerts.json.sig

$ cat alerts.json.sig
hmac-sha256 54e700507e616faf92287412f3286aafb3a915ed705b668b2a07e322bdb662d4

$ dotnet run -- verify alerts.json
alerts.json: signature OK

$ SENTINEL_SIGNING_KEY=$(dotnet run --file ../tools/newkey.cs) dotnet run -- verify alerts.json
alerts.json: does NOT match its signature. It changed after signing, or was signed with another key.

$ sed 's/"High"/"Low"/' alerts.json > edited.json && mv edited.json alerts.json

$ dotnet run -- verify alerts.json; echo "exit code $?"
alerts.json: does NOT match its signature. It changed after signing, or was signed with another key.
exit code 1
```

On a Mac without `sha256sum`, `shasum -a 256` prints the same. The IOC check found both bad files, whatever they were called and wherever they were, and the three listed addresses in the month log. Two of them **logged in successfully**, hundreds of times, on several accounts: that's the line to act on first. The exit code is 2, so a scheduled job can tell "found something" from "all clear".

The signature verified with the right key, failed with another key, and failed after one word in the report changed.

The password script:

```text
$ dotnet run --file ../tools/passwords.cs
SHA-256:              1,447,341 guesses a second (one CPU core)
PBKDF2, 600,000:          6.6 guesses a second
10 million common passwords: 7 seconds against SHA-256, 18 days against PBKDF2, for EACH stolen hash

pbkdf2-sha256$600000$uF4aX2OIiJdrKRmYCpyy/A==$+b22h+bRG7nOVxHPre1zBEE5Ah4TVE2SbU+1ynHGz/I=
pbkdf2-sha256$600000$OfdTUHz099nFE6EQVlLlUg==$T9HYb/jpNsdXeP5NDgYqpwOqRAelkdXPKWBqwly5sFc=
Right password: True
Wrong password: False
```

And the parser: the same 1,792,110 events, **856 bytes allocated per line before and 216 after**, about 11 garbage collections per pass down to 3. The time hardly moved (both vary by a few hundred milliseconds from run to run on a busy machine). Every scan and report of every sample log, including the reasons for each quarantined line, is identical with the new parser, and the golden tests from S18 still pass.

## How it works

### Hashes

A cryptographic hash such as **SHA-256** turns any amount of data into 32 bytes, with three properties: the same input always gives the same hash; a tiny change gives a completely different one; and nobody can find another input with the same hash, or work back from a hash to the input. That makes a hash a **name for content**. Malware is renamed constantly (`invoice.docm`, `Invoice_0412.docm`, `scan.docm`); its bytes, and so its hash, stay the same until the attacker changes them. That's also the limit of hash IOCs: change one byte and the hash no longer matches, which is why feeds include addresses, domains and behaviors too.

`SHA256.HashDataAsync(stream)` reads the file in blocks, so a large file costs time, not memory. `Convert.ToHexStringLower` gives the lowercase hex everyone else uses; the IOC list compares ignoring case anyway, since feeds aren't consistent.

### HMAC: a hash only the key holder can make

A SHA-256 next to a report proves nothing: whoever changes the report recomputes the hash. An **HMAC** mixes a secret key into the hash, so only someone with the key can make one that matches. `verify` recomputes it and compares in constant time, as API keys are (S21).

What an HMAC doesn't give: anyone who can verify can also sign, since both need the same key. When the people checking reports shouldn't be able to make them (auditors, another company), use a **digital signature** instead: `ECDsa` signs with a private key and anyone verifies with the public one.

### Passwords need a slow hash

SHA-256 is designed to be fast: 1.4 million guesses a second on one core here, billions on a graphics card. People choose passwords from a small, well-known set, so a stolen table of SHA-256 password hashes falls in seconds per hash. **PBKDF2** runs HMAC-SHA256 600,000 times: still fast enough for one login (about 0.15 s), but every guess costs the attacker the same. The **salt** (random, stored with the hash) makes equal passwords hash differently, so each one must be attacked separately. Storing the method and round count in the string lets you raise the rounds later without breaking old hashes.

PBKDF2 is in .NET and accepted by NIST. **Argon2id** is the better choice when you can add a library, because it also needs a lot of memory per guess, which graphics cards don't have. Either way: never SHA-256 alone, never without a salt, and never your own scheme.

### Spans

A `ReadOnlySpan<char>` is a view of characters that already exist: a string, part of one, an array, a stack buffer. Slicing it (`line[(equals + 1)..]`), trimming it and splitting it (`text.Split(' ')` gives positions, not strings) create nothing new. Most .NET parsing methods (`DateTimeOffset.TryParse`, `IPAddress.TryParse`, `int.Parse`) accept spans, so the only strings the new parser creates are the ones the event keeps: the user name, the method. Spans can't be stored in fields or used across `await`, because they may point into memory that won't last, and the compiler enforces it.

Fewer allocations means less work for the garbage collector: 3 collections instead of 11 for the month log, which matters most in a long-running service like S20's, where every pause counts. The time didn't change much because most of it is spent where both versions are the same: parsing the timestamp and the address. Measuring tells you what you actually gained; guessing would have promised more.

> [!PITFALL]
> **"Hashing" a secret that's easy to guess.** Hashing customer numbers, phone numbers or user names to "anonymize" them doesn't: there are only so many, and an attacker hashes them all. A user ID like `c2007` has 10,000 possibilities; SHA-256 tries them all in a few milliseconds. Use an HMAC with a secret key, or don't keep the value.

> [!PITFALL]
> **A stale build of a one-file program.** `dotnet run --file` caches its build. In this version of the SDK, changing a project that the file uses with `#:project` doesn't always trigger a rebuild, so the "after" measurement can silently run the old code. `--no-cache` forces a fresh build.

> [!NOTE]
> MD5 and SHA-1 still appear in older feeds. Both are broken for security (people can make two different files with the same hash), but feeds use them to identify known files, where they still work. Prefer SHA-256 lists, and treat an MD5 match as a lead, not proof.

> [!INTERVIEW]
> "How should passwords be stored?" With a slow, salted password hashing function (Argon2id, scrypt, bcrypt, or PBKDF2 with a high iteration count) and a random salt per password, stored with the parameters so they can be raised later; compared in constant time; never encrypted (which can be reversed) and never a plain fast hash like SHA-256.

> [!CHALLENGE]
> 1. S22 promised tools for a tamper-evident log. Make `scan --chain` protect the `--high-alerts` file with a hash chain: each line ends with an HMAC of the line and the HMAC of the line before it. Add `sentinel verify-chain <file>` to name the first line where the chain breaks.
> 2. Think about it: Sentinel's service stores its API keys as they are (S21). Should it store a PBKDF2 hash of each key instead, like a password? What about a SHA-256?

> [!CHECK]
> - Why does a threat feed list hashes rather than file names, and what's the limit of that?
> - What does an HMAC prove that a plain SHA-256 can't, and what doesn't it prove?
> - Why is SHA-256 the wrong way to store passwords, and what does the salt add?
> - What did the span parser gain, and why didn't it get much faster?

## Solution: a hash chain, and how to store API keys

Try the challenge before reading this.

**1.** `Sentinel.Core/ChainedFileAlertSink.cs`:

```csharp
using System.Security.Cryptography;
using System.Text;

namespace Sentinel;

// Challenge 1: the HIGH alert evidence file (S7) with a hash chain. Every line ends with an HMAC
// of the line and of the HMAC before it, so each entry vouches for everything before it:
//   2026-...\tHigh\tPossible account takeover\tmlopez, ...\t<hmac>
// Change, delete or insert a line and every HMAC from there on is wrong. Without the key, nobody
// can compute new ones to cover it up.
public sealed class ChainedFileAlertSink(string path, byte[] key) : IAlertSink
{
    // What the first line chains to.
    public static readonly string Start = new('0', 64);

    private readonly List<string> _lines = [];

    public void Write(Alert alert) => _lines.Add(FileAlertSink.Format(alert));

    public void Flush()
    {
        if (_lines.Count == 0) return;
        string previous = LastHmac(path);
        using StreamWriter writer = File.AppendText(path);
        foreach (string line in _lines)
        {
            previous = Hmac(key, previous, line);
            writer.WriteLine($"{line}\t{previous}");
        }
        _lines.Clear();
    }

    public static string Hmac(byte[] key, string previous, string line) =>
        Convert.ToHexStringLower(HMACSHA256.HashData(key, Encoding.UTF8.GetBytes($"{previous}\n{line}")));

    // The number of entries, and the first line whose HMAC is wrong (null if the chain holds).
    public static (int Entries, int? FirstBroken) Verify(string path, byte[] key)
    {
        string previous = Start;
        int number = 0;
        foreach (string entry in File.ReadLines(path))
        {
            number++;
            int tab = entry.LastIndexOf('\t');
            if (tab < 0) return (number, number);
            string line = entry[..tab];
            byte[] expected = Encoding.ASCII.GetBytes(Hmac(key, previous, line));
            if (!CryptographicOperations.FixedTimeEquals(expected, Encoding.ASCII.GetBytes(entry[(tab + 1)..])))
                return (number, number);
            previous = entry[(tab + 1)..];
        }
        return (number, null);
    }

    private static string LastHmac(string path)
    {
        string? last = File.Exists(path) ? File.ReadLines(path).LastOrDefault(l => l.Length > 0) : null;
        return last is null ? Start : last[(last.LastIndexOf('\t') + 1)..];
    }
}
```

Both evidence files share one format. In `FileAlertSink.cs`:

```csharp
    public void Write(Alert alert) => _lines.Add(Format(alert));

    // Challenge 1 (extra): shared with ChainedFileAlertSink, so both files have the same columns.
    public static string Format(Alert alert) => $"{alert.At:O}\t{alert.Severity}\t{alert.Title}\t{alert.Detail}";
```

`AlertOutput` takes the key and picks the sink:

```csharp
    public AlertOutput(AlertDeduplicator dedup, SentinelConfig config, FileInfo? highAlertFile, byte[]? chainKey = null)
    {
        if (highAlertFile is not null)
            _sinks.Add(new SeverityFilterSink(
                chainKey is null
                    ? new FileAlertSink(highAlertFile.FullName)
                    : new ChainedFileAlertSink(highAlertFile.FullName, chainKey),   // challenge 1 (extra)
                Severity.High));
```

In `ScanCommand.cs`, the option (added to the command's list too):

```csharp
    // Challenge 1 (extra): a hash chain on the --high-alerts file.
    private static readonly Option<bool> Chain = new("--chain")
    {
        Description = $"Protect the --high-alerts file with a hash chain (key from {ReportSigner.KeyVariable})",
    };
```

and in `ScanOne`, before the output is made:

```csharp
        byte[]? chainKey = null;
        if (parsed.GetValue(Chain))
        {
            List<string> problems = [];
            if (parsed.GetValue(HighAlerts) is null) problems.Add("--chain needs --high-alerts: it protects that file.");
            else chainKey = ReportSigner.KeyFromEnvironment(problems);
            if (problems.Count > 0)
            {
                problems.ForEach(Console.Error.WriteLine);
                return 1;
            }
        }
        var output = new AlertOutput(detection.Dedup, config, parsed.GetValue(HighAlerts), chainKey);
```

`verify-chain`, in `SignCommands.cs` and added to `Program.cs` as `SignCommands.VerifyChain()`:

```csharp
    // Challenge 1: sentinel verify-chain <file>.
    public static Command VerifyChain()
    {
        var file = new Argument<FileInfo>("file") { Description = "A --high-alerts file written with --chain" }.AcceptExistingOnly();
        var command = new Command("verify-chain", "Check the hash chain of a HIGH alerts file.") { file };
        command.SetAction(parsed =>
        {
            List<string> problems = [];
            if (ReportSigner.KeyFromEnvironment(problems) is not { } key)
            {
                problems.ForEach(Console.Error.WriteLine);
                return 1;
            }
            FileInfo evidence = parsed.GetRequiredValue(file);
            (int entries, int? broken) = ChainedFileAlertSink.Verify(evidence.FullName, key);
            if (broken is null)
            {
                Console.WriteLine($"{evidence.Name}: {entries} entries, chain intact");
                return 0;
            }
            Console.WriteLine($"{evidence.Name}: the chain breaks at line {broken}. That line, or one before it, was changed, added or removed.");
            return 1;
        });
        return command;
    }
```

With the key from before still set, two scans append to one evidence file; then someone changes the address in the first alert, to point at an innocent network:

```text
$ dotnet run -- scan data/auth.log --high-alerts high.txt --chain > /dev/null

$ dotnet run -- scan data/ssh.log --high-alerts high.txt --chain > /dev/null

$ cut -f 4,5 high.txt
jsmith, 5 failures then success from 203.0.113.45 (NL)	cb78f3f706031361015e4342382a30b16c65816aa5abde93652f7e1cc84e883b
deploy, 5 failures then success from 198.51.100.66 (US)	6a9ba00c48d584f1c6ebcfe32f317ac9be41a0f1049528da5133cf92f9ab84b5

$ dotnet run -- verify-chain high.txt
high.txt: 2 entries, chain intact

$ sed 's/203.0.113.45/192.0.2.1/' high.txt > edited.txt && mv edited.txt high.txt

$ dotnet run -- verify-chain high.txt; echo "exit code $?"
high.txt: the chain breaks at line 1. That line, or one before it, was changed, added or removed.
exit code 1

$ dotnet run -- scan data/auth.log --chain > /dev/null
--chain needs --high-alerts: it protects that file.
```

`Sentinel.Tests/ChainTests.cs` checks an untouched file, a changed line, a deleted first line and the wrong key (93 tests pass). One thing a chain can't see: lines removed from the **end**, since what's left is still a valid chain. Ship the latest HMAC somewhere else every so often (a ticket, an email, the central log store) and the end is pinned down too.

**2.** No PBKDF2: its slowness protects secrets people choose, which are guessable. An API key is 256 random bits; no amount of guessing finds it. Making every request run 600,000 HMACs would cost 0.15 s of CPU per call, and turn the API into a denial-of-service target. A **SHA-256** of each key is worth doing, though: the configuration and secrets then hold only hashes, so a leaked backup or secrets file doesn't give working keys. The handler hashes the presented key once and compares hashes in constant time.

## Checkpoint

The extra is done: Sentinel hashes files and checks them and its logs against an IOC list, signs its reports with an HMAC so changes show, keeps a hash-chained evidence file, parses with a quarter of the allocations, and you know why passwords get PBKDF2 or Argon2 and never a plain SHA-256. Sentinel has come from reading a log line in S1 to a secured, tested, containerized service with a runbook. Next: [**Extra: A live dashboard**](/tracks/sentinel/s26-live-dashboard), a page that shows its alerts as they happen. For more on hashing, the Python security toolkit lab hashes, decodes and checks data with Python's standard library.

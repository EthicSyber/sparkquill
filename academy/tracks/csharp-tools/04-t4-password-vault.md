---
title: "T4: Keep your passwords in a vault"
group: "Part 2: Tools that keep and connect"
summary: An encrypted password file that notices every changed byte, with a key made slowly on purpose, and saving that can't lose the old file.
---
## Why

Passwords in a text file are readable by every program you run, and by whoever finds the laptop. You need a file that's useless without its password.

> [!WARNING]
> This lesson teaches how such a file works, with the building blocks that .NET offers. For the passwords that matter most, use a well-known password manager that experts have examined. "I made it myself and it looks scrambled" isn't a proof.

## First, the obvious way

Encrypt the file with a key made from the password. Two parts of that sentence hide a trap.

**"A key made from the password."** The obvious way is one SHA-256 hash of it. But hashes are built to be fast, and that also helps the thief, who tries one password after another:

```text
SHA-256: 1,730,770 a second
PBKDF2, 600,000 rounds: 138 ms each
```

That's one core of an ordinary computer. A graphics card does billions of SHA-256 hashes a second. With PBKDF2, which repeats the work 600,000 times, the same core manages only 7 guesses a second. You wait 0.14 seconds once. The thief waits that long for *every* guess.

**"Encrypt the file."** Encryption hides the content. By itself, it doesn't notice when somebody *changes* it. With some older methods, a stranger can turn a certain letter into another without knowing the key. You want **authenticated** encryption: if a single bit has changed, nothing is opened.

## Pseudocode

To save:

- Make a random salt and a random nonce.
- Make the key from the password and the salt, slowly.
- Turn the entries into JSON, and encrypt it with AES-GCM. That also gives a tag.
- Write the header, the tag and the encrypted bytes to a new file. Then move it over the old one.

To open:

- Check that it's a vault, and that the header makes sense.
- Make the key again, from the password and the salt in the file.
- Decrypt. If the tag doesn't fit, say so, and give back nothing.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Vault && cd Vault
$ dotnet new sln -n Vault
$ dotnet new console -n Vault
$ dotnet new xunit -n Vault.Tests
$ dotnet sln add Vault Vault.Tests
$ dotnet add Vault.Tests reference Vault
```

In `Vault/Vault.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>vault</AssemblyName>
```

Delete `UnitTest1.cs`.

### Step 2: `Vault/VaultFile.cs`

```csharp
using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Vault;

public sealed class VaultException(string message) : Exception(message);

// Entries in a file that nobody can read or change without the password.
//
// The file:  "VLT1" | iterations (4 bytes) | salt (16) | nonce (12) | tag (16) | encrypted JSON
//            '------------------ the header, in the open but protected ------'
public static class VaultFile
{
    public const int Iterations = 600_000;
    private const int MaxIterations = 10_000_000;
    private const int SaltSize = 16, NonceSize = 12, TagSize = 16, KeySize = 32;
    private const int HeaderSize = 4 + 4 + SaltSize + NonceSize;
    private static readonly byte[] s_magic = "VLT1"u8.ToArray();

    public static byte[] Seal(IReadOnlyDictionary<string, string> entries, string password, int iterations = Iterations)
    {
        byte[] file = new byte[HeaderSize];
        s_magic.CopyTo(file, 0);
        BinaryPrimitives.WriteInt32BigEndian(file.AsSpan(4), iterations);
        RandomNumberGenerator.Fill(file.AsSpan(8, SaltSize + NonceSize));    // new ones every time it's saved

        byte[] plain = JsonSerializer.SerializeToUtf8Bytes(new SortedDictionary<string, string>(entries.ToDictionary(), StringComparer.Ordinal));
        byte[] encrypted = new byte[plain.Length], tag = new byte[TagSize];
        byte[] key = DeriveKey(password, file);
        try
        {
            using var aes = new AesGcm(key, TagSize);
            aes.Encrypt(Nonce(file), plain, encrypted, tag, associatedData: file);
        }
        finally
        {
            CryptographicOperations.ZeroMemory(key);
            CryptographicOperations.ZeroMemory(plain);
        }
        return [.. file, .. tag, .. encrypted];
    }

    public static Dictionary<string, string> Open(byte[] file, string password)
    {
        if (file.Length < HeaderSize + TagSize || !file.AsSpan(0, 4).SequenceEqual(s_magic)) throw new VaultException("This isn't a vault file.");
        // Someone could write 2 billion here, to keep us busy for minutes.
        if (BinaryPrimitives.ReadInt32BigEndian(file.AsSpan(4)) is < 1 or > MaxIterations) throw new VaultException("The vault file is damaged.");

        byte[] header = file[..HeaderSize];
        byte[] plain = new byte[file.Length - HeaderSize - TagSize];
        byte[] key = DeriveKey(password, header);
        try
        {
            using var aes = new AesGcm(key, TagSize);
            aes.Decrypt(Nonce(header), file.AsSpan(HeaderSize + TagSize), file.AsSpan(HeaderSize, TagSize), plain, associatedData: header);
            return JsonSerializer.Deserialize<Dictionary<string, string>>(plain) ?? [];
        }
        catch (AuthenticationTagMismatchException)
        {
            throw new VaultException("Wrong password, or the file has been changed.");    // there's no way to know which
        }
        finally
        {
            CryptographicOperations.ZeroMemory(key);
            CryptographicOperations.ZeroMemory(plain);
        }
    }

    private static ReadOnlySpan<byte> Nonce(byte[] header) => header.AsSpan(8 + SaltSize, NonceSize);

    // Slow on purpose: it makes every guess at the password slow too.
    private static byte[] DeriveKey(string password, byte[] header) => Rfc2898DeriveBytes.Pbkdf2(
        Encoding.UTF8.GetBytes(password.Normalize()),
        header.AsSpan(8, SaltSize),
        BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(4)),
        HashAlgorithmName.SHA256,
        KeySize);
}
```

### Step 3: `Vault/Passwords.cs`

```csharp
using System.Security.Cryptography;
using System.Text;

namespace Vault;

public static class Passwords
{
    // Without l, I, 1, O and 0: sooner or later someone has to type one of these from a screen.
    private const string Characters = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789-_.!";

    public static string Generate(int length = 20) => RandomNumberGenerator.GetString(Characters, length);

    // Reads a password without showing it.
    public static string Ask(string question)
    {
        if (Console.IsInputRedirected) return Console.ReadLine() ?? "";    // from a script or a test
        Console.Error.Write(question);
        var password = new StringBuilder();
        while (true)
        {
            ConsoleKeyInfo key = Console.ReadKey(intercept: true);
            if (key.Key == ConsoleKey.Enter) break;
            if (key.Key == ConsoleKey.Backspace) password.Length = Math.Max(0, password.Length - 1);
            else if (!char.IsControl(key.KeyChar)) password.Append(key.KeyChar);
        }
        Console.Error.WriteLine();
        return password.ToString();
    }
}
```

### Step 4: `Vault/Program.cs`

```csharp
using Vault;

const string Usage = """
    vault list               the names in the vault
    vault get NAME           show one entry
    vault add NAME           make a new password and keep it
    vault set NAME           keep something you type
    vault remove NAME
    """;

string path = Environment.GetEnvironmentVariable("VAULT_FILE")
    ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".vault");
try
{
    switch (args)
    {
        case ["list"]:
            foreach (string name in Open().Entries.Keys.Order(StringComparer.Ordinal)) Console.WriteLine(name);
            return 0;
        case ["get", string name]:
            Console.WriteLine(Open().Entries.GetValueOrDefault(name) ?? throw new VaultException($"There's no '{name}' in the vault."));
            return 0;
        case ["add", string name]:
            Change(entries => entries.TryAdd(name, Passwords.Generate()) ? $"Made a password for {name}." : throw new VaultException($"'{name}' is already there. Remove it first."));
            return 0;
        case ["set", string name]:
            Change(entries =>
            {
                entries[name] = Passwords.Ask($"What to keep as {name}: ");
                return $"Kept {name}.";
            });
            return 0;
        case ["remove", string name]:
            Change(entries => entries.Remove(name) ? $"Removed {name}." : throw new VaultException($"There's no '{name}' in the vault."));
            return 0;
        default:
            Console.Error.WriteLine(Usage);
            return 2;
    }
}
catch (Exception problem) when (problem is VaultException or IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine(problem.Message);
    return 1;
}

(Dictionary<string, string> Entries, string Password) Open()
{
    if (!File.Exists(path)) throw new VaultException($"There's no vault at {path} yet. 'vault add NAME' makes one.");
    string password = Passwords.Ask("Password: ");
    return (VaultFile.Open(File.ReadAllBytes(path), password), password);
}

void Change(Func<Dictionary<string, string>, string> change)
{
    (Dictionary<string, string> entries, string password) = File.Exists(path) ? Open() : ([], AskNew());
    string done = change(entries);
    Save(VaultFile.Seal(entries, password));
    Console.WriteLine(done);
}

static string AskNew()
{
    string password = Passwords.Ask("Choose a password for the new vault: ");
    if (password.Length < 12) throw new VaultException("Take at least 12 characters. Four or five random words are good, and easy to remember.");
    if (Passwords.Ask("Once more: ") != password) throw new VaultException("Those weren't the same.");
    return password;
}

// A new file that only you may read, then moved over the old one.
void Save(byte[] content)
{
    string temporary = path + ".new";
    File.Delete(temporary);
    var options = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
    if (!OperatingSystem.IsWindows()) options.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
    using (var stream = new FileStream(temporary, options))
    {
        stream.Write(content);
        stream.Flush(flushToDisk: true);
    }
    File.Move(temporary, path, overwrite: true);
}
```

### Step 5: `Vault.Tests/VaultFileTests.cs`

```csharp
using System.Buffers.Binary;
using System.Text;

namespace Vault.Tests;

public class VaultFileTests
{
    private const int Quick = 1_000;    // so that the tests don't take minutes
    private static readonly Dictionary<string, string> s_entries = new() { ["mail"] = "correct horse", ["bank"] = "päss — wörd" };

    [Fact]
    public void What_goes_in_comes_out()
    {
        byte[] file = VaultFile.Seal(s_entries, "a good password", Quick);

        Assert.Equal(s_entries, VaultFile.Open(file, "a good password"));
        Assert.DoesNotContain("mail", Encoding.Latin1.GetString(file));
    }

    [Fact]
    public void The_wrong_password_opens_nothing()
    {
        byte[] file = VaultFile.Seal(s_entries, "a good password", Quick);

        var problem = Assert.Throws<VaultException>(() => VaultFile.Open(file, "A good password"));

        Assert.Equal("Wrong password, or the file has been changed.", problem.Message);
    }

    [Fact]
    public void A_change_to_any_byte_is_noticed()
    {
        byte[] file = VaultFile.Seal(s_entries, "a good password", Quick);
        for (int i = 0; i < file.Length; i++)
        {
            if (i is >= 4 and < 7) continue;    // the high bytes of the iterations: refused, or too slow to try here
            byte[] changed = [.. file];
            changed[i] ^= 1;
            Assert.Throws<VaultException>(() => VaultFile.Open(changed, "a good password"));
        }
    }

    [Fact]
    public void A_file_that_was_cut_off_is_refused()
    {
        byte[] file = VaultFile.Seal(s_entries, "a good password", Quick);
        for (int length = 0; length < file.Length; length++)
            Assert.Throws<VaultException>(() => VaultFile.Open(file[..length], "a good password"));
    }

    [Fact]
    public void Nobody_can_make_us_count_for_minutes()
    {
        byte[] file = VaultFile.Seal(s_entries, "a good password", Quick);
        BinaryPrimitives.WriteInt32BigEndian(file.AsSpan(4), int.MaxValue);

        Assert.Equal("The vault file is damaged.", Assert.Throws<VaultException>(() => VaultFile.Open(file, "a good password")).Message);
    }

    [Fact]
    public void Saving_twice_never_gives_the_same_file()
    {
        Assert.NotEqual(VaultFile.Seal(s_entries, "x", Quick), VaultFile.Seal(s_entries, "x", Quick));
    }

    [Fact]
    public void Generated_passwords_are_long_and_never_repeat()
    {
        HashSet<string> passwords = [.. Enumerable.Range(0, 1_000).Select(_ => Passwords.Generate())];

        Assert.Equal(1_000, passwords.Count);
        Assert.All(passwords, password => Assert.Equal(20, password.Length));
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:     7, Skipped:     0, Total:     7
```

### Step 6: use it

`VAULT_FILE` lets you play with a second vault, without touching the real one:

```console
$ export VAULT_FILE=/tmp/try.vault
$ dotnet run --project Vault -- add mail
Choose a password for the new vault:
Once more:
Made a password for mail.
$ dotnet run --project Vault -- get mail
Password:
Wrong password, or the file has been changed.
```

What you type isn't shown. Here's the whole file, as bytes:

```text
0000000 56 4c 54 31 00 09 27 c0 a3 13 21 fa 11 63 81 c2  >VLT1..'...!..c..<
0000016 ae 6b 17 b5 1a d4 e2 c5 48 d5 b9 ca 4f d6 4c 30  >.k......H...O.L0<
0000032 1f c7 12 fc 6d 74 fb 4f 05 c0 23 49 fb 67 8c 43  >....mt.O..#I.g.C<
0000048 2e 03 0e fb 12 20 b2 24 b0 e8 c3 6e 7f e1 1d c2  >..... .$...n....<
0000064 c4 ce 25 57 3b 4d c9 3f b3 61 2b be 2c 06 ed 68  >..%W;M.?.a+.,..h<
0000080 8b 96 b4                                         >...<
```

`VLT1` says what it is. `00 09 27 c0` is 600,000. The rest looks like noise, and even the word "mail" can't be seen.

## How it works

### The pieces of the header

| Piece | What it's for | Secret? |
|---|---|---|
| `VLT1` | tells the format, and leaves room for a `VLT2` | no |
| iterations | how slowly the key was made, so it can go up later | no |
| salt | makes the same password give a different key in each file | no |
| nonce | makes the same content look different each time | no |
| tag | proves that nothing was changed | no |

Only the password is secret. A good design still holds when the attacker has read all of your source code.

Without a salt, a thief could work out the keys for a million common passwords once, and try them on every vault in the world.

> [!PITFALL]
> With AES-GCM, **never use the same nonce twice with the same key**. Someone who has both files could work out parts of the content, and forge new ones. Here the salt and the nonce are new at every save, so the key changes too.

### Protected, but in the open

The header can't be encrypted, because you need it to decrypt. But it can be covered by the tag. That's `associatedData`. The test changes one bit in each byte, header included, and every time the vault refuses to open.

### Wrong password, or changed file?

There's no way to tell, and the message says so honestly. In both cases the tag doesn't fit. If a program can tell the two apart, it often gives an attacker a hint.

### Numbers from a stranger

The number of iterations comes from the file, and so perhaps from someone who wants to annoy you. With 2 billion, your computer would be busy for minutes. **Check numbers from outside before you use them**, even in a file that you wrote yourself.

600,000 rounds is what OWASP recommends for PBKDF2 with SHA-256. OWASP prefers Argon2id, which also needs a lot of memory for each guess. .NET doesn't have it built in.

### Saving without losing

If the program wrote straight into the old file and the power went out, both versions would be gone. So `Save` writes a new file, makes sure it's really on the disk, and then moves it over the old one. There's a complete vault at every moment.

On macOS and Linux, the new file gets the right "only the owner may read and write" when it's made, not afterwards.

`ZeroMemory` wipes the key and the plain text from memory after use. It's a small help only: the `string` with your password stays in memory until .NET clears it up.

## Challenge

> [!CHALLENGE]
> Add `vault password`, which gives the vault a new password. Think about the order: what must have worked before the old file is replaced?

> [!CHECK]
> 1. Why should making the key be slow?
> 2. The salt is in the file for everyone to read. Why does it still help?
> 3. What does the tag protect, besides the encrypted entries?
> 4. Why is the vault written to a new file first?

## Solution: a new password

```csharp
case ["password"]:
    Dictionary<string, string> kept = Open().Entries;
    Save(VaultFile.Seal(kept, AskNew()));
    Console.WriteLine("The vault has a new password.");
    return 0;
```

That's nearly all. Opening comes first, so you need the old password. `AskNew` throws if the two new ones differ, and then nothing has been saved yet. `Seal` makes a new salt, and `Save` replaces the file in one step. Add a line to `Usage`, too.

There's a bonus: `Seal` always uses the current `Iterations`. If you raise that number one day, each vault is upgraded the next time it's saved.

An old copy in a backup still opens with the old password. If that password has leaked, change the passwords *inside* the vault too.

## Self-check answers

1. It makes every guess just as slow, and an attacker needs millions of guesses.
2. The work can't be done once for all vaults. Each file has to be attacked on its own.
3. The header: the format, the iterations, the salt and the nonce.
4. If something goes wrong halfway, the old file is still complete.

## Checkpoint

- [ ] `dotnet test` passes.
- [ ] You've made a vault, added an entry, and got it back.
- [ ] You've changed one byte of a test vault with an editor, and it no longer opens.
- [ ] You can say what each piece of the header is for.

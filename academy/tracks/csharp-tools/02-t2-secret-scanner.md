---
title: "T2: Stop passwords before they reach Git"
group: "Part 1: Tools that look things over"
summary: A secret scanner that Git runs before every commit, with rules that find real keys and leave ordinary code alone.
---
## Why

You put an API key in the code "for a minute", to try something. Then you commit. Now it's in the history. Deleting the line in the next commit doesn't help: everyone with a copy of the repository can look at the old version. The only cure is to make a new key.

It's much easier to stop it one second earlier. Git can run a program before each commit, and if that program says no, there's no commit.

## First, the obvious way

Search for the suspicious words. In the repository of this website, that looks like this:

```console
$ git grep -iE 'password|passwd|secret|token|api_?key' | wc -l
4010
```

4,010 lines, and the ones that matter would drown in there. They're lessons about passwords, variables called `token`, and so on. A tool that shouts 4,010 times for nothing gets switched off on the first day.

False alarms aren't just annoying. **They decide whether the tool is used at all.** So the question isn't only "does it find secrets?", but also "does it keep quiet about everything else?"

Three ideas help:

1. **Look only at what's new**: the lines this commit adds.
2. **Many keys have a shape.** Keys for Amazon's cloud start with `AKIA` or `ASIA`, for example, and then have 16 capitals and digits.
3. **Real secrets look random.** `password = "changeme"` is surely not a key. `x7Kp2mQz9rTbW4` is.

## Pseudocode

- Ask Git for the lines that are about to be added.
- For each line, try the rules one after the other.
- If a rule matches: is the value random enough? Does it only *point* to a secret, like `${DB_PASSWORD}`? Then it's fine.
- Report the file, the line and the rule. Never print the secret.
- Exit with 1 if there was something. Git then stops the commit.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Leakcheck && cd Leakcheck
$ dotnet new sln -n Leakcheck
$ dotnet new console -n Leakcheck
$ dotnet new xunit -n Leakcheck.Tests
$ dotnet sln add Leakcheck Leakcheck.Tests
$ dotnet add Leakcheck.Tests reference Leakcheck
```

In `Leakcheck/Leakcheck.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>leakcheck</AssemblyName>
```

Delete `UnitTest1.cs`.

### Step 2: `Leakcheck/Rules.cs`

```csharp
using System.Text.RegularExpressions;

namespace Leakcheck;

public sealed record Rule(string Name, Regex Pattern, double MinEntropy = 0);

public static partial class Rules
{
    // meaning: GeneratedRegex = the compiler writes the matching code, instead of the program doing it at every start.
    [GeneratedRegex(@"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----")]
    private static partial Regex PrivateKey();

    [GeneratedRegex(@"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")]
    private static partial Regex AwsKey();

    [GeneratedRegex(@"\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{60,})\b")]
    private static partial Regex GitHubToken();

    [GeneratedRegex(@"\b[a-z][a-z0-9+.-]*://[^\s:/@]+:(?<secret>[^\s:/@]{4,})@", RegexOptions.IgnoreCase)]
    private static partial Regex PasswordInAddress();

    // password = "...", "apiKey": "...", AUTH_TOKEN=...
    [GeneratedRegex(@"(?:password|passwd|secret|token|api_?key|access_?key)[""']?\s*[:=]\s*[""']?(?<secret>[^\s""',;]{8,})", RegexOptions.IgnoreCase)]
    private static partial Regex Assignment();

    public static IReadOnlyList<Rule> All { get; } =
    [
        new("private key", PrivateKey()),
        new("AWS access key", AwsKey()),
        new("GitHub token", GitHubToken()),
        new("password in an address", PasswordInAddress(), MinEntropy: 2.5),
        new("secret in the code", Assignment(), MinEntropy: 3.0),
    ];
}
```

### Step 3: `Leakcheck/GitDiff.cs`

This part runs Git, and reads its answer. With `-U0`, Git shows only the changed lines:

```diff
--- src/a.cs
+++ src/a.cs
@@ -3 +3,2 @@ class A
-old
+new
+newer
```

The line with `@@` says: one line at line 3 of the old file became two lines from line 3 of the new one.

```csharp
using System.Diagnostics;
using System.Globalization;

namespace Leakcheck;

public sealed record AddedLine(string File, int Number, string Text);

public static class GitDiff
{
    // What `git commit` would add right now. -U0 leaves out the unchanged lines around each change.
    public static async Task<string> StagedAsync()
    {
        var start = new ProcessStartInfo("git")
        {
            // One by one, not as one string: nothing needs quotes, and nothing can sneak in.
            ArgumentList = { "-c", "core.quotePath=false", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--no-prefix", "--diff-filter=d" },
            RedirectStandardOutput = true,
            RedirectStandardError = true,
        };
        using Process git = Process.Start(start) ?? throw new InvalidOperationException("git didn't start.");
        // Read both at the same time. If one fills up while we wait for the other, git waits for us, for ever.
        Task<string> output = git.StandardOutput.ReadToEndAsync(), errors = git.StandardError.ReadToEndAsync();
        await git.WaitForExitAsync();
        if (git.ExitCode != 0) throw new InvalidOperationException($"git diff failed: {(await errors).Split('\n')[0]}");
        return await output;
    }

    public static IEnumerable<AddedLine> Parse(string diff)
    {
        string file = "";
        int number = 0, oldLeft = 0, newLeft = 0;    // lines still to come in this block
        foreach (string line in diff.Split('\n'))
        {
            if (newLeft > 0 && line.StartsWith('+'))
            {
                yield return new AddedLine(file, number++, line[1..].TrimEnd('\r'));
                newLeft--;
            }
            else if (oldLeft > 0 && line.StartsWith('-'))
            {
                oldLeft--;
            }
            else if (line.StartsWith("+++ ", StringComparison.Ordinal))
            {
                file = line[4..].TrimEnd('\t');
            }
            else if (line.StartsWith("@@ ", StringComparison.Ordinal))    // @@ -12,0 +13,2 @@
            {
                string[] parts = line.Split(' ');
                (_, oldLeft) = Range(parts[1]);
                (number, newLeft) = Range(parts[2]);
            }
        }
    }

    // "+13,2" is 2 lines from line 13. "+13" is one line.
    private static (int Start, int Count) Range(string text)
    {
        string[] numbers = text[1..].Split(',');
        return (int.Parse(numbers[0], CultureInfo.InvariantCulture), numbers.Length > 1 ? int.Parse(numbers[1], CultureInfo.InvariantCulture) : 1);
    }
}
```

### Step 4: `Leakcheck/Scanner.cs`

```csharp
using System.Text.RegularExpressions;

namespace Leakcheck;

public sealed record Finding(string File, int Line, string Rule, string Masked);

public static class Scanner
{
    public const string AllowMark = "leakcheck:allow";
    private const int MaxLineLength = 10_000;    // longer lines are built files, not something a person wrote

    public static IEnumerable<Finding> Scan(IEnumerable<AddedLine> lines)
    {
        foreach (AddedLine line in lines)
        {
            if (line.Text.Length > MaxLineLength || line.Text.Contains(AllowMark, StringComparison.Ordinal)) continue;
            if (Check(line) is { } finding) yield return finding;
        }
    }

    // One finding for each line is enough.
    private static Finding? Check(AddedLine line)
    {
        foreach (Rule rule in Rules.All)
            foreach (Match match in rule.Pattern.Matches(line.Text))
            {
                string secret = match.Groups["secret"] is { Success: true } group ? group.Value : match.Value;
                if (Entropy(secret) < rule.MinEntropy || IsPlaceholder(secret)) continue;
                return new Finding(line.File, line.Number, rule.Name, Mask(secret));
            }
        return null;
    }

    // How surprising each character is, on average, in bits. "aaaaaaaa" is 0, a random key is 4 or more.
    public static double Entropy(string text) =>
        text.CountBy(character => character).Sum(pair =>
        {
            double share = (double)pair.Value / text.Length;
            return -share * Math.Log2(share);
        });

    // Values that point to a secret, and aren't one: ${DB_PASSWORD}, <your-key>, configuration["Key"], getenv(...)
    private static bool IsPlaceholder(string secret) => secret.AsSpan().ContainsAny("${}<>()[]");

    // Never print the secret: this output ends up in logs.
    private static string Mask(string secret) => $"{secret[..Math.Min(4, secret.Length / 3)]}… ({secret.Length} characters)";
}
```

### Step 5: `Leakcheck/Program.cs`

```csharp
using Leakcheck;

try
{
    List<Finding> findings = Scanner.Scan(GitDiff.Parse(await GitDiff.StagedAsync())).ToList();
    if (findings.Count == 0) return 0;

    foreach (Finding finding in findings)
        Console.Error.WriteLine($"{finding.File}:{finding.Line}: {finding.Rule}: {finding.Masked}");
    Console.Error.WriteLine($"""

        Not committed: this looks like {(findings.Count == 1 ? "a secret" : $"{findings.Count} secrets")}.
        Move it to an environment variable or a secret store, then commit again.
        If it's harmless, put {Scanner.AllowMark} in a comment on that line.
        """);
    return 1;
}
catch (Exception problem) when (problem is InvalidOperationException or System.ComponentModel.Win32Exception)
{
    Console.Error.WriteLine($"leakcheck couldn't look: {problem.Message}");
    return 2;
}
```

### Step 6: the tests

`Leakcheck.Tests/ScannerTests.cs`. The second list is as important as the first:

```csharp
namespace Leakcheck.Tests;

public class ScannerTests
{
    // Put together from pieces, so that no scanner takes this file for a leak.
    private static readonly string s_gitHub = "gh" + "p_" + string.Concat(Enumerable.Repeat("aB3", 12));
    private static readonly string s_aws = "AK" + "IA" + "ABCDEFGH12345678";
    private const string Random = "x7Kp" + "2mQz9rTb";

    private static List<Finding> Scan(string line) => Scanner.Scan([new AddedLine("app.cs", 7, line)]).ToList();

    public static TheoryData<string, string> Leaks => new()
    {
        { $"var token = \"{s_gitHub}\";", "GitHub token" },
        { $"aws_id: {s_aws}", "AWS access key" },
        { "-----BEGIN OPENSSH " + "PRIVATE KEY-----", "private key" },
        { $"postgres://app:{Random}@db.example.com/shop", "password in an address" },
        { $"\"apiKey\": \"{Random}\",", "secret in the code" },
        { $"DB_PASSWORD={Random}", "secret in the code" },
        { $"password=${{DB_PASSWORD}} token={Random}", "secret in the code" },
    };

    [Theory]
    [MemberData(nameof(Leaks))]
    public void Leaks_are_found(string line, string rule)
    {
        Finding finding = Assert.Single(Scan(line));

        Assert.Equal(("app.cs", 7, rule), (finding.File, finding.Line, finding.Rule));
    }

    [Theory]
    [InlineData("password = \"${DB_PASSWORD}\"")]
    [InlineData("var password = configuration[\"Db:Password\"];")]
    [InlineData("string token = GetToken(user);")]
    [InlineData("password: <your-password-here>")]
    [InlineData("password = \"aaaaaaaaaaaa\"")]
    [InlineData("// The token is checked in the middleware")]
    [InlineData("https://example.com/a:b/c@d")]
    public void Harmless_lines_are_left_alone(string line) => Assert.Empty(Scan(line));

    [Fact]
    public void The_secret_is_never_printed()
    {
        string masked = Assert.Single(Scan($"token={s_gitHub}")).Masked;

        Assert.Equal("ghp_… (40 characters)", masked);
    }

    [Fact]
    public void A_line_can_be_allowed() => Assert.Empty(Scan($"key = \"{s_aws}\"  // leakcheck:allow, from the documentation"));

    [Theory]
    [InlineData("aaaaaaaa", 0)]
    [InlineData("abababab", 1)]
    [InlineData("abcdefgh", 3)]
    public void Entropy_counts_surprise(string text, double bits) => Assert.Equal(bits, Scanner.Entropy(text), precision: 6);
}
```

The examples are put together from pieces. Otherwise your own scanner, and the one on GitHub, would stop you from committing this file.

`Leakcheck.Tests/GitDiffTests.cs`:

```csharp
namespace Leakcheck.Tests;

public class GitDiffTests
{
    [Fact]
    public void Only_added_lines_come_out_with_their_place()
    {
        const string diff = """
            diff --git src/a.cs src/a.cs
            index 1111111..2222222 100644
            --- src/a.cs
            +++ src/a.cs
            @@ -3 +3,2 @@ class A
            -old
            +new
            +newer
            @@ -10,0 +12 @@
            +last
            diff --git b.txt b.txt
            new file mode 100644
            --- /dev/null
            +++ b.txt
            @@ -0,0 +1 @@
            +hello
            \ No newline at end of file
            """;

        Assert.Equal(
            [new("src/a.cs", 3, "new"), new("src/a.cs", 4, "newer"), new("src/a.cs", 12, "last"), new("b.txt", 1, "hello")],
            GitDiff.Parse(diff.ReplaceLineEndings("\n")));
    }

    [Fact]
    public void A_line_that_looks_like_a_header_is_still_a_line()
    {
        const string diff = "--- a.sql\n+++ a.sql\n@@ -1 +1,2 @@\n--- old comment\n+++ b.sql\n+@@ -1 +1 @@\n";

        Assert.Equal([new("a.sql", 1, "++ b.sql"), new("a.sql", 2, "@@ -1 +1 @@")], GitDiff.Parse(diff));
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:    21, Skipped:     0, Total:    21
```

### Step 7: connect it to Git

Publish the tool to a folder of its own:

```console
$ dotnet publish Leakcheck -o ~/tools
```

A **hook** is a program with a fixed name that Git runs at a certain moment. In a repository of yours, make the file `.git/hooks/pre-commit`:

```bash
#!/bin/sh
exec "$HOME/tools/leakcheck"
```

On macOS and Linux, allow it to run:

```console
$ chmod +x .git/hooks/pre-commit
```

Now put a made-up key in a file, and try to commit it:

```console
$ git commit -m "Send mail"
src/Mailer.cs:2: secret in the code: x7Kp… (14 characters)

Not committed: this looks like a secret.
Move it to an environment variable or a secret store, then commit again.
If it's harmless, put leakcheck:allow in a comment on that line.
```

Read the key from the environment instead, and the commit goes through:

```csharp
var apiKey = Environment.GetEnvironmentVariable("MAIL_API_KEY");
```

## How it works

### How random is a text?

`Entropy` counts how often each character appears. If every character is the same, the next one is no surprise: 0 bits. If all 8 characters are different, each one is worth 3 bits.

A random key of 14 characters has about 3.8 bits. The word `password` has 2.75, so a limit of 3.0 lets it through. It's a rough measure. Long variable names get over the limit too, so it only works together with the pattern.

### How well does it do?

On the whole text of this website, as if all of it were new, `leakcheck` reports 40 lines instead of 4,010. All 40 are examples in lessons, and some of them really look like passwords. In one ordinary commit, that means almost never.

It will also miss things. A short password has little entropy, and `var x = "..."` has no telling name. **Finding nothing isn't proof.** It's a seat belt, not a reason to drive faster.

### Why the diff parser counts

A deleted SQL comment `-- old comment` is `--- old comment` in a diff. That looks just like the line with the file name. So the parser doesn't guess: the `@@` line says how many lines are coming, and those lines are content, whatever they look like. The second test in `GitDiffTests` is about exactly that.

### Running another program

- **Arguments one by one.** `ArgumentList` hands each argument over as it is. If you build one long string, a file name with a space or a quote breaks it, or worse.
- **Read both streams at once.** A program's output goes through a small buffer. If Git fills the one for errors while you wait for the other one, both programs wait for ever.
- **Check the exit code.** If Git fails, "no secrets found" would be a lie. That's why the tool exits with 2, and the commit stops.

### Generated regexes

`[GeneratedRegex]` lets the compiler turn the pattern into C# code. It starts faster, which matters for a tool that runs at every commit. And a mistake in the pattern is a compiler error instead of a crash.

> [!TIP]
> A hook lives in one copy of a repository, and `git commit --no-verify` skips it. For a team, run the same check on the server too. Many Git hosts, GitHub among them, can also refuse a push that contains a known kind of key.

## Challenge

> [!CHALLENGE]
> The hook protects new commits. What about the old ones? Add `leakcheck --history`, which looks through every commit on every branch, and says which commit each secret came in with.
>
> `git log --all -p` prints the changes of all commits. `--format=commit %h` puts a short line before each one. Take care that an added line that starts with "commit" isn't taken for one.

> [!CHECK]
> 1. Why does the tool look at the staged changes, and not at the files in the folder?
> 2. What's wrong with a scanner that finds everything, but has many false alarms?
> 3. Why does it print only the first few characters?
> 4. A secret was pushed yesterday. Is it enough to delete it in a new commit?

## Solution: look through the history

`AddedLine` and `Finding` each get a last parameter, `string Commit = ""`, and `Scanner` passes it on. In `GitDiff`, both questions now go through one method:

```csharp
public static Task<string> StagedAsync() => RunAsync("diff", "--cached", "--diff-filter=d");

// Everything that was ever added, on every branch. Each commit starts with a line "commit 1a2b3c4".
public static Task<string> HistoryAsync() => RunAsync("log", "--all", "-p", "--format=commit %h");

private static async Task<string> RunAsync(string command, params string[] more)
{
    var start = new ProcessStartInfo("git")
    {
        // One by one, not as one string: nothing needs quotes, and nothing can sneak in.
        ArgumentList = { "-c", "core.quotePath=false", command, "-U0", "--no-color", "--no-ext-diff", "--no-prefix" },
        RedirectStandardOutput = true,
        RedirectStandardError = true,
    };
    foreach (string argument in more) start.ArgumentList.Add(argument);
    using Process git = Process.Start(start) ?? throw new InvalidOperationException("git didn't start.");
    // Read both at the same time. If one fills up while we wait for the other, git waits for us, for ever.
    Task<string> output = git.StandardOutput.ReadToEndAsync(), errors = git.StandardError.ReadToEndAsync();
    await git.WaitForExitAsync();
    if (git.ExitCode != 0) throw new InvalidOperationException($"git {command} failed: {(await errors).Split('\n')[0]}");
    return await output;
}
```

`Parse` learns one more kind of line. It comes after the two checks for content, so an added line can't be mistaken for it:

```csharp
else if (line.StartsWith("commit ", StringComparison.Ordinal))
{
    commit = line["commit ".Length..];
}
```

And at the start of the `try` in `Program.cs`:

```csharp
if (args is ["--history"])
{
    int leaks = 0;
    foreach (Finding finding in Scanner.Scan(GitDiff.Parse(await GitDiff.HistoryAsync())))
    {
        Console.WriteLine($"{finding.Commit} {finding.File}:{finding.Line}: {finding.Rule}: {finding.Masked}");
        leaks++;
    }
    return leaks == 0 ? 0 : 1;
}
```

```csharp
[Fact]
public void In_the_history_each_line_knows_its_commit()
{
    const string log = "commit bbb2222\n\n--- a.txt\n+++ a.txt\n@@ -1 +1 @@\n-x\n+commit to it\ncommit aaa1111\n\n--- /dev/null\n+++ a.txt\n@@ -0,0 +1 @@\n+x\n";

    Assert.Equal([new("a.txt", 1, "commit to it", "bbb2222"), new("a.txt", 1, "x", "aaa1111")], GitDiff.Parse(log));
}
```

If it finds a real one, make a new key first. Cleaning the history comes later, and it's optional.

## Self-check answers

1. Only what's staged goes into the commit. A file in the folder may have been changed since.
2. People switch it off, or stop reading what it says. Then it finds nothing at all.
3. Its output ends up in terminals, logs and screenshots. A scanner shouldn't be the next leak.
4. No. It's still in the history, and someone may have it already. Make a new key and switch off the old one.

## Checkpoint

- [ ] `dotnet test` passes, and the list of harmless lines has one from your own code.
- [ ] A commit with a made-up key is refused in a repository of yours.
- [ ] Outside a repository, the tool says that it couldn't look, and exits with 2.

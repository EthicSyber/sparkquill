---
title: "F1.4: What's new since yesterday"
group: "Level 1: Solid (flarelock)"
summary: Give the scanner a memory in SQLite, so it can say what's new, what's gone and what came back - and make sure a crash can't make holes disappear.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

You upgrade log4net and check again. Then a colleague puts the old version back:

```text
$ flarelock check Shop.Web
Shop.Web.csproj: 4 packages with known holes
  HIGH      Azure.Identity 1.7.0, through shop.data > Microsoft.Data.SqlClient
            https://github.com/advisories/GHSA-5mfx-4wcx-rv27 and 2 more
  ...
  GONE      log4net, 10 holes, known since 2026-12-24 09:26 UTC
$ flarelock check Shop.Web
Shop.Web.csproj: 5 packages with known holes
  CRITICAL  log4net 2.0.8, you chose it [10 back]
            https://github.com/advisories/GHSA-2cwj-8chv-9pp9 and 9 more
  ...
$ flarelock history Shop.Web
Shop.Web.csproj: CRITICAL  log4net GHSA-2cwj-8chv-9pp9, open for less than a day, came back 1 time
Shop.Web.csproj: HIGH      Azure.Identity GHSA-5mfx-4wcx-rv27, open for less than a day
...
```

A list that's the same every day stops being read after a week. `[1 new]` gets read.

## What you'll learn

- Deciding what makes two things "the same"
- SQLite from C#, with a thin storage layer and the thinking in the core
- Transactions: all of it, or nothing
- Changing a database that's already in use
- Tests for two programs at once

## Step 1: when is it the same hole?

To say "new", you have to know what "the same as yesterday" means. A finding has a package, a version, an advisory, a severity and a way. Which of them make up its identity?

Take the version. You go from log4net 2.0.8 to 2.0.9, and the hole is still there. If the version belongs to the identity, the program reports: one gone, one new. You'd think you had repaired something. So the version is **not** part of it:

```csharp
/// <summary>One advisory about one package in a project. The version isn't part of it: a hole stays the same hole after an upgrade that didn't help.</summary>
public readonly record struct Hole(PackageId Package, string Advisory);
```

You'll meet this question in every program that remembers things, and it's worth ten minutes with a pencil. The database key follows from the answer, and changing a key later is hard work.

## Step 2: compare in the core

What do we have to know? What we knew before, and what's there now. That's all:

```csharp
public static HoleChanges Between(IReadOnlyCollection<KnownHole> known, IReadOnlyCollection<Hole> now)
{
    Dictionary<Hole, KnownHole> before = known.ToDictionary(hole => hole.Hole);
    HashSet<Hole> present = [.. now];
    return new HoleChanges(
        New: present.Where(hole => !before.ContainsKey(hole)).ToHashSet(),
        Back: present.Where(hole => before.TryGetValue(hole, out KnownHole? old) && old.GoneAt is not null).ToHashSet(),
        Gone: [.. known.Where(hole => hole.GoneAt is null && !present.Contains(hole.Hole))]);
}
```

No database here. "What's new?" is a question about two lists, and the core answers it. The storage only has to load one list and save the difference.

A hole that was gone and is there again gets its own group. It isn't new: somebody took a repair back, and that's a different conversation.

> [!NOTE]
> Why "gone" and not "repaired"? Because we don't know. Maybe you upgraded. Maybe the package was removed, or the advisory was withdrawn. A program should say what it saw, not what it guesses.

## Step 3: two tables

```console
$ dotnet add Flarelock package Microsoft.Data.Sqlite
```

SQLite is a whole database in one file, without a server.

```sql
CREATE TABLE project (
    id    INTEGER PRIMARY KEY,
    path  TEXT NOT NULL UNIQUE
);
```

```sql
CREATE TABLE hole (
    project_id  INTEGER NOT NULL REFERENCES project (id),
    package     TEXT NOT NULL COLLATE NOCASE,
    advisory    TEXT NOT NULL,
    severity    INTEGER NOT NULL,
    first_seen  TEXT NOT NULL,
    gone_at     TEXT,
    PRIMARY KEY (project_id, package, advisory)
);
```

The primary key is the decision from step 1: project, package, advisory. `COLLATE NOCASE` makes the database agree with `PackageId`, for which `log4net` and `Log4Net` are one package. When two places have a rule about equality, they must have the same one.

The project's full path tells projects apart.

## Break it: stopped in the middle

Here's a tempting way to save. Mark everything as gone. Then go through today's findings, and take the mark off again. It's short, and it needs no comparison:

```csharp
#:package Microsoft.Data.Sqlite@11.0.1
#:property PublishAot=false
using Microsoft.Data.Sqlite;

// Mark everything as gone, then bring back what's still there. Stopped in the middle, for real.
File.Delete("half.db");
Do("CREATE TABLE hole (advisory TEXT PRIMARY KEY, gone_at TEXT)");
for (int i = 1; i <= 16; i++) Do($"INSERT INTO hole VALUES ('advisory-{i}', NULL)");
Show("before");

using (var connection = Open())
{
    using SqliteTransaction? transaction = args is ["safe"] ? connection.BeginTransaction() : null;
    using SqliteCommand command = connection.CreateCommand();
    command.CommandText = "UPDATE hole SET gone_at = '2026-12-24'";
    command.ExecuteNonQuery();
    for (int i = 1; i <= 16; i++)
    {
        if (i == 6) { Show("the power fails"); Environment.Exit(1); }
        command.CommandText = $"UPDATE hole SET gone_at = NULL WHERE advisory = 'advisory-{i}'";
        command.ExecuteNonQuery();
    }
    transaction?.Commit();
}

SqliteConnection Open()
{
    var connection = new SqliteConnection("Data Source=half.db");
    connection.Open();
    return connection;
}

void Do(string sql)
{
    using SqliteConnection connection = Open();
    using SqliteCommand command = connection.CreateCommand();
    command.CommandText = sql;
    command.ExecuteNonQuery();
}

void Show(string when)
{
    using SqliteConnection connection = Open();
    using SqliteCommand command = connection.CreateCommand();
    command.CommandText = "SELECT count(*) FROM hole WHERE gone_at IS NULL";
    Console.WriteLine($"{when}: {command.ExecuteScalar()} of 16 holes are open");
}
```

This program plays a power cut: it stops after 5 of 16.

```text
$ dotnet run half.cs
before: 16 of 16 holes are open
the power fails: 5 of 16 holes are open
```

And that's what's in the file from then on. Eleven security holes were closed by a power cut. The next report is full of good news.

Now with a transaction. The only difference is `BeginTransaction` at the start and `Commit` at the end:

```text
$ dotnet run half.cs -- safe
before: 16 of 16 holes are open
the power fails: 16 of 16 holes are open
```

Until `Commit`, nobody else sees any change, and if it never comes, there was none. SQLite keeps that promise through a crash of the program and of the whole computer.

## Step 4: all or nothing

```csharp
/// <summary>Compares with last time, and saves the difference. All of it, or nothing.</summary>
public HoleChanges Record(string projectPath, IEnumerable<Finding> findings)
{
    Dictionary<Hole, Severity> now = [];
    foreach (Finding finding in findings)
    {
        foreach (Advisory advisory in finding.Advisories) now[new Hole(finding.Package, advisory.Id)] = advisory.Severity;
    }

    using SqliteConnection connection = Open();
    using SqliteTransaction transaction = connection.BeginTransaction();      // from here on, others who want to write must wait
    long project = ProjectId(connection, projectPath);
    HoleChanges changes = HoleChanges.Between(Read(connection, project), now.Keys);
    DateTimeOffset time = _clock.GetUtcNow();
    foreach (Hole hole in changes.New)
    {
        Run(connection, "INSERT INTO hole (project_id, package, advisory, severity, first_seen) VALUES ($project, $package, $advisory, $severity, $time)",
            ("$project", project), ("$package", hole.Package.Name), ("$advisory", hole.Advisory), ("$severity", (int)now[hole]), ("$time", time));
    }
    foreach (Hole hole in changes.Back)
    {
        Run(connection, "UPDATE hole SET gone_at = NULL, times_back = times_back + 1 WHERE project_id = $project AND package = $package AND advisory = $advisory",
            ("$project", project), ("$package", hole.Package.Name), ("$advisory", hole.Advisory));
    }
    foreach (KnownHole gone in changes.Gone)
    {
        Run(connection, "UPDATE hole SET gone_at = $time WHERE project_id = $project AND package = $package AND advisory = $advisory",
            ("$project", project), ("$package", gone.Hole.Package.Name), ("$advisory", gone.Hole.Advisory), ("$time", time));
    }
    transaction.Commit();
    return changes;
}
```

Three details:

**The transaction starts before we read.** `BeginTransaction` in this library asks for the right to write at once. If another flarelock is at work, we wait for it, up to 30 seconds. If we read first and asked later, two programs could both see "not known yet", and both would report the same hole as new. This test starts ten at once:

```csharp
[Fact]
public async Task Ten_at_once_find_each_hole_new_only_once()
{
    HoleChanges[] all = await Task.WhenAll(Enumerable.Range(0, 10).Select(_ => Task.Run(() => new History(Database, _clock).Record("web", Findings("Log", "Json")))));

    Assert.Equal(3, all.Sum(changes => changes.New.Count));
}
```

**Values never go into the SQL text.** They're passed as `$package` and `$advisory`. A project folder may be called `it's mine`, and with text put together by hand, that `'` would end the string. In a program that faces strangers, the same mistake is an SQL injection.

**Only projects that were read are recorded.** `CheckAsync` calls `Record` for a `LockedProject`, never for an `UnreadProject`. Otherwise a damaged lock file would make every hole "gone". You've seen this idea in each lesson by now: not knowing isn't the same as nothing.

> [!NOTE]
> All database work goes through two small methods, `Run` and `Command`. So there's one place where values are added, and it's the safe one. `params ReadOnlySpan<...>` lets them take any number of values.

## Step 5: a database that's already out there

I finished the first version, used it, and then wanted to know how often a hole came back. That needs a new column. But there's a file on my computer already, with data I want to keep.

So a database needs a version number, and SQLite has a place for one, `user_version`. The program has a list of scripts, one per version. On start it runs the ones that are missing:

```csharp
private void Migrate()
{
    using SqliteConnection connection = Open();
    using SqliteTransaction transaction = connection.BeginTransaction();
    using SqliteCommand command = Command(connection, "PRAGMA user_version");
    long version = (long)command.ExecuteScalar()!;
    if (version > Migrations.Length) throw new InvalidDataException($"the history was written by a newer flarelock (version {version}, this one knows {Migrations.Length})");
    if (version == Migrations.Length) return;
    foreach (string script in Migrations.Skip((int)version)) Run(connection, script);
    Run(connection, $"PRAGMA user_version = {Migrations.Length}");
    transaction.Commit();
}
```

The second script is one line:

```sql
ALTER TABLE hole ADD COLUMN times_back INTEGER NOT NULL DEFAULT 0;
```

Two rules make this work for years:

1. **Never change a script that was released.** It has already run on somebody's computer and won't run again. If it was wrong, add another one.
2. **Never open a file from the future.** If the number is higher than we know, a newer flarelock wrote it. We might destroy something we don't understand, so we say so and stop.

And the scripts run in a transaction, together with the new number. A half-changed database would be worse than an old one.

Test it with a real old database. The test makes one with the first script, puts a hole in, and opens it with today's program:

```csharp
[Fact]
public void A_database_of_version_1_is_brought_up_to_date()
{
    using (var connection = new SqliteConnection($"Data Source={Database}"))
    {
        connection.Open();
        using SqliteCommand command = connection.CreateCommand();
        command.CommandText = """
            CREATE TABLE project (id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE);
            CREATE TABLE hole (project_id INTEGER NOT NULL REFERENCES project (id), package TEXT NOT NULL COLLATE NOCASE, advisory TEXT NOT NULL,
                severity INTEGER NOT NULL, first_seen TEXT NOT NULL, gone_at TEXT, PRIMARY KEY (project_id, package, advisory));
            INSERT INTO project VALUES (1, 'web');
            INSERT INTO hole VALUES (1, 'Json', 'GHSA-json-json-json', 2, '2026-11-01 08:00:00+00:00', NULL);
            PRAGMA user_version = 1;
            """;
        command.ExecuteNonQuery();
    }

    HoleChanges changes = new History(Database, _clock).Record("web", Findings("Json"));

    Assert.Empty(changes.New);
    Assert.Equal(new DateTimeOffset(2026, 11, 1, 8, 0, 0, TimeSpan.Zero), new History(Database, _clock).For("web")[0].FirstSeen);
}
```

The SQL of version 1 is copied into the test on purpose. If the test used the script from the program, somebody could break rule 1, and the test would change along with it.

## Step 6: where does the file live?

```csharp
string dataFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData, Environment.SpecialFolderOption.Create), "flarelock");
```

.NET knows the right folder for each system: `~/.local/share` on Linux, `~/Library/Application Support` on a Mac, `AppData\Local` on Windows. Don't put it next to the program, since that folder may be read-only, and don't put it into the project, since it would end up in Git.

`History` gets the path from outside. So the tests give it a folder that disappears afterwards, and can't touch your real history.

## Practice

**1.** The program shows times in UTC. Why does it store them that way too?

:::answer
In many countries the clock goes back one hour in autumn, and one hour comes twice. With local times, a hole could be gone before it was seen. In UTC every moment has one name. Convert to local time when you show it, if you like, and never earlier.
:::

**2.** How fast do you close holes? Write a function for the core that gives the time in the middle: half of the holes were closed faster. Why not the average?

:::hint
`KnownHole` has `FirstSeen` and `GoneAt`. Sort the times, and take the one in the middle. Think about what to return when nothing has been closed.
:::

:::solution
```csharp
/// <summary>How long holes were open, in the middle: half of them were closed faster. Null if none was closed yet.</summary>
public static TimeSpan? MedianTimeToFix(IEnumerable<KnownHole> holes)
{
    TimeSpan[] times = [.. holes.Where(hole => hole.GoneAt is not null).Select(hole => hole.GoneAt!.Value - hole.FirstSeen).Order()];
    return times.Length == 0 ? null : times[times.Length / 2];
}
```

```csharp
[Fact]
public void One_forgotten_hole_does_not_hide_that_you_are_fast()
{
    var start = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);
    KnownHole After(int? days) => new(new Hole(new PackageId("Log"), $"GHSA-{days}"), Severity.High, start, days is { } d ? start.AddDays(d) : null, 0);

    Assert.Equal(TimeSpan.FromDays(2), Speed.MedianTimeToFix([After(1), After(300), After(2), After(null)]));
    Assert.Null(Speed.MedianTimeToFix([After(null)]));
}
```

Put the first one into a static class, for example `Speed`. With 1, 2 and 300 days, the average is 101 days, though you nearly always need two. The number in the middle is called the **median**, and one odd value can't move it far.
:::

**3.** Somebody moves the project to another folder. What will flarelock say, and is that right?

:::answer
Everything is new, because the full path is the project's identity. The old project stays in the history with its open holes. You could use the project's name instead, but many companies have a dozen called `Api.csproj`. Every identity has a price, and this one was chosen with open eyes.
:::

## The files

:::solution Flarelock.Core/HoleChanges.cs
```csharp
namespace Flarelock.Core;

/// <summary>One advisory about one package in a project. The version isn't part of it: a hole stays the same hole after an upgrade that didn't help.</summary>
public readonly record struct Hole(PackageId Package, string Advisory);

/// <summary>A hole that we've seen before. GoneAt is null while it's still there.</summary>
public sealed record KnownHole(Hole Hole, Severity Severity, DateTimeOffset FirstSeen, DateTimeOffset? GoneAt, int TimesBack);

/// <summary>What's different since last time.</summary>
public sealed record HoleChanges(IReadOnlySet<Hole> New, IReadOnlySet<Hole> Back, IReadOnlyList<KnownHole> Gone)
{
    public static HoleChanges Between(IReadOnlyCollection<KnownHole> known, IReadOnlyCollection<Hole> now)
    {
        Dictionary<Hole, KnownHole> before = known.ToDictionary(hole => hole.Hole);
        HashSet<Hole> present = [.. now];
        return new HoleChanges(
            New: present.Where(hole => !before.ContainsKey(hole)).ToHashSet(),
            Back: present.Where(hole => before.TryGetValue(hole, out KnownHole? old) && old.GoneAt is not null).ToHashSet(),
            Gone: [.. known.Where(hole => hole.GoneAt is null && !present.Contains(hole.Hole))]);
    }
}
```
:::

:::solution Flarelock/History.cs
```csharp
using Flarelock.Core;
using Microsoft.Data.Sqlite;

namespace Flarelock;

/// <summary>Remembers every hole of every project, in one SQLite file.</summary>
public sealed class History
{
    // One script per version of the database. Only ever add to the end: the old ones have run on somebody's computer.
    private static readonly string[] Migrations =
    [
        """
        CREATE TABLE project (
            id    INTEGER PRIMARY KEY,
            path  TEXT NOT NULL UNIQUE
        );
        CREATE TABLE hole (
            project_id  INTEGER NOT NULL REFERENCES project (id),
            package     TEXT NOT NULL COLLATE NOCASE,
            advisory    TEXT NOT NULL,
            severity    INTEGER NOT NULL,
            first_seen  TEXT NOT NULL,
            gone_at     TEXT,
            PRIMARY KEY (project_id, package, advisory)
        );
        """,
        "ALTER TABLE hole ADD COLUMN times_back INTEGER NOT NULL DEFAULT 0;",
    ];

    private readonly string _connectionString;
    private readonly TimeProvider _clock;

    public History(string path, TimeProvider clock)
    {
        _clock = clock;
        _connectionString = new SqliteConnectionStringBuilder { DataSource = path, ForeignKeys = true }.ToString();
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        Migrate();
    }

    /// <summary>Compares with last time, and saves the difference. All of it, or nothing.</summary>
    public HoleChanges Record(string projectPath, IEnumerable<Finding> findings)
    {
        Dictionary<Hole, Severity> now = [];
        foreach (Finding finding in findings)
        {
            foreach (Advisory advisory in finding.Advisories) now[new Hole(finding.Package, advisory.Id)] = advisory.Severity;
        }

        using SqliteConnection connection = Open();
        using SqliteTransaction transaction = connection.BeginTransaction();      // from here on, others who want to write must wait
        long project = ProjectId(connection, projectPath);
        HoleChanges changes = HoleChanges.Between(Read(connection, project), now.Keys);
        DateTimeOffset time = _clock.GetUtcNow();
        foreach (Hole hole in changes.New)
        {
            Run(connection, "INSERT INTO hole (project_id, package, advisory, severity, first_seen) VALUES ($project, $package, $advisory, $severity, $time)",
                ("$project", project), ("$package", hole.Package.Name), ("$advisory", hole.Advisory), ("$severity", (int)now[hole]), ("$time", time));
        }
        foreach (Hole hole in changes.Back)
        {
            Run(connection, "UPDATE hole SET gone_at = NULL, times_back = times_back + 1 WHERE project_id = $project AND package = $package AND advisory = $advisory",
                ("$project", project), ("$package", hole.Package.Name), ("$advisory", hole.Advisory));
        }
        foreach (KnownHole gone in changes.Gone)
        {
            Run(connection, "UPDATE hole SET gone_at = $time WHERE project_id = $project AND package = $package AND advisory = $advisory",
                ("$project", project), ("$package", gone.Hole.Package.Name), ("$advisory", gone.Hole.Advisory), ("$time", time));
        }
        transaction.Commit();
        return changes;
    }

    /// <summary>Everything we ever saw in a project, the oldest first.</summary>
    public IReadOnlyList<KnownHole> For(string projectPath)
    {
        using SqliteConnection connection = Open();
        using SqliteCommand command = Command(connection, "SELECT id FROM project WHERE path = $path", ("$path", projectPath));
        return command.ExecuteScalar() is long project ? Read(connection, project) : [];
    }

    private static List<KnownHole> Read(SqliteConnection connection, long project)
    {
        using SqliteCommand command = Command(connection, """
            SELECT package, advisory, severity, first_seen, gone_at, times_back
            FROM hole WHERE project_id = $project ORDER BY first_seen, severity DESC, package, advisory
            """, ("$project", project));
        using SqliteDataReader row = command.ExecuteReader();
        List<KnownHole> holes = [];
        while (row.Read())
        {
            holes.Add(new KnownHole(new Hole(new PackageId(row.GetString(0)), row.GetString(1)), (Severity)row.GetInt32(2),
                row.GetDateTimeOffset(3), row.IsDBNull(4) ? null : row.GetDateTimeOffset(4), row.GetInt32(5)));
        }
        return holes;
    }

    private static long ProjectId(SqliteConnection connection, string path)
    {
        Run(connection, "INSERT INTO project (path) VALUES ($path) ON CONFLICT DO NOTHING", ("$path", path));
        using SqliteCommand command = Command(connection, "SELECT id FROM project WHERE path = $path", ("$path", path));
        return (long)command.ExecuteScalar()!;
    }

    private void Migrate()
    {
        using SqliteConnection connection = Open();
        using SqliteTransaction transaction = connection.BeginTransaction();
        using SqliteCommand command = Command(connection, "PRAGMA user_version");
        long version = (long)command.ExecuteScalar()!;
        if (version > Migrations.Length) throw new InvalidDataException($"the history was written by a newer flarelock (version {version}, this one knows {Migrations.Length})");
        if (version == Migrations.Length) return;
        foreach (string script in Migrations.Skip((int)version)) Run(connection, script);
        Run(connection, $"PRAGMA user_version = {Migrations.Length}");
        transaction.Commit();
    }

    private SqliteConnection Open()
    {
        var connection = new SqliteConnection(_connectionString);
        connection.Open();
        return connection;
    }

    private static void Run(SqliteConnection connection, string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        using SqliteCommand command = Command(connection, sql, values);
        command.ExecuteNonQuery();
    }

    private static SqliteCommand Command(SqliteConnection connection, string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        SqliteCommand command = connection.CreateCommand();
        command.CommandText = sql;
        foreach ((string name, object value) in values) command.Parameters.AddWithValue(name, value);
        return command;
    }
}
```
:::

:::solution Flarelock/ProjectFinder.cs (changed)
A `LockedProject` now also has its full path.

```csharp
using Flarelock.Core;

namespace Flarelock;

/// <summary>A project whose packages we know.</summary>
public sealed record LockedProject(string Name, string Path, string LockPath, IReadOnlyList<PackageGraph> Graphs);

/// <summary>A project we can say nothing about.</summary>
public sealed record UnreadProject(string Name, string Reason);

public union FoundProject(LockedProject, UnreadProject);

public static class ProjectFinder
{
    private static readonly HashSet<string> Skipped = new(StringComparer.OrdinalIgnoreCase) { "bin", "obj", "node_modules", ".git" };

    /// <summary>Every project in this folder and below, in the order of their paths.</summary>
    public static IEnumerable<FoundProject> Find(string folder)
    {
        foreach (string project in ProjectFiles(folder))
        {
            string name = Path.GetRelativePath(folder, project);
            string? lockPath = LockFor(project);
            if (lockPath is null)
            {
                yield return new UnreadProject(name, "has no packages.lock.json");
                continue;
            }
            yield return Read(name, project, lockPath);
        }
    }

    private static FoundProject Read(string name, string path, string lockPath)
    {
        try
        {
            return new LockedProject(name, path, lockPath, LockFile.Parse(File.ReadAllText(lockPath)));
        }
        catch (Exception problem) when (problem is LockFileException or IOException or UnauthorizedAccessException)
        {
            return new UnreadProject(name, $"its lock file {(problem is LockFileException ? problem.Message : "can't be read: " + problem.Message)}");
        }
    }

    private static IEnumerable<string> ProjectFiles(string folder)
    {
        foreach (string file in Directory.EnumerateFiles(folder).Where(IsProject).Order(StringComparer.Ordinal)) yield return file;
        foreach (string child in Directory.EnumerateDirectories(folder).Order(StringComparer.Ordinal))
        {
            // A link to a folder further up would never end.
            if (Skipped.Contains(Path.GetFileName(child)) || new DirectoryInfo(child).LinkTarget is not null) continue;
            foreach (string file in ProjectFiles(child)) yield return file;
        }
    }

    private static bool IsProject(string file) => Path.GetExtension(file).ToUpperInvariant() is ".CSPROJ" or ".FSPROJ" or ".VBPROJ";

    // With several projects in one folder, NuGet puts the project's name into the file name.
    private static string? LockFor(string project)
    {
        string folder = Path.GetDirectoryName(project)!;
        string own = Path.Combine(folder, $"packages.{Path.GetFileNameWithoutExtension(project).Replace(' ', '_')}.lock.json");
        string shared = Path.Combine(folder, "packages.lock.json");
        return File.Exists(own) ? own : File.Exists(shared) ? shared : null;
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
public sealed class Commands(TextWriter output, TimeProvider clock)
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

    public async Task<int> CheckAsync(string folder, NugetFeed feed, History history, CancellationToken stop = default)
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
                    HoleChanges changes = history.Record(project.Path, findings);
                    foreach (Finding finding in findings) Write(finding, changes);
                    foreach (var gone in changes.Gone.GroupBy(hole => hole.Hole.Package))
                    {
                        output.WriteLine($"  GONE      {gone.Key}, {Count(gone.Count(), "hole")}, known since {Time(gone.Min(hole => hole.FirstSeen))}");
                    }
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

    public int ShowHistory(string folder, History history)
    {
        foreach (FoundProject found in ProjectFinder.Find(folder))
        {
            if (found is not LockedProject project) continue;
            foreach (KnownHole hole in history.For(project.Path))
            {
                string end = hole.GoneAt is { } gone ? $"gone after {Days(gone - hole.FirstSeen)}" : $"open for {Days(clock.GetUtcNow() - hole.FirstSeen)}";
                string back = hole.TimesBack == 0 ? "" : $", came back {Count(hole.TimesBack, "time")}";
                output.WriteLine($"{project.Name}: {hole.Severity.ToString().ToUpperInvariant(),-9} {hole.Hole.Package} {hole.Hole.Advisory}, {end}{back}");
            }
        }
        return ExitCode.Ok;
    }

    private void Write(Finding finding, HoleChanges changes)
    {
        int isNew = finding.Advisories.Count(advisory => changes.New.Contains(new Hole(finding.Package, advisory.Id)));
        int isBack = finding.Advisories.Count(advisory => changes.Back.Contains(new Hole(finding.Package, advisory.Id)));
        string news = (isNew, isBack) switch
        {
            (0, 0) => "",
            (_, 0) => $" [{isNew} new]",
            (0, _) => $" [{isBack} back]",
            _ => $" [{isNew} new, {isBack} back]",
        };
        string way = finding.Way.Count == 1 ? "you chose it" : $"through {string.Join(" > ", finding.Way.SkipLast(1))}";
        string more = finding.Advisories.Count == 1 ? "" : $" and {finding.Advisories.Count - 1} more";
        output.WriteLine($"  {finding.Worst.ToString().ToUpperInvariant(),-9} {finding.Package} {finding.Version}, {way}{news}");
        output.WriteLine($"            {finding.Advisories[0].Url}{more}");
    }

    private static string Count(int number, string thing) => number == 1 ? $"1 {thing}" : $"{number} {thing}s";

    private static string Days(TimeSpan time) => time.TotalDays < 1 ? "less than a day" : Count((int)time.TotalDays, "day");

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
using Microsoft.Data.Sqlite;

var commands = new Commands(Console.Out, TimeProvider.System);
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
check.SetAction((parsed, stop) => commands.CheckAsync(parsed.GetRequiredValue(folder).FullName, feed, OpenHistory(), stop));

var history = new Command("history", "Since when do you have which holes?") { folder };
history.SetAction(parsed => commands.ShowHistory(parsed.GetRequiredValue(folder).FullName, OpenHistory()));

var root = new RootCommand("Checks the packages of your .NET projects for known security holes") { check, history, list, why, covers };
try
{
    ParseResult parsed = root.Parse(args);
    int exitCode = await parsed.InvokeAsync(new InvocationConfiguration { EnableDefaultExceptionHandler = false });
    // The library answers a typing mistake with 1. For us, 1 means that something was found.
    return parsed.Errors.Count > 0 ? ExitCode.CouldNotCheck : exitCode;
}
catch (Exception problem) when (problem is FormatException or IOException or UnauthorizedAccessException or InvalidDataException or SqliteException)
{
    Console.Error.WriteLine(problem.Message);
    return ExitCode.CouldNotCheck;
}

// Only the commands that need it open the database.
History OpenHistory() => new(Path.Combine(dataFolder, "history.db"), TimeProvider.System);
```
:::

:::solution Flarelock.Tests/HistoryTests.cs
```csharp
using Flarelock.Core;
using Microsoft.Data.Sqlite;
using Microsoft.Extensions.Time.Testing;

namespace Flarelock.Tests;

public sealed class HistoryTests : IDisposable
{
    private readonly TemporaryFolder _folder = new();
    private readonly FakeTimeProvider _clock = new(new DateTimeOffset(2026, 12, 1, 8, 0, 0, TimeSpan.Zero));

    private string Database => Path.Combine(_folder.Path, "history.db");

    public void Dispose()
    {
        SqliteConnection.ClearAllPools();
        _folder.Dispose();
    }

    // The same few holes in every test: Log has two, Json has one.
    private static Finding[] Findings(params string[] packages) =>
        [.. Audit.Run(LockFile.Parse(Samples.Web), AdvisoryDatabase.Parse([Samples.Advisories])).Where(finding => packages.Contains(finding.Package.Name))];

    [Fact]
    public void A_hole_is_new_once_and_then_gone_once()
    {
        var history = new History(Database, _clock);

        HoleChanges first = history.Record("web", Findings("Log", "Json"));
        _clock.Advance(TimeSpan.FromDays(3));
        HoleChanges second = history.Record("web", Findings("Log", "Json"));
        _clock.Advance(TimeSpan.FromDays(9));
        HoleChanges third = history.Record("web", Findings("Json"));
        HoleChanges fourth = history.Record("web", Findings("Json"));

        Assert.Equal((3, 0), (first.New.Count, first.Gone.Count));
        Assert.Equal((0, 0), (second.New.Count, second.Gone.Count));
        Assert.Equal((0, 2), (third.New.Count, third.Gone.Count));
        Assert.Equal((0, 0), (fourth.New.Count, fourth.Gone.Count));
        KnownHole gone = history.For("web").First(hole => hole.GoneAt is not null);
        Assert.Equal(12, (gone.GoneAt - gone.FirstSeen)?.TotalDays);
    }

    [Fact]
    public void A_hole_that_comes_back_keeps_its_first_day()
    {
        var history = new History(Database, _clock);
        DateTimeOffset start = _clock.GetUtcNow();
        history.Record("web", Findings("Json"));
        history.Record("web", []);
        _clock.Advance(TimeSpan.FromDays(30));

        HoleChanges changes = history.Record("web", Findings("Json"));

        Assert.Equal((0, 1), (changes.New.Count, changes.Back.Count));
        KnownHole hole = Assert.Single(history.For("web"));
        Assert.Equal((start, null, 1), (hole.FirstSeen, hole.GoneAt, hole.TimesBack));
    }

    [Fact]
    public void Projects_do_not_mix()
    {
        var history = new History(Database, _clock);
        history.Record("web", Findings("Log"));

        Assert.Equal(2, history.Record("tool", Findings("Log")).New.Count);
        Assert.Empty(history.Record("tool", Findings("Log")).Gone);
        Assert.Empty(history.For("nowhere"));
    }

    [Fact]
    public async Task Ten_at_once_find_each_hole_new_only_once()
    {
        HoleChanges[] all = await Task.WhenAll(Enumerable.Range(0, 10).Select(_ => Task.Run(() => new History(Database, _clock).Record("web", Findings("Log", "Json")))));

        Assert.Equal(3, all.Sum(changes => changes.New.Count));
    }

    [Fact]
    public void A_database_of_version_1_is_brought_up_to_date()
    {
        using (var connection = new SqliteConnection($"Data Source={Database}"))
        {
            connection.Open();
            using SqliteCommand command = connection.CreateCommand();
            command.CommandText = """
                CREATE TABLE project (id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE);
                CREATE TABLE hole (project_id INTEGER NOT NULL REFERENCES project (id), package TEXT NOT NULL COLLATE NOCASE, advisory TEXT NOT NULL,
                    severity INTEGER NOT NULL, first_seen TEXT NOT NULL, gone_at TEXT, PRIMARY KEY (project_id, package, advisory));
                INSERT INTO project VALUES (1, 'web');
                INSERT INTO hole VALUES (1, 'Json', 'GHSA-json-json-json', 2, '2026-11-01 08:00:00+00:00', NULL);
                PRAGMA user_version = 1;
                """;
            command.ExecuteNonQuery();
        }

        HoleChanges changes = new History(Database, _clock).Record("web", Findings("Json"));

        Assert.Empty(changes.New);
        Assert.Equal(new DateTimeOffset(2026, 11, 1, 8, 0, 0, TimeSpan.Zero), new History(Database, _clock).For("web")[0].FirstSeen);
    }

    [Fact]
    public void A_database_from_the_future_is_left_alone()
    {
        using (var connection = new SqliteConnection($"Data Source={Database}"))
        {
            connection.Open();
            using SqliteCommand command = connection.CreateCommand();
            command.CommandText = "PRAGMA user_version = 99";
            command.ExecuteNonQuery();
        }

        Assert.Contains("newer flarelock", Assert.Throws<InvalidDataException>(() => new History(Database, _clock)).Message, StringComparison.Ordinal);
    }
}
```
:::

:::solution Flarelock.Tests/CommandTests.cs (changed)
```csharp
using Microsoft.Data.Sqlite;

namespace Flarelock.Tests;

public sealed class CommandTests : IDisposable
{
    private readonly TemporaryFolder _folder = new();
    private readonly StringWriter _output = new() { NewLine = "\n" };

    public void Dispose()
    {
        SqliteConnection.ClearAllPools();        // Windows can't delete a file that's still open
        _folder.Dispose();
    }

    private History NewHistory() => new(Path.Combine(_folder.Path, "history.db"), TimeProvider.System);

    [Fact]
    public void List_counts_and_says_what_it_could_not_read()
    {
        _folder.Write("Web/Web.csproj", "");
        _folder.Write("Web/packages.lock.json", Samples.Web);
        _folder.Write("Tool/Tool.csproj", "");
        _folder.Write("Web/obj/Copy.csproj", "");

        int exitCode = new Commands(_output, TimeProvider.System).List(_folder.Path);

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

        Assert.Equal(ExitCode.Ok, new Commands(_output, TimeProvider.System).Why("Json", _folder.Path));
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

        Assert.Equal(exitCode, await new Commands(_output, TimeProvider.System).CheckAsync(Path.Combine(_folder.Path, "Web"), feed, NewHistory()));
        Assert.Contains(text, _output.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_folder_without_projects_is_not_ok()
    {
        using var http = new HttpClient(new FakeWeb());
        var feed = new NugetFeed(http, _folder.Path, TimeProvider.System);

        Assert.Equal(ExitCode.CouldNotCheck, await new Commands(_output, TimeProvider.System).CheckAsync(_folder.Path, feed, NewHistory()));
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why isn't the version part of a hole's identity?
> - What did the power cut do to the history, and what prevents it?
> - Why does the transaction start before the first read?
> - What are the two rules for migrations?
> - Why is a project that couldn't be read never recorded?

## Checkpoint

flarelock remembers, and one line tells you what changed. Next: [F1.5: Fix it, report it, ship it](/tracks/csharp-full-scale/f1-5-ship-it) turns findings into commands, and the program into a tool that runs every night.

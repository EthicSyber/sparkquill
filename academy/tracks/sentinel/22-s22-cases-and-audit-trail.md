---
title: "S22: Cases and audit trail"
group: "Arc 5: Sentinel as a service"
summary: EF Core + SQLite for alerts, cases and who-did-what.
---
## Why

S21's alerts live in memory: restart the service for an update and every alert, status and note is gone. That's the smaller problem. The bigger one shows up the first time something goes wrong:

- **"Who closed the takeover alert on mlopez, and why?"** S21 keeps the last person to touch an alert, and overwrites them when someone else does.
- **"Were these three alerts one incident?"** Real attacks raise several alerts (a brute force, then a takeover, then a login from a strange country). Analysts need to group them, own the group, and write down what happened.
- **"Can we prove nobody changed the record afterwards?"** After an incident, the record of what the team did is evidence: for management, for auditors, sometimes for a court. A record anyone can quietly edit proves nothing.

This lesson gives the service a database (SQLite, through **Entity Framework Core**), **cases** that group alerts, and an **audit trail**: one row for every action, recording who did what to what and when, written in the same transaction as the change itself, and impossible to change or delete afterwards, both in the program and in the database.

## Pseudocode

- Entities: `AlertRecord`, `Case` (with its alerts), `AuditEntry`.
- `SentinelDb`, a `DbContext`: the tables, their limits, an `Audit(...)` helper, and a refusal to save changed or deleted audit entries.
- Migrations: one that creates the tables, one that adds database triggers refusing `UPDATE` and `DELETE` on the audit table.
- A database sink saves every alert. The endpoints read and write the database, adding an audit entry for every change.
- New endpoints: `POST /cases`, `GET /cases/{id}`, `PATCH /cases/{id}` (close, with a summary), `GET /audit`.

## Code

This lesson starts from the end of S21, including its challenge.

### Step 1: packages and the EF Core tool

In the solution folder:

```text
$ dotnet add Sentinel.Service package Microsoft.EntityFrameworkCore.Sqlite --version 10.0.16
$ dotnet add Sentinel.Service package Microsoft.EntityFrameworkCore.Design --version 10.0.16
$ dotnet tool install --global dotnet-ef --version 10.0.16
```

The first is EF Core with its SQLite provider; the second is only used at design time, by the `dotnet ef` tool that the third command installs. The project file gains:

```xml
  <ItemGroup>
    <PackageReference Include="Microsoft.EntityFrameworkCore.Design" Version="10.0.16">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="10.0.16" />
  </ItemGroup>
```

`appsettings.json` gets a connection string, and EF Core's log of every SQL command is turned down to warnings (add `"Microsoft.EntityFrameworkCore.Database.Command": "Warning"` under `LogLevel`):

```json
  // The alert database (S22): a SQLite file next to the service. No password, so not a secret.
  "ConnectionStrings": {
    "Sentinel": "Data Source=sentinel.db"
  },
```

### Step 2: entities

Create a `Data` folder in `Sentinel.Service`. `Sentinel.Service/Data/Entities.cs`:

```csharp
namespace Sentinel.Service.Data;

// The database's tables, as classes. EF Core maps each class to a table and each property to a column.

// An alert, as stored. (Alert in Sentinel.Core is the detector's value; this is the team's record of it.)
public sealed class AlertRecord
{
    public int Id { get; set; }                       // meaning: a property named Id becomes the primary key
    public Severity Severity { get; set; }
    public required string Title { get; set; }
    public required string Detail { get; set; }
    public string? Subject { get; set; }
    public DateTimeOffset At { get; set; }
    public AlertStatus Status { get; set; } = AlertStatus.Open;
    public string? Note { get; set; }

    // meaning: a foreign key plus a navigation property. An alert belongs to at most one case.
    public int? CaseId { get; set; }
    public Case? Case { get; set; }
}

public enum CaseStatus { Open, Closed }

// A case groups alerts that are one incident, with an owner and, when closed, a summary.
public sealed class Case
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public CaseStatus Status { get; set; } = CaseStatus.Open;
    public required string Owner { get; set; }
    public DateTimeOffset OpenedAt { get; set; }
    public DateTimeOffset? ClosedAt { get; set; }
    public string? Summary { get; set; }
    public List<AlertRecord> Alerts { get; set; } = [];
}

// Who did what, to what, when. Rows are only ever added (see SentinelDb and the migration).
public sealed class AuditEntry
{
    public long Id { get; set; }
    public DateTimeOffset At { get; set; }
    public required string Actor { get; set; }    // an API key's name, never a value from the request body
    public required string Action { get; set; }   // such as "alert.status" or "case.opened"
    public required string Target { get; set; }   // such as "alert:2" or "case:1"
    public string? Detail { get; set; }
}
```

### Step 3: the `DbContext`

`Sentinel.Service/Data/SentinelDb.cs`:

```csharp
using Microsoft.EntityFrameworkCore;

namespace Sentinel.Service.Data;

// meaning: DbContext = a session with the database. DbSet<T> = a table you can query with LINQ
// and add to; SaveChanges writes everything that changed, in one transaction.
public sealed class SentinelDb(DbContextOptions<SentinelDb> options, TimeProvider time) : DbContext(options)
{
    public DbSet<AlertRecord> Alerts => Set<AlertRecord>();
    public DbSet<Case> Cases => Set<Case>();
    public DbSet<AuditEntry> AuditEntries => Set<AuditEntry>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        // Lengths go into the schema. SQLite itself stores text of any length, but the limits are
        // documented where the data lives, and a server database (PostgreSQL, SQL Server) enforces them.
        model.Entity<AlertRecord>(alert =>
        {
            alert.Property(a => a.Title).HasMaxLength(200);
            alert.Property(a => a.Detail).HasMaxLength(1000);
            alert.Property(a => a.Subject).HasMaxLength(200);
            alert.Property(a => a.Note).HasMaxLength(500);
            alert.Property(a => a.Severity).HasConversion<string>().HasMaxLength(10);   // "High", not 2
            alert.Property(a => a.Status).HasConversion<string>().HasMaxLength(20);
            alert.HasIndex(a => a.Status);
        });
        model.Entity<Case>(c =>
        {
            c.Property(x => x.Title).HasMaxLength(200);
            c.Property(x => x.Owner).HasMaxLength(100);
            c.Property(x => x.Summary).HasMaxLength(2000);
            c.Property(x => x.Status).HasConversion<string>().HasMaxLength(20);
            // Deleting a case must not delete its alerts' history; and the API never deletes cases anyway.
            c.HasMany(x => x.Alerts).WithOne(a => a.Case).OnDelete(DeleteBehavior.Restrict);
        });
        model.Entity<AuditEntry>(entry =>
        {
            entry.Property(e => e.Actor).HasMaxLength(100);
            entry.Property(e => e.Action).HasMaxLength(50);
            entry.Property(e => e.Target).HasMaxLength(50);
            entry.Property(e => e.Detail).HasMaxLength(1000);
            entry.HasIndex(e => e.Target);
        });
    }

    // Records an action. It's saved by the same SaveChanges as the change it describes, so the
    // two can't get separated: either both are in the database or neither is.
    public void Audit(string actor, string action, string target, string? detail = null) =>
        AuditEntries.Add(new AuditEntry { At = time.GetUtcNow(), Actor = actor, Action = action, Target = target, Detail = detail });

    // The first guard on the audit trail: this program never changes or deletes an entry.
    // (The second, in the database itself, is in the AuditAppendOnly migration.)
    public override int SaveChanges(bool acceptAllChangesOnSuccess)
    {
        RefuseAuditChanges();
        return base.SaveChanges(acceptAllChangesOnSuccess);
    }

    public override Task<int> SaveChangesAsync(bool acceptAllChangesOnSuccess, CancellationToken cancel = default)
    {
        RefuseAuditChanges();
        return base.SaveChangesAsync(acceptAllChangesOnSuccess, cancel);
    }

    private void RefuseAuditChanges()
    {
        if (ChangeTracker.Entries<AuditEntry>().Any(e => e.State is EntityState.Modified or EntityState.Deleted))
            throw new InvalidOperationException("The audit trail is append-only: entries can't be changed or deleted.");
    }
}
```

### Step 4: alerts into the database

`Sentinel.Service/Data/DatabaseAlertSink.cs`:

```csharp
using Microsoft.EntityFrameworkCore;

namespace Sentinel.Service.Data;

// Every alert that passes the de-duplicator, saved. This sink is a singleton (LiveDetector lives
// for the whole run) but a DbContext must not be shared or kept: so it asks the factory for a
// fresh, short-lived one per alert.
public sealed class DatabaseAlertSink(IDbContextFactory<SentinelDb> databases) : IAlertSink
{
    public void Write(Alert alert)
    {
        using SentinelDb db = databases.CreateDbContext();
        db.Alerts.Add(new AlertRecord
        {
            Severity = alert.Severity,
            Title = alert.Title,
            Detail = alert.Detail,
            Subject = alert.Subject,
            At = alert.At,
        });
        db.SaveChanges();
    }
}
```

S21's `AlertStore.cs` is replaced by the database: delete it. Its `AlertStatus` enum and the shapes the API sends and receives move to `Sentinel.Service/Contracts.cs`:

```csharp
using System.Text.Json.Serialization;
using Sentinel.Service.Data;

namespace Sentinel.Service;

// What the API sends and receives. Separate from the entities on purpose: the database can gain
// a column without the API changing shape, and the API never sends something by accident.

[JsonConverter(typeof(JsonStringEnumConverter<AlertStatus>))]
public enum AlertStatus { Open, Acknowledged, Resolved }

public sealed record AlertDto(
    int Id, string Severity, string Title, string Detail, string? Subject, DateTimeOffset At,
    AlertStatus Status, string? Note, int? CaseId)
{
    public static AlertDto From(AlertRecord a) =>
        new(a.Id, a.Severity.ToString(), a.Title, a.Detail, a.Subject, a.At, a.Status, a.Note, a.CaseId);
}

public sealed record CaseDto(
    int Id, string Title, string Status, string Owner, DateTimeOffset OpenedAt, DateTimeOffset? ClosedAt,
    string? Summary, List<AlertDto> Alerts, List<AuditDto> History);

public sealed record AuditDto(DateTimeOffset At, string Actor, string Action, string Target, string? Detail)
{
    public static AuditDto From(AuditEntry e) => new(e.At, e.Actor, e.Action, e.Target, e.Detail);
}

// Request bodies. Text, not enums, so a wrong value gets our own clear 400 (S21).
public sealed record AlertUpdate(string? Status, string? Note);
public sealed record NewCase(string? Title, List<int>? AlertIds);
public sealed record CaseUpdate(string? Status, string? Summary);
```

`LiveDetector` no longer takes an `AlertStore`: remove that constructor parameter and the line that subscribed `store.Add`. The database sink is one of the `IAlertSink`s it already passes alerts to.

### Step 5: registrations and migrations

In `Program.cs`, replace the `AlertStore` registration with the database, and register the new sink after the logging one:

```csharp
// The database (S22). AddDbContextFactory registers both a factory (a singleton, for the
// database sink) and SentinelDb itself as a scoped service (one per request, for the endpoints).
builder.Services.AddDbContextFactory<SentinelDb>(db =>
    db.UseSqlite(builder.Configuration.GetConnectionString("Sentinel")));

builder.Services.AddSingleton<IAlertSink, LoggerAlertSink>();
builder.Services.AddSingleton<IAlertSink, DatabaseAlertSink>();
```

After the startup validation, before `UseAuthentication`:

```csharp
// Bring the database up to date before anything uses it: create it, or apply new migrations.
using (IServiceScope scope = app.Services.CreateScope())
    scope.ServiceProvider.GetRequiredService<SentinelDb>().Database.Migrate();
```

and after `app.MapAlertsApi();`, add `app.MapCasesApi();` (Step 7). Now create the first migration, in `Sentinel.Service`:

```text
$ dotnet ef migrations add Initial
Build started...
Build succeeded.
Done. To undo this action, use 'ef migrations remove'
```

This writes C# into a `Migrations` folder: code that creates the three tables, with their columns, keys and indexes, as the model in `SentinelDb` describes them. Then an empty second migration for the triggers:

```text
$ dotnet ef migrations add AuditAppendOnly
```

Open the new `Migrations/<date>_AuditAppendOnly.cs` (the file name starts with the date and time you made it) and fill in `Up` and `Down`:

```csharp
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Sentinel.Service.Migrations
{
    // The second guard on the audit trail, in the database itself: any UPDATE or DELETE on
    // AuditEntries is refused, whichever program (or person with a SQL prompt) tries it.
    public partial class AuditAppendOnly : Migration
    {
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql("""
                CREATE TRIGGER AuditEntries_NoUpdate BEFORE UPDATE ON AuditEntries
                BEGIN SELECT RAISE(ABORT, 'The audit trail is append-only'); END;
                """);
            migrationBuilder.Sql("""
                CREATE TRIGGER AuditEntries_NoDelete BEFORE DELETE ON AuditEntries
                BEGIN SELECT RAISE(ABORT, 'The audit trail is append-only'); END;
                """);
        }

        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql("DROP TRIGGER AuditEntries_NoDelete;");
            migrationBuilder.Sql("DROP TRIGGER AuditEntries_NoUpdate;");
        }
    }
}
```

### Step 6: alert endpoints on the database

`Sentinel.Service/AlertsApi.cs`. `/ingest` is unchanged; the alert endpoints now use `SentinelDb`:

```csharp
using System.Security.Claims;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.EntityFrameworkCore;
using Sentinel.Service.Data;

namespace Sentinel.Service;

// The HTTP endpoints. Since S22 they read and write the database: SentinelDb is a SCOPED service,
// one per request, created and disposed by ASP.NET Core around each call.
public static class AlertsApi
{
    public const int MaxIngestBytes = 1024 * 1024;   // 1 MB of log lines per request
    public const int MaxNoteLength = 500;

    public static void MapAlertsApi(this IEndpointRouteBuilder app)
    {
        app.MapPost("/ingest", Ingest)
            .RequireAuthorization(Roles.Ingest)
            .RequireRateLimiting("ingest");

        RouteGroupBuilder alerts = app.MapGroup("/alerts").RequireAuthorization(Roles.Analyst);
        alerts.MapGet("/", ListAlerts);
        alerts.MapGet("/{id:int}", GetAlert);
        alerts.MapPatch("/{id:int}", UpdateAlert);
    }

    // Raised = alerts the rules raised, before repeats are held back (S13): re-sent lines raise again.
    public sealed record IngestResult(int Lines, int Events, int Ignored, int Malformed, int Raised);

    // POST /ingest, body = log lines as text/plain, in any format Sentinel knows. (Unchanged from S21.)
    private static async Task<Results<Ok<IngestResult>, BadRequest<string>, StatusCodeHttpResult>> Ingest(
        HttpRequest request, LiveDetector detector, CancellationToken cancel)
    {
        if (request.ContentType is not { } type || !type.StartsWith("text/plain", StringComparison.OrdinalIgnoreCase))
            return TypedResults.StatusCode(StatusCodes.Status415UnsupportedMediaType);
        if (request.ContentLength is > MaxIngestBytes)
            return TypedResults.StatusCode(StatusCodes.Status413PayloadTooLarge);

        using var reader = new StreamReader(request.Body);
        char[] buffer = new char[MaxIngestBytes + 1];
        int read = await reader.ReadBlockAsync(buffer, cancel);
        if (read > MaxIngestBytes)
            return TypedResults.StatusCode(StatusCodes.Status413PayloadTooLarge);
        string[] lines = new string(buffer, 0, read).TrimEnd('\r', '\n').Split('\n', StringSplitOptions.TrimEntries);

        string? first = lines.FirstOrDefault(l => l.Length > 0 && !l.StartsWith('#'));
        if (first is null || LogFormats.Detect(first) is not { } parser)
            return TypedResults.BadRequest($"No parser recognizes these lines. Known formats: {LogFormats.Names}");

        int events = 0, ignored = 0, malformed = 0, raised = 0;
        foreach (string line in lines)
        {
            switch (parser.Parse(line))
            {
                case ParseResult.Parsed(var evt):
                    events++;
                    raised += detector.Process(evt);
                    break;
                case ParseResult.Ignored:
                    ignored++;
                    detector.CountIgnored();
                    break;
                case ParseResult.Malformed bad:
                    malformed++;
                    detector.CountMalformed(bad.Reason);
                    break;
            }
        }
        return TypedResults.Ok(new IngestResult(lines.Length, events, ignored, malformed, raised));
    }

    // GET /alerts?severity=High&status=Open&limit=20, newest first.
    private static async Task<Results<Ok<List<AlertDto>>, ValidationProblem>> ListAlerts(
        SentinelDb db, Severity? severity, AlertStatus? status, int? limit, CancellationToken cancel)
    {
        if (limit is < 1 or > 500)
            return TypedResults.ValidationProblem(new Dictionary<string, string[]> { ["limit"] = ["From 1 to 500."] });

        // meaning: IQueryable = a query not yet run. Each Where adds to the SQL; nothing is read
        // until ToListAsync, and then only the matching rows come back from the database.
        IQueryable<AlertRecord> query = db.Alerts.AsNoTracking();
        if (severity is not null) query = query.Where(a => a.Severity == severity);
        if (status is not null) query = query.Where(a => a.Status == status);
        List<AlertRecord> rows = await query.OrderByDescending(a => a.Id).Take(limit ?? 100).ToListAsync(cancel);
        return TypedResults.Ok(rows.Select(AlertDto.From).ToList());
    }

    private static async Task<Results<Ok<AlertDto>, NotFound>> GetAlert(int id, SentinelDb db, CancellationToken cancel) =>
        await db.Alerts.AsNoTracking().FirstOrDefaultAsync(a => a.Id == id, cancel) is { } alert
            ? TypedResults.Ok(AlertDto.From(alert))
            : TypedResults.NotFound();

    // PATCH /alerts/7  { "status": "Acknowledged", "note": "Looking into it" }
    private static async Task<Results<Ok<AlertDto>, ValidationProblem, NotFound, Conflict<string>>> UpdateAlert(
        int id, AlertUpdate update, SentinelDb db, ClaimsPrincipal user, CancellationToken cancel)
    {
        Dictionary<string, string[]> errors = [];
        if (!Enum.TryParse(update.Status, ignoreCase: true, out AlertStatus status) || !Enum.IsDefined(status))
            errors["status"] = ["Required: Open, Acknowledged or Resolved."];
        if (update.Note is { Length: > MaxNoteLength })
            errors["note"] = [$"At most {MaxNoteLength} characters."];
        if (errors.Count > 0)
            return TypedResults.ValidationProblem(errors);

        AlertRecord? alert = await db.Alerts.FirstOrDefaultAsync(a => a.Id == id, cancel);
        if (alert is null) return TypedResults.NotFound();
        if (status < alert.Status || alert.Status == AlertStatus.Resolved)
            return TypedResults.Conflict($"Alert {id} is {alert.Status}; it can't become {status}.");

        string by = user.Identity?.Name ?? "unknown";
        db.Audit(by, "alert.status", $"alert:{id}", $"{alert.Status} -> {status}" + (update.Note is null ? "" : $": {update.Note}"));
        alert.Status = status;
        alert.Note = update.Note ?? alert.Note;
        await db.SaveChangesAsync(cancel);   // the change and its audit entry, in one transaction
        return TypedResults.Ok(AlertDto.From(alert));
    }
}
```

### Step 7: cases and the audit trail

`Sentinel.Service/CasesApi.cs`:

```csharp
using System.Security.Claims;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.EntityFrameworkCore;
using Sentinel.Service.Data;

namespace Sentinel.Service;

// Cases group alerts that are one incident. Every change leaves an audit entry.
public static class CasesApi
{
    public static void MapCasesApi(this IEndpointRouteBuilder app)
    {
        RouteGroupBuilder cases = app.MapGroup("/cases").RequireAuthorization(Roles.Analyst);
        cases.MapPost("/", OpenCase);
        cases.MapGet("/{id:int}", GetCase);
        cases.MapPatch("/{id:int}", CloseCase);

        app.MapGet("/audit", ListAudit).RequireAuthorization(Roles.Analyst);
    }

    // POST /cases  { "title": "...", "alertIds": [1, 2] }
    private static async Task<Results<Created<CaseDto>, ValidationProblem, Conflict<string>>> OpenCase(
        NewCase request, SentinelDb db, ClaimsPrincipal user, TimeProvider time, CancellationToken cancel)
    {
        Dictionary<string, string[]> errors = [];
        if (string.IsNullOrWhiteSpace(request.Title) || request.Title.Length > 200)
            errors["title"] = ["Required, at most 200 characters."];
        if (request.AlertIds is not { Count: > 0 and <= 100 })
            errors["alertIds"] = ["Between 1 and 100 alert ids."];
        if (errors.Count > 0)
            return TypedResults.ValidationProblem(errors);

        List<int> ids = [.. request.AlertIds!.Distinct()];
        List<AlertRecord> alerts = await db.Alerts.Where(a => ids.Contains(a.Id)).ToListAsync(cancel);
        int[] missing = [.. ids.Except(alerts.Select(a => a.Id))];
        if (missing.Length > 0)
            return TypedResults.ValidationProblem(new Dictionary<string, string[]> { ["alertIds"] = [$"No such alert: {string.Join(", ", missing)}"] });
        if (alerts.FirstOrDefault(a => a.CaseId is not null) is { } taken)
            return TypedResults.Conflict($"Alert {taken.Id} is already in case {taken.CaseId}.");

        string by = user.Identity?.Name ?? "unknown";
        var opened = new Case { Title = request.Title!, Owner = by, OpenedAt = time.GetUtcNow(), Alerts = alerts };
        db.Cases.Add(opened);
        await db.SaveChangesAsync(cancel);   // first save: the database gives the case its id

        db.Audit(by, "case.opened", $"case:{opened.Id}", $"{opened.Title} (alerts {string.Join(", ", ids)})");
        foreach (AlertRecord alert in alerts)
            db.Audit(by, "alert.case", $"alert:{alert.Id}", $"added to case {opened.Id}");
        await db.SaveChangesAsync(cancel);

        CaseDto dto = await LoadCase(db, opened.Id, cancel) ?? throw new InvalidOperationException("Case vanished");
        return TypedResults.Created($"/cases/{opened.Id}", dto);
    }

    private static async Task<Results<Ok<CaseDto>, NotFound>> GetCase(int id, SentinelDb db, CancellationToken cancel) =>
        await LoadCase(db, id, cancel) is { } dto ? TypedResults.Ok(dto) : TypedResults.NotFound();

    // PATCH /cases/1  { "status": "Closed", "summary": "..." }: closing resolves every alert in it.
    private static async Task<Results<Ok<CaseDto>, ValidationProblem, NotFound, Conflict<string>>> CloseCase(
        int id, CaseUpdate update, SentinelDb db, ClaimsPrincipal user, TimeProvider time, CancellationToken cancel)
    {
        Dictionary<string, string[]> errors = [];
        if (!string.Equals(update.Status, nameof(CaseStatus.Closed), StringComparison.OrdinalIgnoreCase))
            errors["status"] = ["Only \"Closed\" can be set: cases are opened with POST /cases."];
        if (string.IsNullOrWhiteSpace(update.Summary) || update.Summary.Length > 2000)
            errors["summary"] = ["Required when closing a case (what happened, what was done), at most 2000 characters."];
        if (errors.Count > 0)
            return TypedResults.ValidationProblem(errors);

        // meaning: Include = load the related alerts in the same query (a JOIN), not one query per alert.
        Case? found = await db.Cases.Include(c => c.Alerts).FirstOrDefaultAsync(c => c.Id == id, cancel);
        if (found is null) return TypedResults.NotFound();
        if (found.Status == CaseStatus.Closed) return TypedResults.Conflict($"Case {id} is already closed.");

        string by = user.Identity?.Name ?? "unknown";
        found.Status = CaseStatus.Closed;
        found.ClosedAt = time.GetUtcNow();
        found.Summary = update.Summary;
        db.Audit(by, "case.closed", $"case:{id}", update.Summary);
        foreach (AlertRecord alert in found.Alerts.Where(a => a.Status != AlertStatus.Resolved))
        {
            db.Audit(by, "alert.status", $"alert:{alert.Id}", $"{alert.Status} -> Resolved: case {id} closed");
            alert.Status = AlertStatus.Resolved;
        }
        await db.SaveChangesAsync(cancel);
        return TypedResults.Ok((await LoadCase(db, id, cancel))!);
    }

    // GET /audit?target=alert:2&limit=50, newest first.
    private static async Task<Ok<List<AuditDto>>> ListAudit(SentinelDb db, string? target, int? limit, CancellationToken cancel)
    {
        IQueryable<AuditEntry> query = db.AuditEntries.AsNoTracking();
        if (target is not null) query = query.Where(e => e.Target == target);
        List<AuditEntry> rows = await query.OrderByDescending(e => e.Id).Take(Math.Clamp(limit ?? 100, 1, 500)).ToListAsync(cancel);
        return TypedResults.Ok(rows.Select(AuditDto.From).ToList());
    }

    // A case with its alerts and the history of the case and of each of its alerts, oldest first.
    private static async Task<CaseDto?> LoadCase(SentinelDb db, int id, CancellationToken cancel)
    {
        Case? c = await db.Cases.AsNoTracking().Include(x => x.Alerts).FirstOrDefaultAsync(x => x.Id == id, cancel);
        if (c is null) return null;
        List<string> targets = [$"case:{id}", .. c.Alerts.Select(a => $"alert:{a.Id}")];
        List<AuditEntry> history = await db.AuditEntries.AsNoTracking()
            .Where(e => targets.Contains(e.Target)).OrderBy(e => e.Id).ToListAsync(cancel);
        return new CaseDto(c.Id, c.Title, c.Status.ToString(), c.Owner, c.OpenedAt, c.ClosedAt, c.Summary,
            [.. c.Alerts.OrderBy(a => a.Id).Select(AlertDto.From)], [.. history.Select(AuditDto.From)]);
    }
}
```

## Run it

Start the service (`dotnet run` in `Sentinel.Service`). The first time, the log shows the database being created:

```text
09:58:20 info: Microsoft.EntityFrameworkCore.Migrations[20402] Applying migration '20261222095620_Initial'.
09:58:20 info: Microsoft.EntityFrameworkCore.Migrations[20402] Applying migration '20261222095626_AuditAppendOnly'.
```

With the keys from S21 and the `attack.txt` file, plus a credential-stuffing burst in `stuffing.txt`:

```text
2026-12-22T10:05:01Z FAIL user=akim ip=192.0.2.77 method=password
2026-12-22T10:05:02Z FAIL user=bnoor ip=192.0.2.77 method=password
2026-12-22T10:05:03Z FAIL user=cdiaz ip=192.0.2.77 method=password
2026-12-22T10:05:04Z FAIL user=dpatel ip=192.0.2.77 method=password
2026-12-22T10:05:05Z FAIL user=eholt ip=192.0.2.77 method=password
```

an analyst works an incident from start to finish (as in S21, each `curl` also had `-w ' -> %{http_code}\n'`). After the `/audit` request the service was stopped, and the database file was opened with the `sqlite3` command-line tool:

```text
$ curl -s -H "X-Api-Key: $INGEST" -H 'Content-Type: text/plain' --data-binary @attack.txt $API/ingest
{"lines":6,"events":6,"ignored":0,"malformed":0,"raised":2} -> 200

$ curl -s -H "X-Api-Key: $INGEST" -H 'Content-Type: text/plain' --data-binary @stuffing.txt $API/ingest
{"lines":5,"events":5,"ignored":0,"malformed":0,"raised":1} -> 200

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Acknowledged","note":"On it"}' $API/alerts/2
{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Acknowledged","note":"On it","caseId":null} -> 200

$ curl -s -i -X POST -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"title":"mlopez account takeover","alertIds":[1,2]}' $API/cases
HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8
Server: Kestrel
Location: /cases/1
Transfer-Encoding: chunked

{"id":1,"title":"mlopez account takeover","status":"Open","owner":"analyst-sam","openedAt":"2026-12-22T09:58:26.5980906+00:00","closedAt":null,"summary":null,"alerts":[{"id":1,"severity":"Medium","title":"Brute force","detail":"mlopez, 5 failures in 8s from 198.51.100.40","subject":"mlopez","at":"2026-12-22T10:00:09+00:00","status":"Open","note":null,"caseId":1},{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Acknowledged","note":"On it","caseId":1}],"history":[{"at":"2026-12-22T09:58:26.4392567+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:2","detail":"Open -> Acknowledged: On it"},{"at":"2026-12-22T09:58:26.6795405+00:00","actor":"analyst-sam","action":"case.opened","target":"case:1","detail":"mlopez account takeover (alerts 1, 2)"},{"at":"2026-12-22T09:58:26.6798393+00:00","actor":"analyst-sam","action":"alert.case","target":"alert:1","detail":"added to case 1"},{"at":"2026-12-22T09:58:26.6799706+00:00","actor":"analyst-sam","action":"alert.case","target":"alert:2","detail":"added to case 1"}]}
$ curl -s -X POST -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"title":"Again","alertIds":[2,3]}' $API/cases
"Alert 2 is already in case 1." -> 409

$ curl -s -X POST -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"title":"Typo","alertIds":[3,99]}' $API/cases
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"alertIds":["No such alert: 99"]}} -> 400

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Closed"}' $API/cases/1
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"summary":["Required when closing a case (what happened, what was done), at most 2000 characters."]}} -> 400

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Closed","summary":"Password sprayed then guessed from 198.51.100.40. Password reset, sessions revoked, MFA enforced."}' $API/cases/1
{"id":1,"title":"mlopez account takeover","status":"Closed","owner":"analyst-sam","openedAt":"2026-12-22T09:58:26.5980906+00:00","closedAt":"2026-12-22T09:58:26.9095892+00:00","summary":"Password sprayed then guessed from 198.51.100.40. Password reset, sessions revoked, MFA enforced.","alerts":[{"id":1,"severity":"Medium","title":"Brute force","detail":"mlopez, 5 failures in 8s from 198.51.100.40","subject":"mlopez","at":"2026-12-22T10:00:09+00:00","status":"Resolved","note":null,"caseId":1},{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Resolved","note":"On it","caseId":1}],"history":[{"at":"2026-12-22T09:58:26.4392567+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:2","detail":"Open -> Acknowledged: On it"},{"at":"2026-12-22T09:58:26.6795405+00:00","actor":"analyst-sam","action":"case.opened","target":"case:1","detail":"mlopez account takeover (alerts 1, 2)"},{"at":"2026-12-22T09:58:26.6798393+00:00","actor":"analyst-sam","action":"alert.case","target":"alert:1","detail":"added to case 1"},{"at":"2026-12-22T09:58:26.6799706+00:00","actor":"analyst-sam","action":"alert.case","target":"alert:2","detail":"added to case 1"},{"at":"2026-12-22T09:58:26.9096992+00:00","actor":"analyst-sam","action":"case.closed","target":"case:1","detail":"Password sprayed then guessed from 198.51.100.40. Password reset, sessions revoked, MFA enforced."},{"at":"2026-12-22T09:58:26.9100044+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:1","detail":"Open -> Resolved: case 1 closed"},{"at":"2026-12-22T09:58:26.9100524+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:2","detail":"Acknowledged -> Resolved: case 1 closed"}]} -> 200

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Closed","summary":"again"}' $API/cases/1
"Case 1 is already closed." -> 409

$ curl -s -H "X-Api-Key: $ANALYST" "$API/audit?limit=3"
[{"at":"2026-12-22T09:58:26.9100524+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:2","detail":"Acknowledged -> Resolved: case 1 closed"},{"at":"2026-12-22T09:58:26.9100044+00:00","actor":"analyst-sam","action":"alert.status","target":"alert:1","detail":"Open -> Resolved: case 1 closed"},{"at":"2026-12-22T09:58:26.9096992+00:00","actor":"analyst-sam","action":"case.closed","target":"case:1","detail":"Password sprayed then guessed from 198.51.100.40. Password reset, sessions revoked, MFA enforced."}] -> 200

$ sqlite3 Sentinel.Service/sentinel.db "UPDATE AuditEntries SET Actor = 'someone-else' WHERE Id = 1"
Error: stepping, The audit trail is append-only (19)

$ sqlite3 Sentinel.Service/sentinel.db "DELETE FROM AuditEntries"
Error: stepping, The audit trail is append-only (19)

$ sqlite3 Sentinel.Service/sentinel.db "SELECT Id, Actor, Action, Target FROM AuditEntries"
1|analyst-sam|alert.status|alert:2
2|analyst-sam|case.opened|case:1
3|analyst-sam|alert.case|alert:1
4|analyst-sam|alert.case|alert:2
5|analyst-sam|case.closed|case:1
6|analyst-sam|alert.status|alert:1
7|analyst-sam|alert.status|alert:2

$ curl -s -H "X-Api-Key: $ANALYST" "$API/alerts?status=Open"
[{"id":3,"severity":"Medium","title":"Credential stuffing","detail":"192.0.2.77 tried 5 accounts in 4s","subject":"192.0.2.77","at":"2026-12-22T10:05:05+00:00","status":"Open","note":null,"caseId":null}] -> 200
```

Follow the story:

- Two ingests make three alerts. The analyst acknowledges the takeover, then opens a case for alerts 1 and 2: **201 Created**, with a `Location` header pointing at the new case, and the case's history already showing the acknowledgement from before the case existed.
- Alert 2 can't join a second case (**409**), and a case can't name an alert that doesn't exist (**400**, saying which).
- Closing needs a summary (**400** without one). Closing resolves both alerts, and every change is in the history: who, what, from which status to which.
- Closing twice is a **409**.
- Straight into the database file, past the program: `UPDATE` and `DELETE` on the audit table are refused by the triggers. The seven entries are still there.
- After a restart (`No migrations were applied. The database is already up to date.` in the log), alert 3 is still open, waiting for someone.

## How it works

### Entities, the context and LINQ to SQL

An **entity** is a class EF Core maps to a table. Conventions do most of the work: `Id` is the primary key (and SQLite numbers it automatically), `int? CaseId` plus `Case? Case` is a nullable foreign key, `List<AlertRecord> Alerts` is the other side of it. `OnModelCreating` adds what conventions can't guess: lengths, enums stored as text, indexes, what deleting a case does.

A `DbSet<T>` is an `IQueryable<T>`: `Where`, `OrderByDescending` and `Take` don't run in C#; EF translates them to SQL, and only the matching rows come back. `AsNoTracking()` is for reads: EF doesn't keep a copy of each row to detect changes, which is faster and uses less memory. Without it (in the `PATCH` handlers), EF remembers what it loaded, so changing `alert.Status` and calling `SaveChangesAsync` writes an `UPDATE` for exactly that column.

### Migrations

The database's shape is code, versioned with the rest. `dotnet ef migrations add` compares the model with the last snapshot and writes the difference as a migration; `Database.Migrate()` applies the ones the database hasn't seen yet, recording each in a `__EFMigrationsHistory` table. That's why the second start applied nothing. Migrating at startup suits a single service with its own SQLite file. With several instances sharing a server database, teams usually run migrations as a separate deployment step instead.

`migrationBuilder.Sql(...)` runs any SQL, which is how a migration can do things EF's model doesn't describe, like triggers.

### Scoped contexts, and the factory

A `DbContext` is a unit of work: it tracks what it loaded, isn't thread-safe, and should live briefly. ASP.NET Core creates a **scope** for each request, and `SentinelDb` is registered as **scoped**, so each request gets its own and it's disposed when the request ends. That's why endpoints can simply ask for `SentinelDb db`.

`DatabaseAlertSink` is different: it's a singleton, called from the log worker's thread. Taking a scoped `SentinelDb` in its constructor would keep one context forever, shared by every alert: the captive dependency from S20's pitfall (and the host refuses to start in Development if you try). Instead it takes `IDbContextFactory<SentinelDb>` and makes a fresh context for each alert.

### An audit trail that means something

Three properties make the audit trail evidence rather than decoration:

- **Complete and atomic.** Every handler that changes something adds its audit entry to the **same** `SaveChangesAsync`. EF wraps one `SaveChanges` in a transaction, so the change and its record are saved together or not at all. A change without a record, or a record of a change that didn't happen, can't occur.
- **Attributed.** `Actor` comes from the API key's name (S21), never from the request.
- **Append-only, twice.** `SentinelDb` refuses to save a modified or deleted `AuditEntry`: that stops bugs and careless code in this program. The triggers stop everything else that goes through SQLite, including a person with a SQL prompt.

Neither stops someone who can replace the database file, or drop the triggers first. For that, audit entries have to leave the machine (shipped to a separate log store that this service can write to but not change), or be made **tamper-evident**, each entry carrying a hash of the one before it, so any edit breaks the chain. The S25 extra on hashing builds the tools for that.

> [!PITFALL]
> **One `SaveChanges` for the change, another for the audit.** If the program crashes between them, or the second one fails, the database holds a change nobody recorded. Add both, then save once. (`OpenCase` saves twice only because the case needs its id before the audit entry can name it; both saves happen before the response, and a failure in the second is an error the client sees.)

> [!PITFALL]
> **Sharing a `DbContext` across threads.** A context is not thread-safe, and two requests using one at the same time fail in confusing ways, or worse, appear to work. One per request (scoped), or one per unit of work from a factory.

> [!NOTE]
> The API never deletes anything: alerts are resolved, cases are closed. In a security tool, "delete" is almost always the wrong verb. If data must eventually go (a retention policy, a privacy request), that's a deliberate, audited job of its own, not an endpoint.

> [!INTERVIEW]
> "How would you design an audit log?" Record actor, action, target, time and detail for every state change; take the actor from authentication; write the entry in the same transaction as the change; make it append-only in the application and in the database (triggers or permissions that only allow INSERT); and for tamper evidence, chain entries with hashes or ship them to a separate write-once store the application can't modify.

> [!CHALLENGE]
> 1. Add `GET /cases?status=Open`: newest first, with each case's number of alerts and of alerts not yet resolved, without loading the alerts themselves.
> 2. Write tests that prove both guards on the audit trail: the program refuses to save a changed entry, and the database refuses a raw `DELETE`. Use a temporary SQLite file and the real migrations.
> 3. Think about it: the triggers refuse `UPDATE` and `DELETE`. What can someone with write access to `sentinel.db` still do, and where would you keep the audit trail to stop them?

> [!CHECK]
> - What does `dotnet ef migrations add` produce, and what applies it?
> - Why is `SentinelDb` scoped, and why does the database sink use a factory?
> - Why must an audit entry be saved in the same `SaveChanges` as the change?
> - What do the two guards on the audit trail each protect against?

## Solution: a case list, guard tests, and the file

Try the challenge before reading this.

**1.** In `CasesApi.cs`, map `cases.MapGet("/", ListCases);` and add:

```csharp
    // Challenge 1: GET /cases?status=Open, newest first, with how many alerts each has.
    public sealed record CaseSummary(int Id, string Title, string Status, string Owner, DateTimeOffset OpenedAt, int Alerts, int OpenAlerts);

    private static async Task<Results<Ok<List<CaseSummary>>, ValidationProblem>> ListCases(
        SentinelDb db, string? status, CancellationToken cancel)
    {
        IQueryable<Case> query = db.Cases.AsNoTracking();
        if (status is not null)
        {
            if (!Enum.TryParse(status, ignoreCase: true, out CaseStatus wanted) || !Enum.IsDefined(wanted))
                return TypedResults.ValidationProblem(new Dictionary<string, string[]> { ["status"] = ["Open or Closed."] });
            query = query.Where(c => c.Status == wanted);
        }
        // meaning: a Select into a new object = a projection. EF turns it into one SQL query with
        // COUNT subqueries; the alerts themselves are never loaded.
        List<CaseSummary> rows = await query
            .OrderByDescending(c => c.Id)
            .Select(c => new CaseSummary(c.Id, c.Title, c.Status.ToString(), c.Owner, c.OpenedAt,
                c.Alerts.Count, c.Alerts.Count(a => a.Status != AlertStatus.Resolved)))
            .Take(100)
            .ToListAsync(cancel);
        return TypedResults.Ok(rows);
    }
```

After opening the mlopez case and resolving one of its two alerts:

```text
$ curl -s -H "X-Api-Key: $ANALYST" "$API/cases?status=Open"
[{"id":1,"title":"mlopez account takeover","status":"Open","owner":"analyst-sam","openedAt":"2026-12-22T09:58:13.7762503+00:00","alerts":2,"openAlerts":1}]
```

**2.** `Sentinel.Tests/AuditTrailTests.cs` (the test project already references `Sentinel.Service`, so it has EF Core and the migrations):

```csharp
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Sentinel.Service.Data;

namespace Sentinel.Tests;

// Challenge 2: both guards on the audit trail, tested against a real SQLite database file
// built by the real migrations.
public sealed class AuditTrailTests : IDisposable
{
    private readonly string _file = Path.Combine(Path.GetTempPath(), $"audit-test-{Guid.NewGuid():N}.db");

    private SentinelDb Open()
    {
        var options = new DbContextOptionsBuilder<SentinelDb>().UseSqlite($"Data Source={_file};Pooling=False").Options;
        var db = new SentinelDb(options, TimeProvider.System);
        db.Database.Migrate();
        return db;
    }

    public void Dispose() => File.Delete(_file);

    [Fact]
    public void The_program_refuses_to_change_an_entry()
    {
        using SentinelDb db = Open();
        db.Audit("tester", "test.action", "alert:1", "original");
        db.SaveChanges();

        db.AuditEntries.Single().Detail = "rewritten";

        var refused = Assert.Throws<InvalidOperationException>(() => db.SaveChanges());
        Assert.Contains("append-only", refused.Message);
    }

    [Fact]
    public void The_database_refuses_raw_sql_too()
    {
        using SentinelDb db = Open();
        db.Audit("tester", "test.action", "alert:1");
        db.SaveChanges();

        // Around EF entirely, as someone with a SQL prompt would.
        var refused = Assert.Throws<SqliteException>(() => db.Database.ExecuteSqlRaw("DELETE FROM AuditEntries"));
        Assert.Contains("append-only", refused.Message);
        Assert.Equal(1, db.AuditEntries.Count());
    }

    [Fact]
    public void Adding_entries_is_still_fine()
    {
        using SentinelDb db = Open();
        db.Audit("tester", "one", "case:1");
        db.SaveChanges();
        db.Audit("tester", "two", "case:1");
        db.SaveChanges();

        Assert.Equal(["one", "two"], db.AuditEntries.OrderBy(e => e.Id).Select(e => e.Action));
    }
}
```

`Pooling=False` makes SQLite close the file when the context is disposed, so `Dispose` can delete it. The S21 API tests also need a database now: each one sets `ConnectionStrings:Sentinel` to its own temporary file, and the acknowledgement test checks the audit trail instead of `updatedBy`. 61 tests pass.

**3.** Almost anything: drop the triggers and then edit, copy the file somewhere, edit it and copy it back, or delete it. File permissions and backups help, but anyone who controls the machine controls the file. An audit trail that must survive that has to be somewhere this service, and whoever has broken into it, can't rewrite: shipped as it's written to a separate system (a central log platform, a write-once storage bucket) where the service's credentials can add but not change or delete. That's also why attackers so often go for the logs first, and why S17 alerts when a log goes quiet.

## Checkpoint

S22 done: alerts, cases and the audit trail live in a SQLite database created and upgraded by migrations; analysts group alerts into cases, close them with a summary, and every action is recorded with who did it, in the same transaction, in a table that neither the program nor a SQL prompt can change. Next: **S23, Securing Sentinel itself**.

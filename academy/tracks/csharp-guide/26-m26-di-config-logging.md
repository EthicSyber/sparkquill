---
title: "M26: DI, configuration and logging"
group: "Part 5: Building apps"
summary: The generic host, dependency injection and lifetimes, configuration sources, the options pattern, user secrets, and structured logging.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- What dependency injection is, and how .NET's container builds your objects for you
- The three lifetimes (singleton, scoped, transient), and the one mistake to avoid with them
- The generic host, which sets up configuration, logging and services in one place
- Configuration from `appsettings.json`, per-environment files, environment variables and the command line
- The options pattern: settings as typed classes, checked when the app starts
- User secrets, for values that must never be committed
- Structured logging with `ILogger`, log levels and filters

Step 2 of the Expense Tracker: the command-line app is started through the host, it keeps its expenses in a JSON file between runs, a setting chooses where, and the app writes logs you can switch on when something goes wrong.

## Wiring by hand

Here is how the M25 command-line app built its objects:

```csharp
// excerpt: M25's Program.cs
var store = new InMemoryExpenseStore();
await SampleData.SeedAsync(store);
var commands = new Commands(new ExpenseService(store, TimeProvider.System), Console.Out);
```

That's fine for four objects. But every new feature adds to it: a logger for the service, a logger for the store, a file path for the store from a setting, a different store in tests. Soon `Program.cs` is a long list of `new` calls in exactly the right order, repeated in the web API (M27) and again in the web UI (M29).

The classes already did the important part. `ExpenseService` doesn't create its store; it asks for one in its constructor. That is **dependency injection**: an object is *given* the things it depends on instead of making them. What's missing is something to do the giving.

## The service container

A **service container** keeps a list of which class to use for which type, and how long each object should live. You **register** services once, then **resolve** the one you want, and the container calls constructors for you, building whatever those constructors ask for first.

This small program (a file-based app, so `dotnet run lifetimes.cs` runs it) registers three classes and asks for a `Receipt` twice in each of two scopes:

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.16
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddSingleton<Clock>();      // one for the whole app
services.AddScoped<Basket>();        // one per scope (a request, a command)
services.AddTransient<Receipt>();    // a new one every time it's asked for

using ServiceProvider provider = services.BuildServiceProvider();

for (int request = 1; request <= 2; request++)
{
    using IServiceScope scope = provider.CreateScope();
    var a = scope.ServiceProvider.GetRequiredService<Receipt>();
    var b = scope.ServiceProvider.GetRequiredService<Receipt>();
    Console.WriteLine($"request {request}: {a}");
    Console.WriteLine($"request {request}: {b}");
}

class Clock { static int s_count; public int Id { get; } = ++s_count; }
class Basket { static int s_count; public int Id { get; } = ++s_count; }

// The container builds a Receipt by calling its constructor with a Clock and a Basket.
class Receipt(Clock clock, Basket basket)
{
    static int s_count;
    public int Id { get; } = ++s_count;
    public override string ToString() => $"receipt {Id}, basket {basket.Id}, clock {clock.Id}";
}
```

```text
request 1: receipt 1, basket 1, clock 1
request 1: receipt 2, basket 1, clock 1
request 2: receipt 3, basket 2, clock 1
request 2: receipt 4, basket 2, clock 1
```

No `new Receipt(...)` anywhere: the container saw that `Receipt` needs a `Clock` and a `Basket`, and supplied them. The numbers show the three **lifetimes**:

| Lifetime | Register with | One instance per | Use it for |
|---|---|---|---|
| Singleton | `AddSingleton` | app | things that hold shared state or are expensive to make: a store, a cache, a `TimeProvider` |
| Scoped | `AddScoped` | scope | a unit of work: one web request, one command; a database context (M28) |
| Transient | `AddTransient` | request for it | small, stateless helpers |

A **scope** is a boundary you create, with `CreateScope()`. A web server creates one per HTTP request for you (M27). Scoped objects are shared inside the scope and disposed when it ends.

### The captive dependency

One rule: a service must not depend on a service with a *shorter* lifetime. If a singleton takes a scoped service in its constructor, that scoped object gets captured, and lives as long as the app, used by every request at once. For a database context that means data from one user's request leaking into another's.

The container can check this for you, and the host turns the check on in the Development environment. Registering `Commands` (which takes the scoped `ExpenseService`) as a singleton by mistake stops the app at start-up:

```text
$ DOTNET_ENVIRONMENT=Development dotnet run --project src/ExpenseTracker.Cli
Unhandled exception. System.AggregateException: Some services are not able to be constructed (...)
 ---> System.InvalidOperationException: Cannot consume scoped service 'ExpenseTracker.Core.Services.ExpenseService' from singleton 'ExpenseTracker.Cli.Commands'.
```

> [!PITFALL]
> That check only runs in Development, by default. Run your app in Development while you work on it (the next sections show how), or the mistake only shows itself as strange bugs in production.

## Registering Core's services

Every app that uses Core needs the same registrations, so Core provides them as one **extension method** on `IServiceCollection`. An app then calls `AddExpenseTracker(configuration)` and is done:

```csharp
// src/ExpenseTracker.Core/DependencyInjection.cs
using ExpenseTracker.Core.Services;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Core;

public static class DependencyInjection
{
    /// <summary>Registers everything Core provides, set up from the "ExpenseTracker" configuration section.</summary>
    public static IServiceCollection AddExpenseTracker(this IServiceCollection services, IConfiguration configuration)
    {
        services.AddOptions<ExpenseTrackerOptions>()
            .Bind(configuration.GetSection(ExpenseTrackerOptions.Section))
            .Validate(o => o.DataFile is null || o.DataFile.Trim().Length > 0,
                "ExpenseTracker:DataFile can't be blank. Leave it out to use the default location.")
            .ValidateOnStart();

        services.TryAddSingleton(TimeProvider.System);   // a test can register a fake one first

        // One store for the whole app: it holds the data.
        services.AddSingleton<IExpenseStore>(sp =>
        {
            var options = sp.GetRequiredService<IOptions<ExpenseTrackerOptions>>().Value;
            return options.Storage switch
            {
                StorageKind.JsonFile => new JsonFileExpenseStore(
                    options.DataFile ?? ExpenseTrackerOptions.DefaultDataFile, sp.GetRequiredService<ILogger<JsonFileExpenseStore>>()),
                _ => new InMemoryExpenseStore(),
            };
        });

        // A new service for each unit of work (a command, a web request).
        services.AddScoped<ExpenseService>();

        services.AddHostedService<SampleDataSeeder>();
        return services;
    }
}
```

A few things to notice:

- `TryAddSingleton` registers only if nothing is registered for that type yet, so a test can put a fake clock in first.
- The store is registered with a **factory** (a lambda), because which class to create depends on a setting. The factory can resolve other services, such as the options and a logger.
- `AddHostedService` registers a class the host starts when the app starts. Seeding sample data moved there:

```csharp
// src/ExpenseTracker.Core/Storage/SampleDataSeeder.cs
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Core.Storage;

/// <summary>Runs once when the host starts: seeds an empty store if the options say so.</summary>
internal sealed class SampleDataSeeder(IExpenseStore store, IOptions<ExpenseTrackerOptions> options) : IHostedService
{
    public Task StartAsync(CancellationToken cancellationToken) =>
        options.Value.SeedSampleData ? SampleData.SeedAsync(store, cancellationToken) : Task.CompletedTask;

    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}
```

Core only needs the *abstractions*: the interfaces for DI, configuration, options, hosting and logging, with none of the real machinery. The project file names three small packages, versioned centrally as in M25:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <ItemGroup>
    <!-- The tests may use this project's internal types too. -->
    <InternalsVisibleTo Include="ExpenseTracker.Tests" />
  </ItemGroup>

  <ItemGroup>
    <!-- Abstractions only: Core says what it needs; the app picks the real logging and configuration. -->
    <PackageReference Include="Microsoft.Extensions.Hosting.Abstractions" />
    <PackageReference Include="Microsoft.Extensions.Logging.Abstractions" />
    <PackageReference Include="Microsoft.Extensions.Options.ConfigurationExtensions" />
  </ItemGroup>

</Project>
```

## The generic host

The **host** is the object that owns the app's services, configuration and logging, and starts and stops it. ASP.NET Core apps are built on it (M27); a console app can use it too, through the `Microsoft.Extensions.Hosting` package. Here is the new `Program.cs`:

```csharp
// src/ExpenseTracker.Cli/Program.cs
using System.Globalization;
using ExpenseTracker.Cli;
using ExpenseTracker.Core;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("en-US");   // $ and 1,234.50 on every machine

// The host reads appsettings.json, appsettings.{Environment}.json, user secrets (in Development),
// environment variables and the command line, and sets up logging and dependency injection.
// Settings files are found next to the program, wherever you run it from.
HostApplicationBuilder builder = Host.CreateApplicationBuilder(
    new HostApplicationBuilderSettings { Args = args, ContentRootPath = AppContext.BaseDirectory });

// Logs go to standard error, so they never mix with the program's own output on standard output.
builder.Logging.AddConsole(o => o.LogToStandardErrorThreshold = LogLevel.Trace);

builder.Services.AddExpenseTracker(builder.Configuration);
builder.Services.AddSingleton(Console.Out);
builder.Services.AddScoped<Commands>();

using IHost host = builder.Build();
await host.StartAsync();   // checks the options and runs the seeder

Console.WriteLine($"Expense Tracker ({builder.Environment.EnvironmentName}). Type 'help' for commands.");
while (true)
{
    Console.Write("> ");
    string? line = Console.ReadLine();
    if (line is null || line.Trim() == "quit") break;

    // One scope per command: scoped services (like ExpenseService) are created for it and disposed after it.
    using IServiceScope scope = host.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<Commands>().RunAsync(line);
}

await host.StopAsync();
```

`Host.CreateApplicationBuilder` does a lot in one call: it reads configuration from all the usual places, sets up console logging, and creates the service collection. You add your services, `Build()` the host, and `StartAsync()` it, which checks the options and runs hosted services such as the seeder.

> [!PITFALL]
> The host looks for `appsettings.json` in its **content root**, which is the current folder unless you say otherwise. The first version of this program didn't say: run with `dotnet run --project src/ExpenseTracker.Cli` from the solution folder, it found no settings file, quietly used every default, and kept its expenses in memory. No error, no file. Setting `ContentRootPath = AppContext.BaseDirectory` makes the host look next to the program, where the build copies the settings files (that's the `CopyToOutputDirectory` line in the project file below).

```xml
﻿<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>expenses</AssemblyName>
    <UserSecretsId>3997ec23-96a4-407b-bdd9-ef993383acbb</UserSecretsId>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.Hosting" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

  <ItemGroup>
    <!-- Copy the settings files next to the program, so it finds them wherever it runs from. -->
    <None Update="appsettings*.json" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>

</Project>
```

## Configuration

**Configuration** is every setting the app reads, gathered into one set of keys and values from several **sources**. Later sources override earlier ones:

1. `appsettings.json`: the defaults, committed with the code
2. `appsettings.{Environment}.json`: changes for one environment, such as `appsettings.Development.json`
3. user secrets (Development only; see below)
4. environment variables
5. command-line arguments

Keys are paths, separated by `:`. In JSON, nesting makes the path: this file sets `ExpenseTracker:Storage` to `JsonFile`.

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Warning"
    }
  },
  "ExpenseTracker": {
    "Storage": "JsonFile",
    "SeedSampleData": true
  }
}
```

The **environment** is a name the host reads from the `DOTNET_ENVIRONMENT` environment variable (ASP.NET Core apps also read `ASPNETCORE_ENVIRONMENT`). If it isn't set, it's `Production`, which is the safe default. In Development, this file is read too, and its keys win:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft": "Warning",
      "ExpenseTracker.Core.Storage": "Debug"
    }
  },
  "ExpenseTracker": {
    "DataFile": "expenses.dev.json"
  }
}
```

So in Development the app keeps its data in `expenses.dev.json` in the current folder, apart from your real expenses, and logs more.

Environment variables and command-line arguments use the same keys. An environment variable can't contain `:` on every system, so it uses a double underscore, `__`, instead. Both of these run the app with an empty, in-memory store, without touching any file:

```text
$ ExpenseTracker__Storage=Memory ExpenseTracker__SeedSampleData=false dotnet run --project src/ExpenseTracker.Cli
Expense Tracker (Production). Type 'help' for commands.
> list
  0 expenses, $0.00
> quit
```

```bash
dotnet run --project src/ExpenseTracker.Cli -- --ExpenseTracker:Storage Memory --ExpenseTracker:SeedSampleData false
```

The `--` separates `dotnet run`'s own options from the arguments passed to your program.

> [!TIP]
> Environment variables are how containers and cloud hosts configure apps (M30). The same key works everywhere: `ExpenseTracker:DataFile` in JSON, `ExpenseTracker__DataFile` as an environment variable, `--ExpenseTracker:DataFile` on the command line.

## The options pattern

Reading settings as strings (`configuration["ExpenseTracker:Storage"]`) scatters key names and parsing through the code. The **options pattern** binds a configuration section to a class once, and code asks for the class:

```csharp
// src/ExpenseTracker.Core/ExpenseTrackerOptions.cs
namespace ExpenseTracker.Core;

public enum StorageKind { Memory, JsonFile }

/// <summary>The "ExpenseTracker" section of the app's configuration.</summary>
public sealed class ExpenseTrackerOptions
{
    public const string Section = "ExpenseTracker";

    /// <summary>Where expenses are kept: in memory (gone when the app stops) or in a JSON file.</summary>
    public StorageKind Storage { get; set; } = StorageKind.Memory;

    /// <summary>
    /// The JSON file's path, when Storage is JsonFile. Relative paths are from the current folder.
    /// Leave it out to use <see cref="DefaultDataFile"/>.
    /// </summary>
    public string? DataFile { get; set; }

    /// <summary>
    /// Your user's own app-data folder: ~/Library/Application Support on macOS,
    /// ~/.local/share on Linux, %LOCALAPPDATA% on Windows.
    /// </summary>
    public static string DefaultDataFile => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ExpenseTracker", "expenses.json");

    /// <summary>Fill an empty store with sample categories and expenses at start-up.</summary>
    public bool SeedSampleData { get; set; } = true;
}
```

In `AddExpenseTracker`, `AddOptions<ExpenseTrackerOptions>().Bind(section)` connects the two. Any class can then take `IOptions<ExpenseTrackerOptions>` in its constructor and read `.Value`. The binder converts as it goes: `"JsonFile"` becomes `StorageKind.JsonFile`, `"true"` becomes `true`.

Settings are input, and input gets checked. `.Validate(...)` adds a rule, and `.ValidateOnStart()` runs every rule when the host starts, so a bad setting stops the app at once with a clear message, instead of failing on the first `add` an hour later:

```text
$ dotnet run --project src/ExpenseTracker.Cli -- --ExpenseTracker:DataFile " "
fail: Microsoft.Extensions.Hosting.Internal.Host[11]
      Hosting failed to start
      Microsoft.Extensions.Options.OptionsValidationException: ExpenseTracker:DataFile can't be blank. Leave it out to use the default location.
         at Microsoft.Extensions.Options.OptionsFactory`1.Create(String name)
   ...
```

A value the binder can't convert fails at the same moment:

```text
$ dotnet run --project src/ExpenseTracker.Cli -- --ExpenseTracker:Storage Sql
fail: Microsoft.Extensions.Hosting.Internal.Host[11]
      Hosting failed to start
      System.InvalidOperationException: Failed to convert configuration value 'Sql' at 'ExpenseTracker:Storage' to type 'ExpenseTracker.Core.StorageKind'.
       ---> System.FormatException: Sql is not a valid value for StorageKind.
   ...
```

| Interface | Gives you | Use it when |
|---|---|---|
| `IOptions<T>` | the values when first read, for the app's life | almost always |
| `IOptionsSnapshot<T>` | values read again for each scope | settings files that change while a web app runs (scoped services only) |
| `IOptionsMonitor<T>` | the current values, and a change event | a singleton that must react to changes |

## User secrets

Some settings must never be committed: passwords, API keys, connection strings with credentials. For development, .NET has **user secrets**: a JSON file stored in your user profile, outside the project folder, so it can't end up in Git. The host reads it in the Development environment only.

The Expense Tracker has no passwords or keys, but a private path you'd rather not commit shows how it works:

```text
$ dotnet user-secrets init --project src/ExpenseTracker.Cli
Set UserSecretsId to '3997ec23-96a4-407b-bdd9-ef993383acbb' for MSBuild project '/Users/you/code/ExpenseTracker/src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj'.
$ dotnet user-secrets set "ExpenseTracker:DataFile" "/Users/you/private/expenses.json" --project src/ExpenseTracker.Cli
Successfully saved ExpenseTracker:DataFile to the secret store.
$ dotnet user-secrets list --project src/ExpenseTracker.Cli
ExpenseTracker:DataFile = /Users/you/private/expenses.json
```

`init` adds a `UserSecretsId` to the project file; the secrets themselves live in `~/.microsoft/usersecrets/<id>/secrets.json` on macOS and Linux, and `%APPDATA%\Microsoft\UserSecrets\<id>\secrets.json` on Windows. `dotnet user-secrets remove KEY` and `clear` take them out again.

> [!PITFALL]
> User secrets are not encrypted, and they're only for your own machine. In production, secrets come from environment variables or a secret store such as Azure Key Vault; M30 shows how a deployed app gets them. And a secret that was ever committed is leaked, even if a later commit deletes it: change the secret.

## Logging

A program on someone else's machine can't be watched with a debugger. **Logs** are the record of what it did. In .NET, a class asks for an `ILogger<T>`, where `T` is usually the class itself; the type's full name becomes the log **category**, which is how settings pick which logs to show.

Every log entry has a **level**:

| Level | Method | For |
|---|---|---|
| Trace, Debug | `LogTrace`, `LogDebug` | details you only want while hunting a bug |
| Information | `LogInformation` | normal events worth a record: an expense was added |
| Warning | `LogWarning` | something unusual that the app handled: input was rejected |
| Error | `LogError` | an operation failed |
| Critical | `LogCritical` | the app can't go on |

The `Logging:LogLevel` settings filter by category: the longest matching category name wins. In Production this app logs only Warning and above; in Development, Information and above, Debug for the storage classes, and Warning for .NET's own `Microsoft.*` categories, which are chatty.

### Structured logging

A log message is a **template** with named holes, not a string you build:

```csharp
// excerpt
logger.LogInformation("Added expense {Id}: {Amount} in category {CategoryId}", id, amount, categoryId);
```

The values are kept apart from the text, as `Id = 13`, `Amount = 19.99`. Log tools can then search for every entry with `CategoryId = 4`, which an interpolated string (`$"Added expense {id}"`) makes impossible. Never interpolate into a log message.

The fastest way to log is to declare each message once, with the `[LoggerMessage]` attribute, on a `partial` method. A source generator writes the method's body: no work at all when the level is switched off, and no boxing of the values when it's on. The service's messages:

```csharp
// src/ExpenseTracker.Core/Services/ExpenseService.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Logging;

namespace ExpenseTracker.Core.Services;

/// <summary>What the apps can do with expenses. Every app (CLI, API, UI) goes through here, so the rules live in one place.</summary>
public partial class ExpenseService(IExpenseStore store, TimeProvider clock, ILogger<ExpenseService> logger)
{
    public Task<IReadOnlyList<Category>> CategoriesAsync(CancellationToken ct = default) => store.GetCategoriesAsync(ct);

    public Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default) => store.ListAsync(filter, ct);

    public async Task<Expense> GetAsync(int id, CancellationToken ct = default) =>
        await store.FindAsync(id, ct) ?? throw new NotFoundException("expense", id);

    public async Task<Expense> AddAsync(ExpenseInput input, CancellationToken ct = default)
    {
        await ValidateAsync(input, ct);
        var added = await store.AddAsync(ToExpense(0, input), ct);
        LogAdded(added.Id, added.Amount, added.CategoryId);
        return added;
    }

    public async Task<Expense> UpdateAsync(int id, ExpenseInput input, CancellationToken ct = default)
    {
        await ValidateAsync(input, ct);
        var expense = ToExpense(id, input);
        if (!await store.UpdateAsync(expense, ct)) throw new NotFoundException("expense", id);
        return expense;
    }

    public async Task DeleteAsync(int id, CancellationToken ct = default)
    {
        if (!await store.DeleteAsync(id, ct)) throw new NotFoundException("expense", id);
        LogDeleted(id);
    }

    public async Task<MonthSummary> SummaryAsync(int year, int month, CancellationToken ct = default)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(month, 1);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(month, 12);
        var first = new DateOnly(year, month, 1);
        var totals = await store.TotalsByCategoryAsync(first, first.AddMonths(1).AddDays(-1), ct);
        return new MonthSummary(year, month, totals.Sum(t => t.Total), totals);
    }

    async Task ValidateAsync(ExpenseInput input, CancellationToken ct)
    {
        var today = DateOnly.FromDateTime(clock.GetLocalNow().DateTime);
        bool categoryExists = await store.FindCategoryAsync(input.CategoryId, ct) is not null;
        var errors = ExpenseRules.Check(input, today, categoryExists);
        if (errors.Count > 0)
        {
            LogRejected(string.Join(", ", errors.Keys));
            throw new ExpenseValidationException(errors);
        }
    }

    static Expense ToExpense(int id, ExpenseInput input) => new()
    {
        Id = id,
        Date = input.Date,
        Amount = input.Amount,
        CategoryId = input.CategoryId,
        Description = input.Description.Trim(),
    };

    [LoggerMessage(Level = LogLevel.Information, Message = "Added expense {Id}: {Amount} in category {CategoryId}")]
    partial void LogAdded(int id, decimal amount, int categoryId);

    [LoggerMessage(Level = LogLevel.Information, Message = "Deleted expense {Id}")]
    partial void LogDeleted(int id);

    [LoggerMessage(Level = LogLevel.Warning, Message = "Rejected an expense: {Fields} not valid")]
    partial void LogRejected(string fields);
}
```

### Logs and output

A command-line tool's **standard output** is its answer: a person reads it, or another program reads it through a pipe. Logs are a different stream of information, so this app sends them to **standard error** (`LogToStandardErrorThreshold` in `Program.cs`). Then `2> log.txt` collects the logs in a file and leaves the screen tidy:

```text
$ DOTNET_ENVIRONMENT=Development dotnet run --project src/ExpenseTracker.Cli 2> log.txt
Expense Tracker (Development). Type 'help' for commands.
> add 2026-12-20 19.99 4 Cinema
  Added expense 13.
> add 2026-12-21 0 4 Nothing
  ! Amount must be more than zero.
> delete 1
  Deleted.
> quit
$ cat log.txt
info: ExpenseTracker.Core.Storage.JsonFileExpenseStore[1456235316]
      Loaded 12 expenses from expenses.dev.json
dbug: ExpenseTracker.Core.Storage.JsonFileExpenseStore[1472454720]
      Saved 13 expenses to expenses.dev.json
info: ExpenseTracker.Core.Services.ExpenseService[1910376471]
      Added expense 13: 19.99 in category 4
warn: ExpenseTracker.Core.Services.ExpenseService[475788107]
      Rejected an expense: Amount not valid
dbug: ExpenseTracker.Core.Storage.JsonFileExpenseStore[1472454720]
      Saved 12 expenses to expenses.dev.json
info: ExpenseTracker.Core.Services.ExpenseService[1726078138]
      Deleted expense 1
```

The two streams tell one story: the file was loaded, the add was saved, the zero-amount add was rejected with a warning, and the delete was saved.

> [!NOTE]
> The Debug logs also showed something the output never would. On the very first run, with no data file yet, the seeder saved the whole file 16 times: once for each category and expense it added. That's harmless for 16 rows and slow for 16,000. M28's database stores fix it with one transaction.

## The JSON file store

The new store keeps everything in a JSON file. It lets the in-memory store do all the querying, loads the file on first use, and saves after every change: written to a temporary file first and then moved over the old one, so a crash halfway through a save can't leave half a file.

```csharp
// src/ExpenseTracker.Core/Storage/JsonFileExpenseStore.cs
using System.Text.Json;
using ExpenseTracker.Core.Domain;
using Microsoft.Extensions.Logging;

namespace ExpenseTracker.Core.Storage;

/// <summary>Keeps everything in one JSON file. It loads the file on first use and saves it after every change.</summary>
public sealed partial class JsonFileExpenseStore(string path, ILogger<JsonFileExpenseStore> logger) : IExpenseStore, IDisposable
{
    static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web) { WriteIndented = true };

    readonly InMemoryExpenseStore _data = new();      // the in-memory store does the querying
    readonly SemaphoreSlim _gate = new(1, 1);          // a lock that works with await
    bool _loaded;

    sealed record FileContents(List<Category> Categories, List<Expense> Expenses);

    public Task<IReadOnlyList<Category>> GetCategoriesAsync(CancellationToken ct = default) =>
        ReadAsync(() => _data.GetCategoriesAsync(ct), ct);
    public Task<Category?> FindCategoryAsync(int id, CancellationToken ct = default) =>
        ReadAsync(() => _data.FindCategoryAsync(id, ct), ct);
    public Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default) =>
        ReadAsync(() => _data.ListAsync(filter, ct), ct);
    public Task<Expense?> FindAsync(int id, CancellationToken ct = default) =>
        ReadAsync(() => _data.FindAsync(id, ct), ct);
    public Task<IReadOnlyList<CategoryTotal>> TotalsByCategoryAsync(DateOnly first, DateOnly last, CancellationToken ct = default) =>
        ReadAsync(() => _data.TotalsByCategoryAsync(first, last, ct), ct);

    public Task<Category> AddCategoryAsync(Category category, CancellationToken ct = default) =>
        WriteAsync(() => _data.AddCategoryAsync(category, ct), ct);
    public Task<Expense> AddAsync(Expense expense, CancellationToken ct = default) =>
        WriteAsync(() => _data.AddAsync(expense, ct), ct);
    public Task<bool> UpdateAsync(Expense expense, CancellationToken ct = default) =>
        WriteAsync(() => _data.UpdateAsync(expense, ct), ct);
    public Task<bool> DeleteAsync(int id, CancellationToken ct = default) =>
        WriteAsync(() => _data.DeleteAsync(id, ct), ct);

    // The container that created this store disposes it when the app shuts down.
    public void Dispose() => _gate.Dispose();

    async Task<T> ReadAsync<T>(Func<Task<T>> read, CancellationToken ct)
    {
        await _gate.WaitAsync(ct);
        try
        {
            await LoadOnceAsync(ct);
            return await read();
        }
        finally { _gate.Release(); }
    }

    async Task<T> WriteAsync<T>(Func<Task<T>> write, CancellationToken ct)
    {
        await _gate.WaitAsync(ct);
        try
        {
            await LoadOnceAsync(ct);
            T result = await write();
            await SaveAsync(ct);
            return result;
        }
        finally { _gate.Release(); }
    }

    async Task LoadOnceAsync(CancellationToken ct)
    {
        if (_loaded) return;
        if (File.Exists(path))
        {
            await using var file = File.OpenRead(path);
            var contents = await JsonSerializer.DeserializeAsync<FileContents>(file, Json, ct)
                ?? throw new InvalidDataException($"{path} is empty.");
            _data.Load(contents.Categories, contents.Expenses);
            LogLoaded(path, contents.Expenses.Count);
        }
        else LogNewFile(path);
        _loaded = true;
    }

    async Task SaveAsync(CancellationToken ct)
    {
        var (categories, expenses) = _data.Snapshot();
        // Write a temporary file, then swap it in: a crash mid-write can't leave half a file behind.
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        string temp = path + ".tmp";
        await using (var file = File.Create(temp))
            await JsonSerializer.SerializeAsync(file, new FileContents(categories, expenses), Json, ct);
        File.Move(temp, path, overwrite: true);
        LogSaved(path, expenses.Count);
    }

    [LoggerMessage(Level = LogLevel.Information, Message = "Loaded {Count} expenses from {Path}")]
    partial void LogLoaded(string path, int count);

    [LoggerMessage(Level = LogLevel.Information, Message = "{Path} doesn't exist yet; starting empty")]
    partial void LogNewFile(string path);

    [LoggerMessage(Level = LogLevel.Debug, Message = "Saved {Count} expenses to {Path}")]
    partial void LogSaved(string path, int count);
}
```

Two smaller changes make it work: the in-memory store gained `internal` `Load` and `Snapshot` methods, so the file store can fill it with rows that keep their ids, and the `SemaphoreSlim` is a lock that works with `await`, which a `lock` statement doesn't.

The analyzers from M25 earned their place again. The first build stopped with:

```text
/Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/Storage/JsonFileExpenseStore.cs(9,29): error CA1001: Type 'JsonFileExpenseStore' owns disposable field(s) '_gate' but is not disposable (https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1001)
```

A `SemaphoreSlim` holds an operating-system resource, so whatever owns one must be `IDisposable` and dispose it. The fix is the `Dispose` method. You never call it yourself: a container disposes every disposable object it created, singletons when the app shuts down and scoped ones when their scope ends.

With no `DataFile` setting, the file goes in your user's app-data folder: `~/Library/Application Support/ExpenseTracker` on macOS, `~/.local/share/ExpenseTracker` on Linux, `%LOCALAPPDATA%\ExpenseTracker` on Windows. Run the app twice, and the second run remembers the first:

```text
$ dotnet run --project src/ExpenseTracker.Cli
Expense Tracker (Production). Type 'help' for commands.
> summary 2026-12
  December 2026: $1,381.84
    Home          $950.00
    Food          $168.25 of   $400.00
    Transport     $149.60 of   $120.00  OVER BUDGET
    Fun           $113.99 of   $100.00  OVER BUDGET
> add 2026-12-20 19.99 4 Cinema with Sam
  Added expense 13.
> quit

$ dotnet run --project src/ExpenseTracker.Cli
Expense Tracker (Production). Type 'help' for commands.
> list 2026-12
    5  2026-12-01     $950.00  Home       Rent
    6  2026-12-02      $84.15  Food       Groceries
    7  2026-12-04      $12.80  Food       Lunch with Sam
    8  2026-12-06      $60.00  Transport  Train to the coast
    9  2026-12-09      $71.30  Food       Groceries
   10  2026-12-12      $64.99  Fun        Board game
   11  2026-12-13      $49.00  Fun        Climbing day pass
   12  2026-12-15      $89.60  Transport  Bus pass
   13  2026-12-20      $19.99  Fun        Cinema with Sam
  9 expenses, $1,401.83
> quit
```

The file is plain, readable JSON, with property names in camelCase (that's `JsonSerializerDefaults.Web`). Here are its first category and first expense:

```json
{
  "categories": [
    {
      "id": 1,
      "name": "Food",
      "monthlyBudget": 400
    }
  ],
  "expenses": [
    {
      "id": 1,
      "date": "2026-11-03",
      "amount": 62.4,
      "description": "Groceries",
      "categoryId": 1
    }
  ]
}
```

## Testing it

The service tests change in one line: the service needs a logger now. `FakeLogger<T>`, from the `Microsoft.Extensions.Diagnostics.Testing` package, records every entry so a test can check them; where a test doesn't care, `NullLogger<T>.Instance` throws them away.

The store tests use a temporary folder per test, and check what matters most about a file store: what one store saves, a new one loads, ids included.

```csharp
// tests/ExpenseTracker.Tests/JsonFileExpenseStoreTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Logging.Abstractions;

namespace ExpenseTracker.Tests;

public sealed class JsonFileExpenseStoreTests : IDisposable
{
    // A fresh folder per test, deleted afterwards, so tests never see each other's files.
    readonly string _dir = Directory.CreateTempSubdirectory("expenses-").FullName;
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    string DataFile => Path.Combine(_dir, "expenses.json");

    JsonFileExpenseStore Open() => new(DataFile, NullLogger<JsonFileExpenseStore>.Instance);

    public void Dispose() => Directory.Delete(_dir, recursive: true);

    [Fact]
    public async Task A_missing_file_is_an_empty_store_and_is_not_created_by_reading()
    {
        using var store = Open();

        Assert.Empty(await store.GetCategoriesAsync(_ct));
        Assert.False(File.Exists(DataFile));
    }

    [Fact]
    public async Task What_one_store_saves_another_store_loads()
    {
        using (var first = Open())
        {
            var food = await first.AddCategoryAsync(new Category { Name = "Food", MonthlyBudget = 400m }, _ct);
            await first.AddAsync(new Expense { Date = new(2026, 12, 2), Amount = 84.15m, CategoryId = food.Id, Description = "Groceries" }, _ct);
        }

        using var second = Open();
        var expense = Assert.Single(await second.ListAsync(new ExpenseFilter(), _ct));
        Assert.Equal(84.15m, expense.Amount);
        Assert.Equal(400m, (await second.FindCategoryAsync(expense.CategoryId, _ct))!.MonthlyBudget);
    }

    [Fact]
    public async Task Ids_survive_a_reload_even_after_a_delete()
    {
        using (var first = Open())
        {
            await SampleData.SeedAsync(first, _ct);
            await first.DeleteAsync(5, _ct);
        }

        using var second = Open();
        var added = await second.AddAsync(new Expense { Date = new(2026, 12, 20), Amount = 1m, CategoryId = 1, Description = "x" }, _ct);

        Assert.Null(await second.FindAsync(5, _ct));
        Assert.Equal(13, added.Id);
    }

    [Fact]
    public async Task A_broken_file_is_an_error_not_an_empty_store()
    {
        await File.WriteAllTextAsync(DataFile, "{ not json", _ct);
        using var store = Open();

        await Assert.ThrowsAnyAsync<System.Text.Json.JsonException>(() => store.GetCategoriesAsync(_ct));
    }
}
```

The registrations deserve tests too. These build the same container the app builds, from settings given in memory, with both container checks on:

```csharp
// tests/ExpenseTracker.Tests/DependencyInjectionTests.cs
using ExpenseTracker.Core;
using ExpenseTracker.Core.Services;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Tests;

public class DependencyInjectionTests
{
    // Builds the same container the app builds, from settings given as key/value pairs.
    static ServiceProvider Build(params (string Key, string? Value)[] settings)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(settings.Select(s => KeyValuePair.Create(s.Key, s.Value)))
            .Build();
        return new ServiceCollection()
            .AddLogging()
            .AddExpenseTracker(configuration)
            .BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
    }

    [Fact]
    public void Memory_is_the_default_store()
    {
        using var services = Build();

        Assert.IsType<InMemoryExpenseStore>(services.GetRequiredService<IExpenseStore>());
    }

    [Fact]
    public void Configuration_picks_the_JSON_store()
    {
        using var services = Build(("ExpenseTracker:Storage", "JsonFile"), ("ExpenseTracker:DataFile", "x.json"));

        Assert.IsType<JsonFileExpenseStore>(services.GetRequiredService<IExpenseStore>());
    }

    [Fact]
    public void The_store_is_shared_but_each_scope_gets_its_own_service()
    {
        using var services = Build();
        using var a = services.CreateScope();
        using var b = services.CreateScope();

        Assert.Same(a.ServiceProvider.GetRequiredService<IExpenseStore>(), b.ServiceProvider.GetRequiredService<IExpenseStore>());
        Assert.NotSame(a.ServiceProvider.GetRequiredService<ExpenseService>(), b.ServiceProvider.GetRequiredService<ExpenseService>());
        Assert.Same(a.ServiceProvider.GetRequiredService<ExpenseService>(), a.ServiceProvider.GetRequiredService<ExpenseService>());
    }

    [Fact]
    public void Bad_options_are_caught_by_validation()
    {
        using var services = Build(("ExpenseTracker:DataFile", " "));

        var ex = Assert.Throws<OptionsValidationException>(
            () => services.GetRequiredService<IOptions<ExpenseTrackerOptions>>().Value);
        Assert.Equal("ExpenseTracker:DataFile can't be blank. Leave it out to use the default location.", Assert.Single(ex.Failures));
    }

    [Fact]
    public async Task The_seeder_fills_an_empty_store_when_the_host_starts()
    {
        using var services = Build();
        foreach (var hosted in services.GetServices<IHostedService>())
            await hosted.StartAsync(TestContext.Current.CancellationToken);

        var store = services.GetRequiredService<IExpenseStore>();
        Assert.Equal(12, (await store.ListAsync(new(), TestContext.Current.CancellationToken)).Count);
    }
}
```

```text
Running tests from /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64)
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64) passed (1s 022ms)
Test run summary: Passed!
  total: 27
  failed: 0
  succeeded: 27
  skipped: 0
  duration: 1s 317ms
```

## Practice

**1. A setting for the currency.** The app forces `en-US` with one line in `Program.cs`. Make it a setting: a `DisplayOptions` class bound to a `Display` section, with a `Culture` property defaulting to `en-US`. Check it with a validator class that implements `IValidateOptions<DisplayOptions>`, rejecting unknown names and names with no country (`en` has no currency). Test it.

:::hint
`CultureInfo.GetCultureInfo(name, predefinedOnly: true)` throws `CultureNotFoundException` for names .NET doesn't know, and `IsNeutralCulture` is true for a language with no country. Register the validator with `AddSingleton<IValidateOptions<DisplayOptions>, DisplayOptionsValidator>()`.
:::

:::solution
```csharp
// src/ExpenseTracker.Core/Practice/DisplayOptions.cs
using System.Globalization;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Core.Practice;

/// <summary>The "Display" section: how amounts and dates are shown.</summary>
public sealed class DisplayOptions
{
    public const string Section = "Display";

    /// <summary>A culture name such as en-US, en-GB or de-DE. It decides the currency sign and number format.</summary>
    public string Culture { get; set; } = "en-US";
}

/// <summary>A validator class: useful when a check needs more than one line, or needs other services.</summary>
public sealed class DisplayOptionsValidator : IValidateOptions<DisplayOptions>
{
    public ValidateOptionsResult Validate(string? name, DisplayOptions options)
    {
        try
        {
            var culture = CultureInfo.GetCultureInfo(options.Culture, predefinedOnly: true);
            return culture.IsNeutralCulture
                ? ValidateOptionsResult.Fail($"Display:Culture '{options.Culture}' names a language but no country, so it has no currency. Try en-US or en-GB.")
                : ValidateOptionsResult.Success;
        }
        catch (CultureNotFoundException)
        {
            return ValidateOptionsResult.Fail($"Display:Culture '{options.Culture}' is not a known culture.");
        }
    }
}
```

```csharp
// tests/ExpenseTracker.Tests/Practice/DisplayOptionsTests.cs
using ExpenseTracker.Core.Practice;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Tests.Practice;

public class DisplayOptionsTests
{
    static DisplayOptions Resolve(string culture)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection([KeyValuePair.Create<string, string?>("Display:Culture", culture)])
            .Build();
        using var services = new ServiceCollection()
            .Configure<DisplayOptions>(configuration.GetSection(DisplayOptions.Section))
            .AddSingleton<IValidateOptions<DisplayOptions>, DisplayOptionsValidator>()
            .BuildServiceProvider();
        return services.GetRequiredService<IOptions<DisplayOptions>>().Value;
    }

    [Theory]
    [InlineData("en-US")]
    [InlineData("de-DE")]
    public void Known_cultures_with_a_country_are_fine(string culture)
    {
        Assert.Equal(culture, Resolve(culture).Culture);
    }

    [Theory]
    [InlineData("en", "names a language but no country")]
    [InlineData("xx-NOPE", "is not a known culture")]
    public void Others_fail_with_a_clear_message(string culture, string expected)
    {
        var ex = Assert.Throws<OptionsValidationException>(() => Resolve(culture));

        Assert.Contains(expected, ex.Message, StringComparison.Ordinal);
    }
}
```

To use it in the app, bind and validate it in `Program.cs` with `builder.Services.AddOptions<DisplayOptions>().Bind(builder.Configuration.GetSection(DisplayOptions.Section)).ValidateOnStart()` plus the validator, and after `StartAsync`, set `CultureInfo.CurrentCulture` from `host.Services.GetRequiredService<IOptions<DisplayOptions>>().Value.Culture`.
:::

**2. Test a log.** Write tests that a successful delete logs exactly one Information entry, `Deleted expense 3`, with `Id` kept as a structured value, and that a failed delete logs nothing.

:::solution
```csharp
// tests/ExpenseTracker.Tests/Practice/DeleteLoggingTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Testing;

namespace ExpenseTracker.Tests.Practice;

public class DeleteLoggingTests
{
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    [Fact]
    public async Task A_delete_is_logged_once_with_its_id()
    {
        var store = new InMemoryExpenseStore();
        await SampleData.SeedAsync(store, _ct);
        var log = new FakeLogger<ExpenseService>();
        var service = new ExpenseService(store, TimeProvider.System, log);

        await service.DeleteAsync(3, _ct);

        var record = Assert.Single(log.Collector.GetSnapshot());
        Assert.Equal(LogLevel.Information, record.Level);
        Assert.Equal("Deleted expense 3", record.Message);
        // Structured logging keeps the values apart from the text, so log tools can search by Id.
        Assert.Contains(new KeyValuePair<string, string?>("Id", "3"), record.StructuredState!);
    }

    [Fact]
    public async Task A_failed_delete_logs_nothing()
    {
        var log = new FakeLogger<ExpenseService>();
        var service = new ExpenseService(new InMemoryExpenseStore(), TimeProvider.System, log);

        await Assert.ThrowsAsync<NotFoundException>(() => service.DeleteAsync(3, _ct));

        Assert.Empty(log.Collector.GetSnapshot());
    }
}
```
:::

**3. Pick the lifetime.** For each, choose singleton, scoped or transient, and say why: (a) `TimeProvider.System`; (b) a class that totals one shopping basket during one web request; (c) a cache of exchange rates that's refreshed every hour; (d) a small class that formats an amount as text and holds nothing.

:::answer
(a) Singleton: it holds no state and every part of the app should share one clock. (b) Scoped: it belongs to one request, so each request needs its own, shared within that request. (c) Singleton: the point of a cache is that everyone shares it; it must be thread-safe. (d) Transient (or singleton, since it holds nothing): with no state it doesn't matter, and transient is the simple choice. The one wrong answer would be a singleton that depends on a scoped service.
:::

## Project: Expense Tracker, step 2

> [!PROJECT]
> Move the Expense Tracker onto the generic host:
> 1. Give Core an `AddExpenseTracker(configuration)` extension method that binds and validates `ExpenseTrackerOptions` (`Storage`, `DataFile`, `SeedSampleData`), registers `TimeProvider.System` only if nothing else is registered, the store as a singleton chosen by the `Storage` setting, `ExpenseService` as scoped, and a hosted service that seeds sample data.
> 2. Add a `JsonFileExpenseStore` that loads on first use, saves safely after every change, keeps ids across runs, and keeps its file in the user's app-data folder unless `DataFile` says otherwise.
> 3. Log from the service (added, deleted, rejected) and the store (loaded, new file, saved) with `[LoggerMessage]` methods.
> 4. Start the CLI through `Host.CreateApplicationBuilder`, with `appsettings.json` and `appsettings.Development.json`, logs on standard error, and one scope per command.
> 5. Test the file store, the registrations and the logging.

:::hint
Do it in the order above, and run `dotnet test` after each step. Step 1 changes nothing you can see, which is the point: the CLI behaves exactly as before, only built differently.
:::

:::hint
If the CLI seems to ignore `appsettings.json`, check the content root: run it from another folder, and if the behaviour changes, the host is looking in the current folder for its settings.
:::

:::solution Project solution
Everything is shown in full above: `DependencyInjection.cs`, `SampleDataSeeder.cs`, `ExpenseTrackerOptions.cs`, `JsonFileExpenseStore.cs`, the service with its log methods, both settings files, `Program.cs` and both project files. The only other change is to the in-memory store, which gains two internal methods for the file store:

```csharp
// src/ExpenseTracker.Core/Storage/InMemoryExpenseStore.cs
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Storage;

/// <summary>A store that keeps everything in lists. Fast and simple; everything is gone when the app stops.</summary>
public class InMemoryExpenseStore : IExpenseStore
{
    readonly List<Category> _categories = [];
    readonly List<Expense> _expenses = [];
    readonly Lock _lock = new();   // web requests can arrive at the same time

    public Task<IReadOnlyList<Category>> GetCategoriesAsync(CancellationToken ct = default)
    {
        lock (_lock) return Task.FromResult<IReadOnlyList<Category>>(_categories.OrderBy(c => c.Name).Select(Copy).ToList());
    }

    public Task<Category?> FindCategoryAsync(int id, CancellationToken ct = default)
    {
        lock (_lock) return Task.FromResult(_categories.Where(c => c.Id == id).Select(Copy).FirstOrDefault());
    }

    public Task<Category> AddCategoryAsync(Category category, CancellationToken ct = default)
    {
        lock (_lock)
        {
            var stored = Copy(category);
            stored.Id = _categories.Count == 0 ? 1 : _categories.Max(c => c.Id) + 1;
            _categories.Add(stored);
            return Task.FromResult(Copy(stored));
        }
    }

    public Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default)
    {
        lock (_lock)
        {
            IReadOnlyList<Expense> list = _expenses
                .Where(e => filter.From is null || e.Date >= filter.From)
                .Where(e => filter.To is null || e.Date <= filter.To)
                .Where(e => filter.CategoryId is null || e.CategoryId == filter.CategoryId)
                .OrderBy(e => e.Date).ThenBy(e => e.Id)
                .Select(Copy)
                .ToList();
            return Task.FromResult(list);
        }
    }

    public Task<Expense?> FindAsync(int id, CancellationToken ct = default)
    {
        lock (_lock) return Task.FromResult(_expenses.Where(e => e.Id == id).Select(Copy).FirstOrDefault());
    }

    public Task<Expense> AddAsync(Expense expense, CancellationToken ct = default)
    {
        lock (_lock)
        {
            var stored = Copy(expense);
            stored.Id = _expenses.Count == 0 ? 1 : _expenses.Max(e => e.Id) + 1;
            _expenses.Add(stored);
            return Task.FromResult(Copy(stored));
        }
    }

    public Task<bool> UpdateAsync(Expense expense, CancellationToken ct = default)
    {
        lock (_lock)
        {
            int i = _expenses.FindIndex(e => e.Id == expense.Id);
            if (i < 0) return Task.FromResult(false);
            _expenses[i] = Copy(expense);
            return Task.FromResult(true);
        }
    }

    public Task<bool> DeleteAsync(int id, CancellationToken ct = default)
    {
        lock (_lock) return Task.FromResult(_expenses.RemoveAll(e => e.Id == id) > 0);
    }

    public Task<IReadOnlyList<CategoryTotal>> TotalsByCategoryAsync(DateOnly first, DateOnly last, CancellationToken ct = default)
    {
        lock (_lock)
        {
            IReadOnlyList<CategoryTotal> totals = _expenses
                .Where(e => e.Date >= first && e.Date <= last)
                .GroupBy(e => e.CategoryId)
                .Select(g =>
                {
                    Category c = _categories.First(c => c.Id == g.Key);
                    return new CategoryTotal(c.Id, c.Name, g.Sum(e => e.Amount), c.MonthlyBudget);
                })
                .OrderByDescending(t => t.Total).ThenBy(t => t.Category)
                .ToList();
            return Task.FromResult(totals);
        }
    }

    /// <summary>Replaces everything with these rows, keeping their ids. Used by stores that load from a file.</summary>
    internal void Load(IEnumerable<Category> categories, IEnumerable<Expense> expenses)
    {
        lock (_lock)
        {
            _categories.Clear();
            _categories.AddRange(categories.Select(Copy));
            _expenses.Clear();
            _expenses.AddRange(expenses.Select(Copy));
        }
    }

    /// <summary>A copy of everything, for saving.</summary>
    internal (List<Category> Categories, List<Expense> Expenses) Snapshot()
    {
        lock (_lock) return ([.. _categories.Select(Copy)], [.. _expenses.Select(Copy)]);
    }

    // Callers get copies, so changing an object they hold can't change the store behind its back.
    static Category Copy(Category c) => new() { Id = c.Id, Name = c.Name, MonthlyBudget = c.MonthlyBudget };
    static Expense Copy(Expense e) =>
        new() { Id = e.Id, Date = e.Date, Amount = e.Amount, Description = e.Description, CategoryId = e.CategoryId };
}
```

The test project adds two packages, versioned in `Directory.Packages.props`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
  </PropertyGroup>

  <ItemGroup>
    <Content Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <PackageReference Include="xunit.v3.mtp-v2" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" />
    <PackageReference Include="Microsoft.Extensions.Diagnostics.Testing" />
    <PackageReference Include="Microsoft.Extensions.Hosting" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\..\src\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

</Project>
```

```xml
<!-- Central package management: every NuGet version in one place. Projects name packages without versions. -->
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
  </PropertyGroup>
  <ItemGroup>
    <PackageVersion Include="Microsoft.Extensions.Hosting" Version="10.0.16" />
    <PackageVersion Include="Microsoft.Extensions.Hosting.Abstractions" Version="10.0.16" />
    <PackageVersion Include="Microsoft.Extensions.Logging.Abstractions" Version="10.0.16" />
    <PackageVersion Include="Microsoft.Extensions.Options.ConfigurationExtensions" Version="10.0.16" />
    <PackageVersion Include="Microsoft.Extensions.Diagnostics.Testing" Version="11.1.0" />
    <PackageVersion Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageVersion Include="xunit.v3.mtp-v2" Version="4.0.4" />
  </ItemGroup>
</Project>
```

`Commands.cs`, `SampleData.cs` and the domain are unchanged from M25.
:::

> [!CHALLENGE]
> Add a `--data` shortcut: `expenses --data ~/money.json` should mean the same as `--ExpenseTracker:DataFile ~/money.json`. Look at `builder.Configuration.AddCommandLine(args, switchMappings)`, which maps short switches to configuration keys.

## Quick reference

| Need | Use |
|---|---|
| Register | `services.AddSingleton<T>()`, `AddScoped<T>()`, `AddTransient<T>()`; `AddSingleton<IFace, Impl>()` |
| Register if missing | `services.TryAddSingleton(...)` |
| Choose at run time | `services.AddSingleton<IFace>(sp => ...)` |
| A scope | `using var scope = provider.CreateScope();` then `scope.ServiceProvider.GetRequiredService<T>()` |
| Start-up work | a class implementing `IHostedService`, registered with `AddHostedService<T>()` |
| A host | `Host.CreateApplicationBuilder(args)`, then `Build()`, `StartAsync()`, `StopAsync()` |
| Settings files | `appsettings.json`, `appsettings.{Environment}.json`; copy to output |
| Environment | `DOTNET_ENVIRONMENT=Development` (default `Production`) |
| Override a key | `Section__Key=value` (environment), `--Section:Key value` (command line) |
| Typed settings | `services.AddOptions<T>().Bind(config.GetSection("S")).Validate(...).ValidateOnStart()`; inject `IOptions<T>` |
| Secrets in development | `dotnet user-secrets init`, `set KEY VALUE`, `list`, `remove`, `clear` |
| Log | inject `ILogger<T>`; `[LoggerMessage(Level = ..., Message = "... {Name} ...")] partial void Log...(...)` |
| Filter logs | `"Logging": { "LogLevel": { "Default": "Warning", "My.Namespace": "Debug" } }` |
| Logs in tests | `FakeLogger<T>` (records), `NullLogger<T>.Instance` (discards) |

## Self-check

**Q1.** What does "dependency injection" mean, in one sentence, and what does the container add to it?

:::answer
A class is given the objects it depends on (usually through its constructor) instead of creating them. The container keeps the list of what to create for each type and for how long, and builds whole chains of objects for you.
:::

**Q2.** Why is a singleton that takes a scoped service in its constructor a bug?

:::answer
The singleton lives for the whole app, so the scoped object it captured does too, and every request or command shares it, though it was meant for one. For a database context that means stale data and data from one request leaking into another. The host checks for it in Development.
:::

**Q3.** `appsettings.json` sets `ExpenseTracker:Storage` to `JsonFile`, and the app runs with the environment variable `ExpenseTracker__Storage=Memory`. Which store does it use, and why?

:::answer
The in-memory store. Configuration sources are layered, and environment variables are read after the JSON files, so they win. The double underscore stands for the `:` in the key.
:::

**Q4.** What does `ValidateOnStart()` change?

:::answer
It runs the options' validation rules when the host starts. Without it, the rules only run the first time something reads `.Value`, which may be long after start-up, in the middle of real work. With it, a bad setting stops the app immediately with a clear message.
:::

**Q5.** Why log with `"Added expense {Id}", id` instead of `$"Added expense {id}"`?

:::answer
A template keeps `Id` as a named, structured value, so log tools can search and filter by it. An interpolated string throws that away and builds the text even when the level is switched off. `[LoggerMessage]` methods go further: the message is declared once and costs nothing when disabled.
:::

---
title: "M25: Solutions, libraries and NuGet"
group: "Part 5: Building apps"
summary: Multi-project solutions, class libraries, project references, internal, NuGet packages and versioning.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- Why a real app is several projects, and how a solution holds them together
- Class libraries, project references, and which way references may point
- `public` versus `internal`, and letting a test project see `internal` code
- Adding, listing and updating NuGet packages
- Settings every project shares: `Directory.Build.props`, central package versions and `.editorconfig`
- Folder and namespace conventions that keep a solution easy to find your way around

From this module to M30 you build one app, step by step: the **Expense Tracker**. It records what you spend, sorts it into categories with monthly budgets, and tells you where the money went. Step 1 is the foundation: the logic in a library, a command-line app on top, and tests underneath.

## Why more than one project?

Every program so far has been one project: one `.csproj`, one folder, one `Program.cs`. That is the right size for a small tool. A real app outgrows it quickly, because it has parts with different jobs:

- the **rules** (an expense must have an amount above zero, a summary adds up categories),
- the **front ends** that people use (a command line now, a web API in M27, a web page in M29),
- the **tests** that prove the rules work.

If the rules live inside the command-line app, the web API can't use them without copying them, and two copies of a rule drift apart. So the rules go in a **class library**: a project that builds a `.dll` other projects use, with no `Main` of its own. Each front end is a small project that references the library. The tests reference the library too, so they test the same code every front end runs.

```text
ExpenseTracker.slnx
├── src/
│   ├── ExpenseTracker.Core/    class library: the domain, the rules, storage interfaces
│   └── ExpenseTracker.Cli/     console app: reads commands, calls Core, prints results
└── tests/
    └── ExpenseTracker.Tests/   xUnit tests for Core
```

The arrows only point one way: **Cli → Core** and **Tests → Core**. Core references nothing of yours, so it knows nothing about consoles, web pages or databases. That rule is what lets you add an API and a web UI later without touching a line of Core.

> [!NOTE]
> .NET also refuses a reference loop: if Core referenced Cli while Cli referenced Core, neither could build first. When you feel you need a reference "back up", the fix is almost always an interface in the lower project, which the upper project implements. You'll see exactly that with `IExpenseStore` below.

## Building the solution

The `dotnet` command line builds the whole shape. A **solution** file (`.slnx`, a short XML list of projects) lets one `dotnet build` or `dotnet test` handle every project at once, and lets editors open them together.

```text
$ dotnet new sln -n ExpenseTracker -o ExpenseTracker
The template "Solution File" was created successfully.

$ cd ExpenseTracker

$ dotnet new classlib -n ExpenseTracker.Core -o src/ExpenseTracker.Core
The template "Class Library" was created successfully.

Processing post-creation actions...
Restoring /Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/ExpenseTracker.Core.csproj:
  Determining projects to restore...
  Restored /Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/ExpenseTracker.Core.csproj (in 91 ms).
Restore succeeded.

$ dotnet new console -n ExpenseTracker.Cli -o src/ExpenseTracker.Cli
The template "Console App" was created successfully.

Processing post-creation actions...
Restoring /Users/you/code/ExpenseTracker/src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj:
  Determining projects to restore...
  Restored /Users/you/code/ExpenseTracker/src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj (in 141 ms).
Restore succeeded.

$ dotnet new xunit3 -n ExpenseTracker.Tests -o tests/ExpenseTracker.Tests
The template "xUnit.net v3 Test Project" was created successfully.

Processing post-creation actions...
Restoring /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj:
  Determining projects to restore...
  Restored /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj (in 367 ms).
Restore succeeded.

Successfully modified global.json.

$ dotnet sln add src/ExpenseTracker.Core src/ExpenseTracker.Cli tests/ExpenseTracker.Tests
Project `src/ExpenseTracker.Core/ExpenseTracker.Core.csproj` added to the solution.
Project `src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj` added to the solution.
Project `tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj` added to the solution.

$ dotnet add src/ExpenseTracker.Cli reference src/ExpenseTracker.Core
Reference `..\ExpenseTracker.Core\ExpenseTracker.Core.csproj` added to the project.

$ dotnet add tests/ExpenseTracker.Tests reference src/ExpenseTracker.Core
Reference `..\..\src\ExpenseTracker.Core\ExpenseTracker.Core.csproj` added to the project.

$ dotnet sln list
Project(s)
----------
src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj
src/ExpenseTracker.Core/ExpenseTracker.Core.csproj
tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj
```

Read the output as a checklist: three projects created and restored, all three in the solution, and two references, each written as a relative path into the `.csproj`. The `xunit3` template also writes `global.json`, which you met in M24. Delete `Class1.cs` and `UnitTest1.cs` from the templates.

> [!TIP]
> `dotnet sln list` is the quickest way to see what a solution holds. If a project builds on its own but `dotnet build` at the root skips it, it isn't in the solution: `dotnet sln add` it.

A project reference is one line in the `.csproj`. Here is the command-line app's project file after the commands above (and one extra setting: `AssemblyName` names the program `expenses` instead of `ExpenseTracker.Cli`):

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>expenses</AssemblyName>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

</Project>
```

Where did `TargetFramework`, `Nullable` and `ImplicitUsings` go? They moved into one shared file, which comes later in this module.

## Folders and namespaces

Inside Core, files are grouped by job, and the **namespace follows the folder**: a file in `Domain/` is in `ExpenseTracker.Core.Domain`. Then a namespace tells you where to find a type, and a folder tells you what namespace to write.

```text
src/ExpenseTracker.Core/
├── Domain/      Category, Expense, ExpenseInput, MonthSummary, the exceptions
├── Services/    ExpenseService (what apps can do), ExpenseRules (the checks)
└── Storage/     IExpenseStore, InMemoryExpenseStore, SampleData
```

The **domain** types are plain data. A `Category` can have a monthly budget; an `Expense` belongs to a category by its `CategoryId`. They are classes with settable properties rather than records, because in M28 a database library will create and fill them for you, and that is simplest with classes.

```csharp
// src/ExpenseTracker.Core/Domain/Category.cs
namespace ExpenseTracker.Core.Domain;

public class Category
{
    public int Id { get; set; }
    public required string Name { get; set; }

    /// <summary>How much you mean to spend in this category each month, if you set a limit.</summary>
    public decimal? MonthlyBudget { get; set; }
}
```

```csharp
// src/ExpenseTracker.Core/Domain/Expense.cs
namespace ExpenseTracker.Core.Domain;

public class Expense
{
    public int Id { get; set; }
    public DateOnly Date { get; set; }
    public decimal Amount { get; set; }
    public string Description { get; set; } = "";
    public int CategoryId { get; set; }
}

/// <summary>What a caller sends to add or change an expense. The service checks it before anything is stored.</summary>
public record ExpenseInput(DateOnly Date, decimal Amount, int CategoryId, string Description);

/// <summary>Which expenses to list. Every part is optional.</summary>
public record ExpenseFilter(DateOnly? From = null, DateOnly? To = null, int? CategoryId = null);
```

`ExpenseInput` is a **record**: it's what a caller *asks for*, before any checks, and it never changes. The service turns a valid input into a stored `Expense`. Keeping the two apart means a caller can't set an `Id`, and the rules always run.

```csharp
// src/ExpenseTracker.Core/Domain/Summary.cs
namespace ExpenseTracker.Core.Domain;

public record CategoryTotal(int CategoryId, string Category, decimal Total, decimal? Budget)
{
    public bool OverBudget => Budget is decimal b && Total > b;
}

public record MonthSummary(int Year, int Month, decimal Total, IReadOnlyList<CategoryTotal> Categories);
```

The errors follow M20: one base class for everything the app expects to go wrong, so a front end can catch the family in one place, and a subclass for each kind. `ExpenseValidationException` carries *every* broken rule, keyed by field, because a person filling in a form wants to fix all their mistakes in one go. M27 sends exactly this dictionary back from the web API.

```csharp
// src/ExpenseTracker.Core/Domain/Errors.cs
namespace ExpenseTracker.Core.Domain;

/// <summary>Base class for every expected failure in the Expense Tracker.</summary>
public abstract class ExpenseTrackerException(string message) : Exception(message);

/// <summary>The input broke one or more rules. Errors are keyed by field name, ready for an API response.</summary>
public sealed class ExpenseValidationException(IReadOnlyDictionary<string, string[]> errors)
    : ExpenseTrackerException("The expense is not valid: " + string.Join("; ", errors.SelectMany(e => e.Value)))
{
    public IReadOnlyDictionary<string, string[]> Errors { get; } = errors;
}

public sealed class NotFoundException(string what, int id) : ExpenseTrackerException($"There is no {what} with id {id}.")
{
    public string What { get; } = what;
    public int Id { get; } = id;
}
```

## Depending on an interface: the store

Core must save expenses somewhere, but where? Today, a list in memory. In M26, a JSON file. In M28, a database. If `ExpenseService` used a `List<Expense>` directly, every change of storage would mean rewriting it.

So Core declares what it needs as an **interface**, and the service only ever talks to the interface. Whoever starts the app chooses the class behind it. This is the M24 idea (depend on an interface, so a test can pass a fake) used for a design reason as well as a testing one.

```csharp
// src/ExpenseTracker.Core/Storage/IExpenseStore.cs
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Storage;

/// <summary>Where expenses live. Core only knows this interface; the apps choose a store.</summary>
public interface IExpenseStore
{
    Task<IReadOnlyList<Category>> GetCategoriesAsync(CancellationToken ct = default);
    Task<Category?> FindCategoryAsync(int id, CancellationToken ct = default);
    Task<Category> AddCategoryAsync(Category category, CancellationToken ct = default);

    Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default);
    Task<Expense?> FindAsync(int id, CancellationToken ct = default);
    Task<Expense> AddAsync(Expense expense, CancellationToken ct = default);
    Task<bool> UpdateAsync(Expense expense, CancellationToken ct = default);
    Task<bool> DeleteAsync(int id, CancellationToken ct = default);

    /// <summary>Totals per category for the dates first to last, inclusive.</summary>
    Task<IReadOnlyList<CategoryTotal>> TotalsByCategoryAsync(DateOnly first, DateOnly last, CancellationToken ct = default);
}
```

Every method is `async` and takes a `CancellationToken` (M23), even though a list in memory never waits. A database and a file *do* wait, and changing a method from sync to async later means changing every caller, so the interface starts async.

The first store keeps two lists. Two details matter. It locks, because in M27 a web server calls it from many requests at once. And it hands out **copies**: if it returned the stored object itself, a caller that changed a property would change the store without going through the rules.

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

    // Callers get copies, so changing an object they hold can't change the store behind its back.
    static Category Copy(Category c) => new() { Id = c.Id, Name = c.Name, MonthlyBudget = c.MonthlyBudget };
    static Expense Copy(Expense e) =>
        new() { Id = e.Id, Date = e.Date, Amount = e.Amount, Description = e.Description, CategoryId = e.CategoryId };
}
```

`SampleData` fills an empty store with four categories and twelve expenses from November and December 2026, so every step of the project has the same data to show. Its full code is in the project solution at the end of the module.

## public and internal

Every type and member has an **access modifier** that says who can use it. Inside one project you've used `public` and `private`. Across projects, a third one matters:

| Modifier | Who can use it |
|---|---|
| `public` | any code, in any project that references this one |
| `internal` | only code in the same project (the same assembly, the same `.dll`) |
| `private` | only code inside the same type |

A type with no modifier is `internal`. That's a safe default: a library's **public surface** is a promise to every project that uses it, because changing it breaks them. Keep it to what callers need, and keep the helpers `internal` so you can change them freely.

The rules an expense must follow are such a helper. Front ends never call them directly; they call the service, and the service runs the rules:

```csharp
// src/ExpenseTracker.Core/Services/ExpenseRules.cs
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Services;

/// <summary>The rules an expense must follow. Internal: only this library (and its tests) use it directly.</summary>
internal static class ExpenseRules
{
    public const decimal MaxAmount = 1_000_000m;
    public const int MaxDescription = 200;

    /// <summary>Every broken rule, keyed by field. Empty means valid.</summary>
    public static Dictionary<string, string[]> Check(ExpenseInput input, DateOnly today, bool categoryExists)
    {
        var errors = new Dictionary<string, List<string>>();
        void Add(string field, string message) =>
            (errors.TryGetValue(field, out var list) ? list : errors[field] = []).Add(message);

        if (input.Amount <= 0) Add(nameof(input.Amount), "Amount must be more than zero.");
        else if (input.Amount > MaxAmount) Add(nameof(input.Amount), $"Amount must be at most {MaxAmount:N0}.");
        if (decimal.Round(input.Amount, 2) != input.Amount) Add(nameof(input.Amount), "Amount can have at most 2 decimal places.");
        if (input.Date > today) Add(nameof(input.Date), "Date can't be in the future.");
        if (string.IsNullOrWhiteSpace(input.Description)) Add(nameof(input.Description), "Description is required.");
        else if (input.Description.Length > MaxDescription)
            Add(nameof(input.Description), $"Description must be at most {MaxDescription} characters.");
        if (!categoryExists) Add(nameof(input.CategoryId), $"There is no category with id {input.CategoryId}.");

        return errors.ToDictionary(e => e.Key, e => e.Value.ToArray());
    }
}
```

If the command-line app tries to use it anyway, the compiler stops it:

```text
/Users/you/code/ExpenseTracker/src/ExpenseTracker.Cli/Program.cs(21,38): error CS0122: 'ExpenseRules' is inaccessible due to its protection level
```

The service is the public door. It takes the store and a `TimeProvider` (M24) through its constructor, checks every input before anything is stored, and turns "not there" into a `NotFoundException`:

```csharp
// src/ExpenseTracker.Core/Services/ExpenseService.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Storage;

namespace ExpenseTracker.Core.Services;

/// <summary>What the apps can do with expenses. Every app (CLI, API, UI) goes through here, so the rules live in one place.</summary>
public class ExpenseService(IExpenseStore store, TimeProvider clock)
{
    public Task<IReadOnlyList<Category>> CategoriesAsync(CancellationToken ct = default) => store.GetCategoriesAsync(ct);

    public Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default) => store.ListAsync(filter, ct);

    public async Task<Expense> GetAsync(int id, CancellationToken ct = default) =>
        await store.FindAsync(id, ct) ?? throw new NotFoundException("expense", id);

    public async Task<Expense> AddAsync(ExpenseInput input, CancellationToken ct = default)
    {
        await ValidateAsync(input, ct);
        return await store.AddAsync(ToExpense(0, input), ct);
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
        if (errors.Count > 0) throw new ExpenseValidationException(errors);
    }

    static Expense ToExpense(int id, ExpenseInput input) => new()
    {
        Id = id,
        Date = input.Date,
        Amount = input.Amount,
        CategoryId = input.CategoryId,
        Description = input.Description.Trim(),
    };
}
```

### Letting the tests in: InternalsVisibleTo

The rules are internal, but they're exactly what you want to test directly: one rule per test, with no store and no clock. A library can name one other project that may see its internals. That goes in the library's project file:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <ItemGroup>
    <!-- The tests may use this project's internal types too. -->
    <InternalsVisibleTo Include="ExpenseTracker.Tests" />
  </ItemGroup>

</Project>
```

Now the test project can call `ExpenseRules.Check`, and every other project still can't.

```csharp
// tests/ExpenseTracker.Tests/ExpenseRulesTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;

namespace ExpenseTracker.Tests;

// ExpenseRules is internal. This compiles only because Core says InternalsVisibleTo("ExpenseTracker.Tests").
public class ExpenseRulesTests
{
    static readonly DateOnly Today = new(2026, 12, 22);

    static ExpenseInput Valid() => new(Today, 12.50m, 1, "Lunch");

    [Fact]
    public void A_valid_expense_has_no_errors()
    {
        Assert.Empty(ExpenseRules.Check(Valid(), Today, categoryExists: true));
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-5)]
    [InlineData(1_000_000.01)]
    [InlineData(1.005)]
    public void Bad_amounts_are_errors_on_Amount(decimal amount)
    {
        var errors = ExpenseRules.Check(Valid() with { Amount = amount }, Today, categoryExists: true);

        Assert.Equal(["Amount"], errors.Keys);
    }

    [Fact]
    public void Today_is_fine_but_tomorrow_is_not()
    {
        Assert.Empty(ExpenseRules.Check(Valid() with { Date = Today }, Today, true));

        var errors = ExpenseRules.Check(Valid() with { Date = Today.AddDays(1) }, Today, true);

        Assert.Equal("Date can't be in the future.", Assert.Single(errors["Date"]));
    }

    [Fact]
    public void Every_broken_rule_is_reported_at_once()
    {
        var input = new ExpenseInput(Today.AddDays(1), -1m, 99, " ");

        var errors = ExpenseRules.Check(input, Today, categoryExists: false);

        Assert.Equal(["Amount", "Date", "Description", "CategoryId"], errors.Keys);
    }
}
```

> [!PITFALL]
> `InternalsVisibleTo` is for tests. Don't use it to let one app project reach into another library's internals: if a second project needs something, it's part of the public surface and should be made `public` on purpose.

## NuGet packages

Not every library is yours. **NuGet** is .NET's package registry: hundreds of thousands of libraries at nuget.org, each a `.nupkg` file (a zip with the `.dll` and a description). Microsoft ships much of .NET itself this way. You add a package to a project with one command; `dotnet` downloads it, and every later build restores it.

The service tests need a clock they control: `FakeTimeProvider`, from M24. It lives in a package:

```text
$ dotnet package add Microsoft.Extensions.TimeProvider.Testing --project tests/ExpenseTracker.Tests
info : Adding PackageReference for package 'Microsoft.Extensions.TimeProvider.Testing' into project '/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj'.
info :   CACHE https://api.nuget.org/v3/vulnerabilities/index.json
info : Package 'Microsoft.Extensions.TimeProvider.Testing' is compatible with all the specified frameworks in project '/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj'.
info : PackageReference for package 'Microsoft.Extensions.TimeProvider.Testing' version '11.1.0' added to file '/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj'.
log  : Restored /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj (in 303 ms).
```

(The output is trimmed to its main lines.) The package went into the test project at version 11.1.0, the newest that works with this project. Note the line about vulnerabilities: restore checks every package against a list of known security problems and warns you if one matches. To see what a project uses, and whether anything is out of date:

```text
$ dotnet package list --project tests/ExpenseTracker.Tests
  Determining projects to restore...
  Restored /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseTracker.Tests.csproj (in 407 ms).
  1 of 2 projects are up-to-date for restore.
Project 'ExpenseTracker.Tests' has the following package references
   [net10.0]:
   Top-level Package                                Requested   Resolved
   > Microsoft.Extensions.TimeProvider.Testing      11.1.0      11.1.0
   > xunit.v3.mtp-v2                                4.0.4       4.0.4

$ dotnet package list --outdated
  Determining projects to restore...
  Restored /Users/you/code/ExpenseTracker/src/ExpenseTracker.Cli/ExpenseTracker.Cli.csproj (in 161 ms).
  2 of 3 projects are up-to-date for restore.

The following sources were used:
   https://api.nuget.org/v3/index.json

The given project `ExpenseTracker.Cli` has no updates given the current sources.
The given project `ExpenseTracker.Core` has no updates given the current sources.
The given project `ExpenseTracker.Tests` has no updates given the current sources.
```

| Command | What it does |
|---|---|
| `dotnet package add Name --project P` | add the newest version of a package |
| `dotnet package add Name --version 10.0.16` | add one exact version (useful when the newest needs a newer .NET) |
| `dotnet package list` | the packages each project uses |
| `dotnet package list --outdated` | which ones have newer versions |
| `dotnet package list --vulnerable` | which ones have known security problems |
| `dotnet package remove Name --project P` | take one out |

> [!TIP]
> Before you add a package, look at it on nuget.org: how many downloads, when it was last updated, who publishes it, and its licence. Every package is code you didn't write running in your app, and every one is something you must keep up to date.

> [!NOTE]
> Older guides write `dotnet add P package Name` and `dotnet add P reference Q`. Those still work. .NET 10 adds the noun-first forms (`dotnet package add`, `dotnet reference add`), which read more like the rest of the command line. Both do the same thing.

## Settings every project shares

Three projects each saying `net10.0`, `Nullable` and `ImplicitUsings` is three places to forget when you upgrade. MSBuild, the engine behind `dotnet build`, looks for a file named **`Directory.Build.props`** in the project's folder and every folder above it, and reads it first. Put one at the solution root, and every project gets its settings:

```xml
<!-- Settings every project in the solution shares. MSBuild finds this file by walking up from each project. -->
<Project>
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <Authors>Your Name</Authors>
    <Version>0.1.0</Version>
  </PropertyGroup>
</Project>
```

Two settings here are about robustness:

- `TreatWarningsAsErrors` turns every compiler warning, such as a possible `null`, into an error. Warnings that are allowed pile up until nobody reads them; errors get fixed.
- `AnalysisLevel` set to `latest-recommended` switches on Microsoft's recommended **code analysis rules**: checks for common mistakes beyond what the compiler catches.

Turning the analyzers on for this project found two real things on its first build. The first was a parameter named `to` on an interface method. `to` is a keyword in Visual Basic, another .NET language, so a Visual Basic project could not easily implement `IExpenseStore`. The parameters became `first` and `last`. The second was every test name:

```text
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/ExpenseRulesTests.cs(15,17): error CA1707: Remove the underscores from member name ExpenseTracker.Tests.ExpenseRulesTests.A_valid_expense_has_no_errors() (https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1707)
```

Rule CA1707 says public names shouldn't have underscores, which is right for a library's public surface. Test names are different: `Add_refuses_invalid_input_and_stores_nothing` is meant to read as a sentence, and nobody calls it. So the rule is switched off for the tests only, in an **`.editorconfig`** at the root. Editors read the same file for formatting, so everyone's editor indents the same way:

```ini
# .editorconfig
root = true

[*.cs]
indent_style = space
indent_size = 4

# Test names read as sentences: Add_refuses_invalid_input. Allow the underscores there only.
[tests/**.cs]
dotnet_diagnostic.CA1707.severity = none
```

### One place for package versions

When two projects use the same package, they should use the same version. **Central package management** puts every version in a `Directory.Packages.props` at the root, and the projects name packages without versions:

```xml
<!-- Central package management: every NuGet version in one place. Projects name packages without versions. -->
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
  </PropertyGroup>
  <ItemGroup>
    <PackageVersion Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageVersion Include="xunit.v3.mtp-v2" Version="4.0.4" />
  </ItemGroup>
</Project>
```

With that file in place, the test project's references have no `Version`. To update a package for the whole solution, you change one line:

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
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\..\src\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

</Project>
```

> [!PITFALL]
> Once `ManagePackageVersionsCentrally` is on, a `PackageReference` with its own `Version` is an error (NU1008): move the version into `Directory.Packages.props`. `dotnet package add` knows about the central file and writes the version there for you. Central versions must also be exact: `--version 10.*` stops with "Centrally defined floating package versions are not allowed", so write `--version 10.0.16`.

## The command-line app

The front end is small on purpose. `Program.cs` picks the pieces (an in-memory store, sample data, the real clock) and runs a read-a-line loop:

```csharp
// src/ExpenseTracker.Cli/Program.cs
using System.Globalization;
using ExpenseTracker.Cli;
using ExpenseTracker.Core.Services;
using ExpenseTracker.Core.Storage;

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("en-US");   // $ and 1,234.50 on every machine

var store = new InMemoryExpenseStore();
await SampleData.SeedAsync(store);
var commands = new Commands(new ExpenseService(store, TimeProvider.System), Console.Out);

Console.WriteLine("Expense Tracker. Type 'help' for commands.");
while (true)
{
    Console.Write("> ");
    string? line = Console.ReadLine();
    if (line is null || line.Trim() == "quit") break;
    await commands.RunAsync(line);
}
```

`Commands` turns one line into one call on the service and prints the answer. It catches the app's own exceptions and prints them as messages, because a typo shouldn't end the program. It takes a `TextWriter` rather than writing to `Console` directly, so a test could pass a `StringWriter` and read what it printed. Its code is in the project solution. Here is a session:

```text
Expense Tracker. Type 'help' for commands.
> help
  categories                          list the categories and their ids
  list [yyyy-mm]                      expenses, all or for one month
  add yyyy-mm-dd amount category text add an expense
  delete id                           delete an expense
  summary yyyy-mm                     totals per category for a month
  quit
> categories
   1  Food       budget $400/month
   4  Fun        budget $100/month
   3  Home
   2  Transport  budget $120/month
> summary 2026-12
  December 2026: $1,381.84
    Home          $950.00
    Food          $168.25 of   $400.00
    Transport     $149.60 of   $120.00  OVER BUDGET
    Fun           $113.99 of   $100.00  OVER BUDGET
> add 2026-12-20 19.99 4 Cinema with Sam
  Added expense 13.
> add 2099-01-02 -5.555 9 x
  ! Amount must be more than zero.
  ! Amount can have at most 2 decimal places.
  ! Date can't be in the future.
  ! There is no category with id 9.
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
> delete 99
  ! There is no expense with id 99.
> quit
```

December is over budget for transport and fun, and the bad `add` reports all four problems at once: the rules ran in Core, and the console only printed them.

## Running the tests

`dotnet test` at the root builds all three projects and runs every test. The service tests use the in-memory store, the sample data and a `FakeTimeProvider` fixed at 22 December 2026:

```csharp
// tests/ExpenseTracker.Tests/ExpenseServiceTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;
using ExpenseTracker.Core.Storage;
using Microsoft.Extensions.Time.Testing;

namespace ExpenseTracker.Tests;

public class ExpenseServiceTests
{
    readonly InMemoryExpenseStore _store = new();
    readonly ExpenseService _service;
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public ExpenseServiceTests()
    {
        var clock = new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, 12, 0, 0, TimeSpan.Zero));
        clock.SetLocalTimeZone(TimeZoneInfo.Utc);
        _service = new ExpenseService(_store, clock);
        SampleData.SeedAsync(_store, _ct).GetAwaiter().GetResult();   // a constructor can't await
    }

    [Fact]
    public async Task Add_stores_a_trimmed_expense_with_a_new_id()
    {
        var added = await _service.AddAsync(new ExpenseInput(new(2026, 12, 20), 19.99m, 4, "  Cinema  "), _ct);

        var stored = await _service.GetAsync(added.Id, _ct);
        Assert.Equal(13, stored.Id);
        Assert.Equal("Cinema", stored.Description);
    }

    [Fact]
    public async Task Add_refuses_invalid_input_and_stores_nothing()
    {
        var ex = await Assert.ThrowsAsync<ExpenseValidationException>(
            () => _service.AddAsync(new ExpenseInput(new(2026, 12, 23), 5m, 1, "Tomorrow"), _ct));

        Assert.Contains("Date", ex.Errors.Keys);
        Assert.Equal(12, (await _service.ListAsync(new ExpenseFilter(), _ct)).Count);
    }

    [Fact]
    public async Task Missing_expenses_are_not_found()
    {
        await Assert.ThrowsAsync<NotFoundException>(() => _service.GetAsync(99, _ct));
        await Assert.ThrowsAsync<NotFoundException>(() => _service.DeleteAsync(99, _ct));
        await Assert.ThrowsAsync<NotFoundException>(
            () => _service.UpdateAsync(99, new ExpenseInput(new(2026, 12, 1), 1m, 1, "x"), _ct));
    }

    [Fact]
    public async Task The_summary_adds_up_each_category_and_flags_overspending()
    {
        MonthSummary summary = await _service.SummaryAsync(2026, 12, _ct);

        Assert.Equal(1381.84m, summary.Total);
        Assert.Equal(["Home", "Food", "Transport", "Fun"], summary.Categories.Select(c => c.Category));
        var transport = summary.Categories.Single(c => c.Category == "Transport");
        Assert.Equal(149.60m, transport.Total);
        Assert.True(transport.OverBudget);
        Assert.False(summary.Categories.Single(c => c.Category == "Home").OverBudget);   // no budget set
    }

    [Fact]
    public async Task A_month_with_nothing_in_it_is_empty_not_an_error()
    {
        MonthSummary summary = await _service.SummaryAsync(2026, 6, _ct);

        Assert.Equal(0m, summary.Total);
        Assert.Empty(summary.Categories);
    }
}
```

```text
Running tests from /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64)
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64) passed (814ms)
Test run summary: Passed!
  total: 25
  failed: 0
  succeeded: 25
  skipped: 0
  duration: 1s 104ms
```

The paths say `x64`; on an Apple Silicon Mac they say `arm64`. Everything else is the same.

## Practice

**1. A month type.** The service and the CLI both work out "the first and last day of a month" by hand. Write a `public readonly record struct MonthRange(int Year, int Month)` in Core with `First`, `Last`, `Contains(DateOnly)`, `Next()`, `Previous()`, `TryParse("2026-12", out month)` and a `ToString()` that gives back `2026-12`. Test February in a leap year, crossing a year boundary, and bad input.

:::solution
```csharp
// src/ExpenseTracker.Core/Practice/MonthRange.cs
using System.Globalization;

namespace ExpenseTracker.Core.Practice;

/// <summary>One calendar month, such as December 2026.</summary>
public readonly record struct MonthRange(int Year, int Month)
{
    public DateOnly First => new(Year, Month, 1);
    public DateOnly Last => First.AddMonths(1).AddDays(-1);

    public bool Contains(DateOnly date) => date.Year == Year && date.Month == Month;

    public MonthRange Next() => FromDate(First.AddMonths(1));
    public MonthRange Previous() => FromDate(First.AddMonths(-1));

    public static MonthRange FromDate(DateOnly date) => new(date.Year, date.Month);

    /// <summary>Reads "yyyy-MM", such as "2026-12".</summary>
    public static bool TryParse(string? text, out MonthRange month)
    {
        bool ok = DateOnly.TryParseExact(text, "yyyy-MM", CultureInfo.InvariantCulture, DateTimeStyles.None, out var d);
        month = ok ? FromDate(d) : default;
        return ok;
    }

    public override string ToString() => First.ToString("yyyy-MM", CultureInfo.InvariantCulture);
}
```

```csharp
// tests/ExpenseTracker.Tests/Practice/MonthRangeTests.cs
using ExpenseTracker.Core.Practice;

namespace ExpenseTracker.Tests.Practice;

public class MonthRangeTests
{
    [Theory]
    [InlineData(2026, 2, 28)]
    [InlineData(2028, 2, 29)]   // a leap year
    [InlineData(2026, 12, 31)]
    public void Last_is_the_last_day_of_the_month(int year, int month, int lastDay)
    {
        Assert.Equal(new DateOnly(year, month, lastDay), new MonthRange(year, month).Last);
    }

    [Fact]
    public void Next_and_Previous_cross_the_year()
    {
        Assert.Equal(new MonthRange(2027, 1), new MonthRange(2026, 12).Next());
        Assert.Equal(new MonthRange(2025, 12), new MonthRange(2026, 1).Previous());
    }

    [Theory]
    [InlineData("2026-12", true)]
    [InlineData("2026-13", false)]
    [InlineData("12-2026", false)]
    [InlineData("", false)]
    [InlineData(null, false)]
    public void TryParse_accepts_only_year_dash_month(string? text, bool ok)
    {
        Assert.Equal(ok, MonthRange.TryParse(text, out var month));
        if (ok) Assert.Equal(text, month.ToString());
    }
}
```
:::

**2. Export to CSV.** Add `CsvExport.Write(expenses, categoryNames, writer)` to Core: a header row, then one row per expense, in the CSV format spreadsheets read (RFC 4180: rows end in `\r\n`; a field holding a comma, quote or line break is wrapped in quotes, with quotes inside doubled). Keep the field-quoting helper `internal`, and test it directly.

:::hint
Write the quoting as `internal static string Field(string text)`, and test it with a theory: plain text, text with a comma, text with quotes. Format numbers and dates with `CultureInfo.InvariantCulture`, or a computer set to German writes `12,80`, and the comma breaks the row.
:::

:::solution
```csharp
// src/ExpenseTracker.Core/Practice/CsvExport.cs
using System.Globalization;
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Practice;

public static class CsvExport
{
    /// <summary>Writes expenses as CSV (RFC 4180): a header row, then one row per expense.</summary>
    public static void Write(IEnumerable<Expense> expenses, IReadOnlyDictionary<int, string> categoryNames, TextWriter output)
    {
        output.Write("Id,Date,Amount,Category,Description\r\n");
        foreach (var e in expenses)
        {
            output.Write(string.Join(',',
                e.Id.ToString(CultureInfo.InvariantCulture),
                e.Date.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
                e.Amount.ToString("0.00", CultureInfo.InvariantCulture),
                Field(categoryNames[e.CategoryId]),
                Field(e.Description)));
            output.Write("\r\n");
        }
    }

    /// <summary>Quotes a field that holds a comma, quote or line break, and doubles any quotes inside.</summary>
    internal static string Field(string text) =>
        text.AsSpan().IndexOfAny(",\"\r\n") >= 0 ? "\"" + text.Replace("\"", "\"\"", StringComparison.Ordinal) + "\"" : text;
}
```

```csharp
// tests/ExpenseTracker.Tests/Practice/CsvExportTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Practice;

namespace ExpenseTracker.Tests.Practice;

public class CsvExportTests
{
    [Theory]
    [InlineData("Lunch", "Lunch")]
    [InlineData("Lunch, with Sam", "\"Lunch, with Sam\"")]
    [InlineData("The \"big\" shop", "\"The \"\"big\"\" shop\"")]
    public void Fields_are_quoted_only_when_they_need_it(string text, string expected)
    {
        Assert.Equal(expected, CsvExport.Field(text));   // internal, visible to the tests
    }

    [Fact]
    public void Writes_a_header_and_one_row_per_expense()
    {
        var expenses = new[]
        {
            new Expense { Id = 7, Date = new(2026, 12, 4), Amount = 12.8m, CategoryId = 1, Description = "Lunch, with Sam" },
        };
        var output = new StringWriter();

        CsvExport.Write(expenses, new Dictionary<int, string> { [1] = "Food" }, output);

        Assert.Equal("Id,Date,Amount,Category,Description\r\n7,2026-12-04,12.80,Food,\"Lunch, with Sam\"\r\n", output.ToString());
    }
}
```
:::

**3. Pack the library.** Make Core a NuGet package of your own with `dotnet pack`, and look inside the `.nupkg`. What is in it, and what is missing?

:::solution
```text
$ dotnet pack src/ExpenseTracker.Core -c Release -o artifacts
  Determining projects to restore...
  All projects are up-to-date for restore.
  ExpenseTracker.Core -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/bin/Release/net10.0/ExpenseTracker.Core.dll
  The package ExpenseTracker.Core.0.1.0 is missing a readme. Go to https://aka.ms/nuget/authoring-best-practices/readme to learn why package readmes are important.
  Successfully created package '/Users/you/code/ExpenseTracker/artifacts/ExpenseTracker.Core.0.1.0.nupkg'.
$ ls artifacts
ExpenseTracker.Core.0.1.0.nupkg
```

The package is a zip. Inside are the `.dll` under `lib/net10.0/`, and a `.nuspec` with the name, version (`0.1.0`, from `Directory.Build.props`) and author. It warns that there is no readme: a package on nuget.org should have one, added with `<PackageReadmeFile>`. You don't need to publish Core; packing it shows that a class library is exactly what NuGet packages are made of.
:::

## Project: Expense Tracker, step 1

> [!PROJECT]
> Build the Expense Tracker's foundation as a solution of three projects:
> 1. **`ExpenseTracker.Core`**, a class library with the domain (`Category`, `Expense`, `ExpenseInput`, `MonthSummary`, the exceptions), an `IExpenseStore` interface with an in-memory store, an `internal` set of rules, and a public `ExpenseService` that validates input (amount above zero with at most 2 decimals, no future dates, a description of at most 200 characters, an existing category) and summarises a month per category against its budget;
> 2. **`ExpenseTracker.Cli`**, a console app with the commands `categories`, `list [yyyy-mm]`, `add`, `delete` and `summary yyyy-mm`, that prints errors as messages and keeps running;
> 3. **`ExpenseTracker.Tests`**, testing the internal rules directly and the service through the in-memory store with a fake clock.
>
> Share settings through `Directory.Build.props`, package versions through `Directory.Packages.props`, and keep the analyzers on with warnings as errors.

:::hint
Build from the bottom up: the domain types, then the store, then the rules with their tests, then the service with its tests. Only write the CLI once `dotnet test` is green: by then it's just parsing and printing.
:::

:::hint
To find the expenses for a month, the first day is `new DateOnly(year, month, 1)` and the last day is `first.AddMonths(1).AddDays(-1)`. That handles 28, 29, 30 and 31 days without a table.
:::

:::solution Project solution
Here are the files not already shown in full above. The domain, store interface, store, rules, service, both project files and both test classes are in the sections above.

```csharp
// src/ExpenseTracker.Core/Storage/SampleData.cs
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Storage;

/// <summary>A few categories and a month and a half of expenses, so a new store has something to show.</summary>
public static class SampleData
{
    public static async Task SeedAsync(IExpenseStore store, CancellationToken ct = default)
    {
        if ((await store.GetCategoriesAsync(ct)).Count > 0) return;   // only seed an empty store

        var food = await store.AddCategoryAsync(new Category { Name = "Food", MonthlyBudget = 400m }, ct);
        var transport = await store.AddCategoryAsync(new Category { Name = "Transport", MonthlyBudget = 120m }, ct);
        var home = await store.AddCategoryAsync(new Category { Name = "Home" }, ct);
        var fun = await store.AddCategoryAsync(new Category { Name = "Fun", MonthlyBudget = 100m }, ct);

        (string Date, decimal Amount, Category Category, string Description)[] rows =
        [
            ("2026-11-03", 62.40m, food, "Groceries"),
            ("2026-11-05", 45.00m, transport, "Bus pass top-up"),
            ("2026-11-14", 950.00m, home, "Rent"),
            ("2026-11-20", 38.50m, fun, "Concert ticket"),
            ("2026-12-01", 950.00m, home, "Rent"),
            ("2026-12-02", 84.15m, food, "Groceries"),
            ("2026-12-04", 12.80m, food, "Lunch with Sam"),
            ("2026-12-06", 60.00m, transport, "Train to the coast"),
            ("2026-12-09", 71.30m, food, "Groceries"),
            ("2026-12-12", 64.99m, fun, "Board game"),
            ("2026-12-13", 49.00m, fun, "Climbing day pass"),
            ("2026-12-15", 89.60m, transport, "Bus pass"),
        ];
        foreach (var (date, amount, category, description) in rows)
            await store.AddAsync(new Expense
            {
                Date = DateOnly.Parse(date, System.Globalization.CultureInfo.InvariantCulture),
                Amount = amount,
                CategoryId = category.Id,
                Description = description,
            }, ct);
    }
}
```

```csharp
// src/ExpenseTracker.Cli/Commands.cs
using System.Globalization;
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;

namespace ExpenseTracker.Cli;

/// <summary>Turns one typed line into a call on the service, and prints the result.</summary>
public class Commands(ExpenseService service, TextWriter output)
{
    public async Task RunAsync(string line)
    {
        string[] words = line.Split(' ', 2, StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (words.Length == 0) return;
        string rest = words.Length > 1 ? words[1] : "";
        try
        {
            switch (words[0].ToLowerInvariant())
            {
                case "help": Help(); break;
                case "categories": await CategoriesAsync(); break;
                case "list": await ListAsync(rest); break;
                case "add": await AddAsync(rest); break;
                case "delete": await DeleteAsync(rest); break;
                case "summary": await SummaryAsync(rest); break;
                default: output.WriteLine($"Unknown command '{words[0]}'. Type 'help'."); break;
            }
        }
        catch (ExpenseValidationException ex)
        {
            foreach (var message in ex.Errors.SelectMany(e => e.Value)) output.WriteLine($"  ! {message}");
        }
        catch (ExpenseTrackerException ex)
        {
            output.WriteLine($"  ! {ex.Message}");
        }
        catch (FormatException ex)
        {
            output.WriteLine($"  ! {ex.Message} Type 'help'.");
        }
    }

    void Help() => output.WriteLine("""
          categories                          list the categories and their ids
          list [yyyy-mm]                      expenses, all or for one month
          add yyyy-mm-dd amount category text add an expense
          delete id                           delete an expense
          summary yyyy-mm                     totals per category for a month
          quit
        """);

    async Task CategoriesAsync()
    {
        foreach (var c in await service.CategoriesAsync())
            output.WriteLine($"  {c.Id,2}  {c.Name,-10} {(c.MonthlyBudget is decimal b ? $"budget {b:C0}/month" : "")}".TrimEnd());
    }

    async Task ListAsync(string month)
    {
        var filter = month.Length == 0 ? new ExpenseFilter() : MonthFilter(ParseMonth(month));
        var names = (await service.CategoriesAsync()).ToDictionary(c => c.Id, c => c.Name);
        var expenses = await service.ListAsync(filter);
        foreach (var e in expenses)
            output.WriteLine($"  {e.Id,3}  {e.Date:yyyy-MM-dd}  {e.Amount,10:C}  {names[e.CategoryId],-10} {e.Description}");
        output.WriteLine($"  {expenses.Count} expenses, {expenses.Sum(e => e.Amount):C}");
    }

    async Task AddAsync(string rest)
    {
        string[] parts = rest.Split(' ', 4, StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length < 4) throw new FormatException("Usage: add yyyy-mm-dd amount category description.");
        var input = new ExpenseInput(
            DateOnly.ParseExact(parts[0], "yyyy-MM-dd", CultureInfo.InvariantCulture),
            decimal.Parse(parts[1], CultureInfo.InvariantCulture),
            int.Parse(parts[2], CultureInfo.InvariantCulture),
            parts[3]);
        var added = await service.AddAsync(input);
        output.WriteLine($"  Added expense {added.Id}.");
    }

    async Task DeleteAsync(string rest)
    {
        await service.DeleteAsync(int.Parse(rest, CultureInfo.InvariantCulture));
        output.WriteLine("  Deleted.");
    }

    async Task SummaryAsync(string month)
    {
        var (year, m) = ParseMonth(month);
        var summary = await service.SummaryAsync(year, m);
        output.WriteLine($"  {new DateOnly(year, m, 1):MMMM yyyy}: {summary.Total:C}");
        foreach (var t in summary.Categories)
        {
            string budget = t.Budget is decimal b ? $"of {b,9:C}{(t.OverBudget ? "  OVER BUDGET" : "")}" : "";
            output.WriteLine($"    {t.Category,-10} {t.Total,10:C} {budget}".TrimEnd());
        }
    }

    static (int Year, int Month) ParseMonth(string text)
    {
        var d = DateOnly.ParseExact(text, "yyyy-MM", CultureInfo.InvariantCulture);
        return (d.Year, d.Month);
    }

    static ExpenseFilter MonthFilter((int Year, int Month) m)
    {
        var first = new DateOnly(m.Year, m.Month, 1);
        return new ExpenseFilter(first, first.AddMonths(1).AddDays(-1));
    }
}
```

Run it with `dotnet run --project src/ExpenseTracker.Cli`, and the tests with `dotnet test` from the solution folder.
:::

> [!CHALLENGE]
> Add a `budget <category id> <amount>` command that sets or clears a category's monthly budget. It needs a new method on `IExpenseStore`, the in-memory store, and the service, plus a rule (a budget can't be negative) with a test. Notice that the CLI change is the smallest of the three.

## Quick reference

| Need | Use |
|---|---|
| A solution | `dotnet new sln -n App` (writes `App.slnx`) |
| A library / an app | `dotnet new classlib -n App.Core -o src/App.Core`, `dotnet new console -n App.Cli -o src/App.Cli` |
| Add to the solution | `dotnet sln add src/App.Core`; check with `dotnet sln list` |
| Reference a project | `dotnet reference add src/App.Core --project src/App.Cli` (or `dotnet add src/App.Cli reference src/App.Core`) |
| Reference direction | front ends and tests → Core; Core references none of them |
| Hide a helper | `internal` (the default for types); `public` only for what callers need |
| Let tests see internals | `<InternalsVisibleTo Include="App.Tests" />` in the library's `.csproj` |
| Add a package | `dotnet package add Name --project P`; an exact version with `--version 10.0.16` |
| Check packages | `dotnet package list --outdated`, `--vulnerable` |
| Shared settings | `Directory.Build.props` at the root |
| One version per package | `Directory.Packages.props` + `ManagePackageVersionsCentrally` |
| Stricter checks | `TreatWarningsAsErrors`, `AnalysisLevel` `latest-recommended`; tune rules in `.editorconfig` |
| Make a package | `dotnet pack -c Release -o artifacts` |

## Self-check

**Q1.** Why do the Expense Tracker's rules live in a class library instead of the console app?

:::answer
So every front end uses the same rules. The CLI, the web API (M27) and the web UI (M29) all reference Core and call the same `ExpenseService`; if the rules lived in the CLI, the others would need copies, and copies drift apart. It also lets the tests test the exact code that every front end runs.
:::

**Q2.** Core needs to store expenses, and the database code will live in another project later. How can Core use storage without referencing that project?

:::answer
Core declares an interface, `IExpenseStore`, with what it needs, and `ExpenseService` only talks to the interface. The storage project references Core and implements the interface; the app that starts everything passes the real store in. The reference still points one way, towards Core.
:::

**Q3.** What is the difference between `internal` and `private`, and what does a class with no modifier get?

:::answer
`private` members can only be used inside their own type; `internal` ones can be used anywhere in the same project (assembly), but not from another project. A top-level class with no modifier is `internal`.
:::

**Q4.** What does `InternalsVisibleTo` do, and why use it only for tests?

:::answer
It lets one named project use the library's `internal` types and members, so the tests can test helpers like `ExpenseRules` directly. Any other project that needs something should get it through the public surface, made public on purpose; otherwise internals stop being free to change.
:::

**Q5.** Your solution has five projects. How do you move them all to a new .NET version, and all of them to a new version of one package?

:::answer
Change `TargetFramework` once in `Directory.Build.props`, which every project reads, and change the package's `PackageVersion` once in `Directory.Packages.props` (central package management). Each is a one-line change, however many projects there are.
:::

---
title: "M29: A web UI with Blazor"
group: "Part 5: Building apps"
summary: Blazor components, parameters, events and binding, EditForm and validation, render modes and prerendering, and calling an API with HttpClient.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- What Blazor is, and how a page is built from **components**
- Razor syntax: markup with C# in it
- Parameters, event callbacks and data binding between components
- Forms with `EditForm`, validation attributes, and showing the API's own errors on the form
- Render modes, prerendering, and why a page can load its data twice
- Calling a web API with a typed `HttpClient`

Step 5 of the Expense Tracker: a web app where you see the month's spending as a chart against your budgets, list and filter expenses, and add, edit and delete them, all through the API from M27.

## What Blazor is

**Blazor** is ASP.NET Core's framework for interactive web UIs written in C#. A UI is a tree of **components**: `.razor` files that mix HTML with C#. A component renders markup from its state; when the state changes (a click, data arriving), Blazor renders it again and updates only the parts of the page that changed.

Where does the C# run? That's the **render mode**:

| Render mode | The C# runs | Good for |
|---|---|---|
| Static server rendering | on the server, once per request; the browser gets plain HTML | pages that only show things |
| Interactive Server | on the server; clicks travel over a WebSocket connection (SignalR) and page updates come back | apps on a network you control; nothing to download |
| Interactive WebAssembly | in the browser, on .NET compiled to WebAssembly | offline-capable apps; no server round trip per click |
| Interactive Auto | Server first, then WebAssembly once it has downloaded | the best of both, at the cost of complexity |

The Expense Tracker uses **Interactive Server** everywhere: it's the simplest, and the app talks to an API on the same network anyway. Everything in this module works the same way in the other interactive modes.

## The web project

```text
$ dotnet new blazor -n ExpenseTracker.Web -o src/ExpenseTracker.Web --interactivity Server --all-interactive --empty --no-https
The template "Blazor Web App" was created successfully.
$ dotnet sln add src/ExpenseTracker.Web
Project `src/ExpenseTracker.Web/ExpenseTracker.Web.csproj` added to the solution.
$ dotnet reference add src/ExpenseTracker.Core --project src/ExpenseTracker.Web
Reference `..\ExpenseTracker.Core\ExpenseTracker.Core.csproj` added to the project.
```

`--all-interactive` makes every page interactive, `--empty` leaves out the sample pages, and `--no-https` keeps local development on plain HTTP like the API. The web app references Core, but only for its types (`Expense`, `Category`, `MonthSummary`), so it reads the API's JSON straight into the same classes. It never calls `ExpenseService`: all data comes over HTTP.

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <BlazorDisableThrowNavigationException>true</BlazorDisableThrowNavigationException>
  </PropertyGroup>

  <ItemGroup>
    <!-- Only for the shared types (Expense, Category, MonthSummary...). The data comes from the API. -->
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

</Project>
```

`App.razor` is the HTML page that holds everything, and `Routes.razor` picks a page by URL. `@rendermode="InteractiveServer"` on `Routes` is what made every page interactive:

```razor
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <base href="/" />
    <ResourcePreloader />
    <link rel="stylesheet" href="@Assets["app.css"]" />
    <link rel="stylesheet" href="@Assets["ExpenseTracker.Web.styles.css"]" />
    <link rel="icon" href="data:," />
    <ImportMap />
    <HeadOutlet @rendermode="InteractiveServer" />
</head>

<body>
    <Routes @rendermode="InteractiveServer" />
    <ReconnectModal />
    <script src="@Assets["_framework/blazor.web.js"]"></script>
</body>

</html>
```

## Calling the API: a typed HttpClient

All of the web app's calls to the API live in one class, a **typed client**. It takes an `HttpClient` in its constructor and turns each API call into a C# method:

```csharp
// src/ExpenseTracker.Web/ExpenseApiClient.cs
using System.Globalization;
using System.Net;
using System.Net.Http.Json;
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Web;

/// <summary>The API said no: one or more fields broke its rules. Errors are keyed by the JSON field name.</summary>
public sealed class ApiValidationException(IDictionary<string, string[]> errors)
    : Exception("The API rejected the expense.")
{
    public IDictionary<string, string[]> Errors { get; } = errors;
}

/// <summary>
/// A typed client: every call the web app makes to the Expense Tracker API, in one class.
/// The HttpClient it gets is set up in Program.cs (base address, lifetime, handlers).
/// </summary>
public sealed class ExpenseApiClient(HttpClient http)
{
    public async Task<IReadOnlyList<Category>> CategoriesAsync(CancellationToken ct = default) =>
        await http.GetFromJsonAsync<List<Category>>("api/categories", ct) ?? [];

    public async Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default)
    {
        var query = new List<string>();
        if (filter.From is DateOnly from) query.Add("from=" + from.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture));
        if (filter.To is DateOnly to) query.Add("to=" + to.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture));
        if (filter.CategoryId is int id) query.Add("categoryId=" + id.ToString(CultureInfo.InvariantCulture));
        string url = "api/expenses" + (query.Count > 0 ? "?" + string.Join('&', query) : "");
        return await http.GetFromJsonAsync<List<Expense>>(url, ct) ?? [];
    }

    /// <summary>The expense, or null if there's no expense with that id.</summary>
    public async Task<Expense?> GetAsync(int id, CancellationToken ct = default)
    {
        using var response = await http.GetAsync($"api/expenses/{id}", ct);
        if (response.StatusCode == HttpStatusCode.NotFound) return null;
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync<Expense>(ct);
    }

    public async Task<Expense> AddAsync(ExpenseInput input, CancellationToken ct = default)
    {
        using var response = await http.PostAsJsonAsync("api/expenses", input, ct);
        return await ReadExpenseAsync(response, ct);
    }

    public async Task<Expense> UpdateAsync(int id, ExpenseInput input, CancellationToken ct = default)
    {
        using var response = await http.PutAsJsonAsync($"api/expenses/{id}", input, ct);
        return await ReadExpenseAsync(response, ct);
    }

    public async Task DeleteAsync(int id, CancellationToken ct = default)
    {
        using var response = await http.DeleteAsync($"api/expenses/{id}", ct);
        if (response.StatusCode != HttpStatusCode.NotFound) response.EnsureSuccessStatusCode();   // already gone is fine
    }

    public async Task<MonthSummary> SummaryAsync(int year, int month, CancellationToken ct = default) =>
        await http.GetFromJsonAsync<MonthSummary>($"api/summary/{year}/{month}", ct)
            ?? throw new InvalidOperationException("The API sent an empty summary.");

    static async Task<Expense> ReadExpenseAsync(HttpResponseMessage response, CancellationToken ct)
    {
        if (response.StatusCode == HttpStatusCode.BadRequest)
        {
            // The API answers broken rules with validation problem details (M27).
            var problem = await response.Content.ReadFromJsonAsync<HttpValidationProblemDetails>(ct);
            throw new ApiValidationException(problem?.Errors ?? new Dictionary<string, string[]>());
        }
        response.EnsureSuccessStatusCode();   // anything else unexpected becomes an HttpRequestException
        return await response.Content.ReadFromJsonAsync<Expense>(ct)
            ?? throw new InvalidOperationException("The API sent an empty expense.");
    }
}
```

The `System.Net.Http.Json` helpers (`GetFromJsonAsync`, `PostAsJsonAsync`, `ReadFromJsonAsync`) send and read JSON with the same web defaults as the API: camelCase names, ISO dates. The client also translates the API's answers into what a C# caller expects: a 404 becomes `null`, a validation problem (M27's 400) becomes an `ApiValidationException` with the field errors, and anything else unexpected becomes an `HttpRequestException`.

`Program.cs` registers it with `AddHttpClient<ExpenseApiClient>`, giving it the API's address from configuration:

```csharp
// src/ExpenseTracker.Web/Program.cs
using System.Globalization;
using ExpenseTracker.Web;
using ExpenseTracker.Web.Components;

// Dollars and US dates for every user. (A real app would pick per user; see "localization" in the docs.)
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.GetCultureInfo("en-US");

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddRazorComponents()
    .AddInteractiveServerComponents();

// A typed HttpClient: the factory creates and recycles the connections, so the app never runs out of sockets.
string apiBase = builder.Configuration["ExpenseApi:BaseAddress"]
    ?? throw new InvalidOperationException("ExpenseApi:BaseAddress is missing.");
builder.Services.AddHttpClient<ExpenseApiClient>(client => client.BaseAddress = new Uri(apiBase));

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error", createScopeForErrors: true);
}
app.UseStatusCodePagesWithReExecute("/not-found", createScopeForStatusCodePages: true);
app.UseAntiforgery();

app.MapStaticAssets();
app.MapRazorComponents<App>()
    .AddInteractiveServerRenderMode();

app.Run();
```

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "ExpenseApi": {
    "BaseAddress": "http://localhost:5080/"
  }
}
```

> [!PITFALL]
> Never write `new HttpClient()` for each call. Each one opens its own connections, and a busy app runs out of sockets; one shared `HttpClient` forever never notices when a server's address changes. `AddHttpClient` gets both right: the factory hands out clients that share a pool of connections and recycles them every few minutes.

## Components

A component is a `.razor` file. Markup is HTML; `@` switches to C#: `@Total.Category` writes a value, `@if` and `@foreach` control what's rendered, and the `@code` block holds the component's fields, properties and methods. Here is the chart bar, the smallest component in the app:

```razor
@* src/ExpenseTracker.Web/Components/Shared/BudgetBar.razor *@
@* One category's spending as a bar: full width is the budget (or the biggest total, if there's no budget). *@

<div class="bar-row">
    <span class="bar-label">@Total.Category</span>
    <div class="bar-track">
        <div class="bar @(Total.OverBudget ? "over" : "")" style="width: @Width%"></div>
    </div>
    <span class="bar-amount">
        @Total.Total.ToString("C")
        @if (Total.Budget is decimal budget)
        {
            <small> of @budget.ToString("C0")</small>
        }
    </span>
</div>

@code {
    [Parameter, EditorRequired] public CategoryTotal Total { get; set; } = default!;

    /// <summary>The amount that fills the bar when there's no budget: the month's largest total.</summary>
    [Parameter] public decimal Scale { get; set; } = 1;

    string Width => (Math.Min(Total.Total / (Total.Budget ?? Scale), 1m) * 100m)
        .ToString("0.#", System.Globalization.CultureInfo.InvariantCulture);
}
```

### Parameters

`[Parameter]` properties are how a parent passes data in, written like HTML attributes: `<BudgetBar Total="t" Scale="_largest" />`. `EditorRequired` makes the compiler warn if a parent forgets one. Parameters flow down only: a child never changes its parent's data directly.

The layout wraps every page. `@Body` is where the page goes, and `NavLink` is a link that gets the `active` class when its URL is the current one:

```razor
@* src/ExpenseTracker.Web/Components/Layout/MainLayout.razor *@
@inherits LayoutComponentBase

<header class="top">
    <span class="brand">Expense Tracker</span>
    <nav>
        <NavLink href="" Match="NavLinkMatch.All">Summary</NavLink>
        <NavLink href="expenses" Match="NavLinkMatch.All">Expenses</NavLink>
        <NavLink href="expenses/new">Add expense</NavLink>
    </nav>
</header>

<main>
    @Body
</main>

<div id="blazor-error-ui" data-nosnippet>
    An unhandled error has occurred.
    <a href="." class="reload">Reload</a>
    <span class="dismiss">🗙</span>
</div>
```

### Pages

A page is a component with an `@page` route. `@inject` gets a service from dependency injection, just like a constructor parameter in M26. The summary page shows the chart for one month; `[SupplyParameterFromQuery]` reads `?month=2026-12` from the URL:

```razor
@* src/ExpenseTracker.Web/Components/Pages/Home.razor *@
@page "/"
@inject ExpenseApiClient Api

<PageTitle>Summary - Expense Tracker</PageTitle>

<h1>@_month.ToString("MMMM yyyy")</h1>

<div class="month-nav">
    <a href="?month=@_month.AddMonths(-1).ToString("yyyy-MM")">&larr; Previous</a>
    <a href="?month=@_month.AddMonths(1).ToString("yyyy-MM")">Next &rarr;</a>
</div>

@if (Summary is null)
{
    <p>Loading...</p>
}
else if (Summary.Categories.Count == 0)
{
    <p>Nothing spent this month.</p>
}
else
{
    <p class="total">Spent: <strong>@Summary.Total.ToString("C")</strong></p>
    <div class="chart">
        @foreach (var t in Summary.Categories)
        {
            <BudgetBar Total="t" Scale="_largest" />
        }
    </div>
}

@code {
    /// <summary>From the query string: ?month=2026-12. Missing or bad means this month.</summary>
    [SupplyParameterFromQuery(Name = "month")] public string? MonthText { get; set; }

    // Kept from the prerender to the interactive render, so the API is only asked once.
    [PersistentState] public MonthSummary? Summary { get; set; }

    DateOnly _month;
    decimal _largest = 1;

    protected override async Task OnParametersSetAsync()
    {
        _month = DateOnly.TryParseExact(MonthText, "yyyy-MM", out var m) ? m : DateOnly.FromDateTime(DateTime.Today);
        _month = new DateOnly(_month.Year, _month.Month, 1);
        if (Summary is null || Summary.Year != _month.Year || Summary.Month != _month.Month)
            Summary = await Api.SummaryAsync(_month.Year, _month.Month);
        _largest = Summary.Categories.Count > 0 ? Summary.Categories.Max(c => c.Total) : 1;
    }
}
```

A component's **lifecycle** methods are where it loads data. `OnInitializedAsync` runs once when the component is created; `OnParametersSetAsync` runs after that *and* whenever its parameters change, which matters here: clicking "Next" changes only the query string, so Blazor keeps the same page component and only sets new parameters.

## Prerendering, and loading twice

Open the summary page, and the API's request log from M27 shows something odd:

```text
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/summary/2026/12 -> 200 in 2.3 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/summary/2026/12 -> 200 in 2.4 ms
```

One page, two identical requests. This is **prerendering**: by default, an interactive page is first rendered on the server as plain HTML, so the browser shows content at once (and search engines can read it). Then the interactive version starts over the WebSocket, creates the component again, and runs `OnParametersSetAsync` again.

The fix is `[PersistentState]` on the property that holds the data, as on `Summary` in the page above. The server saves its value into the prerendered page, and the interactive component starts with it already set, so the `if (Summary is null ...)` check skips the second call. With it, the same page load sends exactly one request to the API.

> [!TIP]
> Any page that loads data on start-up has this double-load. Watch your API's log while you click around your UI; a request that always comes in pairs is prerendering.

## Events and binding

The expenses page filters by month and category, and deletes with a two-step confirmation:

```razor
@* src/ExpenseTracker.Web/Components/Pages/Expenses.razor *@
@page "/expenses"
@inject ExpenseApiClient Api

<PageTitle>Expenses - Expense Tracker</PageTitle>

<h1>Expenses</h1>

<div class="filters">
    <label>
        Month
        <input type="month" @bind="_month" @bind:after="LoadAsync" />
    </label>
    <label>
        Category
        <select @bind="_categoryId" @bind:after="LoadAsync">
            <option value="0">All</option>
            @foreach (var c in _categories)
            {
                <option value="@c.Id">@c.Name</option>
            }
        </select>
    </label>
</div>

@if (_expenses is null)
{
    <p>Loading...</p>
}
else
{
    <table>
        <thead>
            <tr><th>Date</th><th>Category</th><th>Description</th><th class="num">Amount</th><th></th></tr>
        </thead>
        <tbody>
            @foreach (var e in _expenses)
            {
                <tr @key="e.Id">
                    <td>@e.Date.ToString("yyyy-MM-dd")</td>
                    <td>@_names.GetValueOrDefault(e.CategoryId)</td>
                    <td>@e.Description</td>
                    <td class="num">@e.Amount.ToString("C")</td>
                    <td class="actions">
                        <a href="expenses/@e.Id/edit">Edit</a>
                        @if (_confirmDelete == e.Id)
                        {
                            <button class="danger" @onclick="() => DeleteAsync(e.Id)">Really delete?</button>
                            <button @onclick="() => _confirmDelete = null">Keep</button>
                        }
                        else
                        {
                            <button @onclick="() => _confirmDelete = e.Id">Delete</button>
                        }
                    </td>
                </tr>
            }
        </tbody>
        <tfoot>
            <tr><td colspan="3">@_expenses.Count expenses</td><td class="num">@_expenses.Sum(e => e.Amount).ToString("C")</td><td></td></tr>
        </tfoot>
    </table>
}

@code {
    [SupplyParameterFromQuery(Name = "month")] public string? MonthText { get; set; }

    IReadOnlyList<Category> _categories = [];
    Dictionary<int, string> _names = [];
    IReadOnlyList<Expense>? _expenses;
    DateTime? _month;   // an <input type="month"> binds to a DateTime: the first of the month
    int _categoryId;
    int? _confirmDelete;

    protected override async Task OnInitializedAsync()
    {
        _month = DateTime.TryParseExact(MonthText, "yyyy-MM", null, System.Globalization.DateTimeStyles.None, out var m)
            ? m : new DateTime(DateTime.Today.Year, DateTime.Today.Month, 1);
        _categories = await Api.CategoriesAsync();
        _names = _categories.ToDictionary(c => c.Id, c => c.Name);
        await LoadAsync();
    }

    async Task LoadAsync()
    {
        ExpenseFilter filter = new(CategoryId: _categoryId == 0 ? null : _categoryId);
        if (_month is DateTime month)
        {
            var first = DateOnly.FromDateTime(month);
            filter = filter with { From = first, To = first.AddMonths(1).AddDays(-1) };
        }
        _expenses = await Api.ListAsync(filter);
    }

    async Task DeleteAsync(int id)
    {
        await Api.DeleteAsync(id);
        _confirmDelete = null;
        await LoadAsync();
    }
}
```

- `@onclick="() => _confirmDelete = e.Id"` runs C# when the button is clicked. After every event handler, Blazor renders the component again, which is how "Delete" turns into "Really delete?" and "Keep" with no extra code.
- `@bind="_categoryId"` is **two-way binding**: the select shows the field's value, and choosing an option sets the field. `@bind:after="LoadAsync"` runs a method once the value has changed, here to reload the list.
- An `<input type="month">` binds to a `DateTime`, the first of the month.
- `@key="e.Id"` tells Blazor which row is which, so that after a delete it removes the right row instead of reusing rows and shifting their contents.

## Forms and validation

Adding and editing share one form component. Blazor's `EditForm` tracks the fields and their validation state, and the `Input*` components (`InputDate`, `InputNumber`, `InputSelect`, `InputText`) bind to the model and mark invalid fields.

The model is a small class for the form, with **validation attributes** from `System.ComponentModel.DataAnnotations`. `DataAnnotationsValidator` checks them in the browser before anything is sent, for instant feedback:

```csharp
// src/ExpenseTracker.Web/ExpenseFormModel.cs
using System.ComponentModel.DataAnnotations;
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Web;

/// <summary>
/// What the form edits. Nullable, so an empty box is "nothing typed yet" rather than 0.
/// The attributes give instant feedback in the browser; the API's rules are still the ones that count.
/// </summary>
public sealed class ExpenseFormModel
{
    [Required(ErrorMessage = "Choose a date.")]
    public DateOnly? Date { get; set; }

    [Required(ErrorMessage = "Enter an amount.")]
    [Range(0.01, 1_000_000, ErrorMessage = "Amount must be between 0.01 and 1,000,000.")]
    public decimal? Amount { get; set; }

    [Range(1, int.MaxValue, ErrorMessage = "Choose a category.")]
    public int CategoryId { get; set; }

    [Required(ErrorMessage = "Describe the expense.")]
    [StringLength(200, ErrorMessage = "Keep the description to 200 characters.")]
    public string Description { get; set; } = "";

    public static ExpenseFormModel From(Expense e) =>
        new() { Date = e.Date, Amount = e.Amount, CategoryId = e.CategoryId, Description = e.Description };

    public ExpenseInput ToInput() => new(Date!.Value, Amount!.Value, CategoryId, Description);
}
```

The form can't know every rule. "No dates in the future" and "the category must exist" live in Core, behind the API, and they should stay there: the API is the one place the rules are enforced for every client (M25's whole idea). So the form shows the **API's** errors too. When saving throws `ApiValidationException`, the form adds each message to a `ValidationMessageStore`, under the field it belongs to, and the `ValidationMessage` components show them exactly like their own:

```razor
@* src/ExpenseTracker.Web/Components/Shared/ExpenseForm.razor *@
@* The add/edit form. The page that uses it loads the data and decides what Save does. *@

<EditForm EditContext="_editContext" OnValidSubmit="SubmitAsync" FormName="expense">
    <DataAnnotationsValidator />

    <label>
        Date
        <InputDate @bind-Value="Model.Date" />
        <ValidationMessage For="() => Model.Date" />
    </label>

    <label>
        Amount
        <InputNumber @bind-Value="Model.Amount" step="0.01" />
        <ValidationMessage For="() => Model.Amount" />
    </label>

    <label>
        Category
        <InputSelect @bind-Value="Model.CategoryId">
            <option value="0">Choose...</option>
            @foreach (var c in Categories)
            {
                <option value="@c.Id">@c.Name</option>
            }
        </InputSelect>
        <ValidationMessage For="() => Model.CategoryId" />
    </label>

    <label>
        Description
        <InputText @bind-Value="Model.Description" />
        <ValidationMessage For="() => Model.Description" />
    </label>

    <button type="submit" disabled="@_saving">@(_saving ? "Saving..." : SubmitText)</button>
</EditForm>

@code {
    [Parameter, EditorRequired] public ExpenseFormModel Model { get; set; } = default!;
    [Parameter, EditorRequired] public IReadOnlyList<Category> Categories { get; set; } = [];
    [Parameter] public string SubmitText { get; set; } = "Save";

    /// <summary>Called with a valid model. Throw ApiValidationException to show the API's errors on the form.</summary>
    [Parameter] public EventCallback<ExpenseFormModel> OnSave { get; set; }

    EditContext _editContext = default!;
    ValidationMessageStore _serverErrors = default!;
    bool _saving;

    protected override void OnParametersSet()
    {
        if (_editContext?.Model == Model) return;   // same model: keep the form's state
        _editContext = new EditContext(Model);
        _serverErrors = new ValidationMessageStore(_editContext);
        // Once the person edits a field, the API's old complaint about it no longer applies.
        _editContext.OnFieldChanged += (_, e) => _serverErrors.Clear(e.FieldIdentifier);
    }

    async Task SubmitAsync()
    {
        _serverErrors.Clear();
        _saving = true;
        try
        {
            await OnSave.InvokeAsync(Model);
        }
        catch (ApiValidationException ex)
        {
            // "amount" from the API -> the Amount field on the form.
            foreach (var (field, messages) in ex.Errors)
            {
                string property = char.ToUpperInvariant(field[0]) + field[1..];
                _serverErrors.Add(_editContext.Field(property), messages);
            }
            _editContext.NotifyValidationStateChanged();
        }
        finally
        {
            _saving = false;
        }
    }
}
```

`OnSave` is an **`EventCallback`**: the parent decides what saving means. The page passes a method that adds or updates through the API and then navigates to the list; the form only knows that it calls `OnSave` with a valid model:

```razor
@* src/ExpenseTracker.Web/Components/Pages/EditExpense.razor *@
@page "/expenses/new"
@page "/expenses/{Id:int}/edit"
@inject ExpenseApiClient Api
@inject NavigationManager Navigation

<PageTitle>@(Id is null ? "Add" : "Edit") expense - Expense Tracker</PageTitle>

<h1>@(Id is null ? "Add an expense" : "Edit expense")</h1>

@if (_notFound)
{
    <p>There is no expense with id @Id. <a href="expenses">Back to the list</a></p>
}
else if (_model is null)
{
    <p>Loading...</p>
}
else
{
    <ExpenseForm Model="_model" Categories="_categories" SubmitText="@(Id is null ? "Add" : "Save")" OnSave="SaveAsync" />
}

@code {
    /// <summary>From the route: missing for "new", the expense's id for "edit".</summary>
    [Parameter] public int? Id { get; set; }

    ExpenseFormModel? _model;
    IReadOnlyList<Category> _categories = [];
    bool _notFound;

    protected override async Task OnParametersSetAsync()
    {
        _categories = await Api.CategoriesAsync();
        if (Id is null)
        {
            _model = new ExpenseFormModel { Date = DateOnly.FromDateTime(DateTime.Today) };
            return;
        }
        Expense? expense = await Api.GetAsync(Id.Value);
        _notFound = expense is null;
        _model = expense is null ? null : ExpenseFormModel.From(expense);
    }

    async Task SaveAsync(ExpenseFormModel model)
    {
        Expense saved = Id is null
            ? await Api.AddAsync(model.ToInput())
            : await Api.UpdateAsync(Id.Value, model.ToInput());
        Navigation.NavigateTo($"expenses?month={saved.Date:yyyy-MM}");
    }
}
```

One component, two routes: `/expenses/new` leaves `Id` null, and `/expenses/7/edit` sets it from the `{Id:int}` route parameter.

Trying it in a browser, with a date in January 2027 and no description, gave two kinds of message:

- **Before sending**, the browser-side check: "Describe the expense." under the description.
- **After sending**, with a description typed, the API's answer: "Date can't be in the future." under the date, in the same red, with the date box outlined. Changing the date cleared the message, because the form drops the API's message for a field once that field is edited.

With the date fixed, the page saved, went to `/expenses?month=2026-12` and listed nine expenses totalling $1,401.83. "Delete", then "Really delete?", left eight.

## Running it

The web app needs the API, so run both, in two terminals:

```bash
dotnet run --project src/ExpenseTracker.Api    # http://localhost:5080
dotnet run --project src/ExpenseTracker.Web    # http://localhost:5090
```

Then open `http://localhost:5090`. The summary for December 2026 shows four bars: Home at $950.00 with no budget, Food at $168.25 of $400 in green, and Transport ($149.60 of $120) and Fun ($113.99 of $100) full and red. If today is a later month, use "Previous" to go back to the sample data.

## Testing the client

Components can be tested with the bUnit library, which renders them without a browser. The part most worth testing here is the API client's translation of HTTP into C#, and that needs no browser at all: an `HttpClient` can be given a **message handler** that answers with whatever the test wants, instead of using the network:

```csharp
// tests/ExpenseTracker.Tests/Web/ExpenseApiClientTests.cs
using System.Net;
using System.Text;
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Web;

namespace ExpenseTracker.Tests.Web;

/// <summary>An HttpMessageHandler that answers every request with one canned response, and remembers the request.</summary>
sealed class StubHandler(HttpStatusCode status, string json, string mediaType = "application/json") : HttpMessageHandler
{
    public HttpRequestMessage? LastRequest { get; private set; }

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        LastRequest = request;
        return Task.FromResult(new HttpResponseMessage(status) { Content = new StringContent(json, Encoding.UTF8, mediaType) });
    }
}

public class ExpenseApiClientTests
{
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    static ExpenseApiClient Client(StubHandler handler) =>
        new(new HttpClient(handler) { BaseAddress = new Uri("http://api.test/") });

    [Fact]
    public async Task Filters_become_the_query_string()
    {
        var handler = new StubHandler(HttpStatusCode.OK, "[]");

        await Client(handler).ListAsync(new ExpenseFilter(new(2026, 12, 1), new(2026, 12, 31), 4), _ct);

        Assert.Equal("http://api.test/api/expenses?from=2026-12-01&to=2026-12-31&categoryId=4", handler.LastRequest!.RequestUri!.ToString());
    }

    [Fact]
    public async Task A_404_is_null_not_an_exception()
    {
        var handler = new StubHandler(HttpStatusCode.NotFound, """{"title":"Not found.","status":404}""", "application/problem+json");

        Assert.Null(await Client(handler).GetAsync(99, _ct));
    }

    [Fact]
    public async Task Validation_problems_come_back_as_field_errors()
    {
        var handler = new StubHandler(HttpStatusCode.BadRequest,
            """{"title":"The expense is not valid.","status":400,"errors":{"date":["Date can't be in the future."]}}""",
            "application/problem+json");

        var ex = await Assert.ThrowsAsync<ApiValidationException>(
            () => Client(handler).AddAsync(new ExpenseInput(new(2027, 1, 5), 19.99m, 4, "Cinema"), _ct));

        Assert.Equal(["Date can't be in the future."], ex.Errors["date"]);
    }

    [Fact]
    public async Task Other_failures_are_HTTP_errors()
    {
        var handler = new StubHandler(HttpStatusCode.InternalServerError, "{}", "application/problem+json");

        var ex = await Assert.ThrowsAsync<HttpRequestException>(
            () => Client(handler).AddAsync(new ExpenseInput(new(2026, 12, 5), 1m, 4, "x"), _ct));
        Assert.Equal(HttpStatusCode.InternalServerError, ex.StatusCode);
    }
}
```

```text
Running tests from /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64)
[+31/x0/?0] ExpenseTracker.Tests.dll (net10.0|x64)(2s)
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64) passed (2s 827ms)
Test run summary: Passed!
  total: 33
  failed: 0
  succeeded: 33
  skipped: 0
  duration: 3s 099ms
```

## Practice

**1. A month picker.** Write a `MonthPicker` component with "previous" and "next" buttons around the month's name. Give it a `Value` parameter and a `ValueChanged` callback, so a parent can write `<MonthPicker @bind-Value="_month" />`.

:::hint
`@bind-Value` on a component is shorthand for `Value="_month"` plus `ValueChanged="v => _month = v"`. The component never sets `Value` itself; it calls `ValueChanged.InvokeAsync(newValue)`, and the parent's new value comes back down as the parameter.
:::

:::solution
```razor
@* src/ExpenseTracker.Web/Components/Practice/MonthPicker.razor *@
@* Practice 1: a month with Previous and Next buttons. Value + ValueChanged make @bind-Value work. *@

<div class="month-picker">
    <button type="button" @onclick="() => ChangeAsync(-1)" aria-label="Previous month">&larr;</button>
    <span>@Value.ToString("MMMM yyyy")</span>
    <button type="button" @onclick="() => ChangeAsync(1)" aria-label="Next month">&rarr;</button>
</div>

@code {
    /// <summary>The first day of the month shown.</summary>
    [Parameter] public DateOnly Value { get; set; }
    [Parameter] public EventCallback<DateOnly> ValueChanged { get; set; }

    Task ChangeAsync(int months) => ValueChanged.InvokeAsync(Value.AddMonths(months));
}
```

The practice page below uses it with `@bind-Value:after` to reload when the month changes.
:::

**2. When the API is down.** If the API isn't running, the summary page fails with the yellow "An unhandled error has occurred" bar. Make a page that shows a clear message instead, and recovers when the API comes back.

:::solution
```razor
@* src/ExpenseTracker.Web/Components/Practice/PracticePage.razor *@
@page "/practice"
@inject ExpenseApiClient Api

<h1>Practice</h1>

<MonthPicker @bind-Value="_month" @bind-Value:after="LoadAsync" />

@* Practice 2: say so when the API can't be reached, instead of failing. *@
@if (_error is not null)
{
    <p class="problem">@_error</p>
}
else if (_summary is not null)
{
    <p>Spent: @_summary.Total.ToString("C")</p>
}

@code {
    DateOnly _month = new(2026, 12, 1);
    MonthSummary? _summary;
    string? _error;

    protected override Task OnInitializedAsync() => LoadAsync();

    async Task LoadAsync()
    {
        try
        {
            _summary = await Api.SummaryAsync(_month.Year, _month.Month);
            _error = null;
        }
        catch (HttpRequestException)
        {
            _summary = null;
            _error = "The Expense Tracker API isn't answering. Is it running? Try again in a moment.";
        }
    }
}
```

Clicking through it in a browser, then stopping the API and clicking "next":

```text
December 2026 | Spent: $1,381.84
November 2026 | Spent: $1,095.90
December 2026 | The Expense Tracker API isn't answering. Is it running? Try again in a moment.
```

Catch `HttpRequestException` only: it's the "couldn't talk to the server" family. Catching every exception would hide real bugs.
:::

**3. Which render mode?** Choose one for each, and say why: (a) a public "about" page with no buttons; (b) an internal tool used on the office network; (c) a note-taking app people use on trains with patchy signal.

:::answer
(a) Static server rendering: nothing is interactive, so there's no need for a connection or a download. (b) Interactive Server: nothing to download, and the network is reliable, so the round trip per click doesn't matter. (c) Interactive WebAssembly (perhaps through Auto): the C# runs in the browser and keeps working when the connection drops, which Interactive Server can't do.
:::

## Project: Expense Tracker, step 5

> [!PROJECT]
> Add `ExpenseTracker.Web`, a Blazor Web App with interactive server rendering:
> 1. A typed `ExpenseApiClient` registered with `AddHttpClient`, with the API's address in configuration, that turns 404 into `null` and validation problems into an exception carrying the field errors.
> 2. A summary page for one month (`?month=2026-12`, previous and next links) with a bar per category: green under budget, red over, and no double request to the API on load.
> 3. An expenses page filtered by month and category, with edit links and a two-step delete.
> 4. One form component for adding and editing, with validation attributes for instant feedback and the API's own errors shown under their fields.

:::hint
Build the API client first and test it with a stub handler. Then the pages are mostly markup: each one calls one or two client methods.
:::

:::hint
To check the double-load fix, keep the API's terminal visible while you open the summary page: count the `GET /api/summary` lines.
:::

:::solution Project solution
Every file is shown above. The rest: `_Imports.razor` gains `@using ExpenseTracker.Core.Domain` and `@using ExpenseTracker.Web.Components.Shared`, `launchSettings.json` sets port 5090, `App.razor` gains `<link rel="icon" href="data:," />` (the empty template has no icon, so browsers logged a 404 for `/favicon.ico`), and the styles:

```css
/* src/ExpenseTracker.Web/wwwroot/app.css */
:root { --ink: #1d2433; --muted: #5d6b82; --line: #d9dfe8; --accent: #2f6fde; --over: #d0453a; --ok: #2e9b62; }
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; color: var(--ink); background: #f6f8fb; }
.top { display: flex; gap: 2rem; align-items: center; padding: .8rem 1.5rem; background: var(--ink); color: #fff; }
.top .brand { font-weight: 700; }
.top nav { display: flex; gap: 1.2rem; }
.top a { color: #c9d4e6; text-decoration: none; }
.top a.active { color: #fff; border-bottom: 2px solid #fff; }
main { max-width: 52rem; margin: 1.5rem auto; padding: 0 1.5rem; }
h1:focus { outline: none; }
.month-nav { display: flex; justify-content: space-between; margin-bottom: 1rem; }
.total { font-size: 1.2rem; }
.chart { display: grid; gap: .7rem; }
.bar-row { display: grid; grid-template-columns: 7rem 1fr 11rem; gap: .8rem; align-items: center; }
.bar-track { background: var(--line); border-radius: 4px; height: 1.1rem; overflow: hidden; }
.bar { background: var(--ok); height: 100%; }
.bar.over { background: var(--over); }
.bar-amount { text-align: right; font-variant-numeric: tabular-nums; }
.bar-amount small { color: var(--muted); }
.filters { display: flex; gap: 1.5rem; margin-bottom: 1rem; }
label { display: grid; gap: .25rem; margin-bottom: .9rem; color: var(--muted); }
input, select, button { font: inherit; padding: .35rem .5rem; border: 1px solid var(--line); border-radius: 4px; }
button { background: #fff; cursor: pointer; }
button[type=submit] { background: var(--accent); color: #fff; border-color: var(--accent); }
button.danger { background: var(--over); color: #fff; border-color: var(--over); }
form { max-width: 26rem; }
table { width: 100%; border-collapse: collapse; background: #fff; }
th, td { padding: .45rem .6rem; border-bottom: 1px solid var(--line); text-align: left; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.actions { display: flex; gap: .5rem; justify-content: flex-end; }
tfoot td { font-weight: 600; }
.validation-message { color: var(--over); font-size: .9rem; }
.invalid { outline: 1px solid var(--over); }
#blazor-error-ui { display: none; position: fixed; bottom: 0; left: 0; right: 0; padding: .6rem 1rem; background: #ffe7a8; }
#blazor-error-ui .dismiss { cursor: pointer; float: right; }
```
:::

> [!CHALLENGE]
> Add a categories page where you can set each category's monthly budget. That needs a new API endpoint (`PUT /api/categories/{id}/budget`), a service method with a rule (a budget can't be negative), a store method in all three stores, and a small form. You'll touch every project in the solution, which is a good way to see how the layers fit together.

## Quick reference

| Need | Use |
|---|---|
| A Blazor app | `dotnet new blazor -n App.Web --interactivity Server --all-interactive` |
| A page | `@page "/path/{Id:int}"`, a `[Parameter] public int? Id { get; set; }` |
| A service | `@inject ExpenseApiClient Api` |
| Pass data down | `[Parameter]` (with `EditorRequired` if it must be set) |
| Tell the parent | `[Parameter] public EventCallback<T> OnSomething { get; set; }`, `await OnSomething.InvokeAsync(x)` |
| Two-way binding | `@bind="field"`, `@bind:after="Method"`; components: `Value` + `ValueChanged` for `@bind-Value` |
| Events | `@onclick="() => ..."`, `@onchange`, `@oninput` |
| Lists | `@foreach`, with `@key` on each item |
| Query string | `[SupplyParameterFromQuery(Name = "month")]` |
| Load data | `OnInitializedAsync` (once), `OnParametersSetAsync` (every parameter change) |
| Avoid double loads | `[PersistentState]` on the data property |
| A form | `EditForm` + `DataAnnotationsValidator` + `Input*` + `ValidationMessage`; `OnValidSubmit` |
| Server errors on a form | `ValidationMessageStore.Add(editContext.Field("Name"), messages)`, then `NotifyValidationStateChanged()` |
| Call an API | `builder.Services.AddHttpClient<Client>(c => c.BaseAddress = ...)`; `GetFromJsonAsync`, `PostAsJsonAsync` |
| Navigate | `@inject NavigationManager Navigation`, `Navigation.NavigateTo("expenses")` |

## Self-check

**Q1.** What does `[Parameter]` do, and why shouldn't a child component change its parameter's value itself?

:::answer
It lets a parent set the property from markup, like an HTML attribute. Data flows down: when the parent renders again, it sets the parameter again and would overwrite the child's change. A child that needs to change a value tells the parent through an `EventCallback`, and the new value comes back down.
:::

**Q2.** The form already checks the amount with `[Range]`. Why does the API check it again, and why does the form show the API's errors?

:::answer
The browser-side check is only a convenience: anyone can send a request straight to the API and skip it. The API (through Core's rules) is the one place every client's input is enforced. Some rules, like "no future dates" or "the category must exist", only exist there, so the form shows the API's messages under the right fields to give the person the full picture.
:::

**Q3.** Why does a page with prerendering call the API twice on load, and what fixes it?

:::answer
The component runs once on the server to produce the prerendered HTML, then again when the interactive version starts, and each run calls `OnInitializedAsync`/`OnParametersSetAsync`. `[PersistentState]` on the property that holds the data saves its value into the prerendered page, so the interactive run starts with it and can skip the call.
:::

**Q4.** Why is the web app's `HttpClient` registered with `AddHttpClient` instead of created with `new HttpClient()` in each method?

:::answer
A new client per call opens new connections each time and can exhaust the machine's sockets under load. `AddHttpClient` uses a factory that shares and recycles a pool of connections, and lets you configure the base address (and later retries or authentication) in one place.
:::

**Q5.** In the expenses table, what does `@key="e.Id"` prevent?

:::answer
Without a key, Blazor matches rows by position. After a delete, it would reuse the rows and shift their contents, and any state in a row (such as the "Really delete?" confirmation) could end up on the wrong expense. With the key, Blazor knows which row belongs to which expense and removes exactly the one that went.
:::

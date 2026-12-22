---
title: "A16: Blazor"
group: "Part 4: Server-rendered and interactive UI"
summary: Components, render modes (static SSR, server, WebAssembly), parameters, events, forms, state, and calling APIs.
decks: [web-dev]
---
## What you'll learn

- Components: Razor files that are both markup and C#
- Render modes: static server rendering, interactive server, WebAssembly and Auto, and when each fits
- Parameters, event callbacks and two-way binding between components
- Forms with `EditForm` and validation, on a static page
- State: what lives in a component, a service, or the address
- Drawing a chart with SVG from a component
- Testing components with bUnit

Razor Pages (A14) and MVC (A15) render HTML on the server, send it, and are done: any change in the page needs a new request or JavaScript. **Blazor** builds pages from **components** written in C#, and the same components can either render once on the server, like Razor Pages, or stay **interactive**: clicks and changes run C# event handlers, and Blazor updates only the parts of the page that changed. You choose, page by page, with a **render mode**.

This module builds an **expense dashboard**: a static overview of each month, an interactive dashboard with filters, a clickable SVG chart and a table, and a form to add expenses. Two people looking at the dashboard see each other's changes without reloading.

## A Blazor project

```bash
dotnet new blazor -n ExpenseBoard --interactivity Server --empty
```

`--interactivity Server` sets up interactive server rendering; `--empty` leaves out the sample pages. What you get:

```text
ExpenseBoard/
├── Program.cs                        AddRazorComponents, MapRazorComponents<App>
├── Components/
│   ├── App.razor                     the HTML page around everything: <head>, <Routes />, blazor.web.js
│   ├── Routes.razor                  the router: finds the component for the address
│   ├── _Imports.razor                @using lines for every component
│   ├── Layout/MainLayout.razor       the layout pages render inside
│   └── Pages/                        components with an @page address: Home, Error, NotFound
└── wwwroot/app.css
```

`Program.cs`, with the two services this app adds:

```csharp
// ExpenseBoard/Program.cs (generated)
using ExpenseBoard.Components;
using ExpenseBoard.Data;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddRazorComponents()
    .AddInteractiveServerComponents();
builder.Services.AddSingleton(_ => ExpenseStore.WithSampleData());   // shared by everyone
builder.Services.AddSingleton(TimeProvider.System);

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error", createScopeForErrors: true);
    app.UseHsts();
}
app.UseStatusCodePagesWithReExecute("/not-found", createScopeForStatusCodePages: true);
app.UseHttpsRedirection();

app.UseAntiforgery();

app.MapStaticAssets();
app.MapRazorComponents<App>()
    .AddInteractiveServerRenderMode();

app.Run();

public partial class Program;   // so the tests can start the app
```

Add `@using System.Globalization`, `@using ExpenseBoard.Data` and `@using ExpenseBoard.Components.Dashboard` to `_Imports.razor` so every component can use them.

## Components

A component is a `.razor` file: markup with Razor (the `@` syntax from A14), and an `@code` block with the component's C#. It compiles to a class named after the file, so `ExpenseTable.razor` is used as `<ExpenseTable />`. Names start with a capital letter; that's how Razor tells a component from an HTML element.

The data the components show, `Data/Expense.cs`:

```csharp
// ExpenseBoard/Data/Expense.cs (generated)
namespace ExpenseBoard.Data;

public enum Category { Housing, Food, Transport, Bills, Fun, Other }

public sealed record Expense(int Id, DateOnly Date, string Description, Category Category, decimal Amount);

// What the dashboard is showing: one month, and optionally one category.
public sealed record ExpenseFilter(DateOnly Month, Category? Category = null)
{
    public bool Matches(Expense e) =>
        e.Date.Year == Month.Year && e.Date.Month == Month.Month
        && (Category is null || e.Category == Category);
}

public sealed record CategoryTotal(Category Category, decimal Amount);
```

The smallest component in the app, `Components/Dashboard/ExpenseTable.razor`:

```razor
@if (Items.Count == 0)
{
    <p class="empty">No expenses match.</p>
}
else
{
    <table class="expenses">
        <thead>
            <tr><th>Date</th><th>Description</th><th>Category</th><th class="num">Amount</th><th></th></tr>
        </thead>
        <tbody>
            @foreach (Expense e in Items)
            {
                <tr @key="e.Id">
                    <td>@e.Date.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)</td>
                    <td>@e.Description</td>
                    <td>@e.Category</td>
                    <td class="num">@Show.Money(e.Amount)</td>
                    <td><button type="button" class="delete" @onclick="() => OnDelete.InvokeAsync(e)"
                                aria-label="Delete @e.Description on @e.Date.ToString("d MMM", CultureInfo.InvariantCulture)">Delete</button></td>
                </tr>
            }
        </tbody>
    </table>
}

@code {
    [Parameter, EditorRequired] public IReadOnlyList<Expense> Items { get; set; } = [];
    [Parameter] public EventCallback<Expense> OnDelete { get; set; }
}
```

- `[Parameter]` properties are the component's inputs, set as attributes: `<ExpenseTable Items="shown" OnDelete="Delete" />`. `[EditorRequired]` makes the compiler warn when one is left out.
- `@onclick` runs C# when the button is clicked. A lambda can pass along which expense the row is for.
- `@key` tells Blazor which row is which, so deleting a row removes that row instead of shifting the text of every row below it.

**Components don't change their own parameters.** The parent owns the list; the table only shows it and reports what happened, through an `EventCallback`. The parent decides what a delete means.

## Events and callbacks

`EventCallback<T>` is how a child tells its parent something happened. `InvokeAsync(value)` calls the parent's handler, and after the handler finishes, **the parent re-renders** on its own: no `StateHasChanged()` needed, which is the difference from a plain `Action<T>` parameter.

`Components/Dashboard/CategoryChart.razor` draws a bar per category as SVG, and reports a click (or Enter or Space, for people using a keyboard) on a bar:

```razor
@* A bar per category, drawn as SVG. Clicking a bar (or Enter on it) selects that category. *@
@if (Totals.Count == 0)
{
    <p class="empty">Nothing spent.</p>
}
else
{
    <svg class="chart" viewBox="0 0 @Width @(Totals.Count * RowHeight)" role="group" aria-label="Spending by category">
        @for (int i = 0; i < Totals.Count; i++)
        {
            CategoryTotal t = Totals[i];
            double width = (double)(t.Amount / Max) * BarSpace;
            double y = i * RowHeight;
            <g class="bar @(t.Category == Selected ? "selected" : null)" tabindex="0" role="button"
               aria-pressed="@(t.Category == Selected ? "true" : "false")"
               aria-label="@t.Category: @Show.Money(t.Amount)"
               @onclick="() => OnSelect.InvokeAsync(t.Category)"
               @onkeydown="e => KeyDown(e, t.Category)">
                <rect class="row" x="0" y="@Show.Number(y)" width="@Width" height="@RowHeight" />
                <text x="0" y="@Show.Number(y + 17)">@t.Category</text>
                <rect class="amount" x="@LabelSpace" y="@Show.Number(y + 4)" width="@Show.Number(width)" height="18" rx="3" />
                <text x="@Show.Number(LabelSpace + width + 6)" y="@Show.Number(y + 17)">@Show.Money(t.Amount)</text>
            </g>
        }
    </svg>
}

@code {
    const int Width = 480, RowHeight = 28, LabelSpace = 90, BarSpace = 300;

    [Parameter, EditorRequired] public IReadOnlyList<CategoryTotal> Totals { get; set; } = [];
    [Parameter] public Category? Selected { get; set; }
    [Parameter] public EventCallback<Category> OnSelect { get; set; }

    decimal Max => Totals.Max(t => t.Amount);

    Task KeyDown(KeyboardEventArgs e, Category category) =>
        e.Key is "Enter" or " " ? OnSelect.InvokeAsync(category) : Task.CompletedTask;
}
```

SVG is just markup, so a component can draw a chart with a loop and some arithmetic: no chart library, no JavaScript. Each bar is a `<g>` (group) with a transparent row-sized rectangle behind it, so clicking anywhere on the row works, plus `tabindex="0"`, `role="button"` and an `aria-label`, so it can be reached with Tab and is read out as "Food: 268.75, button" by a screen reader.

> [!PITFALL]
> Razor writes a `double` with the **current culture**. On a server set to German, `width="@width"` comes out as `width="94,7"`, which SVG reads as nonsense, and the bar disappears without an error. Format numbers that go into markup, URLs or files with `CultureInfo.InvariantCulture`. That's what `Show.Number` does, and a test checks it with the culture set to `de-DE`.

`Show.cs`:

```csharp
// ExpenseBoard/Show.cs (generated)
using System.Globalization;

namespace ExpenseBoard;

// One place that decides how numbers and months look, the same on every
// server whatever its culture.
public static class Show
{
    public static string Money(decimal amount) => amount.ToString("N2", CultureInfo.InvariantCulture);
    public static string Month(DateOnly month) => month.ToString("MMMM yyyy", CultureInfo.InvariantCulture);
    public static string MonthKey(DateOnly month) => month.ToString("yyyy-MM", CultureInfo.InvariantCulture);
    public static string Number(double value) => value.ToString("0.#", CultureInfo.InvariantCulture);
}
```

## Binding

`@bind` connects an element's value to C# in both directions. The filter bar, `Components/Dashboard/FilterBar.razor`:

```razor
@* Shows the filter it is given and reports changes. It keeps no state of its own. *@
<div class="filters">
    <label>
        Month
        <select @bind:get="Show.MonthKey(Filter.Month)" @bind:set="SetMonth">
            @foreach (DateOnly m in Months)
            {
                <option value="@Show.MonthKey(m)">@Show.Month(m)</option>
            }
        </select>
    </label>
    <label>
        Category
        <select @bind:get="Filter.Category?.ToString() ?? string.Empty" @bind:set="SetCategory">
            <option value="">All categories</option>
            @foreach (Category c in Enum.GetValues<Category>())
            {
                <option value="@c">@c</option>
            }
        </select>
    </label>
    @if (Filter.Category is not null)
    {
        <button type="button" @onclick="() => FilterChanged.InvokeAsync(Filter with { Category = null })">Show all</button>
    }
</div>

@code {
    [Parameter, EditorRequired] public IReadOnlyList<DateOnly> Months { get; set; } = [];
    [Parameter, EditorRequired] public ExpenseFilter Filter { get; set; } = default!;
    [Parameter] public EventCallback<ExpenseFilter> FilterChanged { get; set; }

    Task SetMonth(string key) =>
        FilterChanged.InvokeAsync(Filter with { Month = DateOnly.ParseExact(key + "-01", "yyyy-MM-dd", CultureInfo.InvariantCulture) });

    Task SetCategory(string name) =>
        FilterChanged.InvokeAsync(Filter with { Category = Enum.TryParse(name, out Category c) ? c : null });
}
```

`@bind:get` and `@bind:set` split `@bind` in two: the value shown, and what to run when it changes. The filter bar never stores the filter; it shows the one it's given and reports a new one.

Because its parameters are named `Filter` and `FilterChanged`, a parent can bind to the component itself:

```razor
<FilterBar Months="months" @bind-Filter="filter" @bind-Filter:after="Refresh" />
```

`@bind-Filter` sets `Filter`, and when the component raises `FilterChanged` it stores the new value in `filter`. `:after` runs `Refresh` once it has. Any parameter `X` with an `EventCallback<T>` called `XChanged` can be bound like this.

## Render modes

Every component renders on the server first. The **render mode** decides what happens next:

| Render mode | Where events run | What the browser needs | Fits |
|---|---|---|---|
| **Static server rendering** (no render mode) | nowhere: links and form posts only | HTML | content pages, forms, anything without live interaction |
| **Interactive server** (`InteractiveServer`) | on the server, over a WebSocket connection (a **circuit**) | `blazor.web.js` and an open connection | dashboards, admin tools: interactive, with direct access to the server's data |
| **Interactive WebAssembly** (`InteractiveWebAssembly`) | in the browser: .NET running as WebAssembly | the .NET runtime and app downloaded once (a few MB) | offline use, heavy client-side work, no per-user server connection |
| **Interactive Auto** (`InteractiveAuto`) | server first, WebAssembly on later visits once downloaded | both | fast first load, then no server connection |

This app uses two: the overview and the add form are **static**, the dashboard is **interactive server**. Set it with one line at the top of a page:

```razor
@rendermode InteractiveServer
```

Interactive server rendering keeps the component's state on the server, in memory, for as long as the tab is open: each tab costs the server a little memory and a connection, and every click is a round trip. If the connection drops, the page shows a "reconnecting" message (the template's `ReconnectModal`) and can't respond until it's back. WebAssembly has neither cost, but can only reach the server's data through an API (with `HttpClient`), and the first visit downloads the runtime. Both run the same components; WebAssembly components must live in a separate client project, which `dotnet new blazor --interactivity WebAssembly` or `Auto` creates.

## The dashboard

`Components/Pages/Dashboard.razor` puts the pieces together:

```razor
@page "/dashboard"
@rendermode InteractiveServer
@implements IDisposable
@inject ExpenseStore Store
@inject TimeProvider Time

<PageTitle>Dashboard</PageTitle>

<h1>Dashboard</h1>

@if (Added is int id)
{
    <p class="status" role="status">Added expense @id.</p>
}

<FilterBar Months="months" @bind-Filter="filter" @bind-Filter:after="Refresh" />

<p class="total">
    <strong>@Show.Money(shown.Sum(e => e.Amount))</strong> on
    @(filter.Category?.ToString() ?? "everything") in @Show.Month(filter.Month),
    @shown.Count @(shown.Count == 1 ? "expense" : "expenses")
</p>

<CategoryChart Totals="totals" Selected="filter.Category" OnSelect="SelectCategory" />

<ExpenseTable Items="shown" OnDelete="Delete" />

@code {
    // Set by the add page: /dashboard?added=37
    [SupplyParameterFromQuery] public int? Added { get; set; }

    IReadOnlyList<DateOnly> months = [];
    ExpenseFilter filter = default!;
    IReadOnlyList<Expense> shown = [];
    IReadOnlyList<CategoryTotal> totals = [];

    protected override void OnInitialized()
    {
        DateOnly today = DateOnly.FromDateTime(Time.GetLocalNow().DateTime);
        months = Store.Months();
        filter = new ExpenseFilter(months.Count > 0 ? months[0] : new DateOnly(today.Year, today.Month, 1));
        Refresh();
        Store.Changed += StoreChanged;
    }

    void Refresh()
    {
        months = Store.Months();
        List<Expense> inMonth = [.. Store.All().Where(e => new ExpenseFilter(filter.Month).Matches(e))];
        totals = ExpenseStore.TotalsByCategory(inMonth);   // the chart always shows the whole month
        shown = [.. inMonth.Where(filter.Matches)];
    }

    void SelectCategory(Category category)
    {
        filter = filter with { Category = filter.Category == category ? null : category };
        Refresh();
    }

    void Delete(Expense e) => Store.Remove(e.Id);   // StoreChanged redraws

    // Raised by the store on whichever thread made the change, maybe another user's circuit.
    void StoreChanged() => _ = InvokeAsync(() =>
    {
        Refresh();
        StateHasChanged();
    });

    public void Dispose() => Store.Changed -= StoreChanged;
}
```

The dashboard owns the state (the filter, and what it shows), and each child gets only what it needs. When an event changes the state, the dashboard computes what to show in `Refresh` and Blazor re-renders, sending only the changed parts of the page down the connection.

**Prerendering.** An interactive component is first rendered as static HTML, so the page shows content immediately and search engines see it, and then rendered again when the circuit starts. `OnInitialized` runs both times. That's harmless here, but code that does something once (sends an email, counts a visit) must not live in `OnInitialized` of a prerendered component. `RendererInfo.IsInteractive` says which of the two renders is running.

## State and services

Where state lives decides who sees it and how long it lasts:

| Where | Lasts | Shared with | Here |
|---|---|---|---|
| A field in a component | until the component goes away: a reload starts over | nobody | the dashboard's `filter` |
| A **scoped** service | Blazor Server: the circuit (the tab); WebAssembly: the app in that tab | components in the same tab | (none) |
| A **singleton** service | until the server restarts | every user | `ExpenseStore` |
| The address (query string) | as long as the link: reloads, bookmarks, shared links | anyone with the link | practice 1 |
| A database | for good | everyone | the next step for a real app (A8) |

> [!PITFALL]
> In Blazor Server, a **scoped** service lives for the whole circuit, not one request as in Razor Pages and MVC. A `DbContext` registered the usual way (scoped) is then shared by every event in that tab for as long as it's open, and isn't safe if two events overlap. Use `AddDbContextFactory` and create a context per operation (`await using var db = await factory.CreateDbContextAsync();`).

The store is the one shared object, `Data/ExpenseStore.cs`:

```csharp
// ExpenseBoard/Data/ExpenseStore.cs (generated)
namespace ExpenseBoard.Data;

// Every expense, shared by all users and all pages: registered as a singleton.
// Blazor Server runs many circuits at once, so every method takes the lock.
public sealed class ExpenseStore
{
    readonly Lock _lock = new();
    readonly List<Expense> _items = [];
    int _nextId = 1;

    // Raised after every change, so open dashboards can redraw.
    public event Action? Changed;

    // How many handlers are listening: a number that only grows is a leak.
    public int Listeners => Changed?.GetInvocationList().Length ?? 0;

    public IReadOnlyList<Expense> All()
    {
        lock (_lock)
            return [.. _items.OrderByDescending(e => e.Date).ThenByDescending(e => e.Id)];
    }

    public Expense Add(DateOnly date, string description, Category category, decimal amount)
    {
        Expense added;
        lock (_lock)
        {
            added = new Expense(_nextId++, date, description, category, amount);
            _items.Add(added);
        }
        Changed?.Invoke();   // outside the lock: handlers may call All()
        return added;
    }

    public bool Remove(int id)
    {
        bool removed;
        lock (_lock)
            removed = _items.RemoveAll(e => e.Id == id) > 0;
        if (removed) Changed?.Invoke();
        return removed;
    }

    // The months that have expenses, newest first.
    public IReadOnlyList<DateOnly> Months() =>
        [.. All().Select(e => new DateOnly(e.Date.Year, e.Date.Month, 1)).Distinct()];

    public static IReadOnlyList<CategoryTotal> TotalsByCategory(IEnumerable<Expense> expenses) =>
        [.. expenses.GroupBy(e => e.Category)
                    .Select(g => new CategoryTotal(g.Key, g.Sum(e => e.Amount)))
                    .OrderByDescending(t => t.Amount)];

    // Three months of practice data.
    public static ExpenseStore WithSampleData()
    {
        var store = new ExpenseStore();
        (int Day, string What, Category Cat, decimal Oct, decimal Nov, decimal Dec)[] month =
        [
            (1,  "Rent",              Category.Housing,   950m,   950m,   950m),
            (1,  "Bus pass",          Category.Transport,  55m,    55m,    55m),
            (3,  "Groceries",         Category.Food,       68.40m, 72.15m, 81.90m),
            (10, "Groceries",         Category.Food,       59.75m, 64.30m, 70.25m),
            (12, "Lunch out",         Category.Food,       14.50m, 18.20m, 22.00m),
            (15, "Electricity",       Category.Bills,      48.10m, 56.80m, 63.45m),
            (17, "Groceries",         Category.Food,       71.20m, 66.05m, 94.60m),
            (20, "Phone",             Category.Bills,      25m,    25m,    25m),
            (21, "Cinema",            Category.Fun,        12.50m,  0m,    25.00m),
            (24, "Groceries",         Category.Food,       63.90m, 69.95m, 0m),
            (26, "Taxi home",         Category.Transport,   0m,    23.40m, 31.80m),
            (28, "Concert tickets",   Category.Fun,         0m,    64m,     0m),
        ];
        foreach (var (day, what, cat, oct, nov, dec) in month)
            foreach (var (m, amount) in new[] { (10, oct), (11, nov), (12, dec) })
                if (amount > 0)
                    store.Add(new DateOnly(2026, m, day), what, cat, amount);
        return store;
    }
}
```

The `Changed` event is how one user's change reaches everyone else's dashboard. Two details in the dashboard make it safe:

- **`InvokeAsync`.** The event is raised on whichever thread made the change: another user's circuit, or a background job. Each component may only be touched by its own circuit, so `StoreChanged` hands the work to it with `InvokeAsync`, then calls `StateHasChanged()`, because nothing else tells Blazor this component needs to render again.
- **Unsubscribing.** The store lives as long as the server. A dashboard that subscribes and never unsubscribes stays in memory, reachable from the store's event, after its tab has closed, and is still refreshed on every change. `@implements IDisposable` and `Dispose` remove the handler. `Listeners` makes the leak visible, and a test checks it.

## Forms on a static page

`Data/ExpenseInput.cs` holds what the form sends:

```csharp
// ExpenseBoard/Data/ExpenseInput.cs (generated)
using System.ComponentModel.DataAnnotations;

namespace ExpenseBoard.Data;

// What the add form sends. Nullable, so an empty field is "missing", not 0.
public sealed class ExpenseInput
{
    [Required(ErrorMessage = "Pick a date.")]
    public DateOnly? Date { get; set; }

    [Required(ErrorMessage = "Say what it was.")]
    [StringLength(60, ErrorMessage = "Keep the description under 60 characters.")]
    public string? Description { get; set; }

    [Required(ErrorMessage = "Pick a category.")]
    public Category? Category { get; set; }

    [Required(ErrorMessage = "Enter the amount.")]
    [Range(typeof(decimal), "0.01", "10000", ErrorMessage = "The amount must be between 0.01 and 10,000.")]
    public decimal? Amount { get; set; }
}
```

`Components/Pages/AddExpense.razor` has no render mode, so it's static: the form is an ordinary HTML POST, which Blazor binds and handles on the server.

```razor
@page "/add"
@inject ExpenseStore Store
@inject NavigationManager Nav
@inject TimeProvider Time

<PageTitle>Add an expense</PageTitle>

<h1>Add an expense</h1>

@* No render mode: this page is static. The form is an ordinary POST, handled on the server. *@
<EditForm EditContext="editContext" FormName="add-expense" OnSubmit="Save" class="add-form">
    <DataAnnotationsValidator />
    <ValidationSummary />

    <label>Date <InputDate @bind-Value="Input!.Date" /></label>
    <ValidationMessage For="() => Input!.Date" />

    <label>Description <InputText @bind-Value="Input!.Description" /></label>
    <ValidationMessage For="() => Input!.Description" />

    <label>
        Category
        <InputSelect @bind-Value="Input!.Category">
            <option value="">Choose…</option>
            @foreach (Category c in Enum.GetValues<Category>())
            {
                <option value="@c">@c</option>
            }
        </InputSelect>
    </label>
    <ValidationMessage For="() => Input!.Category" />

    <label>Amount <InputNumber @bind-Value="Input!.Amount" step="0.01" /></label>
    <ValidationMessage For="() => Input!.Amount" />

    <button type="submit">Add expense</button>
</EditForm>

@code {
    [SupplyParameterFromForm(FormName = "add-expense")]
    ExpenseInput? Input { get; set; }

    EditContext editContext = default!;
    ValidationMessageStore messages = default!;

    protected override void OnInitialized()
    {
        // A GET starts a new form; a POST arrives with Input already bound.
        Input ??= new ExpenseInput { Date = Today };
        editContext = new EditContext(Input);
        messages = new ValidationMessageStore(editContext);
    }

    DateOnly Today => DateOnly.FromDateTime(Time.GetLocalNow().DateTime);

    void Save()
    {
        bool valid = editContext.Validate();   // runs the attributes
        if (Input!.Date > Today)                // a rule that needs a service
        {
            messages.Add(() => Input.Date, "The date can't be in the future.");
            editContext.NotifyValidationStateChanged();
            valid = false;
        }
        if (!valid) return;                      // the page renders again with the messages

        Expense added = Store.Add(Input.Date!.Value, Input.Description!.Trim(), Input.Category!.Value, Input.Amount!.Value);
        Nav.NavigateTo($"/dashboard?added={added.Id}");
    }
}
```

- `FormName` names the form; the POST carries it in a hidden `_handler` field, so Blazor knows which form on the page was sent.
- `[SupplyParameterFromForm]` fills `Input` from the posted fields. On a GET it's `null`, so `??=` starts a new one.
- The antiforgery token is added and checked automatically (`app.UseAntiforgery()` in `Program.cs`).
- `DataAnnotationsValidator` runs the attributes when `editContext.Validate()` is called, and `ValidationMessage` shows each field's message. A rule that needs a service (here, the clock) adds its message to a `ValidationMessageStore`.
- `NavigationManager.NavigateTo` on a static page sends a redirect: Post/Redirect/Get, as in A14.

> [!PITFALL]
> The input names come from the `@bind-Value` expression, and only names that start with the `[SupplyParameterFromForm]` property bind. The first version of this form copied `Input` into a field called `model` and bound `model.Date`: the fields were named `model.Date`, the POST bound nothing, and every submission said "Say what it was." with the text still in the box. Bind to the property itself: `@bind-Value="Input!.Date"`.

> [!PITFALL]
> `<EditForm Enhance>` posts the form with `fetch` and patches the page instead of loading a new one. In testing with .NET 10, a tab that had already opened the dashboard and then posted this form with `Enhance` came back to a dashboard missing its "Added expense" message: the interactive dashboard was started in the tab's existing circuit, whose address was still `/add`, so `?added=` was never seen. A plain POST loads the dashboard fresh. If you use `Enhance`, test the page after the redirect, not just the form.

## The overview

`Components/Pages/Home.razor` has no render mode and no events: it's rendered once, on the server, like a Razor Page.

```razor
@page "/"
@inject ExpenseStore Store

<PageTitle>Expenses</PageTitle>

<h1>Expenses by month</h1>

@* Static server rendering: plain HTML, no connection kept open, nothing to click but links. *@
<table class="months">
    <thead>
        <tr><th>Month</th><th class="num">Spent</th><th>Biggest category</th><th class="num">Expenses</th></tr>
    </thead>
    <tbody>
        @foreach (var m in summary)
        {
            <tr>
                <td>@Show.Month(m.Month)</td>
                <td class="num">@Show.Money(m.Total)</td>
                <td>@m.Top</td>
                <td class="num">@m.Count</td>
            </tr>
        }
    </tbody>
</table>

<p><a href="dashboard">Open the dashboard</a> or <a href="add">add an expense</a>.</p>

@code {
    record MonthSummary(DateOnly Month, decimal Total, Category Top, int Count);

    IReadOnlyList<MonthSummary> summary = [];

    protected override void OnInitialized()
    {
        IReadOnlyList<Expense> all = Store.All();
        summary =
        [
            .. Store.Months().Select(month =>
            {
                List<Expense> items = [.. all.Where(new ExpenseFilter(month).Matches)];
                return new MonthSummary(month, items.Sum(e => e.Amount),
                                        ExpenseStore.TotalsByCategory(items)[0].Category, items.Count);
            })
        ];
    }
}
```

The layout's links use `NavLink`, which adds `class="active"` to the link for the current page. `Components/Layout/MainLayout.razor`:

```razor
@inherits LayoutComponentBase

<header class="top">
    <strong>Expense board</strong>
    <nav>
        <NavLink href="" Match="NavLinkMatch.All">Overview</NavLink>
        <NavLink href="dashboard">Dashboard</NavLink>
        <NavLink href="add">Add an expense</NavLink>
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

The styles at the end of `wwwroot/app.css`:

```css
/* excerpt: wwwroot/app.css */
/* Expense board */
body { font-family: system-ui, sans-serif; margin: 0; color: #1d2433; }
.top { display: flex; gap: 2rem; align-items: center; padding: .75rem 1.5rem; background: #1d2433; color: #fff; }
.top nav { display: flex; gap: 1rem; }
.top a { color: #c9d6ff; text-decoration: none; }
.top a.active { color: #fff; text-decoration: underline; }
main { max-width: 52rem; padding: 1rem 1.5rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { text-align: left; padding: .35rem .6rem; border-bottom: 1px solid #dde2ec; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.filters { display: flex; gap: 1rem; align-items: end; flex-wrap: wrap; }
.filters label, .add-form label { display: flex; flex-direction: column; gap: .2rem; }
.add-form { display: grid; gap: .5rem; max-width: 22rem; }
.chart { width: 100%; max-width: 40rem; font-size: 13px; }
.chart .bar { cursor: pointer; }
.chart .bar rect.row { fill: transparent; }   /* makes the whole row clickable */
.chart .bar rect.amount { fill: #4a6cf7; }
.chart .bar.selected rect.amount, .chart .bar:hover rect.amount, .chart .bar:focus rect.amount { fill: #1d3bb8; }
.chart .bar:focus { outline: none; }
.chart .bar:focus text { font-weight: bold; }
.status { background: #e7f6ec; padding: .5rem .75rem; border-radius: 4px; }
.delete { font-size: .8rem; }
```

## Calling APIs

The dashboard reads the store directly, because interactive server components run on the server. A WebAssembly component can't: it runs in the browser, and reaches data the way any browser code does, over HTTP. The server exposes an API (a minimal API, A2), and the component calls it with `HttpClient`:

```razor
@inject HttpClient Http

@code {
    List<Expense> items = [];

    protected override async Task OnInitializedAsync() =>
        items = await Http.GetFromJsonAsync<List<Expense>>("api/expenses?month=2026-12") ?? [];
}
```

Everything else in this module works the same in WebAssembly. Anything a WebAssembly component knows is in the user's browser, so keys, connection strings and authorization checks stay on the server, behind the API.

## Testing

**bUnit** renders components in memory, with no browser and no server, and lets a test click, type and read the markup. The test project sits next to the app, as in A12, with `global.json` at the solution's root selecting the Microsoft Testing Platform runner. `ExpenseBoard.Tests/ExpenseBoard.Tests.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <OutputType>Exe</OutputType>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.11.1" />
    <Using Include="Xunit" />
    <Using Include="Bunit" />
    <PackageReference Include="xunit.v3.mtp-v2" Version="4.0.4" />
    <PackageReference Include="bunit" Version="2.15.2" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.16" />
    <!-- bunit 2.15.2 brings in Microsoft.Extensions.Validation 10.0.13, which NuGet flags (NU1903); use the fixed one -->
    <PackageReference Include="Microsoft.Extensions.Validation" Version="10.0.16" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseBoard\ExpenseBoard.csproj" />
  </ItemGroup>

</Project>
```

> [!NOTE]
> Building with bunit 2.15.2 printed `warning NU1903: Package 'Microsoft.Extensions.Validation' 10.0.13 has a known high severity vulnerability`. bunit doesn't use the package directly; it arrives through bunit's own dependencies. Referencing the fixed version (10.0.16) yourself replaces it, and `dotnet list package --vulnerable --include-transitive` then reports no vulnerable packages. Don't ignore NU19xx warnings in test projects: test projects run on your machine and in CI.

Component tests inherit from `BunitContext`:

```csharp
// ExpenseBoard.Tests/ComponentTests.cs (generated)
using System.Globalization;
using ExpenseBoard.Components.Dashboard;
using ExpenseBoard.Components.Pages;
using ExpenseBoard.Data;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;

namespace ExpenseBoard.Tests;

// bUnit renders components in memory: no browser, no server, milliseconds per test.
public class ComponentTests : BunitContext
{
    static readonly CategoryTotal[] Totals =
        [new(Category.Housing, 950m), new(Category.Food, 300m), new(Category.Fun, 25m)];

    [Fact]
    public void The_chart_draws_a_bar_per_category_scaled_to_the_biggest()
    {
        var chart = Render<CategoryChart>(ps => ps.Add(c => c.Totals, Totals));

        var widths = chart.FindAll("rect.amount").Select(r => r.GetAttribute("width"));
        Assert.Equal(["300", "94.7", "7.9"], widths);
        Assert.Equal("Food: 300.00", chart.FindAll("g.bar")[1].GetAttribute("aria-label"));
    }

    [Fact]
    public void Clicking_a_bar_or_pressing_Enter_on_it_selects_its_category()
    {
        List<Category> picked = [];
        var chart = Render<CategoryChart>(ps => ps
            .Add(c => c.Totals, Totals)
            .Add(c => c.OnSelect, (Category c) => picked.Add(c)));

        chart.Find("g[aria-label^=Food]").Click();
        chart.Find("g[aria-label^=Fun]").KeyDown(new KeyboardEventArgs { Key = "Enter" });
        chart.Find("g[aria-label^=Fun]").KeyDown(new KeyboardEventArgs { Key = "a" });

        Assert.Equal([Category.Food, Category.Fun], picked);
    }

    [Fact]
    public void Chart_numbers_are_the_same_in_every_culture()
    {
        CultureInfo before = CultureInfo.CurrentCulture;
        CultureInfo.CurrentCulture = new CultureInfo("de-DE");   // writes 94,7
        try
        {
            var chart = Render<CategoryChart>(ps => ps.Add(c => c.Totals, Totals));
            Assert.Equal("94.7", chart.FindAll("rect.amount")[1].GetAttribute("width"));
        }
        finally
        {
            CultureInfo.CurrentCulture = before;
        }
    }

    [Fact]
    public void The_filter_bar_reports_a_new_month_and_keeps_the_category()
    {
        ExpenseFilter? reported = null;
        var bar = Render<FilterBar>(ps => ps
            .Add(f => f.Months, [new DateOnly(2026, 12, 1), new DateOnly(2026, 11, 1)])
            .Add(f => f.Filter, new ExpenseFilter(new DateOnly(2026, 12, 1), Category.Food))
            .Add(f => f.FilterChanged, (ExpenseFilter f) => reported = f));

        bar.FindAll("select")[0].Change("2026-11");

        Assert.Equal(new ExpenseFilter(new DateOnly(2026, 11, 1), Category.Food), reported);
    }

    [Fact]
    public void The_delete_button_reports_which_expense()
    {
        Expense lunch = new(7, new DateOnly(2026, 12, 12), "Lunch out", Category.Food, 22m);
        Expense? deleted = null;
        var table = Render<ExpenseTable>(ps => ps
            .Add(t => t.Items, [lunch])
            .Add(t => t.OnDelete, (Expense e) => deleted = e));

        table.Find("button.delete").Click();

        Assert.Same(lunch, deleted);
    }

    // The whole dashboard, with the real store and its sample data.
    IRenderedComponent<Dashboard> RenderDashboard(ExpenseStore store)
    {
        Services.AddSingleton(store);
        Services.AddSingleton<TimeProvider>(new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero)));
        return Render<Dashboard>();
    }

    static string Total(IRenderedComponent<Dashboard> d) =>
        string.Join(' ', d.Find("p.total").TextContent.Split((char[])[' ', '\n', '\r'], StringSplitOptions.RemoveEmptyEntries));

    [Fact]
    public void The_dashboard_starts_on_the_newest_month()
    {
        var dashboard = RenderDashboard(ExpenseStore.WithSampleData());

        Assert.Equal("1,419.00 on everything in December 2026, 10 expenses", Total(dashboard));
        Assert.Equal(5, dashboard.FindAll("g.bar").Count);
        Assert.Equal(10, dashboard.FindAll("table.expenses tbody tr").Count);
    }

    [Fact]
    public void Selecting_a_bar_filters_the_table_and_selecting_it_again_clears_it()
    {
        var dashboard = RenderDashboard(ExpenseStore.WithSampleData());

        dashboard.Find("g[aria-label^=Food]").Click();
        Assert.Equal("268.75 on Food in December 2026, 4 expenses", Total(dashboard));
        Assert.All(dashboard.FindAll("table.expenses tbody td:nth-child(3)"), td => Assert.Equal("Food", td.TextContent));
        Assert.Equal(5, dashboard.FindAll("g.bar").Count);   // the chart still shows the whole month

        dashboard.Find("g[aria-label^=Food]").Click();
        Assert.StartsWith("1,419.00 on everything", Total(dashboard));
    }

    [Fact]
    public void Deleting_removes_the_expense_from_the_store_and_the_page()
    {
        ExpenseStore store = ExpenseStore.WithSampleData();
        var dashboard = RenderDashboard(store);

        dashboard.FindAll("button.delete")[0].Click();

        Assert.Equal(30, store.All().Count);
        Assert.Equal(9, dashboard.FindAll("table.expenses tbody tr").Count);
    }

    [Fact]
    public async Task A_change_made_elsewhere_shows_up_without_a_reload()
    {
        ExpenseStore store = ExpenseStore.WithSampleData();
        var dashboard = RenderDashboard(store);

        // Another user's circuit adds an expense, on another thread.
        await Task.Run(() => store.Add(new DateOnly(2026, 12, 21), "Board games", Category.Fun, 34.99m));

        dashboard.WaitForAssertion(() =>
            Assert.Equal("1,453.99 on everything in December 2026, 11 expenses", Total(dashboard)));
    }

    [Fact]
    public async Task A_closed_dashboard_stops_listening_to_the_store()
    {
        ExpenseStore store = ExpenseStore.WithSampleData();
        RenderDashboard(store);
        Assert.Equal(1, store.Listeners);

        await DisposeComponentsAsync();

        Assert.Equal(0, store.Listeners);
    }
}
```

The static pages and the form are tested through HTTP, as in A14 and A15:

```csharp
// ExpenseBoard.Tests/PageTests.cs (generated)
using System.Net;
using System.Text.RegularExpressions;
using ExpenseBoard.Data;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;

namespace ExpenseBoard.Tests;

// The static pages and the form, through HTTP, as a browser without JavaScript sees them.
public class PageTests : IClassFixture<PageTests.App>
{
    public class App : WebApplicationFactory<Program>
    {
        public ExpenseStore Store { get; } = ExpenseStore.WithSampleData();

        protected override void ConfigureWebHost(Microsoft.AspNetCore.Hosting.IWebHostBuilder builder) =>
            builder.ConfigureTestServices(services =>
            {
                services.AddSingleton(Store);
                services.AddSingleton<TimeProvider>(new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero)));
            });
    }

    readonly App _app;
    readonly HttpClient _client;
    static CancellationToken Ct => Xunit.TestContext.Current.CancellationToken;

    public PageTests(App app)
    {
        _app = app;
        _client = app.CreateClient(new WebApplicationFactoryClientOptions { AllowAutoRedirect = false });
    }

    [Fact]
    public async Task The_overview_is_plain_html_with_a_row_per_month()
    {
        string page = await _client.GetStringAsync("/", Ct);

        Assert.Equal(3, Regex.Matches(page, "<tr><td>").Count);
        Assert.Contains("<td>November 2026</td>", page);
        Assert.DoesNotContain("<!--Blazor:", page);   // no interactive component on this page
    }

    [Fact]
    public async Task The_dashboard_is_rendered_on_the_server_first_then_made_interactive()
    {
        string page = Regex.Replace(await _client.GetStringAsync("/dashboard", Ct), @"\s+", " ");

        Assert.Contains("on everything in December 2026", page);   // prerendered: content before any script runs
        Assert.Contains("<!--Blazor:{\"type\":\"server\"", page);     // the marker the browser starts the circuit from
    }

    async Task<HttpResponseMessage> AddAsync(string date, string description, string category, string amount)
    {
        string form = await _client.GetStringAsync("/add", Ct);
        string token = Regex.Match(form, "name=\"__RequestVerificationToken\" value=\"([^\"]+)\"").Groups[1].Value;
        return await _client.PostAsync("/add", new FormUrlEncodedContent(new Dictionary<string, string>
        {
            ["_handler"] = "add-expense",
            ["__RequestVerificationToken"] = token,
            ["Input.Date"] = date,
            ["Input.Description"] = description,
            ["Input.Category"] = category,
            ["Input.Amount"] = amount,
        }), Ct);
    }

    [Fact]
    public async Task A_valid_expense_is_saved_and_the_browser_sent_to_the_dashboard()
    {
        var response = await AddAsync("2026-12-21", "  Board games ", "Fun", "34.99");

        Assert.Equal(HttpStatusCode.Redirect, response.StatusCode);
        Expense added = _app.Store.All().Single(e => e.Description == "Board games");
        Assert.EndsWith($"/dashboard?added={added.Id}", response.Headers.Location!.ToString());
        Assert.Equal((new DateOnly(2026, 12, 21), Category.Fun, 34.99m), (added.Date, added.Category, added.Amount));
    }

    [Theory]
    [InlineData("2026-12-23", "Cinema", "Fun", "12", "The date can&#x27;t be in the future.")]
    [InlineData("2026-12-20", "", "Fun", "12", "Say what it was.")]
    [InlineData("2026-12-20", "Cinema", "", "12", "Pick a category.")]
    [InlineData("2026-12-20", "Cinema", "Fun", "0", "The amount must be between 0.01 and 10,000.")]
    public async Task An_invalid_expense_shows_the_form_again_with_the_reason(
        string date, string description, string category, string amount, string message)
    {
        int before = _app.Store.All().Count;

        var response = await AddAsync(date, description, category, amount);
        string page = await response.Content.ReadAsStringAsync(Ct);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Contains($"<div class=\"validation-message\">{message}</div>", page);
        Assert.Matches($"name=\"Input.Amount\"[^>]* value=\"{amount}\"", page);   // what was typed is kept
        Assert.Equal(before, _app.Store.All().Count);
    }

    [Fact]
    public async Task A_post_without_the_token_is_refused()
    {
        var response = await _client.PostAsync("/add", new FormUrlEncodedContent(new Dictionary<string, string>
        {
            ["_handler"] = "add-expense", ["Input.Description"] = "Sneaky", ["Input.Amount"] = "1",
        }), Ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }

    [Fact]
    public async Task An_unknown_address_gets_the_not_found_page()
    {
        var response = await _client.GetAsync("/nowhere", Ct);

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Assert.Contains("<h1>Not found</h1>", await response.Content.ReadAsStringAsync(Ct));
    }
}
```

`TestContext` is a name in both xUnit and bUnit, so the HTTP tests write `Xunit.TestContext` in full.

```text
$ dotnet test
Running tests from /Users/you/code/ExpenseBoard.Tests/bin/Debug/net10.0/ExpenseBoard.Tests.dll (net10.0|x64)
/Users/you/code/ExpenseBoard.Tests/bin/Debug/net10.0/ExpenseBoard.Tests.dll (net10.0|x64) passed (1s 333ms)

Test run summary: Passed!
  total: 19
  failed: 0
  succeeded: 19
  skipped: 0
  duration: 1s 565ms
```

## Practice

**1. Keep the filter in the address.** Make `/dashboard?month=2026-11&category=Food` open on that filter, and make every filter change update the address, so a reload, a bookmark or the back button keeps the view. Nonsense in the address (`?month=banana`) should fall back to the newest month.

:::hint
`[SupplyParameterFromQuery] public string? Month { get; set; }` reads `?month=`. Set the filter in `OnParametersSet`, which runs on the first render and again whenever the query string changes.
:::

:::hint
Instead of changing the filter, change the address: `Nav.NavigateTo(Nav.GetUriWithQueryParameters(...))`. Blazor sees the new query, sets the parameters and calls `OnParametersSet`. A `null` value removes that parameter from the address.
:::

:::solution
```razor
@page "/dashboard"
@rendermode InteractiveServer
@implements IDisposable
@inject ExpenseStore Store
@inject TimeProvider Time
@inject NavigationManager Nav

<PageTitle>Dashboard</PageTitle>

<h1>Dashboard</h1>

@if (Added is int id)
{
    <p class="status" role="status">Added expense @id.</p>
}

<FilterBar Months="months" Filter="filter" FilterChanged="ShowFilter" />

<p class="total">
    <strong>@Show.Money(shown.Sum(e => e.Amount))</strong> on
    @(filter.Category?.ToString() ?? "everything") in @Show.Month(filter.Month),
    @shown.Count @(shown.Count == 1 ? "expense" : "expenses")
</p>

<CategoryChart Totals="totals" Selected="filter.Category" OnSelect="SelectCategory" Budgets="Budgets.Monthly" />

<ExpenseTable Items="shown" OnDelete="Delete" />

@code {
    // Set by the add page: /dashboard?added=37
    [SupplyParameterFromQuery] public int? Added { get; set; }

    // Practice 1: the filter, kept in the address: /dashboard?month=2026-11&category=Food
    [SupplyParameterFromQuery] public string? Month { get; set; }
    [SupplyParameterFromQuery] public string? Category { get; set; }

    IReadOnlyList<DateOnly> months = [];
    ExpenseFilter filter = default!;
    IReadOnlyList<Expense> shown = [];
    IReadOnlyList<CategoryTotal> totals = [];

    protected override void OnInitialized() => Store.Changed += StoreChanged;

    // Runs on the first render and again whenever the query string changes.
    protected override void OnParametersSet()
    {
        DateOnly today = DateOnly.FromDateTime(Time.GetLocalNow().DateTime);
        months = Store.Months();
        DateOnly month = DateOnly.TryParseExact(Month + "-01", "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateOnly m)
            ? m
            : months.Count > 0 ? months[0] : new DateOnly(today.Year, today.Month, 1);
        filter = new ExpenseFilter(month, Enum.TryParse(Category, out Category c) ? c : null);
        Refresh();
    }

    // Changing the filter changes the address; OnParametersSet does the rest.
    void ShowFilter(ExpenseFilter f) =>
        Nav.NavigateTo(Nav.GetUriWithQueryParameters(new Dictionary<string, object?>
        {
            ["month"] = Show.MonthKey(f.Month),
            ["category"] = f.Category?.ToString(),   // null removes it
            ["added"] = null,
        }));

    void Refresh()
    {
        months = Store.Months();
        List<Expense> inMonth = [.. Store.All().Where(e => new ExpenseFilter(filter.Month).Matches(e))];
        totals = ExpenseStore.TotalsByCategory(inMonth);   // the chart always shows the whole month
        shown = [.. inMonth.Where(filter.Matches)];
    }

    void SelectCategory(Category category) =>
        ShowFilter(filter with { Category = filter.Category == category ? null : category });

    void Delete(Expense e) => Store.Remove(e.Id);   // StoreChanged redraws

    // Raised by the store on whichever thread made the change, maybe another user's circuit.
    void StoreChanged() => _ = InvokeAsync(() =>
    {
        Refresh();
        StateHasChanged();
    });

    public void Dispose() => Store.Changed -= StoreChanged;
}
```

The filter bar no longer uses `@bind-Filter`: its changes go to `ShowFilter`, which only changes the address. Tests, using bUnit's navigation manager:

```csharp
// excerpt: PracticeTests.cs
    IRenderedComponent<Dashboard> RenderDashboardAt(string address)
    {
        Services.AddSingleton(ExpenseStore.WithSampleData());
        Services.AddSingleton<TimeProvider>(new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero)));
        Services.GetRequiredService<NavigationManager>().NavigateTo(address);
        return Render<Dashboard>();
    }

    static string Total(IRenderedComponent<Dashboard> d) =>
        string.Join(' ', d.Find("p.total").TextContent.Split((char[])[' ', '\n', '\r'], StringSplitOptions.RemoveEmptyEntries));

    // Practice 1
    [Fact]
    public void The_address_picks_the_month_and_category()
    {
        var dashboard = RenderDashboardAt("/dashboard?month=2026-11&category=Food");

        Assert.Equal("290.65 on Food in November 2026, 5 expenses", Total(dashboard));
    }

    [Fact]
    public void Changing_the_filter_changes_the_address()
    {
        var dashboard = RenderDashboardAt("/dashboard?added=31");
        var nav = Services.GetRequiredService<NavigationManager>();

        dashboard.Find("g[aria-label^=Food]").Click();
        Assert.EndsWith("/dashboard?month=2026-12&category=Food", nav.Uri);
        Assert.Equal("268.75 on Food in December 2026, 4 expenses", Total(dashboard));

        dashboard.FindAll(".filters select")[0].Change("2026-10");
        Assert.EndsWith("/dashboard?month=2026-10&category=Food", nav.Uri);
        Assert.Equal("277.75 on Food in October 2026, 5 expenses", Total(dashboard));
    }

    [Fact]
    public void Nonsense_in_the_address_falls_back_to_the_newest_month()
    {
        var dashboard = RenderDashboardAt("/dashboard?month=banana&category=Pets");

        Assert.Equal("1,419.00 on everything in December 2026, 10 expenses", Total(dashboard));
    }
```

In Chrome: clicking the Transport bar changed the address to `/dashboard?month=2026-12&category=Transport`, a reload kept "86.80 on Transport in December 2026", and Back returned to `/dashboard` and the whole month.
:::

**2. Twice.** A log line in the dashboard's `OnInitialized` printed this for one visit to `/dashboard`. Why twice, and what differs?

```text
DBG interactive=False uri=http://localhost:5025/dashboard added=(null)
DBG interactive=True uri=http://localhost:5025/dashboard added=(null)
```

:::answer
Prerendering. The first render is static HTML, sent with the page so the content shows at once (`interactive=False`); then the browser starts the circuit and the component is created again, now interactive (`True`). Each is a new component instance, so `OnInitialized` runs in both. Work that must happen once doesn't belong there; the second render can also read state the first one saved with `[PersistentState]`, instead of loading it again.
:::

**3. Budgets.** Give the chart an optional `Budgets` parameter (a budget per category), draw a dashed line at each budget, colour bars that are over budget, and say so in their `aria-label`.

:::hint
`IReadOnlyDictionary<Category, decimal>?` with `GetValueOrDefault` gives `null` for a category with no budget. `t.Amount > budget` is `false` when `budget` is `null`, which is exactly what you want.
:::

:::solution
`Data/Budgets.cs`:

```csharp
// ExpenseBoard/Data/Budgets.cs (generated)
namespace ExpenseBoard.Data;

// Practice 3: how much each category may cost in a month.
public static class Budgets
{
    public static readonly IReadOnlyDictionary<Category, decimal> Monthly = new Dictionary<Category, decimal>
    {
        [Category.Housing] = 1000m,
        [Category.Food] = 280m,
        [Category.Transport] = 80m,
        [Category.Bills] = 100m,
        [Category.Fun] = 50m,
    };
}
```

The chart:

```razor
@* A bar per category, drawn as SVG. Clicking a bar (or Enter on it) selects that category. *@
@if (Totals.Count == 0)
{
    <p class="empty">Nothing spent.</p>
}
else
{
    <svg class="chart" viewBox="0 0 @Width @(Totals.Count * RowHeight)" role="group" aria-label="Spending by category">
        @for (int i = 0; i < Totals.Count; i++)
        {
            CategoryTotal t = Totals[i];
            double width = (double)(t.Amount / Max) * BarSpace;
            double y = i * RowHeight;
            decimal? budget = Budgets?.GetValueOrDefault(t.Category);
            bool over = t.Amount > budget;
            double budgetX = budget is decimal limit && limit <= Max ? LabelSpace + (double)(limit / Max) * BarSpace : 0;
            string label = over ? $"{t.Category}: {Show.Money(t.Amount)}, over the budget of {Show.Money(budget!.Value)}"
                                : $"{t.Category}: {Show.Money(t.Amount)}";
            <g class="bar @(t.Category == Selected ? "selected" : null) @(over ? "over" : null)" tabindex="0" role="button"
               aria-pressed="@(t.Category == Selected ? "true" : "false")"
               aria-label="@label"
               @onclick="() => OnSelect.InvokeAsync(t.Category)"
               @onkeydown="e => KeyDown(e, t.Category)">
                <rect class="row" x="0" y="@Show.Number(y)" width="@Width" height="@RowHeight" />
                <text x="0" y="@Show.Number(y + 17)">@t.Category</text>
                <rect class="amount" x="@LabelSpace" y="@Show.Number(y + 4)" width="@Show.Number(width)" height="18" rx="3" />
                <text x="@Show.Number(Math.Max(LabelSpace + width, budgetX) + 6)" y="@Show.Number(y + 17)">@Show.Money(t.Amount)</text>
                @if (budgetX > 0)
                {
                    <line class="budget" x1="@Show.Number(budgetX)" x2="@Show.Number(budgetX)" y1="@Show.Number(y + 1)" y2="@Show.Number(y + 25)" />
                }
            </g>
        }
    </svg>
}

@code {
    const int Width = 480, RowHeight = 28, LabelSpace = 90, BarSpace = 300;

    [Parameter, EditorRequired] public IReadOnlyList<CategoryTotal> Totals { get; set; } = [];
    [Parameter] public Category? Selected { get; set; }
    [Parameter] public EventCallback<Category> OnSelect { get; set; }
    [Parameter] public IReadOnlyDictionary<Category, decimal>? Budgets { get; set; }   // practice 3

    decimal Max => Totals.Max(t => t.Amount);

    Task KeyDown(KeyboardEventArgs e, Category category) =>
        e.Key is "Enter" or " " ? OnSelect.InvokeAsync(category) : Task.CompletedTask;
}
```

The dashboard passes `Budgets="Budgets.Monthly"`, and two CSS rules colour it: `.chart .bar.over rect.amount { fill: #c2410c; }` and `.chart line.budget { stroke: #1d2433; stroke-width: 2; stroke-dasharray: 3 2; }`. A budget past the biggest bar (Housing's 1,000 against 950) isn't drawn, and the amount moves past the line so they don't overlap.

```csharp
// excerpt: PracticeTests.cs
    [Fact]
    public void Bars_over_budget_are_marked_and_say_so()
    {
        CategoryTotal[] december =
            [new(Category.Housing, 950m), new(Category.Food, 268.75m), new(Category.Bills, 88.45m), new(Category.Transport, 86.80m)];

        var chart = Render<CategoryChart>(ps => ps
            .Add(c => c.Totals, december)
            .Add(c => c.Budgets, Budgets.Monthly));

        var over = chart.FindAll("g.bar.over");
        Assert.Equal("Transport: 86.80, over the budget of 80.00", Assert.Single(over).GetAttribute("aria-label"));
        Assert.Equal(3, chart.FindAll("line.budget").Count);   // Housing's 1,000 is past the end of the chart
    }
```

All 23 tests pass, with the 19 from the module.
:::

## Project: Expense dashboard

> [!PROJECT]
> Build an expense dashboard with Blazor:
> 1. A static overview at `/` with a row per month: the total, the biggest category and the count.
> 2. An interactive dashboard at `/dashboard`: a month and category filter, an SVG bar chart by category that selects a category when a bar is clicked or chosen with the keyboard, and a table with a delete button per row.
> 3. A static form at `/add` with validation (attributes, plus "not in the future" using `TimeProvider`) and the antiforgery token, that sends the browser to the dashboard.
> 4. Every open dashboard updates when anyone adds or deletes an expense, and stops listening when it closes.
> 5. bUnit tests for the components and the dashboard, and HTTP tests for the static pages and the form.

:::hint
Build the components from the bottom up: the table, then the chart, then the filter bar, each with a test, then the dashboard that holds them. Run the app after each step.
:::

:::solution Project solution
All the code is shown above. Using it in Chrome, driven by a script, with a second tab open on the dashboard while the first adds an expense:

```text
overview: December 2026 1,419.00 Housing 10 | November 2026 1,464.85 Housing 11 | October 2026 1,368.35 Housing 10
overview websockets: 0
dashboard websockets: 1
dashboard: 1,419.00 on everything in December 2026, 10 expenses; 10 rows
bars: Housing: 950.00, Food: 268.75, Bills: 88.45, Transport: 86.80, Fun: 25.00
click Food bar: 268.75 on Food in December 2026, 4 expenses; 4 rows; category box: Food
November: 290.65 on Food in November 2026, 5 expenses
show all: 1,464.85 on everything in November 2026, 11 expenses
Enter on Fun bar: 64.00 on Fun in November 2026, 1 expense
delete first row: 0.00 on Fun in November 2026, 0 expenses; 0 rows
second tab: 1,419.00 on everything in December 2026, 10 expenses
empty add: Say what it was. / Pick a category. / Enter the amount.
future date: The date can't be in the future.; description kept: Board games
added: url /dashboard?added=32; Added expense 32.; 1,453.99 on everything in December 2026, 11 expenses
second tab, no reload: 1,453.99 on everything in December 2026, 11 expenses
/nowhere: Not found
```

The overview opened no WebSocket; the dashboard opened one, its circuit. The empty form went to the server and came back with three messages; the second tab's total changed without a reload.
:::

> [!CHALLENGE]
> Add a "Download CSV" link to the dashboard that downloads the expenses it's showing. Serve the file from a minimal API endpoint (`/export?month=2026-12&category=Food`), build the link from the current filter, and protect the file against spreadsheet formula injection: a description starting with `=`, `+`, `-` or `@` gets a `'` in front.

## Quick reference

| You want | Write |
|---|---|
| A page | `@page "/dashboard"` at the top of a component |
| Interactive | `@rendermode InteractiveServer` (or `InteractiveWebAssembly`, `InteractiveAuto`); none = static |
| An input | `[Parameter] public T Name { get; set; }`; required: `[Parameter, EditorRequired]` |
| Tell the parent | `[Parameter] public EventCallback<T> OnThing { get; set; }`; `await OnThing.InvokeAsync(value)` |
| Bind an element | `@bind="value"`; split: `@bind:get="..." @bind:set="Method"`; then: `@bind:after` |
| Bind a component | parameters `X` + `XChanged`; `<Child @bind-X="field" />` |
| Stable list items | `@key="item.Id"` |
| Re-render from outside | `InvokeAsync(StateHasChanged)` |
| Clean up | `@implements IDisposable` + `public void Dispose()` |
| Query string | `[SupplyParameterFromQuery] public int? Added { get; set; }` |
| A static form | `<EditForm FormName="..." OnSubmit="...">` + `[SupplyParameterFromForm]`, bind `Input!.Field` |
| Change the address | `Nav.NavigateTo(Nav.GetUriWithQueryParameters(...))` |
| Test a component | `class Tests : BunitContext`; `Render<T>(ps => ps.Add(c => c.Param, value))`; `Find("css").Click()` |

## Self-check

**1.** The overview page has no `@rendermode`. What does the browser get, and what can't the page do?

:::answer
Plain HTML, rendered once on the server; no circuit is opened (the Chrome run counted zero WebSockets). It can have links and forms that post, but no `@onclick` or other event handlers: those need an interactive render mode.
:::

**2.** `FilterBar` doesn't store the filter it shows. Who does, and why is that better?

:::answer
The dashboard, its parent. One component owns the state and the others show it and report changes with `EventCallback`, so there's never a second copy to get out of step. The dashboard can then decide what a change means: in practice 1 it turns every change into a new address.
:::

**3.** The store raises `Changed` from another user's circuit. Why does the dashboard use `InvokeAsync`, and why must it unsubscribe?

:::answer
A component may only be updated by its own circuit, and the event arrives on someone else's thread; `InvokeAsync` runs the update on the right one. The store is a singleton, so its event keeps every handler (and its component) alive: without unsubscribing in `Dispose`, closed dashboards stay in memory and keep being refreshed.
:::

**4.** When would you pick WebAssembly over interactive server?

:::answer
When the app should keep working with a poor or no connection, when there's heavy work better done in the browser, or when one open WebSocket and some server memory per user is too costly. The price is a larger first download and data only through an API.
:::

**5.** A form posts, but every field arrives empty. The inputs are named `model.Date`, `model.Description`. What's wrong?

:::answer
The fields are bound through something other than the `[SupplyParameterFromForm]` property, so their names don't start with its name (`Input`) and nothing binds. Bind the inputs to the property itself: `@bind-Value="Input!.Date"`.
:::

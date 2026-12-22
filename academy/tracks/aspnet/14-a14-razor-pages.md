---
title: "A14: Razor Pages"
group: "Part 4: Server-rendered and interactive UI"
summary: Server-rendered pages with Razor syntax, page models and handlers, forms with tag helpers and validation, layouts, partials and sections, and Post/Redirect/Get, by building a guestbook.
decks: [web-dev]
---
## What you'll learn

- How a Razor Pages app is laid out, and how URLs map to pages
- Razor syntax: mixing C# into HTML, and why everything it writes is encoded
- Page models and handlers: `OnGet`, `OnPost`, named handlers and route parameters
- Forms with tag helpers, `[BindProperty]` and validation on the server and in the browser
- Layouts, partials and sections
- Post/Redirect/Get, and `TempData` for "thanks" messages
- Testing pages through HTTP

Until now, the apps in this track have been APIs that answer with JSON. **Razor Pages** answers with HTML: the server builds each page and the browser shows it, with no JavaScript needed. It's the simplest way to build a website in ASP.NET Core, and a good fit for forms-and-lists sites such as admin tools, sign-up pages and, here, a guestbook.

## A Razor Pages project

Start from the template:

```bash
dotnet new webapp -n Guestbook
cd Guestbook
dotnet add package Microsoft.EntityFrameworkCore.Sqlite --version 10.0.16
```

The parts that matter:

```text
Guestbook/
├── Program.cs                  AddRazorPages, MapRazorPages
├── Pages/
│   ├── _ViewImports.cshtml     usings and tag helpers for every page
│   ├── _ViewStart.cshtml       the layout every page uses
│   ├── Index.cshtml            the page at /
│   ├── Index.cshtml.cs         its page model: the C# behind it
│   ├── Error.cshtml            shown for unhandled errors outside Development
│   └── Shared/
│       ├── _Layout.cshtml      the HTML around every page
│       └── _ValidationScriptsPartial.cshtml
└── wwwroot/                    static files: css/, js/, lib/ (Bootstrap and jQuery)
```

Each page is a `.cshtml` file under `Pages/`, and its path is its URL: `Pages/Index.cshtml` is `/`, `Pages/Sign.cshtml` is `/Sign`, `Pages/Admin/Users.cshtml` would be `/Admin/Users`. Files starting with `_` are never pages.

The template's `Privacy` page isn't needed here; delete `Pages/Privacy.cshtml` and `Pages/Privacy.cshtml.cs`, and its links in the layout.

## Razor syntax

A `.cshtml` file is HTML with C# mixed in. `@` switches to C#:

| You write | It means |
|---|---|
| `@Model.Name` | write a value into the page (encoded) |
| `@(Model.Count + 1)` | write an expression; the brackets say where it ends |
| `@{ var x = 1; }` | a block of C# that writes nothing |
| `@if (...) { <p>...</p> }` | C# control flow, with HTML inside |
| `@foreach (var e in Model.Entries) { ... }` | loops |
| `@* note *@` | a comment that never reaches the browser |
| `@@` | a literal `@` |

Everything written with `@` is **HTML-encoded**: a message containing `<b>` shows as the text `<b>`, never as bold, so a visitor can't inject markup or scripts (A13's F2). You'd have to write `@Html.Raw(...)` to turn that off, and you almost never should.

## Page models and handlers

The `.cshtml.cs` file next to a page is its **page model**: a class deriving from `PageModel`, which loads what the page shows and handles what it receives. Methods named `On` + HTTP method are **handlers**: `OnGet` runs for a GET, `OnPost` for a POST (`OnGetAsync` and `OnPostAsync` for async ones). The page reaches the model through `@model` and `Model`:

```csharp
// Pages/Index.cshtml.cs
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
using Microsoft.EntityFrameworkCore;

namespace Guestbook.Pages;

public class IndexModel(GuestbookDb db) : PageModel
{
    public List<Entry> Entries { get; private set; } = [];

    [TempData]
    public string? Message { get; set; }                       // set by Sign before it redirects here; shown once

    public async Task OnGetAsync() =>
        Entries = await db.Entries.AsNoTracking().OrderByDescending(e => e.CreatedAt).Take(50).ToListAsync();

    // A named handler: a form with asp-page-handler="Like" posts here.
    public async Task<IActionResult> OnPostLikeAsync(int id)
    {
        int changed = await db.Entries.Where(e => e.Id == id)
            .ExecuteUpdateAsync(s => s.SetProperty(e => e.Likes, e => e.Likes + 1));
        if (changed == 0) return NotFound();
        return RedirectToPage(null, null, $"entry-{id}");      // back to this page, scrolled to the entry
    }
}
```

The page model gets its services (here, the database) through its constructor, as endpoints did. `OnGetAsync` fills `Entries`, and the page shows them:

```razor
@page
@model IndexModel
@{
    ViewData["Title"] = "Guestbook";
}

<h1>Guestbook</h1>

@if (Model.Message is not null)
{
    <p class="alert alert-success" role="status">@Model.Message</p>
}

<p><a class="btn btn-primary" asp-page="/Sign">Sign the guestbook</a></p>

@if (Model.Entries.Count == 0)
{
    <p>No entries yet. Be the first!</p>
}
else
{
    <p>@Model.Entries.Count @(Model.Entries.Count == 1 ? "entry" : "entries"), newest first.</p>
    @foreach (var entry in Model.Entries)
    {
        <partial name="_Entry" model="entry" />
    }
}
```

`@page` on the first line is what makes a file a page. Its route can take parameters: the entry page is `@page "{id:int}"`, so `/Entry/3` runs its `OnGetAsync(int id)` with `id` set to 3, and `/Entry/abc` doesn't match at all:

```csharp
// Pages/Entry.cshtml.cs
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
using Microsoft.EntityFrameworkCore;

namespace Guestbook.Pages;

public class EntryModel(GuestbookDb db) : PageModel
{
    public Entry Entry { get; private set; } = null!;

    public async Task<IActionResult> OnGetAsync(int id)       // id comes from the route: @page "{id:int}"
    {
        var entry = await db.Entries.AsNoTracking().SingleOrDefaultAsync(e => e.Id == id);
        if (entry is null) return NotFound();
        Entry = entry;
        return Page();
    }
}
```

```razor
@page "{id:int}"
@model EntryModel
@{
    ViewData["Title"] = $"{Model.Entry.Name}'s entry";
}

<p><a asp-page="/Index">← All entries</a></p>
<partial name="_Entry" model="Model.Entry" />
```

`return NotFound()` gives a 404. `app.UseStatusCodePagesWithReExecute("/NotFound")` in `Program.cs` then shows the friendly `Pages/NotFound.cshtml`, still with the 404 status, instead of the browser's blank error.

### Named handlers

A page can have more than one POST. `OnPostLikeAsync` on the index model is a **named handler**: a form says which one with `asp-page-handler="Like"`, which adds `?handler=Like` to its URL. The like button is in the partial below.

## Partials

A **partial** is a piece of a page in its own file, here one guestbook entry, so the list and the entry page show entries the same way:

```razor
@* Pages/Shared/_Entry.cshtml: one entry, used on the list and on the entry's own page *@
@model Guestbook.Entry

<article class="entry" id="entry-@Model.Id">
    <h2><a asp-page="/Entry" asp-route-id="@Model.Id">@Model.Name</a></h2>
    <p>@Model.Message</p>
    <footer>
        <time datetime="@Model.CreatedAt.ToString("O")">@Model.CreatedAt.ToString("d MMM yyyy, HH:mm") UTC</time>
        <form method="post" asp-page="/Index" asp-page-handler="Like" asp-route-id="@Model.Id">
            <button class="btn btn-sm btn-outline-secondary">♥ @Model.Likes</button>
        </form>
    </footer>
</article>
```

`<partial name="_Entry" model="entry" />` renders it with that entry as its model. The `asp-page` and `asp-route-id` attributes are **tag helpers**: the server turns them into the right URL (`href="/Entry/3"`), so links follow if a page's route changes.

## Forms and validation

The sign page has a form. Its page model holds what the form sends in a property marked `[BindProperty]`, with the rules as attributes:

```csharp
// Pages/Sign.cshtml.cs
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

namespace Guestbook.Pages;

public class SignModel(GuestbookDb db, TimeProvider clock) : PageModel
{
    [BindProperty]                                             // filled from the form on POST
    public EntryInput Input { get; set; } = new();

    public void OnGet() { }

    public async Task<IActionResult> OnPostAsync()
    {
        // A rule the attributes can't express: checked here, reported like the others.
        if (Input.Message is not null &&
            (Input.Message.Contains("http://", StringComparison.OrdinalIgnoreCase) ||
             Input.Message.Contains("https://", StringComparison.OrdinalIgnoreCase)))
            ModelState.AddModelError("Input.Message", "Links aren't allowed, sorry: they attract spam.");

        if (!ModelState.IsValid)
            return Page();                                     // the same page, with the input and the errors

        db.Entries.Add(new Entry
        {
            Name = Input.Name!.Trim(),                        // valid, so not null
            Message = Input.Message!.Trim(),
            CreatedAt = clock.GetUtcNow().UtcDateTime,
        });
        await db.SaveChangesAsync();

        TempData["Message"] = $"Thanks for signing, {Input.Name.Trim()}!";
        return RedirectToPage("/Index");                       // Post/Redirect/Get
    }
}

public class EntryInput
{
    [Required(ErrorMessage = "Please tell us your name.")]
    [StringLength(60)]
    [Display(Name = "Your name")]
    public string? Name { get; set; }                       // an empty field arrives as null, not ""

    [Required(ErrorMessage = "Please write a message.")]
    [StringLength(500, MinimumLength = 5, ErrorMessage = "Messages are {2} to {1} characters.")]
    [Display(Name = "Message")]
    public string? Message { get; set; }
}
```

```razor
@page
@model SignModel
@{
    ViewData["Title"] = "Sign the guestbook";
}

<h1>Sign the guestbook</h1>

<form method="post">
    <div asp-validation-summary="ModelOnly" class="text-danger"></div>

    <div class="mb-3">
        <label asp-for="Input.Name" class="form-label"></label>
        <input asp-for="Input.Name" class="form-control" autocomplete="name" />
        <span asp-validation-for="Input.Name" class="text-danger"></span>
    </div>

    <div class="mb-3">
        <label asp-for="Input.Message" class="form-label"></label>
        <textarea asp-for="Input.Message" class="form-control" rows="4"></textarea>
        <span asp-validation-for="Input.Message" class="text-danger"></span>
    </div>

    <button type="submit" class="btn btn-primary">Sign</button>
    <a asp-page="/Index">Cancel</a>
</form>

@section Scripts {
    <partial name="_ValidationScriptsPartial" />
}
```

The tag helpers do a lot here:

- `asp-for="Input.Name"` on an `<input>` sets its `name`, `id`, current value, and `maxlength` from `[StringLength]`. On the `<label>`, it writes the `[Display]` name.
- `asp-validation-for` shows that field's error message; `asp-validation-summary="ModelOnly"` shows errors that belong to no field.
- `<form method="post">` gets a hidden **antiforgery token** automatically, and Razor Pages checks it on every POST (A13's F3). A form posted without it gets a 400.

When the form is posted, model binding fills `Input` and checks its attributes, then `OnPostAsync` runs. `ModelState.IsValid` says whether everything passed. A rule the attributes can't express goes into `ModelState.AddModelError`, with the field's name, and then looks exactly like the others. If anything failed, `return Page()` shows the same page again, with what the visitor typed still in the fields and the errors next to them.

> [!PITFALL]
> An empty text field arrives as `null`, not `""`. The first version declared `public string Message { get; set; } = "";`, and posting an empty form crashed with a `NullReferenceException` at `Input.Message.Contains(...)`, because model binding set it to `null` before `[Required]` was checked. Declare form strings as `string?`, check `ModelState.IsValid` before relying on values, and guard any check that runs before it.

### Validation in the browser too

The attributes also turn into `data-val-*` attributes on the inputs. The `Scripts` section at the end of the page includes `_ValidationScriptsPartial`, which loads jQuery Validation, and that reads them and checks the form in the browser before it's sent. Submitting the empty form in a browser sent no request at all, and showed the messages straight away:

```text
empty submit, POSTs sent: 0; errors: Please tell us your name. / Please write a message.
link: url /Sign; errors: Links aren't allowed, sorry: they attract spam.; name kept: Linus
```

Browser checks are only for speed and comfort: anyone can switch them off or post without a browser, so the server always checks again. The link rule exists only on the server, and the second line above is the server's answer, with "Linus" still in the name field.

## Post/Redirect/Get

After a successful POST, the page model doesn't show a page: it **redirects** to the list (`RedirectToPage("/Index")`), and the browser then GETs it. That's **Post/Redirect/Get**. Without it, the browser's address and history would point at the POST, and pressing refresh would ask "resubmit the form?" and sign the guestbook twice.

The redirect loses everything in memory, so the thank-you message travels in **`TempData`**: a value kept (in a cookie, by default) until it's read once. The sign page sets `TempData["Message"]`, and the index page's `[TempData] public string? Message` property picks it up:

```text
signed: url /; status: Thanks for signing, Linus!
home: Linus | Grace | Ada
message shown as: Great place. <b>Bold</b> claim: best scones in town.
after reload, status shown: 0
```

The message was shown once, and gone on reload. The `<b>` in Linus's message shows as text, because Razor encoded it.

## Layouts and sections

`_ViewStart.cshtml` says every page uses `_Layout.cshtml`. The layout is the HTML around every page (the `<head>`, the menu, the footer), and `@RenderBody()` is where each page goes:

```razor
@* excerpt: Pages/Shared/_Layout.cshtml *@
<title>@ViewData["Title"] - Guestbook</title>
...
<main role="main" class="pb-3">
    @RenderBody()
</main>
...
@await RenderSectionAsync("Scripts", required: false)
```

Pages pass small values up with `ViewData["Title"] = "..."`. A **section** is a named piece of a page that the layout places elsewhere: the sign page fills the `Scripts` section, which the layout renders at the end of `<body>`, after jQuery has loaded. Pages that don't need validation leave it out (`required: false`).

`_ViewImports.cshtml` applies to every page in its folder and below: its `@using` lines, the `@namespace` for the generated page classes, and `@addTagHelper`, which switches on the built-in tag helpers.

## Testing pages

Pages are tested through HTTP, like the APIs in A12 and A13, by reading the HTML that comes back. Two things are different: forms need the antiforgery token, taken from the page just as a browser would, and the client must not follow redirects, so a test can check Post/Redirect/Get:

```csharp
// GuestbookTests.cs: the pages through HTTP, as a browser without JavaScript would use them.
using System.Net;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;

public sealed class SiteFactory : WebApplicationFactory<Program>
{
    readonly string _db = Path.Combine(Path.GetTempPath(), $"guestbook-test-{Guid.NewGuid():N}.db");

    public SiteFactory() => ClientOptions.AllowAutoRedirect = false;   // so tests can see each redirect

    protected override void ConfigureWebHost(IWebHostBuilder builder) =>
        builder.UseSetting("ConnectionStrings:Guestbook", $"Data Source={_db};Pooling=False");

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        File.Delete(_db);
    }
}

public sealed class GuestbookTests : IAsyncLifetime
{
    readonly SiteFactory _site = new();
    HttpClient _client = null!;
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    public ValueTask InitializeAsync()
    {
        _client = _site.CreateClient();                     // keeps cookies, like a browser
        return ValueTask.CompletedTask;
    }

    public ValueTask DisposeAsync() => _site.DisposeAsync();

    async Task<HttpResponseMessage> SignAsync(string name, string message, bool withToken = true)
    {
        string page = await _client.GetStringAsync("/Sign", Ct);
        var fields = new Dictionary<string, string> { ["Input.Name"] = name, ["Input.Message"] = message };
        if (withToken)
            fields["__RequestVerificationToken"] = Regex.Match(page, "name=\"__RequestVerificationToken\" type=\"hidden\" value=\"([^\"]+)\"").Groups[1].Value;
        return await _client.PostAsync("/Sign", new FormUrlEncodedContent(fields), Ct);
    }

    static string[] Names(string html) =>
        [.. Regex.Matches(html, "<h2><a href=\"/Entry/\\d+\">([^<]+)</a></h2>").Select(m => m.Groups[1].Value)];

    [Fact]
    public async Task The_home_page_lists_entries_newest_first() =>
        Assert.Equal(["Grace", "Ada"], Names(await _client.GetStringAsync("/", Ct)));

    [Fact]
    public async Task Signing_redirects_then_thanks_you_once()
    {
        var post = await SignAsync("Linus", "Great place. <b>Bold</b> claim.");
        Assert.Equal(HttpStatusCode.Redirect, post.StatusCode);   // Post/Redirect/Get
        Assert.Equal("/", post.Headers.Location?.OriginalString);

        string home = await _client.GetStringAsync("/", Ct);
        Assert.Contains("Thanks for signing, Linus!", home);
        Assert.Equal(["Linus", "Grace", "Ada"], Names(home));
        Assert.Contains("Great place. &lt;b&gt;Bold&lt;/b&gt; claim.", home);   // Razor encoded it

        Assert.DoesNotContain("Thanks for signing", await _client.GetStringAsync("/", Ct));   // TempData is read once
    }

    [Theory]
    [InlineData("", "A message", "Please tell us your name.")]
    [InlineData("Linus", "", "Please write a message.")]
    [InlineData("Linus", "Hi", "Messages are 5 to 500 characters.")]
    [InlineData("Linus", "See https://example.com", "Links aren&#x27;t allowed, sorry: they attract spam.")]
    public async Task Bad_input_shows_the_form_again_with_the_error(string name, string message, string error)
    {
        var post = await SignAsync(name, message);
        string html = await post.Content.ReadAsStringAsync(Ct);
        Assert.Equal(HttpStatusCode.OK, post.StatusCode);
        Assert.Contains(error, html);
        Assert.Contains($"value=\"{name}\"", html);                // what they typed is still there
        Assert.Equal(["Grace", "Ada"], Names(await _client.GetStringAsync("/", Ct)));
    }

    [Fact]
    public async Task A_form_without_the_antiforgery_token_is_refused() =>
        Assert.Equal(HttpStatusCode.BadRequest, (await SignAsync("Linus", "Forged from another site", withToken: false)).StatusCode);

    [Fact]
    public async Task Like_is_a_named_handler_that_redirects_back()
    {
        string home = await _client.GetStringAsync("/", Ct);
        string token = Regex.Match(home, "name=\"__RequestVerificationToken\" type=\"hidden\" value=\"([^\"]+)\"").Groups[1].Value;
        var form = new FormUrlEncodedContent(new Dictionary<string, string> { ["__RequestVerificationToken"] = token });

        var like = await _client.PostAsync("/?handler=Like&id=1", form, Ct);
        Assert.Equal(HttpStatusCode.Redirect, like.StatusCode);
        Assert.Equal("/#entry-1", like.Headers.Location?.OriginalString);
        Assert.Contains("♥ 3", await _client.GetStringAsync("/Entry/1", Ct));

        Assert.Equal(HttpStatusCode.NotFound, (await _client.PostAsync("/?handler=Like&id=99", form, Ct)).StatusCode);
    }

    [Fact]
    public async Task A_missing_entry_is_a_404_with_a_friendly_page()
    {
        var response = await _client.GetAsync("/Entry/99", Ct);
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Assert.Contains("<h1>Not found</h1>", await response.Content.ReadAsStringAsync(Ct));
        Assert.Equal(HttpStatusCode.NotFound, (await _client.GetAsync("/Entry/abc", Ct)).StatusCode);   // the route needs a number
    }
}
```

```text
$ dotnet test
Running tests from /Users/you/code/Guestbook/Guestbook.Tests/bin/Debug/net10.0/Guestbook.Tests.dll (net10.0|x64)
/Users/you/code/Guestbook/Guestbook.Tests/bin/Debug/net10.0/Guestbook.Tests.dll (net10.0|x64) passed (3s 559ms)
Test run summary: Passed!
  total: 9
  failed: 0
  succeeded: 9
  skipped: 0
  duration: 3s 830ms
```

(The test run also logs a warning that HTTPS redirection couldn't find an HTTPS port: the test server speaks plain HTTP, and the redirection middleware does nothing.)

## Practice

**1. Pages of entries.** Show 10 entries per page, with "Newer" and "Older" links and "Page 2 of 3". Asking for a page that doesn't exist should be a 404.

:::hint
`OnGetAsync(int pageNumber = 1)` binds `?pageNumber=2` from the query string. Order by date and then by id, so entries with the same time can't swap between pages, and use `Skip` and `Take`.
:::

:::hint
Don't call the parameter `page`. Razor Pages uses a route value called `page` for the page's own name, so `asp-route-page="2"` doesn't make `?page=2`, and the first try at this practice produced links without the number at all.
:::

:::solution
```csharp
// excerpt: Pages/Index.cshtml.cs
public const int PageSize = 10;

public List<Entry> Entries { get; private set; } = [];
public int PageNumber { get; private set; }
public int PageCount { get; private set; }
public int Total { get; private set; }

public async Task<IActionResult> OnGetAsync(int pageNumber = 1)
{
    Total = await db.Entries.CountAsync();
    PageCount = Math.Max(1, (Total + PageSize - 1) / PageSize);
    if (pageNumber < 1 || pageNumber > PageCount) return NotFound();
    PageNumber = pageNumber;
    Entries = await db.Entries.AsNoTracking()
        .OrderByDescending(e => e.CreatedAt).ThenByDescending(e => e.Id)   // a stable order, so pages don't overlap
        .Skip((pageNumber - 1) * PageSize).Take(PageSize)
        .ToListAsync();
    return Page();
}
```

```razor
@* excerpt: Pages/Index.cshtml, after the entries *@
<nav aria-label="Pages">
    @if (Model.PageNumber > 1)
    {
        <a asp-page="/Index" asp-route-pageNumber="@(Model.PageNumber - 1)">← Newer</a>
    }
    <span>Page @Model.PageNumber of @Model.PageCount</span>
    @if (Model.PageNumber < Model.PageCount)
    {
        <a asp-page="/Index" asp-route-pageNumber="@(Model.PageNumber + 1)">Older →</a>
    }
</nav>
```

The count line becomes `@Model.Total`. A test that signs 21 more times checks it (with practice 3's test below it):

```csharp
// PracticeTests.cs (practices 1 and 3)
using System.Net;
using System.Text.RegularExpressions;

public sealed class PracticeTests : IAsyncLifetime
{
    readonly SiteFactory _site = new();
    HttpClient _client = null!;
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    public ValueTask InitializeAsync() { _client = _site.CreateClient(); return ValueTask.CompletedTask; }
    public ValueTask DisposeAsync() => _site.DisposeAsync();

    [Fact]
    public async Task Twenty_three_entries_make_three_pages()
    {
        for (int i = 1; i <= 21; i++)
        {
            string page = await _client.GetStringAsync("/Sign", Ct);
            string token = Regex.Match(page, "name=\"__RequestVerificationToken\" type=\"hidden\" value=\"([^\"]+)\"").Groups[1].Value;
            var form = new Dictionary<string, string> { ["Input.Name"] = $"Guest {i}", ["Input.Message"] = "Hello there", ["__RequestVerificationToken"] = token };
            Assert.Equal(HttpStatusCode.Redirect, (await _client.PostAsync("/Sign", new FormUrlEncodedContent(form), Ct)).StatusCode);
        }
        string first = await _client.GetStringAsync("/", Ct), third = await _client.GetStringAsync("/?pageNumber=3", Ct);
        Assert.Contains("Page 1 of 3", first);
        Assert.Contains("Guest 21", first);
        Assert.Contains("href=\"/?pageNumber=2\"", first);
        Assert.Contains("Page 3 of 3", third);
        Assert.Contains(">Ada<", third);
        Assert.Equal(HttpStatusCode.NotFound, (await _client.GetAsync("/?pageNumber=4", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await _client.GetAsync("/?pageNumber=0", Ct)).StatusCode);
    }

    [Fact]
    public void NoLinks_leaves_empty_text_to_Required()
    {
        var rule = new Guestbook.NoLinksAttribute();
        Assert.True(rule.IsValid(null));
        Assert.True(rule.IsValid("No links here"));
        Assert.False(rule.IsValid("See HTTPS://example.com"));
    }
}
```
:::

**2. Why redirect?** After saving an entry, a classmate's `OnPostAsync` ends with `return Page();` and shows "Thanks!" on the sign page. What goes wrong, and when?

:::answer
The browser's last request is now the POST. Refreshing the page re-sends it (after a "Confirm form resubmission" prompt that people click through), so the entry is saved twice; the back button can do the same. The form also still holds what they typed. Redirecting after a successful POST (Post/Redirect/Get) makes the last request a harmless GET.
:::

**3. A reusable rule.** Move the "no links" check into a `[NoLinks]` validation attribute, so any form can use it and it sits with the other rules on `EntryInput`.

:::hint
Derive from `ValidationAttribute` and override `IsValid(object? value)`. Return `true` for `null`, and leave "is it there at all" to `[Required]`, so an empty field gets one message, not two.
:::

:::solution
```csharp
// NoLinksAttribute.cs (practice 3)
using System.ComponentModel.DataAnnotations;

namespace Guestbook;

/// <summary>Refuses text that contains a web link. Null and empty text are left to [Required].</summary>
[AttributeUsage(AttributeTargets.Property)]
public sealed class NoLinksAttribute() : ValidationAttribute("Links aren't allowed, sorry: they attract spam.")
{
    public override bool IsValid(object? value) =>
        value is not string text ||
        !(text.Contains("http://", StringComparison.OrdinalIgnoreCase) || text.Contains("https://", StringComparison.OrdinalIgnoreCase));
}
```

On `EntryInput.Message`, add `[NoLinks]`, and delete the `AddModelError` check from `OnPostAsync`. The project's link test still passes with the same message, and `NoLinks_leaves_empty_text_to_Required` checks the attribute on its own.
:::

## Project: Guestbook site

> [!PROJECT]
> Build a guestbook with Razor Pages:
> 1. `/` lists entries, newest first, each through a partial; `/Entry/{id}` shows one, with a friendly 404 page for ids that don't exist.
> 2. `/Sign` has a form with a name (required, up to 60 characters) and a message (required, 5 to 500, no links), checked in the browser and on the server.
> 3. A successful sign redirects to `/` and says thanks once.
> 4. A like button on each entry, using a named handler.
> 5. Tests through HTTP: the list, Post/Redirect/Get, each validation error, a form without its token, likes and the 404.

:::hint
Build it in the order of this module: the data and the list first, then the entry page and the partial, then the form. Run the site after each step; Razor errors show up as soon as a page is opened.
:::

:::solution Project solution
`Program.cs` (the template's, with the database, `TimeProvider`, and the not-found page added):

```csharp
// Program.cs
using Guestbook;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddRazorPages();
builder.Services.AddDbContext<GuestbookDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Guestbook")));
builder.Services.AddSingleton(TimeProvider.System);

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error");
    app.UseHsts();
}

app.UseStatusCodePagesWithReExecute("/NotFound");          // a friendly page for 404s, keeping the 404 status
app.UseHttpsRedirection();
app.UseRouting();
app.UseAuthorization();

app.MapStaticAssets();
app.MapRazorPages()
   .WithStaticAssets();

using (var scope = app.Services.CreateScope())
    await GuestbookDb.CreateAsync(scope.ServiceProvider.GetRequiredService<GuestbookDb>());

app.Run();
```

```csharp
// Data.cs
using Microsoft.EntityFrameworkCore;

namespace Guestbook;

public sealed class Entry
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public required string Message { get; set; }
    public DateTime CreatedAt { get; set; }
    public int Likes { get; set; }
}

public sealed class GuestbookDb(DbContextOptions<GuestbookDb> options) : DbContext(options)
{
    public DbSet<Entry> Entries => Set<Entry>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Entry>(e =>
        {
            e.Property(x => x.Name).HasMaxLength(60);
            e.Property(x => x.Message).HasMaxLength(500);
            e.Property(x => x.CreatedAt).HasConversion(v => v, v => DateTime.SpecifyKind(v, DateTimeKind.Utc));
        });
    }

    /// <summary>Creates the database with two entries the first time. EnsureCreated keeps this module about pages; a real app uses migrations.</summary>
    public static async Task CreateAsync(GuestbookDb db)
    {
        if (!await db.Database.EnsureCreatedAsync()) return;
        db.Entries.AddRange(
            new Entry { Name = "Ada", Message = "Lovely to visit. The tea was excellent.", CreatedAt = new(2026, 12, 20, 15, 30, 0, DateTimeKind.Utc), Likes = 2 },
            new Entry { Name = "Grace", Message = "Found a bug in the coffee machine. Literally: a moth.", CreatedAt = new(2026, 12, 21, 9, 45, 0, DateTimeKind.Utc) });
        await db.SaveChangesAsync();
    }
}
```

```json
{
  "ConnectionStrings": {
    "Guestbook": "Data Source=guestbook.db"
  },
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning",
      "Microsoft.EntityFrameworkCore": "Warning"
    }
  },
  "AllowedHosts": "*"
}
```

The pages are all shown above: `Index`, `Entry`, `Sign` and the `_Entry` partial. The not-found page:

```razor
@page
@{
    ViewData["Title"] = "Not found";
}

<h1>Not found</h1>
<p>There's nothing here. It may have been removed, or the link may be wrong.</p>
<p><a asp-page="/Index">Back to the guestbook</a></p>
```

The layout is the template's, with the Privacy links replaced by a "Sign" link to `asp-page="/Sign"`, and four rules at the end of `wwwroot/css/site.css` lay out the entries:

```css
/* excerpt: wwwroot/css/site.css */
.entry { border-bottom: 1px solid #dee2e6; padding: 0.75rem 0; }
.entry h2 { font-size: 1.1rem; margin: 0; }
.entry p { margin: 0.25rem 0; white-space: pre-line; }
.entry footer { display: flex; gap: 1rem; align-items: center; color: #6c757d; font-size: 0.875rem; }
.entry form { margin: 0; }
```

The tests are in a `Guestbook.Tests` project set up as in A12, and shown above. Using it in a browser (Chrome, driven by a script), from the first visit to the 404:

```text
home: Grace | Ada
empty submit, POSTs sent: 0; errors: Please tell us your name. / Please write a message.
link: url /Sign; errors: Links aren't allowed, sorry: they attract spam.; name kept: Linus
signed: url /; status: Thanks for signing, Linus!
home: Linus | Grace | Ada
message shown as: Great place. <b>Bold</b> claim: best scones in town.
after reload, status shown: 0
liked: url /#entry-1; Ada's button: ♥ 3
entry page: url /Entry/3; title: Linus's entry - Guestbook
Entry/99: 404, heading: Not found
```
:::

> [!CHALLENGE]
> Add moderation: new entries are hidden until approved, and an `/Admin` folder of pages, protected with `AuthorizeFolder("/Admin")` in `AddRazorPages(o => o.Conventions...)` and a cookie login (A11, A13), lists waiting entries with Approve and Delete buttons as named handlers. Test that `/Admin` redirects to the login page when you're not signed in.

## Quick reference

| You want | Write |
|---|---|
| A page | `Pages/Name.cshtml` starting with `@page`; URL `/Name` |
| Route values | `@page "{id:int}"`, then `OnGetAsync(int id)` |
| Page model | `public class NameModel : PageModel`, `@model NameModel` |
| Handlers | `OnGet`, `OnPostAsync`; named: `OnPostLikeAsync` + `asp-page-handler="Like"` |
| Bind a form | `[BindProperty] public Input Input { get; set; }` |
| Check rules | `[Required]`, `[StringLength]`, custom `ValidationAttribute`; `ModelState.IsValid`, `ModelState.AddModelError` |
| Show it again | `return Page();` |
| Redirect after POST | `return RedirectToPage("/Index");` |
| Message after redirect | `TempData["Message"] = ...`; `[TempData] public string? Message { get; set; }` |
| Links | `<a asp-page="/Entry" asp-route-id="@id">` |
| Form fields | `<input asp-for="Input.Name">`, `<span asp-validation-for="Input.Name">` |
| Reuse markup | `<partial name="_Entry" model="entry" />` |
| Layout | `_ViewStart.cshtml`, `@RenderBody()`, `@RenderSectionAsync("Scripts", required: false)` |
| 404 page | `return NotFound();` + `app.UseStatusCodePagesWithReExecute("/NotFound")` |

## Self-check

**Q1.** What decides the URL of a Razor Page?

:::answer
Its path under `Pages/`, without the extension: `Pages/Sign.cshtml` is `/Sign`, and `Index` is the folder's own URL (`/`). The `@page` directive can add route parameters, such as `@page "{id:int}"` for `/Entry/3`.
:::

**Q2.** A visitor submits the sign form with an empty name. Trace what happens on the server.

:::answer
Razor Pages checks the antiforgery token, then model binding fills `Input` (the name as `null`) and runs the validation attributes, which add "Please tell us your name." to `ModelState`. `OnPostAsync` sees `ModelState.IsValid` is false and returns `Page()`, so the form is shown again with the message under the name field and the message they typed still filled in. Nothing is saved. (With JavaScript on, the browser would have caught it before sending.)
:::

**Q3.** Why does the sign page redirect after saving, and how does the "thanks" message survive the redirect?

:::answer
Post/Redirect/Get: after the redirect, the browser's last request is a GET, so refreshing doesn't post the form again. The message goes into `TempData`, which keeps it (in a cookie) until the next request reads it, once.
:::

**Q4.** What's the difference between a layout, a partial and a section?

:::answer
A layout is the HTML around many pages, with `@RenderBody()` where each page goes. A partial is a piece of markup in its own file that pages include, such as one entry. A section is a named part of a page that the layout renders in its own place, such as page-specific scripts at the end of `<body>`.
:::

**Q5.** A message contains `<script>alert(1)</script>`. Why is that harmless on this site?

:::answer
Razor HTML-encodes everything written with `@`, so the message is written as `&lt;script&gt;...`, which the browser shows as text and never runs. Only `@Html.Raw` would write it as markup.
:::

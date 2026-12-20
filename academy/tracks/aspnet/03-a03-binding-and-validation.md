---
title: "A3: Binding and validation"
group: "Part 1: The web and APIs"
summary: Where endpoint parameters come from, explicit binding attributes, [AsParameters], special parameter types, built-in validation with data annotations and IValidatableObject, and consistent ProblemDetails error responses.
decks: [http-status-codes]
---
## What you'll learn

- How ASP.NET Core decides where each parameter comes from
- `[FromRoute]`, `[FromQuery]`, `[FromHeader]`, `[FromBody]`, `[FromServices]`
- Arrays from the query string, and the special parameter types
- Grouping parameters with `[AsParameters]`
- Validation with data annotations: `[Required]`, `[StringLength]`, `[Range]`, `[EmailAddress]`…
- Custom rules with `IValidatableObject`, and business rules in the endpoint
- Consistent error bodies with ProblemDetails
- Binding errors vs validation errors

**Picks up from A2**, where `{"author":"x"}` created a book with a `null` title.

## Where parameters come from

When a request arrives, ASP.NET Core fills each endpoint parameter from somewhere. This is **model binding**. Without attributes, it infers the source:

| Parameter | Inferred source |
|---|---|
| name matches a `{route}` value | the route: `/books/{id}` → `int id` |
| a registered service type | dependency injection: `BookStore store` |
| `HttpContext`, `HttpRequest`, `CancellationToken`, `ClaimsPrincipal` | special types, provided automatically |
| simple type (`int`, `string`, `bool`, `Guid`, `DateOnly`, enums…) otherwise | the **query string**: `?page=2` |
| arrays of simple types (`int[] tags`) | the query string: `?tags=1&tags=2` |
| complex type (record or class) | the **JSON body** (POST/PUT/PATCH) |

You can always be explicit:

```csharp
using Microsoft.AspNetCore.Mvc;

app.MapGet("/echo/{id:int}", (
    [FromRoute] int id,
    [FromQuery(Name = "q")] string? search,        // ?q=... binds to a differently named parameter
    [FromHeader(Name = "X-Client")] string? client, // a request header
    int[] tags,                                     // ?tags=1&tags=2
    CancellationToken ct) =>                        // cancelled if the client disconnects
        new { id, search, client, tags });
```

```bash
curl -H "X-Client: curl" "http://localhost:5240/echo/5?q=hi&tags=1&tags=2"
# {"id":5,"search":"hi","client":"curl","tags":[1,2]}
```

> [!HINT]
> Only **one** parameter can come from the body, because the body is one JSON document. To accept several values, wrap them in one request record.

### Optional vs required

- A non-nullable simple parameter (`int page`) is **required**: if it's missing, you get an automatic `400`.
- Make it optional with `?` (`int? page`) or a default value (`int page = 1`).
- If the text can't be converted (`?page=abc`), that's a **binding error**: an automatic `400` before your code runs.

## [AsParameters]: group the inputs

Endpoints with many query parameters get long. Gather them into a record:

```csharp
public record EventQuery(int Page = 1, int PageSize = 10, string? City = null);

app.MapGet("/events", ([AsParameters] EventQuery q) => new { q.Page, q.PageSize, q.City });
// GET /events?page=2&city=Boston → {"page":2,"pageSize":10,"city":"Boston"}
```

Each property binds exactly as if it were its own parameter.

## Validation

**Binding** answers "can I turn this request into C# values?". **Validation** answers "are these values acceptable?". A missing title binds fine (as `null`); it's validation that should reject it.

### Turning it on

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddProblemDetails();   // standard JSON error bodies
builder.Services.AddValidation();       // validate endpoint parameters automatically (.NET 10+)
var app = builder.Build();
```

Then add **data annotations** to your request types:

```csharp
using System.ComponentModel.DataAnnotations;

public record RegistrationRequest(
    [Required, StringLength(80, MinimumLength = 2)] string Name,
    [Required, EmailAddress] string Email,
    [Range(1, 10)] int Tickets,
    [Url] string? Website);

app.MapPost("/registrations", (RegistrationRequest r) => TypedResults.Created("/registrations/1", r));
```

Invalid input never reaches your handler. The client gets a `400` with every problem listed:

```json
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.1",
  "title": "One or more validation errors occurred.",
  "status": 400,
  "errors": {
    "Name": ["The field Name must be a string with a minimum length of 2 and a maximum length of 80."],
    "Email": ["The Email field is not a valid e-mail address."],
    "Tickets": ["The field Tickets must be between 1 and 10."]
  }
}
```

### The common attributes

| Attribute | Checks |
|---|---|
| `[Required]` | present and not null (and, for strings, not empty) |
| `[StringLength(max, MinimumLength = n)]` | string length range |
| `[MinLength]`, `[MaxLength]` | string or collection length |
| `[Range(min, max)]` | number (or date) range |
| `[EmailAddress]`, `[Url]`, `[Phone]` | basic format checks |
| `[RegularExpression(pattern)]` | matches a pattern |
| `[Compare(nameof(Other))]` | equals another property (password confirmation) |
| `[AllowedValues(...)]`, `[DeniedValues(...)]` | in / not in a fixed set |

Attributes also work on query parameters and `[AsParameters]` records:

```csharp
public record EventQuery([Range(1, 1000)] int Page = 1, [Range(1, 50)] int PageSize = 10, string? City = null);
app.MapGet("/ranged", ([Range(1, 10)] int n) => n);   // ?n=50 → 400
```

> [!PITFALL]
> `[EmailAddress]` only checks for something shaped like `a@b`. It doesn't prove the address exists. Real sign-up flows confirm emails by sending a link.

### Rules that involve several properties: IValidatableObject

```csharp
public record RegistrationRequest(
    [Required, StringLength(80, MinimumLength = 2)] string Name,
    [Required, EmailAddress] string Email,
    [Range(1, 10)] int Tickets) : IValidatableObject
{
    public IEnumerable<ValidationResult> Validate(ValidationContext context)
    {
        if (Email.EndsWith("@example.invalid", StringComparison.OrdinalIgnoreCase))
            yield return new ValidationResult("Disposable email domains aren't allowed.", [nameof(Email)]);
    }
}
```

`Validate` runs **after** all the attribute checks pass, so inside it you can rely on `Email` being present. If any attribute fails, the client gets those errors first, and the custom rule runs on the next attempt.

### Business rules belong in the endpoint (or a service)

Some rules need data: "is the event full?", "is this email already registered?". Data annotations can't know that. Check them in the handler and return the right problem:

```csharp
if (store.Find(id) is not Event ev)
    return Results.Problem(statusCode: 404, title: "Event not found", detail: $"There's no event with id {id}.");

if (alreadyRegistered)
    return Results.Problem(statusCode: 409, title: "Already registered");

if (request.Tickets > seatsLeft)
    return Results.ValidationProblem(new Dictionary<string, string[]>
    {
        [nameof(request.Tickets)] = [$"Only {seatsLeft} seat(s) left."]
    });
```

| Situation | Status | Helper |
|---|---|---|
| a field's value is wrong | `400` | automatic, or `Results.ValidationProblem(errors)` |
| the thing doesn't exist | `404` | `Results.Problem(statusCode: 404, ...)` |
| conflicts with current state (duplicate, already done) | `409` | `Results.Problem(statusCode: 409, ...)` |

## ProblemDetails

`AddProblemDetails()` makes every error response use the same JSON shape, **ProblemDetails** (RFC 9457): `type`, `title`, `status`, `detail`, plus `errors` for validation and a `traceId` for finding the request in your logs. Clients can then handle every error the same way. Module A6 builds on this for exceptions.

> [!PITFALL]
> In **Development**, binding failures include the exception and stack trace in the response, which helps you debug. In **Production** they don't. Never turn on detailed errors in production: stack traces tell attackers about your internals.

> [!HINT]
> **Validate at the edge.** Every value from outside (body, query, headers, route) is untrusted until validated. Check it once, at the API boundary, and the rest of your code can assume clean data. This is the same principle as the Sentinel track's log parser.

## Practice

**1.** Make the A2 Books API reject a book with a missing or empty title, a missing author, or a year before 1450 or in the future.

:::hint
`[Range]` needs constants, so "not in the future" can't be an attribute. Use `IValidatableObject` and compare with `DateTime.UtcNow.Year`.
:::

:::solution
```csharp
using System.ComponentModel.DataAnnotations;

public record CreateBookRequest(
    [Required, StringLength(200)] string Title,
    [Required, StringLength(100)] string Author,
    [Range(1450, 9999)] int Year) : IValidatableObject
{
    public IEnumerable<ValidationResult> Validate(ValidationContext context)
    {
        if (Year > DateTime.UtcNow.Year)
            yield return new ValidationResult("Year can't be in the future.", [nameof(Year)]);
    }
}
```
And in `Program.cs`: `builder.Services.AddProblemDetails();` and `builder.Services.AddValidation();`. Put the `using System.ComponentModel.DataAnnotations;` line at the **top** of `Books.cs`, above every other declaration, or the compiler reports CS1529.
:::

**2.** Which status code, and why? (a) `?pageSize=abc`; (b) `?pageSize=500` with `[Range(1, 50)]`; (c) registering for event 99, which doesn't exist; (d) registering the same email twice.

:::answer
(a) `400`, a binding error (can't convert); (b) `400`, a validation error; (c) `404`, the resource doesn't exist; (d) `409 Conflict`, the request is valid but conflicts with existing state.
:::

**3.** Add `GET /search` that takes `q` (required, 2–50 characters) and `limit` (optional, 1–100, default 20) using `[AsParameters]`.

:::solution
```csharp
public record SearchQuery([Required, StringLength(50, MinimumLength = 2)] string Q, [Range(1, 100)] int Limit = 20);

app.MapGet("/search", ([AsParameters] SearchQuery query) => new { query.Q, query.Limit });
```
:::

## Project: Event registration API

> [!PROJECT]
> An API for a small events company.
> - `GET /events?page=&pageSize=&city=` → paged events (page 1–1000, pageSize 1–50, optional city filter, sorted by date), returned as `{ page, pageSize, total, items }`
> - `POST /events/{id}/registrations` with `{ name, email, tickets }`
>   - name 2–80 characters, a valid email, tickets 1–10 (attributes)
>   - disposable domain `@example.invalid` rejected (`IValidatableObject`)
>   - unknown event → `404` problem; the same email twice for one event → `409` problem; more tickets than seats left → `400` validation problem on `Tickets`
>   - success → `201` with a `Location` header
>
> Use `AddProblemDetails()` and `AddValidation()`. Because many requests can register at once, make the "check seats, then add" step safe with a `lock`.

:::hint
Seats left: `ev.Capacity - ev.Registrations.Sum(r => r.Tickets)`. Paging: `.Skip((page - 1) * pageSize).Take(pageSize)`.
:::

:::hint
Two requests could both see "1 seat left" and both register. Wrap the check-and-add in `lock (ev.Registrations) { ... }` so only one request at a time can do it for a given event.
:::

:::solution Project solution
```csharp
using System.ComponentModel.DataAnnotations;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddProblemDetails();
builder.Services.AddValidation();
builder.Services.AddSingleton<EventStore>();
var app = builder.Build();

var events = app.MapGroup("/events");

events.MapGet("/", ([AsParameters] EventQuery q, EventStore store) =>
{
    var matches = store.Events
        .Where(e => q.City is null || e.City.Equals(q.City, StringComparison.OrdinalIgnoreCase))
        .OrderBy(e => e.Date)
        .ToList();
    return new
    {
        q.Page,
        q.PageSize,
        Total = matches.Count,
        Items = matches.Skip((q.Page - 1) * q.PageSize).Take(q.PageSize)
    };
});

events.MapPost("/{id:int}/registrations", (int id, RegistrationRequest request, EventStore store) =>
{
    if (store.Find(id) is not Event ev)
        return Results.Problem(statusCode: 404, title: "Event not found", detail: $"There's no event with id {id}.");

    lock (ev.Registrations)   // check-then-add must not interleave with another request
    {
        if (ev.Registrations.Any(r => r.Email.Equals(request.Email, StringComparison.OrdinalIgnoreCase)))
            return Results.Problem(statusCode: 409, title: "Already registered",
                detail: $"{request.Email} is already registered for {ev.Name}.");

        int seatsLeft = ev.Capacity - ev.Registrations.Sum(r => r.Tickets);
        if (request.Tickets > seatsLeft)
            return Results.ValidationProblem(new Dictionary<string, string[]>
            {
                [nameof(request.Tickets)] = [$"Only {seatsLeft} seat(s) left."]
            });

        var registration = new Registration(ev.Registrations.Count + 1, request.Name, request.Email, request.Tickets);
        ev.Registrations.Add(registration);
        return Results.Created($"/events/{id}/registrations/{registration.Id}", registration);
    }
});

app.Run();

public record EventQuery([Range(1, 1000)] int Page = 1, [Range(1, 50)] int PageSize = 10, string? City = null);

public record RegistrationRequest(
    [Required, StringLength(80, MinimumLength = 2)] string Name,
    [Required, EmailAddress] string Email,
    [Range(1, 10)] int Tickets) : IValidatableObject
{
    public IEnumerable<ValidationResult> Validate(ValidationContext context)
    {
        if (Email.EndsWith("@example.invalid", StringComparison.OrdinalIgnoreCase))
            yield return new ValidationResult("Disposable email domains aren't allowed.", [nameof(Email)]);
    }
}

public record Registration(int Id, string Name, string Email, int Tickets);

public class Event(int id, string name, string city, DateOnly date, int capacity)
{
    public int Id { get; } = id;
    public string Name { get; } = name;
    public string City { get; } = city;
    public DateOnly Date { get; } = date;
    public int Capacity { get; } = capacity;
    public List<Registration> Registrations { get; } = [];
}

public class EventStore
{
    public List<Event> Events { get; } =
    [
        new(1, "C# Meetup", "Boston", new DateOnly(2027, 1, 14), capacity: 3),
        new(2, "JavaScript Night", "Austin", new DateOnly(2027, 1, 21), capacity: 50),
        new(3, "Cloud Day", "Boston", new DateOnly(2027, 2, 2), capacity: 200),
    ];

    public Event? Find(int id) => Events.FirstOrDefault(e => e.Id == id);
}
```

Test sequence and expected results (event 1 has 3 seats):

```text
GET  /events?city=boston&pageSize=1                               → 200, total 2, one item
GET  /events?pageSize=99                                          → 400, errors.PageSize
POST /events/1/registrations  {"name":"Ada","email":"ada@example.com","tickets":2}   → 201
POST /events/1/registrations  {"name":"Ada","email":"ADA@example.com","tickets":1}   → 409 Already registered
POST /events/1/registrations  {"name":"Grace","email":"grace@example.com","tickets":2} → 400 "Only 1 seat(s) left."
POST /events/9/registrations  {...}                                → 404 Event not found
POST /events/2/registrations  {"name":"G","email":"bad","tickets":0} → 400 with Name, Email and Tickets errors
POST /events/2/registrations  {"name":"Linus","email":"l@example.invalid","tickets":1} → 400 disposable domain
```

Returning the stored `Event` objects in `items` also exposes every registration's email. A real API would return an `EventSummary` record instead. That's the same request/response separation as A2, applied to responses.
:::

> [!CHALLENGE]
> Return an `EventSummary(Id, Name, City, Date, SeatsLeft)` from the list endpoint instead of the full `Event`, so registrations (and their emails) are never exposed.

## Quick reference

| Task | Code |
|---|---|
| explicit sources | `[FromRoute]`, `[FromQuery(Name="q")]`, `[FromHeader(Name="X-Id")]`, `[FromBody]`, `[FromServices]` |
| query array | `int[] tags` → `?tags=1&tags=2` |
| optional query | `int? page` or `int page = 1` |
| group parameters | `([AsParameters] MyQuery q)` |
| enable validation | `builder.Services.AddValidation();` |
| standard errors | `builder.Services.AddProblemDetails();` |
| field rules | `[Required]`, `[StringLength]`, `[Range]`, `[EmailAddress]`, `[RegularExpression]` |
| cross-field rules | `IValidatableObject.Validate` |
| 400 with field errors | `Results.ValidationProblem(dict)` |
| 404 / 409 problem | `Results.Problem(statusCode: 404, title: ..., detail: ...)` |

## Self-check

**Q1.** What's the difference between a binding error and a validation error?

:::answer
A binding error means the request couldn't be turned into C# values at all (malformed JSON, `?page=abc` for an `int`). A validation error means it could, but the values break a rule (`pageSize=500`, an empty name). Both give `400`.
:::

**Q2.** Why can't `[Range]` express "year not in the future", and what do you use instead?

:::answer
Attribute arguments must be compile-time constants, and the current year changes. Use `IValidatableObject` (or a check in the endpoint) comparing with `DateTime.UtcNow.Year`.
:::

**Q3.** Where should "is the event full?" be checked, and what status fits?

:::answer
In the endpoint or a service, because it needs the current data. If the request asks for more seats than are left, return a `400` validation problem on `Tickets` (or a `409` if the event is completely full; either is defensible, as long as the API is consistent).
:::

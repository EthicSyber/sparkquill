---
title: "A6: Error handling and ProblemDetails"
group: "Part 1: The web and APIs"
summary: Exceptions in web apps, the developer exception page, UseExceptionHandler, IExceptionHandler, ProblemDetails (RFC 9457), status code pages, and mapping domain errors.
decks: [http-status-codes]
---
## What you'll learn

- What happens when an endpoint throws, in development and in production
- `AddProblemDetails` for one consistent error format (RFC 9457)
- `UseExceptionHandler` and `IExceptionHandler` to turn domain exceptions into the right status codes
- `UseStatusCodePages` for errors that never threw (404 from routing, 405)
- Validation errors as `ValidationProblem`
- Result types for *expected* failures, exceptions for *unexpected* ones
- Never leaking stack traces, SQL or secrets

## When an endpoint throws

```csharp
app.MapGet("/boom", () => { throw new InvalidOperationException("Database password is hunter2"); });
```

- In **Development**, ASP.NET Core shows the *developer exception page*: the exception, stack trace, headers and route. Great for you, a disaster on the internet.
- In **Production**, with no error handling configured, the client gets a bare `500` with an empty body, and the log gets the exception.

Neither tells an API client anything useful. We want every error, expected or not, to come back as the same kind of JSON, with the right status code and no internals.

## ProblemDetails: one error format

**RFC 9457** ("Problem Details for HTTP APIs") defines a standard JSON error body with the media type `application/problem+json`:

```json
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "detail": "Order 42 does not exist.",
  "instance": "GET /orders/42",
  "traceId": "00-8c1f…-01"
}
```

| Field | Meaning |
|---|---|
| `type` | a URI identifying the kind of problem |
| `title` | short, human-readable summary, the same for every occurrence of this type |
| `status` | the HTTP status code |
| `detail` | what went wrong *this time* |
| `instance` | which request it was |
| extensions | anything extra: `traceId`, `errors`, `orderId`… |

One line turns it on for the whole app:

```csharp
builder.Services.AddProblemDetails();
```

After that, `Results.Problem(...)`, `Results.ValidationProblem(...)`, the exception handler and the status code pages all produce this shape. You can add fields to every problem in one place:

```csharp
builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = ctx =>
    {
        ctx.ProblemDetails.Instance = $"{ctx.HttpContext.Request.Method} {ctx.HttpContext.Request.Path}";
        ctx.ProblemDetails.Extensions["traceId"] = ctx.HttpContext.TraceIdentifier;
    });
```

## The exception handler

```csharp
var app = builder.Build();

app.UseExceptionHandler();        // catches anything thrown later in the pipeline
app.UseStatusCodePages();         // gives bodies to bare 404/405/… responses
```

`UseExceptionHandler` must come **first** (A5: middleware order), so it wraps everything after it. With `AddProblemDetails` registered, an unhandled exception becomes:

```json
{ "type": "https://tools.ietf.org/html/rfc9110#section-15.6.1", "title": "An error occurred while processing your request.", "status": 500, "traceId": "…" }
```

No message, no stack trace. The exception is still logged in full on the server, with the same trace id, so you can find it.

> [!WARNING]
> Exception messages often contain things you'd never show a stranger: SQL, file paths, connection strings, other users' data. Never copy `exception.Message` into a 500 response. For your own domain exceptions, whose messages you wrote for clients, it's fine.

## Mapping domain exceptions with `IExceptionHandler`

Business code often signals failures with its own exceptions: an order that doesn't exist, a conflict, a rule broken. An `IExceptionHandler` (.NET 8+) maps each to the right status:

```csharp
public sealed class DomainExceptionHandler(IProblemDetailsService problems) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext http, Exception exception, CancellationToken ct)
    {
        (int status, string title)? mapped = exception switch
        {
            NotFoundException => (StatusCodes.Status404NotFound, "Not found"),
            ConflictException => (StatusCodes.Status409Conflict, "Conflict"),
            BusinessRuleException => (StatusCodes.Status422UnprocessableEntity, "Business rule violated"),
            _ => null,
        };
        if (mapped is null) return false;          // not ours: let the default 500 handling run

        http.Response.StatusCode = mapped.Value.status;
        return await problems.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = http,
            Exception = exception,
            ProblemDetails = { Status = mapped.Value.status, Title = mapped.Value.title, Detail = exception.Message },
        });
    }
}

builder.Services.AddExceptionHandler<DomainExceptionHandler>();
```

Several handlers can be registered; they run in order until one returns `true`.

> [!HINT]
> Give your domain exceptions a common base class (`DomainException`), like SparkQuill's own `SparkQuillError`. One `catch`/`case` then covers the whole family, and anything else is, by definition, a bug that deserves a 500.

## Validation errors

Input that fails validation isn't exceptional: it's a client mistake. Return `400` with every problem listed, using `ValidationProblem`:

```csharp
app.MapPost("/orders", (CreateOrder request) =>
{
    var errors = new Dictionary<string, string[]>();
    if (string.IsNullOrWhiteSpace(request.Customer)) errors["customer"] = ["Customer is required."];
    if (request.Quantity is < 1 or > 100) errors["quantity"] = ["Quantity must be between 1 and 100."];
    if (errors.Count > 0) return Results.ValidationProblem(errors);
    // ...
});
```

```json
{ "title": "One or more validation errors occurred.", "status": 400,
  "errors": { "quantity": ["Quantity must be between 1 and 100."] } }
```

(.NET 10's built-in validation, `builder.Services.AddValidation()` with data annotations, produces the same shape automatically; A3 covered it.) Malformed JSON is rejected by the framework itself with a `400` before your code runs.

## Exceptions or results?

Exceptions are for the **unexpected**: a bug, the database is down, a file vanished. They're slow-ish, they skip code, and they're easy to forget to handle. For failures that are a normal part of the business ("that order is already shipped"), many teams return a **result** instead:

```csharp
public abstract record Outcome<T>
{
    public sealed record Ok(T Value) : Outcome<T>;
    public sealed record Failed(int Status, string Title, string Detail) : Outcome<T>;
}

IResult ToHttp<T>(Outcome<T> outcome) => outcome switch
{
    Outcome<T>.Ok ok => Results.Ok(ok.Value),
    Outcome<T>.Failed f => Results.Problem(statusCode: f.Status, title: f.Title, detail: f.Detail),
    _ => throw new UnreachableException(),
};
```

The compiler now reminds every caller that failure is possible. With C# 15 you can write the same thing as a union, `union Outcome<T>(Ok<T>, Failed)`, and get exhaustive `switch` checking (see [unions and closed hierarchies](/reference/unions-and-closed-hierarchies)). Both styles are fine; pick one per project and be consistent. The project uses exceptions so you can see the handler at work.

## Status code pages

Some errors never throw: a URL that matches no route gives a bare `404`, and the wrong HTTP method a `405`, both with empty bodies. `UseStatusCodePages()` fills them in with ProblemDetails too, so clients always get JSON.

## Practice

**1.** Write the endpoint `GET /divide?a=10&b=0` so that division by zero returns a `400` problem, not a `500`.

:::solution
```csharp
app.MapGet("/divide", (int a, int b) =>
    b == 0
        ? Results.Problem(statusCode: 400, title: "Bad input", detail: "b must not be zero.")
        : Results.Ok(new { result = a / b }));
```
Checking first is better than catching `DivideByZeroException`: the failure is expected, so it isn't exceptional.
:::

**2.** Which status code fits each case? (a) `GET /orders/999` when there's no order 999; (b) creating an account with an email that's taken; (c) shipping an order that's been cancelled; (d) JSON with a negative quantity; (e) the database is unreachable.

:::answer
(a) `404 Not Found`. (b) `409 Conflict`. (c) `409 Conflict` or `422 Unprocessable Content`: the request is valid, but the resource's state doesn't allow it; pick one and use it consistently. (d) `400 Bad Request` with validation errors. (e) `503 Service Unavailable` (or `500`), with no internal details.
:::

## Project: Order API

> [!PROJECT]
> Build an Order API with in-memory storage:
> 1. `POST /orders` creates an order (customer, product, quantity); validation failures return `400` with an `errors` dictionary.
> 2. `GET /orders/{id}` returns the order, or `404` via a `NotFoundException`.
> 3. `POST /orders/{id}/ship` and `POST /orders/{id}/cancel` change the status. Shipping a cancelled order, or cancelling a shipped one, throws a `ConflictException` → `409`. Ordering more than 10 of a product marked "limited" throws a `BusinessRuleException` → `422`.
> 4. Every problem includes `traceId` and `instance`.
> 5. `GET /boom` throws an `InvalidOperationException` containing a fake secret; the response must be a generic `500` that doesn't include it.
> 6. Unknown routes return a ProblemDetails `404`.

:::hint
Keep the domain rules inside an `OrderService` class that throws the domain exceptions. The endpoints then become one-liners, and the exception handler does all the mapping.
:::

:::solution Project solution
```csharp
using Microsoft.AspNetCore.Diagnostics;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = ctx =>
    {
        ctx.ProblemDetails.Instance = $"{ctx.HttpContext.Request.Method} {ctx.HttpContext.Request.Path}";
        ctx.ProblemDetails.Extensions["traceId"] = ctx.HttpContext.TraceIdentifier;
    });
builder.Services.AddExceptionHandler<DomainExceptionHandler>();
builder.Services.AddSingleton<OrderService>();

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();

var orders = app.MapGroup("/orders");

orders.MapPost("/", (CreateOrder request, OrderService service) =>
{
    var errors = request.Validate();
    if (errors.Count > 0) return Results.ValidationProblem(errors);
    var order = service.Create(request);
    return Results.Created($"/orders/{order.Id}", order);
});

orders.MapGet("/{id:int}", (int id, OrderService service) => service.Get(id));
orders.MapPost("/{id:int}/ship", (int id, OrderService service) => service.Ship(id));
orders.MapPost("/{id:int}/cancel", (int id, OrderService service) => service.Cancel(id));

app.MapGet("/boom", string () => throw new InvalidOperationException("Connection string: Password=hunter2"));

app.Run();
```

```csharp
using System.Text.Json.Serialization;

[JsonConverter(typeof(JsonStringEnumConverter<OrderStatus>))]   // "Shipped", not 1
public enum OrderStatus { Placed, Shipped, Cancelled }

public sealed record Order(int Id, string Customer, string Product, int Quantity, OrderStatus Status);

public sealed record CreateOrder(string? Customer, string? Product, int Quantity)
{
    public Dictionary<string, string[]> Validate()
    {
        var errors = new Dictionary<string, string[]>();
        if (string.IsNullOrWhiteSpace(Customer)) errors["customer"] = ["Customer is required."];
        if (string.IsNullOrWhiteSpace(Product)) errors["product"] = ["Product is required."];
        if (Quantity is < 1 or > 100) errors["quantity"] = ["Quantity must be between 1 and 100."];
        return errors;
    }
}

public abstract class DomainException(string message) : Exception(message);
public sealed class NotFoundException(string message) : DomainException(message);
public sealed class ConflictException(string message) : DomainException(message);
public sealed class BusinessRuleException(string message) : DomainException(message);

public sealed class OrderService
{
    private static readonly HashSet<string> Limited = new(StringComparer.OrdinalIgnoreCase) { "Console", "GPU" };
    private readonly Lock _gate = new();
    private readonly Dictionary<int, Order> _orders = [];
    private int _nextId;

    public Order Create(CreateOrder r)
    {
        if (Limited.Contains(r.Product!) && r.Quantity > 10)
            throw new BusinessRuleException($"{r.Product} is limited to 10 per order.");
        lock (_gate)
        {
            var order = new Order(++_nextId, r.Customer!.Trim(), r.Product!.Trim(), r.Quantity, OrderStatus.Placed);
            _orders[order.Id] = order;
            return order;
        }
    }

    public Order Get(int id)
    {
        lock (_gate)
            return _orders.TryGetValue(id, out var order) ? order : throw new NotFoundException($"Order {id} does not exist.");
    }

    public Order Ship(int id) => Transition(id, OrderStatus.Shipped, from: OrderStatus.Placed);

    public Order Cancel(int id) => Transition(id, OrderStatus.Cancelled, from: OrderStatus.Placed);

    private Order Transition(int id, OrderStatus to, OrderStatus from)
    {
        lock (_gate)
        {
            var order = Get(id);
            if (order.Status == to) return order;                      // repeating is harmless
            if (order.Status != from)
                throw new ConflictException($"Order {id} is {order.Status.ToString().ToLowerInvariant()} and can't be {to.ToString().ToLowerInvariant()}.");
            return _orders[id] = order with { Status = to };
        }
    }
}
```

```csharp
using Microsoft.AspNetCore.Diagnostics;

public sealed class DomainExceptionHandler(IProblemDetailsService problems, ILogger<DomainExceptionHandler> log) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext http, Exception exception, CancellationToken ct)
    {
        (int Status, string Title)? mapped = exception switch
        {
            NotFoundException => (StatusCodes.Status404NotFound, "Not found"),
            ConflictException => (StatusCodes.Status409Conflict, "Conflict"),
            BusinessRuleException => (StatusCodes.Status422UnprocessableEntity, "Business rule violated"),
            _ => null,
        };
        if (mapped is null) return false;

        log.LogInformation("Domain error {Status}: {Message}", mapped.Value.Status, exception.Message);
        http.Response.StatusCode = mapped.Value.Status;
        return await problems.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = http,
            Exception = exception,
            ProblemDetails = { Status = mapped.Value.Status, Title = mapped.Value.Title, Detail = exception.Message },
        });
    }
}
```

Try it:

```bash
curl -s -X POST localhost:5000/orders -H 'Content-Type: application/json' -d '{"customer":"Ada","product":"Desk","quantity":2}'
curl -s -X POST localhost:5000/orders -H 'Content-Type: application/json' -d '{"customer":"","product":"GPU","quantity":0}'
curl -s -X POST localhost:5000/orders -H 'Content-Type: application/json' -d '{"customer":"Ken","product":"GPU","quantity":11}'
curl -s -X POST localhost:5000/orders/1/cancel
curl -s -X POST localhost:5000/orders/1/ship
curl -s localhost:5000/orders/42
curl -s localhost:5000/boom
curl -s -i localhost:5000/nope
```

What comes back:

```text
{"id":1,"customer":"Ada","product":"Desk","quantity":2,"status":"Placed"}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"instance":"POST /orders","errors":{"customer":["Customer is required."],"quantity":["Quantity must be between 1 and 100."]},"traceId":"0HNQUVFIV952V:00000001"}
{"type":"https://tools.ietf.org/html/rfc4918#section-11.2","title":"Business rule violated","status":422,"detail":"GPU is limited to 10 per order.","instance":"POST /orders","traceId":"0HNQUVFIV9530:00000001"}
{"id":1,"customer":"Ada","product":"Desk","quantity":2,"status":"Cancelled"}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.10","title":"Conflict","status":409,"detail":"Order 1 is cancelled and can't be shipped.","instance":"POST /orders/1/ship","traceId":"0HNQUVFIV9532:00000001"}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.5","title":"Not found","status":404,"detail":"Order 42 does not exist.","instance":"GET /orders/42","traceId":"0HNQUVFIV9533:00000001"}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.6.1","title":"An error occurred while processing your request.","status":500,"instance":"GET /boom","traceId":"0HNQUVFIV9534:00000001"}
HTTP/1.1 404 Not Found
Content-Type: application/problem+json

{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.5","title":"Not Found","status":404,"instance":"GET /nope","traceId":"0HNQUVFIV9535:00000001"}
```

The `/boom` response says nothing about the connection string, but the server log has the full exception with the same trace id.
:::

> [!CHALLENGE]
> Replace the exceptions with an `Outcome<T>` result type (or a C# 15 union) and a single `ToHttp` helper. Compare: which version makes it harder to forget a failure case?

## Quick reference

| You want | Write |
|---|---|
| ProblemDetails everywhere | `builder.Services.AddProblemDetails();` |
| Catch unhandled exceptions | `app.UseExceptionHandler();` (first in the pipeline) |
| Bodies for bare 404/405 | `app.UseStatusCodePages();` |
| Map your exceptions | `class X : IExceptionHandler` + `AddExceptionHandler<X>()` |
| Return an error yourself | `Results.Problem(statusCode: 409, title: "…", detail: "…")` |
| Validation errors | `Results.ValidationProblem(errorsDictionary)` |
| Add fields to every problem | `options.CustomizeProblemDetails = ctx => …` |

## Self-check

**Q1.** Why must `UseExceptionHandler` come before other middleware?

:::answer
Middleware only catches exceptions thrown by the parts of the pipeline it wraps, which are the ones registered after it. Put it first and it covers everything.
:::

**Q2.** What does `IExceptionHandler.TryHandleAsync` returning `false` mean?

:::answer
"Not mine": the next registered handler gets a try, and if none handles it, the default handling produces a generic 500 ProblemDetails.
:::

**Q3.** Why shouldn't an API return `exception.Message` for unexpected errors?

:::answer
Unexpected exceptions can carry internal details (SQL, file paths, secrets, other users' data). Return a generic message with a trace id, and log the full exception on the server where only you can read it.
:::

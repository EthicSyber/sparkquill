---
title: "M27: Web APIs with ASP.NET Core"
group: "Part 5: Building apps"
summary: Minimal APIs, routing and route groups, binding, TypedResults, problem details, exception handlers, middleware, OpenAPI and .http files.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- What a web API is: resources, HTTP methods, status codes and JSON
- Minimal APIs in ASP.NET Core: `MapGet`, `MapPost` and the rest, route parameters and constraints, and route groups
- How a request's parts bind to your handler's parameters
- `TypedResults`, and answering with the right status code
- Errors as **problem details**, from one exception handler
- Middleware: what it is, why order matters, and writing your own
- Describing the API with OpenAPI, and trying it with a `.http` file

Step 3 of the Expense Tracker: a REST API over the same Core library, so any program (a web page in M29, a phone app, a script) can add, change and summarise expenses over HTTP.

## What a web API is

A **web API** is a program that answers HTTP requests with data instead of web pages. A client sends a **method** and a **path**, perhaps with a JSON body; the server answers with a **status code** and, usually, JSON.

A **REST**-style API names *things* in its paths, and uses the method to say what to do with them:

| Request | Means | Success |
|---|---|---|
| `GET /api/expenses` | list expenses (filters in the query string) | 200 OK, a JSON array |
| `GET /api/expenses/5` | one expense | 200 OK, or 404 Not Found |
| `POST /api/expenses` | add one (JSON body) | 201 Created, with a `Location` header |
| `PUT /api/expenses/5` | replace one (JSON body) | 200 OK, or 404 |
| `DELETE /api/expenses/5` | delete one | 204 No Content, or 404 |
| `GET /api/summary/2026/12` | December 2026's totals | 200 OK |

Status codes are grouped by their first digit: **2xx** worked, **4xx** the client got something wrong (bad input, unknown id), **5xx** the server failed. A good API is strict about this, because clients make decisions from the code, not the text.

## The API project

ASP.NET Core is .NET's web framework, and its project template `web` is the smallest web app:

```bash
dotnet new web -n ExpenseTracker.Api -o src/ExpenseTracker.Api
dotnet sln add src/ExpenseTracker.Api
dotnet reference add src/ExpenseTracker.Core --project src/ExpenseTracker.Api
```

Its project file uses the **Web SDK** (`Microsoft.NET.Sdk.Web`), which brings ASP.NET Core with it; there's no package to add for the framework itself. One package adds the OpenAPI description, later in this module:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
  </ItemGroup>

</Project>
```

`Properties/launchSettings.json` tells `dotnet run` which address to listen on and which environment to use. The template picks a random port; this project fixes it at 5080 so the examples match:

```json
{
  "$schema": "https://json.schemastore.org/launchsettings.json",
  "profiles": {
    "http": {
      "commandName": "Project",
      "dotnetRunMessages": true,
      "launchBrowser": false,
      "applicationUrl": "http://localhost:5080",
      "environmentVariables": {
        "ASPNETCORE_ENVIRONMENT": "Development"
      }
    }
  }
}
```

The settings files work exactly as in M26. In Development, the API keeps its data in memory and seeds the sample data, so every restart begins with the same twelve expenses:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "ExpenseTracker": {
    "Storage": "JsonFile",
    "SeedSampleData": true
  }
}
```

```json
{
  "ExpenseTracker": {
    "Storage": "Memory"
  }
}
```

## Program.cs

`WebApplication.CreateBuilder` is the generic host from M26, with a web server (**Kestrel**) added. Everything you learned there still applies: the same configuration sources, the same logging, the same `Services`. `AddExpenseTracker` is the very same line the CLI uses.

```csharp
// src/ExpenseTracker.Api/Program.cs
using ExpenseTracker.Api;
using ExpenseTracker.Api.Practice;
using ExpenseTracker.Core;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddExpenseTracker(builder.Configuration);
builder.Services.AddProblemDetails();                                  // errors as RFC 9457 problem details
builder.Services.AddExceptionHandler<ExpenseTrackerExceptionHandler>(); // our exceptions -> 400 / 404
builder.Services.AddOpenApi();                                         // describes the API at /openapi/v1.json

var app = builder.Build();

app.UseRequestLog();         // our own middleware, first, so it sees every request's final status code
app.UseExceptionHandler();   // catches exceptions from everything after it
app.UseStatusCodePages();    // gives bodiless errors (like a 404 for an unknown URL) a problem-details body
app.UseServerTiming();       // practice 2

if (app.Environment.IsDevelopment())
    app.MapOpenApi();

app.MapExpenseEndpoints();
app.MapPracticeEndpoints();  // practice 1

app.Run();
```

The file has two halves. Before `Build()`, you register services. After it, you set up the **pipeline**: the middleware every request passes through, then the **endpoints** that answer. The practice lines are this module's exercises.

```text
$ dotnet run --project src/ExpenseTracker.Api
Using launch settings from src/ExpenseTracker.Api/Properties/launchSettings.json...
info: Microsoft.Hosting.Lifetime[14]
      Now listening on: http://localhost:5080
info: Microsoft.Hosting.Lifetime[0]
      Application started. Press Ctrl+C to shut down.
info: Microsoft.Hosting.Lifetime[0]
      Hosting environment: Development
info: Microsoft.Hosting.Lifetime[0]
      Content root path: /Users/you/code/ExpenseTracker/src/ExpenseTracker.Api
```

## Endpoints

An **endpoint** is a method and a route template, plus a **handler**: a method that runs when a request matches. Minimal APIs map them with `MapGet`, `MapPost`, `MapPut` and `MapDelete`. Here are all of the Expense Tracker's:

```csharp
// src/ExpenseTracker.Api/ExpenseEndpoints.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ExpenseTracker.Api;

/// <summary>Query-string filters for GET /api/expenses. Every one is optional.</summary>
public record ExpenseQuery(DateOnly? From, DateOnly? To, int? CategoryId);

public static class ExpenseEndpoints
{
    public static void MapExpenseEndpoints(this IEndpointRouteBuilder app)
    {
        RouteGroupBuilder api = app.MapGroup("/api");

        api.MapGet("/categories", GetCategories).WithTags("Categories");

        RouteGroupBuilder expenses = api.MapGroup("/expenses").WithTags("Expenses");
        expenses.MapGet("/", ListExpenses);
        expenses.MapGet("/{id:int}", GetExpense).WithName("GetExpense")
            .ProducesProblem(StatusCodes.Status404NotFound);
        expenses.MapPost("/", AddExpense)
            .ProducesValidationProblem();
        expenses.MapPut("/{id:int}", UpdateExpense)
            .ProducesValidationProblem()
            .ProducesProblem(StatusCodes.Status404NotFound);
        expenses.MapDelete("/{id:int}", DeleteExpense)
            .ProducesProblem(StatusCodes.Status404NotFound);

        api.MapGet("/summary/{year:int}/{month:int:range(1,12)}", GetSummary).WithTags("Summary");
    }

    static async Task<Ok<IReadOnlyList<Category>>> GetCategories(ExpenseService service, CancellationToken ct) =>
        TypedResults.Ok(await service.CategoriesAsync(ct));

    static async Task<Ok<IReadOnlyList<Expense>>> ListExpenses(
        [AsParameters] ExpenseQuery query, ExpenseService service, CancellationToken ct) =>
        TypedResults.Ok(await service.ListAsync(new ExpenseFilter(query.From, query.To, query.CategoryId), ct));

    // A missing id throws NotFoundException; the exception handler turns it into a 404.
    // The return type only names the success, so .ProducesProblem(404) above tells OpenAPI about the failure.
    static async Task<Ok<Expense>> GetExpense(int id, ExpenseService service, CancellationToken ct) =>
        TypedResults.Ok(await service.GetAsync(id, ct));

    static async Task<CreatedAtRoute<Expense>> AddExpense(ExpenseInput input, ExpenseService service, CancellationToken ct)
    {
        Expense added = await service.AddAsync(input, ct);
        return TypedResults.CreatedAtRoute(added, "GetExpense", new { id = added.Id });
    }

    static async Task<Ok<Expense>> UpdateExpense(int id, ExpenseInput input, ExpenseService service, CancellationToken ct) =>
        TypedResults.Ok(await service.UpdateAsync(id, input, ct));

    static async Task<NoContent> DeleteExpense(int id, ExpenseService service, CancellationToken ct)
    {
        await service.DeleteAsync(id, ct);
        return TypedResults.NoContent();
    }

    static async Task<Ok<MonthSummary>> GetSummary(int year, int month, ExpenseService service, CancellationToken ct) =>
        TypedResults.Ok(await service.SummaryAsync(year, month, ct));
}
```

### Route groups

`MapGroup("/api")` returns a builder whose routes all start with `/api`, and a group inside it adds `/expenses`. Anything you set on a group, such as `.WithTags("Expenses")` (which groups endpoints in the API description), applies to every endpoint in it. Later, M30 uses a group to require authentication on every write in one line.

### Route parameters and constraints

`{id:int}` matches one path segment and binds it to the handler's `id` parameter. The `:int` is a **constraint**: `/api/expenses/abc` doesn't match the route at all, so the client gets a 404 instead of your handler getting garbage. `{month:int:range(1,12)}` adds a range, which is why `/api/summary/2026/13` is a 404 too.

### Binding

ASP.NET Core fills each handler parameter from the request, by looking at its type and name:

| Parameter | Comes from |
|---|---|
| a simple type named like a route parameter (`int id`) | the route |
| another simple type (`DateOnly? from`) | the query string, `?from=2026-12-01` |
| a complex type (`ExpenseInput input`) | the JSON body |
| a registered service (`ExpenseService service`) | dependency injection |
| `CancellationToken` | cancelled when the client disconnects |
| `[AsParameters] ExpenseQuery query` | each of the record's properties, as if they were parameters |

So `ExpenseService` arrives by injection: a scoped service, created for this request and disposed after it. And the `CancellationToken` lets the service stop working for a client that has gone away.

### TypedResults

A handler returns its answer. `TypedResults.Ok(value)` is a 200 with the value as JSON; `CreatedAtRoute` is a 201 with a `Location` header built from a named route (`WithName("GetExpense")`); `NoContent()` is a 204. The return types (`Ok<Expense>`, `CreatedAtRoute<Expense>`) say exactly what each endpoint answers, so the compiler and the OpenAPI description both know.

When a handler can answer in more than one way itself, `Results<...>` lists them all:

```csharp
// excerpt: a handler that decides between two answers itself
static async Task<Results<Ok<Expense>, NotFound>> Find(int id, IExpenseStore store, CancellationToken ct) =>
    await store.FindAsync(id, ct) is Expense e ? TypedResults.Ok(e) : TypedResults.NotFound();
```

The Expense Tracker's handlers don't need that, because the service already throws `NotFoundException` and `ExpenseValidationException` (M25), and one exception handler turns them into the right answer.

Here is the API working, sent from the `.http` file later in this module:

```text
GET /api/expenses?from=2026-12-10&categoryId=4

HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

[
  {
    "id": 10,
    "date": "2026-12-12",
    "amount": 64.99,
    "description": "Board game",
    "categoryId": 4
  },
  {
    "id": 11,
    "date": "2026-12-13",
    "amount": 49.00,
    "description": "Climbing day pass",
    "categoryId": 4
  }
]

###

POST /api/expenses
{ "date": "2026-12-20", "amount": 19.99, "categoryId": 4, "description": "Cinema with Sam" }

HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8
Location: http://localhost:5080/api/expenses/13

{
  "id": 13,
  "date": "2026-12-20",
  "amount": 19.99,
  "description": "Cinema with Sam",
  "categoryId": 4
}

###

GET /api/expenses/13

HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{
  "id": 13,
  "date": "2026-12-20",
  "amount": 19.99,
  "description": "Cinema with Sam",
  "categoryId": 4
}

###

GET /api/summary/2026/12

HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{
  "year": 2026,
  "month": 12,
  "total": 1401.83,
  "categories": [
    {
      "categoryId": 3,
      "category": "Home",
      "total": 950.00,
      "budget": null,
      "overBudget": false
    },
    {
      "categoryId": 1,
      "category": "Food",
      "total": 168.25,
      "budget": 400,
      "overBudget": false
    },
    {
      "categoryId": 2,
      "category": "Transport",
      "total": 149.60,
      "budget": 120,
      "overBudget": true
    },
    {
      "categoryId": 4,
      "category": "Fun",
      "total": 133.98,
      "budget": 100,
      "overBudget": true
    }
  ]
}
```

```text
PUT /api/expenses/13
{ "date": "2026-12-20", "amount": 21.50, "categoryId": 4, "description": "Cinema with Sam, and popcorn" }

HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{
  "id": 13,
  "date": "2026-12-20",
  "amount": 21.50,
  "description": "Cinema with Sam, and popcorn",
  "categoryId": 4
}

###

DELETE /api/expenses/13

HTTP/1.1 204 No Content

###

GET /api/expenses/13

HTTP/1.1 404 Not Found
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not found.",
  "status": 404,
  "detail": "There is no expense with id 13.",
  "traceId": "00-8b9f82877856925ed0891720bcf3b951-1f4b78240c6853d3-00"
}
```

Dates travel as `"2026-12-20"` (ISO 8601, which `DateOnly` reads and writes), amounts as JSON numbers, and property names in camelCase, all by default. The `Location` header tells the client where its new expense lives.

## Errors as problem details

An API's errors need a shape clients can rely on. **Problem details** (RFC 9457) is the standard one: a JSON object with `type`, `title`, `status`, an optional `detail`, and for validation errors an `errors` object listing the messages for each field. `AddProblemDetails()` makes ASP.NET Core use it for every error it writes.

The app's own exceptions are turned into problem details by an **exception handler**: a class implementing `IExceptionHandler`, which `UseExceptionHandler()` calls when anything after it throws:

```csharp
// src/ExpenseTracker.Api/ExpenseTrackerExceptionHandler.cs
using System.Text.Json;
using ExpenseTracker.Core.Domain;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;

namespace ExpenseTracker.Api;

/// <summary>Turns the app's own exceptions into the right HTTP answer. Anything else stays a 500.</summary>
internal sealed class ExpenseTrackerExceptionHandler(IProblemDetailsService problemDetails, IHostEnvironment environment)
    : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext http, Exception exception, CancellationToken ct)
    {
        ProblemDetails? problem = exception switch
        {
            // Field names in camelCase, to match the JSON the client sent.
            ExpenseValidationException e => new HttpValidationProblemDetails(
                e.Errors.ToDictionary(f => JsonNamingPolicy.CamelCase.ConvertName(f.Key), f => f.Value))
            {
                Status = StatusCodes.Status400BadRequest,
                Title = "The expense is not valid.",
            },
            // The request itself was broken, such as JSON that can't be read.
            BadHttpRequestException e => new ProblemDetails
            {
                Status = e.StatusCode,
                Title = "The request could not be read.",
                // The parser's message names internal types: useful to you, not to strangers.
                Detail = environment.IsDevelopment()
                    ? e.InnerException?.Message ?? e.Message
                    : "Check the request body against the API description.",
            },
            NotFoundException e => new ProblemDetails
            {
                Status = StatusCodes.Status404NotFound,
                Title = "Not found.",
                Detail = e.Message,
            },
            _ => null,
        };
        if (problem is null) return false;   // not ours: the next handler (a 500) deals with it

        http.Response.StatusCode = problem.Status!.Value;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = http,
            ProblemDetails = problem,
            Exception = exception,
        });
    }
}
```

It returns `false` for exceptions it doesn't know. Those become a plain 500 with no details: a bug's stack trace is for your logs, never for the client.

```text
POST /api/expenses
{ "date": "2099-01-01", "amount": -5, "categoryId": 9, "description": "" }

HTTP/1.1 400 Bad Request
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.1",
  "title": "The expense is not valid.",
  "status": 400,
  "errors": {
    "amount": [
      "Amount must be more than zero."
    ],
    "date": [
      "Date can't be in the future."
    ],
    "description": [
      "Description is required."
    ],
    "categoryId": [
      "There is no category with id 9."
    ]
  },
  "traceId": "00-3391d0d7825cb3b9c0bc99165006b684-1cf65989852b8dc9-00"
}

###

GET /api/expenses/99

HTTP/1.1 404 Not Found
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not found.",
  "status": 404,
  "detail": "There is no expense with id 99.",
  "traceId": "00-c93f60eb2b19046357fe245026b54c08-771ee2edbe1f0797-00"
}

###

DELETE /api/expenses/99

HTTP/1.1 404 Not Found
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not found.",
  "status": 404,
  "detail": "There is no expense with id 99.",
  "traceId": "00-0a1a7c5fd04125a8963f475e7e61b578-d51da1d9b5d55d80-00"
}

###

POST /api/expenses
{ "date": "yesterday", "amount": 5 }

HTTP/1.1 400 Bad Request
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.1",
  "title": "The request could not be read.",
  "status": 400,
  "detail": "The JSON value could not be converted to ExpenseTracker.Core.Domain.ExpenseInput. Path: $.date | LineNumber: 0 | BytePositionInLine: 21.",
  "traceId": "00-5d6e1caf8ee28f65b72601f2e36127eb-cf7aa2916d764027-00"
}

###

GET /api/summary/2026/13

HTTP/1.1 404 Not Found
Content-Type: application/problem+json

{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "traceId": "00-5f8ea905ef50854a16a7cfe324788c64-839f07bc19bfbc3c-00"
}
```

Every rule's message is there at once, under the field's JSON name, so a form can show each message next to its field. The `traceId` matches the request in the server's logs.

> [!PITFALL]
> The first version of the handler didn't know `BadHttpRequestException`, and a request with `"date": "yesterday"` came back as **500 Internal Server Error**: the server blaming itself for the client's mistake. In Development, minimal APIs *throw* when they can't read a request, so you see the reason in the log:
>
> ```text
> fail: Microsoft.AspNetCore.Diagnostics.ExceptionHandlerMiddleware[1]
>       An unhandled exception has occurred while executing the request.
>       Microsoft.AspNetCore.Http.BadHttpRequestException: Failed to read parameter "ExpenseInput input" from the request body as JSON.
>        ---> System.Text.Json.JsonException: The JSON value could not be converted to ExpenseTracker.Core.Domain.ExpenseInput. Path: $.date | LineNumber: 0 | BytePositionInLine: 21.
>        ---> System.FormatException: The JSON value is not in a supported DateOnly format.
> ```
>
> The fix is the `BadHttpRequestException` case, which answers with the exception's own status code (400). Its detail shows the parser's message only in Development, because that message names the app's internal types.

## Middleware

Between the server receiving a request and your endpoint answering it, the request passes through a chain of **middleware**. Each piece can look at the request, pass it on by calling `next`, and look at the response on the way back:

```text
request  → RequestLog → ExceptionHandler → StatusCodePages → ServerTiming → endpoint
response ← RequestLog ← ExceptionHandler ← StatusCodePages ← ServerTiming ←
```

**Order matters**, because each piece only sees what happens *after* it. `UseExceptionHandler` must come before the code that might throw; the request log must come before the exception handler, or it never hears about requests that failed. That isn't a guess: the first version of this program had the request log last, and its log had no lines at all for the four requests that went wrong.

Here's the request log. `app.Use` adds a lambda as middleware; everything before `await next(context)` runs on the way in, everything after it on the way out:

```csharp
// src/ExpenseTracker.Api/RequestLog.cs
using System.Diagnostics;

namespace ExpenseTracker.Api;

/// <summary>Middleware that logs one line per request: method, path, status code and time taken.</summary>
public static partial class RequestLog
{
    public static IApplicationBuilder UseRequestLog(this IApplicationBuilder app)
    {
        ILogger logger = app.ApplicationServices.GetRequiredService<ILoggerFactory>().CreateLogger("ExpenseTracker.Api.Requests");
        return app.Use(async (context, next) =>
        {
            long start = Stopwatch.GetTimestamp();
            await next(context);   // everything after this middleware runs here
            if (!logger.IsEnabled(LogLevel.Information)) return;   // skip the work when nobody will see it

            double milliseconds = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            string path = context.Request.Path.ToString();
            Finished(logger, context.Request.Method, path, context.Response.StatusCode, milliseconds);
        });
    }

    [LoggerMessage(Level = LogLevel.Information, Message = "{Method} {Path} -> {StatusCode} in {Milliseconds:0.0} ms")]
    static partial void Finished(ILogger logger, string method, string path, int statusCode, double milliseconds);
}
```

```text
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/expenses -> 200 in 32.6 ms
info: ExpenseTracker.Core.Services.ExpenseService[1910376471]
      Added expense 13: 19.99 in category 4
info: ExpenseTracker.Api.Requests[1481453885]
      POST /api/expenses -> 201 in 82.6 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/expenses/13 -> 200 in 3.7 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/summary/2026/12 -> 200 in 30.9 ms
warn: ExpenseTracker.Core.Services.ExpenseService[475788107]
      Rejected an expense: Amount, Date, Description, CategoryId not valid
info: ExpenseTracker.Api.Requests[1481453885]
      POST /api/expenses -> 400 in 34.1 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/expenses/99 -> 404 in 1.7 ms
info: ExpenseTracker.Api.Requests[1481453885]
      DELETE /api/expenses/99 -> 404 in 4.5 ms
info: ExpenseTracker.Api.Requests[1481453885]
      POST /api/expenses -> 400 in 2.5 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/summary/2026/13 -> 404 in 0.6 ms
info: ExpenseTracker.Api.Requests[1481453885]
      PUT /api/expenses/13 -> 200 in 3.4 ms
info: ExpenseTracker.Core.Services.ExpenseService[1726078138]
      Deleted expense 13
info: ExpenseTracker.Api.Requests[1481453885]
      DELETE /api/expenses/13 -> 204 in 6.1 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/expenses/13 -> 404 in 0.4 ms
info: ExpenseTracker.Api.Requests[1481453885]
      GET /openapi/v1.json -> 200 in 200.2 ms
info: Microsoft.Hosting.Lifetime[0]
      Application is shutting down...
```

> [!NOTE]
> The early `return` when Information logging is off isn't decoration. Without it, the analyzers from M25 stop the build with CA1873: working out the elapsed time and turning the path into a string are wasted work when nobody will see the log line. A `[LoggerMessage]` method only skips its *own* work when the level is off; the arguments are worked out before it's called.

ASP.NET Core ships middleware for most needs: authentication and authorisation (M30), CORS, HTTPS redirection, response compression, rate limiting, output caching. You add each with one `Use...` line, in the order the documentation gives.

## OpenAPI

An **OpenAPI** document describes an API in JSON: every path, method, parameter, body and response. Tools read it to show documentation, generate client code, or test the API. `AddOpenApi()` and `MapOpenApi()` publish one at `/openapi/v1.json`, built from your endpoints, their types and the extra `.Produces...` calls. It's mapped in Development only here, because a production API might not want to describe itself to strangers.

Here is what it says about adding an expense, and about the body it expects:

```json
{
  "paths": {
    "/api/expenses": {
      "post": {
        "tags": [
          "Expenses"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ExpenseInput"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "description": "Created",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/Expense"
                }
              }
            }
          },
          "400": {
            "description": "Bad Request",
            "content": {
              "application/problem+json": {
                "schema": {
                  "$ref": "#/components/schemas/HttpValidationProblemDetails"
                }
              }
            }
          }
        }
      }
    }
  }
}
```

```json
{
  "ExpenseInput": {
    "required": [
      "date",
      "amount",
      "categoryId",
      "description"
    ],
    "type": "object",
    "properties": {
      "date": {
        "type": "string",
        "format": "date"
      },
      "amount": {
        "pattern": "^-?(?:0|[1-9]\\d*)(?:\\.\\d+)?$",
        "type": [
          "number",
          "string"
        ],
        "format": "double"
      },
      "categoryId": {
        "pattern": "^-?(?:0|[1-9]\\d*)$",
        "type": [
          "integer",
          "string"
        ],
        "format": "int32"
      },
      "description": {
        "type": "string"
      }
    }
  }
}
```

The 400 response is there because of `.ProducesValidationProblem()`: the handler's return type only names the success, so the extra calls tell OpenAPI about the failures the exception handler produces. (Amounts are listed as "number or string" because the web JSON settings also accept numbers written as strings, such as `"19.99"`.)

## Trying it: .http files

You can try an API with `curl`, but a **`.http` file** keeps your requests next to the code, as plain text, committed with the project. Visual Studio, Rider, and VS Code with the REST Client extension put a "Send request" link above each request and show the response beside it:

```http
# Requests for the Expense Tracker API. Visual Studio, VS Code (with the REST Client
# extension) and Rider show a "Send request" link above each one.
@base = http://localhost:5080

### Every category
GET {{base}}/api/categories

### December's fun
GET {{base}}/api/expenses?from=2026-12-01&to=2026-12-31&categoryId=4

### Add an expense
POST {{base}}/api/expenses
Content-Type: application/json

{ "date": "2026-12-20", "amount": 19.99, "categoryId": 4, "description": "Cinema with Sam" }

### Change it
PUT {{base}}/api/expenses/13
Content-Type: application/json

{ "date": "2026-12-20", "amount": 21.50, "categoryId": 4, "description": "Cinema with Sam, and popcorn" }

### Delete it
DELETE {{base}}/api/expenses/13

### A month's summary
GET {{base}}/api/summary/2026/12

### Broken on purpose: every rule fails
POST {{base}}/api/expenses
Content-Type: application/json

{ "date": "2099-01-01", "amount": -5, "categoryId": 9, "description": "" }
```

`###` separates requests, and `@base` is a variable used as `{{base}}`. Every response in this module came from these requests.

## Practice

**1. Over budget.** Add `GET /api/summary/{year}/{month}/over-budget`, returning only the categories that went over their budget that month, with the same constraints as the summary route.

:::solution
```csharp
// src/ExpenseTracker.Api/Practice/PracticeEndpoints.cs
using System.Diagnostics;
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Services;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ExpenseTracker.Api.Practice;

public static class PracticeEndpoints
{
    // Practice 1: only the categories that went over budget.
    public static void MapPracticeEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapGet("/api/summary/{year:int}/{month:int:range(1,12)}/over-budget", OverBudget)
            .WithTags("Summary");
    }

    static async Task<Ok<IEnumerable<CategoryTotal>>> OverBudget(int year, int month, ExpenseService service, CancellationToken ct)
    {
        MonthSummary summary = await service.SummaryAsync(year, month, ct);
        return TypedResults.Ok(summary.Categories.Where(c => c.OverBudget));
    }

    // Practice 2: a Server-Timing header with the time the app took.
    public static IApplicationBuilder UseServerTiming(this IApplicationBuilder app) =>
        app.Use(async (context, next) =>
        {
            long start = Stopwatch.GetTimestamp();
            // Headers go out before the body, so they must be set just before the response starts.
            context.Response.OnStarting(() =>
            {
                double ms = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
                context.Response.Headers["Server-Timing"] = $"app;dur={ms.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture)}";
                return Task.CompletedTask;
            });
            await next(context);
        });
}
```

```text
GET /api/summary/2026/12/over-budget

HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

[
  {
    "categoryId": 2,
    "category": "Transport",
    "total": 149.60,
    "budget": 120,
    "overBudget": true
  },
  {
    "categoryId": 4,
    "category": "Fun",
    "total": 113.99,
    "budget": 100,
    "overBudget": true
  }
]
```

The same file holds the solution to exercise 2.
:::

**2. A timing header.** Write middleware that adds a `Server-Timing: app;dur=4.6` header to every response, with the milliseconds the app spent. Why can't you set the header after `await next(context)`?

:::hint
By the time `next` returns, the response has usually started: the status line and headers are already on their way to the client, and changing them throws. `context.Response.OnStarting(callback)` runs your callback just before the headers are sent.
:::

:::solution
`UseServerTiming` is in the file above. A real response with it:

```text
$ curl -i http://localhost:5080/api/categories
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Date: Tue, 22 Dec 2026 03:48:36 GMT
Server: Kestrel
Transfer-Encoding: chunked
Server-Timing: app;dur=4.6

[{"id":1,"name":"Food","monthlyBudget":400},{"id":4,"name":"Fun","monthlyBudget":100},{"id":3,"name":"Home","monthlyBudget":null},{"id":2,"name":"Transport","monthlyBudget":120}]
```

Browsers' developer tools show `Server-Timing` in their network timing panel.
:::

**3. Which status code?** Choose one for each, and say why: (a) a `PUT` to `/api/expenses/7` with a valid body, but there's no expense 7; (b) a `POST` whose JSON has `"amount": "lots"`; (c) a `DELETE` that worked; (d) the database is down; (e) a `POST` that added an expense.

:::answer
(a) 404 Not Found: the thing named in the path doesn't exist. (b) 400 Bad Request: the client sent something the server can't read. (c) 204 No Content: it worked and there's nothing to send back. (d) 500 Internal Server Error (or 503 Service Unavailable, if the API can tell it's temporary): not the client's fault. (e) 201 Created, with a `Location` header saying where the new expense lives.
:::

## Project: Expense Tracker, step 3

> [!PROJECT]
> Add `ExpenseTracker.Api` to the solution: a minimal API over the same `ExpenseService`.
> 1. Endpoints under `/api` in route groups: list categories; list expenses with optional `from`, `to` and `categoryId` filters; get, add, replace and delete one expense; and a month's summary. Use route constraints, `TypedResults`, a 201 with `Location` for adds, and a 204 for deletes.
> 2. Errors as problem details: an `IExceptionHandler` that turns validation errors into a 400 with every field's messages (camelCase names), not-found into a 404, and unreadable requests into a 400; everything else stays a bodiless 500.
> 3. A request-log middleware that logs the method, path, status and time of every request, including the ones that fail.
> 4. An OpenAPI document in Development that includes the error responses, and a `.http` file that exercises every endpoint.

:::hint
Write the endpoints first and try them with the `.http` file before handling any errors. Then send the broken request, see the 500, and add the exception handler until it's a 400.
:::

:::hint
If the request log is missing lines for failed requests, look at where `UseRequestLog()` is in the pipeline.
:::

:::solution Project solution
Every file of the API is shown in full above: the project file, `launchSettings.json`, both settings files, `Program.cs`, `ExpenseEndpoints.cs`, `ExpenseTrackerExceptionHandler.cs`, `RequestLog.cs` and `ExpenseTracker.Api.http`. Core, the CLI and the tests are unchanged from M26; `Directory.Packages.props` gains one line:

```xml
<!-- excerpt: Directory.Packages.props -->
<PackageVersion Include="Microsoft.AspNetCore.OpenApi" Version="10.0.16" />
```

Run it with `dotnet run --project src/ExpenseTracker.Api` and send the requests from the `.http` file.
:::

> [!CHALLENGE]
> Add paging to `GET /api/expenses`: `?page=2&pageSize=20`, with a `pageSize` of at most 100, and an answer that includes the total count so a client can show "page 2 of 7". Where does the paging belong: in the endpoint, the service, or the store? (Think about M28, where the store is a database with a million rows.)

## Quick reference

| Need | Use |
|---|---|
| A web project | `dotnet new web -n App.Api -o src/App.Api` |
| Builder and app | `var builder = WebApplication.CreateBuilder(args); ... var app = builder.Build(); app.Run();` |
| An endpoint | `app.MapGet("/path/{id:int}", Handler)`; also `MapPost`, `MapPut`, `MapDelete` |
| A group | `var g = app.MapGroup("/api/things").WithTags("Things");` |
| Constraints | `{id:int}`, `{n:int:range(1,12)}`, `{d:datetime}`, `{s:minlength(3)}` |
| Bind | route by name, query for other simple types, body for complex types, services by type; `[AsParameters]` for a record |
| Answer | `TypedResults.Ok(x)`, `Created`/`CreatedAtRoute`, `NoContent()`, `NotFound()`, `ValidationProblem(errors)`; `Results<A, B>` for several |
| Problem details | `builder.Services.AddProblemDetails();` and `app.UseExceptionHandler(); app.UseStatusCodePages();` |
| Map exceptions | a class implementing `IExceptionHandler`, `AddExceptionHandler<T>()` |
| Middleware | `app.Use(async (context, next) => { ...; await next(context); ... });` order matters |
| Set headers late | `context.Response.OnStarting(() => ...)` |
| OpenAPI | `AddOpenApi()`, `MapOpenApi()` → `/openapi/v1.json`; `.ProducesProblem(404)`, `.ProducesValidationProblem()` |
| Try it | a `.http` file: `### name`, `GET {{base}}/path`, headers, blank line, body |

## Self-check

**Q1.** Which status code should each answer use: an expense added, an expense deleted, an id that doesn't exist, a body that breaks the rules?

:::answer
201 Created (with a `Location` header), 204 No Content, 404 Not Found, and 400 Bad Request with a problem-details body listing the errors per field.
:::

**Q2.** A handler is `(int id, ExpenseInput input, ExpenseService service, CancellationToken ct)` on the route `/api/expenses/{id:int}`. Where does each parameter come from?

:::answer
`id` from the route (it's named in the template), `input` from the JSON body (a complex type), `service` from dependency injection (a registered service, scoped to this request), and `ct` from the request itself: it's cancelled if the client disconnects.
:::

**Q3.** Why is the Expense Tracker's validation turned into a 400 by an exception handler instead of a `try`/`catch` in every endpoint?

:::answer
The rules live in Core and the service throws the same exceptions for every app. One handler maps them for the whole API in one place, so every endpoint answers errors the same way, and a new endpoint gets correct errors without writing anything.
:::

**Q4.** The request log is added after `UseExceptionHandler()`. What goes wrong?

:::answer
When an endpoint throws, the exception passes back through the request log before the exception handler catches it, so the log's code after `await next(context)` never runs, and failed requests are never logged. Middleware only sees what happens after it, so the log must come first.
:::

**Q5.** Why does the API return problem details without a stack trace for an unexpected exception, even in Development?

:::answer
A stack trace tells an attacker about your code, libraries and paths, and a client can't do anything useful with it anyway. The details go to the server's log, which the `traceId` in the response points to; the client only learns that the server failed (500).
:::

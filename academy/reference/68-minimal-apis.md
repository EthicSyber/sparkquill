---
title: Minimal APIs
group: .NET platform
summary: ASP.NET Core endpoints at a glance: MapGet/MapPost, route and query binding, TypedResults, route groups, validation, auth, OpenAPI and the request pipeline.
---
The [ASP.NET track](/tracks/aspnet) teaches this step by step. This page is the lookup sheet.

## A whole API

`AddOpenApi` comes from the `Microsoft.AspNetCore.OpenApi` package (the `webapi` template includes it).

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Http.HttpResults;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddOpenApi();
builder.Services.AddValidation();                         // .NET 10+: validate endpoint parameters
builder.Services.AddSingleton<HeroStore>();

var app = builder.Build();
if (app.Environment.IsDevelopment()) app.MapOpenApi();    // /openapi/v1.json

var heroes = app.MapGroup("/heroes").WithTags("Heroes");

heroes.MapGet("/", (HeroStore store) => store.All());
heroes.MapGet("/{id:int}", Results<Ok<Hero>, NotFound> (int id, HeroStore store) =>
    store.Find(id) is { } hero ? TypedResults.Ok(hero) : TypedResults.NotFound());
heroes.MapPost("/", (NewHero body, HeroStore store) =>
{
    Hero hero = store.Add(body);
    return TypedResults.Created($"/heroes/{hero.Id}", hero);
});
heroes.MapDelete("/{id:int}", (int id, HeroStore store) =>
    store.Remove(id) ? Results.NoContent() : Results.NotFound());

app.Run();

public record Hero(int Id, string Name, int Hp);
public record NewHero([Required, StringLength(40)] string Name, [Range(1, 999)] int Hp);
```

## Where parameters come from

| Source | Example | Notes |
|---|---|---|
| route | `/heroes/{id:int}` → `int id` | constraints: `:int`, `:guid`, `:alpha`, `:min(1)` |
| query string | `?page=2` → `int page = 1` | optional with a default, or `int?` |
| body (JSON) | `NewHero body` | complex types on POST/PUT/PATCH |
| header | `[FromHeader(Name = "X-Key")] string key` | |
| services | `HeroStore store` | anything registered in DI |
| special | `HttpContext`, `CancellationToken`, `ClaimsPrincipal user` | filled in for you |
| grouped | `[AsParameters] Paging paging` | a record of several parameters |

## Results

| Return | Status |
|---|---|
| `TypedResults.Ok(x)` | 200 with JSON |
| `TypedResults.Created(url, x)` | 201 |
| `TypedResults.NoContent()` | 204 |
| `TypedResults.BadRequest(x)` / `TypedResults.ValidationProblem(errors)` | 400 |
| `TypedResults.NotFound()` | 404 |
| `TypedResults.Problem("detail", statusCode: 409)` | any error as RFC 9457 problem JSON |

`TypedResults` (not `Results`) lets OpenAPI see the response types. A union of several needs `Results<Ok<Hero>, NotFound>` as the return type.

## The pipeline (middleware order matters)

```csharp
app.UseExceptionHandler();      // turn exceptions into 500 problem responses
app.UseHttpsRedirection();
app.UseCors();
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();
// endpoints (MapGet...) run after all of this
```

## Auth on endpoints

```csharp
builder.Services.AddAuthentication().AddJwtBearer();
builder.Services.AddAuthorization(o => o.AddPolicy("admin", p => p.RequireRole("admin")));

heroes.MapDelete("/{id:int}", ...).RequireAuthorization("admin");
app.MapGet("/health", () => "ok").AllowAnonymous();
```

## Handy extras

```csharp
using Microsoft.AspNetCore.RateLimiting;    // for AddFixedWindowLimiter

builder.Services.AddProblemDetails();                                   // consistent error JSON
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.WithOrigins("https://example.com")));
builder.Services.AddRateLimiter(o => o.AddFixedWindowLimiter("fixed", w => { w.PermitLimit = 10; w.Window = TimeSpan.FromSeconds(10); }));
builder.Services.AddHealthChecks();  app.MapHealthChecks("/healthz");
app.MapGet("/time", (TimeProvider clock) => clock.GetUtcNow());
```

## Testing an API

```csharp
// package: Microsoft.AspNetCore.Mvc.Testing; add "public partial class Program;" to Program.cs
public class HeroApiTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Unknown_hero_is_404()
    {
        var res = await factory.CreateClient().GetAsync("/heroes/999");
        Assert.Equal(HttpStatusCode.NotFound, res.StatusCode);
    }
}
```

```bash
curl -s localhost:5000/heroes | jq
curl -s -X POST localhost:5000/heroes -H 'Content-Type: application/json' -d '{"name":"Ash","hp":10}'
```

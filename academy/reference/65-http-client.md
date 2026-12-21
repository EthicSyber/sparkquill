---
title: HttpClient and calling APIs
group: .NET platform
summary: GET and POST with HttpClient, JSON helpers, status codes, timeouts and cancellation, IHttpClientFactory and typed clients, headers and auth, and retries with resilience handlers.
---
## The quick version

```csharp
using System.Net.Http.Json;

using HttpClient http = new() { BaseAddress = new Uri("https://api.example.com/"), Timeout = TimeSpan.FromSeconds(10) };

string html = await http.GetStringAsync("status");                  // plain text
Hero? hero = await http.GetFromJsonAsync<Hero>("heroes/7");         // JSON → object
HttpResponseMessage res = await http.PostAsJsonAsync("heroes", new Hero("Ash", 10));
res.EnsureSuccessStatusCode();                                      // throws on 4xx/5xx
Hero? created = await res.Content.ReadFromJsonAsync<Hero>();

public record Hero(string Name, int Hp);
```

`System.Net.Http.Json` matches property names case-insensitively and uses camelCase on output (web defaults).

## Checking the response yourself

```csharp
using HttpResponseMessage res = await http.GetAsync($"heroes/{id}", ct);

switch (res.StatusCode)
{
    case HttpStatusCode.OK:
        return await res.Content.ReadFromJsonAsync<Hero>(ct);
    case HttpStatusCode.NotFound:
        return null;
    case HttpStatusCode.TooManyRequests:
        var wait = res.Headers.RetryAfter?.Delta ?? TimeSpan.FromSeconds(5);
        throw new RateLimitedException(wait);
    default:
        string body = await res.Content.ReadAsStringAsync(ct);
        throw new HttpRequestException($"{(int)res.StatusCode}: {body}", null, res.StatusCode);
}
```

## Headers and auth

```csharp
http.DefaultRequestHeaders.UserAgent.ParseAdd("PocketQuest/1.0");
http.DefaultRequestHeaders.Authorization = new("Bearer", token);

using var req = new HttpRequestMessage(HttpMethod.Get, "me");
req.Headers.Add("X-Request-Id", Guid.NewGuid().ToString());
using var res = await http.SendAsync(req, ct);
```

## Timeouts and cancellation

```csharp
using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(3));
try
{
    var data = await http.GetFromJsonAsync<Hero[]>("heroes", cts.Token);
}
catch (TaskCanceledException) when (cts.IsCancellationRequested)
{
    Console.Error.WriteLine("Timed out.");
}
catch (HttpRequestException ex)
{
    Console.Error.WriteLine($"Network or HTTP error: {ex.StatusCode} {ex.Message}");
}
```

## Don't new up a client per request

Creating and disposing an `HttpClient` for every call can exhaust sockets, and a single static one never notices DNS changes. In apps with DI, use the factory:

```csharp
builder.Services.AddHttpClient<WeatherClient>(c =>
{
    c.BaseAddress = new Uri("https://api.open-meteo.com/v1/");
    c.Timeout = TimeSpan.FromSeconds(10);
});

public sealed class WeatherClient(HttpClient http)                     // typed client
{
    public Task<Forecast?> TodayAsync(double lat, double lon, CancellationToken ct = default) =>
        http.GetFromJsonAsync<Forecast>($"forecast?latitude={lat}&longitude={lon}&current_weather=true", ct);
}
```

In a small console tool, one `HttpClient` for the life of the program is fine.

## Retries and resilience

```csharp
// package: Microsoft.Extensions.Http.Resilience
builder.Services.AddHttpClient<WeatherClient>(c => c.BaseAddress = new("https://api.open-meteo.com/v1/"))
    .AddStandardResilienceHandler();     // retries with backoff, timeouts, circuit breaker
```

Only retry requests that are safe to repeat (GET, PUT, DELETE), or make POSTs idempotent with a request id.

## Query strings and URLs

```csharp
string q = Uri.EscapeDataString("dragon fang");
var url = $"search?q={q}&page=2";

var builder = new UriBuilder("https://api.example.com/search") { Query = $"q={q}&page=2" };
```

> [!PITFALL]
> `GetFromJsonAsync` throws on an error status, but `GetAsync` doesn't: a `404` still returns a response. Call `EnsureSuccessStatusCode()` or check `IsSuccessStatusCode` before you read the body.

A worked example lives in [How to call a REST API](/reference/how-to-call-an-api).

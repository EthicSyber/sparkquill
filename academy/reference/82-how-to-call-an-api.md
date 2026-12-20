---
title: "How to: call a REST API"
group: How to
summary: A complete console app that calls a public JSON API, maps the response to records, handles errors and timeouts, and caches results to a file.
---
We'll build `weather`, a tiny tool that prints the current temperature for a city using the free Open-Meteo APIs (no key needed).

```bash
dotnet new console -n Weather && cd Weather
dotnet run -- Lisbon
```

## Step 1: model the JSON you need

Look at a real response first (`curl 'https://geocoding-api.open-meteo.com/v1/search?name=Lisbon&count=1'`), then write records for only the fields you use:

```csharp
using System.Text.Json.Serialization;

record GeoResult([property: JsonPropertyName("results")] List<Place>? Results);
record Place(string Name, string Country, double Latitude, double Longitude);

record Forecast([property: JsonPropertyName("current")] Current Current);
record Current(
    [property: JsonPropertyName("temperature_2m")] double Temperature,
    [property: JsonPropertyName("wind_speed_10m")] double Wind);
```

Unknown JSON fields are ignored, and names match case-insensitively with the web defaults, so only snake_case names need `JsonPropertyName`.

## Step 2: the client

```csharp
using System.Net.Http.Json;

sealed class WeatherApi(HttpClient http)
{
    public async Task<Place?> FindAsync(string city, CancellationToken ct)
    {
        string url = $"https://geocoding-api.open-meteo.com/v1/search?name={Uri.EscapeDataString(city)}&count=1";
        var geo = await http.GetFromJsonAsync<GeoResult>(url, ct);
        return geo?.Results?.FirstOrDefault();
    }

    public Task<Forecast?> CurrentAsync(Place p, CancellationToken ct) =>
        http.GetFromJsonAsync<Forecast>(
            $"https://api.open-meteo.com/v1/forecast?latitude={p.Latitude.ToString(CultureInfo.InvariantCulture)}" +
            $"&longitude={p.Longitude.ToString(CultureInfo.InvariantCulture)}&current=temperature_2m,wind_speed_10m", ct);
}
```

Notice `InvariantCulture`: on a machine set to French, `38.7` would otherwise become `38,7` and break the URL.

## Step 3: Program.cs with error handling

```csharp
using System.Globalization;
using System.Text.Json;

if (args.Length == 0)
{
    Console.Error.WriteLine("usage: weather <city>");
    return 2;
}

using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(10) };
http.DefaultRequestHeaders.UserAgent.ParseAdd("WeatherDemo/1.0");
var api = new WeatherApi(http);
using var cts = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; cts.Cancel(); };   // Ctrl+C cancels cleanly

try
{
    string city = string.Join(' ', args);
    Place? place = await api.FindAsync(city, cts.Token);
    if (place is null)
    {
        Console.Error.WriteLine($"No place called '{city}'.");
        return 1;
    }
    Forecast? f = await api.CurrentAsync(place, cts.Token);
    Console.WriteLine($"{place.Name}, {place.Country}: {f?.Current.Temperature:0.#} °C, wind {f?.Current.Wind:0} km/h");
    return 0;
}
catch (HttpRequestException ex)
{
    Console.Error.WriteLine($"Network problem: {ex.Message}");
    return 1;
}
catch (TaskCanceledException)
{
    Console.Error.WriteLine("Timed out or cancelled.");
    return 1;
}
catch (System.Text.Json.JsonException ex)
{
    Console.Error.WriteLine($"Unexpected reply from the API: {ex.Message}");
    return 1;
}
```

Exit codes matter: `0` means success, anything else is a failure that scripts can check.

## Step 4: cache answers for ten minutes

```csharp
static async Task<T?> CachedAsync<T>(string key, TimeSpan maxAge, Func<Task<T?>> fetch)
{
    string path = Path.Combine(Path.GetTempPath(), "weather-cache", $"{key}.json");
    if (File.Exists(path) && DateTime.UtcNow - File.GetLastWriteTimeUtc(path) < maxAge)
        return JsonSerializer.Deserialize<T>(await File.ReadAllTextAsync(path));

    T? value = await fetch();
    Directory.CreateDirectory(Path.GetDirectoryName(path)!);
    await File.WriteAllTextAsync(path, JsonSerializer.Serialize(value));
    return value;
}

// Forecast? f = await CachedAsync($"wx-{place.Latitude}-{place.Longitude}", TimeSpan.FromMinutes(10),
//                                  () => api.CurrentAsync(place, cts.Token));
```

## Where next

- Move the client into a class library and test it with a fake `HttpMessageHandler`.
- In a web app, register it with `AddHttpClient<WeatherApi>()`; see [HttpClient](/reference/http-client).
- Respect each API's terms and rate limits, and send a clear `User-Agent`.

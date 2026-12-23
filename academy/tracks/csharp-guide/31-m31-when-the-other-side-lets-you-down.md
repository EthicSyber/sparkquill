---
title: "M31: When the other side lets you down"
group: "Part 5: Building apps"
summary: "Use a web service that is slow, down or wrong without going down with it: check every reply, set two time limits, retry only what can improve, fall back to the last good answer and say so, and test all of it in a second with a pretend service and a pretend clock."
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- Why a reply from a service deserves as little trust as input from a stranger
- Two time limits: one per attempt, one for everything
- Which failures are worth a retry, and how to wait between them
- Falling back to the last good answer, honestly
- Leaving a struggling service alone
- Testing timeouts and outages without waiting for them
- Property-based tests with **CsCheck**

[M20](/tracks/csharp-guide/m20-exceptions) covered exceptions and [M23](/tracks/csharp-guide/m23-async) covered async. Here you put them together for the most common trouble in real apps: **your code is fine, and something it depends on isn't.**

## Five lines that work

You want exchange rates. A service gives you one euro's worth of each currency as JSON:

```json
{"base":"EUR","date":"2026-12-22","rates":{"USD":1.25,"GBP":0.80}}
```

```csharp
using System.Text.Json.Nodes;

using var http = new HttpClient();
string json = await http.GetStringAsync("http://localhost:5099/latest");
var rates = JsonNode.Parse(json)!["rates"]!;
Console.WriteLine($"100 USD = {100 / (double)rates["USD"]! * (double)rates["GBP"]!:0.00} GBP");
```

```text
100 USD = 64.00 GBP
```

To see how it copes with bad days, you need a service that has them. This one misbehaves on request. Save it as `flaky.cs` and run `dotnet run flaky.cs`:

```csharp
#:sdk Microsoft.NET.Sdk.Web
// dotnet run flaky.cs: a rate service that misbehaves on request. Switch with http://localhost:5099/mode/slow
var builder = WebApplication.CreateSlimBuilder(args);
builder.Logging.ClearProviders();
var app = builder.Build();
string mode = "good";

app.MapGet("/mode/{name}", (string name) => mode = name);
app.MapGet("/latest", async (HttpContext context) =>
{
    Console.WriteLine($"{DateTime.Now:HH:mm:ss.fff} asked, mode {mode}");
    string today = DateTime.UtcNow.ToString("yyyy-MM-dd");
    switch (mode)
    {
        case "down": return Results.StatusCode(503);
        case "slow": await Task.Delay(TimeSpan.FromMinutes(5), context.RequestAborted); break;
        case "login": return Results.Content("<html>Welcome to the hotel Wi-Fi! Please log in.</html>", "text/html");
        case "zero": return Results.Text($$"""{"base":"EUR","date":"{{today}}","rates":{"USD":0,"GBP":0.80} }""", "application/json");
        case "sometimes" when Random.Shared.Next(3) > 0: return Results.StatusCode(503);
    }
    return Results.Text($$"""{"base":"EUR","date":"{{today}}","rates":{"USD":1.25,"GBP":0.80,"JPY":180.5} }""", "application/json");
});
app.Run("http://localhost:5099");
```

Open `http://localhost:5099/mode/down` in the browser, run the program again, and go through the other modes the same way:

| Mode | What the service does | What the five lines do |
|---|---|---|
| `down` | answers 503 | `HttpRequestException`, program over |
| `login` | sends a web page, as hotel Wi-Fi does | `JsonReaderException: '<' is an invalid start of a value` |
| `slow` | accepts the call and never answers | nothing at all, for 100 seconds |
| `zero` | sends 0 for the dollar | `100 USD = Infinity GBP` |

The crashes are honest at least. The last one is a wrong answer with a straight face, and the third is what takes big websites down: every visitor waits, every waiting visitor holds on to memory and a connection, and soon the whole app is stuck because of a service it needs for one small number.

## Check the reply

The first thing to build has nothing to do with networks. A reply is input, so it gets one gate, and what comes out on the other side is a type that makes sense:

```csharp
private sealed record Reply(string? Base, DateOnly? Date, Dictionary<string, decimal>? Rates);

/// <summary>Reads a reply from the service.</summary>
/// <exception cref="BadReplyException">Anything at all is wrong with it. No other exception leaves this method.</exception>
public static RateTable Parse(string json, DateOnly today)
{
    Reply? reply;
    try
    {
        reply = JsonSerializer.Deserialize<Reply>(json, JsonSerializerOptions.Web);
    }
    catch (JsonException e)
    {
        throw new BadReplyException("it isn't the JSON we expect", e);
    }

    if (reply is not { Base: "EUR", Date: { } date, Rates: { Count: > 0 and <= 500 } rates })
        throw new BadReplyException("the base, the date or the rates are missing");
    if (date > today.AddDays(1) || date < today.AddDays(-10))
        throw new BadReplyException($"the date {date:yyyy-MM-dd} can't be right");
    foreach (var (code, rate) in rates)
    {
        if (code.Length != 3 || !code.All(char.IsAsciiLetterUpper))
            throw new BadReplyException("a currency code isn't three capital letters");
        if (rate is < 0.0001m or > 1_000_000m)
            throw new BadReplyException(string.Create(CultureInfo.InvariantCulture, $"{code} can't be worth {rate}"));
    }
    rates["EUR"] = 1;
    return new RateTable(date, rates);
}
```

Look at what's checked beyond "is it JSON":

- **Does it make sense?** No currency is worth nothing. With 0 refused here, `Convert` can divide without fear.
- **Is it about today?** A service that has been stuck since last month still answers with perfect JSON.
- **Is it a sane size?** At most 500 rates.

The constructor of `RateTable` is private, so `Parse` is the only way to get one. The method also makes a promise in its comment: `BadReplyException`, and **no other exception**. Later in this module we'll test that.

> [!PITFALL]
> `double.Parse`, `(double)node` and friends accept a lot more than you'd like, and dividing by a zero `double` gives `Infinity` instead of an exception. For money, use `decimal`, and check the range.

## Two time limits

How long will you wait? There are two answers, and you need both:

- **Per attempt**, 2 seconds. A healthy service answers in a fraction of that.
- **In total**, 10 seconds, with all the retries. This is the limit your user feels.

```csharp
private async Task<string> TryOnceAsync(CancellationToken stop)
{
    using var perAttempt = new CancellationTokenSource(PerAttempt, time);
    using var either = CancellationTokenSource.CreateLinkedTokenSource(stop, perAttempt.Token);
    try
    {
        using var response = await http.GetAsync("latest", either.Token);
        if (!response.IsSuccessStatusCode)
            throw new ServiceException(response.StatusCode, response.Headers.RetryAfter?.Delta);
        return await response.Content.ReadAsStringAsync(either.Token);
    }
    catch (OperationCanceledException) when (perAttempt.IsCancellationRequested && !stop.IsCancellationRequested)
    {
        throw new TimeoutException($"No answer within {PerAttempt.TotalSeconds:0} seconds.");
    }
}
```

A `CancellationTokenSource` with a time cancels itself. `CreateLinkedTokenSource` makes a token that's cancelled as soon as **either** of its parents is. When it goes off, the filter after `when` works out who did it. That matters, because the two mean opposite things: "too slow" may be retried, "the user pressed Cancel" may not.

The `time` that's passed in is a `TimeProvider`. In the app it's the real clock, and in the tests it's one we control.

## Retry what can get better

```csharp
/// <summary>Would the same question have a chance of a better answer in a moment?</summary>
private static bool IsWorthRetrying(Exception e) => e switch
{
    TimeoutException => true,
    ServiceException { StatusCode: HttpStatusCode.TooManyRequests or >= HttpStatusCode.InternalServerError } => true,
    ServiceException => false,                                       // 401, 404: asking again won't help
    HttpRequestException { HttpRequestError: HttpRequestError.ConfigurationLimitExceeded } => false,   // too big
    HttpRequestException => true,                                    // no connection, or it broke off
    _ => false,
};
```

| Failure | Again? | Because |
|---|---|---|
| no connection, timeout, 5xx | yes | often gone in a moment |
| 429 Too Many Requests | yes, later | the service tells you when, in `Retry-After` |
| 400, 401, 404 | no | the same question gets the same answer |
| a bad reply | no | this service is up, and wrong |

Between attempts, wait a little longer each time (**backoff**):

```csharp
/// <summary>About 0.2, 0.4, 0.8 seconds, or longer if the service says so.</summary>
private static TimeSpan Backoff(int attempt, Exception e)
{
    double seconds = 0.2 * Math.Pow(2, attempt - 1) * (0.5 + Random.Shared.NextDouble());
    return e is ServiceException { RetryAfter: { } asked } && asked.TotalSeconds > seconds
        ? asked
        : TimeSpan.FromSeconds(seconds);
}
```

The random part is called **jitter**. When a service comes back after an outage, a thousand clients that all wait exactly 0.2, 0.4 and 0.8 seconds hit it at the same instant, and knock it over again. A bit of chance spreads them out.

And the loop that ties it together:

```csharp
public async Task<string> FetchAsync(CancellationToken cancel = default)
{
    using var total = new CancellationTokenSource(InTotal, time);
    using var stop = CancellationTokenSource.CreateLinkedTokenSource(cancel, total.Token);

    for (int attempt = 1; ; attempt++)
    {
        TimeSpan wait;
        try
        {
            return await TryOnceAsync(stop.Token);
        }
        catch (Exception e) when (attempt < MaxAttempts && IsWorthRetrying(e) && !stop.IsCancellationRequested)
        {
            wait = Backoff(attempt, e);
        }
        catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
        {
            throw new TimeoutException($"No answer within {InTotal.TotalSeconds:0} seconds.");
        }

        try
        {
            await Task.Delay(wait, time, stop.Token);
        }
        catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
        {
            throw new TimeoutException($"No answer within {InTotal.TotalSeconds:0} seconds.");
        }
    }
}
```

> [!WARNING]
> Only retry requests that are safe to repeat. Asking for rates twice is harmless. Sending a payment twice isn't, and a timeout doesn't tell you whether the first one arrived. For those, send a unique **idempotency key** with every attempt, so the other side can recognise the repeat.

> [!TIP]
> In an app with dependency injection, `AddStandardResilienceHandler()` from the package `Microsoft.Extensions.Http.Resilience` gives you all of this, tested by many people: see [HttpClient](/reference/http-client). Write it yourself once, as here, so you know what its settings mean. Then use the package.

## Fall back, and say so

When all attempts fail, what does the user get? For exchange rates, yesterday's are far better than none, as long as nobody mistakes them for today's. So every good reply is saved, and the answer carries a label:

```csharp
/// <summary>Rates to use, and how far to trust them.</summary>
public sealed record RateAnswer(RateTable Table, DateTimeOffset FetchedAt, bool IsStale);
```

```csharp
public async Task<RateAnswer> GetAsync(CancellationToken cancel = default)
{
    await _one.WaitAsync(cancel);                       // one caller asks, the others wait for its answer
    try
    {
        var now = time.GetUtcNow();
        var cached = ReadCache(now);
        if (cached is not null && now - cached.FetchedAt < FreshFor)
            return cached;

        Exception problem;
        if (now < _restUntil)
        {
            problem = new TimeoutException("The service failed a moment ago and is being left alone.");
        }
        else
        {
            try
            {
                string json = await client.FetchAsync(cancel);
                var table = RateTable.Parse(json, DateOnly.FromDateTime(now.UtcDateTime));
                WriteCache(json);
                log.LogInformation("Fetched {Count} rates for {Date}", table.Count, table.Date);
                return new RateAnswer(table, now, IsStale: false);
            }
            catch (Exception e) when (e is HttpRequestException or TimeoutException or BadReplyException)
            {
                problem = e;
                _restUntil = time.GetUtcNow() + RestAfterFailure;
            }
        }

        if (cached is null)
            throw new RatesUnavailableException("There are no exchange rates to use right now.", problem);
        log.LogWarning("Using rates from {FetchedAt:u}: {Problem}", cached.FetchedAt, problem.Message);
        return cached with { IsStale = true };
    }
    finally
    {
        _one.Release();
    }
}
```

Four decisions are hiding in there:

- **Three ages.** Under 6 hours, the saved rates are used without asking. Up to 3 days, they're the emergency supply. After that they're no use, and the honest answer is an exception.
- **`IsStale` travels with the data.** The caller can't get old rates without being told. A fallback that nobody notices is worse than an error, because the error gets fixed.
- **A minute's rest.** After a failure, the service isn't asked again for a minute. Without that, each of a thousand visitors would wait up to ten seconds for the same bad news, and add four more requests to a service that's already struggling. The full version of this idea is called a **circuit breaker**.
- **One at a time.** `SemaphoreSlim` lets one caller in. The others wait and then find fresh rates on disk, so twenty visitors cause one request.

The `catch` names three exceptions and no more. An `InvalidOperationException` from a bug isn't an outage, and mustn't be hidden behind old rates.

### The file

```csharp
/// <summary>Replaces the file in one step. Failing to save is a pity, not a reason to refuse the caller.</summary>
private void WriteCache(string json)
{
    string temp = $"{cachePath}.{Guid.NewGuid():N}.tmp";
    try
    {
        File.WriteAllText(temp, json);
        File.SetLastWriteTimeUtc(temp, time.GetUtcNow().UtcDateTime);
        File.Move(temp, cachePath, overwrite: true);
    }
    catch (Exception e) when (e is IOException or UnauthorizedAccessException)
    {
        log.LogWarning("Could not save the rates: {Problem}", e.Message);
        try { File.Delete(temp); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
}
```

Write to a second file, then move it over the first, so nobody can read half of it. Reading goes through `RateTable.Parse` again, because a file on disk can be damaged too. And if saving fails, the caller still gets the rates: a full disk is a pity here, and not a reason to refuse.

## Watch it work

The console program around it is in the solution. With `flaky.cs` in mode `slow`, and rates from seven hours ago on disk:

```text
$ dotnet run --project Rates.Cli -- 100 USD GBP
warn: Rates.Core.RateService[0] Using rates from 2026-12-22 19:51:32Z: No answer within 2 seconds.
100.00 USD = 64.00 GBP   (rates of 2026-12-23)
Careful: these rates were fetched 2026-12-22 19:51 UTC. The service isn't giving usable answers.
```

The service saw this:

```text
02:51:33.035 asked, mode slow
02:51:35.193 asked, mode slow
02:51:37.532 asked, mode slow
02:51:40.700 asked, mode slow
```

Two seconds each, with growing pauses in between. The answer came after 9.8 seconds instead of a hundred.

## Test the outage, not the network

Nobody wants tests that take ten seconds each, or fail when the Wi-Fi does. `HttpClient` hands every request to an `HttpMessageHandler`, so give it one that plays a script:

```csharp
public static Behaviour Says(string body) => _ => Task.FromResult(new HttpResponseMessage { Content = new StringContent(body) });
public static Behaviour Fails(HttpStatusCode code) => _ => Task.FromResult(new HttpResponseMessage(code));
public static Behaviour Unreachable => _ => throw new HttpRequestException("Connection refused");
public static Behaviour Hangs => async cancel => { await Task.Delay(Timeout.Infinite, cancel); return new(); };

protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancel)
{
    Requests.Add(Time.GetUtcNow());
    return Script[Math.Min(Requests.Count, Script.Count) - 1](cancel);
}
```

Now a bad morning fits in one line:

```csharp
[Fact]
public async Task Passing_trouble_is_retried()
{
    _service.Script = [Unreachable, Fails(HttpStatusCode.ServiceUnavailable), Hangs, Says(Good)];
    Assert.Equal(Good, await _service.Fetch());
    Assert.Equal(4, _service.Requests.Count);
}
```

`Hangs` waits for ever, so how can this test be quick? `FakeTimeProvider`, from the package `Microsoft.Extensions.TimeProvider.Testing`, is a clock that only moves when you push it. `Run` pushes it a tenth of a second at a time until the task is done:

```csharp
/// <summary>Waits for the task while making the clock run, so ten seconds pass in a few milliseconds.</summary>
public async Task<T> Run<T>(Task<T> task)
{
    for (int i = 0; i < 1000 && !task.IsCompleted; i++)
    {
        Time.Advance(TimeSpan.FromMilliseconds(100));
        await Task.WhenAny(task, Task.Delay(1));
    }
    Assert.True(task.IsCompleted, "still waiting after 100 seconds");
    return await task;
}
```

The most important tests are the ones for what must **not** happen: a 404 isn't retried, a bad reply doesn't overwrite the good file, twenty callers don't make twenty requests.

```csharp
public async Task A_service_that_is_down_is_left_alone_for_a_minute()
{
    _service.Script = [Unreachable];
    var service = _service.Service();
    for (int i = 0; i < 20; i++)
        await Assert.ThrowsAsync<RatesUnavailableException>(() => _service.Get(service));
    Assert.Equal(RateClient.MaxAttempts, _service.Requests.Count);      // and not 80

    _service.Script = [Says(Good)];
    _service.Time.Advance(TimeSpan.FromMinutes(2));
    Assert.False((await _service.Get(service)).IsStale);
}
```

### Test the promise

`Parse` promised that only `BadReplyException` gets out. You can't list every strange reply, so let the computer invent them. [CsCheck](https://github.com/AnthonyLloyd/CsCheck) builds random values from parts you give it:

```csharp
private static readonly Gen<string> Value = Gen.OneOf(
    Gen.OneOf("1.25", "0", "-1", "1e999", "1e-999", "null", "\"1.25\"", "[]", "{}", "NaN", "\"\\ud800\""),
    Gen.Double.Select(d => d.ToString(CultureInfo.InvariantCulture)),
    Gen.String[0, 5]);
private static readonly Gen<string> Key = Gen.OneOf("USD", "usd", "EUR", "", "\\ud800", "base", "USD\\n");

[Fact]
public void Almost_a_reply() =>
    Gen.Select(Gen.OneOf("\"EUR\"", "\"USD\"", "null", "7", "\"\\ud800\""),
               Gen.OneOf("\"2026-12-22\"", "\"2026-02-30\"", "\"0001-01-01\"", "\"9999-12-31\"", "null", "20261222"),
               Gen.Select(Key, Value, (k, v) => $"\"{k}\":{v}").Array[0, 4])
       .Select((b, date, rates) => $$"""{ "base": {{b}}, "date": {{date}}, "rates": { {{string.Join(',', rates)}} } }""")
       .Sample(Check, iter: 20_000);
```

Every case is *almost* a reply. Pure random text is refused at the first character, and never gets near the interesting code.

Is it worth it? Many people would write `Parse` with `JsonDocument`, using `GetString()`, `GetDecimal()` and `DateOnly.Parse`, inside the same `catch (JsonException)`. It looks just as careful, and all the other tests pass. CsCheck needed less than a second:

```text
CsCheck.CsCheckException : Set seed: "c-WEn-JgoQb3" or -e CsCheck_Seed=c-WEn-JgoQb3 to reproduce (3 shrinks, 19,850 skipped, 20,000 total).
{ "base": "EUR", "date": "2026-02-30", "rates": {  } }
---- System.FormatException : String '2026-02-30' was not recognized as a valid DateOnly.
```

It found a date that doesn't exist, and **shrank** the case until only the culprit was left. A `FormatException` isn't caught in `GetAsync`, so that one wrong date from the service would have brought the app down, with good rates on disk. `JsonSerializer`, which our version uses, reports the same problem as a `JsonException`.

```text
$ dotnet run --project Rates.Tests
   Rates.Tests  Total: 21, Errors: 0, Failed: 0, Skipped: 0, Not Run: 0, Time: 1.141s
```

Timeouts, an outage, a wait of three seconds, a four-day-old file: 21 tests in about a second.

## Practice

**1.** For each of these services, what would you do when it's down: fail, use an old answer, or carry on without? (a) the weather on a travel site, (b) the check whether a user may see a document, (c) the newsletter sign-up during a purchase, (d) the stock level when someone orders the last item.

:::answer
(a) An old answer with its time, or leave it out. (b) Fail: no answer means no access. Falling back to "allowed" would turn every outage into a security hole. (c) Carry on: save the wish and sign them up later. A purchase must never fail because of a newsletter. (d) It depends on the business. Many shops accept the order and apologise when it goes wrong. It's worth asking, because it isn't a technical question.
:::

**2.** The service answers with status 200, but sends the body one byte per second. Which limit stops that?

:::answer
The limit per attempt. `ReadAsStringAsync` gets the same token as the request, so the 2 seconds cover the body as well. If only the first call had the token, a slow body could hold you for ever. A body that's fast but huge is stopped by `MaxResponseContentBufferSize`.
:::

**3.** Add a test: when the caller cancels while the client is **waiting between two attempts**, it gets an `OperationCanceledException` and not a `TimeoutException`.

:::hint
Use the script `[Unreachable]`. The first attempt fails at once, and then the client waits on the pretend clock, which doesn't move unless you push it.
:::

:::solution
```csharp
[Fact]
public async Task Cancelling_during_the_wait_is_not_a_timeout()
{
    _service.Script = [Unreachable];
    using var cancel = new CancellationTokenSource();
    var fetch = _service.Client().FetchAsync(cancel.Token);
    Assert.False(fetch.IsCompleted);                    // it's waiting: the clock stands still
    cancel.Cancel();
    await Assert.ThrowsAnyAsync<OperationCanceledException>(() => fetch);
    Assert.Single(_service.Requests);
}
```
:::

## Project: Rates

Build the whole thing: a library, a console program and tests.

```bash
dotnet new sln -n Rates -o Rates && cd Rates
dotnet new classlib -o Rates.Core
dotnet new console -o Rates.Cli
dotnet new xunit3 -o Rates.Tests
dotnet sln add Rates.Core Rates.Cli Rates.Tests
dotnet add Rates.Cli reference Rates.Core
dotnet add Rates.Tests reference Rates.Core
dotnet add Rates.Core package Microsoft.Extensions.Logging.Abstractions
dotnet add Rates.Cli package Microsoft.Extensions.Logging.Console
dotnet add Rates.Tests package Microsoft.Extensions.TimeProvider.Testing
dotnet add Rates.Tests package CsCheck
```

(`xunit3` comes from `dotnet new install xunit.v3.templates`, as in [M24](/tracks/csharp-guide/m24-testing).)

> 1. `rates 100 USD GBP` prints the amount and the date of the rates.
> 2. No reply, however strange, can crash it or give `Infinity`.
> 3. It never takes much longer than 10 seconds.
> 4. When the service fails, it uses rates up to 3 days old, and says so.
> 5. The tests need no network and take about a second.

:::hint
Start with `RateTable` and its tests, because they need no async code at all. Then write `FlakyService`, and only then `RateClient`. With the pretend service in place you can try out every failure the moment you've written the code for it.
:::

:::solution Rates.Core
`Errors.cs`:

```csharp
namespace Rates.Core;

/// <summary>The service answered, and the answer is no use.</summary>
public sealed class BadReplyException(string problem, Exception? inner = null)
    : Exception($"The rate service sent a bad reply: {problem}.", inner);

/// <summary>No rates that are recent enough to use, from the service or from disk.</summary>
public sealed class RatesUnavailableException(string message, Exception? inner = null) : Exception(message, inner);

/// <summary>The caller asked for a currency that isn't in the table.</summary>
public sealed class UnknownCurrencyException(string code) : ArgumentException($"There is no rate for '{code}'.");
```

`RateTable.cs`:

```csharp
using System.Globalization;
using System.Text.Json;

namespace Rates.Core;

/// <summary>Exchange rates for one day: how much of each currency one euro buys.</summary>
public sealed class RateTable
{
    private readonly Dictionary<string, decimal> _rates;

    public DateOnly Date { get; }
    public int Count => _rates.Count;

    private RateTable(DateOnly date, Dictionary<string, decimal> rates) => (Date, _rates) = (date, rates);

    private sealed record Reply(string? Base, DateOnly? Date, Dictionary<string, decimal>? Rates);

    /// <summary>Reads a reply from the service.</summary>
    /// <exception cref="BadReplyException">Anything at all is wrong with it. No other exception leaves this method.</exception>
    public static RateTable Parse(string json, DateOnly today)
    {
        Reply? reply;
        try
        {
            reply = JsonSerializer.Deserialize<Reply>(json, JsonSerializerOptions.Web);
        }
        catch (JsonException e)
        {
            throw new BadReplyException("it isn't the JSON we expect", e);
        }

        if (reply is not { Base: "EUR", Date: { } date, Rates: { Count: > 0 and <= 500 } rates })
            throw new BadReplyException("the base, the date or the rates are missing");
        if (date > today.AddDays(1) || date < today.AddDays(-10))
            throw new BadReplyException($"the date {date:yyyy-MM-dd} can't be right");
        foreach (var (code, rate) in rates)
        {
            if (code.Length != 3 || !code.All(char.IsAsciiLetterUpper))
                throw new BadReplyException("a currency code isn't three capital letters");
            if (rate is < 0.0001m or > 1_000_000m)
                throw new BadReplyException(string.Create(CultureInfo.InvariantCulture, $"{code} can't be worth {rate}"));
        }
        rates["EUR"] = 1;
        return new RateTable(date, rates);
    }

    public decimal Convert(decimal amount, string from, string to) => amount / this[from] * this[to];

    private decimal this[string code] =>
        _rates.TryGetValue(code, out var rate) ? rate : throw new UnknownCurrencyException(code);
}
```

`RateClient.cs`:

```csharp
using System.Net;

namespace Rates.Core;

/// <summary>Asks the rate service, patiently but not for ever.</summary>
public sealed class RateClient(HttpClient http, TimeProvider time)
{
    public const int MaxAttempts = 4;
    public static readonly TimeSpan PerAttempt = TimeSpan.FromSeconds(2);
    public static readonly TimeSpan InTotal = TimeSpan.FromSeconds(10);
    public const int MaxReplyBytes = 64 * 1024;

    /// <summary>The reply as text. Throws HttpRequestException or TimeoutException when the service can't be reached.</summary>
    public async Task<string> FetchAsync(CancellationToken cancel = default)
    {
        using var total = new CancellationTokenSource(InTotal, time);
        using var stop = CancellationTokenSource.CreateLinkedTokenSource(cancel, total.Token);

        for (int attempt = 1; ; attempt++)
        {
            TimeSpan wait;
            try
            {
                return await TryOnceAsync(stop.Token);
            }
            catch (Exception e) when (attempt < MaxAttempts && IsWorthRetrying(e) && !stop.IsCancellationRequested)
            {
                wait = Backoff(attempt, e);
            }
            catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
            {
                throw new TimeoutException($"No answer within {InTotal.TotalSeconds:0} seconds.");
            }

            try
            {
                await Task.Delay(wait, time, stop.Token);
            }
            catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
            {
                throw new TimeoutException($"No answer within {InTotal.TotalSeconds:0} seconds.");
            }
        }
    }

    private async Task<string> TryOnceAsync(CancellationToken stop)
    {
        using var perAttempt = new CancellationTokenSource(PerAttempt, time);
        using var either = CancellationTokenSource.CreateLinkedTokenSource(stop, perAttempt.Token);
        try
        {
            using var response = await http.GetAsync("latest", either.Token);
            if (!response.IsSuccessStatusCode)
                throw new ServiceException(response.StatusCode, response.Headers.RetryAfter?.Delta);
            return await response.Content.ReadAsStringAsync(either.Token);
        }
        catch (OperationCanceledException) when (perAttempt.IsCancellationRequested && !stop.IsCancellationRequested)
        {
            throw new TimeoutException($"No answer within {PerAttempt.TotalSeconds:0} seconds.");
        }
    }

    /// <summary>Would the same question have a chance of a better answer in a moment?</summary>
    private static bool IsWorthRetrying(Exception e) => e switch
    {
        TimeoutException => true,
        ServiceException { StatusCode: HttpStatusCode.TooManyRequests or >= HttpStatusCode.InternalServerError } => true,
        ServiceException => false,                                       // 401, 404: asking again won't help
        HttpRequestException { HttpRequestError: HttpRequestError.ConfigurationLimitExceeded } => false,   // too big
        HttpRequestException => true,                                    // no connection, or it broke off
        _ => false,
    };

    /// <summary>About 0.2, 0.4, 0.8 seconds, or longer if the service says so.</summary>
    private static TimeSpan Backoff(int attempt, Exception e)
    {
        double seconds = 0.2 * Math.Pow(2, attempt - 1) * (0.5 + Random.Shared.NextDouble());
        return e is ServiceException { RetryAfter: { } asked } && asked.TotalSeconds > seconds
            ? asked
            : TimeSpan.FromSeconds(seconds);
    }

    private sealed class ServiceException(HttpStatusCode status, TimeSpan? retryAfter)
        : HttpRequestException($"The service answered {(int)status}.", null, status)
    {
        public TimeSpan? RetryAfter => retryAfter;
    }
}
```

`RateService.cs`:

```csharp
using Microsoft.Extensions.Logging;

namespace Rates.Core;

/// <summary>Rates to use, and how far to trust them.</summary>
public sealed record RateAnswer(RateTable Table, DateTimeOffset FetchedAt, bool IsStale);

/// <summary>Gives rates from the service, or the last good ones from disk when the service lets us down.</summary>
public sealed class RateService(RateClient client, string cachePath, TimeProvider time, ILogger<RateService> log)
{
    public static readonly TimeSpan FreshFor = TimeSpan.FromHours(6);
    public static readonly TimeSpan UsableFor = TimeSpan.FromDays(3);
    public static readonly TimeSpan RestAfterFailure = TimeSpan.FromMinutes(1);

    private readonly SemaphoreSlim _one = new(1, 1);
    private DateTimeOffset _restUntil = DateTimeOffset.MinValue;

    /// <exception cref="RatesUnavailableException">Neither the service nor the disk has rates that can be used.</exception>
    public async Task<RateAnswer> GetAsync(CancellationToken cancel = default)
    {
        await _one.WaitAsync(cancel);                       // one caller asks, the others wait for its answer
        try
        {
            var now = time.GetUtcNow();
            var cached = ReadCache(now);
            if (cached is not null && now - cached.FetchedAt < FreshFor)
                return cached;

            Exception problem;
            if (now < _restUntil)
            {
                problem = new TimeoutException("The service failed a moment ago and is being left alone.");
            }
            else
            {
                try
                {
                    string json = await client.FetchAsync(cancel);
                    var table = RateTable.Parse(json, DateOnly.FromDateTime(now.UtcDateTime));
                    WriteCache(json);
                    log.LogInformation("Fetched {Count} rates for {Date}", table.Count, table.Date);
                    return new RateAnswer(table, now, IsStale: false);
                }
                catch (Exception e) when (e is HttpRequestException or TimeoutException or BadReplyException)
                {
                    problem = e;
                    _restUntil = time.GetUtcNow() + RestAfterFailure;
                }
            }

            if (cached is null)
                throw new RatesUnavailableException("There are no exchange rates to use right now.", problem);
            log.LogWarning("Using rates from {FetchedAt:u}: {Problem}", cached.FetchedAt, problem.Message);
            return cached with { IsStale = true };
        }
        finally
        {
            _one.Release();
        }
    }

    /// <summary>The last good reply, or null if there is none, it's too old, or the file is damaged.</summary>
    private RateAnswer? ReadCache(DateTimeOffset now)
    {
        try
        {
            if (!File.Exists(cachePath)) return null;
            var fetchedAt = new DateTimeOffset(File.GetLastWriteTimeUtc(cachePath), TimeSpan.Zero);
            if (now - fetchedAt > UsableFor || fetchedAt > now + TimeSpan.FromMinutes(5)) return null;
            var table = RateTable.Parse(File.ReadAllText(cachePath), DateOnly.FromDateTime(fetchedAt.UtcDateTime));
            return new RateAnswer(table, fetchedAt, IsStale: false);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or BadReplyException)
        {
            log.LogWarning("Ignoring the saved rates: {Problem}", e.Message);
            return null;
        }
    }

    /// <summary>Replaces the file in one step. Failing to save is a pity, not a reason to refuse the caller.</summary>
    private void WriteCache(string json)
    {
        string temp = $"{cachePath}.{Guid.NewGuid():N}.tmp";
        try
        {
            File.WriteAllText(temp, json);
            File.SetLastWriteTimeUtc(temp, time.GetUtcNow().UtcDateTime);
            File.Move(temp, cachePath, overwrite: true);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.LogWarning("Could not save the rates: {Problem}", e.Message);
            try { File.Delete(temp); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
    }
}
```
:::

:::solution Rates.Cli
```csharp
using System.Globalization;
using Microsoft.Extensions.Logging;
using Rates.Core;

if (args is not [var amountText, var from, var to]
    || !decimal.TryParse(amountText, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var amount)
    || amount > 1_000_000_000_000m)
{
    Console.Error.WriteLine("usage: rates AMOUNT FROM TO     for example: rates 100 USD GBP");
    return 2;
}

using var logs = LoggerFactory.Create(b => b.AddSimpleConsole(o => o.SingleLine = true)
    .AddConsole(o => o.LogToStandardErrorThreshold = LogLevel.Trace));
using var http = new HttpClient
{
    BaseAddress = new Uri(Environment.GetEnvironmentVariable("RATES_URL") ?? "http://localhost:5099/"),
    Timeout = Timeout.InfiniteTimeSpan,                     // RateClient has its own, stricter limits
    MaxResponseContentBufferSize = RateClient.MaxReplyBytes,
};
var service = new RateService(new RateClient(http, TimeProvider.System), "rates.json", TimeProvider.System,
    logs.CreateLogger<RateService>());

try
{
    var answer = await service.GetAsync();
    decimal result = answer.Table.Convert(amount, from.ToUpperInvariant(), to.ToUpperInvariant());
    Console.WriteLine(string.Create(CultureInfo.InvariantCulture,
        $"{amount:0.00} {from.ToUpperInvariant()} = {result:0.00} {to.ToUpperInvariant()}   (rates of {answer.Table.Date:yyyy-MM-dd})"));
    if (answer.IsStale)
        Console.WriteLine($"Careful: these rates were fetched {answer.FetchedAt:yyyy-MM-dd HH:mm} UTC. The service isn't giving usable answers.");
    return 0;
}
catch (UnknownCurrencyException e)
{
    Console.Error.WriteLine(e.Message);
    return 2;
}
catch (RatesUnavailableException e)
{
    Console.Error.WriteLine($"{e.Message} {e.InnerException?.Message}");
    return 1;
}
```
:::

:::solution Rates.Tests
`FlakyService.cs`:

```csharp
using System.Net;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Time.Testing;
using Rates.Core;

namespace Rates.Tests;

/// <summary>A pretend rate service. Each request gets the next behaviour from the script; the last one repeats.</summary>
public sealed class FlakyService : HttpMessageHandler
{
    public delegate Task<HttpResponseMessage> Behaviour(CancellationToken cancel);

    public const string Good = """{"base":"EUR","date":"2026-12-22","rates":{"USD":1.25,"GBP":0.80}}""";
    public static readonly DateTimeOffset Noon = new(2026, 12, 22, 12, 0, 0, TimeSpan.Zero);

    public List<Behaviour> Script { get; set; } = [Says(Good)];
    public List<DateTimeOffset> Requests { get; } = [];
    public FakeTimeProvider Time { get; } = new(Noon);
    public string Cache { get; } = Path.Combine(Directory.CreateTempSubdirectory("rates").FullName, "rates.json");

    public static Behaviour Says(string body) => _ => Task.FromResult(new HttpResponseMessage { Content = new StringContent(body) });
    public static Behaviour Fails(HttpStatusCode code) => _ => Task.FromResult(new HttpResponseMessage(code));
    public static Behaviour Unreachable => _ => throw new HttpRequestException("Connection refused");
    public static Behaviour Hangs => async cancel => { await Task.Delay(Timeout.Infinite, cancel); return new(); };

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancel)
    {
        Requests.Add(Time.GetUtcNow());
        return Script[Math.Min(Requests.Count, Script.Count) - 1](cancel);
    }

    public RateClient Client() => new(
        new HttpClient(this, disposeHandler: false)
        {
            BaseAddress = new Uri("http://rates.test/"),
            Timeout = Timeout.InfiniteTimeSpan,
            MaxResponseContentBufferSize = RateClient.MaxReplyBytes,
        }, Time);

    public RateService Service() => new(Client(), Cache, Time, NullLogger<RateService>.Instance);

    public Task<string> Fetch() => Run(Client().FetchAsync(TestContext.Current.CancellationToken));
    public Task<RateAnswer> Get(RateService service) => Run(service.GetAsync(TestContext.Current.CancellationToken));

    /// <summary>Waits for the task while making the clock run, so ten seconds pass in a few milliseconds.</summary>
    public async Task<T> Run<T>(Task<T> task)
    {
        for (int i = 0; i < 1000 && !task.IsCompleted; i++)
        {
            Time.Advance(TimeSpan.FromMilliseconds(100));
            await Task.WhenAny(task, Task.Delay(1));
        }
        Assert.True(task.IsCompleted, "still waiting after 100 seconds");
        return await task;
    }
}
```

`RateClientTests.cs`:

```csharp
using System.Net;
using Rates.Core;
using static Rates.Tests.FlakyService;

namespace Rates.Tests;

public class RateClientTests
{
    private readonly FlakyService _service = new();

    [Fact]
    public async Task Passing_trouble_is_retried()
    {
        _service.Script = [Unreachable, Fails(HttpStatusCode.ServiceUnavailable), Hangs, Says(Good)];
        Assert.Equal(Good, await _service.Fetch());
        Assert.Equal(4, _service.Requests.Count);
    }

    [Theory]
    [InlineData(HttpStatusCode.NotFound)]
    [InlineData(HttpStatusCode.Unauthorized)]
    public async Task A_refusal_is_not_retried(HttpStatusCode code)
    {
        _service.Script = [Fails(code)];
        await Assert.ThrowsAnyAsync<HttpRequestException>(() => _service.Fetch());
        Assert.Single(_service.Requests);
    }

    [Fact]
    public async Task It_gives_up_after_four_attempts()
    {
        _service.Script = [Unreachable];
        await Assert.ThrowsAsync<HttpRequestException>(() => _service.Fetch());
        Assert.Equal(RateClient.MaxAttempts, _service.Requests.Count);
    }

    [Fact]
    public async Task Retry_after_is_respected()
    {
        _service.Script = [_ =>
        {
            var busy = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
            busy.Headers.RetryAfter = new(TimeSpan.FromSeconds(3));
            return Task.FromResult(busy);
        }, Says(Good)];
        await _service.Fetch();
        Assert.True(_service.Requests[1] - _service.Requests[0] >= TimeSpan.FromSeconds(3));
    }

    [Fact]
    public async Task A_wait_longer_than_the_limit_ends_in_a_timeout()
    {
        _service.Script = [_ =>
        {
            var busy = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
            busy.Headers.RetryAfter = new(TimeSpan.FromHours(1));
            return Task.FromResult(busy);
        }];
        await Assert.ThrowsAsync<TimeoutException>(() => _service.Fetch());
        Assert.Single(_service.Requests);
    }

    [Fact]
    public async Task A_huge_reply_is_refused_once()
    {
        _service.Script = [Says(new string(' ', RateClient.MaxReplyBytes + 1))];
        await Assert.ThrowsAsync<HttpRequestException>(() => _service.Fetch());
        Assert.Single(_service.Requests);
    }

    [Fact]
    public async Task Cancelling_is_not_a_timeout()
    {
        _service.Script = [Hangs];
        using var cancel = new CancellationTokenSource();
        var fetch = _service.Client().FetchAsync(cancel.Token);
        cancel.Cancel();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => fetch);
    }
}
```

`RateServiceTests.cs`:

```csharp
using Rates.Core;
using static Rates.Tests.FlakyService;

namespace Rates.Tests;

public class RateServiceTests
{
    private readonly FlakyService _service = new();

    [Fact]
    public async Task Fresh_rates_are_not_asked_for_again()
    {
        await _service.Get(_service.Service());
        var again = await _service.Get(_service.Service());      // a new service, as after a restart
        Assert.False(again.IsStale);
        Assert.Single(_service.Requests);
    }

    [Theory]
    [InlineData("<html>Welcome to the hotel Wi-Fi! Please log in.</html>")]
    [InlineData("""{"base":"EUR","date":"2026-12-22","rates":{"USD":0,"GBP":0.80}}""")]
    [InlineData("")]
    public async Task A_bad_reply_gives_old_rates_and_says_so(string bad)
    {
        _service.Script = [Says(Good), Says(bad)];
        var service = _service.Service();
        await _service.Get(service);
        _service.Time.Advance(TimeSpan.FromHours(7));

        var answer = await _service.Get(service);

        Assert.True(answer.IsStale);
        Assert.Equal(80m, answer.Table.Convert(125m, "USD", "GBP"));
        Assert.Equal(Good, File.ReadAllText(_service.Cache));               // the bad reply was not saved
    }

    [Fact]
    public async Task Rates_that_are_too_old_are_not_used()
    {
        _service.Script = [Says(Good), Unreachable];
        var service = _service.Service();
        await _service.Get(service);
        _service.Time.Advance(TimeSpan.FromDays(4));
        await Assert.ThrowsAsync<RatesUnavailableException>(() => _service.Get(service));
    }

    [Fact]
    public async Task A_service_that_is_down_is_left_alone_for_a_minute()
    {
        _service.Script = [Unreachable];
        var service = _service.Service();
        for (int i = 0; i < 20; i++)
            await Assert.ThrowsAsync<RatesUnavailableException>(() => _service.Get(service));
        Assert.Equal(RateClient.MaxAttempts, _service.Requests.Count);      // and not 80

        _service.Script = [Says(Good)];
        _service.Time.Advance(TimeSpan.FromMinutes(2));
        Assert.False((await _service.Get(service)).IsStale);
    }

    [Fact]
    public async Task Twenty_callers_make_one_request()
    {
        var service = _service.Service();
        var answers = await _service.Run(Task.WhenAll(Enumerable.Range(0, 20).Select(_ => service.GetAsync(TestContext.Current.CancellationToken))));
        Assert.Equal(20, answers.Length);
        Assert.Single(_service.Requests);
    }

    [Theory]
    [InlineData("{\"base\":\"EUR\",\"da")]                                   // half a file
    [InlineData("\0\0\0\0")]
    public async Task A_damaged_cache_is_ignored(string damage)
    {
        File.WriteAllText(_service.Cache, damage);
        File.SetLastWriteTimeUtc(_service.Cache, Noon.UtcDateTime);
        Assert.False((await _service.Get(_service.Service())).IsStale);
    }

    [Fact]
    public async Task A_cache_that_cannot_be_written_does_not_stop_anyone()
    {
        Directory.CreateDirectory(_service.Cache);                          // a folder where the file should go
        Assert.False((await _service.Get(_service.Service())).IsStale);
        Assert.Empty(Directory.GetFiles(Path.GetDirectoryName(_service.Cache)!));
    }
}
```

`ParseProperties.cs`:

```csharp
using System.Globalization;
using CsCheck;
using Rates.Core;

namespace Rates.Tests;

public class ParseProperties
{
    private static readonly DateOnly Today = new(2026, 12, 22);

    /// <summary>The promise: a table that makes sense, or BadReplyException, and nothing else.</summary>
    private static void Check(string reply)
    {
        try
        {
            var table = RateTable.Parse(reply, Today);
            Assert.InRange(table.Count, 1, 501);
        }
        catch (BadReplyException)
        {
        }
    }

    [Fact]
    public void Any_text() => Gen.String.Sample(Check);

    private static readonly Gen<string> Value = Gen.OneOf(
        Gen.OneOf("1.25", "0", "-1", "1e999", "1e-999", "null", "\"1.25\"", "[]", "{}", "NaN", "\"\\ud800\""),
        Gen.Double.Select(d => d.ToString(CultureInfo.InvariantCulture)),
        Gen.String[0, 5]);
    private static readonly Gen<string> Key = Gen.OneOf("USD", "usd", "EUR", "", "\\ud800", "base", "USD\\n");

    [Fact]
    public void Almost_a_reply() =>
        Gen.Select(Gen.OneOf("\"EUR\"", "\"USD\"", "null", "7", "\"\\ud800\""),
                   Gen.OneOf("\"2026-12-22\"", "\"2026-02-30\"", "\"0001-01-01\"", "\"9999-12-31\"", "null", "20261222"),
                   Gen.Select(Key, Value, (k, v) => $"\"{k}\":{v}").Array[0, 4])
           .Select((b, date, rates) => $$"""{ "base": {{b}}, "date": {{date}}, "rates": { {{string.Join(',', rates)}} } }""")
           .Sample(Check, iter: 20_000);

    [Fact]
    public void There_and_back_gives_the_same_amount() =>
        Gen.Select(Gen.Decimal[0.01m, 1_000_000m], Gen.Decimal[0.0001m, 1_000_000m]).Sample((amount, rate) =>
        {
            string json = string.Create(CultureInfo.InvariantCulture, $$"""{ "base": "EUR", "date": "2026-12-22", "rates": { "USD": {{rate}} } }""");
            var table = RateTable.Parse(json, Today);
            decimal back = table.Convert(table.Convert(amount, "EUR", "USD"), "USD", "EUR");
            Assert.InRange(back, amount - 0.0001m, amount + 0.0001m);
        });
}
```
:::

> [!CHALLENGE]
> The Web app of the [Expense Tracker](/tracks/csharp-guide/m30-capstone-expense-tracker) depends on its API. Stop the API while the web app is running, and note what a visitor sees on each page and how long it takes. Then decide per page: old data with a label, a clear message, or nothing. Add `AddStandardResilienceHandler()` where it helps, and think twice before you let it retry a POST.

## Quick reference

| Need | Use |
|---|---|
| A limit per attempt | `new CancellationTokenSource(limit, time)` |
| Cancel on any of several reasons | `CreateLinkedTokenSource(a, b)` |
| Find out who cancelled | `when (!cancel.IsCancellationRequested)` |
| Limit the size of a reply | `HttpClient.MaxResponseContentBufferSize` |
| Wait on a clock you can fake | `Task.Delay(wait, time, token)` |
| A pretend clock | `FakeTimeProvider` and `Advance` |
| A pretend service | your own `HttpMessageHandler` |
| Replace a file in one step | `File.Move(temp, path, overwrite: true)` |
| Random cases for a rule | `Gen....Sample(Check)` in CsCheck |

## Self-check

**Q1.** Why two time limits instead of one?

:::answer
The limit per attempt notices quickly that something hangs, so there's time to try again. The total limit protects the person who's waiting. With only the first, four slow attempts and their pauses add up. With only the second, one hanging attempt uses up all the time.
:::

**Q2.** Why isn't a bad reply retried here, although a 503 is?

:::answer
A 503 says "not now", which usually passes. A service that's up and sends a zero will most likely send the same zero again. Using the last good rates is quicker, and kinder to the service.
:::

**Q3.** What's wrong with `catch (Exception) { return lastGoodRates; }`?

:::answer
It also catches your own bugs and the caller's cancellation, and it tells nobody. The app would show old rates for weeks while everyone believes they're fresh. Catch the failures you expect, write a warning to the log, and label the answer as old.
:::

**Q4.** Why does the retry wait contain a random part?

:::answer
So that many clients don't come back at the same moment. After an outage, waits of exactly the same length turn a thousand clients into waves that hit the service together.
:::

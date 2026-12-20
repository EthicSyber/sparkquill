---
title: Dependency injection
group: .NET platform
summary: Constructor injection, registering services, singleton vs scoped vs transient, the host builder for console apps, keyed services, options and the common lifetime mistakes.
---
## The idea

A class says what it needs in its constructor. Something else (the **container**) builds it and hands those things in. Your class never writes `new SmtpMailer()`, so tests can pass a fake, and swapping implementations is one line.

```csharp
public interface IClock { DateTimeOffset Now { get; } }
public sealed class SystemClock : IClock { public DateTimeOffset Now => DateTimeOffset.Now; }

public sealed class Greeter(IClock clock, ILogger<Greeter> log)     // asks, doesn't build
{
    public string Greet(string name)
    {
        log.LogInformation("Greeting {Name}", name);
        return clock.Now.Hour < 12 ? $"Good morning, {name}" : $"Hello, {name}";
    }
}
```

## Registering services

```csharp
var builder = WebApplication.CreateBuilder(args);        // or Host.CreateApplicationBuilder(args)

builder.Services.AddSingleton<IClock, SystemClock>();
builder.Services.AddScoped<IHeroRepository, SqlHeroRepository>();
builder.Services.AddTransient<Greeter>();                  // a concrete class is fine too
builder.Services.AddHttpClient<WeatherClient>();           // typed HttpClient
builder.Services.AddDbContext<GameDb>(o => o.UseSqlite("Data Source=game.db"));
```

## Lifetimes

| Lifetime | One instance per | Use for |
|---|---|---|
| `Singleton` | the whole app | stateless helpers, caches, `IClock`, config |
| `Scoped` | web request (or a scope you create) | `DbContext`, unit-of-work, per-user state |
| `Transient` | every time it's asked for | small, cheap, stateless services |

> [!PITFALL]
> A singleton must never depend on a scoped service (it would keep one `DbContext` alive forever and share it between requests). In Development, ASP.NET Core checks this and throws "Cannot consume scoped service ... from singleton".

## Getting services out

```csharp
app.MapGet("/hello/{name}", (string name, Greeter greeter) => greeter.Greet(name));   // injected per call

using IServiceScope scope = app.Services.CreateScope();      // outside a request: make a scope
var db = scope.ServiceProvider.GetRequiredService<GameDb>();
```

`GetRequiredService<T>()` throws a clear error if `T` isn't registered; `GetService<T>()` returns `null`. Prefer constructor injection over either: calling the container yourself ("service locator") hides dependencies.

## A console app with DI

```csharp
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(args);   // config, logging, DI
builder.Services.AddSingleton<IClock, SystemClock>();
builder.Services.AddTransient<Greeter>();

using IHost host = builder.Build();
var greeter = host.Services.GetRequiredService<Greeter>();
Console.WriteLine(greeter.Greet("Ash"));
```

Needs the `Microsoft.Extensions.Hosting` package (web projects already have it).

## Keyed services

```csharp
builder.Services.AddKeyedSingleton<INotifier, EmailNotifier>("email");
builder.Services.AddKeyedSingleton<INotifier, SmsNotifier>("sms");

public sealed class Alerts([FromKeyedServices("sms")] INotifier notifier) { }
```

## Several implementations

```csharp
builder.Services.AddSingleton<IRule, NoBlankNames>();
builder.Services.AddSingleton<IRule, MaxLength>();

public sealed class Validator(IEnumerable<IRule> rules) { }    // gets both, in registration order
```

## Testing without a container

Because dependencies come in through the constructor, a unit test just passes fakes:

```csharp
sealed class FixedClock(DateTimeOffset now) : IClock { public DateTimeOffset Now => now; }

var greeter = new Greeter(new FixedClock(new(2026, 1, 1, 9, 0, 0, TimeSpan.Zero)), NullLogger<Greeter>.Instance);
Assert.Equal("Good morning, Ash", greeter.Greet("Ash"));
```

.NET 8+ ships `TimeProvider` as a built-in clock abstraction; see [dates and times](/reference/dates-and-times).

---
title: "A7: Logging, health checks and observability"
group: "Part 1: The web and APIs"
summary: ILogger and structured logging, log levels and filtering, health checks, and an introduction to OpenTelemetry traces and metrics.
decks: [http-status-codes]
---
## What you'll learn

- `ILogger<T>` and **structured** logging with message templates
- Log levels, categories, and filtering them in `appsettings.json`
- Scopes for context, and JSON logs for machines
- High-performance logging with `[LoggerMessage]`
- Health checks: liveness vs readiness, custom checks, JSON output
- Metrics with `System.Diagnostics.Metrics`
- OpenTelemetry: traces, metrics and logs, exported to the console or a collector

## Observability: answering "what is it doing?"

Once an API runs on a server, you can't set a breakpoint in it. **Observability** is everything that lets you understand it from the outside:

| Signal | Answers | In .NET |
|---|---|---|
| **Logs** | what happened, in words, with details | `ILogger` |
| **Metrics** | how much, how fast, how often (numbers over time) | `Meter`, counters, histograms |
| **Traces** | where the time went in one request, across services | `Activity` / OpenTelemetry |
| **Health checks** | is it alive, and ready for traffic? | `AddHealthChecks` |

You met `ILogger` and scopes briefly in A5; this module does it properly.

## Structured logging

```csharp
app.MapPost("/orders", (CreateOrder request, ILogger<Program> log) =>
{
    log.LogInformation("Creating order for {Customer}: {Quantity} x {Product}",
        request.Customer, request.Quantity, request.Product);
    // ...
});
```

The first argument is a **message template**, not an interpolated string. The logger keeps the named holes (`Customer`, `Quantity`, `Product`) as separate fields. In the console you see a sentence; in a log store (Seq, Elasticsearch, Azure Monitor, Grafana Loki) you can search `Customer = "Ada" AND Quantity > 5`.

> [!PITFALL]
> Don't write `log.LogInformation($"Creating order for {request.Customer}")`. The interpolated string is built **even when Information is switched off**, and the log store only sees one flat string, so you lose the fields. The compiler analyzer CA2254 warns about this.

## Levels and categories

| Level | Use for | Typical in production |
|---|---|---|
| `Trace` | very detailed, may include sensitive data | off |
| `Debug` | developer diagnostics | off |
| `Information` | normal milestones: "order 17 created" | on for your code |
| `Warning` | unusual but handled: retries, slow requests | on |
| `Error` | an operation failed | on |
| `Critical` | the app can't continue | on |

The **category** is the logger's name, usually the class: `ILogger<OrderService>` logs under `OrderService`. Filter by category in `appsettings.json`:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning",
      "OrderService": "Debug"
    }
  }
}
```

The most specific matching prefix wins. You can change levels per environment (`appsettings.Development.json`) or with environment variables (`Logging__LogLevel__Default=Debug`) without touching code.

## Scopes

A scope attaches fields to every log line written inside it:

```csharp
using (log.BeginScope("Order {OrderId}", order.Id))
{
    log.LogInformation("Payment authorised");
    log.LogInformation("Shipping label created");    // both carry OrderId
}
```

Scopes show up in the console only when enabled (`"IncludeScopes": true` under `Logging:Console`), and always in JSON output.

## JSON logs

Humans like sentences; log pipelines like JSON. Switch the console formatter:

```csharp
builder.Logging.AddJsonConsole(o =>
{
    o.IncludeScopes = true;
    o.TimestampFormat = "yyyy-MM-ddTHH:mm:ss.fffZ ";
    o.UseUtcTimestamp = true;
});
```

Each entry becomes one JSON object per line, with `Message`, `State` (your fields) and `Scopes`, which any log shipper can ingest.

## Fast logging with `[LoggerMessage]`

For hot paths, a source generator writes zero-allocation logging methods for you:

```csharp
public static partial class Log
{
    [LoggerMessage(Level = LogLevel.Information, Message = "Order {OrderId} created for {Customer}")]
    public static partial void OrderCreated(ILogger logger, int orderId, string customer);
}

Log.OrderCreated(log, order.Id, order.Customer);
```

It also gives each message a stable event id and keeps all your log messages in one place.

## Health checks

A load balancer or Kubernetes needs to know two different things:

- **Liveness**: is the process alive? If not, restart it. Keep this check trivial.
- **Readiness**: can it serve traffic *right now*? Database reachable, cache warm, disk not full. If not, stop sending requests but don't restart.

```csharp
builder.Services.AddHealthChecks()
    .AddCheck("self", () => HealthCheckResult.Healthy(), tags: ["live"])
    .AddCheck<StorageHealthCheck>("storage", tags: ["ready"]);

app.MapHealthChecks("/health/live", new() { Predicate = c => c.Tags.Contains("live") });
app.MapHealthChecks("/health/ready", new() { Predicate = c => c.Tags.Contains("ready") });
```

A custom check implements one method:

```csharp
public sealed class StorageHealthCheck(OrderService orders) : IHealthCheck
{
    public Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
        => Task.FromResult(orders.Count < 10_000
            ? HealthCheckResult.Healthy($"{orders.Count} orders stored")
            : HealthCheckResult.Degraded("Order store is nearly full"));
}
```

The endpoint returns `200` with `Healthy` or `Degraded`, and `503` with `Unhealthy`. Packages such as `AspNetCore.HealthChecks.SqlServer` and `.Redis` add ready-made checks; EF Core has `AddDbContextCheck<T>()` (A8).

> [!WARNING]
> Health endpoints are public by default. Keep their output short (no connection strings, versions or hostnames), or require auth on the detailed one.

## Metrics

Metrics are cheap numbers you aggregate over time: requests per second, error rate, order sizes. .NET has the API built in:

```csharp
using System.Diagnostics.Metrics;

public sealed class OrderMetrics
{
    public const string MeterName = "OrderApi";
    private readonly Counter<long> _created;
    private readonly Histogram<int> _quantity;

    public OrderMetrics(IMeterFactory meters)
    {
        var meter = meters.Create(MeterName);
        _created = meter.CreateCounter<long>("orders.created", unit: "{order}");
        _quantity = meter.CreateHistogram<int>("orders.quantity", unit: "{item}");
    }

    public void Created(string product, int quantity)
    {
        _created.Add(1, new KeyValuePair<string, object?>("product", product));
        _quantity.Record(quantity);
    }
}
```

| Instrument | For |
|---|---|
| `Counter<T>` | things that only go up: requests, orders, errors |
| `UpDownCounter<T>` | things that go up and down: items in a queue, open connections |
| `Histogram<T>` | distributions: durations, sizes (gives percentiles) |
| `ObservableGauge<T>` | a value you read on demand: memory, temperature |

ASP.NET Core already publishes its own metrics (`http.server.request.duration`, active requests, …). Watch them live with the `dotnet-counters` tool:

```bash
dotnet tool install --global dotnet-counters
dotnet-counters monitor -n MyApi --counters Microsoft.AspNetCore.Hosting,OrderApi
```

## OpenTelemetry

**OpenTelemetry** (OTel) is the vendor-neutral standard for exporting logs, metrics and traces. You instrument once, then send the data to the console, to an OpenTelemetry Collector, or to any backend (Jaeger, Prometheus, Grafana, Azure Monitor, Datadog…), by configuration.

```bash
dotnet add package OpenTelemetry.Extensions.Hosting
dotnet add package OpenTelemetry.Instrumentation.AspNetCore
dotnet add package OpenTelemetry.Exporter.Console
dotnet add package OpenTelemetry.Exporter.OpenTelemetryProtocol
```

```csharp
builder.Services.AddOpenTelemetry()
    .ConfigureResource(r => r.AddService("order-api"))
    .WithTracing(t => t.AddAspNetCoreInstrumentation().AddConsoleExporter())
    .WithMetrics(m => m.AddAspNetCoreInstrumentation().AddMeter(OrderMetrics.MeterName).AddConsoleExporter());
```

A **trace** is the story of one request; each step is a **span** with a start, a duration and attributes. When your API calls another service, the trace id travels in the `traceparent` header, so a tracing UI can show the whole chain. For local development, the .NET Aspire dashboard is an easy OTLP backend: run it in a container and point `OTEL_EXPORTER_OTLP_ENDPOINT` at it.

> [!HINT]
> Start with logs and health checks; they cover most day-one questions. Add metrics when you need dashboards and alerts, and traces when requests cross several services.

## Practice

**1.** Rewrite this line properly: `log.LogWarning($"Slow request {path} took {ms}ms");`

:::solution
```csharp
log.LogWarning("Slow request {Path} took {ElapsedMs} ms", path, ms);
```
The template is constant, the values become searchable fields, and nothing is formatted if warnings are filtered out.
:::

**2.** Your API depends on a payment provider that's down. Should `/health/live` fail? Should `/health/ready`?

:::answer
Liveness should stay healthy: restarting your app won't fix the provider, and restarting all instances at once can turn an outage into a bigger one. Readiness can report Degraded or Unhealthy so traffic shifts elsewhere, or (if the app can still do useful work) stay Healthy while the affected feature returns a clear error.
:::

## Project: Instrument the Order API

> [!PROJECT]
> Start from your A6 Order API (keep `OrderService`, the exceptions and the handler) and make it observable:
> 1. Log every order created, shipped and cancelled with a message template, using `[LoggerMessage]` methods, and wrap each request about an order in a scope with its `OrderId`.
> 2. Logs come out as JSON when `Logging:Json` is `true` in configuration, and as normal console text otherwise.
> 3. Add `/health/live` and `/health/ready`; readiness includes a custom check on the order store, and both answer with a small JSON body listing each check.
> 4. Count orders created per product and record order quantities with a `Meter`.
> 5. When `Telemetry:Console` is `true`, export traces and metrics with OpenTelemetry's console exporter.

:::hint
`OrderService` needs a public `Count` for the health check, and the logger and metrics injected through its constructor. Register `OrderMetrics` as a singleton; `IMeterFactory` is already in DI.
:::

:::hint
For the JSON health response, set `ResponseWriter` on `HealthCheckOptions` to a method that writes `report.Status` and `report.Entries.Select(e => new { name = e.Key, status = e.Value.Status.ToString(), e.Value.Description })` with `WriteAsJsonAsync`.
:::

:::solution Project solution
`Program.cs`:

```csharp
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

var builder = WebApplication.CreateBuilder(args);

if (builder.Configuration.GetValue<bool>("Logging:Json"))
{
    builder.Logging.ClearProviders();
    builder.Logging.AddJsonConsole(o => { o.IncludeScopes = true; o.UseUtcTimestamp = true; });
}

builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = ctx =>
    {
        ctx.ProblemDetails.Instance = $"{ctx.HttpContext.Request.Method} {ctx.HttpContext.Request.Path}";
        ctx.ProblemDetails.Extensions["traceId"] = ctx.HttpContext.TraceIdentifier;
    });
builder.Services.AddExceptionHandler<DomainExceptionHandler>();
builder.Services.AddSingleton<OrderMetrics>();
builder.Services.AddSingleton<OrderService>();

builder.Services.AddHealthChecks()
    .AddCheck("self", () => HealthCheckResult.Healthy("Running"), tags: ["live"])
    .AddCheck<OrderStoreHealthCheck>("order-store", tags: ["ready"]);

if (builder.Configuration.GetValue<bool>("Telemetry:Console"))
{
    builder.Services.AddOpenTelemetry()
        .ConfigureResource(r => r.AddService("order-api"))
        .WithTracing(t => t.AddAspNetCoreInstrumentation().AddConsoleExporter())
        .WithMetrics(m => m.AddAspNetCoreInstrumentation().AddMeter(OrderMetrics.MeterName)
            .AddConsoleExporter((_, reader) => reader.PeriodicExportingMetricReaderOptions.ExportIntervalMilliseconds = 5000));
}

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();

app.MapHealthChecks("/health/live", new HealthCheckOptions
{
    Predicate = c => c.Tags.Contains("live"), ResponseWriter = HealthJson.WriteAsync,
});
app.MapHealthChecks("/health/ready", new HealthCheckOptions
{
    Predicate = c => c.Tags.Contains("ready"), ResponseWriter = HealthJson.WriteAsync,
});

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

app.Run();
```

`Observability.cs`:

```csharp
using System.Diagnostics.Metrics;
using Microsoft.Extensions.Diagnostics.HealthChecks;

public static partial class Log
{
    [LoggerMessage(EventId = 1001, Level = LogLevel.Information, Message = "Order {OrderId} created: {Quantity} x {Product} for {Customer}")]
    public static partial void OrderCreated(ILogger logger, int orderId, string customer, string product, int quantity);

    [LoggerMessage(EventId = 1002, Level = LogLevel.Information, Message = "Order status {From} -> {To}")]
    public static partial void StatusChanged(ILogger logger, OrderStatus from, OrderStatus to);

    [LoggerMessage(EventId = 1003, Level = LogLevel.Warning, Message = "Rejected status change to {To}: order is {Current}")]
    public static partial void StatusRejected(ILogger logger, OrderStatus to, OrderStatus current);
}

public sealed class OrderMetrics
{
    public const string MeterName = "OrderApi";
    private readonly Counter<long> _created;
    private readonly Histogram<int> _quantity;

    public OrderMetrics(IMeterFactory meters)
    {
        var meter = meters.Create(MeterName);
        _created = meter.CreateCounter<long>("orders.created", unit: "{order}", description: "Orders created");
        _quantity = meter.CreateHistogram<int>("orders.quantity", unit: "{item}", description: "Items per order");
    }

    public void Created(string product, int quantity)
    {
        _created.Add(1, new KeyValuePair<string, object?>("product", product));
        _quantity.Record(quantity);
    }
}

public sealed class OrderStoreHealthCheck(OrderService orders) : IHealthCheck
{
    private const int Capacity = 10_000;

    public Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        int count = orders.Count;
        return Task.FromResult(count switch
        {
            >= Capacity => HealthCheckResult.Unhealthy("Order store is full"),
            >= Capacity * 9 / 10 => HealthCheckResult.Degraded($"Order store is {count * 100 / Capacity}% full"),
            _ => HealthCheckResult.Healthy($"{count} orders stored"),
        });
    }
}

public static class HealthJson
{
    public static Task WriteAsync(HttpContext http, HealthReport report) =>
        http.Response.WriteAsJsonAsync(new
        {
            status = report.Status.ToString(),
            checks = report.Entries.Select(e => new { name = e.Key, status = e.Value.Status.ToString(), e.Value.Description }),
        });
}
```

`OrderService.cs` (the A6 version, now with logging, metrics and `Count`):

```csharp
public sealed class OrderService(ILogger<OrderService> log, OrderMetrics metrics)
{
    private static readonly HashSet<string> Limited = new(StringComparer.OrdinalIgnoreCase) { "Console", "GPU" };
    private readonly Lock _gate = new();
    private readonly Dictionary<int, Order> _orders = [];
    private int _nextId;

    public int Count { get { lock (_gate) return _orders.Count; } }

    public Order Create(CreateOrder r)
    {
        if (Limited.Contains(r.Product!) && r.Quantity > 10)
            throw new BusinessRuleException($"{r.Product} is limited to 10 per order.");
        Order order;
        lock (_gate)
        {
            order = new Order(++_nextId, r.Customer!.Trim(), r.Product!.Trim(), r.Quantity, OrderStatus.Placed);
            _orders[order.Id] = order;
        }
        using (log.BeginScope("Order {OrderId}", order.Id))
            Log.OrderCreated(log, order.Id, order.Customer, order.Product, order.Quantity);
        metrics.Created(order.Product, order.Quantity);
        return order;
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
        using var scope = log.BeginScope("Order {OrderId}", id);
        lock (_gate)
        {
            var order = Get(id);
            if (order.Status == to) return order;
            if (order.Status != from)
            {
                Log.StatusRejected(log, to, order.Status);
                throw new ConflictException($"Order {id} is {order.Status.ToString().ToLowerInvariant()} and can't be {to.ToString().ToLowerInvariant()}.");
            }
            Log.StatusChanged(log, order.Status, to);
            return _orders[id] = order with { Status = to };
        }
    }
}
```

`Order`, `CreateOrder`, the exception classes and `DomainExceptionHandler` are unchanged from A6. Try it:

```bash
Logging__Json=true dotnet run
curl -s -X POST localhost:5000/orders -H 'Content-Type: application/json' -d '{"customer":"Ada","product":"Desk","quantity":2}'
curl -s -X POST localhost:5000/orders/1/ship
curl -s localhost:5000/health/ready
```

The health check answers:

```json
{
  "status": "Healthy",
  "checks": [
    {
      "name": "order-store",
      "status": "Healthy",
      "description": "1 orders stored"
    }
  ]
}
```

And one of the JSON log lines (formatted here for reading; it's one line in the console):

```json
{
  "EventId": 1001,
  "LogLevel": "Information",
  "Category": "OrderService",
  "Message": "Order 1 created: 2 x Desk for Ada",
  "State": {
    "OrderId": 1,
    "Customer": "Ada",
    "Product": "Desk",
    "Quantity": 2,
    "{OriginalFormat}": "Order {OrderId} created: {Quantity} x {Product} for {Customer}"
  },
  "Scopes": [
    {
      "Message": "SpanId:2bd48dfb0954c375, TraceId:5b2537a533ace72acc5f0d27ac67e7a5, ParentId:0000000000000000",
      "SpanId": "2bd48dfb0954c375",
      "TraceId": "5b2537a533ace72acc5f0d27ac67e7a5",
      "ParentId": "0000000000000000"
    },
    {
      "Message": "ConnectionId:0HNQUVGPKRB4U",
      "ConnectionId": "0HNQUVGPKRB4U"
    },
    {
      "Message": "RequestPath:/orders RequestId:0HNQUVGPKRB4U:00000001",
      "RequestId": "0HNQUVGPKRB4U:00000001",
      "RequestPath": "/orders"
    },
    {
      "Message": "Order 1",
      "OrderId": 1,
      "{OriginalFormat}": "Order {OrderId}"
    }
  ]
}
```

Run with `Telemetry__Console=true` to see a span printed for every request (`Activity.DisplayName: POST /orders/`, its duration and status code) and, every 5 seconds, the `orders.created` counter per product and the `orders.quantity` histogram.
:::

> [!CHALLENGE]
> Run the Aspire dashboard locally (`docker run --rm -p 18888:18888 -p 4317:18889 mcr.microsoft.com/dotnet/aspire-dashboard`), replace the console exporters with `.AddOtlpExporter()`, and watch your traces, metrics and structured logs in a browser.

## Quick reference

| You want | Write |
|---|---|
| A logger | inject `ILogger<MyClass>` |
| A structured message | `log.LogInformation("Order {OrderId} paid", id)` |
| Context on many lines | `using (log.BeginScope("Order {OrderId}", id)) { … }` |
| Fast, generated logging | `[LoggerMessage(Level = …, Message = "…")] static partial void X(ILogger l, …);` |
| JSON logs | `builder.Logging.AddJsonConsole()` |
| Filter by category | `"Logging": { "LogLevel": { "MyNamespace": "Debug" } }` |
| Health checks | `AddHealthChecks().AddCheck<T>("name", tags: [...])`, `MapHealthChecks("/health")` |
| A metric | `meterFactory.Create("Name").CreateCounter<long>("thing.count")` |
| OpenTelemetry | `AddOpenTelemetry().WithTracing(…).WithMetrics(…)` |

## Self-check

**Q1.** Why use a message template instead of string interpolation in log calls?

:::answer
The template keeps each value as a separate, searchable field, and the message is only formatted if that level is enabled. Interpolation always builds the string and flattens the fields into text.
:::

**Q2.** What's the difference between liveness and readiness?

:::answer
Liveness asks "is the process alive, or should it be restarted?" and should check almost nothing. Readiness asks "can it serve requests right now?" and checks dependencies; failing it takes the instance out of rotation without restarting it.
:::

**Q3.** Which metric instrument fits "request duration", and why?

:::answer
A `Histogram`, because you care about the distribution (median, 95th and 99th percentile), not just a total. ASP.NET Core already records `http.server.request.duration` as one.
:::

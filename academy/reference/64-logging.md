---
title: Logging
group: .NET platform
summary: ILogger, log levels, structured message templates, scopes, configuring levels per category, the LoggerMessage source generator, and when to add Serilog or OpenTelemetry.
---
## Logging from a class

```csharp
public sealed class SaveService(ILogger<SaveService> log)
{
    public void Save(string slot, int bytes)
    {
        log.LogInformation("Saved slot {Slot} ({Bytes} bytes)", slot, bytes);
        if (bytes > 1_000_000)
            log.LogWarning("Save {Slot} is large: {Bytes} bytes", slot, bytes);
    }
}
```

`ILogger<T>` comes from DI in any host-based app. The category is the class name, so you can tune levels per class.

## Message templates, not interpolation

```csharp
log.LogInformation("Player {Player} reached level {Level}", name, level);   // ✅ structured
log.LogInformation($"Player {name} reached level {level}");                 // ❌ string built every time, fields lost
```

With a template, `Player` and `Level` are kept as **named fields**. A structured sink (Seq, Application Insights, OpenTelemetry, JSON console) can then search `Level > 10`.

## Levels

| Level | Use for |
|---|---|
| `Trace` | step-by-step detail, off in production |
| `Debug` | developer diagnostics |
| `Information` | normal milestones: started, saved, request handled |
| `Warning` | unexpected but handled: retrying, slow, near a limit |
| `Error` | an operation failed; pass the exception: `log.LogError(ex, "Save {Slot} failed", slot)` |
| `Critical` | the app can't continue |

## Configuring levels

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning",
      "PocketQuest.SaveService": "Debug"
    }
  }
}
```

```csharp
builder.Logging.ClearProviders();
builder.Logging.AddSimpleConsole(o => { o.SingleLine = true; o.TimestampFormat = "HH:mm:ss "; });
builder.Logging.AddJsonConsole();             // one JSON object per line, for log shippers
```

## Scopes

```csharp
using (log.BeginScope("Request {RequestId}", requestId))
{
    log.LogInformation("Loading");    // carries RequestId too, when the provider shows scopes
}
```

## High-performance logging

```csharp
public static partial class Log
{
    [LoggerMessage(Level = LogLevel.Information, Message = "Saved slot {Slot} ({Bytes} bytes)")]
    public static partial void Saved(ILogger logger, string slot, int bytes);
}

Log.Saved(log, slot, bytes);    // no boxing, no parsing the template at run time
```

## Logging in a tiny console app

```csharp
using Microsoft.Extensions.Logging;

using ILoggerFactory factory = LoggerFactory.Create(b => b.AddSimpleConsole().SetMinimumLevel(LogLevel.Debug));
ILogger log = factory.CreateLogger("Tool");
log.LogDebug("Starting with {Count} files", args.Length);
```

Needs the `Microsoft.Extensions.Logging.Console` package.

## Going further

- **Serilog**: rich sinks (files with rolling, Seq, Elasticsearch) via `Serilog.AspNetCore`.
- **OpenTelemetry**: logs, traces and metrics together via `OpenTelemetry.Extensions.Hosting`.

> [!PITFALL]
> Never log passwords, tokens or full personal data. Log an id instead.

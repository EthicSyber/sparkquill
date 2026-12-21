---
title: Configuration and options
group: .NET platform
summary: appsettings.json, environment variables, command-line arguments and user secrets, the order they override each other, and binding sections to typed options with validation.
---
## Where settings come from

`WebApplication.CreateBuilder` and `Host.CreateApplicationBuilder` load these, **later ones winning**:

1. `appsettings.json`
2. `appsettings.{Environment}.json` (for example `appsettings.Development.json`)
3. User secrets (Development only)
4. Environment variables
5. Command-line arguments

```json
// appsettings.json
{
  "Game": {
    "Title": "Pocket Quest",
    "MaxPlayers": 4,
    "Difficulty": "Normal"
  },
  "ConnectionStrings": { "Main": "Data Source=game.db" },
  "Logging": { "LogLevel": { "Default": "Information" } }
}
```

## Reading values

```csharp
IConfiguration config = builder.Configuration;

string? title = config["Game:Title"];                        // ":" walks into sections
int max = config.GetValue<int>("Game:MaxPlayers", 2);         // with a default
string? conn = config.GetConnectionString("Main");
```

## Overriding without editing files

| Source | Key for `Game:MaxPlayers` |
|---|---|
| environment variable | `Game__MaxPlayers=8` (two underscores) |
| command line | `dotnet run -- --Game:MaxPlayers 8` |
| user secrets | `dotnet user-secrets set "Game:MaxPlayers" 8` |

The environment comes from `DOTNET_ENVIRONMENT` (or `ASPNETCORE_ENVIRONMENT` for web apps): `Development`, `Staging` or `Production` (the default).

## Typed options

```csharp
public sealed class GameOptions
{
    public const string Section = "Game";

    [Required] public string Title { get; set; } = "";
    [Range(1, 16)] public int MaxPlayers { get; set; } = 2;
    public Difficulty Difficulty { get; set; } = Difficulty.Normal;
}

builder.Services.AddOptions<GameOptions>()
    .Bind(builder.Configuration.GetSection(GameOptions.Section))
    .ValidateDataAnnotations()
    .ValidateOnStart();                       // bad config fails at start-up, not at 3 a.m.
```

```csharp
public sealed class Lobby(IOptions<GameOptions> options)
{
    private readonly GameOptions _o = options.Value;
    public bool IsFull(int players) => players >= _o.MaxPlayers;
}
```

| Interface | Lifetime | Reloads when the file changes? |
|---|---|---|
| `IOptions<T>` | singleton | no |
| `IOptionsSnapshot<T>` | scoped (per request) | yes |
| `IOptionsMonitor<T>` | singleton | yes, plus an `OnChange` callback |

## Console apps without a host

```csharp
using Microsoft.Extensions.Configuration;

IConfiguration config = new ConfigurationBuilder()
    .SetBasePath(AppContext.BaseDirectory)
    .AddJsonFile("appsettings.json", optional: true)
    .AddEnvironmentVariables()
    .AddCommandLine(args)
    .Build();

var game = config.GetSection("Game").Get<GameOptions>() ?? new GameOptions();
```

Needs `Microsoft.Extensions.Configuration.Json`, `.EnvironmentVariables`, `.CommandLine` and `.Binder`; the host packages include them all. Set `appsettings.json` to copy to the output folder (see [project files](/reference/nuget-and-project-files)).

> [!PITFALL]
> Never commit secrets to `appsettings.json`. Use user secrets in development, and environment variables or a vault (Azure Key Vault, AWS Secrets Manager) in production.

> [!NOTE]
> The options pattern gives you one typed class filled from `appsettings.json`, environment variables and the command line, and `ValidateOnStart` stops the app at start-up if a setting is wrong.

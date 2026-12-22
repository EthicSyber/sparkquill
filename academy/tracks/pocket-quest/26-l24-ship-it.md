---
title: "L24: Ship it"
group: "Arc 5: Real .NET"
summary: dotnet publish, single-file, Native AOT and Docker.
---
## Why

"Send me the game!" says a friend. You could send the source code. Then they'd install the .NET SDK, open a terminal, and type `dotnet run --project src/PocketQuest.Cli`. They won't.

**Publishing** turns a project into something that runs on another computer. There are several ways, and they differ in size, in speed, and in what the other computer must have. The console game and the server have different needs, so in this lesson each one gets its own answer.

## Pseudocode

- Publish the console game four ways, and compare.
- Make it a **native** program that starts in a blink. Two places in the code have to change for that.
- Put the server in a **container** that runs the same everywhere.
- Give the server a health check, so that something can watch over it.

## Walkthrough

This lesson starts from the end of L23.

### Step 1: Four ways to publish

`-r` names the system it's for: `osx-arm64` for a Mac with an M chip, `win-x64` for most Windows computers, `linux-x64` for most servers.

```bash
# 1. needs .NET on the other computer
dotnet publish src/PocketQuest.Cli -o out/small

# 2. brings .NET along
dotnet publish src/PocketQuest.Cli -r linux-x64 --self-contained -o out/complete

# 3. the same, in one file
dotnet publish src/PocketQuest.Cli -r linux-x64 --self-contained -p:PublishSingleFile=true -o out/single

# 4. compiled to machine code
dotnet publish src/PocketQuest.Cli -r linux-x64 -p:PublishAot=true -o out/native
```

`dotnet publish` makes a **Release** build, with all optimizations on. Add `out/` to your `.gitignore`.

The last one stops with errors, and you'll fix them in the next step. This is where it ends up, measured on one Linux computer:

| | Size | Needs .NET installed? | Time until the first prompt |
|---|---|---|---|
| 1. Framework-dependent | 3.2 MB | yes | 195 ms |
| 2. Self-contained | 83 MB | no | 193 ms |
| 3. Single file | 76 MB | no | 208 ms |
| 4. Native AOT | 7 MB | no | 15 ms |

`appsettings.json` and `maps` stay next to the program in each case. They're meant to be edited.

### Step 2: Make the game native

The errors are warnings, really. Your `TreatWarningsAsErrors` made them count:

```text
IL2026: Using member 'System.Text.Json.JsonSerializer.Deserialize<TValue>(Stream, JsonSerializerOptions)' which has 'RequiresUnreferencedCodeAttribute' can break functionality when trimming application code.
```

Don't switch them off. If you do, the game builds, starts, and plays. Then it saves:

```text
Unhandled exception. System.InvalidOperationException: Reflection-based serialization has been disabled for this application. Either use the source generator APIs or explicitly configure the 'JsonSerializerOptions.TypeInfoResolver' property.
```

The serializer usually finds out *while the program runs* what a `SaveGame` looks like. That's called **reflection**, and a native program doesn't have what it needs for it. So let the compiler do that work beforehand. In Core:

```csharp
using System.Text.Json.Serialization;

namespace PocketQuest.Core;

// The compiler writes the code that turns these types into JSON and back, so nothing has to be looked up while the game runs.
[JsonSourceGenerationOptions(
    WriteIndented = true,
    IgnoreReadOnlyProperties = true,
    RespectNullableAnnotations = true,
    RespectRequiredConstructorParameters = true)]
[JsonSerializable(typeof(SaveGame))]
[JsonSerializable(typeof(HeroState))]
public sealed partial class SaveJson : JsonSerializerContext;
```

In `SaveFile.cs`, delete `Options`, and use the generated type instead:

```csharp
await JsonSerializer.SerializeAsync(stream, game, SaveJson.Default.SaveGame);
```

```csharp
SaveGame? game = JsonSerializer.Deserialize(stream, SaveJson.Default.SaveGame);
```

The server's `QuestDb` does the same with `SaveJson.Default.HeroState`. The files look exactly as before, so old saves still load. Your tests check that.

The second place is the check of the settings, which reads attributes by reflection. There's a generator for that too:

```csharp
using Microsoft.Extensions.Options;

namespace PocketQuest.Cli;

// The compiler reads the attributes on GameSettings and writes the checks.
[OptionsValidator]
public sealed partial class GameSettingsValidator : IValidateOptions<GameSettings>;
```

In `Program.cs`, take out `.ValidateDataAnnotations()`, and add:

```csharp
builder.Services.AddSingleton<IValidateOptions<GameSettings>, GameSettingsValidator>();
```

The `Microsoft.Extensions.Options.DataAnnotations` package can go. In the project file, say that this program is native:

```xml
<PropertyGroup>
  <OutputType>Exe</OutputType>
  <PublishAot>true</PublishAot>
</PropertyGroup>
```

```bash
dotnet publish src/PocketQuest.Cli -r linux-x64 -o out/native
```

No warnings this time. Native AOT also needs your system's own build tools: Xcode's command line tools on a Mac, the C++ workload of Visual Studio on Windows, `clang` and `zlib1g-dev` on Ubuntu.

### Step 3: A health check for the server

```bash
dotnet add src/PocketQuest.Server package Microsoft.Extensions.Diagnostics.HealthChecks.EntityFrameworkCore
```

```csharp
builder.Services.AddHealthChecks().AddDbContextCheck<QuestDb>();
```

```csharp
app.MapHealthChecks("/health");    // "are you well?", for whatever watches over the server
```

It answers `Healthy` with a 200, or `Unhealthy` with a 503 if the database can't be reached.

### Step 4: `Dockerfile`, next to the solution

```dockerfile
# Build with the SDK...
FROM mcr.microsoft.com/dotnet/sdk:11.0 AS build
WORKDIR /source

# The project files first. As long as they don't change, Docker remembers the downloaded packages.
COPY Directory.Build.props ./
COPY src/PocketQuest.Core/PocketQuest.Core.csproj src/PocketQuest.Core/
COPY src/PocketQuest.Server/PocketQuest.Server.csproj src/PocketQuest.Server/
RUN dotnet restore src/PocketQuest.Server

COPY src/PocketQuest.Core src/PocketQuest.Core
COPY src/PocketQuest.Server src/PocketQuest.Server
RUN dotnet publish src/PocketQuest.Server --no-restore -o /app
RUN mkdir /data

# ...and ship only the result.
FROM mcr.microsoft.com/dotnet/aspnet:11.0-resolute-chiseled
WORKDIR /app
COPY --from=build /app .
COPY --from=build --chown=$APP_UID /data /data
ENV ConnectionStrings__Quest="Data Source=/data/quest.db"
USER $APP_UID
EXPOSE 8080
ENTRYPOINT ["dotnet", "PocketQuest.Server.dll"]
```

and a `.dockerignore`, so your own builds and database stay out:

```text
**/bin
**/obj
**/*.db*
.git
```

### Step 5: Build it, run it

```bash
docker build -t quest-server:1.0 .
docker run -d --name quest -p 127.0.0.1:8090:8080 -v quest-data:/data \
  --read-only --tmpfs /tmp --cap-drop ALL quest-server:1.0
```

```bash
curl http://127.0.0.1:8090/health
curl http://127.0.0.1:8090/heroes -H "Content-Type: application/json" -d '{"name":"Ari"}'
curl http://127.0.0.1:8090/battle -H "Content-Type: application/json" -d '{"heroId":1,"enemy":"Goblin"}'
```

```text
Healthy
{"id":1,"name":"Ari","hp":40,"maxHp":40,"gold":0,"weapon":null,"isAlive":true}
{"won":true,"rounds":3,"hpLeft":32,"goldWon":71,"loot":null}
```

Now throw the container away and start a new one:

```bash
docker stop quest
docker rm quest
docker run -d --name quest -p 127.0.0.1:8090:8080 -v quest-data:/data \
  --read-only --tmpfs /tmp --cap-drop ALL quest-server:1.0
curl http://127.0.0.1:8090/heroes
```

```text
[{"id":1,"name":"Ari","gold":71,"isAlive":true,"victories":1}]
```

Ari is still there.

## How it works

### Two ways to become machine code

Normally, your C# is compiled to **IL**, a language no processor speaks. When the program runs, the **JIT** (just-in-time) compiler translates each method the first time it's called. That's why one `.dll` runs on a Mac and on Windows, and also why the start is slow.

**AOT** (ahead of time) does all of that on *your* computer. The result is machine code for one system. It starts at once and needs no .NET. The compiler also follows every call and leaves out whatever nobody uses, called **trimming**. That's how 83 MB became 7.

### The limits of AOT

What the compiler can't see, it leaves out. Code that looks up types by name, or makes new code while it runs, doesn't work. The answer is nearly always a **source generator**: the compiler writes the code beforehand. You've used them three times now: `[LoggerMessage]`, `JsonSerializerContext` and `[OptionsValidator]`.

You also build once for each system, and on that kind of system: a Mac program on a Mac.

The server isn't native, because EF Core isn't ready for it. With EF Core 11.0.1 it does build, with a list of warnings, and then stops at once:

```text
Unhandled exception. System.InvalidOperationException: Model building is not supported when publishing with NativeAOT. Use a compiled model.
```

A server that runs for weeks doesn't mind 200 ms at the start. Choose what the program needs, not what's newest.

> [!PITFALL]
> **Never silence a trimming warning because the program seems to work.** It worked here too, until the first save. Test the *published* program, along all its paths: play, save, load, a broken file.

### What's in the container

An **image** is a snapshot of a small file system: your program, .NET, and just enough Linux. A **container** is a running copy. Yours is made in two stages. The first has the SDK (1.25 GB) and does the work. Only its result goes into the second, and the finished image is 279 MB.

`resolute-chiseled` is a *chiseled* image: Ubuntu 26.04 with everything cut away that .NET doesn't need. There isn't even a shell. Whoever breaks in finds no tools:

```text
exec: "sh": executable file not found in $PATH
```

The order of the lines saves you time. Docker keeps the result of each step, and starts again at the first one that changed. The project files change rarely, so the packages are only downloaded again when they do.

### Give it as little as it needs

- `USER $APP_UID`: not the administrator, even inside.
- `--read-only`: nobody can change the program. Only `/data` and `/tmp` can be written to.
- `--cap-drop ALL`: none of Linux's special rights.
- `-p 127.0.0.1:8090:8080`: only your own computer can reach it. In front of the internet you'd put a **reverse proxy**, which does HTTPS.

### What changes, and what stays

A container is thrown away with every new version. Whatever must last goes in a **volume**, `quest-data`. And whatever differs from place to place comes from outside, through the settings layers from L20: `ConnectionStrings__Quest` is just an environment variable. So the image you tested is, byte for byte, the image that runs.

> [!NOTE]
> The server has no logins. Anybody who can reach it can send your heroes to the dragon. Before you put it on the internet, add authentication: see [ASP.NET A11](/tracks/aspnet/a11-authentication) and [A12](/tracks/aspnet/a12-authorization).

> [!INTERVIEW]
> "Framework-dependent or self-contained?" Small and patched along with the machine's .NET, or large and independent of it, but then *you* have to publish again for each security fix. "What do you give up with Native AOT?" Reflection that the compiler can't follow, code made at run time, and one build for all systems. You get a fast start, less memory and a small file.

> [!CHALLENGE]
> 1. Write a GitHub Actions workflow that runs the tests, and then builds the native game on Linux, macOS and Windows.
> 2. Think about it: you've got version 1.1 of the server, with a new migration. In which order do you make a backup, stop the old container and start the new one? What do you do if 1.1 doesn't work?

> [!CHECK]
> - Your friend has no .NET. Which of the four ways work?
> - Why does the native game need a `JsonSerializerContext`?
> - Why are there two `FROM` lines?
> - The container is deleted. Where is Ari?

## Solution: three systems, one workflow

Try the challenge before reading this.

**1.** `.github/workflows/release.yml`:

```yaml
name: Release
on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-dotnet@v6
        with:
          dotnet-version: 11.0.x
      - run: dotnet test

  build:
    needs: test
    strategy:
      matrix:
        include:
          - { os: ubuntu-latest, rid: linux-x64 }
          - { os: macos-latest, rid: osx-arm64 }
          - { os: windows-latest, rid: win-x64 }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-dotnet@v6
        with:
          dotnet-version: 11.0.x
      - run: dotnet publish src/PocketQuest.Cli -r ${{ matrix.rid }} -o out
      - uses: actions/upload-artifact@v7
        with:
          name: pocket-quest-${{ matrix.rid }}
          path: out
```

`needs: test` means that nothing is built if a test fails. The **matrix** runs the same job three times, each on its own system, since a native program has to be built where it will run.

**2.** Stop the old container first, so that nothing changes while you copy. Then back up `quest-data`, start 1.1, and check `/health` and a real request. If it's no good: stop it, **put the backup back**, and start `quest-server:1.0` again. The backup matters, because 1.1 has already changed the tables, and 1.0 might not understand them. That's also why images have version numbers. With only `latest`, there'd be no 1.0 to go back to.

## Checkpoint

L24 done, and so is Pocket Quest. You started with `class Hero` and a number for its HP. Now you have a dungeon with saved games, a library of rules with 34 tests, a native program that starts in 15 milliseconds, and a server in a container, all from the same rules.

Where next? Build something of your own. Take the smallest version that's any fun, and let what it needs tell you what to learn. If you'd like more practice first, [Sentinel](/tracks/sentinel) uses the same ideas for a security tool, and the [ASP.NET Core](/tracks/aspnet) track goes much deeper into servers.

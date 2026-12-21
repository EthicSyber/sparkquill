---
title: dotnet CLI and project files
group: .NET platform
summary: The commands you use every day, what's in a .csproj, solutions, references and NuGet packages.
---
## Everyday commands

| Command | What it does |
|---|---|
| `dotnet new console -n Name` | create a console app in `Name/` |
| `dotnet new list` | show all templates (console, classlib, web, blazor, xunit…) |
| `dotnet build` | compile; shows errors and warnings |
| `dotnet run` | build and run the project in this folder |
| `dotnet run -- a b c` | pass `a b c` to your program's `args` |
| `dotnet watch` | re-run (or hot-reload) on every save |
| `dotnet test` | run test projects |
| `dotnet format` | fix whitespace and style |
| `dotnet clean` | delete build output |
| `dotnet publish -c Release` | produce a deployable build |
| `dotnet --info` / `--list-sdks` | show installed SDKs and runtimes |

## The project file

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>                 <!-- Exe = runnable; omit for a library -->
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>       <!-- auto-imports System, System.Linq, ... -->
    <Nullable>enable</Nullable>                   <!-- null checking: always on -->
    <WarningsAsErrors>nullable</WarningsAsErrors> <!-- optional: null warnings fail the build -->
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Spectre.Console" Version="0.49.1" />
    <ProjectReference Include="..\Game.Core\Game.Core.csproj" />
  </ItemGroup>
</Project>
```

The SDK attribute picks the project kind: `Microsoft.NET.Sdk` (console or library), `Microsoft.NET.Sdk.Web` (ASP.NET Core and Blazor).

## Solutions and libraries

```bash
dotnet new sln -n PocketQuest
dotnet new classlib -n PocketQuest.Core
dotnet new console  -n PocketQuest.Cli
dotnet new xunit    -n PocketQuest.Tests

dotnet sln add PocketQuest.Core PocketQuest.Cli PocketQuest.Tests
dotnet add PocketQuest.Cli   reference PocketQuest.Core
dotnet add PocketQuest.Tests reference PocketQuest.Core
```

A **solution** (`.sln` or `.slnx`) groups projects; a **project** builds one assembly (`.dll`); a **class library** is a project other projects reference.

## NuGet packages

```bash
dotnet add package Spectre.Console     # adds a PackageReference
dotnet remove package Spectre.Console
dotnet list package --outdated
```

> [!NOTE]
> `dotnet add package` downloads the package *and* records it in the `.csproj` in one step. Packages are restored per project, so there's no separate environment to activate.

> [!PITFALL]
> "Couldn't find a project to run" means you're not in the folder with the `.csproj` (or there are several). Use `cd`, or `dotnet run --project path/to/App.csproj`.

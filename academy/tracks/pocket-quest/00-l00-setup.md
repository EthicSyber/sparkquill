---
title: "L0: Setup"
group: "Arc 0: Setup"
summary: Install the .NET 11 SDK, create a console app, run it, and learn what each file in the project is for.
labs: [dotnet-cli-workflow]
---
## Why

Before the game can exist, you need the tools that turn C# into a running program, and a project for the code to live in.

## Pseudocode

- Install the .NET SDK and check the version.
- Create a console project called `PocketQuest`.
- Run it, then change what it prints.
- Look at each file the template created.

## Step by step

### Step 1: Install the SDK

Download the **.NET 11 SDK** from [dot.net](https://dotnet.microsoft.com/download) (on a Mac with Apple Silicon, pick the Arm64 installer). Then check it in a terminal:

```bash
dotnet --version     # 11.0.xxx
dotnet --list-sdks   # every SDK you have installed
```

### Step 2: Create and run the project

```bash
dotnet new console -n PocketQuest   # creates the PocketQuest/ folder
cd PocketQuest
dotnet run                          # build + run in one step
```

You should see `Hello, World!`.

### Step 3: Open it in an editor

Use **VS Code** with the **C# Dev Kit** extension, or **JetBrains Rider**. Open the `PocketQuest` folder, not a single file, so the editor finds the project.

## What each file is for

| File | What it is | Python equivalent |
|---|---|---|
| `PocketQuest.csproj` | Project file: target framework, settings, package references | `pyproject.toml` |
| `Program.cs` | Entry point: the code that runs first | `main.py` / `if __name__ == "__main__":` |
| `bin/` | Compiled output (`PocketQuest.dll`) | no equivalent: Python isn't compiled ahead of time |
| `obj/` | Build scratch files; never edit them | `__pycache__/` |

The project file is short:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
```

- `TargetFramework`: which .NET version the app runs on.
- `ImplicitUsings`: automatically imports common namespaces like `System` and `System.Linq`, so you don't write `using System;` in every file.
- `Nullable`: turns on compiler checks for null (lesson L5). Always leave this on.

## Top-level statements

`Program.cs` contains just one line:

```csharp
Console.WriteLine("Hello, World!");
```

There's no `class Program` and no `static void Main`. The compiler writes those for you. This is called *top-level statements*, and only one file in a project may use it.

> [!PYTHON]
> This feels like a Python script: code at the top of a file just runs. The difference is that C# compiles the whole project first, so a type error *anywhere* stops the program from running at all.

## .NET vs C#

- **C#** is the language you write.
- **.NET** is the platform: the runtime that executes your code, the standard libraries (`Console`, `List<T>`, `File`…), and the SDK tools (`dotnet` CLI).
- **SDK** = the tools for building. **Runtime** = what's needed to run an already-built app.

## Commands you'll use constantly

```bash
dotnet build          # compile only; shows errors and warnings
dotnet run            # build, then run
dotnet watch          # re-run automatically when you save a file
dotnet format         # fix spacing and style
dotnet clean          # delete build output
```

> [!PITFALL]
> Run `dotnet` commands from the folder that contains the `.csproj`. From anywhere else you'll get "Couldn't find a project to run."

> [!CHALLENGE]
> 1. Change `Program.cs` so it prints `Welcome to Pocket Quest!` on one line and your name on the next.
> 2. Run `dotnet build`, find `PocketQuest.dll` inside `bin/Debug/net11.0/`, and run it directly with `dotnet bin/Debug/net11.0/PocketQuest.dll`.

> [!CHECK]
> - What's the difference between `dotnet build` and `dotnet run`?
> - What would the compiler generate for you if `Program.cs` had no `Main` method?
> - What does `ImplicitUsings` save you from writing?

## Checkpoint

L0 done: the SDK is installed, `PocketQuest` runs, and you know what `.csproj`, `Program.cs`, `bin` and `obj` are. Next: **L1, A Hero is born**.

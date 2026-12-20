---
title: NuGet and project files in depth
group: .NET platform
summary: Package references, central package management, Directory.Build.props, useful MSBuild properties, user secrets, and file-based apps you run with dotnet run app.cs.
---
The basics are in [dotnet CLI and project files](/reference/cli-and-projects). This page covers what you reach for once a project grows.

## Package commands

```bash
dotnet add package Serilog                       # latest stable
dotnet add package Serilog --version 4.*         # a version range
dotnet add package Some.Lib --prerelease
dotnet list package                              # what's referenced
dotnet list package --outdated                   # what has updates
dotnet list package --vulnerable --include-transitive
dotnet restore                                   # download everything (build does this for you)
```

Find packages on nuget.org, and check the download count, last release date and licence before you depend on one.

## Central package management

With several projects, keep every version in one file at the repository root:

```xml
<!-- Directory.Packages.props -->
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
  </PropertyGroup>
  <ItemGroup>
    <PackageVersion Include="Spectre.Console" Version="0.49.1" />
    <PackageVersion Include="Humanizer" Version="2.14.1" />
  </ItemGroup>
</Project>
```

```xml
<!-- each .csproj then names the package without a version -->
<PackageReference Include="Spectre.Console" />
```

## Shared settings: Directory.Build.props

MSBuild reads `Directory.Build.props` from the project's folder and every parent folder. Put settings every project shares there:

```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
  </PropertyGroup>
</Project>
```

## Properties worth knowing

| Property | What it does |
|---|---|
| `<RootNamespace>` / `<AssemblyName>` | default namespace / output file name |
| `<Version>` | package and assembly version, e.g. `1.4.0` |
| `<TreatWarningsAsErrors>` | any warning fails the build |
| `<NoWarn>CS1591</NoWarn>` | silence a specific warning |
| `<GenerateDocumentationFile>` | build XML docs from `///` comments |
| `<InvariantGlobalization>` | smaller app that ignores culture data |
| `<PublishAot>` / `<PublishTrimmed>` | native AOT / trim unused code on publish |
| `<UserSecretsId>` | enable user secrets (below) |
| `<IsPackable>` | whether `dotnet pack` makes a `.nupkg` |

## Including files

```xml
<ItemGroup>
  <None Update="data\levels.json" CopyToOutputDirectory="PreserveNewest" />   <!-- copy next to the .dll -->
  <EmbeddedResource Include="Templates\*.txt" />                              <!-- bake into the assembly -->
  <Compile Remove="Old\**" />                                                 <!-- don't compile a folder -->
</ItemGroup>
```

## User secrets

Keep API keys out of source control during development:

```bash
dotnet user-secrets init
dotnet user-secrets set "Weather:ApiKey" "abc123"
dotnet user-secrets list
```

Secrets live in your user profile, not the repository, and `builder.Configuration["Weather:ApiKey"]` reads them in Development. See [configuration](/reference/configuration-and-options).

## File-based apps (.NET 10+)

A single `.cs` file can run with no project at all:

```csharp
// hello.cs
#:package Humanizer@2.*
using Humanizer;

Console.WriteLine(TimeSpan.FromMinutes(90).Humanize());   // "1 hour, 30 minutes"
```

```bash
dotnet run hello.cs                  # restore, build and run
dotnet project convert hello.cs      # grow it into a normal project later
```

On macOS and Linux add `#!/usr/bin/env dotnet` as the first line and `chmod +x hello.cs` to run it like a script.

## Making your own package

```bash
dotnet pack -c Release                     # bin/Release/MyLib.1.0.0.nupkg
dotnet nuget push bin/Release/*.nupkg --source https://api.nuget.org/v3/index.json --api-key $KEY
```

Set `<PackageId>`, `<Version>`, `<Authors>`, `<Description>`, `<PackageLicenseExpression>MIT</PackageLicenseExpression>` and `<PackageReadmeFile>` first.

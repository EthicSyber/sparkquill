---
title: "How to: publish and share an app"
group: How to
summary: Framework-dependent vs self-contained builds, single-file and Native AOT, runtime identifiers for Windows, macOS and Linux, trimming, and putting a web app in a container.
---
`dotnet run` is for development. To give someone your app, **publish** it.

## The options

| Kind | Command | Needs .NET installed? | Size |
|---|---|---|---|
| framework-dependent | `dotnet publish -c Release` | yes | tiny |
| self-contained | `dotnet publish -c Release -r osx-arm64 --self-contained` | no | ~70 MB |
| single file | add `-p:PublishSingleFile=true` | no (with self-contained) | one big file |
| Native AOT | add `-p:PublishAot=true` | no | small, starts instantly |

Output lands in `bin/Release/net11.0/<rid>/publish/`.

## Runtime identifiers (RIDs)

| Machine | RID |
|---|---|
| Mac with Apple silicon (M1–M4) | `osx-arm64` |
| Intel Mac | `osx-x64` |
| Windows PC | `win-x64` (or `win-arm64`) |
| Linux PC or server | `linux-x64` (or `linux-arm64`, `linux-musl-x64` for Alpine) |

## A one-file app for each platform

```bash
for rid in osx-arm64 win-x64 linux-x64; do
  dotnet publish -c Release -r $rid --self-contained -p:PublishSingleFile=true -o dist/$rid
done
```

Settings can live in the `.csproj` instead of the command line:

```xml
<PropertyGroup>
  <PublishSingleFile>true</PublishSingleFile>
  <SelfContained>true</SelfContained>
  <InvariantGlobalization>true</InvariantGlobalization>   <!-- smaller if you don't need culture data -->
</PropertyGroup>
```

## Native AOT

```xml
<PublishAot>true</PublishAot>
```

```bash
dotnet publish -c Release -r osx-arm64
```

Compiles to a native executable: fast start, low memory, no JIT. The catch: code that relies on reflection (some JSON and DI setups, dynamic loading) needs source generators or won't work. The build prints **trim/AOT warnings**; treat them as errors. You generally have to publish on the same OS you target (build macOS binaries on a Mac).

## Trimming

`-p:PublishTrimmed=true` removes unused framework code from self-contained builds. Same reflection caveats as AOT; test the published app, not just `dotnet run`.

## macOS: the quarantine prompt

A downloaded unsigned binary is blocked by Gatekeeper. For your own machine:

```bash
xattr -d com.apple.quarantine ./MyApp
chmod +x ./MyApp
```

To share widely, sign and notarise it with an Apple Developer account.

## A web app in a container

The SDK can build an image without a Dockerfile:

```bash
dotnet publish -c Release --os linux --arch x64 /t:PublishContainer
docker run -p 8080:8080 myapp:latest
```

Set `<ContainerRepository>` and `<ContainerImageTag>` in the `.csproj` to name it. ASP.NET Core containers listen on port 8080 by default.

## Checklist before you share

- `dotnet publish` with `-c Release`, never Debug.
- Run the **published** output once on a clean machine or VM.
- Keep secrets out of `appsettings.json` (see [configuration](/reference/configuration-and-options)).
- Put the version in the `.csproj` (`<Version>1.2.0</Version>`) and print it with `--version`.

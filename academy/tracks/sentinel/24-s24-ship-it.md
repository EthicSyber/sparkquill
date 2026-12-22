---
title: "S24: Ship it"
group: "Arc 5: Sentinel as a service"
summary: Publish, containerize and run Sentinel as a service.
---
## Why

So far Sentinel runs with `dotnet run`, from source, on your machine, in the Development environment that S23 warned about. That's how software is written, not how it's run. Shipping it means answering the questions an IT team asks before they let anything onto a server:

- **What exactly do we install?** One file, a folder, an image? Does the server need .NET?
- **What does it run as, and what can it touch?** Root? Can it change its own files? What happens if someone breaks into it?
- **Where do the secrets go?** Not in the image, not in a settings file in git, not in the environment where `docker inspect` shows them.
- **How do we know it's working?** And when it isn't, what do we do at 3 a.m. without calling you?

This lesson ships both of Sentinel's programs. The `Sentinel` command-line scanner becomes a single **native** program with Native AOT: no .NET needed to run it, and it starts in a fraction of the time. The service becomes a **container image** built on a minimal base with no shell and a non-root user, run read-only with its secrets as files and its database in a volume, with **health checks** and a **runbook** the IT team can follow without you.

## Pseudocode

- CLI: make `Sentinel.Core` declare itself AOT-compatible; fix what the compiler then warns about; publish with `PublishAot`.
- Service: read secrets from files in `/run/secrets`; add `/health/live` and `/health/ready`; quieten Data Protection.
- Publish the service for Linux, put it in a chiseled ASP.NET Core image, run it with Compose: HTTPS on 8443, a volume for the database, the log mounted read-only, and every hardening switch on.
- Write the runbook: install, check, back up, upgrade, rotate keys, what each warning means.

## Code

This lesson starts from the end of S23, including its challenge. You need Docker (Docker Desktop, OrbStack or Docker Engine, with Compose) for the service, and for Native AOT on a Mac the Xcode command line tools (`xcode-select --install`); on Linux, `clang` and the `zlib` development package.

### Step 1: is the scanner ready for Native AOT?

**Native AOT** (ahead-of-time) compiles the program to machine code when you publish, instead of when it runs. The result is one native file: no .NET runtime needed on the machine, almost no startup time, less memory. The price: nothing may depend on generating or discovering code while running, which is what reflection-based JSON does.

Ask the compiler to check. In `Sentinel.Core/Sentinel.Core.csproj`, inside the `PropertyGroup`:

```xml
    <!-- S24: Sentinel.Core promises to work in programs compiled ahead of time; every build checks it. -->
    <IsAotCompatible>true</IsAotCompatible>
```

and in `Sentinel/Sentinel.csproj`:

```xml
    <!-- S24: dotnet publish compiles Sentinel to a native program (Native AOT). Builds warn about
         anything that wouldn't work that way. -->
    <PublishAot>true</PublishAot>
```

`dotnet build` now finds the problem:

```text
Sentinel.Core/JsonAlertSink.cs(13,24): warning IL3050: Using member 'System.Text.Json.Serialization.JsonStringEnumConverter.JsonStringEnumConverter()' which has 'RequiresDynamicCodeAttribute' can break functionality when AOT compiling. JsonStringEnumConverter cannot be statically analyzed and requires runtime code generation. Applications should use the generic JsonStringEnumConverter<TEnum> instead.
Sentinel.Core/JsonAlertSink.cs(22,52): warning IL2026: Using member 'System.Text.Json.JsonSerializer.Serialize<TValue>(TValue, JsonSerializerOptions)' which has 'RequiresUnreferencedCodeAttribute' can break functionality when trimming application code. JSON serialization and deserialization might require types that cannot be statically analyzed. Use the overload that takes a JsonTypeInfo or JsonSerializerContext, or make sure all of the required types are preserved.
Sentinel.Core/JsonAlertSink.cs(22,52): warning IL3050: Using member 'System.Text.Json.JsonSerializer.Serialize<TValue>(TValue, JsonSerializerOptions)' which has 'RequiresDynamicCodeAttribute' can break functionality when AOT compiling. JSON serialization and deserialization might require types that cannot be statically analyzed and might need runtime code generation. Use System.Text.Json source generation for native AOT applications.
```

`JsonAlertSink` (the S16 export) builds its JSON serializer by reflection while running. Ignore the warnings, publish anyway, and the native program works until the first scan with a JSON export:

```text
Unhandled exception: System.InvalidOperationException: Reflection-based serialization has been disabled for this application. Either use the source generator APIs or explicitly configure the 'JsonSerializerOptions.TypeInfoResolver' property.
```

### Step 2: generate the JSON code at build time

S16's challenge did this for reading `sentinel.json`. Do the same for writing the export. `Sentinel.Core/JsonAlertSink.cs`:

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Sentinel;

// All alerts of a scan as one JSON array, for other programs to read.
public sealed class JsonAlertSink(string path) : IAlertSink
{
    private readonly List<Alert> _alerts = [];

    public void Write(Alert alert) => _alerts.Add(alert);

    // The whole file is rewritten with this scan's alerts: it's an export, not an evidence log
    // (FileAlertSink, S7, is the one that only ever appends).
    // S24: the serializer comes from AlertJsonContext, written at build time, so this works when
    // Sentinel is compiled ahead of time.
    public void Flush() => File.WriteAllText(path, JsonSerializer.Serialize(_alerts, AlertJsonContext.Default.ListAlert));
}

// S24: the JSON writing code for the export, generated at build time like SentinelJsonContext.
// The options are the ones JsonAlertSink used to build at run time.
[JsonSourceGenerationOptions(
    WriteIndented = true,
    PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase,
    UseStringEnumConverter = true)]   // "Severity": "High", not 2
[JsonSerializable(typeof(List<Alert>))]
internal partial class AlertJsonContext : JsonSerializerContext;
```

The build has no warnings now. Publish for your machine's platform (`osx-arm64` on an Apple silicon Mac, `linux-x64`, `win-x64`; this run is on Linux):

```text
$ dotnet publish Sentinel -c Release -r linux-x64 -o publish/cli
  Sentinel -> publish/cli/

$ du -h publish/cli/*
4.6M	publish/cli/Sentinel
64K	publish/cli/Sentinel.Core.pdb
8.4M	publish/cli/Sentinel.dbg

$ cd Sentinel
$ ../publish/cli/Sentinel scan data/auth.log | tail -4
  Possible account takeover             5 keys
  Credential stuffing                   3 keys
  Scripted client                       0 keys
  Login from blocklisted address        0 keys
```

`Sentinel` is the whole program. (`Sentinel.dbg` holds debugging symbols: keep it with the release, but don't install it.) Its console output and `alerts.json` are byte-for-byte what the normal build gives.

### Step 3: the service reads secrets from files

In `Program.cs`, straight after `CreateBuilder`:

```csharp
// Secrets in production (S24): one file per setting, the way Docker and Kubernetes hand them to a
// container. A file /run/secrets/Api__Keys__0__Key holds the value of Api:Keys:0:Key. The folder
// doesn't exist on a development machine, where user secrets do the job.
builder.Configuration.AddKeyPerFile("/run/secrets", optional: true);
```

### Step 4: health checks

`Sentinel.Service/HealthChecks.cs`:

```csharp
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Options;
using Sentinel.Service.Data;

namespace Sentinel.Service;

// S24: can Sentinel do its job right now? Asked by whatever runs it (Docker, Kubernetes, a load
// balancer, a monitoring system) and by the IT team. Each check answers Healthy, Degraded or
// Unhealthy; the endpoint answers with the worst of them.

// The database: can we open it and run a query?
public sealed class DatabaseHealthCheck(IDbContextFactory<SentinelDb> databases) : IHealthCheck
{
    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancel = default)
    {
        await using SentinelDb db = await databases.CreateDbContextAsync(cancel);
        return await db.Database.CanConnectAsync(cancel)
            ? HealthCheckResult.Healthy()
            : HealthCheckResult.Unhealthy("Can't open the database");
    }
}

// The watched log: is it there, and has anything been written to it lately?
public sealed class LogFileHealthCheck(IOptions<WatchOptions> watch, IOptions<SentinelConfig> settings, TimeProvider time) : IHealthCheck
{
    public Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancel = default)
    {
        var file = new FileInfo(watch.Value.LogPath);
        if (!file.Exists)
            return Task.FromResult(HealthCheckResult.Unhealthy("The watched log is missing"));

        // Quiet for longer than quietAfterSeconds: still working, but maybe blind (S17).
        TimeSpan quiet = time.GetUtcNow() - file.LastWriteTimeUtc;
        return Task.FromResult(quiet > TimeSpan.FromSeconds(settings.Value.QuietAfterSeconds)
            ? HealthCheckResult.Degraded($"No new lines for {quiet.TotalMinutes:0} minutes")
            : HealthCheckResult.Healthy());
    }
}
```

In `Program.cs`, after `AddHostedService<ScanWorker>()`:

```csharp
// Health checks (S24), both run for /health/ready.
builder.Services.AddHealthChecks()
    .AddCheck<DatabaseHealthCheck>("database", tags: ["ready"])
    .AddCheck<LogFileHealthCheck>("log", tags: ["ready"]);
```

and after `app.MapCasesApi();` (with `using Microsoft.AspNetCore.Diagnostics.HealthChecks;` at the top):

```csharp
// Health (S24). The only endpoints anyone may call without a key: they answer one word
// (Healthy, Degraded or Unhealthy) and nothing else. "live" runs no checks: if the process can
// answer, it's alive. "ready" runs the checks: should it be sent work?
app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false }).AllowAnonymous();
app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = check => check.Tags.Contains("ready") }).AllowAnonymous();
```

S23's test says every endpoint needs authorization, and now two don't. That's what the test is for: make the exception explicit. In `SecurityTests.cs`, add the list and filter by it:

```csharp
    // S24: the only endpoints anyone may call without a key. Adding one means adding it here,
    // on purpose, where a reviewer will see it.
    private static readonly string[] Anonymous = ["/health/live", "/health/ready"];

    [Fact]
    public void Every_endpoint_requires_authorization()
    {
        var endpoints = _app.Services.GetRequiredService<EndpointDataSource>().Endpoints.OfType<RouteEndpoint>()
            .Where(e => !Anonymous.Contains(e.RoutePattern.RawText)).ToList();
        // … the rest as before
```

and test what the open endpoints say:

```csharp
    [Theory]
    [InlineData("/health/live")]
    [InlineData("/health/ready")]
    public async Task Health_needs_no_key_and_says_one_word(string path)
    {
        var response = await _app.Client().GetAsync(path, Cancel);
        string body = await response.Content.ReadAsStringAsync(Cancel);
        Assert.Contains(body, new[] { "Healthy", "Degraded", "Unhealthy" });
        Assert.Equal("nosniff", response.Headers.GetValues("X-Content-Type-Options").Single());
    }
```

80 tests pass. Finally, in `appsettings.json` under `LogLevel`:

```json
      // ASP.NET Core sets up Data Protection (keys for cookies and tokens) whether or not an app
      // uses it, and warns that its keys aren't saved. Sentinel has no cookies or tokens (S24).
      "Microsoft.AspNetCore.DataProtection": "Error",
```

### Step 5: the image

Create a `deploy` folder in the solution. `deploy/Dockerfile`:

```dockerfile
# Sentinel's service as a container image. Build the app first (see RUNBOOK.md):
#   dotnet publish ../Sentinel.Service -c Release -o app
# then: docker compose build

# A "chiseled" .NET image: the ASP.NET Core runtime and the few system libraries it needs.
# No shell, no package manager, and a non-root user called app, so there's very little in
# it for an attacker to use.
FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled

WORKDIR /app
COPY app/ ./

# The database folder, owned by app: the only place the container writes to.
COPY --chown=app:app --chmod=700 data/ /data/

USER app
EXPOSE 8443
ENTRYPOINT ["dotnet", "Sentinel.Service.dll"]
```

`deploy/data/README.txt`, so the folder exists to be copied:

```text
Sentinel's database lives in this folder: sentinel.db, created on first start.
```

and `deploy/.gitignore`:

```text
# Built by dotnet publish.
app/
# Keys and the TLS private key: never in git.
secrets/
backups/
```

### Step 6: how it runs

`deploy/compose.yaml`:

```yaml
# Sentinel's service, as the IT team runs it. See RUNBOOK.md.
services:
  sentinel:
    image: sentinel:1.0
    build: .
    restart: unless-stopped
    ports:
      - "127.0.0.1:8443:8443"   # this machine only; see RUNBOOK.md to let log shippers in
    environment:
      # Settings that aren't secret. The names are configuration keys with ":" written as "__".
      Urls: "https://+:8443"
      ASPNETCORE_HTTP_PORTS: ""   # the image's default plain-HTTP port: off
      ConnectionStrings__Sentinel: "Data Source=/data/sentinel.db"
      Watch__LogPath: /watch/live.log
      Sentinel__allowlist: /watch/allow.txt
      Sentinel__blocklist: /watch/block.txt
      Api__Keys__0__Name: shipper-web01
      Api__Keys__0__Role: ingest
      Api__Keys__1__Name: analyst-sam
      Api__Keys__1__Role: analyst
      Kestrel__Certificates__Default__Path: /certs/tls.crt
      Kestrel__Certificates__Default__KeyPath: /certs/tls.key
    secrets:
      # Each becomes a file in /run/secrets; the file's name is the setting, its content the value.
      - Api__Keys__0__Key
      - Api__Keys__1__Key
      - source: tls.crt
        target: /certs/tls.crt
      - source: tls.key
        target: /certs/tls.key
    volumes:
      - sentinel-data:/data                 # the database: survives restarts and upgrades
      - ../Sentinel/data:/watch:ro          # the log to watch and the lists: read-only
    # Hardening: nothing in the image can change, no Linux capabilities, no way to gain more.
    read_only: true
    tmpfs:
      - /tmp
    cap_drop: [ALL]
    security_opt:
      - no-new-privileges:true

secrets:
  Api__Keys__0__Key:
    file: ./secrets/shipper-web01.key
  Api__Keys__1__Key:
    file: ./secrets/analyst-sam.key
  tls.crt:
    file: ./secrets/tls.crt
  tls.key:
    file: ./secrets/tls.key

volumes:
  sentinel-data:
```

### Step 7: the runbook

`deploy/RUNBOOK.md` is for whoever runs Sentinel, which may not be you:

````markdown
# Sentinel runbook

Sentinel watches a log for attacks on accounts (brute force, account takeover, credential
stuffing, scripted clients, blocklisted addresses), raises alerts, and serves them to analysts
over an HTTPS API. It runs as one container on one machine.

- **Owner:** (team, and how to reach them out of hours)
- **Depends on:** the log it watches; nothing else. Alerts are kept in its own database.
- **Users:** log shippers send lines to `/ingest`; analysts read and update alerts and cases.

## Where things are

| What | Where |
| --- | --- |
| Settings (not secret) | `compose.yaml`, under `environment` |
| API keys, TLS certificate and key | `secrets/` (folder mode 700, never in git, back it up separately) |
| Database | Docker volume `sentinel-data`, file `/data/sentinel.db` in the container |
| The watched log and the lists | `../Sentinel/data/` on this machine, read-only in the container as `/watch` |
| Sentinel's own log | `docker compose logs` |

## Install

1. Docker Engine with the Compose plugin.
2. Secrets, from the solution folder:

   ```text
   mkdir -m 700 deploy/secrets
   dotnet run --file tools/newkey.cs > deploy/secrets/shipper-web01.key
   dotnet run --file tools/newkey.cs > deploy/secrets/analyst-sam.key
   ```

   Put the TLS certificate and its private key in `secrets/tls.crt` and `secrets/tls.key` (PEM),
   from your certificate authority, with the name clients use (for example `sentinel.internal`).
   Then `chmod 644 deploy/secrets/*`: the container's user must read them; the folder keeps
   everyone else on this machine out.
3. Build and start, from the solution folder. `-r` is the server's platform: `linux-x64` on most
   servers, `linux-arm64` on ARM servers and on Apple silicon Macs.

   ```text
   dotnet publish Sentinel.Service -c Release -r linux-x64 --no-self-contained -o deploy/app
   cd deploy
   docker compose build
   docker compose up -d
   ```

## Is it working?

```text
docker compose ps
curl --cacert secrets/tls.crt https://localhost:8443/health/ready
```

| Answer | Meaning | Do |
| --- | --- | --- |
| `Healthy` | Database open, log present and recently written | Nothing |
| `Degraded` | No new log lines for longer than `quietAfterSeconds` (2 minutes) | Check the log shipper and the server it reads from. Sentinel can't see attacks it isn't sent. |
| `Unhealthy` (status 503) | Database can't be opened, or the watched log is missing | Check the volume and the `/watch` mount; then the container log |
| No answer | Not running, or still starting | `docker compose ps` and `docker compose logs --tail 50` |

`/health/live` only says whether the process answers. Neither endpoint needs a key.

## Start, stop, logs

```text
docker compose up -d        # start (or apply changes to compose.yaml)
docker compose stop         # stop; the database stays
docker compose restart
docker compose logs --since 1h
```

The container restarts itself after a crash or a reboot (`restart: unless-stopped`).

## Back up and restore

Every night, and before every upgrade. Stopping first makes the copy complete (the database keeps
recent changes in a second file while it runs).

```text
docker compose stop
mkdir -p backups && docker compose cp sentinel:/data/sentinel.db backups/sentinel-$(date +%F).db
docker compose start
```

To restore: `docker compose stop`, `docker compose cp backups/<file>.db sentinel:/data/sentinel.db`,
`docker compose start`. Keep backups somewhere this machine can't delete them.

## Upgrade

1. Back up (above).
2. Publish and build the new version, as in Install step 3.
3. `docker compose up -d`. The new version brings the database up to date as it starts: the log
   shows `Applying migration` lines, or `No migrations were applied`.
4. Check health. If it's broken: `docker compose stop`, restore the backup, rebuild the old version.

## Rotate an API key

Every year, when someone leaves, and at once if a key may have leaked. A key is replaced by a new
key with a new name, so the audit trail shows which one was used when.

1. `dotnet run --file tools/newkey.cs > deploy/secrets/shipper-web01-2027.key` and `chmod 644` it.
2. In `compose.yaml`, add the next entry (`Api__Keys__2__Name`, `Api__Keys__2__Role`), its secret
   under the service's `secrets` and at the bottom, then `docker compose up -d`. Both keys work.
3. Give the new key to its owner. When `docker compose logs` shows the new name in use, remove the
   old entry, its secret and its file, and `docker compose up -d`. The old key now gets 401.

If a key leaked, skip the wait: remove it in step 2.

## Renew the certificate

Replace `secrets/tls.crt` and `secrets/tls.key`, then `docker compose restart`. Check the dates with
`openssl x509 -in secrets/tls.crt -noout -enddate`.

## Let log shippers in

The API listens on this machine only (`127.0.0.1:8443` in `compose.yaml`). For shippers on other
machines, change it to `8443:8443`, and allow only the shippers' addresses (and analysts') in the
firewall.

## When something is wrong

| You see | It means | Do |
| --- | --- | --- |
| `Restarting` in `docker compose ps`, `Configuration problem: …` in the log | A setting or secret is missing or invalid | Fix what the line names; `docker compose up -d` |
| Many `Rejected an unknown API key from <address>` | Someone is guessing keys, or a shipper still uses a removed key | Same fingerprint every time: probably an old key; find the shipper. Many fingerprints: guessing; block the address |
| `<name> (<role>) was refused …` | A key is being used for something its role doesn't allow | Ask the key's owner. Repeated: treat the key as leaked and rotate it |
| Status 429 for a shipper | It sent more than 30 requests a minute | Make it send bigger batches less often |
| An alert about Sentinel's own log going quiet, or `Degraded` | Lines stopped arriving | Check the shipper; attackers stop logs on purpose |

## Never

- Put keys or the TLS private key in `compose.yaml`, in environment variables, or in git.
- Run Sentinel with `DOTNET_ENVIRONMENT=Development`: it turns on detailed error pages.
- Share a key between people or machines: the audit trail would no longer say who did what.
````

## Run it

Follow the runbook's Install section: make the secrets (for a lab, a self-signed certificate is fine), then:

```text
$ cd deploy/secrets
$ openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 -subj "/CN=sentinel.internal" -addext "subjectAltName=DNS:localhost,DNS:sentinel.internal" -keyout tls.key -out tls.crt
$ chmod 644 *
$ cd ../..
```

Then publish, build, start, use it, back it up, and break it on purpose (`attack.txt` is the S21 file; the last part puts `changeme` in the analyst's key file, then puts the real key back):

```text
$ dotnet publish Sentinel.Service -c Release -r linux-x64 --no-self-contained -o deploy/app 2>&1 | tail -1
  Sentinel.Service -> deploy/app/

$ docker compose build 2>&1 | tail -1
 Image sentinel:1.0 Built

$ docker image ls sentinel
IMAGE          ID             DISK USAGE   CONTENT SIZE   EXTRA
sentinel:1.0   9611bcb57859        192MB         59.6MB

$ docker compose up -d 2>&1 | tail -1
 Container deploy-sentinel-1 Started

$ docker compose ps --format 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'
SERVICE    STATUS         PORTS
sentinel   Up 8 seconds   127.0.0.1:8443->8443/tcp

$ docker compose logs --no-log-prefix | grep -E 'migration|Watching|listening|environment'
10:15:09 info: Microsoft.EntityFrameworkCore.Migrations[20411] Acquiring an exclusive lock for migration application. See https://aka.ms/efcore-docs-migrations-lock for more information if this takes too long.
10:15:09 info: Microsoft.EntityFrameworkCore.Migrations[20402] Applying migration '20261222095620_Initial'.
10:15:09 info: Microsoft.EntityFrameworkCore.Migrations[20402] Applying migration '20261222095626_AuditAppendOnly'.
10:15:09 info: Sentinel.Service.ScanWorker[0] Watching /watch/live.log (Harbor portal (key=value)) with 5 rules
10:15:10 info: Microsoft.Hosting.Lifetime[14] Now listening on: https://0.0.0.0:8443
10:15:10 info: Microsoft.Hosting.Lifetime[0] Hosting environment: Production

$ curl -s --cacert secrets/tls.crt https://localhost:8443/health/ready; echo
Healthy

$ curl -s --cacert secrets/tls.crt -H "X-Api-Key: $(cat secrets/shipper-web01.key)" -H 'Content-Type: text/plain' --data-binary @../attack.txt https://localhost:8443/ingest; echo
{"lines":6,"events":6,"ignored":0,"malformed":0,"raised":2}

$ docker compose exec sentinel sh
OCI runtime exec failed: exec failed: unable to start container process: exec: "sh": executable file not found in $PATH

$ docker compose stop 2>&1 | tail -1
 Container deploy-sentinel-1 Stopped

$ mkdir -p backups && docker compose cp sentinel:/data/sentinel.db backups/sentinel-$(date +%F).db 2>&1 | tail -1 && ls backups
 deploy-sentinel-1 Copied deploy-sentinel-1:/data/sentinel.db to backups/sentinel-2026-12-22.db
sentinel-2026-12-22.db

$ docker compose start 2>&1 | tail -1
 Container deploy-sentinel-1 Started

$ curl -s --cacert secrets/tls.crt -H "X-Api-Key: $(cat secrets/analyst-sam.key)" 'https://localhost:8443/alerts?status=Open' | grep -o '"title":"[^"]*"'
"title":"Possible account takeover"
"title":"Brute force"

$ docker compose up -d --force-recreate 2>&1 | tail -1
 Container deploy-sentinel-1 Started

$ docker compose ps --format 'table {{.Service}}\t{{.Status}}'
SERVICE    STATUS
sentinel   Restarting (1) Less than a second ago

$ docker compose logs --no-log-prefix --since 10s | grep 'Configuration problem' | sort -u
Configuration problem: API key 'analyst-sam': Key must be at least 32 characters.

$ docker compose up -d --force-recreate 2>&1 | tail -1
 Container deploy-sentinel-1 Started

$ docker compose ps --format 'table {{.Service}}\t{{.Status}}'
SERVICE    STATUS
sentinel   Up 8 seconds
```

The image is 60 MB to download (192 MB unpacked), most of it the .NET runtime. Inside: `Production` (no developer pages, no user secrets), the database created by the migrations in the volume, no shell to `exec` into, and the alerts still there after a stop, a backup and a start. The broken key didn't produce a half-working service: S20's startup validation refused it, named the problem, and Docker kept trying until it was fixed.

Leave it running for two minutes without sending anything, and readiness changes:

```text
$ curl -s --cacert secrets/tls.crt -w ' -> %{http_code}\n' https://localhost:8443/health/ready
Degraded -> 200
```

## How it works

### Ways to publish

`dotnet publish` makes a folder (or a file) to install. For the scanner, on this Linux machine:

| Publish | What you get | Needs .NET on the machine | `scan data/auth.log` takes |
| --- | --- | --- | --- |
| Framework-dependent (the default) | `Sentinel` + DLLs, 812 KB | Yes, the right version | 0.17 s |
| Self-contained, single file | one 71 MB file | No | 0.19 s |
| Native AOT | one 4.6 MB file | No | 0.02 s |

Most of the 0.17 s is .NET starting and compiling code on first use. For a scan of the 120 MB month log the difference almost disappears (2.8 s against 2.6 s; peak memory 180 MB against 145 MB), because then the work dominates. Native AOT shines for tools run often and briefly: scripts, scheduled jobs, CI steps. Your numbers will differ, but the shape won't.

**Why not the service too?** Publishing it with AOT gives 22 warnings, almost all from EF Core: `Migrate()`, the `DbContext` constructor, and EF's model building all generate code while running. EF Core's AOT support is still experimental, and the service starts once and runs for weeks, so startup time doesn't matter. Framework-dependent in a container that has the runtime is the right choice.

### The image

The base image decides most of the security. A **chiseled** image is Ubuntu reduced to what .NET needs: no shell, no package manager, no `curl`, a user `app` (UID 1654) to run as. If an attacker gets code running in Sentinel, there are no tools to use and no root to have. The Dockerfile only adds the published app and one folder the user owns.

In `compose.yaml`, the hardening switches each remove something:

- `read_only: true`: nothing in the container's filesystem can change, except `/data` (the volume) and `/tmp` (in memory). Malware can't drop files next to the app or change it.
- `cap_drop: [ALL]` and `no-new-privileges`: no Linux capabilities, and no way to gain them, even through a program with special permissions.
- `127.0.0.1:8443`: reachable from this machine only, until the runbook's "Let log shippers in".

### Configuration in production

The same keys as in development, from different places. ASP.NET Core reads `appsettings.json`, then `appsettings.Production.json` (none here), then environment variables, then command-line arguments; each overrides the one before. `AddKeyPerFile` comes after them, so a secret file wins over everything. `Api__Keys__0__Name` in the environment is `Api:Keys:0:Name`, since `:` can't be used in variable names.

The split is deliberate. Names, roles, paths and ports aren't secret: they're in `compose.yaml`, in git, reviewable. Key values and the TLS private key are secret: they're files, never in git, never in environment variables (which `docker inspect` shows to anyone who can run Docker, and which child processes inherit). Kubernetes mounts its secrets as files the same way, so nothing changes if Sentinel moves there.

`Kestrel:Certificates:Default` replaces the development certificate with a real one: `Path` to the certificate, `KeyPath` to its private key.

### Health checks

Two questions, two endpoints:

- **Live**: is the process alive? It runs no checks. If it doesn't answer, restart it.
- **Ready**: should it get work? It checks what Sentinel needs: the database and the log. `Unhealthy` answers **503**, so a load balancer or Kubernetes stops sending requests; `Degraded` still answers 200, because Sentinel works, but a monitoring system should tell someone.

A chiseled image has no `curl`, so Docker's own `HEALTHCHECK` (which runs a command inside the container) can't call these. That's fine: orchestrators, load balancers and monitoring call them from outside, over the network. Don't add a shell and `curl` to the image just for it.

### The runbook

Software that only its author can operate isn't finished. A runbook is the author's knowledge written down for the people on call: where things are, what "normal" looks like, and for every warning the service can print, what it means and what to do. Every procedure in this one was run as written while building this lesson, including the key rotation. Keep it next to the code, and change it in the same commit as the behavior it describes.

> [!PITFALL]
> **Building the image for the wrong platform.** On an Apple silicon Mac, Docker builds `arm64` images; most cloud servers are `x64`. The `-r` you publish with must match the image's platform, and SQLite's native library depends on it: a `linux-x64` app in an `arm64` image fails as soon as it opens the database. For an x64 server, publish with `-r linux-x64` and build with `docker compose build` after setting `platform: linux/amd64` under the service.

> [!PITFALL]
> **Secrets baked into the image.** `COPY secrets/ …` or `ENV API_KEY=…` in a Dockerfile puts the secret in an image layer, and anyone who can pull the image can read it, forever, even if a later layer deletes it. Images are built from code and are shared; secrets are given to the running container.

> [!NOTE]
> The .NET SDK can also build images without a Dockerfile: `dotnet publish Sentinel.Service -t:PublishContainer`, with `<ContainerFamily>noble-chiseled</ContainerFamily>` in the project. The Dockerfile is used here because it shows the IT team exactly what goes into the image.

> [!INTERVIEW]
> "What's the difference between liveness and readiness?" Liveness asks whether the process should be restarted, so it must not depend on anything outside the process: a database outage would otherwise restart every instance at once and fix nothing. Readiness asks whether it should receive traffic now, so it checks dependencies. A failed liveness probe means restart; a failed readiness probe means wait.

> [!CHALLENGE]
> 1. Test `LogFileHealthCheck`: healthy when the log was just written, degraded after five quiet minutes (with the description), still healthy at exactly the limit, unhealthy when the log is missing. Use a fake clock.
> 2. Practice the runbook: rotate the shipper's key exactly as written, and check with `curl` that the old key gets 401 and the new one 200.
> 3. Think about it: the health endpoints need no key. What could an attacker learn from `/health/ready`, and how would you serve it only to the monitoring system?

> [!CHECK]
> - What does Native AOT give the scanner, and why isn't the service published that way?
> - What made the first native build crash, and how did the compiler warn about it?
> - Why are keys files in `/run/secrets` and not environment variables?
> - What's the difference between `/health/live` and `/health/ready`, and between `Degraded` and `Unhealthy`?

## Solution: health check tests, a rotation, and a quiet endpoint

Try the challenge before reading this.

**1.** `Sentinel.Tests/HealthCheckTests.cs`. The check has no dependencies on the web app, so it's created directly, with `Options.Create` for its settings:

```csharp
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Options;
using Microsoft.Extensions.Time.Testing;
using Sentinel.Service;

namespace Sentinel.Tests;

// Challenge 1: the log check's three answers, on a clock the test controls.
public sealed class HealthCheckTests : IDisposable
{
    private readonly string _log = Path.GetTempFileName();
    private readonly FakeTimeProvider _clock = new();
    private readonly LogFileHealthCheck _check;
    private static CancellationToken Cancel => TestContext.Current.CancellationToken;

    public HealthCheckTests()
    {
        _clock.SetUtcNow(File.GetLastWriteTimeUtc(_log));   // "now" = the moment the log was written
        _check = new LogFileHealthCheck(
            Options.Create(new WatchOptions { LogPath = _log }),
            Options.Create(new SentinelConfig { QuietAfterSeconds = 120 }),
            _clock);
    }

    public void Dispose() => File.Delete(_log);

    private Task<HealthCheckResult> Check() => _check.CheckHealthAsync(new HealthCheckContext(), Cancel);

    [Fact]
    public async Task A_fresh_log_is_healthy() =>
        Assert.Equal(HealthStatus.Healthy, (await Check()).Status);

    [Fact]
    public async Task A_quiet_log_is_degraded()
    {
        _clock.Advance(TimeSpan.FromMinutes(5));
        HealthCheckResult result = await Check();
        Assert.Equal(HealthStatus.Degraded, result.Status);
        Assert.Equal("No new lines for 5 minutes", result.Description);
    }

    [Fact]
    public async Task Exactly_at_the_limit_is_still_healthy()
    {
        _clock.Advance(TimeSpan.FromSeconds(120));
        Assert.Equal(HealthStatus.Healthy, (await Check()).Status);
    }

    [Fact]
    public async Task A_missing_log_is_unhealthy()
    {
        File.Delete(_log);
        Assert.Equal(HealthStatus.Unhealthy, (await Check()).Status);
    }
}
```

84 tests pass.

**2.** Done as the runbook says (new key file, `Api__Keys__2__Name: shipper-web01-2027`, its secret, `docker compose up -d`), both keys get 200 from `/ingest`. After removing entry 0 and its secret, the old key gets **401** and the new one **200**. The settings don't need to be numbered without gaps: entries 1 and 2 are a list of two keys.

**3.** `Degraded` tells an attacker that Sentinel's log has gone quiet, which is exactly what they'd want to know after cutting off a log shipper: the alarm is blind, and nobody has fixed it yet. `Healthy` from an address tells them Sentinel runs there at all. Serve health on a second port that only the monitoring network can reach: add `https://+:8444` to `Urls`, map the health endpoints with `.RequireHost("*:8444")`, publish 8444 only to the monitoring network (or not at all, for a probe on the same host), and the API port answers 404 to `/health/*` (tried with both ports on `localhost`: 404 on the API port, `Healthy` on the other). The API itself also answers on the second port, still only with a key; add `.RequireHost("*:8443")` to the API's route groups if the monitoring network shouldn't reach it at all.

## Checkpoint

S24 done: the scanner is a 4.6 MB native program that starts in 20 ms, after the compiler found the one piece of code that would have broken it; the service runs from a chiseled image as a non-root user, read-only, with no capabilities, its secrets as files and its database in a volume, answers health checks, and has a runbook covering install, checks, backups, upgrades, key rotation and every warning it prints. Next: **Extra: Hashing and IOC matching**.

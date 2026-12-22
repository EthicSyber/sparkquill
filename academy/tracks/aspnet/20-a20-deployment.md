---
title: "A20: Deployment"
group: "Part 5: Production"
summary: Publishing, configuration per environment, containers, reverse proxies, health checks, and running on a server or in the cloud.
decks: [web-dev]
---
## What you'll learn

- What `dotnet publish` makes, and the three ways to publish
- Moving an app from SQLite to PostgreSQL
- Configuration and secrets in production: settings files, environment variables and secret files
- A Docker image for ASP.NET Core, built with a `Dockerfile`
- Running migrations as their own step
- A reverse proxy with HTTPS in front of the app, and forwarded headers
- Health checks (live and ready), logs, and backups
- Where to run it: a server of your own, or a cloud service

The project is the **Library API from A9**: authors, books, tags, members and loans, with keyset pagination and optimistic concurrency. By the end it runs as four containers with one command: PostgreSQL, a one-off migration step, the API, and Caddy serving it over HTTPS.

## The plan

```text
              your machine or server
 ┌──────────────────────────────────────────────────────┐
 │  :443 ──► proxy (Caddy) ──► api (Library API) ──► db  │
 │  :80        HTTPS            :8080, not published   PostgreSQL
 │                                 ▲                    │
 │                migrate ─────────┘ runs once, exits   │
 └──────────────────────────────────────────────────────┘
```

Only the proxy is reachable from outside. The API and the database talk on a private network that Docker Compose creates.

You need Docker (Docker Desktop on a Mac or Windows, Docker Engine on Linux). Everything in this module was run with Docker Engine and Compose on Linux.

## Publishing

`dotnet run` builds and runs from source, for development. A server gets the output of `dotnet publish`: compiled code and settings files, without sources. There are three ways to publish:

| Command | You get | Needs on the server |
|---|---|---|
| `dotnet publish -c Release -o fd` | the app's own DLLs (**framework-dependent**) | the ASP.NET Core runtime |
| `dotnet publish -c Release -r linux-x64 --self-contained -o sc` | the app plus the whole runtime | nothing .NET |
| `... --self-contained -p:PublishSingleFile=true -o single` | one executable plus settings files | nothing .NET |

For the Library API:

```text
$ du -sh fd sc single
7.2M	fd
113M	sc
104M	single
$ ls single
LibraryApi
LibraryApi.pdb
LibraryApi.staticwebassets.endpoints.json
appsettings.Development.json
appsettings.Production.json
appsettings.json
```

Framework-dependent is 7.2 MB because the runtime comes from elsewhere: in a container, from the base image. That's what the `Dockerfile` below uses. Self-contained is for servers where you can't install .NET, and `-r` picks the operating system and processor (`linux-x64`, `linux-arm64`, `osx-arm64`, `win-x64`).

## From SQLite to PostgreSQL

SQLite is a file inside the app's folder. That's perfect on one machine, and awkward on a server: the file lives in the container (or a volume only that container uses), only one process can write at a time, and backing it up means stopping writes. A database **server** runs on its own, takes many connections, and has its own backup tools. This module uses PostgreSQL (the `postgres:18` image).

The changes, all in the API:

1. **The provider.** `Microsoft.EntityFrameworkCore.Sqlite` becomes `Npgsql.EntityFrameworkCore.PostgreSQL`, and `UseSqlite` becomes `UseNpgsql`.
2. **New migrations.** Migrations contain SQL types for one database, so the SQLite ones were deleted and `dotnet ef migrations add InitialCreate` made new ones. (An app already running on SQLite would also need its data copied across, which is a job for a one-off script.)
3. **Dates.** The UTC converter from A9 was there because SQLite has no date type. PostgreSQL stores `DateTime` as `timestamp with time zone` and reads it back as UTC, so the converter is gone.
4. **Quoted names in raw SQL.** The check constraint from A9 was written as `OnLoan >= 0 AND OnLoan <= Copies`. PostgreSQL turns unquoted names into lower case, and EF Core creates the columns as `"OnLoan"`, with quotes. Without quotes:

```text
ERROR:  column "onloan" does not exist
LINE 1: ...("OnLoan" int, "Copies" int, CONSTRAINT ck CHECK (OnLoan <= ...
                                                             ^
HINT:  Perhaps you meant to reference the column "Demo.OnLoan".
```

So in `Data.cs` the constraint is now `"\"OnLoan\" >= 0 AND \"OnLoan\" <= \"Copies\""`. Raw SQL you write is the one place EF Core can't translate for you.

## Configuration and secrets

An ASP.NET Core app reads settings from several places, and later ones win:

1. `appsettings.json`
2. `appsettings.{Environment}.json` (`Development`, `Production`, ...)
3. user secrets, in Development only (A4)
4. environment variables: `ConnectionStrings__Library` is the setting `ConnectionStrings:Library` (`__` stands for `:`)
5. command-line arguments
6. anything the app adds after that, such as secret files

The environment comes from `ASPNETCORE_ENVIRONMENT`, and is **Production when nothing sets it**. `launchSettings.json` sets Development for `dotnet run`; the container sets nothing, so it runs in Production.

The connection string isn't a secret: which server, which database, which user. The **password** is. So the connection string has no password, and the password is its own setting, `Db:Password`, added to the connection string in code. If it's missing, the app stops at once with a clear message instead of failing on its first query:

```text
$ dotnet run
Unhandled exception. System.InvalidOperationException: Db:Password is not set. See README.md for where it comes from.
```

Where `Db:Password` comes from:

- **Developing:** user secrets. `dotnet user-secrets set Db:Password "..."`.
- **In the containers:** a **secret file**. `AddKeyPerFile("/run/secrets")` turns each file in that folder into a setting named after the file, so `/run/secrets/Db__Password` is `Db:Password`. Compose puts it there from `secrets/db_password.txt`, which `make-secrets.sh` fills with a random password and `.gitignore` keeps out of Git.

Why a file and not an environment variable? Anyone who can run `docker inspect` sees a container's environment variables, they're passed on to every process the app starts, and they turn up in crash reports and support dumps. Here is everything `docker inspect` shows for the API: no password.

```text
$ docker inspect library-api-1 --format '{{range .Config.Env}}{{println .}}{{end}}'
ConnectionStrings__Library=Host=db;Database=library;Username=library
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
APP_UID=1654
ASPNETCORE_HTTP_PORTS=8080
DOTNET_RUNNING_IN_CONTAINER=true
DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=true
DOTNET_VERSION=10.0.16
ASPNET_VERSION=10.0.16
```

`AddKeyPerFile` is part of ASP.NET Core, so there's no package to add (adding one gets warning NU1510: "will not be pruned ... likely unnecessary").

`make-secrets.sh`:

```bash
#!/bin/sh
# make-secrets.sh: create a random database password once. Never commit the secrets folder.
set -eu
mkdir -p secrets
if [ -f secrets/db_password.txt ]; then
    echo "secrets/db_password.txt already exists; not replacing it."
    exit 0
fi
umask 077
openssl rand -base64 32 | tr -d '\n' > secrets/db_password.txt
# The API runs as a non-root user inside its container, and Compose mounts this file as it is,
# so that user needs to be able to read it.
chmod 644 secrets/db_password.txt
echo "Created secrets/db_password.txt"
```

The `chmod 644` matters on Linux. The first version left the file readable by its owner only, which is usually right for a secret. Compose mounts the file as it is, PostgreSQL's start script reads it as root and was fine, but the API runs as a non-root user (`APP_UID=1654` above) and stopped at once:

```text
migrate-1  | Unhandled exception. System.UnauthorizedAccessException: Access to the path '/run/secrets/Db__Password' is denied.
migrate-1  |  ---> System.IO.IOException: Permission denied
migrate-1  |    at Interop.ThrowExceptionForIoErrno(ErrorInfo errorInfo, String path, Boolean isDirError)
```

The secrets folder itself should be readable only by whoever runs Docker on the server. (Docker Desktop on a Mac shares files differently, so you may not see this error there; the server you deploy to will be Linux.)

## The image

`LibraryApi/Dockerfile`:

```dockerfile
# Dockerfile: build with the SDK, run on the small runtime-only image.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY LibraryApi.csproj .
RUN dotnet restore
COPY . .
RUN dotnet publish --no-restore -c Release -o /app

# "Chiseled": Ubuntu with only what .NET needs. No shell, no package manager, runs as a non-root user.
FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled
WORKDIR /app
COPY --from=build /app .
EXPOSE 8080
ENTRYPOINT ["dotnet", "LibraryApi.dll"]
```

- **Two stages.** The first uses the SDK image (around 900 MB) to restore and publish. The second starts again from the runtime image and copies in only the published files. The SDK never reaches the server.
- **Restore first.** `COPY LibraryApi.csproj` and `dotnet restore` come before `COPY . .`, so Docker reuses the restore layer until the project file changes. Changing a `.cs` file rebuilds in seconds.
- **Chiseled.** `aspnet:10.0-noble-chiseled` is Ubuntu with only what .NET needs: no shell, no package manager, no `curl`, and it runs as a non-root user. Less software in the image means fewer vulnerabilities to patch and less for an attacker to use. This image is 192 MB in all.
- **Invariant globalization.** The chiseled image has no ICU culture data, so the runtime runs in invariant mode (the `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=true` above). The API formats nothing by culture, so that's fine. An app that needs cultures uses the `-extra` variant.

`LibraryApi/.dockerignore` keeps local build output out of the image:

```text
bin/
obj/
*.db
Dockerfile
.dockerignore
```

The first run printed `Error: libgssapi_krb5.so.2: cannot open shared object file` in the migration step's log. Npgsql checks for Kerberos (a sign-in system used in some company networks) before connecting, and the chiseled image rightly doesn't have it. `GssEncryptionMode = GssEncryptionMode.Disable` in the connection string tells Npgsql not to look.

The SDK can also build images without a `Dockerfile` (as in M30). Asked for a chiseled image, it chose the `-extra` variant (249 MB) until the project said it needs no culture data:

```text
$ dotnet publish -t:PublishContainer -p:ContainerFamily=noble-chiseled -p:ContainerRepository=library-api -p:ContainerImageTag=sdk
  LibraryApi -> /Users/you/code/library/LibraryApi/bin/Release/net10.0/LibraryApi.dll
  LibraryApi -> /Users/you/code/library/LibraryApi/bin/Release/net10.0/publish/
  Building image 'library-api' with tags 'sdk' on top of base image 'mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled-extra'.
  Pushed image 'library-api:sdk' to local registry via 'docker'.
$ docker images library-api
REPOSITORY    TAG       SIZE
library-api   sdk       249MB
library-api   1.0       192MB
```

With `-p:InvariantGlobalization=true` it used `aspnet:10.0-noble-chiseled` and made a 192 MB image, the same as the `Dockerfile`. Both ways are fine; a `Dockerfile` shows every step and works the same for any language.

## Migrations as their own step

In Development the app migrates when it starts. In production that's risky: with two copies of the API starting together, both try to migrate at once, and a failed migration takes the app down with it. Instead, the API has a `--migrate` mode that applies migrations (and seeds an empty database), logs what it did, and exits. Compose runs it as a one-off service, and starts the API only after it **completed successfully**.

## The whole app

`LibraryApi/Program.cs` (the endpoints are unchanged from A9):

```csharp
// Program.cs
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.EntityFrameworkCore;
using Npgsql;

// "--health": ask the running app if it's ready, and exit 0 (yes) or 1 (no). The container's
// health check runs this, because the chiseled image has no shell, curl or wget.
if (args.Contains("--health")) return await HealthProbe.RunAsync("http://localhost:8080/health/ready");

var builder = WebApplication.CreateBuilder(args);

// Secrets as files: /run/secrets/Db__Password becomes the setting Db:Password.
builder.Configuration.AddKeyPerFile("/run/secrets", optional: true);

builder.Services.AddProblemDetails();
builder.Services.AddSingleton(TimeProvider.System);

// The connection string has no password in it; the password comes from its own setting.
var connection = new NpgsqlConnectionStringBuilder(builder.Configuration.GetConnectionString("Library"))
{
    Password = builder.Configuration["Db:Password"]
        ?? throw new InvalidOperationException("Db:Password is not set. See README.md for where it comes from."),
    // No Kerberos here. Without this, Npgsql looks for the Kerberos library first, and the
    // chiseled image (rightly) doesn't have it.
    GssEncryptionMode = GssEncryptionMode.Disable,
};
builder.Services.AddDbContext<LibraryDb>(options => options
    .UseNpgsql(connection.ConnectionString)
    .AddInterceptors(new QueryCounter())
    .UseAsyncSeeding(Seed.RunAsync));

// Live: the process answers. Ready: it can do its job, which needs the database.
builder.Services.AddHealthChecks()
    .AddDbContextCheck<LibraryDb>("database", tags: ["ready"]);

// Behind a reverse proxy: trust its X-Forwarded-For and X-Forwarded-Proto headers,
// but only from the private networks Docker uses, never from anyone on the internet.
builder.Services.Configure<ForwardedHeadersOptions>(options =>
{
    options.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
    options.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("172.16.0.0/12"));
    options.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("10.0.0.0/8"));
});

var app = builder.Build();

// "--migrate": bring the database up to date (and seed an empty one), then exit.
if (args.Contains("--migrate"))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<LibraryDb>();
    var pending = (await db.Database.GetPendingMigrationsAsync()).ToList();
    await db.Database.MigrateAsync();
    app.Logger.LogInformation("Applied {Count} migration(s): {Names}", pending.Count, string.Join(", ", pending));
    return 0;
}

app.UseForwardedHeaders();
app.UseExceptionHandler();
app.UseStatusCodePages();

app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = check => check.Tags.Contains("ready") });

// Every response says how many SQL commands it took.
app.Use(async (context, next) =>
{
    QueryCounter.Start();
    context.Response.OnStarting(() =>
    {
        context.Response.Headers["X-Query-Count"] = QueryCounter.Count.ToString();
        return Task.CompletedTask;
    });
    await next(context);
});

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<LibraryDb>().Database.MigrateAsync();
}

// Keyset pagination: "the next 20 after id X". Fast on page 1 and page 1000 alike.
app.MapGet("/books", async (LibraryDb db, int after = 0, int pageSize = 20, string? tag = null) =>
{
    pageSize = Math.Clamp(pageSize, 1, 100);
    var query = db.Books.Where(b => b.Id > after);
    if (tag is not null) query = query.Where(b => b.Tags.Any(t => t.Name == tag));

    var items = await query
        .OrderBy(b => b.Id)
        .Take(pageSize)
        .Select(b => new BookSummary(b.Id, b.Title, b.Year, b.Author.Name,
                                     b.Tags.Select(t => t.Name).ToList(), b.Copies - b.OnLoan))
        .ToListAsync();
    int? next = items.Count == pageSize ? items[^1].Id : null;
    return Results.Ok(new { items, next });
});

// One author with their books: a projection, so one query and only the columns we need.
app.MapGet("/authors/{id:int}", async (int id, LibraryDb db) =>
    await db.Authors
        .Where(a => a.Id == id)
        .Select(a => new
        {
            a.Id,
            a.Name,
            Books = a.Books.OrderBy(b => b.Year).Select(b => new { b.Id, b.Title, b.Year }).ToList(),
        })
        .FirstOrDefaultAsync() is { } author
        ? Results.Ok(author)
        : Results.NotFound());

// The same report two ways: the N+1 way, and the right way.
app.MapGet("/reports/authors-slow", async (LibraryDb db) =>
{
    var rows = new List<AuthorStats>();
    foreach (var author in await db.Authors.OrderBy(a => a.Id).Take(25).ToListAsync())
    {
        var books = await db.Books.Where(b => b.AuthorId == author.Id).ToListAsync();   // one query per author
        rows.Add(new AuthorStats(author.Name, books.Count, books.Min(b => b.Year), books.Max(b => b.Year)));
    }
    return rows;
});

app.MapGet("/reports/authors", async (LibraryDb db) =>
    await db.Authors.OrderBy(a => a.Id).Take(25)
        .Select(a => new AuthorStats(a.Name, a.Books.Count, a.Books.Min(b => b.Year), a.Books.Max(b => b.Year)))
        .ToListAsync());

app.MapGet("/members/{id:int}/loans", async (int id, LibraryDb db) =>
    await db.Loans
        .Where(l => l.MemberId == id && l.ReturnedAt == null)
        .OrderBy(l => l.DueAt)
        .Select(l => new { l.Id, l.Book.Title, Author = l.Book.Author.Name, l.DueAt })
        .ToListAsync());

app.MapPost("/loans", async (LoanRequest request, LibraryDb db, TimeProvider clock) =>
{
    var book = await db.Books.FindAsync(request.BookId);
    if (book is null) return Results.NotFound();
    if (!await db.Members.AnyAsync(m => m.Id == request.MemberId))
        return Results.Problem(statusCode: 400, title: "No such member");
    if (book.OnLoan >= book.Copies)
        return Results.Problem(statusCode: 409, title: "No copies left", detail: $"All {book.Copies} copies of {book.Title} are on loan.");

    if (request.PauseMs > 0) await Task.Delay(request.PauseMs);   // demo only: widens the race window

    var now = clock.GetUtcNow().UtcDateTime;
    book.OnLoan++;
    book.Version++;                       // UPDATE ... WHERE Id = @id AND Version = @old
    var loan = new Loan { Book = book, MemberId = request.MemberId, LoanedAt = now, DueAt = now.AddDays(21) };
    db.Loans.Add(loan);
    try
    {
        await db.SaveChangesAsync();
    }
    catch (DbUpdateConcurrencyException)
    {
        return Results.Problem(statusCode: 409, title: "Changed by someone else",
                               detail: "Another loan of this book was saved first. Try again.");
    }
    return Results.Created($"/loans/{loan.Id}", new { loan.Id, book.Title, loan.DueAt, Left = book.Copies - book.OnLoan });
});

app.MapPost("/loans/{id:int}/return", async (int id, LibraryDb db, TimeProvider clock) =>
{
    var loan = await db.Loans.Include(l => l.Book).FirstOrDefaultAsync(l => l.Id == id);
    if (loan is null) return Results.NotFound();
    if (loan.ReturnedAt is not null) return Results.Problem(statusCode: 409, title: "Already returned");

    loan.ReturnedAt = clock.GetUtcNow().UtcDateTime;
    loan.Book.OnLoan--;
    loan.Book.Version++;
    await db.SaveChangesAsync();
    return Results.NoContent();
});

await app.RunAsync();
return 0;

public sealed record BookSummary(int Id, string Title, int Year, string Author, List<string> Tags, int Available);
public sealed record AuthorStats(string Author, int Books, int First, int Latest);
public sealed record LoanRequest(int BookId, int MemberId, int PauseMs = 0);
```

`LibraryApi/HealthProbe.cs`:

```csharp
// HealthProbe.cs
/// <summary>A tiny HTTP client for container health checks: 0 if the URL answers 2xx, else 1.</summary>
public static class HealthProbe
{
    public static async Task<int> RunAsync(string url)
    {
        using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(3) };
        try
        {
            using var response = await http.GetAsync(url);
            return response.IsSuccessStatusCode ? 0 : 1;
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            return 1;
        }
    }
}
```

`LibraryApi/appsettings.json`:

```json
{
  "ConnectionStrings": { "Library": "Host=localhost;Port=5433;Database=library;Username=library" },
  "Logging": { "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning", "Microsoft.EntityFrameworkCore": "Warning" } },
  "AllowedHosts": "*"
}
```

`LibraryApi/appsettings.Production.json`:

```json
{
  "Logging": {
    "Console": { "FormatterName": "json", "FormatterOptions": { "UseUtcTimestamp": true, "TimestampFormat": "yyyy-MM-ddTHH:mm:ss.fffZ" } }
  }
}
```

## Compose

`compose.yaml`, next to the `LibraryApi` folder:

```yaml
# compose.yaml: the Library API, its database, and a reverse proxy in front.
name: library

services:
  db:
    image: postgres:18
    environment:
      POSTGRES_DB: library
      POSTGRES_USER: library
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets: [db_password]
    volumes:
      - dbdata:/var/lib/postgresql          # the data outlives the container
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U library -d library"]
      interval: 5s
      timeout: 3s
      retries: 10
    restart: unless-stopped

  # Runs once: applies migrations (and seeds an empty database), then exits.
  migrate:
    build: ./LibraryApi
    image: library-api:1.0
    command: ["--migrate"]
    environment: &api-env
      ConnectionStrings__Library: "Host=db;Database=library;Username=library"
    secrets: &api-secrets
      - source: db_password
        target: Db__Password                # read as the setting Db:Password
    depends_on:
      db: { condition: service_healthy }

  api:
    image: library-api:1.0
    environment: *api-env
    secrets: *api-secrets
    depends_on:
      migrate: { condition: service_completed_successfully }
    healthcheck:
      test: ["CMD", "dotnet", "/app/LibraryApi.dll", "--health"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 10s
    restart: unless-stopped
    # No "ports": only the proxy can reach the API.

  proxy:
    image: caddy:2
    ports:
      - "127.0.0.1:8080:80"
      - "127.0.0.1:8443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddydata:/data                     # certificates
    depends_on:
      api: { condition: service_healthy }
    restart: unless-stopped

secrets:
  db_password:
    file: ./secrets/db_password.txt

volumes:
  dbdata:
  caddydata:
```

- **`depends_on` with conditions.** `service_healthy` waits for a health check to pass, `service_completed_successfully` waits for a container to exit with 0. Plain `depends_on` only waits for the container to *start*, which for a database is too early.
- **`&api-env` and `*api-env`.** YAML anchors: the API and the migration share one list of settings.
- **No `ports` on `api` or `db`.** Containers in a Compose project reach each other by service name (`Host=db`, `api:8080`). Nothing outside can reach them.
- **Named volumes.** `dbdata` holds the database files and survives `docker compose down`. Only `down --volumes` deletes it.
- **`restart: unless-stopped`.** Docker restarts a container that crashes, and starts it again when the machine reboots.

`compose.override.yaml`, which `docker compose` adds by itself when it's next to `compose.yaml`:

```yaml
# compose.override.yaml: added automatically by "docker compose" on your own machine.
# Publishes the database on this computer only, so "dotnet run" can use it.
services:
  db:
    ports:
      - "127.0.0.1:5433:5432"
```

It publishes the database on your own machine only (`127.0.0.1`), on port 5433 in case you already run PostgreSQL on 5432. On a server, start the app with `docker compose -f compose.yaml up -d` so the override isn't used.

## A reverse proxy and HTTPS

The API speaks plain HTTP on port 8080. A **reverse proxy** stands in front: it takes HTTPS connections from the internet, handles certificates, and passes requests on to the app. One proxy can serve several apps on one server, and it's a well-tested program whose job is facing the internet. This module uses **Caddy**, which gets and renews certificates by itself. `Caddyfile`:

```caddyfile
# Caddyfile: HTTPS in front of the API.
# "tls internal" uses Caddy's own local certificate authority, for trying this on your machine.
# On a server with a real domain name, write that name instead of localhost and remove the
# tls line: Caddy then gets a trusted certificate from Let's Encrypt and renews it by itself.
localhost {
	tls internal
	reverse_proxy api:8080
}
```

Once the proxy is in front, every request the API sees comes from the proxy, over HTTP. The proxy says who the real client was, and whether they used HTTPS, in **forwarded headers**: `X-Forwarded-For` and `X-Forwarded-Proto`. `UseForwardedHeaders()` reads them and puts the real values in `HttpContext`, so redirects, links and logs show `https` and the client's address.

Headers can be faked by anyone, so the API only believes them from **known proxies**. ASP.NET Core trusts only the loopback address by default; the options add the private address ranges Docker gives its networks, which nobody on the internet can connect from. Caddy also replaces any `X-Forwarded-For` a client sends with what it saw itself (practice 1 checks both).

## Health checks

Two questions, two endpoints:

- **`/health/live`**: is the process running and answering? It runs no checks (`Predicate = _ => false`), so it only fails if the app is stuck or gone. Restarting fixes that.
- **`/health/ready`**: can it do its job? It checks the database with `AddDbContextCheck`. Restarting the API won't fix a database that's down, so a load balancer should stop sending traffic instead.

Docker needs a command to run inside the container, and the chiseled image has no `curl`. So the app checks itself: `dotnet /app/LibraryApi.dll --health` makes one request to `/health/ready` and exits 0 or 1, before building a web app at all. With the database stopped:

```text
$ curl -k https://localhost:8443/health/ready
Healthy
$ docker compose stop db
Container library-db-1 Stopping
Container library-db-1 Stopped
$ curl -k -i https://localhost:8443/health/ready
HTTP/2 503

Unhealthy

$ curl -k https://localhost:8443/health/live
Healthy
$ docker compose ps api
SERVICE   STATUS
api       Up 3 minutes (unhealthy)
$ docker compose start db
Container library-db-1 Starting
Container library-db-1 Started
$ docker compose ps api
SERVICE   STATUS
api       Up 3 minutes (healthy)
```

Ready failed with `503` straight away, live kept answering, and after three failed checks Docker marked the container unhealthy. When the database came back, so did the API, with no restart: EF Core opens a new connection for each request.

Docker Compose shows health and uses it for `depends_on`, but doesn't restart an unhealthy container. Orchestrators and cloud services do: they restart on failed liveness checks and stop routing to containers that aren't ready.

## Logs

In a container, the app writes logs to the console, and Docker collects them (`docker compose logs api`). `appsettings.Production.json` switches the console to JSON, one object per line, which log tools can search by field:

```text
api-1  | {"Timestamp":"2026-12-22T11:52:05.685Z","EventId":0,"LogLevel":"Information","Category":"Microsoft.Hosting.Lifetime","Message":"Hosting environment: Production","State":{"EnvName":"Production","{OriginalFormat}":"Hosting environment: {EnvName}"}}
```

Development keeps the readable format, because the setting is only in the Production file.

## Running it

```bash
cd /Users/you/code/library
./make-secrets.sh
docker compose up -d --build
```

```text
$ docker compose ps
SERVICE   IMAGE             STATUS                        PORTS
api       library-api:1.0   Up 7 seconds (healthy)        8080/tcp
db        postgres:18       Up About a minute (healthy)   127.0.0.1:5433->5432/tcp
proxy     caddy:2           Up About a minute             127.0.0.1:8080->80/tcp, 127.0.0.1:8443->443/tcp
```

`migrate` isn't listed because it has finished (`docker compose ps -a` shows it as "Exited (0)"). Its log says what it did: `Applied 1 migration(s): 20261222114311_InitialCreate`.

```text
$ curl -k -i "https://localhost:8443/books?pageSize=2"
HTTP/2 200
alt-svc: h3=":443"; ma=2592000
content-type: application/json; charset=utf-8
server: Kestrel
via: 1.1 Caddy
x-query-count: 1

{"items":[{"id":1,"title":"The Paper of Signal","year":1906,"author":"Ada Lovelace","tags":["poetry","travel"],"available":2},{"id":2,"title":"The Paper of Paper","year":1957,"author":"Ada Lovelace","tags":["travel","science"],"available":3}],"next":2}

$ curl -i http://localhost:8080/books
HTTP/1.1 308 Permanent Redirect
Connection: close
Location: https://localhost/books
Server: Caddy
Content-Length: 0
```

`via: 1.1 Caddy` and `server: Kestrel` show the request went through both. `-k` is needed because the certificate is from Caddy's own authority, which your machine doesn't trust. Plain HTTP gets a permanent redirect to HTTPS; it points at port 443 because Caddy doesn't know about the 8443 you used, and on a server the ports are 80 and 443 anyway.

## Where to run it

| Option | You manage | Good for |
|---|---|---|
| A Linux server (a VPS) with Docker Compose | the operating system, updates, backups, the firewall | learning, small apps, a fixed monthly price |
| A container service (Azure Container Apps, Google Cloud Run, AWS ECS with Fargate) | the image and its settings | apps that should scale and restart without you |
| An app service (Azure App Service, and similar) | the published app and its settings | apps without containers; the platform runs .NET for you |
| A managed database (Azure Database for PostgreSQL, Amazon RDS, Cloud SQL) | the data | any of the above: backups, updates and failover done for you |

The image, the settings and the health endpoints are the same everywhere: container services read the image you built, take settings as environment variables and secrets, and call your health endpoints. What changes is who keeps the machine patched and backed up.

On your own server, before anything else: keep the system updated, allow only ports 22, 80 and 443 in the firewall, sign in with SSH keys rather than passwords, point a domain name at the server and write it in the `Caddyfile` instead of `localhost` (and remove `tls internal`), and set up backups (practice 3).

## Practice

**1. Who's asking?** Add `GET /client` returning the request's scheme, host and remote IP address. Call it through the proxy. Then comment out `app.UseForwardedHeaders()`, rebuild, and call it again. Finally, with forwarded headers back on, send your own `X-Forwarded-For: 203.0.113.7`.

:::hint
`HttpContext.Request.Scheme`, `HttpContext.Request.Host` and `HttpContext.Connection.RemoteIpAddress`. `docker compose up -d --build api` rebuilds and restarts only the API.
:::

:::solution
```csharp
// excerpt: LibraryApi/Program.cs
// Practice 1: what the app sees of each request.
app.MapGet("/client", (HttpContext context) => new
{
    context.Request.Scheme,
    Host = context.Request.Host.Value,
    RemoteIp = context.Connection.RemoteIpAddress?.ToString(),
});
```

```text
$ curl -k https://localhost:8443/client
{"scheme":"https","host":"localhost:8443","remoteIp":"172.18.0.1"}
$ curl -k -H "X-Forwarded-For: 203.0.113.7" https://localhost:8443/client
{"scheme":"https","host":"localhost:8443","remoteIp":"172.18.0.1"}
$ curl -k https://localhost:8443/client    # without UseForwardedHeaders
{"scheme":"http","host":"localhost:8443","remoteIp":"172.18.0.4"}
```

With forwarded headers, the API sees `https` and `172.18.0.1`: the address of Docker's network gateway, which is where `curl` on the host came from. Without them, it sees `http` and `172.18.0.4`, which is Caddy's container. The made-up `X-Forwarded-For` changed nothing, because Caddy replaced it.
:::

**2. Secrets in environment variables.** A teammate suggests `Db__Password: "..."` under `environment:` in `compose.yaml`, since it works. Give three reasons not to.

:::answer
1. `compose.yaml` is committed to Git, so the password would be in the repository and its history for good.
2. Anyone who can run `docker inspect` (or read `/proc` on the server) sees every environment variable.
3. Environment variables are copied to every process the app starts, and often end up in logs, crash reports and support bundles.

A secret file from a folder outside Git, readable only where it's needed, avoids all three.
:::

**3. Backup and restore.** Make a backup of the database, delete everything including the volume, and bring the app back with the data restored. What does the migration step do with a restored database?

:::hint
`pg_dump --format=custom` and `pg_restore` run inside the `db` container with `docker compose exec -T`. `-T` lets you redirect a file in or out.
:::

:::solution
```text
$ docker compose exec -T db pg_dump -U library --format=custom library > library.dump
$ ls -lh library.dump
25K library.dump
$ docker compose down --volumes    # everything gone, data too
Volume library_dbdata Removed
Volume library_caddydata Removed
$ docker compose up -d db
Container library-db-1 Healthy
$ docker compose exec -T db pg_restore -U library -d library < library.dump
$ docker compose up -d
$ docker compose logs migrate | grep Applied
"Message":"Applied 0 migration(s): "
$ curl -k "https://localhost:8443/books?pageSize=1"
{"items":[{"id":1,"title":"The Paper of Signal","year":1906,"author":"Ada Lovelace","tags":["poetry","travel"],"available":2}],"next":1}
```

The restored database already has the `__EFMigrationsHistory` table, so the migration step applied nothing, and the seeding skipped too, because there were authors. A backup you've never restored is a hope, not a backup: try the restore, as here, on a schedule.
:::

## Project: Containerize the Library API

> [!PROJECT]
> Run the A9 Library API on PostgreSQL behind HTTPS, with one command:
> 1. Switch to PostgreSQL, with new migrations and a fail-fast check for the password.
> 2. A two-stage `Dockerfile` on the chiseled runtime image.
> 3. Secrets from files, never in `compose.yaml` or the image.
> 4. A one-off migration step that the API waits for.
> 5. Live and ready health checks, used by Compose.
> 6. Caddy in front with HTTPS, and forwarded headers trusted only from the proxy's network.
> 7. JSON logs in Production.

:::hint
Get one piece working at a time: the database alone (`docker compose up -d db` and `dotnet run`), then the image, then the migration step, then the proxy. `docker compose logs <service>` shows why something stopped.
:::

:::solution Project solution
All the files are shown above: `Program.cs`, `HealthProbe.cs`, the settings files, `Dockerfile`, `.dockerignore`, `compose.yaml`, `compose.override.yaml`, `Caddyfile` and `make-secrets.sh`, plus a `README.md` that says how to run it:

```markdown
# Library API

## Run everything (as on a server)

    ./make-secrets.sh          # once: creates secrets/db_password.txt
    docker compose up -d --build
    curl -k https://localhost:8443/books

`-k` is needed because the certificate comes from Caddy's own local authority.

## Develop

    docker compose up -d db
    cd LibraryApi
    dotnet user-secrets set Db:Password "$(cat ../secrets/db_password.txt)"
    dotnet run

## Where settings come from

| Setting | Development | In the containers |
|---|---|---|
| `ConnectionStrings:Library` | `appsettings.json` (localhost:5433) | `ConnectionStrings__Library` in `compose.yaml` |
| `Db:Password` | user secrets | `/run/secrets/Db__Password` (from `secrets/db_password.txt`) |
```

`Data.cs` changed only in the check constraint and the removed converter; `Seed.cs` and `QueryCounter.cs` are unchanged.
:::

> [!CHALLENGE]
> Split the network in two: a `front` network for the proxy and the API, and a `back` network with `internal: true` for the API, the migration step and the database. Show that the proxy can no longer reach the database, and that the database can't reach the internet. Then add a `backup` service that runs `pg_dump` every night into a folder on the host, and keeps the last seven.

## Quick reference

| You want | Write |
|---|---|
| Publish for a server with .NET | `dotnet publish -c Release -o out` |
| Publish with the runtime included | `dotnet publish -c Release -r linux-x64 --self-contained` |
| Build an image | a two-stage `Dockerfile`, `FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled` |
| A setting from the environment | `Section__Key=value` |
| Settings from secret files | `builder.Configuration.AddKeyPerFile("/run/secrets", optional: true)` |
| A password kept out of the connection string | `new NpgsqlConnectionStringBuilder(cs) { Password = ... }` |
| Start after the database is healthy | `depends_on: { db: { condition: service_healthy } }` |
| Start after a step finished | `condition: service_completed_successfully` |
| Health endpoints | `AddHealthChecks().AddDbContextCheck<T>(tags: ["ready"])`, `MapHealthChecks(path, options)` |
| Real scheme and client IP behind a proxy | `Configure<ForwardedHeadersOptions>`, `app.UseForwardedHeaders()` first |
| JSON logs | `"Logging": { "Console": { "FormatterName": "json" } }` |
| Back up PostgreSQL | `docker compose exec -T db pg_dump -U user --format=custom db > file` |

## Self-check

**1.** Why does the API have a `--migrate` mode instead of migrating when it starts?

:::answer
So that migrating happens once, in one place, before any copy of the API starts. Two copies migrating at once can clash, and a failed migration shouldn't take running copies of the app down. Compose starts the API only after the migration step exits with 0.
:::

**2.** What's the difference between `/health/live` and `/health/ready`?

:::answer
Live says the process is running and answering; if it fails, restart the app. Ready says the app can do its work, including reaching the database; if it fails, stop sending traffic, because restarting won't fix the database.
:::

**3.** Why does the API only trust forwarded headers from certain networks?

:::answer
Anyone can send an `X-Forwarded-For` header. If the app believed it from everyone, a client could pretend to be any IP address, and get around rate limits or blocklists, or fill the logs with lies. Only the proxy's network is trusted, and the proxy sets the header itself.
:::

**4.** The API container can't read `/run/secrets/Db__Password`, but PostgreSQL could read the same file. Why?

:::answer
The file was readable only by its owner. PostgreSQL's start script reads it as root, and root can read anything. The API runs as a non-root user, so it couldn't. The file has to be readable by the user the API runs as.
:::

**5.** Which of the three publish options does the `Dockerfile` use, and why?

:::answer
Framework-dependent (`dotnet publish -c Release -o /app`): the runtime image already has ASP.NET Core, so the image only adds the app's own 7 MB.
:::

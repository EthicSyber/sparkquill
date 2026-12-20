---
title: "A0: Lab setup"
group: "Part 0: Lab setup"
summary: Get your ASP.NET Core lab ready: SDK and dev certificate, a web project that runs, dotnet watch, curl and .http files, and the optional tools for later modules.
labs: [dotnet-cli-workflow]
---
## What you'll do

- Check the .NET SDK and trust the development HTTPS certificate
- Create, run and hot-reload a web app
- Send requests with `curl` and a `.http` file
- Know which extra tools later modules need

If you haven't installed anything yet, do the shared [Lab setup](/docs/lab-setup) page first.

## Checklist

- [ ] `dotnet --list-sdks` shows an 11.0 SDK
- [ ] `dotnet dev-certs https --check --trust` reports a trusted certificate
- [ ] VS Code has **C# Dev Kit** and **REST Client** (or you're using Rider, which has both built in)
- [ ] `~/CodingLab/aspnet` exists

## Create and run a web app

```bash
cd ~/CodingLab/aspnet
dotnet new web -n LabCheck
cd LabCheck
dotnet watch
```

The terminal prints the URL, for example `http://localhost:5123`. Open it, and you should see `Hello World!`. Change the text in `Program.cs` and save: the browser shows the new text after a refresh, because `dotnet watch` hot-reloads the app.

> [!HINT]
> The ports come from `Properties/launchSettings.json`. To pick your own: `dotnet watch --urls http://localhost:5240`.

## Send requests from the terminal

Open a second terminal tab and run:

```bash
curl -i http://localhost:5123/
```

`-i` shows the status line and headers as well as the body. You'll use it constantly.

## Send requests from a file

Create `LabCheck.http` next to `Program.cs`:

```text
@base = http://localhost:5123

GET {{base}}/
###
GET {{base}}/does-not-exist
```

In VS Code, click **Send Request** above each request; the response opens beside it. The second one should return `404 Not Found`.

## Tools for later modules (install when you get there)

| Module | Tool | Install |
|---|---|---|
| A8+ (EF Core) | `dotnet-ef` | `dotnet tool install --global dotnet-ef` |
| A8+ | a SQLite viewer | the **SQLite Viewer** VS Code extension, or DB Browser for SQLite |
| A20 (deployment) | Docker Desktop | [docker.com](https://www.docker.com/products/docker-desktop/) (Apple Silicon build) |
| A17, J30 | a browser with DevTools | already installed |

> [!PITFALL]
> If the app fails with "address already in use", an earlier run is still alive. Find and stop it with Ctrl+C in its terminal, or run on another port with `--urls`.

## Save your progress

```bash
cd ~/CodingLab && git add aspnet && git commit -m "A0: lab ready"
```

Next: **A1: How the web works, and your first ASP.NET Core app**.

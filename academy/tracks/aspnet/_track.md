---
title: "ASP.NET Core: zero to hero"
summary: Build web apps and APIs with .NET. From how HTTP works to minimal APIs, middleware, databases, authentication, Razor Pages, Blazor, real-time, testing, security and deployment.
project: A growing set of APIs → a full-stack Expense Tracker
school: C# and .NET
order: 4
decks: [http-status-codes, web-dev, csharp]
quiz: aspnet-quiz
labs: [dotnet-cli-workflow]
tags: [csharp, web]
---
## How this track works

ASP.NET Core is .NET's framework for everything web: JSON APIs, server-rendered pages, interactive UIs and real-time apps. This track goes deeper than the C# Guide's Part 5, which is a tour of the same ground. Here every topic gets its own module.

**Before you start:** be comfortable with C# up to classes, interfaces, collections, LINQ, exceptions and async (C# Guide Parts 1–4, or Pocket Quest through L17). Each module links back to the C# it relies on.

Every module has explanations, hints and pitfalls, practice with hidden solutions, a small project, a quick-reference table and a self-check, like the C# Guide.

## The path

| Part | Modules | You'll be able to… |
|---|---|---|
| 1. The web and APIs | A1–A7 | explain HTTP, and build validated, well-structured JSON APIs with DI, middleware, error handling and logging |
| 2. Data | A8–A10 | store and query data with EF Core, relationships, migrations and caching |
| 3. Identity and security | A11–A13 | add login, tokens, roles and policies, and defend against the OWASP top risks |
| 4. Server-rendered and interactive UI | A14–A17 | build Razor Pages, MVC, Blazor and real-time SignalR apps |
| 5. Production | A18–A21 | test, run background work, deploy, and ship the full-stack capstone |

The capstone pairs with the JavaScript track's final module: your ASP.NET Core API, and a JavaScript front end that calls it.

> [!TIP]
> Keep a terminal running `dotnet watch` and a second one for `curl`, or use a `.http` file in VS Code or Rider. Seeing the actual requests and responses is the fastest way to understand the web.

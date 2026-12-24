---
title: "Django: from a first page to full-scale sites"
summary: "Build real web applications with Django: a private command vault with search and accounts, then a help desk that holds up under attack and load, then full-scale projects for many teams."
project: 23 lessons → six sites that hold up
school: Python
order: 25
decks: [python, web-dev]
quiz: django-quiz
labs: [python-repl-basics, python-functions]
tags: [python, web, django, secure-coding]
---
## How this track works

You build **web applications** here, from the first page to sites that many people can rely on. Django is a Python framework that brings the parts nearly every site needs: a database layer, forms, sign-in, an admin site and protection against the usual attacks. You write what's special about yours.

There are three parts:

1. **A command vault.** One small site that grows lesson by lesson, until it has search, accounts and tests. This is where you learn Django itself.
2. **Emberdesk, a help desk.** The same skills under real conditions: two people pressing the same button, files from strangers, a million rows, changes while people are working, and somebody trying to break in.
3. **Full-scale projects.** A service for many teams, a shop, a monitor, and a package of your own.

Every lesson has:

- **what you'll build** and **what you'll learn**
- the build, step by step, with the real output of each command
- practice with hidden solutions, and a larger project with its full solution
- a quick-reference table and a self-check

> [!TIP]
> You need some Python first: functions, dictionaries, imports and a first look at classes. [Python projects P0 to P3](/tracks/python-projects) cover that. You don't need SQL or JavaScript.

The code was run on Django 6.1 with Python 3.14.

## The path

### Part 1: A command vault

| Module | Project | You'll learn |
|---|---|---|
| D0 | A project, a first page and Git | requests and responses, settings, URL patterns, the error page, XSS |
| D1 | A list and a detail page | templates, layouts, named addresses, static files, escaping |
| D2 | The vault in a real database | models, migrations, queries, your own commands, transactions |
| D3 | An editor for you and a colleague | the admin site, filters, bulk actions, groups and permissions |
| D4 | Add, change and delete | forms, your own checks, CSRF, redirect after POST |
| D5 | Search over thousands of commands | many-to-many, `Q`, paging, the N+1 problem, indexes |
| D6 | Private commands for each user | sessions, sign-in, ownership, permissions, IDOR |
| D7 | A test suite for the vault | `TestCase`, the test client, test data, query counts, coverage |

### Part 2: Emberdesk, built to last

| Module | Project | You'll learn |
|---|---|---|
| D8 | The Emberdesk help desk, first version | PostgreSQL, settings, a custom user model, linting, CI |
| D9 | Tickets with a state and a history | constraints, transactions, row locks, races, an audit trail |
| D10 | A ticket board | class-based views, mixins, template partials, `fetch` |
| D11 | Attachments on tickets | uploads, storage, file checks, private downloads |
| D12 | Notifications | Django's Tasks, a worker, `on_commit`, retries |
| D13 | A hardened site and a list of proof | the OWASP Top 10, CSP, rate limits, secure cookies |
| D14 | The Emberdesk API | JSON views, Django REST framework, tokens, limits, documentation |
| D15 | A help desk with a million tickets | query plans, indexes, search, caching |
| D16 | A live ticket page | async views, server-sent events, PostgreSQL notifications |
| D17 | Three changes without downtime | safe migrations, data migrations, locks |
| D18 | Emberdesk, running | Gunicorn, containers, a proxy, logs, backups, deploys |

### Part 3: Full-scale projects

| Module | Project | You'll learn |
|---|---|---|
| D19 | Emberdesk for many organisations | multi-tenancy, roles, invitations, row security |
| D20 | Kilnshop, with a pretend payment company | money, stock under pressure, webhooks, idempotency |
| D21 | Cinderwatch | scheduling, many workers, alerts, time series, charts |
| D22 | A reusable Django app on PyPI | packaging, test matrix, docs, versions |

D0 to D12 are written. The rest are outlines for now, and they arrive in order.

## Related

- [HTML & CSS](/tracks/html-css) and [Beautiful pages: templates you can reuse](/tracks/web-templates), for pages that look good: what you make there goes straight into Django's templates
- [Python reference](/python-reference/glossary) and [web reference](/web-reference/glossary)
- [SQL from the ground up](/tracks/sql-foundations), for the other side of the database lessons

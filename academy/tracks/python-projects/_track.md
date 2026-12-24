---
title: "Python projects: build useful tools"
summary: Learn Python by building things you will actually use. Each module is one real project, from a password generator to a web API, with the standard library and the most useful packages explained along the way.
project: 13 useful projects → your own Python toolbox
school: Python
order: 20
decks: [python]
quiz: python-projects-quiz
labs: [python-repl-basics, python-functions, python-data-drills, python-security-toolkit]
tags: [python]
---
## How this track works

This track teaches Python **project by project**. Every module builds one complete, useful tool, and introduces the parts of Python that tool needs. When a module uses something new, it links to the [Python reference](/python-reference/glossary), so you can read the details there and come back.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with hints and pitfalls
- practice tasks with hidden solutions
- the full project solution, tested on Python 3.12 and later
- stretch goals, a quick-reference table and a self-check

> [!TIP]
> No other programming language is assumed: P0 starts from installing Python. When a module meets a new idea, such as indentation for blocks or duck typing, it explains it there and links to the reference page.

## The path

| Module | Project | You'll learn |
|---|---|---|
| P0 | Set up your workshop | Python, uv, VS Code, the REPL, running and debugging a script |
| P1 | Password generator CLI | `secrets`, `string`, `argparse`, functions, entropy |
| P2 | Downloads folder organizer | `pathlib`, `shutil`, dicts, dry runs, an undo log in JSON |
| P3 | Security log analyzer | `re`, `Counter`, `datetime`, generators, reports |
| P4 | Weather CLI | `requests`, APIs, JSON, caching, environment variables |
| P5 | Expense tracker | `sqlite3`, dataclasses, CSV export, subcommands |
| P6 | Polite web scraper | `httpx`, BeautifulSoup, `robots.txt`, rate limits |
| P7 | Tasks REST API | FastAPI, Pydantic, tests with TestClient |
| P8 | Daily report automation | pandas, scheduling, email, logging |
| P9 | Ship it | pytest, ruff, type hints, packaging, publishing |
| P10 | Log dashboard | following live logs, SQL for charts, SVG, Jinja2, safe pages |
| P11 | A file importer that can't be broken | checking input at the edge, all-or-nothing saves, safe file writes, logging, Hypothesis |
| P12 | A search engine for your notes | an inverted index, BM25, phrases, updating only what changed, measuring quality |

All thirteen projects are written, each with a full solution and tests.

## Related

- [Python full scale](/tracks/python-full-scale) is the next step: large programs that grow over several lessons
- [Python reference](/python-reference/glossary): built-ins, standard library and libraries
- The **Python** quiz deck and the Python code labs, linked on each module

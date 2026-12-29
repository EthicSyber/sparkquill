# SparkQuill Roadmap

Where SparkQuill is going, in the order it is planned. Each milestone should ship as a tagged release with its own CHANGELOG entry. Items can move as priorities change.

Status key: ✅ done · 🔨 in progress · ⬜ planned · 💭 idea, needs a decision

---

## v1.0: Foundation ✅ (2026-12-20)

Rebuild QuizModel and CCNA_STUDY as one robust static site.

- ✅ Static site for GitHub Pages, no build step and no backend
- ✅ SparkQuill exceptions toolkit with stable error codes
- ✅ Validated deck schema (`sparkquill.deck/1`) with limits
- ✅ Quiz engine: filters, limits, seeded shuffle, save and resume, results breakdown, retry missed
- ✅ Multiple choice, true/false and select-all-that-apply questions
- ✅ Builder with live validation, local save, JSON import/export and legacy import
- ✅ All 308 legacy questions converted into 9 decks, with data bugs fixed
- ✅ Cyber theme, keyboard play, reduced-motion and high-contrast support
- ✅ Strict CSP, no HTML injection sinks, fault screens instead of blank pages
- ✅ Unit and site tests, CI, and automatic Pages deploy
- ✅ MIT licence under EthicSyber

## v1.1: Python data layer and strict build ✅ (2026-12-20)

- ✅ `sparkquill` Python package (standard library only) with a full CLI
- ✅ Python exceptions toolkit sharing every `SQ_*` code with the web app
- ✅ Canonical JSON Schema for decks; Python and JS validators proven identical by shared fixtures
- ✅ One format only: unknown fields, old formats and stray files are refused everywhere
- ✅ Strict website build into `_site/` (CSP, links, JS sinks, hashes, versions) with `build-info.json`
- ✅ Legacy conversion, CSV import/export, terminal quiz
- ✅ CI on Python 3.10–3.14 and Node 22

## v1.2: Typed answers and new decks ✅ (2026-12-20)

- ✅ New `command` question type: type a command or a line of code at a terminal prompt
- ✅ Five match modes (`command`, `abbrev`, `code`, `exact`, `regex`), identical in Python and the browser
- ✅ Typed answers in the web player, the builder (with a "test an answer" box), the terminal quiz and CSV
- ✅ Cybersecurity cert decks: PenTest+, SecAI+, OSCP+, CPENT
- ✅ Coding decks: Python, C#, web development
- ✅ README styled like the site

## v1.3: Terminal Lab ✅ (2026-12-20)

Where SparkQuill started: learn the command line by doing, with a lesson first and the clock running.

- ✅ **Lesson briefings**: any question can carry a short `lesson` shown before it ("BRIEFING"), so a run teaches a command and then asks you to use it
- ✅ **Timed challenges**: any question can carry a `timeLimit` (5–900 seconds). The web player counts down and locks the answer at zero; the terminal quiz times your answer. Timers can be turned off per run
- ✅ **System recon decks**: "what's happening on this box?" for Linux, macOS and Windows (processes, network sockets, users and logons, services, persistence, logs), lesson then timed typed answer
- ✅ **Terminal Lab**: a simulated terminal with a scenario, objectives and realistic output. Shells: bash, zsh, Windows CMD and PowerShell
- ✅ New lab format `sparkquill.lab/1` with its own JSON Schema, validated identically in Python and the browser
- ✅ Labs in the browser (`terminal.html`) and in a real terminal (`sparkquill lab <id>`), with hints, history, `cd` that moves the prompt, an optional countdown and best times saved locally
- ✅ First labs: Linux incident triage, macOS persistence hunt, Windows CMD triage, PowerShell triage, and shell basics for bash, CMD and PowerShell

## v1.4: Code labs and XP ✅ (2026-12-20)

- ✅ Language consoles in labs: Python (`>>>`), C# (`>`) and Rust (`>>`), with each language's own errors
- ✅ 15 new labs: Python (REPL basics, data drills, security standard library), C# (interactive basics, LINQ drills, dotnet CLI), Rust (evcxr basics, cargo workflow), Linux (pipes and text, users and permissions, services and disks, cron and systemd timers), Windows Task Scheduler, macOS launchd and macOS scripting
- ✅ XP, seven ranks, eleven badges and daily streaks, on the site and in `sparkquill profile`, scored the same way in Python and JavaScript
- ✅ Wrong-command counting and a Clean run bonus
- ✅ v1.4.1: one menu on every page (Home, Quizzes, Labs, GitHub), a home page with your progress, and a separate Quizzes page

## v1.5: Cisco labs and the Python API page ✅ (2026-12-20)

- ✅ **Cisco IOS shell** for labs (`"platform": "cisco", "shell": "ios"`): real modes (`>`, `#`, `(config)#`, `(config-if)#` and nine more), `enable`, `conf t`, `exit`, `end`, `do show …`, `hostname` renaming the prompt, IOS-style errors with the `^` marker, and shortened words (`sh ip int br`)
- ✅ 10 Cisco labs. CCNA: first steps on a router, VLANs and trunks, spanning tree, router-on-a-stick with DHCP, single-area OSPF, troubleshooting a down branch, SSH and access lists. CCNP: multi-area OSPF, eBGP to two providers, EtherChannel and HSRP
- ✅ **Python API page** on the site (`api.html`), built from `docs/PYTHON.md` by a small, safe Markdown renderer (`sparkquill.mdhtml`), with a contents filter and copy buttons. Python API joins the main menu
- ✅ README and About: SparkQuill is built on the QuizModel project and its networking study notes

## v1.6: The Academy ✅ (2026-12-20)

CodingAcademy, a separate Blazor app, joins SparkQuill: lessons teach, quizzes and labs test.

- ✅ Six tracks (C# Guide, Pocket Quest, Sentinel, ASP.NET Core, JavaScript, HTML & CSS), the C# reference and the Academy docs, as Markdown in `academy/`, built into static lesson pages
- ✅ Callouts, reveal blocks, highlighted code, and runnable JavaScript and HTML examples in a sandboxed runner
- ✅ Lessons and tracks link to the decks and labs that test them
- ✅ Mark as done for XP, two new badges, notes with export and import, progress bars and search
- ✅ Strict checks: front matter, file names, deck and lab ids, links between lessons, and every generated page's CSP

## v1.7: C# and .NET reference ✅ (2026-12-20)

Your ask: more C# and .NET, with terms, syntax and how-to. First of four stages.

- ✅ Reference **shelves**: `academy/reference/` (C#) plus room for `<lang>-reference/` shelves, each with a `_shelf.md`
- ✅ C# and .NET reference grows from 20 to 49 pages: a glossary of terms, a syntax cheat sheet, every keyword, C# and .NET versions, methods, tuples, namespaces, iterators, C# 15 unions and closed hierarchies, extension members, operators and indexers, attributes and reflection, regex
- ✅ .NET platform pages: NuGet and project files, dependency injection, configuration and options, logging, HttpClient, EF Core, unit testing, minimal APIs, background services
- ✅ How-to pages: console input, CSV, calling a REST API, a console menu app, a command-line tool, publishing, debugging

## v1.8: C# lessons ✅ (2026-12-20)

- ✅ C# Guide Part 2 core, written in full: M9 classes and objects, M10 properties and encapsulation, M11 structs, records and enums, M12 null safety, M13 inheritance and polymorphism, M14 interfaces. Each has practice with solutions, a project with hints and a compiled solution, a quick reference and self-check questions
- ✅ ASP.NET Core: A4 dependency injection and configuration, A5 middleware and the request pipeline (projects run and curl-tested)
- ✅ New lessons link to the C# and .NET reference pages

## v1.9: Web reference ✅ (2026-12-20)

- ✅ `web-reference/` shelf, 31 pages: a web glossary, JavaScript, HTML and CSS cheat sheets, 12 JavaScript pages (values and equality, strings, arrays, objects and classes, functions and closures, modules, promises and async, errors and debugging, the DOM, events, fetch and JSON, storage), 3 HTML pages (semantics, forms, an accessibility checklist), 7 CSS pages (selectors and the cascade, box model, flexbox, grid, responsive design, custom properties and theming, animation) and 5 how-tos
- ✅ 40 runnable examples (Run and Edit right on the page), all checked to run without errors

## v1.10: Python projects and reference ✅ (2026-12-21)

- ✅ `python-reference/` shelf, 32 pages: a glossary, a syntax cheat sheet, every built-in function, what each version added (3.10–3.15), 9 language pages, 10 standard library pages (a tour of the batteries, pathlib, collections and itertools, datetime, JSON/CSV/SQLite, regex, os/subprocess/shutil, argparse and logging, asyncio, urllib), 5 library pages (a map of the most useful packages, requests and httpx, pytest, FastAPI, pandas) and 4 how-tos (a CLI tool, file chores, packaging and publishing, scheduling)
- ✅ Python projects track (P0–P9): P0 setup, P1 password generator, P2 folder organizer and P3 security log analyzer written, each with a tested project solution; P4–P9 outlined (weather CLI, expense tracker, web scraper, tasks API, daily report, ship it)

## v1.11: C#, continued ✅ (2026-12-21)

Your ask: continue C#, then Python, then add Rust and C. First of four stages.

- ✅ C# Guide, Part 3: M15 generics, M16 collections, M17 delegates, lambdas and events, M18 LINQ (projects compile with no warnings and run with the output shown)
- ✅ ASP.NET Core: A6 error handling and ProblemDetails, A7 logging, health checks and observability, A8 EF Core basics (projects run and curl-tested)

## v1.12: Python, continued ✅ (2026-12-21)

- ✅ Python projects P4–P9: weather CLI, expense tracker, web scraper, tasks API, daily report, ship it (every solution runs and its tests pass; the P9 packaging setup was built, linted, type-checked and installed from the wheel)

## v1.13: Rust ✅ (2026-12-21)

- ✅ Rust tools track: R0 setup, R1 word counter, R2 to-do list, R3 SSH attack detector, R4 grep of your own (each project built, tested and Clippy-clean); R5–R9 outlined
- ✅ `rust-reference/` shelf, 36 pages: glossary, syntax, versions and editions, 18 language pages, the standard library, Cargo, Clippy, the most useful crates, three how-tos and compiler errors (every example compiled on Rust 1.100)
- ✅ Rust Fundamentals quiz deck (33 questions)

## v1.14: C ✅ (2026-12-21)

- ✅ C from the ground up track: C0 setup, C1 hex viewer, C2 word counter with its own hash table, C3 string library, C4 SSH log analyzer (each project builds warning-free with GCC and Clang, and its tests pass under ASan, UBSan and Valgrind); C5–C9 outlined
- ✅ `c-reference/` shelf, 27 pages: glossary, syntax, standards and compilers, 11 language pages, the standard library and POSIX, build tools, debugging and sanitizers, secure C, three how-tos (including C and Rust) and warnings and crashes (every example compiled with GCC 14)
- ✅ C Fundamentals quiz deck (33 questions)

## v1.15: Rust, continued ✅ (2026-12-21)

- ✅ Rust tools R5–R9: portprobe (threads and channels), uptime (tokio and reqwest), tripwire (SHA-256 and rayon), a notes API (axum and SQLite) and ship it (docs, lints, CI, release binaries, trusted publishing); every project tested and Clippy-clean

## v1.16: C, continued ✅ (2026-12-21)

- ✅ C from the ground up C5–C9: a tiny shell, a TCP port checker, an image filter (fuzzed), an arena allocator (benchmarked), and ship it (one CMake project, hardening, CI on Linux and macOS, fuzzing in CI, release archives); every project tested under ASan, UBSan and Valgrind

## v1.17: C# and web lessons, continued ✅ (2026-12-21)

- ✅ C# Guide M19–M23: iterators, exceptions, files and JSON, dates and time zones, async (every example run on .NET 10)
- ✅ ASP.NET A9–A11: relationships and queries, caching and performance (measured), authentication with Identity and JWTs
- ✅ HTML H4 tables and H5 forms, JavaScript J4 operators, Pocket Quest L6 part 2 (virtual and override)

## v1.18: Databases and query languages ✅

Asked for on 2026-12-21: SQL, NoSQL and KQL. Shipped in parts: SQL in 1.18.0, NoSQL in 1.18.2, KQL in 1.18.3 and the SQL console in 1.18.4. The tracks' outlined lessons continue in v1.19.

- ✅ **SQL reference** shelf (1.18.0): 29 pages from SELECT to window functions, joins, transactions, constraints, schema design, indexes and query plans, views and triggers, JSON, SQLite and PostgreSQL in practice, migrations and backups, how-tos and an errors page, with SQL injection and tested parameterised queries in Python, C#, Rust and C. Every example runs on both SQLite and PostgreSQL, and the output shown is real.
- ✅ **SQL track** of projects (1.18.0: S0 setup, S1 library catalogue, S2 members and loans, S3 the monthly sales report and S4 hunting in an SSH log; 1.19.0: S5 migrations and a data layer, S6 PostgreSQL for an app, S7 a million rows, S8 search a document library and S9 ship it)
- ✅ **SQL console** (1.18.4): real SQLite in the browser (sql.js 1.17.0, the site's first vendored third-party code, MIT licence shipped with it) on the shop database, with 16 exercises from SELECT to window functions that check answers against the model solution's rows. Linked from the Labs page, the SQL shelf and S0
- ✅ **NoSQL reference** shelf (1.18.2): 27 pages on MongoDB (documents and BSON types, queries, projection and paging, updates, arrays, the aggregation pipeline, `$lookup`, indexes and `explain`, schema design and validation, transactions) and Redis (data types, caching patterns, counters and rate limits, streams and pub/sub), the kinds of NoSQL and when to choose which, NoSQL injection, securing both servers, Python how-tos and an errors page. Every example runs on MongoDB 8 or Redis 8, and the output shown is real.
- ✅ **NoSQL track** of projects (1.18.2: N0 setup, N1 a recipe box, N2 the shop's sales report, N3 a game leaderboard and sessions and N4 hunting in an SSH log; 1.19.1: N5 a data layer in Python, N6 changing the shape, N7 a million events, N8 live updates and N9 ship it)
- ✅ **KQL reference** shelf (1.18.3): 27 pages from the pipe and `where` to `summarize`, time, parsing, JSON, joins, `let` and functions, row order, time series and charts, hunting patterns for sign-in attacks, processes and persistence, and network beacons, detection rules, fast and safe queries, Python and timeline how-tos and an errors page. Every query runs on the Kusto engine (the emulator) against a Sentinel and Defender style dataset in `datasets/kql/`, and the output shown is real.
- ✅ **KQL threat hunting** track (1.18.3: K0 setup, K1 password spray and brute force, K2 the stolen account, K3 a server break-in and K4 from phishing to beacon; 1.19.2: K5 SSH on Linux, K6 hunts into detections, K7 a hunting library, K8 baselines and anomalies and K9 ship it)
- ✅ Quiz decks with typed query answers: ✅ SQL (1.18.0, 35 questions), ✅ NoSQL (1.18.2, 35 questions), ✅ KQL (1.18.3, 36 questions)
- ✅ SQL and KQL syntax highlighting in lessons (1.18.0)

## v1.19: Academy, more ✅

- ✅ Write the outline lessons that were left, track by track (✅ SQL S5 to S9 in 1.19.0; ✅ NoSQL N5 to N9 in 1.19.1; ✅ KQL K5 to K9 in 1.19.2; ✅ C# Guide M24 testing to M30 capstone in 1.19.7, so the C# Guide is complete; ✅ ASP.NET A12 authorization to A14 Razor Pages in 1.19.8; ✅ HTML & CSS H6 page structure to H8 the cascade in 1.19.9; ✅ JavaScript J5 strings to J9 objects and JSON in 1.19.10, so Part 1 of the JavaScript track is complete; ✅ Pocket Quest L6 part 3 sealed and L7 interfaces in 1.19.11; ✅ Sentinel S3 first detection rule and S4 keys and identity in 1.19.12; ✅ Sentinel S5 missing data and S6 the rule base class in 1.19.13; ✅ Sentinel S7 parsers and sinks in 1.19.14; ✅ Sentinel S9 sliding windows and S10 extension members in 1.19.15; ✅ Sentinel S11 collections and S12 LINQ reports in 1.19.16; ✅ Sentinel S13 alert events and S14 streaming in 1.19.17; ✅ Sentinel S15 errors and results and S16 config and export in 1.19.18; ✅ Sentinel S17 tailing live logs and S18 testing detection rules in 1.19.19; ✅ Sentinel S19 project structure and S20 DI and options in 1.19.20; ✅ Sentinel S21 the Alerts API and S22 cases and audit trail in 1.19.21; ✅ Sentinel S23 securing Sentinel itself and S24 ship it in 1.19.22; ✅ Sentinel extra hashing and IOC matching in 1.19.23, so Sentinel is complete apart from S8 unions; ✅ ASP.NET A15 MVC and A16 Blazor in 1.19.24; ✅ A17 SignalR and A18 background work in 1.19.25; ✅ ASP.NET A19 testing, A20 deployment and A21 the Expense Tracker capstone in 1.19.26, so the ASP.NET track is complete; ✅ HTML & CSS H9 the box model, H10 units, colour and typography, and H11 flow and positioning in 1.19.27; ✅ HTML & CSS H12 flexbox, H13 grid and H14 responsive design in 1.19.28; ✅ HTML & CSS H15 custom properties and theming, H16 transitions and animation, and H17 modern CSS in 1.19.29; ✅ HTML & CSS H18 accessibility, H19 forms and components, H20 organizing CSS and H21 the Expense Tracker capstone in 1.19.30, so the HTML & CSS track is complete; ✅ JavaScript J14 the DOM, J15 events, J16 forms and J17 browser storage in 1.19.31; ✅ JavaScript J18 the todo app, J19 closures, J20 classes and J21 modules in 1.19.32; ✅ JavaScript J22 errors and debugging, J23 async and J24 fetch in 1.19.33; ✅ JavaScript J25 Map, Set and generators, J26 regular expressions and J27 npm and Vite in 1.19.34; ✅ JavaScript J28 TypeScript, J29 testing and J30 the Expense Tracker front end in 1.19.35, so the JavaScript track is complete; ✅ Pocket Quest L9 generic inventory, L10 extension members and L11 collections in 1.19.36; ✅ Pocket Quest L12 LINQ, L13 events and L14 iterators in 1.19.37, with a console lab for the arc; ✅ Pocket Quest L15 errors, L16 saved games and L17 async in 1.19.38; ✅ Pocket Quest L18 tests, L19 project structure and L20 dependency injection in 1.19.39, with a console lab for the arc; ✅ Pocket Quest L21 the web server, L22 the database, L23 middleware and logging and L24 publishing and containers in 1.19.40, so Pocket Quest is complete apart from L8 unions; ✅ Pocket Quest L8 items as unions and Sentinel S8 findings as unions, both with C# 15, in 1.19.41, so every lesson in the Academy is written)
- ✅ A short quiz deck per track, built from the lessons' self-check questions, so every lesson can link to a matching quiz (1.19.3: 12 decks, 420 questions; every written lesson has a "Quiz on this lesson" link that opens only its questions)
- ✅ C# code labs for the Pocket Quest and Sentinel projects, a console lab per written arc (1.19.4: Pocket Quest "objects first" and "abstractions", Sentinel "events and parsing"; every output is real C# console output)
- ✅ Notes in Markdown, and notes inside the XP profile export (1.19.6: notes take a safe Markdown subset with a preview; "Download as Markdown" for every note; one backup file with your XP profile and every note, restorable on the site and with `sparkquill profile --import`)
- ✅ Full-text lesson search (1.19.5: an index of every lesson, reference page and doc, built at build time; results link to the matching section and quote it)

## v1.20: Academy, wider ✅

After the outline lessons are written, every school grows: more projects to build on, and more on writing code that holds up.

- ✅ **Data dashboard** (1.20.0): a page that opens your own data files or practice files (CSV, JSON, JSON Lines, logs, Excel, SQLite, Parquet, XML, also gzipped or zipped), then filters and charts them in the browser, with nine practice files and 27 questions
- 💭 Data dashboard, next: Zstandard-compressed Parquet in every browser, packet captures (pcap), and joining two files
- ✅ **Security dashboards** as projects: ✅ a sign-in and alert dashboard in KQL and Sentinel workbooks (K10, 1.20.4), ✅ a log dashboard in Python (P10, 1.20.5), ✅ a live web dashboard for the C# Sentinel project (1.20.6)
- ✅ **Robust code** lessons in every language: input validation, error handling, testing, logging, fuzzing and safe defaults. ✅ Python (P11) and Rust (R10), 1.20.7; ✅ C (C10) and C# (M31), 1.20.8; ✅ JavaScript (J31) and SQL (S10), 1.20.9; ✅ NoSQL (N10), KQL (K11) and Bash (LX12), 1.20.10
- ✅ More projects in Rust, Python, C, SQL, NoSQL, KQL and web development: ✅ a search engine for notes in Python (P12) and a crash-safe key-value store in Rust (R11), 1.20.14; ✅ a CHIP-8 emulator in C (C11) and room bookings that can't overlap in SQL (S11), 1.20.15; ✅ a map search in MongoDB and Redis (N11) and risk scores from weak signals in KQL (K12), 1.20.16; ✅ a canvas game in JavaScript (J32) and a portfolio that prints well in HTML & CSS (H22), 1.20.17
- ✅ More C#, and more game projects that keep growing lesson after lesson, like Pocket Quest: ✅ **Cinderdeep**, a stealth roguelike in C# (✅ D0–D4 in 1.20.11: the window, maps, turns, random levels and line of sight; ✅ D5–D10 in 1.20.12: path finding, drone brains, items, replays, balance and shipping), ✅ **Small C# tools** in 1.20.13 (T1–T6: duplicate finder, secret scanner, link checker, password vault, spreadsheet, chat server)
- ✅ **Linux from the ground up**: a 12-lesson Linux track (the shell, files and permissions, processes, services, networking, logs and hardening) with Terminal Labs to match. LX0–LX3 and two labs (1.20.1), LX4–LX7 and three labs (1.20.2), LX8–LX11 and three labs (1.20.3)
- ✅ **Linux reference** shelf (1.25.47): 37 pages on the shell, text tools, files and disks, services and logs, networking, and the kernel's namespaces, cgroups and capabilities, with five how-to pages, every output from real Ubuntu 26.04 machines

## v1.21: Terminal Lab, level two ✅

- ✅ **Lab builder** page: write a scenario, objectives and outputs with live validation (like the deck builder) (1.21.1)
- ✅ A small virtual filesystem per lab, so `ls`, `cd` and `cat` agree with each other without listing every output by hand (1.21.0)
- ✅ Tab completion and `man`/`Get-Help` pages for the commands a lab knows (1.21.0)
- ✅ **Speed-run mode**: a ladder of timed command challenges with a combo multiplier and a local leaderboard (1.21.2)
- ✅ More Cisco labs: EIGRP, NAT and PAT, IPv6 addressing and OSPFv3, port security and DHCP snooping, route redistribution, BGP path attributes beyond local preference (1.21.4)
- ✅ IOS labs whose `show running-config` reflects what you typed (1.21.4)
- ✅ More labs: networking (`ip`, `dig`, `Test-NetConnection`), file forensics (`find`, `stat`, `Get-FileHash`), Active Directory recon (`net`, `Get-AD*`), bash and PowerShell scripting, Go and JavaScript consoles (1.21.5)
- ✅ Multi-line code objectives (a function or a loop, not just one line) (1.21.2)
- ✅ Rank and streak on the library page (1.21.2) (export and import of the profile shipped in 1.19.6)
- 💭 A daily challenge: one random timed command question per day, same for everyone (seeded by date, no server)

## v1.22: Hardening and polish ✅

Make the foundation provably solid before adding features.

- ✅ Browser end-to-end tests (Playwright) in CI: every page, library, full run, resume, builder, import, labs, 404 (v1.22.0)
- ✅ The site is published only after every CI job has passed, and a page whose script can't start says so (v1.22.0)
- ✅ Automated accessibility audit (axe) in CI, zero violations (v1.22.1)
- ✅ ESLint and Prettier configs, enforced in CI (v1.22.2)
- ✅ Publish `sparkquill` to PyPI with a release workflow (trusted publishing, v1.2.1)
- ✅ Lighthouse budget in CI (performance, accessibility, best practices ≥ 95) (v1.22.1)
- ✅ Content review pass: duplicate questions across decks, consistent category names, typo sweep (v1.22.4)
- ✅ Builder: undo and redo, drag to reorder, collapse question cards (v1.22.3)
- ✅ "Report a problem with this question" link that opens a prefilled GitHub issue (v1.22.3)

## v1.23: Study modes ✅

Turn a quiz runner into a study tool.

- ✅ **Exam mode** (v1.23.0): a whole-run timer, no feedback until the end, CCNA-style pacing (configurable minutes and question count), also in the terminal (`sparkquill play --exam`)
- ✅ **Weak spots** (v1.23.1): a run built from the questions you miss most, across all decks
- ✅ **Spaced repetition** (v1.23.1): five Leitner boxes per question, stored locally
- ✅ Flag questions during a run and review flagged ones afterwards (v1.23.0)
- ✅ **Stats page** (v1.23.2): score trends per deck and category, streaks, time per question, memory boxes
- ✅ Export results to CSV (v1.23.2): one run, every run, every question

## v1.24: Content engine 🔨

More ways to make questions.

- ✅ **Generated questions** (v1.24.0, `sparkquill generate` and Endless practice on the site): subnetting, wildcard masks, binary/hex conversions and AD/metric lookups produced on the fly with correct answers computed, so practice never runs out
- ✅ New question types (v1.24.1): ordering (e.g. OSI layers), matching (protocol ↔ port). (Typed answers shipped in v1.2.)
- ✅ Multi-line typed answers (v1.24.1): a short script or a config block
- ✅ A readable example answer for regex questions, shown instead of the pattern (v1.24.1)
- ✅ Turn more recognition questions into typed ones (2.16.0, 412 questions in 32 decks)
- ✅ More cert decks (v1.24.2): Security+ (SY0-801), CySA+ (CS0-004), CEH v13 and eJPT, 40 questions each, weighted by exam domain
- 🔨 Grow each cert deck towards 100+ questions, weighted by exam domain (done in v1.24.9 for Security+, CySA+, PenTest+, SecAI+ and CEH; eJPT, OSCP+ and CPENT got 58 questions on scope, reports, detection and fixes in v2.4.1, and are still short on techniques)
- ✅ Mock exams per cert (v1.24.3): questions shared out by domain, at the pace of the real exam
- ✅ Images in questions (topology diagrams), with alt text required by the schema (v1.24.4)
- ✅ Study notes: turn the CCNA day-by-day notes into readable study guides linked from each deck (v1.24.6)
- ✅ Names by subject, with tags and filters for area, system and exam (v1.24.7)
- ✅ CCNA v2.0, which replaces v1.1 on 2027-02-03 (v1.24.8): questions for every exam topic, 13 more labs, and a mock exam over all the decks
- ✅ Exam topics (v1.24.8): covered, understood and mastered per topic, with levels, XP and badges, for any exam with a file in `exams/`. All nine exams have one since v1.24.9
- ✅ Study guides for the new CCNA v2.0 topics (v1.24.10): wireless, NAT, HSRP/VRRP, DNS, SNMP and syslog, virtual machines and containers, Ansible, AI in operations. Labs and exam topics link their guides
- ✅ Study guides for the smaller CCNA topics that had only questions: cable and fiber faults, client network settings, SCP and SFTP, ways to manage a network (v1.24.12)
- ⬜ Topic lists for the other exams

## Academy, deeper 🔨

New tracks and longer projects, released as they're ready.

- ✅ **Beautiful pages**: a design track with HTML and CSS, one finished page template in every lesson. ✅ B0–B7: space, type, colour, depth, motion, a dashboard, sign-in and error pages (v1.25.4). ✅ B8–B11: a manual page, an HTML email, one kit with three looks, a whole site (v1.25.12)

## v1.25: Offline and installable ✅

- ✅ Installable app and offline copy: quizzes, labs and tools, or everything with the Academy (v1.25.41)
- ✅ SparkQuill without its content (v1.25.45): `sparkquill init` starts a site of your own, and the second package `sparkquill-core` holds the code only
- ✅ Eight color themes: Neon Grid (default), Synthwave, Green Phosphor, Amber Terminal, Black Ice, Ultraviolet, Hazard and High Contrast
- ✅ Keyboard shortcut list (`?`), with keys to move around the site
- ✅ Achievements for every track, lab and exam, in four tiers, declared in `achievements/<set>.json`
- ✅ Backup and restore everything (decks and labs, run history, memory cards, flags, paused runs, lab results, leaderboards, drafts) as one file
- ✅ Assembly and compilers in the Academy: assembly from the first instruction, in ARM64 and x86-64 (AS0–AS7 in v1.25.7, AS8–AS11 in v1.25.14), and a small working compiler built step by step (CP0–CP6 in v1.25.18, CP7–CP12 in v1.25.22)

## v1.25 and later: Full-scale projects 🔨

One track per language with four large programs, from solid to expert, each growing over five or six lessons.

- ✅ Python: ✅ level 1, flintcheck, a network configuration auditor (F1.1–F1.5, 1.25.2); ✅ level 2, beaconwatch, a service that watches others day and night (F2.1–F2.5, 1.25.8); ✅ level 3, coaldb, an SQL database with its own files (F3.1–F3.7, 1.25.19); ✅ level 4, hearthring, a store on five machines that survives failures (F4.1–F4.6, 1.25.30)
- ✅ C: ✅ level 1, sparkscope, a network traffic analyzer (F1.1–F1.5, 1.25.9); ✅ level 2, torchgate, a gateway in front of web servers (F2.1–F2.5, 1.25.23); ✅ level 3, ashpack, a compression library that reads and writes gzip (F3.1–F3.6, 1.25.28); ✅ level 4, pyrewire, a TCP stack that is tested on a simulated network, and against Linux (F4.1–F4.7, 1.25.35)
- ✅ C#: ✅ level 1, flarelock, a scanner for packages with known security holes (F1.1–F1.5, 1.25.11); ✅ level 2, sparkrelay, a service that passes messages on and never loses one (F2.1–F2.5, 1.25.27); ✅ level 3, hearthserve, a web server from bare sockets (F3.1–F3.5, 1.25.33); ✅ level 4, emberproof, a log that proves nobody changed it (F4.1–F4.5, 1.25.36)
- ✅ JavaScript: ✅ level 1, tinderlock, a checker for npm packages (F1.1–F1.5, 1.25.13); ✅ level 2, cinderpost, a service that takes in webhooks and hands them on (F2.1–F2.6, 1.25.24); ✅ level 3, smeltpack, a bundler (F3.1–F3.6, 1.25.29); ✅ level 4, hearthpad, an encrypted editor for many people at once (F4.1–F4.6, 1.25.32)
- 🔨 **Rust full scale**: ✅ level 1, `sift`, a log search engine (1.25.6); ✅ level 2, `emberwire`, a server that speaks Redis's protocol (1.25.17); ✅ level 3, `cinderloop`, an async runtime (1.25.25); ✅ level 4, `ashkeep`, a replicated store tested in simulated worlds (1.25.34)
- ✅ Databases: ✅ level 1, cinderstock, a register of every machine and its weak spots in PostgreSQL (F1.1–F1.5, 1.25.21); ✅ level 2, smokebell, an alarm desk on PostgreSQL and Redis that takes in events day and night (F2.1–F2.6, 1.25.37); ✅ level 3, embertongue, one detection rule for SQL, KQL and MongoDB (F3.1–F3.6, 1.25.39); ✅ level 4, kilnvault, an evidence vault that stays correct while servers fail (F4.1–F4.7, 1.25.40)
- ✅ SQL: ✅ level 1, embertrail, answers from a click log (F1.1–F1.5); ✅ level 2, flarepath, a map of who could take over a company (F2.1–F2.5); ✅ level 3, emberstat, an extension for PostgreSQL (F3.1–F3.5); ✅ level 4, coalcount, totals that stay right while everybody writes (F4.1–F4.6). All in 1.25.49
- ✅ KQL: ✅ level 1, blazelens, one picture from six kinds of log (F1.1–F1.5, 1.25.42); ✅ level 2, emberflume, a log database that takes in lines day and night (F2.1–F2.5, 1.25.46); ✅ level 3, sparktrail, an engine that links events into attacks (F3.1–F3.5, 1.25.48); ✅ level 4, firedrill, a drill that attacks your own rules (F4.1–F4.5, 1.25.50)
- ✅ Linux: ✅ level 1, sootprint, a tool that notices every change on a group of servers (F1.1–F1.5, 1.25.43); ✅ level 2, stokehold, servers that put themselves right (F2.1–F2.5, 1.25.52); ✅ level 3, emberjar, a container runtime (F3.1–F3.6, 1.25.55); ✅ level 4, firebrick, a system that updates itself and survives power cuts (F4.1–F4.6, 1.25.56)
- ✅ NoSQL: ✅ level 1, blazebook, runbooks and incident logs in MongoDB (F1.1–F1.5, 1.25.44); ✅ level 2, flashgate, a gate in front of an API on Redis (F2.1–F2.6, 1.25.51); ✅ level 3, peatbed, a storage engine (F3.1–F3.6, 1.25.53); ✅ level 4, pyregrid, a memory of everything seen, on Cassandra in two regions (F4.1–F4.6, 1.25.54)

## Academy, deeper 🔨

Longer tracks that end in full-scale projects, released in stages next to the milestones above.

- ✅ **Java from the ground up**, with secure coding in every lesson: ✅ part 1, first programs (JV0–JV6, 2.2.0); ✅ part 2, real tools: collections, errors, files, tests, logs, dates (JV7–JV12, 2.4.0); ✅ part 3, programs that face the internet: databases, web, threads, untrusted data, passwords and encryption, shipping (JV13–JV18, 2.6.0)
- ✅ **Java full scale**, with an attack and a fix in every lesson: ✅ level 1, emberscope, a scanner that tells what a library can do (F1.1–F1.5, 2.8.0); ✅ level 2, flamewarden, a sign-in service that runs for weeks under attack (F2.1–F2.5, 2.10.0); ✅ level 3, kilnscript, a small language for scripts from strangers, compiled to Java classes (F3.1–F3.5, 2.12.0); ✅ level 4, forgequorum, a ledger on several machines that stays right when some of them lie (F4.1–F4.5, 2.14.0)
- ✅ **C++ from the ground up** (CX0–CX11), secure and robust coding in every lesson: ✅ CX0–CX4, first tools (2.3.0); ✅ CX5–CX8, types you can trust (2.5.0); ✅ CX9–CX11, files, threads and shipping (2.7.0); ✅ `cpp-reference/` shelf, 24 pages (2.7.0)
- ✅ **C++ full scale**, with a careless version that fails in every lesson: ✅ level 1, cindersift, a file scanner with a rule language (F1.1–F1.5, 2.9.0); ✅ level 2, emberlure, a decoy server with coroutines (F2.1–F2.5, 2.11.0); ✅ level 3, cinderbox, a WebAssembly runtime (F3.1–F3.6, 2.13.0); ✅ level 4, emberbraid, a tool that runs threads in every order that matters (F4.1–F4.6, 2.15.0)
- ✅ **Django track** (D0–D22): a command vault, the Emberdesk help desk, then full-scale projects. All lessons written

## v2.0: Sharing ✅ (2026-12-25)

- ✅ Share a deck by link, compressed into the address, with no server
- ✅ Open a deck from a public file or Gist on GitHub (`shared.html`, the only page that may reach another website)
- ✅ `sparkquill share` and `sparkquill import-link` in the terminal
- ✅ Removed `sparkquill convert`, `sparkquill.legacy` and `scripts/import_legacy.py` (deprecated in 1.6.0)

## Math 🔨

Your ask: a full set of math tools, then all of math from the basics to the most advanced, with each topic building on the one before.

- ✅ **Math tools and objects** (v2.18.0): exact numbers, equations with steps, calculus, matrices, statistics and more, the same in Python and in the browser; formulas, answers marked as math, graphs you can move, endless practice, and every math error on `SparkQuillError`
- ✅ **Algebra, unit 1: solving equations** (v2.19.0): 11 lessons, a lesson quiz and a deck with typed answers, the first unit of the Mathematics school in the Academy
- ✅ **Arithmetic, unit 1: whole numbers** (v2.72.0): 16 lessons, from the place of a digit to questions in words, a deck with typed answers, endless practice, and eight math tools that calculate by hand
- ✅ **Arithmetic, unit 2: fractions** (v2.73.0): 16 lessons, from cutting a cookie to stories about a part of the rest, a deck with typed answers, endless practice, and five math tools that show every step
- ✅ **Arithmetic, unit 3: decimals** (v2.74.0): 16 lessons, from the first tenth to prices and speed, a deck with typed answers, endless practice, and math tools that keep dividing after the point
- ✅ **Arithmetic, unit 4: negative numbers** (v2.75.0): 16 lessons, from the first step below zero to minus times minus and long calculations, a deck with typed answers, endless practice, and math tools that explain every sign
- ✅ **Arithmetic, unit 5: ratios and percentages** (v2.76.0): 16 lessons, from a recipe for orange paint to interest on interest and the percentages in the news, a deck with typed answers, endless practice, and ten math tools. The track is complete
- ✅ **Algebra, unit 2: lines and systems** (v2.20.0): 10 lessons, from points on a plane to two unknowns in words, and a deck with typed answers
- ✅ **Algebra, unit 3: inequalities** (v2.21.0): 8 lessons, from the four signs to systems of inequalities, with absolute values and number lines, and a deck with typed answers
- ✅ **Algebra, unit 4: powers and roots** (v2.22.0): 9 lessons, from what a power is to growth and decay, and a deck with typed answers
- ✅ **Algebra, unit 5: polynomials** (v2.23.0): 10 lessons, from the names of the parts to long division and zeros, and a deck with typed answers
- ✅ **Algebra, unit 6: factoring** (v2.24.0): 10 lessons, from a common factor to solving equations and shortening fractions, and a deck with typed answers
- ✅ **Algebra, unit 7: quadratic equations** (v2.25.0): 11 lessons, from taking a root to parabolas and the largest value, and a deck with typed answers. The algebra track is complete
- ✅ **Geometry, unit 1: points, lines and angles** (v2.26.0): 10 lessons, from a single point to a first proof and the angles of a triangle, a deck with typed answers, endless angle questions, and drawings of shapes
- ✅ **Geometry, unit 2: congruent triangles** (v2.27.0): 9 lessons, from matching parts to the longest side, with every rule proved, and a deck with typed answers
- ✅ **Geometry, unit 3: four sides and more** (v2.28.0): 7 lessons, from the angles of a polygon to tilings, and a deck with typed answers
- ✅ **Geometry, unit 4: similar shapes** (v2.29.0): 7 lessons, from ratios to areas and volumes, and a deck with typed answers
- ✅ **Geometry, unit 5: right triangles** (v2.30.0): 8 lessons, from the theorem of Pythagoras to sine, cosine and tangent, a deck with typed answers and endless practice
- ✅ **Geometry, unit 6: circles** (v2.31.0): 9 lessons, from chords to the circles of a triangle, a deck with typed answers and endless practice
- ✅ **Geometry, unit 7: area and volume** (v2.32.0): 12 lessons, from rectangles to spheres, a deck with typed answers and endless practice
- ✅ **Geometry, unit 8: coordinates and moving shapes** (v2.33.0): 13 lessons, from slope to the shortest way, a deck with typed answers and endless practice. The geometry track is complete
- ✅ **Algebra 2, unit 1: functions** (v2.34.0): 13 lessons, from f(x) to inverse functions, a deck with typed answers, endless practice, and functions in the math tools
- ✅ **Algebra 2, unit 2: complex numbers** (v2.35.0): 9 lessons, from a root for minus one to turning the plane, a deck with typed answers, endless practice, and complex zeros in the math tools
- ✅ **Algebra 2, unit 3: polynomials, fractions and roots** (v2.36.0): 15 lessons, from counting zeros to equations with two roots, a deck with typed answers, endless practice, and asymptotes in the math tools
- ✅ **Algebra 2, unit 4: exponentials and logarithms** (v2.37.0): 12 lessons, from x in the exponent to how long something takes, a deck with typed answers, endless practice, and rules for logarithms in the math tools
- ✅ **Algebra 2, unit 5: sequences and series** (v2.38.0): 14 lessons, from numbers in a row to proof by induction, a deck with typed answers, endless practice, and sums and rules for rows of numbers in the math tools. The algebra 2 track is complete
- ✅ **Trigonometry, unit 1: angles and the unit circle** (v2.39.0): 13 lessons, from a Ferris wheel to the speed of gears, a deck with typed answers, endless practice, and the unit circle in the math tools
- ✅ **Trigonometry, unit 2: waves** (v2.40.0): 11 lessons, from the circle that unrolls to the period of a chord, a deck with typed answers, endless practice, and a tool that takes a wave apart
- ✅ **Trigonometry, unit 3: identities** (v2.41.0): 11 lessons, from an equation that's always true to headphones that cancel noise, a deck with typed answers, endless practice, and a tool that proves an identity
- ✅ **Trigonometry, unit 4: inverse functions and equations** (v2.42.0): 12 lessons, from the arcsine to the hours when a ship can leave the harbor, a deck with typed answers, endless practice, and a solver that finds every angle
- ✅ **Trigonometry, unit 5: triangles without a right angle** (v2.43.0): 10 lessons, from the law of sines to a mountain measured from far away, a deck with typed answers, endless practice, and a tool that works out any triangle from three parts
- ✅ **Trigonometry, unit 6: vectors and polar form** (v2.44.0): 14 lessons, from an arrow to all the roots of a number, a deck with typed answers, endless practice, and polar graphs and polar form in the math tools. The trigonometry track is complete
- ✅ **Precalculus, unit 1: conic sections** (v2.45.0): 14 lessons, from a cut cone to turned curves, a deck with typed answers, endless practice, and conic sections in the math tools
- ✅ **Precalculus, unit 2: curves that move and points in space** (v2.46.0): 13 lessons, from a point with a clock to planes and distances, a deck with typed answers, endless practice, and planes and spheres in the math tools
- ✅ **Precalculus, unit 3: systems and matrices** (v2.47.0): 12 lessons, from three unknowns to partial fractions, a deck with typed answers, endless practice, and row moves, determinants and partial fractions with steps in the math tools
- ✅ **Precalculus, unit 4: limits and rates of change** (v2.48.0): 15 lessons, from getting closer and closer to the area under a curve, a deck with typed answers, endless practice, and limits with steps in the math tools. The precalculus track is complete
- ✅ **Calculus, unit 1: derivatives** (v2.49.0): 16 lessons, from the power rule to slopes of slopes, a deck with typed answers, endless practice, and derivatives with steps in the math tools
- ✅ **Calculus, unit 2: what derivatives are good for** (v2.50.0): 14 lessons, from hills and valleys to L'Hôpital's rule, a deck with typed answers, endless practice, and tools for the shape of a curve
- ✅ **Calculus, unit 3: integrals** (v2.51.0): 14 lessons, from the way back to rates that add up, a deck with typed answers, endless practice, and integrals with steps in the math tools
- ✅ **Calculus, unit 4: more ways to integrate, and what integrals are good for** (v2.52.0): 16 lessons, from integration by parts to areas around the pole, a deck with typed answers, endless practice, and tools for volumes, lengths and balance points
- ✅ **Calculus, unit 5: series** (v2.53.0): 16 lessons, from sums without an end to Euler's formula, a deck with typed answers, endless practice, and tools that test series and find what they add up to
- ✅ **Calculus, unit 6: differential equations** (v2.54.0): 16 lessons, from slope fields to resonance, a deck with typed answers, endless practice, slope fields in graphs, and tools that solve equations with derivatives step by step. The calculus track is complete
- ✅ **Statistics and probability, unit 1: data** (v2.55.0): 16 lessons, from the first dot plot to z-scores and pictures that mislead, a deck with typed answers, endless practice, charts for data in graphs, and averages, quartiles and standard deviation with steps in the math tools
- ✅ **Statistics and probability, unit 2: chance** (v2.56.0): 16 lessons, from one die to Bayes, expected values and the three doors, a deck with typed answers, endless practice, long runs of tries in graphs, and twelve new math tools for chance
- ✅ **Statistics and probability, unit 3: distributions** (v2.57.0): 16 lessons, from hits in n tries to the bell curve and why it's everywhere, a deck with typed answers, endless practice, distributions in graphs with a part you can fill and move, and seven new math tools
- ✅ **Statistics and probability, unit 4: samples and estimates** (v2.58.0): 16 lessons, from bias to confidence intervals and how to read a poll, a deck with typed answers, endless practice, pictures with many random samples side by side, and fourteen new math tools
- ✅ **Statistics and probability, unit 5: tests** (v2.59.0): 16 lessons, from a lady tasting tea to choosing the right test, a deck with typed answers, endless practice, the chi-squared curve in graphs, and eleven new math tools
- ✅ **Statistics and probability, unit 6: connections** (v2.60.0): 16 lessons, from the first scatter plot to forecasts and causes, a deck with typed answers, endless practice, clouds of points with their best line in graphs, and ten new math tools. The track is complete
- ✅ **Calculus with several variables, unit 1: surfaces and slopes** (v2.77.0): 16 lessons, from the first surface to the steepest way up a mountain, a deck with typed answers, endless practice, surfaces in graphs that you can turn, level curves and fields of arrows, and twelve new math tools
- ✅ **Calculus with several variables, unit 2: peaks and valleys** (v2.78.0): 16 lessons, from the first level place to Lagrange multipliers and gradient descent, a deck with typed answers, endless practice, six new math tools, and systems of equations with products in them
- ✅ **Calculus with several variables, unit 3: double and triple integrals** (v2.79.0): 16 lessons, from boxes under a roof to the Jacobian, a deck with typed answers, endless practice, and eleven new math tools
- ✅ **Calculus with several variables, unit 4: curves and vector fields** (v2.80.0): 16 lessons, from a path in space to divergence and curl, a deck with typed answers, endless practice, and eleven new math tools
- ✅ **Calculus with several variables, unit 5: flux and the big theorems** (v2.81.0): 16 lessons, from the wind across a fence to the theorems of Green, Stokes and Gauss, a deck with typed answers, endless practice, and ten new math tools. The track is complete
- ✅ **Linear algebra, unit 1: vectors and their combinations** (v2.61.0): 16 lessons, from a list with a meaning to all solutions of a system, a deck with typed answers, endless practice, the grid of two arrows in graphs, and five new math tools
- ✅ **Linear algebra, unit 2: matrices as machines** (v2.62.0): 16 lessons, from mixing the columns to a neural network that you can check by hand, a deck with typed answers, endless practice, a flag in graphs, and seven new math tools
- ✅ **Linear algebra, unit 3: spaces and bases** (v2.63.0): 16 lessons, from subspaces to a code that heals, a deck with typed answers, endless practice, and eight new math tools
- ✅ **Linear algebra, unit 4: lengths and right angles** (v2.64.0): 16 lessons, from coordinates by dot products to finding your place with satellites, a deck with typed answers, endless practice, and nine new math tools
- ✅ **Linear algebra, unit 5: eigenvalues** (v2.65.0): 16 lessons, from directions that don't turn to the singular value decomposition and the widest direction of your data, a deck with typed answers, endless practice, and ten new math tools. The track is complete
- ✅ **Discrete math, unit 1: logic and proofs** (v2.66.0): 16 lessons, from true and false to five ways to prove something, a deck with typed statements, endless practice, and nine new math tools
- ✅ **Discrete math, unit 2: sets, functions and relations** (v2.67.0): 16 lessons, from subsets to endless sets of different sizes, a deck with typed answers, endless practice, Venn diagrams, and twelve new math tools
- ✅ **Discrete math, unit 3: counting** (v2.68.0): 16 lessons, from multiplying choices to generating functions, a deck with typed answers, endless practice, and thirteen new math tools
- ✅ **Discrete math, unit 4: graphs and networks** (v2.69.0): 16 lessons, from degrees to the largest flow, a deck with typed answers, endless practice with drawings, and seventeen new math tools
- ✅ **Discrete math, unit 5: whole numbers and primes** (v2.70.0): 16 lessons, from divisors to the theorems of Fermat and Euler, a deck with typed answers, endless practice, ten new math tools, and steps for thirteen older ones
- ✅ **Discrete math, unit 6: the math behind encryption** (v2.71.0): 16 lessons, from Caesar's alphabet to RSA, elliptic curves and proofs that give nothing away, a deck with typed answers, endless practice, and seventeen new math tools. The track is complete
- ✅ **Numerical methods, unit 1: rounding and errors** (v2.82.0): 16 lessons, from 0.1 + 0.2 to the best step, a deck with typed answers, endless practice, and fourteen new math tools with values of up to 50 digits
- ✅ **Numerical methods, unit 2: solving equations step by step** (v2.83.0): 16 lessons, from the first bracket to Kepler's equation, a deck with typed answers, endless practice, and fourteen new math tools
- ✅ **Numerical methods, unit 3: curves through points** (v2.84.0): 16 lessons, from a line between two measurements to splines and Bézier curves, a deck with typed answers, endless practice, and fourteen new math tools
- ✅ **Numerical methods, unit 4: slopes and areas from numbers** (v2.85.0): 16 lessons, from a slope with both sides to random points, a deck with typed answers, endless practice, and fifteen new math tools
- ✅ **Numerical methods, unit 5: simulating motion** (v2.86.0): 16 lessons, from a cup of coffee to planets, epidemics and chaos, a deck with typed answers, endless practice, and fifteen new math tools. The track is complete
- ✅ **Abstract algebra, unit 1: symmetry and groups** (v2.87.0): 16 lessons, from a square cut out of paper to all commutative groups, a deck with typed answers, endless practice, and fifteen new math tools
- ✅ **Abstract algebra, unit 2: inside a group** (v2.88.0): 16 lessons, from subgroups to the theorem about maps, a deck with typed answers, endless practice, and fifteen new math tools
- ✅ **Abstract algebra, unit 3: groups at work** (v2.89.0): 16 lessons, from orbits to Rubik's cube, a deck with typed answers, endless practice, and fifteen new math tools
- ✅ **Abstract algebra, unit 4: rings and polynomials** (v2.90.0): 16 lessons, from clocks that multiply to fields made of polynomials, a deck with typed answers, endless practice, and sixteen new math tools
- ✅ **Abstract algebra, unit 5: fields and codes** (v2.91.0): 16 lessons, from finite fields and scratched discs to the proof that there's no formula for degree five, a deck with typed answers, endless practice, and seventeen new math tools. The track is complete
- ✅ **Real analysis, unit 1: numbers and limits** (v2.92.0): 16 lessons, from the holes between the fractions to Cauchy sequences, with every proof, a deck with typed answers, endless practice, and nine new math tools
- ✅ **Real analysis, unit 2: infinite sums** (v2.93.0): 16 lessons, from partial sums to the Cantor set, with every proof, a deck with typed answers, endless practice, and 12 new math tools
- ✅ **Real analysis, unit 3: continuity** (v2.94.0): 16 lessons, from epsilon and delta to fixed points, with every proof, a deck with typed answers, endless practice, and 11 new math tools
- ✅ **Real analysis, unit 4: derivatives and integrals** (v2.95.0): 16 lessons, from the exact slope to a logarithm made from an area, with every proof, a deck with typed answers, endless practice, and ten new math tools
- ✅ **Real analysis, unit 5: sequences of functions** (v2.96.0): 16 lessons, from uniform convergence to the theorem that every differential equation with a good right side has one solution, with every proof, a deck with typed answers, endless practice, and 11 new math tools. The track is complete
- ⬜ **Beyond**: topology
- 💭 A site of its own for mathematics, built on SparkQuill

## After v2.0 💭

- ✅ Share a lab by link, the same way (v2.1.0)
- ✅ A Docs page in the menu, with step-by-step guides to build a deck and to share one, and every reference as a page of the site (v2.17.0)
- 💭 Optional sync between devices. This would be the first backend, so weigh it against keeping SparkQuill static.

---

## Housekeeping

- ✅ MIT licence, Copyright (c) 2026 EthicSyber (same setup as hearthglyph and cindertrace)
- ✅ GIFs of each area of the site in the README, recorded by `scripts/make_demos.mjs`
- ✅ QuizModel is part of SparkQuill now, and its old repository is gone
- ⬜ Retire the CodingAcademy Blazor app (its content now lives in `academy/`)

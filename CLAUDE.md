# CLAUDE.md

Guidance for Claude Code (and any other contributor) working in this repository.

SparkQuill is a quiz builder in two halves: a **Python package** (`src/sparkquill`) that owns the data (validation, conversion, CSV, the terminal quiz, and the website build), and a **static website** (`web/`) in plain HTML, CSS and ES modules, published to GitHub Pages from `_site/`. Both enforce one deck format, `sparkquill.deck/1`, and one lab format, `sparkquill.lab/1`. The **Academy** (lesson tracks, reference shelves and docs) is Markdown in `academy/`, built into static lesson pages by the Python side.

## Commands

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

# the pre-push check: the same steps CI runs
python -m pyflakes src tests scripts examples && pytest && npm test && sparkquill check

sparkquill serve                      # build + serve on http://localhost:8080
sparkquill academy [TRACK]            # list Academy tracks or one track's lessons
sparkquill build                      # write _site/ (refuses on any problem)
pytest tests/test_engine.py -k restore     # one test while iterating
python scripts/make_fixtures.py       # after changing a validation rule (review expected.json)
python scripts/import_legacy.py <dir> --check   # decks still match the original projects
```

## Layout

| Path | What it holds |
|---|---|
| `schema/deck.schema.json` | **Canonical** deck format (JSON Schema). Shipped in the wheel and the site. |
| `src/sparkquill/errors.py` | Python half of the exceptions toolkit |
| `schema.py` | strict validation, `LIMITS`, allowed keys, UTF-16 length counting |
| `models.py` | frozen `Deck` / `Question` / `Choice` dataclasses |
| `files.py` | safe reads, canonical atomic writes, strict `decks/` folder loading, legacy detection |
| `legacy.py` | the only place old formats are accepted (`sparkquill convert`) |
| `csvio.py`, `catalog.py`, `engine.py` | CSV, generated `index.json`, `QuizSession` (lessons, per-question timers) |
| `labs.py` | lab validation and the `LabSession` shell and language-console simulator; mirrored by `web/assets/js/core/lab.js` |
| `labfs.py` | the read-only files of a lab and the commands that answer from them (`ls`, `grep`, `dir`, `Select-String` ...); mirrored by `web/assets/js/core/labfs.js` |
| `labman.py` | short manual pages for `man`, `--help`, `/?` and `Get-Help`. `web/assets/js/core/labman.js` is **generated** from it by `scripts/make_fixtures.py` |
| `gamify.py` | XP, ranks, badges, streaks and the terminal profile file; mirrored by `web/assets/js/core/gamify.js` |
| `build.py` | `check_project` + `build`: decks, HTML/CSP/link/JS checks, version agreement, `_site/` |
| `tui.py`, `cli.py` | terminal quiz and the `sparkquill` command |
| `web/assets/js/core/` | engine, schema, storage, decks, errors. **No DOM**; tested in Node. |
| `web/assets/js/ui/`, `pages/` | DOM helpers, fault panels, page `boot`; one module per page |
| `decks/` | published decks, `<id>.json` only (plus README.md) |
| `datasets/kql/` | the KQL sample data (one CSV per table), `schema.kql` and `load_kql.py`; generated, so change the generator in the dev tools and regenerate rather than editing rows by hand. K9's example CI workflow downloads this data from the `v1.18.3` tag, so a change to the data needs a new tag there and new expected output in every KQL lesson |
| `labs/`, `schema/lab.schema.json` | terminal labs, `<id>.json` only (plus README.md), and their canonical format |
| `web/terminal.html`, `pages/terminal.js` | the Terminal Lab page |
| `web/lab-builder.html`, `pages/lab-builder.js` | the lab builder. `core/labdraft.js` turns a lab into form fields and back and tries every objective; `core/labstore.js` holds saved labs, import and export; both have no DOM and are tested with every published lab. A new lab field goes into `labdraft.js` and the page too |
| `ui/term.js`, `ui/form.js` | the simulated terminal and the form fields the pages share |
| `academy/` | Academy content: `docs/`, `tracks/<track>/` (`_track.md` + `NN-<slug>.md`), and reference shelves `reference/` (C# and .NET) and `<lang>-reference/` (`_shelf.md` + `NN-<slug>.md`). Authoring guide: `academy/docs/04-adding-content.md` |
| `academy.py`, `highlight.py` | load and check `academy/`, render lesson pages and `academy/index.json`; build-time code highlighting |
| `web/academy.html`, `pages/academy.js` | Academy home (track cards filled in at build, full-text search, notes export/import) and the template whose header, footer and CSP every lesson page copies |
| `pages/lesson.js`, `core/academy.js` | lesson and section pages (Run/Edit/Copy, Mark as done, notes); pure progress and notes logic (and the notes Markdown download), tested in Node |
| `core/notemd.js`, `ui/notes.js` | notes in Markdown: a small safe subset parsed into a token tree (no HTML ever; links only http, https and mailto), rendered with `h()` |
| `core/backup.js`, `pages/home.js` | Back up and Restore: `sparkquill.backup/1` (profile + Academy), merged on restore with `mergeProfiles` and `mergeAcademy`; Python's `gamify.export_backup`/`check_backup` read and write the same file (`tests/fixtures/backup.json`) |
| `core/search.js`, `academy.build_academy_search` | full-text search: the build writes `academy/search.json` (one entry per `##` section: prose without Markdown marks, plus the distinct names in its code blocks, from `mdhtml` `Rendered.sections`); the Academy home fetches it on the first search and ranks pages in the browser. Kept under `MAX_SEARCH_BYTES` (`SearchIndexError` otherwise) |
| `web/runner.html`, `assets/js/runner/runner.js` | the sandboxed runner for `js run` / `html run` examples (classic script, not a module) |
| `web/speedrun.html`, `pages/speedrun.js`, `core/speedrun.js` | speed runs: the page owns the clock, `core/speedrun.js` the rules and the leaderboard (no DOM). Ladders are in `web/assets/speedrun/ladders.json` (`sparkquill.speedrun/1`), checked in full by `sparkquill.speedrun` at build time |
| `labcode.py`, `core/labcode.js` | code that takes several lines in a language console: when to ask for more, and when two blocks are the same (mirrors; cases in `tests/fixtures/labs/code.json`) |
| `web/sql.html`, `assets/js/pages/sql.js`, `assets/js/core/sqlcheck.js` | the SQL console and its answer checker (no DOM in `sqlcheck.js`, so Node tests run it on the real engine) |
| `web/assets/sql/` | `shop.sql` (the SQLite shop database, identical to `sql-reference/sample-database`) and `exercises.json` (`sparkquill.sql-exercises/1`, checked by `sparkquill.sqlconsole`) |
| `web/data.html`, `pages/data.js`, `ui/chart.js` | the data dashboard: opens a data file, filters it, charts it (own SVG charts) and lists its rows |
| `web/assets/js/core/data/` | its readers and table engine, no DOM: `open.js` (works out the format), `text.js` (CSV, JSON, logs), `xml.js`, `xlsx.js`, `parquet.js`, `bytes.js` (gzip, ZIP, encodings), `table.js` (types, filters, grouping, measures), `samples.js` (practice questions) |
| `web/assets/data/`, `datasamples.py` | the practice files and their questions (`catalog.json`, `sparkquill.data-samples/1`). Generated by `scripts/make_data_samples.py`, except `catalog.json`; the file types in `build.DATA_SUFFIXES` are allowed only here |
| `web/assets/vendor/sql.js/` | vendored sql.js (SQLite as WebAssembly), its `LICENSE.txt` and `VENDOR.txt` (version, source, SHA-256); never edit these files |
| `tests/fixtures/` | generated by `scripts/make_fixtures.py`; read by **both** test suites |

## Rules

**One format, refused otherwise.** Decks are accepted only as `sparkquill.deck/1`. Unknown fields are errors, not ignored. Old formats and CSV come in only through `sparkquill convert` / `import-csv`, which write a proper deck. Never add a code path that silently accepts or "fixes" another format at load time.

**Validation rules change in three places at once:** `schema/deck.schema.json`, `src/sparkquill/schema.py`, and `web/assets/js/core/schema.js`. Then run `scripts/make_fixtures.py`, review the `expected.json` diff, and run both test suites. Issue paths and messages must be identical in Python and JavaScript.

**Typed answers match the same everywhere.** `src/sparkquill/matching.py` and `web/assets/js/core/matching.js` are mirrors. Change both, add cases to `MATCH_CASES` in `scripts/make_fixtures.py`, regenerate, and run both suites (`tests/fixtures/matching.json` is checked by pytest and node). Regex patterns are restricted to syntax both engines read the same way (`regex_problem`).

**Labs simulate the same everywhere.** `labs.py` and `lab.js` are mirrors: validation rules, prompts, not-found messages, `COMMON_COMMANDS` and the order `run()` checks things in. Lab rules change in `schema/lab.schema.json` too. Add cases to the lab fixtures and `SIM_SCRIPTS` in `scripts/make_fixtures.py`, regenerate, and run both suites (`tests/fixtures/labs/`). Lab files (`labfs.py`, `labfs.js`) follow the same rule: check a new command or option against the real tool first, and raise `Need` for anything you do not simulate, so the lab says "no output" instead of something untrue. Every command a published lab uses needs a page in `labman.py` (tested). Tab (`complete`) must never use the objectives. Lab output is text from the lab file: never execute anything a player types, and keep real-looking addresses to documentation ranges (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) or private ones. Cisco IOS labs keep the mode in `cwd`; `IOS_SUBMODES` and `ios_navigate` are mirrored and `sim.json` carries the patterns. In IOS labs use `match: "abbrev"`, list interface spellings and `conf t` yourself, give silent config objectives an `explanation`, and order objectives so each `in` mode is reachable (the finish test types `end` and `conf t` between them).

**XP scores the same everywhere.** `src/sparkquill/gamify.py` and `web/assets/js/core/gamify.js` are mirrors; `tests/fixtures/gamify.json` (from `GAMIFY_EVENTS` in `scripts/make_fixtures.py`) is replayed by both suites. Profiles are untrusted input: always go through `normalise_profile`; combine two with `merge_profiles` (mirrored, in the same fixture). Add badges at the end of `BADGES`, never rename an id. Tests must not touch `~/.sparkquill` (conftest sets `SPARKQUILL_HOME`).

**Academy content.** Every lesson and reference page must stand on its own: never assume the reader knows another programming language (no "coming from Python/C#" framing, no comparison boxes, no project that needs another track). An optional, clearly labelled comparison page or cross-link is fine; the `[!PYTHON]` and `[!RUST]` callouts are kept in the renderer only for old content and must not be used. Lessons are Markdown with front matter; only the keys in `academy.FRONT_MATTER_KEYS` are accepted and anything else in `academy/` is an error. The slug (file name after `NN-`) is permanent: progress and notes are keyed by `<section>/<slug>`, so renumber freely but never rename a slug, and keep keys within 64 characters. Link between pages with root links (`/tracks/<t>/<slug>`, `/docs/<slug>`, `/<shelf>/<slug>` such as `/reference/linq`, `/decks/<id>`, `/labs/<id>`, `/sql-console#<exercise>`, `/data-dashboard#<practice file>`, `/academy#notes`); a link that doesn't resolve fails the build. `decks:`/`labs:` must name real ids. Lesson HTML is escaped like every doc: raw HTML in Markdown is shown as text. To write an outline lesson, delete `status: outline` and follow the format in `academy/docs/03-how-to-learn-here.md`, and add at least two questions for it to the track's lesson quiz (`decks/<track>-quiz.json`, `category` = the lesson's exact title, 4 choices, the right one not usually the longest; a pytest enforces all three); compile-check C# and curl-test API projects before shipping. When a Pocket Quest or Sentinel arc is finished, give it a C# console lab (`labs/<track>-<arc>.json`, shell `csharp`) that loads the project classes as the arc leaves them; every output in it must be real, captured from a `dotnet script` session with the classes loaded (compiler errors and exceptions as printed, stack traces left out). Rust examples must compile on current stable with the 2024 edition (mark a deliberate error example with `// does not compile` on its first line), and Rust project solutions must pass `cargo test`, `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`. C examples must compile with GCC and `-std=c17 -Wall -Wextra` (mark C23 code with `// C23` and a deliberate error with `// does not compile` on the first line; POSIX code defines `_POSIX_C_SOURCE 200809L` before any include), quoted compiler, sanitizer and program output must be real, and C project solutions must build warning-free with GCC and Clang and pass their tests under `-fsanitize=address,undefined` and Valgrind. SQL examples (the `sql-reference` shelf and the `sql-foundations` track) run against the shop sample database on both SQLite and PostgreSQL unless a page says otherwise: quoted query output must be real (output tables in psql's format, SQLite-only output marked as such), and SQL project solutions ship a `check.sh` that rebuilds the database and compares the answers. NoSQL examples (the `nosql-reference` shelf and the `nosql-foundations` track) run on real MongoDB 8 (`mongosh`, against the shop database from `nosql-reference/sample-database`) and Redis 8 (`redis-cli`): quoted output must be real, and NoSQL project solutions ship a `check.sh` that rebuilds the data and compares the answers. KQL examples (the `kql-reference` shelf and the `kql-hunting` track) run on the Kusto engine (the Kusto emulator) against `datasets/kql/`: quoted output must be real (text tables as `kqlcheck.py` prints them), queries whose output is shown must have a deterministic order (sort with a tie-breaker), and KQL projects ship their hunts as `.kql` files with an `expected.txt` and a `check.sh`. Linux examples (the `linux-foundations` track and its labs) run on Ubuntu 26.04 with systemd, as the user `ubuntu` on a machine called `sparkbox`: quoted output must be real, scripts must pass ShellCheck, and projects ship a `check.sh` or a test that proves the result by trying it. Lab outputs are captured from the same machine. Never write a lesson step that could harm the reader's own computer: anything that changes users, disks or the firewall says to use the practice machine. Use RFC 5737 documentation addresses (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) for any IP address in example data.

**Reference shelves.** `reference/` is the C# and .NET shelf (its id stays `reference` so existing keys and links keep working); new languages get a `<lang>-reference/` shelf (`web-reference`, `python-reference`). Reference pages are grouped with `group:` into Start here (glossary, syntax cheat sheet, keywords, versions), language topics, platform or library topics, How to (one everyday job, start to finish, as a complete program) and Troubleshooting. Write code for the current release (C# 15 / .NET 11 as of 2026-12) and say which version added newer features. Check facts about new language versions against Microsoft Learn (or the language's own docs) before writing, and compile or run every C# sample that isn't C# 15-only (`dotnet build` on a scratch project). Run every Python sample and project solution (third-party ones in a scratch venv), and keep Python examples working on 3.12+ unless the page says which version they need. Lesson progress XP is `gamify.record_lesson` / `recordLesson` (mirrors, fixtures as for labs).

**Runnable examples.** `js run` / `html run` code runs only in `runner.html`, the one page whose CSP may allow `'unsafe-inline'`, and only with exactly `build.RUNNER_CSP` (`connect-src 'none'`, `default-src 'none'`). The lesson page loads it in an iframe with `sandbox="allow-scripts allow-modals allow-forms"` (never `allow-same-origin`), and the runner nests a srcdoc frame with the same sandbox. Messages are checked by `e.source` on both sides.

**Exceptions toolkit.** Raise a specific `SparkQuillError` subclass with a stable `SQ_*` code, and add a `hint` when the user can act on it. Never raise a bare `Exception`/`ValueError` from SparkQuill code (a JS test enforces this on the web side). Wrap foreign errors with `wrap_error` / `wrapError` to keep the cause. The code list is identical in `errors.py` and `errors.js` (tested): **add codes, never rename or reuse.** Document new codes in `docs/ERRORS.md` (tested).

**No runtime dependencies.** Python uses the standard library only (`dependencies = []`); test/build tools go in the `dev` extra. The website loads nothing from other origins and needs no npm packages. The one exception is **vendored** code the user approved: sql.js in `web/assets/vendor/sql.js/` (approved 2026-12-21 for the SQL console). Vendored files are copied unchanged from the upstream release, ship with their licence, have their SHA-256 in `VENDOR.txt` (checked by `tests/js/sql.test.mjs`) and are loaded only by the page that needs them. Ask before vendoring anything else.

**SQL console.** `sql.html` (and `data.html`) must use exactly `build.SQL_CONSOLE_CSP` (the normal policy plus `'wasm-unsafe-eval'`, which allows compiling WebAssembly and nothing else); no other page may contain `unsafe-eval` in any form. Exercise solutions must run on `shop.sql` and return rows (the build runs them); an exercise whose row order matters sets `ordered: true` and its solution needs `ORDER BY` with no ties. Keep `shop.sql` identical to the SQLite schema and data on `sql-reference/sample-database` (a test compares them). Exercise ids are permanent: progress is saved by id.

**Data dashboard.** Files are opened in the page and never uploaded. Everything in a file is untrusted: show it with `h()` (or `textContent` in SVG), put a limit on every size a file declares, and turn every failure into a `DataFileError`. `data.html` uses `SQL_CONSOLE_CSP` and loads sql.js only when a SQLite file is opened. A new format needs a reader in `core/data/`, a line in `open.js`, and tests in `tests/js/data.test.mjs` with a file written by another program. Practice files hold invented data with documentation or private addresses. Their ids and question ids are permanent (progress is saved by id), and a question's `view` must lead to its `answer`: the tests work every answer out from the real rows. The chart colours (`.viz-c0` to `.viz-c4`) were checked for colour-blind readers on the panel colour in that order, so don't reorder them or add a sixth: extra series become "Other".

**One menu everywhere.** Every page except `404.html` and `runner.html` has the same header menu (Home `./`, Quizzes `quizzes.html`, Labs `terminal.html`, Academy `academy.html`, Python API `api.html` as the Python logo in blue and cyan plus "API", GitHub and PyPI as icons with visually hidden names, and `>_ EthicSyber` linking to the author's profile site) with `aria-current` on the page's section, the hidden `.nav-toggle` button that `shell.js` turns on for small screens, and the footer links. `tests/test_site_nav.py` checks it, so a new page must be added to its `CURRENT` map. Generated Academy pages copy the header and footer from `web/academy.html` with links rewritten two levels up.

**Web security.** No `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval` or `new Function`; build DOM with `h()`. No inline `<script>`/`<style>` and no `style="…"` (use `h(tag, { style: {…} })`). Every page keeps its CSP meta. The only inline code is in the self-contained `404.html`, pinned by sha256 hashes that `sparkquill check` verifies, and the lesson examples inside the sandboxed runner (see Runnable examples). Treat every deck as untrusted.

**Files.** Writes go through `files.write_text_atomic` / `save_deck` (canonical: `$schema` hint first, 2-space indent, trailing newline). `build` only empties an output folder it created (it leaves a `.sparkquill-build` marker).

**Python reference.** `docs/PYTHON.md` documents every command, public function and error. When you add or change a command, option, public name or raised error, update it in the same change. Its examples run as tests, and a test fails if something in `sparkquill.__all__` or a CLI command is missing from it.

**Versions** live in `pyproject.toml`, `src/sparkquill/__init__.py`, `package.json`, `web/assets/js/ui/shell.js` and the page footers. Tests and `sparkquill check` fail if they disagree. See `docs/RELEASING.md`.

**Changelog.** Every user-visible change goes under `## [Unreleased]` in `CHANGELOG.md` (Keep a Changelog). Keep `ROADMAP.md` statuses current when an item ships.

**Licence.** MIT, `Copyright (c) 2026 EthicSyber`. Keep the notice, `license`/`author` metadata in `pyproject.toml` and `package.json`, and the footer credit.

**Writing style** in docs, messages and the UI: plain, direct, short sentences. Cyber flavour belongs in labels and status text (`ACCESS GRANTED`), never in instructions or error hints.

**Theme.** Use the CSS custom properties in `web/assets/css/sparkquill.css` (`--cyan`, `--magenta`, `--lime`, `--amber`, `--red`, …) and the matching `tui.CODES` in the terminal. Everything works by keyboard, shows `:focus-visible`, and respects `prefers-reduced-motion`. Animation stays soft and out of the way: embers only behind the home page heading, one burst per award (`ui/sparks.js`), nothing moving on lessons, questions or labs while someone is working. `.panel` and `.btn` have a `clip-path`, so an outer `box-shadow` on them is invisible: use `--glow-inner`.

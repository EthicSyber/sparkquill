# ⚡ SparkQuill

[![CI](https://github.com/EthicSyber/sparkquill/actions/workflows/ci.yml/badge.svg)](https://github.com/EthicSyber/sparkquill/actions/workflows/ci.yml)
[![Pages](https://github.com/EthicSyber/sparkquill/actions/workflows/pages.yml/badge.svg)](https://github.com/EthicSyber/sparkquill/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-orange)](LICENSE)

**Strike a spark. Prove what you know.**

SparkQuill is a quiz builder and study tool in two halves:

- **A Python package** (`sparkquill`) that handles the data: strict validation of the one deck format, conversion of old files, CSV import and export, a terminal quiz, and the website build. Standard library only.
- **A static website** (HTML, CSS and JavaScript, no frameworks) for GitHub Pages: a deck library, a quiz runner and an in-browser deck builder, with a cyber theme.

It replaces the Flask **QuizModel** app and the terminal **CCNA_STUDY** trainer, and ships with all 308 of their questions in nine decks.

> A spark of recall, and the quill that writes the questions.

## One format, enforced everywhere

Every deck is a `sparkquill.deck/1` JSON file in `decks/`, defined by [`schema/deck.schema.json`](schema/deck.schema.json). The Python validator, the web validator and the JSON Schema are kept identical by shared test fixtures. Anything else is refused, with the reason and the fix:

```
$ sparkquill validate old-quiz.json
✗ SQ_LEGACY_FORMAT: old-quiz.json is in the old QuizModel format.
  > SparkQuill only accepts its own deck format. Convert it first: sparkquill convert old-quiz.json
```

The same applies to the web builder's **Import JSON**, the `decks/` folder (stray files stop the build), and CI.

## Quick start

```bash
cd ~/Developer/sparkquill
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

sparkquill serve                             # build the site, open http://localhost:8080
sparkquill play ccna-subnetting --limit 10   # or quiz yourself in the terminal
```

More in [docs/QUICKSTART.md](docs/QUICKSTART.md) and the full command list in [docs/CLI.md](docs/CLI.md).

## Features

**Python (`sparkquill`)**

- `validate`, `check` and `build`: strict checks on decks *and* the web app (Content Security Policy, links, banned JavaScript, matching versions) before anything is written
- `convert`: CCNA_STUDY and QuizModel files to decks, listing every automatic repair
- `import-csv` and `export-csv`: edit questions in a spreadsheet
- `play`: a terminal quiz in the same neon style, with exhibits, multi-select and a results breakdown
- `new`, `info`, `schema` and `serve`
- A typed API (`Deck`, `Question`, `QuizSession`), atomic and canonical file writes, and the **SparkQuill exceptions toolkit** (`SparkQuillError` plus subclasses with stable `SQ_*` codes, shared with the web app)

**Website**

- A deck library with search, tag filters, best and last scores, and resume
- Configurable runs: question count, difficulty, category, and shuffling
- Multiple choice, true/false, and select-all-that-apply questions
- Exhibits that show router and switch output in a monospace block
- Instant feedback with explanations, a breakdown by category and difficulty, and "retry missed"
- A builder with live validation, local saving, and JSON export and import (SparkQuill format only)
- Keyboard play (`1`–`8`, `Enter`); respects reduced-motion and high-contrast settings
- A strict CSP, no `innerHTML` anywhere, and fault screens instead of blank pages

## Layout

```
src/sparkquill/   Python package: errors, schema, models, files, legacy, csvio, catalog, engine, build, tui, cli
web/              Website source: HTML pages, assets/css, assets/js/{core,ui,pages}
decks/            The published quizzes (*.json), strict
schema/           deck.schema.json, the canonical deck format
tests/            pytest suites, tests/js (node:test), tests/fixtures (shared by both)
scripts/          make_fixtures.py, import_legacy.py (+ manifest)
docs/             QUICKSTART, CLI, SCHEMA, ERRORS, TESTING, RELEASING
examples/         quickstart.py
_site/            Build output (git-ignored); what GitHub Pages publishes
```

## Deploy

Push to `main` on GitHub and set **Settings → Pages → Source** to **GitHub Actions**. The workflow runs every test, builds with `sparkquill build`, and publishes `_site/` to `https://ethicsyber.github.io/sparkquill/`.

## Docs

[ROADMAP.md](ROADMAP.md) · [CHANGELOG.md](CHANGELOG.md) · [CLAUDE.md](CLAUDE.md) · [docs/SCHEMA.md](docs/SCHEMA.md) · [docs/ERRORS.md](docs/ERRORS.md) · [docs/TESTING.md](docs/TESTING.md)

## Privacy

There is no backend, account, analytics or tracking. The website keeps scores, paused runs and custom decks in your browser's local storage.

## Licence and credit

SparkQuill is created and maintained by **[EthicSyber](https://github.com/EthicSyber)** and released under the [MIT licence](LICENSE).

You're free to use, change and share it, including in commercial work. The one condition is that you keep the copyright notice, `Copyright (c) 2026 EthicSyber`, and the licence text with any copy or substantial part of the code. If SparkQuill helps you pass an exam, a mention or a link back is appreciated.

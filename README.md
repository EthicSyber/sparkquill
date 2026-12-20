# ⚡ SparkQuill

[![CI](https://github.com/EthicSyber/sparkquill/actions/workflows/ci.yml/badge.svg)](https://github.com/EthicSyber/sparkquill/actions/workflows/ci.yml)
[![Pages](https://github.com/EthicSyber/sparkquill/actions/workflows/pages.yml/badge.svg)](https://github.com/EthicSyber/sparkquill/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-orange)](LICENSE)

**Strike a spark. Prove what you know.**

SparkQuill is a quiz builder and study tool that runs entirely in the browser. It is a static site, so it can be hosted free on GitHub Pages with no server, database, or secrets.

It replaces two earlier projects, the Flask **QuizModel** app and the terminal **CCNA_STUDY** trainer, and ships with all 308 of their questions converted into nine validated decks.

## Features

- **Deck library** with search, tag filters, best/last scores and resume.
- **Configurable runs**: question count, difficulty tier, category, shuffled questions and answers.
- **Three question types**: multiple choice, true/false, and select-all-that-apply.
- **Exhibits**: router and switch output is shown in a monospace block, the way it appears on the exam.
- **Instant feedback** with explanations, then a results screen with per-category and per-difficulty breakdowns and "retry missed".
- **Builder**: write decks in the browser with live validation, save them locally, and import or export JSON. It also imports files in the old CCNA_STUDY and QuizModel formats.
- **Keyboard first**: `1`–`8` to pick, `Enter` to lock in and continue.
- **Robust by design**: the SparkQuill exceptions toolkit, a strict Content Security Policy, no `innerHTML`, schema validation on every deck, and fault screens instead of blank pages.
- **Cyber theme**: neon-on-black, scanlines and glitch effects that respect `prefers-reduced-motion` and `prefers-contrast`.

## Quick start

You need Node.js 20 or newer. There are no dependencies to install.

```bash
npm run serve      # http://localhost:8080
npm run check      # validate decks + run all tests
```

## Deploy to GitHub Pages

1. Create a GitHub repository and push this folder to its `main` branch.
2. In the repository, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Push to `main`. The **Deploy to GitHub Pages** workflow tests the site and publishes the `site/` folder.

The site appears at `https://ethicsyber.github.io/sparkquill/`. All links are relative, so it also works under a fork or a different repository name.

## Project layout

```
site/                     Everything that gets published
  index.html              Library
  play.html               Quiz runner (play.html?deck=<id>)
  builder.html            Deck builder
  about.html, 404.html
  assets/css/             sparkquill.css (theme)
  assets/js/core/         Engine, schema, storage, decks, errors (no DOM; tested in Node)
  assets/js/ui/           DOM helpers, fault panels, page shell
  assets/js/pages/        One module per page
  decks/                  Deck JSON files + generated index.json
tests/                    node:test suites
tools/                    Catalog builder, deck validator, legacy importer, dev server
docs/                     Deck format and error code reference
```

## Adding a deck

1. Build it in the **Builder** and click **Export JSON**, or write it by hand (see [docs/deck-format.md](docs/deck-format.md)).
2. Save it as `site/decks/<deck-id>.json`.
3. Run `npm run catalog` to regenerate `site/decks/index.json`, then `npm run check`.

## Docs

- [ROADMAP.md](ROADMAP.md): where SparkQuill is going
- [CHANGELOG.md](CHANGELOG.md): what changed and when
- [CLAUDE.md](CLAUDE.md): conventions for working on the code (for people and AI assistants)
- [docs/deck-format.md](docs/deck-format.md): the deck JSON schema
- [docs/errors.md](docs/errors.md): the SparkQuill exceptions toolkit and error codes

## Privacy

There is no backend, account, analytics or tracking. Scores, paused runs and custom decks live in the browser's local storage.

## Licence and credit

SparkQuill is created and maintained by **[EthicSyber](https://github.com/EthicSyber)** and released under the [MIT licence](LICENSE).

You're free to use, change and share it, including in commercial work. The one condition: keep the copyright notice, `Copyright (c) 2026 EthicSyber`, and the licence text with any copy or substantial part of the code. If SparkQuill helps you pass an exam, a mention or a link back is appreciated.

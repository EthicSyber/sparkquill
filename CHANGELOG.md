# Changelog

All notable changes to SparkQuill are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and SparkQuill uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

Nothing yet.

## [1.0.0] - 2026-12-20

First release. SparkQuill replaces the Flask **QuizModel** app and the terminal **CCNA_STUDY** trainer with one static site.

### Added

- Static site for GitHub Pages: Library, Play, Builder, About and 404 pages, with no build step, backend or runtime dependencies.
- **SparkQuill exceptions toolkit** (`core/errors.js`): `SparkQuillError` base class, nine specific subclasses, stable `SQ_*` error codes, `wrapError`, `ensure` and `attempt` helpers, plus fault panels, toasts and global handlers in the UI.
- Deck schema `sparkquill.deck/1` with full validation that reports every problem at once, and size limits for untrusted files.
- Quiz engine with difficulty and category filters, question limits, seeded shuffling, save and resume, per-category and per-difficulty results, and "retry missed".
- Select-all-that-apply questions alongside multiple choice and true/false.
- Exhibits: device output shown in a monospace block apart from the question text.
- Builder with live per-question validation, autosaved drafts, local save, JSON export, and import of SparkQuill, CCNA_STUDY and QuizModel files.
- "Remix" any built-in deck into an editable copy.
- Keyboard play (`1`–`8`, `Enter`) and a cyber theme that respects reduced motion, high contrast, forced colours and print.
- Nine decks, 308 questions: CCNA Subnetting (67), Switching (40), Routing (90), Security (25), Lab Commands (30), Expert Mixed Bag (15), OSI Model (10), HTTP Status Codes (21), Computing Trivia (10).
- Tooling: `import-legacy`, `catalog`, `validate-decks` and a zero-dependency dev server.
- 46 tests (`node:test`), a CI workflow, and a Pages deploy workflow that refuses to publish if checks fail.
- README, ROADMAP, CLAUDE.md, deck format and error code docs.
- MIT licence (`LICENSE`, Copyright (c) 2026 EthicSyber); author, licence and repository in `package.json`; licence badge and credit in the README and the site footer.

### Fixed (compared with the old projects)

- `routing.json` had a trailing comma that made the whole file unreadable. All 90 routing questions now load.
- Routing question 48 ("choose two") had the answer `"B, C"`, which could never be marked correct. It is now a select-all-that-apply question.
- HTTP question 6 expected `"100"` but the choice was `"100 Continue"`, so nobody could get it right.
- HTTP question 21 expected `"401 Unathorized"` (typo) while the choice read `"401 Unauthorized"`, and it listed `"400 Bad Request"` twice.
- Answer shuffling no longer mutates the question bank.
- The score no longer divides by zero when a quiz has no questions; empty filters now explain what to change.
- Quiz progress belongs to each visitor's browser instead of one global object shared by everyone using the Flask server.

### Removed

- Flask server, WTForms, `python-dotenv` and the `SECRET_KEY` requirement. A static site needs no secrets.
- Committed `__pycache__` and `.DS_Store` files.

### Security

- Strict Content Security Policy on every page: no inline scripts or styles, same-origin only.
- No HTML injection sinks anywhere in the code, enforced by tests.
- `referrer` set to `no-referrer`; no third-party requests of any kind.

[Unreleased]: https://github.com/EthicSyber/sparkquill/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/EthicSyber/sparkquill/releases/tag/v1.0.0

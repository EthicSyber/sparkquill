# CLAUDE.md

Guidance for anyone (human or AI assistant) changing SparkQuill. Read this before editing code.

## What this is

SparkQuill is a static quiz site deployed to GitHub Pages. Plain HTML, CSS and native ES modules. **No build step, no runtime dependencies, no backend.** `site/` is exactly what gets published.

## Commands

```bash
npm run serve      # dev server on http://localhost:8080 (PORT=… to change)
npm test           # node:test suites in tests/
npm run validate   # validate every deck + check index.json is current
npm run catalog    # regenerate site/decks/index.json after editing decks
npm run check      # validate + test (what CI runs)
node tools/import-legacy.mjs <folder>   # re-convert the old CCNA_STUDY / Quiz files
```

Run `npm run check` before every commit. CI and the Pages deploy both run it, and a failure blocks the deploy.

## Architecture

| Layer | Path | Rules |
|---|---|---|
| Core | `site/assets/js/core/` | Pure logic. **No DOM access.** Must run in Node so it can be unit tested. |
| UI | `site/assets/js/ui/` | DOM helpers (`h`, `mount`, `richText`), fault panels/toasts, page `boot`. |
| Pages | `site/assets/js/pages/` | One module per HTML page. Wrap all page code in `boot(...)`. |
| Data | `site/decks/` | One JSON file per deck, named `<id>.json`. `index.json` is generated. |

Core modules:

- `errors.js`: the **SparkQuill exceptions toolkit** (see below).
- `schema.js`: `validateDeck`, `checkQuestion`, limits, difficulty tiers. Single source of truth for the deck format.
- `engine.js`: `QuizSession`, a state machine (`create` → `current` → `answer` → `next` → `results`), serialisable with `toJSON`/`restore`.
- `storage.js`: namespaced, failure-tolerant localStorage wrapper (`sparkquill:v1:` prefix).
- `decks.js`: fetching with timeouts, catalog lookup, custom decks, import/export.
- `legacy.js`: converters for the old CCNA_STUDY and QuizModel formats.
- `random.js`: seeded RNG and non-mutating shuffle.

## The exceptions toolkit (required)

All intentional errors are `SparkQuillError` subclasses from `core/errors.js`:
`InvalidArgumentError`, `DeckLoadError`, `DeckValidationError`, `QuestionValidationError`, `QuizStateError`, `StorageError`, `ImportExportError`, `LegacyFormatError`, `RenderError`.

- **Never** `throw new Error(...)` in site code. A test enforces this.
- Pick the most specific subclass and pass a stable `code` from `ErrorCode` when it differs from the class default.
- Add a short user-facing `hint` when the user can do something about it.
- Wrap foreign errors (fetch, JSON.parse, storage) with `wrapError(err, Class, message)` so `cause` is kept.
- Error codes are a public contract: **add new codes, never rename or reuse old ones.** Document new codes in `docs/errors.md`.
- In the UI: unrecoverable → `showFault(err, { container, retry })`; recoverable → `toastError(err)`. `boot()` already catches anything a page throws, and global handlers catch the rest. Nothing may fail silently or leave a blank page.

## Security rules

- **No `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval` or `new Function`.** Build DOM with `h()`; text goes through `textContent`. A test enforces this.
- **No inline `<script>` or `<style>`, and no `style="…"` attributes.** Every page has a strict CSP (`script-src 'self'; style-src 'self'`). Set dynamic styles with `h(tag, { style: { width: '50%' } })`, which uses the CSSOM. The only exception is the self-contained `404.html`, whose inline code is pinned by sha256 hashes: if you edit it, recompute the hashes.
- No third-party scripts, fonts, CDNs or analytics. Everything is served from the site's origin.
- Treat every deck (built-in, imported or saved) as untrusted: always pass it through `validateDeck`. Limits in `LIMITS` exist to stop hostile files from freezing the page.

## Deck rules

- Follow `docs/deck-format.md`. Ids are lowercase slugs; the file name must be `<id>.json`.
- After adding or editing a deck, run `npm run catalog` and commit `index.json` with it.
- Changing a question's id or choices invalidates paused runs of that deck. `QuizSession.restore` detects this and asks the user to start over, which is expected.

## Style and theme

- 2-space indent, single quotes, semicolons, ES2022. Keep functions small and documented with a JSDoc line.
- Use the CSS custom properties in `:root` of `sparkquill.css` (`--cyan`, `--magenta`, `--lime`, `--amber`, `--red`, `--panel`, …). Don't hard-code new colours.
- Every new component must work with keyboard only, have visible `:focus-visible`, and respect `prefers-reduced-motion`.
- Keep copy short and plain. Cyber flavour belongs in labels and status text, not in instructions.

## Licence

MIT, `Copyright (c) 2026 EthicSyber` (see `LICENSE`). Keep the notice intact, keep `"license": "MIT"` and `"author": "EthicSyber"` in `package.json`, and keep the credit line in the page footers. New files need no per-file headers.

## Changelog and versioning

- Record every user-visible change under `## [Unreleased]` in `CHANGELOG.md` (Keep a Changelog format).
- On release: move Unreleased to a new version heading, bump `version` in `package.json` and `VERSION` in `site/assets/js/ui/shell.js`, and update the version in the page footers.
- Semantic versioning: deck-format breaking changes need a new `schema` value (`sparkquill.deck/2`) and a major version.

## Testing expectations

- New core logic needs `node:test` coverage in `tests/`, including failure paths (which error class and code is thrown).
- `tests/site.test.mjs` checks CSP, links, imports and banned sinks across all pages. Keep it passing rather than weakening it.

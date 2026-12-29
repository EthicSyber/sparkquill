# Testing

```bash
python -m pyflakes src tests scripts examples   # lint
pytest                                          # Python: data layer, build, CLI, terminal quiz, parity
npm run lint                                    # JavaScript and CSS: ESLint and Prettier (npm run format fixes)
npm test                                        # JavaScript: engine, schema, storage, site checks, parity
sparkquill check                                # decks, labs, Academy + web app
python scripts/make_fixtures.py --check         # shared fixtures are current
sparkquill build && npm run test:browser        # the built site in a real browser
npm run test:lighthouse                         # speed, accessibility and best practices, at least 95 each
```

CI runs these on Python 3.10 to 3.14 and Node 22. The site is published only when every job has passed, and what goes live is the same `_site/` the browser tests opened. The browser tests are split into three parts that run at the same time (`npm run test:browser -- --shard=1/3` runs the first one).

## In a browser

The tests in `tests/browser/` use [Playwright](https://playwright.dev) and open the built site in Chromium, at desktop and phone size. Set it up once:

```bash
npm ci
npx playwright install chromium     # or set BROWSER_PATH to a Chromium you already have
```

`tests/browser/server.mjs` serves `_site/` the way GitHub Pages does (under `/sparkquill/`, with the 404 page and ten minutes of cache). Import `test` from `helpers.mjs`: it fails a test when the page logs an error, throws, or can't load a file. When a test causes a problem on purpose, name it with `expectedProblems.push(/pattern/)`. Every page in `web/` and every Academy page is opened without being listed, so a new page is covered from its first commit.

`accessibility.spec.mjs` runs [axe](https://github.com/dequelabs/axe-core) and allows no violation at all. Give a new state of a page (a dialog, a results screen) an `audit()` there. `lighthouse.mjs` keeps the best of three tries for each page, because the speed score depends on how busy the machine is. `LIGHTHOUSE_CPU=8 npm run test:lighthouse` slows the processor down twice as much as usual, which is about what a GitHub runner is like: run it before a push, and give a page more room when it comes close to 95. Use a full Chromium for it, not the headless shell: the shell skips layout work that Lighthouse causes in a real browser, and has hidden a slow page before. Its most common complaint is layout shift: when a part of a page fills in after the first paint, add the class `waits` to what comes below it, and it stays invisible until the page is ready.

`settings.spec.mjs` runs the same axe checks in every color theme, and `tests/js/themes.test.mjs` works out the contrast of every color of a theme on every surface.

A test has 30 seconds, and a machine in CI can be half as fast as yours. Keep a test under 10 seconds here: split a long one, or give it a limit that grows with the content, as `limitFor()` in `pages.spec.mjs` does.

`npm run test:browser -- builder` runs one file, and `-- --ui` shows each step. When a test fails in CI, the run keeps a `browser-report` for that part, with a recording of what the page did.

## Deck wording

`tests/test_deck_content.py` reads every question. It fails when the same question is in two decks, when a word is on its list of old typos or appears twice in a row, and when an answer or explanation refers to another answer by letter or position ("Both B and C", "option D", "all of the above"), because answers are shuffled.

## Python/JavaScript parity

`scripts/make_fixtures.py` writes valid and invalid decks to `tests/fixtures/` and records the Python validator's exact output in `expected.json`. `tests/js/parity.test.mjs` runs the web validator over the same files and must produce identical issues and normalised decks. Both suites also compare their limits, field lists and enums with `schema/deck.schema.json`, and `tests/test_errors.py` compares the two error-code lists.

When you change a validation rule:

1. Change `src/sparkquill/schema.py`, `web/assets/js/core/schema.js` and `schema/deck.schema.json` together.
2. Run `python scripts/make_fixtures.py` and review the diff of `expected.json`.
3. Run `pytest && npm test`.

## By hand

The browser tests cover the library, a full run, resume, the deck builder, one lab, the SQL console, the practice files, notes and backups. Before a release, open `sparkquill serve` and check what they don't: a question with an exhibit, the lab builder (start from a published lab, edit, try it in the terminal, save and play, export and import), a speed run (a wrong answer, a skip, the clock running out, the leaderboard), a function typed over several lines in a Python lab. In the Academy: an `html run` example (resize the preview), a note edited, and notes export and import (a damaged file is refused). Try it in Safari and Firefox too: CI only has Chromium.

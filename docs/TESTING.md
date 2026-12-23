# Testing

```bash
python -m pyflakes src tests scripts examples   # lint
pytest                                          # Python: data layer, build, CLI, terminal quiz, parity
npm test                                        # JavaScript: engine, schema, storage, site checks, parity
sparkquill check                                # decks, labs, Academy + web app
python scripts/make_fixtures.py --check         # shared fixtures are current
```

CI runs all of these on Python 3.10 to 3.14 and Node 22, and the Pages workflow runs them again before publishing.

## Python/JavaScript parity

`scripts/make_fixtures.py` writes valid and invalid decks to `tests/fixtures/` and records the Python validator's exact output in `expected.json`. `tests/js/parity.test.mjs` runs the web validator over the same files and must produce identical issues and normalised decks. Both suites also compare their limits, field lists and enums with `schema/deck.schema.json`, and `tests/test_errors.py` compares the two error-code lists.

When you change a validation rule:

1. Change `src/sparkquill/schema.py`, `web/assets/js/core/schema.js` and `schema/deck.schema.json` together.
2. Run `python scripts/make_fixtures.py` and review the diff of `expected.json`.
3. Run `pytest && npm test`.

## By hand

Before a release, open `sparkquill serve` and check: library search and tags, a full run with an exhibit question, pause and resume, results and "retry missed", builder save, export and import (and that importing an old-format file is refused), the lab builder (start from a published lab, edit, try it in the terminal, save and play, export and import), a speed run (a wrong answer, a skip, the clock running out, the leaderboard), a function typed over several lines in a Python lab, the 404 page, and a phone-width window. In the Academy: a lesson with `js run` and `html run` examples (Run, Edit, Reset, resize the preview), Mark as done and its XP, a note saved and edited, notes export and import (a damaged file is refused), and search on the Academy home.

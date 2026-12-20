# Releasing

1. Move the `## [Unreleased]` notes in `CHANGELOG.md` under a new `## [X.Y.Z] - YYYY-MM-DD` heading and add the compare link at the bottom.
2. Set the version in all four places: `pyproject.toml`, `src/sparkquill/__init__.py`, `package.json`, and `VERSION` in `web/assets/js/ui/shell.js` plus the footers (`<span data-version>`). `sparkquill check` and `pytest` fail if any disagree.
3. Run the full check: `python -m pyflakes src tests scripts examples && pytest && npm test && sparkquill check`.
4. Commit, tag and push: `git tag vX.Y.Z && git push origin main --tags`.
5. The Pages workflow deploys `main`. Confirm the site and its footer version.

A change to the deck format that old decks would fail is a **major** version and needs a new `schema` value (`sparkquill.deck/2`) plus a converter.

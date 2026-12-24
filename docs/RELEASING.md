# Releasing

1. Move the `## [Unreleased]` notes in `CHANGELOG.md` under a new `## [X.Y.Z] - YYYY-MM-DD` heading and add the compare link at the bottom. The GitHub release uses this section as its notes.
2. Set the version in all four places: `pyproject.toml`, `src/sparkquill/__init__.py`, `package.json` (then run `npm install --package-lock-only`), and `VERSION` in `web/assets/js/ui/shell.js` plus the footers (`<span data-version>`). `sparkquill check` and `pytest` fail if any disagree.
3. Run the full check: `python -m pyflakes src tests scripts examples && pytest && npm run lint && npm test && sparkquill check`, then `sparkquill build && npm run test:browser`.
4. Commit, tag and push: `git tag vX.Y.Z && git push origin main --tags`.
5. The **Release** workflow then tests and builds both packages, publishes them to PyPI (`sparkquill` first, then `sparkquill-core`, the same without the content), and creates the GitHub release with the wheel and sdist. It stops if the tag doesn't match the package version or the changelog has no section for it.
6. The CI workflow publishes `main` to GitHub Pages once every job has passed. If one fails, the site stays on the version it has: fix the cause and push again, or use **Re-run failed jobs** if it was the machine. Confirm the site and its footer version.

A change to the deck format that old decks would fail is a **major** version and needs a new `schema` value (`sparkquill.deck/2`) plus a converter.

## PyPI setup (once)

Publishing uses [trusted publishing](https://docs.pypi.org/trusted-publishers/): PyPI trusts this repository's workflow directly, so no API token is stored anywhere.

1. Sign in at [pypi.org](https://pypi.org) (turn on two-factor authentication if asked).
2. Go to **Your account → Publishing → Add a new pending publisher** (on GitHub's tab) and enter:
   - PyPI project name: `sparkquill`
   - Owner: `EthicSyber`
   - Repository name: `sparkquill`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
3. On GitHub, open the repository's **Settings → Environments → New environment**, name it `pypi`, and (recommended) add yourself as a required reviewer so every publish waits for your click.
4. Push a version tag. The first successful run creates the `sparkquill` project on PyPI and turns the pending publisher into a normal one.

### The second package, `sparkquill-core`

PyPI trusts each project separately, so `sparkquill-core` needs its own pending publisher, once. Use the same steps with these values:

- PyPI project name: `sparkquill-core`
- Owner: `EthicSyber`
- Repository name: `sparkquill`
- Workflow name: `release.yml`
- Environment name: `pypi-core`

GitHub makes the `pypi-core` environment by itself on the first run. Until the publisher is there, only the job **Publish sparkquill-core to PyPI** fails; `sparkquill` and the GitHub release go out as always. Add the publisher, then choose **Re-run failed jobs** on that run.

A PyPI version can never be uploaded twice. If a release fails after publishing, fix it in a new patch version.

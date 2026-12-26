# Quickstart

You need **Python 3.10+** and, to run the web tests, **Node.js 20+**. SparkQuill has no runtime dependencies in either language.

## Set up (macOS, Linux)

```bash
cd ~/Developer
unzip sparkquill-v1.1.0.zip     # or git clone https://github.com/EthicSyber/sparkquill.git
cd sparkquill
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
```

## Everyday commands

```bash
sparkquill serve                 # build and open http://localhost:8080
sparkquill play ccna-subnetting --limit 10
sparkquill validate              # check every deck in decks/
```

## Add a quiz

New to the builder? [Build your first deck](BUILD-A-DECK.md) shows every step. To put a deck on the site for everyone:

1. Write it: `sparkquill new ospf-basics --title "OSPF basics"`, use the web **Builder** and **Export JSON**, or `sparkquill import-csv questions.csv`.
2. Put the file in `decks/` as `<id>.json`.
3. Run `sparkquill check`. It must pass; anything not in the SparkQuill format is refused with the reason.
4. Commit and push. CI runs the same checks and publishes the site when they all pass.

## Push to GitHub the first time

```bash
git remote add origin https://github.com/EthicSyber/sparkquill.git
git push -u origin main --tags
```

Then, on GitHub: **Settings → Pages → Source: GitHub Actions**. The site appears at `https://ethicsyber.github.io/sparkquill/`.

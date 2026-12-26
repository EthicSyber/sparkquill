# sparkquill-core

[SparkQuill](https://github.com/EthicSyber/sparkquill) without its content: everything you need to build your own learning site, and none of the decks, labs and lessons.

```bash
pip install sparkquill-core
sparkquill init my-site --name "My site"
cd my-site
sparkquill serve                  # http://localhost:8080
```

You get a static site with quizzes, simulated terminal labs, lessons in Markdown, a SQL console, a data dashboard, deck and lab builders, XP and achievements, eight color themes and offline use. It starts with one small example of each, a workflow that publishes it to GitHub Pages, and no server, accounts or dependencies.

| | `sparkquill` | `sparkquill-core` |
|---|---|---|
| The `sparkquill` command and Python library | yes | yes |
| The web app, and `sparkquill init` | yes | yes |
| SparkQuill's decks, labs, exam topics, achievements and Academy | yes | no |

Both install the same command and the same `import sparkquill`, so install **one of them**. To switch, uninstall first:

```bash
pip uninstall sparkquill-core
pip install sparkquill
```

Guides: [build a deck](https://ethicsyber.github.io/sparkquill/docs/build-a-deck.html), [share it](https://ethicsyber.github.io/sparkquill/docs/sharing.html). Full reference: [docs/PYTHON.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/PYTHON.md)

MIT, copyright (c) 2026 EthicSyber. A site you build keeps that credit in its footer. What you write yourself is yours.

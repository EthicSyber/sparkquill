# {name}

A static learning site: quizzes, simulated terminal labs and lessons. It runs entirely in the browser, with no server and no accounts. Built with [SparkQuill](https://github.com/EthicSyber/sparkquill).

## Work on it

```bash
pip install {package}
sparkquill serve      # build, then open http://localhost:8080
sparkquill check      # list every problem, write nothing
```

| Folder | What it holds |
|---|---|
| `decks/` | quizzes, one JSON file each. `sparkquill new my-deck --title "My deck"` starts one |
| `labs/` | terminal labs, one JSON file each. The lab builder on the site exports them |
| `academy/tracks/` | lesson tracks in Markdown |
| `achievements/` | what visitors can unlock |
| `exams/` | optional: which questions cover which topic of an exam |
| `web/` | the pages, styles and scripts |
| `schema/` | the formats of decks and labs, for your editor |

The formats are described in the [SparkQuill docs](https://github.com/EthicSyber/sparkquill/tree/main/docs).

## Put it online

1. Push this folder to a GitHub repository, on the branch `main`.
2. In the repository, open **Settings**, then **Pages**, and set **Source** to **GitHub Actions**.
3. Every push to `main` now checks, builds and publishes the site.

## Licence

SparkQuill is MIT licensed, copyright (c) 2026 EthicSyber. Keep `LICENSE-SPARKQUILL` in the folder and the credit in the footer. What you write yourself is yours.

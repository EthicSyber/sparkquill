# decks/

Every quiz the website publishes lives here, one file per deck, named `<id>.json`. Pictures for questions are in `images/`.

Only the SparkQuill deck format is accepted: see [docs/SCHEMA.md](../docs/SCHEMA.md). `sparkquill check` and CI refuse anything else (old formats, stray files, invalid decks), so a broken deck never reaches the site.

```bash
sparkquill new my-deck --title "My deck"     # start from a template
sparkquill convert old.json                   # bring in a CCNA_STUDY / QuizModel file
sparkquill import-csv questions.csv           # or a spreadsheet
sparkquill validate                           # check everything here
```

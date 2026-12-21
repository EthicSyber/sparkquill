---
title: "S8: Search a document library"
group: "Part 4: Scale and safety"
summary: Build search for a folder of Markdown notes with SQLite FTS5 and PostgreSQL full-text search - ranking, snippets, prefix matches and keeping the index up to date.
status: outline
---
## What this module will cover

- Why `LIKE '%word%'` doesn't scale, and what an inverted index is
- SQLite FTS5: virtual tables, `MATCH`, `bm25()` ranking, `snippet()`
- PostgreSQL: `tsvector`, `tsquery`, GIN indexes, `ts_rank`, `ts_headline`
- Keeping the search index in step with triggers
- Fuzzy matching with trigrams

## Project

**notesearch**: index a folder of Markdown files and search it from the command line, with ranked results and highlighted snippets, on either engine.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.

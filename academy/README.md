# Academy content

Lesson tracks, reference shelves and the Academy docs, as Markdown. `sparkquill build` turns them into the pages under `academy/` on the site.

- `docs/`: Academy docs (getting started, lab setup, how to learn, adding content).
- `reference/`: the C# and .NET reference shelf (terms, syntax, .NET platform and how-to pages).
- `<lang>-reference/`: more reference shelves, laid out the same way. Each shelf has a `_shelf.md`.
- `tracks/<track>/`: one folder per track: `_track.md` plus `NN-<slug>.md` lessons.

How to write and link lessons: [docs/04-adding-content.md](docs/04-adding-content.md). Run `sparkquill check` after any change: it refuses stray files, unknown front matter keys and broken links.

Slugs (the part after the number) are permanent: progress and notes are keyed by `<track>/<slug>` (or `<shelf>/<slug>`).

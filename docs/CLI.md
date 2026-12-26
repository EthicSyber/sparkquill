# The `sparkquill` command

A one-page summary. The full reference, with every option, the library API, errors and examples, is [PYTHON.md](PYTHON.md).

Install it with `pip install sparkquill`, with `pip install sparkquill-core` to get the same command without the decks, labs and lessons, or from the repository with `pip install -e .` (see [QUICKSTART.md](QUICKSTART.md)). The package includes the built-in decks, so `play`, `info` and `list` work anywhere; `check`, `build` and `serve` need the repository or a site made with `init`. Every command exits with `0` when all is well, `1` when it found problems, and `2` for a usage mistake. Errors print their `SQ_*` code, every issue, and a hint. Set `NO_COLOR=1` to turn colour off.

| Command | What it does |
|---|---|
| `sparkquill init FOLDER [--name N] [--no-data] [--repo OWNER/NAME]` | Start a site of your own with SparkQuill's code, with all its content or with one example of each. |
| `sparkquill validate [PATH ...] [--json]` | Check deck files or folders. Default: `decks/` and `labs/`. Folders are strict: only `<id>.json` files and `README.md` are allowed. |
| `sparkquill check` | Validate every deck, every lab **and** the web app (CSP, links, banned JavaScript, versions). Writes nothing. |
| `sparkquill build [--out DIR]` | Run `check`, then write the site to `_site/`. Refuses to write if anything is wrong. |
| `sparkquill serve [--port 8080]` | Build, then serve `_site/` on `http://localhost:8080` with the real 404 page. |
| `sparkquill play DECK [--limit N] [--difficulty D] [--category C] [--seed N] [--no-shuffle] [--exam [MINUTES]] [--mock]` | Take a quiz in the terminal. `DECK` is a path, a deck id from `./decks/` or the built-in decks, or exam topics (`topic:ccna/1.1`, `exam:ccna`). Answer with `1`–`8` or `A`–`H`; several for multi-select (`1 3`); `q` quits. Typed-answer questions show a shell prompt: type the command and press Enter; `:q` or Ctrl-D quits. Lessons and per-question timers are on by default; `--no-lessons` and `--no-timer` turn them off; `--no-xp` skips the profile. `--exam` puts one clock on the whole run and marks nothing until the end. |
| `sparkquill math ["LINE"] [--json]` | Work out a line of math with the steps: an expression, an equation, or a tool such as `diff(x^2)`. Without a line it lists the tools. |
| `sparkquill labs [--tag T ...] [--json]` | The terminal labs you can run, all or by tag: `./labs/` first, then the built-in labs. |
| `sparkquill lab LAB [--no-timer] [--no-xp]` | Run a terminal lab: read the briefing, then type commands at a simulated bash, zsh, CMD or PowerShell prompt, or code at a Python, C# or Rust console. `hint`, `tasks` and `exit` are built in. XP is added to your profile at the end. |
| `sparkquill profile [--json] [--reset]` | Your XP, rank, streak and badges (`~/.sparkquill/profile.json`, or `$SPARKQUILL_HOME`). |
| `sparkquill academy [TRACK] [--json] [--root DIR]` | List the Academy's tracks with how many lessons are written, and the reference shelves; or one track's lessons (or one shelf's pages, e.g. `sparkquill academy reference`) in order. Read the lessons on the site (`sparkquill serve`, then `academy.html`). |
| `sparkquill list [--tag T ...] [--json]` | The decks you can play, all or by tag: `./decks/` first, then the built-in decks. |
| `sparkquill achievements [SET] [--json]` | The sets of achievements with how many you have unlocked in the terminal, or one set (`sparkquill achievements linux-labs`). |
| `sparkquill exams [EXAM] [--json]` | The exams with a topic list, or the topics of one (`sparkquill exams ccna`) with how many questions and labs cover each. Play one topic with `sparkquill play topic:ccna/1.1`, or all of them with `sparkquill play exam:ccna --mock`. |
| `sparkquill info DECK [--json]` | Its tags, and counts by type, difficulty and category. |
| `sparkquill new ID [--title T]` | Write `decks/<id>.json` from a one-question template. |
| `sparkquill import-csv FILE [same options]` | Turn a CSV into `decks/<id>.json`. |
| `sparkquill share DECK_OR_LAB [--site URL]` | Print a link that holds the whole deck or lab. Whoever opens it gets it in their browser, with no account and no server. |
| `sparkquill import-link LINK [-o FILE]` | Save what is in such a link as `decks/<id>.json` or `labs/<id>.json`. |
| `sparkquill export-csv DECK [-o FILE]` | Write a deck as CSV for editing in a spreadsheet. |
| `sparkquill schema` | Print the deck JSON Schema. |

Commands that write a file refuse to overwrite one unless you pass `--force`, and `-o/--output` chooses another path.

## CSV columns

`id, type, prompt, code, image, image_alt, graph, choice_a … choice_h, pair_a … pair_h, decoys, answer, shell, accept, match, form, tolerance, case_sensitive, language, multiline, example, category, difficulty, lesson, time_limit, explanation`

A CSV file holds questions only: a deck's title, tags and `exam` stay behind. Only `prompt` is required as a column; each row still has to make a valid question. For choice questions fill `choice_a`, `choice_b`… and `answer`.
For a typed answer (`command`) leave the choices and `answer` blank and put each accepted answer on its own line inside the `accept` cell (spreadsheets do this with Alt+Enter, or Option+Enter on a Mac). `case_sensitive` is `true`, `false` or blank. With `multiline` set to `true` an answer takes several lines, and a line that says `---` separates one accepted answer from the next. `example` is the readable answer of a `regex` question. `form` and `tolerance` go with `match` set to `math`, and `graph` holds the lines of a [graph](MATH.md#draw-a-graph). A blank `type` becomes `command` when `accept` is filled. `answer` is a letter (`B`), or letters joined by `|` for multi-select (`A|C`). A blank `type` becomes `multi-select` when there are several answer letters, otherwise `multiple-choice`, so write `ordering` and `matching` out. An `ordering` row names every letter in the right order (`C|A|B`). A `matching` row leaves `answer` blank and puts what each choice goes with in `pair_a`, `pair_b`…, with extra options on their own lines in `decoys`. Unknown columns are refused, and problems are reported by spreadsheet row (`row 3.answer`).

## Python API

```python
from sparkquill import load_deck, save_deck, Deck, QuizSession
from sparkquill.share import read_link, share_link
from sparkquill.csvio import deck_from_csv, save_csv
from sparkquill.build import Project, build

deck = load_deck("decks/ccna-routing.json")
print(deck.stats())
session = QuizSession.create(deck, limit=10, difficulty="expert", seed=42)
```

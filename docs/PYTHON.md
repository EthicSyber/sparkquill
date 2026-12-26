# Python reference

Everything the `sparkquill` Python package offers: the command line, the library API (decks, quizzes and the Terminal Lab), and the errors it raises. The package needs Python 3.10 or newer and uses only the standard library.

- [Install](#install)
- [Command line](#command-line)
- [Library API](#library-api)
- [Errors](#errors)
- [Recipes](#recipes)

Related: [SCHEMA.md](SCHEMA.md) (the deck and lab formats), [ERRORS.md](ERRORS.md) (every error code, shared with the web app), [CLI.md](CLI.md) (a one-page command summary).

---

## Install

```bash
pip install sparkquill            # from PyPI: everything, with all decks, labs and lessons
sparkquill --version
```

To build a site of your own without SparkQuill's content, install the second package instead:

```bash
pip install sparkquill-core       # the same code and web app, no decks, labs or lessons
sparkquill init my-site --name "My site"
```

Both give you the same `sparkquill` command and the same `import sparkquill`, so install **one of them**. To switch, run `pip uninstall sparkquill sparkquill-core` first. If both are there, `sparkquill --version` says so.

To work on SparkQuill itself, install the repository instead:

```bash
cd ~/Developer/sparkquill
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'           # adds pytest, pyflakes and build
```

| Installed from | `play`, `info`, `list`, `labs`, `lab`, `validate`, `share`, `import-link`, CSV | `check`, `build`, `serve` |
|---|---|---|
| `sparkquill` | ✅ (built-in decks and labs included) | in a site made with [`init`](#init-start-a-site-of-your-own) |
| `sparkquill-core` | ✅ (with your own decks and labs) | in a site made with [`init`](#init-start-a-site-of-your-own) |
| The repository | ✅ | ✅ |

---

## Command line

```
sparkquill [--version] COMMAND [options]
```

**Exit codes:** `0` all good · `1` problems found (invalid deck, failed build, unknown deck) · `2` usage mistake (bad option). Ctrl+C exits with `130`.

**Errors** print as `✗ SQ_CODE: message`, then every issue and a `> hint` line. Codes are listed in [ERRORS.md](ERRORS.md).

**Colour** is on in a terminal and off when output is piped. Set `NO_COLOR=1` to turn it off everywhere, or `FORCE_COLOR=1` to keep it on in a pipe.

**Deck arguments** (`DECK`) accept a path to a `.json` file or a deck id. Ids are looked up in `./decks/` first, then in the built-in decks. **Lab arguments** (`LAB`) work the same way with `./labs/` and the built-in labs.

**Writing files:** commands that write refuse to overwrite an existing file unless you pass `--force`. `-o/--output` picks another path. Files are written atomically (a crash never leaves half a file).

### `init`: start a site of your own

```
sparkquill init FOLDER [--name NAME] [--no-data] [--repo OWNER/NAME]
```

| Option | Meaning |
|---|---|
| `FOLDER` | A new or empty folder (a fresh git repository is fine) |
| `--name NAME` | The name on every page, up to 40 characters. Default: made from the folder's name |
| `--no-data` | Leave out SparkQuill's decks, labs, exam topics, achievements and Academy, and start with one small example of each. `sparkquill-core` always does this |
| `--repo OWNER/NAME` | The site's own GitHub repository. The menu, "Report an issue" and "Report a problem with this question" link to it. Without it, those links are left out |

Writes a complete site: the web app, its content, a README, and a workflow that publishes it to GitHub Pages. `check`, `build` and `serve` work in that folder. The site has its own name and its own storage in the browser, so it never mixes with another SparkQuill site on the same address. The footer keeps the MIT credit. The web app in the folder is yours to change, and a newer `sparkquill` still builds it.

```console
$ sparkquill init ember-notes --no-data
✓ Ember Notes is ready in /home/ada/ember-notes
It has one example deck, lab and track to build on.
See it with: cd "ember-notes" && sparkquill serve
```

### `validate`: check deck and lab files

```
sparkquill validate [PATH ...] [--json]
```

| Option | Meaning |
|---|---|
| `PATH` | Deck or lab files, or folders. Default: `decks/` and, if it exists, `labs/` |
| `--json` | Print a JSON list of results instead of text |

A folder is checked strictly: only `<id>.json` files named after their id, plus `README.md`, are allowed. A folder named `labs` holds Terminal Labs; a single file is checked as a lab when its `schema` is `sparkquill.lab/1`. Exit code `1` if anything fails.

```console
$ sparkquill validate decks/oscp.json
✓ decks/oscp.json  36 questions
$ sparkquill validate decks --json
[ { "file": "decks/ccna-labs.json", "ok": true, "questions": 30 }, … ]
```

### `check`: check decks and the website without writing

```
sparkquill check [--root DIR]
```

Validates every deck, lab and Academy page **and** the web app: each page's Content Security Policy (including every generated lesson page), internal links (including links inside lessons), banned JavaScript (`innerHTML`, `eval`, …), the hashes pinned in `404.html`, and, in the SparkQuill repository, that every version number agrees. Run it before every push. Needs the repository or a site made with `init`.

```console
$ sparkquill check
✓ 20 decks, 578 questions, 32 labs, 184 Academy pages, web app OK
```

### `build`: write the website

```
sparkquill build [--root DIR] [--out DIR]
```

Runs `check`, then writes the site to `_site/` (or `--out`), including one page per Academy lesson under `academy/`. If anything is wrong it writes nothing and exits `1` with `SQ_BUILD_FAILED`. It only ever empties a folder it created itself (marked by `.sparkquill-build`), and writes `build-info.json` with a SHA-256 for every file. Script and stylesheet addresses in the built site carry a hash of the code (`?v=…`), so a browser never mixes files from two deploys. `offline.json` lists every file with a hash of its content for the browsers that keep an offline copy.

### `serve`: preview the website

```
sparkquill serve [--root DIR] [--out DIR] [--port 8080] [--quiet]
```

Builds, then serves the site on `http://localhost:8080` (bound to `127.0.0.1` only) with the real 404 page and caching off. `--quiet` hides request logs. Ctrl+C stops it.

### `play`: quiz in the terminal

```
sparkquill play DECK [--limit N] [--difficulty LEVEL] [--category NAME] [--seed N] [--no-shuffle]
                     [--exam [MINUTES]] [--mock] [--no-timer] [--no-lessons] [--no-xp]
```

| Option | Meaning |
|---|---|
| `--limit N` | Ask at most N questions |
| `--difficulty` | `entry`, `intermediate`, `advanced` or `expert` |
| `--category NAME` | Only questions in this category (exact name, see `info`) |
| `--seed N` | Repeatable order: the same seed gives the same run |
| `--no-shuffle` | Keep the deck's question and choice order |
| `--exam [MINUTES]` | Exam mode: one clock for the whole run and nothing marked until the end. Without `MINUTES` it allows 72 seconds a question, about the pace of the CCNA exam |
| `--mock` | A mock of the real exam, for decks that describe one: questions shared out by domain, at the pace of the exam. Add `--exam MINUTES` for another length. It doesn't go with `--limit`, `--difficulty` or `--category` |
| `--no-timer` | Ignore question time limits |
| `--no-lessons` | Skip lesson briefings |
| `--no-xp` | Don't add this run to your profile (see `profile`) |

Questions with a `lesson` show a **BRIEFING** first; press Enter for the question. On questions with a `timeLimit` the clock starts after the briefing and the limit is shown as `⏱ 30s`. The terminal cannot interrupt your typing, so an answer that takes longer than the limit is shown as **TIME OUT** and counts as wrong.

In an exam there are no briefings or question timers, `q` (or `:q` on a typed question) hands it in, and questions without an answer count as wrong. An answer typed after the clock ran out does not count. The review at the end lists what you got wrong.

Answer choice questions with `1`–`8` or `A`–`H`, several for multi-select (`1 3` or `A,C`). To put choices in order, type their numbers in the right order (`3 1 2`). To match pairs, type one option letter for each line, from the top (`B A C`). Typed-answer questions show a shell prompt (`R1#`, `$`, `>>>`): type the command or line of code and press Enter. When the answer takes several lines, an empty line ends it. `q` quits a choice question; `:q` or Ctrl-D quits a typed one (since `q` could be a real answer).

```console
$ sparkquill play oscp --difficulty entry --limit 5
```

### `generate`: new questions every time

```
sparkquill generate [TOPIC] [--count N] [--difficulty LEVEL] [--category NAME] [--answers mixed|typed|choice]
                            [--seed N] [--exam [MINUTES]] [--no-xp] [-o FILE] [--force]
```

Makes questions on the spot and works out the right answer and the explanation, so practice never runs out. The topics are `subnetting`, `wildcard` (wildcard masks, ACL and OSPF lines), `numbers` (binary and hexadecimal), `routing` (administrative distance, longest match, OSPF cost, EIGRP metric), `arithmetic`, `equations`, `quadratics` and `angles`. Leave out `TOPIC` to list them with their categories.

| Option | Meaning |
|---|---|
| `--count N` | How many questions, 1 to 1000. Default: 20 |
| `--difficulty`, `--category` | Only questions of this difficulty or category |
| `--answers` | `typed`, `choice` (multiple choice) or `mixed`, the default |
| `--seed N` | The same seed and options give the same questions |
| `--exam [MINUTES]`, `--no-xp` | As for `play` |
| `-o FILE` | Write the questions to a deck file instead of playing them |

```console
$ sparkquill generate subnetting --count 10 --answers typed
$ sparkquill generate wildcard --count 50 -o decks/my-wildcards.json
```

A deck file must be named after its id, so change the `id` in a file you keep in `decks/`.

### `list`: the decks you can play

```
sparkquill list [--tag TAG ...] [--json]
```

Lists decks from `./decks/` and the built-in decks, with their question counts.

`--tag` keeps only the decks with that tag, such as `routing`, `linux` or `ccna`. Repeat it to narrow the list down. The name of a family takes in all its areas: `networking` finds decks tagged `switching` too.

```console
$ sparkquill list
  ccna-labs                 30 q  Cisco IOS Commands
  ccna-mixed-expert         15 q  Subnetting and Route Selection: Expert Drills
  …
```

### `math`: work out a line of math

```
sparkquill math ["LINE"] [--json]
```

Solves an equation, simplifies an expression or runs a tool, and prints the steps, the exact answer and the decimal. Without a line it lists every tool by subject. Put the line in quotes, because a shell gives `*`, `(` and `<` a meaning of its own.

```console
$ sparkquill math "2x + 3 = 11"
$ sparkquill math "integrate(x*e^x)"
$ sparkquill math "eigen([[2, 1], [1, 2]])" --json
```

### `labs`: the Terminal Labs

```
sparkquill labs [--tag TAG ...] [--json]
```

Lists labs from `./labs/` and the built-in labs, with platform, shell and number of tasks.

`--tag` keeps only the labs with that tag, such as `routing`, `linux` or `ccna`. Repeat it to narrow the list down. The name of a family takes in all its areas: `networking` finds labs tagged `switching` too.

```console
$ sparkquill labs
  bash-basics                Linux/bash              7 tasks  Bash basics: find your way around
  linux-incident-triage      Linux/bash              7 tasks  Linux: who is on web01?
  …
```

### `lab`: play a Terminal Lab

```
sparkquill lab LAB [--no-timer] [--no-xp]
```

Shows the briefing and the objectives, then a simulated shell prompt (`analyst@web01:~$`, `PS C:\Users\jdoe>`, …). Type commands as you would in the real shell; every output is text from the lab file and nothing is executed. `help`, `tasks`, `hint`, `history` and `clear` are lab commands, and `exit` (or Ctrl-D) leaves. With a time limit, the time left is shown before each prompt and the lab ends when it runs out. `--no-timer` practises without the clock.

Labs run in system shells (bash, zsh, CMD, PowerShell) or in language consoles: Python (`>>>`), C# (`>`, like `csi` or `dotnet script`) and Rust (`>>`, like `evcxr`). In a console, a name the lab does not know gets the language's own error (`NameError`, `CS0103`, `E0425`).

When the lab ends, the XP it earned is added to your profile (unless `--no-xp`), with any new badges and your rank. Commands that are wrong for the lab (unknown, or options it has no output for) count as wrong commands; a clear with none earns the Clean run bonus.

```console
$ sparkquill lab powershell-basics
$ sparkquill lab python-repl-basics
```

### `exams`: exam topics, and what covers them

```
sparkquill exams [EXAM] [--json]
```

Lists the exams that have a topic list, or the topics of one exam with how many questions and labs cover each.

```console
$ sparkquill exams ccna
CCNA 200-301 v2.0
Network Infrastructure and Connectivity  25%
  1.1              15 q  1 lab   Cables, fiber and interface faults
  1.2              10 q  0 labs  Virtual machines and containers
  …
```

Play the questions of one topic with `sparkquill play topic:ccna/1.1`, and those of the whole exam with `sparkquill play exam:ccna`. Add `--mock` for a mock exam shared out by the weights of the domains. The website's Exam topics page keeps track of the topics you have covered, understood and mastered.

### `achievements`: what finishing things unlocks

```
sparkquill achievements [SET] [--json]
```

Lists the sets of achievements (one per Academy track, group of labs and exam) with how many you have unlocked, or one set with the name, tier and XP of each. A lab or quiz in the terminal unlocks the ones that need only labs, topics, lessons or totals. The others, such as a whole track, are unlocked on the website, and **Back up** there with `sparkquill profile --import` brings them here.

```console
$ sparkquill achievements linux-labs
Linux labs
  ☆ Initial access  (Foothold, 15 XP)
    You found your way around a strange machine and tracked down its lost config.
  …
```

### `profile`: XP, rank, streak and badges

```
sparkquill profile [--json] [--reset] [--export FILE] [--import FILE]
```

Shows your rank, XP, progress to the next rank, daily streak, cleared labs and every badge (earned ★ or locked ☆). `play` and `lab` add to it after each run. It is stored in `~/.sparkquill/profile.json`, or `$SPARKQUILL_HOME/profile.json` when that variable is set. `--reset` starts again from zero. The website keeps its own profile in the browser; `--export FILE` writes a backup (`sparkquill.backup/1`) that the website's **Restore** button accepts, and `--import FILE` merges a backup from the website or from `--export` into your profile without losing anything earned on either side. Academy notes in a website backup stay on the website: the terminal has nowhere to keep them.

How XP is earned:

| Run | XP |
|---|---|
| Lab objective | 10 (entry), 15 (intermediate), 20 (advanced), 25 (expert) each |
| Lab cleared | half the objective XP again, plus 20 for no hints, 15 for no wrong commands, 25 for a timed lab in under half its time |
| Lab cleared before | 25% of the above |
| Quiz | 2 per correct answer, plus 10 for 100% on 5 or more questions |
| Academy lesson | 10 the first time it is marked done (on the website) |
| Speed run | 2 per command answered right (on the website) |

Ranks: Newbie (0), Script runner (100), Operator (300), Specialist (700), Engineer (1500), Architect (3000), Root (6000).

### `academy`: the Academy tracks and reference shelves

```
sparkquill academy [TRACK] [--json] [--root DIR]
```

Lists the Academy's tracks by school, with how many lessons each has written, then the reference shelves. Given a track id, it lists that track's lessons in order (outlines marked); given a shelf id such as `reference`, that shelf's pages by group. Lessons are read on the website; this is a quick look from the terminal. Problems in `academy/` print as warnings and the exit code is `1`. An unknown track or shelf raises `LessonValidationError`. Needs the repository or a site made with `init`.

```console
$ sparkquill academy
C# and .NET
  csharp-guide   9/31 written  The C# Guide: zero to hero
  sentinel       3/26 written  Sentinel: Security Log Analyzer
  …
Docs: 5 pages · C# and .NET reference: 49 pages (reference)
$ sparkquill academy sentinel
$ sparkquill academy reference --json
```

### `info`: what a deck contains

```
sparkquill info DECK [--json]
```

Counts by question type, difficulty and category, plus how many questions have exhibits and explanations, and what a mock exam of the deck looks like. `--json` prints the same as [`Deck.stats()`](#deck-question-choice) with `id` and `title` added.

### `new`: start a deck

```
sparkquill new ID [--title TITLE] [-o FILE] [--force]
```

Writes `decks/<id>.json` with one template question to replace. The id is turned into a slug (`"My Deck"` → `my-deck`).

### `import-csv` and `export-csv`: edit in a spreadsheet

```
sparkquill import-csv FILE [--title T] [--id ID] [--description D] [--tag T ...] [-o FILE] [--force]
sparkquill export-csv DECK [-o FILE] [--force]
```

Columns are listed in [CLI.md](CLI.md#csv-columns). Problems are reported by spreadsheet row (`row 3.answer`). Export needs choice ids `A`, `B`, `C`… in order.

### `share` and `import-link`: a deck or lab in a link

```
sparkquill share DECK_OR_LAB [--site URL]
sparkquill import-link LINK [-o FILE] [--force]
```

`share` takes a deck or lab file, or an id (decks are looked up first), and prints a link that holds all of it, answers included. Whoever opens it sees what is in it and can save it to their browser. `--site` is the address of the SparkQuill site that should open it (default: `https://ethicsyber.github.io/sparkquill/`). One that makes a link longer than 32,000 characters is refused: put its file on GitHub and share its address from the website instead.

`import-link` writes a deck to `decks/<id>.json` and a lab to `labs/<id>.json`, after the same checks as any file. Put the link in quotes. It never goes online, so a link to a file on GitHub (`#from=`) is refused with the address to download.

### `schema`: print the JSON Schema

```
sparkquill schema > deck.schema.json
```

Prints `schema/deck.schema.json` (the repository's copy, or the one shipped in the package).

---

## Library API

```python
import sparkquill
from sparkquill import load_deck, QuizSession, SparkQuillError
```

The names above are importable from `sparkquill` directly. Everything else lives in a submodule:

| Module | What it is for |
|---|---|
| `sparkquill` | The common names: models, loading, validation, the quiz engine, errors |
| `sparkquill.models` | `Deck`, `Question`, `Choice` (immutable) |
| `sparkquill.schema` | Validation, normalisation and format constants |
| `sparkquill.files` | Reading and writing deck files, folder checks |
| `sparkquill.engine` | `QuizSession`, `Outcome`, `Results` |
| `sparkquill.generate` | New subnetting, wildcard mask, number, routing and math questions |
| `sparkquill.mathkit` | Exact math: solving with steps, calculus, matrices, statistics, formulas and graphs |
| `sparkquill.labs` | Terminal Lab: validation, `LabSession` (the simulated shell), lab folders and the lab index |
| `sparkquill.labcode` | Code that takes several lines in a language console |
| `sparkquill.achievements` | What finishing tracks, labs, quizzes and exams unlocks |
| `sparkquill.exams` | Which questions and labs cover which topic of an exam |
| `sparkquill.speedrun` | The website's speed-run ladders: loading and checking them |
| `sparkquill.labfs` | The read-only files of a lab and the commands that answer from them |
| `sparkquill.labman` | Short manual pages for the commands in labs |
| `sparkquill.iosconf` | The running configuration of a Cisco lab |
| `sparkquill.matching` | How typed answers are compared |
| `sparkquill.csvio` | CSV import and export |
| `sparkquill.tags` | What a tag means: `describe_tag(tag)`, `sort_tags(tags)`, `has_tag(tags, wanted)`, `exam_names(tags)`, and the tables `AREAS`, `SYSTEMS` and `EXAMS` |
| `sparkquill.share` | Links that hold a whole deck or lab |
| `sparkquill.catalog` | The library index (`decks/index.json`) |
| `sparkquill.build` | Checking and building the website |
| `sparkquill.mdhtml` | The small, safe Markdown renderer behind the website's Python API page |
| `sparkquill.tui` | The terminal quiz and its neon console |
| `sparkquill.errors` | The exceptions toolkit |

Every example below runs as written from the repository root (the test suite runs them).

### Loading, validating and saving decks

| Function | Returns | Raises |
|---|---|---|
| `load_deck(path, *, check_filename=False)` | `Deck` | `DeckLoadError` (missing, bad JSON), `ImportExportError` (over 2 MB, not UTF-8), `LegacyFormatError` (another format), `DeckValidationError` (breaks the schema, or the file name doesn't match the id when `check_filename=True`) |
| `load_decks_dir(folder)` | `DirReport(decks, errors)` | nothing for bad decks: they are collected in `errors` |
| `save_deck(deck, path)` | the `Path` written | `StorageError` if the disk write fails |
| `validate_deck(raw, *, source="deck")` | the normalised deck as a `dict` | `DeckValidationError` with every issue |
| `check_deck(raw)` | `(dict or None, issues)` | never raises |
| `Deck.from_dict(raw, *, source="deck")` | `Deck` | `DeckValidationError` |

```python
from sparkquill import load_deck, load_decks_dir, check_deck

deck = load_deck("decks/oscp.json")
print(deck.title, len(deck))            # OffSec OSCP+ (PEN-200) 36

report = load_decks_dir("decks")
print(report.ok, len(report.decks))     # True 16
for path, err in report.errors:         # (path, SparkQuillError) for each bad file
    print(path, err)

deck_dict, issues = check_deck({"schema": "sparkquill.deck/1", "id": "x", "title": "X", "questions": []})
print(deck_dict, issues)                # None [{'path': 'questions', 'message': 'needs at least one question'}]
```

`validate_deck` and `Deck.from_dict` **normalise** as well as check: text is trimmed, tags are lowercased, empty optional fields are dropped, and fields that equal their default are left out. `save_deck` writes the canonical layout (`"$schema"` hint first, two-space indent, trailing newline), so a deck saved twice is byte-for-byte the same.

```python
import tempfile
from pathlib import Path
from sparkquill import Deck, save_deck, load_deck

deck = Deck.from_dict({
    "schema": "sparkquill.deck/1",
    "id": "linux-basics",
    "title": "Linux Basics",
    "tags": ["Linux", "CLI"],
    "questions": [
        {"id": "q1", "type": "multiple-choice", "prompt": "Which command prints the working directory?",
         "choices": [{"id": "A", "text": "pwd"}, {"id": "B", "text": "cwd"}, {"id": "C", "text": "dir"}],
         "answer": "A", "difficulty": "entry"},
        {"id": "q2", "type": "command", "prompt": "List every file, including hidden ones, in long format.",
         "shell": "$", "accept": ["ls -la", "ls -al"], "language": "bash",
         "explanation": "-l is the long format; -a includes dotfiles."},
    ],
})
print(deck.tags)                          # ('linux', 'cli')

with tempfile.TemporaryDirectory() as tmp:
    path = save_deck(deck, Path(tmp) / "linux-basics.json")
    assert load_deck(path, check_filename=True) == deck
```

### Generating questions

| Function | Returns | Raises |
|---|---|---|
| `generate_deck(topic, count=20, *, difficulty, category, style="mixed", seed)` | `Deck` of new questions | `InvalidArgumentError` (unknown topic or setting), `QuizStateError` (nothing matches the settings) |
| `generate_questions(topic, count=20, ...)` | the same questions as a list of dicts | the same |
| `build_question(id)` | the question with this id as a `dict` | `InvalidArgumentError` for an unknown id |

`sparkquill.generate.TOPICS` and `KINDS` list what can be asked. The id of a generated question holds everything it is made from, so the same id is always the same question, here and on the website.

```python
from sparkquill import build_question, generate_deck

deck = generate_deck("subnetting", 5, difficulty="intermediate", style="typed", seed=1)
print(len(deck), deck.questions[0].prompt)

question = build_question("network-t-0000abcd")
print(question["prompt"], question["accept"][0])   # What is the network address of 10.219.139.9/29? 10.219.139.8
```

### Math (`sparkquill.mathkit`)

Numbers are exact fractions and roots, so `1/3 + 1/6` is `1/2` and not `0.49999…`. The website has the same code in JavaScript, and both give the same answers. [MATH.md](MATH.md) explains formulas, math answers and graphs.

| Name | Meaning |
|---|---|
| `run(line)` | Works out one line, like `sparkquill math`. A line can define functions first: `f(x) = 2x + 1, f(3)`. Returns a `Result` with `text`, `tex`, `decimal`, `steps`, `note` and `table`, and `to_dict()` for all of it |
| `expr(text)` | An `Expr` to calculate with: `+`, `-`, `*`, `/`, `**` and comparing with `same_value(a, b)` |
| `check_answer(typed, accepted, form="any", tolerance=0)` | `"right"`, `"form"` or `"wrong"` |
| `FORMS`, `TOOLS` | The five forms, and every tool with its `name`, `call`, `topic`, `about` and `example` |
| `to_mathml(tex, display=False)`, `to_plain(tex)` | A formula for a web page, or as plain text |
| `sparkquill.mathkit.graph.parse_graph(text)` | A graph as data. `GraphError` lists every line with a mistake |

```python
from sparkquill.errors import MathError
from sparkquill.mathkit import check_answer, expr, run, same_value, to_plain

answer = run("x^2 - 5x + 6 = 0")
print(answer.text)                                  # x = 2 or x = 3
for step in answer.to_dict()["steps"]:
    print("-", step["say"])

print(run("diff(x^2 * sin(x))").text)               # x^2*cos(x) + 2x*sin(x)
print(run("sqrt(8)").text, run("sqrt(8)").decimal)  # 2sqrt(2) 2.828427125
print(expr("1/3") + expr("1/6"))                    # 1/2
print(same_value(expr("(x + 1)^2"), expr("x^2 + 2x + 1")))   # True
print(check_answer("2/4", "1/2"), check_answer("2/4", "1/2", "simplest"))   # right form
print(to_plain(r"\frac{1}{2} x^2"))                 # 1/2x²

try:
    run("1/0")
except MathError as err:
    print(err)                                      # [SQ_MATH_DOMAIN] You can't divide by zero.
```

### `Deck`, `Question`, `Choice`

Frozen dataclasses: they can't be changed after creation, compare by value, and are safe to share. Build them with `Deck.from_dict` (which validates) rather than by hand.

**`Deck`** `(id, title, questions, description="", tags=(), exam=None)`. `exam` is an `Exam(questions, domains, minutes=None)` when the deck describes a real one; `domains` holds `(category, percent)` pairs.

| Member | Meaning |
|---|---|
| `len(deck)`, `for q in deck` | Number of questions; iterate over them |
| `deck.question(id)` | The `Question` with that id (`KeyError` if none) |
| `deck.categories` | Sorted category names in use |
| `deck.difficulties` | Difficulty tiers in use, easiest first |
| `deck.stats()` | `{"questions", "types", "difficulties", "categories", "with_exhibit", "with_picture", "with_explanation", "with_lesson", "timed"}` |
| `deck.to_dict()` | Plain dict in the deck format (no `$schema` hint) |
| `Deck.from_dict(raw, source=…)` | Validate and build |

**`Question`**

| Field | Meaning |
|---|---|
| `id`, `type`, `prompt` | Always set. `type` is `multiple-choice`, `true-false`, `multi-select`, `ordering`, `matching` or `command` |
| `choices`, `answer` | Tuples of `Choice` and of choice ids. Empty for `command` questions. `answer` is in the right order for `ordering` and empty for `matching` |
| `decoys`, `options` | Matching questions: the extra options, and every option in the order it is shown |
| `code`, `category`, `difficulty`, `explanation`, `lesson` | `""` when not set. `lesson` is the briefing shown before the question |
| `image`, `image_alt` | The picture's file name in `decks/images`, and the same picture in words |
| `graph`, `graph_alt` | The lines of a graph, and what it shows in words (`""` when not set) |
| `form`, `tolerance` | With `match` set to `"math"`: how the answer has to be written, and how far off a number may be |
| `time_limit` | Seconds allowed (5-900), or `None` for an untimed question |
| `shell`, `accept`, `match`, `case_sensitive`, `language` | Typed-answer fields. `match` defaults to `"command"`; `case_sensitive` is `None` for "the match mode's default" |
| `multiline`, `example` | Typed answers: whether the answer takes several lines, and the readable answer of a `regex` question (`""` when not set) |
| `is_command`, `is_math`, `is_multi`, `is_ordering`, `is_matching` | Type checks |
| `right_text` | The right answer as one line of text, for any type |
| `pairs_text(pairs)` | A `{choice id: option}` answer as one line of text |
| `correct_choices` | The `Choice` objects in `answer` |
| `choice(id)` | One `Choice` (`KeyError` if none) |
| `is_correct(picked)` | Choice id(s) for choice questions (in order for `ordering`), `{choice id: option}` for `matching`, typed text for `command` |
| `to_dict()` | Plain dict in canonical key order |

**`Choice`** `(id, text, pair="")`: `pair` is what a choice of a matching question goes with.

```python
from sparkquill import load_deck

deck = load_deck("decks/oscp.json")
print(deck.stats()["types"])   # {'multiple-choice': 22, 'multi-select': 4, 'true-false': 4, 'command': 6}

q = deck.question("q31")
print(q.type, q.match)                       # command regex
print(q.is_correct("nmap -p- 10.11.1.5"))    # True
print(q.is_correct("nmap 10.11.1.5"))        # False
```

### Format constants (`sparkquill.schema`)

| Name | Value |
|---|---|
| `DECK_SCHEMA` | `"sparkquill.deck/1"` |
| `QUESTION_TYPES` | `("multiple-choice", "true-false", "multi-select", "ordering", "matching", "command")` |
| `DIFFICULTIES` | `("entry", "intermediate", "advanced", "expert")` |
| `LANGUAGES` | Values allowed in `language` (`cisco-ios`, `bash`, `powershell`, `python`, `csharp`, `javascript`, `html`, `css`, `sql`, `kql`, `text`) |
| `LIMITS` | Read-only mapping of every length and count limit, e.g. `LIMITS["maxQuestions"]` is 1000 |
| `slugify(text)` | `"CCNA: Routing"` → `"ccna-routing"` |
| `check_question(raw, path)` / `validate_question(raw, path)` | Check one question; the second raises `QuestionValidationError` |
| `js_length(text)` | Length in UTF-16 units, the way the browser counts (used for every limit) |

### Typed answers (`sparkquill.matching`)

The rules that decide whether a typed answer is accepted. The web app uses an exact JavaScript copy. The match modes are explained in [SCHEMA.md](SCHEMA.md#typed-answers-type-command).

| Name | Meaning |
|---|---|
| `is_match(typed, accept, mode="command", case_sensitive=None, *, multiline=False, language="")` | `True` if `typed` matches any answer in `accept`. `multiline=True` compares [line by line](SCHEMA.md#typed-answers-type-command), and `language="python"` then compares the blocks of the code. Blank input and input over `MAX_INPUT` (1000) characters never match. An unknown mode raises `InvalidArgumentError` |
| `MATCH_MODES`, `QUESTION_MODES` | `("command", "abbrev", "code", "exact", "regex")`, and the same with `"math"`, which only questions have |
| `judge(typed, accept, form="any", tolerance=0)` | A math answer: `"right"`, `"form"` (equal, but not written as asked) or `"wrong"`. Raises `MathError` when it can't be read |
| `is_math_match(typed, accept, form="any", tolerance=0)` | Whether `judge` says `"right"`. `False` for text that can't be read |
| `CASE_SENSITIVE_DEFAULT` | Per mode: `code` and `exact` are case-sensitive, the others are not |
| `regex_problem(pattern)` | Why a pattern can't be used (invalid, or Python-only syntax), or `None` |
| `trim`, `squash`, `code_key` | The normalisers behind the modes |

```python
from sparkquill.matching import is_match, regex_problem

print(is_match("sh ip int br", ["show ip interface brief"], "abbrev"))   # True
print(is_match("print( 'hi' )", ["print('hi')"], "code"))                # True
print(is_match("Print('hi')", ["print('hi')"], "code"))                  # False: case matters in code
print(is_match("Print('hi')", ["print('hi')"], "code", case_sensitive=False))  # True
print(regex_problem("(?P<port>\\d+)"))   # uses Python-only regex syntax
```

### Running a quiz (`QuizSession`)

A quiz is a small state machine: `current()` → `answer()` → `next()` → … → `results()`. Using it out of order raises `QuizStateError`.

**`QuizSession.create(deck, *, shuffle_questions=True, shuffle_choices=True, limit=None, difficulty=None, category=None, question_ids=None, seed=None, timed=True, lessons=True, exam_minutes=None, mock=False)`**

`timed=False` ignores every question's `timeLimit` and `lessons=False` tells players to skip briefings. Filters are combined. `limit` must be a positive integer and `difficulty` one of the four tiers (`InvalidArgumentError` otherwise). If nothing matches, it raises `QuizStateError` with code `SQ_QUIZ_EMPTY`. True/false choices are never shuffled. Give a `seed` for a repeatable run. `exam_minutes` (1 to 600, `InvalidArgumentError` otherwise) makes the run an exam: its clock starts at once and never pauses, and question timers and lessons are off. The session doesn't stop by itself: compare `exam_ends_at` with `time.time()` and call `finish()`. `sparkquill.engine.exam_pace(count)` gives the usual minutes for a number of questions.

`mock=True` makes the run a mock of the deck's real exam and picks the questions itself, so it refuses `limit`, `difficulty`, `category` and `question_ids`, and also a deck without `exam` (`InvalidArgumentError`). `sparkquill.engine.mock_plan(deck)` shows what it will be: a `MockPlan(questions, minutes, shares)`, or `None` without `exam`.

```python
from sparkquill import load_deck, QuizSession
from sparkquill.engine import mock_plan

deck = load_deck("decks/security-plus.json")
plan = mock_plan(deck)
print(plan.shares["Security Operations"], "of", plan.questions)
session = QuizSession.create(deck, mock=True)
print(session.total == plan.questions, session.exam_minutes == plan.minutes)   # True True
```

| Member | Meaning |
|---|---|
| `current()` | `(number, question, choices in display order)`; `number` starts at 1 and choices are `()` for typed questions |
| `answer(picked, *, elapsed=None)` | A choice id, a list of ids (multi-select, or every id in order for ordering), a dict `{choice id: option}` (matching), or the typed text. Returns an `Outcome`. Raises `QuizStateError` (`SQ_QUIZ_ANSWER_INVALID`) for no choice, an unknown id, several ids on a single-answer question, a choice left out of an order or a match, or blank/too-long typed text; nothing is recorded. The same goes for a math answer that can't be read, and outside an exam for one that is equal to the right answer but not in the `form` asked for. `elapsed` is the seconds taken: on a timed question a late answer is recorded but wrong (`Outcome.timed_out`). A negative `elapsed` raises `InvalidArgumentError` |
| `timeout()` | The clock ran out before an answer: records the current question as timed out (wrong) and returns its `Outcome` |
| `time_limit(question)` | Seconds allowed in this run, or `None` (untimed question, or timers off) |
| `finish()` | End the run now. Questions without an answer count as wrong and are listed in `Results.unanswered` |
| `exam_minutes`, `exam_ends_at` | The exam's length and when its clock runs out (seconds since 1970), both `None` for a practice run |
| `timed`, `lessons` | The run's settings |
| `next()` | Move on. Returns `False` after the last question |
| `results()` | A `Results` once complete |
| `total`, `index`, `score` | Questions in the run, position (0-based), correct so far |
| `is_answered`, `is_complete` | State checks |
| `to_dict()` | JSON-safe saved state (deep copy) |
| `QuizSession.restore(deck, saved)` | Resume from `to_dict()` output. Raises `QuizStateError` if the deck changed or the data is damaged |

**`Outcome`** `(correct, picked, answer, explanation, timed_out)`: `answer` holds the correct choice ids, the pairs in the order of `choices` for a matching question, or the accepted answers for a typed question.

**`Results`** `(deck_id, deck_title, score, total, by_category, by_difficulty, missed, timed_out, unanswered)` and `percent`. `by_category` and `by_difficulty` map names to `{"correct", "total"}`. `missed` is a list of `(question, chosen choices, typed text)`; `timed_out` lists the ids of questions whose time ran out and `unanswered` those an exam ended without (both are in `missed` too).

```python
from sparkquill import load_deck, QuizSession

deck = load_deck("decks/sysrecon-linux.json")
session = QuizSession.create(deck, shuffle_questions=False, question_ids=["uptime", "who"])
_, q, _ = session.current()
print(q.lesson[:8], session.time_limit(q))          # `uptime` 20
print(session.answer("uptime", elapsed=31).timed_out)  # True: right command, too slow
session.next()
print(session.timeout().correct)                     # False: the clock ran out
session.next()
print(session.results().timed_out)                   # ['uptime', 'who']
```

```python
import json
from sparkquill import load_deck, QuizSession

deck = load_deck("decks/python.json")
session = QuizSession.create(deck, limit=5, seed=42)

while not session.is_complete:
    number, question, choices = session.current()
    if question.is_command:
        outcome = session.answer(question.accept[0])        # type the first accepted answer
    elif question.is_matching:
        outcome = session.answer({c.id: c.pair for c in question.choices})
    else:
        outcome = session.answer(list(question.answer))               # one id, several, or all of them in order
    assert outcome.correct
    if number == 2:
        saved = json.dumps(session.to_dict())               # e.g. store it to resume later
    session.next()

results = session.results()
print(f"{results.score}/{results.total} = {results.percent}%")   # 5/5 = 100%

resumed = QuizSession.restore(deck, json.loads(saved))
print(resumed.index, resumed.is_answered)                         # 1 True
```

### CSV (`sparkquill.csvio`)

| Function | Meaning |
|---|---|
| `deck_from_csv(path, *, title=None, deck_id=None, description="", tags=())` | Read a CSV file into a `Deck`. The title defaults to the file name |
| `deck_from_csv_text(text, *, title, deck_id, description="", tags=(), source="CSV")` | The same from a string |
| `deck_to_csv_text(deck)` | A deck as CSV text |
| `save_csv(deck, path)` | Write it atomically |
| `COLUMNS` | Every allowed column, in export order |

Wrong columns raise `ImportExportError`. Invalid rows raise `DeckValidationError` whose issue paths name the spreadsheet row (`row 3.answer`).

```python
from sparkquill.csvio import deck_from_csv_text, deck_to_csv_text

text = """prompt,choice_a,choice_b,choice_c,answer,accept,shell
Default port for SSH?,21,22,23,B,,
Show the routing table,,,,,"show ip route
sh ip ro",R1#
"""
deck = deck_from_csv_text(text, title="From a sheet", deck_id="from-a-sheet")
print([q.type for q in deck])        # ['multiple-choice', 'command']
print(deck_to_csv_text(deck).splitlines()[0][:40])   # id,type,prompt,code,choice_a,choice_b,ch
```

### Links (`sparkquill.share`)

| Name | Meaning |
|---|---|
| `share_link(item, site=DEFAULT_SITE)` | A link that holds a whole `Deck`, or a whole lab (the dict from `load_lab`) |
| `read_link(link)` | What a link holds, validated: a `Deck`, or a lab as a dict |
| `pack_deck(deck)`, `unpack_deck(token)` | The part after `#deck=`, on its own |
| `pack_lab(lab)`, `unpack_lab(token)` | The part after `#lab=`, on its own |
| `MAX_LINK` | 32,000, the most characters a link may have |

A link that is damaged, cut off, too long or not a share link raises `ShareError` (`SQ_SHARE_LINK`). A deck that breaks the format raises `DeckValidationError` and a lab `LabValidationError`, like a file.

```python
from sparkquill import load_deck
from sparkquill.share import read_link, share_link

deck = load_deck("decks/osi-model.json")
link = share_link(deck)
print(link.split("#")[0])            # https://ethicsyber.github.io/sparkquill/shared.html
print(read_link(link) == deck)       # True
```

### File helpers (`sparkquill.files`)

| Name | Meaning |
|---|---|
| `read_json(path)` | Read JSON with SparkQuill errors (missing, too big, not UTF-8, bad JSON with line and column) |
| `parse_json(text, *, name="input")` | The same for a string |
| `ensure_deck_format(raw, name)` | Raise `LegacyFormatError` unless `raw` claims to be a `sparkquill.deck/1` deck |
| `dumps_deck(deck)` | Canonical JSON text for a `Deck` or a deck dict |
| `write_text_atomic(path, text)` | Write through a temporary file and rename, so readers never see half a file |
| `MAX_FILE_BYTES` | 2 MB, the largest file SparkQuill reads |

### Website build (`sparkquill.build`)

| Name | Meaning |
|---|---|
| `Project(root)` | Paths of a repository or a site made with `init`: `root`, `web`, `decks`, `schema`, `labs`, `lab_schema`, `docs`, `python_docs` (`docs/PYTHON.md`), `academy` |
| `Project.find(start=".")` | Walk up from `start` to the folder holding `web/` and `decks/`; `BuildError` if there is none |
| `site_setting(project, script, name)` | The text of `export const <name>` in a script of the site, such as `SITE_NAME` in `core/site.js`, or `None` |
| `check_project(project)` | `(problems, decks)`: a list of problem strings (decks, labs, the Academy and the web app), empty when all is well. Writes nothing |
| `check_academy(project, decks, labs)` | `(problems, AcademyBuild(academy, pages))` for `academy/`: the loaded Academy and every generated page as `{site path: html}` |
| `RUNNER_CSP` | The one Content Security Policy allowed to contain `'unsafe-inline'`, and only on `runner.html`, the sandboxed page that runs lesson examples |
| `check_labs(project)` | `(problems, labs)` for `labs/` alone. A missing `labs/` folder means no labs |
| `build(project, out=None)` | Check, then write the site, including `labs/` and `labs/index.json`, the Academy pages and `academy/index.json`, fill `api.html` from `docs/PYTHON.md`, the pages in `docs/`, and the track cards in `academy.html`. Returns `BuildReport(out, decks, questions, files, problems, labs, lessons)`. Raises `BuildError` with `details["problems"]` |
| `check_docs(project)` | `(problems, pages, pictures)` for the guides and references in `docs/`, by their path in the site. Without `web/docs.html` there are none |
| `render_api_page(template, markdown, map_link=None)` | Fill the `<!-- sparkquill:api-toc -->` and `<!-- sparkquill:api-body -->` blocks of `web/api.html` with a contents list (`##` and `###` headings) and the rendered Markdown. `check_project` reports an `api.html` without both blocks |

```python
from sparkquill.build import Project, check_project

problems, decks = check_project(Project.find("."))
print(problems, len(decks))     # [] 20
```

### New sites (`sparkquill.starter`)

| Name | Meaning |
|---|---|
| `create_site(folder, *, name=None, repository=None, data=None)` | What `sparkquill init` does. `data` says whether to start with SparkQuill's content (default: when it is installed). Returns `NewSite(folder, name, data, package)`. Raises `InvalidArgumentError` for a bad name or repository, or for `data=True` without the content, `BuildError` when the folder is not empty, and `StorageError` when it can't be written. A failure leaves nothing behind |
| `has_content()`, `package_name()` | Whether SparkQuill's content is installed, and the package this copy came from: `"sparkquill"` or `"sparkquill-core"` |
| `installed_twice()` | Whether both packages are installed |
| `CONTENT`, `WEB_CONTENT` | What counts as content: folders of the repository, and parts of `web/` |

### Docs pages (`sparkquill.mdhtml`)

The website's [Python API page](https://ethicsyber.github.io/sparkquill/api.html) is this file, rendered at build time, and so are the pages behind its [Docs page](https://ethicsyber.github.io/sparkquill/docs.html): the names in `sparkquill.docpages.PAGES`, with their pictures from `docs/pictures/`. The renderer handles only what the docs use (headings, paragraphs, fenced code, pipe tables, lists, quotes, rules, inline code, bold, italics and links) and escapes everything: raw HTML in the Markdown shows as text, and only `https:`, `http:`, `mailto:` and `#anchor` links survive. Relative links such as `SCHEMA.md#terminal-labs` point at the file on GitHub, or at its page when the site has one.

| Name | Meaning |
|---|---|
| `render_markdown(text, *, link_base=DOCS_BASE, skip_title=True, extended=False, resolve_link=None, map_link=None, picture_size=None)` | `Rendered(html, headings, title, problems, plain)`. With `skip_title` the first `#` heading becomes `title` and is left out of `html`. `extended=True` adds the Academy syntax: callouts (`> [!TIP]`), reveal blocks (`:::hint` … `:::`), nested and task lists, highlighted code blocks with a Copy button, and `js run` / `html run` blocks. `resolve_link` maps root links such as `/tracks/x/y` to an href, or returns `None` to report the link in `problems`. `map_link` may give any link another address. `picture_size` gets the address of a picture on a line of its own and returns `(width, height)`, or `None` when it's missing; without it pictures are off. Raises `InvalidArgumentError` for anything but a `str` |
| `CALLOUTS`, `REVEALS` | The callout kinds and reveal kinds `extended` mode accepts, with their titles |
| `Heading(level, id, text)` | One heading. `id` follows GitHub's anchor rule, with `-1`, `-2` … for repeats |
| `slugify(text)` | GitHub's anchor for a heading: lower case, punctuation dropped, spaces to hyphens |
| `DOCS_BASE` | Where relative links point: the repository's `docs/` folder on GitHub |

```python
from sparkquill.mdhtml import render_markdown, slugify

doc = render_markdown("# Notes\n\n## `run(line)`: type a line\n\nSee [SCHEMA.md](SCHEMA.md). <b>x</b>")
print(doc.title, [h.id for h in doc.headings])   # Notes ['runline-type-a-line']
print("&lt;b&gt;" in doc.html)                     # True
print(slugify("Typed answers (`sparkquill.matching`)"))   # typed-answers-sparkquillmatching
```

### Academy (`sparkquill.academy`)

The Academy is Markdown in `academy/`: `docs/`, `tracks/<track>/` (a `_track.md` plus `NN-<slug>.md` lessons), and reference shelves: `reference/` (C# and .NET) and any `<lang>-reference/` folder, each with a `_shelf.md` plus `NN-<slug>.md` pages. Each file starts with front matter. Only known keys are accepted, anything else in the folder is an error, and `decks:` / `labs:` must name decks and labs that exist. How to write lessons: `academy/docs/04-adding-content.md`.

| Name | Meaning |
|---|---|
| `load_academy(folder, *, deck_ids=None, lab_ids=None)` | `AcademyReport(academy, errors)`. Collects every problem as `(path, LessonValidationError)`; `report.problems` gives them as text |
| `Academy(tracks, docs, shelves)` | `pages()` yields every page; `section(name)` gives one track's, shelf's or the docs' pages; `shelf(id)` gives a `Shelf`; `reference` is the C# shelf's pages |
| `Shelf` | `id`, `title`, `summary`, `order`, `intro` (Markdown), `pages` |
| `Track` | `id`, `title`, `summary`, `school`, `project`, `order`, `decks`, `labs`, `intro` (Markdown), `lessons`, `written` |
| `AcademyPage` | `section`, `slug`, `number`, `title`, `summary`, `group`, `outline`, `decks`, `labs`, `body`, plus `key` (`<section>/<slug>`, used for progress and notes) and `path` (where it is published) |
| `parse_front_matter(text, *, source="page")` | `(meta, body)`. Raises `LessonValidationError` when the front matter is missing or broken |
| `FRONT_MATTER_KEYS` | The keys allowed for a `track`, a `shelf` (`_shelf.md`), a `lesson` and a `page` (docs and reference pages) |
| `render_site_pages(academy, template, *, deck_titles, lab_titles)` | `({site path: html}, problems)`: every lesson page and section index. `template` is `web/academy.html`, which supplies the header, footer and CSP |
| `render_academy_home(academy)` | The track cards `build` puts into `academy.html` |
| `build_academy_catalog(academy)` | The `sparkquill.academy/1` index (`academy/index.json`) the website reads for progress, notes and search |

```python
from sparkquill.academy import load_academy

report = load_academy("academy")
print(report.problems)                               # []
sentinel = next(t for t in report.academy.tracks if t.id == "sentinel")
print(sentinel.school, sentinel.lessons[0].key)      # C# and .NET sentinel/s00-the-business-case
print(report.academy.shelves[0].title)               # C# and .NET reference
```

### Terminal UI (`sparkquill.tui`)

`play(deck, session, *, console=None, read=input)` runs a quiz in the terminal and returns the percentage scored, or `-1` if the player quit. Pass your own `read` function to drive it from a script, and a `Console(out, colour=…, width=…)` to send output elsewhere. `Console` has `line`, `wrap`, `rule`, `exhibit` and `paint`, using the site's colours (`cyan`, `magenta`, `lime`, `amber`, `red`, `muted`, `bold`).

```python
import io
from sparkquill import load_deck, QuizSession
from sparkquill.tui import Console, play

deck = load_deck("decks/computing-trivia.json")
session = QuizSession.create(deck, limit=2, seed=1)
answers = iter(["1", "2"])
out = io.StringIO()
score = play(deck, session, console=Console(out, colour=False, width=72), read=lambda prompt: next(answers))
print(score in (0, 50, 100), "RUN COMPLETE" in out.getvalue())   # True True
```

`run_lab(session, *, console=None, read=None, clock=time.monotonic)` plays a Terminal Lab (see below) and returns `session.results()` plus `"seconds"`. `read` defaults to `input`; `clock` can be replaced to test time limits.

### Terminal Lab (`sparkquill.labs`)

A lab is a scenario in a simulated shell: a briefing (the lesson), objectives, and what its commands print: outputs written in the lab, or answers worked out from its `files`. The format is `sparkquill.lab/1`, described in [SCHEMA.md](SCHEMA.md#terminal-labs). Nothing is ever executed.

| Name | Meaning |
|---|---|
| `check_lab(raw)` / `validate_lab(raw, source=…)` | Like `check_deck` / `validate_deck`: `(lab or None, issues)`, or the normalised lab dict. `validate_lab` raises `LabValidationError` (`SQ_LAB_INVALID`) with every issue |
| `load_lab(path)` | Read and validate one file; it must be named `<id>.json` |
| `load_labs_dir(folder)` | `LabFolderReport(labs, errors)`: `(path, lab)` pairs and `(path, error)` pairs. Only `<id>.json` and `README.md` are allowed |
| `build_lab_catalog(labs, guides=None)` | The `sparkquill.labs/1` index the website reads, ordered by platform, shell and difficulty. `guides` adds the study guides of each lab, as `sparkquill.academy.lab_guides(academy)` makes them |
| `LAB_SCHEMA`, `LAB_LIMITS`, `PLATFORMS`, `SHELLS`, `CODE_SHELLS`, `COMMON_COMMANDS` | Format constants. `CODE_SHELLS` are the language consoles (`python`, `csharp`, `rust`, `javascript`, `go`), whose platform is `any`. The `cisco` platform has one shell, `ios` |
| `is_code_lab(lab)` | True for a language-console lab |
| `prompt(lab, cwd)`, `not_found(shell, word, *, mode="", pad=0)` | The prompt and the "command not found" text each shell shows. For `ios`, `mode` is the IOS mode and `pad` the prompt width, so the `^` marker of `% Invalid input` lines up |
| `ios_navigate(mode, typed)` | The Cisco IOS mode changes every `ios` lab gets for free (`enable`, `disable`, `conf t`, `end`, `exit` and the sub-mode commands). Returns the new mode, `"exit"` to leave, or `None` |
| `IOS_SUBMODES` | `(pattern, mode)` pairs: `interface g0/1` → `(config-if)#`, `router ospf 1` → `(config-router)#`, `line vty 0 4` → `(config-line)#` and so on. The web app uses the same patterns |

**Cisco IOS labs** keep the mode in `cwd` (`>`, `#`, `(config)#`, `(config-if)#` …) and the prompt is the host name plus the mode (`R1(config-if)#`). As on a real router, a global command typed in a sub-mode runs in `(config)#`, `do show …` runs an EXEC command without leaving configuration mode, `hostname NAME` renames the prompt, and words can be shortened when the lab uses the `abbrev` match mode.

**`LabSession.create(lab, *, timed=True)`** starts a run (`timed=False` ignores `timeLimit`).

| Member | Meaning |
|---|---|
| `run(line)` | Type one line. Returns a `Reply(kind, output, completed, clear, finished)`. `kind` is `empty`, `objective`, `command`, `builtin`, `partial` (a known command with options the lab has no output for), `unknown` or `exit`. Raises `LabStateError` once time is up |
| `complete(line)` | What Tab does: `(line, choices)`. The line comes back longer when there is one way to go on; several ways are listed in `choices`. Objectives are never used, and language consoles have no completion |
| `needs_more(text)`, `continuation` | True while the typed code is not finished (a Python block, an open bracket), and the prompt to show for its next line (`"... "`). Join the lines with `\n` and pass them to `run` |
| `fs` | The lab's files, a `labfs.LabFS`, or `None` |
| `config` | The running configuration of a Cisco lab, an `iosconf.IosConfig`, or `None` |
| `hint()` | The next objective's hint (counted in `results()`) |
| `expire()` | The countdown hit zero |
| `prompt`, `cwd`, `done`, `total`, `time_limit` | Current prompt and folder, completed objective ids, objective count, seconds allowed |
| `is_complete`, `is_over` | All objectives done; done or out of time |
| `objectives()`, `next_objective()` | `(objective, done)` pairs; the first one not done |
| `results()` | `{labId, title, done, total, complete, timed, timedOut, hints, misses, commands, startedAt, finishedAt}`. `misses` counts lines the lab did not recognise |
| `to_dict()` / `LabSession.restore(lab, saved)` | Save and resume. `restore` raises `LabStateError` if the lab changed |

```python
from sparkquill import load_lab, LabSession

lab = load_lab("labs/linux-incident-triage.json")
session = LabSession.create(lab, timed=False)
print(session.prompt)                       # analyst@web01:~$
reply = session.run("uptime")
print(reply.kind, reply.completed)          # objective ['load']
print(session.run("ss -tulpn").output.splitlines()[-1].split()[4])   # 0.0.0.0:4444
print(session.run("nmap").output)           # bash: nmap: command not found
print(session.run("df").kind)               # partial
print(f"{len(session.done)}/{session.total}")  # 2/7

ios = LabSession.create(load_lab("labs/cisco-ios-basics.json"), timed=False)
for line in ("en", "conf t", "hostname R1", "int g0/0/0"):
    ios.run(line)
print(ios.prompt)                           # R1(config-if)#
print(ios.run("do sh ip int br").kind)      # objective
print(ios.run("end").kind, ios.prompt)      # command R1#
```

**Code on several lines.** In a language console, ask `session.needs_more(text)` after each line and call `run` once it is false:

```python
from sparkquill import load_lab, LabSession

code = LabSession.create(load_lab("labs/python-functions.json"), timed=False)
lines = ["def double(n):"]
print(code.needs_more("\n".join(lines)), repr(code.continuation))   # True '... '
```

`labcode.needs_more(shell, text)` is the rule behind it, `labcode.indent_problem(text)` finds a Python line with the wrong indentation, `labcode.same_block(typed, answer)` compares two blocks of Python however far each is indented, `labcode.plain_code(shell, text)` drops what makes no difference in JavaScript and Go (such as a last semicolon), and `labcode.CONTINUATION` has the prompt of each shell.

**Cisco configurations.** A Cisco lab with `config` keeps a [running configuration](SCHEMA.md#the-configuration-of-a-cisco-lab). `iosconf.IosConfig(text)` works on its own too:

```python
from sparkquill.iosconf import IosConfig

config = IosConfig("interface GigabitEthernet0/0\n shutdown")
opened, heads, is_global = config.apply("int g0/0", [])      # opens the section
config.apply("ip add 192.0.2.1 255.255.255.0", heads)
print(config.show("sh run | include address"))              #  ip address 192.0.2.1 255.255.255.0
```

`apply(typed, heads)` returns `None` for a line IOS would refuse. `text()` is the whole configuration, and `show(typed)` answers `show running-config` and its forms. `understand(kind, line)` reads one line, `section_heads(line)` names the sections it opens, and `check_config(raw, add)` validates a lab's `config`. `GRAMMAR` lists every command, by section.

**Files and manual pages.** A lab with `files` answers `ls`, `cd`, `cat`, `grep` and similar commands from them ([what is simulated](SCHEMA.md#files-in-a-lab)). `labfs.LabFS` is that disk: `run(typed, cwd)` returns `(output, folder)`, or `None` for a line it doesn't simulate, and `failed` says whether the last line found nothing. `labfs.check_files(raw, shell, add)` validates the list, and `FS_SHELLS`, `FS_LIMITS` and `FILE_KEYS` are its constants. `labman.manual(shell, name)` returns a manual page or `None`, and `labman.asked_manual(shell, typed)` the command a line such as `man ls` or `dir /?` asks about.

```python
from sparkquill import load_lab, LabSession
from sparkquill.labman import manual

files = LabSession.create(load_lab("labs/bash-basics.json"))
print(files.complete("cat no"))                    # ('cat notes.txt ', [])
files.run("cd /var/log")
print(files.run("ls *.log | wc -l").output)        # 3
print(files.run("cat notes.txt").output)           # cat: notes.txt: No such file or directory
print(manual("bash", "wc").splitlines()[0])
```

### XP, ranks and badges (`sparkquill.gamify`)

Pure functions over a profile dict; the website's `gamify.js` scores exactly the same way (shared fixtures). `today` is the player's local date as `YYYY-MM-DD`.

| Name | Meaning |
|---|---|
| `new_profile()`, `normalise_profile(raw)` | An empty profile; a stored one cleaned (anything damaged falls back to empty) |
| `record_lab(profile, lab, results, seconds, today)` | Add a lab run. Returns `(new_profile, award)` |
| `record_quiz(profile, correct, total, today)` | Add a finished quiz. Returns `(new_profile, award)` |
| `record_lesson(profile, key, today)` | Mark an Academy lesson done (`key` is `<section>/<slug>`). 10 XP the first time, a 0 XP replay after. Raises `InvalidArgumentError` for a bad key |
| `record_topics(profile, levels)` | Keep the levels reached in exam topics, as `{"ccna/1.1": 2}`: 1 covered, 2 understood, 3 mastered. A level never goes down and earns its XP once (25, 50 and 100). `award["topics"]` holds what is new. Raises `InvalidArgumentError` for a bad key or level |
| `record_speedrun(profile, solved, clean, today)` | Add a speed run: `solved` commands answered right; `clean` is a whole ladder on the clock with no life lost. Returns `(new_profile, award)` |
| `streak_days(profile, today)` | The running streak as of `today`: 0 once a whole day has gone by without studying |
| `lab_xp(lab, results, seconds=None, *, replay=False)`, `quiz_xp(correct, total)`, `beat_the_clock(lab, results, seconds)` | The scoring on its own |
| `rank(xp)` | `{level, name, floor, next, progress}` |
| `record_achievements(profile, earned, today)` | Unlock achievements, given as `{"kql-hunting/spray-spotter": 15}` (key and XP). Each pays once, and the profile keeps the day. `award["achievements"]` lists the new ones. Raises `InvalidArgumentError` for a bad key or XP |
| `RANKS`, `BADGES`, `badge_info(id)` | The rank table and `(id, name, how to earn it)` badges |
| `profile_path()`, `load_profile(path=None)`, `save_profile(profile, path=None)` | The terminal's profile file |
| `merge_profiles(current, incoming)` | Combine two profiles without losing anything: the larger XP, quiz count and best streak, every cleared lab, shell, platform, badge and lesson, the higher level of each exam topic, every achievement with its earlier day, and the running streak from the more recent one |
| `export_backup(profile, exported_at=None)`, `check_backup(raw)` | A `sparkquill.backup/1` file (the website's backup format) for a profile; the profile in one, or `ImportExportError` listing every problem. The website's file also has Academy notes and a `saved` part with its other study data, which are left alone |

An `award` is `{xp, parts, replay, badges, rank, rankUp, streak}`: `parts` lists `{label, xp}`, `badges` the ones just unlocked.

```python
from sparkquill.gamify import record_quiz, record_lab

profile, award = record_quiz(None, 10, 10, "2026-12-20")
print(award["xp"], award["badges"])               # 30 ['flawless']
lab = {"id": "demo", "shell": "python", "platform": "any", "difficulty": "entry"}
result = {"done": 4, "total": 4, "complete": True, "hints": 0, "misses": 0}
profile, award = record_lab(profile, lab, result, 50, "2026-12-21")
print(award["xp"], award["streak"], profile["xp"])   # 95 2 125
print(award["rank"]["name"], award["rankUp"])        # Script runner True
```

### Speed-run ladders (`sparkquill.speedrun`)

The website's speed runs read `web/assets/speedrun/ladders.json` (`sparkquill.speedrun/1`): ladders with an `id`, `title`, `description`, `shell`, `prompt`, an optional `caseSensitive`, and `rungs`. A rung has a `level` from 1 to 4 that never goes down, a `task`, 1 to 20 `accept`ed commands, an optional `match` mode (`command` by default), an optional `prompt` of its own (`R1(config)#`) and a `note` shown with the answer.

| Name | Meaning |
|---|---|
| `load_ladders(path)` | The file as a dict. Raises `SpeedrunError` listing every problem |
| `validate_ladders(data)` | The problems as `[{"path", "message"}]`, empty when it is fine. Two rungs of a ladder can't share an answer |
| `check_ladders(path)` | The same as strings, for `sparkquill check` |

### Exam topics (`sparkquill.exams`)

`exams/<exam tag>.json` (`sparkquill.exam/1`) lists the domains and topics of an exam, with the questions, labs and study guides that cover each topic. The format is described in [`exams/README.md`](https://github.com/EthicSyber/sparkquill/blob/main/exams/README.md).

| Name | Meaning |
|---|---|
| `load_exam(path)`, `load_exams_dir(folder)` | One exam file as a dict, or all of them. Raises `ExamTopicsError` listing every problem |
| `validate_exam(data)` | The problems as `[{"path", "message"}]`, empty when it is fine |
| `check_exams(folder, decks, labs, guides=None)` | `(problems, exams)`: also checks that every question and lab exists, and that everything tagged with an exam has a topic. `guides` (`{"<shelf>/<page>": [deck ids]}`) turns on the check of the study guides |
| `exam_topics(exam)`, `exam_domains(exam)` | Every topic in order; the domains the exam asks about |
| `topic_deck(exam, topic_id, decks)`, `exam_deck(exam, decks)` | One topic, or the whole exam, as a `Deck` made from `decks` (`{id: Deck}`). Question ids become `<deck>/<question>` |
| `build_exam_catalog(exams)` | The `sparkquill.exams/1` index the website reads |

### Achievements (`sparkquill.achievements`)

`achievements/<set>.json` (`sparkquill.achievements/1`) lists what one subject has to unlock and what each achievement needs. The format is described in [`achievements/README.md`](https://github.com/EthicSyber/sparkquill/blob/main/achievements/README.md).

| Name | Meaning |
|---|---|
| `load_set(path)`, `load_achievements_dir(folder)` | One file as a dict, or all of them in page order. Raises `AchievementsError` listing every problem |
| `validate_set(data)` | The problems as `[{"path", "message"}]`, empty when it is fine |
| `check_achievements(folder, subjects)` | `(problems, index)`: also checks that everything named exists. `subjects` is a `Subjects` with the lessons, tracks, labs, decks, exams, exercises, practice files and ladders there are. The index is what the website reads, with a text and a link for each thing an achievement needs |
| `reached_in_terminal(sets, profile)` | The achievements a profile has reached and not unlocked, as `{key: XP}`, among those the terminal can judge |
| `TIERS`, `GROUPS`, `ACTIONS` | The tiers with their XP, the groups of the page, and the one-time actions an achievement can need |

### Library index (`sparkquill.catalog`)

`build_catalog(decks, guides=None)` returns the `sparkquill.catalog/1` index the website reads: deck ids, titles, descriptions, tags, question counts and study guides (`{deck_id: [{"title": ..., "url": ...}]}`, which `sparkquill.academy.deck_guides(academy)` makes from the `decks:` of the reference pages), ordered by `PREFERRED_ORDER` and then by title.

---

## Errors

Everything SparkQuill raises on purpose is a **`SparkQuillError`** subclass with a stable code, so one `except SparkQuillError` catches them all. The same classes and codes exist in the web app.

```
SparkQuillError                 SQ_UNKNOWN
├── InvalidArgumentError        SQ_INVALID_ARGUMENT   (also a ValueError)
├── DeckLoadError               SQ_DECK_FETCH_FAILED  (SQ_DECK_NOT_FOUND, SQ_DECK_PARSE_FAILED, …)
├── DeckValidationError         SQ_DECK_INVALID       has .issues
├── QuestionValidationError     SQ_QUESTION_INVALID   has .issues
├── QuizStateError              SQ_QUIZ_STATE         (SQ_QUIZ_EMPTY, SQ_QUIZ_ANSWER_INVALID)
├── StorageError                SQ_STORAGE_UNAVAILABLE
├── ImportExportError           SQ_IMPORT_FAILED      (SQ_IMPORT_TOO_LARGE, SQ_EXPORT_FAILED)
├── LegacyFormatError           SQ_LEGACY_FORMAT
├── RenderError                 SQ_RENDER_FAILED      (web app only in practice)
├── BuildError                  SQ_BUILD_FAILED       has .details["problems"]
├── LabValidationError          SQ_LAB_INVALID        has .issues
├── LabStateError               SQ_LAB_STATE          (a lab used after its time ran out, or a bad save)
├── LessonValidationError       SQ_LESSON_INVALID     has .issues (an Academy file breaks the lesson format)
├── SqlConsoleError             SQ_SQL_CONSOLE        has .issues (the SQL console's exercise file is invalid)
├── SpeedrunError               SQ_SPEEDRUN           has .issues (the speed-run ladder file is invalid)
├── ExamTopicsError             SQ_EXAM_TOPICS        has .issues (a file in exams/ is invalid)
├── AchievementsError           SQ_ACHIEVEMENTS       has .issues (a file in achievements/ is invalid)
├── SearchIndexError            SQ_SEARCH_INDEX       (the Academy's full-text index is too large to ship)
├── DataFileError               SQ_DATA_FILE          has .issues (the data dashboard's practice files are incomplete)
├── MathError                   SQ_MATH               catches the seven below
│   ├── MathSyntaxError         SQ_MATH_SYNTAX
│   ├── MathDomainError         SQ_MATH_DOMAIN
│   ├── MathShapeError          SQ_MATH_SHAPE
│   ├── MathUnsolvedError       SQ_MATH_UNSOLVED
│   ├── MathLimitError          SQ_MATH_LIMIT
│   ├── MathConvergenceError    SQ_MATH_CONVERGENCE
│   └── GraphError              SQ_MATH_GRAPH         has .issues
└── OfflineError                SQ_OFFLINE            (web app only)
```

The code in brackets is the class default; a few functions raise the class with a more specific code, shown after it. Branch on `err.code`, not on the message text, which may be reworded.

| Attribute | Meaning |
|---|---|
| `code` | An `ErrorCode` member; `str(code)` is the `SQ_*` value |
| `message` | What went wrong, in one sentence |
| `hint` | What to do about it (may be `""`) |
| `user_message` | `message` and `hint` together, safe to show a person. For validation errors it also lists the issues |
| `issues` | Validation errors only: `[{"path": "questions[4].answer", "message": "…"}]` |
| `details` | Extra JSON-safe data, such as `{"line": 3, "column": 14}` for bad JSON |
| `timestamp` | When it was raised (UTC, ISO 8601) |
| `__cause__` | The original exception, when one was wrapped |
| `to_dict()` | All of the above as JSON-safe data, for logs and APIs |

`str(err)` gives `[SQ_CODE] message hint`.

```python
from sparkquill import load_deck, validate_deck, SparkQuillError, DeckValidationError, ErrorCode

try:
    validate_deck({"schema": "sparkquill.deck/1", "id": "Bad Id", "title": "", "questions": []})
except DeckValidationError as err:
    for issue in err.issues:
        print(f"{issue['path']}: {issue['message']}")
    # id: must be a lowercase slug such as "ccna-routing"
    # title: is required
    # questions: needs at least one question

try:
    load_deck("decks/does-not-exist.json")
except SparkQuillError as err:
    if err.code is ErrorCode.DECK_NOT_FOUND:
        print("No such deck:", err.message)
    print(err.to_dict()["name"])     # DeckLoadError
```

### Which functions raise what

| Call | Can raise |
|---|---|
| `load_deck`, `read_json` | `DeckLoadError` (`SQ_DECK_NOT_FOUND`, `SQ_DECK_PARSE_FAILED`), `ImportExportError` (`SQ_IMPORT_TOO_LARGE`, not UTF-8), `StorageError`, `LegacyFormatError`, `DeckValidationError` |
| `validate_deck`, `Deck.from_dict` | `DeckValidationError` |
| `validate_question` | `QuestionValidationError` |
| `save_deck`, `save_csv`, `write_text_atomic` | `StorageError` |
| `QuizSession.create` | `InvalidArgumentError`, `QuizStateError` (`SQ_QUIZ_EMPTY`) |
| `QuizSession.answer` | `QuizStateError` (`SQ_QUIZ_STATE`, `SQ_QUIZ_ANSWER_INVALID`) |
| `QuizSession.next`, `.current`, `.results` | `QuizStateError` |
| `QuizSession.restore` | `QuizStateError` |
| `is_match` | `InvalidArgumentError` (unknown mode) |
| `deck_from_csv`, `deck_from_csv_text` | `ImportExportError`, `DeckValidationError` (paths like `row 3.answer`) |
| `deck_to_csv_text` | `ImportExportError` (choice ids not `A`, `B`, …) |
| `share_link`, `read_link` | `ShareError`; `read_link` also `LegacyFormatError`, `DeckValidationError`, `LabValidationError` |
| `Project.find`, `build` | `BuildError` |
| `validate_lab`, `load_lab` | `LabValidationError`, plus the `read_json` errors for `load_lab` |
| `LabSession.run`, `LabSession.restore` | `LabStateError`, `InvalidArgumentError` (a line that is not a string) |
| `sparkquill lab` with an unknown id | `DeckLoadError` with `SQ_LAB_NOT_FOUND` |
| `load_profile` | `StorageError` with `SQ_STORAGE_CORRUPT` (the file is not JSON). `sparkquill play` and `lab` only warn and skip the XP |
| `save_profile` | `StorageError` |
| `badge_info` | `InvalidArgumentError` (unknown badge) |
| `record_lesson` | `InvalidArgumentError` (not a lesson key) |
| `parse_front_matter` | `LessonValidationError` |
| `load_academy` | Nothing: every problem is collected in the report |
| `sparkquill academy` with an unknown track | `LessonValidationError` |

`KeyError` from `Deck.question(id)` and `Question.choice(id)` is the one exception that isn't a `SparkQuillError`: those are plain lookups, like a dict.

### Helpers

| Helper | Meaning |
|---|---|
| `wrap_error(err, cls=SparkQuillError, message=None, **kw)` | Turn any exception into a SparkQuill error, keeping the original as `__cause__`. SparkQuill errors pass through unchanged |
| `ensure(condition, cls, message, **kw)` | Raise `cls(message)` unless `condition` is true |
| `attempt(fn, cls=SparkQuillError)` | Run `fn()` and return `(error, value)` instead of raising |

```python
from sparkquill import attempt, ensure, wrap_error, InvalidArgumentError, ImportExportError

err, value = attempt(lambda: int("forty-two"), InvalidArgumentError)
print(type(err).__name__, err.code, value)   # InvalidArgumentError SQ_INVALID_ARGUMENT None

try:
    ensure(value is not None, InvalidArgumentError, "A number is required.", hint="Type digits only.")
except InvalidArgumentError as e:
    print(e)                                  # [SQ_INVALID_ARGUMENT] A number is required. Type digits only.

try:
    open("/no/such/file")
except OSError as e:
    wrapped = wrap_error(e, ImportExportError, "Could not open the export.")
    print(wrapped.code, type(wrapped.__cause__).__name__)   # SQ_IMPORT_FAILED FileNotFoundError
```

Every code, and what it means in the web app too, is in [ERRORS.md](ERRORS.md).

---

## Recipes

### Check every deck in CI or a pre-commit hook

```python
import sys
from sparkquill import load_decks_dir

report = load_decks_dir("decks")
for path, err in report.errors:
    print(f"{path}: {err.user_message}", file=sys.stderr)
print(f"{len(report.decks)} decks OK" if report.ok else "deck errors found")
# In a real hook: sys.exit(0 if report.ok else 1)
```

Or from the shell: `sparkquill validate decks || exit 1`.

### Generate questions in code

```python
from sparkquill import Deck

ports = {"SSH": 22, "DNS": 53, "HTTPS": 443, "RDP": 3389}
deck = Deck.from_dict({
    "schema": "sparkquill.deck/1",
    "id": "port-drill",
    "title": "Port Drill",
    "questions": [
        {"id": f"p{i}", "type": "command", "prompt": f"Which TCP port does {name} use by default?",
         "accept": [str(port)], "match": "exact", "language": "text", "category": "Ports"}
        for i, (name, port) in enumerate(ports.items(), start=1)
    ],
})
print(len(deck), deck.question("p3").accept)   # 4 ('443',)
# save_deck(deck, "decks/port-drill.json") to add it to the library
```

### Use the built-in decks from an installed package

When SparkQuill is installed from PyPI, the decks ship inside it:

```python
from importlib import resources
from pathlib import Path
from sparkquill import load_deck

shipped = resources.files("sparkquill") / "data" / "decks"
folder = Path(str(shipped)) if shipped.is_dir() else Path("decks")   # editable installs use the repo's decks/
deck = load_deck(folder / "ccna-subnetting.json")
print(deck.title)
```

### Find your weak spots after a run

```python
from sparkquill import load_deck, QuizSession

deck = load_deck("decks/kql.json")
session = QuizSession.create(deck, seed=3)
while not session.is_complete:
    _, q, choices = session.current()
    session.answer("guess" if q.is_command else choices[0].id)   # a deliberately careless run
    session.next()

results = session.results()
worst = sorted(results.by_category.items(), key=lambda kv: kv[1]["correct"] / kv[1]["total"])[:3]
for name, v in worst:
    print(f"{name}: {v['correct']}/{v['total']}")
retry = QuizSession.create(deck, question_ids=[q.id for q, _, _ in results.missed])
print("retrying", retry.total, "missed questions")
```

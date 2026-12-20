# Deck format (`sparkquill.deck/1`)

This is the **only** format SparkQuill accepts, everywhere: the `decks/` folder, `sparkquill validate`, the site build, and the web builder's **Import JSON**. Anything else is refused with an error that says why and how to fix it.

A deck is one JSON file in `decks/`, named `<id>.json`.

The canonical definition is [`schema/deck.schema.json`](../schema/deck.schema.json) (JSON Schema 2020-12). Point your editor at it for checking as you type: every deck SparkQuill writes starts with `"$schema": "../schema/deck.schema.json"`, which VS Code picks up automatically. The Python validator (`sparkquill.schema`) and the web validator (`web/assets/js/core/schema.js`) implement the same rules plus the few JSON Schema can't express, and the shared fixtures in `tests/fixtures/` prove they agree.

```json
{
  "$schema": "../schema/deck.schema.json",
  "schema": "sparkquill.deck/1",
  "id": "ccna-routing",
  "title": "CCNA: Routing",
  "description": "Routing tables, administrative distance, static routes and OSPF.",
  "tags": ["ccna", "networking", "routing"],
  "questions": [
    {
      "id": "q1",
      "type": "multiple-choice",
      "prompt": "Which route will the router use for 10.55.14.212?",
      "code": "Router# show ip route\nS    10.55.0.0/16 [1/0] via 192.168.1.1\nO    10.55.14.208/29 [110/12] via 192.168.1.4",
      "choices": [
        { "id": "A", "text": "The static /16" },
        { "id": "B", "text": "The OSPF /29" }
      ],
      "answer": "B",
      "category": "Routing Table",
      "difficulty": "expert",
      "explanation": "Longest prefix match wins before administrative distance is considered."
    }
  ]
}
```

## Deck fields

| Field | Required | Rules |
|---|---|---|
| `$schema` | no | Editor hint, ignored by SparkQuill |
| `schema` | yes | Exactly `"sparkquill.deck/1"` |
| `id` | yes | Lowercase slug: `a-z`, `0-9`, `-`; up to 64 characters; must match the file name |
| `title` | yes | Up to 120 characters |
| `description` | no | Up to 600 characters |
| `tags` | no | Up to 12 strings of up to 32 characters; stored lowercase |
| `questions` | yes | 1 to 1000 questions |

## Question fields

| Field | Required | Rules |
|---|---|---|
| `id` | yes | 1–40 characters of `A-Z a-z 0-9 _ -`; unique within the deck |
| `type` | yes | `multiple-choice`, `true-false`, `multi-select`, or `command` (typed answer, see below) |
| `prompt` | yes | Up to 4000 characters. Blank lines make paragraphs; `` `backticks` `` make inline code |
| `code` | no | Exhibit shown in a monospace block (device output, tables). Whitespace is kept. Up to 8000 characters |
| `choices` | yes, except `command` | 2–8 objects `{ "id", "text" }`. Ids are unique; texts are unique (ignoring case). `true-false` needs exactly 2 |
| `answer` | yes, except `command` | A choice id. For `multi-select`, an array of 2 or more ids, with at least one choice left wrong |
| `category` | no | Up to 80 characters. Used for filters and the results breakdown |
| `difficulty` | no | Exactly `entry`, `intermediate`, `advanced` or `expert` |
| `explanation` | no | Shown after answering. Up to 4000 characters |

`command` questions also take the fields in the next section.

## Typed answers (`"type": "command"`)

The player types a command or a line of code into a terminal-style prompt instead of picking a choice. Use it for CLI commands (Cisco IOS, Bash, PowerShell) and for one-line code answers (Python, C#, JavaScript, HTML, CSS, SQL).

```json
{
  "id": "q12",
  "type": "command",
  "prompt": "Show a one-line summary of every interface and its IP address.",
  "shell": "R1#",
  "accept": ["show ip interface brief"],
  "match": "abbrev",
  "language": "cisco-ios",
  "category": "Verification",
  "difficulty": "entry",
  "explanation": "`sh ip int br` is the short form you will type most often."
}
```

| Field | Required | Rules |
|---|---|---|
| `accept` | yes | 1–20 accepted answers, each up to 500 characters. Any one counts as correct. Trimmed; no duplicates |
| `match` | no | How typed answers are compared: `command` (default), `abbrev`, `code`, `exact` or `regex`. Left out when it is `command` |
| `caseSensitive` | no | `true` or `false`. Overrides the match mode's default; left out when it equals the default |
| `shell` | no | Prompt shown before the input, e.g. `R1#`, `$`, `PS>`, `>>>`. Up to 40 characters. The player picks one from `language` when it is missing |
| `language` | no | `cisco-ios`, `bash`, `powershell`, `python`, `csharp`, `javascript`, `html`, `css`, `sql` or `text`. Labels the terminal |

A `command` question must not have `choices` or `answer`, and the fields above are refused on every other type. `prompt`, `code`, `category`, `difficulty` and `explanation` work as usual.

**Match modes**

| Mode | Case by default | What counts as the same | Example: accepted → also correct |
|---|---|---|---|
| `command` | ignored | Runs of spaces become one; outer spaces ignored | `ls -la` → `LS   -la` |
| `abbrev` | ignored | Same number of words. A word made only of letters and dashes may be shortened to any prefix of 2+ letters; other words (numbers, addresses, `0/1`) must be complete | `show ip interface brief` → `sh ip int br`; `copy running-config startup-config` → `copy run start` |
| `code` | **matters** | Spaces are ignored except between two word characters (`return x`) and inside quotes, which are kept exactly | `print('hi')` → `print( 'hi' )`, but not `print(' hi')` |
| `exact` | **matters** | Only outer spaces are ignored | `13100` → ` 13100 ` |
| `regex` | ignored | The whole trimmed answer must match the pattern | `nmap\s+-p-\s+10\.0\.0\.5` |

`abbrev` does not expand interface names (`gi0/1` is not `gigabitethernet0/1`); list the short form as another accepted answer if you want it. Regex patterns must work the same in Python and JavaScript, so `(?P<name>…)`, named groups, inline flags like `(?i)`, `\A`, `\Z` and `\z` are refused; use `caseSensitive` instead of flags. Blank answers and answers over 1000 characters are never correct.

Decks without `command` questions are unchanged: this type is an addition to `sparkquill.deck/1`, so every existing deck stays valid. The matching code lives in `src/sparkquill/matching.py` and `web/assets/js/core/matching.js`; `tests/fixtures/matching.json` keeps them in step.

Validation reports every problem at once, with paths such as `questions[4].answer`.

**Strict rules**

- Unknown fields are errors at every level (a typo like `"explaination"` is caught, not ignored).
- Lengths are counted the way JavaScript counts them (UTF-16 units), so a deck that passes in Python also passes in the browser.
- A single-answer question's `answer` must be a string; use `multi-select` for several answers.
- In `decks/`, every `.json` file must be a valid deck named after its id. Any other file (except `README.md`) stops the build.

## Catalog (`decks/index.json` in the built site)

Generated by `sparkquill build`. It is never stored in the repository.

## Other formats

Files from the projects SparkQuill replaced are **not** accepted as decks. Convert them once with the CLI, which reports every automatic repair:

```bash
sparkquill convert old/subnetting.json --title "CCNA: Subnetting" --tag ccna
```

- **CCNA_STUDY**: `{ "Q1": { type, category, text, choices: { "A": "…" }, answer_key, difficulty, explanation } }`. An `answer_key` like `"B, C"` becomes a `multi-select` question; device output after a blank line in `text` becomes `code`; trailing commas are tolerated.
- **QuizModel**: `[ { type, difficulty, category, "sub-category", question, correct_answer, answers: [] } ]`. Duplicate answers are removed, and a `correct_answer` that doesn't exactly match a choice is matched by prefix or status code when the match is unambiguous.
- **CSV**: `sparkquill import-csv questions.csv` (columns in [CLI.md](CLI.md)).

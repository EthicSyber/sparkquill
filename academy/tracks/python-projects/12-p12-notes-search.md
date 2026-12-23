---
title: "P12: A search engine for your notes"
group: "Part 3: Building services"
summary: Find the right note among hundreds, best answer first - build an index, rank with BM25, search for exact phrases, and measure with real questions whether your search is any good.
decks: [python]
labs: [python-data-drills]
---
## What you'll build

`recall`, which searches a folder of notes and puts the best answers first:

```text
$ recall notes 'centre a box' -n 2
  8.9  The box model and sizing  (web-reference/41-css-box-model.md)
       margin: 0 auto;                 /* centre a block that has a width */
  8.6  H9: The box model  (tracks/html-css/09-h09-the-box-model.md)
       this example doesn't use `border-box`. In a 400px window it's 384px wide (the space there
$ recall notes '"password spray" -sentinel' -n 1
  9.9  K1: Password spray and brute force  (tracks/kql-hunting/01-k01-password-spray-and-brute-force.md)
       title: "K1: Password spray and brute force"
```

Finding notes is the easy half. The hard half is the **order**: 40 notes mention backups, and you'll read three. Web shops, mail programs and web search all have this problem, and the method you'll build here is the one many of them start with.

## What you'll learn

- Turning text into words that can be compared: case, accents, plurals
- The **inverted index**, the idea behind every search engine
- **BM25**, a formula for "how well does this note answer the question?"
- Searching for exact phrases with sets
- Updating an index when only a few files changed
- Measuring the quality of an answer, so that you improve it instead of guessing

## Step 1: something to search

```bash
uv init --package recall && cd recall
uv add --dev pytest
```

You need a few hundred notes. If you have your own in Markdown or text files, use those. If not, take this Academy. It's 547 Markdown files with 1.1 million words:

```bash
git clone --depth 1 https://github.com/EthicSyber/sparkquill
cp -r sparkquill/academy ../notes
```

The numbers on this page come from that folder in version 1.20.13. Yours will be a little different.

The first idea is to look for the text in every file:

```python
import sys
from pathlib import Path

for path in Path("../notes").rglob("*.md"):
    count = path.read_text().lower().count(sys.argv[1])
    if count:
        print(count, path)
```

It has three problems:

- **It finds letters, not words.** `cat` is in these notes 3,967 times. As a word of its own, it's there 164 times. The rest is `locate`, `category` and `concatenate`.
- **It misses words.** `query` doesn't find "queries", and `cafe` doesn't find "Café".
- **It has no idea what's important.** The file with the highest count is the longest file, not the best one.

## Step 2: words that can be compared

```python
"""Turning text into words that can be compared."""
import re
import unicodedata

WORD = re.compile(r"\w+")


def fold(text: str) -> str:
    """Lower case, without accents: 'Café' becomes 'cafe'."""
    parts = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in parts if not unicodedata.combining(c))


def stem(word: str) -> str:
    """Take off a plural ending. Crude, but the notes and the questions get the same treatment."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def words(text: str) -> list[str]:
    return [stem(w) for w in WORD.findall(fold(text))]
```

- `casefold` is `lower` for comparing. It also handles letters such as the German `ß`.
- `NFKD` splits `é` into an `e` and a separate accent, and then the accents are left out.
- `stem` takes off plural endings, so that "queries" and "query" become the same word.

The stem doesn't have to be a real word. `stem("indexes")` gives "indexe", which is wrong and does no harm by itself. What matters is that the notes and the question go through **the same function**. If they don't, nothing will match.

> [!PITFALL]
> Stemming always has a price. Cut off too much, and "news" finds "new". That's why this function is careful with short words and with endings such as "ss" and "is". Step 6 shows how to check whether a rule like this helps at all.

## Step 3: turn it round

A book has an index at the back so that you don't have to read it from the start. You look up "backup" and get page numbers. A search engine does the same: instead of "which words are in this note?" it stores "which notes have this word?" That's an **inverted index**.

```text
the notes                          turned round
coffee.md: water, bean, grind      water: coffee.md, tea.md
tea.md:    water, oolong           bean:  coffee.md
                                   grind: coffee.md
                                   oolong: tea.md
```

Here's one note, prepared. It keeps the **position** of every word, which step 5 needs:

```python
@dataclass(frozen=True, slots=True)
class Note:
    stamp: list[int]                # time of the last change, and size
    title: str
    length: int                     # in words
    places: dict[str, list[int]]    # word -> its positions in the note
    headings: list[str]             # the words in the title and the headings


def make_note(stamp: list[int], name: str, text: str) -> Note:
    places: dict[str, list[int]] = {}
    found = words(text)
    for position, word in enumerate(found):
        places.setdefault(word, []).append(position)
    headings = HEADING.findall(text)
    title = headings[0].strip().strip('"') if headings else name
    return Note(stamp, title, len(found), places, sorted(set(words(" ".join([name, *headings])))))
```

And the turning round:

```python
class Index:
    def __init__(self, notes: dict[str, Note] | None = None):
        self.notes = notes or {}
        self._turn_round()

    def _turn_round(self) -> None:
        """From 'the words in each note' to 'the notes with each word'."""
        self.found_in: dict[str, list[str]] = {}
        for path, note in self.notes.items():
            for word in note.places.keys() | set(note.headings):
                self.found_in.setdefault(word, []).append(path)
        total = sum(note.length for note in self.notes.values())
        self.average_length = total / len(self.notes) if total else 1.0
```

For the question `redis rate limit`, the program now does three dictionary lookups and gets the notes that have those words. It never touches the others.

## Step 4: the best one first

The obvious order is by count: whoever has the words most often comes first. Ask that version for "centre a box" and it shows the notes with the most `a`s.

A good score needs three ideas:

1. **Rare words say more.** `a` is in nearly every note, `injection` in 61. A note with "injection" may well be about it.
2. **Repeats say less and less.** The second mention of a word makes a note more likely to be about it. The fiftieth doesn't.
3. **Long notes have more of everything.** Ten mentions in a short note mean more than ten in a book.

**BM25** puts the three into one formula. It was developed for the London search system Okapi in the 1990s, and it's still what Elasticsearch, Lucene and SQLite's full-text search use:

```python
K1 = 1.2                # how soon more of the same word stops helping
B = 0.75                # how much long notes are held back
HEADING_BONUS = 3       # a word in a heading counts as this many more


def score(index: Index, note: Note, wanted: list[str]) -> float:
    """BM25: rare words count more, repeats count less and less, long notes are held back."""
    total = 0.0
    for word in wanted:
        count = len(note.places.get(word, [])) + HEADING_BONUS * (word in note.headings)
        if not count:
            continue
        having = len(index.found_in[word])
        rarity = math.log(1 + (len(index.notes) - having + 0.5) / (having + 0.5))
        size = 1 - B + B * note.length / index.average_length
        total += rarity * count * (K1 + 1) / (count + K1 * size)
    return total
```

`rarity` is idea 1. For a word that's in 5 of 547 notes it's 4.6, and for one that's in 500 of them it's 0.1. So you don't need a list of words to ignore, such as "the" and "a": they give almost nothing by themselves.

`count * (K1 + 1) / (count + K1 * size)` is ideas 2 and 3. For a note of average length it grows like this:

| Count | 1 | 2 | 5 | 20 | 1000 |
|---|---|---|---|---|---|
| Worth | 1.00 | 1.38 | 1.77 | 2.08 | 2.20 |

However often a word is repeated, it never gets past 2.2. That also stops the oldest trick on the web, where a page repeats a word a thousand times to come first.

The heading bonus is our own addition. Somebody who puts a word in a heading means it.

## Step 5: phrases, and words you don't want

`"password spray"` in quotes should only find notes where the two words stand together. That's what the positions are for:

```python
def has_phrase(note: Note, phrase: list[str]) -> bool:
    """Is there a place where the words stand next to each other, in this order?"""
    starts = set(note.places.get(phrase[0], []))
    for offset, word in enumerate(phrase[1:], 1):
        starts &= {place - offset for place in note.places.get(word, [])}
    return bool(starts)
```

Say "password" is at positions 4, 17 and 60, and "spray" is at 18 and 33. Take 1 from the positions of "spray": 17 and 32. The number that's in both sets, 17, is where the phrase starts. It works for any number of words.

The query is split by one regular expression, and `search` puts everything together:

```python
def parse(text: str) -> Query:
    """Words, "exact phrases" and -unwanted ones."""
    wanted, phrases, banned = [], [], []
    for minus, phrase, word in PART.findall(text):
        found = words(phrase or word)
        if not found:
            continue
        if minus:
            banned.append(found)
            continue
        wanted += found
        if len(found) > 1:
            phrases.append(found)
    return Query(list(dict.fromkeys(wanted)), phrases, banned)


def search(index: Index, query: Query, limit: int = 5) -> list[Hit]:
    paths = {path for word in query.wanted for path in index.found_in.get(word, [])}
    hits = []
    for path in paths:
        note = index.notes[path]
        if not all(has_phrase(note, p) for p in query.phrases):
            continue
        if any(has_phrase(note, p) for p in query.banned):
            continue
        hits.append(Hit(path, note.title, score(index, note, query.wanted)))
    hits.sort(key=lambda hit: (-hit.score, hit.path))
    return hits[:limit]
```

A note doesn't need **all** the words. If it did, one extra word in your question could leave you with nothing. Notes with more of the words get more points, so they come first anyway.

> [!TIP]
> `-word` at the start of a program's arguments looks like an option. So the whole query is one argument in single quotes: `recall notes 'password -python'`.

## Step 6: is it any good?

You can try five searches, like what you see, and be wrong. So write down questions **with the page you'd want to get**, before you look at any results. Here are the first of our 24, in `questions.txt`:

```text
# what I'd type | the page I'd want
centre a div | web-reference/80-how-to-center-anything.md
join two tables | sql-reference/14-joins.md
delete duplicate files | tracks/csharp-tools/01-t1-duplicate-files.md
dark mode | web-reference/83-how-to-dark-mode-toggle.md
```

`evaluate.py`, in the solution, asks them all and notes at which place the right page came. If it's first, that's worth 1, second is 1/2, tenth is 1/10. The average of those is called the **mean reciprocal rank**.

```text
$ uv run python evaluate.py ../notes questions.txt
by_count: first 2, in the top five 6, of 24; average of 1/place 0.17
by_score: first 13, in the top five 17, of 24; average of 1/place 0.63
    20  centre a div
     6  join two tables
     5  delete duplicate files
    33  run a script every night
     9  borrow checker error
     6  make my own shell
     2  encrypt passwords in a file
    20  test a rust program
     2  sql injection
    31  path finding
     4  backup and restore a database
```

From 2 right answers to 13. Now switch off one idea at a time, to see what each is worth:

| Version | First | Top five | Average |
|---|---|---|---|
| only counting | 2 | 6 | 0.17 |
| BM25, all of it | 13 | 17 | 0.63 |
| without holding back long notes (`B = 0`) | 6 | 15 | 0.44 |
| without the heading bonus | 11 | 17 | 0.57 |
| without `stem` | 11 | 18 | 0.59 |

The length of a note matters most. And look at the last row. Without `stem`, one *more* page is in the top five. Stemming helps some questions and hurts others, and on the whole it's worth a little. You wouldn't have found that by trying five searches.

The misses are just as useful. "Centre a div" fails because the page writes "center". "Run a script every night" fails because the page says "schedule". The program compares words and knows nothing about what they mean. Practice 2 helps with that.

> [!PITFALL]
> With 24 questions, one or two places up or down can be luck. And if you keep changing the numbers until exactly these 24 come out well, you've made a search engine for 24 questions. Use the list to choose between ideas, then test the winner with questions it hasn't seen.

## Step 7: only read what changed

Reading all 547 notes takes three seconds. So the index is saved in the folder as `.recall.json`, and the next search only reads files whose time or size is different:

```python
def update(self, folder: Path) -> Changes:
    """Read new and changed notes, forget deleted ones, and leave the rest alone."""
    notes: dict[str, Note] = {}
    read, skipped = 0, []
    for file in sorted(folder.rglob("*")):
        path = file.relative_to(folder)
        if file.suffix not in (".md", ".txt") or any(p.startswith(".") for p in path.parts):
            continue
        key = path.as_posix()
        try:
            info = file.stat()
            stamp = [info.st_mtime_ns, info.st_size]
            old = self.notes.get(key)
            if old and old.stamp == stamp:
                notes[key] = old
                continue
            if info.st_size > MAX_BYTES:
                skipped.append(f"{key}: over {MAX_BYTES:,} bytes")
                continue
            notes[key] = make_note(stamp, file.stem, file.read_text(encoding="utf-8"))
            read += 1
        except (OSError, UnicodeDecodeError) as e:
            skipped.append(f"{key}: {e}")
    changes = Changes(read, len(notes) - read, len(self.notes.keys() - notes.keys()), skipped)
    self.notes = notes
    self._turn_round()
    return changes
```

It makes a new dictionary and copies the old entries that are still right. A deleted file simply isn't copied. That's less clever than changing the old one in place, and there's much less to get wrong: `test_an_updated_index_equals_a_new_one` checks that the result is the same as starting from nothing.

| | Time |
|---|---|
| first search, 547 notes read | 3.2 s |
| next search, nothing changed | 0.5 s |

Most of the half second goes into loading 8 MB of JSON. For a few thousand notes that's fine. After that, you'd want an index on disk that can be read in parts, and that's what [SQLite's full-text search](/tracks/sql-foundations/s08-full-text-search) is.

An index is a **copy** of what's in the notes, so losing it costs three seconds and nothing else. That makes damaged files easy to deal with: `load` returns an empty index, and everything is read again.

> [!NOTE]
> Why JSON and not `pickle`, which would be faster? Loading a pickle can run any code that's in it. A folder of notes is something people share, copy and download. A data file must never be able to start a program.

## Step 8: show why it was found

```python
def snippet(text: str, wanted: list[str], width: int = 90) -> tuple[str, list[tuple[int, int]]]:
    """The line with the most different wanted words, and where they are in it."""
    best: tuple[int, str, list[tuple[int, int]]] = (0, "", [])
    for line in text.splitlines():
        spots = [m.span() for m in WORD.finditer(line) if stem(fold(m[0])) in wanted]
        different = len({stem(fold(line[a:b])) for a, b in spots})
        if different > best[0]:
            best = (different, line, spots)
    _, line, spots = best
    start = 0
    if spots and spots[0][0] > width // 3:
        start = line.rfind(" ", 0, spots[0][0] - width // 3) + 1      # not in the middle of a word
    end = start + width
    return line[start:end], [(a - start, b - start) for a, b in spots if b <= end]
```

It picks the line with the most *different* words from the question, which is nearly always the most useful one. The positions come back separately, so the command line can colour them on a terminal and leave them plain in a pipe.

One detail in `cli.py` is about safety. Notes come from anywhere, and a control character in one of them could clear your screen or change the window's title. `clean` replaces everything that can't be printed.

## Practice

**1.** Why does `"the"` hardly change the order of the results, although we have no list of words to ignore?

:::answer
It's in nearly every note, so its `rarity` is close to 0. Whatever the count is, it's multiplied by almost nothing.
:::

**2.** Teach `recall` that "centre" and "center" are the same word, and so are "colour" and "color". Measure before and after.

:::hint
Both the notes and the questions go through `stem`. And what about the index that's already saved?
:::

:::solution
Rename `stem` to `singular`, and put a new `stem` in front of it:

```python
SAME = {"centre": "center", "colour": "color", "folder": "directory"}


def stem(word: str) -> str:
    """One form for words that mean the same."""
    word = singular(word)
    return SAME.get(word, word)
```

The saved index still has the old words, and the files haven't changed, so nothing would be read again. Change `FORMAT` to `"recall/2"`. Now the old index is refused, and a new one is made. That's what the format number is for.

"Centre a div" goes from place 20 to 1, and the average from 0.63 to 0.67. "Run a script every night" went down from 33 to 36, since `folder` and `directory` now count as one word and other pages gained by it. That's how it usually goes: measure the whole list, not the question you were fixing.
:::

**3.** `recall notes 'pasword sprey'` finds nothing. Let it suggest something better.

:::hint
[`difflib.get_close_matches`](/python-reference/stdlib-tour) finds similar strings in a list. The index already has a list of every word that would find something.
:::

:::solution
In `search.py`, with `import difflib` at the top:

```python
def did_you_mean(index: Index, query: Query) -> list[str]:
    """For each word that no note has, the most similar word that some note has."""
    better = []
    for word in query.wanted:
        if word not in index.found_in:
            better += difflib.get_close_matches(word, index.found_in, n=1, cutoff=0.8)
    return better
```

And in `cli.py`, before `if not hits:`

```python
    if better := did_you_mean(index, query):
        print(f"did you mean: {clean(' '.join(better))}?", file=sys.stderr)
```

```text
$ recall notes 'pasword sprey'
did you mean: password spray?
nothing found
```

It only suggests words that are in your notes, so the suggestion always finds something. That's better than any dictionary.
:::

## Project solution

:::solution pyproject.toml
```toml
[project]
name = "recall"
version = "0.1.0"
description = "Search a folder of notes, best answers first"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
recall = "recall.cli:main"

[dependency-groups]
dev = ["pytest>=9"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```
:::

:::solution src/recall/index.py
```python
"""The index: which words are in which note, and where."""
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .words import words

FORMAT = "recall/1"
MAX_BYTES = 2_000_000
HEADING = re.compile(r"^(?:#{1,6}\s+|title:\s*)(.+)$", re.MULTILINE)


@dataclass(frozen=True, slots=True)
class Note:
    stamp: list[int]                # time of the last change, and size
    title: str
    length: int                     # in words
    places: dict[str, list[int]]    # word -> its positions in the note
    headings: list[str]             # the words in the title and the headings


@dataclass(frozen=True, slots=True)
class Changes:
    read: int
    kept: int
    removed: int
    skipped: list[str]


def make_note(stamp: list[int], name: str, text: str) -> Note:
    places: dict[str, list[int]] = {}
    found = words(text)
    for position, word in enumerate(found):
        places.setdefault(word, []).append(position)
    headings = HEADING.findall(text)
    title = headings[0].strip().strip('"') if headings else name
    return Note(stamp, title, len(found), places, sorted(set(words(" ".join([name, *headings])))))


class Index:
    def __init__(self, notes: dict[str, Note] | None = None):
        self.notes = notes or {}
        self._turn_round()

    def _turn_round(self) -> None:
        """From 'the words in each note' to 'the notes with each word'."""
        self.found_in: dict[str, list[str]] = {}
        for path, note in self.notes.items():
            for word in note.places.keys() | set(note.headings):
                self.found_in.setdefault(word, []).append(path)
        total = sum(note.length for note in self.notes.values())
        self.average_length = total / len(self.notes) if total else 1.0

    def update(self, folder: Path) -> Changes:
        """Read new and changed notes, forget deleted ones, and leave the rest alone."""
        notes: dict[str, Note] = {}
        read, skipped = 0, []
        for file in sorted(folder.rglob("*")):
            path = file.relative_to(folder)
            if file.suffix not in (".md", ".txt") or any(p.startswith(".") for p in path.parts):
                continue
            key = path.as_posix()
            try:
                info = file.stat()
                stamp = [info.st_mtime_ns, info.st_size]
                old = self.notes.get(key)
                if old and old.stamp == stamp:
                    notes[key] = old
                    continue
                if info.st_size > MAX_BYTES:
                    skipped.append(f"{key}: over {MAX_BYTES:,} bytes")
                    continue
                notes[key] = make_note(stamp, file.stem, file.read_text(encoding="utf-8"))
                read += 1
            except (OSError, UnicodeDecodeError) as e:
                skipped.append(f"{key}: {e}")
        changes = Changes(read, len(notes) - read, len(self.notes.keys() - notes.keys()), skipped)
        self.notes = notes
        self._turn_round()
        return changes

    def save(self, path: Path) -> None:
        data = {"format": FORMAT, "notes": {key: asdict(note) for key, note in self.notes.items()}}
        fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        try:
            with open(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(temp, path)
        except BaseException:
            os.unlink(temp)
            raise

    @classmethod
    def load(cls, path: Path) -> "Index":
        """The saved index, or an empty one if there's none that we can use."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["format"] != FORMAT:
                return cls()
            return cls({key: Note(**note) for key, note in data["notes"].items()})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return cls()
```
:::

:::solution src/recall/search.py
```python
"""Finding notes and putting the best ones first."""
import math
import re
from dataclasses import dataclass

from .index import Index, Note
from .words import WORD, fold, stem, words

K1 = 1.2                # how soon more of the same word stops helping
B = 0.75                # how much long notes are held back
HEADING_BONUS = 3       # a word in a heading counts as this many more

PART = re.compile(r'(-?)(?:"([^"]*)"|(\S+))')


@dataclass(frozen=True, slots=True)
class Query:
    wanted: list[str]
    phrases: list[list[str]]
    banned: list[list[str]]


@dataclass(frozen=True, slots=True)
class Hit:
    path: str
    title: str
    score: float


def parse(text: str) -> Query:
    """Words, "exact phrases" and -unwanted ones."""
    wanted, phrases, banned = [], [], []
    for minus, phrase, word in PART.findall(text):
        found = words(phrase or word)
        if not found:
            continue
        if minus:
            banned.append(found)
            continue
        wanted += found
        if len(found) > 1:
            phrases.append(found)
    return Query(list(dict.fromkeys(wanted)), phrases, banned)


def has_phrase(note: Note, phrase: list[str]) -> bool:
    """Is there a place where the words stand next to each other, in this order?"""
    starts = set(note.places.get(phrase[0], []))
    for offset, word in enumerate(phrase[1:], 1):
        starts &= {place - offset for place in note.places.get(word, [])}
    return bool(starts)


def score(index: Index, note: Note, wanted: list[str]) -> float:
    """BM25: rare words count more, repeats count less and less, long notes are held back."""
    total = 0.0
    for word in wanted:
        count = len(note.places.get(word, [])) + HEADING_BONUS * (word in note.headings)
        if not count:
            continue
        having = len(index.found_in[word])
        rarity = math.log(1 + (len(index.notes) - having + 0.5) / (having + 0.5))
        size = 1 - B + B * note.length / index.average_length
        total += rarity * count * (K1 + 1) / (count + K1 * size)
    return total


def search(index: Index, query: Query, limit: int = 5) -> list[Hit]:
    paths = {path for word in query.wanted for path in index.found_in.get(word, [])}
    hits = []
    for path in paths:
        note = index.notes[path]
        if not all(has_phrase(note, p) for p in query.phrases):
            continue
        if any(has_phrase(note, p) for p in query.banned):
            continue
        hits.append(Hit(path, note.title, score(index, note, query.wanted)))
    hits.sort(key=lambda hit: (-hit.score, hit.path))
    return hits[:limit]


def snippet(text: str, wanted: list[str], width: int = 90) -> tuple[str, list[tuple[int, int]]]:
    """The line with the most different wanted words, and where they are in it."""
    best: tuple[int, str, list[tuple[int, int]]] = (0, "", [])
    for line in text.splitlines():
        spots = [m.span() for m in WORD.finditer(line) if stem(fold(m[0])) in wanted]
        different = len({stem(fold(line[a:b])) for a, b in spots})
        if different > best[0]:
            best = (different, line, spots)
    _, line, spots = best
    start = 0
    if spots and spots[0][0] > width // 3:
        start = line.rfind(" ", 0, spots[0][0] - width // 3) + 1      # not in the middle of a word
    end = start + width
    return line[start:end], [(a - start, b - start) for a, b in spots if b <= end]
```
:::

:::solution src/recall/cli.py
```python
import argparse
import sys
from pathlib import Path

from .index import Index
from .search import parse, search, snippet

INDEX_NAME = ".recall.json"


def clean(text: str) -> str:
    """Without control characters, which could change colours or clear the screen."""
    return "".join(c if c.isprintable() else " " for c in text)


def paint(text: str, spots: list[tuple[int, int]], colour: bool) -> str:
    if not colour:
        return text
    for a, b in reversed(spots):        # from the back, so the earlier positions stay right
        text = f"{text[:a]}\x1b[1;33m{text[a:b]}\x1b[0m{text[b:]}"
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="recall", description="Search a folder of notes, best answers first.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("query", help='words, "exact phrases" and -unwanted ones')
    parser.add_argument("-n", "--limit", type=int, default=5)
    args = parser.parse_args(argv)
    if not args.folder.is_dir():
        parser.error(f"not a folder: {args.folder}")
    query = parse(args.query)
    if not query.wanted:
        parser.error("give at least one word to look for")

    saved = args.folder / INDEX_NAME
    index = Index.load(saved)
    changes = index.update(args.folder)
    if changes.read or changes.removed:
        index.save(saved)
        print(f"index: {changes.read} read, {changes.kept} unchanged, {changes.removed} removed", file=sys.stderr)
    for problem in changes.skipped:
        print(f"skipped {clean(problem)}", file=sys.stderr)

    hits = search(index, query, args.limit)
    for hit in hits:
        text = (args.folder / hit.path).read_text(encoding="utf-8", errors="replace")
        line, spots = snippet(text, query.wanted)
        print(f"{hit.score:5.1f}  {clean(hit.title)}  ({clean(hit.path)})")
        print(f"       {paint(clean(line), spots, sys.stdout.isatty())}")
    if not hits:
        print("nothing found", file=sys.stderr)
    return 0 if hits else 1
```
:::

:::solution evaluate.py and questions.txt
```python
"""How good is the order? Asks questions whose best answer we know.   python evaluate.py FOLDER questions.txt"""
import sys
from pathlib import Path

from recall.cli import INDEX_NAME
from recall.index import Index
from recall.search import parse, search


def by_count(index, query):
    """The obvious order, to compare with: the note that has the words most often comes first."""
    counts = {path: sum(len(note.places.get(w, [])) for w in query.wanted) for path, note in index.notes.items()}
    return sorted((p for p in counts if counts[p]), key=lambda p: (-counts[p], p))


def by_score(index, query):
    return [hit.path for hit in search(index, query, limit=len(index.notes))]


folder, questions = Path(sys.argv[1]), Path(sys.argv[2])
index = Index.load(folder / INDEX_NAME)
index.update(folder)
pairs = [line.split(" | ") for line in questions.read_text().splitlines() if " | " in line and line[0] != "#"]
assert all(path in index.notes for _, path in pairs), "a page in the question list doesn't exist"

for rank in (by_count, by_score):
    places = []
    for question, best in pairs:
        order = rank(index, parse(question))
        places.append(order.index(best) + 1 if best in order else 9999)
    print(f"{rank.__name__}: first {sum(p == 1 for p in places)}, in the top five {sum(p <= 5 for p in places)}, "
          f"of {len(places)}; average of 1/place {sum(1 / p for p in places) / len(places):.2f}")
    if rank is by_score:
        for (question, best), place in zip(pairs, places):
            if place > 1:
                print(f"  {place:4}  {question}")
```

```text
# what I'd type | the page I'd want
centre a div | web-reference/80-how-to-center-anything.md
join two tables | sql-reference/14-joins.md
delete duplicate files | tracks/csharp-tools/01-t1-duplicate-files.md
dark mode | web-reference/83-how-to-dark-mode-toggle.md
run a script every night | python-reference/83-how-to-schedule-a-script.md
regular expressions in python | python-reference/35-regex.md
memory leak in c | c-reference/51-debugging-and-sanitizers.md
borrow checker error | rust-reference/90-compiler-errors.md
full disk | tracks/linux-foundations/07-lx07-disks-packages-updates.md
file permissions chmod | tracks/linux-foundations/03-lx03-users-and-permissions.md
slow query | sql-reference/81-how-to-find-slow-queries.md
redis rate limit | nosql-reference/33-counters-and-rate-limits.md
password spray | tracks/kql-hunting/01-k01-password-spray-and-brute-force.md
beacon hunting | kql-reference/32-hunting-network-and-beacons.md
save game to json | tracks/pocket-quest/18-l16-save-game.md
publish a package to pypi | python-reference/82-how-to-package-a-project.md
make my own shell | tracks/c-foundations/05-c05-minishell.md
encrypt passwords in a file | tracks/csharp-tools/04-t4-password-vault.md
responsive layout media queries | web-reference/44-css-responsive.md
test a rust program | rust-reference/27-testing.md
time zones | python-reference/33-datetime.md
sql injection | sql-reference/30-sql-injection-and-parameters.md
path finding | tracks/cinderdeep/05-d05-finding-the-way.md
backup and restore a database | sql-reference/33-migrations-and-backups.md
```
:::

:::solution tests/test_recall.py
```python
import json
import os

import pytest

from recall.cli import clean, main
from recall.index import Index
from recall.search import parse, search, snippet
from recall.words import words


@pytest.fixture
def notes(tmp_path):
    (tmp_path / "coffee.md").write_text("# Coffee\nGrind the beans. Water at 94 degrees.\n")
    (tmp_path / "tea.md").write_text("# Tea\nWater at 80 degrees. No coffee today.\n")
    (tmp_path / "garden").mkdir()
    (tmp_path / "garden" / "beans.txt").write_text("Water the beans in the morning, not at noon.\n")
    return tmp_path


def find(folder, text):
    index = Index()
    index.update(folder)
    return [hit.path for hit in search(index, parse(text), limit=10)]


@pytest.mark.parametrize("text, expected", [
    ("Café, CAFÉ!", ["cafe", "cafe"]),
    ("queries query", ["query", "query"]),
    ("class status analysis", ["class", "status", "analysis"]),
    ("cat concatenate", ["cat", "concatenate"]),
    ("C'est l'été", ["c", "est", "l", "ete"]),
    ("--- !!!", []),
])
def test_words(text, expected):
    assert words(text) == expected


def test_a_heading_beats_a_mention(notes):
    assert find(notes, "coffee") == ["coffee.md", "tea.md"]


def test_a_rare_word_beats_a_common_one(notes):
    assert find(notes, "water noon")[0] == "garden/beans.txt"


def test_a_phrase_needs_the_words_side_by_side(notes):
    assert set(find(notes, "water beans")) == {"coffee.md", "garden/beans.txt", "tea.md"}
    assert find(notes, '"water the beans"') == ["garden/beans.txt"]
    assert find(notes, '"beans the water"') == []


def test_unwanted_words(notes):
    assert find(notes, "coffee -tea") == ["coffee.md"]
    assert find(notes, 'water -"94 degrees" -"no coffee"') == ["garden/beans.txt"]


def test_only_changed_notes_are_read_again(notes):
    index = Index()
    assert index.update(notes).read == 3
    assert index.update(notes).read == 0
    (notes / "tea.md").write_text("# Tea\nOolong.\n")
    (notes / "coffee.md").unlink()
    changes = index.update(notes)
    assert (changes.read, changes.kept, changes.removed) == (1, 1, 1)
    assert [h.path for h in search(index, parse("oolong"))] == ["tea.md"]
    assert search(index, parse("coffee")) == []


def test_an_updated_index_equals_a_new_one(notes):
    updated = Index()
    updated.update(notes)
    (notes / "tea.md").write_text("Now about beans.")
    updated.update(notes)
    fresh = Index()
    fresh.update(notes)
    assert updated.notes == fresh.notes
    assert search(updated, parse("beans water")) == search(fresh, parse("beans water"))


def test_save_and_load(notes, tmp_path):
    index = Index()
    index.update(notes)
    index.save(tmp_path / "i.json")
    assert Index.load(tmp_path / "i.json").notes == index.notes


@pytest.mark.parametrize("content", ["", "{", "[]", '{"format": "recall/1"}', '{"format": "recall/0", "notes": {}}',
                                     '{"format": "recall/1", "notes": {"a": {"x": 1}}}', '{"format": "recall/1", "notes": [1]}'])
def test_a_damaged_index_is_only_a_slow_start(notes, content, capsys):
    (notes / ".recall.json").write_text(content)
    assert main([str(notes), "oolong"]) == 1
    assert main([str(notes), "beans"]) == 0
    assert json.loads((notes / ".recall.json").read_text())["format"] == "recall/1"


def test_a_note_that_cannot_be_read_is_reported(notes, capsys):
    (notes / "photo.txt").write_bytes(b"\xff\xfe\x00")
    assert main([str(notes), "beans"]) == 0
    assert "skipped photo.txt" in capsys.readouterr().err


def test_snippet_shows_the_best_line():
    text = "Water.\n" + "x " * 80 + "hot Water for tea\nTea."
    line, spots = snippet(text, ["water", "tea"])
    assert [line[a:b] for a, b in spots] == ["Water", "tea"] and len(line) <= 90


def test_notes_cannot_send_commands_to_the_terminal(notes, capsys):
    (notes / "evil.md").write_text("# \x1b[2Jbeans\nbeans \x1b]0;hello\x07\n")
    main([str(notes), "beans"])
    assert "\x1b" not in capsys.readouterr().out and clean("a\x1b[2Jb") == "a [2Jb"


def test_the_index_never_loses_the_old_version(notes, monkeypatch):
    index = Index()
    index.update(notes)
    index.save(notes / "i.json")
    before = (notes / "i.json").read_bytes()

    def no_space(*args):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "replace", no_space)
    with pytest.raises(OSError):
        Index().save(notes / "i.json")
    assert (notes / "i.json").read_bytes() == before and not list(notes.glob(".i.json.*"))
```

```text
$ uv run pytest
........................                                                 [100%]
24 passed in 0.09s
```
:::

`src/recall/words.py` is complete in step 2.

> [!CHALLENGE]
> Write ten questions of your own for your own notes, with the page you want for each. Run `evaluate.py`, look at the worst miss, and find out *why* it's a miss before you change anything. Then try one idea: more points for words in the title, for words that stand close together, or for notes you changed recently. Keep it only if the number goes up.

## Quick reference

| Need | Use |
|---|---|
| Compare without case | `text.casefold()` |
| Take off accents | `unicodedata.normalize("NFKD", text)`, then drop `combining` characters |
| All words with their positions | `re.finditer(r"\w+", text)` and `m.span()` |
| Which notes have this word? | a dictionary from word to notes |
| Best first, ties in a fixed order | `sort(key=lambda h: (-h.score, h.path))` |
| Remove repeats, keep the order | `list(dict.fromkeys(items))` |
| Similar words | `difflib.get_close_matches(word, words)` |
| Has a file changed? | `stat().st_mtime_ns` and `st_size` |

## Self-check

**Q1.** What does an inverted index store, and why is it fast?

:::answer
For each word, the notes that have it. A search looks up only the words in the question, so the time depends on how many notes match and not on how much text there is.
:::

**Q2.** Note A has "backup" 40 times in 20,000 words. Note B has it 6 times in 400 words. Which one gets more points for it?

:::answer
Note B. Repeats count less and less, so 40 isn't worth much more than 6, and A is held back for its length.
:::

**Q3.** Why write the questions down before you look at the results?

:::answer
Once you've seen the results, it's easy to decide that the first one is what you wanted. The list has to say what's right without knowing what the program says.
:::

**Q4.** Somebody edits a note and the new text has the same number of bytes. Does `recall` notice?

:::answer
Yes, because the time of the change is different. It would only miss a change that keeps the size **and** sets the old time again, which some copying tools do. Deleting `.recall.json` always helps, because it can be made again from the notes.
:::

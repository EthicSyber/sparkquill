---
title: "S8: Search a document library"
group: "Part 4: Scale and safety"
summary: Build search for a folder of Markdown notes with SQLite FTS5 and PostgreSQL full-text search - ranking, snippets, prefix matches and keeping the index up to date.
---
## What you'll build

A search box looks simple: type a few words, get the best matches first, with the matching words highlighted. In this module you'll build one, in plain SQL, on both engines.

The project is **notesearch**, a small command-line tool that indexes a folder of Markdown notes and searches it:

```text
$ python3 notesearch.py index notes
indexed: 24 new, 0 changed, 0 removed, 0 unchanged
$ python3 notesearch.py search ssh password
  4.01  ssh-hardening.md         Hardening an SSH server
        Turn off [password] logins once your key works: set `PasswordAuthentication…
  2.63  log-reading.md           Reading logs quickly
        …For [SSH], failed logins appear as "Failed [password]" lines in…
  2.61  regex.md                 Regular expressions in a hurry
        …Failed [password] .* from ([0-9.]+)'` finds failed [SSH] logins. Test…
(3 found)
```

Add `--pg dbname=notes` and the same commands run on PostgreSQL. Run `index` again after editing notes and it updates only what changed.

## What you'll learn

- Why `LIKE '%word%'` can't scale, and what an **inverted index** is
- SQLite **FTS5**: virtual tables, `MATCH`, `bm25()` ranking and `snippet()`
- PostgreSQL full-text search: **`tsvector`**, **`tsquery`**, **GIN** indexes, `ts_rank()` and `ts_headline()`
- **Stemming** and **stop words**: why "restoring" finds "restored"
- Keeping the index in step with the data: **triggers** in SQLite, a **generated column** in PostgreSQL
- Turning a search box into a **safe** query
- Substrings and typos with **trigrams**

You need SQLite 3.38+ and Python 3.12+. For the PostgreSQL half you need PostgreSQL 15+ and `psycopg` (installed in [S6](/tracks/sql-foundations/s06-postgresql-for-apps)).

> [!NOTE]
> FTS5 is built into the SQLite that comes with Python, macOS and the common Linux distributions. To check yours, run `SELECT sqlite_compileoption_used('ENABLE_FTS5');` in the `sqlite3` shell. It prints `1` when FTS5 is there.

## Step 1: the notes, and why LIKE isn't enough

The library is a folder of 24 short Markdown notes on running servers: SSH, backups, TLS, cron, logs and more. Each file starts with a `# Title` line. You'll find them all at the end of the project solution. One of them:

```markdown
# Backups that work

Keep three copies of important data, on two kinds of storage, with one copy off site. A backup you have never restored is a hope, not a backup: test a restore on a schedule.

For databases, use the database's own tool (`pg_dump`, or SQLite's `.backup`) rather than copying files while the database is running.
```

Start with a plain table, one row per note:

```sql
CREATE TABLE notes (
    id      INTEGER PRIMARY KEY,
    path    TEXT NOT NULL UNIQUE,      -- file name inside the notes folder
    title   TEXT NOT NULL,
    body    TEXT NOT NULL,
    sha256  TEXT NOT NULL              -- of the file, to skip unchanged notes
) STRICT;
```

The obvious search is `LIKE`:

```text
sqlite> SELECT path, title FROM notes WHERE body LIKE '%running%';
┌────────────────────┬────────────────────────┐
│        path        │         title          │
├────────────────────┼────────────────────────┤
│ backups.md         │ Backups that work      │
│ docker.md          │ Containers in practice │
│ postgres-vacuum.md │ PostgreSQL vacuum      │
└────────────────────┴────────────────────────┘
sqlite> EXPLAIN QUERY PLAN SELECT path FROM notes WHERE body LIKE '%running%';
QUERY PLAN
`--SCAN notes
```

It works, and it has three problems:

1. **It reads every row.** An index on `body` is sorted from the first character, so it can help with `LIKE 'running%'`, but a pattern that starts with `%` could match anywhere. That's a `SCAN`, every time. With 24 notes nobody notices; with 2 million documents every search reads all of them (you saw what that costs in [S7](/tracks/sql-foundations/s07-performance)).
2. **It matches characters, not words.** It misses "runs" and "run", which a person searching for "running" wants. It would also find "rerunning", and searching for `cat` finds "certificate" and "location".
3. **It can't rank.** Every match is equally good, so a note *about* the topic is listed next to one that mentions it once in passing.

A search engine solves all three with an **inverted index**: a list of every word, and for each word, the documents (and positions) where it appears. It works like the index at the back of a book. Finding "backup" is then one lookup, however many documents there are, and the counts it stores are what ranking is built on.

Both engines can build one. SQLite calls it **FTS5** (full-text search, version 5); PostgreSQL has **full-text search** built in.

## Step 2: an FTS5 table in SQLite

An FTS5 table is a **virtual table**: it looks like a table, but a module (here `fts5`) decides how its rows are stored and searched.

```sql
CREATE VIRTUAL TABLE notes_fts USING fts5(
    title, body,
    content = 'notes', content_rowid = 'id',
    tokenize = 'porter unicode61 remove_diacritics 2'
);
```

- **`title, body`**: the columns to index. FTS5 columns have no types; everything is text.
- **`content = 'notes', content_rowid = 'id'`**: an **external content** table. FTS5 keeps only the index, and reads the text itself from `notes` when it needs it (for snippets, say). Without these two options it would store a second copy of every note.
- **`tokenize`**: how text is split into words (**tokens**). `unicode61` splits on anything that isn't a letter or digit and lowercases. `remove_diacritics 2` makes "café" and "cafe" the same word. **`porter`** applies the Porter **stemmer**, which cuts English words down to a common stem: "backups" becomes "backup", and "running" and "runs" both become "run", so they match each other.

You search it with **`MATCH`**:

```text
sqlite> SELECT path FROM notes_fts JOIN notes ON notes.id = notes_fts.rowid
   ...> WHERE notes_fts MATCH 'running' ORDER BY path;
┌────────────────────┐
│        path        │
├────────────────────┤
│ backups.md         │
│ cron.md            │
│ docker.md          │
│ postgres-vacuum.md │
│ systemd-timers.md  │
└────────────────────┘
sqlite> EXPLAIN QUERY PLAN SELECT rowid FROM notes_fts WHERE notes_fts MATCH 'running';
QUERY PLAN
`--SCAN notes_fts VIRTUAL TABLE INDEX 0:M2
```

Five notes instead of three: the stemmer matched "runs" in cron.md and systemd-timers.md too. The plan says `SCAN ... VIRTUAL TABLE INDEX`: SQLite hands the `MATCH` to FTS5, which answers it from its own index, not by reading the notes. The `rowid` of each FTS row is the `id` of its note, which is how the join gets the path back.

The text after `MATCH` is a small query language of its own:

| Query | Finds notes with |
|---|---|
| `ssh password` | both words, anywhere (`AND` is implied) |
| `ssh OR scp` | either word |
| `ssh NOT key` | "ssh" but not "key" |
| `"failed password"` | the phrase, words next to each other |
| `cert*` | a word starting with "cert" |
| `title:ssh` | "ssh" in the title column |
| `NEAR(backup restore, 5)` | both words, at most 5 words apart |

```text
sqlite> SELECT rowid FROM notes_fts WHERE notes_fts MATCH '"failed password"';
┌───────┐
│ rowid │
├───────┤
│ 10    │
│ 17    │
└───────┘
sqlite> SELECT rowid FROM notes_fts WHERE notes_fts MATCH 'NEAR(backup restore, 5)';
┌───────┐
│ rowid │
├───────┤
│ 1     │
└───────┘
```

> [!TIP]
> The [SQLite FTS5 documentation](https://sqlite.org/fts5.html) lists every query operator and table option. It's long, but section 3 (the query syntax) is worth reading once.

## Step 3: keeping the index in step

An external content table doesn't watch `notes` by itself. When a note is added, changed or removed, the FTS index has to be told, and **triggers** (see [views and triggers](/sql-reference/views-and-triggers)) do it inside the same transaction:

```sql
CREATE TRIGGER notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts (rowid, title, body) VALUES (new.id, new.title, new.body);
END;
CREATE TRIGGER notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts (notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
END;
CREATE TRIGGER notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts (notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
    INSERT INTO notes_fts (rowid, title, body) VALUES (new.id, new.title, new.body);
END;
```

The odd-looking `INSERT INTO notes_fts (notes_fts, ...) VALUES ('delete', ...)` is how FTS5 takes **commands**: you insert into a hidden column that has the table's own name. The `'delete'` command removes a row from the index, and it needs the row's **old** text, because the index is organised by word: FTS5 has to know which words to take the row out of. That's why an update is a delete with the old values followed by an insert with the new ones.

With the triggers in place, ordinary SQL on `notes` keeps search correct:

```text
sqlite> UPDATE notes SET body = body || ' Turn on OCSP stapling in the web server.'
   ...> WHERE path = 'tls-certificates.md';
sqlite> SELECT path FROM notes_fts JOIN notes ON notes.id = notes_fts.rowid WHERE notes_fts MATCH 'ocsp';
┌─────────────────────┐
│        path         │
├─────────────────────┤
│ tls-certificates.md │
└─────────────────────┘
sqlite> DELETE FROM notes WHERE path = 'tls-certificates.md';
sqlite> SELECT count(*) AS hits FROM notes_fts WHERE notes_fts MATCH 'ocsp';
┌──────┐
│ hits │
├──────┤
│ 0    │
└──────┘
```

> [!PITFALL]
> If the index and the table drift apart, an external content table gives wrong answers without any error. Drop the update trigger, change a note, and a search for "restore" still returns backups.md even though its body is now "Moved to the wiki.". The check that compares the index with the table catches it:
>
> ```text
> sqlite> INSERT INTO notes_fts (notes_fts, rank) VALUES ('integrity-check', 1);
> Runtime error: database disk image is malformed (11)
> ```
>
> The file isn't actually damaged. The message means the index doesn't match `notes`. Fix it with `INSERT INTO notes_fts (notes_fts) VALUES ('rebuild');`, which builds the whole index again from the table, and put the trigger back.

## Step 4: rank and highlight

A search with many matches needs the best first. FTS5 ranks with **BM25**, the standard formula used by most search engines. Roughly, a match scores higher when:

- the word is **rare** across all documents (matching "fail2ban" means more than matching "the"),
- it appears **more often** in this document,
- the document is **short** (one mention in a paragraph beats one mention in a book).

`bm25(notes_fts)` returns the score as a **negative** number, so that `ORDER BY bm25(...)` (smallest first) puts the best match on top. You can weight the columns: `bm25(notes_fts, 10.0, 1.0)` counts a match in the title (the first column) ten times as much as one in the body. Compare the two for "ssh":

```text
sqlite> SELECT n.path, round(bm25(notes_fts), 2) AS plain, round(bm25(notes_fts, 10.0, 1.0), 2) AS weighted
   ...> FROM notes_fts JOIN notes AS n ON n.id = notes_fts.rowid
   ...> WHERE notes_fts MATCH 'ssh' ORDER BY weighted;
┌──────────────────┬───────┬──────────┐
│       path       │ plain │ weighted │
├──────────────────┼───────┼──────────┤
│ ssh-keys.md      │ -2.11 │ -2.53    │
│ ssh-hardening.md │ -1.57 │ -2.44    │
│ log-reading.md   │ -1.31 │ -1.31    │
│ regex.md         │ -1.31 │ -1.31    │
│ firewall.md      │ -1.26 │ -1.26    │
└──────────────────┴───────┴──────────┘
```

The two notes with SSH in the title pull further ahead; the notes that only mention SSH in the body don't change.

**`snippet()`** cuts a short piece of text around the matches and marks them:

```text
sqlite> SELECT n.path, snippet(notes_fts, 1, '[', ']', '…', 8) AS snippet
   ...> FROM notes_fts JOIN notes AS n ON n.id = notes_fts.rowid
   ...> WHERE notes_fts MATCH 'restore';
┌────────────┬───────────────────────────────────────────┐
│    path    │                  snippet                  │
├────────────┼───────────────────────────────────────────┤
│ backups.md │ …A backup you have never [restored] is a… │
└────────────┴───────────────────────────────────────────┘
```

The arguments are the column number (`1` is `body`), the text to put before and after each match, the text that marks cut-off ends, and the most words to show (up to 64). A web page would use `'<mark>'` and `'</mark>'`, but then the note's own text has to be HTML-escaped first, or a note containing `<script>` becomes part of your page.

## Step 5: a search box is user input

Whatever a person types into a search box ends up after `MATCH`. It's passed as a parameter, so it can't change your SQL (see [SQL injection and parameters](/sql-reference/sql-injection-and-parameters)), but it *is* parsed by FTS5's own query language, and ordinary text often isn't valid there:

```text
sqlite> SELECT rowid FROM notes_fts WHERE notes_fts MATCH 'rm -rf';
Runtime error: no such column: rf
sqlite> SELECT rowid FROM notes_fts WHERE notes_fts MATCH 'what''s new?';
Runtime error: fts5: syntax error near "'"
```

A search box that shows a database error for an apostrophe is broken, and one that lets people write `NEAR(...)` and column filters may be slow or surprising. notesearch takes control: it accepts only words made of letters and digits, each optionally ending in `*`, and builds the query itself, putting every word in double quotes so FTS5 takes it literally:

```python
WORD = re.compile(r"^(\w+)(\*?)$")


def words(query):
    """Split a search into (word, is_prefix) pairs, refusing anything else, so user input
    can never become query syntax."""
    out = []
    for token in query.split():
        m = WORD.match(token)
        if not m:
            raise SearchError(f"search for words (letters and digits), optionally ending in *: {token!r}")
        out.append((m.group(1).lower(), bool(m.group(2))))
    if not out:
        raise SearchError("nothing to search for")
    return out

# SQLite: ssh cert*  ->  "ssh" "cert"*
fts = " ".join(f'"{w}"' + ("*" if prefix else "") for w, prefix in words(query))
```

```text
$ python3 notesearch.py search 'rm -rf /'
notesearch: search for words (letters and digits), optionally ending in *: '-rf'
```

A clear message instead of a database error. A friendlier tool could drop the punctuation and search for "rm" and "rf"; what matters is that *you* decide.

## Step 6: full-text search in PostgreSQL

PostgreSQL's version has two types:

- a **`tsvector`** is a document turned into its search form: a sorted list of normalised words (**lexemes**) with their positions,
- a **`tsquery`** is a search: lexemes joined with `&` (and), `|` (or), `!` (not) and `<->` (followed by).

The `@@` operator asks "does this vector match this query?":

```text
notes=# SELECT to_tsvector('english', 'Backups that work: test a restore on a schedule');
                     to_tsvector
-----------------------------------------------------
 'backup':1 'restor':6 'schedul':9 'test':4 'work':3
(1 row)

notes=# SELECT to_tsquery('english', 'backups & restoring');
     to_tsquery
---------------------
 'backup' & 'restor'
(1 row)

notes=# SELECT to_tsvector('english', 'A backup you have never restored') @@ to_tsquery('english', 'backups & restoring') AS matches;
 matches
---------
 t
(1 row)
```

`'english'` names a **text search configuration**: English stemming, and a list of **stop words** ("that", "a", "on") that are too common to be worth indexing, which is why the vector has no entry for them. SQLite's FTS5 keeps every word, stop words included.

To search the notes, store each note's vector in the table. A **generated column** (`STORED`) is computed by PostgreSQL on every insert and update, so it can never drift from the text, and no trigger is needed:

```sql
-- schema-pg.sql: notes and their full-text search (PostgreSQL 15+)

CREATE EXTENSION IF NOT EXISTS pg_trgm;   -- trigram similarity, for misspelled searches

CREATE TABLE notes (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    path    text NOT NULL UNIQUE,
    title   text NOT NULL,
    body    text NOT NULL,
    sha256  text NOT NULL,
    -- the searchable form of the note, kept up to date by PostgreSQL itself:
    -- title words weigh more (A) than body words (B)
    search  tsvector GENERATED ALWAYS AS (
                setweight(to_tsvector('english', title), 'A') ||
                setweight(to_tsvector('english', body), 'B')) STORED
);
CREATE INDEX notes_search ON notes USING gin (search);
-- trigram indexes: misspelled titles (fuzzy) and substrings anywhere in a note (contains)
CREATE INDEX notes_title_trgm ON notes USING gin (title gin_trgm_ops);
CREATE INDEX notes_text_trgm ON notes USING gin ((title || ' ' || body) gin_trgm_ops);
```

`setweight()` labels each lexeme A, B, C or D. Here title words are A and body words are B, and the ranking functions count A matches more. The **GIN** (generalized inverted index) index on `search` is PostgreSQL's inverted index. (The two trigram indexes are for Step 7.)

```text
notes=# SELECT path, left(search::text, 70) AS search FROM notes WHERE path = 'backups.md';
    path    |                                 search
------------+------------------------------------------------------------------------
 backups.md | 'backup':1A,21B,31B,51B 'copi':6B,17B,54B 'data':9B 'databas':39B,42B,
(1 row)
```

With 24 short notes, the planner rightly reads the whole table; turning sequential scans off for one query shows the plan you'd get with a big table:

```text
notes=# EXPLAIN SELECT path FROM notes WHERE search @@ to_tsquery('english', 'restore');
                      QUERY PLAN
-------------------------------------------------------
 Seq Scan on notes  (cost=0.00..15.25 rows=2 width=32)
   Filter: (search @@ '''restor'''::tsquery)
(2 rows)

notes=# SET enable_seqscan = off;
SET
notes=# EXPLAIN SELECT path FROM notes WHERE search @@ to_tsquery('english', 'restore');
                                 QUERY PLAN
----------------------------------------------------------------------------
 Bitmap Heap Scan on notes  (cost=17.06..22.41 rows=2 width=32)
   Recheck Cond: (search @@ '''restor'''::tsquery)
   ->  Bitmap Index Scan on notes_search  (cost=0.00..17.06 rows=2 width=0)
         Index Cond: (search @@ '''restor'''::tsquery)
(4 rows)
```

(`enable_seqscan = off` is for looking at plans only. Never leave it set.)

**`ts_rank()`** scores a match, using the weights, and **`ts_headline()`** does what `snippet()` does:

```text
notes=# SELECT path, round(ts_rank(search, q)::numeric, 2) AS rank,
notes-#        ts_headline('english', body, q, 'StartSel=[, StopSel=], MaxWords=10, MinWords=5') AS headline
notes-# FROM notes, to_tsquery('english', 'restore') AS q
notes-# WHERE search @@ q ORDER BY rank DESC;
    path    | rank |              headline
------------+------+------------------------------------
 backups.md | 0.30 | [restored] is a hope, not a backup
(1 row)
```

`ts_rank()` returns a positive number where bigger is better, so this one sorts `DESC`. Its scale is different from SQLite's BM25 (it's a different formula), so compare scores only within one engine.

`to_tsquery()` has the same problem as `MATCH` with raw input:

```text
notes=# SELECT to_tsquery('english', 'rm -rf');
ERROR:  syntax error in tsquery: "rm -rf"
```

PostgreSQL also has two functions that accept *any* text and never fail: **`plainto_tsquery()`** ANDs all the words, and **`websearch_to_tsquery()`** understands the syntax people type into web search engines (quotes for a phrase, `-` to exclude, `or`):

```text
notes=# SELECT plainto_tsquery('english', 'ssh password logins'),
notes-#        websearch_to_tsquery('english', '"failed password" -root or ssh');
       plainto_tsquery        |          websearch_to_tsquery
------------------------------+-----------------------------------------
 'ssh' & 'password' & 'login' | 'fail' <-> 'password' & !'root' | 'ssh'
(1 row)
```

Neither supports prefix search, so notesearch uses its own `words()` again and builds a `to_tsquery` string from checked words: `ssh & cert:*`.

### The same search, two answers

Run the project's session on both engines and most results agree. One doesn't:

```text
$ python3 notesearch.py search backup                   # SQLite
  3.05  backups.md               Backups that work
  1.55  systemd-timers.md        Systemd timers
  1.51  cron.md                  Scheduling jobs with cron
  1.48  disk-full.md             When the disk is full
(4 found)
$ python3 notesearch.py --pg dbname=notes search backup
  0.71  backups.md               Backups that work
  0.24  disk-full.md             When the disk is full
(2 found)
```

(snippets left out). PostgreSQL's parser is smarter about some kinds of text, and that's the difference:

```text
notes=# SELECT alias, token FROM ts_debug('english', 'runs /usr/local/bin/backup.sh at 02:30');
   alias   |          token
-----------+--------------------------
 asciiword | runs
 blank     |
 file      | /usr/local/bin/backup.sh
 blank     |
 asciiword | at
 blank     |
 uint      | 02
 blank     | :
 uint      | 30
(9 rows)
```

It recognises `/usr/local/bin/backup.sh` as one **file path** token, so "backup" on its own doesn't match it (cron.md and systemd-timers.md only mention backup inside `backup.sh` and `backup.service`). SQLite's `unicode61` splits on every `/` and `.`, so it does. Neither is wrong; they're different choices. When results surprise you, look at how the text was split: `ts_debug()` in PostgreSQL, and in SQLite the `fts5vocab` table from Practice 3.

## Step 7: substrings and typos with trigrams

Word search can't find part of a word. "cert" isn't a word in any note, so FTS5 finds nothing for it, and only the prefix query `cert*` works:

```text
sqlite> SELECT path FROM notes_fts JOIN notes ON notes.id = notes_fts.rowid WHERE notes_fts MATCH 'cert';
sqlite> SELECT path FROM notes_fts JOIN notes ON notes.id = notes_fts.rowid WHERE notes_fts MATCH 'cert*';
┌─────────────────────┐
│        path         │
├─────────────────────┤
│ tls-certificates.md │
└─────────────────────┘
```

For "contains this text anywhere" (part of a file name, an error code, a hostname), both engines use **trigrams**: every run of three characters. A **trigram index** lists, for each trigram, the rows that contain it, so a substring search looks up the substring's trigrams and checks only the rows that have them all.

In SQLite it's a second FTS5 table with the **`trigram`** tokenizer (and the same three triggers):

```sql
CREATE VIRTUAL TABLE notes_tri USING fts5(
    title, body,
    content = 'notes', content_rowid = 'id',
    tokenize = 'trigram'
);
```

```text
sqlite> SELECT path FROM notes_tri JOIN notes ON notes.id = notes_tri.rowid WHERE notes_tri MATCH 'cert' ORDER BY path;
┌─────────────────────┐
│        path         │
├─────────────────────┤
│ tls-certificates.md │
└─────────────────────┘
```

A trigram table also speeds up `LIKE` and `GLOB` on its own columns (`WHERE notes_tri.body LIKE '%cert%'`). The search text needs at least 3 characters; with fewer there are no trigrams to look up.

In PostgreSQL the **`pg_trgm`** extension adds a trigram operator class for GIN indexes, and with it `LIKE` and `ILIKE` (case-insensitive `LIKE`) can use an index even when the pattern starts with `%`:

```text
notes=# EXPLAIN SELECT path FROM notes WHERE (title || ' ' || body) ILIKE '%cert%';
                                  QUERY PLAN
-------------------------------------------------------------------------------
 Bitmap Heap Scan on notes  (cost=89.47..96.59 rows=3 width=32)
   Recheck Cond: (((title || ' '::text) || body) ~~* '%cert%'::text)
   ->  Bitmap Index Scan on notes_text_trgm  (cost=0.00..89.47 rows=3 width=0)
         Index Cond: (((title || ' '::text) || body) ~~* '%cert%'::text)
(4 rows)
```

(again with `enable_seqscan = off`). The condition has to be written exactly like the indexed expression, `title || ' ' || body`, for the index to be used.

Trigrams also measure how **alike** two strings are: the share of trigrams they have in common. That catches **typos**, which no amount of stemming will:

```text
notes=# SELECT show_trgm('cert');
          show_trgm
-----------------------------
 {"  c"," ce",cer,ert,"rt "}
(1 row)

notes=# SELECT round(similarity('certficate', 'TLS certificates')::numeric, 2) AS similarity,
notes-#        round(word_similarity('certficate', 'TLS certificates')::numeric, 2) AS word_similarity;
 similarity | word_similarity
------------+-----------------
       0.40 |            0.57
(1 row)
```

`similarity()` compares the whole strings; **`word_similarity()`** asks how well the first string matches the best-matching *part* of the second, which suits a short search against a longer title. The operator `a <% b` is true when `word_similarity(a, b)` reaches the threshold `pg_trgm.word_similarity_threshold` (default 0.6), and it can use the trigram index on `title`. notesearch lowers the threshold to 0.4 for one transaction with `SET LOCAL`:

```text
$ python3 notesearch.py --pg dbname=notes fuzzy certficate
  0.57  tls-certificates.md      TLS certificates
(1 found)
```

SQLite has no built-in similarity function, so notesearch's `fuzzy` command is PostgreSQL only, and says so.

> [!NOTE]
> Which to use? **Full-text** search for words and topics: ranked, stemmed, the normal search box. **Trigrams** for substrings, identifiers and typos. Many apps use both: full text first, and if it finds nothing, "did you mean" from trigram similarity.

## Step 8: indexing a folder

The last piece is getting files into the table. Reading all 24 notes on every run would be fine; reading 20,000 wouldn't. notesearch stores a SHA-256 hash of each file and, on each run, compares:

- a file it hasn't seen is **inserted**,
- a file whose hash changed is **updated**,
- a row whose file is gone is **deleted**,
- everything else is skipped.

All of it runs in one transaction, so a search never sees a half-finished reindex, and the triggers (SQLite) or the generated column (PostgreSQL) keep the search index right without any extra code:

```text
$ echo "Back up the firewall rules with ufw's own files in /etc/ufw before changing them." >> notes/firewall.md
$ rm notes/dns-basics.md
$ python3 notesearch.py index notes
indexed: 0 new, 1 changed, 1 removed, 22 unchanged
```

The same SQL runs on both engines. The only difference is the parameter marker (`?` in `sqlite3`, `%s` in psycopg), which each store class sets as `mark`.

> [!TIP]
> FTS5 stores its index as many small pieces and merges them as it goes. After a big load, `INSERT INTO notes_fts (notes_fts) VALUES ('optimize');` merges them all into one, which makes searches a little faster. PostgreSQL's GIN index has a similar pending list that `VACUUM` (and autovacuum) cleans up.

## Practice

**1.** Search titles only: find the notes with "ssh" in the **title**, in both engines.

:::hint
FTS5 has a column filter in its query syntax. In PostgreSQL, the title words carry weight A, and a `tsquery` lexeme can be limited to weights.
:::

:::solution
```text
sqlite> SELECT path FROM notes_fts JOIN notes ON notes.id = notes_fts.rowid WHERE notes_fts MATCH 'title:ssh' ORDER BY path;
┌──────────────────┐
│       path       │
├──────────────────┤
│ ssh-hardening.md │
│ ssh-keys.md      │
└──────────────────┘
```

```text
notes=# SELECT path FROM notes WHERE search @@ to_tsquery('english', 'ssh:A') ORDER BY path;
       path
------------------
 ssh-hardening.md
 ssh-keys.md
(2 rows)
```

`ssh:A` matches the lexeme only where it has weight A, which `setweight()` gave to title words. `ssh:AB` would accept either.
:::

**2.** unicode.md mentions "café". SQLite finds it when you search for `cafe`; PostgreSQL finds nothing. Make PostgreSQL ignore accents too.

:::hint
The `unaccent` extension provides a dictionary that removes accents. Make a copy of the `english` configuration that runs words through `unaccent` before stemming, and build the `search` column with it.
:::

:::solution
```sql
CREATE EXTENSION unaccent;
CREATE TEXT SEARCH CONFIGURATION english_unaccent (COPY = english);
ALTER TEXT SEARCH CONFIGURATION english_unaccent
    ALTER MAPPING FOR hword, hword_part, word WITH unaccent, english_stem;

-- a generated column's expression can't be changed in place: drop it and add it again
ALTER TABLE notes DROP COLUMN search;   -- drops the notes_search index too
ALTER TABLE notes ADD COLUMN search tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('english_unaccent', title), 'A') ||
    setweight(to_tsvector('english_unaccent', body), 'B')) STORED;
CREATE INDEX notes_search ON notes USING gin (search);
```

```text
notes=# SELECT to_tsvector('english', 'café'), to_tsvector('english_unaccent', 'café');
 to_tsvector | to_tsvector
-------------+-------------
 'café':1    | 'cafe':1
(1 row)

notes=# SELECT path FROM notes WHERE search @@ to_tsquery('english_unaccent', 'cafe');
    path
------------
 unicode.md
(1 row)
```

The mapping applies to the `word`, `hword` and `hword_part` token types (words with non-ASCII letters); plain ASCII words don't need it. The queries must use the same configuration, so `to_tsquery()` and `ts_headline()` in notesearch change to `'english_unaccent'` too. In a real app, put all of this in a migration.
:::

**3.** Which words appear in the most notes? Ask each engine's index directly. Why are the two lists so different?

:::hint
SQLite: the `fts5vocab` virtual table exposes an FTS5 index as rows. PostgreSQL: `ts_stat()` takes a query that returns `tsvector`s.
:::

:::solution
```text
sqlite> CREATE VIRTUAL TABLE temp.words USING fts5vocab(main, notes_fts, row);
sqlite> SELECT term, doc, cnt FROM temp.words ORDER BY doc DESC, cnt DESC, term LIMIT 5;
┌──────┬─────┬─────┐
│ term │ doc │ cnt │
├──────┼─────┼─────┤
│ a    │ 23  │ 76  │
│ and  │ 21  │ 40  │
│ the  │ 20  │ 46  │
│ on   │ 15  │ 28  │
│ with │ 13  │ 18  │
└──────┴─────┴─────┘
```

```text
notes=# SELECT word, ndoc, nentry FROM ts_stat('SELECT search FROM notes') ORDER BY ndoc DESC, nentry DESC, word LIMIT 5;
 word  | ndoc | nentry
-------+------+--------
 one   |   11 |     14
 file  |    9 |      9
 log   |    8 |     11
 chang |    7 |      7
 use   |    7 |      7
(5 rows)
```

`doc`/`ndoc` is the number of notes with the word; `cnt`/`nentry` is how many times it appears in all. FTS5 indexes every word, so the top of its list is "a", "and" and "the". PostgreSQL's `english` configuration drops stop words, so its list starts with real (stemmed) words. BM25 already gives very common words almost no weight, so keeping them costs FTS5 some disk space but doesn't spoil the ranking, and it lets phrase searches like `"the end"` work.
:::

## Project solution

> [!PROJECT]
> Build **notesearch**: one Python file that indexes a folder of Markdown notes into SQLite (FTS5 for words, trigrams for substrings) or PostgreSQL (a generated `tsvector` with a GIN index, plus `pg_trgm`), with `index`, `search`, `contains` and `fuzzy` commands, safe handling of whatever the user types, and a `check.sh` that runs the same session on both engines and compares the output with the expected files.

:::solution Project solution
```text
notesearch/
├── check.sh
├── expected-pg.txt
├── expected-sqlite.txt
├── notes/                  24 Markdown notes
├── notesearch.py
├── schema-pg.sql
├── schema-sqlite.sql
└── session.sh
```

`schema-sqlite.sql`:

```sql
-- schema-sqlite.sql: notes and their full-text index (SQLite 3.38+, FTS5)

CREATE TABLE notes (
    id          INTEGER PRIMARY KEY,
    path        TEXT NOT NULL UNIQUE,      -- file name inside the notes folder
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    sha256      TEXT NOT NULL              -- of the file, to skip unchanged notes
) STRICT;

-- An "external content" FTS5 table: it indexes notes' text without storing a second copy.
-- porter: "backups" and "backup" match; unicode61: case- and accent-insensitive words.
CREATE VIRTUAL TABLE notes_fts USING fts5(
    title, body,
    content = 'notes', content_rowid = 'id',
    tokenize = 'porter unicode61 remove_diacritics 2'
);

-- Keep the index in step with the table. FTS5 removes an entry with the special 'delete' command,
-- which needs the OLD values, so an UPDATE is a delete followed by an insert.
CREATE TRIGGER notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts (rowid, title, body) VALUES (new.id, new.title, new.body);
END;
CREATE TRIGGER notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts (notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
END;
CREATE TRIGGER notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts (notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
    INSERT INTO notes_fts (rowid, title, body) VALUES (new.id, new.title, new.body);
END;

-- Substring search ("cert" inside "certificates"): a second index with the trigram tokenizer.
CREATE VIRTUAL TABLE notes_tri USING fts5(
    title, body,
    content = 'notes', content_rowid = 'id',
    tokenize = 'trigram'
);
CREATE TRIGGER notes_tri_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_tri (rowid, title, body) VALUES (new.id, new.title, new.body);
END;
CREATE TRIGGER notes_tri_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_tri (notes_tri, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
END;
CREATE TRIGGER notes_tri_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_tri (notes_tri, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
    INSERT INTO notes_tri (rowid, title, body) VALUES (new.id, new.title, new.body);
END;
```

`schema-pg.sql` is in Step 6. `notesearch.py`:

```python
"""notesearch: index a folder of Markdown notes and search it, on SQLite or PostgreSQL.

    python3 notesearch.py [--pg DSN] [--db notes.db] index NOTES_FOLDER
    python3 notesearch.py ... search WORD [WORD ...] [--limit 5]   ranked, with a snippet
    python3 notesearch.py ... contains TEXT                       substring anywhere (3+ characters)
    python3 notesearch.py --pg DSN fuzzy WORDS                    titles that look like WORDS (PostgreSQL)

Search words are all required (AND). End a word with * to match its prefix: cert*
Without --pg it uses the SQLite file given by --db (default notes.db).
"""
import argparse
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORD = re.compile(r"^(\w+)(\*?)$")


class SearchError(Exception):
    pass


def read_note(path):
    """(title, body): the first '# ' line is the title, the rest is the body."""
    text = path.read_text(encoding="utf-8")
    lines = text.strip().splitlines()
    if not lines or not lines[0].startswith("# "):
        raise SearchError(f"{path.name}: the first line must be a '# Title'")
    return lines[0][2:].strip(), "\n".join(lines[1:]).strip()


def words(query):
    """Split a search into (word, is_prefix) pairs, refusing anything else, so user input
    can never become query syntax."""
    out = []
    for token in query.split():
        m = WORD.match(token)
        if not m:
            raise SearchError(f"search for words (letters and digits), optionally ending in *: {token!r}")
        out.append((m.group(1).lower(), bool(m.group(2))))
    if not out:
        raise SearchError("nothing to search for")
    return out


class Store:
    """The SQL for one engine. Subclasses set `mark` (the parameter placeholder)."""

    def index(self, folder):
        files = {p.name: p for p in sorted(Path(folder).glob("*.md"))}
        known = {path: digest for path, digest in self.execute("SELECT path, sha256 FROM notes")}
        counts = {"new": 0, "changed": 0, "removed": 0, "unchanged": 0}
        m = self.mark
        with self.transaction():
            for name, path in files.items():
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if known.get(name) == digest:
                    counts["unchanged"] += 1
                    continue
                title, body = read_note(path)
                if name in known:
                    self.execute(f"UPDATE notes SET title = {m}, body = {m}, sha256 = {m} WHERE path = {m}",
                                 (title, body, digest, name))
                    counts["changed"] += 1
                else:
                    self.execute(f"INSERT INTO notes (path, title, body, sha256) VALUES ({m}, {m}, {m}, {m})",
                                 (name, title, body, digest))
                    counts["new"] += 1
            for name in known.keys() - files.keys():
                self.execute(f"DELETE FROM notes WHERE path = {m}", (name,))
                counts["removed"] += 1
        return counts


class SQLiteStore(Store):
    mark = "?"

    def __init__(self, path):
        new = not Path(path).exists()
        self.conn = sqlite3.connect(path, autocommit=True)
        if new:
            self.conn.executescript((HERE / "schema-sqlite.sql").read_text(encoding="utf-8"))

    def execute(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

    def transaction(self):
        return Transaction(self.conn)

    def search(self, query, limit):
        # Each word in double quotes is taken literally by FTS5; a * after the quotes makes it a prefix.
        fts = " ".join(f'"{w}"' + ("*" if prefix else "") for w, prefix in words(query))
        return self.execute(
            """SELECT n.path, n.title,
                      snippet(notes_fts, 1, '[', ']', '…', 10),
                      round(-bm25(notes_fts, 10.0, 1.0), 2)
               FROM notes_fts JOIN notes AS n ON n.id = notes_fts.rowid
               WHERE notes_fts MATCH ?
               ORDER BY bm25(notes_fts, 10.0, 1.0), n.path
               LIMIT ?""", (fts, limit))

    def contains(self, text):
        if len(text) < 3:
            raise SearchError("contains needs at least 3 characters")
        return self.execute(
            """SELECT n.path, n.title FROM notes_tri JOIN notes AS n ON n.id = notes_tri.rowid
               WHERE notes_tri MATCH ? ORDER BY n.path""", ('"' + text.replace('"', '""') + '"',))

    def fuzzy(self, text):
        raise SearchError("fuzzy needs PostgreSQL's pg_trgm: use --pg")


class PgStore(Store):
    mark = "%s"

    def __init__(self, dsn):
        import psycopg
        self.conn = psycopg.connect(dsn, autocommit=True)
        exists = self.conn.execute("SELECT to_regclass('notes')").fetchone()[0]
        if exists is None:
            self.conn.execute((HERE / "schema-pg.sql").read_text(encoding="utf-8"))

    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        return cur.fetchall() if cur.description else []

    def transaction(self):
        return self.conn.transaction()

    def search(self, query, limit):
        # words() allows only letters and digits, so this string is safe tsquery syntax
        tsq = " & ".join(w + (":*" if prefix else "") for w, prefix in words(query))
        return self.execute(
            """SELECT path, title,
                      ts_headline('english', body, q,
                                  'StartSel=[, StopSel=], MaxWords=12, MinWords=6, MaxFragments=1, FragmentDelimiter=…'),
                      round(ts_rank(search, q)::numeric, 2)
               FROM notes, to_tsquery('english', %s) AS q
               WHERE search @@ q
               ORDER BY ts_rank(search, q) DESC, path
               LIMIT %s""", (tsq, limit))

    def contains(self, text):
        if len(text) < 3:
            raise SearchError("contains needs at least 3 characters")
        pattern = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        return self.execute("SELECT path, title FROM notes WHERE (title || ' ' || body) ILIKE %s ORDER BY path",
                            (pattern,))

    def fuzzy(self, text):
        with self.conn.transaction():
            # <% matches when word_similarity reaches this threshold (default 0.6: too strict for typos)
            self.execute("SET LOCAL pg_trgm.word_similarity_threshold = 0.4")
            return self.execute(
                """SELECT path, title, round(word_similarity(%s, title)::numeric, 2) AS score
                   FROM notes WHERE %s <%% title
                   ORDER BY score DESC, path LIMIT 5""", (text, text))


class Transaction:
    """BEGIN ... COMMIT for the SQLite connection (psycopg has its own)."""

    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        self.conn.execute("BEGIN")

    def __exit__(self, kind, value, tb):
        self.conn.execute("ROLLBACK" if kind else "COMMIT")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="notesearch", description="Search a folder of Markdown notes.")
    parser.add_argument("--db", default="notes.db", help="SQLite file (default notes.db)")
    parser.add_argument("--pg", metavar="DSN", help="use PostgreSQL, e.g. --pg dbname=notes")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("index").add_argument("folder")
    p = sub.add_parser("search")
    p.add_argument("words", nargs="+")
    p.add_argument("--limit", type=int, default=5)
    sub.add_parser("contains").add_argument("text")
    sub.add_parser("fuzzy").add_argument("text")
    args = parser.parse_args(argv)

    store = PgStore(args.pg) if args.pg else SQLiteStore(args.db)
    try:
        if args.command == "index":
            c = store.index(args.folder)
            print(f"indexed: {c['new']} new, {c['changed']} changed, {c['removed']} removed, {c['unchanged']} unchanged")
        elif args.command == "search":
            rows = store.search(" ".join(args.words), args.limit)
            for path, title, snippet, score in rows:
                print(f"{score:>6}  {path:<24} {title}\n        {' '.join(snippet.split())}")
            print(f"({len(rows)} found)")
        elif args.command == "contains":
            rows = store.contains(args.text)
            for path, title in rows:
                print(f"{path:<24} {title}")
            print(f"({len(rows)} found)")
        elif args.command == "fuzzy":
            rows = store.fuzzy(args.text)
            for path, title, score in rows:
                print(f"{score:>6}  {path:<24} {title}")
            print(f"({len(rows)} found)")
        return 0
    except SearchError as err:
        print(f"notesearch: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

`session.sh` indexes a temporary copy of the notes, runs a set of searches, edits one note and deletes another, and searches again:

```bash
#!/bin/sh
# session.sh sqlite|pg - index a copy of notes/, search it, change two notes, and search again.
# For pg, set PGDSN (default dbname=notes_check) and PYTHON to an interpreter with psycopg.
set -u
cd "$(dirname "$0")"
py=${PYTHON:-python3}
work=$(mktemp -d)
cp notes/*.md "$work"/
if [ "$1" = pg ]; then
    dsn=${PGDSN:-dbname=notes_check}
    psql -X -q -d "${dsn#dbname=}" -c "DROP TABLE IF EXISTS notes" 2>/dev/null
    ns() { "$py" notesearch.py --pg "$dsn" "$@" 2>&1; }
else
    rm -f "$work.db"
    ns() { "$py" notesearch.py --db "$work.db" "$@" 2>&1; }
fi
echo "== index";               ns index "$work"
echo "== search backup";       ns search backup
echo "== search ssh password"; ns search ssh password
echo "== search running";      ns search running --limit 3
echo "== search cert*";        ns search 'cert*'
echo "== contains cert";       ns contains cert
echo "== fuzzy certficate";    ns fuzzy certficate
echo "== search 'rm -rf /'";   ns search 'rm -rf /'
echo "== edit firewall.md, delete dns-basics.md"
echo "Back up the firewall rules with ufw's own files in /etc/ufw before changing them." >> "$work/firewall.md"
rm "$work/dns-basics.md"
ns index "$work"
echo "== search backup";       ns search backup --limit 3
echo "== search dig";          ns search dig
rm -rf "$work" "$work.db"
```

`check.sh`:

```bash
#!/bin/sh
# check.sh [sqlite|pg|both] - run session.sh on each engine and compare with the expected output.
# PostgreSQL needs a local server and psycopg: PYTHON=.venv/bin/python sh check.sh
set -eu
cd "$(dirname "$0")"
which=${1:-both}
status=0
for engine in sqlite pg; do
    [ "$which" = both ] || [ "$which" = "$engine" ] || continue
    if [ "$engine" = pg ]; then
        dropdb --if-exists notes_check 2>/dev/null
        createdb notes_check
    fi
    sh session.sh "$engine" > "actual-$engine.txt"
    [ "$engine" = pg ] && dropdb notes_check
    if diff -u "expected-$engine.txt" "actual-$engine.txt"; then
        echo "$engine: output matches"
        rm "actual-$engine.txt"
    else
        echo "$engine: output differs (see above)" >&2
        status=1
    fi
done
exit $status
```

`expected-sqlite.txt`:

```text
== index
indexed: 24 new, 0 changed, 0 removed, 0 unchanged
== search backup
  3.05  backups.md               Backups that work
        …A [backup] you have never restored is a hope, not…
  1.55  systemd-timers.md        Systemd timers
        …runs next; `journalctl -u [backup].service` shows the job's…
  1.51  cron.md                  Scheduling jobs with cron
        …2 * * * /usr/local/bin/[backup].sh` runs at 02:30…
  1.48  disk-full.md             When the disk is full
        …Old logs and forgotten [backups] are the usual culprits. A…
(4 found)
== search ssh password
  4.01  ssh-hardening.md         Hardening an SSH server
        Turn off [password] logins once your key works: set `PasswordAuthentication…
  2.63  log-reading.md           Reading logs quickly
        …For [SSH], failed logins appear as "Failed [password]" lines in…
  2.61  regex.md                 Regular expressions in a hurry
        …Failed [password] .* from ([0-9.]+)'` finds failed [SSH] logins. Test…
(3 found)
== search running
  2.01  systemd-timers.md        Systemd timers
        …OnCalendar=*-*-* 02:30:00` [runs] daily at 02:30, and…
  1.98  postgres-vacuum.md       PostgreSQL vacuum
        …Vacuum reclaims that space, and autovacuum [runs] it for you…
  1.97  docker.md                Containers in practice
        …is a [running] copy of it. `docker [run] -d -p…
(3 found)
== search cert*
  5.55  tls-certificates.md      TLS certificates
        A [certificate] proves a server owns its name. Let's…
(1 found)
== contains cert
tls-certificates.md      TLS certificates
(1 found)
== fuzzy certficate
notesearch: fuzzy needs PostgreSQL's pg_trgm: use --pg
== search 'rm -rf /'
notesearch: search for words (letters and digits), optionally ending in *: '-rf'
== edit firewall.md, delete dns-basics.md
indexed: 0 new, 1 changed, 1 removed, 22 unchanged
== search backup
  2.95  backups.md               Backups that work
        …A [backup] you have never restored is a hope, not…
  1.51  systemd-timers.md        Systemd timers
        …runs next; `journalctl -u [backup].service` shows the job's…
  1.46  cron.md                  Scheduling jobs with cron
        …2 * * * /usr/local/bin/[backup].sh` runs at 02:30…
(3 found)
== search dig
(0 found)
```

`expected-pg.txt`:

```text
== index
indexed: 24 new, 0 changed, 0 removed, 0 unchanged
== search backup
  0.71  backups.md               Backups that work
        copy off site. A [backup] you have never restored is a hope
  0.24  disk-full.md             When the disk is full
        logs and forgotten [backups] are the usual culprits. A full disk stops
(2 found)
== search ssh password
  0.60  ssh-hardening.md         Hardening an SSH server
        Turn off [password] logins once your
  0.34  log-reading.md           Reading logs quickly
        lines. For [SSH], failed logins appear as "Failed [password]" lines
  0.34  regex.md                 Regular expressions in a hurry
        Failed [password] .* from ([0-9.]+)'` finds failed [SSH] logins. Test a pattern
(3 found)
== search running
  0.33  docker.md                Containers in practice
        container is a [running] copy of it. `docker [run]
  0.33  postgres-vacuum.md       PostgreSQL vacuum
        reclaims that space, and autovacuum [runs] it for you in the background
  0.33  systemd-timers.md        Systemd timers
        schedule. `OnCalendar=*-*-* 02:30:00` [runs] daily at 02:30, and `Persistent
(3 found)
== search cert*
  0.96  tls-certificates.md      TLS certificates
        [certificate] proves a server owns its name. Let's Encrypt issues free
(1 found)
== contains cert
tls-certificates.md      TLS certificates
(1 found)
== fuzzy certficate
  0.57  tls-certificates.md      TLS certificates
(1 found)
== search 'rm -rf /'
notesearch: search for words (letters and digits), optionally ending in *: '-rf'
== edit firewall.md, delete dns-basics.md
indexed: 0 new, 1 changed, 1 removed, 22 unchanged
== search backup
  0.71  backups.md               Backups that work
        copy off site. A [backup] you have never restored is a hope
  0.24  disk-full.md             When the disk is full
        logs and forgotten [backups] are the usual culprits. A full disk stops
(2 found)
== search dig
(0 found)
```

The 24 notes (each file name, then its text):

```text
==> notes/backups.md <==
# Backups that work

Keep three copies of important data, on two kinds of storage, with one copy off site. A backup you have never restored is a hope, not a backup: test a restore on a schedule.

For databases, use the database's own tool (`pg_dump`, or SQLite's `.backup`) rather than copying files while the database is running.

==> notes/cron.md <==
# Scheduling jobs with cron

Each line of a crontab has five time fields and a command: `30 2 * * * /usr/local/bin/backup.sh` runs at 02:30 every day. Edit yours with `crontab -e`.

Cron runs with a minimal environment, so use full paths and send output to a log file. Systemd timers are an alternative with better logging.

==> notes/disk-full.md <==
# When the disk is full

`df -h` shows how full each filesystem is and `du -sh /var/log/*` finds what's big. Old logs and forgotten backups are the usual culprits.

A full disk stops databases from writing, so alert well before 100%. Deleting a file that a process still holds open doesn't free the space until that process closes it.

==> notes/dns-basics.md <==
# DNS records worth knowing

An A record maps a name to an IPv4 address, AAAA to IPv6. CNAME makes one name an alias of another. MX names the mail servers, and TXT holds text such as SPF and domain verification.

`dig example.com MX` asks for one record type. Changes take time to spread because resolvers cache answers for the record's TTL.

==> notes/docker.md <==
# Containers in practice

An image is a template and a container is a running copy of it. `docker run -d -p 8080:80 nginx` starts nginx in the background with port 8080 forwarded.

Data written inside a container disappears with it, so databases need a volume. Pin image versions instead of using `latest`, so a rebuild doesn't change what runs.

==> notes/firewall.md <==
# A simple host firewall

Allow only what the server needs. With ufw: `ufw default deny incoming`, `ufw allow 22/tcp`, `ufw allow 443/tcp`, then `ufw enable`.

Allow SSH before enabling the firewall on a remote machine, or you'll cut off your own connection. Databases should listen on localhost or a private network, never on a public address.

==> notes/git-basics.md <==
# Everyday git

`git status` shows what changed, `git add -p` stages part of a file, and `git commit` records it. `git log --oneline` gives a short history.

Never commit secrets. If one slips in, removing it in a later commit isn't enough: the old commit still holds it, so rotate the secret.

==> notes/http-headers.md <==
# Security headers for a website

Content-Security-Policy limits where scripts and styles may load from, which blunts cross-site scripting. Strict-Transport-Security tells browsers to use HTTPS only.

X-Content-Type-Options: nosniff stops browsers guessing file types. Check a site's headers with `curl -I https://example.com`.

==> notes/incident-response.md <==
# First steps in an incident

Write down what you see and when, before you change anything. Preserve logs and copies of affected systems, then contain: disconnect the machine from the network rather than switching it off, so memory evidence survives.

Reset credentials that may have been exposed, and look for how the attacker got in before declaring the incident over.

==> notes/log-reading.md <==
# Reading logs quickly

`journalctl -u nginx --since "1 hour ago"` shows one service's recent log. `tail -f` follows a file as it grows, and `grep -c` counts matching lines.

For SSH, failed logins appear as "Failed password" lines in the auth log. Count them per address to spot a brute-force attack.

==> notes/mfa.md <==
# Multi-factor authentication

A second factor stops most account takeovers that start with a stolen password. Authenticator apps (TOTP) are better than SMS codes, and hardware security keys are better still, because they can't be phished.

Save the recovery codes when you turn it on. Losing the phone without them can lock you out for good.

==> notes/nginx-reverse-proxy.md <==
# nginx as a reverse proxy

A reverse proxy receives requests and passes them to an app on another port: `proxy_pass http://127.0.0.1:8000;` inside a location block.

Let nginx handle TLS and serve static files, and keep the app listening only on localhost. Pass the client's address on with the X-Forwarded-For header.

==> notes/password-managers.md <==
# Password managers

Use a password manager and a different random password for every site. Then one leaked password exposes one account, not all of them.

Protect the manager itself with a long passphrase and multi-factor authentication, and keep its recovery codes somewhere safe and offline.

==> notes/phishing.md <==
# Spotting phishing

Phishing emails create urgency: an invoice, a locked account, a parcel. Check the real sender address and hover over links before clicking.

Attachments that ask you to enable macros are a classic way in. When in doubt, contact the sender through a channel you already trust, not the one in the email.

==> notes/postgres-vacuum.md <==
# PostgreSQL vacuum

An UPDATE or DELETE in PostgreSQL leaves the old row version behind. Vacuum reclaims that space, and autovacuum runs it for you in the background.

If a table keeps growing, look for long-running transactions: while one is open, vacuum can't remove rows it might still need. ANALYZE, which autovacuum also runs, refreshes the planner's statistics.

==> notes/python-venv.md <==
# Python virtual environments

`python3 -m venv .venv` makes an isolated environment, and `. .venv/bin/activate` switches to it. Packages installed with pip then go there, not into the system Python.

Record dependencies in a requirements file or pyproject.toml so the environment can be rebuilt. Never commit the .venv folder itself.

==> notes/regex.md <==
# Regular expressions in a hurry

`^` and `$` anchor the start and end of a line, `\d` matches a digit and `+` means one or more. `grep -E '^Failed password .* from ([0-9.]+)'` finds failed SSH logins.

Test a pattern on real lines before trusting it, and prefer a proper parser for formats like JSON or HTML.

==> notes/sqlite-wal.md <==
# SQLite write-ahead logging

`PRAGMA journal_mode = WAL` lets readers keep reading while a writer writes. Changes go to a separate WAL file first and are copied into the database at a checkpoint.

There's still only one writer at a time. Set a busy timeout so a second writer waits instead of failing with "database is locked".

==> notes/ssh-hardening.md <==
# Hardening an SSH server

Turn off password logins once your key works: set `PasswordAuthentication no` in `/etc/ssh/sshd_config` and reload the service. Keys can't be guessed the way passwords can.

Also set `PermitRootLogin no`, so attackers have to guess a username as well. Keep a second session open while you change the config, in case you lock yourself out.

Brute-force attempts still fill the logs. A tool like fail2ban blocks an address after a few failed logins.

==> notes/ssh-keys.md <==
# Making an SSH key

`ssh-keygen -t ed25519 -C "laptop"` makes a key pair. The private key stays on your machine, protected by a passphrase; the public key goes into `~/.ssh/authorized_keys` on the server.

`ssh-copy-id user@host` copies the public key for you. Use one key per device, so a lost laptop means removing one line, not replacing every key.

==> notes/systemd-timers.md <==
# Systemd timers

A timer unit starts a service unit on a schedule. `OnCalendar=*-*-* 02:30:00` runs daily at 02:30, and `Persistent=true` catches up on runs missed while the machine was off.

`systemctl list-timers` shows when each timer last ran and runs next; `journalctl -u backup.service` shows the job's output.

==> notes/time-zones.md <==
# Time zones and timestamps

Store moments in UTC and convert to local time only for display. A server's local time changes with daylight saving; UTC doesn't.

In PostgreSQL use timestamptz for moments. Log lines without a time zone are guesswork during an incident that spans several servers.

==> notes/tls-certificates.md <==
# TLS certificates

A certificate proves a server owns its name. Let's Encrypt issues free certificates that last 90 days (and are getting shorter), so renewal must be automatic: certbot installs a timer that renews them.

Check a site's certificate and its expiry date with `openssl s_client -connect example.com:443 -servername example.com`. An expired certificate takes a site down as surely as a crash.

==> notes/unicode.md <==
# Unicode and text encoding

UTF-8 encodes every Unicode character in one to four bytes and is the default almost everywhere now. Decode bytes to text as early as possible and encode as late as possible.

Two strings can look identical and differ: "café" can be written with a single é or with e plus a combining accent. Normalise text before comparing it.
```

If you change a note or write your own, regenerate the expected files with `sh session.sh sqlite > expected-sqlite.txt` (and the same for `pg`, with an empty `notes_check` database). With the notes from this page:

```text
$ PYTHON=.venv/bin/python sh check.sh
sqlite: output matches
pg: output matches
```

`sh check.sh sqlite` skips PostgreSQL. The PostgreSQL run needs a local server, and creates and drops a database called `notes_check`.
:::

> [!CHALLENGE]
> Turn notesearch into a tiny web page: a form with one search box, results as a list with highlighted snippets (escape the note text first, then put `<mark>` around the matches), and "did you mean …?" from trigram similarity when a search finds nothing. Then index something bigger, such as your own notes or the Markdown files of a documentation project, and see how the two engines' rankings differ.

## Quick reference

| Task | SQLite (FTS5) | PostgreSQL |
|---|---|---|
| the index | `CREATE VIRTUAL TABLE t_fts USING fts5(cols, content = 't', content_rowid = 'id')` | `tsvector` column + `CREATE INDEX ... USING gin` |
| how words are split | `tokenize = 'porter unicode61 remove_diacritics 2'` | text search configuration: `'english'` |
| keep it up to date | triggers, with `'delete'` getting the old values | `GENERATED ALWAYS AS (to_tsvector(...)) STORED` |
| search | `WHERE t_fts MATCH 'a b'` | `WHERE search @@ to_tsquery('english', 'a & b')` |
| prefix / phrase | `cert*` / `"failed password"` | `cert:*` / `fail <-> password` |
| any user text | quote each word yourself | `websearch_to_tsquery()` or `plainto_tsquery()` |
| rank | `ORDER BY bm25(t_fts, 10.0, 1.0)` (smaller is better) | `ORDER BY ts_rank(search, q) DESC` |
| highlight | `snippet(t_fts, col, '[', ']', '…', 10)` | `ts_headline('english', body, q, 'StartSel=[, StopSel=]')` |
| weight the title | `bm25()` column weights | `setweight(..., 'A')` |
| substring | `fts5(..., tokenize = 'trigram')` | `pg_trgm` + `gin (col gin_trgm_ops)` + `ILIKE` |
| typos | (none built in) | `word_similarity()`, `<%` |
| check or repair | `'integrity-check'`, `'rebuild'` | `ts_debug()`, `ts_stat()` |

## Self-check

1. Why can't an ordinary index help `WHERE body LIKE '%backup%'`?

:::answer
An ordinary (B-tree) index is sorted by the column's value from its first character, so it can find values that *start* with something. A pattern that starts with `%` can match in the middle of any value, so the database has to check every row. Full-text and trigram indexes are organised by the words or the three-character pieces inside the text instead.
:::

2. A search for "restoring" finds a note that only says "restored". What made that happen?

:::answer
Stemming. Both the note's text and the search are reduced to stems ("restor"), so different forms of the same word match. In SQLite it's the `porter` tokenizer; in PostgreSQL the `english` configuration.
:::

3. Why does FTS5's `'delete'` command need the old title and body, and not just the row id?

:::answer
The index is organised by word, not by row: for each word it lists the rows that contain it. To take a row out, FTS5 has to know which words it was listed under, and with an external content table the old text is no longer stored anywhere else. Give it the wrong text and the index quietly goes out of step.
:::

4. Why not pass the search box text straight into `MATCH` or `to_tsquery()`, even as a parameter?

:::answer
The parameter keeps it out of your SQL, but the text is still parsed by the search engine's own query language. Ordinary input like `rm -rf` or `what's new?` is a syntax error there, and operators and column filters let a user run searches you didn't design. Check or rebuild the query yourself, or in PostgreSQL use `websearch_to_tsquery()`, which accepts any text.
:::

5. A user types "certficate" and gets nothing. Which kind of index can help, and how?

:::answer
A trigram index. "certficate" and "certificates" share most of their three-character pieces, so `word_similarity()` scores the match highly (0.57 here) even though the words differ. Full-text search can't help: a misspelled word stems to a different lexeme.
:::

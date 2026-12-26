---
title: Adding and editing content
group: Making it yours
summary: Where lesson files live, file naming, front matter, the Markdown that's supported, links to quizzes and labs, and how to add a track.
---
## Where things live

Lessons are Markdown files in the SparkQuill repository:

```text
academy/
  README.md                            ← short pointer to this page (not published)
  docs/
    01-getting-started.md
  reference/                           ← the C# and .NET reference shelf
    _shelf.md                          ← shelf title, summary, order and intro
    01-glossary.md
  web-reference/                       ← more shelves are named <lang>-reference
    _shelf.md
  tracks/
    pocket-quest/
      _track.md                        ← track overview
      00-l00-setup.md                  ← lessons, ordered by the number prefix
      06-l06-1-character-base-class.md
    sentinel/
      _track.md
      00-s00-the-business-case.md
```

The number prefix sets the order and is dropped from the page address: `06-l06-1-character-base-class.md` becomes `academy/pocket-quest/l06-1-character-base-class.html`. `sparkquill build` turns every file into a page; `sparkquill serve` builds and serves the site so you can check your edits.

> [!PITFALL]
> The part after the number is the lesson's **slug**, and progress and notes are saved under `<track>/<slug>`. Renaming it detaches them. Change the title in the front matter instead, and leave the slug alone. Renumbering is safe.

Nothing else may sit in these folders. The build refuses stray files, unknown front matter keys and broken links, and lists every problem at once.

## Write for someone new

Every track and reference page starts from zero: don't assume the reader knows another programming language. Explain an idea on its own terms instead of "this is like X in Python", and don't make a project depend on another track. A link to a related track is fine when it's clearly optional. A shelf may have one comparison page for readers who do know other languages, as long as its title says it's optional and nothing points beginners to it first.

## Front matter

Every file starts with a small header block:

```markdown
---
title: "L7: Interfaces"
group: "Arc 2: Abstractions"
summary: IAttackable, IUsable and default interface methods.
status: outline
tags: [csharp, web]
decks: [csharp]
labs: [csharp-repl-basics]
---
```

| Field | Used for |
|---|---|
| `title` | page heading, navigation, search (required) |
| `group` | the heading it's listed under (the arc, or the reference category) |
| `summary` | one line under the title and on index pages |
| `status` | `outline` = planned lesson; delete the line once the lesson is written |
| `tags` | what the page covers (`routing`, `python`), the system it is aimed at (`cisco-ios`, `linux`) and the exam it helps with (`ccna`), shown under the title and found by search |
| `decks` | quiz decks for the **Practice in SparkQuill** box, by deck id (`decks/<id>.json`) |
| `labs` | Terminal Labs for the same box, by lab id (`labs/<id>.json`) |

A track's `_track.md` has `title`, `summary` and `school` (all required), plus `project`, `order` (its position in its school), its own `tags`, `decks` and `labs`, and `quiz`: the id of the track's lesson quiz deck. In that deck, each question's `category` is the exact title of the lesson it tests, and every written lesson then gets a **Quiz on this lesson** link that opens the quiz with only its questions; `pytest` checks that every written lesson has at least two. Its body is the track's introduction. Docs and reference pages take `title`, `summary`, `group` and `tags`.

Reference pages can have `decks` and `labs` too. Each deck named there shows the page under **Study guides** when you start it, and again after a run with misses.

A reference shelf is a folder named `reference` or `<lang>-reference` (such as `web-reference`) next to `docs/` and `tracks/`. Its `_shelf.md` has `title` and `summary` (required), `tags` and `order` (its position among the shelves); its body is the shelf's introduction. Pages in a shelf are keyed `<shelf>/<slug>` and linked as `/<shelf>/<slug>`, for example `/web-reference/flexbox`. Use `group` to sort pages into sections such as Start here, Language and How to.

## Supported Markdown

- `#` to `####` headings (`##` and `###` appear in "On this page")
- paragraphs, `**bold**`, `*italic*`, `` `code` ``, `[links](https://…)`
- `-` and `1.` lists, nested by indenting; `- [ ]` and `- [x]` task boxes
- tables with `|` (write `\|` for a literal pipe inside a cell)
- fenced code blocks with a language (`csharp`, `js`, `ts`, `html`, `css`, `bash`, `python`, `rust`, `java`, `c`, `cpp`, `asm`, `flint`, `sql`, `kql`, `json`, `powershell`) are highlighted when the site is built, and get a Copy button
- `>` block quotes and callouts: `> [!TIP]`, `[!NOTE]`, `[!PITFALL]`, `[!INTERVIEW]`, `[!CHALLENGE]`, `[!CHECK]`, `[!PROJECT]`, `[!HINT]`
- formulas: `` $`x^2`$ `` in a line, or a block with the label `math`; a block with the label `graph` draws a graph people can move. The guide **Write math** on the site's Docs page has the whole notation
- `---` for a horizontal rule
- click-to-reveal blocks for hints and solutions:

```markdown
:::hint
A nudge in the right direction.
:::

:::solution Project solution
Any Markdown, including code blocks.
:::
```

`:::hint`, `:::solution`, `:::answer` and `:::details` each get their own colour; text after the kind becomes the button label.

Raw HTML in a lesson is shown as text, never run. That keeps every page safe under the site's Content Security Policy.

## Links

| Write | Goes to |
|---|---|
| `[Grid](/tracks/html-css/h13-grid)` | a lesson |
| `[HTML & CSS](/tracks/html-css)` | a track's overview |
| `[Lab setup](/docs/lab-setup)`, `[LINQ](/reference/linq)` | a doc or reference page (any shelf: `/<shelf>/<slug>`) |
| `[the C# deck](/decks/csharp)` | a quiz deck, ready to play |
| `[the LINQ lab](/labs/csharp-linq-drills)` | a Terminal Lab |
| `[the SSH log](/data-dashboard#ssh-attack)` | a practice file in the data dashboard |
| `[endless equations](/decks/generate:equations)` | practice with new questions on every run |
| `[this equation](/math#2x%2B3=11)` | the math tools, with the line worked out |
| `[your notes](/academy#notes)` | the Academy home |

A link to a page that doesn't exist stops the build, so links can't rot quietly.

## Runnable examples

```` ```js run ```` makes a JavaScript block with **Run** and **Edit** buttons and console output. ```` ```html run ```` shows a live page preview you can drag narrower to test media queries. **Phone width** sets it to 390 pixels, and **Full screen** shows it as a visitor would see it.

Examples run in a sandboxed frame (`runner.html`) with no network and no access to the site, your notes or your storage. Use data URLs or generated images instead of files, and wait for `load` before reading sizes such as `innerWidth`.

## Adding a track

1. Create `academy/tracks/<id>/` (lower case, digits and hyphens; the folder name becomes the address).
2. Add `_track.md` with `title`, `summary`, `school`, and usually `project` and `order`.
3. Add lesson files, then run `sparkquill check`.

## Writing a planned lesson

Open the outline file, delete the `status: outline` line, and replace the bullet list with the full lesson, following the format in [How to learn in the Academy](/docs/how-to-learn-here). Or ask Claude to write it in your SparkQuill project, then review the patch.

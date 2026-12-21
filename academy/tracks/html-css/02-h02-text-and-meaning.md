---
title: "H2: Text and meaning"
group: "Part 1: HTML foundations"
summary: Headings and the document outline, paragraphs and whitespace, emphasis (strong vs b, em vs i), lists (ul, ol, dl), quotes, code and preformatted text, time and abbreviations, and character references.
decks: [web-dev]
---
## What you'll learn

- Why you choose elements for **meaning**, not looks
- Headings and the outline a screen reader sees
- How HTML treats spaces and line breaks
- `strong` vs `b`, `em` vs `i`, and the other inline text elements
- Unordered, ordered and description lists
- Quotes, code, keyboard keys and preformatted text
- `time`, `abbr`, and character references like `&lt;`

## Meaning first

Browsers give elements a default look, but that's not why you pick them. You pick them for what the content **is**. That meaning is used by:

- **screen readers**, which announce "heading level 2" or "list, 4 items" and let users jump between them
- **search engines**, which weigh headings and understand lists and dates
- **reader mode**, translation and browser features
- **your CSS and JavaScript**, which select by element and get a clean, predictable tree

> [!HINT]
> The test for any element choice: *if the CSS failed to load, would the page still make sense?* With good HTML, an unstyled page is plain but completely usable.

## Headings

There are six levels, `h1` to `h6`. They form the page's **outline**, like the table of contents of a document:

```html run
<!doctype html>
<html lang="en">
<body>
  <h1>Pocket Quest field guide</h1>
  <h2>Heroes</h2>
  <h3>Warrior</h3>
  <h3>Mage</h3>
  <h2>Enemies</h2>
  <h3>Slimes</h3>
  <h4>Fire slime</h4>
  <script>
    for (const h of document.querySelectorAll("h1, h2, h3, h4, h5, h6")) {
      const level = Number(h.tagName[1]);
      console.log("  ".repeat(level - 1) + h.tagName + " " + h.textContent);
    }
  </script>
</body>
</html>
```

The rules:

1. **One `h1`** per page: what the page is about.
2. **Don't skip levels** going down. After an `h2`, the next level down is `h3`, not `h4`. Going back up to any level is fine.
3. **Never choose a heading for its size.** If you want big text that isn't a heading, use CSS (H10). If you want a heading that looks small, also CSS.

> [!PITFALL]
> Bold text in a paragraph is **not** a heading. `<p><b>Enemies</b></p>` looks like one, but a screen reader user jumping between headings never finds it. In WebAIM's screen reader surveys, jumping between headings is the most common way users find their way around a long page.

## Paragraphs and whitespace

HTML **collapses whitespace**: any run of spaces, tabs and line breaks becomes a single space. Run this:

```html run
<!doctype html>
<html lang="en">
<body>
  <p>This      has     lots   of
     spaces and
     line breaks      in the source.</p>
  <p>A line break<br>where I really need one,<br>like in an address.</p>
  <hr>
  <p>The line above is a thematic break: a change of topic.</p>
</body>
</html>
```

| Element | Use it for | Don't use it for |
|---|---|---|
| `p` | a paragraph of text | spacing (use CSS margin) |
| `br` | a line break that's part of the content: addresses, poems | spacing between paragraphs |
| `hr` | a change of topic or scene | a decorative line (use a CSS border) |

> [!PITFALL]
> `<p>&nbsp;</p>` or a pile of `<br>`s to make space is the classic beginner habit. Screen readers announce "blank" for each one, and the spacing breaks on other screen sizes. Spacing is always CSS.

## Emphasis and importance

These pairs look the same by default but mean different things:

| Element | Means | Example |
|---|---|---|
| `strong` | **importance**, seriousness, urgency | `<strong>Never</strong> share your password.` |
| `em` | **stress** that changes the meaning | `I <em>did</em> lock the door.` |
| `b` | draws attention without extra importance | keywords in a summary, product names |
| `i` | a different voice or term | a ship's name, a foreign phrase, a technical term, a thought |

Try reading these aloud with the stress where `em` is; the meaning changes:

```html run
<!doctype html>
<html lang="en">
<body>
  <p><em>I</em> never said she stole the money.</p>
  <p>I never said <em>she</em> stole the money.</p>
  <p>I never said she stole <em>the money</em>.</p>
  <p><strong>Warning:</strong> deleting a hero can't be undone.</p>
  <p>The word <i>idempotent</i> means an action gives the same result however many times you repeat it.</p>
  <p>We sailed on the <i lang="es">Niña</i>.</p>
</body>
</html>
```

More inline elements you'll use:

| Element | Meaning | Default look |
|---|---|---|
| `mark` | highlighted for the reader's current context, like a search hit | yellow background |
| `small` | side comments, fine print, legal text | smaller |
| `s` | no longer accurate: an old price | struck through |
| `del` / `ins` | removed / added in an edit | struck / underlined |
| `sub` / `sup` | subscript / superscript: H₂O, x² | lowered / raised |
| `abbr` | an abbreviation, with the full form in `title` | dotted underline in some browsers |
| `time` | a date or time, machine-readable in `datetime` | plain |
| `span` | **no meaning at all**: a hook for CSS or JavaScript | plain |

```html run
<!doctype html>
<html lang="en">
<body>
  <p>Results for <mark>slime</mark>: 3 matches.</p>
  <p>Price: <s>$20</s> $15 <small>(tax not included)</small></p>
  <p>Water is H<sub>2</sub>O, and the area is πr<sup>2</sup>.</p>
  <p><abbr title="Document Object Model">DOM</abbr> stands for Document Object Model.</p>
  <p>The release is on <time datetime="2026-12-24">Christmas Eve</time>.</p>
</body>
</html>
```

> [!HINT]
> `time` shows people a friendly date while giving machines (search engines, calendars, your JavaScript) an exact one: `datetime="2026-12-24"`, `datetime="2026-12-24T18:30"`, or a duration like `datetime="PT2H"`. That's the ISO 8601 format, which almost every programming language and database can read and write.

## Lists

| Element | Use when | Example |
|---|---|---|
| `ul` | order doesn't matter | ingredients, features |
| `ol` | order matters | steps, rankings |
| `dl` with `dt` and `dd` | name–value pairs | glossary, metadata, FAQ |

Every item in a `ul` or `ol` is an `li`, and only `li` elements can be direct children of a list. Lists nest by putting a whole list **inside** an `li`:

```html run
<!doctype html>
<html lang="en">
<body>
  <h2>Shopping</h2>
  <ul>
    <li>Bread</li>
    <li>Cheese
      <ul>
        <li>Cheddar</li>
        <li>Brie</li>
      </ul>
    </li>
  </ul>

  <h2>Top three</h2>
  <ol reversed>
    <li>Bronze</li>
    <li>Silver</li>
    <li>Gold</li>
  </ol>

  <h2>Glossary</h2>
  <dl>
    <dt>HTML</dt>
    <dd>The language for a page's structure and meaning.</dd>
    <dt>CSS</dt>
    <dd>The language for how it looks.</dd>
  </dl>
</body>
</html>
```

`ol` also takes `start="5"` (begin counting at 5) and `type="a"`, `"A"`, `"i"` or `"I"` for letters or roman numerals.

> [!PITFALL]
> `<ul><ul>...</ul></ul>` is invalid: a nested list must sit inside an `li`. Navigation menus are lists too: a `nav` usually contains a `ul` of links (H6).

## Quotes and citations

```html run
<!doctype html>
<html lang="en">
<body>
  <blockquote cite="https://www.w3.org/Consortium/mission">
    <p>The Web is for everyone.</p>
  </blockquote>
  <p>— the W3C's mission, in <cite>W3C Mission</cite></p>
  <p>As the docs say, <q>always use <code>===</code></q>.</p>
</body>
</html>
```

`blockquote` is a long, block-level quotation; `q` is a short quote inside a sentence, and the browser adds the right quotation marks for the page's language. `cite` marks the **title of a work**, not a person's name.

## Code, keys and preformatted text

```html run
<!doctype html>
<html lang="en">
<body>
  <p>Call <code>Console.WriteLine()</code> to print a line.</p>
  <p>Press <kbd>⌘</kbd> + <kbd>S</kbd> to save.</p>
  <p>The program printed <samp>Hello, World!</samp></p>
  <pre><code>for (var i = 0; i &lt; 3; i++)
{
    Console.WriteLine(i);
}</code></pre>
</body>
</html>
```

`pre` keeps every space and line break exactly as written and uses a monospace font. Wrap code in `<pre><code>`: `pre` keeps the layout, `code` says it's code.

## Character references

Some characters have a special meaning in HTML, so you write them as **character references**:

| You want | Write | Why |
|---|---|---|
| `<` | `&lt;` | otherwise it starts a tag |
| `&` | `&amp;` | otherwise it starts a reference |
| `"` inside an attribute | `&quot;` | otherwise it ends the value |
| a space that never breaks a line | `&nbsp;` | keep "10 kg" or "Mr. Smith" together |
| `©`, `—`, `é`, `€` | type them directly | your page is UTF-8, so any character works |

```html run
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"></head>
<body>
  <p>In code, a comparison looks like a &lt; b &amp;&amp; b &gt; c.</p>
  <p>Without escaping: a <b> disappears, because the browser thinks it's a tag.</p>
  <p>Typed directly: café, naïve, €20, © 2026, 🎉</p>
</body>
</html>
```

> [!PITFALL]
> Unescaped `<` in **user input** is how cross-site scripting (XSS) starts: if someone's "name" is `<script>…</script>` and you insert it as HTML, it runs. Server-side web frameworks escape output for you; in JavaScript you'll use `textContent` instead of `innerHTML` for the same reason (J14).

## Practice

**1.** This is "div soup": it looks right but means nothing. Rewrite it with the correct elements.

```html
<div class="title">Making tea</div>
<div class="sub">You'll need</div>
<div>• water</div>
<div>• a tea bag</div>
<div class="sub">Steps</div>
<div>1. Boil the water.</div>
<div>2. <span class="bold">Carefully</span> pour it over the tea bag.</div>
<div>3. Wait three minutes.</div>
```

:::hint
Find the page title, the section titles, a list where order doesn't matter, a list where it does, and one word that's important.
:::

:::solution
```html run
<!doctype html>
<html lang="en">
<body>
  <h1>Making tea</h1>
  <h2>You'll need</h2>
  <ul>
    <li>water</li>
    <li>a tea bag</li>
  </ul>
  <h2>Steps</h2>
  <ol>
    <li>Boil the water.</li>
    <li><strong>Carefully</strong> pour it over the tea bag.</li>
    <li>Wait three minutes.</li>
  </ol>
</body>
</html>
```
The bullets and numbers in the text are gone: `ul` and `ol` draw them, and a screen reader announces "list, 3 items".
:::

**2.** Write a paragraph that displays this exact text: `Use <h1> once per page & don't skip levels.`

:::solution
```html run
<!doctype html>
<html lang="en">
<body>
  <p>Use <code>&lt;h1&gt;</code> once per page &amp; don't skip levels.</p>
</body>
</html>
```
Strictly, only `<` and `&` must be escaped in text, but escaping `>` keeps it symmetrical and easy to read.
:::

**3.** Write a `dl` with three web terms (for example HTML, CSS and URL) and their definitions, and give one definition a `time` for when you learned it.

:::solution
```html run
<!doctype html>
<html lang="en">
<body>
  <dl>
    <dt>record</dt>
    <dd>A type with value-based equality, learned on <time datetime="2026-11-10">10 November</time>.</dd>
    <dt>interface</dt>
    <dd>A contract of members that a type promises to implement.</dd>
    <dt>LINQ</dt>
    <dd>Query operators for any sequence: <code>Where</code>, <code>Select</code>, <code>OrderBy</code>.</dd>
  </dl>
</body>
</html>
```
:::

## Project: Recipe page

> [!PROJECT]
> Create `~/CodingLab/html-css/h02/index.html`: a recipe for something you actually make. Use only HTML (no CSS yet). It needs:
>
> - one `h1` (the dish), an intro paragraph, and `h2` sections for **Ingredients**, **Steps** and **Notes**
> - ingredients as a `ul`, with at least one nested list (for example, "For the sauce:" with its own items)
> - steps as an `ol`
> - a `dl` with prep time, cook time and servings, using `time` with a duration in `datetime` (`PT15M` is 15 minutes)
> - one `strong` warning, one `em`, and a temperature with `&nbsp;` so `180 °C` never splits across lines
> - a `blockquote` of a tip from someone, with a `cite` for where it's from
>
> Validate it, then check the outline: in the console, run the heading loop from the first example of this module.

:::hint
Durations in `datetime` use ISO 8601: `PT15M` (15 minutes), `PT1H30M` (1 hour 30 minutes).
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Weeknight tomato pasta</title>
</head>
<body>
  <h1>Weeknight tomato pasta</h1>
  <p>A twenty-minute dinner from cupboard ingredients. The sauce cooks while the pasta boils.</p>

  <dl>
    <dt>Prep time</dt>
    <dd><time datetime="PT5M">5 minutes</time></dd>
    <dt>Cook time</dt>
    <dd><time datetime="PT15M">15 minutes</time></dd>
    <dt>Serves</dt>
    <dd>2</dd>
  </dl>

  <h2>Ingredients</h2>
  <ul>
    <li>200&nbsp;g spaghetti</li>
    <li>Salt</li>
    <li>For the sauce:
      <ul>
        <li>2 tablespoons olive oil</li>
        <li>2 garlic cloves, sliced</li>
        <li>1 can (400&nbsp;g) chopped tomatoes</li>
        <li>A pinch of chili flakes</li>
      </ul>
    </li>
  </ul>

  <h2>Steps</h2>
  <ol>
    <li>Boil a large pot of salted water and cook the spaghetti.</li>
    <li>Warm the oil and garlic over low heat. <strong>Don't let the garlic brown</strong>; it turns bitter.</li>
    <li>Add the tomatoes and chili, and simmer for 10 minutes.</li>
    <li>Toss the drained pasta in the sauce with a splash of the pasta water.</li>
  </ol>

  <h2>Notes</h2>
  <p>For baked pasta, put it in an oven at 180&nbsp;°C for 15 minutes with cheese on top. It's <em>much</em> better the next day.</p>
  <blockquote>
    <p>Save a cup of the pasta water before you drain it. The starch makes the sauce cling.</p>
  </blockquote>
  <p>— from <cite>My grandmother's recipe cards</cite></p>
</body>
</html>
```
:::

> [!CHALLENGE]
> Open your recipe in Safari, then choose **View → Show Reader**. Reader mode keeps your headings, lists and emphasis because they're real elements. Try the div-soup version from Practice 1 and compare.

## Quick reference

| Content | Element |
|---|---|
| page title / sections | `h1` once, then `h2`–`h6` without skipping down |
| paragraph | `p` |
| line break inside content | `br` |
| change of topic | `hr` |
| important / stressed | `strong` / `em` |
| attention / alternate voice | `b` / `i` |
| highlight / fine print | `mark` / `small` |
| list (unordered / ordered / name-value) | `ul`, `ol` with `li`; `dl` with `dt`, `dd` |
| long / short quote | `blockquote` / `q` |
| title of a work | `cite` |
| code / key / output | `code` / `kbd` / `samp` |
| keep spaces and lines | `pre` (with `code` for code) |
| date or duration | `<time datetime="2026-12-24">…</time>` |
| `<` and `&` in text | `&lt;` and `&amp;` |
| no meaning, just a hook | `span` (inline), `div` (block) |

## Self-check

**Q1.** When do you use `strong` and when `b`?

:::answer
`strong` marks content as important, serious or urgent. `b` only draws attention, with no extra importance, such as keywords or product names. If in doubt, ask whether the sentence would carry a warning or a stress when read aloud: that's `strong` (or `em` for stress).
:::

**Q2.** You need a smaller heading under an `h2`. The design wants it tiny, so someone used `h5`. What's wrong, and what's the fix?

:::answer
Skipping from `h2` to `h5` breaks the outline: screen readers and tools see missing levels. Use `h3` and make it small with CSS. Choose heading levels by structure, never by default size.
:::

**Q3.** How do you add vertical space between two paragraphs?

:::answer
With CSS margin (H9), never with empty paragraphs or `br` elements.
:::

**Q4.** Why must `<` be escaped in text, and why does that matter for user input?

:::answer
An unescaped `<` starts a tag, so the browser treats the following text as markup. If user input is inserted as HTML without escaping, an attacker can inject elements and scripts: cross-site scripting (XSS).
:::

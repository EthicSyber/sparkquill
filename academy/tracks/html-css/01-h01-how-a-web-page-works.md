---
title: "H1: How a web page works, and your first page"
group: "Part 1: HTML foundations"
summary: From URL to pixels; elements, tags, attributes and nesting; the document skeleton (doctype, html, head, body); void elements; how browsers repair broken HTML; standards vs quirks mode; comments and validation.
decks: [web-dev]
---
## What you'll learn

- What happens between typing a URL and seeing a page
- The three layers of the front end: HTML, CSS and JavaScript
- Elements, tags, attributes and nesting
- The document skeleton, and what each line of it does
- Void elements and boolean attributes
- How browsers repair broken HTML, and why that's a trap
- Standards mode vs quirks mode, and the one line that controls it

## From URL to pixels

When you open a page, the browser:

1. **Requests** the URL over HTTP (you saw this from the server side in ASP.NET A1) and receives an HTML file, which is just text.
2. **Parses** the HTML into a tree of objects, the **DOM** (Document Object Model).
3. Finds `<link rel="stylesheet">` and `<style>`, fetches the CSS, and parses it into the **CSSOM**.
4. Combines the two and works out which styles apply to which element (the **cascade**, H8).
5. Runs **layout**: calculates the size and position of every box (H9–H13).
6. **Paints** the pixels to the screen.

When JavaScript changes the DOM or styles later, steps 4–6 run again for the parts that changed.

| Layer | Answers | Language |
|---|---|---|
| **structure and meaning** | what is this content? | HTML |
| **presentation** | how does it look and lay out? | CSS |
| **behavior** | what happens when the user acts? | JavaScript |

> [!HINT]
> Keep the layers separate. HTML says something is a `<button>`, not that it's blue. CSS makes it blue. Mixing them, for example by choosing `<h3>` because its default size looks right, is the root of most messy front ends.

## Elements, tags and attributes

```html
<a href="https://example.com" title="Example site">Visit Example</a>
```

| Part | Here | Meaning |
|---|---|---|
| **opening tag** | `<a href="..." title="...">` | starts the element and holds its attributes |
| **element name** | `a` | what kind of thing this is (`a` = anchor, a link) |
| **attribute** | `href="https://example.com"` | a `name="value"` setting on the element |
| **content** | `Visit Example` | what's inside: text and/or other elements |
| **closing tag** | `</a>` | ends the element; a `/` before the name |

Element and attribute names aren't case-sensitive, but write them in **lowercase**, which is the universal convention. Quote attribute values with double quotes, always. Unquoted values work until a value contains a space.

## Nesting

Elements nest inside each other and form a tree. They must close **in reverse order** of opening, like brackets:

```html
<p>This is <strong>very <em>important</em></strong> text.</p>   <!-- ✅ -->
<p>This is <strong>very <em>important</strong></em> text.</p>   <!-- ❌ overlapping -->
```

The words for the tree are the same as in the DOM later:

```text
p                        ← parent of strong
├── "This is "
├── strong               ← child of p; parent of em
│   ├── "very "
│   └── em               ← descendant of p
│       └── "important"
└── " text."
```

## The document skeleton

Every page you write starts like this. Press Run, then read what each line does:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My first page</title>
</head>
<body>
  <h1>My first page</h1>
  <p>Everything inside <code>body</code> is shown on the page.</p>
</body>
</html>
```

| Line | Why it's there |
|---|---|
| `<!doctype html>` | tells the browser to use **standards mode** (see below). Not a tag, just a declaration. |
| `<html lang="en">` | the root element. `lang` tells screen readers how to pronounce text, and helps translation and spell-check. |
| `<head>` | information **about** the page: never displayed directly |
| `<meta charset="utf-8">` | the text encoding. Put it first in `head` so accents and emoji display correctly. |
| `<meta name="viewport" ...>` | makes phones use the device width instead of pretending to be a 980-pixel desktop. Without it, responsive CSS doesn't work on phones. |
| `<title>` | the browser tab text, bookmarks and search results. Required. |
| `<body>` | everything the user sees |

> [!NOTE]
> You've seen this skeleton already: Blazor's `App.razor` and Razor's `_Layout.cshtml` are this same document with C# mixed in. Open any Academy page and choose **View Source** (⌥⌘U); it's this same skeleton, written by SparkQuill's build when the site was published.

## Void elements and boolean attributes

Some elements can't have content, so they have **no closing tag**. These are **void elements**:

```html
<br>                                 <!-- line break -->
<hr>                                 <!-- thematic break -->
<img src="cat.jpg" alt="A grey cat"> <!-- image -->
<input type="text" name="city">      <!-- form field -->
<meta charset="utf-8">
<link rel="stylesheet" href="styles.css">
```

The full list: `area`, `base`, `br`, `col`, `embed`, `hr`, `img`, `input`, `link`, `meta`, `source`, `track`, `wbr`. You may see `<br />` with a slash. That's allowed in HTML but does nothing. It's a habit from XHTML, and JSX (React) requires it.

**Boolean attributes** are on if present and off if absent. Their value doesn't matter:

```html
<input type="checkbox" checked>       <!-- checked -->
<input type="checkbox" checked="false"> <!-- STILL checked! -->
<input type="checkbox">               <!-- not checked -->
```

> [!PITFALL]
> `disabled="false"`, `hidden="false"` and `checked="false"` all turn the feature **on**. To turn a boolean attribute off, leave it out entirely. This trips people up again in JavaScript (J14), where you set `element.disabled = false` instead.

## Global attributes

These work on any element:

| Attribute | Use |
|---|---|
| `id` | a unique name for one element on the page: link targets (`#id`), labels, JavaScript |
| `class` | one or more space-separated names, mainly for CSS: `class="card featured"` |
| `lang` | the language of this part, like `<span lang="fr">bonjour</span>` |
| `title` | a tooltip on hover. Don't put important information here; touch and keyboard users can't see it. |
| `hidden` | hides the element completely |
| `data-*` | your own data for JavaScript: `data-price="4.99"` (J14) |

> [!HINT]
> `id` must be **unique** in the page; `class` can repeat. Use classes for styling and keep `id` for things that need to be the one and only, like a link target or a form label's `for`.

## Comments

```html
<!-- This is a comment. Browsers ignore it, but anyone can read it with View Source. -->
```

Never put passwords, keys or internal notes in HTML comments. They ship to every visitor.

## How browsers repair broken HTML

HTML parsers **never** stop with an error. They follow precise repair rules instead. Run this and compare what was written with what the browser built:

```html run
<!doctype html>
<html lang="en">
<body>
  <p>One <div>a block inside a paragraph</div> two</p>
  <ul>
    <li>first
    <li>second
  </ul>
  <b><i>overlapping</b></i>
  <script>
    console.log(document.body.innerHTML.replace(/\s*<script[\s\S]*/, ""));
  </script>
</body>
</html>
```

The parser closed the `<p>` before the `<div>` (a paragraph can't contain a block like `div`), turned the stray `</p>` into a new, empty paragraph, closed each `<li>` for you, and untangled the overlapping tags. The page looks fine, but now your CSS selects a different tree than the one you wrote. **That's why you validate.**

> [!PYTHON]
> Python raises an `IndentationError` and the C# compiler reports CS1002; HTML has no such moment. The validator is your compiler: make it part of your routine, not an afterthought.

## Standards mode and quirks mode

In the 1990s every browser rendered pages differently. When browsers started following the standards, they kept a **quirks mode** that imitates the old behavior so old sites wouldn't break. The doctype is the switch:

| `document.compatMode` | Mode | When |
|---|---|---|
| `CSS1Compat` | standards mode | the file starts with `<!doctype html>` |
| `BackCompat` | quirks mode | no doctype, or something before it |

In quirks mode some sizes, table fonts and box calculations behave the old, odd way, with no error anywhere. You can't see it in the Academy's previews: browsers always render that kind of embedded preview (an `iframe` with `srcdoc`) in standards mode. Try it in your lab instead:

1. Open your H0 template with Live Preview, then open it in your browser and open the **Console**.
2. Type `document.compatMode` and press Return: `"CSS1Compat"`.
3. Delete the doctype line, save, reload, and ask again: `"BackCompat"`.
4. Put the doctype back.

> [!PITFALL]
> Put the doctype **first** in the file. Text or an element before it switches the page to quirks mode, and your CSS behaves strangely with no error anywhere. (Very old browsers reacted even to a comment, which is why the habit is "nothing before the doctype".)

## Practice

**1.** Write a complete, valid page titled "Practice 1" with a heading and two paragraphs. Write it from memory, then compare it with the skeleton above.

:::solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Practice 1</title>
</head>
<body>
  <h1>Practice 1</h1>
  <p>This is the first paragraph.</p>
  <p>This is the second paragraph.</p>
</body>
</html>
```
:::

**2.** Find the five problems in this page. Fix them, then paste your version into the validator to confirm.

```html
<html>
<head>
  <title>Broken</title>
<body>
  <h1>Welcome</h2>
  <p>A <strong>bold <em>claim</strong></em>.</p>
  <img src=photo of me.jpg>
</body>
```

:::hint
Look at the very first line, how `head` ends, a heading that changes level, the order of closing tags, and the `img` attributes. An image also needs something for people who can't see it.
:::

:::solution
```html
<!doctype html>                                   <!-- 1. missing doctype: quirks mode -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Fixed</title>
</head>                                           <!-- 2. head was never closed -->
<body>
  <h1>Welcome</h1>                                <!-- 3. h1 closed as h2 -->
  <p>A <strong>bold <em>claim</em></strong>.</p>  <!-- 4. overlapping tags -->
  <img src="photo-of-me.jpg" alt="Me at the beach">  <!-- 5. unquoted value with spaces, no alt -->
</body>
</html>
```
The browser would have survived all five. That's the point: nothing told you they were there except the validator.
:::

**3.** Predict what the browser builds from `<p>Hello <p>world</p>`. Then check with a `console.log(document.body.innerHTML)` like the repair example.

:::hint
A paragraph can't contain another paragraph. What does the parser do when it meets a second `<p>` while one is open?
:::

:::solution
`<p>Hello </p><p>world</p>`. An opening `<p>` automatically closes a `<p>` that's still open, so you get two siblings, not one paragraph inside another.

```html run
<!doctype html>
<html lang="en">
<body>
  <p>Hello <p>world</p>
  <script>console.log(document.body.innerHTML.replace(/\s*<script[\s\S]*/, ""));</script>
</body>
</html>
```
:::

## Project: About-me page

> [!PROJECT]
> Create `~/CodingLab/html-css/h01/index.html`: a complete, valid page about you. It needs the full skeleton with a sensible `title` and `lang`, one `h1` with your name, at least three paragraphs (who you are, what you're learning, and why), a comment at the top with today's date, and one sentence that uses `strong` and one that uses `em`. Then:
>
> 1. Validate it with **zero** errors.
> 2. Open it in your browser, open **Elements**, and check that the tree matches your file.
> 3. Delete the doctype, run `document.compatMode` in the console, and see it change. Put the doctype back.
> 4. Commit it.

:::hint
Start from the template in H0, or type `!` and press Tab in VS Code. Don't style anything yet; that starts in H7.
:::

:::solution Project solution
```html run
<!doctype html>
<!-- H1 project, written 2026-11-28 -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>About Ada Lovelace</title>
</head>
<body>
  <h1>Ada Lovelace</h1>
  <p>I'm a developer who started with Python and is now learning <strong>C#, .NET and the web</strong>.</p>
  <p>Right now I'm working through the SparkQuill Academy: the C# Guide, ASP.NET Core, JavaScript, and this HTML and CSS track.</p>
  <p>I want to build complete applications, from the API to the page in the browser, and to <em>understand</em> every layer instead of copying it.</p>
</body>
</html>
```
The comment comes **after** the doctype on purpose: the doctype has to be first. Check yours with `document.compatMode` in the console.
:::

> [!CHALLENGE]
> Add `<p lang="fr">Bonjour tout le monde !</p>` and turn on your Mac's **VoiceOver** (⌘F5). Listen to how the pronunciation changes for that line. Turn VoiceOver off with ⌘F5 again.

## Quick reference

| Task | Code |
|---|---|
| standards mode | `<!doctype html>` as the very first line |
| page language | `<html lang="en">` |
| encoding | `<meta charset="utf-8">`, first in `head` |
| mobile-friendly | `<meta name="viewport" content="width=device-width, initial-scale=1">` |
| tab title | `<title>…</title>` |
| connect CSS | `<link rel="stylesheet" href="styles.css">` |
| comment | `<!-- … -->` |
| unique name / reusable name | `id="main"` / `class="card"` |
| check rendering mode | `document.compatMode` in the console |
| validate | [validator.w3.org/nu](https://validator.w3.org/nu/) |

## Self-check

**Q1.** Put the rendering steps in order: layout, parse HTML into the DOM, paint, match CSS rules to elements, fetch and parse CSS.

:::answer
Parse HTML into the DOM → fetch and parse CSS into the CSSOM → match CSS rules to elements (the cascade) → layout → paint.
:::

**Q2.** Why does `<input disabled="false">` show a disabled input?

:::answer
`disabled` is a boolean attribute: its presence turns it on, whatever the value says. Remove the attribute to enable the input.
:::

**Q3.** What does the viewport `meta` tag fix?

:::answer
Without it, phone browsers lay the page out as if the screen were about 980 pixels wide and then shrink it, so text is tiny and media queries for small screens never match. `width=device-width` makes the layout width match the device.
:::

**Q4.** The page looks right, but your CSS selector `p div` doesn't match anything. What's a likely cause?

:::answer
The HTML put a `div` inside a `p`. The parser closed the paragraph before the `div`, so in the real DOM the `div` is a sibling of the `p`, not inside it. Check the Elements panel and validate the file.
:::

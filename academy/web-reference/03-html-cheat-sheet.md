---
title: HTML cheat sheet
group: Start here
summary: A complete page skeleton and the elements you'll use most, grouped by job, with the attributes that matter.
---
## A complete page

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page title · Site name</title>
  <meta name="description" content="One sentence for search results.">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/css/site.css">
  <script type="module" src="/js/main.js"></script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header>
    <nav aria-label="Main">
      <a href="/" aria-current="page">Home</a>
      <a href="/about">About</a>
    </nav>
  </header>
  <main id="main">
    <h1>One h1 per page</h1>
    <p>Content…</p>
  </main>
  <footer><p>© 2026</p></footer>
</body>
</html>
```

`<script type="module">` is deferred automatically: it runs after the HTML is parsed, so it can find elements without waiting for an event.

## Text

| Element | Use |
|---|---|
| `<h1>` … `<h6>` | headings in order, never skipping levels for looks |
| `<p>` | a paragraph |
| `<a href="…">` | a link; add `target="_blank" rel="noopener"` only if you must open a new tab |
| `<strong>` / `<em>` | important / stressed text (not just bold / italic) |
| `<code>`, `<pre>`, `<kbd>` | code, preformatted block, a key to press |
| `<blockquote cite="…">`, `<q>` | quotations |
| `<abbr title="…">` | an abbreviation |
| `<time datetime="2026-12-20">` | a machine-readable date |
| `<br>` | a line break inside text (addresses, poems), not for spacing |
| `<mark>`, `<small>`, `<sub>`, `<sup>` | highlight, fine print, subscript, superscript |

## Lists

```html
<ul><li>Unordered</li></ul>
<ol start="3"><li>Numbered from 3</li></ol>
<dl><dt>Term</dt><dd>Definition</dd></dl>
```

## Structure

| Element | Use |
|---|---|
| `<header>`, `<footer>` | intro / closing of the page or a section |
| `<nav>` | a block of major navigation links |
| `<main>` | the page's main content, once per page |
| `<section>` | a themed group with its own heading |
| `<article>` | self-contained content (a post, a card, a comment) |
| `<aside>` | related but secondary content |
| `<div>`, `<span>` | no meaning: only for styling hooks |
| `<details>` + `<summary>` | a disclosure widget, no JavaScript needed |
| `<dialog>` | a modal or non-modal dialog (`showModal()`) |

## Media

```html
<img src="cat.jpg" alt="A ginger cat asleep on a keyboard" width="800" height="600" loading="lazy">
<img src="divider.svg" alt="">                          <!-- decorative: empty alt -->

<picture>
  <source srcset="hero.avif" type="image/avif">
  <img src="hero.jpg" alt="Mountain at dawn">
</picture>

<figure>
  <img src="chart.png" alt="Sales rose 40% from March to June">
  <figcaption>Sales, 2026</figcaption>
</figure>

<video src="demo.mp4" controls muted playsinline></video>
<audio src="beep.mp3" controls></audio>
```

Always set `width` and `height` on images so the page doesn't jump while they load.

## Tables

```html
<table>
  <caption>Scores by player</caption>
  <thead><tr><th scope="col">Player</th><th scope="col">Score</th></tr></thead>
  <tbody><tr><th scope="row">Ada</th><td>93</td></tr></tbody>
</table>
```

Tables are for tabular data, never for layout.

## Forms

```html
<form action="/signup" method="post">
  <label for="email">Email</label>
  <input id="email" name="email" type="email" required autocomplete="email">

  <fieldset>
    <legend>Plan</legend>
    <label><input type="radio" name="plan" value="free" checked> Free</label>
    <label><input type="radio" name="plan" value="pro"> Pro</label>
  </fieldset>

  <label for="msg">Message</label>
  <textarea id="msg" name="msg" rows="4" maxlength="500"></textarea>

  <label for="country">Country</label>
  <select id="country" name="country"><option value="pt">Portugal</option></select>

  <button type="submit">Sign up</button>
</form>
```

More in [forms](/web-reference/html-forms).

## Global attributes

| Attribute | Use |
|---|---|
| `id` | unique name (links `#id`, labels, JS) |
| `class` | styling hooks, several allowed |
| `hidden` | hide completely |
| `lang` | language of the content |
| `title` | tooltip (not read reliably; don't rely on it) |
| `tabindex="0"` / `"-1"` | make focusable / focusable only from script |
| `data-*` | your own data: `data-id="7"` → `el.dataset.id` |
| `aria-*`, `role` | accessibility hints when native HTML can't express it |
| `inert` | make a region non-interactive (behind a dialog) |

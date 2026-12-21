---
title: Semantic HTML and page structure
group: HTML
summary: Choosing the element that means what you mean, landmarks, a sensible heading outline, buttons vs links, lists, and the head elements every page needs.
---
## Why semantics matter

Browsers, screen readers, search engines and your future self all read the **elements**, not your CSS. A `<button>` is focusable, works with Enter and Space, and is announced as "button" for free. A `<div class="button">` does none of that until you add `tabindex`, `role`, key handlers and focus styles, and you'll still miss something.

> [!TIP]
> The first rule of ARIA: if a native HTML element does the job, use it instead of adding ARIA to a `div`.

## Landmarks

```html
<body>
  <header>          <!-- site banner: logo, main nav -->
    <nav aria-label="Main">…</nav>
  </header>
  <main id="main">  <!-- the unique content of this page; exactly one -->
    <article>…</article>
    <aside aria-label="Related">…</aside>
  </main>
  <footer>…</footer>
</body>
```

Screen reader users jump between landmarks the way sighted users glance around a page. Label landmarks that appear more than once (`aria-label="Main"`, `aria-label="Footer"`).

## Headings are an outline

```html
<h1>Pocket Quest</h1>
  <h2>Getting started</h2>
    <h3>Install .NET</h3>
    <h3>Create the project</h3>
  <h2>Combat</h2>
```

One `h1` per page, then go down one level at a time. Choose the level by **structure**, then style it however you like with CSS.

## Buttons vs links

| Use | When the action… | Element |
|---|---|---|
| link | **goes somewhere** (a URL, an anchor) | `<a href="/settings">Settings</a>` |
| button | **does something** here (submit, open, toggle, delete) | `<button type="button">Delete</button>` |

Inside a form, a `<button>` defaults to `type="submit"`; write `type="button"` for anything else.

## Choosing elements

| You have | Use |
|---|---|
| a group of links to other pages | `<nav>` with a `<ul>` |
| a self-contained item (post, product card, comment) | `<article>` |
| a themed part of a page with a heading | `<section>` |
| side content (tips, related links) | `<aside>` |
| a figure with a caption | `<figure>` + `<figcaption>` |
| contact info for the page or article | `<address>` |
| a date or time | `<time datetime="2026-12-20T09:00">` |
| a show/hide block | `<details>` + `<summary>` |
| a modal | `<dialog>` |
| a progress or gauge | `<progress>`, `<meter>` |
| nothing in particular (styling hook) | `<div>` / `<span>` |

## The head

```html
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Specific page title · Site</title>
  <meta name="description" content="What this page is about, in one sentence.">
  <link rel="canonical" href="https://example.com/page">
  <meta property="og:title" content="Specific page title">          <!-- link previews -->
  <meta property="og:image" content="https://example.com/preview.png">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="/favicon.svg">
</head>
```

## Validate

Paste your HTML into the W3C validator (validator.w3.org) or run an accessibility checker (axe DevTools, Lighthouse). Both catch mistakes that browsers silently "fix".

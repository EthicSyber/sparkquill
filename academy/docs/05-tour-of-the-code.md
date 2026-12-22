---
title: Tour of the Academy's code
group: Making it yours
summary: The Academy is built from the same ideas the JavaScript and HTML & CSS tracks teach. A map from each file to the lessons it demonstrates.
---
The Academy is part of SparkQuill: a static website in plain HTML, CSS and JavaScript modules, built by a small Python package. Nearly every idea in it appears in the JavaScript and HTML & CSS tracks. Once you reach a lesson, come back and read the matching file. Code you *use every day* is the best code to learn from.

## The map

| File | What it does | Concepts on show | Lesson |
|---|---|---|---|
| `academy/**/*.md` | every lesson, reference page and doc | Markdown with front matter | [Adding content](/docs/adding-content) |
| `src/sparkquill/academy.py` | loads and checks `academy/`, writes one HTML page per lesson | strict validation, dataclasses, collecting every problem instead of stopping at the first | – |
| `src/sparkquill/mdhtml.py` | turns Markdown into safe HTML at build time | escaping every piece of text, allow-listed link schemes | [H2](/tracks/html-css/h02-text-and-meaning) (character references and XSS) |
| `src/sparkquill/highlight.py` | colours code blocks when the site is built | a hand-written tokenizer: strings, comments, numbers, keywords | – |
| `web/assets/js/core/academy.js` | done marks and notes: cleaning, merging and checking imports | pure functions, `Object.entries`, validation of untrusted JSON | [J9](/tracks/javascript/j09-objects-and-json), [J17](/tracks/javascript/j17-storage) |
| `web/assets/js/pages/lesson.js` | Mark as done, notes, Copy, Run and Edit buttons | the DOM, events and event delegation, `localStorage` | [J14](/tracks/javascript/j14-the-dom), [J15](/tracks/javascript/j15-events), [J17](/tracks/javascript/j17-storage) |
| `web/assets/js/pages/academy.js` | the Academy home: tracks, progress bars, full-text search (with `core/search.js`), notes export and import | `fetch` and JSON, array methods, `Blob` downloads | [J8](/tracks/javascript/j08-arrays), [J24](/tracks/javascript/j24-fetch-and-apis) |
| `web/runner.html`, `web/assets/js/runner/*.js` | runs lesson code in a sandboxed frame and sends console output back | iframe `sandbox`, `postMessage`, Content Security Policy | [J22](/tracks/javascript/j22-errors-and-debugging) |
| `web/assets/css/sparkquill.css` | the cyber theme, lesson layout and callouts | custom properties, grid, responsive layout | [H13](/tracks/html-css/h13-grid), [H14](/tracks/html-css/h14-responsive-design), [H15](/tracks/html-css/h15-custom-properties-and-theming) |

## Things worth noticing

- **No dependencies.** The site loads nothing from other origins and uses no npm packages, and the Python side uses only the standard library. The Markdown renderer and highlighter are small and written for exactly what the lessons use. A bigger project might pick a library instead, and that trade-off is worth thinking about.
- **Built, not rendered in the browser.** Lessons become plain HTML when the site is built, so they load fast, work without JavaScript, and can't run anything you didn't write. JavaScript only adds the interactive parts on top.
- **A strict Content Security Policy.** Pages can't run inline scripts at all. Runnable examples go to `runner.html`, a separate page that is the only place inline code may run, inside a frame with no access to the site.
- **Untrusted input everywhere.** Saved progress, notes and imported files are all checked before use. A damaged notes file is refused with the reason, using SparkQuill's error codes (`SQ_LESSON_INVALID`).

## Ideas to extend it (good practice)

1. **J8:** show a "notes per track" count on the Academy home with `reduce`.
2. **J17:** add an "Export notes as Markdown" button that writes one section per lesson.
3. **J29:** add tests for `core/academy.js` cases you think are missing (`tests/js/academy.test.mjs`).
4. **H18:** run an accessibility audit on a lesson page and fix what you find.

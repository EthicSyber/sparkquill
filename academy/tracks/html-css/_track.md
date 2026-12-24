---
title: "HTML & CSS: zero to hero"
summary: The full HTML and CSS tutorial. From your first page to semantic structure, forms, the cascade, flexbox, grid, responsive design, accessibility and modern CSS, with a live preview on every example.
project: 21 small projects → the Expense Tracker interface, ready for JavaScript in J30
school: "Web: JavaScript, HTML and CSS"
order: 11
decks: [web-dev]
quiz: html-css-quiz
tags: [web, html, css]
---
## How this track works

**HTML** says what things *are*: this is a heading, this is a list, this is a form field. **CSS** says how they *look*: colors, spacing, layout, and how the page adapts from a phone to a wide screen. Together they're the base of every web front end, however the page is produced.

Every module follows the same shape as the other tracks: explanations, hints and pitfalls, practice with hidden solutions, a small project, a quick-reference table and a self-check.

## Live previews

Blocks marked **editable** have a **▶ Run** button. Change the HTML or CSS, press Run, and the page appears underneath. **Drag the bottom-right corner** of a preview to make it narrower, which is how you'll test responsive layouts later. **Reset** puts the original code back.

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    h1 { color: rebeccapurple; font-family: system-ui, sans-serif; }
  </style>
</head>
<body>
  <h1>Hello, HTML and CSS!</h1>
  <p>Edit the color above and press Run.</p>
</body>
</html>
```

> [!TIP]
> HTML and CSS are **forgiving**: a typo rarely shows an error, the browser just quietly does something else. That makes them easy to start and easy to get subtly wrong. Your two best tools are the browser's **Elements** panel (what the browser actually built) and the **HTML validator** (what you actually wrote). Module H0 sets both up.

## The path

| Part | Modules | You'll be able to… |
|---|---|---|
| 0. Lab setup | H0 | edit, preview, inspect and validate pages on your Mac |
| 1. HTML foundations | H1–H6 | write valid, meaningful pages with text, links, images, tables and forms |
| 2. CSS foundations | H7–H10 | select elements, predict the cascade, control the box model, and set type and color |
| 3. Layout | H11–H14 | position things, build layouts with flexbox and grid, and make them responsive |
| 4. Polish and modern CSS | H15–H17 | theme with custom properties, animate, and use today's CSS features |
| 5. Real pages | H18–H22 | audit accessibility, style real UI, organize your CSS, ship the capstone, and make a page that prints well |

## How it fits with the other tracks

- **Beautiful pages:** after H15, the [design track](/tracks/web-templates) builds a complete page template in every lesson.
- **JavaScript:** do H1–H14 before **J14 (the DOM)**. JavaScript modules J10–J13 are short recaps that point back here.
- **ASP.NET Core:** Razor Pages, MVC and Blazor (A14–A16) all produce HTML, so everything here applies there.
- **The capstone (H21)** is the Expense Tracker's interface as plain HTML and CSS. In **J30** you bring it to life with JavaScript, talking to the API from the ASP.NET track.

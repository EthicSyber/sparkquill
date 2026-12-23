---
title: "H22: A portfolio that prints well"
group: "Part 5: Real pages"
summary: "Build one page that shows your projects on the screen and comes out of the printer as a clean CV. See what goes wrong when you print a normal web page, then fix it with a print stylesheet: ink, page breaks, link addresses, folded text and page numbers."
decks: [web-dev]
---
## What you'll build

When you apply for a job, people look at you in two ways. Somebody opens your page on a phone. Somebody else presses Print, and takes two sheets of paper to a meeting. Many people keep two versions for that, a website and a document, and one of them is always out of date.

You'll build **one HTML file** for both. On the screen it's a dark portfolio with cards. On paper, or saved as a PDF, it's a black and white CV:

- no menu, no buttons, no dark background
- web addresses you can read, because paper can't be clicked
- no job that starts on one page and ends on the next
- the page number at the bottom, in browsers that can do it

The person in this lesson is invented. Replace the words with yours.

## What you'll learn

- What a browser does to your page when it prints
- `@media print`, and trying it out without wasting paper
- Units for paper: points and millimetres
- Showing folded text and link addresses on paper
- Choosing where a page may end
- Margins and page numbers with `@page`

## Step 1: the words first

Write the page without any CSS. If the headings and lists make sense on their own, they'll make sense on every screen, on paper and in a screen reader.

```html
<main>
  <section class="intro">
    <h1>Robin Vale</h1>
    <p class="role">Security analyst</p>
    <p>I find out what happened on a network, and I write it down so that everyone understands it. Five years on a help desk taught me the second half.</p>
    <ul class="contact">
      <li><a href="mailto:robin@example.com">robin@example.com</a></li>
      <li><a href="https://robin.example.com">robin.example.com</a></li>
      <li>Leeds, or from home</li>
    </ul>
  </section>

  <section id="projects">
    <h2>Projects</h2>

    <article class="project">
      <h3><a href="https://robin.example.com/slow-knock">Slow Knock</a></h3>
      <p>Finds password guessing that's too slow for the usual alarms. It keeps one small record for each account, not one for each address.</p>
      <details>
        <summary>What I learned</summary>
        <p>My first version raised 340 alerts a day. Nobody reads 340 alerts. I spent more time on what to leave out than on what to find, and got it down to six.</p>
      </details>
    </article>
```

The rest follows the same pattern: a `section` for each part, an `article` for each project and each job, and a `dl` for the skills. All of it is in the project solution.

Three choices are worth a look:

- `<details>` holds what you learned from a project. On a phone it's folded away, and people who care can open it.
- `<time datetime="2024-03">` gives a date that programs understand, with words for people.
- The most important things come first. A reader gives a CV very little time, and the order in the HTML is the order in the PDF, whatever your CSS does with it.

Is everything on it true, and is it something you want strangers to know? A public page needs no street, no birthday and no phone number. A town and an email address are enough.

## Step 2: the screen

This is a small dark design with the tools you know: custom properties for the colours ([H15](/tracks/html-css/h15-custom-properties-and-theming)), a grid that decides on its own how many cards fit ([H13](/tracks/html-css/h13-grid)), and a menu that sticks to the top.

```css
:root {
  color-scheme: dark;
  --page: #0b1020;
  --card: #151c33;
  --text: #dfe7ff;
  --quiet: #a3b0d6;
  --accent: #5ee6ff;
}

* { box-sizing: border-box; }
html { scroll-padding-top: 4rem; }
body { margin: 0; background: var(--page); color: var(--text); font: 1rem/1.55 system-ui, sans-serif; }
a { color: var(--accent); }
h1, h2, h3, p, ul, dl, dd { margin: 0; }
h1 { font-size: 2.5rem; line-height: 1.1; }
h2 { font-size: 1.5rem; margin-block: 2.5rem 1rem; }
h3 { font-size: 1.125rem; }

.top { position: sticky; top: 0; background: var(--card); }
.top nav { display: flex; gap: 1.5rem; max-width: 60rem; margin: auto; padding: 0.75rem 1rem; }
main, footer { max-width: 60rem; margin: auto; padding: 1rem; }

.intro { padding-block: 3rem 1rem; max-width: 40rem; }
.role { font-size: 1.25rem; color: var(--accent); margin-bottom: 1rem; }
.contact { display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; padding: 0; margin-top: 1rem; list-style: none; }

#projects { display: grid; grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr)); gap: 1rem; }
#projects h2 { grid-column: 1 / -1; margin-bottom: 0; }
.project { background: var(--card); padding: 1rem; border-radius: 0.5rem; }
.project p { margin-top: 0.5rem; }
summary { margin-top: 0.75rem; color: var(--quiet); cursor: pointer; }

.job { margin-bottom: 1.5rem; }
.when { color: var(--quiet); }
.job ul { padding-left: 1.25rem; margin-top: 0.5rem; }

.skills { display: grid; gap: 0.5rem; }
.skills div { display: grid; grid-template-columns: 8rem 1fr; gap: 1rem; }
dt { color: var(--quiet); }
footer { color: var(--quiet); margin-top: 2rem; }
```

## Step 3: print it, and be disappointed

Save both files, open the page in a browser and press ⌘P on a Mac or Ctrl+P elsewhere. Don't print, only look at the preview. In Chrome, on A4 paper, this page gives you two sheets with these problems:

| What you see | Why |
|---|---|
| Pale grey text on white paper | Browsers leave out backgrounds to save ink. Your light text was made for a dark one. Chrome makes it a bit darker, but it's still hard to read |
| The menu at the top | You can't click on paper |
| "What I learned", and then nothing | It's folded, and nobody can open it |
| "Slow Knock" is underlined, but where does it lead? | The address is only in the HTML |
| A job's title at the bottom of page 1, what you did there on page 2 | Nobody told the browser what belongs together |

None of this is a bug in the browser. It printed what it was told.

## Step 4: rules for paper only

Everything inside `@media print` counts only when the page is printed or saved as a PDF. It goes at the end of your stylesheet, so that it wins against the rules above it.

You don't have to open the print window after each change. In Chrome's DevTools, press ⌘⇧P (Ctrl+Shift+P elsewhere), type `print`, and choose **Emulate CSS print media type**. The page on your screen now uses the paper rules. You don't see the page breaks there, so check those in the print window.

Begin with the colours. Because every colour is a custom property, a few lines turn the whole page round:

```css
:root {
  color-scheme: light;
  --page: white;
  --card: white;
  --text: black;
  --quiet: #444;
  --accent: black;
}
```

`color-scheme: light` matters too. It tells the browser that its own parts, like form fields, should be the light ones.

> [!TIP]
> If your page is light by default and dark for people who like it dark, write that rule as `@media screen and (prefers-color-scheme: dark)`. With `screen` in it, the dark colours stay off the paper.

Next, the type and the things that make no sense on paper:

```css
body { font: 10.5pt/1.4 Georgia, serif; }
h1 { font-size: 22pt; }
h2 { font-size: 13pt; margin-block: 14pt 6pt; border-bottom: 0.5pt solid black; }
h3 { font-size: 11pt; }

.top, footer, summary { display: none; }
main { max-width: none; padding: 0; }
.intro { max-width: none; padding: 0; }
#projects { display: block; }
```

On paper, use **points** (`pt`) for text and millimetres for margins. Paper has a real size, so for once you know exactly how large something will be: 72 points are an inch, which is 25.4 mm. Text of 10 or 11 points is comfortable to read.

The cards become a plain list with `display: block`. That's not only for looks: a page break inside a simple block is much easier for a browser than one inside a grid.

## Step 5: open what's folded, show what's linked

```css
/* what's closed on the screen is open on paper */
details::details-content { content-visibility: visible; block-size: auto; }

/* paper can't be clicked */
.project h3 a::after {
  content: " (" attr(href) ")";
  font-weight: normal;
  font-size: 9pt;
  overflow-wrap: anywhere;
}
```

`::details-content` is the part of a `details` element that's folded away. All the big browsers have had it since 2025. In an older one the text stays folded, and the rest of the page is fine. (The rule in step 4 also hides the `summary`. "What I learned" was a button, and buttons are gone.)

`attr(href)` reads the address out of the link, and `content` puts it on the page. Look at the selector: only links in project titles. If you write `a::after`, your email address appears twice, as text and as `mailto:`.

`overflow-wrap: anywhere` allows a long address to break at the end of a line. Without it, it would run off the edge of the paper.

## Step 6: where a page may end

```css
/* where a page may end */
h2, h3, .when { break-after: avoid-page; }
.project, .job, #skills { break-inside: avoid; }
p, li { orphans: 3; widows: 3; }
```

| Rule | In words |
|---|---|
| `break-inside: avoid` | keep this together on one page, if it fits |
| `break-after: avoid-page` | don't end a page right after this |
| `orphans: 3` | at least three lines of a paragraph at the bottom of a page |
| `widows: 3` | at least three lines at the top of the next one |

"Avoid" is a wish. If a block is longer than a page, the browser breaks it anyway, because the other choice would be to lose text. So put `break-inside: avoid` on **small** things: a job, a project, a row in a table. If you put it on `section`, whole parts jump to the next page and leave half a sheet empty.

`break-before: page` is the opposite. It starts a new page, for example for each chapter of a report.

> [!PITFALL]
> `break-after: avoid` without `-page` looks right and works in Chrome, but Safari ignores it. Firefox ignores both, and `orphans` and `widows` as well. It does follow `break-inside`, so if a heading must stay with its text there, put both in one block and keep that together.

## Step 7: the sheet itself

```css
@page {
  margin: 18mm 16mm;

  @bottom-right {
    content: "Robin Vale, page " counter(page) " of " counter(pages);
    font: 8pt Georgia, serif;
  }
}
```

`@page` is about the sheet, not about an element. You could also write `size: A4`, but don't: people in North America print on Letter, which is a bit wider and shorter. Leave the size out, and the browser takes the paper that's in the printer. Try both in the print window. This page needs two sheets either way.

`@bottom-right` is a box in the margin, and `counter(page)` counts the sheets. Chrome and Edge have had it since version 131. Safari and Firefox don't know it, and leave it out. So a page number like this is a bonus: never put something there that has to be on the paper.

> [!NOTE]
> The print window can add its own line with the date and the address, under **Headers and footers**. That's a choice of the person who prints. You can't switch it off from your page, but if you send the PDF yourself, untick it first.

Print it again. The two sheets are black on white, the addresses are there, and no job is cut in two. The skills had no room at the bottom of the first page, so they moved to the second one, all four lines together.

## Step 8: read it like a program

Companies often let a program read a CV before a person does. It doesn't see your design. It takes the text out of the PDF, in order. You can check what it gets: save the page as a PDF, open it, select everything, copy it, and paste it into a text editor.

What should you see? Your name first, then real words in an order that makes sense. This works here because the text is text, and because the HTML was in the right order before any CSS came along. It fails when the name is a picture, or when `order` or absolute positions put things somewhere else than in the HTML.

## Try the whole page

This is the finished page in one piece. Change the words, press Run, and drag the corner to see the cards move. To print it, save it as a file of your own first: if you print from here, you get the lesson.

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Robin Vale, security analyst</title>
  <meta name="description" content="Robin Vale finds out what happened on a network, and writes it down so that everyone understands it.">
  <style>
    :root {
      color-scheme: dark;
      --page: #0b1020;
      --card: #151c33;
      --text: #dfe7ff;
      --quiet: #a3b0d6;
      --accent: #5ee6ff;
    }

    * { box-sizing: border-box; }
    html { scroll-padding-top: 4rem; }
    body { margin: 0; background: var(--page); color: var(--text); font: 1rem/1.55 system-ui, sans-serif; }
    a { color: var(--accent); }
    h1, h2, h3, p, ul, dl, dd { margin: 0; }
    h1 { font-size: 2.5rem; line-height: 1.1; }
    h2 { font-size: 1.5rem; margin-block: 2.5rem 1rem; }
    h3 { font-size: 1.125rem; }

    .top { position: sticky; top: 0; background: var(--card); }
    .top nav { display: flex; gap: 1.5rem; max-width: 60rem; margin: auto; padding: 0.75rem 1rem; }
    main, footer { max-width: 60rem; margin: auto; padding: 1rem; }

    .intro { padding-block: 3rem 1rem; max-width: 40rem; }
    .role { font-size: 1.25rem; color: var(--accent); margin-bottom: 1rem; }
    .contact { display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; padding: 0; margin-top: 1rem; list-style: none; }

    #projects { display: grid; grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr)); gap: 1rem; }
    #projects h2 { grid-column: 1 / -1; margin-bottom: 0; }
    .project { background: var(--card); padding: 1rem; border-radius: 0.5rem; }
    .project p { margin-top: 0.5rem; }
    summary { margin-top: 0.75rem; color: var(--quiet); cursor: pointer; }

    .job { margin-bottom: 1.5rem; }
    .when { color: var(--quiet); }
    .job ul { padding-left: 1.25rem; margin-top: 0.5rem; }

    .skills { display: grid; gap: 0.5rem; }
    .skills div { display: grid; grid-template-columns: 8rem 1fr; gap: 1rem; }
    dt { color: var(--quiet); }
    footer { color: var(--quiet); margin-top: 2rem; }

    @media print {
      :root {
        color-scheme: light;
        --page: white;
        --card: white;
        --text: black;
        --quiet: #444;
        --accent: black;
      }

      body { font: 10.5pt/1.4 Georgia, serif; }
      h1 { font-size: 22pt; }
      h2 { font-size: 13pt; margin-block: 14pt 6pt; border-bottom: 0.5pt solid black; }
      h3 { font-size: 11pt; }

      .top, footer, summary { display: none; }
      main { max-width: none; padding: 0; }
      .intro { max-width: none; padding: 0; }
      #projects { display: block; }
      .project { padding: 0; margin-bottom: 8pt; border-radius: 0; }
      .project p { margin-top: 2pt; }
      .job { margin-bottom: 10pt; }

      /* what's closed on the screen is open on paper */
      details::details-content { content-visibility: visible; block-size: auto; }

      /* paper can't be clicked */
      .project h3 a::after {
        content: " (" attr(href) ")";
        font-weight: normal;
        font-size: 9pt;
        overflow-wrap: anywhere;
      }

      /* where a page may end */
      h2, h3, .when { break-after: avoid-page; }
      .project, .job, #skills { break-inside: avoid; }
      p, li { orphans: 3; widows: 3; }
    }

    @page {
      margin: 18mm 16mm;

      @bottom-right {
        content: "Robin Vale, page " counter(page) " of " counter(pages);
        font: 8pt Georgia, serif;
      }
    }
  </style>
</head>
<body>
  <header class="top">
    <nav aria-label="On this page">
      <a href="#projects">Projects</a>
      <a href="#work">Work</a>
      <a href="#skills">Skills</a>
    </nav>
  </header>

  <main>
    <section class="intro">
      <h1>Robin Vale</h1>
      <p class="role">Security analyst</p>
      <p>I find out what happened on a network, and I write it down so that everyone understands it. Five years on a help desk taught me the second half.</p>
      <ul class="contact">
        <li><a href="mailto:robin@example.com">robin@example.com</a></li>
        <li><a href="https://robin.example.com">robin.example.com</a></li>
        <li>Leeds, or from home</li>
      </ul>
    </section>

    <section id="projects">
      <h2>Projects</h2>

      <article class="project">
        <h3><a href="https://robin.example.com/slow-knock">Slow Knock</a></h3>
        <p>Finds password guessing that's too slow for the usual alarms. It keeps one small record for each account, not one for each address.</p>
        <details>
          <summary>What I learned</summary>
          <p>My first version raised 340 alerts a day. Nobody reads 340 alerts. I spent more time on what to leave out than on what to find, and got it down to six.</p>
        </details>
      </article>

      <article class="project">
        <h3><a href="https://robin.example.com/paper-trail">Paper Trail</a></h3>
        <p>Turns a folder of log files into one timeline that you can print and take to a meeting.</p>
        <details>
          <summary>What I learned</summary>
          <p>Four systems wrote the time in four ways, and one of them was in the wrong time zone. Every line now keeps its original text next to the time I worked out.</p>
        </details>
      </article>

      <article class="project">
        <h3><a href="https://robin.example.com/lost-badge">Lost Badge</a></h3>
        <p>A training game about a stolen laptop, for people who don't work in IT. It takes 20 minutes and has been played by 60 colleagues.</p>
        <details>
          <summary>What I learned</summary>
          <p>People remembered what they'd got wrong in the game, and nothing at all of the slides that came before it. I threw away the slides.</p>
        </details>
      </article>
    </section>

    <section id="work">
      <h2>Work</h2>

      <article class="job">
        <h3>Junior security analyst, Example Water</h3>
        <p class="when"><time datetime="2024-03">March 2024</time> to today</p>
        <ul>
          <li>Look into about 30 alerts a week, and write the report for those that turn out to be real.</li>
          <li>Rewrote the instructions for a stolen laptop. The first step now takes 4 minutes instead of 25.</li>
          <li>Teach the monthly lesson on suspicious mail for new colleagues.</li>
        </ul>
      </article>

      <article class="job">
        <h3>Help desk, Example Council</h3>
        <p class="when"><time datetime="2019-01">January 2019</time> to <time datetime="2024-02">February 2024</time></p>
        <ul>
          <li>Answered around 9,000 requests, by phone and in person.</li>
          <li>Wrote a script that finds accounts of people who have left. It found 212 on its first day.</li>
          <li>Moved 400 desks to a new building over three weekends, with two colleagues and a lot of labels.</li>
        </ul>
      </article>

      <article class="job">
        <h3>Shop assistant, Example Books</h3>
        <p class="when"><time datetime="2016-09">September 2016</time> to <time datetime="2018-12">December 2018</time></p>
        <ul>
          <li>Looked after the travel shelves and the till.</li>
          <li>Built the shop's first page for ordering online, which is where all of this began.</li>
        </ul>
      </article>
    </section>

    <section id="skills">
      <h2>Skills</h2>
      <dl class="skills">
        <div><dt>Every week</dt><dd>Python, SQL, KQL, Linux, Wireshark</dd></div>
        <div><dt>Now and then</dt><dd>Bash, PowerShell, HTML and CSS</dd></div>
        <div><dt>Exams</dt><dd>CCNA (2023), Security+ (2024)</dd></div>
        <div><dt>Languages</dt><dd>English, Dutch</dd></div>
      </dl>
    </section>
  </main>

  <footer>
    <p>Made by hand, with HTML and CSS. No cookies.</p>
  </footer>
</body>
</html>
```

## Put it online

It's two files, so any place that serves files will do. [H21](/tracks/html-css/h21-capstone-expense-tracker-ui) shows the checks to do before that. Then open it once on a phone, and print it once from another browser than your own.

## Practice

**1. Words for paper only.** Whoever holds the paper can't know if it's still up to date. Add a line that's only there in print: *You're holding a copy from December 2026. The newest one is at robin.example.com.*

:::hint
You need a class with one rule outside `@media print` and one inside.
:::

:::answer
```html
<p class="paper-only">You're holding a copy from December 2026. The newest one is at robin.example.com.</p>
```

```css
.paper-only { display: none; }

@media print {
  .paper-only { display: block; font-size: 9pt; }
}
```

`display: none` also hides it from screen readers, and that's right here: it isn't true for anyone who's reading on a screen.
:::

**2. A long table.** Add a section with a table of 60 lessons you've given (make them up): date, subject, number of people. It won't fit on one page. What happens to the column headings on the next page? What do you have to do for that?

:::hint
Use `thead` and `tbody`, as in [H4](/tracks/html-css/h04-tables). Then look at pages 2, 3 and 4 in the print window.
:::

:::answer
```css
table { width: 100%; border-collapse: collapse; }
th, td { padding: 0.25rem 0.5rem; text-align: left; border-bottom: 1px solid var(--quiet); }

@media print {
  tr { break-inside: avoid; }
}
```

The headings are repeated at the top of every page, and you did nothing for it except use `thead`. If they're in an ordinary row of the `tbody`, they come only once. The one rule keeps a row with two lines of text from being cut in the middle.
:::

## Project solution

:::solution
**index.html**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Robin Vale, security analyst</title>
  <meta name="description" content="Robin Vale finds out what happened on a network, and writes it down so that everyone understands it.">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <header class="top">
    <nav aria-label="On this page">
      <a href="#projects">Projects</a>
      <a href="#work">Work</a>
      <a href="#skills">Skills</a>
    </nav>
  </header>

  <main>
    <section class="intro">
      <h1>Robin Vale</h1>
      <p class="role">Security analyst</p>
      <p>I find out what happened on a network, and I write it down so that everyone understands it. Five years on a help desk taught me the second half.</p>
      <ul class="contact">
        <li><a href="mailto:robin@example.com">robin@example.com</a></li>
        <li><a href="https://robin.example.com">robin.example.com</a></li>
        <li>Leeds, or from home</li>
      </ul>
    </section>

    <section id="projects">
      <h2>Projects</h2>

      <article class="project">
        <h3><a href="https://robin.example.com/slow-knock">Slow Knock</a></h3>
        <p>Finds password guessing that's too slow for the usual alarms. It keeps one small record for each account, not one for each address.</p>
        <details>
          <summary>What I learned</summary>
          <p>My first version raised 340 alerts a day. Nobody reads 340 alerts. I spent more time on what to leave out than on what to find, and got it down to six.</p>
        </details>
      </article>

      <article class="project">
        <h3><a href="https://robin.example.com/paper-trail">Paper Trail</a></h3>
        <p>Turns a folder of log files into one timeline that you can print and take to a meeting.</p>
        <details>
          <summary>What I learned</summary>
          <p>Four systems wrote the time in four ways, and one of them was in the wrong time zone. Every line now keeps its original text next to the time I worked out.</p>
        </details>
      </article>

      <article class="project">
        <h3><a href="https://robin.example.com/lost-badge">Lost Badge</a></h3>
        <p>A training game about a stolen laptop, for people who don't work in IT. It takes 20 minutes and has been played by 60 colleagues.</p>
        <details>
          <summary>What I learned</summary>
          <p>People remembered what they'd got wrong in the game, and nothing at all of the slides that came before it. I threw away the slides.</p>
        </details>
      </article>
    </section>

    <section id="work">
      <h2>Work</h2>

      <article class="job">
        <h3>Junior security analyst, Example Water</h3>
        <p class="when"><time datetime="2024-03">March 2024</time> to today</p>
        <ul>
          <li>Look into about 30 alerts a week, and write the report for those that turn out to be real.</li>
          <li>Rewrote the instructions for a stolen laptop. The first step now takes 4 minutes instead of 25.</li>
          <li>Teach the monthly lesson on suspicious mail for new colleagues.</li>
        </ul>
      </article>

      <article class="job">
        <h3>Help desk, Example Council</h3>
        <p class="when"><time datetime="2019-01">January 2019</time> to <time datetime="2024-02">February 2024</time></p>
        <ul>
          <li>Answered around 9,000 requests, by phone and in person.</li>
          <li>Wrote a script that finds accounts of people who have left. It found 212 on its first day.</li>
          <li>Moved 400 desks to a new building over three weekends, with two colleagues and a lot of labels.</li>
        </ul>
      </article>

      <article class="job">
        <h3>Shop assistant, Example Books</h3>
        <p class="when"><time datetime="2016-09">September 2016</time> to <time datetime="2018-12">December 2018</time></p>
        <ul>
          <li>Looked after the travel shelves and the till.</li>
          <li>Built the shop's first page for ordering online, which is where all of this began.</li>
        </ul>
      </article>
    </section>

    <section id="skills">
      <h2>Skills</h2>
      <dl class="skills">
        <div><dt>Every week</dt><dd>Python, SQL, KQL, Linux, Wireshark</dd></div>
        <div><dt>Now and then</dt><dd>Bash, PowerShell, HTML and CSS</dd></div>
        <div><dt>Exams</dt><dd>CCNA (2023), Security+ (2024)</dd></div>
        <div><dt>Languages</dt><dd>English, Dutch</dd></div>
      </dl>
    </section>
  </main>

  <footer>
    <p>Made by hand, with HTML and CSS. No cookies.</p>
  </footer>
</body>
</html>
```

**style.css** is the stylesheet from step 2, and below it:

```css
@media print {
  :root {
    color-scheme: light;
    --page: white;
    --card: white;
    --text: black;
    --quiet: #444;
    --accent: black;
  }

  body { font: 10.5pt/1.4 Georgia, serif; }
  h1 { font-size: 22pt; }
  h2 { font-size: 13pt; margin-block: 14pt 6pt; border-bottom: 0.5pt solid black; }
  h3 { font-size: 11pt; }

  .top, footer, summary { display: none; }
  main { max-width: none; padding: 0; }
  .intro { max-width: none; padding: 0; }
  #projects { display: block; }
  .project { padding: 0; margin-bottom: 8pt; border-radius: 0; }
  .project p { margin-top: 2pt; }
  .job { margin-bottom: 10pt; }

  /* what's closed on the screen is open on paper */
  details::details-content { content-visibility: visible; block-size: auto; }

  /* paper can't be clicked */
  .project h3 a::after {
    content: " (" attr(href) ")";
    font-weight: normal;
    font-size: 9pt;
    overflow-wrap: anywhere;
  }

  /* where a page may end */
  h2, h3, .when { break-after: avoid-page; }
  .project, .job, #skills { break-inside: avoid; }
  p, li { orphans: 3; widows: 3; }
}

@page {
  margin: 18mm 16mm;

  @bottom-right {
    content: "Robin Vale, page " counter(page) " of " counter(pages);
    font: 8pt Georgia, serif;
  }
}
```
:::

> [!CHALLENGE]
> A second sheet with four lines on it looks careless. Get the whole CV on **one** sheet, on A4 and on Letter, without removing a word and with no text below 9 points.

:::solution
Add this at the end:

```css
@media print {
  body { font-size: 9.5pt; line-height: 1.3; }
  h2 { margin-block: 9pt 4pt; }
  .project { margin-bottom: 5pt; }
  .job { margin-bottom: 6pt; }
}

@page { margin: 13mm 15mm; }
```

A little from everywhere: the text, the lines, the gaps, the margins. No single change is big enough to notice. The page number is 8 points in step 7, so make that 9 or leave it out. With only one page, nobody needs it.

If it still didn't fit, the honest answer would be to cut words. Small print doesn't make a CV shorter, only harder to read.
:::

## Quick reference

| You want | Write |
|---|---|
| rules for paper only | `@media print { … }` |
| to try them on the screen | DevTools, **Emulate CSS print media type** |
| dark colours, but not on paper | `@media screen and (prefers-color-scheme: dark)` |
| to leave something out | `display: none` |
| the address behind a link | `a::after { content: attr(href) }` |
| folded text on paper | `details::details-content` |
| to keep a block together | `break-inside: avoid` |
| a heading to stay with its text | `break-after: avoid-page` |
| a new page | `break-before: page` |
| margins of the sheet | `@page { margin: 18mm 16mm; }` |
| table headings on every page | use `thead` |
| a background that must be printed | `print-color-adjust: exact` |

## Self-check

**Q1.** You print a dark page and the text comes out pale grey. Why?

:::answer
Browsers leave out the backgrounds to save ink. What's left is light text on white paper. Give the page dark text for print.
:::

**Q2.** Why is it a bad idea to put `break-inside: avoid` on every `section`?

:::answer
A long section doesn't fit in what's left of a page, so it moves to the next one as a whole, and leaves a large gap behind.
:::

**Q3.** Why doesn't the stylesheet say `size: A4`?

:::answer
Not everybody has A4 paper. Without a size, the browser uses the paper that's chosen in the print window.
:::

**Q4.** Your page number shows up in Chrome and not in Firefox. Do you have to fix that?

:::answer
No. Firefox doesn't know margin boxes yet and leaves them out. Nothing important is missing, because the number was only a bonus.
:::

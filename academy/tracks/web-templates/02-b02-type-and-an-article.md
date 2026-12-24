---
title: "B2: Type, and an article that's a pleasure to read"
group: "Part 1: Space, type and colour"
summary: "Choose typefaces without downloading any, make a type scale that grows with the window, and set a long article with an opening letter, notes in the margin, a table and a wide picture."
---
## What you'll build

The page of a small magazine, with one long article. There's a big title, a first letter that hangs into the text, notes that stand beside the text on a wide screen and inside it on a phone, a table, a curve drawn in SVG, and a sentence set large. It follows the reader's light or dark setting.

There isn't a single box, shadow or button on it. When a page like this looks good, it's the type.

## What you'll learn

- Typefaces that are already on people's computers, and which ones go together
- A type scale that grows with the window
- Line length, line height, and how they depend on each other
- A reading column with room for wide things
- The small details of good typesetting: quotes, digits, hyphens

## Two typefaces, no downloads

You need at most two families. A common and safe pair is one **with serifs** (the small feet on the letters) for reading and one **without** for everything around it: labels, captions, tables, the menu.

```css
--serif: Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif;
--sans: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
```

A list like this is a **font stack**. The browser takes the first one that's installed. Charter comes with macOS and iOS, Sitka Text and Cambria with Windows, and Georgia with nearly everything. `serif` at the end is the promise that something fits.

| Mood | A stack to start from |
|---|---|
| calm, for books and magazines | `Charter, "Sitka Text", Cambria, Georgia, serif` |
| elegant, for large titles | `"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif` |
| modern and friendly | `"Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif` |
| neutral, for tools and dashboards | `system-ui, sans-serif` |
| technical | `ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace` |

The price is that your page looks a little different on each system. If it must look the same everywhere, use a web font from your own server ([H10](/tracks/html-css/h10-units-color-and-typography) shows how). Then load two files, not ten.

> [!TIP]
> Two similar typefaces next to each other look like a mistake. Either they differ clearly, or you take one family and use its weights.

## A scale that grows

In [B1](/tracks/web-templates/b01-space-and-a-small-business) you chose your spaces once. Do the same with text sizes. Here each size is the one before it, times 1.25:

```css
/* a scale: every size is the one before it, times 1.25 */
--text-s: 0.875rem;
--text-m: clamp(1.125rem, 1.05rem + 0.35vw, 1.3125rem);
--text-l: calc(var(--text-m) * 1.25);
--text-xl: calc(var(--text-l) * 1.25);
--text-title: clamp(2.5rem, 1.4rem + 5vw, 5rem);
```

`clamp(smallest, wish, largest)` lets the reading size grow from 18 pixels on a phone to 21 on a wide screen. The wish is part `rem`, part `vw`. Keep the `rem` part: with `vw` alone, a reader who asks the browser for larger text gets nothing.

The two larger sizes are worked out from the reading size, so they grow with it. The title isn't on the scale. It has its own `clamp()`, because on a phone it must shrink much more than the text does.

How many sizes does this page use? Five. If you count more than six on a page of yours, two of them are probably the same thing.

## Length and height of a line

```css
body { background: var(--page); color: var(--text); font: var(--text-m)/1.65 var(--serif); overflow-wrap: break-word; }
```

- **Length.** Between 45 and 75 characters is comfortable. The column here is 36rem wide, which gives 55 to 66 characters on a computer. A phone gives about 42, and that's fine too.
- **Height.** The longer the line, the more space the eye needs to find the next one. 1.65 is right for this column. The introduction is larger and shorter, so it gets 1.4, and the title 1.04.

Two properties do the fine work, and both may fail without harm:

```css
article > p { margin-bottom: 1em; text-wrap: pretty; hyphens: auto; }
```

`text-wrap: pretty` avoids a last line with one lonely word. Firefox doesn't know it yet and breaks the lines as always. `hyphens: auto` splits long words, and it needs `lang="en"` on the `html` element to know the rules. On a phone that saves you from large gaps at the end of the lines.

## One column, with exceptions

Text wants to be narrow. A picture wants to be wide. This grid gives both what they want:

```css
/* One column for reading. Its lines have names, so the parts can say where they want to be */
article {
  display: grid;
  grid-template-columns:
    minmax(1.25rem, 1fr)
    [wide-start text-start] minmax(0, 36rem) [text-end wide-end]
    minmax(1.25rem, 1fr);
}
article > * { grid-column: text; }
.head, .wide { grid-column: wide; }
```

The names in square brackets belong to the **lines** between the columns, not to the columns. When two lines are called `wide-start` and `wide-end`, you can write `grid-column: wide`, and it means "from one to the other". On a phone, `text` and `wide` are the same column.

From 64rem on, there's a column on each side:

```css
/* Where there's room, a column on each side */
@media (width >= 64rem) {
  article {
    grid-template-columns:
      minmax(1.25rem, 1fr)
      [wide-start] 11rem
      [text-start] 36rem [text-end]
      11rem [wide-end]
      minmax(1.25rem, 1fr);
  }
}
```

Every child of the article goes into the text column, unless it asks for more. So you can write paragraph after paragraph without a single class.

> [!PITFALL]
> Only the **direct** children of the grid can choose a column. If you wrap three paragraphs in a `div`, the `div` lies in the grid and the paragraphs don't. A `class="wide"` inside it does nothing.

### Notes in the margin

```css
/* A note beside the text where there's room, and inside it where there isn't */
.note { margin-block: 0.5rem 1.5rem; padding-left: 1rem; border-left: 3px solid var(--line); font: var(--text-s)/1.5 var(--sans); color: var(--quiet); }
@media (width >= 64rem) {
  .note { grid-column: text-end / wide-end; grid-row: span 2; margin: 0.4rem 0 0 1.75rem; padding: 0.75rem 0 0; border-left: 0; border-top: 1px solid var(--line); }
}
```

On a phone, a note is a quiet paragraph with a line at its left. Where there's room, it moves into the empty column at the right, next to the paragraph it belongs to. `grid-row: span 2` lets it reach down beside the following paragraph too. Otherwise a long note would push that paragraph away.

The HTML order doesn't change: the note comes right after its paragraph. That's also how a screen reader reads it.

## The details people feel

**The first letter.**

```css
.first::first-letter { float: left; font-size: 3.55em; line-height: 0.8; padding: 0.08em 0.08em 0 0; color: var(--accent); }
.first::first-line { font-variant-caps: small-caps; letter-spacing: 0.02em; }
```

The letter floats at the left, and the text runs around it. The numbers in it fit *this* typeface: its foot must stand on a line of the text. If you change the font, look again. The first line in small capitals leads the eye from the big letter into the normal text.

**Digits.** In the table, `tabular-nums` makes them equally wide and `lining-nums` equally high.

**Real punctuation.** Type the characters printers use, not the ones typewriters had:

| Write | Not | For |
|---|---|---|
| “like this” | "like this" | quotes |
| it’s | it's | an apostrophe |
| 9–14 | 9-14 | from … to |
| 5 × 3 | 5 x 3 | times |
| 20 °C with `&nbsp;` in it | 20 °C | things that must stay on one line |

**A sentence set large.** It gives the eye a place to rest, and a person who only skims reads it. It's a sentence from your text or close to it. Use one or two in a long article, not one for each part.

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>The page that knows the sea: how to read a tide table</title>
  <meta name="description" content="A tide table looks like a page of numbers. Four of them are enough to plan a day at the coast.">
  <style>
    :root {
      color-scheme: light dark;
      --page: light-dark(#fbfcfc, #11191d);
      --text: light-dark(#1b262b, #dbe3e4);
      --quiet: light-dark(#54646b, #9db0b6);
      --line: light-dark(#cfd9dc, #33434a);
      --accent: light-dark(#0b5a7a, #7cc7e6);
      --water: light-dark(#cfe6ee, #1d3e4b);

      --serif: Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif;
      --sans: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;

      /* a scale: every size is the one before it, times 1.25 */
      --text-s: 0.875rem;
      --text-m: clamp(1.125rem, 1.05rem + 0.35vw, 1.3125rem);
      --text-l: calc(var(--text-m) * 1.25);
      --text-xl: calc(var(--text-l) * 1.25);
      --text-title: clamp(2.5rem, 1.4rem + 5vw, 5rem);
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: var(--text-m)/1.65 var(--serif); overflow-wrap: break-word; }
    a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 0.2em; }
    a:hover { text-decoration-thickness: 2px; }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }

    .bar { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem 1.5rem; padding: 1rem 1.25rem; border-bottom: 1px solid var(--line); font: var(--text-s)/1.5 var(--sans); }
    .bar a { color: inherit; }
    .bar .name { font-weight: 700; text-decoration: none; }

    /* One column for reading. Its lines have names, so the parts can say where they want to be */
    article {
      display: grid;
      grid-template-columns:
        minmax(1.25rem, 1fr)
        [wide-start text-start] minmax(0, 36rem) [text-end wide-end]
        minmax(1.25rem, 1fr);
    }
    article > * { grid-column: text; }
    .head, .wide { grid-column: wide; }

    /* Where there's room, a column on each side */
    @media (width >= 64rem) {
      article {
        grid-template-columns:
          minmax(1.25rem, 1fr)
          [wide-start] 11rem
          [text-start] 36rem [text-end]
          11rem [wide-end]
          minmax(1.25rem, 1fr);
      }
    }

    .head { padding-block: clamp(3rem, 8vw, 6rem) 2.5rem; }
    h1 { font-size: var(--text-title); font-weight: 500; line-height: 1.04; letter-spacing: -0.025em; text-wrap: balance; }
    .standfirst { max-width: 34rem; margin-top: 1.5rem; font-size: var(--text-l); line-height: 1.4; color: var(--quiet); text-wrap: pretty; }
    .byline { margin-top: 1.5rem; font: var(--text-s)/1.5 var(--sans); color: var(--quiet); }

    article > p { margin-bottom: 1em; text-wrap: pretty; hyphens: auto; }
    h2 { margin-top: 2.5em; margin-bottom: 0.5em; font: 700 var(--text-l)/1.25 var(--sans); text-wrap: balance; }

    .first::first-letter { float: left; font-size: 3.55em; line-height: 0.8; padding: 0.08em 0.08em 0 0; color: var(--accent); }
    .first::first-line { font-variant-caps: small-caps; letter-spacing: 0.02em; }

    figure { margin-block: 3rem; }
    figure svg { display: block; width: 100%; height: auto; }
    figure text { fill: var(--text); font: 20px var(--sans); }
    @media (width < 40rem) { figure text { font-size: 38px; } }
    figcaption { margin-top: 0.75rem; font: var(--text-s)/1.5 var(--sans); color: var(--quiet); }

    .quote { margin-block: 2.5rem; font-size: var(--text-xl); line-height: 1.3; font-style: italic; text-wrap: balance; color: var(--accent); }

    table { width: 100%; margin-block: 1.75rem; border-collapse: collapse; font: 1rem/1.5 var(--sans); font-variant-numeric: tabular-nums lining-nums; }
    caption { padding-bottom: 0.5rem; text-align: left; font-size: var(--text-s); color: var(--quiet); }
    th, td { padding: 0.5rem 0; border-bottom: 1px solid var(--line); text-align: left; }
    td:not(:first-child), th:not(:first-child) { text-align: right; }

    /* A note beside the text where there's room, and inside it where there isn't */
    .note { margin-block: 0.5rem 1.5rem; padding-left: 1rem; border-left: 3px solid var(--line); font: var(--text-s)/1.5 var(--sans); color: var(--quiet); }
    @media (width >= 64rem) {
      .note { grid-column: text-end / wide-end; grid-row: span 2; margin: 0.4rem 0 0 1.75rem; padding: 0.75rem 0 0; border-left: 0; border-top: 1px solid var(--line); }
    }

    .end { margin-block: 4rem; padding-top: 1.5rem; border-top: 1px solid var(--line); font: 1rem/1.5 var(--sans); }
    .end ul { margin-top: 0.5rem; padding-left: 1.25rem; }
  </style>
</head>
<body>
  <header class="bar">
    <a class="name" href="#top">The Slack Water Letter</a>
    <a href="#more">More to read</a>
  </header>

  <main id="top">
    <article>
      <header class="head">
        <h1>The page that knows the sea</h1>
        <p class="standfirst">A tide table looks like a page of numbers. Four of them are enough to plan a day at the coast, and to get home with dry feet.</p>
        <p class="byline">By Ines Calder, <time datetime="2026-11-08">8 November 2026</time>. 4 minutes to read.</p>
      </header>

      <p class="first">Most coasts have two high tides and two low tides a day. The sea takes a little over six hours to come in, and as long to go out again. That's why a table has about four lines for each day, and why low water on Sunday is some fifty minutes later than it was on Saturday.</p>
      <aside class="note">The moon moves on while the earth turns. A place on the coast needs 24 hours and 50 minutes to face it again.</aside>
      <p>Each line has a time and a height. The time tells you when the water turns. The height tells you how far it will have come by then.</p>

      <table>
        <caption>An invented day in a small harbour</caption>
        <thead><tr><th scope="col">Tide</th><th scope="col">Time</th><th scope="col">Height</th></tr></thead>
        <tbody>
          <tr><td>Low</td><td>03:14</td><td>0.9 m</td></tr>
          <tr><td>High</td><td>09:26</td><td>5.1 m</td></tr>
          <tr><td>Low</td><td>15:38</td><td>1.1 m</td></tr>
          <tr><td>High</td><td>21:51</td><td>4.9 m</td></tr>
        </tbody>
      </table>

      <h2>Slow, fast, slow</h2>
      <p>Between two lines of the table the sea doesn't rise evenly. It starts slowly, hurries in the middle, and slows down again. Sailors use a rule of thumb for this. They split the six hours into six parts, and count twelfths: one, two, three, three, two, one.</p>
      <aside class="note">1 + 2 + 3 + 3 + 2 + 1 = 12. It's a rule for the head, not a measurement. Narrow bays and river mouths do as they like.</aside>
      <p>So in the third and fourth hour, half of all the water arrives. On our invented morning that's more than two metres. A sandbank that was wide and dry when you unpacked your lunch can be an island before you've finished it.</p>

      <figure class="wide">
        <svg viewBox="0 0 880 300" role="img" aria-label="A curve of the water level from 3 am to 3 pm. It rises slowly after low tide, fastest around 6 am, and slows down before high tide at half past nine. Then it falls in the same way.">
          <path d="M0 250 C140 250 190 60 440 60 S740 250 880 250 V300 H0Z" fill="var(--water)"/>
          <path d="M0 250 C140 250 190 60 440 60 S740 250 880 250" fill="none" stroke="var(--accent)" stroke-width="3"/>
          <g stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="4 5"><path d="M440 60V300"/></g>
          <g>
            <text x="8" y="230">low</text><text x="440" y="42" text-anchor="middle">high</text><text x="872" y="232" text-anchor="end">low</text>
          </g>
        </svg>
        <figcaption>One tide in and out. The steep parts are where people get wet feet.</figcaption>
      </figure>

      <p class="quote">The table tells you when the water turns. It doesn't tell you when to turn back.</p>

      <h2>Two weeks at a time</h2>
      <p>Around new moon and full moon, the sun and the moon pull in one line. High tides are higher then, and low tides are lower. These are <strong>spring tides</strong>, and the name has nothing to do with the season. A week later the two pull at right angles, and the sea moves much less. Those are <strong>neap tides</strong>.</p>
      <p>For a walk to an island at low water, choose a spring tide and start before the lowest point, not at it. Then the sea is still going out while you walk. And look at the wind: a strong one from the sea can hold the water in, and no table knows about that.</p>

      <footer class="end" id="more">
        <h2 style="margin-top: 0">More to read</h2>
        <ul>
          <li><a href="#top">Why the fog comes on fine days</a></li>
          <li><a href="#top">A short history of the harbour bell</a></li>
        </ul>
      </footer>
    </article>
  </main>
</body>
</html>
```

The apostrophes in it are straight, so that you can type in the example easily. Your first task is to change that.

## Light and dark

All colours are pairs: `light-dark(for light, for dark)`. Together with `color-scheme: light dark`, the page follows the setting of the reader's system. Try it: in Chrome's DevTools press ⌘⇧P (Ctrl+Shift+P elsewhere) and type `dark`. Look at the curve. It uses the same colours, so it changes too.

In the dark, the same letters look a little bolder than on white. If that bothers you, make the text slightly less bright, not thinner.

## Practice

**1. Print it.** What would you hide on paper, and what happens to the notes?

:::hint
[H22](/tracks/html-css/h22-portfolio) is about printing. Which width does paper have for a media query?
:::

:::answer
```css
@media print {
  :root { color-scheme: light; }
  .bar, .end { display: none; }
  figure, table, .quote { break-inside: avoid; }
  body { font-size: 11pt; }
}
```

An A4 sheet is about 45rem wide for the browser, less than the 64rem of the media query. So the notes come inside the text, as on a phone. That works on paper, and there's nothing to do.
:::

**2. A real photograph.** Replace the curve with a photo. What do you have to add, so that the text doesn't jump when it arrives, and so that a phone doesn't load the large one?

:::answer
```html
<figure class="wide">
  <img src="harbour-880.jpg" srcset="harbour-880.jpg 880w, harbour-1760.jpg 1760w"
       sizes="(width >= 64rem) 58rem, calc(100vw - 2.5rem)"
       width="1760" height="1100" alt="A harbour at low tide. Two boats lie on the mud.">
  <figcaption>The same harbour, six hours later.</figcaption>
</figure>
```

And in the CSS: `figure img { display: block; width: 100%; height: auto; }`. With `width` and `height` in the HTML, the browser knows the shape before the file is there, and leaves the room free.
:::

**3. Another voice.** Change only `--serif`, `--accent` and the weight of the `h1`, so that the page belongs to a magazine about technology. How far do you get with three lines?

:::answer
```css
--serif: system-ui, sans-serif;
--accent: light-dark(#a01850, #ff9ec4);
h1 { font-weight: 800; }
```

Surprisingly far. It's a different magazine now. The first letter needs new numbers, though, or nothing at all: hanging letters suit old typefaces better than new ones.
:::

## Quick reference

| What | A good start |
|---|---|
| reading size | 18 to 21 px, `clamp(1.125rem, 1.05rem + 0.35vw, 1.3125rem)` |
| line length | 45 to 75 characters |
| line height | text 1.5 to 1.7, introduction 1.4, titles 1 to 1.2 |
| scale | times 1.2 (quiet) or 1.25; times 1.333 for loud pages |
| letter spacing | titles −0.02em; text 0; small capitals +0.02em to +0.08em |
| families | two at most |
| sizes on a page | five or six |

## Self-check

> [!CHECK]
> - Why does a `clamp()` for text need a `rem` part in the middle?
> - Longer lines: does the line height go up or down?
> - What does `grid-column: wide` mean, and where does the name come from?
> - Why is the note right after its paragraph in the HTML, when it's shown beside it?

**Next:** [B3](/tracks/web-templates/b03-colour-and-a-landing-page) is about colour. You'll make a whole palette from one number, and let the visitor change it.

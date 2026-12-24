---
title: "B6: Dense but calm: a dashboard"
group: "Part 2: Pages people need"
summary: "Put a lot on one screen without making it loud: a frame with a menu, tiles that know their own width, a bar chart that's really a list, and a table that stays a table on a phone."
---
## What you'll build

Watchfloor, the start page of a small security team. It has a menu, four numbers, a chart of failed sign-ins by the hour, a list of the systems that send logs, and today's alerts. It's a page for people who have it open for eight hours.

The dashboards in [H13](/tracks/html-css/h13-grid) and [H21](/tracks/html-css/h21-capstone-expense-tracker-ui) were about grid and about forms. This one is about **calm**.

## What you'll learn

- Why a dashboard starts with a sentence
- Smaller text and tighter spaces, without a mess
- Container queries: tiles that react to their own width
- A chart made from a list
- States: nothing there, still loading, out of date

## Start with the answer

Most dashboards begin with "Dashboard". This one begins with **"Two alerts are waiting for you"**. That's what the person came to find out. If there are none, the page should say so, and they can close it again.

So before you draw a single tile, write down three questions the page has to answer, in order. Here:

1. Do I have to do something now?
2. Is today different from other days?
3. Can I trust what I see?

The third one is easily forgotten. The tile *Who sends us logs* is there for it. When the mail server has been silent since 11:20, "no alerts from the mail server" means nothing.

## Dense isn't loud

A page like this holds five times as much as a landing page. Four things keep it calm:

- **One text size for nearly everything**, 15 pixels. Only the four numbers and the title are larger. Weight and grey do the rest.
- **System font.** It's made for small text, and it's what the rest of the computer looks like.
- **Colour only for what's wrong.** The menu, the lines and the tiles are grey. When something is red, you see it at once, because nothing else is.
- **Every tile the same.** Same border, same corners, same space inside.

```css
.number strong { display: block; font-size: 2rem; line-height: 1.2; font-weight: 650; letter-spacing: -0.02em; }
.number p { font-size: 0.875rem; }
```

Next to each number is one more line: *5 fewer than yesterday*, *The goal is 15 min*. A number alone doesn't say whether it's good.

## The frame

```css
/* The frame: a menu on the left, and on small screens a row at the top */
.app { display: grid; grid-template-columns: minmax(0, 1fr); min-height: 100vh; }
.side { padding: 0.75rem 1rem; border-bottom: 1px solid var(--line); background: var(--card); }
.brand { font-weight: 750; }
.side ul { display: flex; gap: 0.25rem; overflow-x: auto; margin-top: 0.5rem; }
.side li a { display: block; padding: 0.375rem 0.75rem; border-radius: 0.375rem; color: var(--quiet); text-decoration: none; white-space: nowrap; }
.side li a:hover { color: var(--text); }
.side [aria-current] { background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--text); font-weight: 650; }
main { padding: 1.25rem 1rem 3rem; }
```

On a phone, the menu is a row that you can push sideways. That's better than a button with three lines on it, because you see at once what's there. From 60rem on, it's a column that stays while the page scrolls.

`minmax(0, 1fr)` is important. A plain `1fr` never gets narrower than its content, so one wide table would push the whole page off the screen.

`aria-current="page"` marks where you are, for screen readers, and the CSS uses the same attribute for the look. So the two can't disagree.

## Tiles that know their own width

A media query asks how wide the *window* is. But if the menu takes 13rem, the board is narrower than that. And next month someone wants to put the board into another page. Then only one question is right: how wide is **the place I'm in**?

```css
/* The tiles know their own width, not the window's */
.board { container-type: inline-size; }
.tiles { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: var(--gap); }
.tile { grid-column: 1 / -1; padding: 1rem 1.125rem; border: 1px solid var(--line); border-radius: 0.5rem; background: var(--card); }
@container (width >= 20rem) { .number { grid-column: span 6; } }
@container (width >= 52rem) {
  .number { grid-column: span 3; }
  .main { grid-column: span 8; }
  .aside { grid-column: span 4; }
}
```

`container-type: inline-size` makes the board a container. The rules in `@container` ask for its width. There are twelve columns, because twelve can be divided by two, three and four. On a phone, two numbers stand next to each other; on a wide board, all four do.

The table asks the same question, with its own rules:

```css
/* Where the table is narrow, the machine moves under the name of the alert */
.under { display: none; font-weight: 400; font-size: 0.875rem; color: var(--quiet); }
@container (width < 40rem) { .wide-only { display: none; } .under { display: block; } }
```

Five columns don't fit on a phone. Three do. The other two aren't thrown away: their text moves under the name of the alert. It's in the HTML twice, and one of them is always hidden. For a few words that's fine, and the table stays a real table with real headings.

## A chart that's a list

```html
<ol class="bars">
  <li style="--v: 4"><span>00:00</span> <b>4</b></li>
  <li style="--v: 6"><span>01:00</span> <b>6</b></li>
  <li style="--v: 3"><span>02:00</span> <b>3</b></li>
  <li style="--v: 61" class="peak"><span>03:00</span> <b>61</b></li>
```

(and so on, up to 23:00.) This is an ordered list with 24 entries, "03:00 61". A screen reader reads exactly that. The CSS turns it into bars:

```css
/* A bar chart that's a list. --v is the value, --max the top of the scale */
.chart { --max: 80; margin-top: 1rem; padding-left: 1.75rem; position: relative; }
.bars { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); align-items: end; gap: 2px; height: 11rem; border-bottom: 1px solid var(--quiet); background: repeating-linear-gradient(var(--line) 0 1px, transparent 1px 25%); }
.bars li { position: relative; justify-self: center; width: min(100%, 1.25rem); height: calc(var(--v) / var(--max) * 100%); border-radius: 3px 3px 0 0; background: var(--bar); }
.bars .peak { background: var(--accent); }
.bars li:hover { background: var(--text); }
```

The height of a bar is its value divided by the top of the scale: `calc(var(--v) / var(--max) * 100%)`. The grey lines are a repeating gradient, one for each quarter.

What makes the chart good isn't the CSS:

- **It starts at zero.** Bars must, always. If the scale started at 50, 61 would look eleven times as large as 51.
- **One colour, and one bar that stands out.** The strong bar is the reason why the chart is there. Its number is written on it. The others show theirs when the mouse is on them.
- **The title says what you see.** "The night had one burst, from one address."

Is a chart always right? No. If there are fewer than about five values, write them down. That's what the four tiles do.

> [!NOTE]
> In a real dashboard, a program writes these lines from the data. You only change `--v` and the text. For lines, tooltips and many values, use SVG or a chart library, and still offer the numbers as a table.

## Levels that aren't only colours

```css
.level { display: inline-flex; align-items: center; gap: 0.375rem; font-weight: 650; white-space: nowrap; }
.level::before { content: ""; width: 0.625rem; height: 0.625rem; background: currentColor; }
.high { color: var(--high); }
.high::before { rotate: 45deg; }
.medium { color: var(--medium); }
.medium::before { clip-path: polygon(50% 0, 100% 100%, 0 100%); }
.low { color: var(--low); }
.low::before { border-radius: 50%; }
```

Each level has a word, a colour **and** a shape: a diamond, a triangle, a circle. Someone who can't tell red from orange still finds the high ones quickly, and so does everyone on a bad projector.

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Today: Watchfloor</title>
  <style>
    :root {
      color-scheme: light dark;
      --page:    light-dark(#f1f3f7, #101216);
      --card:    light-dark(#ffffff, #1a1d23);
      --line:    light-dark(#d5dae3, #31363f);
      --quiet:   light-dark(#5a6372, #a2abba);
      --text:    light-dark(#1b2029, #e8ebf0);
      --accent:  light-dark(#2459c4, #8ab4ff);
      --bar:     light-dark(#a9bfec, #40598a);
      --high:    light-dark(#b42318, #ff9a8c);
      --medium:  light-dark(#8a5200, #f5bd5b);
      --low:     light-dark(#5a6372, #a2abba);
      --gap: 1rem;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: 0.9375rem/1.5 system-ui, sans-serif; overflow-wrap: anywhere; }
    h1 { font-size: 1.5rem; line-height: 1.2; letter-spacing: -0.015em; }
    h2 { font-size: 1rem; line-height: 1.3; }
    ul, ol { padding: 0; list-style: none; }
    a { color: var(--accent); }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
    .quiet { color: var(--quiet); }
    .skip { position: absolute; left: 1rem; top: -4rem; z-index: 2; padding: 0.5rem 1rem; background: var(--card); }
    .skip:focus { top: 1rem; }

    /* The frame: a menu on the left, and on small screens a row at the top */
    .app { display: grid; grid-template-columns: minmax(0, 1fr); min-height: 100vh; }
    .side { padding: 0.75rem 1rem; border-bottom: 1px solid var(--line); background: var(--card); }
    .brand { font-weight: 750; }
    .side ul { display: flex; gap: 0.25rem; overflow-x: auto; margin-top: 0.5rem; }
    .side li a { display: block; padding: 0.375rem 0.75rem; border-radius: 0.375rem; color: var(--quiet); text-decoration: none; white-space: nowrap; }
    .side li a:hover { color: var(--text); }
    .side [aria-current] { background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--text); font-weight: 650; }
    main { padding: 1.25rem 1rem 3rem; }

    @media (width >= 60rem) {
      .app { grid-template-columns: 13rem minmax(0, 1fr); }
      .side { position: sticky; top: 0; height: 100vh; padding: 1.25rem 0.75rem; border: 0; border-right: 1px solid var(--line); }
      .brand { padding-inline: 0.75rem; }
      .side ul { flex-direction: column; margin-top: 1.5rem; }
      main { padding: 1.75rem 2rem 3rem; }
    }

    .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 0.75rem 2rem; margin-bottom: 1.25rem; }

    /* The tiles know their own width, not the window's */
    .board { container-type: inline-size; }
    .tiles { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: var(--gap); }
    .tile { grid-column: 1 / -1; padding: 1rem 1.125rem; border: 1px solid var(--line); border-radius: 0.5rem; background: var(--card); }
    @container (width >= 20rem) { .number { grid-column: span 6; } }
    @container (width >= 52rem) {
      .number { grid-column: span 3; }
      .main { grid-column: span 8; }
      .aside { grid-column: span 4; }
    }

    .number strong { display: block; font-size: 2rem; line-height: 1.2; font-weight: 650; letter-spacing: -0.02em; }
    .number p { font-size: 0.875rem; }

    /* A bar chart that's a list. --v is the value, --max the top of the scale */
    .chart { --max: 80; margin-top: 1rem; padding-left: 1.75rem; position: relative; }
    .bars { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); align-items: end; gap: 2px; height: 11rem; border-bottom: 1px solid var(--quiet); background: repeating-linear-gradient(var(--line) 0 1px, transparent 1px 25%); }
    .bars li { position: relative; justify-self: center; width: min(100%, 1.25rem); height: calc(var(--v) / var(--max) * 100%); border-radius: 3px 3px 0 0; background: var(--bar); }
    .bars .peak { background: var(--accent); }
    .bars li:hover { background: var(--text); }
    .bars li::before { content: ""; position: absolute; inset: auto -1px 0; height: 11rem; }
    .bars span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .bars b { position: absolute; bottom: 100%; left: 50%; translate: -50%; padding: 0 0.25rem; background: var(--card); font-size: 0.8125rem; white-space: nowrap; opacity: 0; pointer-events: none; }
    .bars .peak b, .bars li:hover b { opacity: 1; }
    .bars li:hover { z-index: 1; }
    .scale { position: absolute; left: 0; top: 0; height: 11rem; font-size: 0.75rem; }
    .scale span { position: absolute; white-space: nowrap; translate: 0 -50%; }
    .hours { display: flex; justify-content: space-between; margin-top: 0.25rem; font-size: 0.75rem; }

    table { width: 100%; margin-top: 0.75rem; border-collapse: collapse; }
    th, td { padding: 0.625rem 0.75rem 0.625rem 0; border-top: 1px solid var(--line); text-align: left; vertical-align: top; }
    thead th { border: 0; padding-block: 0 0.375rem; font-size: 0.8125rem; font-weight: 500; color: var(--quiet); }
    tbody th { font-weight: 600; }
    .time { font-variant-numeric: tabular-nums; white-space: nowrap; }
    .level { display: inline-flex; align-items: center; gap: 0.375rem; font-weight: 650; white-space: nowrap; }
    .level::before { content: ""; width: 0.625rem; height: 0.625rem; background: currentColor; }
    .high { color: var(--high); }
    .high::before { rotate: 45deg; }
    .medium { color: var(--medium); }
    .medium::before { clip-path: polygon(50% 0, 100% 100%, 0 100%); }
    .low { color: var(--low); }
    .low::before { border-radius: 50%; }

    /* Where the table is narrow, the machine moves under the name of the alert */
    .under { display: none; font-weight: 400; font-size: 0.875rem; color: var(--quiet); }
    @container (width < 40rem) { .wide-only { display: none; } .under { display: block; } }

    @container (width < 20rem) { .level, .time { white-space: normal; } th, td { padding-right: 0.375rem; } }

    .sources li { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 1rem; padding-block: 0.625rem; border-top: 1px solid var(--line); }
    .sources { margin-top: 0.75rem; }
    @media (forced-colors: active) { .bars li, .level::before { forced-color-adjust: none; } }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to the page</a>
  <div class="app">
    <header class="side">
      <p class="brand">Watchfloor</p>
      <nav aria-label="Main">
        <ul>
          <li><a href="#main" aria-current="page">Today</a></li>
          <li><a href="#main">Alerts</a></li>
          <li><a href="#main">Machines</a></li>
          <li><a href="#main">Rules</a></li>
          <li><a href="#main">Settings</a></li>
        </ul>
      </nav>
    </header>

    <main id="main">
      <div class="head">
        <h1>Two alerts are waiting for you</h1>
        <p class="quiet">Thursday 18 June, up to 23:50</p>
      </div>

      <div class="board">
        <div class="tiles">
          <section class="tile number"><h2 class="quiet">Open alerts</h2><strong>2</strong><p class="quiet">5 fewer than yesterday</p></section>
          <section class="tile number"><h2 class="quiet">Time to first look</h2><strong>6 min</strong><p class="quiet">The goal is 15 min</p></section>
          <section class="tile number"><h2 class="quiet">Failed sign-ins</h2><strong>214</strong><p class="quiet">61 of them at 3 am</p></section>
          <section class="tile number"><h2 class="quiet">Machines watched</h2><strong>38</strong><p class="quiet">1 has gone quiet</p></section>

          <section class="tile main">
            <h2>Failed sign-ins, hour by hour</h2>
            <p class="quiet">Per hour. The night had one burst, from one address.</p>
            <div class="chart">
              <div class="scale quiet" aria-hidden="true"><span style="top: 0">80</span><span style="top: 50%">40</span><span style="top: 100%">0</span></div>
              <ol class="bars">
                <li style="--v: 4"><span>00:00</span> <b>4</b></li>
                <li style="--v: 6"><span>01:00</span> <b>6</b></li>
                <li style="--v: 3"><span>02:00</span> <b>3</b></li>
                <li style="--v: 61" class="peak"><span>03:00</span> <b>61</b></li>
                <li style="--v: 9"><span>04:00</span> <b>9</b></li>
                <li style="--v: 2"><span>05:00</span> <b>2</b></li>
                <li style="--v: 3"><span>06:00</span> <b>3</b></li>
                <li style="--v: 5"><span>07:00</span> <b>5</b></li>
                <li style="--v: 12"><span>08:00</span> <b>12</b></li>
                <li style="--v: 18"><span>09:00</span> <b>18</b></li>
                <li style="--v: 9"><span>10:00</span> <b>9</b></li>
                <li style="--v: 7"><span>11:00</span> <b>7</b></li>
                <li style="--v: 8"><span>12:00</span> <b>8</b></li>
                <li style="--v: 14"><span>13:00</span> <b>14</b></li>
                <li style="--v: 11"><span>14:00</span> <b>11</b></li>
                <li style="--v: 6"><span>15:00</span> <b>6</b></li>
                <li style="--v: 5"><span>16:00</span> <b>5</b></li>
                <li style="--v: 8"><span>17:00</span> <b>8</b></li>
                <li style="--v: 6"><span>18:00</span> <b>6</b></li>
                <li style="--v: 4"><span>19:00</span> <b>4</b></li>
                <li style="--v: 3"><span>20:00</span> <b>3</b></li>
                <li style="--v: 5"><span>21:00</span> <b>5</b></li>
                <li style="--v: 2"><span>22:00</span> <b>2</b></li>
                <li style="--v: 3"><span>23:00</span> <b>3</b></li>
              </ol>
              <div class="hours quiet" aria-hidden="true"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>23:00</span></div>
            </div>
          </section>

          <section class="tile aside">
            <h2>Who sends us logs</h2>
            <ul class="sources">
              <li><span>Web servers</span> <span class="quiet">just now</span></li>
              <li><span>Sign-ins</span> <span class="quiet">1 min ago</span></li>
              <li><span>Office network</span> <span class="quiet">2 min ago</span></li>
              <li><span>Mail gateway</span> <span class="level high">silent since 11:20</span></li>
            </ul>
          </section>

          <section class="tile" id="alerts">
            <h2>Alerts today</h2>
            <table>
              <thead><tr><th scope="col">Time</th><th scope="col">What happened</th><th scope="col" class="wide-only">Machine</th><th scope="col">Level</th><th scope="col" class="wide-only">Who has it</th></tr></thead>
              <tbody>
                <tr><td class="time">11:34</td><th scope="row"><a href="#alerts">Mail gateway stopped sending logs</a><span class="under">mail-01, nobody yet</span></th><td class="wide-only">mail-01</td><td><span class="level medium">Medium</span></td><td class="wide-only">Nobody yet</td></tr>
                <tr><td class="time">03:12</td><th scope="row"><a href="#alerts">61 failed sign-ins, then one that worked</a><span class="under">web-01, nobody yet</span></th><td class="wide-only">web-01</td><td><span class="level high">High</span></td><td class="wide-only">Nobody yet</td></tr>
                <tr><td class="time">01:47</td><th scope="row"><a href="#alerts">New administrator account</a><span class="under">files-02, Ana, closed</span></th><td class="wide-only">files-02</td><td><span class="level low">Low</span></td><td class="wide-only">Ana, closed</td></tr>
              </tbody>
            </table>
          </section>
        </div>
      </div>
    </main>
  </div>
</body>
</html>
```

## The states nobody designs

You designed the page with good data. On most days it looks different:

| State | Bad | Better |
|---|---|---|
| nothing there | an empty table | "No alerts today. The last one was on Tuesday." |
| still loading | a spinner over everything | the frame at once, and a grey line in each tile |
| it failed | "Error 500" | "We can't reach the log server. You see the numbers from 13:50." and a button to try again |
| out of date | nothing | the time, always visible, and coloured when it's too old |
| far too much | 4,000 rows | the 20 most important ones, and a link to all |

Build all five. The person who needs this page most needs it on the worst day.

## Practice

**1. No alerts.** Write the HTML for the *Alerts today* tile when there's nothing in it.

:::answer
```html
<section class="tile" id="alerts">
  <h2>Alerts today</h2>
  <p>No alerts so far. The last one was on Tuesday at 16:20.</p>
  <p class="quiet">All 38 machines have sent logs in the last 5 minutes.</p>
</section>
```

The second line is what makes the first one believable. And the title of the page becomes "Nothing is waiting for you".
:::

**2. A meter.** Add a tile that shows how full the log server is: 71% of 2 TB. HTML has an element for that.

:::answer
```html
<section class="tile aside">
  <h2>Room for logs</h2>
  <p><strong>71%</strong> of 2 TB is used</p>
  <meter min="0" max="100" high="80" value="71" aria-label="Used space">71%</meter>
  <p class="quiet">Enough for about 5 weeks</p>
</section>
```

```css
meter { width: 100%; height: 0.75rem; }
```

"Enough for about 5 weeks" is what people want to know. The percentage is only how you work it out.
:::

**3. Denser.** An analyst wants to see twice as many alerts. What do you change first, and what don't you touch?

:::hint
Which value decides how high a row is?
:::

:::answer
The space above and below in `th, td`: from `0.625rem` to `0.25rem`. That nearly halves the height. Don't make the text smaller, and don't take away the lines. Links in rows that are so close together get hard to hit with a finger, so offer it as a choice, or only with `@media (pointer: fine)`, which means "someone with a mouse".
:::

## Quick reference

| Want | Write |
|---|---|
| react to the place, not the window | `container-type: inline-size` and `@container (width >= 40rem)` |
| a column that may get narrower than its content | `minmax(0, 1fr)` |
| the current page in a menu | `aria-current="page"`, and use it in the CSS |
| a row of links on a phone | `display: flex; overflow-x: auto` |
| numbers that line up in a table | `font-variant-numeric: tabular-nums` |
| a level | word + colour + shape |

## Self-check

> [!CHECK]
> - Why does the page begin with a sentence, not with the word "Dashboard"?
> - What's the difference between `@media (width >= 52rem)` and `@container (width >= 52rem)`?
> - Why must a bar chart start at zero?
> - Which five states does a tile need?

**Next:** [B7](/tracks/web-templates/b07-the-small-pages) is about the pages that everyone sees and nobody designs.

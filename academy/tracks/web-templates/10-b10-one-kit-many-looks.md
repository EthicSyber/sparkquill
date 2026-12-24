---
title: "B10: One kit, many looks"
group: "Part 3: A kit of your own"
summary: "Collect what you've built into one stylesheet with five layers. Then change the whole look with one word, and test every part with the most difficult content you can find."
---
## What you'll build

`kit.css`: one file with the parts you need again and again. And one page that shows all of them, with a switch at the top: the same HTML in three looks. A second switch fills the page with difficult content, to see what breaks.

You've made about a dozen pages now. Each one has its own colours, buttons and cards. For the next page, you'd copy from the last one, change a few things, and soon you'd have six slightly different buttons. A kit is the way out.

## What you'll learn

- What goes into a kit, and what doesn't
- Five layers, so that nothing fights
- A look as a list of answers
- Settings that don't leak into the parts inside
- Testing with difficult content

## What goes in

Look through your pages from B1 to B8 and count. What you used **three times** goes into the kit. Everything else stays in its page.

| In the kit | Not in the kit |
|---|---|
| button, card, tag, notice, field, table | the wheel of the bike shop |
| page head and foot | the board of the night train |
| `.wrap`, `.stack`, `.cluster`, `.grid` | the tern |

The things in the right column are what makes a page special. A kit does the ordinary work, so that you have time for them.

## Five layers

```css
@layer reset, look, layout, parts, helpers;
```

This one line decides who wins. Whatever is in a later layer beats all earlier ones, no matter how the selectors are written. You know this from [H20](/tracks/html-css/h20-organizing-css). Here is what each layer is for:

| Layer | Contains | Rule |
|---|---|---|
| `reset` | what browsers do differently | no design |
| `look` | the values, and how plain HTML looks | the only place with colours and fonts |
| `layout` | the four helpers from B1 | only places things |
| `parts` | button, card, field, … | takes every value from `look` |
| `helpers` | `.quiet`, `.lead`, `.hidden` | does one thing, always wins |

Rules **outside** any layer win over all of them. That's useful, too: the CSS of a single page needs no layer and can still change every part.

## A look is a list of answers

All three looks answer the same questions. Here is the first one:

```css
@layer look {
  :root {
    color-scheme: light dark;
    --page:      light-dark(#f5c8bf, #2a0f12);
    --card:      light-dark(#fbe3dd, #3a181b);
    --line:      light-dark(#5c1a1f, #a8625f);
    --text:      light-dark(#3a0d12, #fbdcd5);
    --quiet:     light-dark(#6e2f31, #dfa9a1);
    --accent:    light-dark(#a3131f, #ff9a86);
    --on-accent: light-dark(#fff3f0, #2a0f12);
    --font: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
    --title-font: Rockwell, "Rockwell Nova", "Roboto Slab", Georgia, serif;
    --title-weight: 700;
    --title-tracking: -0.02em;
    --border: 2px;
    --round: 0;
    --round-button: 0;
    --lift: none;
    --air: 1;
  }
}
```

There are eight colours, two fonts, and then the questions people forget: How thick are lines? How round are corners? Is there a shadow? How much air is there?

These last ones make the difference. If you only change colours, you get the same page in another colour. In the switch, compare *Signal* and *Pool*: thin lines, no shadow, hardly round, a font where every letter is equally wide. Then no lines at all, soft shadows and round corners, and more space.

```css
:root[data-look="signal"], :root:has([value="signal"]:checked) {
  color-scheme: dark;
  --page: #0b0f12;
  --card: #12181c;
  --line: #33424a;
  --text: #dbe7e4;
  --quiet: #93a7a8;
  --accent: #b9f73e;
  --on-accent: #10180a;
  --font: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace;
  --title-font: var(--font);
  --title-weight: 600;
  --title-tracking: -0.05em;
  --border: 1px;
  --round: 0.125rem;
  --round-button: 0.125rem;
  --air: 0.85;
}
```

A look only writes down what's different. This one doesn't mention `--lift`, so it stays `none`. And it's always dark: `color-scheme: dark`, with plain colours in place of `light-dark()`.

To use it for a site, write one word in the HTML:

```html
<html lang="en" data-look="signal">
```

The second selector, with `:has()`, is only for the switch on this page. You can delete it.

`--air` is a small trick with a big effect. All spaces are multiplied by it:

```css
--space-s: calc(0.5rem * var(--air));
--space-m: calc(1rem * var(--air));
--space-l: calc(2rem * var(--air));
--space-xl: calc(clamp(3rem, 2rem + 4vw, 5.5rem) * var(--air));
```

## A part has no opinion

```css
.card { position: relative; display: flex; flex-direction: column; gap: var(--space-s); min-width: 0; padding: var(--space-m); border: var(--border) solid var(--line); border-radius: var(--round); background: var(--card); box-shadow: var(--lift); }
```

There's no colour in this line, no number of pixels for the corners, no "is it dark now?". The card asks, and the look answers. **That's the test for every part of a kit:** if you find a colour in it, take it out and give it a name.

Two details that are worth copying:

```css
.card h3 a::after { content: ""; position: absolute; inset: 0; border-radius: inherit; }
.card:has(h3 a:hover) { border-color: var(--accent); }
```

The whole card can be clicked, although only the title is a link. The invisible `::after` covers the card. So a screen reader says "Modem, 1994, link" and doesn't read the whole card as one link.

## Settings that stay where they are

The helpers take settings: `style="--gap: var(--space-l)"`. In B1 that worked well. In a bigger page there's a problem. Custom properties are **inherited**, so the large gap also applies to every `.stack` inside, however deep. Suddenly all paragraphs are far apart.

```css
@property --gap { syntax: "*"; inherits: false; }
@property --min { syntax: "*"; inherits: false; }
```

`@property` describes a custom property. `inherits: false` means: this value is only for the element it stands on.

> [!NOTE]
> For colours and fonts, inheriting is exactly what you want. That's how the look gets into every part. Only turn it off for settings of a single element.

## The page with all parts

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>All parts of the kit</title>
  <style>
    /* kit.css: one kit, many looks. Later layers win over earlier ones. */
    @layer reset, look, layout, parts, helpers;

    /* Layout settings are only for the element they stand on, not for everything inside it. */
    @property --gap { syntax: "*"; inherits: false; }
    @property --min { syntax: "*"; inherits: false; }

    @layer reset {
      *, *::before, *::after { box-sizing: border-box; }
      * { margin: 0; }
      html { scroll-padding-top: 1.5rem; -webkit-text-size-adjust: none; text-size-adjust: none; }
      body { min-height: 100vh; overflow-wrap: break-word; }
      ul[class], ol[class] { padding: 0; list-style: none; }
      img, svg { display: block; max-width: 100%; }
      button, input, select, textarea { font: inherit; color: inherit; }
    }

    /* A look is a list of decisions. Every look answers the same questions. */
    @layer look {
      :root {
        color-scheme: light dark;
        --page:      light-dark(#f5c8bf, #2a0f12);
        --card:      light-dark(#fbe3dd, #3a181b);
        --line:      light-dark(#5c1a1f, #a8625f);
        --text:      light-dark(#3a0d12, #fbdcd5);
        --quiet:     light-dark(#6e2f31, #dfa9a1);
        --accent:    light-dark(#a3131f, #ff9a86);
        --on-accent: light-dark(#fff3f0, #2a0f12);
        --font: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
        --title-font: Rockwell, "Rockwell Nova", "Roboto Slab", Georgia, serif;
        --title-weight: 700;
        --title-tracking: -0.02em;
        --border: 2px;
        --round: 0;
        --round-button: 0;
        --lift: none;
        --air: 1;
      }

      :root[data-look="signal"], :root:has([value="signal"]:checked) {
        color-scheme: dark;
        --page: #0b0f12;
        --card: #12181c;
        --line: #33424a;
        --text: #dbe7e4;
        --quiet: #93a7a8;
        --accent: #b9f73e;
        --on-accent: #10180a;
        --font: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace;
        --title-font: var(--font);
        --title-weight: 600;
        --title-tracking: -0.05em;
        --border: 1px;
        --round: 0.125rem;
        --round-button: 0.125rem;
        --air: 0.85;
      }

      :root[data-look="pool"], :root:has([value="pool"]:checked) {
        --page:      light-dark(#cfe6ff, #0d1b38);
        --card:      light-dark(#ffffff, #18294d);
        --line:      light-dark(#a9c8ec, #3b5080);
        --text:      light-dark(#12244d, #e7efff);
        --quiet:     light-dark(#445880, #aebfe2);
        --accent:    light-dark(#1f45d8, #9db7ff);
        --on-accent: light-dark(#ffffff, #0d1b38);
        --font: ui-rounded, "SF Pro Rounded", Nunito, "Segoe UI", system-ui, sans-serif;
        --title-font: var(--font);
        --title-weight: 800;
        --title-tracking: -0.03em;
        --border: 0px;
        --round: 1.5rem;
        --round-button: 99rem;
        --lift: 0 1px 2px rgb(20 50 120 / 0.12), 0 10px 24px rgb(20 50 120 / 0.14);
        --air: 1.15;
      }

      body { background: var(--page); color: var(--text); font: 1.0625rem/1.6 var(--font); }
      h1, h2, h3 { font-family: var(--title-font); font-weight: var(--title-weight); letter-spacing: var(--title-tracking); line-height: 1.1; text-wrap: balance; }
      h1 { font-size: clamp(2.5rem, 1.4rem + 5vw, 5rem); line-height: 1; }
      h2 { font-size: clamp(1.625rem, 1.3rem + 1.4vw, 2.375rem); }
      h3 { font-size: 1.1875rem; line-height: 1.25; }
      a { color: inherit; text-decoration-color: var(--accent); text-decoration-thickness: 2px; text-underline-offset: 0.2em; }
      a:hover { color: var(--accent); }
      :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
    }

    /* Layout only places things. It has no colours. */
    @layer layout {
      :root {
        --space-s: calc(0.5rem * var(--air));
        --space-m: calc(1rem * var(--air));
        --space-l: calc(2rem * var(--air));
        --space-xl: calc(clamp(3rem, 2rem + 4vw, 5.5rem) * var(--air));
      }
      .wrap { width: min(100% - 2.5rem, 68rem); margin-inline: auto; }
      .stack { display: flex; flex-direction: column; gap: var(--gap, var(--space-m)); }
      .stack > * { min-width: 0; }
      .cluster { display: flex; flex-wrap: wrap; align-items: center; gap: var(--gap, var(--space-m)); }
      .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(var(--min, 16rem), 100%), 1fr)); gap: var(--gap, var(--space-m)); }
      .section { padding-block: var(--space-xl); }
      .text { max-width: 38rem; }
    }

    @layer parts {
      .site-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.5rem 1.5rem; padding-block: var(--space-m); border-bottom: max(var(--border), 1px) solid var(--line); }
      .site-head ul { padding: 0; list-style: none; display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; }
      .site-head a { text-decoration-color: transparent; }
      .site-head :is(a:hover, [aria-current]) { text-decoration-color: var(--accent); }
      .site-name { margin-right: auto; font-family: var(--title-font); font-weight: var(--title-weight); font-size: 1.1875rem; }

      .button { display: inline-block; padding: 0.75rem 1.5rem; border: 2px solid var(--accent); border-radius: var(--round-button); background: var(--accent); color: var(--on-accent); font-weight: 650; line-height: 1.35; text-align: center; text-decoration: none; cursor: pointer; }
      .button:hover { background: color-mix(in oklab, var(--accent) 85%, var(--text)); color: var(--on-accent); }
      .button-quiet, .button-quiet:hover { background: transparent; color: var(--accent); }
      .button-quiet:hover { border-color: var(--text); color: var(--text); }

      .card { position: relative; display: flex; flex-direction: column; gap: var(--space-s); min-width: 0; padding: var(--space-m); border: var(--border) solid var(--line); border-radius: var(--round); background: var(--card); box-shadow: var(--lift); }
      .card .wave { margin: 0 0 var(--space-s); }
      .card h3 a { text-decoration-color: transparent; }
      .card h3 a::after { content: ""; position: absolute; inset: 0; border-radius: inherit; }
      .card:has(h3 a:hover) { border-color: var(--accent); }

      .wave { width: 100%; height: auto; color: var(--accent); }
      .wave path { fill: none; stroke: currentColor; stroke-width: var(--wave-line, 4); stroke-linecap: var(--wave-end, butt); }

      .tag { display: inline-block; padding: 0.0625rem 0.625rem; border: 1px solid var(--accent); border-radius: var(--round-button); color: var(--accent); font-size: 0.875rem; font-weight: 650; }

      .notice { padding: var(--space-m); border: var(--border) solid var(--accent); border-left-width: 0.5rem; border-radius: min(var(--round), 0.75rem); background: var(--card); }

      .field { display: flex; flex-direction: column; gap: 0.375rem; }
      .field label { font-weight: 650; }
      .field :is(input, select, textarea) { width: 100%; padding: 0.6875rem 0.875rem; border: max(var(--border), 1px) solid var(--quiet); border-radius: min(var(--round), 0.75rem); background: var(--card); }
      .field [aria-invalid="true"] { border-color: var(--accent); border-width: 2px; }
      .hint { color: var(--quiet); font-size: 0.9375rem; }

      .table-box { overflow-x: auto; border: max(var(--border), 1px) solid var(--line); border-radius: min(var(--round), 0.75rem); background: var(--card); }
      .table-box table { width: 100%; border-collapse: collapse; }
      .table-box :is(th, td) { padding: 0.625rem var(--space-m); border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
      .table-box tr:last-child > * { border-bottom: 0; }
      .table-box .number { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }

      .site-foot { padding-block: var(--space-l); border-top: max(var(--border), 1px) solid var(--line); color: var(--quiet); }
    }

    /* Helpers do one thing, and they always win. */
    @layer helpers {
      .quiet { color: var(--quiet); }
      .lead { font-size: 1.25rem; line-height: 1.5; }
      .push { margin-top: auto; }
      .hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
      .skip:not(:focus) { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
      .skip:focus { display: inline-block; padding: 0.5rem 1.25rem; }
    }

    /* Only for this page: the switch, and the difficult content */
    .panel { position: sticky; top: 0; z-index: 1; padding-block: 0.625rem; border-bottom: 1px solid var(--line); background: var(--page); }
    .panel fieldset { min-width: 0; padding: 0; border: 0; }
    .panel legend { float: left; margin-right: 1rem; font-weight: 650; }
    .panel label { margin-right: 0.875rem; white-space: nowrap; }
    .panel input { accent-color: var(--accent); }
    @media (height < 30rem) { .panel { position: static; } }
    .hard { display: none; }
    :root:has(#difficult:checked) .hard { display: revert-layer; }
    :root:has(#difficult:checked) .easy { display: none; }
  </style>
</head>
<body>
  <form class="panel" aria-label="How this page looks">
    <div class="wrap cluster">
      <fieldset>
        <legend>Look</legend>
        <label><input type="radio" name="look" value="tape" checked> Tape</label>
        <label><input type="radio" name="look" value="signal"> Signal</label>
        <label><input type="radio" name="look" value="pool"> Pool</label>
      </fieldset>
      <label><input type="checkbox" id="difficult"> Difficult content</label>
    </div>
  </form>

  <div class="wrap">
    <header class="site-head">
      <a class="site-name" href="#">Museum of Lost Sounds</a>
      <nav aria-label="Main">
        <ul class="menu">
          <li><a href="#" aria-current="page">Sounds</a></li>
          <li><a href="#">Visit</a></li>
          <li><a href="#">Give us a sound</a></li>
          <li class="hard"><a href="#">Memberships and donations</a></li>
          <li class="hard"><a href="#">For schools and universities</a></li>
        </ul>
      </nav>
    </header>

    <main>
      <section class="section stack text">
        <p><span class="tag">New this week</span></p>
        <h1><span class="easy">You used to hear this every day</span><span class="hard">Telephonvermittlungsapparate and other sounds that have disappeared from our offices</span></h1>
        <p class="lead">A modem that dials. A coin that falls into a phone. We collect sounds before the last machine that makes them stops.</p>
        <p class="cluster"><a class="button" href="#">Hear the collection</a> <a class="button button-quiet" href="#"><span class="easy">Plan a visit</span><span class="hard">Plan a visit for a group of more than ten people</span></a></p>
      </section>

      <section class="stack" style="--gap: var(--space-l)">
        <h2>Cards</h2>
        <div class="grid">
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" aria-hidden="true"><path d="M5 37v22M15 31v34M25 38v20M35 42v12M45 34v28M55 32v32M65 41v14M75 40v16M85 32v32M95 35v26M105 18v60M115 16v64M125 37v22M135 18v60M145 16v64M155 37v22M165 18v60M175 16v64M185 36v24M195 19v58M205 16v64M215 36v24M225 12v72M235 10v76M245 19v58M255 12v72M265 9v78M275 16v64M285 14v68M295 8v80M305 14v68M315 10v76M325 20v56M335 13v70M345 23v50M355 18v60M365 14v68M375 15v66M385 15v66M395 16v64M405 19v58M415 18v60M425 18v60M435 12v72M445 18v60M455 10v76M465 21v54M475 9v78"/></svg>
          <h3><a href="#">Modem, 1994</a></h3>
          <p>It dials, whistles and hisses for half a minute. Then the internet is there.</p>
          <p class="push"><span class="tag">Office</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" aria-hidden="true"><path d="M5 46v4M15 46v4M25 46v4M35 46v4M45 17v62M55 26v44M65 32v32M75 37v22M85 40v16M95 42v12M105 44v8M115 45v6M125 46v4M135 46v4M145 46v4M155 46v4M165 46v4M175 22v52M185 29v38M195 35v26M205 39v18M215 41v14M225 43v10M235 45v6M245 46v4M255 46v4M265 46v4M275 46v4M285 46v4M295 46v4M305 16v64M315 25v46M325 32v32M335 37v22M345 40v16M355 42v12M365 44v8M375 45v6M385 46v4M395 46v4M405 46v4M415 46v4M425 46v4M435 46v4M445 46v4M455 46v4M465 46v4M475 46v4"/></svg>
          <h3><a href="#">Coin in a phone box</a></h3>
          <p>Three clicks and a clang. Then you had two minutes.</p>
          <p class="push"><span class="tag">Street</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" aria-hidden="true"><path d="M5 17v62M15 17v62M25 34v28M35 44v8M45 44v8M55 44v8M65 17v62M75 17v62M85 34v28M95 44v8M105 44v8M115 44v8M125 17v62M135 17v62M145 34v28M155 44v8M165 44v8M175 44v8M185 17v62M195 17v62M205 34v28M215 44v8M225 44v8M235 44v8M245 17v62M255 17v62M265 44v8M275 46v4M285 46v4M295 46v4M305 40v16M315 40v16M325 44v8M335 44v8M345 44v8M355 44v8M365 17v62M375 17v62M385 34v28M395 44v8M405 44v8M415 44v8M425 17v62M435 17v62M445 34v28M455 44v8M465 44v8M475 44v8"/></svg>
          <h3><a href="#">Floppy drive</a><span class="hard">, 3½ inches, double-sided, high-density, from a computer whose maker no longer exists</span></h3>
          <p>It sounds like a very small person sawing wood.</p>
          <p class="push"><span class="tag">Office</span></p>
        </article>
        </div>
      </section>

      <section class="section grid" style="--gap: var(--space-l); --min: 19rem">
        <form class="stack">
          <h2>Form</h2>
          <p class="field"><label for="sound">Which sound do you miss?</label><input id="sound" aria-describedby="sound-hint"><span class="hint" id="sound-hint">One is enough. You can send more later.</span></p>
          <p class="field"><label for="place">Where did you hear it?</label><select id="place"><option>At home</option><option>At work</option><option>In the street</option></select></p>
          <p class="field hard"><label for="year">Year</label><input id="year" value="nineteen eighty" aria-invalid="true" aria-describedby="year-hint"><span class="hint" id="year-hint">Please write the year in digits, for example 1980.</span></p>
          <p><button class="button" type="button">Send it</button></p>
        </form>

        <div class="stack">
          <h2>Notice and table</h2>
          <div class="notice"><p><strong>Closed on Mondays.</strong> The machines need a rest.</p></div>
          <div class="table-box" tabindex="0" role="region" aria-label="Prices">
            <table>
              <tr><th scope="col">Ticket</th><th scope="col" class="number">Price</th></tr>
              <tr><th scope="row">Adults</th><td class="number">£9</td></tr>
              <tr><th scope="row">Under 16</th><td class="number">free</td></tr>
              <tr class="hard"><th scope="row">Groups from ten people, with a guide who shows you how to repair a record player</th><td class="number">£1,240.00</td></tr>
            </table>
          </div>
        </div>
      </section>
    </main>

    <footer class="site-foot"><p>This page shows every part of the kit. If something looks wrong, repair it here first.</p></footer>
  </div>
</body>
</html>
```

Go through the three looks. Then switch on **Difficult content**, choose **Phone width**, and go through them again.

## Difficult content

Your example texts are kind: short titles, three cards, a name that fits. Real content isn't. So a good page of parts has a second version of everything:

| Try | What usually breaks |
|---|---|
| a word with 32 letters | it sticks out on a phone |
| a button with ten words | it becomes too wide, or the text gets cut off |
| a title with four lines next to one with one line | the cards don't line up any more |
| five links more in the menu | the name of the site gets squeezed |
| a very large number | the column gets narrower than its content |
| nothing at all | an empty box, with borders |

A word like *Telephonvermittlungsapparate* isn't a joke. German, Finnish and Dutch have thousands of them. In English, addresses and file names do the same.

If something sticks out, find out what it is. Paste this into the **Console** of the developer tools. It's a few lines of JavaScript that you don't need to understand:

```js
for (const e of document.querySelectorAll('body *')) {
  if (e.getBoundingClientRect().right > document.documentElement.clientWidth + 1) console.log(e);
}
```

It lists everything whose right edge is outside of the window. Point at a line in the list, and the browser shows you the element on the page.

There are four usual causes, and you know the solutions:

| Cause | Solution |
|---|---|
| a long word | `overflow-wrap: break-word` on `body` |
| a grid column with `1fr` | `minmax(0, 1fr)` |
| something inside flex that won't shrink | `min-width: 0` on it |
| a fixed width | `max-width`, or `min(20rem, 100%)` |

## Practice

**1. A fourth look.** Make one for a place you know: a bakery, a chess club, a hospital. Write down five words about it first. Which word gives which answer?

:::hint
Copy the *Signal* block, give it a new name, and change every line. Look at it in light and in dark.
:::

:::answer
For a chess club: *quiet, old, precise, black and white, wood*.

```css
:root[data-look="club"] {
  --page:      light-dark(#eceae4, #17150f);
  --card:      light-dark(#ffffff, #242118);
  --line:      light-dark(#1b1a17, #8d8672);
  --text:      light-dark(#1b1a17, #efeade);
  --quiet:     light-dark(#5b574c, #b9b29d);
  --accent:    light-dark(#7a4a12, #e0ad6a);
  --on-accent: light-dark(#ffffff, #1f1605);
  --title-font: Didot, "Bodoni MT", Georgia, serif;
  --title-weight: 500;
  --border: 1px;
  --round: 0;
}
```

*Precise* gave thin lines and sharp corners, *wood* gave the accent, *old* gave the font. Check the contrast of `--quiet` on `--page` and of `--on-accent` on `--accent`. Those two fail most often.
:::

**2. A new part.** The kit has no quote. Add one: text, name, place. It has to work in all three looks.

:::answer
```css
@layer parts {
  .quote { padding-left: var(--space-m); border-left: 0.25rem solid var(--accent); }
  .quote p { font-family: var(--title-font); font-size: 1.375rem; line-height: 1.35; }
  .quote footer { margin-top: var(--space-s); color: var(--quiet); }
}
```

```html
<blockquote class="quote">
  <p>I hadn't heard that sound for thirty years, and I knew my old number at once.</p>
  <footer>Ines, from Lisbon</footer>
</blockquote>
```

There's no colour and no font name in it. So it works in all looks, also in those that don't exist yet.
:::

**3. Who wins?** `.quiet` is in the layer `helpers`. The page's own CSS says `p { color: red; }`, outside any layer. Which colour does `<p class="quiet">` have, and why?

:::answer
Red. Rules outside of the layers win over all layers, although a class is normally stronger than an element name. The strength of the selector only counts inside the same layer. So write the CSS of a page with classes, not with element names, or put it into a layer of its own.
:::

## Quick reference

| You want | Write |
|---|---|
| fixed order of layers | `@layer reset, look, layout, parts, helpers;` |
| another look for the site | `<html data-look="signal">` |
| more or less space everywhere | `--air: 0.85` |
| a setting for one element only | `@property --gap { syntax: "*"; inherits: false; }` |
| a card you can click anywhere | `h3 a::after { position: absolute; inset: 0; }` |
| page CSS that wins | put it outside the layers |

## Self-check

> [!CHECK]
> - What belongs in a kit, and what doesn't?
> - Why is a new colour not enough for a new look?
> - Why is `inherits: false` right for `--gap` and wrong for `--accent`?
> - Name four things that often stick out on a phone.

**Next:** the last lesson. You take the kit and build a whole site, and put it online.

---
title: "B11: A whole site, from the first page to the last"
group: "Part 3: A kit of your own"
summary: "Take the kit and build a complete small site: four pages, one for wrong addresses, pictures that travel from page to page, everything a site needs in its head, and a way to put it online."
---
## What you'll build

The site of the Museum of Lost Sounds: a start page, eight sounds, one of them with its own page, a page for visitors, and one for wrong addresses. It has no JavaScript, no pictures to download, and the start page is smaller than one photo.

A site isn't four pages. It's four pages **that belong together**, and that's what this lesson is about.

## What you'll learn

- Planning from questions, not from a menu
- One idea that goes through all pages
- A picture that travels to the next page
- What goes in the head of every page
- Going online, and the list to check before

## Plan with questions

Don't start with a menu ("Home, About, Services, Contact"). Start with who comes, and what they want to know:

| Who | Wants to know | Page |
|---|---|---|
| someone who heard about it | What is this, and is it for me? | the start page |
| someone who's curious | What's there? | the sounds |
| someone with a link from a friend | Why is this so great? | one sound |
| someone who's on the way | Is it open? What does it cost? How do I get there? | visit |

The menu follows from that, and it has two entries. The third row matters more than people think: many visitors never see your start page. They land in the middle. So every page has to say where they are, and has to have a way on.

## The folder

```text
museum/
  index.html
  sounds.html
  modem.html
  visit.html
  404.html
  kit.css       from B10, without changes
  site.css      what only this site needs
  icon.svg
  preview.png   the picture for links in chats, 1200 × 630
  sitemap.xml
```

`kit.css` is everything from `@layer reset, look, …` to the end of the layer `helpers`. Copy it from the `<style>` of the last lesson, with the line and the two `@property` rules at the top.

## One idea for all pages

Each page has a **sound as a row of lines**. The start page has a long, loud one across the whole window. Every machine has its own. And the page for wrong addresses has one, too: it's flat. There's nothing to hear.

```html
<h1>Nothing to hear here</h1>
<p class="lead text">This page doesn't exist. Maybe it did once, and then someone switched it off.</p>
```

That's what makes four pages into one place. It isn't the logo and it isn't the colour. It's an idea that means something here, and that you can play with. In B7 the board of the station did this, in B8 the bird didn't. It was only pretty.

The lines are simple SVG: `M65 20v56` means "go to 65, 20 and draw 56 downwards". In CSS they get the colour of the look, so they also work in the dark.

## What only this site has

```css
/* site.css: only what this site has and the kit doesn't.
   It's in no layer, so it wins over everything in kit.css. */

/* The sound across the whole window */
.banner { overflow: clip; margin-block: var(--space-l); }
.banner .loud { --wave-line: 7; width: max(100%, 60rem); }
@media (prefers-reduced-motion: no-preference) {
  .banner .loud { animation: play 1.6s ease-out; }
}
@keyframes play { from { clip-path: inset(0 100% 0 0); } }

/* Cards of the same width in every group, also when there are only two */
.shelf { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(19rem, 100%), 1fr)); gap: var(--space-m); }

/* A sound takes its picture along to the next page */
@view-transition { navigation: auto; }
::view-transition-group(*) { animation-duration: 0.35s; }
@media (prefers-reduced-motion: reduce) {
  @view-transition { navigation: none; }
}

/* What you hear, second by second */
.score { border-top: var(--border) solid var(--line); }
.score > li { display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 0 var(--space-m); padding-block: var(--space-m); border-bottom: 1px solid var(--line); }
.score time { color: var(--accent); font-weight: 650; font-variant-numeric: tabular-nums; }
```

Because this file is in no layer, it wins over the kit. It's short, and that's a good sign. If it gets longer with every page, look for what belongs in the kit.

`.shelf` is nearly the same as the kit's `.grid`, with **`auto-fill`** in place of `auto-fit`. The difference shows when there are only two cards for three places. With `auto-fit` the two get wider and fill the row. With `auto-fill` the third place stays empty, and all cards on the page have the same width.

## The picture travels

Open *The sounds* and click on the modem. Its lines grow and move to the top of the next page. It's two separate pages, without a script, and it takes one rule in the CSS of both:

```css
@view-transition { navigation: auto; }
```

With this alone, one page fades into the next. For the travelling picture, the browser has to know that the two are the same thing. So both have the same name:

```html
<svg class="wave" style="view-transition-name: modem" …>
```

A name may appear only **once** on each page. That's why every sound has its own.

> [!NOTE]
> This works in all current browsers since December 2026, when Firefox got it. In older ones the next page is simply there, as always. Both pages must be on the same site. It doesn't work if you open the files with a double click, so use Live Preview, as in [H0](/tracks/html-css/h00-lab-setup). For people who don't want movement, it's switched off in `site.css`.

## The start page

This is `index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Museum of Lost Sounds</title>
  <meta name="description" content="A museum for the sounds of machines that nobody uses any more. In Ellerport, open Tuesday to Sunday.">
  <link rel="canonical" href="https://lost-sounds.example/">
  <meta property="og:title" content="Museum of Lost Sounds">
  <meta property="og:description" content="A museum for the sounds of machines that nobody uses any more. In Ellerport, open Tuesday to Sunday.">
  <meta property="og:image" content="https://lost-sounds.example/preview.png">
  <meta name="theme-color" content="#f5c8bf" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#2a0f12" media="(prefers-color-scheme: dark)">
  <link rel="icon" href="icon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="kit.css">
  <link rel="stylesheet" href="site.css">
</head>
<body>
  <a class="skip button" href="#content">Skip to the content</a>
  <div class="wrap">
    <header class="site-head">
      <a class="site-name" href="index.html" aria-current="page">Museum of Lost Sounds</a>
      <nav aria-label="Main">
        <ul>
          <li><a href="sounds.html">Sounds</a></li>
          <li><a href="visit.html">Visit</a></li>
        </ul>
      </nav>
    </header>
  </div>

  <main id="content">
    <div class="wrap section stack" style="padding-bottom: 0">
      <h1>You used to hear this every day</h1>
      <p class="lead text">A modem that dials. A coin that falls into a phone. We collect sounds before the last machine that makes them stops.</p>
      <p class="cluster"><a class="button" href="sounds.html">Look at the sounds</a> <a class="button button-quiet" href="visit.html">Plan a visit</a></p>
    </div>
    <div class="banner">
      <svg class="wave loud" viewBox="0 0 1200 260" aria-hidden="true"><path d="M7 106v48M22 101v58M37 101v58M52 100v60M67 93v74M82 89v82M97 79v102M112 100v60M127 105v50M142 92v76M157 93v74M172 88v84M187 86v88M202 73v114M217 74v112M232 64v132M247 76v108M262 101v58M277 95v70M292 54v152M307 64v132M322 85v90M337 86v88M352 57v146M367 80v100M382 95v70M397 72v116M412 46v168M427 29v202M442 53v154M457 72v116M472 44v172M487 63v134M502 68v124M517 81v98M532 64v132M547 80v100M562 30v200M577 21v218M592 35v190M607 70v120M622 78v104M637 80v100M652 60v140M667 49v162M682 38v184M697 39v182M712 79v102M727 22v216M742 78v104M757 69v122M772 87v86M787 77v106M802 76v108M817 37v186M832 67v126M847 79v102M862 61v138M877 83v94M892 73v114M907 91v78M922 94v72M937 77v106M952 67v126M967 63v134M982 82v96M997 90v80M1012 96v68M1027 87v86M1042 82v96M1057 68v124M1072 92v76M1087 89v82M1102 70v120M1117 87v86M1132 93v74M1147 109v42M1162 100v60M1177 99v62M1192 102v56"/></svg>
    </div>
    <section class="wrap section stack" style="--gap: var(--space-l)">
      <h2>On the machines this month</h2>
      <div class="grid">
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: modem" aria-hidden="true"><path d="M5 37v22M15 31v34M25 38v20M35 42v12M45 34v28M55 32v32M65 41v14M75 40v16M85 32v32M95 35v26M105 18v60M115 16v64M125 37v22M135 18v60M145 16v64M155 37v22M165 18v60M175 16v64M185 36v24M195 19v58M205 16v64M215 36v24M225 12v72M235 10v76M245 19v58M255 12v72M265 9v78M275 16v64M285 14v68M295 8v80M305 14v68M315 10v76M325 20v56M335 13v70M345 23v50M355 18v60M365 14v68M375 15v66M385 15v66M395 16v64M405 19v58M415 18v60M425 18v60M435 12v72M445 18v60M455 10v76M465 21v54M475 9v78"/></svg>
          <h3><a href="modem.html">Modem, 1994</a></h3>
          <p>It dials, whistles and hisses for half a minute. Then the internet is there.</p>
          <p class="push"><span class="tag">Office</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: coin" aria-hidden="true"><path d="M5 46v4M15 46v4M25 46v4M35 46v4M45 17v62M55 26v44M65 32v32M75 37v22M85 40v16M95 42v12M105 44v8M115 45v6M125 46v4M135 46v4M145 46v4M155 46v4M165 46v4M175 22v52M185 29v38M195 35v26M205 39v18M215 41v14M225 43v10M235 45v6M245 46v4M255 46v4M265 46v4M275 46v4M285 46v4M295 46v4M305 16v64M315 25v46M325 32v32M335 37v22M345 40v16M355 42v12M365 44v8M375 45v6M385 46v4M395 46v4M405 46v4M415 46v4M425 46v4M435 46v4M445 46v4M455 46v4M465 46v4M475 46v4"/></svg>
          <h3>Coin in a phone box</h3>
          <p>Three clicks and a clang. Then you had two minutes.</p>
          <p class="push"><span class="tag">Street</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: tube" aria-hidden="true"><path d="M5 18v60M15 28v40M25 37v22M35 23v50M45 24v48M55 38v20M65 30v36M75 23v50M85 31v34M95 38v20M105 27v42M115 28v40M125 39v18M135 32v32M145 28v40M155 34v28M165 39v18M175 30v36M185 31v34M195 40v16M205 34v28M215 31v34M225 36v24M235 40v16M245 33v30M255 34v28M265 41v14M275 36v24M285 33v30M295 37v22M305 40v16M315 35v26M325 36v24M335 41v14M345 37v22M355 35v26M365 39v18M375 40v16M385 36v24M395 37v22M405 42v12M415 38v20M425 37v22M435 40v16M445 41v14M455 38v20M465 38v20M475 42v12"/></svg>
          <h3>Television, switching off</h3>
          <p>A thump, a crackle, and the picture shrinks to a dot.</p>
          <p class="push"><span class="tag">Home</span></p>
        </article>
      </div>
    </section>
    <section class="wrap section grid" style="--gap: var(--space-l)">
      <div class="stack">
        <h2>You may touch everything</h2>
        <p class="text">There are no glass boxes here. Turn the dials, press the keys, drop the coins. Every machine works, and there's always someone near who can repair it.</p>
      </div>
      <div class="notice stack">
        <h3>Dial-up night</h3>
        <p>On the last Friday of each month, forty modems go online together. It's as loud as it sounds.</p>
        <p><a href="visit.html#tickets">Tickets and opening hours</a></p>
      </div>
    </section>
  </main>

  <div class="wrap">
    <footer class="site-foot stack">
      <p>12 Relay Street, Ellerport. Open Tuesday to Sunday, 10 am to 6 pm.</p>
      <p>Do you own a machine that nobody has any more? <a href="mailto:machines@lost-sounds.example">Write to us</a></p>
    </footer>
  </div>
</body>
</html>
```

And this is the same page with both stylesheets inside, so that you can look at it here. The links lead nowhere in this preview:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Museum of Lost Sounds</title>
  <meta name="description" content="A museum for the sounds of machines that nobody uses any more. In Ellerport, open Tuesday to Sunday.">
  <link rel="canonical" href="https://lost-sounds.example/">
  <meta property="og:title" content="Museum of Lost Sounds">
  <meta property="og:description" content="A museum for the sounds of machines that nobody uses any more. In Ellerport, open Tuesday to Sunday.">
  <meta property="og:image" content="https://lost-sounds.example/preview.png">
  <meta name="theme-color" content="#f5c8bf" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#2a0f12" media="(prefers-color-scheme: dark)">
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

    /* site.css: only what this site has and the kit doesn't.
       It's in no layer, so it wins over everything in kit.css. */

    /* The sound across the whole window */
    .banner { overflow: clip; margin-block: var(--space-l); }
    .banner .loud { --wave-line: 7; width: max(100%, 60rem); }
    @media (prefers-reduced-motion: no-preference) {
      .banner .loud { animation: play 1.6s ease-out; }
    }
    @keyframes play { from { clip-path: inset(0 100% 0 0); } }

    /* Cards of the same width in every group, also when there are only two */
    .shelf { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(19rem, 100%), 1fr)); gap: var(--space-m); }

    /* A sound takes its picture along to the next page */
    @view-transition { navigation: auto; }
    ::view-transition-group(*) { animation-duration: 0.35s; }
    @media (prefers-reduced-motion: reduce) {
      @view-transition { navigation: none; }
    }

    /* What you hear, second by second */
    .score { border-top: var(--border) solid var(--line); }
    .score > li { display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 0 var(--space-m); padding-block: var(--space-m); border-bottom: 1px solid var(--line); }
    .score time { color: var(--accent); font-weight: 650; font-variant-numeric: tabular-nums; }
  </style>
</head>
<body>
  <a class="skip button" href="#content">Skip to the content</a>
  <div class="wrap">
    <header class="site-head">
      <a class="site-name" href="index.html" aria-current="page">Museum of Lost Sounds</a>
      <nav aria-label="Main">
        <ul>
          <li><a href="sounds.html">Sounds</a></li>
          <li><a href="visit.html">Visit</a></li>
        </ul>
      </nav>
    </header>
  </div>

  <main id="content">
    <div class="wrap section stack" style="padding-bottom: 0">
      <h1>You used to hear this every day</h1>
      <p class="lead text">A modem that dials. A coin that falls into a phone. We collect sounds before the last machine that makes them stops.</p>
      <p class="cluster"><a class="button" href="sounds.html">Look at the sounds</a> <a class="button button-quiet" href="visit.html">Plan a visit</a></p>
    </div>
    <div class="banner">
      <svg class="wave loud" viewBox="0 0 1200 260" aria-hidden="true"><path d="M7 106v48M22 101v58M37 101v58M52 100v60M67 93v74M82 89v82M97 79v102M112 100v60M127 105v50M142 92v76M157 93v74M172 88v84M187 86v88M202 73v114M217 74v112M232 64v132M247 76v108M262 101v58M277 95v70M292 54v152M307 64v132M322 85v90M337 86v88M352 57v146M367 80v100M382 95v70M397 72v116M412 46v168M427 29v202M442 53v154M457 72v116M472 44v172M487 63v134M502 68v124M517 81v98M532 64v132M547 80v100M562 30v200M577 21v218M592 35v190M607 70v120M622 78v104M637 80v100M652 60v140M667 49v162M682 38v184M697 39v182M712 79v102M727 22v216M742 78v104M757 69v122M772 87v86M787 77v106M802 76v108M817 37v186M832 67v126M847 79v102M862 61v138M877 83v94M892 73v114M907 91v78M922 94v72M937 77v106M952 67v126M967 63v134M982 82v96M997 90v80M1012 96v68M1027 87v86M1042 82v96M1057 68v124M1072 92v76M1087 89v82M1102 70v120M1117 87v86M1132 93v74M1147 109v42M1162 100v60M1177 99v62M1192 102v56"/></svg>
    </div>
    <section class="wrap section stack" style="--gap: var(--space-l)">
      <h2>On the machines this month</h2>
      <div class="grid">
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: modem" aria-hidden="true"><path d="M5 37v22M15 31v34M25 38v20M35 42v12M45 34v28M55 32v32M65 41v14M75 40v16M85 32v32M95 35v26M105 18v60M115 16v64M125 37v22M135 18v60M145 16v64M155 37v22M165 18v60M175 16v64M185 36v24M195 19v58M205 16v64M215 36v24M225 12v72M235 10v76M245 19v58M255 12v72M265 9v78M275 16v64M285 14v68M295 8v80M305 14v68M315 10v76M325 20v56M335 13v70M345 23v50M355 18v60M365 14v68M375 15v66M385 15v66M395 16v64M405 19v58M415 18v60M425 18v60M435 12v72M445 18v60M455 10v76M465 21v54M475 9v78"/></svg>
          <h3><a href="modem.html">Modem, 1994</a></h3>
          <p>It dials, whistles and hisses for half a minute. Then the internet is there.</p>
          <p class="push"><span class="tag">Office</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: coin" aria-hidden="true"><path d="M5 46v4M15 46v4M25 46v4M35 46v4M45 17v62M55 26v44M65 32v32M75 37v22M85 40v16M95 42v12M105 44v8M115 45v6M125 46v4M135 46v4M145 46v4M155 46v4M165 46v4M175 22v52M185 29v38M195 35v26M205 39v18M215 41v14M225 43v10M235 45v6M245 46v4M255 46v4M265 46v4M275 46v4M285 46v4M295 46v4M305 16v64M315 25v46M325 32v32M335 37v22M345 40v16M355 42v12M365 44v8M375 45v6M385 46v4M395 46v4M405 46v4M415 46v4M425 46v4M435 46v4M445 46v4M455 46v4M465 46v4M475 46v4"/></svg>
          <h3>Coin in a phone box</h3>
          <p>Three clicks and a clang. Then you had two minutes.</p>
          <p class="push"><span class="tag">Street</span></p>
        </article>
        <article class="card">
          <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: tube" aria-hidden="true"><path d="M5 18v60M15 28v40M25 37v22M35 23v50M45 24v48M55 38v20M65 30v36M75 23v50M85 31v34M95 38v20M105 27v42M115 28v40M125 39v18M135 32v32M145 28v40M155 34v28M165 39v18M175 30v36M185 31v34M195 40v16M205 34v28M215 31v34M225 36v24M235 40v16M245 33v30M255 34v28M265 41v14M275 36v24M285 33v30M295 37v22M305 40v16M315 35v26M325 36v24M335 41v14M345 37v22M355 35v26M365 39v18M375 40v16M385 36v24M395 37v22M405 42v12M415 38v20M425 37v22M435 40v16M445 41v14M455 38v20M465 38v20M475 42v12"/></svg>
          <h3>Television, switching off</h3>
          <p>A thump, a crackle, and the picture shrinks to a dot.</p>
          <p class="push"><span class="tag">Home</span></p>
        </article>
      </div>
    </section>
    <section class="wrap section grid" style="--gap: var(--space-l)">
      <div class="stack">
        <h2>You may touch everything</h2>
        <p class="text">There are no glass boxes here. Turn the dials, press the keys, drop the coins. Every machine works, and there's always someone near who can repair it.</p>
      </div>
      <div class="notice stack">
        <h3>Dial-up night</h3>
        <p>On the last Friday of each month, forty modems go online together. It's as loud as it sounds.</p>
        <p><a href="visit.html#tickets">Tickets and opening hours</a></p>
      </div>
    </section>
  </main>

  <div class="wrap">
    <footer class="site-foot stack">
      <p>12 Relay Street, Ellerport. Open Tuesday to Sunday, 10 am to 6 pm.</p>
      <p>Do you own a machine that nobody has any more? <a href="mailto:machines@lost-sounds.example">Write to us</a></p>
    </footer>
  </div>
</body>
</html>
```

## What's in the head

You know most of it from [H6](/tracks/html-css/h06-page-structure-and-semantics). For a whole site, the question is what changes from page to page:

| | On every page the same | Different on every page |
|---|---|---|
| in the tab and in search results | the name at the end | `title`, `description` |
| in chats | `og:image`, if you only have one | `og:title`, `og:description` |
| the real address | | `canonical` |
| looks | `icon`, stylesheets, `theme-color` | |

`theme-color` is there twice, once for light and once for dark. On a phone, the browser's own bar then has the colour of the page.

The description isn't for you, it's for someone who has ten results in front of them. "A museum for the sounds of machines that nobody uses any more. In Ellerport, open Tuesday to Sunday." That's what it is, where, and when.

The icon is a small SVG:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
  <rect width="32" height="32" fill="#a3131f"/>
  <path d="M6 13v6M11 9v14M16 4v24M21 11v10M26 14v4" stroke="#fff3f0" stroke-width="3"/>
</svg>
```

It has to be recognizable at 16 pixels. Five lines are, a word isn't.

## The other pages

Everything from `<!doctype html>` to `<main>`, and the foot, is the same as on the start page. Only the title, the description, the address and `aria-current="page"` change. Here is what's inside `<main>`.

**`modem.html`**

```html
<article>
  <div class="wrap section stack" style="padding-bottom: 0">
    <p><a href="sounds.html">All sounds</a></p>
    <h1>Modem, 1994</h1>
    <p class="lead text">Two machines meet on a telephone line. They have 28 seconds to agree on a language, and you can hear them do it.</p>
  </div>
  <div class="banner wrap">
    <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: modem" aria-hidden="true"><path d="M5 37v22M15 31v34M25 38v20M35 42v12M45 34v28M55 32v32M65 41v14M75 40v16M85 32v32M95 35v26M105 18v60M115 16v64M125 37v22M135 18v60M145 16v64M155 37v22M165 18v60M175 16v64M185 36v24M195 19v58M205 16v64M215 36v24M225 12v72M235 10v76M245 19v58M255 12v72M265 9v78M275 16v64M285 14v68M295 8v80M305 14v68M315 10v76M325 20v56M335 13v70M345 23v50M355 18v60M365 14v68M375 15v66M385 15v66M395 16v64M405 19v58M415 18v60M425 18v60M435 12v72M445 18v60M455 10v76M465 21v54M475 9v78"/></svg>
  </div>
  <div class="wrap section grid" style="--gap: var(--space-l); --min: 20rem; padding-top: 0">
    <section class="stack">
      <h2>What you hear</h2>
      <ol class="score">
        <li><time datetime="PT0S">0:00</time> <p>The dial tone. The line is free.</p></li>
        <li><time datetime="PT2S">0:02</time> <p>Ten quick double tones, one for each digit of the number.</p></li>
        <li><time datetime="PT8S">0:08</time> <p>The other side picks up and holds one high note.</p></li>
        <li><time datetime="PT14S">0:14</time> <p>Two bounces, like a spring. They're measuring the echo on the line.</p></li>
        <li><time datetime="PT20S">0:20</time> <p>Hissing. That's both of them talking at the same time, at full speed.</p></li>
        <li><time datetime="PT28S">0:28</time> <p>Silence. You're online, and nobody in the house can use the phone.</p></li>
      </ol>
    </section>
    <section class="stack">
      <h2>Why it was so loud</h2>
      <p>It didn't have to be. The speaker was there so that you could hear if something went wrong: a busy line, or a person who said "Hello?". Once the two machines understood each other, the speaker was switched off.</p>
      <p>Most people could tell after ten seconds whether it would work today.</p>
      <div class="notice"><p><strong>Try it here.</strong> The modem stands on the first floor, between the fax and the coffee machine.</p></div>
    </section>
  </div>
</article>
```

This is the page that friends send each other, so it has the best text. There's no sound to play here, and that's allowed: the list tells you what you'd hear, second by second. If you add a recording one day, keep the list. It's what deaf people read, and what everyone else reads on a train.

**`visit.html`**

```html
<div class="wrap section stack">
  <h1>Come and listen</h1>
  <p class="lead text">Open Tuesday to Sunday, 10 am to 6 pm. Most people stay for an hour and a half.</p>
  <div class="notice text"><p><strong>Closed on Mondays.</strong> The machines need a rest.</p></div>
</div>
<div class="wrap section grid" style="--gap: var(--space-l); --min: 20rem; padding-top: 0">
  <section class="stack" id="tickets">
    <h2>Tickets</h2>
    <div class="table-box" tabindex="0" role="region" aria-label="Ticket prices">
      <table>
        <tr><th scope="col">Ticket</th><th scope="col" class="number">Price</th></tr>
        <tr><th scope="row">Adults</th><td class="number">£9</td></tr>
        <tr><th scope="row">Under 16</th><td class="number">free</td></tr>
        <tr><th scope="row">Dial-up night, last Friday of the month</th><td class="number">£12</td></tr>
      </table>
    </div>
    <p>You buy them at the door. Only the dial-up night sells out: <a href="mailto:tickets@lost-sounds.example">write to us</a> to keep a place.</p>
  </section>
  <section class="stack">
    <h2>Getting here</h2>
    <p>12 Relay Street, Ellerport. Tram 4 stops at the door, and yes, it still has the bell.</p>
    <h3>If you don't like loud places</h3>
    <p>On Wednesdays before noon, only one machine runs at a time. We have ear protection for every age.</p>
    <h3>Steps</h3>
    <p>There are none. The lift goes to both floors, and every machine can be reached sitting down.</p>
  </section>
</div>
```

The opening hours are the first line, and "Closed on Mondays" is the only thing with a border. If this page could only say one thing, it would be that. Below it, in plain words, is what some people have to know before they can come at all: how loud it is, and whether there are steps.

**`sounds.html`** has the same cards as the start page, all eight of them, in three groups with the class `shelf`:

```html
  <h2>At home</h2>
  <div class="shelf">
    <article class="card">
      <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: tube" aria-hidden="true"><path d="M5 18v60M15 28v40M25 37v22M35 23v50M45 24v48M55 38v20M65 30v36M75 23v50M85 31v34M95 38v20M105 27v42M115 28v40M125 39v18M135 32v32M145 28v40M155 34v28M165 39v18M175 30v36M185 31v34M195 40v16M205 34v28M215 31v34M225 36v24M235 40v16M245 33v30M255 34v28M265 41v14M275 36v24M285 33v30M295 37v22M305 40v16M315 35v26M325 36v24M335 41v14M345 37v22M355 35v26M365 39v18M375 40v16M385 36v24M395 37v22M405 42v12M415 38v20M425 37v22M435 40v16M445 41v14M455 38v20M465 38v20M475 42v12"/></svg>
      <h3>Television, switching off</h3>
      <p>A thump, a crackle, and the picture shrinks to a dot.</p>
      <p class="push"><span class="tag">Home</span></p>
    </article>
    <article class="card">
      <svg class="wave" viewBox="0 0 480 96" style="view-transition-name: shutter" aria-hidden="true"><path d="M5 46v4M15 46v4M25 46v4M35 46v4M45 46v4M55 46v4M65 46v4M75 46v4M85 46v4M95 46v4M105 45v6M115 42v12M125 37v22M135 28v40M145 10v76M155 25v46M165 36v24M175 42v12M185 45v6M195 46v4M205 46v4M215 46v4M225 46v4M235 44v8M245 40v16M255 34v28M265 26v44M275 36v24M285 42v12M295 45v6M305 46v4M315 46v4M325 46v4M335 46v4M345 46v4M355 46v4M365 46v4M375 46v4M385 46v4M395 46v4M405 46v4M415 46v4M425 46v4M435 46v4M445 46v4M455 46v4M465 46v4M475 46v4"/></svg>
      <h3>Camera with film</h3>
      <p>A click, and the small hope that you'd wound it on.</p>
      <p class="push"><span class="tag">Home</span></p>
    </article>
  </div>
</section>
```

Only the modem has a link, because only the modem has a page. A link to a page that doesn't exist yet is worse than none.

**`404.html`** has its flat line. All its links begin with `/`, because it can appear at any depth:

```html
<div class="wrap section stack">
  <h1>Nothing to hear here</h1>
  <p class="lead text">This page doesn't exist. Maybe it did once, and then someone switched it off.</p>
</div>
<div class="banner">
  <svg class="wave loud" viewBox="0 0 1200 96" aria-hidden="true"><path d="M5 46v4M15 46v4M25 46v4M35 46v4M45 46v4M55 46v4M65 46v4M75 46v4M85 46v4M95 46v4M105 46v4M115 46v4M125 46v4M135 46v4M145 46v4M155 46v4M165 46v4M175 46v4M185 46v4M195 46v4M205 46v4M215 46v4M225 46v4M235 46v4M245 46v4M255 46v4M265 46v4M275 46v4M285 46v4M295 46v4M305 46v4M315 46v4M325 46v4M335 46v4M345 46v4M355 46v4M365 46v4M375 46v4M385 46v4M395 46v4M405 46v4M415 46v4M425 46v4M435 46v4M445 46v4M455 46v4M465 46v4M475 46v4M485 46v4M495 46v4M505 46v4M515 46v4M525 46v4M535 46v4M545 46v4M555 46v4M565 46v4M575 46v4M585 46v4M595 46v4M605 46v4M615 46v4M625 46v4M635 46v4M645 46v4M655 46v4M665 46v4M675 46v4M685 46v4M695 46v4M705 46v4M715 46v4M725 46v4M735 46v4M745 46v4M755 46v4M765 46v4M775 46v4M785 46v4M795 46v4M805 46v4M815 46v4M825 46v4M835 46v4M845 46v4M855 46v4M865 46v4M875 46v4M885 46v4M895 46v4M905 46v4M915 46v4M925 46v4M935 46v4M945 46v4M955 46v4M965 46v4M975 46v4M985 46v4M995 46v4M1005 46v4M1015 46v4M1025 46v4M1035 46v4M1045 46v4M1055 46v4M1065 46v4M1075 46v4M1085 46v4M1095 46v4M1105 46v4M1115 46v4M1125 46v4M1135 46v4M1145 46v4M1155 46v4M1165 46v4M1175 46v4M1185 46v4M1195 46v4"/></svg>
</div>
<div class="wrap section stack">
  <p class="cluster"><a class="button" href="/sounds.html">Look at the sounds</a> <a class="button button-quiet" href="/index.html">To the start page</a></p>
</div>
```

## How heavy is it?

| The start page | Size | Sent, compressed |
|---|---|---|
| `index.html` | 6.3 KB | 2.5 KB |
| `kit.css` | 7.9 KB | 2.6 KB |
| `site.css` | 1.2 KB | 0.6 KB |
| `icon.svg` | 0.2 KB | 0.2 KB |
| **together** | 15.7 KB | 5.9 KB |

That's all, and it's why it opens at once, even with bad reception. A single photo from a phone has 3,000 KB. So before you search for clever tricks, ask what you need at all. Three questions remove most of the weight of a normal site:

1. Does this need a picture, or do a few lines of SVG do it?
2. Does this need its own font? Each one has 20 to 100 KB, and the text can jump when it arrives.
3. Does this need a script?

If you do use photos, give each one `width` and `height`, `loading="lazy"` when it's further down, and a small version for phones. [H3](/tracks/html-css/h03-links-images-and-media) shows how.

## Put it online

GitHub Pages does this for free. If you've used Git before, it takes a few minutes:

1. Make a new public repository, for example `museum`, and push the folder.
2. On GitHub, open **Settings**, then **Pages**. Under *Build and deployment*, choose *Deploy from a branch*, your branch `main`, and the folder `/ (root)`.
3. Wait a minute. The address is `https://your-name.github.io/museum/`.

> [!PITFALL]
> Your site is now in the folder `/museum/`, not at the top. All links without a `/` at the beginning still work. In `404.html`, write `/museum/` in front: `/museum/kit.css`, `/museum/sounds.html`. With your own domain, you don't need that.

Then put the real address into `canonical`, `og:image` and the sitemap:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://lost-sounds.example/</loc></url>
  <url><loc>https://lost-sounds.example/sounds.html</loc></url>
  <url><loc>https://lost-sounds.example/modem.html</loc></url>
  <url><loc>https://lost-sounds.example/visit.html</loc></url>
</urlset>
```

## The list before it goes online

This is everything from the track, in the order in which mistakes are found:

**Look**
- At 320 pixels, on a real phone, and on a wide screen: does nothing stick out?
- Squint. Do you still see what's most important?
- In light and in dark
- What will people remember tomorrow?

**Words**
- Does every page say what it is, in the first line?
- No text left over from the template: search for *lorem*, for *example* and for the names from this lesson
- Every price, date and address is right

**Everyone**
- Go through each page with Tab only. Do you always see where you are?
- Text at 200%, with **Ctrl +** or **⌘ +**
- Each picture has an `alt`, also if it's empty
- One `<h1>` for each page, and no level left out

**Machines**
- The [HTML validator](https://validator.w3.org) finds no errors
- Lighthouse, in the developer tools of Chrome: read each hint, and don't chase the number
- Every link works, also the one in the foot
- A wrong address shows your page, with the status code 404

> [!NOTE]
> A CSS checker may not know `@view-transition` and `@property` yet. Those two messages are fine.

## Practice

**1. A second machine.** Write the page for the tram bell. Which parts do you need, and what do you have to change so that its picture travels, too?

:::answer
Copy `modem.html` to `bell.html`. Change the title, the description, `canonical`, and everything in `<article>`. Copy the bell's `<svg>` from `sounds.html` into the banner. It already has the name `bell`, so it travels as soon as the card has a link:

```html
<h3><a href="bell.html">Tram bell, worked by foot</a></h3>
```

Don't forget the sitemap. And the card is also on other pages if you put it on the start page.
:::

**2. Another museum.** Add `data-look="signal"` to all pages. What works at once, and what doesn't fit any more?

:::answer
All parts and all pictures change at once, because they take their values from the look. Two things don't: `theme-color` in the head and the colours of the icon are still pink and red. CSS can't reach them, so change them by hand: `#0b0f12`, and `#b9f73e` for the icon.
:::

**3. Yours.** Make a site with four pages about something **you** know better than others. Write the table with the questions first. Then find the one idea that goes through all pages.

:::hint
The idea is often in the thing itself. What does it look like when you draw it with ten lines? What does it look like on the page for wrong addresses?
:::

:::answer
There's no right answer, but there's a test. Show someone the site for ten seconds, close it, and ask two questions: "What was it about?" and "What did it look like?". If they can answer the first, it's a good site. If they can answer both, it's yours.
:::

## Quick reference

| You want | Write |
|---|---|
| a smooth way to the next page | `@view-transition { navigation: auto; }` |
| something that travels along | the same `view-transition-name` on both pages |
| cards of the same width, always | `repeat(auto-fill, …)` |
| cards that fill the row | `repeat(auto-fit, …)` |
| a coloured browser bar on phones | `<meta name="theme-color" … media="…">` |
| the one true address | `<link rel="canonical" href="https://…">` |
| a page for wrong addresses | `404.html` in the top folder |

## Self-check

> [!CHECK]
> - Which question does each page of your site answer?
> - Why may a `view-transition-name` only be there once on a page?
> - What changes in the head from page to page?
> - Why do the links in `404.html` begin with `/`?

## You're done

You have twelve lessons behind you, and more than a dozen templates, a kit and a site in front of you. Space, type, colour, depth, motion, calm: when a page doesn't look right, you now know which of them to look at.

Two good ways on: [H22](/tracks/html-css/h22-portfolio) is a portfolio that shows what you've made, and the [JavaScript](/tracks/javascript) track brings your pages to life.

---
title: "B1: Space, and a page for a small business"
group: "Part 1: Space, type and colour"
summary: "Choose seven spaces and use no others, write four small layout helpers, and build a complete page for a repair shop with them: a hero, steps, prices, opening hours."
---
## What you'll build

A page for a bicycle repair shop. It has the parts that nearly every small business needs: a strong opening, how it works, what it costs, when it's open and where it is. Swap the words and the wheel, and it's a page for a bakery, a dentist or a guitar teacher.

## What you'll learn

- A scale of spaces, and why seven are enough
- Layout helpers: small classes that only place things
- A hero with a large picture that can't cover the text
- Prices, steps and opening hours in the right HTML
- What to do when the content isn't the content you planned for

## Why pages look restless

Open the stylesheet of a page that looks slightly wrong, and you often find this: `padding: 18px` here, `22px` there, `margin-top: 25px`, `gap: 15px`. Nobody sees that one gap is three pixels larger than another. But everybody sees that nothing matches.

The cure is to decide **once**. You choose a few spaces, give them names, and never write another number.

```css
--space-1: 0.25rem;
--space-2: 0.5rem;
--space-3: 1rem;
--space-4: 1.5rem;
--space-5: 2.5rem;
--space-6: 4rem;
--space-7: clamp(4rem, 2.5rem + 6vw, 7rem);
```

Each step is about one and a half times the one before. That's why they're easy to tell apart, and why you never wonder whether to use 1 or 1.125.

| Name | Size | Use it for |
|---|---|---|
| `--space-1`, `--space-2` | 4 and 8 px | inside a small thing: a label and its value |
| `--space-3`, `--space-4` | 16 and 24 px | between things in a group |
| `--space-5`, `--space-6` | 40 and 64 px | between groups |
| `--space-7` | 64 to 112 px | above and below a part of the page |

The last one grows with the window. A phone has no room for 112 pixels of nothing, and on a large screen 64 looks tight.

How do you choose? Start with the space you think is right, then try the **next larger** one. Beginners nearly always take too little.

## Four layout helpers

Look at any page, and you find the same few arrangements again and again. Write each one once, as a class that does nothing but place its children:

```css
.wrap { width: min(100% - 2.5rem, 66rem); margin-inline: auto; }
.stack { display: flex; flex-direction: column; gap: var(--gap, var(--space-3)); }
.cluster { display: flex; flex-wrap: wrap; align-items: center; gap: var(--gap, var(--space-3)); }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(var(--min, 17rem), 100%), 1fr)); gap: var(--gap, var(--space-5)); }
.section { padding-block: var(--space-7); }
```

- **`.wrap`** holds the content in the middle, with at least 20 pixels free on each side. `min()` takes the smaller of the two values, so you don't need a media query.
- **`.stack`** puts things under each other with the same gap.
- **`.cluster`** puts things next to each other, and starts a new line when they don't fit. For menus, tags and buttons.
- **`.grid`** makes as many equal columns as fit.
- **`.section`** is the space above and below a part.

`var(--gap, var(--space-3))` means: use `--gap` if somebody has set it, otherwise `--space-3`. So you can change the gap where you need it, in the HTML or in the CSS:

```html
<li class="stack" style="--gap: var(--space-2)">
  <h3>Bring it in</h3>
  <p class="quiet">No appointment. We look at it together, and you hear the price straight away.</p>
</li>
```

> [!NOTE]
> A `style` attribute that only sets a custom property is a good way to pass a value to a class. But a site with a strict security policy (a Content Security Policy without `unsafe-inline`) blocks every `style` attribute. There, write a class such as `.tight { --gap: var(--space-2); }`.

### The grid that decides for itself

The `.grid` line looks frightening. Read it from the inside:

| Part | Meaning |
|---|---|
| `var(--min, 17rem)` | a column should be at least 17rem wide |
| `min(…, 100%)` | but never wider than the page, or a small phone would scroll sideways |
| `minmax(…, 1fr)` | at least that, and an equal share of what's left |
| `repeat(auto-fit, …)` | as many of those columns as fit |

Three columns on a wide screen, two on a tablet, one on a phone, and no media query. People often leave out the `min(…, 100%)`. Then everything is fine until the text is made twice as large on a phone. Then 17rem is 544 pixels, and the page scrolls sideways.

## The hero

The first thing on a business page is called the **hero**. It has to answer three questions before anyone scrolls: what is this, is it for me, what do I do now?

```html
<section class="hero">
  <div class="wrap grid">
    <div class="stack" style="--gap: var(--space-4)">
      <h1>Back on the road by tomorrow</h1>
      <p class="lead">We repair every bicycle that comes through the door, also the ones you didn't buy here. The price is fixed before we start.</p>
      <p><a class="button" href="tel:+441632960123">Call 01632 960123</a></p>
```

- The title is a promise, not the name of the shop. The name is already in the bar above.
- The next sentence says who it's for, and takes away the biggest worry: the price.
- There's one button. On a phone, `tel:` starts the call. A second button of the same size would mean the visitor has to choose, and choosing is work.

### A big picture that can't hurt anyone

```css
.hero { background: var(--brand); color: var(--on-brand); overflow: clip; }
.hero .grid { --min: 20rem; align-items: center; }
.hero .stack { padding-block: var(--space-6); }
.wheel { width: min(38rem, 120%); max-width: none; margin-block: -3rem -9rem; justify-self: center; }
```

The wheel is far too large for its place, on purpose. A small picture in the middle of its space looks like an icon. A large one that's cut off looks like the real thing. It hangs out of the hero by nine rem at the bottom, and `overflow: clip` cuts it off there.

The text and the wheel are two columns of a grid, so they can't lie on top of each other. On a phone, the wheel comes after the text, still cut off at the bottom.

It's four circles in SVG. The spokes are one of them:

```html
<svg class="wheel" viewBox="0 0 400 400" fill="none" stroke="currentColor" aria-hidden="true">
  <circle cx="200" cy="200" r="188" stroke-width="16"/>
  <circle cx="200" cy="200" r="172" stroke="#ffb84d" stroke-width="4"/>
  <circle cx="200" cy="200" r="92" stroke-width="156" stroke-dasharray="1.1 14.956" opacity="0.7"/>
  <circle cx="200" cy="200" r="16" stroke-width="10"/>
</svg>
```

A circle with a very thick line and a **dashed** pattern of short dashes and long gaps looks like spokes. `stroke="currentColor"` takes the text colour of the hero, so the picture always matches. `aria-hidden="true"` keeps it from screen readers, because it only decorates.

## Steps, prices and hours

Three parts, and each has an HTML element that already says what it is.

**Steps** have an order, so they're an `ol`. The numbers come from a counter in CSS:

```css
.steps { counter-reset: step; }
.steps li { counter-increment: step; padding-top: var(--space-3); border-top: 3px solid var(--brand); }
.steps h3::before { content: counter(step) ". "; }
```

Use numbers only where the order matters. Three advantages of your shop aren't steps.

**Prices** are a list of names, prices and short notes:

```css
.prices li { display: grid; grid-template-columns: 1fr auto; gap: var(--space-1) var(--space-4); padding-block: var(--space-3); border-bottom: 1px solid var(--line); }
.prices p { grid-row: 2; max-width: 34rem; }
.price { font-weight: 750; font-variant-numeric: tabular-nums; }
```

`1fr auto` gives the price exactly the room it needs. `grid-row: 2` puts the note below the name. `tabular-nums` makes all digits equally wide, so the prices stand exactly under each other.

Why no boxes around them? Because a thin line does the same job with less noise. If you're about to draw a border on four sides, try one side first.

**Opening hours** belong in a table: two columns with a heading for each row. A screen reader can then say "Saturday, 9.00 to 14.00".

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Ferry Lane Cycles: bicycle repairs in Portreath</title>
  <meta name="description" content="Bicycle repairs while you wait or by the next day. Fixed prices, no appointment needed.">
  <style>
    /* 1. The spaces and colours everything uses */
    :root {
      --space-1: 0.25rem;
      --space-2: 0.5rem;
      --space-3: 1rem;
      --space-4: 1.5rem;
      --space-5: 2.5rem;
      --space-6: 4rem;
      --space-7: clamp(4rem, 2.5rem + 6vw, 7rem);

      --page: #f3f6f1;
      --surface: #ffffff;
      --text: #16241e;
      --quiet: #4c5f56;
      --line: #c9d4cc;
      --brand: #0c4f38;
      --on-brand: #f3f6f1;
      --signal: #ffb84d;
    }

    /* 2. Start from zero */
    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    html { scroll-padding-top: var(--space-4); }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.6 "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; }
    h1, h2, h3 { line-height: 1.1; text-wrap: balance; }
    ul, ol { padding: 0; list-style: none; }
    svg { display: block; max-width: 100%; }
    a { color: inherit; }
    :focus-visible { outline: 3px solid currentColor; outline-offset: 3px; }

    /* 3. Layout helpers: they only place things */
    .wrap { width: min(100% - 2.5rem, 66rem); margin-inline: auto; }
    .stack { display: flex; flex-direction: column; gap: var(--gap, var(--space-3)); }
    .cluster { display: flex; flex-wrap: wrap; align-items: center; gap: var(--gap, var(--space-3)); }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(var(--min, 17rem), 100%), 1fr)); gap: var(--gap, var(--space-5)); }
    .section { padding-block: var(--space-7); }

    /* 4. Text */
    h1 { font-size: clamp(2.75rem, 1.5rem + 5.5vw, 5rem); font-weight: 800; letter-spacing: -0.03em; line-height: 1; }
    h2 { font-size: clamp(1.75rem, 1.4rem + 1.6vw, 2.5rem); font-weight: 750; letter-spacing: -0.02em; }
    h3 { font-size: 1.1875rem; }
    .lead { font-size: 1.25rem; max-width: 28rem; }
    .quiet { color: var(--quiet); }

    /* 5. Parts of this page */
    .bar { padding-block: var(--space-3); justify-content: space-between; }
    .name { font-weight: 800; font-size: 1.1875rem; text-decoration: none; }
    .bar li a { text-underline-offset: 0.3em; text-decoration-thickness: 1px; }

    .hero { background: var(--brand); color: var(--on-brand); overflow: clip; }
    .hero .grid { --min: 20rem; align-items: center; }
    .hero .stack { padding-block: var(--space-6); }
    .wheel { width: min(38rem, 120%); max-width: none; margin-block: -3rem -9rem; justify-self: center; }

    .button { display: inline-block; padding: 0.875rem 1.5rem; border-radius: 0.5rem; background: var(--signal); color: #1f1605; font-weight: 700; text-decoration: none; }
    .button:hover { background: #ffcb7d; }

    .steps { counter-reset: step; }
    .steps li { counter-increment: step; padding-top: var(--space-3); border-top: 3px solid var(--brand); }
    .steps h3::before { content: counter(step) ". "; }

    .prices li { display: grid; grid-template-columns: 1fr auto; gap: var(--space-1) var(--space-4); padding-block: var(--space-3); border-bottom: 1px solid var(--line); }
    .prices p { grid-row: 2; max-width: 34rem; }
    .price { font-weight: 750; font-variant-numeric: tabular-nums; }

    .visit { background: var(--surface); }
    .hours { width: 100%; border-collapse: collapse; }
    .hours th, .hours td { padding-block: var(--space-2); border-bottom: 1px solid var(--line); text-align: left; font-weight: 400; }
    .hours td { text-align: right; font-weight: 650; font-variant-numeric: tabular-nums; }
    address { font-style: normal; }

    footer { padding-block: var(--space-4); }
  </style>
</head>
<body>
  <header class="wrap bar cluster">
    <a class="name" href="#top">Ferry Lane Cycles</a>
    <nav aria-label="Main">
      <ul class="cluster">
        <li><a href="#prices">Prices</a></li>
        <li><a href="#visit">Find us</a></li>
      </ul>
    </nav>
  </header>

  <main id="top">
    <section class="hero">
      <div class="wrap grid">
        <div class="stack" style="--gap: var(--space-4)">
          <h1>Back on the road by tomorrow</h1>
          <p class="lead">We repair every bicycle that comes through the door, also the ones you didn't buy here. The price is fixed before we start.</p>
          <p><a class="button" href="tel:+441632960123">Call 01632 960123</a></p>
        </div>
        <svg class="wheel" viewBox="0 0 400 400" fill="none" stroke="currentColor" aria-hidden="true">
          <circle cx="200" cy="200" r="188" stroke-width="16"/>
          <circle cx="200" cy="200" r="172" stroke="#ffb84d" stroke-width="4"/>
          <circle cx="200" cy="200" r="92" stroke-width="156" stroke-dasharray="1.1 14.956" opacity="0.7"/>
          <circle cx="200" cy="200" r="16" stroke-width="10"/>
        </svg>
      </div>
    </section>

    <section class="section">
      <div class="wrap stack" style="--gap: var(--space-5)">
        <h2>How a repair works</h2>
        <ol class="steps grid">
          <li class="stack" style="--gap: var(--space-2)">
            <h3>Bring it in</h3>
            <p class="quiet">No appointment. We look at it together, and you hear the price straight away.</p>
          </li>
          <li class="stack" style="--gap: var(--space-2)">
            <h3>We repair it</h3>
            <p class="quiet">A flat tyre takes twenty minutes. Most other things are ready the next day.</p>
          </li>
          <li class="stack" style="--gap: var(--space-2)">
            <h3>Take a test ride</h3>
            <p class="quiet">Once round the harbour. If something isn't right, we put it right before you pay.</p>
          </li>
        </ol>
      </div>
    </section>

    <section class="section visit" id="prices">
      <div class="wrap grid">
        <div class="stack">
          <h2>What it costs</h2>
          <p class="quiet">Parts and work together. We ask before we do anything that isn't on this list.</p>
        </div>
        <ul class="prices">
          <li><h3>Flat tyre</h3><span class="price">£14</span><p class="quiet">With a new inner tube</p></li>
          <li><h3>Brakes</h3><span class="price">£28</span><p class="quiet">New pads and cables, front and back</p></li>
          <li><h3>Gears</h3><span class="price">£32</span><p class="quiet">Cleaned and set, with a new cable</p></li>
          <li><h3>Yearly service</h3><span class="price">£75</span><p class="quiet">Everything checked, cleaned, oiled and tightened</p></li>
        </ul>
      </div>
    </section>

    <section class="section" id="visit">
      <div class="wrap grid">
        <div class="stack">
          <h2>Find us</h2>
          <address>4 Ferry Lane<br>Portreath</address>
          <p class="quiet">Behind the ice house, blue door. You can lock a second bicycle to the rail outside.</p>
        </div>
        <table class="hours">
          <caption class="quiet" style="text-align: left">Opening hours</caption>
          <tbody>
            <tr><th scope="row">Tuesday to Friday</th><td>8.00 to 18.00</td></tr>
            <tr><th scope="row">Saturday</th><td>9.00 to 14.00</td></tr>
            <tr><th scope="row">Sunday and Monday</th><td>Closed</td></tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <footer class="wrap cluster quiet">
    <p>Ferry Lane Cycles, since 1998</p>
    <p><a href="mailto:hello@ferry-lane.example">hello@ferry-lane.example</a></p>
  </footer>
</body>
</html>
```

## Now make it break

A template isn't finished when it looks good. It's finished when you can't break it. Press **Edit** and try these, one after the other, at phone width and on the full screen:

1. Make the title three times as long.
2. Delete two of the four prices. Then paste ten more.
3. Name a service *Straightening a bent rear derailleur hanger*.
4. Add a fourth step.
5. Add six links to the menu.

It should hold every time. If something sticks out, find the one line that says how it should behave when there isn't enough room. That's nearly always `flex-wrap`, `minmax()` or a fixed `width`.

## Practice

**1. A message at the top.** The shop is closed for a week in August. Add a line above everything that says so. Which element, which helper, which colours?

:::answer
```html
<aside class="notice">
  <p><strong>Closed from 3 to 9 August.</strong> Bicycles you bring before Friday are ready in time.</p>
</aside>
```

```css
.notice { padding: var(--space-2) var(--space-3); background: var(--signal); color: #1f1605; text-align: center; }
```

An `aside` gives it a place in the page's structure, so people with a screen reader can jump to it or past it. It's short and stands alone, so it may be centred. The signal colour now appears twice in the first screen, so take the line away when August is over.
:::

**2. Another business.** Turn the page into one for a piano teacher. Change only the words, the three brand colours and the picture. Which part doesn't fit any more?

:::hint
Ask each part what question it answers. Does a piano teacher's visitor have that question?
:::

:::answer
"How a repair works" becomes "How lessons work", and that's still an order: a first meeting, a plan, weekly lessons. The prices stay. The opening hours don't fit, because nobody walks in. Better there: the days with free places. And now one part is missing, because people choose a teacher, not a shop: a few honest sentences about who this is.

A template saves you the layout. It can't tell you what to say.
:::

**3. A row of keys.** Draw a picture for that hero with the trick from the wheel: one thick, dashed line. Can you get piano keys out of it?

:::answer
```html
<svg class="wheel" viewBox="0 0 400 200" fill="none" stroke="currentColor" aria-hidden="true">
  <path d="M0 100H400" stroke-width="200" stroke-dasharray="54 3.6"/>
  <path d="M41 60H400" stroke="var(--brand)" stroke-width="120" stroke-dasharray="32 25.6"/>
</svg>
```

```css
.wheel { margin-block: 0; }
```

The keys aren't cut off, so the negative margins go. A straight line 200 units thick with narrow gaps makes the white keys. A second one on top, in the colour of the hero, makes the black ones. Real pianos leave out every third or fourth black key, so for that you'd need single rectangles.
:::

## Quick reference

| Problem | Answer |
|---|---|
| Which gap? | one from the scale. When in doubt, the next larger |
| Content in the middle with a margin | `width: min(100% - 2.5rem, 66rem); margin-inline: auto` |
| Things below each other | `.stack` |
| Things in a row that may wrap | `.cluster` |
| As many columns as fit | `repeat(auto-fit, minmax(min(17rem, 100%), 1fr))` |
| Digits that line up | `font-variant-numeric: tabular-nums` |
| A picture larger than its place | negative margin, and `overflow: clip` on the parent |

## Self-check

> [!CHECK]
> - Why is a scale of seven spaces better than choosing each space by eye?
> - What does `min(17rem, 100%)` protect you from?
> - What three questions does a hero answer?
> - When are numbers in front of things right, and when are they only decoration?

**Next:** in [B2](/tracks/web-templates/b02-type-and-an-article) there's almost no decoration at all. A long article lives from its type.

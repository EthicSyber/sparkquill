---
title: "B0: From ugly to good in five passes"
group: "Part 1: Space, type and colour"
summary: "Take a page that looks bad, leave its HTML alone, and repair it with CSS in five passes: space, order of importance, edges, colour, and one thing to remember."
---
## What you'll build

An invitation to a guided walk, to see bats at night. You start with a page that has every beginner's mistake in it. You end with one you could send to people. **The HTML never changes.** Everything you see is made by about fifty lines of CSS.

## What you'll learn

- Why a page looks bad, in words you can act on
- Five passes, in an order that works
- Why colour comes fourth
- How to check a page with your eyes half shut

## The ugly page

Press Run, then **Full screen**.

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bats over Holm Mere: a guided walk</title>
  <style>
    body { font-family: Arial, sans-serif; text-align: center; background: #ffffcc; color: #000080; }
    h1 { font-size: 26px; color: #c00000; text-decoration: underline; }
    h2 { font-size: 22px; color: #008000; border: 2px solid #008000; background: #e0ffe0; }
    .kicker { font-size: 18px; font-weight: bold; color: #b000b0; }
    .lead { font-size: 16px; font-style: italic; }
    .button { background: #ff9900; color: #000080; border: 3px outset #cc6600; padding: 2px 6px; }
    .facts { border: 2px dashed #c00000; background: white; }
    .facts dt { font-weight: bold; }
    ul { list-style-position: inside; padding: 0; }
  </style>
</head>
<body>
  <main>
    <header class="top">
      <p class="kicker">Guided walk</p>
      <h1>Bats over Holm Mere</h1>
      <p class="lead">Ninety minutes in the dark, with a detector that turns the calls of bats into clicks you can hear.</p>
      <a class="button" href="#book">Book a place</a>
    </header>

    <dl class="facts">
      <div><dt>When</dt><dd>Friday 18 June, 9.30 pm</dd></div>
      <div><dt>Where</dt><dd>Boathouse car park, Holm Mere</dd></div>
      <div><dt>Price</dt><dd>£6, children free</dd></div>
      <div><dt>Group</dt><dd>12 people at most</dd></div>
    </dl>

    <section>
      <h2>What happens</h2>
      <p>We meet while there's still some light, and everyone gets a detector. The first bats leave the boathouse roof about twenty minutes after sunset.</p>
      <p>Then we follow the shore to the old oaks. Daubenton's bats hunt there, so low over the water that their feet touch it.</p>
    </section>

    <section>
      <h2>What to bring</h2>
      <ul>
        <li>Shoes that may get wet</li>
        <li>A warm layer, also in June</li>
        <li>A torch with a red light, if you have one</li>
      </ul>
    </section>

    <section id="book">
      <h2>Book a place</h2>
      <p>Write to <a href="mailto:walks@holm-mere.example">walks@holm-mere.example</a> with the number of people. You pay on the evening, in cash or by card. If it rains hard, we move to the next Friday.</p>
    </section>
  </main>
</body>
</html>
```

Before you read on: what's wrong with it? Write down three things.

:::answer
Most people write "the colours". They're bad, but look at what else is going on:

- Everything touches everything. The heading is as close to the box above it as to its own text.
- The title is 26 pixels, the other headings are 22, the text is 16. Nothing is clearly the most important.
- Every line starts somewhere else, because it's all centred.
- There are borders in three styles, and two of them are around things that aren't special.
- On a wide screen, a line of text runs across the whole window.

If you only change the colours, you get an ugly page in nice colours.
:::

It isn't broken, by the way. The HTML is good: one `h1`, real headings, a `dl` for the facts, a real list. That's why it can be saved with CSS alone.

## Pass 1: space

Take all the colours and borders away. Start with black on white, and give things room.

```css
/* Pass 1: space */
* { box-sizing: border-box; margin: 0; }
body { padding: 3rem 1.25rem; font: 1.125rem/1.6 system-ui, sans-serif; overflow-wrap: anywhere; }
main { max-width: 38rem; margin-inline: auto; }
main, .top, section { display: flex; flex-direction: column; gap: 1rem; }
main { gap: 3rem; }
ul { padding-left: 1.25rem; }
```

Four decisions are in there:

- **A limit on the width.** `max-width: 38rem` gives lines of 50 to 60 characters. That's comfortable to read. The rest of a wide screen stays empty, and that's fine.
- **Space between, not around.** `margin: 0` for everything, and then `gap` on the parents. There's one place that decides how far apart things are.
- **Two distances.** Things that belong together are `1rem` apart. Parts of the page are `3rem` apart. This is the most useful idea in the lesson: **the space around a group must be clearly larger than the space inside it.** Then you see the groups without any boxes.
- **Larger text.** 18 pixels with a line height of 1.6.

`overflow-wrap: anywhere` is for the long email address. It may break when it doesn't fit, so it can't push the page wider than the phone.

## Pass 2: the order of importance

What must a visitor see first, if they give you two seconds? The name of the walk. Then what it is, then when and where. Everything else can wait.

You have three tools to say "this matters more": size, weight, and how dark something is. Use big steps. The difference between 22 and 26 pixels looks like a mistake. The difference between 24 and 72 looks like a decision.

```css
/* Pass 2: order of importance */
h1 { font-size: clamp(2.5rem, 1.5rem + 5vw, 4.5rem); line-height: 1.05; letter-spacing: -0.02em; text-wrap: balance; }
h2 { font-size: 1.5rem; line-height: 1.2; }
.lead { font-size: 1.375rem; line-height: 1.45; }
.kicker, .facts dt { font-size: 0.9375rem; }
.facts dd { font-weight: 650; }
```

- The title can be 72 pixels, and gets smaller on a phone, but never smaller than 40.
- Large text needs **less** line height and slightly tighter letters. `1.6` between two lines of a big title looks like two titles.
- `text-wrap: balance` makes the two lines of a title about the same length.
- In the facts, the label is small and the answer is bold. People look for "Friday 18 June", not for the word "When".

Making something less important is a tool too. The line above the title is small, so the title seems bigger.

## Pass 3: edges

Your eye looks for lines, also where none are drawn. When every text starts at the same left edge, that edge becomes a line, and the page looks tidy. Centred text has no edge.

```css
/* Pass 3: edges */
.top { align-items: start; }
.button { padding: 0.75rem 1.5rem; border: 2px solid; font-weight: 650; color: inherit; text-decoration: none; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)); gap: 1.25rem 2rem; padding-block: 1.5rem; border-block: 1px solid; }
.facts dd { margin: 0; }
```

Everything starts on the left now. The button's text doesn't sit on the edge, but its border does. The facts are in two columns with a clear edge each, and in one column when there's no room for two.

> [!TIP]
> Centre a thing when it stands alone and is short, like the text on a button or one line in the middle of an empty page. Don't centre paragraphs, lists or anything people scan.

This is the page after three passes. It has no colour at all. Would you be ashamed of it?

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bats over Holm Mere: a guided walk</title>
  <style>
    /* Pass 1: space */
    * { box-sizing: border-box; margin: 0; }
    body { padding: 3rem 1.25rem; font: 1.125rem/1.6 system-ui, sans-serif; overflow-wrap: anywhere; }
    main { max-width: 38rem; margin-inline: auto; }
    main, .top, section { display: flex; flex-direction: column; gap: 1rem; }
    main { gap: 3rem; }
    ul { padding-left: 1.25rem; }

    /* Pass 2: order of importance */
    h1 { font-size: clamp(2.5rem, 1.5rem + 5vw, 4.5rem); line-height: 1.05; letter-spacing: -0.02em; text-wrap: balance; }
    h2 { font-size: 1.5rem; line-height: 1.2; }
    .lead { font-size: 1.375rem; line-height: 1.45; }
    .kicker, .facts dt { font-size: 0.9375rem; }
    .facts dd { font-weight: 650; }

    /* Pass 3: edges */
    .top { align-items: start; }
    .button { padding: 0.75rem 1.5rem; border: 2px solid; font-weight: 650; color: inherit; text-decoration: none; }
    .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)); gap: 1.25rem 2rem; padding-block: 1.5rem; border-block: 1px solid; }
    .facts dd { margin: 0; }
  </style>
</head>
<body>
  <main>
    <header class="top">
      <p class="kicker">Guided walk</p>
      <h1>Bats over Holm Mere</h1>
      <p class="lead">Ninety minutes in the dark, with a detector that turns the calls of bats into clicks you can hear.</p>
      <a class="button" href="#book">Book a place</a>
    </header>

    <dl class="facts">
      <div><dt>When</dt><dd>Friday 18 June, 9.30 pm</dd></div>
      <div><dt>Where</dt><dd>Boathouse car park, Holm Mere</dd></div>
      <div><dt>Price</dt><dd>£6, children free</dd></div>
      <div><dt>Group</dt><dd>12 people at most</dd></div>
    </dl>

    <section>
      <h2>What happens</h2>
      <p>We meet while there's still some light, and everyone gets a detector. The first bats leave the boathouse roof about twenty minutes after sunset.</p>
      <p>Then we follow the shore to the old oaks. Daubenton's bats hunt there, so low over the water that their feet touch it.</p>
    </section>

    <section>
      <h2>What to bring</h2>
      <ul>
        <li>Shoes that may get wet</li>
        <li>A warm layer, also in June</li>
        <li>A torch with a red light, if you have one</li>
      </ul>
    </section>

    <section id="book">
      <h2>Book a place</h2>
      <p>Write to <a href="mailto:walks@holm-mere.example">walks@holm-mere.example</a> with the number of people. You pay on the evening, in cash or by card. If it rains hard, we move to the next Friday.</p>
    </section>
  </main>
</body>
</html>
```

That's the test for the first three passes: **a good page is already good in black and white.** Designers often work in grey first for this reason. Once there's colour on it, you stop seeing the layout.

## Pass 4: colour, by job

Now ask what colour has to *do* here. Three jobs, not seven:

| Job | Where |
|---|---|
| set the mood | the background: a night by the water, so very dark green-blue |
| make things quiet | labels and the introduction, in a greyer tone |
| show what you can press | one accent, only on the button and the link |

```css
/* Pass 4: colour, by job */
:root {
  color-scheme: dark;
  --page: #0f1f22;
  --text: #e6ebe4;
  --quiet: #a3b5b1;
  --line: #35494b;
  --accent: #f3d98a;
  --on-accent: #1d1a0c;
}
body { background: var(--page); color: var(--text); }
.kicker, .lead, .facts dt { color: var(--quiet); }
.facts { border-color: var(--line); }
a { color: var(--accent); }
.button { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
.button:hover { background: var(--text); border-color: var(--text); }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 4px; }
```

If the accent is also on headings, dates and borders, it no longer says "press me". Use it seldom, and it works.

The background isn't pure black, and the text isn't pure white. Both have a little of the same green in them, and that makes them look as if they belong together. `color-scheme: dark` tells the browser to make its own parts dark as well, such as the scroll bar.

> [!PITFALL]
> "Quiet" must still be readable. The grey-green here has a contrast of about 8 to 1 on the dark background. The minimum for normal text is 4.5 to 1. In DevTools, click the colour square next to a `color`, and Chrome shows you the number.

## Pass 5: one thing to remember

The page is good now, and it could be about anything. The last pass gives it something that only *this* page has. For a walk at night that's easy: a moon.

```css
/* Pass 5: one thing to remember */
body { font-family: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; }
h1 { font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; font-weight: 500; }
.top::before {
  content: "";
  align-self: end;
  width: clamp(12rem, 45vw, 19rem);
  aspect-ratio: 1;
  margin-top: -7rem;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 40%, #fbf1cf, #f3d98a 55%, #cfae5c);
}
```

It's one empty box with round corners and a gradient. The negative margin pulls it up, over the edge of the page, so you only see part of it. That's what makes it look like a moon and not like a button.

The moon stands **in the flow**: it's the first item of the header, and the text comes after it. You could also place it freely with `position: absolute`, behind the title. It looks great with this title on your screen. With a longer title, or on a phone, light text ends up on a light moon and can't be read. In the flow, that can't happen.

The title has a typeface of its own too. The two lists of fonts name what's installed on Macs, on iPhones and on Windows, so nothing has to be downloaded. [B2](/tracks/web-templates/b02-type-and-an-article) is about that.

One thing. If you add stars, a bat and some fog, there are four things, and nobody remembers any.

## The finished page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bats over Holm Mere: a guided walk</title>
  <style>
    /* Pass 1: space */
    * { box-sizing: border-box; margin: 0; }
    body { padding: 3rem 1.25rem; font: 1.125rem/1.6 system-ui, sans-serif; overflow-wrap: anywhere; }
    main { max-width: 38rem; margin-inline: auto; }
    main, .top, section { display: flex; flex-direction: column; gap: 1rem; }
    main { gap: 3rem; }
    ul { padding-left: 1.25rem; }

    /* Pass 2: order of importance */
    h1 { font-size: clamp(2.5rem, 1.5rem + 5vw, 4.5rem); line-height: 1.05; letter-spacing: -0.02em; text-wrap: balance; }
    h2 { font-size: 1.5rem; line-height: 1.2; }
    .lead { font-size: 1.375rem; line-height: 1.45; }
    .kicker, .facts dt { font-size: 0.9375rem; }
    .facts dd { font-weight: 650; }

    /* Pass 3: edges */
    .top { align-items: start; }
    .button { padding: 0.75rem 1.5rem; border: 2px solid; font-weight: 650; color: inherit; text-decoration: none; }
    .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)); gap: 1.25rem 2rem; padding-block: 1.5rem; border-block: 1px solid; }
    .facts dd { margin: 0; }

    /* Pass 4: colour, by job */
    :root {
      color-scheme: dark;
      --page: #0f1f22;
      --text: #e6ebe4;
      --quiet: #a3b5b1;
      --line: #35494b;
      --accent: #f3d98a;
      --on-accent: #1d1a0c;
    }
    body { background: var(--page); color: var(--text); }
    .kicker, .lead, .facts dt { color: var(--quiet); }
    .facts { border-color: var(--line); }
    a { color: var(--accent); }
    .button { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
    .button:hover { background: var(--text); border-color: var(--text); }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 4px; }

    /* Pass 5: one thing to remember */
    body { font-family: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; }
    h1 { font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; font-weight: 500; }
    .top::before {
      content: "";
      align-self: end;
      width: clamp(12rem, 45vw, 19rem);
      aspect-ratio: 1;
      margin-top: -7rem;
      border-radius: 50%;
      background: radial-gradient(circle at 35% 40%, #fbf1cf, #f3d98a 55%, #cfae5c);
    }
  </style>
</head>
<body>
  <main>
    <header class="top">
      <p class="kicker">Guided walk</p>
      <h1>Bats over Holm Mere</h1>
      <p class="lead">Ninety minutes in the dark, with a detector that turns the calls of bats into clicks you can hear.</p>
      <a class="button" href="#book">Book a place</a>
    </header>

    <dl class="facts">
      <div><dt>When</dt><dd>Friday 18 June, 9.30 pm</dd></div>
      <div><dt>Where</dt><dd>Boathouse car park, Holm Mere</dd></div>
      <div><dt>Price</dt><dd>£6, children free</dd></div>
      <div><dt>Group</dt><dd>12 people at most</dd></div>
    </dl>

    <section>
      <h2>What happens</h2>
      <p>We meet while there's still some light, and everyone gets a detector. The first bats leave the boathouse roof about twenty minutes after sunset.</p>
      <p>Then we follow the shore to the old oaks. Daubenton's bats hunt there, so low over the water that their feet touch it.</p>
    </section>

    <section>
      <h2>What to bring</h2>
      <ul>
        <li>Shoes that may get wet</li>
        <li>A warm layer, also in June</li>
        <li>A torch with a red light, if you have one</li>
      </ul>
    </section>

    <section id="book">
      <h2>Book a place</h2>
      <p>Write to <a href="mailto:walks@holm-mere.example">walks@holm-mere.example</a> with the number of people. You pay on the evening, in cash or by card. If it rains hard, we move to the next Friday.</p>
    </section>
  </main>
</body>
</html>
```

## The half-shut-eyes test

Look at a page and close your eyes until it's a blur. You can't read any more, and you still see:

- What stands out? It should be the title and the button.
- How many groups are there? You should be able to count them.
- Is there anything dark or colourful in a place that doesn't matter?

Try it on the first page, then on the last one. It's the quickest check there is, and it works on any page, also on ones that aren't yours.

## Practice

**1. Your own page.** Take a page you've made before. Do passes 1 to 3 only, in black and white. Look at it a day later, then add colour.

**2. A different mood.** The same people offer a walk at sunrise, to hear birds. Change only passes 4 and 5. What are the colours, and what's the one thing to remember?

:::hint
Early light: a pale background, dark text. `color-scheme` changes too. The round shape can stay, if it's in another place and another colour.
:::

:::answer
One way:

```css
:root {
  color-scheme: light;
  --page: #fbf1e6;
  --text: #2b2433;
  --quiet: #655b6e;
  --line: #dccdc0;
  --accent: #a23a1c;
  --on-accent: #fff8f0;
}

.top::before {
  align-self: start;
  margin: -3rem 0 1rem;
  height: clamp(5rem, 18vw, 8rem);
  width: clamp(10rem, 36vw, 16rem);
  aspect-ratio: auto;
  border-radius: 50vw 50vw 0 0;
  background: linear-gradient(#f0733a, #f7b267);
}
```

Half a circle that stands on a line is a sun that's just coming up. The accent had to become darker than the sun, because white text on a bright orange button doesn't have enough contrast.
:::

**3. Break it.** In the finished page, change the title to *An evening with the bats and moths of Holm Mere and Little Holm*. Then make it one word: *Bats*. Does the page still look right?

:::answer
It does, both times. The size follows the window, `balance` shares the words out over the lines, and the text starts below the moon however long it is. Test every template with the longest and the shortest words you can think of. Real words are never as well behaved as the ones you designed with.
:::

## Quick reference

| Pass | The question | The tools |
|---|---|---|
| 1. Space | What belongs together? | `gap`, `max-width`, two clearly different distances |
| 2. Importance | What must be seen first? | size in big steps, weight, a quieter tone |
| 3. Edges | Where do lines start? | one left edge, grid columns |
| 4. Colour | Which job does it do? | mood, quiet, one accent |
| 5. One thing | What will people remember? | a shape, a typeface, a picture. Only one |

## Self-check

> [!CHECK]
> - Why does colour come after space, importance and edges?
> - How do you show that three things belong together without drawing a box?
> - What does the accent colour lose when it's used everywhere?
> - Why is the moon in the flow, and not placed behind the title?

**Next:** [B1](/tracks/web-templates/b01-space-and-a-small-business) takes the first pass further. You'll decide on all your spaces once, and build a whole business page from them.

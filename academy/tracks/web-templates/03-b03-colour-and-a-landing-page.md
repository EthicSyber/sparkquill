---
title: "B3: Colour, and a landing page made from one number"
group: "Part 1: Space, type and colour"
summary: "Give every colour a job, make a whole palette from one hue with oklch(), in light and in dark, and build a landing page for a security tool where the visitor can change the colour without any JavaScript."
---
## What you'll build

A landing page for Nightjar, an invented tool that watches login records. It has the look of security software: dark, technical, one glowing colour. Four dots in the corner change that colour. Behind all of it is **one number**.

It works in light mode as well, and every text has enough contrast in all eight versions.

## What you'll learn

- Giving colours a job before giving them a value
- `oklch()`: a colour as brightness, strength and hue
- A palette from one hue, for light and dark
- A colour chooser with radio buttons and `:has()`
- Measuring contrast, and what must never be said with colour alone
- What belongs on a landing page

## Jobs first

If you start with "which blue?", you'll have eleven blues at the end. Start with the jobs. This page has eight:

| Name | Job |
|---|---|
| `--page` | the background |
| `--surface` | things that lie on the page |
| `--line` | borders |
| `--quiet` | text that's less important |
| `--text` | text |
| `--accent` | what you can press, and very little else |
| `--on-accent` | text on the accent |
| `--alarm` | something is wrong |

That's enough for almost any site. In the rest of the CSS there isn't a single colour value, only these names. (The dots of the chooser are the exception. They have to show colours that aren't active.)

About nine tenths of a good page are the first five, which are almost grey. The accent is strong *because* it's rare.

## Colours you can calculate with

`#00a8b5` is a fine colour, but what do you change to make it a bit lighter? `oklch()` describes a colour the way people do:

```css
color: oklch(0.84 0.14 195);
/*           │    │    └ hue: 0 to 360, a circle. 25 red, 75 amber, 135 green, 195 cyan, 305 violet
             │    └ strength (chroma): 0 is grey, 0.14 is strong, above 0.35 hardly any screen can show it
             └ lightness: 0 black, 1 white */
```

The older `hsl()` has a hue too. But in `hsl()`, a yellow and a blue with "50% lightness" don't look equally light at all. In `oklch()` they nearly do. That's why you can change the hue and leave the other two numbers alone. The text on it stays readable.

You can use it without worry. All the big browsers have had it since 2023.

## One hue, eight colours, twice

```css
/* 1. One number makes the whole palette */
:root {
  color-scheme: light dark;
  --hue: 195;

  --page:      light-dark(oklch(0.985 0.006 var(--hue)), oklch(0.17 0.025 var(--hue)));
  --surface:   light-dark(oklch(1 0 0),                  oklch(0.21 0.03 var(--hue)));
  --line:      light-dark(oklch(0.88 0.015 var(--hue)),  oklch(0.36 0.035 var(--hue)));
  --quiet:     light-dark(oklch(0.48 0.03 var(--hue)),   oklch(0.75 0.03 var(--hue)));
  --text:      light-dark(oklch(0.24 0.03 var(--hue)),   oklch(0.94 0.012 var(--hue)));
  --accent:    light-dark(oklch(0.48 0.13 var(--hue)),   oklch(0.84 0.14 var(--hue)));
  --on-accent: light-dark(oklch(0.99 0.005 var(--hue)),  oklch(0.18 0.03 var(--hue)));
  --alarm:     light-dark(oklch(0.52 0.19 25),           oklch(0.76 0.14 25));
```

Read one line slowly:

- `--quiet` in light mode is `0.48` light: a dark grey. In dark mode it's `0.75`: a light one.
- Its strength is `0.03`. That's grey with a hint of the hue. Greys with a bit of the main colour in them look as if they belong to it. Real grey next to cyan looks dirty.
- The hue is `var(--hue)`, like everywhere.

Dark mode isn't light mode turned round. Look at the accent. On white it has to be dark (`0.48`) to be readable. On black it has to be light (`0.84`), and then the text on the button must be dark. The surfaces differ too: in the light, a thing that lies on the page is whiter than the page. In the dark, it's lighter.

`--alarm` has its own hue, 25. Red must stay red, whatever colour the brand has. Otherwise a warning would be cyan.

## Choose a colour, without JavaScript

```html
<fieldset class="hues">
  <legend>Colour</legend>
  <input type="radio" name="hue" value="cyan" aria-label="Cyan" style="--dot: 195" checked>
  <input type="radio" name="hue" value="lime" aria-label="Lime" style="--dot: 135">
  <input type="radio" name="hue" value="violet" aria-label="Violet" style="--dot: 305">
  <input type="radio" name="hue" value="amber" aria-label="Amber" style="--dot: 75">
</fieldset>
```

Four radio buttons, because one of four is chosen. That's exactly what they're for. So the arrow keys work, and a screen reader says something like "Colour, Cyan, selected, 1 of 4". You'd have to program all that if you built it from `div`s.

```css
/* 2. The choices on the page change that number */
:root:has([value="lime"]:checked) { --hue: 135; }
:root:has([value="violet"]:checked) { --hue: 305; }
:root:has([value="amber"]:checked) { --hue: 75; }
```

`:root:has(…:checked)` means: the page, if it contains this chosen button. One number changes, and with it everything that's calculated from it.

```css
/* 3. The colour chooser: real radio buttons, drawn as dots */
.hues { display: flex; align-items: center; gap: 0.25rem; margin: 0; padding: 0; border: 0; font-size: 0.875rem; }
.hues legend { float: left; margin-right: 0.5rem; padding: 0; color: var(--quiet); }
.hues input { appearance: none; width: 1.75rem; height: 1.75rem; margin: 0; border: 0.375rem solid var(--page); border-radius: 50%; background: oklch(0.72 0.14 var(--dot)); cursor: pointer; }
.hues input:checked { box-shadow: 0 0 0 2px var(--text); }
@media (forced-colors: active) { .hues input { appearance: auto; } }
```

`appearance: none` removes the round shape of the browser, and we draw our own. Each dot is 28 pixels wide, so a finger can hit it. The rules ask for 24 at least. The last line is for people who use a **high contrast** mode: there, the browser replaces all colours with a few of the reader's own, our dots would vanish, and so the normal radio buttons come back.

> [!NOTE]
> The choice is forgotten when the page is loaded again. Remembering it takes a few lines of JavaScript, which [J17](/tracks/javascript/j17-storage) shows.

## Measure it

This is the contrast between text and page in all eight versions, measured in Chrome:

| | Cyan | Lime | Violet | Amber |
|---|---|---|---|---|
| light: text | 15.5 | 15.6 | 15.8 | 15.8 |
| light: quiet | 6.2 | 6.2 | 6.3 | 6.3 |
| light: accent | 5.5 | 6.0 | 6.6 | 6.4 |
| dark: text | 16.0 | 16.0 | 16.0 | 16.0 |
| dark: quiet | 8.6 | 8.7 | 8.6 | 8.6 |
| dark: accent | 12.2 | 12.1 | 10.9 | 11.4 |

Normal text needs 4.5 at least, large text 3. The numbers in a row are close together, and that's what `oklch()` is good for: check it with one hue, and the others are nearly right. Nearly. **Always measure them all.**

Two more rules for colour:

- **Never colour alone.** About one man in twelve sees some colours differently. The alarm lines here are red, and they also *say* "failed logins".
- **A strong colour on a large area is tiring.** Use the accent for a button, not for a background, or make its strength much smaller.

## What a landing page is for

A landing page has one goal: here, that somebody installs the tool. Each part answers the next question in the visitor's head:

| Part | Their question |
|---|---|
| the title and one sentence | what is it, and what do I get? |
| the window with the output | is it real? |
| three points | how is it different? |
| the message at 3 am | what would it be like for me? |
| the command to install it | how do I start? |

The window beside the title isn't a photo of a screen. It's a `figure` with a `pre` in it. So it's sharp on every screen, it changes its colours with the page, it can be read aloud, and it weighs nothing.

And it shows something true about the product. "Powerful monitoring for modern teams" could be about anything. "61 failed logins, then one accepted" could only be about this.

### The line

```css
/* A night in one line: silence, one burst, silence */
.night { display: block; width: 100%; height: clamp(5rem, 12vw, 9rem); fill: none; stroke: var(--accent); stroke-width: 2; }
```

This is the one thing to remember: a night of silence, one burst, silence again. It's a single SVG path across the whole width. `preserveAspectRatio="none"` lets it stretch, and `vector-effect="non-scaling-stroke"` on the path keeps the line two pixels thick while it does.

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nightjar: hears what your servers whisper at night</title>
  <meta name="description" content="Nightjar reads the login records of your servers and writes to you when something is wrong.">
  <style>
    /* 1. One number makes the whole palette */
    :root {
      color-scheme: light dark;
      --hue: 195;

      --page:      light-dark(oklch(0.985 0.006 var(--hue)), oklch(0.17 0.025 var(--hue)));
      --surface:   light-dark(oklch(1 0 0),                  oklch(0.21 0.03 var(--hue)));
      --line:      light-dark(oklch(0.88 0.015 var(--hue)),  oklch(0.36 0.035 var(--hue)));
      --quiet:     light-dark(oklch(0.48 0.03 var(--hue)),   oklch(0.75 0.03 var(--hue)));
      --text:      light-dark(oklch(0.24 0.03 var(--hue)),   oklch(0.94 0.012 var(--hue)));
      --accent:    light-dark(oklch(0.48 0.13 var(--hue)),   oklch(0.84 0.14 var(--hue)));
      --on-accent: light-dark(oklch(0.99 0.005 var(--hue)),  oklch(0.18 0.03 var(--hue)));
      --alarm:     light-dark(oklch(0.52 0.19 25),           oklch(0.76 0.14 25));

      --mono: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
      --sans: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
    }

    /* 2. The choices on the page change that number */
    :root:has([value="lime"]:checked) { --hue: 135; }
    :root:has([value="violet"]:checked) { --hue: 305; }
    :root:has([value="amber"]:checked) { --hue: 75; }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.6 var(--sans); overflow-wrap: anywhere; }
    h1, h2, h3 { line-height: 1.12; text-wrap: balance; }
    h1 { font-size: clamp(2.5rem, 1.6rem + 4vw, 4.5rem); letter-spacing: -0.03em; font-weight: 750; }
    h2 { font-size: clamp(1.75rem, 1.4rem + 1.5vw, 2.5rem); letter-spacing: -0.02em; }
    h3 { font-size: 1.1875rem; }
    ul { padding: 0; list-style: none; }
    a { color: var(--accent); text-underline-offset: 0.2em; }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }

    .wrap { width: min(100% - 2.5rem, 68rem); margin-inline: auto; }
    .quiet { color: var(--quiet); }
    .section { padding-block: clamp(4rem, 2.5rem + 6vw, 7rem); }

    .bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem 2rem; padding-block: 1rem; }
    .name { font: 700 1.125rem/1 var(--mono); color: var(--text); text-decoration: none; }

    /* 3. The colour chooser: real radio buttons, drawn as dots */
    .hues { display: flex; align-items: center; gap: 0.25rem; margin: 0; padding: 0; border: 0; font-size: 0.875rem; }
    .hues legend { float: left; margin-right: 0.5rem; padding: 0; color: var(--quiet); }
    .hues input { appearance: none; width: 1.75rem; height: 1.75rem; margin: 0; border: 0.375rem solid var(--page); border-radius: 50%; background: oklch(0.72 0.14 var(--dot)); cursor: pointer; }
    .hues input:checked { box-shadow: 0 0 0 2px var(--text); }
    @media (forced-colors: active) { .hues input { appearance: auto; } }

    .hero { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(24rem, 100%), 1fr)); align-items: center; gap: 3rem; padding-block: clamp(2.5rem, 7vw, 6rem); }
    .hero > div, .last { display: flex; flex-direction: column; align-items: start; gap: 1.5rem; }
    .lead { font-size: 1.25rem; max-width: 32rem; color: var(--quiet); }
    .actions { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.5rem; }
    .button { padding: 0.875rem 1.5rem; border-radius: 0.375rem; background: var(--accent); color: var(--on-accent); font-weight: 700; text-decoration: none; }
    .button:hover { background: color-mix(in oklab, var(--accent), var(--text) 25%); }

    .screen { min-width: 0; border: 1px solid var(--line); border-radius: 0.5rem; background: var(--surface); font: 0.875rem/1.7 var(--mono); }
    .screen figcaption { padding: 0.625rem 1rem; border-bottom: 1px solid var(--line); color: var(--quiet); }
    .screen pre { margin: 0; padding: 1rem; font: inherit; white-space: pre-wrap; }
    .screen b { color: var(--accent); font-weight: 600; }
    .screen .bad { color: var(--alarm); }

    /* A night in one line: silence, one burst, silence */
    .night { display: block; width: 100%; height: clamp(5rem, 12vw, 9rem); fill: none; stroke: var(--accent); stroke-width: 2; }

    .band { background: var(--surface); border-block: 1px solid var(--line); }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(17rem, 100%), 1fr)); gap: 2.5rem; margin-top: 2.5rem; }
    .grid li { display: grid; gap: 0.5rem; align-content: start; }
    .grid svg { width: 2.5rem; height: 2.5rem; margin-bottom: 0.5rem; color: var(--accent); }

    .mail { max-width: 38rem; margin-top: 2.5rem; padding: 1.5rem; border: 1px solid var(--line); border-left: 4px solid var(--alarm); border-radius: 0.375rem; background: var(--surface); }
    .mail > * + * { margin-top: 0.75rem; }

    .last code { max-width: 100%; overflow-wrap: anywhere; padding: 0.75rem 1rem; border: 1px solid var(--line); border-radius: 0.375rem; background: var(--surface); font: 0.9375rem/1.5 var(--mono); }
    footer { padding-block: 1.5rem; border-top: 1px solid var(--line); }
  </style>
</head>
<body>
  <header class="wrap bar">
    <a class="name" href="#top">nightjar</a>
    <form>
      <fieldset class="hues">
        <legend>Colour</legend>
        <input type="radio" name="hue" value="cyan" aria-label="Cyan" style="--dot: 195" checked>
        <input type="radio" name="hue" value="lime" aria-label="Lime" style="--dot: 135">
        <input type="radio" name="hue" value="violet" aria-label="Violet" style="--dot: 305">
        <input type="radio" name="hue" value="amber" aria-label="Amber" style="--dot: 75">
      </fieldset>
    </form>
  </header>

  <main id="top">
    <section class="wrap hero">
      <div>
        <h1>Hears what your servers whisper at night</h1>
        <p class="lead">Nightjar reads the login records of your servers. When somebody is guessing passwords, you get one clear message, not four hundred.</p>
        <p class="actions"><a class="button" href="#start">Install Nightjar</a> <a href="#how">See a message</a></p>
      </div>
      <figure class="screen">
        <figcaption>web-01, 03:12</figcaption>
<pre><b>$</b> nightjar watch /var/log/auth.log
reading 14,208 lines ... done
learned the usual hours of 9 people

03:12:44  <span class="bad">61 failed logins</span> for "backup"
          from 203.0.113.40, in 4 minutes
03:12:51  <span class="bad">login accepted</span> from the same address

<b>&gt;</b> message sent to the person on call</pre>
      </figure>
    </section>

    <svg class="night" viewBox="0 0 1200 120" preserveAspectRatio="none" aria-hidden="true"><path vector-effect="non-scaling-stroke" d="M0 60H40H80H120H160H200H240H280H320H360H400H440H480H520H560H600H640H680H720H760L765 62L770 58L775 63L780 56L785 65L790 53L795 67L800 46L805 78L810 47L815 88L820 27L825 93L830 35L835 107L840 28L845 114L850 13L855 91L860 27L865 101L870 24L875 95L880 27L885 78L890 47L895 78L900 52L905 70L910 55L915 66L920 56L925 63L930 58L935 62H960H1000H1040H1080H1120H1160H1200"/></svg>

    <section class="band section">
      <div class="wrap">
        <h2>Quiet until it matters</h2>
        <ul class="grid">
          <li>
            <svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M4 20h7l4-12 8 24 5-17 3 5h5"/></svg>
            <h3>It learns what's normal</h3>
            <p class="quiet">Ana logs in at seven, the backup runs at two. After a week, Nightjar knows both and stays silent.</p>
          </li>
          <li>
            <svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><circle cx="20" cy="20" r="15"/><circle cx="20" cy="20" r="7"/><path d="M20 1v8M20 31v8M1 20h8M31 20h8"/></svg>
            <h3>It joins the dots</h3>
            <p class="quiet">Sixty wrong passwords are noise. Sixty wrong ones and then a right one are a break-in.</p>
          </li>
          <li>
            <svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><rect x="7" y="17" width="26" height="18" rx="2"/><path d="M13 17v-5a7 7 0 0 1 14 0v5M20 24v5"/></svg>
            <h3>It keeps your records at home</h3>
            <p class="quiet">Everything runs on your own machine. Nothing is sent anywhere, except the message to you.</p>
          </li>
        </ul>
      </div>
    </section>

    <section class="wrap section" id="how">
      <h2>This is what you get at 3 am</h2>
      <div class="mail">
        <h3>Someone got into web-01 with the account "backup"</h3>
        <p>203.0.113.40 tried 61 passwords in 4 minutes. The last one worked, at 03:12:51.</p>
        <p class="quiet">Do this first: lock the account with <code>sudo usermod -L backup</code>, then look at what it did after 03:12.</p>
      </div>
    </section>

    <section class="band section" id="start">
      <div class="wrap last">
        <h2>Ready before your coffee is</h2>
        <code>curl -O https://nightjar.example/nightjar.deb</code>
        <p class="quiet">For Debian and Ubuntu. Free for up to three servers.</p>
      </div>
    </section>
  </main>

  <footer><p class="wrap quiet">Nightjar is an invented product. The bird is real.</p></footer>
</body>
</html>
```

## Practice

**1. Your colour.** Add a fifth dot with a hue of your own. Which lines do you have to write?

:::answer
```html
<input type="radio" name="hue" value="rose" aria-label="Rose" style="--dot: 355">
```

```css
:root:has([value="rose"]:checked) { --hue: 355; }
```

Two lines. But now look at the alarm: rose and red are only 30 degrees apart, so the warning doesn't stand out any more. Not every hue works for every brand. If you want this one, the alarm needs something besides its colour, such as a sign in front of it.
:::

**2. More or less.** Add `--strength: 1` and multiply the second number of every colour by it. What does the page look like with `0`, `0.5` and `1.5`?

:::hint
`oklch(0.84 calc(0.14 * var(--strength)) var(--hue))`
:::

:::answer
At `0` the page is black, white and grey, and still works. That's the test from [B0](/tracks/web-templates/b00-from-ugly-to-good), with one number. At `0.5` it's calm and could be a bank. At `1.5`, some colours are stronger than the screen can show. The browser then takes the nearest one it has, which may be lighter or darker than you asked for. So measure again.
:::

**3. A warning that isn't an error.** You need a colour for "look at this soon". Write `--warn` for light and dark, and check it with DevTools.

:::answer
```css
--warn: light-dark(oklch(0.52 0.12 75), oklch(0.83 0.14 85));
```

Yellow is the hard one. On white, a yellow that's dark enough to read is brown. Many sites use a bright yellow area with dark text on it for that reason.
:::

## Quick reference

| What | How |
|---|---|
| a colour from parts | `oklch(lightness strength hue)` |
| light and dark in one line | `color-scheme: light dark` and `light-dark(a, b)` |
| a bit of another colour | `color-mix(in oklab, var(--accent), var(--text) 25%)` |
| the page knows what's chosen | `:root:has([value="lime"]:checked) { … }` |
| contrast | 4.5 for text, 3 for large text and for the edges of controls |
| greys that fit | strength between 0.005 and 0.03, with the main hue |

## Self-check

> [!CHECK]
> - What do the three numbers in `oklch()` mean?
> - Why is the accent dark in light mode and light in dark mode?
> - Why doesn't `--alarm` use `--hue`?
> - What do you get for free when the colour chooser is made of radio buttons?

**Next:** you have space, type and colour. The next part of this track uses them for the pages people need most: prices, a story that moves, a dashboard, and the small pages everybody forgets.

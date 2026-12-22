---
title: "H10: Units, color and typography"
group: "Part 2: CSS foundations"
summary: px, em, rem, %, vw and vh, ch; colors with hex, rgb, hsl and oklch; contrast; fonts, font stacks and web fonts; sizes, line height and line length; text properties.
decks: [web-dev]
---
## What you'll learn

- Absolute and relative units: `px`, `em`, `rem`, `%`, `vw`, `vh`, `dvh` and `ch`, and when to use each
- Why `rem` font sizes respect the reader's own settings
- Colours: names, hex, `rgb()`, `hsl()`, `oklch()`, and transparency
- Contrast: the WCAG ratios, and checking them
- Font stacks, `system-ui`, and web fonts with `@font-face`
- A type scale, line height and a readable line length
- Text properties: alignment, case, spacing, decoration and `text-wrap: balance`

Most of what's on a web page is text. This module is about making it comfortable to read, for everyone, at any size.

## Units

CSS lengths come in two kinds. **Absolute** units are fixed: `px` is the only one you'll use (a CSS pixel, which may be several screen pixels on a sharp display). **Relative** units depend on something else:

| Unit | Relative to | Good for |
|---|---|---|
| `%` | the parent's size (for widths: the parent's width) | widths inside a layout |
| `rem` | the root (`html`) font size, normally 16px | font sizes, spacing, most things |
| `em` | this element's own font size | padding that should grow with the text, like buttons |
| `ch` | the width of the digit "0" in this element's font | the width of text columns and inputs |
| `vw`, `vh` | 1% of the window's width or height | full-screen sections, sizes that follow the window |
| `dvh` | 1% of the window's height as it is now, mobile browser bars included | full-height panels on phones |

```html run
<style>
  .bar { background: lightsteelblue; margin-block: 4px; padding-inline: 4px; white-space: nowrap; }
  .px  { width: 200px; }
  .pct { width: 50%; }
  .rem { width: 12rem; }
  .em  { width: 12em; font-size: 1.25rem; }
  .ch  { width: 20ch; }
  .vw  { width: 30vw; }
</style>
<div class="bar px">200px</div>
<div class="bar pct">50% (of the parent)</div>
<div class="bar rem">12rem (root font size)</div>
<div class="bar em">12em (own font size)</div>
<div class="bar ch">20ch (width of "0")</div>
<div class="bar vw">30vw (of the window)</div>
```

In an 800px-wide window, Chrome computed: 200px, **392px** (half the 784px body), **192px** (12 × 16), **240px** (12 × the bar's own 20px font size), **160px** (20 × 8px, the width of "0" in the default font) and **240px** (30% of 800).

### `em` compounds; `rem` doesn't

`em` is relative to the element's own font size, which is relative to its parent's, and so on. Nest them, and they multiply:

```html run
<style>
  .em li  { font-size: 1.2em; }
  .rem li { font-size: 1.2rem; }
</style>
<ul class="em">
  <li>1.2em
    <ul><li>1.2em of that
      <ul><li>and of that again</li></ul>
    </li></ul>
  </li>
</ul>
<ul class="rem">
  <li>1.2rem
    <ul><li>1.2rem
      <ul><li>still 1.2rem</li></ul>
    </li></ul>
  </li>
</ul>
```

The `em` list items are 19.2px, then 23.04px, then 27.648px: 1.2 × 1.2 × 1.2. The `rem` ones are 19.2px at every level. Use `rem` for font sizes, so a component looks the same wherever you put it. `em` is still useful for things that should scale *with* their text, like a button's padding.

### Why not `px` for text?

Readers can set a bigger default font size in their browser, and many do: people with low vision, older readers, anyone on a small screen at arm's length. That setting changes what `1rem` is. It doesn't change `px`:

```html run
<style>
  html { font-size: 125%; }    /* what a reader's "font size: large" setting does: 20px */
  .px  { font-size: 16px; }
  .rem { font-size: 1rem; }
</style>
<p class="px">font-size: 16px ignores the reader's setting.</p>
<p class="rem">font-size: 1rem follows it.</p>
```

With the root at 125% (what a reader's 20px setting does), the `px` paragraph stayed at 16px and the `rem` one became 20px. Write font sizes in `rem`, and leave the `html` font size alone (or set it as a percentage), so the reader's choice wins. Zooming the page (Ctrl or Cmd and +) scales everything either way; the font-size setting only reaches text sized with relative units.

## Colour

The same teal, five ways:

```html run
<style>
  .swatch { display: inline-block; width: 9.5rem; padding: 0.75rem 0.5rem; margin: 2px; color: white; font: 0.8rem/1.3 monospace; }
  .hex   { background: #0f766e; }
  .rgb   { background: rgb(15 118 110); }
  .hsl   { background: hsl(175 77% 26%); }
  .oklch { background: oklch(51.1% 0.086 186.4); }
  .half  { background: rgb(15 118 110 / 50%); color: black; }
</style>
<div class="swatch hex">#0f766e</div>
<div class="swatch rgb">rgb(15 118 110)</div>
<div class="swatch hsl">hsl(175 77% 26%)</div>
<div class="swatch oklch">oklch(51.1% 0.086 186.4)</div>
<div class="swatch half">rgb(... / 50%)</div>
```

- **Names**: `teal`, `crimson`, `rebeccapurple`... 148 of them. Handy for quick tests.
- **Hex**: `#0f766e` is red `0f`, green `76`, blue `6e`, each from `00` to `ff`. The most common way to write colours, and what design tools give you.
- **`rgb()`**: the same three channels from 0 to 255: `rgb(15 118 110)`.
- **`hsl()`**: hue (an angle on the colour wheel: 0 red, 120 green, 240 blue), saturation and lightness. Easier to adjust by hand: to make a darker shade, lower the lightness. `hsl(175 77% 26%)` is this teal to the nearest whole numbers; Chrome computes it as `rgb(15 117 109)`, one step away.
- **`oklch()`**: lightness, chroma (how colourful) and hue, in a colour space designed to match how people see. Two colours with the same `oklch` lightness *look* equally light, which isn't true of `hsl`, where yellow at 50% looks far lighter than blue at 50%. That makes it the best choice for building colour palettes. It can also describe colours beyond what hex can, on screens that show them.

Add transparency with `/` and an alpha: `rgb(15 118 110 / 50%)` (and the same in `hsl()` and `oklch()`), or as a fourth hex pair: `#0f766e80`.

## Contrast

Text must stand out from its background clearly enough to read, including for people with low vision or colour blindness, on a phone in sunlight. The **Web Content Accessibility Guidelines** (WCAG) measure this as a **contrast ratio**, from 1:1 (no difference) to 21:1 (black on white):

| Level | Body text | Large text (24px, or 18.66px bold) |
|---|---|---|
| AA (the usual legal and practical minimum) | 4.5:1 | 3:1 |
| AAA (better) | 7:1 | 4.5:1 |

```html run
<style>
  body { background: white; font-size: 1rem; }
  .c1 { color: #999999; }
  .c2 { color: #767676; }
  .c3 { color: #595959; }
</style>
<p class="c1">#999999 on white: 2.85 to 1. Fails AA for any text.</p>
<p class="c2">#767676 on white: 4.54 to 1. Passes AA for body text, just.</p>
<p class="c3">#595959 on white: 7.00 to 1. Passes AAA.</p>
```

Light grey text is the most common contrast failure on the web. `#999` on white is 2.85:1 and fails. `#767676` is the lightest grey that passes AA for body text.

**In DevTools:** select some text and, in the Styles pane, click the small colour square next to `color`. The colour picker shows the contrast ratio with a tick or a cross for AA and AAA, and draws a line on the picker: every colour on the right side of it passes.

## Fonts

`font-family` takes a **font stack**: a list of fonts, tried in order. The browser uses the first one it has, and the list ends with a **generic family** that always exists:

```html run
<style>
  .system { font-family: system-ui, sans-serif; }
  .serif  { font-family: Georgia, "Times New Roman", serif; }
  .mono   { font-family: ui-monospace, "Cascadia Code", Menlo, Consolas, monospace; }
  .missing { font-family: "A Font Nobody Has", sans-serif; }
</style>
<p class="system">system-ui: the font your operating system uses for its own menus.</p>
<p class="serif">Georgia, then Times New Roman, then any serif font.</p>
<p class="mono">ui-monospace, then Cascadia Code, Menlo, Consolas, then any monospace font.</p>
<p class="missing">A font nobody has, so the browser moves on to sans-serif.</p>
```

- `system-ui`: the operating system's own interface font (San Francisco on Apple devices, Segoe UI on Windows, often Cantarell or Ubuntu on Linux). Familiar, clear, and nothing to download.
- `serif`, `sans-serif`, `monospace`: the generic families. Always last.
- `ui-monospace`: the system's monospace font, for code.
- Font names with spaces go in quotes.

### Web fonts

To use a font readers might not have, serve the font file with your site and describe it with `@font-face`:

```css
@font-face {
  font-family: "Atkinson Hyperlegible";        /* the name you'll use in font-family */
  src: url("fonts/400-normal.woff2") format("woff2");
  font-weight: 400;                            /* this file is the regular weight... */
  font-style: normal;                          /* ...upright */
  font-display: swap;
}
```

- One `@font-face` per file: regular, italic, bold and bold italic are usually four files. Without a bold file, the browser fakes bold by smearing the regular, which looks worse.
- **WOFF2** is the format to use: compressed, and supported by every current browser.
- **`font-display: swap`** shows the text at once in the next font in the stack, then swaps in the web font when it arrives. Without it, some browsers hide the text for up to three seconds while the font loads.
- Host the files yourself rather than linking to a font service: it's faster (no extra connection), works offline, and doesn't tell another company about every visitor.
- Check the licence. Fonts are software. Fonts under the **SIL Open Font License** (like everything on Google Fonts) can be used and served freely.

## Type that's easy to read

Three settings do most of the work:

- **Size.** 16px is the browser default and the minimum for body text; 18px (`1.125rem`) is more comfortable for long reading.
- **Line height.** `line-height` without a unit (like `1.6`) is a multiple of the font size, and is inherited as a multiple, so it works for every size. Body text reads best around 1.5 to 1.7; big headings need less, around 1.1 to 1.2.
- **Line length.** Lines of about 45 to 75 characters are easiest to read. Longer, and the eye loses its place going back to the start of the next line. Set it with `max-width` on the text's container.

```html run
<style>
  .article { max-width: 65ch; line-height: 1.6; }
  .article h1 { font-size: 1.563rem; line-height: 1.2; text-wrap: balance; margin-block: 2rem 0.5rem; }
  .wide { line-height: 1.2; }
</style>
<div class="article">
  <h1>A heading that's long enough to wrap onto a second line in this column</h1>
  <p>This paragraph is at most 65 characters wide, about the length readers find most
    comfortable, with line-height: 1.6 giving the eye room to find the next line. Make the
    preview wider: the text stops growing, and the lines stay easy to follow.</p>
</div>
<p class="wide">This paragraph has no maximum width and a tight line height of 1.2. In a wide window,
  each line runs on so far that finding the start of the next one takes effort, and the lines
  feel crammed together. Compare how it reads with the paragraph above.</p>
```

**`ch` isn't a character.** It's the width of the digit "0" in the current font. In the browser's default font that's 8px at 16px, close to an average letter. But in the project's font, Atkinson Hyperlegible, "0" is 11.7px at 18px while an average character of its text is 7.7px, so `60ch` gave lines of **91** characters. Check the result in your own font: in the project, `46ch` gives about 70.

A **type scale** picks heading sizes that relate to each other, by multiplying the body size by a ratio again and again. With 18px text and a ratio of 1.25: 18, 22.5, 28, 35, 44px. Sizes from a scale look deliberate; sizes picked one by one rarely do.

## Text properties

```html run
<style>
  .center { text-align: center; }
  .caps { text-transform: uppercase; letter-spacing: 0.08em; font-size: 0.875rem; }
  .under { text-decoration: underline wavy crimson; text-underline-offset: 0.2em; }
  .balance { text-wrap: balance; max-width: 26rem; font-size: 1.25rem; }
  .plain { max-width: 26rem; font-size: 1.25rem; }
</style>
<p class="center">text-align: center</p>
<p class="caps">Small capitals label</p>
<p>Some <span class="under">wavy underlined</span> words.</p>
<p class="plain">Balance stops a heading from ending with a lonely word</p>
<p class="balance">Balance stops a heading from ending with a lonely word</p>
```

- `text-align`: `start` (the default: left in English), `center`, `end`, `justify`. Keep long text left-aligned; justified text on the web gets uneven gaps between words.
- `text-transform: uppercase` changes how text *looks*, not the text itself, so screen readers and copy-and-paste still get the original. Write headings in normal case and transform them in CSS.
- `letter-spacing`: a little extra (`0.05em` to `0.1em`) helps capitals and small text; don't tighten body text.
- `text-decoration`: underlines, with `-thickness`, `-color`, `-style` (`wavy`, `dotted`...) and `text-underline-offset` to move the line down from the letters.
- **`text-wrap: balance`** evens out the lines of a short block, like a heading. In the example, Chrome wrapped the plain version as 405px and then 41px (one word alone), and the balanced version as 237px and 210px. It only works on short text (a few lines), so use it on headings, not paragraphs.

## Practice

**1. Pixels to rem.** A design gives text sizes of 14px, 18px, 24px and 32px. Write them in `rem`, assuming the usual 16px root.

:::answer
`0.875rem`, `1.125rem`, `1.5rem` and `2rem`: divide by 16. They'll be exactly those pixel sizes for most readers, and bigger for readers who asked for bigger text.
:::

**2. Pass or fail?** For each pair, does it pass WCAG AA for body text? (a) white text on `#0f766e`; (b) `#f59e0b` (amber) text on white; (c) `#6b7280` text on `#f3f4f6`.

:::hint
The DevTools colour picker shows the ratio. AA for body text needs 4.5:1.
:::

:::answer
(a) **Passes**: 5.47:1. (b) **Fails** badly: 2.15:1. Amber and yellow are light colours, so they need a dark background, not a white one. (c) **Fails**, narrowly: 4.39:1. A grey that passes on white can fail on a light grey background; check the colours you actually use together.
:::

**3. Fluid text.** Make a paragraph's font size 1rem on narrow screens and 1.25rem on wide ones, growing smoothly in between, without media queries.

:::hint
`clamp(minimum, preferred, maximum)` keeps a value between two limits. The preferred value can mix units, like `0.85rem + 0.6vw`.
:::

:::solution
```html run
<style>
  .fluid { font-size: clamp(1rem, 0.85rem + 0.6vw, 1.25rem); }
</style>
<p class="fluid">This text is 1rem on a phone, 1.25rem on a wide screen, and in between it grows
  smoothly with the window.</p>
```

Chrome computed 16px at 320px wide (the minimum), 18.4px at 800px (`13.6px + 4.8px`), and 20px at 1400px (the maximum). The `rem` part keeps the reader's font-size setting working; a size in `vw` alone would ignore it.
:::

## Project: Article typography

> [!PROJECT]
> Make a long article comfortable to read, in `~/CodingLab/html-css/h10/index.html`:
> 1. 18px body text in `rem`, with a line height around 1.6.
> 2. A line length of about 70 characters, centred.
> 3. A type scale with a ratio of 1.25 for the headings, with tighter line heights and balanced wrapping.
> 4. A web font served from a `fonts/` folder, with `font-display: swap` and a sensible fallback stack.
> 5. A colour palette (text, muted text, links, an accent for a pull quote) where every text colour passes **AA** on the background. List the ratios.
>
> For the font, download **Atkinson Hyperlegible**, designed by the Braille Institute for readers with low vision and free under the SIL Open Font License. [Fontsource](https://fontsource.org) has it as `.woff2` files; Google Fonts has it as `.ttf` files, which work the same with `format("truetype")`.

:::hint
Set the body font size once and everything else in `rem`. For the line length, use `max-width` on the article, then count the characters on a line of your real text and adjust. Check each colour pair in the DevTools colour picker.
:::

:::solution Project solution
The font files go in `fonts/` next to the page: `400-normal.woff2`, `400-italic.woff2` and `700-normal.woff2`. (The page isn't runnable here, because the preview can't load font files.)

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Keeping the light: a short history of lighthouses</title>
  <style>
    /* Atkinson Hyperlegible: free under the SIL Open Font License. The files are in fonts/. */
    @font-face {
      font-family: "Atkinson Hyperlegible";
      src: url("fonts/400-normal.woff2") format("woff2");
      font-weight: 400;
      font-style: normal;
      font-display: swap;            /* show the fallback at once, swap when the font arrives */
    }
    @font-face {
      font-family: "Atkinson Hyperlegible";
      src: url("fonts/400-italic.woff2") format("woff2");
      font-weight: 400;
      font-style: italic;
      font-display: swap;
    }
    @font-face {
      font-family: "Atkinson Hyperlegible";
      src: url("fonts/700-normal.woff2") format("woff2");
      font-weight: 700;
      font-style: normal;
      font-display: swap;
    }

    *, *::before, *::after { box-sizing: border-box; }

    html {
      font-size: 100%;               /* the reader's own default, usually 16px */
    }

    body {
      margin: 0;
      padding: 2rem 1.25rem 4rem;
      background: #fdfcf9;
      color: #1f2937;
      font-family: "Atkinson Hyperlegible", system-ui, sans-serif;
      font-size: 1.125rem;           /* 18px: the base of the scale */
      line-height: 1.6;
    }

    article {
      max-width: 46ch;               /* about 70 characters of text in this font (see "ch") */
      margin-inline: auto;
    }

    /* A type scale: each step about 1.25 times the last (18, 22, 28, 35, 44px). h1 skips 35. */
    h1 { font-size: 2.75rem;  line-height: 1.1; margin: 0 0 0.5rem; text-wrap: balance; }
    h2 { font-size: 1.75rem;  line-height: 1.2; margin: 2.5rem 0 0.5rem; text-wrap: balance; }
    h3 { font-size: 1.375rem; line-height: 1.3; margin: 2rem 0 0.25rem; }

    p { margin: 0 0 1rem; }

    .byline {
      color: #4b5563;
      font-size: 0.875rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      margin-bottom: 2rem;
    }

    .lead {
      font-size: 1.375rem;
      line-height: 1.5;
    }

    a {
      color: #0b5c8a;
      text-decoration-thickness: 0.08em;
      text-underline-offset: 0.18em;
    }
    a:hover { color: #083f5f; }

    blockquote {
      margin: 2rem 0;
      padding-left: 1.25rem;
      border-left: 4px solid #b45309;
      color: #7c2d12;
      font-size: 1.375rem;
      font-style: italic;
      line-height: 1.4;
    }

    small { color: #4b5563; font-size: 0.875rem; }
  </style>
</head>
<body>
  <article>
    <h1>Keeping the light: a short history of lighthouses</h1>
    <p class="byline">By the Harbour Society &middot; 6 minute read</p>

    <p class="lead">For two thousand years, people have kept fires burning on coasts so that
      ships could find their way home. The way they did it changed far more than the reason.</p>

    <h2>Fires on the shore</h2>
    <p>The first lights were simply fires, lit on hills or towers near dangerous rocks and
      harbour mouths. They burned wood, then coal, and they needed a keeper all night, every
      night. A fire is bright up close but fades fast with distance, and on a wet, windy night
      it could go out just when it mattered most.</p>
    <p>Keepers learned that height mattered as much as brightness. The higher the light, the
      further it could be seen before the curve of the Earth hid it, so towers grew taller.</p>

    <h2>Lamps, mirrors and lenses</h2>
    <p>Oil lamps were steadier than fires, and curved mirrors behind them threw more of their
      light out to sea. The big change came in the 1820s, when Augustin Fresnel designed a lens
      built from rings of glass prisms. It caught light that mirrors wasted and bent it into a
      single strong beam, visible many miles further away.</p>

    <blockquote>A lighthouse is a promise kept every night: that someone is watching the
      dark so that others can cross it.</blockquote>

    <h3>Telling one light from another</h3>
    <p>Once there were many lighthouses, sailors needed to know <em>which</em> one they were
      looking at. Each light was given its own pattern of flashes and darkness, written on
      charts, so a navigator could count the seconds and know their position.</p>

    <h2>Lights without keepers</h2>
    <p>Electric lamps, automatic switches and radio beacons slowly made the keeper's job
      unnecessary. Today most lights run themselves, checked by technicians who visit a few
      times a year. Satellite navigation does much of what lighthouses once did, but the
      lights still shine, because a light needs no power on the ship to be seen.</p>
    <p><small>Written for this lesson. Read more in your library's local history
      section, or at <a href="https://example.com/lighthouses">the Harbour Society</a>.</small></p>
  </article>
</body>
</html>
```

Checked in Chrome at 1200px wide:

- The font loaded (`document.fonts.check` was true), with three files for three styles.
- The article is 537px wide, about **70 characters** of its text a line. With the font missing, the fallback `system-ui` gave 63, still comfortable. On a 375px phone, 44 characters.
- Sizes: body 18px, lead and pull quote 22px, headings 28px and 44px, small text 14px.
- Contrast on the `#fdfcf9` background: body and headings **14.31:1**, byline and small print **7.37:1**, links **7.03:1**, pull quote **9.13:1**. Every pair passes AA, and all of them AAA.
:::

> [!CHALLENGE]
> Add a dark version of the palette, used when the reader's system is set to dark mode, with `@media (prefers-color-scheme: dark) { ... }`. Every text colour must still pass AA on the dark background. Which of your colours needed the biggest change?

## Quick reference

| You want | Write |
|---|---|
| Font sizes that respect the reader | `rem`: `font-size: 1.125rem` |
| Padding that grows with the text | `em`: `padding: 0.5em 1em` |
| A readable line length | `max-width` in `ch` or `rem` on the text's container, then check |
| Line spacing | `line-height: 1.6` (no unit) |
| A font stack | `font-family: "Name", system-ui, sans-serif` |
| A web font | `@font-face { font-family; src: url(...) format("woff2"); font-weight; font-style; font-display: swap; }` |
| A colour | `#0f766e`, `rgb(15 118 110)`, `hsl(175 77% 26%)`, `oklch(51.1% 0.086 186.4)` |
| Transparency | `rgb(15 118 110 / 50%)` |
| Minimum contrast (AA) | 4.5:1 body text, 3:1 large text |
| A size between limits | `clamp(1rem, 0.85rem + 0.6vw, 1.25rem)` |
| Even heading lines | `text-wrap: balance` |
| Capitals without changing the text | `text-transform: uppercase` |

## Self-check

**1.** What's the difference between `em` and `rem`?

:::answer
`em` is relative to the element's own font size, so nested `em` sizes multiply. `rem` is relative to the root font size, so it's the same everywhere in the page.
:::

**2.** Why should font sizes be in `rem` rather than `px`?

:::answer
A reader's default font size setting changes what `1rem` is, so `rem` text gets bigger for readers who need it. `px` text ignores the setting.
:::

**3.** What contrast ratio does WCAG AA require for body text?

:::answer
4.5:1 (3:1 for large text).
:::

**4.** What does `font-display: swap` do?

:::answer
It shows the text straight away in a fallback font, and swaps in the web font when it has loaded, instead of hiding the text while it loads.
:::

**5.** Why might `max-width: 65ch` give lines much longer than 65 characters?

:::answer
`ch` is the width of the digit "0" in the current font, not of an average character. In fonts with a wide zero, like Atkinson Hyperlegible, an average character is much narrower, so more of them fit. Measure the result in your own font.
:::

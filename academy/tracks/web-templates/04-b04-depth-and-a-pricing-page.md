---
title: "B4: Depth, and a pricing page"
group: "Part 2: Pages people need"
summary: "Learn where shadows come from, how to make buttons that answer, and how to cut shapes out of a box. Then build a pricing page with a monthly and yearly switch, a comparison table and folding questions."
---
## What you'll build

The membership page of a shared workshop. There are three plans, shaped like the tags that hang on tools. A switch changes between monthly and yearly prices. Below it are a table that compares the plans, and the questions people ask before they pay. None of it needs JavaScript.

## What you'll learn

- Shadows that look like light, not like dirt
- Which of border, shadow and background to use
- The five states of a button
- Cutting a shape with `clip-path` and a hole with `mask`
- A pricing page that helps people decide

## Where shadows come from

A single `box-shadow: 0 0 10px black` looks wrong, and it isn't easy to say why. Look at a sheet of paper on your desk. The light comes from above, so the shadow is **below** the sheet. Close to the edge it's dark and narrow, further away it's wide and faint. So a good shadow has more than one layer:

```css
/* Light from above: a hard edge, a near shadow, a far shadow */
--shade: light-dark(rgb(40 45 80 / 0.14), rgb(0 0 0 / 0.5));
--lift-1: 0 1px 1px var(--shade), 0 2px 4px var(--shade);
--lift-2: 0 1px 1px var(--shade), 0 4px 8px var(--shade), 0 14px 28px var(--shade);
--press: inset 0 1px 3px var(--shade);
```

| Name | Looks like | Use it for |
|---|---|---|
| `--lift-1` | lies on the page | a card, a button |
| `--lift-2` | floats above it | a menu, a dialog: things that come and go |
| `--press` | is pushed in | the groove of a switch, a search field |

Three rules make shadows believable:

- **One light for the whole page.** All shadows go down. If one goes up, it looks broken.
- **The higher, the wider and fainter.** Not darker.
- **Not black.** `--shade` is a transparent dark blue, like the page itself. Pure black looks like dirt on a light blue-grey.

In the dark you hardly see a shadow. There, height is shown with light: the card is a bit lighter than the page. That's why `--card` and `--page` differ in both modes.

> [!TIP]
> Border, shadow and another background all say "this is a separate thing". **Choose one.** With all three around one card, it looks like a form from 2005. This page uses shadows for the plans and lines everywhere else.

## Corners inside corners

```css
.period { display: inline-flex; padding: 0.25rem; margin: 0; border: 0; border-radius: var(--round-l); background: var(--sunken); box-shadow: var(--press); }
.period label { position: relative; padding: 0.625rem 1.25rem; border-radius: calc(var(--round-l) - 0.25rem); font-weight: 650; cursor: pointer; }
```

The switch has round corners, and inside it is a smaller piece with round corners too. If both have the same radius, the gap between them is thicker in the corner than at the sides. The rule: **inner radius = outer radius − the space between them.** That's what the `calc()` does.

## The five states of a button

A button that never changes feels dead. Each state answers a question:

| State | The question | How this page does it |
|---|---|---|
| normal | can I press this? | a fill or a clear border |
| `:hover` | is the mouse on it? | a slightly different colour |
| `:focus-visible` | where am I, with the keyboard? | a thick ring with a gap |
| `:active` | did it notice me? | one pixel down, the shadow goes |
| `:disabled` | why can't I? | better none: say what's missing |

```css
.button { display: block; padding: 0.875rem 1.25rem; border: 2px solid var(--accent); border-radius: var(--round-s); color: var(--accent); font-weight: 700; text-align: center; text-decoration: none; }
.button:hover { background: color-mix(in oklab, var(--accent) 12%, transparent); }
.button:active { translate: 0 1px; }
.best .button { background: var(--accent); color: var(--on-accent); box-shadow: var(--lift-1); }
.best .button:hover { background: color-mix(in oklab, var(--accent), var(--text) 18%); border-color: transparent; }
.best .button:active { box-shadow: none; }
```

There are two kinds of button, and only one is filled. That's the one most people should press. If all three were filled, none would stand out.

`:hover` doesn't exist on a phone. So it may only be an extra: nothing you *need* may be hidden behind it.

## Tags, not boxes

Three white rectangles are what everybody has. A workshop hangs tags on its tools, so these are tags: two corners cut off, a hole at the top.

```css
/* The plans are tool tags: a clipped corner on each side and a punched hole */
.plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(17rem, 100%), 1fr)); align-items: start; gap: 2rem 1.5rem; }
.plans > li { filter: drop-shadow(0 1px 1px var(--shade)) drop-shadow(0 10px 16px var(--shade)); }
.tag {
  --cut: 2.25rem;
  display: grid;
  gap: 1.25rem;
  padding: 5rem 1.75rem 1.75rem;
  background: var(--card);
  border-radius: var(--round-l);
  clip-path: polygon(var(--cut) 0, calc(100% - var(--cut)) 0, 100% var(--cut), 100% 100%, 0 100%, 0 var(--cut));
  mask: radial-gradient(circle at 50% 2.25rem, transparent 0.75rem, black calc(0.75rem + 1px));
}
.best .tag { border-top: 1.25rem solid var(--accent); padding-top: 3.75rem; }
```

- **`clip-path: polygon(…)`** cuts along a line from point to point. Each pair is "so far from the left, so far from the top". Start at the top left, after the cut corner, and go round clockwise.
- **`mask`** is a stencil: where it's transparent, the box is transparent too. A small transparent circle in a black area makes a hole, and you see the page through it.
- **`filter: drop-shadow()`** on the parent. A `box-shadow` on the tag itself would be cut off by `clip-path`, and it would be the shadow of a rectangle. `drop-shadow` follows the real shape, through the hole as well.

The middle tag is marked with a wide band of colour. All three start at the same height, so the eye can compare name with name and price with price. Only the lengths differ, as with real tags.

> [!PITFALL]
> `clip-path` also cuts off a focus ring that lies outside of the shape. Here the buttons are far enough inside. If a whole card is a link, put the ring *in* the card: `outline-offset: -6px`.

## A switch without a script

Monthly or yearly: one of two. So it's two radio buttons again, as in [B3](/tracks/web-templates/b03-colour-and-a-landing-page).

```css
.yearly { display: none; }
:root:has([value="year"]:checked) .yearly { display: block; }
:root:has([value="year"]:checked) .monthly { display: none; }
```

Both prices are in the HTML, and the page shows one of them. `display: none` hides the other from screen readers too, and that's right here.

The real radio buttons lie invisibly on top of their labels. They aren't removed: with `display: none`, the keyboard couldn't reach them. The label takes over the focus ring with `label:has(:focus-visible)`.

## Help people decide

What the page says matters more than its shadows:

- **Three plans, four at most.** Each says **who it's for** in one line. People look for themselves, not for features.
- **The price is the largest thing** on the tag. If it's hard to find, visitors think there's a reason.
- **Say what's different.** "Everything members have", and then only what's new. Nobody compares two lists of twelve lines.
- **Mark one plan, honestly.** "What most people here have" is fine if it's true.
- **Answer the fears.** "Can I stop whenever I like?" is the first question, because it's the one that keeps people from paying.

The questions are `details` elements with the same `name`. The browser then closes one when you open another. An older browser leaves them all open, and nobody is hurt.

The table has "Yes" and "No" in words. A green tick and a red cross look nice, but some people can't tell the colours apart, and a screen reader needs a word anyway. On a phone, the table scrolls sideways inside its box, and its first column stays: `position: sticky; left: 0`.

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Membership: The Long Shed</title>
  <meta name="description" content="A shared workshop with a wood room, a metal room and a kiln. Pay by the day, by the month or by the year.">
  <style>
    :root {
      color-scheme: light dark;
      --page:      light-dark(#e6e8f0, #15151f);
      --card:      light-dark(#ffffff, #23232f);
      --sunken:    light-dark(#d9dce8, #0e0e16);
      --line:      light-dark(#c3c8d8, #3a3a4a);
      --quiet:     light-dark(#555b70, #adb1c4);
      --text:      light-dark(#1d2030, #edeef5);
      --accent:    light-dark(#b3261e, #ff9d8f);
      --on-accent: light-dark(#ffffff, #2b0a06);

      /* Light from above: a hard edge, a near shadow, a far shadow */
      --shade: light-dark(rgb(40 45 80 / 0.14), rgb(0 0 0 / 0.5));
      --lift-1: 0 1px 1px var(--shade), 0 2px 4px var(--shade);
      --lift-2: 0 1px 1px var(--shade), 0 4px 8px var(--shade), 0 14px 28px var(--shade);
      --press: inset 0 1px 3px var(--shade);

      --round-s: 0.375rem;
      --round-l: 0.875rem;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.55 "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; overflow-wrap: anywhere; }
    h1, h2, h3 { line-height: 1.12; text-wrap: balance; }
    h1 { font-size: clamp(2.5rem, 1.8rem + 3.4vw, 4rem); letter-spacing: -0.03em; font-weight: 800; }
    h2 { font-size: clamp(1.625rem, 1.4rem + 1vw, 2.125rem); letter-spacing: -0.02em; }
    ul { padding: 0; list-style: none; }
    a { color: var(--accent); text-underline-offset: 0.2em; }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
    .quiet { color: var(--quiet); }
    .wrap { width: min(100% - 2.5rem, 66rem); margin-inline: auto; }

    header { display: grid; justify-items: center; gap: 1.25rem; padding-block: clamp(3rem, 8vw, 6rem) 3rem; text-align: center; }
    header p { max-width: 34rem; font-size: 1.1875rem; text-wrap: balance; }

    /* A switch made of two radio buttons */
    .period { display: inline-flex; padding: 0.25rem; margin: 0; border: 0; border-radius: var(--round-l); background: var(--sunken); box-shadow: var(--press); }
    .period label { position: relative; padding: 0.625rem 1.25rem; border-radius: calc(var(--round-l) - 0.25rem); font-weight: 650; cursor: pointer; }
    .period input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
    .period label:has(:checked) { background: var(--card); box-shadow: var(--lift-1); }
    .period label:has(:focus-visible) { outline: 3px solid var(--accent); outline-offset: 2px; }
    @media (forced-colors: active) { .period label:has(:checked) { outline: 2px solid Highlight; } }

    .yearly { display: none; }
    :root:has([value="year"]:checked) .yearly { display: block; }
    :root:has([value="year"]:checked) .monthly { display: none; }

    /* The plans are tool tags: a clipped corner on each side and a punched hole */
    .plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(17rem, 100%), 1fr)); align-items: start; gap: 2rem 1.5rem; }
    .plans > li { filter: drop-shadow(0 1px 1px var(--shade)) drop-shadow(0 10px 16px var(--shade)); }
    .tag {
      --cut: 2.25rem;
      display: grid;
      gap: 1.25rem;
      padding: 5rem 1.75rem 1.75rem;
      background: var(--card);
      border-radius: var(--round-l);
      clip-path: polygon(var(--cut) 0, calc(100% - var(--cut)) 0, 100% var(--cut), 100% 100%, 0 100%, 0 var(--cut));
      mask: radial-gradient(circle at 50% 2.25rem, transparent 0.75rem, black calc(0.75rem + 1px));
    }
    .best .tag { border-top: 1.25rem solid var(--accent); padding-top: 3.75rem; }
    .tag > .button { margin-top: 0.5rem; }
    .price strong { font-size: 3rem; line-height: 1; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
    .has li { padding-block: 0.5rem; padding-left: 1.75rem; border-top: 1px solid var(--line); background: linear-gradient(var(--accent) 0 0) 0 1.125rem / 0.875rem 3px no-repeat; }

    .button { display: block; padding: 0.875rem 1.25rem; border: 2px solid var(--accent); border-radius: var(--round-s); color: var(--accent); font-weight: 700; text-align: center; text-decoration: none; }
    .button:hover { background: color-mix(in oklab, var(--accent) 12%, transparent); }
    .button:active { translate: 0 1px; }
    .best .button { background: var(--accent); color: var(--on-accent); box-shadow: var(--lift-1); }
    .best .button:hover { background: color-mix(in oklab, var(--accent), var(--text) 18%); border-color: transparent; }
    .best .button:active { box-shadow: none; }

    section { padding-top: clamp(4rem, 9vw, 7rem); }
    section h2 { margin-bottom: 1.5rem; }

    .scroll { overflow-x: auto; border-radius: var(--round-l); background: var(--card); box-shadow: var(--lift-1); }
    table { width: 100%; min-width: 34rem; border-collapse: collapse; }
    th, td { padding: 0.875rem 1.25rem; text-align: center; border-top: 1px solid var(--line); }
    thead th { border-top: 0; }
    th:first-child { position: sticky; left: 0; background: var(--card); text-align: left; font-weight: 500; }

    .faq { max-width: 44rem; }
    details { border-top: 1px solid var(--line); }
    details:last-of-type { border-bottom: 1px solid var(--line); }
    summary { display: flex; justify-content: space-between; gap: 1rem; padding-block: 1.125rem; font-weight: 650; list-style: none; cursor: pointer; }
    summary::-webkit-details-marker { display: none; }
    summary::after { content: ""; flex: none; align-self: center; width: 0.6rem; height: 0.6rem; border: solid; border-width: 0 2px 2px 0; rotate: 45deg; translate: 0 -0.15rem; }
    [open] > summary::after { rotate: 225deg; translate: 0 0.15rem; }
    details p { padding-bottom: 1.25rem; max-width: 38rem; }

    footer { padding-block: 4rem 2rem; }
  </style>
</head>
<body>
  <main class="wrap">
    <header>
      <h1>Your own workshop, without buying the machines</h1>
      <p class="quiet">The Long Shed has a wood room, a metal room and a kiln. Every membership includes a short lesson on each machine.</p>
      <form>
        <fieldset class="period" aria-label="How you pay">
          <label><input type="radio" name="period" value="month" checked> Monthly</label>
          <label><input type="radio" name="period" value="year"> Yearly</label>
        </fieldset>
      </form>
    </header>

    <ul class="plans">
      <li>
        <div class="tag">
          <h2>Day pass</h2>
          <p class="price"><strong>£18</strong> a day</p>
          <p class="quiet">For one job, or to look around first.</p>
          <ul class="has">
            <li>Wood room and hand tools</li>
            <li>9 am to 6 pm</li>
            <li>Help at the bench</li>
          </ul>
          <a class="button" href="#day">Choose a day</a>
        </div>
      </li>
      <li class="best">
        <div class="tag">
          <h2>Member</h2>
          <p class="price monthly"><strong>£45</strong> a month</p>
          <p class="price yearly"><strong>£450</strong> a year, two months free</p>
          <p class="quiet">What most people here have. For evenings and weekends.</p>
          <ul class="has">
            <li>All rooms and machines</li>
            <li>7 am to 11 pm, every day</li>
            <li>A shelf with your name on it</li>
            <li>Bring a friend twice a month</li>
          </ul>
          <a class="button" href="#join">Become a member</a>
        </div>
      </li>
      <li>
        <div class="tag">
          <h2>Bench</h2>
          <p class="price monthly"><strong>£160</strong> a month</p>
          <p class="price yearly"><strong>£1,600</strong> a year, two months free</p>
          <p class="quiet">A bench of your own, for people who live from their work.</p>
          <ul class="has">
            <li>Everything members have</li>
            <li>Your key, day and night</li>
            <li>2 square metres of storage</li>
          </ul>
          <a class="button" href="#bench">Ask for a bench</a>
        </div>
      </li>
    </ul>

    <section>
      <h2>Side by side</h2>
      <div class="scroll" tabindex="0" role="region" aria-label="Comparison of the plans">
        <table>
          <thead><tr><th scope="col">What you get</th><th scope="col">Day pass</th><th scope="col">Member</th><th scope="col">Bench</th></tr></thead>
          <tbody>
            <tr><th scope="row">Wood room</th><td>Yes</td><td>Yes</td><td>Yes</td></tr>
            <tr><th scope="row">Metal room</th><td>No</td><td>Yes</td><td>Yes</td></tr>
            <tr><th scope="row">Kiln</th><td>No</td><td>4 firings a month</td><td>No limit</td></tr>
            <tr><th scope="row">Storage</th><td>No</td><td>One shelf</td><td>2 m²</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="faq">
      <h2>Before you ask</h2>
      <details name="faq" open><summary>Can I stop whenever I like?</summary><p class="quiet">Yes. A monthly membership ends with the month. If you stop a yearly one, you get the full months back that are left.</p></details>
      <details name="faq"><summary>I've never used a lathe. Is that a problem?</summary><p class="quiet">No. You can't use a machine here before somebody has shown you how, and that lesson is free.</p></details>
      <details name="faq"><summary>Do I have to bring my own wood?</summary><p class="quiet">You can. We also sell oak, ash and birch plywood at the price we pay.</p></details>
    </section>
  </main>

  <footer class="wrap quiet"><p>The Long Shed, Unit 4, Canal Yard</p></footer>
</body>
</html>
```

## Practice

**1. Sold out.** There are no benches left. What do you change on the third tag?

:::answer
```html
<p class="quiet">All 14 benches are taken. The next one is usually free within three months.</p>
…
<a class="button" href="#waiting-list">Join the waiting list</a>
```

A grey button that can't be pressed is a dead end. People wonder what they did wrong. Tell them how things are, and give them something they *can* do.
:::

**2. A receipt.** Give a box a torn lower edge, like a till receipt. Which of the tools can do that?

:::hint
`mask` accepts several pictures, and a picture can repeat. Think of a row of triangles.
:::

:::answer
```css
.receipt {
  --tooth: 0.75rem;
  padding: 1.5rem 1.5rem 2.25rem;
  background: var(--card);
  mask:
    linear-gradient(black 0 0) top / 100% calc(100% - var(--tooth)) no-repeat,
    conic-gradient(from -45deg at bottom, transparent, black 1deg 89deg, transparent 90deg) bottom / calc(2 * var(--tooth)) var(--tooth) repeat-x;
  mask-composite: add;
}
```

The first picture keeps everything but the last strip. The second fills that strip with triangles. This is a case where you look the pattern up once and then keep it.
:::

**3. Fewer shadows.** Take out every shadow of the page. What do you have to add, so that it still works?

:::answer
In light mode, very little: the white tags stand out from the grey page by themselves. The chosen half of the switch does too. Many good pages have no shadows at all. If you find that nothing is missing, leave them out.
:::

## Quick reference

| Want | Write |
|---|---|
| a natural shadow | two or three layers, downwards, wider and fainter |
| a shadow for a cut shape | `filter: drop-shadow(…)` on the parent |
| corners in corners | inner radius = outer − gap |
| cut corners | `clip-path: polygon(…)` |
| a hole | `mask: radial-gradient(circle at …, transparent r, black calc(r + 1px))` |
| one open answer at a time | `<details name="faq">` |
| a table that scrolls, with a fixed first column | `overflow-x: auto` around it, `position: sticky; left: 0` in it |

## Self-check

> [!CHECK]
> - Why does a good shadow have more than one layer?
> - How do you show height in dark mode?
> - Why is `drop-shadow` on the parent, and not `box-shadow` on the tag?
> - Why must the radio buttons stay in the page, though you can't see them?

**Next:** [B5](/tracks/web-templates/b05-motion-and-a-story) lets things move, and shows when they should stay still.

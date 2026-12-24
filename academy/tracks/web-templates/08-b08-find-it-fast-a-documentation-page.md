---
title: "B8: Find it fast: a documentation page"
group: "Part 2: Pages people need"
summary: "Build a page people search and don't read: three columns that become one, a menu that opens without a script, commands you can copy, and headings you can link to."
---
## What you'll build

One page from the manual of Tern, a small program that sends folders from one computer to another. It has a list of all pages on the left, a list of this page's parts on the right, and in the middle the text, with commands, options and error messages.

A long article ([B2](/tracks/web-templates/b02-type-and-an-article)) is read from top to bottom. Nobody reads a manual that way. People arrive from a search, look for one line, and leave. This lesson is about **finding**.

## What you'll learn

- What people do on a page they don't read
- One loud area, and then quiet
- A menu that slides in on a phone, without JavaScript
- Commands that can be copied without the `$`
- A link to every heading and every option

## How people use a manual

They come with one of four questions. Each one wants another kind of page:

| The question | The page | Example |
|---|---|---|
| I'm new. Can I do it, too? | a first lesson | "Pair two computers" |
| How do I do this one thing? | a guide in steps | "Send a folder" |
| What was that option called? | a list to look things up | "All commands" |
| Why does it work that way? | an explanation | "What Tern does" |

A page that tries to be all four is good at none. This one is a guide, and it links to the others. See how the menu on the left is grouped in the same way.

Then three habits, and what follows from them:

- **They read the headings, and the beginnings of the lines.** So the important word comes first: "Not enough room", not "In some cases it may happen that there isn't enough room".
- **They look for the code first**, and read the sentence above it only if they have to. So every command must work as it stands, with real names in it.
- **They paste an error message into the search.** So the exact words of the message must be on the page. Here they're headings.

## One loud area

The yellow band takes up a third of the first screen, and it's the only thing on the page that's loud. Below it, there's hardly any colour: yellow for the numbers of the steps, and as a line where you are.

```css
/* The band: one loud thing, and then quiet */
.band { overflow: clip; background: var(--sun); color: var(--ink); }
.band :focus-visible { outline-color: var(--ink); }
.inner { position: relative; max-width: 84rem; margin-inline: auto; padding: 1rem 1.25rem 2.5rem; }
```

The band stays yellow with black text in dark mode, too. It's an area with its own two colours, so `light-dark()` isn't needed. Compare its contrast: black on this yellow has about 13 to 1.

The bird is seven shapes in one SVG. Two wings, a body, a tail, a black cap, a red beak. A real tern has exactly these colours, and that's why the page has them.

## Three columns, two, one

```css
/* Three columns when there's room, one when there isn't */
.frame { display: grid; grid-template-columns: minmax(0, 1fr); gap: 2rem 3.5rem; max-width: 84rem; margin-inline: auto; padding: 2rem 1.25rem 4rem; }
```

```css
@media (width >= 76rem) {
  .frame { grid-template-columns: 13rem minmax(0, 44rem) 12rem; justify-content: space-between; }
  .toc { grid-column: 3; grid-row: 1; position: sticky; top: 1.5rem; align-self: start; }
  article { grid-row: 1; }
  .pages { grid-row: 1; }
}
```

The text never gets wider than 44rem. A bigger window makes the space between the columns larger, not the lines longer.

In the middle range there are two columns: the list of parts then sits above the text. On a phone, there's one column.

> [!NOTE]
> `position: sticky` only works in a grid if you also write `align-self: start`. Without it, the column is as tall as the whole row. Then there's no way left for it to stick.

## The menu on a phone

Nine links above the text would push everything down. So on a phone the menu waits behind a button. HTML can do that by itself:

```html
<button type="button" popovertarget="pages">All pages</button>
<nav id="pages" popover aria-label="All pages">…</nav>
```

`popover` hides the menu until the button is pressed. The browser puts it above everything else, closes it with Escape or with a click outside, and tells screen readers whether it's open.

On a wide screen, the same menu is a normal column. One line does that:

```css
@media (width >= 56rem) {
  .pages { display: block; position: sticky; }
}
```

A closed popover is nothing more than an element with `display: none`. Give it `display: block`, and it's back. So you write the list **once**. Many sites have it in the HTML twice, once for each size, and then someone changes only one of them.

## Commands

```css
.command code::before { content: "$ "; color: #a59d80; }
.windows code::before { content: "> "; }
```

The `$` shows that the line belongs in a terminal. But whoever copies it, too, gets an error. Text from `::before` isn't part of the page's text. It can't be selected or copied.

Long commands don't wrap, because a break in the middle of a command is confusing. They scroll inside their own box: `overflow-x: auto`. A box that scrolls must be reachable with the keyboard, so each `<pre>` has `tabindex="0"`.

What the program answers is in a light box under the dark one. You can see at once which of the two you have to type.

## Mac, Linux or Windows

This is the switch from [B4](/tracks/web-templates/b04-depth-and-a-pricing-page) again: radio buttons, and `:has()`.

```css
.choice:has([value="mac"]:checked) .code:not(.mac),
.choice:has([value="linux"]:checked) .code:not(.linux),
.choice:has([value="windows"]:checked) .code:not(.windows) { display: none; }
```

The rules hide what **doesn't** fit. If something goes wrong with them, all three commands are there. That's too much, but nothing is missing.

## A link to everything

A colleague asks: "What does `--limit` do again?" The best answer is a link that goes straight to that line.

```html
<h2 id="send"><a href="#send">Send it</a></h2>
```

The heading is a link to itself. Click it, and the address of exactly this part is in the address bar. Every option has the same. Two lines of CSS make it pleasant:

```css
html { scroll-padding-top: 1.5rem; }
```

```css
article :target { width: fit-content; box-shadow: inset 0 -0.4em color-mix(in oklab, var(--sun) 55%, transparent); }
```

`:target` is the element the address points to. It gets a stroke of yellow marker, so you see it even if it ends up in the middle of the window.

> [!PITFALL]
> An `id` is a promise. As soon as people have linked to `#limit`, changing it breaks their links. You can rewrite the heading as often as you like, but keep the `id`.

## The one script

A **Copy** button needs JavaScript. The script at the end of the page makes the buttons, too. So people without JavaScript don't see any button that does nothing. If copying isn't allowed, as in some previews, it selects the text instead, and you press Ctrl+C or ⌘C yourself.

## The whole page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Send a folder: Tern documentation</title>
  <style>
    :root {
      color-scheme: light dark;
      --sun:    #ffd21f;
      --ink:    #16140c;
      --page:   light-dark(#ffffff, #15140f);
      --panel:  light-dark(#f6f4ea, #211f17);
      --line:   light-dark(#dcd7c3, #3d392b);
      --quiet:  light-dark(#605b49, #b5ae98);
      --text:   light-dark(#1b1a14, #ece8da);
      --mark:   light-dark(#a87f00, #ffd21f);
      --danger: light-dark(#b3261e, #ff9d90);
      --mono: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    html { scroll-padding-top: 1.5rem; }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.65 system-ui, sans-serif; overflow-wrap: break-word; }
    h1, h2, h3 { line-height: 1.2; text-wrap: balance; }
    ul, ol { padding: 0; list-style: none; }
    code, kbd, pre { font-family: var(--mono); font-size: 0.9375em; }
    a { color: inherit; text-decoration: underline 2px var(--mark); text-underline-offset: 0.2em; }
    a:hover { background: var(--sun); color: var(--ink); }
    :focus-visible { outline: 3px solid var(--mark); outline-offset: 3px; }
    .skip { position: absolute; left: 1rem; top: -4rem; z-index: 2; padding: 0.5rem 1rem; background: var(--page); }
    .skip:focus { top: 1rem; }

    /* The band: one loud thing, and then quiet */
    .band { overflow: clip; background: var(--sun); color: var(--ink); }
    .band :focus-visible { outline-color: var(--ink); }
    .inner { position: relative; max-width: 84rem; margin-inline: auto; padding: 1rem 1.25rem 2.5rem; }
    .bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1.5rem; }
    .brand { margin-right: auto; font-size: 1.25rem; font-weight: 800; letter-spacing: -0.02em; text-decoration: none; }
    .bar a { text-decoration-color: transparent; }
    .bar a:hover { background: none; text-decoration-color: currentColor; }
    .menu { padding: 0.375rem 0.875rem; border: 2px solid; border-radius: 0.375rem; background: none; color: inherit; font: inherit; font-weight: 650; cursor: pointer; }
    .where { margin-top: 2.5rem; font-weight: 650; }
    h1 { margin-top: 0.25rem; font-size: clamp(2.5rem, 1.75rem + 4vw, 4.5rem); font-weight: 800; letter-spacing: -0.035em; line-height: 1; }
    .lead { max-width: 34rem; margin-top: 1rem; font-size: 1.25rem; line-height: 1.45; }
    .tern { display: none; }

    /* Three columns when there's room, one when there isn't */
    .frame { display: grid; grid-template-columns: minmax(0, 1fr); gap: 2rem 3.5rem; max-width: 84rem; margin-inline: auto; padding: 2rem 1.25rem 4rem; }
    .pages { width: min(20rem, 85vw); height: 100%; max-height: none; margin: 0; padding: 1.5rem; overflow-y: auto; border: 0; background: var(--page); color: var(--text); }
    .pages::backdrop { background: rgb(0 0 0 / 0.55); }
    .pages h2 { margin: 1.5rem 0 0.375rem; font-size: 0.9375rem; }
    .pages .menu + h2 { margin-top: 1rem; }
    .pages li a, .toc a { display: block; padding: 0.25rem 0.75rem; border-left: 3px solid var(--line); color: var(--quiet); font-size: 0.9375rem; text-decoration: none; }
    .pages li a:hover, .toc a:hover { background: none; border-color: var(--mark); color: var(--text); }
    .pages [aria-current] { border-color: var(--mark); color: var(--text); font-weight: 650; }
    .toc h2 { margin-bottom: 0.5rem; font-size: 0.9375rem; }

    @media (width >= 56rem) {
      .inner { padding-bottom: 3.5rem; }
      .menu { display: none; }
      .frame { grid-template-columns: 13rem minmax(0, 1fr); padding-top: 3rem; }
      .pages { display: block; position: sticky; top: 1.5rem; width: auto; height: auto; max-height: calc(100vh - 3rem); padding: 0; align-self: start; }
      .pages .menu + h2 { margin-top: 0; }
      .toc { grid-column: 2; }
      article { grid-column: 2; }
      .pages { grid-row: 1 / span 2; }
      .tern { display: block; position: absolute; right: 1rem; bottom: -0.5rem; width: 25rem; }
      .where, h1, .lead { max-width: calc(100% - 27rem); }
    }
    @media (width >= 76rem) {
      .frame { grid-template-columns: 13rem minmax(0, 44rem) 12rem; justify-content: space-between; }
      .toc { grid-column: 3; grid-row: 1; position: sticky; top: 1.5rem; align-self: start; }
      article { grid-row: 1; }
      .pages { grid-row: 1; }
    }

    /* The text */
    article { display: flex; flex-direction: column; gap: 1rem; }
    article > * { min-width: 0; }
    article h2 { margin-top: 2rem; font-size: 1.75rem; letter-spacing: -0.02em; }
    article h3 { margin-top: 1rem; font-size: 1.125rem; }
    article h2:first-child { margin-top: 0; }
    article :is(h2, h3, dt) a { text-decoration-color: transparent; }
    article :is(h2, h3, dt) a:hover { background: none; color: inherit; text-decoration-color: var(--mark); }
    article :target { width: fit-content; box-shadow: inset 0 -0.4em color-mix(in oklab, var(--sun) 55%, transparent); }
    :is(p, dd, legend) > code { padding: 0.1em 0.3em; border-radius: 0.25em; background: var(--panel); }

    .steps { display: flex; flex-direction: column; gap: 1.5rem; counter-reset: step; }
    .steps > li { display: flex; flex-direction: column; gap: 0.75rem; padding-left: 3rem; position: relative; counter-increment: step; }
    .steps > li::before { content: counter(step); position: absolute; left: 0; top: 0; display: grid; place-items: center; width: 2rem; height: 2rem; border-radius: 50%; background: var(--sun); color: var(--ink); font-weight: 750; }

    /* Code: a prompt that can't be copied, and lines that scroll inside their box */
    .code { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: start; border-radius: 0.5rem; background: #1d1b13; }
    pre { padding: 1rem 1.125rem; overflow-x: auto; border-radius: 0.5rem; background: #1d1b13; color: #f1ecd9; line-height: 1.6; tab-size: 2; }
    .command code::before { content: "$ "; color: #a59d80; }
    .windows code::before { content: "> "; }
    .output { margin-top: -1.25rem; padding-top: 1.5rem; border-radius: 0 0 0.5rem 0.5rem; background: var(--panel); color: var(--text); }
    .copy { margin: 0.625rem 0.625rem 0 0; padding: 0.25rem 0.75rem; border: 0; border-radius: 0.375rem; background: #3a3626; color: #f1ecd9; font: 0.875rem/1.5 system-ui, sans-serif; cursor: pointer; }
    .copy:hover { background: var(--sun); color: var(--ink); }

    /* One of three, without a script */
    .choice { min-width: 0; padding: 0; border: 0; }
    .choice legend { padding: 0; margin-bottom: 0.5rem; }
    .choice label { display: inline-block; margin: 0 0.5rem 0.75rem 0; padding: 0.25rem 1rem; border: 2px solid var(--line); border-radius: 0.375rem; cursor: pointer; }
    .choice label:has(:checked) { border-color: var(--mark); background: color-mix(in oklab, var(--sun) 22%, transparent); font-weight: 650; }
    .choice label:has(:focus-visible) { outline: 3px solid var(--mark); outline-offset: 3px; }
    .choice input { position: absolute; opacity: 0; }
    .choice:has([value="mac"]:checked) .code:not(.mac),
    .choice:has([value="linux"]:checked) .code:not(.linux),
    .choice:has([value="windows"]:checked) .code:not(.windows) { display: none; }

    .note { padding: 1rem 1.25rem; border-left: 0.375rem solid var(--sun); border-radius: 0.25rem; background: var(--panel); }
    .note.careful { border-color: var(--danger); }
    .careful strong { color: var(--danger); }

    .options { display: grid; grid-template-columns: minmax(0, 1fr); }
    .options div { display: grid; gap: 0.25rem 1.5rem; padding-block: 0.875rem; border-top: 1px solid var(--line); }
    .options dt { font-weight: 650; }
    .options dd { margin: 0; }
    .options .default { color: var(--quiet); font-size: 0.9375rem; }
    @media (width >= 44rem) { .options div { grid-template-columns: 12rem minmax(0, 1fr); } .options dd { grid-column: 2; } }

    .next { display: flex; flex-wrap: wrap; gap: 1rem; margin-top: 2.5rem; padding-top: 1.5rem; border-top: 1px solid var(--line); }
    .next a { flex: 1 1 14rem; padding: 1rem 1.25rem; border: 2px solid var(--line); border-radius: 0.5rem; font-weight: 650; text-decoration: none; }
    .next a:hover { border-color: var(--sun); }
    .next a:last-child { text-align: right; }
    .next span { display: block; font-size: 0.9375rem; font-weight: 400; }
    .checked { color: var(--quiet); font-size: 0.9375rem; }

    @media print { .pages, .toc, .menu, .next, .copy, .tern { display: none; } pre { white-space: pre-wrap; } }
  </style>
</head>
<body>
  <a class="skip" href="#content">Skip to the text</a>

  <header class="band">
    <div class="inner">
      <div class="bar">
        <a class="brand" href="#">Tern</a>
        <a href="#">Changes in 2.4</a>
        <button class="menu" type="button" popovertarget="pages">All pages</button>
      </div>
      <p class="where">Guides</p>
      <h1>Send a folder</h1>
      <p class="lead">Move a folder to another computer you own. No account, no cloud, and if the connection drops, Tern carries on where it stopped.</p>
      <svg class="tern" viewBox="0 0 400 250" aria-hidden="true">
        <path fill="#c9ccc4" d="M238 128C252 96 262 62 240 8c34 34 50 78 36 122z"/>
        <path fill="#fff" d="M20 214c50-8 82-24 118-52 34-28 78-46 122-46 26 0 44 8 52 22-14 22-60 44-112 44-30 0-52 2-74 10-34 12-66 20-106 22z"/>
        <path fill="#eceee8" d="M36 176c42 0 76-6 108-20l16 18c-40 12-78 14-124 2z"/>
        <path fill="#dfe2da" d="M252 128C236 84 176 40 62 18c56 34 84 74 110 124 28 14 66 8 80-14z"/>
        <path fill="none" stroke="#16140c" stroke-width="5" stroke-linecap="round" d="M62 18c30 17 53 37 72 60"/>
        <path fill="#16140c" d="M250 117c30-6 56 4 64 20-22-1-44-6-64-20z"/>
        <path fill="#cf2e1f" d="M310 131l48 16-50-1z"/>
      </svg>
    </div>
  </header>

  <div class="frame">
    <nav class="pages" id="pages" popover aria-label="All pages">
      <button class="menu" type="button" popovertarget="pages">Close</button>
      <h2>Start</h2>
      <ul>
        <li><a href="#">What Tern does</a></li>
        <li><a href="#">Install it</a></li>
        <li><a href="#">Pair two computers</a></li>
      </ul>
      <h2>Guides</h2>
      <ul>
        <li><a href="#" aria-current="page">Send a folder</a></li>
        <li><a href="#">Keep two folders the same</a></li>
        <li><a href="#">Send at night</a></li>
        <li><a href="#">Behind a firewall</a></li>
      </ul>
      <h2>Look up</h2>
      <ul>
        <li><a href="#">All commands</a></li>
        <li><a href="#">The settings file</a></li>
        <li><a href="#">Error messages</a></li>
      </ul>
    </nav>

    <nav class="toc" aria-labelledby="toc-title">
      <h2 id="toc-title">On this page</h2>
      <ul>
        <li><a href="#before">Before you start</a></li>
        <li><a href="#send">Send it</a></li>
        <li><a href="#check">See what would happen</a></li>
        <li><a href="#options">Options</a></li>
        <li><a href="#wrong">When it doesn't work</a></li>
      </ul>
    </nav>

    <main id="content">
      <article>
        <h2 id="before"><a href="#before">Before you start</a></h2>
        <p>You need Tern on both computers, and they have to know each other. If they don't yet, <a href="#">pair them first</a>. It takes about a minute.</p>
        <fieldset class="choice">
          <legend>Install Tern on:</legend>
          <label><input type="radio" name="system" value="mac" checked> macOS</label><label><input type="radio" name="system" value="linux"> Linux</label><label><input type="radio" name="system" value="windows"> Windows</label>
          <div class="code mac"><pre class="command" tabindex="0"><code>brew install tern</code></pre></div>
          <div class="code linux"><pre class="command" tabindex="0"><code>sudo apt install tern</code></pre></div>
          <div class="code windows"><pre class="command" tabindex="0"><code>winget install tern</code></pre></div>
        </fieldset>

        <h2 id="send"><a href="#send">Send it</a></h2>
        <ol class="steps">
          <li>
            <p>On the computer that gets the folder, start listening. Here it's called <code>attic</code>.</p>
            <div class="code"><pre class="command" tabindex="0"><code>tern listen</code></pre></div>
          </li>
          <li>
            <p>On the computer that has the folder, say what to send and where to.</p>
            <div class="code"><pre class="command" tabindex="0"><code>tern send photos/ attic</code></pre></div>
            <pre class="output" tabindex="0"><samp>photos/ to attic:photos/
1,204 files, 8.1 GB
sent 8.1 GB in 1 min 52 s, all files checked</samp></pre>
          </li>
          <li>
            <p>Wait for <strong>all files checked</strong>. From then on, both copies are the same, and you can close both windows.</p>
          </li>
        </ol>
        <div class="note" role="note">
          <p><strong>You can stop at any time</strong> with <kbd>Ctrl</kbd> + <kbd>C</kbd>. Run the same command again, and Tern sends only what's missing.</p>
        </div>

        <h2 id="check"><a href="#check">See what would happen</a></h2>
        <p>Not sure? Add <code>--dry-run</code>. Tern lists every file it would send, and sends nothing.</p>
        <div class="code"><pre class="command" tabindex="0"><code>tern send photos/ attic --dry-run --skip "*.tmp" --limit 20M</code></pre></div>
        <div class="note careful" role="note">
          <p><strong>Careful with <code>--mirror</code>.</strong> It deletes every file on the other computer that you don't have here. Always try it with <code>--dry-run</code> first.</p>
        </div>

        <h2 id="options"><a href="#options">Options</a></h2>
        <dl class="options">
          <div><dt id="dry-run"><a href="#dry-run"><code>--dry-run</code></a></dt><dd>List what would be sent, and stop.</dd></div>
          <div><dt id="limit"><a href="#limit"><code>--limit SPEED</code></a></dt><dd>Send no more than this in a second, for example <code>20M</code> for 20 megabytes.</dd><dd class="default">If you leave it out: as fast as it can</dd></div>
          <div><dt id="mirror"><a href="#mirror"><code>--mirror</code></a></dt><dd>Delete files on the other computer that don't exist here.</dd><dd class="default">If you leave it out: nothing is ever deleted</dd></div>
          <div><dt id="skip"><a href="#skip"><code>--skip PATTERN</code></a></dt><dd>Leave out files whose name fits. You can write it more than once.</dd></div>
        </dl>

        <h2 id="wrong"><a href="#wrong">When it doesn't work</a></h2>
        <h3 id="no-answer"><a href="#no-answer"><code>attic doesn't answer</code></a></h3>
        <p>Nothing is listening there. Start <code>tern listen</code> on that computer. If it's running, a firewall may be in the way: open port 4870, or read <a href="#">Behind a firewall</a>.</p>
        <h3 id="no-room"><a href="#no-room"><code>not enough room on attic</code></a></h3>
        <p>Tern checks this before it sends the first file, so nothing is half done. Make room, or send to another disk: <code>tern send photos/ attic:/media/big/</code>.</p>

        <nav class="next" aria-label="Next and previous page">
          <a href="#"><span>Before this</span> Pair two computers</a>
          <a href="#"><span>After this</span> Keep two folders the same</a>
        </nav>
        <p class="checked">Every command here was tried with Tern 2.4 on 3 March 2026. <a href="#">Something wrong? Tell us</a></p>
      </article>
    </main>
  </div>

  <script>
    // Every command gets a Copy button. Without this script, the page only loses the buttons.
    for (const box of document.querySelectorAll('.code')) {
      const text = box.querySelector('code');
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'copy';
      button.textContent = 'Copy';
      button.setAttribute('aria-label', 'Copy: ' + text.textContent);
      button.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(text.textContent);
          button.textContent = 'Copied';
        } catch {
          getSelection().selectAllChildren(text);
          button.textContent = 'Selected';
        }
        setTimeout(() => { button.textContent = 'Copy'; }, 2000);
      });
      box.append(button);
    }
  </script>
</body>
</html>
```

Try this: **Phone width**, then *All pages*. Choose *Windows*. Click on a heading. Go through the page with Tab.

## Practice

**1. An error message.** Someone sees `attic: wrong key`. It means the other computer was set up again since the two were paired. Write the entry for it.

:::answer
```html
<h3 id="wrong-key"><a href="#wrong-key"><code>attic: wrong key</code></a></h3>
<p>That computer was set up again since you paired it. Pair the two once more: <code>tern pair attic</code>. If you did <strong>not</strong> set it up again, don't send anything. Another computer may be answering in its place.</p>
```

The message in its exact words, the cause in one sentence, the solution as a command. And what to do if the usual cause doesn't fit.
:::

**2. Better first words.** Rewrite this so that people find it when they skim: "If you would like Tern to use only part of your connection, for example because others are working, there's an option called `--limit`."

:::answer
"**Leave some speed for others:** `--limit 20M` sends no more than 20 megabytes a second."

What you want comes first, then the command, then what it does. The original has the only useful word at the very end.
:::

**3. On paper.** Print the page, or look at the print preview. What did the template do, and what else would help?

:::hint
Look for `@media print`. What can you do with a link on paper?
:::

:::answer
The menus, the buttons and the bird are gone, and long commands wrap, because you can't scroll paper. The addresses of links to other sites would help:

```css
@media print {
  article a[href^="http"]::after { content: " (" attr(href) ")"; }
}
```

`^=` means "begins with". Links inside the page stay as they are.
:::

## Quick reference

| You want | Write |
|---|---|
| a menu that opens without a script | `popover` and `popovertarget` |
| the same menu as a column | `display: block` in a media query |
| a column that stays | `position: sticky; top: …; align-self: start` |
| a sign that nobody copies | `::before { content: "$ " }` |
| lines that scroll in their box | `overflow-x: auto`, with `tabindex="0"` |
| to mark where a link points | `:target` |
| space above the target | `scroll-padding-top` on `html` |

## Self-check

> [!CHECK]
> - Which four kinds of pages does a manual have?
> - Why does the menu only have to be written once?
> - Why isn't the `$` in the HTML?
> - Why should an `id` never change?

**Next:** the hardest place to be beautiful is an inbox. There, CSS is twenty years old.

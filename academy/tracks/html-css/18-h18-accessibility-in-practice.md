---
title: "H18: Accessibility in practice"
group: "Part 5: Real pages"
summary: WCAG in plain words, keyboard access and visible focus, screen reader testing with VoiceOver, color and contrast, forms and errors, ARIA's first rule, and an audit routine.
decks: [web-dev]
---
## What you'll learn

- WCAG's four principles, and what level AA asks for
- Keyboard access: tab order, visible focus, no traps, skip links
- Testing with a screen reader (VoiceOver on a Mac), and reading the accessibility tree in DevTools
- Colour: contrast, and never using colour alone to carry meaning
- Accessible forms: labels, groups, hints, error messages
- ARIA: the first rule, and the few attributes you'll actually need
- Automated checks (Lighthouse, axe), and what they can't catch

Since H1, every module has had accessibility in it: alt text, labels, headings, contrast, reduced motion. This module puts it together into a routine you can run on any page, and shows how much of it a tool can check for you. (Less than you'd hope: in the project, an automated checker found 11 of the 20 problems.)

## WCAG in plain words

The **Web Content Accessibility Guidelines** (WCAG, currently version 2.2) are the standard most laws and contracts point to. They're built on four principles. Content must be:

- **Perceivable**: people can get at it with the senses they use. Text alternatives for images, captions for video, enough contrast, nothing that depends on colour alone, text that can be resized.
- **Operable**: people can use it however they control their computer. Everything works with a keyboard, focus is visible, nothing flashes, moving content can be paused, targets are big enough.
- **Understandable**: language is set, navigation is consistent, forms explain what they need and what went wrong.
- **Robust**: it works with assistive technology, because it uses HTML elements for what they're meant for, with correct names, roles and states.

Each guideline has **success criteria** at levels A, AA and AAA. **AA** is what to aim for: it's what most accessibility laws require (the European Accessibility Act, for example, which has applied to many websites since June 2025). The full text is long; the W3C's "WCAG 2 at a Glance" summary is a good place to start.

## Keyboard access

Many people don't use a mouse: people with motor disabilities who use a keyboard or switch device, screen reader users, and plenty of people who just prefer the keyboard. Test every page like this: put the mouse away, and press **Tab** from the top of the page.

- **Can you reach everything?** Every link, button and form field. Elements that aren't links, buttons or form fields can't be reached, which is why you use real elements (see ARIA below).
- **Can you see where you are?** Never remove the focus outline without a replacement: `outline: none` on `:focus` is one of the most common accessibility bugs. Style `:focus-visible` instead (H7), with at least 3:1 contrast against the background.
- **Is the order sensible?** Tab follows the HTML order. Positive `tabindex` values (`tabindex="1"`) jump the queue and make the order confusing; use only `0` (focusable in normal order) and `-1` (focusable by script, not by Tab).
- **Can you get out?** A **keyboard trap** is something you can Tab into but not out of: a badly made dialog, or an embedded widget. `dialog` opened with `showModal()` (H5) traps focus on purpose, and Escape closes it.
- **Can you skip the repeated parts?** A skip link (H6) jumps past the header to `main`.

## Screen readers and the accessibility tree

A **screen reader** reads the page aloud (or to a braille display) and lets people move around it by headings, landmarks, links and form fields. Macs come with **VoiceOver**:

- Turn it on and off with **Cmd+F5** (or hold Cmd and press Touch ID three times).
- **Ctrl+Option** (the "VO keys") plus the arrow keys moves through the page; **VO+U** opens the **rotor**, a list of headings, landmarks, links or form controls (left and right arrows switch the list). Most screen reader users find their way around a page with lists like this.
- Use Safari with VoiceOver: they're made to work together.

Windows has **Narrator** built in, and **NVDA** is free. Phones have VoiceOver (iOS) and TalkBack (Android).

What a screen reader announces comes from the **accessibility tree**: the browser's version of the page with, for each element, its **role** (button, link, heading level 2), its **name** ("Print this page"), its **state** (checked, invalid, expanded) and its **description**. You can read it in Chrome DevTools: in the Elements panel, open the **Accessibility** pane for one element, or turn on "full-page accessibility tree" there to see the whole page. In this module, we checked each page's accessibility tree in Chrome; with VoiceOver on your Mac, you'll hear the same names and roles.

## Colour and contrast

Two rules:

1. **Contrast** (H10): at least 4.5:1 for normal text and 3:1 for large text, at AA. Also 3:1 for the parts of controls you need to see (an input's border, a focus outline) and for meaningful graphics.
2. **Never colour alone.** About one man in twelve has some colour vision deficiency, most often telling red and green apart.

```html run
<style>
  .status { list-style: none; padding: 0; }
  .status li { padding: 0.25rem 0; }
  .colour-only .ok { color: #15803d; }
  .colour-only .down { color: #b91c1c; }
  .dot { display: inline-block; width: 0.75rem; height: 0.75rem; border-radius: 50%; margin-right: 0.5rem; }
  .ok .dot { background: #15803d; }
  .down .dot { background: #b91c1c; }
  p a { color: #1d4ed8; }
  .no-underline a { text-decoration: none; }
</style>
<h1>Colour alone</h1>
<p>Which service is down? (Hard to tell if you can't see red and green apart.)</p>
<ul class="status colour-only">
  <li class="ok"><span class="dot"></span>Website</li>
  <li class="down"><span class="dot"></span>Email</li>
</ul>
<p>The same, with words:</p>
<ul class="status">
  <li class="ok"><span class="dot"></span>Website: working</li>
  <li class="down"><span class="dot"></span>Email: <strong>down</strong></li>
</ul>
<p class="no-underline">A link without an underline: <a href="#">which words</a> are the link?</p>
<p>With the underline: <a href="#">these words</a> are clearly the link.</p>
```

Add words, icons or shapes, and underline links in text. An automated check of this example found **no** problems with the colour-only list or the link without an underline: they're exactly the kind of thing a person has to spot.

## Accessible forms

Most of this is from H5, and it's where real pages most often go wrong:

- Every field has a visible `<label>`. A **placeholder is not a label**: it disappears when you type, it's usually low contrast, and some tools treat it as a name anyway, so they won't warn you.
- Related radios and checkboxes go in a `fieldset` with a `legend`.
- Say which fields are required in words, not only with a red asterisk. If every field is required, say so once at the top.
- Use the right `type` (`email`, `tel`) and `autocomplete` (`name`, `email`, `new-password`), so phones show the right keyboard and browsers can fill them in.
- **Errors**: say what's wrong and how to fix it, in text next to the field; link the message to the field with `aria-describedby`; set `aria-invalid="true"` on the field; and don't rely on a red border alone.

```html run
<style>
  label { display: block; font-weight: 600; }
  .hint { color: #4b5563; margin: 0.25rem 0; }
  .error { color: #b91c1c; margin: 0.25rem 0 0; }
  input { font: inherit; padding: 0.4rem; border: 2px solid #6b7280; }
  input[aria-invalid="true"] { border-color: #b91c1c; }
</style>
<label for="password">Password</label>
<p class="hint" id="password-hint">At least 15 characters. A short sentence works well.</p>
<input type="password" id="password" autocomplete="new-password" minlength="15" required
       aria-describedby="password-hint password-error" aria-invalid="true" value="hunter2">
<p class="error" id="password-error"><span aria-hidden="true">⚠</span> Error: your password is 7 characters; it needs at least 15.</p>
```

Chrome's accessibility tree gives this field the name "Password", the states *invalid* and *required*, and the description "At least 15 characters. A short sentence works well. Error: your password is 7 characters; it needs at least 15." `aria-describedby` can list several ids, read in order. The ⚠ is hidden from the accessibility tree with `aria-hidden="true"`, because the word "Error" says the same thing.

## ARIA

**ARIA** (Accessible Rich Internet Applications) is a set of attributes that set roles, names and states in the accessibility tree. The **first rule of ARIA**: if there's a native HTML element that does what you need, use it instead.

```html run
<div class="fake" onclick="log('div clicked')">Save (a div)</div>
<button type="button" onclick="log('button clicked')">Save (a button)</button>
<p id="out">Press Tab, then Enter or Space.</p>
<style>
  .fake { display: inline-block; padding: 0.4rem 0.8rem; background: #e2e8f0; cursor: pointer; }
</style>
<script>
  function log(text) { document.getElementById("out").textContent = text; }
</script>
```

In Chrome, the first Tab went straight to the real button, skipping the `div`; Enter ran the button's click; and only the mouse could use the `div`. In the accessibility tree, the button is `button "Save (a button)"`, and the `div` is just text: a screen reader user wouldn't know it does anything. Making a `div` act like a button takes `role="button"`, `tabindex="0"`, and code for both Enter and Space. A `<button>` does all of that already.

The ARIA you'll actually use:

| Attribute | What it's for |
|---|---|
| `aria-label` | A name for something with no visible text, such as an icon button |
| `aria-labelledby` | Use another element's text as the name (a section named by its heading) |
| `aria-describedby` | Extra description: hints and error messages |
| `aria-invalid`, `aria-expanded`, `aria-current`, `aria-pressed` | States that change |
| `aria-hidden="true"` | Hide decoration (an icon beside text) from the tree. Never on anything focusable. |
| `role="status"` (or `aria-live="polite"`) | Announce changes, such as "Saved", without moving focus |

```html run
<button type="button" onclick="save()">Save draft</button>
<p role="status" id="status"></p>
<script>
  function save() {
    // A status region is announced by screen readers when its text changes, without moving focus.
    document.getElementById("status").textContent = "Draft saved at " + new Date().toLocaleTimeString("en-GB");
  }
</script>
```

After a click, Chrome's tree showed `status: Draft saved at ...`. A screen reader announces the new text when it changes, while focus stays on the button.

Wrong ARIA is worse than none. `aria-hidden="true"` on a link hides it from screen readers but leaves it reachable by Tab, so people land on something that announces nothing.

## Automated checks, and what they miss

Run a checker on every page:

- **Lighthouse**, in Chrome DevTools: an Accessibility score and list.
- **axe DevTools**, a free browser extension built on the open-source **axe-core** engine, which Lighthouse also uses.

They find missing alt text, missing labels, low contrast, missing `lang`, skipped heading levels and broken ARIA quickly and reliably. They can't tell whether alt text is *right*, whether the focus order makes sense, whether a link's text says where it goes, or whether something depends on colour. A clean score is where checking starts, not where it ends.

A routine for any page:

1. Automated check (axe or Lighthouse). Fix everything.
2. Keyboard only, from the top: reach everything, see focus, sensible order, no traps.
3. Zoom to 200%, and narrow to 320px (H14).
4. Screen reader: headings list, landmarks list, form controls list, then read one form from top to bottom.
5. Turn on reduced motion and dark mode; check nothing breaks.

## Practice

**1. Name the button.** A search form ends with `<button><svg ...></svg></button>`, showing a magnifying glass. What does a screen reader announce, and how do you fix it?

:::answer
Just "button": it has no name. Add `aria-label="Search"` to the button (and `aria-hidden="true"` on the `svg`), or put visually hidden text inside it.
:::

**2. Hint and error.** Write a password field with a hint and an error message that screen readers read with it. *(The example in "Accessible forms" above is the solution: try writing it before you look.)*

:::hint
`aria-describedby` takes a space-separated list of ids.
:::

**3. A clean score.** axe reports no problems on your page. Is it accessible?

:::answer
Not necessarily. Automated tools catch a fraction of problems. In this module's project, axe found 11 of 20; the rest (focus removed, wrong alt text, "click here", a fake button, a moving banner, colour-only errors, missing table headers) needed a person with a keyboard and a screen reader.
:::

## Project: Accessibility audit

> [!PROJECT]
> Below is the starter page for a community garden. It has **twenty** accessibility problems. In `~/CodingLab/html-css/h18/`:
> 1. Save it as `broken.html`, and run axe DevTools or Lighthouse on it. Write down what it finds.
> 2. Test it with the keyboard only, and with VoiceOver (the rotor's headings, landmarks and form controls lists). Write down what else you find.
> 3. Make `index.html`: the same page with every problem fixed. It must pass the automated check with no problems, work fully from the keyboard with visible focus, and make sense in VoiceOver.
> 4. Write `AUDIT.md`: each problem, which WCAG principle it breaks, how you found it (tool, keyboard or screen reader), and your fix.

```html
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; color: #222; }
    .top { background: #1d4ed8; padding: 1rem; display: flex; align-items: center; gap: 1rem; }
    .top a { color: #93c5fd; }
    .wrap { max-width: 40rem; margin: 0 auto; padding: 1rem; }
    .small { color: #aaa; font-size: 0.8rem; }
    *:focus { outline: none; }
    .btn { display: inline-block; background: #16a34a; color: white; padding: 0.5rem 1rem; cursor: pointer; }
    .req { color: red; }
    .error { color: red; }
    input.bad { border: 2px solid red; }
    .ticker { white-space: nowrap; animation: slide 6s linear infinite; }
    @keyframes slide { from { transform: translateX(100%); } to { transform: translateX(-100%); } }
    .icon-btn { background: none; border: 0; }
  </style>
</head>
<body>
  <div class="top">
    <img src="logo.svg">
    <a href="index.html">Home</a>
    <a href="plots.html">Plots</a>
    <button class="icon-btn" onclick="print()"><svg width="20" height="20" viewBox="0 0 20 20"><path d="M5 8V3h10v5M5 14H3V8h14v6h-2M6 12h8v5H6z" fill="none" stroke="white" stroke-width="1.5"/></svg></button>
  </div>
  <div class="ticker">New plots open on 1 March! Sign up now! New plots open on 1 March!</div>
  <div class="wrap">
    <h1>Riverside Community Garden</h1>
    <img src="garden.jpg" alt="image">
    <h4>Join the garden</h4>
    <p class="small">Plots are shared between two households and cost £20 a year.</p>
    <p>To read the rules, <a href="rules.pdf" target="_blank">click here</a>.</p>
    <table>
      <tr><td>Plot size</td><td>Yearly fee</td></tr>
      <tr><td>Half plot</td><td>£20</td></tr>
      <tr><td>Full plot</td><td>£35</td></tr>
    </table>
    <form>
      <p>Name <span class="req">*</span></p>
      <input type="text" placeholder="Your name" tabindex="1">
      <p>Email <span class="req">*</span></p>
      <input type="text" id="email" placeholder="you@example.com" class="bad">
      <p class="error">Not valid</p>
      <p>Plot size</p>
      <input type="radio" name="size" id="half"> Half
      <input type="radio" name="size" id="half"> Full
      <p><input type="checkbox" id="terms"> I agree to the rules</p>
      <div class="btn" onclick="this.closest('form').requestSubmit()">Sign up</div>
    </form>
    <p aria-hidden="true"><a href="help.html">Need help?</a></p>
  </div>
</body>
</html>
```

:::hint
Look for: the `html` and `head`; every image; every colour pair; landmarks and heading levels; every interactive element (is it a real one, can you reach it, can you see it focused?); every form field's label and error; the table; link text; and anything that moves.
:::

:::solution Project solution
The twenty problems, and what found them. We ran axe-core 4.14.1 in Chrome (the WCAG 2.2 A and AA rules plus best practices), walked the page with Tab, and read Chrome's accessibility tree.

| # | Problem | Principle | Found by | Fix |
|---|---|---|---|---|
| 1 | No `lang` on `html` | Understandable | axe | `lang="en"` |
| 2 | No `title` | Operable | axe | "Join the garden: Riverside Community Garden" |
| 3 | Zoom turned off in the viewport tag | Perceivable | axe | `width=device-width, initial-scale=1` only |
| 4 | Logo image with no `alt` | Perceivable | axe | Logo and name in one link home, with `alt=""` on the image (the link's text names it) |
| 5 | Print button with no name (an icon only) | Robust | axe | `aria-label="Print this page"`, `aria-hidden` on the icon |
| 6 | Low contrast: header links, grey text, red error, white on green | Perceivable | axe (5 elements) | Darker colours; all pass AA |
| 7 | No landmarks: no `header`, `nav` or `main` | Robust | axe | `header`, `nav aria-label="Main"`, `main`, and a skip link |
| 8 | Heading jumps from h1 to h4 | Perceivable | axe | h1, then h2s |
| 9 | `tabindex="1"` on the name field | Operable | axe | Removed |
| 10 | Radios and checkbox with no labels | Perceivable | axe | Each wrapped in a `label` |
| 11 | A link inside `aria-hidden="true"` | Robust | axe | `aria-hidden` removed; link text says where it goes |
| 12 | `outline: none` on every focused element | Operable | keyboard | `:focus-visible` outline, yellow on the dark header |
| 13 | A scrolling banner that can't be paused | Operable | a person | A still notice (WCAG 2.2.2) |
| 14 | `alt="image"` on the garden photo | Perceivable | a person | Describes the photo |
| 15 | "click here", opening a new tab without warning | Operable | a person | "Read the garden rules (PDF, 2 pages)", same tab |
| 16 | A table with no headers | Perceivable | a person (tree: every cell a plain cell) | `th` with `scope`, and a caption |
| 17 | Name and email labelled only by placeholders | Perceivable | a person: axe accepted the placeholders as names | Visible `label`s |
| 18 | Required shown only by a red asterisk; email error by colour only, not linked, on a `type="text"` field | Understandable | a person | "All fields are required", `type="email"`, `autocomplete`, `aria-invalid`, error text linked with `aria-describedby` |
| 19 | Radios not grouped, and two with the same `id` | Perceivable | a person (tree: two unnamed radios) | `fieldset` and `legend`; ids removed |
| 20 | A `div` used as the Sign up button | Operable | keyboard (Tab never reached it) | `<button type="submit">` |

axe found 11 of the 20 (12 of its rules failed, on 28 elements); the keyboard run and the accessibility tree found the rest. In the tree, the broken form was `textbox "Your name"`, `textbox "you@example.com"`, two unnamed radios, a bare checkbox, and the text "Sign up".

The fixed page:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the garden: Riverside Community Garden</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; color: #222; line-height: 1.5; }
    .top { background: #1e3a8a; padding: 0.5rem 1rem; display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; }
    .top a, .top button { color: #ffffff; }
    .top ul { display: flex; gap: 1rem; margin: 0; padding: 0; list-style: none; }
    .top nav a { display: inline-block; padding: 0.5rem 0.25rem; }
    .logo { display: flex; align-items: center; gap: 0.5rem; font-weight: 700; }
    .wrap { max-width: 40rem; margin: 0 auto; padding: 1rem; }
    .small { color: #4b5563; font-size: 0.9rem; }
    :focus-visible { outline: 3px solid #1e3a8a; outline-offset: 2px; }
    .top :focus-visible { outline-color: #fde047; }
    .notice { flex-basis: 100%; background: #fef9c3; color: #222; padding: 0.25rem 0.75rem; margin: 0; border-radius: 0.25rem; }
    .skip { position: absolute; left: -9999px; }
    .skip:focus { left: 1rem; top: 1rem; z-index: 1; padding: 0.5rem 1rem; background: #fde047; color: #000; }
    .icon-btn { background: none; border: 0; padding: 0.5rem; margin-left: auto; cursor: pointer; }
    .visually-hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    table { border-collapse: collapse; margin-block: 1rem; }
    th, td { padding: 0.25rem 0.75rem; border-bottom: 1px solid #d1d5db; text-align: left; }
    .field { margin-block: 1rem; }
    .field label, legend { display: block; font-weight: 600; }
    input[type="text"], input[type="email"] { font: inherit; padding: 0.4rem; border: 2px solid #6b7280; border-radius: 0.25rem; width: min(100%, 22rem); }
    input[aria-invalid="true"] { border-color: #b91c1c; }
    .error { color: #b91c1c; margin: 0.25rem 0 0; }
    fieldset { border: 0; padding: 0; margin-block: 1rem; }
    .button { font: inherit; background: #15803d; color: white; border: 0; border-radius: 0.25rem; padding: 0.5rem 1rem; cursor: pointer; }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="top">
    <a class="logo" href="index.html"><img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%2740%27%20height%3D%2740%27%20viewBox%3D%270%200%2040%2040%27%3E%3Ccircle%20cx%3D%2720%27%20cy%3D%2720%27%20r%3D%2719%27%20fill%3D%27%23dcfce7%27/%3E%3Cpath%20d%3D%27M20%2032V16M20%2022c-6%200-9-4-9-9%206%200%209%204%209%209zm0-4c5%200%208-3%208-8-5%200-8%203-8%208z%27%20fill%3D%27%23166534%27%20stroke%3D%27%23166534%27/%3E%3C/svg%3E" alt="" width="40" height="40"> Riverside Community Garden</a>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html">Home</a></li>
        <li><a href="plots.html" aria-current="page">Plots</a></li>
      </ul>
    </nav>
    <button class="icon-btn" onclick="print()" aria-label="Print this page"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 8V3h10v5M5 14H3V8h14v6h-2M6 12h8v5H6z" fill="none" stroke="currentColor" stroke-width="1.5"/></svg></button>
    <p class="notice">New plots open on 1 March.</p>
  </header>
  <main id="main" class="wrap" tabindex="-1">
    <h1>Join the garden</h1>
    <img src="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%27400%27%20height%3D%27200%27%20viewBox%3D%270%200%20400%20200%27%3E%3Crect%20width%3D%27400%27%20height%3D%27200%27%20fill%3D%27%230ea5e9%27/%3E%3Crect%20y%3D%27130%27%20width%3D%27400%27%20height%3D%2770%27%20fill%3D%27%23a16207%27/%3E%3Ccircle%20cx%3D%27320%27%20cy%3D%2755%27%20r%3D%2728%27%20fill%3D%27%23fde047%27/%3E%3Cpath%20d%3D%27M40%20130%20L120%2060%20L200%20130%20Z%27%20fill%3D%27%23166534%27/%3E%3Cpath%20d%3D%27M150%20130%20L240%2040%20L330%20130%20Z%27%20fill%3D%27%2315803d%27/%3E%3C/svg%3E" alt="Raised beds of vegetables beside the river path" width="400" height="200">
    <h2>Plots and fees</h2>
    <p class="small">Plots are shared between two households.</p>
    <table>
      <caption class="visually-hidden">Plot sizes and yearly fees</caption>
      <thead><tr><th scope="col">Plot size</th><th scope="col">Yearly fee</th></tr></thead>
      <tbody>
        <tr><th scope="row">Half plot</th><td>£20</td></tr>
        <tr><th scope="row">Full plot</th><td>£35</td></tr>
      </tbody>
    </table>
    <p><a href="rules.pdf">Read the garden rules (PDF, 2 pages)</a></p>

    <h2>Sign up</h2>
    <form>
      <p class="small">All fields are required.</p>
      <div class="field">
        <label for="name">Name</label>
        <input type="text" id="name" name="name" autocomplete="name" required>
      </div>
      <div class="field">
        <label for="email">Email</label>
        <input type="email" id="email" name="email" autocomplete="email" required
               value="sam@" aria-invalid="true" aria-describedby="email-error">
        <p class="error" id="email-error"><span aria-hidden="true">⚠</span> Error: enter an email address like name@example.com</p>
      </div>
      <fieldset>
        <legend>Plot size</legend>
        <label><input type="radio" name="size" value="half" required> Half plot (£20)</label>
        <label><input type="radio" name="size" value="full"> Full plot (£35)</label>
      </fieldset>
      <div class="field">
        <label><input type="checkbox" name="terms" required> I agree to the garden rules</label>
      </div>
      <button class="button" type="submit">Sign up</button>
    </form>
    <p><a href="help.html">Need help? Contact the garden team</a></p>
  </main>
</body>
</html>
```

Checked: axe found no problems; Tab reaches 12 stops in order (the skip link first, which appears when focused and moves focus to `main`), each with a visible outline; and the accessibility tree has a banner, a navigation named "Main", a main area, headings at levels 1 and 2, a table with column and row headers, and every field named, with the email field *invalid* and described by its error.
:::

> [!CHALLENGE]
> Run the same routine on a site you use every day. Find three problems an automated check wouldn't catch, and write each up as you would for a bug report: what you did, what happened, what should have happened, and which WCAG success criterion it fails.

## Quick reference

| Check | How |
|---|---|
| Automated | axe DevTools or Lighthouse |
| Keyboard | Tab, Shift+Tab, Enter, Space, Escape, arrow keys |
| Focus visible | `:focus-visible { outline: 3px solid ...; }`; never `outline: none` alone |
| Screen reader (Mac) | Cmd+F5; VO (Ctrl+Option) + U for the rotor |
| What it will announce | DevTools, Elements, Accessibility pane |
| Name an icon button | `aria-label="Print this page"` |
| Hint or error for a field | `aria-describedby="id1 id2"` and `aria-invalid="true"` |
| Announce a change | `role="status"` |
| Hide decoration | `aria-hidden="true"` (never on anything focusable) |
| First rule of ARIA | Use the native element |

## Self-check

**1.** What are WCAG's four principles?

:::answer
Perceivable, operable, understandable and robust.
:::

**2.** Why is `outline: none` on `:focus` a problem?

:::answer
Keyboard users can no longer see where they are on the page. Style `:focus-visible` with a clear outline instead.
:::

**3.** What's the first rule of ARIA?

:::answer
If a native HTML element does what you need (a button, a link, a checkbox), use it, rather than adding roles and behaviour to a `div`.
:::

**4.** How do you link an error message to its field so screen readers read it?

:::answer
Give the message an id and add `aria-describedby="that-id"` to the field, with `aria-invalid="true"` while it's wrong.
:::

**5.** Name two problems an automated checker can't find.

:::answer
Any two of: wrong or unhelpful alt text, a confusing focus order, link text like "click here", meaning carried by colour alone, a `div` used as a button, moving content that can't be paused, placeholder-only labels.
:::

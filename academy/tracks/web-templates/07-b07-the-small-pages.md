---
title: "B7: The small pages: sign in, not found, done"
group: "Part 2: Pages people need"
summary: "Four pages with one thing on each: a sign-in form, the same form after a mistake, a page that doesn't exist and a confirmation. One frame for all of them, and a departure board drawn with two gradients."
---
## What you'll build

Lantern Line runs night trains. Its site has a beautiful start page (you'd build it as in [B1](/tracks/web-templates/b01-space-and-a-small-business)). But people also meet these pages, and usually when they're in a hurry or something has gone wrong:

1. sign in
2. sign in, after a wrong password
3. a page that doesn't exist
4. "your booking is done"

You'll build one frame for all four, with a departure board that says something different each time.

## What you'll learn

- A frame for pages with one job
- A sign-in form that password managers and phones understand
- Error messages that help
- Text that fits its box exactly, with container units
- What belongs on a 404 page and on a "done" page

## One page, one thing

```css
/* One page, one thing: the board on one side, what to do on the other */
.page { display: grid; grid-template: auto 1fr / minmax(0, 1fr); min-height: 100vh; min-height: 100svh; }
.station { container-type: inline-size; display: grid; align-content: space-between; gap: 2rem; padding: 1.5rem 1.25rem 2rem; background: var(--night); color: #f5f1ff; }
.station a { color: inherit; font-weight: 700; text-decoration: none; }
.station :focus-visible { outline-color: var(--lantern); }
.do { display: grid; align-content: center; justify-items: center; padding: 2.5rem 1.25rem; }
.do > div { display: grid; gap: 1.25rem; width: min(100%, 24rem); }
```

There are two areas. On a phone, the board is above and the job below. From 56rem on, they stand side by side. The part with the job is never wider than 24rem, because a form with fields as wide as the window looks lost.

There's no menu. Someone who's signing in wants to sign in. The name in the corner leads home, and that's enough.

The heights are written twice: `min-height: 100vh; min-height: 100svh`. A browser that doesn't know `svh` ignores the second one and keeps the first. That's how you can use new values in CSS safely.

## The board

```css
/* The board: one line of text. The flaps are drawn behind the letters */
.board { display: grid; gap: 0.375rem; font: 600 min(3rem, 100cqi / 13)/1 ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace; }
.board span {
  --cell: 1.5ch;
  justify-self: start;
  max-width: 100%;
  padding: 0.35em 0 0.35em 0.25ch;
  overflow: clip;
  letter-spacing: 0.5ch;
  white-space: pre;
  text-transform: uppercase;
  color: var(--lantern);
  background:
    linear-gradient(transparent calc(50% - 1px), var(--night) 0 calc(50% + 1px), transparent 0),
    repeating-linear-gradient(90deg, var(--flap) 0 calc(var(--cell) - 3px), transparent 0 var(--cell));
}
```

Each line is **plain text**. No element for each letter, no picture. How does it work?

- In a monospace font, every character is exactly `1ch` wide. With a letter spacing of `0.5ch`, one place takes `1.5ch`.
- The second gradient repeats every `1.5ch`: a dark flap, and a gap of three pixels.
- The first gradient draws the thin line across the middle, where a real flap folds.
- `white-space: pre` keeps the spaces between the city and the time.

### Text that fits its box

`font-size: min(3rem, 100cqi / 13)` in the `font` line makes the text as large as it can be, and never too large. `cqi` is a hundredth of the width of the **container**, here the dark area. A line has 14 places, and each is about 0.9 times the font size wide, which makes nearly 13. So `100cqi / 13` is the size at which the longest line just fits. (Inside `min()` you can calculate without writing `calc()`.)

You need the container for that: `container-type: inline-size` on `.station`.

The board has `aria-hidden="true"`. It repeats what the page says anyway, or it's decoration, and a screen reader would spell it out.

## A sign-in form that helps

```html
<form method="post" action="/sign-in">
  <div class="field">
    <label for="email">Email address</label>
    <input id="email" name="email" type="email" autocomplete="username" required>
  </div>
  <div class="field">
    <label for="password">Password</label>
    <input id="password" name="password" type="password" autocomplete="current-password" required>
  </div>
  <button class="button">Sign in</button>
</form>
```

Small things decide whether this is easy:

| Detail | What it does |
|---|---|
| a `label` above each field | stays visible while you type. A placeholder doesn't |
| `type="email"` | a phone shows a keyboard with @ |
| `autocomplete="username"` and `"current-password"` | password managers fill in the right account |
| `name` | without it, nothing is sent |
| a font size of at least 16 px | iPhones zoom in when a field has smaller text |
| pasting is allowed | never block it. It keeps people from using password managers |

For a new account, the second value is `new-password`. Then the password manager offers a strong one.

### After a mistake

The server sends the same page back with four changes:

```html
<div class="field">
  <label for="email">Email address</label>
  <input id="email" name="email" type="email" autocomplete="username" required value="noor@mail.example">
</div>
<div class="field">
  <label for="password">Password</label>
  <input id="password" name="password" type="password" autocomplete="current-password" required aria-invalid="true" aria-describedby="wrong">
  <p class="wrong" id="wrong">That email address and password don't belong together. Check both, or choose a new password.</p>
</div>
```

- **The email address is still there.** Only the password has to be typed again.
- **The message says what to do next**, in normal words and next to the field.
- `aria-invalid` and `aria-describedby` connect the message with the field. A screen reader reads both together.
- **The title of the page changes**: "Not signed in". That's the first thing a screen reader says after loading.

The message doesn't say *which* of the two was wrong. "There's no account with this address" would tell an attacker which addresses are worth trying. The same goes for "Forgot your password?": always answer "If there's an account, we've sent you an email."

```css
.field [aria-invalid="true"] { border: 2px solid var(--wrong); }
.wrong { color: var(--wrong); font-weight: 600; font-size: 0.9375rem; }
```

The border gets thicker, too, not only red.

## The sign-in page

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sign in: Lantern Line</title>
  <style>
    :root {
      color-scheme: light dark;
      --page:      light-dark(#f7f5fa, #191624);
      --text:      light-dark(#241f36, #efecf6);
      --quiet:     light-dark(#5f5877, #b3acc9);
      --line:      light-dark(#8a83a0, #7a7394);
      --field:     light-dark(#ffffff, #221e31);
      --accent:    light-dark(#5b2a86, #d3b0f7);
      --on-accent: light-dark(#ffffff, #241238);
      --wrong:     light-dark(#b3261e, #ffa99f);
      --night:     #1f1836;
      --flap:      #0f0b1c;
      --lantern:   #ffd98a;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.55 "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; overflow-wrap: anywhere; }
    h1 { font-size: clamp(1.875rem, 1.6rem + 1.2vw, 2.5rem); line-height: 1.1; letter-spacing: -0.02em; text-wrap: balance; }
    a { color: var(--accent); text-underline-offset: 0.2em; }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
    .quiet { color: var(--quiet); }

    /* One page, one thing: the board on one side, what to do on the other */
    .page { display: grid; grid-template: auto 1fr / minmax(0, 1fr); min-height: 100vh; min-height: 100svh; }
    .station { container-type: inline-size; display: grid; align-content: space-between; gap: 2rem; padding: 1.5rem 1.25rem 2rem; background: var(--night); color: #f5f1ff; }
    .station a { color: inherit; font-weight: 700; text-decoration: none; }
    .station :focus-visible { outline-color: var(--lantern); }
    .do { display: grid; align-content: center; justify-items: center; padding: 2.5rem 1.25rem; }
    .do > div { display: grid; gap: 1.25rem; width: min(100%, 24rem); }
    @media (width >= 56rem) {
      .page { grid-template: 1fr / 1fr 1fr; }
      .station { padding: 2rem 2.5rem 3rem; }
    }

    /* The board: one line of text. The flaps are drawn behind the letters */
    .board { display: grid; gap: 0.375rem; font: 600 min(3rem, 100cqi / 13)/1 ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace; }
    .board span {
      --cell: 1.5ch;
      justify-self: start;
      max-width: 100%;
      padding: 0.35em 0 0.35em 0.25ch;
      overflow: clip;
      letter-spacing: 0.5ch;
      white-space: pre;
      text-transform: uppercase;
      color: var(--lantern);
      background:
        linear-gradient(transparent calc(50% - 1px), var(--night) 0 calc(50% + 1px), transparent 0),
        repeating-linear-gradient(90deg, var(--flap) 0 calc(var(--cell) - 3px), transparent 0 var(--cell));
    }

    .field { display: grid; gap: 0.375rem; }
    .field label { font-weight: 650; }
    .field input { width: 100%; padding: 0.75rem 0.875rem; border: 1px solid var(--line); border-radius: 0.375rem; background: var(--field); color: var(--text); font: inherit; }
    .field [aria-invalid="true"] { border: 2px solid var(--wrong); }
    .wrong { color: var(--wrong); font-weight: 600; font-size: 0.9375rem; }
    .button { display: block; width: 100%; padding: 0.875rem 1.25rem; border: 0; border-radius: 0.375rem; background: var(--accent); color: var(--on-accent); font: inherit; font-weight: 700; text-align: center; text-decoration: none; cursor: pointer; }
    .button:hover { background: color-mix(in oklab, var(--accent), var(--text) 25%); }
    form { display: grid; gap: 1.25rem; }
    .links { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem 1.5rem; }
  </style>
</head>
<body>
  <div class="page">
    <header class="station">
      <p><a href="/">Lantern Line</a></p>
      <p class="board" aria-hidden="true">
        <span>Lisbon   21:40</span>
        <span>Kraków   22:05</span>
        <span>Tromsø   23:15</span>
      </p>
    </header>
    <main class="do">
      <div>
        <h1>Sign in</h1>
        <p class="quiet">Your tickets and your bed for the night are in here.</p>
        <form method="post" action="/sign-in">
          <div class="field">
            <label for="email">Email address</label>
            <input id="email" name="email" type="email" autocomplete="username" required>
          </div>
          <div class="field">
            <label for="password">Password</label>
            <input id="password" name="password" type="password" autocomplete="current-password" required>
          </div>
          <button class="button">Sign in</button>
        </form>
        <p class="links"><a href="/reset">Forgot your password?</a> <a href="/join">New here? Make an account</a></p>
      </div>
    </main>
  </div>
</body>
</html>
```

## The page that doesn't exist

People get here through an old link or a typing mistake. They think they broke something. So:

- Say what happened, in words. "404" alone means nothing to most people.
- Say what's **not** broken. "Your bookings are safe."
- Give them the one place where they probably wanted to go, and a way to a human.
- Then you may be funny, once. "Platform 404, no trains" is on the board, not in the way.

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page not found: Lantern Line</title>
  <style>
    :root {
      color-scheme: light dark;
      --page:      light-dark(#f7f5fa, #191624);
      --text:      light-dark(#241f36, #efecf6);
      --quiet:     light-dark(#5f5877, #b3acc9);
      --line:      light-dark(#8a83a0, #7a7394);
      --field:     light-dark(#ffffff, #221e31);
      --accent:    light-dark(#5b2a86, #d3b0f7);
      --on-accent: light-dark(#ffffff, #241238);
      --wrong:     light-dark(#b3261e, #ffa99f);
      --night:     #1f1836;
      --flap:      #0f0b1c;
      --lantern:   #ffd98a;
    }

    *, *::before, *::after { box-sizing: border-box; }
    * { margin: 0; }
    body { background: var(--page); color: var(--text); font: 1.0625rem/1.55 "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; overflow-wrap: anywhere; }
    h1 { font-size: clamp(1.875rem, 1.6rem + 1.2vw, 2.5rem); line-height: 1.1; letter-spacing: -0.02em; text-wrap: balance; }
    a { color: var(--accent); text-underline-offset: 0.2em; }
    :focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
    .quiet { color: var(--quiet); }

    /* One page, one thing: the board on one side, what to do on the other */
    .page { display: grid; grid-template: auto 1fr / minmax(0, 1fr); min-height: 100vh; min-height: 100svh; }
    .station { container-type: inline-size; display: grid; align-content: space-between; gap: 2rem; padding: 1.5rem 1.25rem 2rem; background: var(--night); color: #f5f1ff; }
    .station a { color: inherit; font-weight: 700; text-decoration: none; }
    .station :focus-visible { outline-color: var(--lantern); }
    .do { display: grid; align-content: center; justify-items: center; padding: 2.5rem 1.25rem; }
    .do > div { display: grid; gap: 1.25rem; width: min(100%, 24rem); }
    @media (width >= 56rem) {
      .page { grid-template: 1fr / 1fr 1fr; }
      .station { padding: 2rem 2.5rem 3rem; }
    }

    /* The board: one line of text. The flaps are drawn behind the letters */
    .board { display: grid; gap: 0.375rem; font: 600 min(3rem, 100cqi / 13)/1 ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace; }
    .board span {
      --cell: 1.5ch;
      justify-self: start;
      max-width: 100%;
      padding: 0.35em 0 0.35em 0.25ch;
      overflow: clip;
      letter-spacing: 0.5ch;
      white-space: pre;
      text-transform: uppercase;
      color: var(--lantern);
      background:
        linear-gradient(transparent calc(50% - 1px), var(--night) 0 calc(50% + 1px), transparent 0),
        repeating-linear-gradient(90deg, var(--flap) 0 calc(var(--cell) - 3px), transparent 0 var(--cell));
    }

    .field { display: grid; gap: 0.375rem; }
    .field label { font-weight: 650; }
    .field input { width: 100%; padding: 0.75rem 0.875rem; border: 1px solid var(--line); border-radius: 0.375rem; background: var(--field); color: var(--text); font: inherit; }
    .field [aria-invalid="true"] { border: 2px solid var(--wrong); }
    .wrong { color: var(--wrong); font-weight: 600; font-size: 0.9375rem; }
    .button { display: block; width: 100%; padding: 0.875rem 1.25rem; border: 0; border-radius: 0.375rem; background: var(--accent); color: var(--on-accent); font: inherit; font-weight: 700; text-align: center; text-decoration: none; cursor: pointer; }
    .button:hover { background: color-mix(in oklab, var(--accent), var(--text) 25%); }
    form { display: grid; gap: 1.25rem; }
    .links { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem 1.5rem; }
  </style>
</head>
<body>
  <div class="page">
    <header class="station">
      <p><a href="/">Lantern Line</a></p>
      <p class="board" aria-hidden="true">
        <span>Platform  404</span>
        <span>no trains</span>
      </p>
    </header>
    <main class="do">
      <div>
        <h1>There's no platform here</h1>
        <p class="quiet">The page you asked for doesn't exist, or it has moved. Your bookings are safe.</p>
        <a class="button" href="/timetable">Look at the timetable</a>
        <p class="links"><a href="/">Start page</a> <a href="/help">Ask us for help</a></p>
      </div>
    </main>
  </div>
</body>
</html>
```

> [!PITFALL]
> The server must send the **status code** 404 together with this page. If it sends 200, search engines think it's a real page and list it. On GitHub Pages, a file called `404.html` in the top folder is enough. Use addresses that begin with `/` in it, because the page can appear at any depth.

## "Done" is a page, too

After the booking, people have three questions: Did it work? What exactly did I buy? What happens now?

```html
<h1>You're going to Kraków</h1>
<p>Friday 18 June, 22:05, from platform 7. You have bed 24 in coach 3, at the window.</p>
<p class="quiet">Your ticket is on its way to noor@mail.example. If it isn't there in ten minutes, look in the spam folder.</p>
<a class="button" href="/ticket">Show my ticket</a>
<p class="links"><a href="/calendar">Add it to my calendar</a> <a href="/change">Change or cancel</a></p>
```

The title is the answer: "You're going to Kraków", not "Success". Then the facts, so a mistake is noticed now and not on the platform. Then what comes next, and what to do if it doesn't.

## Practice

**1. We're closed for an hour.** The site is being repaired. Write the board and the text.

:::answer
```html
<span>All trains</span>
<span>delayed</span>
…
<h1>We're back at 14:00</h1>
<p>The booking system is getting new parts. Trains are running, and your ticket is valid as it is.</p>
<a class="button" href="tel:+441632960177">Call us about a journey today</a>
```

A time, what still works, and a way out for those who can't wait. The server should send the status code 503 with it, so that search engines come back later.
:::

**2. Show the password.** Typing a long password blindly on a phone is hard. Add a button that shows it. This needs JavaScript, and only a little.

:::hint
Changing the `type` of the field from `password` to `text` is all it takes. What must the button be called when it's on?
:::

:::answer
```html
<button type="button" class="show" aria-pressed="false" hidden>Show password</button>
<script>
  const show = document.querySelector('.show');
  const field = document.querySelector('#password');
  show.hidden = false;
  show.addEventListener('click', () => {
    const on = field.type === 'password';
    field.type = on ? 'text' : 'password';
    show.setAttribute('aria-pressed', String(on));
  });
</script>
```

`type="button"` keeps it from sending the form. The name stays the same, and `aria-pressed` says whether it's on. The button is `hidden` in the HTML, and the script shows it. So people without JavaScript never see a button that does nothing.
:::

**3. A board of your own.** Put your own city on the board. Then try one with 17 letters. What do you have to change?

:::answer
The number in `100cqi / 13`. Each place takes about 0.9 of the font size, so a line of 17 letters needs `100cqi / 15.5`. A line that's too long is cut off at the edge by `overflow: clip`, which looks bad but doesn't break the page. If your lines come from data, take the length of the longest one.
:::

## Quick reference

| Page | The title says | Always there |
|---|---|---|
| sign in | what you do | forgotten password, new account |
| after a mistake | that it didn't work | what was typed, the next step |
| not found | what happened | what's safe, one good link, help |
| done | what you have now | the facts, what comes next, how to undo it |
| closed | when you're back | what still works |

## Self-check

> [!CHECK]
> - Why is `min-height` written twice?
> - What does `autocomplete="current-password"` change for a person?
> - Why doesn't the message say whether the address or the password was wrong?
> - How can text be exactly as wide as its box?

**Next:** you now have eight templates. The last part makes a system out of them: documentation, an email, one kit for all, and a complete site.

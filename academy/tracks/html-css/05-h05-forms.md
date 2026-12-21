---
title: "H5: Forms and inputs"
group: "Part 1: HTML foundations"
summary: form, action and method, label, the input types, select, textarea, checkboxes and radios with fieldset and legend, buttons, built-in validation, and autocomplete.
decks: [web-dev]
---
## What you'll learn

- How a form submits: `action`, `method` (GET vs POST), and the `name` of every field (it's what ASP.NET binds in A3)
- `label` with `for`, and why every field needs one
- The input types: `text`, `email`, `password`, `number`, `tel`, `url`, `date`, `range`, `color`, `file`, `search`
- `select` and `option`, `optgroup`, `datalist`, and `textarea`
- Checkboxes and radio groups inside a `fieldset` with a `legend`
- `button` types: `submit`, `reset` and `button`
- Built-in validation: `required`, `min`, `max`, `minlength`, `pattern`, and the `:invalid` hook for CSS
- `autocomplete`, `inputmode`, and helping password managers
- Help text and error messages connected with `aria-describedby`

## How a form works

A form collects values and sends them to a URL. Three things decide what's sent and where:

- `action`: the URL to send to (the current page if it's missing);
- `method`: `get` puts the values in the URL's query string, `post` puts them in the request body;
- each field's `name`: the key its value is sent under. **A field without a `name` isn't sent at all.**

```html run
<!doctype html>
<html lang="en">
<body>
  <form action="/search" method="get">
    <label for="q">Search lessons</label>
    <input id="q" name="q" type="search" value="flexbox">
    <label for="track">in</label>
    <select id="track" name="track">
      <option value="">all tracks</option>
      <option value="html-css" selected>HTML and CSS</option>
      <option value="javascript">JavaScript</option>
    </select>
    <button>Search</button>
  </form>
  <p>Would send: <output id="out"></output></p>

  <script>
    // Show what the browser would send. (The preview can't really submit; J16 explains this code.)
    const form = document.querySelector('form');
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const query = new URLSearchParams(new FormData(form)).toString();
      document.querySelector('#out').textContent = `${form.method.toUpperCase()} ${form.getAttribute('action')}?${query}`;
    });
  </script>
</body>
</html>
```

Press **Search**: `GET /search?q=flexbox&track=html-css`. Each named field becomes `name=value`, joined with `&`, with spaces and special characters URL-encoded (`q=css+grid`).

| | `method="get"` | `method="post"` |
|---|---|---|
| Values go | in the URL: `/search?q=grid` | in the request body |
| Use for | searches and filters: things you can bookmark and share | anything that **changes** something: sign-ups, orders, posts |
| Visible in | the address bar, history, server logs | not the URL (but still readable without HTTPS) |
| Repeat on refresh | harmless | the browser warns about resubmitting |

> [!PITFALL]
> Never use `get` for passwords or personal data: the URL ends up in the browser history, bookmarks, and the logs of every server and proxy it passes through. And never use `get` for an action like "delete": link prefetchers and crawlers follow GET links.

## Labels

Every field needs a `label`. Connect them with `for` on the label and the same `id` on the field:

```html
<label for="email">Email address</label>
<input id="email" name="email" type="email">
```

That one connection does three things: screen readers announce "Email address, edit text" when the field is focused; clicking the label focuses the field (or ticks a checkbox, which is a much bigger target on a phone); and voice-control users can say "click Email address".

> [!HINT]
> A `placeholder` is not a label. It disappears as soon as you type, is often too faint to read, and isn't reliably announced. Use a real label, and a placeholder only for an example value, if at all.

You can also wrap the field in its label, with no `for` needed: `<label>Email <input name="email" type="email"></label>`. Both are fine; `for`/`id` gives you more freedom for layout.

## Input types

The `type` of an `input` changes its keyboard on phones, its built-in checking and its control:

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    form { display: grid; grid-template-columns: max-content 1fr; gap: 0.5rem 1rem; max-width: 34rem; }
  </style>
</head>
<body>
  <form>
    <label for="t-text">text</label>         <input id="t-text" name="nickname" type="text">
    <label for="t-email">email</label>       <input id="t-email" name="email" type="email">
    <label for="t-pass">password</label>     <input id="t-pass" name="password" type="password">
    <label for="t-num">number</label>        <input id="t-num" name="seats" type="number" min="1" max="10" value="2">
    <label for="t-tel">tel</label>           <input id="t-tel" name="phone" type="tel">
    <label for="t-url">url</label>           <input id="t-url" name="website" type="url">
    <label for="t-date">date</label>         <input id="t-date" name="day" type="date">
    <label for="t-time">time</label>         <input id="t-time" name="start" type="time" step="900">
    <label for="t-range">range</label>       <input id="t-range" name="volume" type="range" min="0" max="11">
    <label for="t-color">color</label>       <input id="t-color" name="theme" type="color" value="#00ff9c">
    <label for="t-file">file</label>         <input id="t-file" name="avatar" type="file" accept="image/*">
    <label for="t-search">search</label>     <input id="t-search" name="q" type="search">
  </form>
</body>
</html>
```

(The `style` block lays the labels and fields out in two columns with CSS Grid, H13.)

A few rules of thumb:

- `type="number"` is for **quantities** you might increase or decrease: seats, age, amount. Card numbers, phone numbers, postcodes and PINs aren't quantities (leading zeros, spaces, `+`); use `type="text"` with `inputmode="numeric"` to get a number keypad without the spinner.
- `type="email"` and `type="url"` check the format for you, and show the right keyboard.
- `type="date"` gives a date picker and always sends `yyyy-mm-dd`, whatever the user's language, which is exactly what a server wants (M22).
- `type="file"` needs `method="post"` and `enctype="multipart/form-data"` on the form, or only the file name is sent.

## Choosing from a list: `select`, `datalist` and `textarea`

```html
<label for="city">City</label>
<select id="city" name="city">
  <option value="">Choose a city</option>
  <optgroup label="Europe">
    <option value="lisbon">Lisbon</option>
    <option value="berlin">Berlin</option>
  </optgroup>
  <optgroup label="North America">
    <option value="seattle">Seattle</option>
  </optgroup>
</select>

<label for="language">Favourite language</label>
<input id="language" name="language" list="languages">
<datalist id="languages">
  <option value="C#"></option>
  <option value="Python"></option>
  <option value="Rust"></option>
</datalist>

<label for="notes">Dietary needs</label>
<textarea id="notes" name="notes" rows="4" maxlength="500"></textarea>
```

- `select` forces one of the options. The `value` is what's sent; the text is what's shown. An empty first option with `required` makes the user actively choose.
- `datalist` *suggests* values for a normal input, but allows anything.
- `textarea` is for multi-line text. Its starting text goes between the tags, not in a `value` attribute.

## Checkboxes, radios and `fieldset`

Radio buttons with the same `name` form a group, and only one can be chosen. Checkboxes are independent. Group related controls in a `fieldset`, with a `legend` that asks the question:

```html run
<!doctype html>
<html lang="en">
<body>
  <form>
    <fieldset>
      <legend>Ticket type</legend>
      <input type="radio" id="type-standard" name="ticketType" value="standard" checked>
      <label for="type-standard">Standard (€40)</label><br>
      <input type="radio" id="type-student" name="ticketType" value="student">
      <label for="type-student">Student (€20)</label><br>
      <input type="radio" id="type-vip" name="ticketType" value="vip">
      <label for="type-vip">VIP, with dinner (€95)</label>
    </fieldset>

    <fieldset>
      <legend>Workshops (choose any)</legend>
      <input type="checkbox" id="ws-css" name="workshops" value="css">
      <label for="ws-css">Modern CSS</label><br>
      <input type="checkbox" id="ws-a11y" name="workshops" value="a11y">
      <label for="ws-a11y">Accessibility</label>
    </fieldset>

    <input type="checkbox" id="terms" name="terms" required>
    <label for="terms">I accept the terms</label>
    <p><button>Check</button></p>
  </form>
  <p><output id="out"></output></p>
  <script>
    const form = document.querySelector('form');
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      document.querySelector('#out').textContent = new URLSearchParams(new FormData(form)).toString();
    });
  </script>
</body>
</html>
```

Tick both workshops and press **Check**: `ticketType=standard&workshops=css&workshops=a11y&terms=on`. A ticked checkbox sends its `value` (or `on` if it has none), an unticked one sends **nothing**, and two checkboxes with the same name send the name twice. A screen reader announces the legend with each option ("Ticket type, Student, radio button, 2 of 3"), so the question is never lost.

## Buttons

| Button | Does |
|---|---|
| `<button>` or `<button type="submit">` | submits the form (the default inside a form) |
| `<button type="button">` | nothing by itself: for JavaScript actions |
| `<button type="reset">` | clears every field: rarely what users want, so usually leave it out |

> [!PITFALL]
> A `<button>` inside a form submits it unless you say otherwise. A "Show password" or "Add another" button without `type="button"` will submit the form when clicked. Always write the type for buttons that aren't the submit button.

## Built-in validation

Browsers check fields before submitting, with no JavaScript:

| Attribute | Checks |
|---|---|
| `required` | not empty (or, for a checkbox, ticked) |
| `type="email"`, `type="url"` | the format |
| `minlength`, `maxlength` | text length |
| `min`, `max`, `step` | numbers, dates and times |
| `pattern="[A-Z]{2}[0-9]{4}"` | the whole value matches a regular expression |

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    input:user-invalid { outline: 2px solid crimson; }
    input:user-valid { outline: 2px solid seagreen; }
  </style>
</head>
<body>
  <form>
    <p>
      <label for="code">Booking code</label>
      <input id="code" name="code" required pattern="[A-Z]{2}[0-9]{4}" aria-describedby="code-help">
      <small id="code-help">Two capital letters and four digits, like AB1234.</small>
    </p>
    <p>
      <label for="guests">Guests</label>
      <input id="guests" name="guests" type="number" min="1" max="6" required>
    </p>
    <button>Book</button>
  </form>
</body>
</html>
```

Type `ab12` and press **Book**: the browser stops the submission and explains. `:user-invalid` (and `:user-valid`) match only after the user has interacted with the field, so the form isn't covered in red before they've typed anything. The older `:invalid` matches straight away.

> [!WARNING]
> Browser validation is for **convenience**, never for security. Anyone can remove the attributes in DevTools or send a request with `curl`. The server must check everything again, which is exactly what A3's validation attributes do. Same rules, two places.

## Help text, errors and `aria-describedby`

The booking code above has a hint. `aria-describedby="code-help"` connects it, so a screen reader reads "Booking code, edit text, required, Two capital letters and four digits, like AB1234." Point it at error messages too, so they're announced when the field is focused:

```html
<label for="email">Email address</label>
<input id="email" name="email" type="email" aria-describedby="email-error" aria-invalid="true">
<p id="email-error">Enter an email address like name@example.com.</p>
```

Good error messages say what's wrong **and** how to fix it, next to the field, not only in a box at the top.

## Autocomplete and password managers

`autocomplete` tells the browser what a field is for, so it can fill it in from saved details. That saves typing for everyone, and matters a lot for people with motor or memory difficulties:

```html
<input name="name" autocomplete="name">
<input name="email" type="email" autocomplete="email">
<input name="phone" type="tel" autocomplete="tel">
<input name="postcode" autocomplete="postal-code">
<input name="username" autocomplete="username">
<input name="password" type="password" autocomplete="current-password">   <!-- logging in -->
<input name="newPassword" type="password" autocomplete="new-password">    <!-- signing up -->
<input name="code" inputmode="numeric" autocomplete="one-time-code">       <!-- 2FA codes -->
```

`new-password` makes password managers offer a strong generated password; `current-password` makes them fill the saved one. Don't block pasting into password fields: it pushes people towards short passwords they can type.

## Practice

**1.** What does this form send, and to where, when the user types "tea" and leaves the checkbox unticked?

```html
<form action="/shop/search" method="get">
  <input name="q" aria-label="Search">
  <input type="checkbox" name="inStock" value="yes" id="s">
  <label for="s">In stock only</label>
  <input id="sort" value="price">
  <button>Go</button>
</form>
```

:::answer
`GET /shop/search?q=tea`. The unticked checkbox sends nothing, and the `sort` input has no `name`, so it's never sent either. (`aria-label` gives the search box an accessible name, but a visible label would be better.)
:::

**2.** Write a login form: email and password, both required, with the right types, labels and `autocomplete` values, sent with POST to `/login`.

:::solution
```html
<form action="/login" method="post">
  <p>
    <label for="login-email">Email address</label>
    <input id="login-email" name="email" type="email" autocomplete="username" required>
  </p>
  <p>
    <label for="login-password">Password</label>
    <input id="login-password" name="password" type="password" autocomplete="current-password" required>
  </p>
  <button>Log in</button>
</form>
```

For a login, the email *is* the username, so `autocomplete="username"` helps password managers pair it with the saved password.
:::

**3.** Fix this card number field: `<input type="number" name="card" placeholder="Card number">`.

:::solution
```html
<label for="card">Card number</label>
<input id="card" name="card" type="text" inputmode="numeric" autocomplete="cc-number"
       pattern="[0-9 ]{12,23}" required>
```

A card number isn't a quantity: `type="number"` adds a spinner, may drop leading zeros and rejects spaces. The placeholder is replaced by a real label, and `autocomplete="cc-number"` lets the browser fill it in.
:::

## Project: Event registration form

> [!PROJECT]
> Create `~/CodingLab/html-css/h05/index.html`: the HTML front end for the A3 Event registration API.
>
> - The form posts to `http://localhost:5000/events/1/registrations/form` (see below), with fields named exactly as the API's record: `name`, `email` and `tickets`.
> - The same rules as the API, in HTML: name 2 to 80 characters, a valid email, tickets 1 to 10, all required.
> - A `fieldset` of ticket types (`ticketType`: standard, student, VIP) and a required "I accept the terms" checkbox.
> - Labels for everything, help text connected with `aria-describedby`, and the right `autocomplete` values.
>
> Then run your A3 project, submit the form, and read the response. Try it once with the browser's validation removed (in DevTools, delete the `required` attribute and change `max`) to see the server's own validation answer.

:::hint
A form sends `application/x-www-form-urlencoded`, but A3's endpoint reads a **JSON** body, so it answers `415 Unsupported Media Type`. Move the body of A3's registration endpoint into a `static IResult Register(int id, RegistrationRequest request, EventStore store)` method, and add a second endpoint that binds the same record from the form with `[FromForm]`:

```csharp
events.MapPost("/{id:int}/registrations/form", (int id, [FromForm] RegistrationRequest request, EventStore store) =>
    Register(id, request, store))       // the same method the JSON endpoint now calls
    .DisableAntiforgery();              // for this lab only: A13 explains antiforgery tokens
```
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Register for SparkConf</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 36rem; margin: 2rem auto; padding: 0 1rem; }
    p { margin: 0 0 1rem; }
    label { display: block; font-weight: 600; }
    small { display: block; color: #555; }
    input:user-invalid { outline: 2px solid crimson; }
  </style>
</head>
<body>
  <h1>Register for SparkConf</h1>
  <form action="http://localhost:5000/events/1/registrations/form" method="post">
    <p>
      <label for="name">Full name</label>
      <input id="name" name="name" autocomplete="name" required minlength="2" maxlength="80">
    </p>
    <p>
      <label for="email">Email address</label>
      <input id="email" name="email" type="email" autocomplete="email" required aria-describedby="email-help">
      <small id="email-help">We'll send your tickets here.</small>
    </p>
    <p>
      <label for="tickets">Number of tickets</label>
      <input id="tickets" name="tickets" type="number" min="1" max="10" value="1" required aria-describedby="tickets-help">
      <small id="tickets-help">Up to 10 per booking.</small>
    </p>

    <fieldset>
      <legend>Ticket type</legend>
      <input type="radio" id="type-standard" name="ticketType" value="standard" checked>
      <label for="type-standard">Standard (€40)</label>
      <input type="radio" id="type-student" name="ticketType" value="student">
      <label for="type-student">Student (€20, bring ID)</label>
      <input type="radio" id="type-vip" name="ticketType" value="vip">
      <label for="type-vip">VIP, with dinner (€95)</label>
    </fieldset>

    <p>
      <input type="checkbox" id="terms" name="terms" required>
      <label for="terms">I accept the <a href="/terms">terms of booking</a></label>
    </p>
    <button>Register</button>
  </form>
</body>
</html>
```

(In the preview, the form validates but can't be sent: the sandbox blocks sending forms. Open your own copy in the browser for the real thing.)

With A3 running and the form endpoint added, the browser shows the API's answer, the `201 Created` JSON:

```json
{"name":"Ada Lovelace","email":"ada@example.com","tickets":2}
```

`ticketType` and `terms` aren't in A3's `RegistrationRequest`, so the binder ignores them. With the browser checks removed and silly values sent, the server's own validation answers instead:

```json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"Name":["The field Name must be a string with a minimum length of 2 and a maximum length of 80."],"Email":["The Email field is not a valid e-mail address."],"Tickets":["The field Tickets must be between 1 and 10."]}}
```

That's the point of validating in both places: the HTML rules give quick, friendly feedback, and the server's rules are the ones that can't be skipped.
:::

> [!CHALLENGE]
> Add `ticketType` to A3's `RegistrationRequest` as an `enum` (`Standard`, `Student`, `Vip`), so the server rejects anything else, and make student tickets require a `studentId` field that's only `required` when that radio is chosen. You'll need a few lines of JavaScript for the second part; note what you'd write, and come back to it in J16.

## Quick reference

| Task | Code |
|---|---|
| a form | `<form action="/register" method="post">` |
| labelled field | `<label for="x">Name</label> <input id="x" name="name">` |
| one of several | radios with the same `name`, in `<fieldset><legend>…</legend></fieldset>` |
| any of several | checkboxes (unticked ones send nothing) |
| drop-down | `<select name="city"><option value="lisbon">Lisbon</option></select>` |
| suggestions | `<input list="l"><datalist id="l"><option value="…"></datalist>` |
| multi-line | `<textarea name="notes" rows="4"></textarea>` |
| upload | `<input type="file">` + `method="post" enctype="multipart/form-data"` |
| non-submit button | `<button type="button">` |
| validation | `required`, `minlength`, `min`, `max`, `pattern` |
| style after interaction | `:user-invalid`, `:user-valid` |
| hint or error | `aria-describedby="hint-id"` |
| autofill | `autocomplete="name"`, `"email"`, `"new-password"`, `"one-time-code"` |
| number keypad, not a number | `type="text" inputmode="numeric"` |

## Self-check

**Q1.** A field is filled in but its value never reaches the server. What's the first thing to check?

:::answer
That it has a `name` attribute. Only named fields are sent; `id` is for labels and CSS, not for submission. (For checkboxes, also remember that an unticked box sends nothing.)
:::

**Q2.** When should a form use GET, and when POST?

:::answer
GET for retrieving things, such as searches and filters, where the URL can be bookmarked and shared and repeating it is harmless. POST for anything that changes data or sends private information, so values stay out of URLs, history and logs.
:::

**Q3.** Why isn't the browser's built-in validation enough?

:::answer
It runs on the user's machine, so anyone can switch it off, edit the HTML, or skip the browser and send a request directly. It's there to help honest users; the server must validate every value again.
:::

**Q4.** What two jobs does `<label for="…">` do?

:::answer
It gives the field an accessible name that screen readers announce, and it makes the label clickable, focusing the field or toggling the checkbox, which is a bigger and easier target.
:::

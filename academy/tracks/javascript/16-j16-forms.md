---
title: "J16: Forms and validation"
group: "Part 3: JavaScript in the browser"
summary: Handling submit, reading values with FormData, built-in validation, the Constraint Validation API, custom accessible errors, and why the server must check again.
decks: [web-dev]
---
## What you'll learn

- Handling `submit`, and reading a form with `FormData`
- What the built-in validation attributes check, and how to ask about it from JavaScript
- The **Constraint Validation API**: `validity`, `checkValidity` and `setCustomValidity`
- Your own accessible error messages, with `aria-describedby`, focus, and an error summary
- Why the server must always check everything again

H5 built forms in HTML, and H18 and H19 made them accessible and good-looking. This module adds the JavaScript: reading what was entered, checking it with clear messages, and handing it on.

## Reading a form

```html run
<form id="order">
  <label>Name <input name="name" value="Sam Rivera"></label>
  <label>Plot <select name="plot"><option>half</option><option selected>full</option></select></label>
  <fieldset>
    <legend>Extras</legend>
    <label><input type="checkbox" name="extras" value="compost" checked> Compost</label>
    <label><input type="checkbox" name="extras" value="water" checked> Water butt</label>
    <label><input type="checkbox" name="extras" value="shed"> Shed space</label>
  </fieldset>
  <label><input type="checkbox" name="newsletter"> Newsletter</label>
  <button>Send</button>
</form>
<script>
  const form = document.querySelector("#order");
  form.addEventListener("submit", event => {
    event.preventDefault();
    const data = new FormData(form);
    console.log(data.get("name"), data.get("plot"));     // Sam Rivera full
    console.log(data.getAll("extras"));                 // ["compost", "water"]
    console.log(data.get("newsletter"));                // null: unticked boxes aren't sent
    console.log(Object.fromEntries(data));              // careful: keeps only the last "extras"
  });
  form.requestSubmit();
</script>
```

`new FormData(form)` collects every field that has a `name`, the same way the browser would send it:

- `data.get(name)` gives one value (always a string), or `null` if the field wasn't sent.
- **Unticked checkboxes aren't sent at all**, so `data.get("newsletter")` is `null`, not `"off"`. A ticked box with no `value` sends `"on"`.
- `data.getAll(name)` gives every value for a name, for checkbox groups and multiple selects.
- `Object.fromEntries(data)` makes a plain object, which is handy for sending as JSON (J24), but keeps only the **last** value for a repeated name: `extras` came out as `"water"`, losing `"compost"`. Use `getAll` for those.

Fields without a `name`, and `disabled` fields, are left out.

## Built-in validation

The attributes from H5 (`required`, `type="email"`, `minlength`, `maxlength`, `pattern`, `min`, `max`) are checked by the browser, and JavaScript can ask about them:

```html run
<form id="f">
  <label>Email <input id="email" type="email" required></label>
  <label>Username <input id="user" required minlength="3" maxlength="20" pattern="[a-z0-9_]+"></label>
  <label>Age <input id="age" type="number" min="13" max="120"></label>
</form>
<script>
  const email = document.querySelector("#email");
  const user = document.querySelector("#user");
  const age = document.querySelector("#age");

  console.log(email.validity.valueMissing, email.checkValidity());   // true false
  email.value = "sam@";
  console.log(email.validity.typeMismatch);                          // true
  email.value = "sam@example.com";
  console.log(email.checkValidity());                                // true

  user.value = "Sam!";
  console.log(user.validity.patternMismatch);                        // true: capitals and ! not allowed
  age.value = "9";
  console.log(age.validity.rangeUnderflow);                          // true
  console.log(document.querySelector("#f").checkValidity());         // false: not every field is valid
</script>
```

Every field has a `validity` object with a true/false property for each kind of problem: `valueMissing`, `typeMismatch`, `tooShort`, `tooLong`, `patternMismatch`, `rangeUnderflow`, `rangeOverflow`, `stepMismatch`, `badInput`, `customError`, and `valid` when there are none. `checkValidity()` returns `valid` for a field, or for a whole form.

The browser also has its own error bubbles, which appear when a form without `novalidate` is submitted. They're quick, but you can't style them, their wording varies by browser and language, and they disappear after a few seconds. Most real forms add `novalidate` and show their own messages, while still using the attributes and `validity` to do the checking.

## Custom rules

Some rules can't be written as attributes: two passwords matching, a date not in the future, a username that's free. `setCustomValidity(message)` marks a field invalid with your message; an empty string marks it valid again:

```html run
<form id="f">
  <label>Password <input id="pw" type="password" required minlength="15" autocomplete="new-password"></label>
  <label>Repeat it <input id="pw2" type="password" required autocomplete="new-password"></label>
</form>
<script>
  const pw = document.querySelector("#pw");
  const pw2 = document.querySelector("#pw2");

  function checkMatch() {
    // An empty string means "valid"; any other text is the error message.
    pw2.setCustomValidity(pw2.value === pw.value ? "" : "The passwords don't match.");
  }
  pw.addEventListener("input", checkMatch);
  pw2.addEventListener("input", checkMatch);

  pw.value = "correct horse battery staple";
  pw2.value = "correct horse battery stapel";
  pw2.dispatchEvent(new Event("input"));
  console.log(pw2.validity.customError, pw2.validationMessage);   // true The passwords don't match.
  pw2.value = pw.value;
  pw2.dispatchEvent(new Event("input"));
  console.log(pw2.checkValidity());                                // true
</script>
```

The rule has to be checked again whenever either field changes, so both have an `input` listener. Until you call `setCustomValidity("")`, the field stays invalid however it changes.

## Accessible error messages

Showing errors well (H18) means: a message in text next to the field, linked with `aria-describedby`, `aria-invalid` on the field, and focus moved to the first problem so keyboard and screen reader users find it:

```html run
<form id="f" novalidate>
  <div class="field">
    <label for="email">Email</label>
    <input id="email" name="email" type="email" required aria-describedby="email-error">
    <p class="error" id="email-error" hidden></p>
  </div>
  <button>Send</button>
</form>
<style>
  .error { color: #b91c1c; margin: 0.25rem 0 0; }
  [aria-invalid="true"] { border: 2px solid #b91c1c; }
</style>
<script>
  const messages = {
    valueMissing: "Enter your email address.",
    typeMismatch: "Enter an email address like name@example.com.",
  };

  function showError(input) {
    const error = document.querySelector(`#${input.id}-error`);
    const problem = Object.keys(messages).find(key => input.validity[key]);
    input.setAttribute("aria-invalid", String(Boolean(problem)));
    error.hidden = !problem;
    error.textContent = problem ? `Error: ${messages[problem]}` : "";
    return !problem;
  }

  const form = document.querySelector("#f");
  form.addEventListener("submit", event => {
    event.preventDefault();
    const fields = [...form.querySelectorAll("input")];
    const firstBad = fields.find(input => !showError(input));
    if (firstBad) {
      firstBad.focus();
      console.log("focus on", firstBad.id, "|", document.querySelector("#email-error").textContent);
    } else {
      console.log("all good, sending");
    }
  });

  const email = document.querySelector("#email");
  form.requestSubmit();                          // empty
  email.value = "sam@";
  form.requestSubmit();                          // not an address
  email.value = "sam@example.com";
  form.requestSubmit();                          // fine
  console.log(email.getAttribute("aria-invalid"));   // false
</script>
```

- `novalidate` turns off the browser's bubbles; the `validity` checks still work.
- `messages` maps each kind of problem to your wording. `Object.keys(messages).find(key => input.validity[key])` finds the first problem the field has.
- The first submit (empty) and the second (`sam@`) each moved focus to the field and showed the right message; the third sent.
- Check **on submit**, not as people type into an empty field: telling someone their email is invalid after one letter isn't helpful. Once a field has been marked wrong, re-check it on every `input`, so the error disappears as soon as it's fixed (the project does this).

## Never trust the client

Everything in this module is for the person filling in the form: quick, clear feedback. None of it is security:

```html run
<form id="f"><input id="age" name="age" type="number" min="13" required value="9"></form>
<script>
  const age = document.querySelector("#age");
  console.log(age.checkValidity());           // false: the browser would stop the form

  // Anyone can do this in DevTools, or skip your page entirely and send a request:
  age.removeAttribute("min");
  console.log(age.checkValidity());           // true: the "rule" is gone
  console.log(new FormData(document.querySelector("#f")).get("age"));   // 9
</script>
```

Removing an attribute in DevTools took the rule away, and anyone can skip your page entirely and send a request straight to your server (with `curl`, or the `fetch` from J24). **The server must check everything again**, as the ASP.NET API in A21 does, and never assume that what arrives came through your form.

## Practice

**1. Lost values.** A form has three checkboxes named `topics`. The code sends `Object.fromEntries(new FormData(form))`, and only one topic ever arrives. Why, and what's the fix?

:::answer
`Object.fromEntries` keeps only the last value for a repeated name. Use `data.getAll("topics")` for that field, for example `{ ...Object.fromEntries(data), topics: data.getAll("topics") }`.
:::

**2. Not in the future.** Make a date field that can't be set to a future date, using both an attribute and a custom rule with a clear message.

:::solution
```html run
<label>Date of the expense <input id="date" type="date" required></label>
<script>
  const date = document.querySelector("#date");
  const today = new Date().toISOString().slice(0, 10);   // "YYYY-MM-DD", in UTC
  date.max = today;                                       // the browser checks this too

  date.addEventListener("input", () => {
    date.setCustomValidity(date.value > today ? "The date can't be in the future." : "");
  });

  date.value = "2999-01-01";
  date.dispatchEvent(new Event("input"));
  console.log(date.validity.rangeOverflow, date.validity.customError);   // true true
  date.value = "2026-12-01";
  date.dispatchEvent(new Event("input"));
  console.log(date.checkValidity());                                      // true
</script>
```

`max` lets the browser's date picker grey out future days and sets `rangeOverflow`; the custom rule gives the message. Note that `toISOString()` is in UTC, so just after midnight "today" may be a day behind or ahead of the person's own date; the A21 API allowed a day's grace for the same reason.
:::

**3. Is it safe?** A form checks that the amount is between 1 and 1,000 with `min` and `max`, and the server saves whatever it receives. Is that safe?

:::answer
No. The browser's checks can be removed in DevTools or skipped by sending a request directly, so the server must check the amount itself and reject anything out of range.
:::

## Project: Sign-up form

> [!PROJECT]
> In `~/CodingLab/javascript/j16/`, build a sign-up form with name, email, password and "repeat password":
> 1. `novalidate`, with your own message for each problem, shown next to its field, linked with `aria-describedby`, and the field marked `aria-invalid`.
> 2. On submit, an **error summary** at the top listing every problem as a link to its field, with focus moved to the summary.
> 3. Errors disappear as soon as a field is corrected.
> 4. Passwords of at least 15 characters, not on a list of common passwords, and matching.
> 5. A **strength meter** that updates as you type, with its level in words as well as a bar.
> 6. On success, a thank-you message in place of the form.

:::hint
Keep a `messages` object per field, keyed by `validity` property. A `check(input)` function can show or hide one field's error and return its message. One `input` listener on the whole form (delegation, J15) can re-check whichever field changed. For the meter, use a `<meter>` element with `low`, `high` and `optimum`.
:::

:::solution Project solution
```html run
<style>
  .signup { font-family: system-ui, sans-serif; max-width: 28rem; }
  .field { display: grid; gap: 0.25rem; margin-bottom: 1rem; }
  .field label { font-weight: 600; }
  .hint { color: #475569; font-size: 0.875rem; margin: 0; }
  .error { color: #b91c1c; font-size: 0.875rem; margin: 0; }
  .signup input { font: inherit; padding: 0.4rem; border: 1px solid #64748b; border-radius: 0.25rem; }
  .signup input[aria-invalid="true"] { border: 2px solid #b91c1c; }
  .signup button { font: inherit; padding: 0.5rem 1rem; border: 0; border-radius: 0.25rem; background: #0c4f75; color: white; cursor: pointer; }
  .strength { display: flex; align-items: center; gap: 0.5rem; font-size: 0.875rem; }
  .strength meter { inline-size: 10rem; }
  .summary { border: 2px solid #b91c1c; border-radius: 0.375rem; padding: 0.5rem 1rem; margin-bottom: 1rem; }
  .done { border: 2px solid #166534; border-radius: 0.375rem; padding: 0.5rem 1rem; }
</style>
<section class="signup" aria-labelledby="signup-title">
  <h1 id="signup-title">Create an account</h1>
  <div id="summary" class="summary" tabindex="-1" hidden>
    <h2 id="summary-title">There's a problem</h2>
    <ul id="summary-list"></ul>
  </div>
  <form id="signup" novalidate>
    <div class="field">
      <label for="name">Name</label>
      <input id="name" name="name" autocomplete="name" required maxlength="80" aria-describedby="name-error">
      <p class="error" id="name-error" hidden></p>
    </div>
    <div class="field">
      <label for="email">Email</label>
      <input id="email" name="email" type="email" autocomplete="email" required aria-describedby="email-error">
      <p class="error" id="email-error" hidden></p>
    </div>
    <div class="field">
      <label for="password">Password</label>
      <p class="hint" id="password-hint">At least 15 characters. A few unrelated words work well.</p>
      <input id="password" name="password" type="password" autocomplete="new-password" required minlength="15"
             aria-describedby="password-hint password-strength password-error">
      <p class="strength" id="password-strength">
        <meter id="meter" min="0" max="4" low="2" high="3" optimum="4" value="0"></meter>
        <span id="strength-text">Strength: none yet</span>
      </p>
      <p class="error" id="password-error" hidden></p>
    </div>
    <div class="field">
      <label for="confirm">Repeat the password</label>
      <input id="confirm" name="confirm" type="password" autocomplete="new-password" required aria-describedby="confirm-error">
      <p class="error" id="confirm-error" hidden></p>
    </div>
    <button>Create account</button>
  </form>
  <p id="done" class="done" role="status" hidden></p>
</section>
<script>
  const form = document.querySelector("#signup");
  const password = document.querySelector("#password");
  const confirm = document.querySelector("#confirm");
  const COMMON = ["passwordpassword", "123456789012345", "qwertyuiopasdfg", "iloveyouiloveyou"];

  const messages = {
    name: { valueMissing: "Enter your name." },
    email: { valueMissing: "Enter your email address.", typeMismatch: "Enter an email address like name@example.com." },
    password: { valueMissing: "Choose a password.", tooShort: "Use at least 15 characters.", customError: "That password is too common. Choose another." },
    confirm: { valueMissing: "Repeat your password.", customError: "The passwords don't match." },
  };

  // 0 to 4: length counts most; mixing kinds of character helps a little.
  function strength(value) {
    if (value.length === 0) return 0;
    if (value.length < 15 || COMMON.includes(value.toLowerCase())) return 1;
    const kinds = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/].filter(re => re.test(value)).length;
    if (value.length >= 24) return 4;
    return kinds >= 3 ? 4 : kinds === 2 ? 3 : 2;
  }
  const words = ["none yet", "too weak", "fair", "good", "strong"];

  function updateCustomRules() {
    password.setCustomValidity(COMMON.includes(password.value.toLowerCase()) ? "common" : "");
    confirm.setCustomValidity(confirm.value && confirm.value !== password.value ? "mismatch" : "");
  }

  function check(input) {
    const error = document.querySelector(`#${input.id}-error`);
    const key = Object.keys(messages[input.id]).find(k => input.validity[k]);
    const text = key ? messages[input.id][key] : "";
    input.setAttribute("aria-invalid", String(Boolean(key)));
    error.hidden = !key;
    error.textContent = key ? `Error: ${text}` : "";
    return text;
  }

  password.addEventListener("input", () => {
    const score = strength(password.value);
    document.querySelector("#meter").value = score;
    document.querySelector("#strength-text").textContent = `Strength: ${words[score]}`;
  });

  // After a first try, re-check a field as it's corrected, so errors disappear when fixed.
  form.addEventListener("input", event => {
    updateCustomRules();
    if (event.target.getAttribute("aria-invalid") === "true") check(event.target);
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    updateCustomRules();
    const fields = [...form.querySelectorAll("input")];
    const problems = fields.map(input => [input, check(input)]).filter(([, text]) => text);
    const summary = document.querySelector("#summary");

    if (problems.length > 0) {
      const items = problems.map(([input, text]) => {
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.href = `#${input.id}`;
        a.textContent = text;
        li.append(a);
        return li;
      });
      document.querySelector("#summary-list").replaceChildren(...items);
      document.querySelector("#summary-title").textContent =
        problems.length === 1 ? "There's a problem" : `There are ${problems.length} problems`;
      summary.hidden = false;
      summary.focus();                         // screen readers read the summary first
      return;
    }

    summary.hidden = true;
    const data = new FormData(form);
    form.hidden = true;
    const done = document.querySelector("#done");
    done.hidden = false;
    done.textContent = `Thanks, ${data.get("name")}. Check ${data.get("email")} for a link to finish signing up.`;
    // In a real app, the data goes to the server here, which checks everything again (J24).
  });
</script>
```

Checked in Chrome:

| Done | Result |
|---|---|
| Submit the empty form | "There are 4 problems", one link per field; focus on the summary |
| Follow the second link | focus moves to the Email field |
| Type a name | the name's error disappears straight away |
| `sam@`, `passwordpassword`, and `x` to repeat | "There are 3 problems": the email, "That password is too common", "The passwords don't match" |
| Passwords that differ by one letter | "There's a problem": the passwords don't match |
| Fix the repeat | its error clears as you type |
| Submit with everything right | the form is replaced by "Thanks, Sam Rivera. Check sam@example.com..." |

The meter said "too weak" for anything under 15 characters or on the common list, "good" for `gardening is fun`, and "strong" for `Gardening is fun` and for anything of 24 characters or more. axe found no problems with the errors showing.

The strength rules follow current advice (NIST SP 800-63B): **length** matters most, a blocklist of common passwords is checked, and there are no rules forcing a capital or a symbol. A real site would check against a much longer list, on the server.
:::

> [!CHALLENGE]
> Add a "Show password" button that switches the field between `type="password"` and `type="text"`, says which state it's in with `aria-pressed`, and keeps the cursor where it was.

## Quick reference

| You want | Write |
|---|---|
| Every named field | `new FormData(form)` |
| One value / every value | `data.get("name")` / `data.getAll("topics")` |
| A plain object | `Object.fromEntries(data)` (last value per name) |
| Is it valid? | `input.checkValidity()`, `form.checkValidity()` |
| What's wrong | `input.validity.valueMissing`, `.typeMismatch`, `.tooShort`... |
| A custom rule | `input.setCustomValidity("Message")`, and `""` to clear it |
| Your own messages | `<form novalidate>` and `aria-describedby` |
| Mark a field wrong | `input.setAttribute("aria-invalid", "true")` |
| Send from code | `form.requestSubmit()` |

## Self-check

**1.** What does `data.get("newsletter")` return for an unticked checkbox?

:::answer
`null`: unticked checkboxes aren't included in the form data at all.
:::

**2.** What does `setCustomValidity("")` do?

:::answer
It clears a custom error, so the field is valid again (as far as custom rules go).
:::

**3.** Why do many forms use `novalidate`?

:::answer
To show their own error messages, which can be styled, worded well, linked to their fields and kept on screen, instead of the browser's brief bubbles. The validation attributes and `validity` still work.
:::

**4.** When should a field's error message disappear?

:::answer
As soon as the field is corrected: once a field has been marked wrong, re-check it on every `input`.
:::

**5.** Why must the server validate again?

:::answer
Client-side checks can be removed or bypassed by sending requests directly, so only the server's checks can be relied on.
:::

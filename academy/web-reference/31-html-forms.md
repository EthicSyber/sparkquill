---
title: Forms
group: HTML
summary: Labels, input types, built-in validation attributes, grouping with fieldset, autocomplete, reading forms with FormData, custom validation messages, and accessible error messages.
---
## Every field needs a label

```html
<label for="email">Email</label>
<input id="email" name="email" type="email" autocomplete="email" required>

<!-- or wrap it -->
<label><input type="checkbox" name="terms" required> I accept the terms</label>
```

A label makes the text clickable, and screen readers announce it. A `placeholder` is **not** a label: it disappears as you type and is often low contrast.

## Input types

| `type` | Gives you |
|---|---|
| `text`, `search` | plain text |
| `email`, `url`, `tel` | the right mobile keyboard; `email`/`url` are validated |
| `number` | spinner, `min`/`max`/`step` (use `inputmode="numeric"` + `text` for codes like PINs) |
| `password` | hidden text; pair with `autocomplete="current-password"` or `"new-password"` |
| `date`, `time`, `datetime-local`, `month` | native pickers |
| `checkbox`, `radio` | on/off, one-of-many (same `name`) |
| `range`, `color`, `file` | slider, colour picker, file chooser (`accept`, `multiple`) |
| `hidden` | data the user doesn't see (never trust it) |

## Built-in validation

```html
<input name="username" required minlength="3" maxlength="20" pattern="[a-z0-9_]+"
       title="Lower-case letters, digits and _">
<input name="age" type="number" min="13" max="120" step="1">
```

The browser blocks submission and shows a message until every field is valid. Style states with `:invalid`, `:valid` and `:user-invalid` (only after the user has interacted).

> [!PITFALL]
> Browser validation is for the user's convenience. Anyone can bypass it, so the **server** must validate everything again.

## Grouping

```html
<fieldset>
  <legend>Shipping speed</legend>
  <label><input type="radio" name="speed" value="standard" checked> Standard</label>
  <label><input type="radio" name="speed" value="express"> Express</label>
</fieldset>
```

Use `fieldset` + `legend` for radio groups and related checkboxes: the legend is read as the group's question.

## Autocomplete

Good `autocomplete` values let browsers and password managers fill forms correctly: `name`, `given-name`, `email`, `tel`, `street-address`, `postal-code`, `country`, `cc-number`, `one-time-code`, `username`, `current-password`, `new-password`.

## Reading a form in JavaScript

```html run
<form id="signup">
  <label>Name <input name="name" required></label>
  <label>Plan
    <select name="plan"><option>free</option><option>pro</option></select>
  </label>
  <label><input type="checkbox" name="news" value="yes"> Newsletter</label>
  <button>Sign up</button>
</form>
<pre id="out"></pre>
<script>
  const form = document.getElementById('signup');
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form));   // unchecked boxes are simply missing
    document.getElementById('out').textContent = JSON.stringify(data, null, 2);
  });
</script>
```

## Custom messages and accessible errors

```html
<label for="pw">Password</label>
<input id="pw" name="pw" type="password" required minlength="12" aria-describedby="pw-help pw-error">
<p id="pw-help">At least 12 characters.</p>
<p id="pw-error" class="error" aria-live="polite"></p>
```

```js
const pw = document.getElementById('pw');
const error = document.getElementById('pw-error');
pw.addEventListener('input', () => {
  pw.setCustomValidity(/\d/.test(pw.value) ? '' : 'Include at least one number.');
  error.textContent = pw.validationMessage;
  pw.setAttribute('aria-invalid', String(!pw.validity.valid));
});
```

- `aria-describedby` reads the help and error text with the field.
- `aria-live="polite"` announces new error text without stealing focus.
- On submit with errors, move focus to the first invalid field (`form.querySelector(':invalid').focus()`).

See [How to build a form with validation](/web-reference/how-to-validate-a-form) for a full example.

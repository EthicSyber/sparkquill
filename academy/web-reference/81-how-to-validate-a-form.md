---
title: "How to: build a form with validation"
group: How to
summary: A sign-up form that uses built-in HTML validation, adds custom rules in JavaScript, shows accessible inline errors only after the user interacts, and submits with fetch.
---
## The plan

1. Let HTML do the basics (`required`, `type="email"`, `minlength`).
2. Add custom rules with `setCustomValidity`.
3. Show errors in text next to each field, announced to screen readers, only after the user has touched the field.
4. On submit: stop if invalid and focus the first problem; otherwise send with `fetch`.

## The whole thing

```html run
<style>
  body { font: 15px system-ui; color: #e6f1ff; background: #0b1020; }
  form { display: grid; gap: .9rem; max-width: 24rem; }
  label { display: grid; gap: .25rem; }
  input { font: inherit; padding: .5rem; border-radius: .4rem; border: 1px solid #556; background: #12203a; color: inherit; }
  input[aria-invalid="true"] { border-color: #ff3860; }
  .error { color: #ff6b81; font-size: .875rem; min-height: 1.2em; margin: 0; }
  button { font: inherit; padding: .6rem; border: 0; border-radius: .4rem; background: #00e5ff; color: #05060a; }
  #status { margin: 0; }
</style>

<form id="signup" novalidate>
  <label>Email
    <input name="email" type="email" required autocomplete="email" aria-describedby="email-error">
  </label>
  <p class="error" id="email-error" aria-live="polite"></p>

  <label>Password (12+ characters, with a number)
    <input name="password" type="password" required minlength="12" autocomplete="new-password" aria-describedby="password-error">
  </label>
  <p class="error" id="password-error" aria-live="polite"></p>

  <label>Confirm password
    <input name="confirm" type="password" required autocomplete="new-password" aria-describedby="confirm-error">
  </label>
  <p class="error" id="confirm-error" aria-live="polite"></p>

  <button>Create account</button>
  <p id="status" role="status"></p>
</form>

<script>
  const form = document.getElementById('signup');
  const touched = new Set();

  const rules = {
    password: (v) => (/\d/.test(v) ? '' : 'Include at least one number.'),
    confirm: (v) => (v === form.password.value ? '' : 'Passwords don\'t match.'),
  };

  function check(input) {
    input.setCustomValidity(rules[input.name]?.(input.value) ?? '');   // custom rule, if any
    const show = touched.has(input.name);
    const message = show ? input.validationMessage : '';
    document.getElementById(`${input.name}-error`).textContent = message;
    input.setAttribute('aria-invalid', String(show && !input.validity.valid));
    return input.validity.valid;
  }

  form.addEventListener('input', (e) => {
    check(e.target);
    if (e.target.name === 'password' && touched.has('confirm')) check(form.confirm);
  });
  form.addEventListener('focusout', (e) => { if (e.target.name) { touched.add(e.target.name); check(e.target); } });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const inputs = [...form.elements].filter((el) => el.name);
    inputs.forEach((el) => touched.add(el.name));
    const firstBad = inputs.find((el) => !check(el));
    if (firstBad) { firstBad.focus(); return; }

    const status = document.getElementById('status');
    status.textContent = 'Creating your account…';
    // In a real page: await fetch('/api/signup', { method: 'POST', body: new FormData(form) })
    await new Promise((r) => setTimeout(r, 500));
    status.textContent = '✅ Account created.';
    form.reset();
    touched.clear();
  });
</script>
```

## Why it's built this way

- `novalidate` turns off the browser's pop-up bubbles but keeps the validity API, so we control how errors look while still using `required`, `type` and `minlength`.
- Errors appear after **focusout** (or a submit attempt), not while someone is still typing their first character.
- `aria-describedby` + `aria-live="polite"` means screen readers hear the error with the field and when it changes.
- Focusing the first invalid field on submit takes keyboard and screen reader users straight to the problem.
- The server must validate again: anyone can send a request without this page.

See also: [forms](/web-reference/html-forms), [events](/web-reference/js-events).

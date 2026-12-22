---
title: "H19: Styling forms and UI components"
group: "Part 5: Real pages"
summary: Styling inputs, selects, checkboxes and radios with accent-color and appearance, focus and validation states, buttons, cards, alerts, badges, tabs, and dialog and details styled.
decks: [web-dev]
---
## What you'll learn

- Form fields that look consistent: fonts, sizes, borders and spacing
- `accent-color`, and `appearance: none` for selects and custom controls
- Focus, `:user-invalid` and disabled states
- A button system: primary, secondary, danger, and sizes
- Cards, alerts, badges and tables in one style
- Styling `details` and `dialog` (with `::backdrop`)
- A **UI kit**: one stylesheet of components you reuse on every page

Browsers give form controls their own look, and it's different in every browser and on every system. This module styles them to match your site without losing what the browser does for free (keyboard support, screen reader names, validation), then builds the rest of a small design system around them. The result, `kit.css`, is what H20 organises and the H21 capstone uses.

## Form fields

Form controls don't inherit the page's font by default, so start there:

```css
.input, .select, .textarea {
  font: inherit; color: inherit;
  min-height: var(--control-height);
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  width: 100%; max-width: 28rem; box-sizing: border-box;
}
.textarea { min-height: 6rem; resize: vertical; }
.input:focus-visible, .select:focus-visible, .textarea:focus-visible { outline-offset: 0; border-color: var(--color-focus); }
.input:user-invalid, .textarea:user-invalid, .input[aria-invalid="true"] { border-color: var(--tone-error); border-width: 2px; }
.input:disabled, .select:disabled, .textarea:disabled { opacity: 0.6; cursor: not-allowed; }
```

- `font: inherit; color: inherit;` makes inputs use the page's font and size instead of the browser's smaller default.
- A **minimum height of 2.75rem** (44px) gives every field and button the same height, and a comfortable target for fingers. WCAG 2.2 asks for at least 24 × 24px (success criterion 2.5.8); 44px is the size Apple and the older AAA guideline recommend.
- The border of a field must have **3:1 contrast** with what's around it, or people can't see where to click. Pale grey borders are a common failure: this kit's border colour measured 4.55:1 on the light page and 5.41:1 on the dark one.

## `accent-color` and `appearance`

For checkboxes, radios, range sliders and progress bars, one property recolours the browser's own control:

```html run
<style>
  .row { display: flex; gap: 1.5rem; align-items: center; margin-bottom: 1rem; }
  .branded { accent-color: #b45309; }               /* one line recolours the browser's controls */
  .branded input[type="checkbox"], .branded input[type="radio"] { width: 1.25rem; height: 1.25rem; }
  select { font: inherit; padding: 0.4rem 0.75rem; border: 1px solid #64748b; border-radius: 0.375rem; }
  .plain-select {
    appearance: none;                                /* remove the browser's arrow and styling */
    padding-right: 2rem;
    background: white url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23334155' stroke-width='2'/%3E%3C/svg%3E") no-repeat right 0.75rem center;
  }
</style>
<div class="row">
  <label><input type="checkbox" checked> Default</label>
  <label><input type="radio" checked> Default</label>
  <progress value="0.6">60%</progress>
</div>
<div class="row branded">
  <label><input type="checkbox" checked> accent-color</label>
  <label><input type="radio" checked> accent-color</label>
  <progress value="0.6">60%</progress>
</div>
<div class="row">
  <label>Browser's select <select><option>Food</option><option>Transport</option></select></label>
  <label>appearance: none <select class="plain-select"><option>Food</option><option>Transport</option></select></label>
</div>
```

`accent-color` keeps the real control, so everything still works: keyboard, screen readers, forced-colours mode. Prefer it to building your own.

`appearance: none` goes further: it removes the browser's look entirely, leaving a plain box you style yourself. It's the usual way to give a `select` your own arrow (as above), and the starting point for a custom control such as a switch (practice 2). Once you've used it, you're responsible for every state: focus, checked, disabled, and forced colours.

## States

Every control needs to show which state it's in:

- **Focus**: a visible `:focus-visible` outline, with 3:1 contrast. On fields, changing the border colour as well makes focus clearer.
- **Invalid**: use `:user-invalid`, not `:invalid`:

```html run
<style>
  input { font: inherit; padding: 0.4rem; border: 2px solid #64748b; border-radius: 0.375rem; display: block; margin: 0.25rem 0 1rem; }
  .eager:invalid { border-color: #b91c1c; }          /* red from the start */
  .patient:user-invalid { border-color: #b91c1c; }   /* red only after the person has had a go */
</style>
<label>Email (:invalid) <input class="eager" type="email" required></label>
<label>Email (:user-invalid) <input class="patient" type="email" required></label>
```

In Chrome, the `:invalid` field was red as soon as the page loaded, before anyone had typed (an empty required field is invalid). The `:user-invalid` field stayed grey while "sam" was being typed, and turned red when the person tabbed away. Pair the red border with an error message in text (H18), or `aria-invalid="true"` when your own code decides it's wrong.

- **Disabled**: `:disabled` with lower opacity and `cursor: not-allowed`. WCAG doesn't require contrast for disabled controls, but think twice before disabling: a disabled button gives no reason why. Often it's better to let people press it and explain what's missing.

## A button system

One `.button` class, with variants that change only custom properties:

```css
/* ===== Buttons ===== */
.button {
  --button-bg: var(--color-accent); --button-text: var(--color-on-accent);
  display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2);
  min-height: var(--control-height); padding: 0 var(--space-4);
  font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
  color: var(--button-text); background: var(--button-bg);
  border: 2px solid var(--button-bg); border-radius: var(--radius);
}
.button:hover { filter: brightness(1.1); }
.button.secondary { --button-text: var(--color-accent); background: transparent; }
.button.danger { --button-bg: var(--color-danger); --button-text: var(--color-on-danger); }
.button.small { min-height: 2rem; padding: 0 var(--space-3); font-size: var(--text-sm); }
.button.large { min-height: 3.25rem; padding: 0 2rem; font-size: var(--text-lg); }
.button:disabled { opacity: 0.6; cursor: not-allowed; filter: none; }
```

- **Primary** for the main action on a screen (one per screen, ideally), **secondary** for the rest, **danger** for actions that delete or can't be undone.
- Sizes change height and padding; measured at 32, 44 and 52px tall.
- The same class works on a link (`<a class="button" href=...>`) when it *goes* somewhere. Use `<button>` when it *does* something (H18's first rule of ARIA).

## Cards, alerts and badges

Alerts and badges use a `--tone` custom property, set once per variant, for the border, text and a pale background made with `color-mix()` (H15):

```css
.alert {
  --tone: var(--tone-info);
  border: 1px solid var(--tone); border-inline-start-width: 0.375rem; border-radius: var(--radius);
  background: color-mix(in srgb, var(--tone) 10%, var(--color-surface));
  padding: var(--space-2) var(--space-3); margin-block: var(--space-2);
}
.alert > strong { color: var(--tone); }
.alert.success { --tone: var(--tone-success); }
.alert.warning { --tone: var(--tone-warning); }
.alert.error   { --tone: var(--tone-error); }
```

Each alert starts with a word ("Info:", "Error:"), so the meaning isn't in the colour alone. Messages that appear after something happens should be announced: `role="status"` for news ("Saved"), `role="alert"` for errors that need attention now. Measured contrast of every alert and badge text was at least 5.46:1 in the light theme and 7.6:1 in the dark one.

## `details` and `dialog`

`details` needs little more than a border and padding; the `summary` is already a button to the browser. A `dialog` opened with `showModal()` (H5) sits on top of the page, and `::backdrop` styles the layer behind it:

```css
/* ===== details and dialog ===== */
.disclosure { border: 1px solid var(--color-line); border-radius: var(--radius); background: var(--color-surface); }
.disclosure > summary { padding: var(--space-2) var(--space-3); cursor: pointer; font-weight: 600; }
.disclosure > :not(summary) { padding: 0 var(--space-3); }

.dialog {
  border: 1px solid var(--color-line); border-radius: var(--radius); padding: var(--space-4);
  background: var(--color-surface); color: var(--color-text); max-width: min(28rem, 90vw);
}
.dialog::backdrop { background: rgb(15 23 42 / 0.6); }
.dialog h2 { margin-top: 0; }
.dialog .actions { display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: var(--space-4); }
```

In the UI kit, pressing Enter on "Delete all expenses" opened the dialog with focus on "Keep them" (its `autofocus` button: the safe choice), with the page dimmed behind it at `rgba(15, 23, 42, 0.6)`. Escape closed it and put focus back on the button that opened it, and choosing "Delete all" closed it with `returnValue` set to `"delete"`, ready for JavaScript to act on.

## Practice

**1. Which state?** A required field turns red the moment the page loads. What selector was probably used, and what should it be?

:::answer
`:invalid`, which matches an empty required field straight away. Use `:user-invalid`, which waits until the person has interacted with the field.
:::

**2. A switch.** Make an on/off switch for "Email me a weekly summary" from a real checkbox, with a sliding knob.

:::hint
`appearance: none` on the checkbox, a `::before` for the knob, `:checked` to move it, and `role="switch"` so screen readers say "switch, on" rather than "checkbox, checked".
:::

:::solution
```html run
<style>
  .switch { display: inline-flex; align-items: center; gap: 0.5rem; cursor: pointer; }
  .switch input {
    appearance: none; margin: 0;
    position: relative; width: 2.75rem; height: 1.5rem; border-radius: 999px;
    background: #64748b; cursor: pointer;
  }
  .switch input::before {                       /* the knob */
    content: ""; position: absolute; top: 0.1875rem; left: 0.1875rem;
    width: 1.125rem; height: 1.125rem; border-radius: 50%; background: white;
  }
  .switch input:checked { background: #0c4f75; }
  .switch input:checked::before { transform: translateX(1.25rem); }
  .switch input:focus-visible { outline: 3px solid #0c4f75; outline-offset: 2px; }
  @media (prefers-reduced-motion: no-preference) {
    .switch input::before { transition: transform 0.15s ease-out; }
  }
  @media (forced-colors: active) {
    .switch input { border: 1px solid CanvasText; }
    .switch input:checked::before { background: Highlight; }
  }
</style>
<label class="switch"><input type="checkbox" role="switch" checked> Email me a weekly summary</label>
```

Checked in Chrome: the accessibility tree has `switch "Email me a weekly summary" [checked]`. Tab then Space turned it off (the knob moved back from 20px to 0), and clicking the label turned it on again. The `forced-colors` rules keep it visible when Windows replaces the colours.
:::

**3. A div that looks like a checkbox.** Why build the switch from an `input type="checkbox"` and not a styled `div`?

:::answer
The input already works with the keyboard (Tab and Space), with screen readers (role, name and state), with labels (click the text to toggle it) and with forms (its value is submitted). A `div` would need all of that rebuilt with ARIA and JavaScript.
:::

## Project: UI kit page

> [!PROJECT]
> In `~/CodingLab/html-css/h19/`, make `kit.css`, your design system, and `index.html`, a page that shows every component:
> 1. Form fields: text, email with an error, a disabled field, a select, a textarea, radios, a checkbox, with hints and labels.
> 2. Buttons: primary, secondary, danger, disabled, three sizes, and a link styled as a button.
> 3. Alerts (info, success, warning, error) and badges in the same four tones.
> 4. Cards, a table with numbers lined up, a `details`, and a confirmation `dialog`.
> 5. Light and dark themes from tokens (H15), with every text and border passing WCAG AA in both, and no problems in an automated check.

:::solution Project solution
`kit.css`:

```css
/* ===== Tokens ===== */
:root {
  color-scheme: light dark;
  --color-bg:        light-dark(#f8fafc, #0b1220);
  --color-surface:   light-dark(#ffffff, #111a2e);
  --color-text:      light-dark(#1e293b, #e2e8f0);
  --color-muted:     light-dark(#475569, #a3b1c6);
  --color-border:    light-dark(#64748b, #7b8ba3);   /* 3:1 or more: field borders must be seen */
  --color-line:      light-dark(#e2e8f0, #26324a);   /* decorative lines */
  --color-accent:    light-dark(#0c4f75, #7dd3fc);
  --color-on-accent: light-dark(#ffffff, #0b1220);
  --color-danger:    light-dark(#b91c1c, #fca5a5);
  --color-on-danger: light-dark(#ffffff, #0b1220);
  --color-focus:     light-dark(#0c4f75, #fde047);
  --tone-info:    light-dark(#0c4f75, #7dd3fc);
  --tone-success: light-dark(#166534, #86efac);
  --tone-warning: light-dark(#854d0e, #fde047);
  --tone-error:   light-dark(#b91c1c, #fca5a5);

  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 1rem; --space-4: 1.5rem;
  --text-sm: 0.875rem; --text-lg: 1.125rem;
  --radius: 0.375rem;
  --control-height: 2.75rem;                       /* 44px: a comfortable touch target */
}
:root[data-theme="light"] { color-scheme: light; }
:root[data-theme="dark"]  { color-scheme: dark; }

body { margin: 0; font-family: system-ui, sans-serif; line-height: 1.5; background: var(--color-bg); color: var(--color-text); }
:focus-visible { outline: 3px solid var(--color-focus); outline-offset: 2px; }
a { color: var(--color-accent); }

/* ===== Form fields ===== */
.field { display: grid; gap: var(--space-1); margin-block-end: var(--space-3); }
.field > label, .group > legend { font-weight: 600; }
.field .hint { color: var(--color-muted); font-size: var(--text-sm); margin: 0; }
.field .error { color: var(--tone-error); font-size: var(--text-sm); margin: 0; }

.input, .select, .textarea {
  font: inherit; color: inherit;
  min-height: var(--control-height);
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  width: 100%; max-width: 28rem; box-sizing: border-box;
}
.textarea { min-height: 6rem; resize: vertical; }
.input:focus-visible, .select:focus-visible, .textarea:focus-visible { outline-offset: 0; border-color: var(--color-focus); }
.input:user-invalid, .textarea:user-invalid, .input[aria-invalid="true"] { border-color: var(--tone-error); border-width: 2px; }
.input:disabled, .select:disabled, .textarea:disabled { opacity: 0.6; cursor: not-allowed; }

/* A select with its own arrow: appearance: none removes the browser's */
.select {
  appearance: none;
  padding-inline-end: 2.5rem;
  background-image: linear-gradient(45deg, transparent 50%, currentColor 50%),
                    linear-gradient(135deg, currentColor 50%, transparent 50%);
  background-position: right 1.25rem center, right 0.9rem center;
  background-size: 0.4rem 0.4rem;
  background-repeat: no-repeat;
}

/* Checkboxes and radios: keep the real control, recolour it */
.check { display: flex; align-items: center; gap: var(--space-2); min-height: var(--control-height); }
.check input { accent-color: var(--color-accent); width: 1.25rem; height: 1.25rem; margin: 0; }
.group { border: 0; padding: 0; margin: 0 0 var(--space-3); }

/* ===== Buttons ===== */
.button {
  --button-bg: var(--color-accent); --button-text: var(--color-on-accent);
  display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2);
  min-height: var(--control-height); padding: 0 var(--space-4);
  font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
  color: var(--button-text); background: var(--button-bg);
  border: 2px solid var(--button-bg); border-radius: var(--radius);
}
.button:hover { filter: brightness(1.1); }
.button.secondary { --button-text: var(--color-accent); background: transparent; }
.button.danger { --button-bg: var(--color-danger); --button-text: var(--color-on-danger); }
.button.small { min-height: 2rem; padding: 0 var(--space-3); font-size: var(--text-sm); }
.button.large { min-height: 3.25rem; padding: 0 2rem; font-size: var(--text-lg); }
.button:disabled { opacity: 0.6; cursor: not-allowed; filter: none; }

/* ===== Cards, alerts, badges, tables ===== */
.card { background: var(--color-surface); border: 1px solid var(--color-line); border-radius: var(--radius); padding: var(--space-3); }
.card > :first-child { margin-top: 0; }
.card > :last-child { margin-bottom: 0; }

.alert {
  --tone: var(--tone-info);
  border: 1px solid var(--tone); border-inline-start-width: 0.375rem; border-radius: var(--radius);
  background: color-mix(in srgb, var(--tone) 10%, var(--color-surface));
  padding: var(--space-2) var(--space-3); margin-block: var(--space-2);
}
.alert > strong { color: var(--tone); }
.alert.success { --tone: var(--tone-success); }
.alert.warning { --tone: var(--tone-warning); }
.alert.error   { --tone: var(--tone-error); }

.badge {
  --tone: var(--color-muted);
  display: inline-block; padding: 0 var(--space-2); border-radius: 999px; font-size: var(--text-sm);
  color: var(--tone); border: 1px solid var(--tone);
  background: color-mix(in srgb, var(--tone) 10%, var(--color-surface));
}
.badge.success { --tone: var(--tone-success); }
.badge.warning { --tone: var(--tone-warning); }
.badge.error   { --tone: var(--tone-error); }

.table { border-collapse: collapse; width: 100%; margin-block: var(--space-3); }
.table caption { text-align: start; font-weight: 600; padding-block-end: var(--space-2); }
.table th, .table td { padding: var(--space-2) var(--space-3); border-bottom: 1px solid var(--color-line); text-align: start; }
.table th { font-size: var(--text-sm); color: var(--color-muted); }
.table .number { text-align: end; font-variant-numeric: tabular-nums; }

/* ===== details and dialog ===== */
.disclosure { border: 1px solid var(--color-line); border-radius: var(--radius); background: var(--color-surface); }
.disclosure > summary { padding: var(--space-2) var(--space-3); cursor: pointer; font-weight: 600; }
.disclosure > :not(summary) { padding: 0 var(--space-3); }

.dialog {
  border: 1px solid var(--color-line); border-radius: var(--radius); padding: var(--space-4);
  background: var(--color-surface); color: var(--color-text); max-width: min(28rem, 90vw);
}
.dialog::backdrop { background: rgb(15 23 42 / 0.6); }
.dialog h2 { margin-top: 0; }
.dialog .actions { display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: var(--space-4); }
```

`index.html` (the `style` element holds only the page's own layout):

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>UI kit</title>
  <link rel="stylesheet" href="kit.css">
  <style>
    /* Page layout only: the components are all in kit.css */
    main { max-width: 60rem; margin: 0 auto; padding: var(--space-4) var(--space-3); }
    section { margin-block-end: var(--space-4); }
    .row { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: center; }
    .grid { display: grid; gap: var(--space-3); grid-template-columns: repeat(auto-fit, minmax(min(16rem, 100%), 1fr)); }
  </style>
</head>
<body>
<main>
  <h1>UI kit</h1>
  <p>Every component, with its states. Switch your system to dark mode to see the dark theme.</p>

  <section aria-labelledby="fields">
    <h2 id="fields">Form fields</h2>
    <div class="grid">
      <div>
        <div class="field">
          <label for="amount">Amount</label>
          <p class="hint" id="amount-hint">In pounds, like 12.50</p>
          <input class="input" id="amount" inputmode="decimal" aria-describedby="amount-hint">
        </div>
        <div class="field">
          <label for="email">Email</label>
          <input class="input" id="email" type="email" value="sam@" aria-invalid="true" aria-describedby="email-error">
          <p class="error" id="email-error">Error: enter an email address like name@example.com</p>
        </div>
        <div class="field">
          <label for="locked">Account number</label>
          <input class="input" id="locked" value="0042" disabled>
        </div>
      </div>
      <div>
        <div class="field">
          <label for="category">Category</label>
          <select class="select" id="category">
            <option>Food</option><option>Transport</option><option>Bills</option>
          </select>
        </div>
        <div class="field">
          <label for="note">Note</label>
          <textarea class="textarea" id="note"></textarea>
        </div>
        <fieldset class="group">
          <legend>Repeat</legend>
          <label class="check"><input type="radio" name="repeat" checked> Never</label>
          <label class="check"><input type="radio" name="repeat"> Every month</label>
        </fieldset>
        <label class="check"><input type="checkbox" checked> Email me a receipt</label>
      </div>
    </div>
  </section>

  <section aria-labelledby="buttons">
    <h2 id="buttons">Buttons</h2>
    <div class="row">
      <button class="button" type="button">Save</button>
      <button class="button secondary" type="button">Cancel</button>
      <button class="button danger" type="button">Delete</button>
      <button class="button" type="button" disabled>Saving...</button>
    </div>
    <div class="row" style="margin-top: var(--space-2)">
      <button class="button small" type="button">Small</button>
      <button class="button" type="button">Normal</button>
      <button class="button large" type="button">Large</button>
      <a class="button secondary" href="#buttons">A link that looks like a button</a>
    </div>
  </section>

  <section aria-labelledby="feedback">
    <h2 id="feedback">Alerts and badges</h2>
    <div class="alert" role="status"><strong>Info:</strong> Your export is being prepared.</div>
    <div class="alert success" role="status"><strong>Saved:</strong> 3 expenses added.</div>
    <div class="alert warning"><strong>Warning:</strong> You've spent 90% of this month's budget.</div>
    <div class="alert error" role="alert"><strong>Error:</strong> The server couldn't be reached. Try again.</div>
    <p class="row">
      <span class="badge">Draft</span>
      <span class="badge success">Paid</span>
      <span class="badge warning">Due soon</span>
      <span class="badge error">Overdue</span>
    </p>
  </section>

  <section aria-labelledby="content">
    <h2 id="content">Cards, tables, details and dialogs</h2>
    <div class="grid">
      <article class="card">
        <h3>This month</h3>
        <p><strong>£412.80</strong> of £600 spent.</p>
      </article>
      <article class="card">
        <h3>Biggest category</h3>
        <p>Food, £168.25</p>
      </article>
    </div>
    <table class="table">
      <caption>Recent expenses</caption>
      <thead><tr><th scope="col">Date</th><th scope="col">Description</th><th scope="col" class="number">Amount</th></tr></thead>
      <tbody>
        <tr><td>2026-12-20</td><td>Groceries</td><td class="number">£48.20</td></tr>
        <tr><td>2026-12-19</td><td>Bus pass</td><td class="number">£65.00</td></tr>
      </tbody>
    </table>
    <details class="disclosure">
      <summary>How are categories chosen?</summary>
      <p>You pick one when you add an expense. You can change it later.</p>
    </details>
    <p><button class="button danger" type="button" onclick="document.getElementById('confirm').showModal()">Delete all expenses</button></p>
    <dialog class="dialog" id="confirm" aria-labelledby="confirm-title">
      <h2 id="confirm-title">Delete all expenses?</h2>
      <p>This removes 132 expenses and can't be undone.</p>
      <form method="dialog" class="actions">
        <button class="button secondary" value="cancel" autofocus>Keep them</button>
        <button class="button danger" value="delete">Delete all</button>
      </form>
    </dialog>
  </section>
</main>
</body>
</html>
```

Checked in Chrome, in both themes:

| | Light | Dark |
|---|---|---|
| axe (WCAG 2.2 AA and best practices) | no problems | no problems |
| Lowest text contrast | 5.46:1 (error alert and badge) | 7.6:1 |
| Field border contrast | 4.55:1 | 5.41:1 |
| Heights: small, normal and large buttons; input; select | 32, 44, 52, 44, 44px | the same |

The amounts in the table use `font-variant-numeric: tabular-nums`, so the digits line up in columns.
:::

> [!CHALLENGE]
> Add **tabs** to the kit: a row of buttons that each show one panel. Build it with HTML and CSS only first (try radios and `:has(:checked)`), then read the ARIA Authoring Practices Guide's tabs pattern and list what a JavaScript version would need: roles, arrow keys, and which tab is selected.

## Quick reference

| You want | Write |
|---|---|
| Fields in the page's font | `input, select, textarea, button { font: inherit; }` |
| Recolour checkboxes, radios, progress | `accent-color: #0c4f75` |
| Remove a control's built-in look | `appearance: none` |
| Red only after the person has tried | `:user-invalid` |
| A comfortable touch target | `min-height: 2.75rem` |
| Variants from one class | `.button.danger { --button-bg: var(--color-danger); }` |
| Digits that line up | `font-variant-numeric: tabular-nums` |
| The layer behind a modal | `dialog::backdrop { background: rgb(15 23 42 / 0.6); }` |
| Announce news / an error | `role="status"` / `role="alert"` |
| A switch | `<input type="checkbox" role="switch">` |

## Self-check

**1.** Why add `font: inherit` to form controls?

:::answer
Form controls don't inherit the page's font by default; browsers give them their own, usually smaller, font.
:::

**2.** What's the difference between `accent-color` and `appearance: none`?

:::answer
`accent-color` recolours the browser's own control and keeps everything it does. `appearance: none` removes its look entirely, so you must style every state yourself.
:::

**3.** What contrast does a text field's border need?

:::answer
At least 3:1 against the background next to it (WCAG's non-text contrast), so people can see where the field is.
:::

**4.** When should a button be an `<a>` and when a `<button>`?

:::answer
`<a href>` when it goes to another page or place; `<button>` when it does something on this page (submit, open a dialog, delete).
:::

**5.** Which button in a delete confirmation dialog should get focus first, and why?

:::answer
The safe one ("Keep them" or "Cancel"), so pressing Enter by habit doesn't delete anything.
:::

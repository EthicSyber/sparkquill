---
title: Accessibility checklist
group: HTML
summary: A practical checklist: text alternatives, keyboard access, visible focus, colour contrast, labels, headings, motion, live regions, and how to test with a keyboard and a screen reader.
---
About one in five people has a disability, and everyone is sometimes on a small screen, in bright sun or using one hand. Accessible pages are better pages.

## The checklist

**Content**

- [ ] Every meaningful image has `alt` text that says what it **shows or does**; decorative images have `alt=""`.
- [ ] Links say where they go ("Download the report", not "click here").
- [ ] The page has one `h1` and headings in order; landmarks (`header`, `nav`, `main`, `footer`) are present.
- [ ] `<html lang="en">` (or the right language) is set.
- [ ] Videos have captions; audio has a transcript.

**Keyboard**

- [ ] Everything works with Tab, Shift+Tab, Enter, Space, the arrow keys and Escape.
- [ ] Focus order follows the visual order; no `tabindex` greater than 0.
- [ ] Focus is always **visible** (`:focus-visible` outline with good contrast).
- [ ] Opening a dialog moves focus into it; closing returns focus to the button that opened it (`<dialog>` + `showModal()` does this).
- [ ] There's a "Skip to content" link.

**Colour and layout**

- [ ] Text contrast is at least 4.5:1 (3:1 for large text and UI borders).
- [ ] Colour isn't the only signal (add an icon or text to red/green states).
- [ ] The page works zoomed to 200% and at 320 px wide without sideways scrolling.
- [ ] Touch targets are at least 24×24 px (44×44 is comfortable).

**Forms**

- [ ] Every input has a `<label>`; groups use `fieldset` + `legend`.
- [ ] Errors are in text, next to the field, linked with `aria-describedby`, and announced.
- [ ] `autocomplete` is set on personal fields.

**Motion and timing**

- [ ] Animations respect `prefers-reduced-motion`.
- [ ] Nothing flashes more than three times a second.
- [ ] Time limits can be extended or turned off.

## ARIA you'll actually use

| Attribute | Use |
|---|---|
| `aria-label="Close"` | name an icon-only button |
| `aria-labelledby="id"` / `aria-describedby="id"` | point to visible text that names / describes something |
| `aria-expanded="true/false"` | on a button that shows or hides something |
| `aria-current="page"` | the current link in a nav |
| `aria-live="polite"` | announce updates (status messages, errors) |
| `aria-hidden="true"` | hide decorative things from screen readers (never on focusable elements) |
| `role="alert"` | announce an urgent message immediately |

## A visually hidden helper

Text for screen readers only:

```css
.visually-hidden {
  position: absolute !important; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0;
}
```

```html
<button><svg aria-hidden="true">…</svg><span class="visually-hidden">Delete item</span></button>
```

## How to test

1. **Keyboard only**: unplug the mouse (or don't touch it) and use the whole page.
2. **Screen reader**: VoiceOver on a Mac (⌘F5) or NVDA on Windows (free). Listen to one full task.
3. **Automated**: Lighthouse in Chrome DevTools, or the axe DevTools extension. They catch roughly a third of issues; the rest needs steps 1 and 2.
4. **Zoom** to 200% and narrow the window to phone width.

The [HTML & CSS track](/tracks/html-css/h18-accessibility-in-practice) has a full lesson on this.

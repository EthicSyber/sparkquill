---
title: "J13: Accessibility for JavaScript"
group: "Part 2: HTML and CSS essentials"
summary: The accessibility rules that JavaScript can break or fix (keyboard access, focus management, live updates, native controls), with links to the full lessons in the HTML & CSS track.
---
## Where this is taught

| You need | Full lesson |
|---|---|
| semantic elements and why they matter | [H2: Text and meaning](/tracks/html-css/h02-text-and-meaning), [H6: Page structure and semantics](/tracks/html-css/h06-page-structure-and-semantics) |
| labels, errors and accessible forms | [H5: Forms and inputs](/tracks/html-css/h05-forms) |
| keyboard, focus, contrast, VoiceOver, ARIA, auditing | [H18: Accessibility in practice](/tracks/html-css/h18-accessibility-in-practice) |

## Where JavaScript can break accessibility

| ❌ | ✅ |
|---|---|
| a `div` with a click handler | a `button`: focusable, works with Enter and Space, announced as a button |
| content that changes with no announcement | a status region (`role="status"`) for messages like "Saved" |
| opening a dialog without moving focus | the `dialog` element's `showModal()`, which manages focus for you |
| removing the focused element | moving focus somewhere sensible first |
| `outline: none` on focus | a visible `:focus-visible` style |

```html run
<!doctype html>
<html lang="en">
<body>
  <div onclick="console.log('div clicked')">I'm a div: try reaching me with Tab</div>
  <button type="button" onclick="console.log('button clicked'); msg.textContent = 'Saved!'">I'm a button: Tab, then press Enter</button>
  <p role="status" id="msg"></p>
</body>
</html>
```

Click in the preview, then press **Tab**: focus skips the `div` and lands on the button. That difference is the whole first rule of ARIA: **use the native element**.

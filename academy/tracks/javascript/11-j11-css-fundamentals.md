---
title: "J11: CSS fundamentals for JavaScript"
group: "Part 2: HTML and CSS essentials"
summary: A recap of the CSS that JavaScript works with (selectors, the cascade, the box model, custom properties), with links to the full lessons in the HTML & CSS track.
---
## Where this is taught

CSS now has its own track. Use this page to check you're ready, and do the linked modules for anything new.

| You need | Full lesson |
|---|---|
| rules, selectors, combinators, pseudo-classes | [H7: CSS basics and selectors](/tracks/html-css/h07-css-basics-and-selectors) |
| the cascade, specificity, inheritance | [H8: The cascade, specificity and inheritance](/tracks/html-css/h08-the-cascade-and-specificity) |
| the box model, `box-sizing` | [H9: The box model](/tracks/html-css/h09-the-box-model) |
| units, colors, typography | [H10: Units, color and typography](/tracks/html-css/h10-units-color-and-typography) |
| custom properties and themes | [H15: Custom properties and theming](/tracks/html-css/h15-custom-properties-and-theming) |

## The parts JavaScript leans on

- **CSS selectors are JavaScript selectors.** `document.querySelector(".card > h2")` uses exactly the syntax from H7.
- **Toggle classes, don't set styles.** Keep the look in CSS and let JavaScript switch a class: `element.classList.toggle("is-open")`.
- **Custom properties** are the bridge for values: `document.documentElement.style.setProperty("--accent", "tomato")`.
- **`hidden`** or a class with `display: none` hides things; you'll choose between them in J14.

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    :root { --accent: seagreen; }
    .card { border: 2px solid var(--accent); padding: 1rem; font-family: system-ui, sans-serif; }
    .card.is-selected { background: var(--accent); color: white; }
  </style>
</head>
<body>
  <div class="card">Click me to toggle a class</div>
  <script>
    const card = document.querySelector(".card");
    card.addEventListener("click", () => {
      card.classList.toggle("is-selected");
      console.log("classes:", card.className);
    });
    document.documentElement.style.setProperty("--accent", "rebeccapurple");
  </script>
</body>
</html>
```

---
title: "J10: HTML essentials for JavaScript"
group: "Part 2: HTML and CSS essentials"
summary: A recap of the HTML that JavaScript depends on (structure, ids and classes, data attributes, forms and buttons), with links to the full lessons in the HTML & CSS track.
---
## Where this is taught

HTML now has its own track. This page lists what JavaScript needs from it, so you can check you're ready for the DOM in J14. If anything here is new, do the linked module first.

| You need | Full lesson |
|---|---|
| the document skeleton, elements, attributes, nesting, how browsers repair HTML | [H1: How a web page works](/tracks/html-css/h01-how-a-web-page-works) |
| headings, paragraphs, lists, `strong`/`em`, `code`, escaping `<` | [H2: Text and meaning](/tracks/html-css/h02-text-and-meaning) |
| links, images, `figure`, URLs | [H3: Links, images and media](/tracks/html-css/h03-links-images-and-media) |
| tables | [H4: Tables](/tracks/html-css/h04-tables) |
| forms, inputs, labels, buttons, validation | [H5: Forms and inputs](/tracks/html-css/h05-forms) |
| landmarks, `nav`, `main`, `dialog`, `details` | [H6: Page structure and semantics](/tracks/html-css/h06-page-structure-and-semantics) |

## The parts JavaScript leans on

- **`id`** for the one element you need to find: `document.getElementById("total")`
- **`class`** for groups of elements: `document.querySelectorAll(".expense")`
- **`data-*` attributes** for values your code reads: `data-id="42"` becomes `element.dataset.id`
- **`button type="button"`** for actions, and **`a href`** for navigation (H3)
- **`form`** and **`name`** attributes on inputs, which the `submit` event and `FormData` use (J16)
- **valid HTML**, because JavaScript sees the repaired DOM, not your file (H1)

```html run
<!doctype html>
<html lang="en">
<body>
  <h1 id="title">Expenses</h1>
  <ul>
    <li class="expense" data-id="1" data-amount="12.50">Lunch</li>
    <li class="expense" data-id="2" data-amount="40.00">Train ticket</li>
  </ul>
  <button type="button" id="sum">Show total</button>
  <script>
    document.getElementById("sum").addEventListener("click", () => {
      const items = document.querySelectorAll(".expense");
      const total = [...items].reduce((sum, li) => sum + Number(li.dataset.amount), 0);
      console.log(`${items.length} expenses, total ${total.toFixed(2)}`);
    });
  </script>
</body>
</html>
```

Press Run, then click the button in the preview. You'll learn every line of that script in J14 and J15.

## Self-check

**Q1.** Why does it matter to JavaScript whether your HTML is valid?

:::answer
JavaScript works on the DOM the browser built, which may differ from your file when the browser repairs invalid HTML. A selector that looks right in your source can then find nothing.
:::

**Q2.** Where does `element.dataset.amount` get its value?

:::answer
From the element's `data-amount` attribute. `dataset` values are always strings, so convert them with `Number()` (J3).
:::

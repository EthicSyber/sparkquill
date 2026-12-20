---
title: "J12: Layout for JavaScript"
group: "Part 2: HTML and CSS essentials"
summary: A recap of layout (normal flow, positioning, flexbox, grid, responsive design) with links to the full lessons in the HTML & CSS track.
---
## Where this is taught

| You need | Full lesson |
|---|---|
| normal flow, `display`, `position`, `z-index` | [H11: Normal flow, display and positioning](/tracks/html-css/h11-flow-display-and-positioning) |
| flexbox | [H12: Flexbox](/tracks/html-css/h12-flexbox) |
| grid | [H13: Grid](/tracks/html-css/h13-grid) |
| media queries, container queries, `clamp()` | [H14: Responsive design](/tracks/html-css/h14-responsive-design) |

## The parts JavaScript leans on

- **Let CSS do layout.** If you're computing positions in JavaScript to place things in rows and columns, flexbox or grid can almost always do it.
- **`position: fixed` and `absolute`** are how menus, toasts and tooltips you show from JavaScript sit above the page.
- **`window.matchMedia("(max-width: 600px)")`** lets JavaScript react to the same breakpoints as your CSS (J15).
- **Reading sizes** with `element.getBoundingClientRect()` forces the browser to calculate layout; doing it in a loop with style changes is a classic slowdown (J22).

> [!HINT]
> For this track you need H11–H14 done before the J18 to-do app, which uses a responsive grid of cards.

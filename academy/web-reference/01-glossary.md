---
title: Web glossary
group: Start here
summary: The words you'll meet in JavaScript, HTML, CSS and the browser, A to Z, in one plain sentence each.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word.

## A–C

| Term | Meaning |
|---|---|
| **accessibility (a11y)** | Making pages usable by everyone, including people using screen readers, keyboards or zoom. See [accessibility](/web-reference/html-accessibility). |
| **API** | A set of functions or URLs one program offers another: the DOM API, the Fetch API, a weather API. |
| **ARIA** | `aria-*` attributes and `role` that describe widgets to assistive technology when HTML alone can't. |
| **array** | An ordered list: `[1, 2, 3]`. See [arrays](/web-reference/js-arrays). |
| **arrow function** | `(a, b) => a + b`: a short function with no own `this`. |
| **async / await** | Syntax for waiting on promises without callback chains. See [promises and async](/web-reference/js-promises-and-async). |
| **attribute** | Extra information on an HTML element: `<img src="x.png" alt="…">`. |
| **block element** | An element that starts on a new line and fills the width (`div`, `p`, `section`). |
| **box model** | Every element is content + padding + border + margin. See [the box model](/web-reference/css-box-model). |
| **breakpoint** | A width where a responsive layout changes, set with a media or container query. |
| **bubbling** | An event travels up from the element that fired it through its ancestors. |
| **cascade** | How CSS picks a winner when several rules set the same property: origin, layers, specificity, order. |
| **callback** | A function you pass to another function to be called later. |
| **class (CSS)** | A reusable label on elements, `class="card"`, matched by `.card`. |
| **class (JS)** | A blueprint for objects: `class Hero { constructor(name) { … } }`. |
| **closure** | A function that remembers the variables around where it was created. |
| **CORS** | The browser rule that blocks reading responses from another origin unless that server allows it. |
| **CSP** | Content Security Policy: a header or meta tag that says which scripts, styles and connections a page may use. |
| **custom property** | A CSS variable: `--accent: teal;` used as `var(--accent)`. |

## D–H

| Term | Meaning |
|---|---|
| **destructuring** | Unpacking values: `const { name, age } = user;`, `const [first] = list;`. |
| **DOM** | Document Object Model: the live tree of objects the browser builds from HTML, which JS reads and changes. See [the DOM](/web-reference/js-dom). |
| **DevTools** | The browser's built-in inspector, console, network and debugger (F12). |
| **event** | Something that happened (a click, a key, a fetch finishing) that code can listen for. |
| **event delegation** | One listener on a parent handles events for many children via bubbling. |
| **falsy** | Values that count as false: `false`, `0`, `-0`, `0n`, `""`, `null`, `undefined`, `NaN`. Everything else is truthy. |
| **fetch** | The built-in function for HTTP requests. See [fetch and JSON](/web-reference/js-fetch-and-json). |
| **flexbox** | One-dimensional CSS layout along a row or a column. See [flexbox](/web-reference/css-flexbox). |
| **grid** | Two-dimensional CSS layout with rows and columns. See [grid](/web-reference/css-grid). |
| **hoisting** | Declarations are processed before code runs: `function` declarations are usable early; `let`/`const` are not (the "temporal dead zone"). |
| **HTTP** | The protocol browsers use to ask servers for resources: methods (GET, POST), status codes, headers. |

## I–M

| Term | Meaning |
|---|---|
| **IIFE** | An immediately invoked function: `(() => { … })()`. Mostly replaced by modules. |
| **inline element** | An element that flows inside text (`a`, `span`, `strong`). |
| **JSON** | JavaScript Object Notation, a text format for data: `{"name": "Ada"}`. |
| **landmark** | A region screen readers can jump to: `header`, `nav`, `main`, `aside`, `footer`. |
| **localStorage** | Key-value strings saved in the browser per origin. See [storage](/web-reference/js-storage). |
| **media query** | `@media (width >= 40rem) { … }`: CSS that applies only in some conditions. |
| **module** | A JS file with `import`/`export`, loaded with `<script type="module">`. See [modules](/web-reference/js-modules). |
| **mutation** | Changing an existing object or array in place (`push`, assignment to a property). |

## N–R

| Term | Meaning |
|---|---|
| **NaN** | "Not a Number", the result of bad maths like `Number("abc")`. `NaN !== NaN`; test with `Number.isNaN`. |
| **npm** | The package registry and tool for JavaScript libraries. |
| **nullish** | `null` or `undefined`. `??` and `?.` only react to nullish values. |
| **origin** | Scheme + host + port, like `https://example.com:443`. Storage and security are per origin. |
| **polyfill** | Code that adds a missing feature to older browsers. |
| **promise** | An object for a value that arrives later: pending, then fulfilled or rejected. |
| **prototype** | The object another object inherits properties from; JS classes are built on prototypes. |
| **pseudo-class / pseudo-element** | `:hover`, `:focus-visible` (a state) / `::before`, `::marker` (a generated part). |
| **reflow (layout)** | The browser recalculating positions after a change; expensive in loops. |
| **rem / em** | Font-relative units: `rem` relative to the root font size, `em` to the element's own. |
| **responsive design** | Layouts that adapt to any screen size. See [responsive design](/web-reference/css-responsive). |
| **rest / spread** | `...` collects the rest (`function f(...args)`) or spreads out (`[...a, ...b]`). |

## S–Z

| Term | Meaning |
|---|---|
| **scope** | Where a variable is visible: block (`let`, `const`), function, module, global. |
| **selector** | The part of a CSS rule that picks elements: `nav a:hover`. See [selectors](/web-reference/css-selectors-and-specificity). |
| **semantic HTML** | Using the element that means what you mean (`button`, `nav`, `h2`) rather than styled `div`s. |
| **specificity** | The score that decides which selector wins: ids beat classes beat elements. |
| **strict equality** | `===`: equal value **and** type, no conversion. Always prefer it to `==`. |
| **template literal** | A string in backticks with `${expression}` placeholders, which can span several lines. |
| **this** | The object a function was called on; depends on how it's called. |
| **truthy** | Any value that isn't falsy. |
| **type coercion** | JS converting a value's type automatically, as in `"5" * 2` → `10`. |
| **undefined vs null** | `undefined`: never set. `null`: deliberately empty. |
| **viewport** | The visible area of the page; `vw`/`vh` units are percentages of it. |
| **XSS** | Cross-site scripting: injected script running in your page. Avoid `innerHTML` with untrusted text; use `textContent`. |

---
title: "J14: The DOM"
group: "Part 3: JavaScript in the browser"
summary: Selecting, reading, creating, changing and removing elements; classes and styles; textContent vs innerHTML and XSS.
decks: [web-dev]
---
## What you'll learn

- The DOM tree, and the `document` object
- Finding elements: `querySelector`, `querySelectorAll`, `closest` and `matches`
- Creating and inserting: `createElement`, `append`, `prepend`, `remove`, `replaceChildren`
- `textContent` against `innerHTML`, and why `innerHTML` with someone else's text is a security hole (XSS)
- Classes, `data-` attributes, other attributes and inline styles
- Rendering a list from an array of data

Part 1 was the language; Part 2 was HTML and CSS. Part 3 joins them: JavaScript that changes the page. When the browser reads your HTML, it builds a tree of objects in memory, the **Document Object Model** (DOM). Every element is an object you can find, read and change, and the screen updates to match.

The examples in this part are ```` ```html run ```` blocks: some HTML, then a `<script>` that works on it. Their output appears below them, and the HTML is shown too.

## The DOM tree

```html run
<main id="app">
  <h1>Shopping list</h1>
  <ul class="items">
    <li>Bread</li>
    <li class="done">Milk</li>
  </ul>
</main>
<script>
  const main = document.querySelector("#app");
  console.log(main.tagName);                         // MAIN
  console.log(main.children.length);                 // 2: the h1 and the ul
  console.log(main.firstElementChild.textContent);   // Shopping list
  const list = main.querySelector(".items");
  console.log(list.parentElement === main);          // true
  for (const li of list.children) console.log(li.textContent, li.className);
</script>
```

`document` is the whole page. Each element is a **node** with a parent, children and siblings: `children` (the child elements), `parentElement`, `firstElementChild`, `nextElementSibling`. You'll rarely walk the tree step by step like this; it's more useful to know it's there when you look at the **Elements** panel in DevTools, which shows the live DOM, not your original HTML.

A script needs the elements to exist before it can find them. Put your `<script>` at the end of the `body`, as here, or in the `head` with `defer` (`<script src="app.js" defer></script>`, from J1), which waits until the HTML has been read.

## Finding elements

`querySelector` takes any CSS selector (H7), and returns the first match, or `null`:

```html run
<ul class="items">
  <li data-id="1">Bread <button type="button">Remove</button></li>
  <li data-id="2" class="done">Milk <button type="button">Remove</button></li>
  <li data-id="3">Eggs <button type="button">Remove</button></li>
</ul>
<script>
  const first = document.querySelector(".items li");          // the first match, or null
  console.log(first.dataset.id);                              // 1
  const all = document.querySelectorAll(".items li");        // every match: a NodeList
  console.log(all.length);                                    // 3
  all.forEach(li => console.log(li.firstChild.textContent.trim()));
  const names = Array.from(all, li => li.firstChild.textContent.trim());
  console.log(names.join(", "));                               // Bread, Milk, Eggs
  console.log(document.querySelector(".missing"));             // null: check before using it
  const button = document.querySelectorAll("button")[2];
  console.log(button.closest("li").dataset.id);                // 3: the nearest li going up
  console.log(button.closest("li").matches(".done"));          // false
</script>
```

- `querySelector(selector)`: the first match, or `null`. Check for `null` before using the result, or you'll get "Cannot read properties of null".
- `querySelectorAll(selector)`: every match, as a **NodeList**. It has `length`, `forEach` and works with `for...of`, but not `map` or `filter`: `Array.from(list, fn)` or `[...list]` turns it into an array.
- `element.closest(selector)`: the element itself or its nearest ancestor that matches. Perfect for "which item was this button in?" (J15 uses it constantly).
- `element.matches(selector)`: `true` if the element matches.
- You can call `querySelector` on any element to search only inside it.

You'll still see `getElementById`, `getElementsByClassName` and `getElementsByTagName` in older code. They work, but `querySelector` does everything they do.

## Creating and inserting

```html run
<ul id="list"><li>Milk</li></ul>
<script>
  const list = document.querySelector("#list");

  const li = document.createElement("li");      // made, but not on the page yet
  li.textContent = "Bread";
  list.append(li);                              // add at the end
  const coffee = document.createElement("li");
  coffee.textContent = "Coffee";
  list.prepend(coffee);                            // add at the start
  console.log([...list.children].map(x => x.textContent));   // ["Coffee", "Milk", "Bread"]

  list.children[1].remove();                    // take Milk out
  console.log([...list.children].map(x => x.textContent));   // ["Coffee", "Bread"]

  const fresh = ["Apples", "Pears"].map(name => {
    const item = document.createElement("li");
    item.textContent = name;
    return item;
  });
  list.replaceChildren(...fresh);               // swap everything in one go
  console.log(list.children.length, list.textContent);        // 2 ApplesPears
</script>
```

- `document.createElement("li")` makes an element that isn't on the page yet.
- `parent.append(...)` adds at the end, `prepend(...)` at the start; `before(...)` and `after(...)` add next to an element. Each takes several elements or strings at once.
- `element.remove()` takes it out.
- `parent.replaceChildren(...items)` removes everything inside and puts the new items in: the simplest way to redraw a list.

**Watch the names:** the first version of this example called its variable `top`, and the browser refused to run the script: "Identifier 'top' has already been declared". Scripts share one global scope with `window`, which already has `top` (also `name`, `status`, `parent` and others). J21's modules have their own scope and avoid this.

## `textContent` and `innerHTML`

`textContent` sets an element's text. `innerHTML` sets its HTML, which the browser parses into elements. When the content comes from a person (a form, a URL, an API, a database), only one of them is safe:

```html run
<p id="safe"></p>
<p id="unsafe"></p>
<script>
  // Imagine this came from a form, a URL or an API: someone else typed it.
  const name = 'Sam <img src="x" onerror="console.log(\'Their code ran on your page!\')">';

  document.querySelector("#safe").textContent = `Hello, ${name}`;   // shown as text
  document.querySelector("#unsafe").innerHTML = `Hello, ${name}`;   // parsed as HTML

  console.log(document.querySelector("#safe").children.length);     // 0: just text
  console.log(document.querySelector("#unsafe").children.length);   // 1: a real img element
</script>
```

The `textContent` version shows the text exactly as typed, tags and all. The `innerHTML` version made a real `img` element, which failed to load, so its `onerror` code ran, and logged "Their code ran on your page!". That's **cross-site scripting** (XSS): someone else's code running on your page, with your page's access. Instead of a log, it could have read what the person typed, or sent requests as them.

The rules:

- Use `textContent` for any text you didn't write yourself.
- Build structure with `createElement` and `append`, and put data in with `textContent` and attributes.
- Use `innerHTML` only with HTML you wrote, never with data in it. (If you ever must show someone's HTML, it needs a sanitiser library, which is beyond this course.)
- A **Content Security Policy** on your site, like the one in ASP.NET A21, blocks inline code such as `onerror="..."` as a second line of defence. The Academy's runner allows it, so you can see the attack happen.

## Classes, data and attributes

```html run
<button type="button" id="save" class="button" data-state="idle" aria-pressed="false">Save</button>
<p id="note" hidden>Saved.</p>
<script>
  const save = document.querySelector("#save");
  save.classList.add("button--busy");
  save.classList.toggle("button--busy");             // off again
  console.log(save.classList.contains("button--busy"), [...save.classList]);   // false ["button"]

  save.dataset.state = "saving";                      // data-state="saving"
  console.log(save.getAttribute("data-state"));       // saving
  save.setAttribute("aria-pressed", "true");
  console.log(save.getAttribute("aria-pressed"));     // true (a string)

  save.style.setProperty("--progress", "40%");        // set a custom property for the CSS to use
  console.log(save.style.getPropertyValue("--progress"));   // 40%

  const note = document.querySelector("#note");
  note.hidden = false;                                // show it: the same as removing the attribute
  console.log(note.hasAttribute("hidden"));           // false
</script>
```

- **`classList`**: `add`, `remove`, `contains`, and `toggle(name)`, or `toggle(name, condition)` to add or remove depending on a true/false value. Prefer changing classes to changing styles: the CSS decides what a class looks like.
- **`dataset`**: the element's `data-` attributes, with names in camelCase (`data-order-id` is `dataset.orderId`). Values are always strings.
- **`getAttribute`, `setAttribute`, `removeAttribute`, `hasAttribute`**: any attribute, including `aria-` ones. Many attributes are also properties (`input.value`, `a.href`, `img.alt`, `el.hidden`).
- **`style`**: inline styles. `style.setProperty("--progress", "40%")` sets a custom property (H15) that the CSS can use, which is how H21's chart gets its bar widths.

## Rendering a list from data

Most interfaces show data: products, messages, expenses. The pattern that keeps it manageable is to keep the data in an array, and **render** the page from it whenever it changes:

```html run
<ul id="books"></ul>
<p id="count" role="status"></p>
<script>
  const books = [
    { title: "Dune", year: 1965 },
    { title: "Kindred", year: 1979 },
    { title: "Piranesi", year: 2020 },
  ];

  function bookItem(book) {
    const li = document.createElement("li");
    li.textContent = `${book.title} (${book.year})`;
    return li;
  }

  function render(list) {
    document.querySelector("#books").replaceChildren(...list.map(bookItem));
    document.querySelector("#count").textContent = `${list.length} books`;
  }

  render(books);
  render(books.filter(b => b.year < 2000));      // render again from a different array
  console.log(document.querySelector("#books").textContent);   // Dune (1965)Kindred (1979)
  console.log(document.querySelector("#count").textContent);   // 2 books
</script>
```

`bookItem` turns one object into one element; `render` draws the whole list. To show something different, change the array (or filter it) and call `render` again. You never have to work out which elements to add or remove. J18 builds a whole app this way.

## Practice

**1. Mark the expensive ones.** Each item in a cart has a `data-price`. Give every item over £5 the class `pricey`, and log how many there are.

:::solution
```html run
<ul id="cart">
  <li data-price="2.50">Tomato seeds</li>
  <li data-price="14.00">Watering can</li>
  <li data-price="6.50">Gloves</li>
</ul>
<style> .pricey { font-weight: 700; } </style>
<script>
  const items = document.querySelectorAll("#cart li");
  for (const li of items) {
    li.classList.toggle("pricey", Number(li.dataset.price) > 5);   // add if true, remove if false
  }
  console.log(document.querySelectorAll("#cart .pricey").length);   // 2
</script>
```

`classList.toggle("pricey", condition)` adds the class when the condition is true and removes it when it's false, so running it again after prices change stays correct. `dataset.price` is a string, so `Number()` converts it.
:::

**2. Spot the hole.** What's wrong with this, and how do you fix it?

```js
card.innerHTML = "<h2>" + user.name + "</h2><p>" + user.bio + "</p>";
```

:::answer
`user.name` and `user.bio` come from a person, so they can contain HTML that runs code (XSS). Build the elements instead: `const h2 = document.createElement("h2"); h2.textContent = user.name;`, the same for the `p`, then `card.replaceChildren(h2, p)`.
:::

**3. A table from data.** Build a table with a header row and one row per object, from `[{ name: "Ada", score: 9 }, ...]`.

:::solution
```html run
<table id="scores"><caption>Quiz scores</caption></table>
<script>
  const scores = [
    { name: "Ada", score: 9 },
    { name: "Grace", score: 10 },
    { name: "Linus", score: 7 },
  ];

  function row(cells, cellTag) {
    const tr = document.createElement("tr");
    for (const text of cells) {
      const cell = document.createElement(cellTag);
      if (cellTag === "th") cell.scope = "col";
      cell.textContent = text;
      tr.append(cell);
    }
    return tr;
  }

  const table = document.querySelector("#scores");
  const head = document.createElement("thead");
  head.append(row(["Name", "Score"], "th"));
  const body = document.createElement("tbody");
  body.append(...scores.map(s => row([s.name, s.score], "td")));
  table.append(head, body);
  console.log(table.rows.length, table.tBodies[0].rows[1].textContent);   // 4 Grace10
</script>
```

A helper, `row`, makes one row of cells. `table.rows` counts every row, including the header. The header cells get `scope="col"` (H4).
:::

## Project: Live product list

> [!PROJECT]
> In `~/CodingLab/javascript/j14/`, show a shop's products from an array:
> 1. Each product as a list item with its name and price, formatted as money.
> 2. A **search box** that filters the list as you type, ignoring upper and lower case.
> 3. A **sort** menu: name A to Z, price low to high, price high to low.
> 4. A count, "Showing 2 of 7 products", that screen readers announce when it changes, and a message when nothing matches.
> 5. Sold-out products marked, and no `innerHTML` anywhere.

:::hint
Keep one `render()` function that reads the search box and the sort menu, filters and sorts the array, and redraws the list. Call it once at the start and again whenever the box or menu changes: `searchBox.addEventListener("input", render)`. (J15 explains events properly.) `toSorted` (J8) sorts a copy, leaving the original order alone.
:::

:::solution Project solution
```html run
<style>
  .shop { font-family: system-ui, sans-serif; max-width: 40rem; }
  .controls { display: flex; flex-wrap: wrap; gap: 0.5rem 1rem; align-items: end; margin-bottom: 1rem; }
  .controls label { display: grid; gap: 0.25rem; font-weight: 600; }
  .controls input, .controls select { font: inherit; padding: 0.4rem; border: 1px solid #64748b; border-radius: 0.25rem; }
  .products { list-style: none; padding: 0; display: grid; gap: 0.5rem; }
  .product { display: flex; justify-content: space-between; gap: 1rem; padding: 0.5rem 0.75rem; border: 1px solid #cbd5e1; border-radius: 0.375rem; }
  .product__name { font-weight: 600; }
  .product__price { font-variant-numeric: tabular-nums; }
  .product--sold-out { color: #475569; }
  .product--sold-out .product__price::after { content: " (sold out)"; }
</style>
<section class="shop" aria-labelledby="shop-title">
  <h1 id="shop-title">Garden shop</h1>
  <div class="controls">
    <label>Search <input type="search" id="search" placeholder="e.g. seeds"></label>
    <label>Sort by
      <select id="sort">
        <option value="name">Name, A to Z</option>
        <option value="price-asc">Price, low to high</option>
        <option value="price-desc">Price, high to low</option>
      </select>
    </label>
  </div>
  <p id="count" role="status"></p>
  <ul class="products" id="products"></ul>
</section>
<script>
  const products = [
    { id: 1, name: "Tomato seeds", price: 2.5, inStock: true },
    { id: 2, name: "Watering can", price: 14, inStock: true },
    { id: 3, name: "Trowel", price: 8.99, inStock: false },
    { id: 4, name: "Basil seeds", price: 2.25, inStock: true },
    { id: 5, name: "Gardening gloves", price: 6.5, inStock: true },
    { id: 6, name: "Compost, 40 litres", price: 7.75, inStock: true },
    { id: 7, name: "Seed trays (set of 5)", price: 5, inStock: false },
  ];

  const money = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });
  const searchBox = document.querySelector("#search");
  const sortSelect = document.querySelector("#sort");
  const list = document.querySelector("#products");
  const count = document.querySelector("#count");

  const sorters = {
    "name": (a, b) => a.name.localeCompare(b.name),
    "price-asc": (a, b) => a.price - b.price,
    "price-desc": (a, b) => b.price - a.price,
  };

  function productItem(product) {
    const li = document.createElement("li");
    li.className = "product";
    li.classList.toggle("product--sold-out", !product.inStock);
    li.dataset.id = product.id;

    const name = document.createElement("span");
    name.className = "product__name";
    name.textContent = product.name;           // textContent: names are data, never HTML

    const price = document.createElement("span");
    price.className = "product__price";
    price.textContent = money.format(product.price);

    li.append(name, price);
    return li;
  }

  function render() {
    const query = searchBox.value.trim().toLowerCase();
    const shown = products
      .filter(p => p.name.toLowerCase().includes(query))
      .toSorted(sorters[sortSelect.value]);

    if (shown.length === 0) {
      const empty = document.createElement("li");
      empty.textContent = `Nothing matches "${searchBox.value.trim()}".`;
      list.replaceChildren(empty);
    } else {
      list.replaceChildren(...shown.map(productItem));
    }
    count.textContent = `Showing ${shown.length} of ${products.length} products`;
  }

  searchBox.addEventListener("input", render);    // J15 covers events in full
  sortSelect.addEventListener("change", render);
  render();
  console.log(count.textContent);
</script>
```

Checked in Chrome:

| Action | List | Count |
|---|---|---|
| Page loads | 7 products, A to Z, starting "Basil seeds £2.25" | Showing 7 of 7 products |
| Type "seeds" | Basil seeds, Tomato seeds | Showing 2 of 7 products |
| Then sort high to low | Tomato seeds £2.50, Basil seeds £2.25 | Showing 2 of 7 products |
| Type "SEED" | 3 products (Seed trays too) | Showing 3 of 7 products |
| Type "spade" | Nothing matches "spade". | Showing 0 of 7 products |
| Type `<img src=x onerror=alert(1)>` | the text, shown as typed; no `img` element made | Showing 0 of 7 products |

`Intl.NumberFormat` formats `14` as "£14.00". The count is a `role="status"` region (H18), so screen readers announce each new count without moving focus.
:::

> [!CHALLENGE]
> Add an "In stock only" checkbox, and highlight the part of each name that matches the search (wrap it in a `<mark>`) without using `innerHTML`.

## Quick reference

| You want | Write |
|---|---|
| The first match | `document.querySelector(".card")` |
| Every match | `document.querySelectorAll("li")` |
| As an array | `[...nodeList]` or `Array.from(nodeList)` |
| The nearest ancestor that matches | `el.closest("li")` |
| A new element | `document.createElement("li")` |
| Add at the end / start | `parent.append(a, b)` / `parent.prepend(a)` |
| Replace everything inside | `parent.replaceChildren(...items)` |
| Remove | `el.remove()` |
| Text (safe) | `el.textContent = text` |
| Classes | `el.classList.add / remove / toggle(name, condition) / contains` |
| `data-` attributes | `el.dataset.orderId` (for `data-order-id`) |
| Any attribute | `el.setAttribute("aria-expanded", "true")` |
| A CSS custom property | `el.style.setProperty("--share", "40%")` |
| Show or hide | `el.hidden = true` |

## Self-check

**1.** What does `querySelector` return when nothing matches?

:::answer
`null`. Using a property of it then throws "Cannot read properties of null", so check first, or use `?.`.
:::

**2.** Why can't you call `map` on the result of `querySelectorAll`?

:::answer
It's a NodeList, not an array. It has `forEach` and works with `for...of`; `[...list]` or `Array.from(list)` makes a real array.
:::

**3.** Why is `el.innerHTML = userText` dangerous?

:::answer
The browser parses the text as HTML, so text containing tags can create elements that run code (cross-site scripting). `textContent` shows it as plain text.
:::

**4.** What does `classList.toggle("open", isOpen)` do?

:::answer
Adds the class `open` when `isOpen` is true and removes it when it's false.
:::

**5.** In the render pattern, what do you do when the data changes?

:::answer
Change the array (or compute a filtered or sorted copy) and call `render()` again, which redraws the list from the data.
:::

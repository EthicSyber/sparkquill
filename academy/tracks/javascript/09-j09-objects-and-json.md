---
title: "J9: Objects and JSON"
group: "Part 1: Language foundations"
summary: Object literals, properties and methods, destructuring, spread, references, Object.keys/entries, optional chaining, and JSON.
decks: [web-dev]
---
## What you'll learn

- Object literals, dot and bracket access, and computed keys
- Adding, changing and deleting properties, and checking whether one exists
- Shorthand properties and methods
- Destructuring with defaults and new names, and spread for copies and updates
- Objects are references: what that means for copying and comparing
- `Object.keys`, `values`, `entries`, `fromEntries` and `Object.groupBy`
- `JSON.stringify` and `JSON.parse`, and what JSON can't hold

## Object literals

An object groups related values under names. Each name-value pair is a **property**:

```js run
const book = {
  title: "Dune",
  author: "Frank Herbert",
  year: 1965,
  tags: ["sci-fi", "classic"],
  "page count": 412,            // a key with a space needs quotes
};

console.log(book.title, book.year);         // Dune 1965
console.log(book["page count"]);            // 412: bracket access for awkward keys
const field = "author";
console.log(book[field]);                   // Frank Herbert: bracket access with a variable
console.log(book.publisher);                // undefined: a missing property isn't an error
console.log(book.tags.length, book.tags[0]);  // 2 sci-fi
```

- **Dot access** (`book.title`) is the everyday form.
- **Bracket access** (`book["page count"]`, `book[field]`) is for keys that aren't valid names, and for keys held in a variable.
- Reading a property that isn't there gives `undefined`. Reading a property **of** `undefined` throws, which is where `?.` from J4 comes in: `book.publisher?.name`.

Keys are always strings (or symbols). Even `{ 1: "one" }` has the key `"1"`.

### Computed keys

To use a variable's **value** as a key in a literal, put it in square brackets:

```js run
const lang = "fr";
const greeting = { [lang]: "bonjour", [`${lang}-CA`]: "allô" };
console.log(greeting);           // { fr: "bonjour", fr-CA: "allô" }
```

## Adding, changing and deleting

```js run
const user = { name: "Ada" };
user.email = "ada@example.com";   // add
user.name = "Ada L.";             // change
user.age = 36;
delete user.age;                  // remove
console.log(user);

console.log("email" in user, Object.hasOwn(user, "email"));   // true true
console.log("toString" in user, Object.hasOwn(user, "toString"));   // true false
console.log(user.age === undefined);                           // true
```

To check whether a property exists, use `Object.hasOwn(obj, key)`. `in` also says yes for properties every object **inherits**, such as `toString` (J20 explains where they come from), and testing `=== undefined` can't tell "missing" from "present but set to `undefined`".

> [!PITFALL]
> `const` doesn't freeze an object: `const user = {}; user.name = "x";` is fine. `const` only stops `user` from being pointed at a different object. If you need an object nobody can change, `Object.freeze(obj)` stops changes to its top level.

## Shorthand properties and methods

When a property's name matches a variable's, you can write it once. Functions stored on an object are called **methods**, and have their own shorthand:

```js run
const name = "Lin";
const score = 42;
const player = {
  name,                 // same as name: name
  score,
  describe() {          // same as describe: function () { … }
    return `${this.name} has ${this.score} points`;
  },
  addPoints(n) {
    this.score += n;
  },
};
player.addPoints(8);
console.log(player.describe());   // Lin has 50 points
```

Inside a method, `this` is the object the method was called on, so `player.describe()` reads `player.name`. That's all you need for now; `this` has some surprises, which J20 sorts out.

## Destructuring

Destructuring pulls properties out into variables in one line. You can rename them and give defaults:

```js run
const settings = { theme: "dark", fontSize: 14, user: { name: "Ada", city: "London" } };

const { theme, fontSize } = settings;
console.log(theme, fontSize);                     // dark 14

const { theme: mode, language = "en" } = settings;   // rename; default if missing
console.log(mode, language);                      // dark en

const { user: { city } } = settings;              // reach into a nested object
console.log(city);                                // London

const { theme: _, ...rest } = settings;           // everything except theme
console.log(rest);                                // { fontSize: 14, user: { name: "Ada", city: "London" } }
```

It's especially handy in a function's parameters. Callers pass one object and can leave options out, in any order:

```js run
function createButton({ label, size = "medium", disabled = false } = {}) {
  return `<button class="${size}"${disabled ? " disabled" : ""}>${label}</button>`;
}
console.log(createButton({ label: "Save" }));
console.log(createButton({ disabled: true, label: "Delete", size: "small" }));
console.log(createButton());     // works thanks to "= {}": label is undefined
```

An "options object" like this is far easier to read at the call than `createButton("Delete", "small", true)`, where nobody remembers what `true` means.

## Spread: copies and updates

Spread (`...`) copies an object's properties into a new object. Later properties win, which makes it the standard way to build an **updated copy**:

```js run
const defaults = { theme: "light", fontSize: 14, sound: true };
const saved = { theme: "dark" };
const prefs = { ...defaults, ...saved };      // saved overrides defaults
console.log(prefs);                           // { theme: "dark", fontSize: 14, sound: true }

const contact = { id: 1, name: "Sam", phone: "555-0100" };
const updated = { ...contact, phone: "555-0199" };
console.log(contact.phone, updated.phone);    // 555-0100 555-0199: the original is untouched
```

Like array spread, it's a **shallow** copy. Nested objects are shared, so to change something nested you spread each level you change:

```js run
const state = { user: { name: "Ada", prefs: { theme: "light" } }, count: 1 };
const next = {
  ...state,
  user: { ...state.user, prefs: { ...state.user.prefs, theme: "dark" } },
};
console.log(state.user.prefs.theme, next.user.prefs.theme);   // light dark
console.log(state.count === next.count);                      // true: untouched parts are shared
```

## Objects are references

A variable holding an object holds a **reference** to it, not the object itself. Assigning it, or passing it to a function, shares the same object:

```js run
const a = { n: 1 };
const b = a;              // the same object, two names
b.n = 2;
console.log(a.n);         // 2

const c = { n: 2 };
console.log(a === b, a === c);   // true false: === compares identity, not contents

function rename(person) {
  person.name = "changed";       // changes the caller's object
}
const p = { name: "Ada" };
rename(p);
console.log(p.name);             // changed
```

`===` on objects asks "is this the **same** object?", not "do they look the same?". Two separate objects with identical properties are never `===`. To compare contents, compare the properties you care about. (A quick, limited trick is to compare `JSON.stringify` of both, but it fails when the keys are in a different order.)

## Looping over objects

```js run
const stock = { apples: 4, pears: 0, plums: 12 };

console.log(Object.keys(stock));      // ["apples", "pears", "plums"]
console.log(Object.values(stock));    // [4, 0, 12]
console.log(Object.entries(stock));   // [["apples", 4], ["pears", 0], ["plums", 12]]

for (const [fruit, count] of Object.entries(stock)) {
  console.log(`${fruit}: ${count}`);
}

const total = Object.values(stock).reduce((sum, n) => sum + n, 0);
const inStock = Object.fromEntries(Object.entries(stock).filter(([, n]) => n > 0));
console.log(total, inStock);          // 16 { apples: 4, plums: 12 }
```

`Object.entries` turns an object into an array of `[key, value]` pairs, so every array method from J8 works on objects too. `Object.fromEntries` turns pairs back into an object. Together they're the way to "map" or "filter" an object.

### Grouping

`Object.groupBy` sorts items into groups by a key you compute:

```js run
const people = [
  { name: "Ada", city: "London" },
  { name: "Lin", city: "Taipei" },
  { name: "Sam", city: "London" },
];
const byCity = Object.groupBy(people, (p) => p.city);
console.log(Object.keys(byCity));                    // ["London", "Taipei"]
console.log(byCity.London.map((p) => p.name));       // ["Ada", "Sam"]

const byInitial = Object.groupBy(people, (p) => p.name[0]);
console.log(Object.entries(byInitial).map(([k, list]) => `${k}: ${list.length}`).join(", "));
```

## JSON

**JSON** (JavaScript Object Notation) is a text format for data, based on JavaScript's literal syntax. It's how web apps send data to servers, how APIs reply, and how many apps save settings. `JSON.stringify` turns a value into JSON text; `JSON.parse` turns JSON text back into a value:

```js run
const order = { id: 7, items: ["tea", "cake"], paid: true, note: null };

const text = JSON.stringify(order);
console.log(text);                       // {"id":7,"items":["tea","cake"],"paid":true,"note":null}
console.log(typeof text);                // string

console.log(JSON.stringify(order, null, 2));   // pretty-printed, 2-space indent

const back = JSON.parse(text);
console.log(back.items[1], back === order);    // cake false: a brand-new object
```

JSON is stricter than JavaScript: keys must be in **double quotes**, strings too, and there are no comments, trailing commas or `undefined`. `JSON.parse` throws on anything else, so wrap it when the text comes from outside:

```js run
function parseOrNull(text) {
  try {
    return JSON.parse(text);
  } catch (error) {
    console.log("bad JSON:", error.name);
    return null;
  }
}
console.log(parseOrNull('{"ok": true}'));
console.log(parseOrNull("{ok: true}"));          // keys need double quotes
console.log(parseOrNull('{"a": 1,}'));           // no trailing commas
```

### What JSON can't hold

`stringify` quietly changes or drops anything JSON has no way to write:

```js run
const tricky = {
  when: new Date("2026-12-22T09:30:00Z"),
  missing: undefined,
  fn() { return 1; },
  big: NaN,
  tags: new Set(["a", "b"]),
  lookup: new Map([["x", 1]]),
};
console.log(JSON.stringify(tricky));
// {"when":"2026-12-22T09:30:00.000Z","big":null,"tags":{},"lookup":{}}

const back = JSON.parse(JSON.stringify(tricky));
console.log(typeof back.when);            // string: dates come back as text
```

- **Dates** become ISO text and come back as strings; turn them back with `new Date(text)`.
- **`undefined` and functions** vanish from objects (in arrays they become `null`).
- **`NaN` and `Infinity`** become `null`.
- **Map and Set** become `{}`, losing everything. Convert first: `[...set]`, `Object.fromEntries(map)`.
- **BigInt** and objects that refer to themselves make `stringify` throw.

That's why `JSON.parse(JSON.stringify(x))` is a poor deep copy: use `structuredClone`, which keeps dates, Maps and Sets.

> [!WARNING]
> JSON from outside your program (a file someone uploads, an API, `localStorage` someone could edit) is untrusted. `JSON.parse` is safe in itself (it never runs code, unlike the old trick of using `eval`), but the result can have any shape. Check that the fields you need exist and have the right types before you use them, and never copy unknown keys straight into your own objects.

## Practice

**1.** Predict, then run:

```js run
const a = { x: 1, y: { z: 2 } };
const b = { ...a };
b.x = 10;
b.y.z = 20;
console.log(a.x, a.y.z, a === b, a.y === b.y);

const { x, w = 5, ...others } = a;
console.log(x, w, others);
console.log(JSON.stringify({ k: undefined, n: [undefined, 1] }));
```

:::answer
`1 20 false true`: spread copies the top level, so `x` is separate, but `y` is the same nested object in both. Then `1 5 { y: { z: 20 } }`: `w` isn't in `a`, so it takes its default. Finally `{"n":[null,1]}`: an `undefined` property is dropped, but in an array it becomes `null` to keep the positions.
:::

**2.** Write `invert(obj)` that swaps keys and values, so `invert({ a: "x", b: "y" })` is `{ x: "a", y: "b" }`.

:::hint
`Object.entries`, then `map` each `[key, value]` pair to `[value, key]`, then `Object.fromEntries`.
:::

:::solution
```js run
const invert = (obj) => Object.fromEntries(Object.entries(obj).map(([key, value]) => [value, key]));
console.log(invert({ a: "x", b: "y" }));
console.log(invert({ red: "#f00", crimson: "#f00" }));
```

```text
{ x: "a", y: "b" }
{ #f00: "crimson" }
```

When two keys share a value, the later one wins, because an object can't have two properties with the same name.
:::

**3.** Write `pick(obj, keys)` that returns a new object with only the listed keys (skipping any the object doesn't have), and `omit(obj, keys)` that returns everything except them. Use them to build a safe "public profile" from a user record.

:::solution
```js run
const pick = (obj, keys) => Object.fromEntries(keys.filter((k) => Object.hasOwn(obj, k)).map((k) => [k, obj[k]]));
const omit = (obj, keys) => Object.fromEntries(Object.entries(obj).filter(([k]) => !keys.includes(k)));

const user = { id: 7, name: "Ada", email: "ada@example.com", passwordHash: "$2b$12$…", role: "admin" };
console.log(pick(user, ["id", "name", "avatar"]));
console.log(omit(user, ["passwordHash", "email"]));
```

```text
{ id: 7, name: "Ada" }
{ id: 7, name: "Ada", role: "admin" }
```

For anything you send out, such as an API response, prefer `pick`: it lists what is allowed, so a field added to the user record later (a new secret, say) stays private unless someone adds it on purpose. `omit` lists what's forbidden, and forgets anything new.
:::

## Project: Contact book

> [!PROJECT]
> This is the capstone of Part 1. Build a contact book in the page that stores contacts as an array of objects (`id`, `name`, `email`, `phone`, `group`) and lets you:
>
> - **add** a contact from a form, with a little validation (a name, and an email containing `@`)
> - **edit** a contact's details and **delete** contacts
> - **search** by name or email as you type, ignoring case and accents
> - show contacts **grouped** by group, A to Z within each
> - **export** the book as pretty JSON into a text box, and **import** it back, rejecting anything that isn't a valid list of contacts
>
> Keep the data logic in pure functions that take the contacts and return a new array, and keep the page code separate.

:::hint
Write the data functions first and test them in the console: `addContact(list, fields)`, `updateContact(list, id, changes)`, `deleteContact(list, id)`, `search(list, query)`. Each returns a **new** array: `[...list, contact]`, `list.map(...)` with spread for the changed one, and `list.filter(...)`.
:::

:::hint
For import, check the parsed value carefully: it must be an array, and every item must have a string `name` and `email`. Copy only the fields you know (as `pick` does in practice 3) so unexpected keys don't sneak in. Running each item through `addContact` gives imports the same rules as the form. For search, `normalize("NFD").replace(/\p{Diacritic}/gu, "")` strips accents.
:::

:::solution Project solution
```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; padding: 16px; }
    form { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)) auto; gap: 6px; align-items: end; }
    label { display: grid; font-size: 0.85rem; }
    input, select, button, textarea { font: inherit; padding: 4px 6px; }
    h2 { font-size: 1rem; margin: 14px 0 4px; }
    ul { list-style: none; padding: 0; margin: 0; }
    li { display: flex; gap: 8px; align-items: center; padding: 3px 0; border-bottom: 1px solid #eee; }
    li span { flex: 1; }
    .error { color: #b3261e; }
    textarea { width: 100%; box-sizing: border-box; height: 7rem; font-family: ui-monospace, monospace; font-size: 0.8rem; }
  </style>
</head>
<body>
  <form id="add">
    <label>Name <input name="name" required></label>
    <label>Email <input name="email" type="email" required></label>
    <label>Phone <input name="phone"></label>
    <label>Group
      <select name="group"><option>Friends</option><option>Family</option><option>Work</option></select>
    </label>
    <button>Add</button>
  </form>
  <p id="message" role="status"></p>
  <label>Search <input id="search" type="search"></label>
  <div id="list"></div>
  <p><button type="button" id="export">Export JSON</button> <button type="button" id="import">Import JSON</button></p>
  <textarea id="json" aria-label="Contacts as JSON"></textarea>

  <script>
    // ----- Data: pure functions that return new arrays -----
    const GROUPS = ["Friends", "Family", "Work"];

    function validate({ name, email }) {
      if (typeof name !== "string" || name.trim() === "") return "A name is required.";
      if (typeof email !== "string" || !email.includes("@")) return "The email needs an @.";
      return null;
    }

    function clean(fields) {
      return {
        name: String(fields.name).trim(),
        email: String(fields.email).trim().toLowerCase(),
        phone: String(fields.phone ?? "").trim(),
        group: GROUPS.includes(fields.group) ? fields.group : "Friends",
      };
    }

    function addContact(list, fields) {
      const problem = validate(fields);
      if (problem) return { list, error: problem };
      if (list.some((c) => c.email === fields.email.trim().toLowerCase())) return { list, error: "That email is already in the book." };
      const id = Math.max(0, ...list.map((c) => c.id)) + 1;
      return { list: [...list, { id, ...clean(fields) }], error: null };
    }

    function updateContact(list, id, changes) {
      const current = list.find((c) => c.id === id);
      if (!current) return { list, error: `No contact ${id}.` };
      const merged = { ...current, ...changes };
      const problem = validate(merged);
      if (problem) return { list, error: problem };
      return { list: list.map((c) => (c.id === id ? { id, ...clean(merged) } : c)), error: null };
    }

    const deleteContact = (list, id) => list.filter((c) => c.id !== id);

    const fold = (s) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
    function search(list, query) {
      const q = fold(query.trim());
      return q ? list.filter((c) => fold(c.name).includes(q) || c.email.includes(q)) : list;
    }

    function grouped(list) {
      const groups = Object.groupBy(list, (c) => c.group);
      return GROUPS.filter((g) => groups[g])
        .map((g) => [g, groups[g].toSorted((a, b) => a.name.localeCompare(b.name))]);
    }

    const toJson = (list) => JSON.stringify(list, null, 2);

    function fromJson(text) {
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        return { error: "That isn't valid JSON." };
      }
      if (!Array.isArray(data)) return { error: "Expected a list of contacts." };
      let list = [];
      for (const [i, item] of data.entries()) {
        if (typeof item !== "object" || item === null) return { error: `Item ${i + 1} isn't a contact.` };
        const result = addContact(list, item);       // same rules as the form, and only known fields
        if (result.error) return { error: `Item ${i + 1}: ${result.error}` };
        list = result.list;
      }
      return { list };
    }

    // ----- Self-test in the console -----
    let t = [];
    t = addContact(t, { name: "Émile Zola", email: "emile@example.com", group: "Work" }).list;
    t = addContact(t, { name: "Ada Lovelace", email: "ADA@example.com ", phone: "555-0100", group: "Friends" }).list;
    t = addContact(t, { name: "Lin", email: "lin@example.com", group: "Family" }).list;
    t = addContact(t, { name: "Sam", email: "sam@example.com", group: "Friends" }).list;
    console.log(addContact(t, { name: "", email: "x@example.com" }).error);
    console.log(addContact(t, { name: "Ada again", email: "ada@example.com" }).error);
    t = updateContact(t, 3, { phone: "555-0123" }).list;
    t = deleteContact(t, 4);
    console.log(search(t, "emile").map((c) => c.name), search(t, "EXAMPLE").length);
    console.log(grouped(t).map(([g, cs]) => `${g}: ${cs.map((c) => c.name).join(", ")}`).join(" | "));
    const roundTrip = fromJson(toJson(t)).list;
    console.log(JSON.stringify(roundTrip) === JSON.stringify(t));
    console.log(fromJson("{oops").error, "/", fromJson('{"name":"x"}').error, "/", fromJson('[{"name":"x","email":"nope"}]').error);
    console.log(fromJson('[{"name":"Eve","email":"eve@example.com","isAdmin":true}]').list);

    // ----- Page (DOM and events come in J14 and J15) -----
    let contacts = t;
    const $ = (id) => document.getElementById(id);
    const say = (text, isError = false) => { $("message").textContent = text; $("message").className = isError ? "error" : ""; };

    function render() {
      const box = $("list");
      box.replaceChildren();
      for (const [group, people] of grouped(search(contacts, $("search").value))) {
        const h = document.createElement("h2");
        h.textContent = `${group} (${people.length})`;
        const ul = document.createElement("ul");
        for (const c of people) {
          const li = document.createElement("li");
          const span = document.createElement("span");
          span.textContent = `${c.name} · ${c.email}${c.phone ? " · " + c.phone : ""}`;
          const edit = document.createElement("button");
          edit.textContent = "Edit phone";
          edit.addEventListener("click", () => {
            const phone = prompt(`New phone for ${c.name}`, c.phone);
            if (phone === null) return;
            const result = updateContact(contacts, c.id, { phone });
            if (result.error) return say(result.error, true);
            contacts = result.list;
            render();
          });
          const del = document.createElement("button");
          del.textContent = "Delete";
          del.addEventListener("click", () => { contacts = deleteContact(contacts, c.id); say(`Deleted ${c.name}.`); render(); });
          li.append(span, edit, del);
          ul.append(li);
        }
        box.append(h, ul);
      }
    }

    $("add").addEventListener("submit", (event) => {
      event.preventDefault();
      const fields = Object.fromEntries(new FormData(event.target));
      const result = addContact(contacts, fields);
      if (result.error) return say(result.error, true);
      contacts = result.list;
      event.target.reset();
      say(`Added ${fields.name}.`);
      render();
    });
    $("search").addEventListener("input", render);
    $("export").addEventListener("click", () => { $("json").value = toJson(contacts); say("Exported."); });
    $("import").addEventListener("click", () => {
      const result = fromJson($("json").value);
      if (result.error) return say(result.error, true);
      contacts = result.list;
      say(`Imported ${contacts.length} contact${contacts.length === 1 ? "" : "s"}.`);
      render();
    });
    render();
  </script>
</body>
</html>
```

The console self-test prints:

```text
A name is required.
That email is already in the book.
["Émile Zola"] 3
Friends: Ada Lovelace | Family: Lin | Work: Émile Zola
true
That isn't valid JSON. / Expected a list of contacts. / Item 1: The email needs an @.
[{ id: 1, name: "Eve", email: "eve@example.com", phone: "", group: "Friends" }]
```

The data functions never change the array they're given: `addContact` returns `[...list, contact]`, `updateContact` uses `map` with spread for the one contact that changes, and `deleteContact` uses `filter`. That's why the self-test can build up a book step by step, and why undo (the challenge) is easy. `clean` is the one place that decides what a contact looks like: it trims, lower-cases emails and falls back to a known group.

Import reuses `addContact` for every item, so imported data obeys exactly the same rules as the form, and only the five known fields survive: Eve's `isAdmin` key is dropped. That's the warning from earlier in practice: never trust the shape of parsed JSON, and never copy unknown keys into your own objects. The page builds every list item with `textContent`, so a contact named `<img src=x onerror=alert(1)>` shows up as harmless text.
:::

> [!CHALLENGE]
> Add an undo button. Because every data function returns a new array instead of changing the old one, undo can be as simple as keeping a list of earlier arrays and going back to the previous one. Then make the search also match phone numbers, ignoring spaces and dashes.

## Quick reference

| Task | Code |
|---|---|
| read a property | `obj.name`, `obj["page count"]`, `obj[key]` |
| read safely | `obj.address?.city` |
| does it have the key? | `Object.hasOwn(obj, "key")` |
| remove a property | `delete obj.key` |
| variable as a key | `{ [key]: value }` |
| unpack | `const { a, b: renamed, c = 1, ...rest } = obj;` |
| options parameter | `function f({ size = "m" } = {}) { … }` |
| updated copy | `{ ...obj, phone: "555" }` |
| merge, later wins | `{ ...defaults, ...saved }` |
| keys / values / pairs | `Object.keys(o)`, `Object.values(o)`, `Object.entries(o)` |
| pairs back to an object | `Object.fromEntries(pairs)` |
| group a list | `Object.groupBy(list, (x) => x.city)` |
| to JSON / pretty | `JSON.stringify(v)`, `JSON.stringify(v, null, 2)` |
| from JSON | `JSON.parse(text)` inside `try`/`catch` |
| deep copy | `structuredClone(obj)` |

## Self-check

**Q1.** When must you use bracket access instead of dot access?

:::answer
When the key isn't a valid name (it has a space or a dash, or starts with a digit), and when the key is held in a variable: `obj[key]`. `obj.key` always means the property literally named `"key"`.
:::

**Q2.** Why is `{ a: 1 } === { a: 1 }` false?

:::answer
`===` on objects compares identity: whether both sides are the very same object. These are two separate objects that happen to have the same contents.
:::

**Q3.** What happens to a `Date`, `undefined` and a `Map` when you `JSON.stringify` an object holding them?

:::answer
The date becomes an ISO text string (and stays a string after `JSON.parse`), the `undefined` property is dropped, and the Map becomes `{}`, losing its contents. JSON only knows objects, arrays, strings, numbers, booleans and `null`.
:::

**Q4.** Why check the shape of data from `JSON.parse` even though parsing succeeded?

:::answer
Parsing only proves the text is valid JSON; the result can still be any shape, with missing fields, wrong types or unexpected keys. Data from outside is untrusted, so check the fields you rely on and copy only the ones you know before using it.
:::

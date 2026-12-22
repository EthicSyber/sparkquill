---
title: "J18: Building a small app"
group: "Part 3: JavaScript in the browser"
summary: State, rendering, events and storage together: structure a vanilla JS app without a framework.
decks: [web-dev]
---
## What you'll learn

- Keeping everything the app knows in **one state object**, and drawing the page from it
- Splitting code into data and logic, view, and events, so each part is simple
- Event delegation for actions on list items
- Saving state, and working out counts and filtered lists instead of storing them
- Putting keyboard focus back after the page is redrawn

J14 to J17 covered the pieces: changing the page, events, forms and storage. This module puts them together into a complete app, and shows a way of organising it that stays manageable as it grows. It's the same idea that frameworks such as React, Vue and Svelte are built on, so it's worth knowing even if you use one later.

## State, then render

The tempting way to build a page is to change bits of it as things happen: add an `li` here, update a count there. That works until two parts of the page disagree, and then it's hard to know which is right. The alternative is a **single source of truth**:

```html run
<p id="summary"></p>
<ul id="list"></ul>
<script>
  // 1. State: everything the page needs to know, in one place.
  const state = { items: ["Seeds"] };

  // 2. Render: build the page from the state. It never reads from the page.
  function render() {
    document.querySelector("#summary").textContent = `${state.items.length} on the list`;
    const items = state.items.map(text => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    });
    document.querySelector("#list").replaceChildren(...items);
  }

  // 3. Changes: update the state, then render.
  function addItem(text) {
    state.items = [...state.items, text];
    render();
  }

  render();
  addItem("Compost");
  addItem("Twine");
  console.log(document.querySelector("#summary").textContent);   // 3 on the list
  console.log(document.querySelectorAll("#list li").length);      // 3
</script>
```

1. **State** is an object holding everything the page needs to know.
2. **`render()`** builds the page from the state. It never reads what's on the page to decide what to show.
3. **Every change** updates the state, then calls `render()`.

The page can't disagree with the state, because it's always rebuilt from it. To find a bug, look at the state: if it's right, the bug is in `render`; if it's wrong, it's in whatever changed it.

Rebuilding a whole list on every change sounds slow, but in Chrome, ticking one box in the project with 300 jobs on the list (saving and redrawing everything) took about 15 milliseconds, too quick to notice. Frameworks add clever ways to change only what's different, which matters for big pages; the idea is the same.

## Data, logic and the page, kept apart

The code that decides *what happens* (add a todo, mark it done, which ones to show) doesn't need the page at all. Writing it as **pure functions**, which take values and return new ones without changing anything else, makes it simple to understand and test:

```js run
// Pure functions: they take the todos, return new todos, and never touch the page.
function addTodo(todos, text) {
  const id = todos.reduce((max, t) => Math.max(max, t.id), 0) + 1;
  return [...todos, { id, text, done: false }];
}
const toggleTodo = (todos, id) => todos.map(t => (t.id === id ? { ...t, done: !t.done } : t));
const removeTodo = (todos, id) => todos.filter(t => t.id !== id);
const visible = (todos, filter) =>
  filter === "active" ? todos.filter(t => !t.done) : filter === "done" ? todos.filter(t => t.done) : todos;

// Because they don't need a page, they're easy to test:
let todos = [];
todos = addTodo(todos, "Sow basil");
todos = addTodo(todos, "Water tomatoes");
todos = toggleTodo(todos, 1);
console.log(todos);
console.log(visible(todos, "active").map(t => t.text));    // ["Water tomatoes"]

const before = todos;
todos = removeTodo(todos, 2);
console.log(before.length, todos.length);                    // 2 1: the old array is untouched

console.assert(visible(todos, "done").length === 1, "one done");
console.assert(addTodo(todos, "x").at(-1).id === 2, "ids carry on from the highest");
console.log("tests finished");
```

- Each function returns a **new array** instead of changing the old one (`[...todos, item]`, `map`, `filter`). The old state is untouched, which makes "undo" easy and bugs rarer.
- `{ ...t, done: !t.done }` copies an object with one property changed (J9).
- `console.assert(condition, message)` prints an error only when the condition is false: a tiny test.
- New ids come from the highest existing id, so they never repeat, even after deletes.

An app built this way has three parts:

| Part | What it does | Touches the page? |
|---|---|---|
| Data and logic | pure functions on the state | no |
| View | `render()`: state in, DOM out | writes only |
| Events | turn clicks and keys into state changes | reads what was clicked or typed |

## Things that are worked out, not stored

The number of items left, or which items the current filter shows, can always be worked out from the todos. Store only the todos and the filter, and **derive** the rest in `render`:

```js
const shown = visible(state.todos, state.filter);
const left = state.todos.filter(t => !t.done).length;
```

If you stored `leftCount` as well, every change would have to remember to update it, and one day one wouldn't.

## Events on list items

The list is rebuilt on every render, so listeners added to each item would be thrown away each time. Event delegation (J15) solves it: one listener on the list, with a `data-action` on each button saying what it does:

```js
list.addEventListener("click", event => {
  const action = event.target.closest("[data-action]")?.dataset.action;
  if (!action) return;
  const id = Number(event.target.closest("li").dataset.id);
  if (action === "delete") update({ todos: removeTodo(state.todos, id) });
});
```

`dataset` values are always strings, so the id is turned back into a number before comparing it with `===`.

## Focus after a redraw

Redrawing has one cost that's easy to miss. If someone has tabbed to a button and the list is rebuilt, that button no longer exists:

```html run
<ul id="list"></ul>
<script>
  const todos = ["Sow basil", "Water tomatoes"];

  function render() {
    const items = todos.map(text => {
      const li = document.createElement("li");
      const button = document.createElement("button");
      button.textContent = `Delete ${text}`;
      li.append(button);
      return li;
    });
    document.querySelector("#list").replaceChildren(...items);
  }

  render();
  const button = document.querySelector("#list button");   // imagine the person has tabbed to this
  todos.push("Buy twine");
  render();                                                // ...and something changes
  console.log(button.isConnected);                         // false: that button is gone from the page
  console.log(document.querySelector("#list button") === button);   // false: a new one took its place
</script>
```

When the focused element is removed, focus falls back to the start of the page, and a keyboard or screen reader user loses their place every time they tick a box. The fix is to note **where focus should go** with each change, and move it there after rendering:

- after ticking a box, back to the same box (found again by its todo's id);
- after deleting, to the next item, or the one before, or the "New job" field if the list is empty;
- after saving or cancelling an edit, back to that item's Edit button.

The project gives each control a `data-part`, so `[data-id="3"] [data-part="edit"]` finds the Edit button of todo 3 in the new list.

## Saving

Saving is one more step in `update`, using J17's approach: a version number, a `try` around storage, and checks on what's loaded:

```js
function update(changes, focus = null) {
  state = { ...state, ...changes };
  focusNext = focus;
  save();
  render();
}
```

Save only what should survive: the todos and the filter, but not which item is being edited.

## Practice

**1. A stored count.** Someone adds `doneCount` to the state and updates it in the toggle handler. Later, deleting a done todo leaves the count wrong. What's the better design?

:::answer
Don't store values that can be worked out from the state. Work out the count in `render` from the todos (`state.todos.filter(t => t.done).length`), so it can never be out of step.
:::

**2. Mark all.** Write a pure function `markAll(todos, done)` that marks every todo done (or not done), without changing the original array, and test it.

:::solution
```js run
const markAll = (todos, done) => todos.map(t => (t.done === done ? t : { ...t, done }));

const todos = [
  { id: 1, text: "Sow basil", done: true },
  { id: 2, text: "Water tomatoes", done: false },
];
const all = markAll(todos, true);
console.log(all.every(t => t.done));          // true
console.log(all[0] === todos[0]);              // true: unchanged items are reused
console.log(todos[1].done);                    // false: the original is untouched
console.log(markAll(all, false).filter(t => t.done).length);   // 0
```

Items that already have the right value are returned as they are, so nothing is copied that doesn't need to be.
:::

**3. Lost focus.** In a list app, after pressing a Delete button with the keyboard, the next Tab goes to the first link on the page. Why, and what's the fix?

:::answer
The re-render removed the button that had focus, so focus fell back to the start of the page. After rendering, move focus somewhere sensible: the next item's control, or the input if the list is now empty.
:::

## Project: Todo app

> [!PROJECT]
> In `~/CodingLab/javascript/j18/`, build a todo app for garden jobs, the capstone of Part 3:
> 1. Add jobs from a form; edit them (Enter saves, Escape cancels); mark them done with a checkbox; delete them.
> 2. Filter buttons for All, To do and Done, with `aria-pressed` showing which is on.
> 3. A count such as "2 to do, 1 done", read out to screen readers, and a "Clear done jobs" button that appears only when there's something to clear.
> 4. A helpful message when the list is empty, which depends on the filter.
> 5. Everything survives a reload, with damaged saved data ignored.
> 6. Everything works with the keyboard, and focus is never lost when the list is redrawn.
> 7. Organise the code into data and logic, storage, state, view, and events.

:::hint
Start with the pure functions and test them with `console.assert`. Then write `update(changes, focus)`, which merges the changes into the state, saves, renders, and finally moves focus to `focus` if one was given. Give each todo's `li` a `data-id`, and its controls `data-action` and `data-part`. A label on each checkbox (`label.htmlFor = box.id`) makes the text clickable and names the box. Buttons whose visible text is just "Edit" need an `aria-label` such as "Edit Sow basil", so screen reader users know which one it is.
:::

:::solution Project solution
```html run
<style>
  .todo { font-family: system-ui, sans-serif; max-width: 34rem; color: #1e293b; }
  .todo button, .todo input { font: inherit; }
  .todo button { padding: 0.3rem 0.8rem; border: 1px solid #0c4f75; border-radius: 0.25rem; background: white; color: #0c4f75; cursor: pointer; }
  .todo button.primary { background: #0c4f75; color: white; }
  .todo button[aria-pressed="true"] { background: #0c4f75; color: white; }
  .todo input[type="text"] { padding: 0.35rem; border: 1px solid #64748b; border-radius: 0.25rem; }
  .add { display: flex; gap: 0.5rem; align-items: end; flex-wrap: wrap; }
  .add label { display: grid; gap: 0.25rem; flex: 1; }
  .bar { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; margin-block: 1rem; }
  .filters { display: flex; gap: 0.25rem; }
  .items { list-style: none; padding: 0; margin: 0; }
  .items li { display: flex; align-items: center; gap: 0.5rem; min-block-size: 2.75rem; border-block-end: 1px solid #cbd5e1; }
  .items .text { flex: 1; overflow-wrap: anywhere; }
  .items .done .text { text-decoration: line-through; color: #475569; }
  .items input[type="checkbox"] { inline-size: 1.25rem; block-size: 1.25rem; }
  .items form { display: flex; gap: 0.5rem; flex: 1; }
  .items form input { flex: 1; }
  .empty { color: #475569; }
</style>
<section class="todo" aria-labelledby="todo-title">
  <h1 id="todo-title">Garden jobs</h1>
  <form id="add" class="add">
    <label>New job <input type="text" id="new-text" maxlength="200" autocomplete="off" required></label>
    <button class="primary">Add</button>
  </form>

  <div class="bar">
    <div class="filters" role="group" aria-label="Show">
      <button type="button" data-filter="all">All</button>
      <button type="button" data-filter="active">To do</button>
      <button type="button" data-filter="done">Done</button>
    </div>
    <p id="count" role="status"></p>
  </div>

  <ul id="items" class="items" aria-labelledby="todo-title"></ul>
  <p id="empty" class="empty"></p>
  <button type="button" id="clear">Clear done jobs</button>
</section>
<script>
  // ----- data and logic: no DOM in here -----
  const STORAGE_KEY = "garden-jobs.state";
  const VERSION = 1;
  const FILTERS = ["all", "active", "done"];

  function addTodo(todos, text) {
    const id = todos.reduce((max, t) => Math.max(max, t.id), 0) + 1;
    return [...todos, { id, text, done: false }];
  }
  const toggleTodo = (todos, id) => todos.map(t => (t.id === id ? { ...t, done: !t.done } : t));
  const editTodo = (todos, id, text) => todos.map(t => (t.id === id ? { ...t, text } : t));
  const removeTodo = (todos, id) => todos.filter(t => t.id !== id);
  const clearDone = todos => todos.filter(t => !t.done);
  const visible = (todos, filter) =>
    filter === "active" ? todos.filter(t => !t.done) : filter === "done" ? todos.filter(t => t.done) : todos;

  // ----- storage (J17) -----
  function openStorage() {
    try {
      localStorage.setItem("__test__", "1");
      localStorage.removeItem("__test__");
      return localStorage;
    } catch {
      return null;
    }
  }
  const storage = openStorage();

  function load() {
    try {
      const saved = JSON.parse(storage?.getItem(STORAGE_KEY) ?? "null");
      if (saved?.version !== VERSION || !Array.isArray(saved.todos)) return null;
      const todos = saved.todos.filter(t => Number.isInteger(t.id) && typeof t.text === "string" && typeof t.done === "boolean");
      return { todos, filter: FILTERS.includes(saved.filter) ? saved.filter : "all" };
    } catch {
      return null;
    }
  }
  function save() {
    try {
      storage?.setItem(STORAGE_KEY, JSON.stringify({ version: VERSION, todos: state.todos, filter: state.filter }));
    } catch {
      // full or blocked: the app still works, it just won't remember
    }
  }

  // ----- state: the single source of truth -----
  let state = { todos: [], filter: "all", editing: null, ...load() };
  let focusNext = null;               // what to focus after the next render, as [id, part]

  function update(changes, focus = null) {
    state = { ...state, ...changes };
    focusNext = focus;
    save();
    render();
  }

  // ----- view: state in, DOM out -----
  const list = document.querySelector("#items");

  function button(text, action, label) {
    const b = document.createElement("button");
    b.type = action === "save" ? "submit" : "button";
    b.textContent = text;
    b.dataset.action = action;
    b.dataset.part = action;
    if (label) b.setAttribute("aria-label", label);
    return b;
  }

  function todoItem(todo) {
    const li = document.createElement("li");
    li.dataset.id = todo.id;
    li.classList.toggle("done", todo.done);

    if (state.editing === todo.id) {
      const form = document.createElement("form");
      form.dataset.action = "save";
      const input = document.createElement("input");
      input.type = "text";
      input.value = todo.text;
      input.required = true;
      input.maxLength = 200;
      input.dataset.part = "edit";
      input.setAttribute("aria-label", `Edit job: ${todo.text}`);
      form.append(input, button("Save", "save"), button("Cancel", "cancel"));
      li.append(form);
      return li;
    }

    const box = document.createElement("input");
    box.type = "checkbox";
    box.id = `todo-${todo.id}`;
    box.checked = todo.done;
    box.dataset.action = "toggle";
    box.dataset.part = "toggle";
    const label = document.createElement("label");
    label.className = "text";
    label.htmlFor = box.id;
    label.textContent = todo.text;
    li.append(box, label,
      button("Edit", "edit", `Edit ${todo.text}`),
      button("Delete", "delete", `Delete ${todo.text}`));
    return li;
  }

  function render() {
    const shown = visible(state.todos, state.filter);
    list.replaceChildren(...shown.map(todoItem));

    const left = state.todos.filter(t => !t.done).length;
    const done = state.todos.length - left;
    document.querySelector("#count").textContent = `${left} to do, ${done} done`;
    document.querySelector("#empty").textContent = shown.length > 0 ? "" :
      state.filter === "done" ? "Nothing done yet." : state.filter === "active" ? "All done!" : "No jobs yet. Add one above.";
    document.querySelector("#clear").hidden = done === 0;
    for (const b of document.querySelectorAll("[data-filter]")) {
      b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
    }

    // Re-rendering replaced the elements, so put focus back where it belongs.
    if (focusNext) {
      const [id, part] = focusNext;
      const target = id === null ? document.querySelector(`#${part}`) : list.querySelector(`[data-id="${id}"] [data-part="${part}"]`);
      (target ?? document.querySelector("#new-text")).focus();
      focusNext = null;
    }
  }

  // ----- events: turn what people do into updates -----
  document.querySelector("#add").addEventListener("submit", event => {
    event.preventDefault();
    const input = document.querySelector("#new-text");
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    update({ todos: addTodo(state.todos, text), filter: state.filter === "done" ? "all" : state.filter }, [null, "new-text"]);
  });

  document.querySelector(".filters").addEventListener("click", event => {
    const b = event.target.closest("[data-filter]");
    if (b) update({ filter: b.dataset.filter, editing: null });
  });

  document.querySelector("#clear").addEventListener("click", () => {
    update({ todos: clearDone(state.todos) }, [null, "new-text"]);
  });

  const idOf = element => Number(element.closest("li").dataset.id);

  list.addEventListener("change", event => {
    if (event.target.dataset.action !== "toggle") return;
    const id = idOf(event.target);
    const todos = toggleTodo(state.todos, id);
    // If it's about to vanish from this filter, move focus to the next item, or the new-job field.
    const stays = visible(todos, state.filter).some(t => t.id === id);
    update({ todos }, stays ? [id, "toggle"] : neighbour(id, "toggle"));
  });

  list.addEventListener("click", event => {
    const action = event.target.closest("[data-action]")?.dataset.action;
    if (!action || action === "toggle" || action === "save") return;
    const id = idOf(event.target);
    if (action === "edit") update({ editing: id }, [id, "edit"]);
    if (action === "cancel") update({ editing: null }, [id, "edit"]);
    if (action === "delete") update({ todos: removeTodo(state.todos, id) }, neighbour(id, "toggle"));
  });

  list.addEventListener("submit", event => {
    event.preventDefault();
    const id = idOf(event.target);
    const text = event.target.querySelector("input").value.trim();
    if (!text) return;
    update({ todos: editTodo(state.todos, id, text), editing: null }, [id, "edit"]);
  });

  list.addEventListener("keydown", event => {
    if (event.key === "Escape" && state.editing !== null) {
      update({ editing: null }, [state.editing, "edit"]);
    }
  });

  // The item after this one in the current view, or before it, or the new-job field.
  function neighbour(id, part) {
    const shown = visible(state.todos, state.filter);
    const i = shown.findIndex(t => t.id === id);
    const next = shown[i + 1] ?? shown[i - 1];
    return next ? [next.id, part] : [null, "new-text"];
  }

  render();
</script>
```

Checked in Chrome on a served page, using only the keyboard where it says so:

| Done | Result |
|---|---|
| Type three jobs, pressing Enter after each | "3 to do, 0 done", focus stays in the New job field |
| Space on the first checkbox | "2 to do, 1 done", focus still on that checkbox |
| Tab to Edit, Enter, type a new name, Enter | the job is renamed, focus back on its Edit button |
| Edit again, type more, Escape | the name is unchanged, focus back on Edit |
| Choose To do, tick "Water tomatoes" | it leaves the list, and focus moves to "Buy twine" |
| Delete "Buy twine", the last one shown | "All done!", focus in the New job field |
| Reload with Done chosen | both done jobs, and Done still pressed |
| Clear done jobs | "No jobs yet. Add one above.", and the button hides |
| Add `<img src=x onerror=alert(1)>` | shown as text; no image created |
| Damaged saved data, then reload | an empty list instead of an error |

axe found no problems, including while a job was being edited, and nothing scrolled sideways at 320px wide.
:::

> [!CHALLENGE]
> Add **Undo** for deletes: keep the previous `todos` array when something is deleted (the pure functions never changed it, so it's still intact), show "Deleted "Sow basil". Undo" in a status message for ten seconds, and put the old array back if Undo is pressed.

## Quick reference

| You want | Do |
|---|---|
| One source of truth | a `state` object; every change goes through `update` |
| Draw the page | `render()` builds everything from `state` |
| Change state safely | pure functions returning new arrays: `map`, `filter`, `[...a, x]`, `{ ...o, key }` |
| Counts and filtered lists | work them out in `render`; don't store them |
| Actions on list items | one listener on the list, `data-action` and `data-id` |
| Keep keyboard users' place | note where focus goes with each change; `.focus()` it after rendering |
| Remember state | J17: version, `try`, check on load |
| Quick tests | `console.assert(condition, "message")` |

## Self-check

**1.** What does "single source of truth" mean in this module?

:::answer
All the app's data lives in one state object, and the page is always drawn from it, so the page can't disagree with the data.
:::

**2.** Why write `[...todos, newTodo]` instead of `todos.push(newTodo)`?

:::answer
It returns a new array and leaves the old one unchanged, so functions stay pure, the old state is still available (for undo, for example), and changes are easy to follow.
:::

**3.** Why does a list app need to move focus after rendering?

:::answer
Rendering replaces the elements, including the one that had focus, so focus would fall back to the start of the page.
:::

**4.** Why use event delegation for the list's buttons?

:::answer
The items are recreated on every render, so listeners on them would be lost; one listener on the list keeps working for every item, old or new.
:::

**5.** Why shouldn't the number of done items be stored in the state?

:::answer
It can be worked out from the todos, and storing it means every change must remember to update it, so sooner or later it would be wrong.
:::

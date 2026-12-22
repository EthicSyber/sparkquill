---
title: "J15: Events"
group: "Part 3: JavaScript in the browser"
summary: addEventListener, the event object, bubbling and capturing, delegation, preventDefault, keyboard handling and debouncing.
decks: [web-dev]
---
## What you'll learn

- `addEventListener`, removing listeners, and listeners that run once
- The event object: `type`, `target` and `currentTarget`
- How events travel: capturing, bubbling, and `stopPropagation`
- **Event delegation**: one listener for a whole list, including items added later
- `preventDefault` for forms and links
- Keyboard events, shortcuts, and **debouncing** fast input

A page sits still until something happens: a click, a key press, typing, a form being sent, a page finishing loading. Each of these is an **event**, and your code runs when you **listen** for it. J14's product list already listened for typing; this module explains how events really work.

## Listening

```html run
<button type="button" id="like">Like</button>
<p id="likes">0 likes</p>
<script>
  const button = document.querySelector("#like");
  let likes = 0;

  function addLike() {
    likes += 1;
    document.querySelector("#likes").textContent = `${likes} likes`;
  }

  button.addEventListener("click", addLike);       // the function itself: no ()
  button.click();                                   // click it from code, twice
  button.click();
  console.log(likes);                               // 2

  button.removeEventListener("click", addLike);     // needs the same function
  button.click();
  console.log(likes);                               // 2: no longer listening

  button.addEventListener("click", () => console.log("once!"), { once: true });
  button.click();                                   // once!
  button.click();                                   // (nothing: removed after the first)
</script>
```

- `element.addEventListener("click", fn)` runs `fn` every time the event happens. Pass the function itself, `addLike`, not `addLike()`, which would call it straight away and pass its result.
- `removeEventListener` needs the *same* function. An arrow function written inline can't be removed, because you have no name to pass.
- `{ once: true }` removes the listener after its first run.
- `element.click()` clicks it from code, which is handy in examples and tests.

You'll see `onclick="..."` attributes and `button.onclick = fn` in older code. An attribute mixes code into the HTML (and a Content Security Policy blocks it); the property allows only one listener. Use `addEventListener`.

Common events: `click`, `input` (every change to a field's value), `change` (when a change is committed: a select, a checkbox, or a text field losing focus), `submit`, `keydown`, `focus` and `blur` (and `focusin`/`focusout`, which bubble), and `DOMContentLoaded` (the HTML has been read).

## The event object

Your function receives an **event object** describing what happened:

```html run
<button type="button" id="save"><span class="icon" aria-hidden="true">💾</span> Save</button>
<script>
  document.querySelector("#save").addEventListener("click", event => {
    console.log(event.type);                        // click
    console.log(event.target.className);            // icon: what was actually clicked
    console.log(event.currentTarget.id);            // save: the element the listener is on
  });
  document.querySelector(".icon").click();          // as if someone clicked the icon
</script>
```

The click landed on the icon inside the button. `event.target` is the element actually clicked (the icon); `event.currentTarget` is the element whose listener is running (the button). Use `currentTarget`, or `target.closest(...)`, when you need the element you attached to, because the target can be anything inside it.

Other useful properties: `event.key` for keyboard events, `event.shiftKey` and friends, and `event.preventDefault()`.

## Capturing and bubbling

An event doesn't only happen on the element you clicked. It travels down from the `document` to the target (the **capture** phase), then back up to the `document` (the **bubble** phase), and listeners on every element along the way can run:

```html run
<div id="outer"><p id="middle"><button type="button" id="inner">Click</button></p></div>
<script>
  for (const id of ["outer", "middle", "inner"]) {
    const el = document.querySelector("#" + id);
    el.addEventListener("click", () => console.log("bubble", id));
    el.addEventListener("click", () => console.log("capture", id), { capture: true });
  }
  document.querySelector("#inner").click();
  console.log("---");
  document.querySelector("#middle").addEventListener("click", e => e.stopPropagation());
  document.querySelector("#inner").click();
</script>
```

Listeners run in bubbling order unless you add `{ capture: true }`. In the second click, `stopPropagation()` on the middle element stopped the event before it reached `outer`. Use `stopPropagation` rarely: other code (a menu that closes when you click outside it, analytics) may be listening further up, and stopping the event silently breaks it.

## Event delegation

Because events bubble, one listener on a list can handle clicks on every item in it, including items added after the listener:

```html run
<ul id="todos"></ul>
<script>
  const list = document.querySelector("#todos");

  // One listener on the list handles every button, even ones added later.
  list.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;                            // a click somewhere else in the list
    const item = button.closest("li");
    console.log(`${button.dataset.action} ${item.dataset.id}`);
    if (button.dataset.action === "delete") item.remove();
  });

  for (const [id, text] of [[1, "Water the tomatoes"], [2, "Buy compost"]]) {
    const li = document.createElement("li");
    li.dataset.id = id;
    li.append(text + " ");
    const done = document.createElement("button");
    done.type = "button"; done.dataset.action = "done"; done.textContent = "Done";
    const del = document.createElement("button");
    del.type = "button"; del.dataset.action = "delete"; del.textContent = "Delete";
    li.append(done, " ", del);
    list.append(li);
  }

  list.querySelector('[data-id="2"] [data-action="done"]').click();    // done 2
  list.querySelector('[data-id="1"] [data-action="delete"]').click();  // delete 1
  console.log(list.children.length);                                    // 1
</script>
```

- The listener is on the `ul`; the buttons didn't exist yet when it was added.
- `event.target.closest("button")` finds the button that was clicked, even if the click landed on something inside it, and `return`s if the click wasn't on a button.
- `button.closest("li")` finds its item, and `data-` attributes say which action and which item.

One listener instead of one per button is less code, uses less memory, and keeps working when J14's `render()` replaces every item.

## `preventDefault`

Some events come with a **default action**: a link goes to its `href`, a form sends its data and loads a new page, a key types a character. `event.preventDefault()` cancels it:

```html run
<form id="search">
  <label>Search <input name="q" value="seeds"></label>
  <button>Go</button>
</form>
<script>
  const form = document.querySelector("#search");
  form.addEventListener("submit", event => {
    event.preventDefault();                          // stay on this page
    const query = new FormData(form).get("q");
    console.log(`Searching for ${query}`);
  });
  form.requestSubmit();                              // submit it as a person would
  console.log(location.href.includes("q="));         // false: the page didn't navigate
</script>
```

Listen for `submit` on the **form**, not `click` on the button: `submit` also fires when someone presses Enter in a field. `new FormData(form)` reads every named field (J16 goes further). `form.requestSubmit()` sends a form from code, as if its button were pressed.

## Keyboard events, shortcuts and debouncing

```html run
<label>Search <input id="box"></label>
<p id="out"></p>
<script>
  // 1. A keyboard shortcut: "/" jumps to the search box, unless you're already typing.
  document.addEventListener("keydown", event => {
    const typing = event.target.closest("input, textarea, select, [contenteditable]");
    if (event.key === "/" && !typing) {
      event.preventDefault();                        // don't type the "/" into the box
      document.querySelector("#box").focus();
      console.log("focused the search box");
    }
  });
  document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));

  // 2. Debounce: wait until the typing stops for 300 ms, then run once.
  function debounce(fn, ms) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), ms);
    };
  }
  let searches = 0;
  const search = debounce(text => { searches += 1; console.log(`search for "${text}" (search ${searches})`); }, 300);
  const box = document.querySelector("#box");
  box.addEventListener("input", () => search(box.value));
  for (const text of ["t", "to", "tom", "toma", "tomat", "tomato"]) {
    box.value = text;
    box.dispatchEvent(new Event("input", { bubbles: true }));   // six quick "keystrokes"
  }
  // wait 600
</script>
```

**Keyboard shortcuts.** `keydown` fires for every key; `event.key` is the character or key name: `"a"`, `"/"`, `"Enter"`, `"Escape"`, `"ArrowDown"`. Listen on the `document` for page-wide shortcuts, but:

- Ignore single-letter shortcuts while someone is typing in a field (`event.target.closest("input, textarea, ...")`), or they can't type that letter.
- Don't take over keys that browsers or screen readers use. WCAG 2.2 (2.1.4) says single-character shortcuts must be possible to turn off or change, or only work when a control has focus.
- Call `preventDefault()` only for keys you handle.

**Debouncing.** Some events fire very often: `input` on every keystroke, `scroll` and `resize` many times a second. If each one starts something slow, such as a search request, **debounce** it: wait until the events stop for a moment, then run once. In the example, six quick "keystrokes" ran the search once, for "tomato", 300 ms after the last. `debounce` returns a new function that keeps one timer and restarts it on every call; J19 explains how it remembers `timer` (a closure).

## Practice

**1. Which element?** A listener on a `nav` logs `event.target`. Someone clicks the text of a link inside it. What's logged, and what would `event.currentTarget` be?

:::answer
`event.target` is the element clicked, the `a` (or an element inside it, such as a `span`, if the link has one). `event.currentTarget` is the `nav`, whose listener is running.
:::

**2. Characters left.** Under a `textarea` with `maxlength="160"`, show how many characters are left, updating as you type.

:::solution
```html run
<label for="bio">Bio</label>
<textarea id="bio" maxlength="160" aria-describedby="bio-count"></textarea>
<p id="bio-count">160 characters left</p>
<script>
  const bio = document.querySelector("#bio");
  const counter = document.querySelector("#bio-count");
  bio.addEventListener("input", () => {
    const left = bio.maxLength - bio.value.length;
    counter.textContent = `${left} ${left === 1 ? "character" : "characters"} left`;
  });

  bio.value = "Gardener, learning JavaScript.";
  bio.dispatchEvent(new Event("input"));           // as if typed
  console.log(counter.textContent);                // 130 characters left
</script>
```

The `input` event fires on every change, including pasting and deleting. `aria-describedby` makes screen readers read the count with the field. `bio.maxLength` reads the attribute as a number.
:::

**3. A rating, delegated.** Make three buttons (1, 2 and 3 stars) in a group, with one listener on the group, that marks the chosen one with `aria-pressed="true"` and the others `"false"`, and says what was chosen.

:::solution
```html run
<div class="rating" id="rating" role="group" aria-label="Rate this recipe">
  <button type="button" data-stars="1" aria-pressed="false">1 star</button>
  <button type="button" data-stars="2" aria-pressed="false">2 stars</button>
  <button type="button" data-stars="3" aria-pressed="false">3 stars</button>
</div>
<p id="chosen" role="status"></p>
<script>
  const rating = document.querySelector("#rating");
  rating.addEventListener("click", event => {
    const button = event.target.closest("button[data-stars]");
    if (!button) return;
    for (const b of rating.querySelectorAll("button")) {
      b.setAttribute("aria-pressed", String(b === button));
    }
    document.querySelector("#chosen").textContent = `You rated it ${button.dataset.stars} out of 3.`;
  });
  rating.querySelector('[data-stars="2"]').click();
  console.log(document.querySelector("#chosen").textContent);    // You rated it 2 out of 3.
  console.log([...rating.querySelectorAll("button")].map(b => b.getAttribute("aria-pressed")).join(" "));  // false true false
</script>
```

The `role="status"` message is announced by screen readers; `aria-pressed` makes each button a toggle that says whether it's on.
:::

## Project: Number guessing game 2.0

> [!PROJECT]
> In `~/CodingLab/javascript/j15/`, make the number guessing game from Part 1 a full browser game:
> 1. A form with a guess field: pressing Enter makes a guess.
> 2. Messages: too high, too low, right, not a number from 1 to 100, already tried, and how many guesses are left (7 in all), announced to screen readers.
> 3. A **history list** of guesses, coloured and worded by result.
> 4. A **New game** button; and keyboard support: Escape clears the field, and N starts a new game when you're not typing.
> 5. When the game ends, the field is disabled and focus moves to New game.

:::hint
Listen for `submit` on the form and call `preventDefault()`. Keep the state in two variables, `secret` and `guesses`. For the shortcut, check `event.target.closest("input")` first. Move focus with `element.focus()`.
:::

:::solution Project solution
```html run
<style>
  .game { font-family: system-ui, sans-serif; max-width: 30rem; }
  .game form { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: end; }
  .game label { display: grid; gap: 0.25rem; font-weight: 600; }
  .game input { font: inherit; width: 6rem; padding: 0.4rem; border: 1px solid #64748b; border-radius: 0.25rem; }
  .game button { font: inherit; padding: 0.45rem 1rem; border-radius: 0.25rem; border: 2px solid #0c4f75; background: #0c4f75; color: white; cursor: pointer; }
  .game button.secondary { background: white; color: #0c4f75; }
  .game button:disabled { opacity: 0.6; cursor: not-allowed; }
  .message { font-weight: 600; min-height: 1.5em; }
  .history { padding-left: 1.25rem; }
  .history .high { color: #b91c1c; }
  .history .low { color: #1d4ed8; }
  .history .right { color: #166534; font-weight: 700; }
  kbd { border: 1px solid #94a3b8; border-radius: 0.2rem; padding: 0 0.3rem; font-size: 0.9em; }
</style>
<section class="game" aria-labelledby="game-title">
  <h1 id="game-title">Guess the number</h1>
  <p>I'm thinking of a whole number from 1 to 100. You have 7 guesses.</p>
  <form id="guess-form" novalidate>
    <label>Your guess <input id="guess" name="guess" type="text" inputmode="numeric" autocomplete="off"></label>
    <button id="submit">Guess</button>
    <button type="button" class="secondary" id="new-game">New game</button>
  </form>
  <p class="message" id="message" role="status"></p>
  <h2>Your guesses</h2>
  <ol class="history" id="history"></ol>
  <p>Keys: <kbd>Enter</kbd> to guess, <kbd>Esc</kbd> to clear the box, <kbd>N</kbd> for a new game (when you're not typing).</p>
</section>
<script>
  const MAX_GUESSES = 7;
  const form = document.querySelector("#guess-form");
  const input = document.querySelector("#guess");
  const submit = document.querySelector("#submit");
  const message = document.querySelector("#message");
  const history = document.querySelector("#history");

  let secret, guesses;

  function newGame() {
    secret = Math.floor(Math.random() * 100) + 1;
    guesses = [];
    history.replaceChildren();
    message.textContent = "New game: make your first guess.";
    input.disabled = false;
    submit.disabled = false;
    input.value = "";
    input.focus();
  }

  function addToHistory(guess, result) {
    const li = document.createElement("li");
    li.className = result;
    const words = { high: "too high", low: "too low", right: "right!" };
    li.textContent = `${guess}: ${words[result]}`;
    history.append(li);
  }

  function endGame(text) {
    message.textContent = text;
    input.disabled = true;
    submit.disabled = true;
    document.querySelector("#new-game").focus();
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    const text = input.value.trim();
    const guess = Number(text);
    if (text === "" || !Number.isInteger(guess) || guess < 1 || guess > 100) {
      message.textContent = `"${text}" isn't a whole number from 1 to 100.`;
      input.select();
      return;
    }
    if (guesses.includes(guess)) {
      message.textContent = `You've already tried ${guess}.`;
      input.select();
      return;
    }
    guesses.push(guess);
    const result = guess > secret ? "high" : guess < secret ? "low" : "right";
    addToHistory(guess, result);

    if (result === "right") {
      endGame(`${guess} is right! You got it in ${guesses.length}.`);
    } else if (guesses.length === MAX_GUESSES) {
      endGame(`Out of guesses: it was ${secret}.`);
    } else {
      const left = MAX_GUESSES - guesses.length;
      message.textContent = `${guess} is too ${result}. ${left} ${left === 1 ? "guess" : "guesses"} left.`;
      input.value = "";
      input.focus();
    }
  });

  document.querySelector("#new-game").addEventListener("click", newGame);

  input.addEventListener("keydown", event => {
    if (event.key === "Escape") input.value = "";
  });

  document.addEventListener("keydown", event => {
    const typing = event.target.closest("input, textarea, select");
    if (event.key.toLowerCase() === "n" && !typing && !event.ctrlKey && !event.metaKey && !event.altKey) {
      newGame();
    }
  });

  newGame();
</script>
```

Played in Chrome with the keyboard, with `Math.random` fixed so the secret was 43:

| Typed, then Enter | Message |
|---|---|
| 50 | 50 is too high. 6 guesses left. |
| 25 | 25 is too low. 5 guesses left. |
| abc | "abc" isn't a whole number from 1 to 100. |
| 25 | You've already tried 25. |
| 40 | 40 is too low. 4 guesses left. |
| 43 | 43 is right! You got it in 4. |

After the win, the field was disabled and focus was on New game; pressing N started a new game with an empty history and focus back in the field. Escape cleared "12" from the field, and typing "n" in the field just typed an "n". Seven wrong guesses in a row ended with "Out of guesses: it was 43."

The field is `type="text"` with `inputmode="numeric"`, for the reasons in H21, and `novalidate` lets the game give its own messages. The colours in the history aren't the only signal: each entry says "too high", "too low" or "right!".
:::

> [!CHALLENGE]
> Add a "warmer / colder" hint after each guess (closer to or further from the secret than the last guess), and a best score that's kept while the page is open. In J17 you'll make it survive a reload.

## Quick reference

| You want | Write |
|---|---|
| Listen | `el.addEventListener("click", fn)` |
| Stop listening | `el.removeEventListener("click", fn)` (same function) |
| Listen once | `addEventListener("click", fn, { once: true })` |
| What was clicked | `event.target` (then `.closest("button")`) |
| Where the listener is | `event.currentTarget` |
| Cancel the default action | `event.preventDefault()` |
| Stop it bubbling | `event.stopPropagation()` (rarely) |
| A form being sent | `form.addEventListener("submit", ...)` |
| Every change to a field | `"input"` |
| Which key | `event.key` (`"Enter"`, `"Escape"`, `"/"`) |
| Wait until input stops | a `debounce(fn, 300)` wrapper |

## Self-check

**1.** What's the difference between `addEventListener("click", save)` and `addEventListener("click", save())`?

:::answer
The first passes the function, to be called on each click. The second calls `save` immediately and passes whatever it returns.
:::

**2.** What's the difference between `event.target` and `event.currentTarget`?

:::answer
`target` is the element where the event happened (what was clicked); `currentTarget` is the element whose listener is running.
:::

**3.** What is event delegation, and why is it useful?

:::answer
Putting one listener on a parent and using `event.target.closest(...)` to find which child was involved. It works for children added later and needs only one listener.
:::

**4.** Why listen for `submit` on the form rather than `click` on its button?

:::answer
`submit` also fires when someone presses Enter in a field, so it catches every way of sending the form.
:::

**5.** What does debouncing do?

:::answer
It waits until a burst of events stops for a set time, then runs the function once, instead of on every event.
:::

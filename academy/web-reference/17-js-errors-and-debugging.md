---
title: Errors and debugging
group: JavaScript
summary: try/catch/finally, throwing good errors, custom error classes with cause, the built-in error types, global error handlers, and debugging with the console and DevTools.
---
## try / catch / finally

```js run
function parseAge(text) {
  const n = Number(text);
  if (!Number.isInteger(n)) throw new TypeError(`"${text}" is not a whole number`);
  if (n < 0 || n > 150) throw new RangeError(`${n} is not a realistic age`);
  return n;
}

for (const input of ['42', 'abc', '400']) {
  try {
    console.log('age', parseAge(input));
  } catch (err) {
    console.log(`${err.name}: ${err.message}`);
  } finally {
    // runs either way: close things, hide spinners
  }
}
```

Throw `Error` objects (or subclasses), never strings: errors carry a `name`, `message` and `stack`.

## Built-in error types

| Type | Thrown when |
|---|---|
| `TypeError` | wrong type: calling `undefined()`, reading a property of `null` |
| `ReferenceError` | using a variable that doesn't exist |
| `RangeError` | a number out of range (`new Array(-1)`, `toFixed(200)`) |
| `SyntaxError` | bad code, or bad `JSON.parse` input |
| `AbortError` (`DOMException`) | an aborted `fetch` |

## Your own errors, with a cause

```js run
class ValidationError extends Error {
  constructor(message, { field, cause } = {}) {
    super(message, { cause });
    this.name = 'ValidationError';
    this.field = field;
  }
}

function loadSettings(json) {
  try {
    return JSON.parse(json);
  } catch (err) {
    throw new ValidationError('Settings file is not valid JSON.', { field: 'settings', cause: err });
  }
}

try {
  loadSettings('{ bad json');
} catch (err) {
  if (err instanceof ValidationError) console.log(err.name, err.field, '←', err.cause.name);
  else throw err;                       // not ours: let it bubble up
}
```

`cause` keeps the original error, so the real reason isn't lost when you add context.

## Catch only what you can handle

```js
try {
  await save(doc);
} catch (err) {
  if (err.name === 'AbortError') return;          // expected: user cancelled
  showToast('Could not save. Check your connection.');
  console.error(err);                             // keep the details for debugging
}
```

## Global handlers

```js
window.addEventListener('error', (e) => report(e.error));
window.addEventListener('unhandledrejection', (e) => report(e.reason));
```

Use them to log and show a friendly message, not to hide bugs.

## The console

Run these in DevTools' Console tab (the sandboxed Run button only captures `log`, `info`, `warn`, `error`, `debug` and `table`):

```js
console.log('plain', { a: 1 });
console.warn('a warning');
console.error('an error');
console.table([{ name: 'Ada', score: 93 }, { name: 'Ken', score: 52 }]);
console.time('loop'); for (let i = 0; i < 1e5; i++); console.timeEnd('loop');
console.assert(1 + 1 === 3, 'maths is broken');
```

## DevTools debugging

1. Open DevTools (F12, or ⌥⌘I on a Mac) → **Sources**.
2. Click a line number to set a **breakpoint**, or write `debugger;` in your code.
3. Reload or trigger the code; it pauses there. Hover variables, use **Scope** and **Watch**, step with F10 (over) and F11 (into).
4. Right-click a breakpoint for a **conditional** breakpoint or a **logpoint**.
5. **Network** shows every request with status, headers and body; **Console** runs code in the paused scope.

See [How to debug in DevTools](/web-reference/how-to-debug-in-devtools) for a walkthrough.

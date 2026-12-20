---
title: "J0: Lab setup"
group: "Part 0: Lab setup"
summary: Get your JavaScript lab ready: browser DevTools, Node.js, VS Code with Live Preview, a page-plus-script template for every module, and the three ways to run code.
labs: [bash-basics]
---
## What you'll do

- Open and use your browser's developer tools
- Check Node.js
- Create the `index.html` + `app.js` template you'll copy for each module
- Learn the three ways you'll run JavaScript in this track

If you haven't installed anything yet, do the shared [Lab setup](/docs/lab-setup) page first.

## Checklist

- [ ] DevTools opens in your browser (Chrome/Edge **⌥⌘I**; Safari: enable *Show features for web developers* in Settings → Advanced, then **⌥⌘C**)
- [ ] `node --version` prints a version
- [ ] VS Code has **Live Preview** and **Prettier**
- [ ] `~/CodingLab/javascript` exists

## Three ways to run JavaScript

| Where | When to use it | How |
|---|---|---|
| **the Academy** | trying the examples in a lesson | edit a block, press **▶ Run** |
| **the browser** | anything with a page: HTML, CSS, DOM, events | open `index.html` with Live Preview |
| **Node.js** | pure logic, scripts, tooling | `node app.js` |

Try each one now. First, here:

```js run
console.log("Lab check:", typeof window !== "undefined" ? "browser" : "node", 6 * 7);
```

## The module template

Create a folder per module with two files:

```bash
mkdir -p ~/CodingLab/javascript/j01
cd ~/CodingLab/javascript/j01
code .
```

`index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>J1 lab</title>
  <script src="app.js" defer></script>
</head>
<body>
  <h1>J1 lab</h1>
  <p>Open DevTools → Console to see the output.</p>
</body>
</html>
```

`app.js`:

```js
"use strict";
console.log("Hello from app.js");
```

Right-click `index.html` in VS Code → **Show Preview** (or open it in your browser with Live Server). Open DevTools → **Console**: you should see `Hello from app.js`. Edit `app.js`, save, and the preview reloads.

Then the same file in Node:

```bash
node app.js
```

It prints the same line. (Code that uses `document` works only in the browser, and you'll see a `ReferenceError` in Node. That's the language vs environment difference from J1.)

## DevTools tour (5 minutes)

| Panel | What it's for |
|---|---|
| **Console** | output, errors, and trying expressions |
| **Elements** | the live HTML and CSS of the page; edit them to experiment |
| **Sources** | your scripts; click a line number to set a breakpoint |
| **Network** | every request the page makes (essential from J24) |
| **Application** | localStorage, cookies (J17) |

> [!HINT]
> In the Console, `$0` is the element you last selected in the Elements panel. Try selecting the `<h1>` and typing `$0.textContent = "Changed!"`.

## Save your progress

```bash
cd ~/CodingLab && git add javascript && git commit -m "J0: lab ready"
```

Next: **J1: How JavaScript runs, and your first programs**.

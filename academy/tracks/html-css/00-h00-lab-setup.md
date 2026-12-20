---
title: "H0: Lab setup"
group: "Part 0: Lab setup"
summary: Get your HTML and CSS lab ready. VS Code with Live Preview, a page-plus-stylesheet template for every module, the Elements and Styles panels in DevTools, and the HTML validator.
---
## What you'll do

- Create a lab folder and the `index.html` + `styles.css` template you'll copy for every module
- Preview pages live while you type
- Use DevTools' **Elements** and **Styles** panels to see what the browser built
- Check your HTML with the **validator**
- Learn the three places you'll write HTML and CSS in this track

If you haven't installed anything yet, do the shared [Lab setup](/docs/lab-setup) page first. You only need a browser and VS Code for this track. No Node.js or .NET is required.

## Checklist

- [ ] VS Code has the **Live Preview** and **Prettier** extensions
- [ ] `~/CodingLab/html-css` exists
- [ ] DevTools opens in your browser (Chrome/Edge **⌥⌘I**; Safari: enable *Show features for web developers* in Settings → Advanced, then **⌥⌘C**)
- [ ] You've validated one page at [validator.w3.org/nu](https://validator.w3.org/nu/)

## Three places you'll write HTML and CSS

| Where | When to use it | How |
|---|---|---|
| **the Academy** | trying the examples in a lesson | edit a block, press **▶ Run**, drag the preview's corner to resize |
| **your lab folder** | practice, projects, anything with several files or images | open `index.html` with Live Preview |
| **DevTools** | experimenting on a live page, debugging | edit an element or a CSS value in place; the change vanishes when you reload |

## The module template

Create a folder for each module with two files:

```bash
mkdir -p ~/CodingLab/html-css/h01
cd ~/CodingLab/html-css/h01
code .
```

`index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>H1 lab</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <h1>H1 lab</h1>
  <p>If this text is dark blue, the stylesheet is connected.</p>
</body>
</html>
```

`styles.css`:

```css
body {
  font-family: system-ui, sans-serif;
  color: navy;
}
```

Right-click `index.html` in VS Code and choose **Show Preview** (Live Preview). Change `navy` to `crimson` and save: the preview updates on its own.

> [!HINT]
> Prefer your real browser? Live Preview also serves the page at an address like `http://127.0.0.1:3000/index.html`. Open that in Chrome or Safari to get the full DevTools.

> [!TIP]
> In VS Code, type `!` in an empty `.html` file and press **Tab**. Emmet writes the whole template skeleton for you. Emmet also expands `ul>li*3` into a list with three items.

## Your folder layout

```text
~/CodingLab/html-css/
  h01/
    index.html
    styles.css
  h02/
  ...
  h21-capstone/
    index.html
    styles.css
    images/
```

Commit after each module, the same as the other tracks:

```bash
cd ~/CodingLab/html-css
git init        # once
git add . && git commit -m "H1: first page"
```

## DevTools: Elements and Styles

Open any page (this one works), then open DevTools and choose the **Elements** tab (**Inspector** in Firefox). Here's what you'll use every module:

| Tool | What it does |
|---|---|
| **Pick element** (the arrow icon, or ⇧⌘C) | click anything on the page to jump to its HTML |
| **Elements** tree | the page as the browser *built* it, after fixing your mistakes |
| **Styles** pane | every CSS rule that applies to the selected element, with overridden ones crossed out |
| **Computed** pane | the final value of every property, and the box model diagram |
| **Device toolbar** (⇧⌘M) | preview the page at phone and tablet sizes |

Try it now: pick a heading on this page, find its `font-size` in **Styles**, and change it. Then reload to undo.

> [!PITFALL]
> The Elements tree is **not** your source file. Browsers repair broken HTML silently, so the tree can differ from what you wrote. To see your file exactly as written, use **View Source** (⌥⌘U), or validate it.

## The HTML validator

Browsers never show HTML errors; they guess. The validator tells you what's actually wrong.

1. Go to [validator.w3.org/nu](https://validator.w3.org/nu/).
2. Choose **Check by: text input**, paste your `index.html`, and press **Check**.
3. Fix every **Error**. Read the **Warnings** too.

In VS Code, the built-in HTML support underlines some problems as you type, but it doesn't replace the validator.

## Smoke test

Paste this into the editable block, press Run, then drag the preview's bottom-right corner to the left. The message changes when the preview is narrower than 500 pixels. That's a **media query**, which you'll learn in H14.

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    body { font-family: system-ui, sans-serif; }
    .wide   { color: seagreen; }
    .narrow { color: crimson; display: none; }
    @media (max-width: 500px) {
      .wide   { display: none; }
      .narrow { display: block; }
    }
  </style>
</head>
<body>
  <p class="wide">Lab check: the preview is wide.</p>
  <p class="narrow">Lab check: the preview is narrow.</p>
  <script>
    addEventListener("load", () =>
      console.log("Lab check: the preview is", innerWidth, "pixels wide. Resize it and press Run again."));
  </script>
</body>
</html>
```

## Self-check

**Q1.** You change a color in the DevTools Styles pane, then reload. What happens, and why?

:::answer
The change disappears. DevTools edits the page in memory, not your file. Copy the value into `styles.css` once you like it.
:::

**Q2.** Why validate HTML when the page already looks fine in the browser?

:::answer
Browsers silently repair broken HTML, and different repairs can break your CSS, your JavaScript or a screen reader. Each browser may also repair it differently. The validator shows what's actually wrong in what you wrote.
:::

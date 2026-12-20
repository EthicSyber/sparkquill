---
title: "JavaScript: zero to hero"
summary: The full JavaScript tutorial, with the HTML and CSS you need along the way. From values and types to the DOM, async, modules and tooling, with runnable examples on every page.
project: 30 small projects → a browser front end for your Expense Tracker API
school: "Web: JavaScript, HTML and CSS"
order: 10
decks: [web-dev]
---
## How this track works

JavaScript is the language of the browser, and with Node.js it runs on servers and in tools too. This track teaches it from zero. **HTML** (page structure) and **CSS** (styling) have their own [HTML & CSS track](/tracks/html-css); do H1–H14 there before J14, the DOM.

Every module follows the same shape as the C# Guide: explanations, hints and pitfalls, practice with hidden solutions, a small project, a quick-reference table and a self-check.

## Runnable examples

Code blocks marked **editable** have a **▶ Run** button. Change the code, press Run, and the output appears underneath. HTML examples show a live preview. The code runs in a sandbox, so you can't break the site or your notes. **Reset** puts the original code back.

```js run
const name = "you";
console.log(`Hello, ${name}! Edit this line and press Run.`);
```

> [!TIP]
> Coming from Python and C#, you already know variables, loops and functions. The modules point out where JavaScript **differs**, because that's where the bugs live: loose equality, `this`, type coercion, and everything being asynchronous.

## The path

| Part | Modules | You'll be able to… |
|---|---|---|
| 1. Language foundations | J1–J9 | write JavaScript programs with types, coercion, strings, logic, functions, arrays and objects |
| 2. HTML and CSS essentials | J10–J13 | check you have the HTML and CSS that JavaScript needs; the full lessons are in the [HTML & CSS track](/tracks/html-css) |
| 3. JavaScript in the browser | J14–J18 | make pages interactive with the DOM, events, forms and storage |
| 4. Deeper JavaScript | J19–J26 | master scope and closures, `this`, classes, modules, errors, async and fetch |
| 5. Real-world JavaScript | J27–J30 | use npm and Vite, TypeScript and tests, and ship a front end for a real API |

The last module connects to the **ASP.NET Core** track: your JavaScript front end talks to the API you build there.

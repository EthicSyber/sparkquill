---
title: "How to: debug in DevTools"
group: How to
summary: A practical tour of browser DevTools: inspecting and live-editing CSS, finding why a style lost, the console, breakpoints and stepping, the network panel, storage, performance and Lighthouse.
---
Open DevTools with **F12**, **Ctrl+Shift+I** (Windows/Linux) or **⌥⌘I** (Mac). Right-click anything → **Inspect** jumps straight to it.

## "Why does it look like that?" (Elements)

1. Inspect the element.
2. **Styles** lists every rule that applies, most specific first. Crossed-out declarations **lost** the cascade; hover to see why, or check the **Computed** tab, which shows the final value and where it came from.
3. Click any value to edit it live; tick boxes to toggle declarations; `+` adds a rule.
4. The **box model** diagram shows margin, border, padding and size. Badges next to elements (`flex`, `grid`) draw the layout lines.
5. `:hov` forces `:hover`, `:focus` and `:focus-visible` so you can style states without chasing the mouse.

Copy what works back into your CSS file: DevTools edits vanish on reload.

## "What's happening?" (Console)

- Red errors include a file and line link: click it.
- `$0` is the element selected in Elements; `$('.card')` and `$$('.card')` are quick `querySelector` / `querySelectorAll`.
- `console.table(data)`, `console.dir(el)`, `copy(obj)` (copies JSON to the clipboard).
- Filter by level (Errors, Warnings) or by text.

## "Why is this value wrong?" (Sources)

1. Open **Sources**, find your file (Ctrl+P / ⌘P), and click a line number to add a **breakpoint**.
2. Trigger the code. Execution pauses; hover variables, read **Scope**, add **Watch** expressions.
3. Step: **F10** over, **F11** into, **Shift+F11** out, **F8** continue.
4. Right-click the gutter for **conditional breakpoints** (`user.id === 7`) and **logpoints** (print without editing code).
5. Breakpoints on events (**Event Listener Breakpoints** → Mouse → click) and on DOM changes (right-click an element → Break on → subtree modifications) find code you can't locate.
6. `debugger;` in your code pauses there when DevTools is open.

## "Did the request work?" (Network)

- Each row is a request: status, type, size, time. Failed ones are red.
- Click one for **Headers** (URL, method, status, CORS headers), **Payload** (what you sent) and **Response** / **Preview** (what came back).
- **Disable cache** while developing; **throttling** (Slow 4G) shows what real users see; right-click → **Copy as fetch / cURL** to replay a request.

## "What's saved?" (Application / Storage)

`localStorage`, `sessionStorage`, cookies, IndexedDB and service workers, all editable. **Clear site data** resets everything for a clean test.

## "Why is it slow?" (Performance and Lighthouse)

- **Lighthouse** gives scores and concrete fixes for performance, accessibility, best practices and SEO. Run it in an incognito window so extensions don't interfere.
- **Performance** → record → do the slow thing → stop. Long yellow bars are JavaScript; purple is layout and style. Look for long tasks (red corner) over 50 ms.

## A debugging routine

1. Reproduce the bug reliably, with the console open.
2. Read the first error message fully; click through to the line.
3. Check the inputs: is the element found? Is the response what you think? (Network, `console.log`, breakpoints.)
4. Change one thing at a time.
5. When it works, remove stray `console.log` and `debugger` lines.

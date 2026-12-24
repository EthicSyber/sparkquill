---
title: Make it yours
summary: Where the name, the colors and the pages of the site live.
tags: [example]
---
## What goes where

| You want to change | Look in |
|---|---|
| quizzes | `decks/`, or make one with the [deck](/decks/first-deck) as a pattern |
| labs | `labs/`, with the [lab](/labs/first-lab) as a pattern |
| lessons | `academy/tracks/` |
| the home page and the menu | the `.html` files in `web/` |
| colors | the theme blocks at the top of `web/assets/css/sparkquill.css` |
| the name in page titles | `web/assets/js/core/site.js` |

## Check your work

```bash
sparkquill check
sparkquill serve
```

`check` lists every problem at once: a broken link, a question without an answer, a file in the wrong place. `serve` builds the site and shows it on your computer.

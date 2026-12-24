---
title: Write a lesson
summary: Front matter, headings, callouts, code and hidden answers.
tags: [example]
decks: [first-deck]
labs: [first-lab]
---
## The file

A lesson is a Markdown file such as `01-write-a-lesson.md`. The number sets the order. The rest is the address of the page, and your visitors' progress is saved under it, so don't change it later.

The block at the top holds the title, a summary, tags, and the decks and labs that belong to the lesson. They show up under **Practice** at the end of this page.

## Code

Code blocks are highlighted when the site is built and get a Copy button:

```python
def spark(name: str) -> str:
    return f"Hello, {name}"
```

A `js run` block runs in a sandbox on the page. Try it:

```js run
const sparks = [1, 2, 3];
console.log(sparks.map((n) => n * 2));
```

## Callouts and hidden answers

> [!TIP]
> There are callouts for tips, notes, pitfalls and challenges.

What does the block above print?

:::answer
`[2, 4, 6]`
:::

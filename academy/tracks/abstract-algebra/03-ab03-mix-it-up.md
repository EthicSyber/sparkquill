---
title: "AB3: Mix it up"
group: "Unit 1: Symmetry and groups"
summary: Forget the shape. Any way to rearrange a row of things is a permutation.
---
## What you'll learn

- what a permutation is
- how many there are
- how to do two of them one after the other

## Without a shape

The moves of a triangle rearrange 3 corners. But you can rearrange anything: books on a shelf, letters of a word, cards in a deck. No shape keeps the things together, so every order is allowed.

> [!NOTE]
> A **permutation** of $`1, 2, \ldots, n`$ says for each place where its thing goes, so that every place gets exactly one thing.

We write it like the moves: `[3, 1, 2, 4]` takes what's at place 1 to place 3, what's at 2 to 1, what's at 3 to 2, and leaves 4 alone.

`[2, 2, 1]` isn't a permutation. Two things go to place 2, and place 3 stays empty.

## How many?

The first thing has $`n`$ places to choose from, the next one $`n - 1`$, and so on. You know that from [DM34](/tracks/discrete-math/dm34-everybody-in-a-row):

```math
n! = n \cdot (n - 1) \cdot \ldots \cdot 2 \cdot 1
```

For 3 things, that's 6. The triangle has 6 moves, too, so there **every** permutation of the corners is a symmetry. For 4 things, there are $`4! = 24`$ permutations, but the square has only 8 moves. If you want to swap two neighboring corners of a square and leave the others, you have to tear it apart.

For a deck of 52 cards, there are $`52!`$ orders, a number with 68 digits. If you shuffle well, nobody in history has ever held a deck in the same order.

All permutations of $`n`$ things together are called $`S_n`$, the **symmetric group**.

## One after the other

It works as for moves: follow each thing. Take $`p`$ as `[3, 1, 2, 4]` and $`s`$ as `[1, 2, 4, 3]`. What's $`sp`$? The one on the right is first.

| From | after p | after s |
|---|---|---|
| 1 | 3 | 4 |
| 2 | 1 | 1 |
| 3 | 2 | 2 |
| 4 | 4 | 3 |

So $`sp`$ is `[4, 1, 2, 3]`. For $`ps`$, start with $`s`$: 1 goes to 3, 2 to 1, 3 to 4, and 4 to 3 and on to 2. That's `[3, 1, 4, 2]`, something else again.

## Brackets

Three in a row: does it matter whether you first put the first two together or the last two? No. Follow one thing: it goes through the first, the second and the third permutation. Brackets don't change its way.

```math
(ab)c = a(bc)
```

So you can leave out the brackets, but you can't change the order.

> [!PITFALL]
> There are two ways to read a list. Here, `[3, 1, 2, 4]` says where things **go**. Somebody else might mean which thing **comes** to each place. That's the way back, as you'll see in [AB6](/tracks/abstract-algebra/ab06-the-way-back). Always ask.

> [!TIP]
> `compose([1, 2, 4, 3], [3, 1, 2, 4])` ([try it](/math#compose%28%5B1%2C%202%2C%204%2C%203%5D%2C%20%5B3%2C%201%2C%202%2C%204%5D%29)) is $`sp`$ from above.

## Practice

Take $`p`$ as `[3, 1, 2, 4]` and $`u`$ as `[2, 1, 4, 3]`.

1. Where does $`p`$ take the thing at place 3?
2. From which place does $`p`$ bring something to place 1?
3. What's $`up`$? Write the list.
4. What's $`pu`$? Write the list.
5. What's $`p^2`$? Write the list.

In general:

6. How many permutations of 5 things are there?
7. How many permutations of 5 things leave the thing at place 5 alone?
8. Is `[4, 2, 4, 1]` a permutation?
9. How many of the 24 permutations of 4 things leave nothing at all alone? Think of the wrong hats in [DM41](/tracks/discrete-math/dm41-everybody-gets-the-wrong-hat).

:::solution Answers
1. $`2`$. That's the third number of the list.
2. From $`2`$. The 1 is the second number of the list.
3. `[4, 2, 1, 3]`. From 1 to 3 and on to 4, from 2 to 1 and on to 2, from 3 to 2 and on to 1, from 4 to 4 and on to 3.
4. `[1, 3, 4, 2]`. From 1 to 2 and on to 1, from 2 to 1 and on to 3, from 3 to 4, from 4 to 3 and on to 2.
5. `[2, 3, 1, 4]`. From 1 to 3 and on to 2, from 2 to 1 and on to 3, from 3 to 2 and on to 1.
6. $`120`$, because $`5! = 120`$.
7. $`24`$, because the other four can go anywhere: $`4! = 24`$.
8. No. The 4 is there twice, and the 3 is missing.
9. $`9`$
:::

## Self-check

> [!CHECK]
> - When is a list a permutation?
> - Why are there $`n!`$ of them?
> - Why don't brackets matter?

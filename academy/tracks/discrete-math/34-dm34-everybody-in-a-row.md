---
title: "DM34: Everybody in a row"
group: "Unit 3: Counting"
summary: The number of orders grows faster than anything you've met so far, and glue and gaps handle the special wishes.
---
## What you'll learn

- what a factorial counts
- how to fill only some of the places
- two tricks: glue things together, and put things into gaps

## Orders

How many orders are there for $`n`$ different things? The first place has $`n`$ choices, the next one $`n - 1`$, and so on down to 1. The product is written with an exclamation mark:

```math
n! = n \cdot (n - 1) \cdot \ldots \cdot 2 \cdot 1
```

Read "$`n`$ **factorial**". An order of things is also called a **permutation**. In the language of [DM23](/tracks/discrete-math/dm23-no-arrow-twice), it's a bijective function from the places to the things.

| $`n`$ | $`n!`$ |
|---|---|
| 1 | 1 |
| 2 | 2 |
| 3 | 6 |
| 4 | 24 |
| 5 | 120 |
| 6 | 720 |
| 10 | 3628800 |

It grows faster than any power: $`20!`$ has 19 digits. A computer that tries a billion orders per second needs 77 years for 20 things.

And $`0! = 1`$. There's one way to put nothing in order, just as there's one empty set.

## Only some places

From 8 runners, how many ways are there to fill first, second and third place? Start as before, and stop after three places:

```math
8 \cdot 7 \cdot 6 = 336
```

With factorials, that's $`\frac{8!}{5!}`$, because the places from 4 to 8 cancel. For $`k`$ places and $`n`$ things, it's $`\frac{n!}{(n - k)!}`$. As a function, it's an injective one: no runner can be on two places.

## Glue

4 math books and 3 novels go on a shelf. The math books have to stand together. In how many ways can you do that?

Glue the math books into one block. Now there are 4 things: the block and 3 novels. They have $`4! = 24`$ orders. Inside the block, the books have $`4! = 24`$ orders of their own. So it's $`24 \cdot 24 = 576`$.

## Gaps

Now the opposite wish: **no** two novels may stand side by side.

"Count the rest" gets messy with three novels. Better: put up the math books first, in $`4! = 24`$ ways. They make 5 gaps, with the ones at both ends:

```text
_ M _ M _ M _ M _
```

Each novel gets a gap of its own. The first novel has 5 choices, the second 4, the third 3. That's $`5 \cdot 4 \cdot 3 = 60`$ ways, so there are $`24 \cdot 60 = 1440`$ in all.

> [!NOTE]
> - "Must be together": **glue** them, count the blocks, and multiply by the orders inside.
> - "Must not be together": put up the others first, and choose **gaps**.

> [!PITFALL]
> Don't forget the orders inside the glue. If two people hold hands, there are still 2 ways for them to stand.

> [!TIP]
> `perm(8, 3)` ([try it](/math#perm%288%2C%203%29)) fills 3 places, and `orders({a, b, c})` ([try it](/math#orders%28%7Ba%2C%20b%2C%20c%7D%29)) writes down all the orders of a small set.

## Practice

1. In how many orders can you play 5 songs?
2. $`\frac{9!}{7!}`$
3. A club with 10 members needs a chair, a deputy and a treasurer, three different people. How many ways are there?
4. How many words with 4 different letters can you make from a, b, c, d, f and g?
5. 5 people sit on a bench, and 2 of them want to sit side by side. How many ways are there?
6. 3 cats and 3 dogs stand in a row, and all the cats stand together. How many ways are there?
7. 3 cats and 4 dogs stand in a row, and no two cats are side by side. How many ways are there?
8. 3 cats and 3 dogs stand in a row, and cats and dogs take turns. How many ways are there?
9. How many zeros are at the end of $`10!`$?

:::solution Answers
1. $`120`$
2. $`72`$, because $`9 \cdot 8 = 72`$.
3. $`720`$, because $`10 \cdot 9 \cdot 8 = 720`$.
4. $`360`$, because $`6 \cdot 5 \cdot 4 \cdot 3 = 360`$.
5. $`48`$, because $`4! \cdot 2 = 48`$.
6. $`144`$, because $`4! \cdot 3! = 144`$.
7. $`1440`$. The dogs have $`4! = 24`$ orders and make 5 gaps, and $`5 \cdot 4 \cdot 3 = 60`$.
8. $`72`$. The first one is a cat or a dog, and then it's $`3! \cdot 3!`$, so $`2 \cdot 36 = 72`$.
9. $`2`$. Each zero needs a 2 and a 5, and only 5 and 10 have a 5 in them.
:::

## Self-check

> [!CHECK]
> - Why is $`0! = 1`$?
> - When do you use glue, and when gaps?
> - What kind of function is a permutation?

## Checkpoint

All the things in this lesson were different. What if two of them look the same? In [DM35](/tracks/discrete-math/dm35-divide-by-the-doubles), you count too much on purpose, and then divide.

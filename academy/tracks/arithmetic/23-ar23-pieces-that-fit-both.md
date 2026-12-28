---
title: "AR23: Pieces that fit both"
group: "Unit 2: Fractions"
summary: Find the smallest bottom that two fractions can share.
---
## What you'll learn

- how to find a bottom that works for two fractions
- why the smallest one saves you work
- what bus schedules have to do with it

## Halves and thirds

Take a bar and mark the half. Take another one and mark the third. Into which pieces can you cut both, so that the marks fall exactly between two pieces?

```graph
alt: Three bars of the same length, cut into 2, 3 and 6 parts. Each mark of the first two bars is also a mark of the third one.
grid: none
x: -0.5..15.5
y: -0.4..4.6
polygon (0, 3.2) (6, 3.2) (6, 4.2) (0, 4.2)
segment (6, 3.2) (12, 3.2)
segment (6, 4.2) (12, 4.2)
segment (12, 3.2) (12, 4.2)
text (13.8, 3.7) "halves"
polygon (0, 1.6) (4, 1.6) (4, 2.6) (0, 2.6)
segment (4, 1.6) (12, 1.6)
segment (4, 2.6) (12, 2.6)
segment (12, 1.6) (12, 2.6)
segment (8, 1.6) (8, 2.6)
text (13.8, 2.1) "thirds"
segment (0, 0) (12, 0)
segment (0, 1) (12, 1)
segment (12, 0) (12, 1)
segment (0, 0) (0, 1)
segment (2, 0) (2, 1)
segment (4, 0) (4, 1)
segment (6, 0) (6, 1)
segment (8, 0) (8, 1)
segment (10, 0) (10, 1)
text (13.8, 0.5) "sixths"
```

Sixths work. A half is 3 of them, and a third is 2 of them. You need a number that 2 goes into **and** 3 goes into.

> [!NOTE]
> The new bottom has to be in the table of **both** bottoms. The smallest such number is the **least common multiple** of the two.

## How to find it

*Quarters and sixths?* Go through the table of the larger number, and stop as soon as the other one fits:

- 6: does 4 go into it? No.
- 12: does 4 go into it? Yes.

So it's 12. That's fast, because you start with the larger one.

There are two easy cases:

- **One bottom goes into the other.** With $`\frac{1}{3}`$ and $`\frac{1}{12}`$, take 12. Only the thirds need to be cut.
- **They have nothing in common.** With 4 and 9, nothing is shorter than $`4 \times 9 = 36`$.

And if you don't see anything, multiply the bottoms. The product always works. It's just larger than necessary, and you'll have to shorten at the end.

## Write both with it

*Give $`\frac{3}{4}`$ and $`\frac{5}{6}`$ the same bottom.* You've found 12.

```math
\frac{3}{4} = \frac{3 \times 3}{4 \times 3} = \frac{9}{12} \qquad \frac{5}{6} = \frac{5 \times 2}{6 \times 2} = \frac{10}{12}
```

Each fraction gets its own factor: the one that leads from its bottom to 12.

> [!PITFALL]
> Change the top, too! $`\frac{3}{4}`$ isn't $`\frac{3}{12}`$. That would be a quarter.

## Buses and bells

*One bus leaves every 12 minutes, another one every 15 minutes. At 8:00, they leave together. When does that happen again?*

You're looking for a number in the table of 12 and in the table of 15. Go through the 15s: 15, 30, 45, 60. The 12 goes into 60. So it's an hour later, at 9:00.

The same question, without a single fraction. Common multiples turn up whenever two things with their own rhythm meet again.

> [!TIP]
> `lcm(4, 6)` ([try it](/math#lcm%284%2C%206%29)) finds the smallest common multiple, and `samebottom(3/4, 5/6)` ([try it](/math#samebottom%283%2F4%2C%205%2F6%29)) writes the fractions with it.

## Practice

What's the smallest common bottom?

1. $`\frac{1}{2}`$ and $`\frac{1}{5}`$
2. $`\frac{1}{6}`$ and $`\frac{1}{9}`$
3. $`\frac{1}{4}`$ and $`\frac{1}{16}`$
4. $`\frac{1}{8}`$ and $`\frac{1}{12}`$
5. $`\frac{1}{2}`$, $`\frac{1}{3}`$ and $`\frac{1}{4}`$

Find the number:

6. How many twentieths are $`\frac{3}{5}`$?
7. $`\frac{5}{6}`$ and $`\frac{4}{9}`$ get the smallest common bottom. What's the new top of $`\frac{5}{6}`$?
8. And the new top of $`\frac{4}{9}`$?
9. One light blinks every 6 seconds, another one every 8 seconds. Now they blink together. After how many seconds does it happen again?

:::solution Answers
1. $`10`$. They have nothing in common, so $`2 \times 5`$.
2. $`18`$. 9 doesn't work, 18 does.
3. $`16`$. 4 goes into 16.
4. $`24`$. 12 doesn't work, 24 does.
5. $`12`$. It's in the table of 4, and 3 goes into it. The 2 fits anyway.
6. $`12`$: $`\frac{3}{5} = \frac{12}{20}`$
7. $`15`$. The bottom is 18, so it's times 3.
8. $`8`$. It's times 2.
9. $`24`$. The 8 needs three rounds, the 6 needs four.
:::

## Self-check

> [!CHECK]
> - What does a common bottom have to be able to do?
> - Why do you go through the table of the larger number?
> - Which bottom always works, without thinking?

## Checkpoint

You can cut two fractions into the same pieces. The rest is counting. In [AR24](/tracks/arithmetic/ar24-cut-then-add), you put both together, and then you can add any fractions.

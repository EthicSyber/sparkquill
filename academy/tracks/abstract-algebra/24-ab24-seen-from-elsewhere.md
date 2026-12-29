---
title: "AB24: Seen from elsewhere"
group: "Unit 2: Inside a group"
summary: Walk around the table, and a flip looks like another flip. Which moves are the same, seen from somewhere else?
---
## What you'll learn

- what conjugates are
- how to work one out for loops in your head
- when two permutations are conjugates

## Walk around the table

A square lies on a table, and you flip it over the line through the middles of two sides, the one that runs from top to bottom. Your friend stands a quarter turn further along the table. For them, you've flipped it over the line from left to right. It's the same kind of move, seen from elsewhere.

How do you calculate that? Turn the square so that it looks to you as it does to your friend, do the flip, and turn it back:

> [!NOTE]
> $`xax^{-1}`$ is the **conjugate** of $`a`$ by $`x`$. Do it from right to left: first undo $`x`$, then do $`a`$, then do $`x`$.

For the square, $`tft^{-1} = t \cdot t f = t^2 f`$, because $`f`$ turns the direction around when a turn jumps over it. So $`f`$ and $`t^2 f`$ are conjugates. The flips over the diagonals, $`tf`$ and $`t^3 f`$, are conjugates, too. But from no place does a flip over a side look like a flip over a diagonal.

If the order doesn't matter, then $`xax^{-1} = axx^{-1} = a`$. So everybody looks the same from everywhere, and there's nothing to see.

## Loops make it easy

For permutations, there's a wonderful shortcut. What's $`xax^{-1}`$ for $`a = (1 2 3)`$?

> Suppose $`x`$ takes 1 to 5. What does $`xax^{-1}`$ do with 5? First back to 1, then $`a`$ takes it to 2, then $`x`$ takes it to wherever 2 goes. So 5 goes to $`x(2)`$. ∎

> [!NOTE]
> To conjugate a loop with $`x`$, replace each number by the one that $`x`$ sends it to:
>
> $`x \, (a \; b \; c) \, x^{-1} = (x(a) \; x(b) \; x(c))`$

**An example.** Take $`x = (1 4)`$ and $`a = (1 2 3)`$. $`x`$ sends 1 to 4 and leaves 2 and 3. So the conjugate is $`(4 2 3)`$, which is the same as $`(2 3 4)`$.

The numbers change, but the lengths of the loops stay. And the other way round: if two permutations have loops of the same lengths, you can write one below the other and read off a fitting $`x`$.

> [!NOTE]
> In $`S_n`$, two permutations are conjugates exactly when their loops have the same lengths.

So $`S_4`$ has five kinds of members, as many as there are ways to split 4 into a sum:

| Lengths | Example | How many |
|---|---|---|
| 1 + 1 + 1 + 1 | $`e`$ | 1 |
| 2 + 1 + 1 | $`(1 2)`$ | 6 |
| 2 + 2 | $`(1 2)(3 4)`$ | 3 |
| 3 + 1 | $`(1 2 3)`$ | 8 |
| 4 | $`(1 2 3 4)`$ | 6 |

You know this idea from matrices: $`PAP^{-1}`$ was the same machine in other words, in [LA41](/tracks/linear-algebra/la41-the-same-machine-in-other-words).

## Useful for puzzles

You know a series of turns that swaps two corners of a puzzle, but the wrong two. Bring the right ones there with some moves $`x`$, do your series, and undo $`x`$. That's a conjugate, and every solver of Rubik's cube uses it all the time.

> [!PITFALL]
> $`x`$ goes in front, and $`x^{-1}`$ behind. The other way round, $`x^{-1}ax`$ is a conjugate, too, but usually a different one.

> [!TIP]
> `conjugates(D_4, f)` ([try it](/math#conjugates%28D_4%2C%20f%29)) shows how one member looks from everywhere, and `conjugates(S_4)` ([try it](/math#conjugates%28S_4%29)) lists all kinds.

## Practice

Work out $`xax^{-1}`$. Write it as a loop, and start with the smallest number.

1. $`x = (1 2)`$ and $`a = (1 3)`$
2. $`x = (1 2 3)`$ and $`a = (1 2)`$
3. $`x = (1 4)`$ and $`a = (1 2 3)`$
4. $`x = (1 2)(3 4)`$ and $`a = (1 2 3 4)`$

And now:

5. How many different kinds of members does $`S_5`$ have, up to conjugates?
6. How many conjugates does $`(1 2)`$ have in $`S_4`$, itself included?
7. $`a`$ has the order 6. What's the order of $`xax^{-1}`$?
8. How many conjugates does 5 have in $`Z_{12}`$, itself included?
9. Are $`(1 2)(3 4)`$ and $`(1 2 3 4)`$ conjugates in $`S_4`$?

:::solution Answers
1. (2 3). 1 becomes 2, and 3 stays.
2. (2 3). 1 becomes 2, and 2 becomes 3.
3. (2 3 4). 1 becomes 4, and $`(4 2 3)`$ is the same loop.
4. (1 4 3 2). You get $`(2 1 4 3)`$, which is the same loop.
5. $`7`$, as many as there are ways to split 5 into a sum.
6. $`6`$, all swaps of two.
7. $`6`$. $`(xax^{-1})^n = xa^n x^{-1}`$, so both are home at the same time.
8. $`1`$. If the order doesn't matter, everybody is alone.
9. No. Their loops have different lengths.
:::

## Self-check

> [!CHECK]
> - What does $`xax^{-1}`$ mean in words?
> - How do you conjugate a loop?
> - Which permutations of $`S_n`$ are conjugates?

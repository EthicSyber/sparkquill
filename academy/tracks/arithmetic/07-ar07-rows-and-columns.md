---
title: "AR7: Rows and columns"
group: "Unit 1: Whole numbers"
summary: Multiplying counts a rectangle, and turning the rectangle explains why you may swap the numbers.
---
## What you'll learn

- what multiplying means, in two pictures
- why $`3 \times 7`$ and $`7 \times 3`$ are the same
- what happens with 0 and 1

## Again and again

Four boxes with six eggs each. You could add: $`6 + 6 + 6 + 6 = 24`$. The short way to write it is

```math
4 \times 6 = 24
```

Read it as "4 times 6". The numbers 4 and 6 are the **factors**, and 24 is the **product**. You'll also see a dot, $`4 \cdot 6`$, and on a computer a star, `4*6`. From algebra on, the dot is more common, because $`\times`$ looks too much like the letter x.

## A rectangle of squares

Here are 4 rows with 6 squares each. Move the sliders to change them:

```graph
alt: A rectangle on a grid of squares. Two sliders set how many rows and how many columns it has.
x: -0.5..10.5
y: -0.5..8.5
xstep: 1
ystep: 1
size: equal
slider a = 4 (1..8 step 1)
slider b = 6 (1..10 step 1)
polygon (0, 0) (b, 0) (b, a) (0, a)
show "rows" = a
show "in each row" = b
show "squares" = a*b
```

You don't count the squares one by one. You count one row and one column, and multiply. That's how you find the seats in a cinema, the tiles on a wall and the pixels on a screen.

Now turn your head to the side. The 4 rows of 6 have become 6 rows of 4. Not a single square was added or lost.

> [!NOTE]
> In a product, you may **swap** the factors: $`4 \times 6 = 6 \times 4`$. With three factors, you may choose where to start: $`(2 \times 7) \times 5 = 7 \times (2 \times 5)`$.

As with sums, this lets you look for friends. 2 and 5 make 10:

```math
2 \times 7 \times 5 = 7 \times 10 = 70
```

## One and nothing

- $`1 \times 9 = 9`$. One row of 9. Multiplying by 1 changes nothing.
- $`0 \times 9 = 0`$. No rows, no squares. It doesn't matter how long the rows would have been.

> [!PITFALL]
> Adding and multiplying treat 0 and 1 differently. $`9 + 0 = 9`$, but $`9 \times 0 = 0`$. And $`9 + 1 = 10`$, but $`9 \times 1 = 9`$.

## Cut the rectangle

Cut a rectangle with 7 columns after the fifth one. You get two smaller rectangles, with the same number of rows:

```graph
alt: A rectangle with 6 rows and 7 columns, cut after column 5. The parts have 30 and 12 squares.
x: -0.5..7.5
y: -0.5..6.5
xstep: 1
ystep: 1
size: equal
polygon (0, 0) (5, 0) (5, 6) (0, 6)
polygon (5, 0) (7, 0) (7, 6) (5, 6)
text (2.5, 3) "6 x 5 = 30"
text (6, 3) "12"
```

```math
6 \times 7 = 6 \times 5 + 6 \times 2 = 30 + 12 = 42
```

> [!NOTE]
> You may **split** a factor and multiply the parts: $`6 \times (5 + 2) = 6 \times 5 + 6 \times 2`$.

Remember this picture. Long multiplication is nothing but this cut, and so is a good part of algebra.

> [!TIP]
> `6*(5 + 2)` ([try it](/math#6%2A%285%20%2B%202%29)) goes the other way, brackets first. Both ways lead to 42.

## Practice

1. Write as a product and work it out: $`8 + 8 + 8`$
2. A tray has 5 rows with 4 muffins each. How many muffins?
3. $`0 \times 57`$
4. $`1 \times 57`$
5. $`5 \times 9 \times 2`$
6. $`7 \times 8`$ is 56. What's $`8 \times 7`$?
7. $`7 \times 8`$ is 56. What's $`7 \times 9`$?
8. $`4 \times 12`$. Split the 12 into 10 and 2.
9. A chocolate bar has 6 rows of 4 pieces. You eat one whole row. How many pieces are left?

:::solution Answers
1. $`24`$, from $`3 \times 8`$
2. $`20`$
3. $`0`$
4. $`57`$
5. $`90`$: $`5 \times 2 = 10`$, and then $`10 \times 9`$.
6. $`56`$. It's the same rectangle, turned.
7. $`63`$. One more row of 7.
8. $`48`$: $`40 + 8`$
9. $`20`$. 5 rows of 4 are left.
:::

## Self-check

> [!CHECK]
> - Why does a rectangle show that you may swap the factors?
> - What's $`0 \times 0`$, and what's $`0 + 0`$?
> - How do you get $`6 \times 8`$ from $`6 \times 7 = 42`$?

## Checkpoint

You know what times means. In [AR8](/tracks/arithmetic/ar08-fewer-facts-than-you-think), these pictures shrink the times table to fifteen facts.

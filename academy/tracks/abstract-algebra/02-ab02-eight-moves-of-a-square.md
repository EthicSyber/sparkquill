---
title: "AB2: Eight moves of a square"
group: "Unit 1: Symmetry and groups"
summary: All moves of a square in one table. Two of them are enough to make the others.
---
## What you'll learn

- the eight symmetries of a square
- how two moves make all the others
- one rule that replaces a whole table

## The eight moves

Number the places of a square to the left, from the top right: 1, 2, 3, 4.

```graph
alt: Three squares with numbers at their corners. At the start, 1 is at the top right, 2 at the top left, 3 at the bottom left and 4 at the bottom right. After a quarter turn to the left, 4 is at the top right, 1 at the top left, 2 at the bottom left and 3 at the bottom right. After the flip from side to side, 2 is at the top right, 1 at the top left, 4 at the bottom left and 3 at the bottom right.
title: A quarter turn, and a flip from side to side
grid: none
x: -2..10
y: -2.5..2
segment (0.8485, 0.8485) (-0.8485, 0.8485)
segment (-0.8485, 0.8485) (-0.8485, -0.8485)
segment (-0.8485, -0.8485) (0.8485, -0.8485)
segment (0.8485, -0.8485) (0.8485, 0.8485)
text (1.1201, 1.1201) "1"
text (-1.1201, 1.1201) "2"
text (-1.1201, -1.1201) "3"
text (1.1201, -1.1201) "4"
text (0, -2.1) "start"
segment (4.8485, 0.8485) (3.1515, 0.8485)
segment (3.1515, 0.8485) (3.1515, -0.8485)
segment (3.1515, -0.8485) (4.8485, -0.8485)
segment (4.8485, -0.8485) (4.8485, 0.8485)
text (5.1201, 1.1201) "4"
text (2.8799, 1.1201) "1"
text (2.8799, -1.1201) "2"
text (5.1201, -1.1201) "3"
text (4, -2.1) "q"
segment (8.8485, 0.8485) (7.1515, 0.8485)
segment (7.1515, 0.8485) (7.1515, -0.8485)
segment (7.1515, -0.8485) (8.8485, -0.8485)
segment (8.8485, -0.8485) (8.8485, 0.8485)
text (9.1201, 1.1201) "2"
text (6.8799, 1.1201) "1"
text (6.8799, -1.1201) "4"
text (9.1201, -1.1201) "3"
text (8, -2.1) "f"
```

Call the quarter turn to the left $`q`$, and the flip from side to side $`f`$. The turns are easy: $`e, q, q^2, q^3`$. The others come from flipping first and turning afterwards:

| Move | List | What it is |
|---|---|---|
| $`e`$ | `[1, 2, 3, 4]` | nothing |
| $`q`$ | `[2, 3, 4, 1]` | quarter turn |
| $`q^2`$ | `[3, 4, 1, 2]` | half turn |
| $`q^3`$ | `[4, 1, 2, 3]` | three quarters, or a quarter to the right |
| $`f`$ | `[2, 1, 4, 3]` | flip from side to side |
| $`qf`$ | `[3, 2, 1, 4]` | flip through the corners 2 and 4 |
| $`q^2 f`$ | `[4, 3, 2, 1]` | flip from top to bottom |
| $`q^3 f`$ | `[1, 4, 3, 2]` | flip through the corners 1 and 3 |

So **two** moves are enough: with $`q`$ and $`f`$, you can make all eight. They **generate** the whole collection.

## One rule for everything

What's $`fq`$, first the turn and then the flip? From 1, the turn leads to 2, and the flip leads back to 1. From 2, you get to 3 and then to 4. So it's `[1, 4, 3, 2]`, and that's $`q^3 f`$.

```math
f q = q^3 f
```

Read it like this: when a quarter turn jumps over a flip, it changes its direction. A flipped square turns the other way round. Like a clock in a mirror!

With this rule, $`q^4 = e`$ and $`f^2 = e`$, you can work out every product without a drawing. Move all the $`f`$ to the right, and shorten:

```math
(q f)(q f) = q (f q) f = q (q^3 f) f = q^4 f^2 = e
```

That's right: $`qf`$ is a flip, and two flips of the same kind cancel.

## The family of the polygons

The eight moves of the square are called $`D_4`$, the **dihedral group** with four corners. The triangle has $`D_3`$ with 6 moves, and a regular polygon with $`n`$ corners has $`D_n`$ with $`2n`$ moves. The rule is the same for all of them, if $`t`$ is the smallest turn:

> [!NOTE]
> In $`D_n`$: $`\quad t^n = e, \quad f^2 = e, \quad ft = t^{n-1} f`$

What's "group" supposed to mean? Soon you'll know. For now, it's a collection of moves that you can do one after the other, and undo.

## Paint a corner

Paint one corner of the square red. Now fewer moves put it back so that nobody can tell: nothing, and the flip through the red corner. Two of eight. If you paint the opposite corner red, too, there are four. **Less symmetry means a smaller collection**, and it always sits inside the large one.

> [!PITFALL]
> Some books write $`D_8`$ for the moves of the square, because there are eight of them. Here, the small number counts the corners.

> [!TIP]
> `symmetries(4)` ([try it](/math#symmetries%284%29)) shows all eight moves, and `compose([2, 1, 4, 3], [2, 3, 4, 1])` ([try it](/math#compose%28%5B2%2C%201%2C%204%2C%203%5D%2C%20%5B2%2C%203%2C%204%2C%201%5D%29)) is $`fq`$.

## Practice

For the square:

1. What's $`q^2`$ after $`q^3`$, as a power of $`q`$ with a small number: $`e`$, $`q`$, $`q^2`$ or $`q^3`$?
2. What's $`q^{2026}`$, written the same way?
3. First flip from side to side, then from top to bottom. Is the result a quarter turn, a half turn or a flip?
4. How do you undo $`q`$: with $`q`$, $`q^2`$ or $`q^3`$?
5. Which list is $`fq^2`$?
6. How many of the eight moves undo themselves?

In general:

7. How many moves does $`D_{10}`$ have?
8. How many flips are in $`D_7`$?
9. Two opposite corners of a square are painted red. How many of the eight moves keep the picture as it is?

:::solution Answers
1. $`q`$. $`q^5 = q^4 q`$, and four quarter turns do nothing.
2. $`q^2`$. $`2026 = 4 \cdot 506 + 2`$
3. A half turn. $`q^2 f f = q^2`$
4. With $`q^3`$, because $`q^3 q = q^4 = e`$.
5. `[4, 3, 2, 1]`. From 1 to 3 and on to 4, from 2 to 4 and on to 3, and so on. A half turn doesn't care about the direction: $`fq^2 = q^2 f`$.
6. $`6`$: nothing, the half turn and all four flips.
7. $`20`$
8. $`7`$
9. $`4`$: nothing, the half turn, and the flips through the corners 1 and 3 and through the corners 2 and 4.
:::

## Self-check

> [!CHECK]
> - Which two moves make all the others?
> - What happens to a turn when it jumps over a flip?
> - What does painting a corner do to the number of symmetries?

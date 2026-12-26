---
title: "GE21: Is it a parallelogram?"
group: "Unit 3: Four sides and more"
summary: Four tests, each of them enough. Folding tables and ironing boards rely on one.
---
## What you'll learn

- how to show that a quadrilateral is a parallelogram
- which test fits what you know
- which test looks good and fails

## Four converses

In [GE20](/tracks/geometry/ge20-parallelograms) you went from the parallelogram to its properties. Now go the other way. Every converse needs a proof of its own, and here all of them turn out to be true:

| If in a quadrilateral … | then it's a parallelogram |
|---|---|
| both pairs of opposite **sides** are equal | yes |
| both pairs of opposite **angles** are equal | yes |
| the **diagonals** cut each other in half | yes |
| **one** pair of sides is equal **and** parallel | yes |

## Why the diagonal test works

*Given: $`M`$ is the midpoint of $`AC`$ and of $`BD`$. Prove: $`ABCD`$ is a parallelogram.*

```graph
alt: Two segments A C and B D that cross at the midpoint of both, M. Their ends make the quadrilateral A B C D.
title: Two sticks, joined in the middle
grid: none
x: -1..9
y: -0.9..4.2
point A = (0, 0)
point B = (6, 0)
point C = (8, 3.2)
point D = (2, 3.2)
point M = (4, 1.6)
segment A C
segment B D
segment A B
segment C D
equal A M
equal M C
equal 2 B M
equal 2 M D
angle A M B
angle C M D
angle 2 B A M
angle 2 D C M
```

| Step | Reason |
|---|---|
| 1. $`AM = CM`$ and $`BM = DM`$ | given |
| 2. $`\angle AMB = \angle CMD`$ | vertical angles |
| 3. $`\triangle AMB \cong \triangle CMD`$ | SAS |
| 4. $`\angle BAM = \angle DCM`$ | matching angles |
| 5. $`AB \parallel CD`$ | alternate interior angles are equal ([GE7](/tracks/geometry/ge07-are-they-parallel)) |
| 6. $`BC \parallel DA`$ | the same with the other two triangles |

That's how an ironing board works. The two legs are joined exactly in the middle, so their ends always make a parallelogram, and the board stays level at every height.

The side test works the same way: draw a diagonal, find two congruent triangles by SSS, and read off the alternate interior angles. For the last test it's SAS, because the parallel pair gives you the angle in between.

And the angle test needs no triangles at all. If the angles are $`a`$, $`b`$, $`a`$ and $`b`$, they add up to 360°, so $`a`$ and $`b`$ are 180° together. Same-side interior angles that add up to 180° make parallel lines.

## Three tests that fail

> [!PITFALL]
> **One pair parallel, the other pair equal** isn't enough. The two equal sides can lean toward each other. That shape is a trapezoid, and you'll meet it in [GE23](/tracks/geometry/ge23-trapezoids-and-kites).

Two more that don't work: *one* pair of equal sides, and *one* pair of equal angles. Look at this kite. $`\angle B`$ and $`\angle D`$ are equal, and it's no parallelogram.

```graph
alt: A kite A B C D. The angles at B and D are equal, but the sides A B and D C aren't parallel.
grid: none
x: -1..7
y: -2.8..2.8
point A = (0, 0)
point B = (2, -2)
point C = (6, 0)
point D = (2, 2)
polygon A B C D
angle A B C
angle C D A
equal A B
equal D A
equal 2 B C
equal 2 C D
```

## With numbers

*In a quadrilateral, $`AB`$ is $`3x + 2`$ long, $`CD`$ is $`5x - 8`$, $`BC`$ is $`2x + 1`$ and $`DA`$ is $`x + 6`$. Is there an $`x`$ for which it's a parallelogram?*

Both pairs must be equal. The first pair gives

```math
\begin{aligned}
3x + 2 &= 5x - 8 && \text{subtract } 3x \\
2 &= 2x - 8 && \text{add 8} \\
10 &= 2x && \text{divide by 2} \\
5 &= x
\end{aligned}
```

Does $`x = 5`$ fit the second pair, too? $`2 \cdot 5 + 1 = 11`$ and $`5 + 6 = 11`$. Yes, so for $`x = 5`$ it's a parallelogram.

> [!TIP]
> Choose the test by what you have. Sides given? Compare opposite sides. A drawing with parallel lines? One pair that's equal and parallel. Points on a grid? The midpoints of the diagonals are the quickest.

## On a grid

*Are $`A(1, 1)`$, $`B(6, 2)`$, $`C(8, 6)`$ and $`D(3, 5)`$ the corners of a parallelogram?* Find the middle of each diagonal. The middle between two numbers is half of their sum:

- from $`A`$ to $`C`$: $`\frac{1 + 8}{2} = 4.5`$ and $`\frac{1 + 6}{2} = 3.5`$
- from $`B`$ to $`D`$: $`\frac{6 + 3}{2} = 4.5`$ and $`\frac{2 + 5}{2} = 3.5`$

It's the same point, so the diagonals cut each other in half. Yes.

## Practice

Is $`ABCD`$ surely a parallelogram?

1. $`AB = CD`$ and $`BC = DA`$
2. $`AB = CD`$ and $`AB \parallel CD`$
3. $`AB = CD`$ and $`BC \parallel DA`$
4. The angles are 75°, 105°, 75° and 105°, in this order.
5. The angles are 75°, 75°, 105° and 105°, in this order.

Go on.

6. $`AB`$ is $`2x + 9`$ long, $`CD`$ is $`6x - 7`$, and $`AB \parallel CD`$. For which $`x`$ is it a parallelogram?
7. $`\angle A`$ is $`4x`$, $`\angle B`$ is $`2x + 30`$, $`\angle C`$ is 100° and $`\angle D`$ is 80°. For which $`x`$ is it a parallelogram?
8. Three corners of a parallelogram $`ABCD`$ are $`A(0, 0)`$, $`B(5, 1)`$ and $`C(7, 4)`$. Where is $`D`$?
9. Prove the fourth test: if $`AB = CD`$ and $`AB \parallel CD`$, then $`ABCD`$ is a parallelogram.

:::solution Answers
1. Yes. Both pairs of opposite sides are equal.
2. Yes. One pair is equal and parallel.
3. No. The equal sides can lean toward each other.
4. Yes. Opposite angles are equal.
5. No. The equal angles are next to each other, not opposite.
6. $`x = 4`$, from $`2x + 9 = 6x - 7`$. Then the parallel pair is also equal.
7. $`x = 25`$, from $`4x = 100`$. It also fits the other pair, because $`2 \cdot 25 + 30 = 80`$.
8. At $`(2, 3)`$. From $`B`$ to $`C`$ it's 2 to the right and 3 up, and $`AD`$ has to be the same step.
9. Draw $`AC`$. $`\angle BAC = \angle DCA`$ (alternate interior angles), $`AB = CD`$, and $`AC`$ belongs to both triangles. By SAS, $`\triangle ABC \cong \triangle CDA`$. So $`\angle ACB = \angle CAD`$, and because these are alternate interior angles, $`BC \parallel DA`$.
:::

## Self-check

> [!CHECK]
> - Which four tests are there?
> - Why does an ironing board stay level?
> - Which two conditions together look good, but aren't enough?

## Checkpoint

Some parallelograms can do more than others: [GE22](/tracks/geometry/ge22-rectangles-rhombuses-squares).

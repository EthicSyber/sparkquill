---
title: "GE24: The midsegment"
group: "Unit 3: Four sides and more"
summary: Join the midpoints of two sides, and you get the third side again, half as long.
---
## What you'll learn

- what the midsegment of a triangle is
- why it's parallel to the third side, and half as long
- how it works in a trapezoid

## Join two midpoints

Take a triangle, mark the midpoints of two sides, and join them. That segment is a **midsegment**. Drag the corners and compare it with the side below:

```graph
alt: A triangle A B C that you can drag. M is the midpoint of A C, and N is the midpoint of B C. The segment M N is always half as long as A B, and has the same direction.
grid: none
x: -5..6
y: -3..5
drag A = (-4, -2) step 1
drag B = (4, -2) step 1
drag C = (0, 4) step 1
point M = ((A_x + C_x)/2, (A_y + C_y)/2)
point N = ((B_x + C_x)/2, (B_y + C_y)/2)
polygon A B C
segment M N
show "AB" = dist(A, B)
show "MN" = dist(M, N)
```

> **A midsegment of a triangle is parallel to the third side, and half as long.**

## Why

*Given: $`M`$ is the midpoint of $`AC`$, and $`N`$ is the midpoint of $`BC`$.* Make $`MN`$ longer beyond $`N`$, by its own length, to a point $`P`$. So $`N`$ is the midpoint of $`MP`$ as well.

```graph
alt: The triangle A B C with the midsegment M N. It goes on beyond N to P, just as far again. P is joined to B. This makes a second triangle, N B P, and the quadrilateral A B P M.
title: Go on just as far, to P
grid: none
x: -1..10
y: -0.9..5.4
point A = (0, 0)
point B = (6, 0)
point C = (2, 4.6)
point M = (1, 2.3)
point N = (4, 2.3)
point P = (7, 2.3)
polygon A B C
segment M P
segment P B
equal M N
equal N P
equal 2 C N
equal 2 N B
angle C N M
angle B N P
```

| Step | Reason |
|---|---|
| 1. $`\triangle CNM \cong \triangle BNP`$ | SAS: $`CN = BN`$, vertical angles at $`N`$, $`MN = PN`$ |
| 2. $`BP = CM`$, and so $`BP = AM`$ | matching sides, and $`M`$ is the midpoint of $`AC`$ |
| 3. $`BP \parallel AC`$ | $`\angle NBP = \angle NCM`$, alternate interior angles |
| 4. $`ABPM`$ is a parallelogram | one pair of sides, $`AM`$ and $`BP`$, is equal and parallel |
| 5. $`MP \parallel AB`$ and $`MP = AB`$ | opposite sides of a parallelogram |

$`MN`$ is half of $`MP`$. So it's half of $`AB`$, and parallel to it.

Congruent triangles, alternate interior angles, the fourth test for a parallelogram: everything you've learned in this unit and the last one is in these five lines.

## Use it

*How wide is a lake between $`A`$ and $`B`$? You can't walk across. Choose a point $`C`$ on land, mark the midpoints of $`AC`$ and $`BC`$, and measure between them: 85 m.* Then the lake is

```math
2 \cdot 85 = 170
```

meters wide.

*A midsegment is $`x + 4`$ long, and the side parallel to it is $`3x - 1`$.* The side is **twice** the midsegment:

```math
\begin{aligned}
3x - 1 &= 2(x + 4) && \text{multiply out} \\
3x - 1 &= 2x + 8 && \text{subtract } 2x \\
x - 1 &= 8 && \text{add 1} \\
x &= 9
\end{aligned}
```

The midsegment is 13 long, and the side $`3 \cdot 9 - 1 = 26`$.

> [!PITFALL]
> Don't set the midsegment **equal** to the side. Double the short one, or halve the long one.

## Four in one

Draw all three midsegments, and they cut the triangle into four small ones. Each small one has sides that are half as long as the large ones. By SSS, all four are congruent.

```graph
alt: A triangle A B C with all three midsegments, K L, L M and M K. They cut it into four triangles of the same size and shape.
title: Four congruent triangles
grid: none
x: -1..8
y: -0.9..5.4
point A = (0, 0)
point B = (7, 0)
point C = (2.4, 4.6)
point K = (3.5, 0)
point L = (4.7, 2.3)
point M = (1.2, 2.3)
polygon A B C
polygon K L M
equal A K
equal K B
equal M L
```

## In a trapezoid

In a trapezoid, the **midsegment** joins the midpoints of the two **legs**. It's parallel to both bases, and its length is right in the middle between theirs:

> **The midsegment of a trapezoid is half as long as both bases together.**

*The bases are 7 and 12 long.* The midsegment is

```math
(7 + 12) \div 2 = 9.5
```

long. To see why, draw a diagonal. It cuts the trapezoid into two triangles, and the midsegment into two pieces. One piece is half of the first base, the other is half of the second one.

> [!TIP]
> A triangle is what's left of a trapezoid when the short base shrinks to 0. Then the rule says $`(0 + 12) \div 2 = 6`$, half of the long side. Both rules are really one.

## Practice

1. The side of a triangle is 18 long. How long is the midsegment parallel to it?
2. A midsegment is 7.5 long. How long is the side parallel to it?
3. The sides of a triangle are 8, 10 and 14. How long are its three midsegments together?
4. A midsegment is $`2x`$ long, and the parallel side is $`3x + 11`$. How long is the side?
5. $`M`$ is the midpoint of $`AC`$, $`N`$ is the midpoint of $`BC`$, and $`\angle A`$ is 63°. How large is $`\angle CMN`$?
6. The bases of a trapezoid are 5 and 11 long. How long is the midsegment?
7. The midsegment of a trapezoid is 10 long, and one base is 7. How long is the other base?
8. The bases of a trapezoid are $`x`$ and $`x + 6`$, and the midsegment is 12 long. How long is the shorter base?
9. Join the midpoints of the four sides of any quadrilateral. Why is that always a parallelogram?

:::solution Answers
1. 9, because $`18 \div 2 = 9`$.
2. 15, because $`2 \cdot 7.5 = 15`$.
3. 16, because $`(8 + 10 + 14) \div 2 = 16`$.
4. 44. From $`2 \cdot 2x = 3x + 11`$ comes $`x = 11`$, and $`3 \cdot 11 + 11 = 44`$.
5. 63°. $`MN`$ is parallel to $`AB`$, so the two are corresponding angles.
6. 8, because $`(5 + 11) \div 2 = 8`$.
7. 13. Both bases together are $`2 \cdot 10 = 20`$, and $`20 - 7 = 13`$.
8. 9. From $`x + x + 6 = 24`$ comes $`x = 9`$.
9. Draw a diagonal. Two opposite sides of the new shape are midsegments of the two triangles, so both are parallel to the diagonal and half as long. One pair that's equal and parallel is enough.
:::

## Self-check

> [!CHECK]
> - Which two things do you know about a midsegment?
> - Which test for parallelograms does the proof use?
> - How long is the midsegment of a trapezoid?

## Checkpoint

One question is left in this unit. Which shapes can cover a floor without gaps? [GE25](/tracks/geometry/ge25-tilings).

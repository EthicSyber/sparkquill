---
title: "GE10: Kinds of triangles"
group: "Unit 2: Congruent triangles"
summary: Two ways to sort them, by sides and by angles, and three words that you'll need all the time.
---
## What you'll learn

- how to name a triangle and its parts
- the kinds of triangles
- what "opposite" and "between" mean

## Names

A **triangle** has three corners that don't lie on one line, and three sides. You name it by its corners, in any order: $`\triangle ABC`$ is the triangle with the corners $`A`$, $`B`$ and $`C`$.

Every side has an angle **opposite** it, the one it doesn't touch. And every angle lies **between** two sides.

```graph
alt: A triangle with the corners A, B and C. The angle at C is marked with an arc. The side A B lies opposite it, and the sides A C and B C meet there.
title: The angle at C, and the side opposite it
grid: none
x: -1..8
y: -0.8..4.6
point A = (0, 0)
point B = (7, 0)
point C = (2.5, 3.8)
polygon A B C
angle A C B
text (3.5, -0.5) "opposite C"
```

| Angle | Opposite side | Between the sides |
|---|---|---|
| $`\angle A`$ | $`BC`$ | $`AB`$ and $`AC`$ |
| $`\angle B`$ | $`AC`$ | $`AB`$ and $`BC`$ |
| $`\angle C`$ | $`AB`$ | $`AC`$ and $`BC`$ |

There's a simple way to remember it: the opposite side is named by the two letters that are left over.

## Sorted by sides

| Name | Sides |
|---|---|
| **scalene** | all three have different lengths |
| **isosceles** | at least two are equally long |
| **equilateral** | all three are equally long |

"At least two" means that an equilateral triangle is isosceles as well. It's a special one, just as a square is a special rectangle.

## Sorted by angles

| Name | Largest angle |
|---|---|
| **acute** | less than 90° |
| **right** | exactly 90° |
| **obtuse** | more than 90° |

Only the largest angle decides, because every triangle has at least two acute angles. You know that from [GE9](/tracks/geometry/ge09-the-angles-of-a-triangle).

In a right triangle, the sides have names of their own. The one opposite the right angle is the **hypotenuse**, and the other two are the **legs**.

```graph
alt: A right triangle with the right angle at C, marked with a small square. The side A B opposite it is the hypotenuse, and A C and B C are the legs.
title: A right triangle
grid: none
x: -1.5..7.5
y: -0.9..4
point C = (0, 0)
point A = (6, 0)
point B = (0, 3.2)
polygon A B C
angle A C B
text (4.6, 2.1) "hypotenuse"
text (3, -0.5) "leg"
text (-0.7, 1.6) "leg"
```

## Both at once

Drag $`C`$ and read off both names.

```graph
alt: A triangle with a fixed side A B and a corner C that you can drag. Its three sides and its angles are shown as numbers.
grid: none
x: -4..8
y: -1..6
point A = (0, 0)
point B = (4, 0)
drag C = (0, 3) step 0.5
polygon A B C
show "AB" = dist(A, B)
show "BC" = dist(B, C)
show "AC" = dist(A, C)
show "Angle A" = angle(B, A, C)
show "Angle B" = angle(A, B, C)
show "Angle C" = angle(A, C, B)
```

It starts as a right triangle with sides of 3, 4 and 5. Put $`C`$ exactly above the middle of $`AB`$, and it turns isosceles. Can you make one that is right **and** isosceles? Yes, for example with $`C`$ straight above $`A`$ and 4 high. Right and equilateral? No: three equal sides turn out to have three angles of 60°, and you'll see why in [GE14](/tracks/geometry/ge14-isosceles-triangles).

> [!PITFALL]
> A triangle doesn't have to stand on its longest side, and the right angle can be anywhere. Go by the marks and the numbers, not by how the triangle is turned.

## With letters

*A triangle has sides of $`x + 4`$, $`2x - 1`$ and 11. For which $`x`$ are the first two equally long?*

```math
\begin{aligned}
x + 4 &= 2x - 1 && \text{subtract } x \\
4 &= x - 1 && \text{add 1} \\
5 &= x
\end{aligned}
```

Then the sides are $`5 + 4 = 9`$, $`2 \cdot 5 - 1 = 9`$ and 11. The triangle is isosceles.

## Practice

1. Which side lies opposite $`\angle Q`$ in the triangle $`PQR`$?
2. Which angle lies between $`PQ`$ and $`PR`$?
3. A triangle has sides of 5, 5 and 8. What kind is it?
4. A triangle has angles of 25° and 45°. Is it acute, right or obtuse?
5. A triangle has angles of 52° and 38°. Is it acute, right or obtuse?
6. In a right triangle with the right angle at $`K`$, the corners are $`K`$, $`L`$ and $`M`$. Which side is the hypotenuse?
7. Is every equilateral triangle isosceles? Is every isosceles triangle equilateral?
8. The three sides of an equilateral triangle are 39 long altogether. How long is one side?
9. An equilateral triangle has sides of $`3x - 2`$ and $`x + 10`$. How long is each side?

:::solution Answers
1. $`PR`$, the two letters that are left over.
2. $`\angle P`$, because both sides end there.
3. Isosceles. Two sides are equally long.
4. Obtuse. The third angle is $`180 - 25 - 45 = 110`$ degrees.
5. Right. The third angle is $`180 - 52 - 38 = 90`$ degrees.
6. $`LM`$, because it's opposite $`K`$.
7. Yes to the first, no to the second. A triangle with sides of 5, 5 and 8 is a counterexample.
8. 13, because $`39 \div 3 = 13`$.
9. 16. From $`3x - 2 = x + 10`$ comes $`x = 6`$, and $`3 \cdot 6 - 2 = 16`$.
:::

## Self-check

> [!CHECK]
> - Which side is opposite an angle, and which two is it between?
> - What's the difference between isosceles and equilateral?
> - What is the hypotenuse?

## Checkpoint

You can say what kind of triangle you have. The next question is when two triangles are **the same**: [GE11](/tracks/geometry/ge11-congruent-triangles).

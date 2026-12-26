---
title: "GE36: Pythagoras the other way around"
group: "Unit 5: Right triangles"
summary: Three lengths tell you whether a triangle has a right angle. A rope with twelve knots does the job.
---
## What you'll learn

- why the converse of the theorem is true
- how to tell right, acute and obtuse triangles by their sides
- triples of whole numbers that fit

## The converse

The theorem says: right angle, **then** $`a^2 + b^2 = c^2`$. Is it also true the other way around? Not every converse is, but this one works:

> **If the sides of a triangle fit $`a^2 + b^2 = c^2`$, the angle opposite $`c`$ is a right angle.**

*Why?* Build a second triangle with the legs $`a`$ and $`b`$ and a right angle between them. Its hypotenuse squared is $`a^2 + b^2`$, and that's $`c^2`$. So it has the same three sides as the first one. By SSS they're congruent, and so the first one has a right angle as well.

*Is a triangle with sides of 9, 40 and 41 a right triangle?* Take the **longest** side for $`c`$:

```math
9^2 + 40^2 = 1681 = 41^2
```

Yes.

A rope with twelve equal parts makes a triangle of 3, 4 and 5, and a perfect right angle. Builders still do it with a tape measure: 3 m along one wall, 4 m along the other, and if it's 5 m across, the corner is right.

## Sharp or wide

Hold two sides at a hinge and open them. The wider the angle, the longer the third side. At 90°, its square is exactly $`a^2 + b^2`$. So:

| Compare | The angle opposite $`c`$ | The triangle |
|---|---|---|
| $`c^2 < a^2 + b^2`$ | less than 90° | acute |
| $`c^2 = a^2 + b^2`$ | 90° | right |
| $`c^2 > a^2 + b^2`$ | more than 90° | obtuse |

$`c`$ is the longest side, so it lies opposite the largest angle, and the whole triangle gets its name from it.

```graph
alt: Two sides of 3 and 4 with a hinge between them. A slider opens the angle. The square of the third side is 25 exactly when the angle is 90 degrees.
grid: none
x: -3.8..5
y: -0.8..3.8
slider w = 70 (30..150 step 5)
point C = (0, 0)
point A = (4, 0)
point B = (3*cos(w°), 3*sin(w°))
polygon A B C
show "Angle C" = w
show "3² + 4²" = 25
show "AB²" = dist(A, B)^2
```

*What kind of triangle has the sides 6, 7 and 9?* $`6^2 + 7^2 = 85`$, and $`9^2 = 81`$. That's less, so it's acute.

*And 4, 5 and 8?* $`4^2 + 5^2 = 41`$, and $`8^2 = 64`$. That's more, so it's obtuse.

> [!PITFALL]
> Check first that there is a triangle at all. 2, 3 and 7 fit $`c^2 > a^2 + b^2`$, but 2 and 3 together are shorter than 7, so the sides never meet.

## Triples

Three whole numbers that fit $`a^2 + b^2 = c^2`$ are a **Pythagorean triple**. These come up again and again:

| Triple | Check |
|---|---|
| 3, 4, 5 | $`9 + 16 = 25`$ |
| 5, 12, 13 | $`25 + 144 = 169`$ |
| 8, 15, 17 | $`64 + 225 = 289`$ |
| 7, 24, 25 | $`49 + 576 = 625`$ |

Multiply all three by the same number, and you get another one, because the triangles are similar: 6, 8, 10 or 30, 40, 50.

There are infinitely many, and here's a machine that makes them. Take two whole numbers with $`m > n`$. Then $`m^2 - n^2`$, $`2mn`$ and $`m^2 + n^2`$ fit:

```math
\begin{aligned}
(m^2 - n^2)^2 + (2mn)^2 &= m^4 - 2m^2n^2 + n^4 + 4m^2n^2 && \text{add like terms} \\
&= m^4 + 2m^2n^2 + n^4 && \text{factor} \\
&= (m^2 + n^2)^2
\end{aligned}
```

With $`m = 2`$ and $`n = 1`$ you get 3, 4 and 5.

> [!TIP]
> When you see 5 and 13, or 8 and 17, you may write down the third side at once. But check that the largest number is the **hypotenuse**: legs of 3 and 5 don't make 4.

## Practice

Right, acute, obtuse, or no triangle?

1. 10, 24, 26
2. 5, 6, 7
3. 7, 8, 12
4. 4, 5, 10
5. 20, 21, 29

Go on.

6. The legs are 27 and 36 long. How long is the hypotenuse? Look for a triple.
7. Which triple does the machine make from $`m = 4`$ and $`n = 1`$?
8. A door frame is 80 cm wide and 200 cm high. Its diagonal measures 218 cm. Are the corners right angles?
9. Two sides of a triangle are 6 and 8. For which lengths of the third side, the longest one, is it obtuse?

:::solution Answers
1. Right, because $`10^2 + 24^2 = 26^2`$.
2. Acute. $`25 + 36 = 61`$, and that's more than 49.
3. Obtuse. $`49 + 64 = 113`$, and that's less than 144.
4. No triangle. 4 and 5 together are shorter than 10.
5. Right, because $`20^2 + 21^2 = 29^2`$.
6. 45, because it's 3, 4, 5 times 9, and $`5 \cdot 9 = 45`$.
7. 15, 8 and 17, because $`16 - 1 = 15`$, $`2 \cdot 4 \cdot 1 = 8`$ and $`16 + 1 = 17`$.
8. No. $`\sqrt{80^2 + 200^2} \approx 215.41`$, so the diagonal is too long, and the corners are a little off.
9. Longer than 10 and shorter than 14. At 10 it's a right triangle, and at 14 the sides lie flat.
:::

## Self-check

> [!CHECK]
> - Which rule for congruent triangles proves the converse?
> - Which side do you take for $`c`$?
> - How do you get a new triple from an old one?

## Checkpoint

Two right triangles are so common that you should know their sides by heart: [GE37](/tracks/geometry/ge37-two-special-triangles).

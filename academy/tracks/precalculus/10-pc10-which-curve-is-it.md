---
title: "PC10: Which curve is it?"
group: "Unit 1: Conic sections"
summary: Look at the two squares first. They tell you nearly everything.
---
## What you'll learn

- how to recognize a conic section at a glance
- which equations draw something else
- a plan that works for every equation without $`xy`$

## Look at the squares

Every equation in this lesson has the form

```math
Ax^2 + Cy^2 + Dx + Ey + F = 0
```

The letters $`D`$, $`E`$ and $`F`$ only move the curve and change its size. The kind of curve is decided by $`A`$ and $`C`$ alone:

| The squares | The curve |
|---|---|
| $`A`$ and $`C`$ are equal | circle |
| same sign, but different | ellipse |
| opposite signs | hyperbola |
| one of them is missing | parabola |

*$`3x^2 + 3y^2 - 5x = 7`$:* equal, so it's a circle. *$`2x^2 = 5 - y^2`$:* first bring both squares to one side, $`2x^2 + y^2 = 5`$. An ellipse. *$`x^2 + 4x = 3y^2`$:* opposite signs, a hyperbola. *$`x + y^2 = 6y`$:* only one square, a parabola.

> [!PITFALL]
> Bring everything to one side before you compare signs. In $`x^2 = 4 + y^2`$, both squares have a plus, but it's a hyperbola.

## When it isn't a curve at all

Sometimes the plane cuts the cone exactly through its tip. Then the cut is a point or two lines. In the equation, you see it after completing the squares:

| After completing the squares | What it draws |
|---|---|
| $`(x - 1)^2 + 4(y + 2)^2 = 0`$ | the point $`(1, -2)`$ |
| $`(x - 1)^2 + 4(y + 2)^2 = -3`$ | nothing |
| $`x^2 - 4y^2 = 0`$ | two lines that cross |
| $`x^2 = 9`$ | two parallel lines |

For the third one, factor: $`(x - 2y)(x + 2y) = 0`$. One of the brackets is 0, so it's $`x = 2y`$ or $`x = -2y`$.

## The plan

1. Bring everything to one side and look at the squares. Now you know the kind.
2. Complete the square for each letter that is squared.
3. Get 1 on the right, or leave the square alone for a parabola.
4. Read off the center or the vertex, and then $`a`$, $`b`$, $`c`$ or $`p`$.

*$`x^2 - 9y^2 + 2x + 54y = 89`$:* opposite signs, so it's a hyperbola.

```math
\begin{aligned}
(x + 1)^2 - 1 - 9(y - 3)^2 + 81 &= 89 \\
(x + 1)^2 - 9(y - 3)^2 &= 9 \\
\frac{(x + 1)^2}{9} - (y - 3)^2 &= 1
\end{aligned}
```

The center is $`(-1, 3)`$, with $`a = 3`$ and $`b = 1`$. The branches open to the left and to the right, with the vertices $`(-4, 3)`$ and $`(2, 3)`$.

## All four on one page

| | Equation at the origin | Foci | Eccentricity |
|---|---|---|---|
| circle | $`x^2 + y^2 = r^2`$ | the center | $`0`$ |
| ellipse | $`\frac{x^2}{a^2} + \frac{y^2}{b^2} = 1`$ | $`c^2 = a^2 - b^2`$ | less than 1 |
| parabola | $`x^2 = 4py`$ | $`(0, p)`$ | exactly 1 |
| hyperbola | $`\frac{x^2}{a^2} - \frac{y^2}{b^2} = 1`$ | $`c^2 = a^2 + b^2`$ | more than 1 |

> [!TIP]
> In the [math tools](/math#conic%28x^2%20-%209y^2%20+%202x%20+%2054y%20=%2089%29), `conic(x^2 - 9y^2 + 2x + 54y = 89)` goes through the plan step by step.

## Practice

Problems 1 to 5: which kind of curve is it?

1. $`5x^2 + 5y^2 = 20x`$
2. $`4y^2 = x^2 + 8y`$
3. $`x^2 + 6x = 2y`$
4. $`7x^2 + 2y^2 - 14x = 1`$
5. $`3 - y^2 = 2x^2`$
6. What does $`x^2 + y^2 - 4x + 2y + 5 = 0`$ draw?
7. What's the center of $`9x^2 + y^2 + 36x - 2y + 28 = 0`$?
8. What's the vertex of $`y^2 - 8y - 3x + 10 = 0`$?
9. What does $`x^2 - y^2 + 4x + 4 = 0`$ draw?

:::solution Answers
1. A circle.
2. A hyperbola. On one side, the squares have opposite signs.
3. A parabola.
4. An ellipse.
5. An ellipse, because it's $`2x^2 + y^2 = 3`$.
6. The point $`(2, -1)`$, because $`(x - 2)^2 + (y + 1)^2 = 0`$.
7. $`(-2, 1)`$
8. $`(-2, 4)`$, from $`(y - 4)^2 = 3(x + 2)`$.
9. Two lines that cross at $`(-2, 0)`$, because $`(x + 2)^2 = y^2`$.
:::

## Self-check

> [!CHECK]
> - What do you do before you compare the signs?
> - Which numbers of the equation don't matter for the kind of curve?
> - Which equation of a hyperbola draws two lines?

## Checkpoint

Four curves, four definitions? One is enough: [PC11](/tracks/precalculus/pc11-one-rule-for-all).

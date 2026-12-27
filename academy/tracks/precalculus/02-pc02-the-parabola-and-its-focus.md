---
title: "PC2: The parabola and its focus"
group: "Unit 1: Conic sections"
summary: One point, one line, the same distance to both. That's a parabola.
---
## What you'll learn

- what a parabola is, without any graph of a function
- how to find its focus and its directrix
- how to write it down from either one

## A point and a line

Take a point $`F`$ and a line below it. Now look for all places that are **exactly as far from the point as from the line**. The place halfway between them is one. The others are further up, to the left and to the right:

```graph
alt: The parabola x squared equals 4y with the focus F at (0, 1) and the dashed directrix y = -1. A slider moves the point P along the curve. Two segments lead from P to the focus and straight down to the directrix, and two values show that they are equally long.
title: The same distance to both
size: equal
x: -6..6
y: -2..8
xstep: 1
ystep: 1
slider a = 3 (-5..5 step 0.5)
y = x^2/4
dashed segment (-6, -1) (6, -1) "directrix"
point F = (0, 1)
point P = (a, a^2/4)
segment F P
segment P (a, -1)
show "to the point F" = dist(F, P)
show "to the line" = a^2/4 + 1
```

> **A parabola is made of all points that are equally far from a point, the focus, and a line, the directrix.**

The point halfway between them is the **vertex**.

## The equation

Put the vertex at the origin and the focus at $`(0, p)`$. Then the directrix is $`y = -p`$. A point $`(x, y)`$ is $`\sqrt{x^2 + (y - p)^2}`$ from the focus and $`y + p`$ from the line. Both are equal, so square them:

```math
\begin{aligned}
x^2 + (y - p)^2 &= (y + p)^2 \\
x^2 + y^2 - 2py + p^2 &= y^2 + 2py + p^2 \\
x^2 &= 4py
\end{aligned}
```

Nearly everything cancels, and that's a parabola as you know it.

> $`x^2 = 4py`$ **has its vertex at the origin, the focus** $`(0, p)`$ **and the directrix** $`y = -p`$.

## Find the focus

*Where's the focus of $`x^2 = 12y`$?* The number in front is $`4p = 12`$, so $`p = 3`$. The focus is $`(0, 3)`$, and the directrix is $`y = -3`$.

*And of $`y = 2x^2`$?* First leave $`x^2`$ alone on its side: $`x^2 = \frac{1}{2}y`$. Then $`4p = \frac{1}{2}`$, so $`p = \frac{1}{8}`$. The focus is $`(0, \frac{1}{8})`$, very close to the vertex. That fits, because the parabola is narrow.

> [!PITFALL]
> $`4p`$ is the number next to $`y`$, not the one next to $`x^2`$. For $`y = ax^2`$, the focus is at the height $`\frac{1}{4a}`$.

## Downward and sideways

A negative $`p`$ puts the focus below the vertex, so the parabola opens downward: $`x^2 = -8y`$ has the focus $`(0, -2)`$. The curve always opens toward its focus and away from the directrix.

Swap $`x`$ and $`y`$, and the parabola lies on its side:

```math
y^2 = 4px
```

Its focus is $`(p, 0)`$, and it opens to the right, or to the left if $`p`$ is negative. That's no function anymore, because most $`x`$ have two $`y`$. As an equation, it's just as good.

## How wide is it at the focus?

Put $`y = p`$ into $`x^2 = 4py`$: $`x^2 = 4p^2`$, so $`x`$ is $`2p`$ or $`-2p`$. At the height of the focus, a parabola is $`4p`$ wide. That's all you need for a quick drawing: the vertex, and two points at the height of the focus.

## Practice

1. What's the focus of $`x^2 = 20y`$?
2. What's the directrix of $`x^2 = 20y`$?
3. What's the focus of $`y = \frac{1}{16}x^2`$?
4. What's the focus of $`y^2 = -4x`$?
5. How far is the focus of $`y = 3x^2`$ from its vertex?
6. A parabola has its vertex at the origin and the focus $`(0, -5)`$. What's its equation?
7. A parabola has the focus $`(2, 0)`$ and the directrix $`x = -2`$. What's its equation?
8. How wide is $`x^2 = 6y`$ at the height of its focus?
9. The point $`P`$ on $`x^2 = 8y`$ has the height 7. How far is it from the focus?

:::solution Answers
1. $`(0, 5)`$
2. $`y = -5`$
3. $`(0, 4)`$, because $`x^2 = 16y`$.
4. $`(-1, 0)`$
5. $`\frac{1}{12}`$, because $`x^2 = \frac{1}{3}y`$.
6. $`x^2 = -20y`$
7. $`y^2 = 8x`$
8. $`6`$. The width is $`4p`$, the number in front of $`y`$.
9. $`9`$. It's as far as from the directrix $`y = -2`$, and that's $`7 + 2`$.
:::

## Self-check

> [!CHECK]
> - Where is the vertex, compared with the focus and the directrix?
> - What does a small $`p`$ say about the shape?
> - Why is the last problem easier with the directrix?

## Checkpoint

Not every parabola sits at the origin. Move it: [PC3](/tracks/precalculus/pc03-parabolas-anywhere).

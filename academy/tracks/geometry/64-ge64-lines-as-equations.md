---
title: "GE64: Lines as equations"
group: "Unit 8: Coordinates and moving shapes"
summary: An equation knows all the points of a line at once. So it also knows where two lines meet.
---
## What you'll learn

- how to write a line as an equation
- how to find the point where two lines cross
- why the three altitudes of a triangle meet

## All points in one line

Take the line with the slope 2 that crosses the y-axis at 1. One step to the right, two up. So at $`x`$, its height is

```math
y = 2x + 1
```

> **A line with the slope $`m`$ that crosses the y-axis at $`b`$ has the equation** $`y = mx + b`$.

A point lies on the line exactly when its two numbers make the equation true. *Is $`(5, 11)`$ on it?* $`2 \cdot 5 + 1 = 11`$, so yes.

Upright lines have no slope. All their points have the same first number, so the equation is simply $`x = 4`$.

## Through a point

*Which line has the slope 2 and goes through $`(3, 1)`$?* You know $`y = 2x + b`$. Put the point in:

```math
\begin{aligned}
1 &= 2 \cdot 3 + b && \text{subtract 6} \\
-5 &= b
\end{aligned}
```

It's $`y = 2x - 5`$. With two points, find the slope first, and go on the same way.

> [!TIP]
> The track [Algebra from the ground up](/tracks/algebra) has a whole unit on lines. If this went too fast, take AL11 to AL15 and come back.

## Where two lines cross

At that point, both have the same height. *$`y = x + 1`$ and $`y = -2x + 10`$:*

```math
\begin{aligned}
x + 1 &= -2x + 10 && \text{add } 2x \\
3x + 1 &= 10 && \text{subtract 1} \\
3x &= 9 && \text{divide by 3} \\
x &= 3
\end{aligned}
```

The height there is $`3 + 1 = 4`$, so they cross at $`(3, 4)`$.

## Three altitudes, one point

[GE49](/tracks/geometry/ge49-the-circles-of-a-triangle) said that the three altitudes of a triangle meet. Let's check it for the triangle $`A(0, 0)`$, $`B(8, 0)`$, $`C(2, 6)`$.

```graph
alt: The triangle A B C on a grid with its three dashed altitudes. They meet at the point H.
title: Three altitudes
size: equal
x: -1..9
y: -1..7
xstep: 1
ystep: 1
point A = (0, 0)
point B = (8, 0)
point C = (2, 6)
polygon A B C
dashed segment C (2, 0)
dashed segment A (4, 4)
dashed segment B (0.8, 2.4)
point H = (2, 2)
```

- $`AB`$ is level, so the altitude from $`C`$ is upright: $`x = 2`$.
- $`BC`$ has the slope $`\frac{6 - 0}{2 - 8} = -1`$, so the altitude from $`A`$ has the slope 1: $`y = x`$.
- $`AC`$ has the slope 3, so the altitude from $`B`$ has the slope $`-\frac{1}{3}`$: $`y = -\frac{1}{3}(x - 8)`$.

The first two cross at $`(2, 2)`$. And the third? At 2, its height is $`-\frac{1}{3} \cdot (2 - 8) = 2`$. It goes through the same point.

> [!PITFALL]
> That was **one** triangle, and not yet a proof. For a proof, the corners need letters instead of numbers. That's the next lesson.

## Practice

1. What's the slope of $`y = 3x - 2`$, and where does the line cross the y-axis?
2. Which line has the slope 2 and goes through $`(4, 5)`$?
3. Which line goes through $`(0, 4)`$ and $`(6, 1)`$?
4. Which line goes through $`(0, -3)`$ and is parallel to $`y = 4x + 1`$?
5. Which line goes through $`(4, 0)`$ and is perpendicular to $`y = 2x + 1`$?
6. Where do $`y = 2x - 1`$ and $`y = -x + 8`$ cross?
7. Is $`(5, 9)`$ on the line $`y = 2x - 1`$?
8. What's the equation of the upright line through $`(-2, 7)`$?
9. The perpendicular from $`(0, 5)`$ meets the line $`y = 2x`$ at $`(2, 4)`$. How far is the point from the line? Give a root.

:::solution Answers
1. The slope is $`3`$, and it crosses at $`(0, -2)`$.
2. $`y = 2x - 3`$, because $`5 - 2 \cdot 4 = -3`$.
3. $`y = -\frac{1}{2}x + 4`$. The slope is $`\frac{1 - 4}{6 - 0} = -\frac{1}{2}`$.
4. $`y = 4x - 3`$. Parallel lines have the same slope.
5. $`y = -\frac{1}{2}x + 2`$. The slope is turned over, with the other sign.
6. $`(3, 5)`$. From $`2x - 1 = -x + 8`$ comes $`x = 3`$.
7. Yes, because $`2 \cdot 5 - 1 = 9`$.
8. $`x = -2`$. All its points have that first number.
9. $`\sqrt{5}`$, because $`\sqrt{2^2 + 1^2} = \sqrt{5}`$.
:::

## Self-check

> [!CHECK]
> - What do $`m`$ and $`b`$ tell you?
> - How do you test whether a point lies on a line?
> - Why does "the same height" find the place where two lines cross?

## Checkpoint

Now put letters in place of the numbers, and one calculation proves a rule for all shapes: [GE65](/tracks/geometry/ge65-proofs-with-coordinates).

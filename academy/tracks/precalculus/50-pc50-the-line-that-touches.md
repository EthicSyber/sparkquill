---
title: "PC50: The line that touches"
group: "Unit 4: Limits and rates of change"
summary: Two points of a curve make a secant. Let them melt into one, and it's a tangent.
---
## What you'll learn

- how a secant becomes a tangent
- how to write down the equation of a tangent
- why a tangent is such a good stand-in for the curve

## Two points become one

Take a curve, a point $`P`$ on it, and a second point $`Q`$ close by. The line through both is a secant. Now slide $`Q`$ toward $`P`$:

```graph
alt: The parabola y = x² with the point P at (1, 1) and a second point at 1 + h. The line through both points is drawn, and so is the dashed tangent at P. A slider h moves the second point. The closer it gets, the closer the line gets to the tangent.
title: The secant turns into the tangent
x: -2..4
y: -3..12
xstep: 1
ystep: 1
slider h = 2 (0.05..2 step 0.05)
y = x^2
point (1, 1) "P"
point (1 + h, (1 + h)^2) "Q"
line (1, 1) (1 + h, (1 + h)^2)
dashed line (1, 1) (2, 3)
show "slope of the secant" = 2 + h
```

The slope of the secant is $`2 + h`$. In the end, one line is left that touches the curve at $`P`$ and has the same direction there: the **tangent**. Its slope is the limit of the slopes:

```math
\lim_{h \to 0} \frac{(1 + h)^2 - 1}{h} = \lim_{h \to 0} (2 + h) = 2
```

> **The slope of a curve at a point is the slope of its tangent there:** $`f'(a) = \lim_{h \to 0} \dfrac{f(a + h) - f(a)}{h}`$.

Read $`f'(a)`$ as "f prime of a". It's the same number as the instantaneous rate of change. One is about pictures, and the other one about motion.

## Write down the tangent

A slope and a point make a line ([AL14](/tracks/algebra/al14-find-the-line)):

> $`y = f'(a)(x - a) + f(a)`$

*What's the tangent to $`y = x^2`$ at $`x = 3`$?* The point is $`(3, 9)`$. The slope is

```math
\lim_{h \to 0} \frac{(3 + h)^2 - 9}{h} = \lim_{h \to 0} (6 + h) = 6
```

So it's $`y = 6(x - 3) + 9`$, or $`y = 6x - 9`$.

> [!PITFALL]
> "Touches at only one point" is true for a circle, but not in general. A tangent may cross the curve somewhere else, or even at the point itself: $`y = 0`$ is the tangent to $`y = x^3`$ at 0, and the curve goes right through it.

## Zoom in

Close to the point, the curve and the tangent can hardly be told apart. So use the tangent when the curve is hard to calculate.

*What's $`\sqrt{4.1}`$, without a calculator?* The slope of $`\sqrt{x}`$ at 4 is $`\frac{1}{4}`$ (you found that limit in problem 1 of [PC43](/tracks/precalculus/pc43-roots-in-the-way)). So for a step of 0.1, go up by about $`\frac{0.1}{4} = 0.025`$: about 2.025. The calculator says 2.0248.

## Practice

1. The secant of $`y = x^2`$ goes through the points at 2 and at $`2 + h`$. What's its slope?
2. What's the slope of $`y = x^2`$ at 2?
3. What's the tangent to $`y = x^2`$ at 2? Answer with an equation.
4. What's the slope of $`y = x^2`$ at $`-1`$?
5. What's the tangent to $`y = x^2 + 2x`$ at 0?
6. What's the tangent to $`y = \frac{1}{x}`$ at 1?
7. Where does $`y = x^2 - 8x`$ have a level tangent?
8. The slope of $`\sqrt{x}`$ at 9 is $`\frac{1}{6}`$. What's $`\sqrt{9.6}`$, about, with the tangent?

:::solution Answers
1. $`4 + h`$
2. $`4`$
3. $`y = 4x - 4`$
4. $`-2`$
5. $`y = 2x`$
6. $`y = 2 - x`$
7. At $`x = 4`$, the vertex.
8. $`3.1`$, and the exact value is about 3.098.
:::

## Self-check

> [!CHECK]
> - What happens to the secant as h goes to 0?
> - Which two things do you need to write down a tangent?
> - May a tangent cross its curve?

## Checkpoint

Doing this again for every point is tiresome. Do it once with a letter: [PC51](/tracks/precalculus/pc51-a-slope-for-every-place).

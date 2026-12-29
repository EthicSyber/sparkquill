---
title: "NM45: Line after line"
group: "Unit 3: Curves through points"
summary: De Casteljau draws and cuts a curve with nothing but lines.
---
## What you'll learn

- how to find a point of a Bézier curve with a ruler
- how to cut the curve into two
- how two curves meet without a corner

## Mixes of mixes

Take $`(0, 0)`$, $`(4, 8)`$ and $`(8, 0)`$. Where is the curve at $`t = \frac{1}{4}`$?

1. Go $`\frac{1}{4}`$ of the way on each line from one point to the next. You get $`(1, 2)`$ and $`(5, 6)`$.
2. Do the same on the line between these two. You get $`(2, 3)`$.

Only one point is left, and that's the point of the curve.

```graph
alt: Three points (0, 0), (4, 8) and (8, 0), joined by dashed lines. A slider moves t from 0 to 1. One point moves on each line, a third line joins the two, and the point on that line draws the curve.
title: A line between two moving points
x: -1..9
y: -1..9
size: equal
xstep: 2
ystep: 2
slider s = 0.25 (0..1 step 0.05)
dashed segment (0, 0) (4, 8)
dashed segment (4, 8) (8, 0)
curve (8t, 16t*(1 - t)) for t in 0..1
segment (4s, 8s) (4 + 4s, 8 - 8s)
hollow point (4s, 8s)
hollow point (4 + 4s, 8 - 8s)
point (8s, 16s*(1 - s))
```

Move the slider, and watch the line slide along the curve. It always touches it: it's the tangent.

With four points, there are three lines, then two, then one. Each round has one point less. This is **de Casteljau's algorithm**, and it's the same idea as Neville's table in [NM35](/tracks/numerical-methods/nm35-no-formula-needed): mix two neighbors, again and again. As every step is a mix with positive weights, rounding errors have no chance to grow.

## Cut it

There's a gift inside. Look at the points that you got on the way:

- $`(0, 0)`$, $`(1, 2)`$, $`(2, 3)`$ are the points for the **first part** of the curve.
- $`(2, 3)`$, $`(5, 6)`$, $`(8, 0)`$ are the points for the **second part**.

Both are Bézier curves themselves, and together, they're exactly the old one.

So how does a computer draw the curve? Cut it in the middle. Is the first part almost straight? Then draw a line. If not, cut it again. Do the same with the second part. The pieces get flat so fast that a few cuts are enough for a smooth letter on your screen.

## Join two curves

A long shape needs several curves. They meet without a corner if the last pulling point of the first curve, the common point and the first pulling point of the second curve are **on one line**, in this order. If the distances are the same as well, even the speed doesn't change.

Take the common point $`(5, 5)`$. If the first curve arrives from $`(3, 4)`$, the next pulling point is on the other side, just as far away: $`(7, 6)`$. Drawing programs do that for you. When you pull at one handle, the other one moves with it.

> [!NOTE]
> If you want a spline as Bézier curves, take the Hermite pieces from [NM41](/tracks/numerical-methods/nm41-slopes-count-too). On a piece of the length $`h`$ with the slope $`m`$ at the start, the first pulling point is $`\frac{h}{3}`$ to the right and $`\frac{h}{3} \cdot m`$ up. It's the same curve in other clothes.

> [!TIP]
> `bezierat(1/4, [0, 0], [4, 8], [8, 0])` ([try it](/math#bezierat%281%2F4%2C%20%5B0%2C%200%5D%2C%20%5B4%2C%208%5D%2C%20%5B8%2C%200%5D%29)) shows each round, and the points for both parts.

## Practice

Take the points $`(0, 0)`$, $`(4, 8)`$ and $`(8, 0)`$ again.

1. $`t = \frac{1}{2}`$: which point do you get on the first line?
2. And on the second line?
3. Which point of the curve is that?
4. You cut the curve at $`t = \frac{1}{2}`$. What's the pulling point of the first part?
5. How many rounds does it take with 4 points?
6. How many mixes are that in total with 4 points?
7. You cut a curve in half, and then each part in half again, and so on. How many parts are there after 5 rounds?
8. Two curves meet at $`(2, 2)`$. The first one arrives from $`(1, 5)`$. Where's the next pulling point, just as far away?
9. $`(0, 0)`$, $`(2, 2)`$, $`(4, 4)`$: which shape does this curve have?

:::solution Answers
1. $`(2, 4)`$.
2. $`(6, 4)`$.
3. $`(4, 4)`$. Halfway between the two
4. $`(2, 4)`$. The first part has the points $`(0, 0)`$, $`(2, 4)`$ and $`(4, 4)`$.
5. $`3`$. Each round has one point less.
6. $`6`$. $`3 + 2 + 1`$
7. $`32`$. $`2^5`$
8. $`(3, -1)`$. One to the right and three down
9. A straight line. All its points are on one.
:::

## Self-check

> [!CHECK]
> - What do you do in each round?
> - Where do you find the points for the two parts?
> - When do two curves meet without a corner?

## Checkpoint

You can shape curves as you like. But real measurements are never exact. Should a curve go through each of them if you know that they're all a bit wrong? [NM46](/tracks/numerical-methods/nm46-too-clever-for-the-data).

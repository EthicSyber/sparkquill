---
title: "MV48: On the move in space"
group: "Unit 4: Curves and vector fields"
summary: Three functions of time, and a point flies through the room.
---
## What you'll learn

- how to describe a curve in space with one letter
- how a line and a helix look as formulas
- why the same path can have different clocks

## Three functions, one point

In the plane, a moving point needs two functions of time: $`x(t)`$ and $`y(t)`$ ([PC14](/tracks/precalculus/pc14-a-point-on-the-move)). In space, it needs one more. Write them as one arrow from the origin:

```math
\vec{r}(t) = (x(t), y(t), z(t))
```

For each time $`t`$, it says where the point is. All the places together make a curve.

> **A surface needs two letters. A curve needs only one, no matter how wildly it turns.**

## A helix

Go around a circle, and climb at the same time:

```math
\vec{r}(t) = (2\cos t, 2\sin t, \frac{t}{3})
```

```graph
alt: A helix: a curve that turns around the z-axis and climbs at the same time. A slider moves a point along it, from the ground up to two full turns.
title: Around and up
slider a = 35 (0..360 step 5)
view: a, 25
x: -3.7..3.7
y: -2.0..5.3
slider b = 4 (0..12.5 step 0.1)
curve (2cos(t), 2sin(t), t/3) for t in 0..4pi
point P = (2cos(b), 2sin(b), b/3) "P"
segment (2cos(b), 2sin(b), 0) (2cos(b), 2sin(b), b/3)
curve (2cos(t), 2sin(t), 0) for t in 0..2pi
axes 3
```

Look from above, and you only see $`(2\cos t, 2\sin t)`$. That's a circle, so the curve lies on a tube with the radius 2. The third part makes it rise evenly. Screws, springs and spiral staircases have this shape. DNA has two of them.

## Straight lines

You know this one ([PC25](/tracks/precalculus/pc25-lines-in-space)): start at a point, and add a multiple of an arrow. From $`(1, 0, 2)`$ to $`(3, 4, 2)`$, the arrow is $`(2, 4, 0)`$. So

```math
\vec{r}(t) = (1 + 2t, 4t, 2), \quad 0 \le t \le 1
```

You start at $`t = 0`$ and arrive at $`t = 1`$. In this unit, you'll need such lines all the time.

## Same path, other clock

$`(\cos t, \sin t)`$ for $`0 \le t \le 2\pi`$ goes once around the circle. So does $`(\cos 2t, \sin 2t)`$ for $`0 \le t \le \pi`$, only twice as fast. The path is the same, the trip isn't.

It's worth asking about each new idea: does it belong to the **path** or to the **trip**?

> [!PITFALL]
> Two curves can cross, although two points on them never meet. To meet, they have to be at the same place **at the same time**. Use two different letters if you look for crossings, and the same letter if you look for a crash.

> [!TIP]
> The [graph tool](/math) draws curves in space if there's a line such as `view: 35, 25`. Try `curve (cos(t), sin(t), t/3) for t in 0..12`.

## Practice

1. $`\vec{r}(t) = (t, t^2, t^3)`$. Where is the point at $`t = 2`$?
2. Where is $`(\cos t, \sin t, t)`$ at $`t = \pi`$?
3. A helix is $`(3\cos t, 3\sin t, 2t)`$. How much does it climb in one full turn?
4. Go from $`(0, 1, 5)`$ to $`(3, 1, 4)`$ on a straight line, with $`t`$ from 0 to 1. What's the formula?
5. A circle with the radius 5 lies flat at the height 2, with its middle on the z-axis. What's the formula, starting at $`(5, 0, 2)`$?
6. When does $`(t, 2t, 6 - t)`$ hit the ground? Give $`t`$.
7. Where does it hit?
8. On the surface $`z = x^2 + y^2`$, you walk with $`x = t`$ and $`y = 2t`$. How high are you at the time $`t`$?
9. One fly is at $`(t, 2, 1)`$, another one at $`(4 - t, t, 1)`$. Where do they meet?

:::solution Answers
1. $`(2, 4, 8)`$
2. $`(-1, 0, \pi)`$
3. $`4\pi`$. A full turn takes $`2\pi`$, and the height is twice that.
4. $`(3t, 1, 5 - t)`$. The arrow is $`(3, 0, -1)`$.
5. $`(5\cos t, 5\sin t, 2)`$
6. $`6`$. Then $`6 - t = 0`$.
7. $`(6, 12, 0)`$
8. $`5t^2`$. $`t^2 + (2t)^2`$
9. $`(2, 2, 1)`$. At $`t = 2`$, all three coordinates are the same.
:::

## Self-check

> [!CHECK]
> - Why does a curve need only one letter?
> - What do you see if you look at a helix from above?
> - What's the difference between a path and a trip?

## Checkpoint

You know where the point is. Which way is it going, and how fast? [MV49](/tracks/multivariable-calculus/mv49-which-way-how-fast).

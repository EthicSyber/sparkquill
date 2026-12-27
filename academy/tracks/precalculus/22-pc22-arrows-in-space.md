---
title: "PC22: Arrows in space"
group: "Unit 2: Curves that move, points in space"
summary: Everything you know about vectors still works. Just add one more number.
---
## What you'll learn

- how to calculate with vectors that have three components
- how to find an angle in space
- how to see that two directions are perpendicular

## Nothing new

A vector in space has three components. The way from $`A = (1, 0, 2)`$ to $`B = (4, 4, 14)`$ is still end minus start:

```math
\vec{v} = (4 - 1, 4 - 0, 14 - 2) = (3, 4, 12)
```

You add, subtract and stretch it component by component ([TR59](/tracks/trigonometry/tr59-add-arrows-stretch-arrows)), and its length has one more square:

```math
|\vec{v}| = \sqrt{3^2 + 4^2 + 12^2} = 13
```

Divide by the length, and you get the unit vector, $`\left(\frac{3}{13}, \frac{4}{13}, \frac{12}{13}\right)`$.

## The dot product

Multiply what belongs together, and add. There are just three products now:

```math
\vec{a} \cdot \vec{b} = a_x b_x + a_y b_y + a_z b_z
```

And it still measures the angle between two arrows ([TR61](/tracks/trigonometry/tr61-the-dot-product)):

```math
\cos\theta = \frac{\vec{a} \cdot \vec{b}}{|\vec{a}||\vec{b}|}
```

Why does that still work? Two arrows with the same start always lie in one plane, even in space. In this plane, everything is as before.

*What's the angle between $`(1, 2, 2)`$ and $`(2, 3, 6)`$?*

```math
\cos\theta = \frac{1 \cdot 2 + 2 \cdot 3 + 2 \cdot 6}{3 \cdot 7} = \frac{20}{21}
```

So $`\theta \approx 17.8^\circ`$. In space, it's hard to measure an angle in a drawing. With the dot product, you don't need one.

## Perpendicular

> **Two arrows are perpendicular exactly when their dot product is 0.**

*Are $`(1, 2, 2)`$ and $`(2, -2, 1)`$ perpendicular?* $`2 - 4 + 2 = 0`$, so yes. You'd never see that in a picture:

```graph
alt: Two arrows from the origin in space, a = (1, 2, 2) and b = (2, -2, 1). A slider turns the view. The angle between them looks different from every side, but it is always 90 degrees.
title: 90° from every side
grid: none
x: -3.5..3.5
y: -2.5..3
slider w = 20 (0..90 step 5)
dashed segment (0, 0) (-3*sin(w°), -1.17*cos(w°)) "x"
dashed segment (0, 0) (3*cos(w°), -1.17*sin(w°)) "y"
dashed segment (0, 0) (0, 2.76) "z"
vector (0, 0) (-sin(w°) + 2*cos(w°), 1.84 - 0.39*cos(w°) - 0.78*sin(w°)) "a"
vector (0, 0) (-2*sin(w°) - 2*cos(w°), 0.92 - 0.78*cos(w°) + 0.78*sin(w°)) "b"
```

## The angles in a cube

*A cube has the side 1. What's the angle between its long diagonal and an edge?* Put one corner at the origin. The diagonal is $`(1, 1, 1)`$, and the edge is $`(1, 0, 0)`$:

```math
\cos\theta = \frac{1}{\sqrt{3} \cdot 1} \approx 0.577
```

That's about 54.7°. It's a little more than 45°, because the diagonal also has to climb.

> [!TIP]
> In the [math tools](/math#angle%28%5B1,%201,%201%5D,%20%5B1,%200,%200%5D%29), `angle([1, 1, 1], [1, 0, 0])` shows the steps, and it gives the answer in radians and in degrees.

## Practice

For problems 1 to 4, $`\vec{a} = (1, 2, 2)`$ and $`\vec{b} = (4, 0, -3)`$.

1. What's $`\vec{a} \cdot \vec{b}`$?
2. How long is $`\vec{b}`$?
3. What's the angle between them in degrees, to one decimal?
4. What's the unit vector in the direction of $`\vec{a}`$?
5. Which vector leads from $`(5, -1, 0)`$ to $`(3, 2, 6)`$?
6. How long is it?
7. For which $`k`$ is $`(2, k, 1)`$ perpendicular to $`(3, -1, 4)`$?
8. What's the angle between the long diagonals $`(1, 1, 1)`$ and $`(1, 1, -1)`$ of a cube in degrees, to one decimal?
9. Does the triangle $`(0, 0, 0)`$, $`(2, 1, 2)`$, $`(1, 2, -2)`$ have a right angle at the origin?

:::solution Answers
1. $`-2`$, from $`4 + 0 - 6`$.
2. $`5`$
3. $`97.7^\circ`$, because the cosine is $`-\frac{2}{15}`$.
4. $`\left(\frac{1}{3}, \frac{2}{3}, \frac{2}{3}\right)`$
5. $`(-2, 3, 6)`$
6. $`7`$
7. $`k = 10`$, from $`6 - k + 4 = 0`$.
8. $`70.5^\circ`$, because the cosine is $`\frac{1}{3}`$.
9. Yes, because $`2 + 2 - 4 = 0`$.
:::

## Self-check

> [!CHECK]
> - Why does the formula with the cosine still work in space?
> - What does a dot product of 0 tell you?
> - Why shouldn't you trust an angle in a drawing of space?

## Checkpoint

In space, you can ask for something that makes no sense on paper: which arrow is perpendicular to **two** others? [PC23](/tracks/precalculus/pc23-the-cross-product).

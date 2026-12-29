---
title: "MV27: Where the curves touch"
group: "Unit 2: Peaks and valleys"
summary: At the best place on a curve, two gradients point along the same line.
---
## What you'll learn

- why the best level curve touches the edge
- how to use Lagrange's equation
- how to solve it without losing anything

## Hiking on a leash

You're walking on the ellipse $`x^2 + 4y^2 = 8`$ and want to get as high as possible, where the height is $`f = xy`$. You're not allowed to leave the ellipse. Look at the map:

```graph
alt: The ellipse x² + 4y² = 8 and the level curves of xy at 0.5, 1, 2 and 3. The curve for 2 touches the ellipse at (2, 1). At this point, two arrows point in the same direction. The curves for 0.5 and 1 cross the ellipse, and the one for 3 misses it.
x: -0.6..4.6
y: -0.4..3.4
size: equal
curve (2.8284cos(t), 1.4142sin(t)) for t in -0.3..1.9
levels x*y at 0.5, 1, 2, 3
vector (2, 1) (2.5, 2)
vector (2, 1) (3, 3)
point (2, 1) "touches"
```

- The level curve $`xy = 1`$ **crosses** the ellipse. So on one side of the crossing, it's higher. Keep walking!
- The level curve $`xy = 3`$ never meets the ellipse. That's too high.
- The level curve $`xy = 2`$ just **touches** it. Walk on in either direction, and you go down.

> **At the highest and the lowest place on a curve, the level curve of $`f`$ touches the curve.**

## Two arrows on one line

Two curves that touch have the same tangent. And the gradient is perpendicular to the tangent, for both of them ([MV12](/tracks/multivariable-calculus/mv12-square-on-the-level-curve)). So both gradients lie on **one line**: one is a multiple of the other.

Write the curve as $`g(x, y) = c`$. Then

```math
\nabla f = \lambda \nabla g
```

The factor $`\lambda`$ (the Greek letter *lambda*) is called the **Lagrange multiplier**, after Joseph-Louis Lagrange.

Here $`g = x^2 + 4y^2`$, so $`\nabla f = (y, x)`$ and $`\nabla g = (2x, 8y)`$:

```math
\begin{aligned}
y &= \lambda \cdot 2x \\
x &= \lambda \cdot 8y \\
x^2 + 4y^2 &= 8
\end{aligned}
```

Three equations for three unknowns. Don't forget the third one, the curve itself!

## Get rid of λ

You don't need $`\lambda`$ yet, so throw it out. Multiply the first equation by $`8y`$ and the second one by $`2x`$. Then both right sides are equal, so the left sides are, too:

```math
8y^2 = 2x^2 \quad\Rightarrow\quad x^2 = 4y^2
```

Put that into the ellipse: $`4y^2 + 4y^2 = 8`$, so $`y = \pm 1`$ and $`x = \pm 2`$. That makes four points:

| Point | $`f = xy`$ |
|---|---|
| $`(2, 1)`$ | $`2`$ |
| $`(-2, -1)`$ | $`2`$ |
| $`(2, -1)`$ | $`-2`$ |
| $`(-2, 1)`$ | $`-2`$ |

The largest value is 2, the smallest one is $`-2`$. Just compare, as always.

> [!PITFALL]
> Multiplying crosswise is safe. Dividing by $`x`$ or $`y`$ isn't: you lose the places where they are 0. For $`f = x^2 y`$, that really happens.

## Three letters, same idea

Which three positive numbers with the sum 12 have the largest product? Now $`f = xyz`$ and $`g = x + y + z = 12`$:

```math
yz = \lambda \qquad xz = \lambda \qquad xy = \lambda
```

So $`yz = xz = xy`$, and for positive numbers that means $`x = y = z = 4`$. In [MV24](/tracks/multivariable-calculus/mv24-the-best-box), you had to save a letter first.

> [!TIP]
> `lagrange(x*y, x^2 + 4y^2 = 8)` ([try it](/math#lagrange%28x%2Ay%2C%20x%5E2%20%2B%204y%5E2%20%3D%208%29)) multiplies crosswise and lists all the points with their values.

## Practice

1. What's the largest value of $`x + 2y`$ on the circle $`x^2 + y^2 = 5`$?
2. Where is it?
3. What's the largest value of $`xy`$ on the line $`x + y = 10`$?
4. What's the smallest value of $`x^2 + y^2`$ on the line $`2x + y = 10`$?
5. Where is it?
6. What's the largest value of $`4x + 3y`$ on the circle $`x^2 + y^2 = 25`$?
7. What's the largest value of $`x^2 y`$ on the circle $`x^2 + y^2 = 3`$?
8. What's the largest value of $`x + y + z`$ on the sphere $`x^2 + y^2 + z^2 = 27`$?
9. A level curve of $`f`$ crosses the curve you're walking on. Can this be the highest place?

:::solution Answers
1. $`5`$. $`1 = 2\lambda x`$ and $`2 = 2\lambda y`$ give $`y = 2x`$.
2. $`(1, 2)`$. The smallest value is at $`(-1, -2)`$.
3. $`25`$. $`y = \lambda`$ and $`x = \lambda`$, so $`x = y = 5`$.
4. $`20`$
5. $`(4, 2)`$. $`2x = 2\lambda`$ and $`2y = \lambda`$ give $`x = 2y`$.
6. $`25`$. At $`(4, 3)`$: $`16 + 9`$
7. $`2`$. $`4xy^2 = 2x^3`$, so $`x = 0`$ or $`x^2 = 2y^2`$. At $`(\pm\sqrt{2}, 1)`$ it's 2.
8. $`9`$. At $`(3, 3, 3)`$
9. No. On one side of the crossing, it's higher.
:::

## Self-check

> [!CHECK]
> - Why does the best level curve only touch the edge?
> - What do both gradients have in common there?
> - Which equation do people forget most often?

## Checkpoint

You've thrown $`\lambda`$ away. That's a pity, because this little number tells you how much the fence costs you: [MV28](/tracks/multivariable-calculus/mv28-the-price-of-the-fence).

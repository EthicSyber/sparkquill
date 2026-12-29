---
title: "MV29: Two rules at once"
group: "Unit 2: Peaks and valleys"
summary: Each rule gets its own multiplier.
---
## What you'll learn

- how to search on a curve in space that's given by two rules
- why there are two multipliers
- which shortcut often saves you all the work

## A slanted ring

A tube $`x^2 + y^2 = 1`$ is cut by the plane $`x + y + z = 1`$. The cut is a slanted ring. Where's its highest point? So look for the largest $`f = z`$, with **two** rules:

```math
g = x^2 + y^2 = 1 \qquad h = x + y + z = 1
```

```graph
alt: A tube with the radius 1 and the plane z = 1 - x - y cut each other in a slanted ring. Its highest and its lowest point are marked.
slider a = 35 (0..360 step 5)
view: a, 25, 0.7
x: -1.2..1.2
y: -1.4..2.6
surface (cos(u), sin(u), v) for u in 0..2pi, v in -1..3
curve (cos(t), sin(t), 1 - cos(t) - sin(t)) for t in 0..2pi
point (-0.7071, -0.7071, 2.4142) "high"
point (0.7071, 0.7071, -0.4142) "low"
```

With one rule, $`\nabla f`$ had to be a multiple of $`\nabla g`$, because then no step along the edge goes up. Now you can only move along the ring. It's perpendicular to $`\nabla g`$ and to $`\nabla h`$, because it lies in both surfaces. So $`\nabla f`$ may point in any direction that's a **mix** of the two:

```math
\nabla f = \lambda \nabla g + \mu \nabla h
```

($`\mu`$ is the Greek letter *mu*.) Here:

```math
\begin{aligned}
0 &= \lambda \cdot 2x + \mu \\
0 &= \lambda \cdot 2y + \mu \\
1 &= \mu
\end{aligned}
```

So $`\mu = 1`$, and then $`2\lambda x = 2\lambda y = -1`$. That means $`x = y`$. From the tube, $`2x^2 = 1`$, so $`x = \pm\frac{\sqrt{2}}{2}`$, and the plane gives $`z = 1 - 2x = 1 \mp \sqrt{2}`$.

- highest: $`z = 1 + \sqrt{2} \approx 2.41`$
- lowest: $`z = 1 - \sqrt{2} \approx -0.41`$

## Count before you calculate

With three letters and two rules, there are 5 unknowns: $`x, y, z, \lambda, \mu`$. And there are 5 equations: three from the gradients, two rules. If the numbers don't match, something's missing.

> **Every rule brings one more multiplier and one more equation.**

## The shortcut

Lagrange is made for rules that you can't solve for a letter. If you can, do it, and there's less to calculate.

What's the smallest $`x^2 + y^2 + z^2`$ with $`x + y = 1`$ and $`y + z = 2`$? Solve both rules for what they give: $`x = 1 - y`$ and $`z = 2 - y`$. One letter is left:

```math
(1 - y)^2 + y^2 + (2 - y)^2
```

The derivative is $`-2(1 - y) + 2y - 2(2 - y) = 6y - 6`$, so $`y = 1`$. The point is $`(0, 1, 1)`$, and the value is 2.

The two rules are planes, and their cut is a straight line. So you've just found **the point of a line that's closest to the origin**.

> [!PITFALL]
> Two rules must not contradict each other. $`x + y = 1`$ and $`x + y = 2`$ have no common point, so there's nothing to compare. And with two letters, two rules usually leave only single points, so there's nothing left to search.

> [!TIP]
> `lagrange(z, x^2 + y^2 = 1, x + y + z = 1)` ([try it](/math#lagrange%28z%2C%20x%5E2%20%2B%20y%5E2%20%3D%201%2C%20x%20%2B%20y%20%2B%20z%20%3D%201%29)) takes two rules. It uses a determinant that's 0 exactly if the three gradients fit together like that.

## Practice

1. How many multipliers do you need for three rules?
2. Three letters, two rules. How many equations are there in all?
3. What's the largest $`z`$ on the cut of $`x^2 + y^2 = 4`$ and $`z = 3 - x`$?
4. What's the largest $`z`$ on the cut of $`x^2 + y^2 = 2`$ and $`z = x + y`$?
5. $`f = x + y + z`$ on the circle $`x^2 + y^2 = 2`$, $`z = 1`$. What's the largest value?
6. What's the largest value of $`xy + xz`$ with $`x + y = 4`$ and $`x + z = 4`$?
7. What's the smallest value of $`x^2 + y^2 + z^2`$ with $`x + y + z = 6`$ and $`z = x + y`$?
8. Which point of the line with $`x + z = 2`$ and $`y = 3`$ is closest to the origin?
9. Can $`x + y + z`$ be 5 and 6 at the same time?

:::solution Answers
1. $`3`$. One for each rule
2. $`5`$. Three gradient equations and two rules
3. $`5`$. $`x`$ is at least $`-2`$.
4. $`2`$. $`x + y`$ is largest at $`x = y = 1`$.
5. $`3`$. $`1 + 1 + 1`$
6. $`8`$. $`2x(4 - x)`$ is highest at $`x = 2`$.
7. $`13.5`$. $`z = 3`$ and $`x = y = 1.5`$: $`2.25 + 2.25 + 9`$
8. $`(1, 3, 1)`$. $`x^2 + z^2`$ is smallest for $`x = z`$.
9. No. Then there's nothing to search.
:::

## Self-check

> [!CHECK]
> - Which directions are you allowed to move in, if there are two rules?
> - What do the unknowns and the equations have to do with each other?
> - When is it easier to put the rules in right away?

## Checkpoint

All these ways need equations that you can solve. With a million letters, nobody can. Then you go downhill, one small step after the other: [MV30](/tracks/multivariable-calculus/mv30-small-steps-down).

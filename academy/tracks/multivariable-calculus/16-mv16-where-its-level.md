---
title: "MV16: Where it's level"
group: "Unit 2: Peaks and valleys"
summary: At a peak, in a valley and on a pass, every slope is 0. That finds them all.
---
## What you'll learn

- what all the interesting places have in common
- how to find them with two equations
- how not to lose any of them

## A ball that stays

Put a ball on a landscape. Almost everywhere, it rolls away, downhill. But there are a few places where it could stay: at the bottom of a valley, right on the top of a peak, or on a pass between two mountains.

What do they have in common? **The ground is level there.** The tangent plane is flat ([MV7](/tracks/multivariable-calculus/mv07-a-plane-that-touches)), so both slopes are 0.

```graph
alt: A bowl with its lowest point at (1, 2). A flat piece of a plane touches it there.
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -4.7..4.7
y: -2.2..6.0
surface x^2 + y^2 - 2x - 4y + 8 for x in -0.4..2.4, y in 0.6..3.4
axes 3, 4, 6
polygon (0.3, 1.3, 3) (1.7, 1.3, 3) (1.7, 2.7, 3) (0.3, 2.7, 3)
point P = (1, 2, 3)
```

> **A point where $`f_x = 0`$ and $`f_y = 0`$ is called a critical point. The gradient is the zero vector there.**

You know this from curves ([CA17](/tracks/calculus/ca17-hills-and-valleys)): a peak needs the slope 0. Now there are two slopes, so there are two equations.

## Find them

Take $`f = x^2 + y^2 - 2x - 4y + 8`$.

```math
\begin{aligned}
f_x &= 2x - 2 = 0 \\
f_y &= 2y - 4 = 0
\end{aligned}
```

The first one says $`x = 1`$, the second one $`y = 2`$. So there's a single level place, $`(1, 2)`$, and the height there is $`1 + 4 - 2 - 8 + 8 = 3`$.

## When the letters are mixed

For $`f = x^3 + y^3 - 3xy`$, both equations have both letters in them:

```math
\begin{aligned}
3x^2 - 3y &= 0 \\
3y^2 - 3x &= 0
\end{aligned}
```

The first one gives $`y = x^2`$. Put that into the second one:

```math
3x^4 - 3x = 0 \quad\Rightarrow\quad 3x(x^3 - 1) = 0
```

So $`x = 0`$ or $`x = 1`$. Now go back for the $`y`$ that belongs to it: $`y = x^2`$. The level places are $`(0, 0)`$ and $`(1, 1)`$.

> [!PITFALL]
> A critical point needs **both** equations at the same time. $`(0, 5)`$ doesn't count just because $`x = 0`$ came up somewhere. Always write whole points, not a list of x's and a list of y's.

## Don't throw answers away

For $`f = xy(1 - x - y)`$, the slopes are products:

```math
\begin{aligned}
f_x &= y(1 - 2x - y) = 0 \\
f_y &= x(1 - x - 2y) = 0
\end{aligned}
```

It's tempting to divide by $`y`$ and by $`x`$. But then you lose every point where they are 0. A product is 0 if **one of its factors** is 0, so there are $`2 \cdot 2 = 4`$ cases:

| From $`f_x`$ | From $`f_y`$ | Point |
|---|---|---|
| $`y = 0`$ | $`x = 0`$ | $`(0, 0)`$ |
| $`y = 0`$ | $`x + 2y = 1`$ | $`(1, 0)`$ |
| $`2x + y = 1`$ | $`x = 0`$ | $`(0, 1)`$ |
| $`2x + y = 1`$ | $`x + 2y = 1`$ | $`(\frac{1}{3}, \frac{1}{3})`$ |

> [!TIP]
> `critical(x^3 + y^3 - 3x*y)` ([try it](/math#critical%28x%5E3%20%2B%20y%5E3%20-%203x%2Ay%29)) solves both equations, case by case, and tells you what kind of place each one is. That's the topic of the next lessons.

> [!NOTE]
> A place without a slope can be interesting, too: the tip of the cone $`z = \sqrt{x^2 + y^2}`$ is its lowest point, but there's no tangent plane ([MV9](/tracks/multivariable-calculus/mv09-smooth-enough)). For smooth surfaces, you don't have to worry about that.

## Practice

Find the critical points.

1. $`f = x^2 + y^2 - 6x + 2y`$
2. $`f = x^2 + xy + y^2 - 3x`$
3. $`f = xy - 2x + 5y`$
4. $`f = x^3 - 12x + y^2 - 4y`$
5. $`f = x^3 + y^3 - 12xy`$
6. $`f = 3x + 2y`$
7. $`f = x^2 y - y^2`$
8. How many critical points does $`f = xy(6 - x - 2y)`$ have?
9. How high is $`f = 8x + 2y - x^2 - y^2`$ at its critical point?

:::solution Answers
1. $`(3, -1)`$
2. $`(2, -1)`$. From $`2x + y = 3`$ and $`x + 2y = 0`$
3. $`(-5, 2)`$. $`f_x = y - 2`$ and $`f_y = x + 5`$
4. $`(-2, 2)`$ and $`(2, 2)`$. $`3x^2 = 12`$ has two solutions.
5. $`(0, 0)`$ and $`(4, 4)`$. $`y = \frac{x^2}{4}`$, and then $`x^4 = 64x`$
6. None. The slopes are 3 and 2 everywhere.
7. $`(0, 0)`$. $`2xy = 0`$ and $`x^2 = 2y`$: if one letter is 0, the other one is, too.
8. $`4`$. They are $`(0, 0)`$, $`(6, 0)`$, $`(0, 3)`$ and $`(2, 1)`$.
9. $`17`$. At $`(4, 1)`$: $`32 + 2 - 16 - 1`$
:::

## Self-check

> [!CHECK]
> - Why does a peak of a smooth surface need both slopes to be 0?
> - What goes wrong if you divide an equation by $`x`$?
> - How do you find the $`y`$ that belongs to an $`x`$?

## Checkpoint

You can find every level place. But a ball in a valley stays, and a ball on a pass rolls off at the slightest push. How do you tell them apart? [MV17](/tracks/multivariable-calculus/mv17-peak-valley-or-pass).

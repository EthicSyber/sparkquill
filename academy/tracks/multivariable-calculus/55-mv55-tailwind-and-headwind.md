---
title: "MV55: Tailwind and headwind"
group: "Unit 4: Curves and vector fields"
summary: How much does a field help you along a path? Only the part along the way counts.
---
## What you'll learn

- what work is, and how to integrate a field along a curve
- why the direction of the walk matters now
- what a wind does that comes from the side

## A constant push

Push a cart with the force $`\vec{F}`$ along a straight way $`\vec{d}`$. The **work** is $`\vec{F} \cdot \vec{d}`$. Pushing sideways does nothing, and pushing against the way counts with a minus. The dot product knows all that ([LA12](/tracks/linear-algebra/la12-how-alike)).

## A field and a curve

If the field changes and the way bends, take tiny steps. In a time $`dt`$, you move by $`\vec{v} \, dt`$. This little arrow is called $`d\vec{r}`$:

```math
\int_C \vec{F} \cdot d\vec{r} = \int_a^b \vec{F}(\vec{r}(t)) \cdot \vec{v}(t) \, dt
```

```graph
alt: A path through a field of arrows. It starts at the origin, climbs, and gets flatter. A slider moves a point on it. At each place, the arrow of the field and the velocity are drawn, and their dot product is shown.
x: -0.6..4.4
y: -0.8..3.4
size: equal
slider b = 0.4 (0..2 step 0.1)
arrows (1, 0.5x - 0.5)
curve (2t, 2t - t^2/2) for t in 0..2
vector (2b, 2b - b^2/2) (2b + 1, 2b - b^2/2 + 0.5*2b - 0.5) "F"
vector (2b, 2b - b^2/2) (2b + 1.2, 2b - b^2/2 + 1.2 - 0.6b) "way"
show "F times v" = 2 + (b - 0.5)*(2 - b)
```

> **Put the curve into the field, take the dot product with the velocity, and integrate.**

## Three examples

**With the whirl.** $`\vec{F} = (-y, x)`$, once around the unit circle. On the circle, the field is $`(-\sin t, \cos t)`$, and that's exactly the velocity. Their dot product is 1, so the work is $`2\pi`$. You have tailwind all the way.

**Across the wind.** $`\vec{F} = (x, y)`$ on the same circle: $`(\cos t, \sin t) \cdot (-\sin t, \cos t) = 0`$. The wind always comes from the side. The work is 0.

**A bit of both.** $`\vec{F} = (x^2, xy)`$ along $`(t, 2t)`$ from 0 to 1. The field on the way is $`(t^2, 2t^2)`$, the velocity is $`(1, 2)`$:

```math
\int_0^1 (t^2 + 4t^2) \, dt = \frac{5}{3}
```

## The way back

Walk the same path in the other direction. Then each step turns around, and tailwind becomes headwind:

> **Backward, the integral changes its sign.**

That's new. The mass of a wire was the same in both directions ([MV53](/tracks/multivariable-calculus/mv53-a-wire-with-weight)). Your speed still doesn't matter, though: only the path and its direction do.

For a loop, a path that ends where it began, people write $`\oint`$ and go counterclockwise if nothing else is said. The result is called the **circulation**.

> [!PITFALL]
> No absolute value and no extra speed here! $`d\vec{r} = \vec{v} \, dt`$ has the speed in it already. Only $`ds`$ needs $`|\vec{v}|`$.

> [!TIP]
> `work((-y, x), (cos(t), sin(t)), (t, 0, 2pi))` ([try it](/math#work%28%28-y%2C%20x%29%2C%20%28cos%28t%29%2C%20sin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) shows the field on the curve, the velocity and their dot product.

## Practice

1. The force $`(2, 3)`$ is the same everywhere. How much work does it do from $`(0, 0)`$ to $`(4, 1)`$?
2. $`\vec{F} = (-y, x)`$, once around the circle with the radius 2, counterclockwise?
3. And clockwise?
4. $`\vec{F} = (y, x)`$ along $`(t, t^2)`$ from 0 to 1?
5. $`\vec{F} = (x, y)`$ on the straight way from $`(0, 0)`$ to $`(1, 2)`$?
6. $`\vec{F} = (y, -x)`$ on the straight way from $`(0, 0)`$ to $`(1, 1)`$?
7. Gravity is $`(0, -10)`$. How much work does it do if you climb from $`(0, 0)`$ to $`(3, 4)`$?
8. $`\vec{F} = (x, y, z)`$ along one turn of the helix $`(\cos t, \sin t, t)`$?
9. $`\vec{F} = (y, z, x)`$ on the straight way from the origin to $`(1, 1, 1)`$?

:::solution Answers
1. $`11`$. $`2 \cdot 4 + 3 \cdot 1`$
2. $`8\pi`$. The field and the velocity are both 2 long, so their product is 4.
3. $`-8\pi`$
4. $`1`$. $`\int_0^1 (t^2 + 2t^2) \, dt`$
5. $`\frac{5}{2}`$. $`\int_0^1 (t + 4t) \, dt`$
6. $`0`$. The arrows are at right angles to the way.
7. $`-40`$. Only the 4 upward count, against the force.
8. $`2\pi^2`$. The dot product is just $`t`$.
9. $`\frac{3}{2}`$. $`\int_0^1 3t \, dt`$
:::

## Self-check

> [!CHECK]
> - Which part of an arrow counts for the work?
> - What changes if you go backward, and what doesn't?
> - What's the difference between $`ds`$ and $`d\vec{r}`$?

## Checkpoint

From here to there, many ways are open. Does it matter which one you take? [MV56](/tracks/multivariable-calculus/mv56-not-every-way-is-equal).

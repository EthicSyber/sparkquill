---
title: "MV58: The cross test"
group: "Unit 4: Curves and vector fields"
summary: Two derivatives, one comparison, and you know if there's a hill behind the field.
---
## What you'll learn

- how to test if a field is a gradient
- how the test works in space
- why a hole in the field can fool you

## A field with a hill

If $`\vec{F} = (P, Q)`$ is the gradient of $`f`$, then $`P = f_x`$ and $`Q = f_y`$. Now take one more derivative of each, crosswise:

```math
P_y = f_{xy} \qquad Q_x = f_{yx}
```

The order of two derivatives doesn't matter ([MV6](/tracks/multivariable-calculus/mv06-slopes-of-slopes)). So these two have to be the same.

> **If $`P_y \neq Q_x`$, the field is no gradient.**

- $`(-y, x)`$: $`P_y = -1`$ and $`Q_x = 1`$. Not the same, so there's no hill.
- $`(y, x)`$: both are 1. Good.
- $`(2xy, x^2 + 1)`$: both are $`2x`$. Good.

## In space

Three parts have three pairs to compare:

```math
P_y = Q_x \qquad P_z = R_x \qquad Q_z = R_y
```

All three have to fit. For $`(yz, xz, xy)`$, they're $`z = z`$, $`y = y`$ and $`x = x`$. That's a gradient.

## Is passing enough?

If the field has a value everywhere, yes: then there really is a function $`f`$. But look at this one:

```math
\vec{F} = \left( \frac{-y}{x^2 + y^2}, \frac{x}{x^2 + y^2} \right)
```

The cross derivatives are the same. And still, once around the unit circle, the field is $`(-\sin t, \cos t)`$, exactly your velocity, and the integral is $`2\pi`$. Not 0!

```graph
alt: A whirl around the origin that gets weaker further out. A loop around the origin has the wind behind it all the way. A loop next to the origin has it behind and against it.
title: Around the hole, and next to it
x: -3.4..3.4
y: -2.6..2.6
size: equal
arrows (-y/(x^2 + y^2 + 0.05), x/(x^2 + y^2 + 0.05))
curve (1.5cos(t), 1.5sin(t)) for t in 0..2pi "2π"
curve (2.4 + 0.6cos(t), 1.5 + 0.6sin(t)) for t in 0..2pi "0"
hollow point (0, 0)
```

The reason is the **hole**: at the origin, the field has no value. Each loop around it gives $`2\pi`$, no matter how large, and each loop next to it gives 0.

This field is almost a gradient. It belongs to the **angle** of a point. And the angle does grow by $`2\pi`$ if you walk around the origin once, like a spiral staircase that has no roof.

> **A field that passes the test, on a region without holes, is a gradient.**

> [!PITFALL]
> Cross! Compare the derivative of the **first** part for $`y`$ with the one of the **second** part for $`x`$. $`P_x`$ and $`Q_y`$ answer another question, and you'll meet it in [MV61](/tracks/multivariable-calculus/mv61-sources-and-sinks).

> [!TIP]
> `potential((-y, x))` ([try it](/math#potential%28%28-y%2C%20x%29%29)) does the test, and says so if there's no function. `work((-y/(x^2 + y^2), x/(x^2 + y^2)), (cos(t), sin(t)), (t, 0, 2pi))` ([try it](/math#work%28%28-y%2F%28x%5E2%20%2B%20y%5E2%29%2C%20x%2F%28x%5E2%20%2B%20y%5E2%29%29%2C%20%28cos%28t%29%2C%20sin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) goes around the hole.

## Practice

Gradient or not? Answer with yes or no.

1. $`(2xy, x^2)`$
2. $`(-y, x)`$
3. $`(x^2, y^2)`$
4. $`(ye^x, e^x)`$
5. $`(yz, xz, xy)`$
6. $`(y, x, x)`$

Now with numbers:

7. For which $`k`$ is $`(kxy, 3x^2)`$ a gradient?
8. $`\vec{F} = (y, 3x)`$. How large is $`Q_x - P_y`$?
9. The field with the hole, once around the circle with the radius 5, counterclockwise?

:::solution Answers
1. Yes. Both are $`2x`$.
2. No. $`-1`$ and 1
3. Yes. Both are 0.
4. Yes. Both are $`e^x`$.
5. Yes. All three pairs fit.
6. No. $`P_y = Q_x`$ fits, but $`P_z = 0`$ and $`R_x = 1`$.
7. $`6`$. $`P_y = kx`$ and $`Q_x = 6x`$
8. $`2`$. $`3 - 1`$
9. $`2\pi`$. The size of the loop doesn't matter.
:::

## Self-check

> [!CHECK]
> - Which two derivatives do you compare?
> - Where does the test come from?
> - What can go wrong if the field has a hole?

## Checkpoint

You know that there's a hill. Now find it: [MV59](/tracks/multivariable-calculus/mv59-find-the-hidden-hill).

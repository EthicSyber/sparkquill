---
title: "MV57: Only the ends count"
group: "Unit 4: Curves and vector fields"
summary: In a gradient field, the integral is a difference of heights.
---
## What you'll learn

- why the way doesn't matter in a gradient field
- how to get such an integral without integrating
- why every loop gives 0

## Climb a hill

$`f(x, y)`$ is the height of a hill, and $`\nabla f`$ is the slope as an arrow. Walk along a path and add up $`\nabla f \cdot d\vec{r}`$. What is that?

A small step changes the height by $`df = \nabla f \cdot d\vec{r}`$ ([MV10](/tracks/multivariable-calculus/mv10-the-arrow-uphill)). So you add up all the small changes of the height. In the end, that's how much higher you are than at the start.

```graph
alt: Level curves of the hill f = 9 - x² - y² and two different ways from the point A to the point B. Both cross the same level curves in total.
title: Two ways up
x: -3.4..3.4
y: -2.6..3
size: equal
levels 9 - x^2 - y^2 at 1, 3, 5, 7, 8.5
point (-2.5, -1) "A"
point (1, 0.5) "B"
curve (-2.5 + 3.5t, -1 + 1.5t) for t in 0..1
curve (-2.5 + 3.5t - 1.5sin(pi*t), -1 + 1.5t + 3sin(pi*t)) for t in 0..1
```

Take the short way or the detour: from A to B, you climb the same height.

> **For a gradient field, $`\int_C \nabla f \cdot d\vec{r} = f(B) - f(A)`$.**

That's the main theorem of calculus ([CA37](/tracks/calculus/ca37-two-values-are-enough)) once more: integrate a derivative, and the values at the two ends are left. Only that you may take any path now.

## Why it's true

Along the path, the height is a function of the time: $`h(t) = f(\vec{r}(t))`$. The chain rule says $`h'(t) = \nabla f \cdot \vec{v}`$ ([MV13](/tracks/multivariable-calculus/mv13-every-way-counts)). That's exactly what's inside the integral. So

```math
\int_a^b \nabla f \cdot \vec{v} \, dt = \int_a^b h'(t) \, dt = h(b) - h(a)
```

## Use it

The field $`(y, x)`$ is the gradient of $`f = xy`$. From $`(0, 0)`$ to $`(2, 2)`$, the integral is $`2 \cdot 2 - 0 = 4`$. No path, no velocity, no integral. That's why all three ways gave 4 ([MV56](/tracks/multivariable-calculus/mv56-not-every-way-is-equal)).

Along the spiral $`(t\cos t, t\sin t)`$ from $`t = 0`$ to $`t = 2\pi`$? It ends at $`(2\pi, 0)`$, so it's $`2\pi \cdot 0 - 0 = 0`$. Try that with the velocity!

## Some names

A field with $`\vec{F} = \nabla f`$ is called **conservative**, and $`f`$ is its **potential**. For such a field, all of these are true at once:

- the integral only depends on the two ends,
- every loop gives 0,
- there is a function $`f`$ behind it.

> [!PITFALL]
> First make sure that the field **is** a gradient. For the whirl $`(-y, x)`$, there is no hill. If there were one, you could walk in circles and always go uphill.

> [!TIP]
> `work((y, x), (t*cos(t), t*sin(t)), (t, 0, 2pi))` ([try it](/math#work%28%28y%2C%20x%29%2C%20%28t%2Acos%28t%29%2C%20t%2Asin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) does the spiral the hard way, and the note tells you that only the ends count.

## Practice

1. $`f = x^2 y`$. What's $`\int_C \nabla f \cdot d\vec{r}`$ from $`(0, 0)`$ to $`(2, 3)`$?
2. $`f = xy`$, from $`(1, 1)`$ to $`(3, 4)`$?
3. The same $`f`$, once around the unit circle?
4. $`\vec{F} = (2x, 2y)`$ is the gradient of $`x^2 + y^2`$. How large is the integral from $`(1, 0)`$ to $`(0, 2)`$?
5. $`f = \sin x + y`$, from $`(0, 0)`$ to $`(\pi, 2)`$?
6. $`f = xyz`$, from the origin to $`(1, 2, 3)`$?
7. $`f = e^{xy}`$, from $`(0, 5)`$ to $`(1, 2)`$?
8. You hike from a hut at 300 m to a peak at 1200 m, with many detours. How large is the integral of the slope?
9. $`f`$ is 7 at the point A, and the integral of $`\nabla f`$ from A to B is $`-3`$. How large is $`f`$ at B?

:::solution Answers
1. $`12`$. $`2^2 \cdot 3 - 0`$
2. $`11`$. $`12 - 1`$
3. $`0`$. A loop
4. $`3`$. $`4 - 1`$
5. $`2`$. $`0 + 2 - 0`$
6. $`6`$
7. $`e^2 - 1`$
8. $`900`$. In meters
9. $`4`$. $`7 - 3`$
:::

## Self-check

> [!CHECK]
> - What do you add up if you walk through a gradient field?
> - What is a potential?
> - Why can't a whirl be a gradient?

## Checkpoint

So everything depends on one question: is there a function behind the field? There's a quick test. [MV58](/tracks/multivariable-calculus/mv58-the-cross-test).

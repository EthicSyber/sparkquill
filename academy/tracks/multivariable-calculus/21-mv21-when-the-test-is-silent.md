---
title: "MV21: When the test is silent"
group: "Unit 2: Peaks and valleys"
summary: If D is 0, anything can happen. What to do then.
---
## What you'll learn

- what $`D = 0`$ means, and what it doesn't
- how to decide without the test
- why straight lines can fool you

## Three functions, one answer

Look at these three at the origin:

```math
x^4 + y^4 \qquad -x^4 - y^4 \qquad x^4 - y^4
```

All their second derivatives are 0 there, so $`D = 0`$ three times. But the first one is a valley, because fourth powers are never negative. The second one is a peak. The third one goes up along $`x`$ and down along $`y`$: a pass.

> **$`D = 0`$ doesn't mean "nothing special". It means: this test can't tell, look closer.**

## How to look closer

**Compare the values.** The height at the origin is 0. Is $`f`$ above 0 everywhere around it? Then it's a valley. Both signs? Then it's neither a peak nor a valley. You don't need derivatives for that.

- $`x^4 + y^2`$: a sum of even powers. Never negative, and 0 only at the origin. **Valley.**
- $`x^3 + y^2`$: walk along the x-axis, where it's $`x^3`$. Below 0 on the left, above 0 on the right. **Neither.**
- $`x^2 y^2`$: never negative, but 0 on both axes. The ground is level along them, so nothing is lower, but the origin isn't lower than everything else, either.

## A saddle for a monkey

A rider needs a saddle with two dips, one for each leg. A monkey needs a third one, for the tail:

```graph
alt: The monkey saddle z = x³ - 3xy². Three valleys and three ridges take turns around the middle.
slider a = 35 (0..360 step 5)
view: a, 25, 0.5
x: -1.6..1.6
y: -1.8..1.8
surface (v*cos(u), v*sin(u), v^3*cos(3u)) for u in 0..2pi, v in 0..1.3
point (0, 0, 0)
```

This is $`f = x^3 - 3xy^2`$. All the second derivatives are 0 at the origin. Walk around it once, and it goes down three times and up three times. It really is called the **monkey saddle**.

## Don't trust straight lines

Take $`f = (y - x^2)(y - 3x^2)`$. On every straight line through the origin, it has a valley there. On the x-axis, for example, it's $`(-x^2)(-3x^2) = 3x^4`$. So the origin must be a valley, right?

```graph
alt: The function (y - x²)(y - 3x²) is negative between the two parabolas y = x² and y = 3x². Every line through the origin leaves this strip close to the origin. The dashed parabola y = 2x² stays inside.
x: -1.6..1.6
y: -0.6..3
y = x^2
y = 3x^2
dashed curve (t, 2t^2) for t in -1.2..1.2
text (0.95, 1.8) "below 0"
text (0, 1.7) "above 0"
text (1.25, 0.5) "above 0"
point (0, 0)
```

Between the two parabolas, one factor is positive and the other one is negative, so $`f`$ is **below 0**. Walk along $`y = 2x^2`$, right through this strip:

```math
f = (2x^2 - x^2)(2x^2 - 3x^2) = -x^4
```

That goes down. So it's no valley, although every straight line says so. The Italian mathematician Giuseppe Peano came up with this kind of example to correct the textbooks of his time.

> [!PITFALL]
> To show that something is **not** a valley, one path that goes down is enough. To show that it **is** one, no list of paths is ever enough. You need a reason for all the points at once, such as "squares are never negative". It's the same as with limits ([MV4](/tracks/multivariable-calculus/mv04-every-path-must-agree)).

> [!TIP]
> `secondtest(x^3 - 3x*y^2, (0, 0))` ([try it](/math#secondtest%28x%5E3%20-%203x%2Ay%5E2%2C%20%280%2C%200%29%29)) notices that $`D`$ is 0, and then looks at the values on a small circle.

## Practice

All of them are about the origin.

1. $`f = x^4 + y^4`$. How large is $`D`$?
2. $`f = x^4 + 5y^2`$. Peak, valley or neither?
3. $`f = x^3 + y^2`$. Peak, valley or neither?
4. $`f = -x^4 - y^6`$. Peak, valley or neither?
5. How high is the monkey saddle $`x^3 - 3xy^2`$ at $`(1, 0)`$?
6. And at $`(-1, 0)`$?
7. $`f = (y - x^2)(y - 3x^2)`$. What is it on the y-axis, where $`x = 0`$?
8. And what is it on the curve $`y = 4x^2`$?
9. $`f = x^2 + kxy + y^2`$. At which positive $`k`$ is the test silent?

:::solution Answers
1. $`0`$. $`f_{xx} = 12x^2`$ is 0 at the origin, and so are the others.
2. Valley. Even powers are never negative, and both are 0 only at the origin.
3. Neither. $`x^3`$ has both signs.
4. Peak. Everything around it is below 0.
5. $`1`$
6. $`-1`$. So both signs are right next to the origin.
7. $`y^2`$. On this line, it looks like a valley.
8. $`3x^4`$. $`(3x^2)(x^2)`$. That's outside the strip again.
9. $`2`$. $`D = 4 - k^2`$. Then $`f = (x + y)^2`$, a valley like a gutter.
:::

## Self-check

> [!CHECK]
> - What does $`D = 0`$ tell you?
> - How do you show that a point is no valley?
> - Why isn't it enough to check every straight line?

## Checkpoint

Enough strange animals. Peaks and valleys are the most useful thing in this whole track, because "best", "cheapest" and "closest" are all valleys or peaks of some function. The next three lessons put them to work, starting with the most famous valley of all: [MV22](/tracks/multivariable-calculus/mv22-the-line-that-fits-best).

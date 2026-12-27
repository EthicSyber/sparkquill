---
title: "CA50: When no formula helps"
group: "Unit 4: More ways to integrate"
summary: Slanted strips and parabolas give decimals that are good enough for anything.
---
## What you'll learn

- the trapezoid rule
- Simpson's rule, which is hardly more work and far better
- how to find an area when all you have is a list of measurements

## Slanted strips

Rectangles have a flat top, so they miss a triangle at every step. Connect the points on the curve with straight lines instead, and each strip is a **trapezoid**. Its area is the width times the average of its two heights:

```math
T = \frac{h}{2}\left(y_0 + 2y_1 + 2y_2 + \dots + 2y_{n-1} + y_n\right)
```

Here, $`h`$ is the width of a strip. The heights in the middle count twice, because each one belongs to two strips.

```graph
alt: The curve y = 1/x from 1 to 3 with two trapezoids of the width 1 under straight lines between the points (1, 1), (2, 1/2) and (3, 1/3). The lines run slightly above the curve.
title: Straight lines hug the curve
x: 0.6..3.5
y: -0.15..1.3
xstep: 1
ystep: 0.5
y = 1/x for 0.8..3.4
polygon (1, 0) (2, 0) (2, 1/2) (1, 1)
polygon (2, 0) (3, 0) (3, 1/3) (2, 1/2)
point (1, 1)
point (2, 1/2)
point (3, 1/3)
```

*What's $`\int_0^1 e^{-x^2} \, dx`$?* There's no formula for this one. With four strips, $`h = \frac{1}{4}`$, and the heights are $`1`$, $`0.9394`$, $`0.7788`$, $`0.5698`$ and $`0.3679`$:

```math
T = \frac{1}{8}\left(1 + 2 \cdot 0.9394 + 2 \cdot 0.7788 + 2 \cdot 0.5698 + 0.3679\right) \approx 0.7430
```

The true value is $`0.7468`$. Not bad for five values.

## Parabolas instead of lines

A curve bends, so why not use something that bends, too? Through any three points there's exactly one parabola ([PC27](/tracks/precalculus/pc27-three-unknowns)). Put one over each **pair** of strips, add up the areas, and you get **Simpson's rule**:

```math
S = \frac{h}{3}\left(y_0 + 4y_1 + 2y_2 + 4y_3 + \dots + 4y_{n-1} + y_n\right)
```

The weights are 1, 4, 2, 4, 2, …, 4, 1. The same five heights now give:

```math
S = \frac{1}{12}\left(1 + 4 \cdot 0.9394 + 2 \cdot 0.7788 + 4 \cdot 0.5698 + 0.3679\right) \approx 0.7469
```

That's off by only $`0.00003`$. For polynomials up to degree 3, Simpson's rule isn't an estimate at all. It's exact.

## Twice the work

Here's $`\int_1^2 \frac{1}{x} \, dx = \ln 2 \approx 0.693147`$, with more and more strips:

| Strips | Trapezoids | Simpson |
|---|---|---|
| 2 | 0.708333 | 0.694444 |
| 4 | 0.697024 | 0.693254 |
| 8 | 0.694122 | 0.693155 |

With twice as many strips, the error of the trapezoids is about **4** times smaller, and that of Simpson's rule about **16** times. Calculators work this way, and they add strips where the curve bends the most.

## Only a list

These rules don't need a function. A car's speed, measured every 10 seconds, is 0, 8, 14, 18 and 20 meters per second. How far did it go? The distance is the area under the speed:

```math
S = \frac{10}{3}\left(0 + 4 \cdot 8 + 2 \cdot 14 + 4 \cdot 18 + 20\right) \approx 507
```

About 507 meters. Doctors find out in the same way how much blood a heart pumps, and engineers how much water a river carries.

> [!PITFALL]
> Simpson's rule needs an **even** number of strips, because every parabola covers two of them.

> [!TIP]
> [`trapezoid(1/x, 1, 2, 4)`](/math#trapezoid%281%2Fx%2C%201%2C%202%2C%204%29) and [`simpson(1/x, 1, 2, 4)`](/math#simpson%281%2Fx%2C%201%2C%202%2C%204%29) show a table with the heights and how often each one counts.

## Practice

1. Use 4 trapezoids for $`\int_0^4 x^2 \, dx`$.
2. Use Simpson's rule with 4 strips for the same integral.
3. Use 2 trapezoids for $`\int_1^3 \dfrac{1}{x} \, dx`$.
4. Use Simpson's rule with 2 strips for the same integral.
5. Use Simpson's rule with 2 strips for $`\int_0^2 x^3 \, dx`$.
6. A speed is measured every 5 seconds: 0, 6, 10 and 12 meters per second. How far is it, with trapezoids?
7. A curve bends upward, like a smile. Do trapezoids give too much or too little?
8. With 10 trapezoids, the error is about $`0.08`$. How large is it with 20, more or less?

:::solution Answers
1. $`22`$
2. $`\dfrac{64}{3}`$, which is exact.
3. $`\dfrac{7}{6}`$
4. $`\dfrac{10}{9}`$
5. $`4`$, which is exact.
6. $`110`$ meters
7. Too much. The straight lines run above the curve.
8. $`0.02`$, a quarter of it.
:::

## Self-check

> [!CHECK]
> - Why do the heights in the middle count twice?
> - What does Simpson's rule put on top of the strips?
> - Which rule would you use for a list of measurements?

## Checkpoint

So far, every area had two ends. What if one of them is infinitely far away? [CA51](/tracks/calculus/ca51-all-the-way-to-infinity).

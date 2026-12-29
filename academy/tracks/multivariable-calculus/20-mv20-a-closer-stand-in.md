---
title: "MV20: A closer stand-in"
group: "Unit 2: Peaks and valleys"
summary: A quadratic that has the same height, the same slopes and the same bends.
---
## What you'll learn

- how to improve the tangent plane
- how to find the quadratic that fits best at a point
- why the test with $`D`$ works for every smooth function

## The plane isn't enough

Close to a point, the tangent plane is a good stand-in for a surface ([MV8](/tracks/multivariable-calculus/mv08-good-enough-nearby)). But at a peak, the plane is flat. It says nothing about peak, valley or pass, because a plane doesn't bend.

With curves, the answer was a parabola instead of the tangent ([CA69](/tracks/calculus/ca69-copy-a-function)):

```math
f(x) \approx f(a) + f'(a)(x - a) + \tfrac{1}{2} f''(a)(x - a)^2
```

With two letters, there are three ways to bend. Write $`h = x - a`$ and $`k = y - b`$ for the steps away from the point:

```math
f \approx f(a, b) + f_x h + f_y k + \tfrac{1}{2} f_{xx} h^2 + f_{xy} h k + \tfrac{1}{2} f_{yy} k^2
```

All the derivatives are taken at $`(a, b)`$. The first three parts are the tangent plane. The other three are new, and they bend it.

> [!PITFALL]
> $`h^2`$ and $`k^2`$ get a half, $`hk`$ doesn't. There are really two mixed derivatives, $`f_{xy}`$ and $`f_{yx}`$. Each one brings a half, and together that's a whole.

## Try it

$`f = e^x \cos y`$ at $`(0, 0)`$:

| | formula | at $`(0, 0)`$ |
|---|---|---|
| $`f`$ | $`e^x \cos y`$ | $`1`$ |
| $`f_x`$ | $`e^x \cos y`$ | $`1`$ |
| $`f_y`$ | $`-e^x \sin y`$ | $`0`$ |
| $`f_{xx}`$ | $`e^x \cos y`$ | $`1`$ |
| $`f_{xy}`$ | $`-e^x \sin y`$ | $`0`$ |
| $`f_{yy}`$ | $`-e^x \cos y`$ | $`-1`$ |

```math
e^x \cos y \approx 1 + x + \tfrac{1}{2} x^2 - \tfrac{1}{2} y^2
```

How good is it at $`(0.1, 0.2)`$? The plane says $`1.1`$. The new one says $`1.1 + 0.005 - 0.02 = 1.085`$. The real value is about $`1.0831`$.

## Why D works everywhere

At a critical point, $`f_x`$ and $`f_y`$ are 0. So the tangent plane is flat, and this is left:

```math
f \approx f(a, b) + \tfrac{1}{2}\left(f_{xx} h^2 + 2 f_{xy} h k + f_{yy} k^2\right)
```

The bracket is a quadratic, and for quadratics you know everything: complete the square, and the sign of $`f_{xx} f_{yy} - (f_{xy})^2`$ decides ([MV19](/tracks/multivariable-calculus/mv19-squares-tell-it-all)). What's missing in this formula is so small close to the point that it can't change the answer, as long as $`D`$ isn't 0.

```graph
alt: The surface z = cos(x) cos(y) near its peak, and the quadratic 1 - x²/2 - y²/2 below it. Around the peak, they are almost the same.
slider a = 35 (0..360 step 5)
view: a, 25
x: -2.6..2.6
y: -1.3..1.2
surface cos(x)*cos(y) for x in -1.6..1.6, y in -1.6..1.6
dashed curve (t, 0, 1 - t^2/2) for t in -1.7..1.7
dashed curve (0, t, 1 - t^2/2) for t in -1.7..1.7
point (0, 0, 1)
```

> **Close to a critical point, every smooth surface looks like a bowl, a dome or a saddle, unless $`D = 0`$.**

> [!TIP]
> `closeup(e^x*cos(y), (0, 0))` ([try it](/math#closeup%28e%5Ex%2Acos%28y%29%2C%20%280%2C%200%29%29)) finds the quadratic for any function and any point. Often, a known series is faster: $`e^{xy}`$ is $`1 + xy + \ldots`$, straight from [CA74](/tracks/calculus/ca74-five-numbers-in-one-line).

## Practice

Find the stand-in of second degree at $`(0, 0)`$, unless it says otherwise.

1. $`f = e^{x + y}`$. What number stands in front of $`xy`$?
2. $`f = e^{x + y}`$. What number stands in front of $`x^2`$?
3. $`f = \ln(1 + x + y)`$. What number stands in front of $`xy`$?
4. $`f = \cos x \cos y`$. What's the whole stand-in?
5. What does it say for $`(0.2, 0.1)`$?
6. $`f = \sin x \sin y`$. What's the whole stand-in?
7. $`f = xy^2`$ at $`(1, 1)`$. What number stands in front of $`(y - 1)^2`$?
8. $`f = x^2 + 3xy`$. What's the whole stand-in?
9. $`f = e^{xy}`$. What's the whole stand-in?

:::solution Answers
1. $`1`$. All the derivatives of $`e^{x + y}`$ are 1 there, and the mixed one counts in full.
2. $`\frac{1}{2}`$. Half of $`f_{xx} = 1`$
3. $`-1`$. $`f_{xy} = -\frac{1}{(1 + x + y)^2}`$
4. $`1 - \frac{x^2}{2} - \frac{y^2}{2}`$. So the origin is a peak.
5. $`0.975`$. $`1 - 0.02 - 0.005`$. The real value is about 0.97517.
6. $`xy`$. So the origin is a pass.
7. $`1`$. Half of $`f_{yy} = 2x = 2`$
8. $`x^2 + 3xy`$. It's a quadratic already, so it fits itself best.
9. $`1 + xy`$. $`f_{xx} = y^2 e^{xy}`$ is 0 there.
:::

## Self-check

> [!CHECK]
> - What does the new stand-in have in common with the surface?
> - Why does $`hk`$ get no $`\frac{1}{2}`$?
> - Which parts are 0 at a critical point?

## Checkpoint

"Unless $`D = 0`$." Then the quadratic doesn't have enough to say, and what looked too small to matter suddenly decides. Time for a few strange landscapes: [MV21](/tracks/multivariable-calculus/mv21-when-the-test-is-silent).

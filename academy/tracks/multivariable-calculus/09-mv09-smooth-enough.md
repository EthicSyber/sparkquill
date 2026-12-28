---
title: "MV9: Smooth enough"
group: "Unit 1: Surfaces and slopes"
summary: Two slopes at a point don't always make a plane. When do they?
---
## What you'll learn

- what it means that a function is differentiable
- how a surface can fail to have a tangent plane
- a quick test that's almost always enough

## Look closer

Zoom in on a smooth surface, and it gets flatter and flatter, until you can't tell it from a plane. That's what **differentiable** means for two letters:

> **A function is differentiable at a point if its tangent plane fits so well that the gap shrinks faster than the distance from the point.**

For a curve, it was enough that the slope exists. Here, there's a trap, and this lesson is about it.

## Tips and edges

```graph
alt: The cone z = √(x² + y²) with its tip at the origin. No plane fits the tip.
slider a = 35 (0..360 step 5)
view: a, 25
x: -3.0..3.0
y: -1.4..3.0
surface (u*cos(v), u*sin(v), u) for u in 0..2, v in 0..2pi
axes 2.6
```

Zoom in on the tip of the cone $`z = \sqrt{x^2 + y^2}`$, and it looks the same as before: a tip. In the cut at $`y = 0`$, the height is $`\sqrt{x^2} = |x|`$. That curve has a corner at 0, with the slope $`-1`$ on the left and $`1`$ on the right. So $`f_x(0, 0)`$ doesn't exist, and there's no tangent plane.

A roof has the same problem all along its ridge. For $`z = -|x|`$, there's no $`f_x`$ anywhere on the y-axis.

## The trap

Take the function from [MV4](/tracks/multivariable-calculus/mv04-every-path-must-agree) again, and give it a value at the origin:

```math
f(x, y) = \frac{xy}{x^2 + y^2} \qquad f(0, 0) = 0
```

Along the x-axis, it's 0 everywhere, so $`f_x(0, 0) = 0`$. Along the y-axis, it's 0 as well, so $`f_y(0, 0) = 0`$. **Both partial derivatives exist.** With them, you'd get the level plane $`z = 0`$.

But along the diagonal $`y = x`$, the function is $`\frac{1}{2}`$, all the way to the origin. It doesn't even get close to 0. The plane doesn't fit at all, and the function isn't even continuous there.

The reason is simple: two partial derivatives only look at **two** directions, east and north. What happens in between, they don't see.

> [!PITFALL]
> "$`f_x`$ and $`f_y`$ exist" isn't enough for a tangent plane. It's only the first step.

## The quick test

Luckily, you rarely have to look at every direction yourself:

> **If $`f_x`$ and $`f_y`$ exist around the point and are continuous there, the function is differentiable.**

Continuous slopes can't hide a surprise between two directions. Polynomials, exponentials and sines have continuous derivatives everywhere. So for them, you always get a tangent plane. Only look out where

- something is divided by 0,
- there's a root of 0, or
- there's an absolute value.

For $`f = \frac{xy}{x^2 + y^2}`$, that's only the origin. Everywhere else, it's as smooth as you like.

## The order of things

| The function | What you know about it |
|---|---|
| has continuous partial derivatives | it's differentiable |
| is differentiable | it's continuous, and both partial derivatives exist |
| is only continuous | it may have tips and edges, like the cone |

Each line is stronger than the next one, and none of them works backward.

> [!TIP]
> `planelimit(x*y/(x^2 + y^2), (0, 0))` ([try it](/math#planelimit%28x%2Ay%2F%28x%5E2%20%2B%20y%5E2%29%2C%20%280%2C%200%29%29)) shows that the function in the trap has no limit at the origin. So it can't be continuous there, whatever value you give it.

## Practice

1. $`f = |x| + 3y`$. What's $`f_y`$ at $`(0, 0)`$?
2. Does $`f_x`$ exist there, too?
3. You walk away from the tip of the cone $`z = \sqrt{x^2 + y^2}`$ along the positive x-axis. What's the slope?
4. And along the diagonal, away from the tip?
5. At which point does $`\sqrt{(x - 2)^2 + (y - 5)^2}`$ have no tangent plane?
6. Is $`x^2 y^3 + e^x`$ differentiable everywhere?
7. A function jumps at the point $`(1, 1)`$. Can it be differentiable there?
8. $`f = \frac{xy}{x^2 + y^2}`$ with $`f(0, 0) = 0`$. What's $`f_x(0, 0)`$?
9. Which value does it have along $`y = -x`$, close to the origin?

:::solution Answers
1. $`3`$. On the y-axis, $`|x|`$ stays 0.
2. No. $`|x|`$ has a corner at 0.
3. $`1`$. The height is the distance.
4. $`1`$. The cone is the same in every direction.
5. $`(2, 5)`$. That's its tip.
6. Yes. It's made of a polynomial and an exponential function.
7. No. Where there's a tangent plane, the function is continuous.
8. $`0`$. It's 0 all along the x-axis.
9. $`-\frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - What does a differentiable surface look like if you zoom in?
> - Why don't two partial derivatives tell you everything?
> - Which parts of a formula should make you careful?

## Checkpoint

From here on, the surfaces are smooth. And then the two slopes do know everything, even about all the other directions. It's time to put them into one arrow: [MV10](/tracks/multivariable-calculus/mv10-the-arrow-uphill).

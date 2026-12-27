---
title: "CA32: Where did it start?"
group: "Unit 3: Integrals"
summary: One known value is enough to find C.
---
## What you'll learn

- how to find the one function in the family that fits
- how to get from acceleration to speed to height
- why a second derivative needs two known values

## One point decides

All curves in the family $`x^2 + C`$ have the same slopes, but only one of them goes through a given point. *Which function has the derivative $`2x`$ and goes through $`(1, 5)`$?*

1. Find the whole family: $`F(x) = x^2 + C`$.
2. Put in the point: $`1^2 + C = 5`$, so $`C = 4`$.
3. Write it down: $`F(x) = x^2 + 4`$.

The known value is called an **initial condition**, because it's often the value at the start.

```graph
alt: Three copies of the same parabola, one above the other. The one in the middle, y = x squared plus 4, goes through the point (1, 5). The two dashed ones, with plus 1 and plus 6, have the same slopes but miss the point.
title: Same slopes, but only one goes through the point
x: -3..3
y: 0..9
xstep: 1
ystep: 1
y = x^2 + 4
dashed curve (t, t^2 + 1) for t in -3..3
dashed curve (t, t^2 + 6) for t in -3..3
point (1, 5)
text (0.35, 5.2) "(1, 5)"
```

## Falling things

Close to the ground, everything that falls gets faster by about 10 meters per second, every second. So the acceleration is $`a(t) = -10`$. The minus says "down". That one number is enough to work out a whole flight:

*A ball is thrown up at 20 meters per second, from a height of 25 meters. When does it hit the ground?*

Speed is an antiderivative of acceleration, and at the start it's 20:

```math
v(t) = -10t + C_1, \quad v(0) = 20 \quad\Rightarrow\quad v(t) = -10t + 20
```

Height is an antiderivative of speed, and at the start it's 25:

```math
h(t) = -5t^2 + 20t + C_2, \quad h(0) = 25 \quad\Rightarrow\quad h(t) = -5t^2 + 20t + 25
```

It hits the ground when $`h(t) = 0`$. That's $`-5(t - 5)(t + 1) = 0`$, so after 5 seconds.

```graph
alt: The height of the ball. It starts at 25, is highest at 2 seconds with 45 meters, and reaches the ground at 5 seconds.
title: 25 meters high at the start, 20 meters per second upward
x: 0..6
y: -5..50
xstep: 1
ystep: 10
y = -5x^2 + 20x + 25 for 0..5
point (0, 25)
point (2, 45)
point (5, 0)
text (2.9, 47) "v = 0"
text (5.4, 4) "ground"
```

Two steps back, two constants, two known values. That's always so: one known value for each integral.

> [!PITFALL]
> $`C`$ is not always the value at the start. For $`F'(x) = e^x`$ and $`F(0) = 3`$, you get $`e^0 + C = 3`$, so $`C = 2`$. Always put the point in.

> [!TIP]
> [`fromslope(2x, 1, 5)`](/math#fromslope%282x%2C%201%2C%205%29) finds the function with this derivative and the value 5 at 1.

## Practice

1. $`F'(x) = 4x`$ and $`F(0) = 3`$. Find $`F(x)`$.
2. $`F'(x) = 3x^2 - 2`$ and $`F(2) = 5`$. Find $`F(x)`$.
3. $`F'(x) = \cos x`$ and $`F(0) = 1`$. Find $`F(x)`$.
4. $`F'(x) = e^x`$ and $`F(0) = 5`$. Find $`F(x)`$.
5. $`F'(x) = \dfrac{1}{x}`$ and $`F(1) = 2`$. Find $`F(x)`$ for $`x > 0`$.
6. A stone falls from a bridge, 45 meters above the water: $`a = -10`$, $`v(0) = 0`$. After how many seconds does it reach the water?
7. A car brakes. Its speed is $`v(t) = 20 - 4t`$, in meters per second. How far does it go until it stops?
8. $`F''(x) = 6x`$, $`F'(0) = 2`$ and $`F(0) = 1`$. Find $`F(x)`$.

:::solution Answers
1. $`2x^2 + 3`$
2. $`x^3 - 2x + 1`$
3. $`\sin x + 1`$
4. $`e^x + 4`$
5. $`\ln x + 2`$
6. $`3`$ seconds, because $`h(t) = 45 - 5t^2`$.
7. $`50`$ meters. It stops after 5 seconds, and $`s(t) = 20t - 2t^2`$.
8. $`x^3 + 2x + 1`$
:::

## Self-check

> [!CHECK]
> - What does one known value do to the family?
> - Which function is an antiderivative of the speed?
> - When do you need two known values?

## Checkpoint

So much for the way back. Now the second question, how much. It starts with an area: [CA33](/tracks/calculus/ca33-thin-rectangles).

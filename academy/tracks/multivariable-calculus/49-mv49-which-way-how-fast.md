---
title: "MV49: Which way, how fast"
group: "Unit 4: Curves and vector fields"
summary: The derivative of a curve is an arrow, and it says both.
---
## What you'll learn

- how to find the velocity of a moving point
- how speed and direction hide in one arrow
- where the acceleration points on a circle

## Coordinate by coordinate

A moment later, the point is at $`\vec{r}(t + h)`$. The arrow from the old place to the new one, divided by $`h`$, is the average velocity. Let $`h`$ go to 0, and you get the **velocity**:

```math
\vec{v}(t) = (x'(t), y'(t), z'(t))
```

No new rule: each coordinate gets its own derivative.

```graph
alt: The ellipse x = 3 cos t, y = 2 sin t. A slider moves a point along it. The arrow of its velocity touches the curve, and it's longer at the flat sides than at the tips.
x: -4.5..4.5
y: -3.4..3.4
size: equal
slider b = 0.8 (0..6.2 step 0.1)
curve (3cos(t), 2sin(t)) for t in 0..2pi
point (3cos(b), 2sin(b))
vector (3cos(b), 2sin(b)) (3cos(b) - 3sin(b), 2sin(b) + 2cos(b)) "v"
show "speed" = sqrt(9sin(b)^2 + 4cos(b)^2)
```

The arrow always touches the curve. Its direction is where the point is heading, and its length is how fast it goes.

> **The velocity is an arrow. Its length is the speed: $`|\vec{v}| = \sqrt{(x')^2 + (y')^2 + (z')^2}`$.**

For the helix $`(\cos t, \sin t, t)`$, the velocity is $`(-\sin t, \cos t, 1)`$. The speed is $`\sqrt{\sin^2 t + \cos^2 t + 1} = \sqrt{2}`$, the same all the time.

## Only the direction

Divide the velocity by its length, and an arrow of the length 1 is left, the **unit tangent**. It doesn't care about the clock. It belongs to the path.

## The line that touches

If all forces stopped at one moment, the point would fly on straight ahead, with the velocity it has. That's the tangent line. For $`(t, t^2, t^3)`$ at $`t = 1`$, the place is $`(1, 1, 1)`$ and the velocity is $`(1, 2, 3)`$:

```math
(1 + s, 1 + 2s, 1 + 3s)
```

## Once more

The derivative of the velocity is the **acceleration**. For $`(\cos t, \sin t)`$, the velocity is $`(-\sin t, \cos t)`$, and the acceleration is $`(-\cos t, -\sin t)`$. That's the way back to the middle!

Although the speed never changes, there is an acceleration. It only turns the arrow. You feel it on a merry-go-round.

Here's why it's at a right angle. The product rule works for dot products, too. If the speed is constant, $`\vec{v} \cdot \vec{v}`$ is constant, so its derivative $`2\vec{v} \cdot \vec{a}`$ is 0.

> [!PITFALL]
> Speed is a number, velocity is an arrow. You can't get the speed by adding up the derivatives. Square them, add, and take the root.

> [!TIP]
> `velocity((cos(t), sin(t), t), pi)` ([try it](/math#velocity%28%28cos%28t%29%2C%20sin%28t%29%2C%20t%29%2C%20pi%29)) shows velocity, speed and acceleration at one moment, and `tangentline((t, t^2, t^3), 1)` ([try it](/math#tangentline%28%28t%2C%20t%5E2%2C%20t%5E3%29%2C%201%29)) the line that touches.

## Practice

1. What's the velocity of $`(t^2, t^3)`$?
2. How fast is it at $`t = 1`$?
3. What's the velocity of $`(3t, \cos t, \sin t)`$?
4. And its speed?
5. What line touches $`(t^2, t, 4t)`$ at $`t = 1`$? Use the letter $`s`$.
6. What's the acceleration of $`(t^3, 2t)`$?
7. What's the unit tangent of $`(3t, 4t)`$?
8. At which $`t > 0`$ does $`(t^3 - 3t, t)`$ move straight up?
9. A stone on a string is at $`(2\cos 3t, 2\sin 3t)`$. How fast is it?

:::solution Answers
1. $`(2t, 3t^2)`$
2. $`\sqrt{13}`$. The velocity is $`(2, 3)`$ there.
3. $`(3, -\sin t, \cos t)`$
4. $`\sqrt{10}`$. $`9 + \sin^2 t + \cos^2 t = 10`$
5. $`(1 + 2s, 1 + s, 4 + 4s)`$. The place is $`(1, 1, 4)`$, the velocity $`(2, 1, 4)`$.
6. $`(6t, 0)`$
7. $`(\frac{3}{5}, \frac{4}{5})`$. The speed is 5.
8. $`1`$. The horizontal part $`3t^2 - 3`$ has to be 0.
9. $`6`$. The velocity is $`(-6\sin 3t, 6\cos 3t)`$.
:::

## Self-check

> [!CHECK]
> - What does the length of the velocity mean, and what does its direction mean?
> - Which part of it belongs to the path, and not to the trip?
> - Why is there an acceleration on a circle, even at the same speed?

## Checkpoint

You know how fast the point is at every moment. Add that up, and you know how far it went: [MV50](/tracks/multivariable-calculus/mv50-unroll-the-spiral).

---
title: "MV50: Unroll the spiral"
group: "Unit 4: Curves and vector fields"
summary: The length of a curve is speed times time, added up.
---
## What you'll learn

- how to find the length of a curve, in the plane and in space
- when the root goes away
- why the clock doesn't matter for the length

## Speed times time

If you drive 80 km an hour for two hours, you've done 160 km. If the speed changes, take short moments, multiply each speed by its moment, and add. That's an integral:

> **length $`= \int_a^b |\vec{v}(t)| \, dt`$**

You've seen the version for graphs ([CA55](/tracks/calculus/ca55-how-long-is-a-curve)). There, $`x`$ was the clock. Now, any curve will do.

## One turn of a helix

$`\vec{r}(t) = (\cos t, \sin t, t)`$ has the speed $`\sqrt{2}`$ ([MV49](/tracks/multivariable-calculus/mv49-which-way-how-fast)). One turn takes $`2\pi`$, so its length is

```math
\int_0^{2\pi} \sqrt{2} \, dt = 2\sqrt{2}\pi \approx 8.89
```

You can check that without any integral. The curve lies on a tube. Cut the tube open, and roll it out:

```graph
alt: The tube is cut open and rolled out flat. The helix becomes a straight line from (0, 0) to (6.28, 6.28), the longest side of a right triangle.
title: The tube, rolled out
x: -0.8..7.6
y: -0.8..7.2
size: equal
polygon (0, 0) (2pi, 0) (2pi, 2pi)
text (3.1, -0.45) "around: 2π"
text (6.9, 3.2) "up: 2π"
```

The helix becomes a straight line: $`2\pi`$ around, and $`2\pi`$ up. With Pythagoras, that's $`2\pi\sqrt{2}`$ again.

## When the root goes away

Usually, the root in the speed can't be integrated. In exercises, it often can, because there's a square inside. For $`(3t, 3t^2, 2t^3)`$:

```math
\sqrt{9 + 36t^2 + 36t^4} = \sqrt{(3 + 6t^2)^2} = 3 + 6t^2
```

From 0 to 1, that's $`3 + 2 = 5`$.

In real life, let a computer add it up. Even an ellipse, a circle that's a bit flat, has no formula for its length.

## The clock doesn't matter

Drive the same road twice as fast, and you need half the time. The length stays the same. So the length belongs to the **path**.

You can even use it as a clock: say where you are by the way you've gone, like the kilometer signs on a highway. Then the speed is always 1. On the helix, the way after the time $`t`$ is $`s = \sqrt{2}t`$.

> [!PITFALL]
> A root of a square is an absolute value. For $`(t^2, t^3)`$, the speed is $`|t|\sqrt{4 + 9t^2}`$. From $`-1`$ to 1, forgetting the bars gives 0, and no way has the length 0.

> [!TIP]
> `curvelength((cos(t), sin(t), t), (t, 0, 2pi))` ([try it](/math#curvelength%28%28cos%28t%29%2C%20sin%28t%29%2C%20t%29%2C%20%28t%2C%200%2C%202pi%29%29)) shows the velocity, the speed and the integral.

## Practice

1. How long is $`(3t, 4t)`$ from $`t = 0`$ to $`t = 2`$?
2. How long is $`(\cos t, \sin t, t)`$ from 0 to $`\pi`$?
3. One turn of the helix $`(3\cos t, 3\sin t, 4t)`$?
4. How long is $`(t^2, t^3)`$ from 0 to 1?
5. How long is $`(2t, t^2, \frac{t^3}{3})`$ from 0 to 3?
6. The star curve $`(\cos^3 t, \sin^3 t)`$ from 0 to $`\frac{\pi}{2}`$?
7. How far did you go on $`(5\cos t, 5\sin t, 12t)`$ after the time $`t`$?
8. A spiral staircase makes one turn and climbs 3 m. The handrail is 1 m from the middle. How long is it?
9. Someone walks the path from problem 1 ten times as fast. How long is it now?

:::solution Answers
1. $`10`$. The speed is 5.
2. $`\sqrt{2}\pi`$
3. $`10\pi`$. The speed is $`\sqrt{9 + 16} = 5`$.
4. $`\frac{13\sqrt{13} - 8}{27}`$. The integral of $`t\sqrt{4 + 9t^2}`$, about 1.44
5. $`15`$. The speed is $`\sqrt{4 + 4t^2 + t^4} = 2 + t^2`$, so it's $`6 + 9`$.
6. $`\frac{3}{2}`$. The speed is $`3\sin t\cos t`$.
7. $`13t`$. The speed is $`\sqrt{25 + 144} = 13`$.
8. $`\sqrt{4\pi^2 + 9} \approx 6.96`$. Unroll it: $`2\pi`$ around and 3 up.
9. $`10`$. The path is the same.
:::

## Self-check

> [!CHECK]
> - What do you add up to get the length?
> - How do you find the length of a helix without an integral?
> - Why does nothing change if you go faster?

## Checkpoint

Direction, speed, length. One thing about a path is missing, and every driver feels it: how sharp are its bends? [MV51](/tracks/multivariable-calculus/mv51-tight-bends).

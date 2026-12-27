---
title: "CA40: Between two curves"
group: "Unit 3: Integrals"
summary: Upper curve minus lower curve, added up strip by strip.
---
## What you'll learn

- how to find the area between two curves
- how to find the limits yourself
- what to do when the curves cross

## The height of a strip

Until now, every strip stood on the axis. Between two curves, a strip goes from the lower curve to the upper one. Its height is the **difference**:

```math
A = \int_a^b \left(\text{upper} - \text{lower}\right) dx
```

It doesn't matter where the axis is. Even if both curves are below it, the difference is positive.

## Where to start and where to stop

*How large is the area between $`y = x + 2`$ and $`y = x^2`$?* Nobody gave you limits. The area is closed where the curves **meet**, so solve $`x^2 = x + 2`$. That's $`(x - 2)(x + 1) = 0`$, so $`-1`$ and $`2`$.

```graph
alt: The parabola y = x squared and the line y = x + 2. They meet at (-1, 1) and (2, 4). Between them the line is above the parabola. One thin upright strip goes from the parabola up to the line.
title: One strip: from the lower curve to the upper one
x: -3..4
y: -1..6
xstep: 1
ystep: 1
y = x^2
y = x + 2
point (-1, 1)
point (2, 4)
polygon (0.9, 0.81) (1.1, 1.21) (1.1, 3.1) (0.9, 2.9)
text (-2, 4.8) "x^2"
text (3, 4.4) "x + 2"
```

Which one is on top? Test a place in between: at 0, the line has the value 2 and the parabola 0. So:

```math
\int_{-1}^{2} (x + 2 - x^2) \, dx = \left[\frac{x^2}{2} + 2x - \frac{x^3}{3}\right]_{-1}^{2} = \frac{10}{3} + \frac{7}{6} = \frac{9}{2}
```

## When they change places

$`y = x^3`$ and $`y = x`$ meet at $`-1`$, $`0`$ and $`1`$. From $`-1`$ to 0 the cubic is on top, from 0 to 1 the line. One integral over everything would be 0, because the two parts cancel. **Cut where they cross**, and take upper minus lower in each part:

```math
\int_{-1}^{0} (x^3 - x) \, dx + \int_0^1 (x - x^3) \, dx = \frac{1}{4} + \frac{1}{4} = \frac{1}{2}
```

The same goes for the area between a curve and the axis. The axis is just the curve $`y = 0`$.

## Turn your head

Sometimes strips from left to right are easier. The area between $`x = y^2`$ and $`x = y + 2`$ would need two integrals in $`x`$. In $`y`$ it's one, **right minus left**:

```math
\int_{-1}^{2} (y + 2 - y^2) \, dy = \frac{9}{2}
```

It's the first example again, with the letters swapped.

> [!PITFALL]
> An area is never negative. If your result is, you've subtracted the wrong way around. If it's suspiciously small, the curves probably cross somewhere.

> [!TIP]
> [`areabetween(x + 2, x^2)`](/math#areabetween%28x%20%2B%202%2C%20x%5E2%29) finds the crossings, cuts there and adds the parts. With two more numbers you choose the ends yourself: [`areabetween(sin(x), cos(x), 0, pi)`](/math#areabetween%28sin%28x%29%2C%20cos%28x%29%2C%200%2C%20pi%29).

## Practice

How large is the area?

1. Between $`y = 4x`$ and $`y = x^2`$
2. Between $`y = 4 - x^2`$ and the axis
3. Between $`y = \sqrt{x}`$ and $`y = x`$
4. Between $`y = x^2`$ and $`y = 8 - x^2`$
5. Between $`y = x^3 - 4x`$ and the axis
6. Between $`y = e^x`$ and $`y = 1`$ from 0 to 1
7. Between $`y = \sin x`$ and $`y = \cos x`$ from 0 to $`\dfrac{\pi}{4}`$
8. Between $`x = y^2`$ and $`x = 4`$

:::solution Answers
1. $`\dfrac{32}{3}`$
2. $`\dfrac{32}{3}`$
3. $`\dfrac{1}{6}`$
4. $`\dfrac{64}{3}`$
5. $`8`$, which is $`4 + 4`$.
6. $`e - 2`$
7. $`\sqrt{2} - 1`$
8. $`\dfrac{32}{3}`$
:::

## Self-check

> [!CHECK]
> - What's the height of a strip between two curves?
> - How do you find the limits if nobody gives them to you?
> - What goes wrong if the curves cross and you don't notice?

## Checkpoint

What if you want to level an area out? [CA41](/tracks/calculus/ca41-level-ground).

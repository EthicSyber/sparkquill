---
title: "CA41: Level ground"
group: "Unit 3: Integrals"
summary: The average height of a curve.
---
## What you'll learn

- how to find the average of infinitely many values
- why the curve has its average height somewhere
- how this fits with the average you know

## Level it out

For the average of five numbers, you add them and divide by five. A curve has infinitely many values. But an integral adds them all up, and instead of the number of values you divide by the **width**:

```math
\text{average} = \frac{1}{b - a} \int_a^b f(x) \, dx
```

Think of sand between two boards. The curve is its surface. If you level it out, the sand has the same area as before, but now it's a rectangle. Its height is the average.

*How high is $`y = x^2`$ on average from 0 to 3?*

```math
\frac{1}{3} \int_0^3 x^2 \, dx = \frac{9}{3} = 3
```

```graph
alt: The parabola y = x squared from 0 to 3, and a dashed level line at the height 3. The rectangle below the line has the same area as the parabola has below it, 9. They cross at x = the square root of 3, about 1.73.
title: The rectangle has the same area as the curve
x: -0.5..3.5
y: -1..10
xstep: 1
ystep: 1
y = x^2 for 0..3.1
area x^2 for 0..3
dashed segment (0, 3) (3, 3)
dashed segment (3, 0) (3, 3)
point (sqrt(3), 3)
text (0.6, 3.6) "average 3"
```

It isn't $`\frac{0 + 9}{2} = 4.5`$. The curve spends a long time being low.

## It has to be there somewhere

The curve starts below its average and ends above it. If it has no jumps, it must be **exactly at** the average somewhere in between. Here that's at $`x = \sqrt{3}`$, because $`x^2 = 3`$ there. This is the **mean value theorem for integrals**: for a function without jumps there's a place $`c`$ between $`a`$ and $`b`$ with

```math
f(c) \cdot (b - a) = \int_a^b f(x) \, dx
```

You've seen this idea before, in [CA21](/tracks/calculus/ca21-somewhere-in-between). If $`f`$ is a speed, both theorems say the same: at some moment you drive exactly at your average speed.

## Out in the world

*Over a day, the temperature is $`T(t) = 15 + 8\sin\left(\frac{\pi t}{12}\right)`$ degrees, with $`t`$ in hours from 0 to 24. What's the average?* A whole wave has as much above its middle line as below. So the average is **15**, without any work.

*And from $`t = 0`$ to $`t = 12`$, the warm half?*

```math
\frac{1}{12} \int_0^{12} \left(15 + 8\sin\frac{\pi t}{12}\right) dt = 15 + \frac{8}{12} \cdot \frac{24}{\pi} = 15 + \frac{16}{\pi} \approx 20.1
```

> [!PITFALL]
> The average **slope** and the average **value** are different things. The average slope of $`f`$ is $`\frac{f(b) - f(a)}{b - a}`$. The average value needs the integral of $`f`$.

> [!TIP]
> [`avgvalue(x^2, 0, 3)`](/math#avgvalue%28x%5E2%2C%200%2C%203%29) finds the average, and the place where the curve has it.

## Practice

What's the average value?

1. $`f(x) = 2x`$ from 0 to 5
2. $`f(x) = 3x^2`$ from 0 to 2
3. $`f(x) = \sin x`$ from 0 to $`\pi`$
4. $`f(x) = \dfrac{1}{x}`$ from 1 to $`e`$
5. $`f(x) = \sqrt{x}`$ from 0 to 9
6. $`f(x) = x^3`$ from $`-2`$ to 2

And two more:

7. Where does $`f(x) = 3x^2`$ have its average value from 0 to 2?
8. A car's average speed from 0 to 4 hours is 65 km/h. What's $`\int_0^4 v(t) \, dt`$, and what does it mean?

:::solution Answers
1. $`5`$
2. $`4`$
3. $`\dfrac{2}{\pi}`$
4. $`\dfrac{1}{e - 1}`$
5. $`2`$
6. $`0`$
7. At $`x = \dfrac{2}{\sqrt{3}}`$, because $`3x^2 = 4`$ there.
8. $`260`$. That's how many kilometers the car has gone.
:::

## Self-check

> [!CHECK]
> - What do you divide the integral by?
> - Why isn't the average just the middle between the first and the last value?
> - Why must the curve have its average height somewhere?

## Checkpoint

An integral adds up any rate, not just speeds: [CA42](/tracks/calculus/ca42-every-drop-counts).

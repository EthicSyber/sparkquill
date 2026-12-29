---
title: "NM42: A ruler that bends"
group: "Unit 3: Curves through points"
summary: A spline is made of cubics that also agree on how they bend.
---
## What you'll learn

- which conditions make a spline
- how to test whether pieces fit together
- why splines are everywhere

## A strip of wood

How do you draw a ship's hull with a pencil, several meters long and perfectly smooth? For centuries, people took a thin strip of wood, fixed it with weights at a few points, and let it bend. The strip finds its own way between the weights, and it bends as little as it can. The strip was called a **spline**.

The math version is called the same. A **cubic spline** has a cubic for each piece, and at each inner point, the two neighbors agree on three things:

1. the value, so there's no jump,
2. the slope, so there's no corner,
3. the second derivative, so the bending doesn't change suddenly.

You feel the third one in a car. If the bend of a road starts all at once, you have to pull the steering wheel around in no time.

```graph
alt: A smooth curve through the points (0, 0), (1, 2), (2, 1) and (3, 3). It's made of three cubic pieces, but nobody can see where they meet.
title: Three pieces, one curve
x: -0.5..3.5
y: -0.5..3.5
xstep: 1
ystep: 1
y = 3x - x^3 for x in 0..1
y = 2x^3 - 9x^2 + 12x - 3 for x in 1..2
y = -x^3 + 9x^2 - 24x + 21 for x in 2..3
point (0, 0)
point (1, 2)
point (2, 1)
point (3, 3)
```

## Do the pieces fit?

These are the three pieces of the drawing:

| $`x`$ | Formula |
|---|---|
| 0 to 1 | $`3x - x^3`$ |
| 1 to 2 | $`2x^3 - 9x^2 + 12x - 3`$ |
| 2 to 3 | $`-x^3 + 9x^2 - 24x + 21`$ |

Look at the seam at 1:

- **Value:** $`3 - 1 = 2`$ on the left, and $`2 - 9 + 12 - 3 = 2`$ on the right.
- **Slope:** $`3 - 3x^2`$ is 0, and $`6x^2 - 18x + 12`$ is 0, too.
- **Second derivative:** $`-6x`$ is $`-6`$, and $`12x - 18`$ is $`-6`$, too.

They fit. The seam is there, but nobody can see it.

## Count the wishes

Four points need three pieces, and each piece has four numbers. So 12 numbers are unknown. The wishes are: two values for each piece, that's 6. The slope and the second derivative at two inner points, that's 4 more. Together, it's 10, so **two are missing**.

You have to say what should happen at the ends. The easiest answer comes from the strip of wood: beyond the last weight, nothing bends it, so it runs out straight. The second derivative is 0 at both ends. This is called a **natural spline**.

## How good is it?

For Runge's hill with 11 points, the largest errors are:

| Curve | Largest error |
|---|---|
| Polynomial, even places | $`1.92`$ |
| Polynomial, Chebyshev's places | $`0.109`$ |
| Broken line | $`0.0674`$ |
| Spline | $`0.022`$ |

And of all smooth curves through the points, the natural spline is the one that bends least: the integral of $`(f'')^2`$ is as small as it can be.

If you move one point, the whole curve changes a bit. But the change fades fast. A few points farther on, you can hardly measure it.

> [!NOTE]
> Fonts, car bodies, animations, maps of the weather and many drawing programs use splines. The word stayed, even though the wood is gone.

> [!TIP]
> `spline([0, 0], [1, 2], [2, 1], [3, 3])` ([try it](/math#spline%28%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%201%5D%2C%20%5B3%2C%203%5D%29)) finds all pieces, and `splineat(1.5, [0, 0], [1, 2], [2, 1], [3, 3])` ([try it](/math#splineat%281.5%2C%20%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%201%5D%2C%20%5B3%2C%203%5D%29)) only one value.

## Practice

Use the spline from this lesson for 3 to 6.

1. A cubic spline goes through 5 points. How many pieces does it have?
2. How many unknown numbers are that?
3. What's its value at 0.5?
4. What's its value at 1.5?
5. What's the slope at the start, at $`x = 0`$?
6. What's the second derivative at the start?
7. Another spline has the first piece $`x + x^3`$ from 0 to 1. With which slope must the next piece start?
8. And with which second derivative?
9. The pieces $`x^2`$ up to 1 and $`2x - 1`$ from 1 on meet at 1. They agree on the value and the slope. Is that a cubic spline?

:::solution Answers
1. $`4`$.
2. $`16`$. $`4 \cdot 4`$
3. $`1.375`$. $`1.5 - 0.125`$
4. $`1.5`$. $`6.75 - 20.25 + 18 - 3`$
5. $`3`$. $`3 - 3x^2`$ at 0
6. $`0`$. $`-6x`$ at 0. It's a natural spline.
7. $`4`$. $`1 + 3x^2`$ at 1
8. $`6`$. $`6x`$ at 1
9. No. The second derivatives are 2 and 0.
:::

## Self-check

> [!CHECK]
> - On which three things do the pieces agree at a seam?
> - Why are two more conditions needed?
> - What does "natural" mean here?

## Checkpoint

You can check a spline. But how do you find one for 1,000 points? With 4,000 unknown numbers, that sounds like a huge system. It isn't. One quick sweep is enough. [NM43](/tracks/numerical-methods/nm43-one-sweep-for-every-slope).

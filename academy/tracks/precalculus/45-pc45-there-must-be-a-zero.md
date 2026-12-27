---
title: "PC45: There must be a zero"
group: "Unit 4: Limits and rates of change"
summary: Below 0 here, above 0 there, and no gap: somewhere in between it's exactly 0.
---
## What you'll learn

- what the intermediate value theorem says
- how to prove that an equation has a solution without solving it
- how to find it as exactly as you like, by halving

## You can't skip a height

A child is 90 cm tall at 3 years and 140 cm at 10. Was there a moment when it was exactly 120 cm? Of course. It didn't jump.

> **Intermediate value theorem:** if $`f`$ is continuous from $`a`$ to $`b`$, it takes every value between $`f(a)`$ and $`f(b)`$ at least once.

The most useful value is 0:

> **If $`f`$ is continuous, and $`f(a)`$ and $`f(b)`$ have different signs, there's a zero between $`a`$ and $`b`$.**

## An equation nobody can solve nicely

*Does $`x^3 = x + 1`$ have a solution?* Bring everything to one side: $`f(x) = x^3 - x - 1`$. It's a polynomial, so it's continuous. And

```math
f(1) = -1 \qquad f(2) = 5
```

One is below 0, and the other one above. So there is a solution between 1 and 2, and you know that without having found it.

> [!PITFALL]
> Continuous is a must. $`\frac{1}{x}`$ is $`-1`$ at $`-1`$ and $`1`$ at $`1`$, but it's never 0. It has a wall in between.

And the other way around, equal signs prove nothing. $`x^2 - 1`$ is 3 at $`-2`$ and at 2, and it has two zeros between them.

## Find it by halving

Look at the middle, 1.5. $`f(1.5) = 0.875`$ is above 0, so the zero is between 1 and 1.5. Look at the middle again, and again:

| from | to | middle | value there |
|---|---|---|---|
| 1 | 2 | 1.5 | 0.875 |
| 1 | 1.5 | 1.25 | -0.296875 |
| 1.25 | 1.5 | 1.375 | 0.2246094 |
| 1.25 | 1.375 | 1.3125 | -0.05151367 |

It's called **bisection**. Each step halves the stretch, so 10 steps make it about 1000 times shorter, because $`2^{10} = 1024`$. The zero is close to 1.3247.

```graph
alt: The curve y = x³ - x - 1 from below the axis at x = 1 to above it at x = 2. It crosses the axis a bit to the right of 1.3.
title: The zero is trapped
x: 0..2.5
y: -3..6
xstep: 0.5
ystep: 1
y = x^3 - x - 1
point (1, -1)
point (2, 5)
point (1.5, 0.875)
point (1.25, -0.296875)
```

> [!TIP]
> [`bisect(x^3 - x - 1, 1, 2, 10)`](/math#bisect%28x%5E3%20-%20x%20-%201%2C%201%2C%202%2C%2010%29) does it for you, with the table.

## The same height, all by itself

A hiker leaves at 8 in the morning and reaches the hut at 4 in the afternoon. The next day, they walk down the same path, again from 8 to 4. *Is there a place where they are at the same time of day on both days?*

Take the height on day 1 minus the height on day 2. At 8 it's negative, because the first day starts at the bottom and the second one at the top. At 4 it's positive. Height is continuous, so in between it was 0. Yes, there is such a place, however fast they walked.

## Practice

1. $`f`$ is continuous, $`f(1) = -3`$ and $`f(4) = 2`$. Does it have a zero between 1 and 4?
2. $`f`$ is continuous, $`f(0) = 2`$ and $`f(5) = 9`$. Does it take the value 6 somewhere?
3. $`f(x) = x^2 - 3`$. What's $`f(1) \cdot f(2)`$? Is there a zero in between?
4. Between which two whole numbers next to each other does $`x^3 + x - 5`$ have a zero?
5. Use one step of bisection for $`x^2 - 3`$ from 1 to 2. Which stretch is left?
6. The stretch from 0 to 8 is halved 5 times. How long is it then?
7. How often do you have to halve a stretch of length 1 until it's shorter than 0.01?
8. $`f(x) = \frac{1}{x - 2}`$. $`f(1)`$ is negative and $`f(3)`$ is positive. Is there a zero in between?

:::solution Answers
1. Yes, because the signs are different.
2. Yes, because 6 is between 2 and 9.
3. It's $`-2`$. Yes, a negative product means different signs.
4. Between $`1`$ and $`2`$: the values are $`-3`$ and $`5`$.
5. From $`1.5`$ to $`2`$, because $`1.5^2 - 3 = -0.75`$ is below 0.
6. $`0.25`$
7. $`7`$ times, because $`2^7 = 128`$ is the first power above 100.
8. No. It isn't continuous at 2, and a fraction with 1 on top is never 0.
:::

## Self-check

> [!CHECK]
> - What does the theorem need, and what does it promise?
> - How do you decide which half to keep?
> - Do equal signs mean that there's no zero?

## Checkpoint

Now to the walls, where the values don't stop: [PC46](/tracks/precalculus/pc46-up-and-away).

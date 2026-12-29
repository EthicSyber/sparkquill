---
title: "NM21: Two points, no slope"
group: "Unit 2: Solving equations step by step"
summary: The secant method is almost as fast as Newton's, and it needs no derivative.
---
## What you'll learn

- how to replace a derivative with two points
- how the secant method works
- why it can beat Newton's method

## When there's no derivative

Sometimes a function isn't a formula. It's a program that simulates the weather for an hour, or a machine that measures how much a beam bends. You can ask for a value, but you can't differentiate it.

You know the way out from [PC50](/tracks/precalculus/pc50-the-line-that-touches): a slope is almost the same as the slope between two points that are close together. And two points is what you have anyway, because you've already made two guesses.

```graph
alt: The curve y = x squared minus 2 with a line through its points at 1 and at 2. The line meets the axis at 1.333. A second, dashed line goes through the points at 2 and 1.333 and meets the axis at 1.4.
title: The last two points show the way
x: 0.6..2.3
y: -1.6..2.6
xstep: 0.5
ystep: 1
y = x^2 - 2 for x in 0.7..2.1
segment (1, -1) (2, 2)
dashed line (2, 2) (1.3333, -0.2222)
point (1, -1)
point (2, 2)
point (1.3333, -0.2222)
point (1.4, 0)
```

A line through two points of a curve is called a **secant**. Go to where it meets the axis, forget the older point, and do it again:

```math
x_{\text{next}} = b - f(b) \cdot \frac{b - a}{f(b) - f(a)}
```

Compare it with Newton: instead of dividing by the slope, you multiply by its reciprocal, measured between $`a`$ and $`b`$.

## The root of 2 once more

$`f(x) = x^2 - 2`$, with 1 and 2 as the first two guesses:

| $`a`$ | $`b`$ | Next | Error |
|---|---|---|---|
| $`1`$ | $`2`$ | $`1.33333`$ | $`0.081`$ |
| $`2`$ | $`1.33333`$ | $`1.4`$ | $`0.014`$ |
| $`1.33333`$ | $`1.4`$ | $`1.41463`$ | $`0.00042`$ |
| $`1.4`$ | $`1.41463`$ | $`1.41421144`$ | $`0.0000021`$ |
| $`1.41463`$ | $`1.41421144`$ | $`1.4142135621`$ | $`0.00000000032`$ |

The first line looks like false position. The difference comes in the second one: false position would keep the bracket from 1.33 to 2. The secant method always takes the **last two** points, even if both are on the same side of the zero.

## Slower, and still faster

How fast is it? The number of good digits doesn't double. It grows by a factor of about 1.6. That's the golden ratio, $`\frac{1 + \sqrt{5}}{2} \approx 1.618`$.

But look at the work. Each step of Newton's method needs a value **and** a slope. The secant method needs only one new value. In the time of one Newton step, you can take two secant steps, and that makes a factor of

```math
1.618 \cdot 1.618 \approx 2.618
```

So if a slope is as much work as a value, the secant method wins.

> [!PITFALL]
> The secant method has no bracket, so it can get lost, just like Newton's method. If two values are equal, the line is level and never meets the axis.

> [!TIP]
> `secant(x^2 = 2, 1, 2)` ([try it](/math#secant%28x%5E2%20%3D%202%2C%201%2C%202%29)) shows the lines. With `secant(cos(x) = x, 0, 1)` ([try it](/math#secant%28cos%28x%29%20%3D%20x%2C%200%2C%201%29)) you solve the equation from the start of this unit.

## Practice

1. $`f(x) = x^2 - 5`$ with the guesses 2 and 3. What's the next guess?
2. $`f(1) = 4`$ and $`f(2) = 2`$. Where does the line through these points meet the axis?
3. In problem 2, is the zero that you aim at between the two guesses?
4. $`f(x) = x^3 - 2`$ with the guesses 1 and 2. What's the next guess? Give a fraction.
5. $`f(x) = x^2 - 4`$ with the guesses $`-1`$ and 1. Does the line meet the axis?
6. After the guesses 5 and 4, you get 3.2. Which guess do you forget?
7. A step makes 4 good digits into about how many? Round to a whole number.
8. A value takes one hour, and so does a slope. How many hours do 3 steps of Newton's method take?
9. And 5 steps of the secant method, if you've already got the first two values?

:::solution Answers
1. $`2.2`$. $`3 - 4 \cdot \frac{1}{5}`$
2. $`3`$. $`2 - 2 \cdot \frac{1}{-2}`$
3. No. Both values are positive. The line goes on to the other side of 2.
4. $`\frac{8}{7}`$. $`2 - 6 \cdot \frac{1}{7}`$
5. No. Both values are $`-3`$, so it's level.
6. 5. Only the last two points count.
7. $`6`$. $`4 \cdot 1.618 \approx 6.47`$
8. $`6`$. Two hours for each step
9. $`5`$. One new value for each step
:::

## Self-check

> [!CHECK]
> - What takes the place of the derivative?
> - What's the difference between the secant method and false position?
> - When is it a better choice than Newton's method?

## Checkpoint

One method cuts the error in half, one multiplies the digits by 1.6, and one doubles them. It's time to measure that properly. [NM22](/tracks/numerical-methods/nm22-how-fast-is-fast).

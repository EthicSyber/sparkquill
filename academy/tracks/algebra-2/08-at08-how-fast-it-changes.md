---
title: "AT8: How fast it changes"
group: "Unit 1: Functions"
summary: A line has one slope. A curve has a different one everywhere, but between two points you can always give the average.
---
## What you'll learn

- what an average rate of change is
- what it says in a real situation
- how to work it out with letters

## Slope, for every function

You drive 150 km in 2 hours. Sometimes you were faster and sometimes slower, but on average it was 75 km per hour: the change of the distance, divided by the change of the time.

That works for every function:

> **The average rate of change from $`a`$ to $`b`$ is** $`\dfrac{f(b) - f(a)}{b - a}`$.

It's the slope from [AL12](/tracks/algebra/al12-slope), between the two points of the graph at $`a`$ and $`b`$. The line through them is called a **secant**.

## A curve has many

*What's the average rate of change of $`f(x) = x^2`$ from 1 to 4?*

```math
\frac{f(4) - f(1)}{4 - 1} = \frac{16 - 1}{3} = 5
```

And from 1 to 2, it's $`\frac{4 - 1}{1} = 3`$. A straight line has the same slope everywhere, and a curve doesn't. Move the second point:

```graph
alt: The parabola y = x² with a line through the points at 1 and at b. A slider moves b, and the slope of the line is shown. The closer b gets to 1, the closer the slope gets to 2.
title: The secant of x² from 1 to b
x: -2..5
y: -2..18
xstep: 1
ystep: 2
slider b = 4 (1.25..4 step 0.25)
y = x^2
point (1, 1)
point (b, b^2)
line (1, 1) (b, b^2)
show "slope from 1 to b" = (b^2 - 1)/(b - 1)
```

Bring $`b`$ closer and closer to 1. The slope gets closer and closer to 2. That's the idea that calculus starts with, and you've just seen it.

> [!PITFALL]
> Subtract in the same order above and below the line. $`\frac{f(4) - f(1)}{1 - 4}`$ has the wrong sign.

## What the sign says

- **Positive:** in the end, it's more than at the start.
- **Negative:** it's less.
- **Zero:** it's the same. But a lot can have happened in between. $`x^2`$ has the average rate 0 from -3 to 3, and still it went down to 0 and up again.

And the **unit** tells you what it means. Dollars per month, liters per minute, degrees per hour: always the unit of the result per unit of what went in.

*A plant is 12 cm high after 3 weeks and 30 cm high after 7 weeks.* That's $`\frac{30 - 12}{7 - 3} = 4.5`$ cm per week, on average.

## With letters

You can do it once for all places. Go from $`x`$ to a point that's $`h`$ further, $`x + h`$. The way across is then simply $`h`$:

> $`\dfrac{f(x + h) - f(x)}{h}`$ is called the **difference quotient**.

For $`f(x) = x^2`$:

```math
\frac{(x + h)^2 - x^2}{h} = \frac{2xh + h^2}{h} = 2x + h
```

The $`x^2`$ cancels out, and then every term has a factor $`h`$. So it can be divided by $`h`$. Check it with the example: from 1 to 4, $`x`$ is 1 and $`h`$ is 3, and $`2 \cdot 1 + 3 = 5`$.

> [!TIP]
> If the $`h`$ below the line doesn't cancel, look for a mistake in $`f(x + h)`$. Most often, the parentheses are missing.

## Practice

1. What's the average rate of change of $`f(x) = x^2`$ from 2 to 6?
2. What's the average rate of change of $`f(x) = x^3`$ from 0 to 2?
3. What's the average rate of change of $`f(x) = 5x - 9`$ from 1 to 100?
4. What's the average rate of change of $`f(x) = \frac{12}{x}`$ from 2 to 6?
5. What's the average rate of change of $`f(x) = \sqrt{x}`$ from 4 to 25?
6. What's the average rate of change of $`f(x) = x^2 - 4x`$ from 0 to 4?
7. A tank holds 300 liters at 8 o'clock and 180 liters at 11 o'clock. How many liters per hour does it change by, on average?
8. What's the difference quotient of $`f(x) = 3x + 7`$, simplified?
9. What's the difference quotient of $`f(x) = x^2 + 5x`$, simplified?
10. What's the difference quotient of $`f(x) = 2x^2`$, simplified?

:::solution Answers
1. $`8`$, from $`\frac{36 - 4}{4}`$.
2. $`4`$, from $`\frac{8 - 0}{2}`$.
3. $`5`$. It's a line, so it's the slope everywhere.
4. $`-1`$, from $`\frac{2 - 6}{4}`$.
5. $`\frac{1}{7}`$, from $`\frac{5 - 2}{21}`$.
6. $`0`$. It's 0 at both places.
7. $`-40`$ liters per hour, from $`\frac{180 - 300}{3}`$.
8. $`3`$. The slope of a line doesn't depend on the place.
9. $`2x + h + 5`$
10. $`4x + 2h`$, from $`\frac{4xh + 2h^2}{h}`$.
:::

## Self-check

> [!CHECK]
> - What does the average rate of change have to do with a slope?
> - What can happen in between when the average rate is 0?
> - Why does the $`h`$ below the line cancel?

## Checkpoint

One machine is good. What if the result goes straight into a second one? [AT9](/tracks/algebra-2/at09-one-after-another).

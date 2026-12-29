---
title: "NM51: At the edge"
group: "Unit 4: Slopes and areas from numbers"
summary: If there's nobody on one side, ask two neighbors on the other side.
---
## What you'll learn

- how to find a good slope at the end of a table
- how to fill a whole table with slopes
- what to do if the steps aren't even

## How fast is it now?

A rocket was at 0, 2, 5 and 9 km after 0, 1, 2 and 3 minutes. How fast is it **now**, at 3 minutes? You can't look ahead.

The simple way is one step back: $`9 - 5 = 4`$ km per minute. But the rocket is getting faster, and 4 is the speed in the middle of the last minute, at 2.5. Now it must be more.

How much more? The step before had $`5 - 2 = 3`$. So the speed grows by 1 in each minute. From 2.5 to 3, that's another half: **4.5 km per minute**.

```graph
alt: Four measurements of a rocket's height: 0, 2, 5 and 9 at the times 0 to 3. The dashed line joins the last two points. The solid line at the last point is steeper and follows the curve.
title: The slope at the last point
x: -0.3..3.9
y: -1..13
xstep: 1
ystep: 3
y = x^2/2 + 3/2*x for x in 0..3.6
dashed segment (2, 5) (3.7, 11.8)
segment (2.3, 5.85) (3.7, 12.15)
point (0, 0)
point (1, 2)
point (2, 5)
point (3, 9)
```

## The formula

That's what a stencil with the places −2, −1, 0 does:

```math
f'(x) \approx \frac{3f(x) - 4f(x - h) + f(x - 2h)}{2h}
```

With the rocket: $`\frac{27 - 20 + 2}{2} = 4.5`$. At the other end of a table, you look ahead, and all signs turn around:

```math
f'(x) \approx \frac{-3f(x) + 4f(x + h) - f(x + 2h)}{2h}
```

Both have the order 2, just like the formula with both sides. For $`\sin x`$ at 1 with the step 0.1, the error is 0.0016 if you look ahead and 0.002 if you look back. That's not quite as good as 0.0009, but much better than 0.0429 with one single neighbor.

## A whole table

Take the formula with both sides everywhere, and the formulas for the edge at the two ends:

| Minute | Height | Speed | From |
|---|---|---|---|
| 0 | $`0`$ | $`1.5`$ | the edge |
| 1 | $`2`$ | $`2.5`$ | both sides |
| 2 | $`5`$ | $`3.5`$ | both sides |
| 3 | $`9`$ | $`4.5`$ | the edge |

## If the steps aren't even

Real tables have gaps. Somebody measured at 0, 1 and 3 minutes and got 0, 2 and 9. The slopes of the two pieces are 2 and 3.5. At 1, what's the slope?

The short piece is closer to the point, so it should count more. The first piece is 1 long, the second one 2. So the slope of the **first** piece gets the weight $`\frac{2}{3}`$, and the second one gets $`\frac{1}{3}`$:

```math
\frac{2}{3} \cdot 2 + \frac{1}{3} \cdot 3.5 = 2.5
```

That's again the slope of the parabola through the three points. The simple formula $`\frac{9 - 0}{3} = 3`$ would've been wrong here.

> [!PITFALL]
> The formula with both sides wants **even** steps. With uneven ones, it's no better than a formula with one side.

> [!TIP]
> `tableslope([0, 0], [1, 2], [2, 5], [3, 9])` ([try it](/math#tableslope%28%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%205%5D%2C%20%5B3%2C%209%5D%29)) finds the slope at each point, also if the steps aren't even.

## Practice

A plant has 4, 5, 7 and 10 cm on the days 0, 1, 2 and 3.

1. How fast does it grow on day 1, in cm per day?
2. How fast on day 2?
3. How fast on day 3?
4. How fast on day 0?
5. $`f(x) = x^2`$ at 3 with $`h = 1`$. What does the formula for the edge that looks back say?
6. Points are at 0, 1 and 4 with the values 0, 1 and 10. What's the slope of the first piece?
7. And of the second piece?
8. What's the slope at 1? Write a decimal.
9. How many neighbors do you need for the order 2 at the edge?

:::solution Answers
1. $`1.5`$. $`\frac{7 - 4}{2}`$
2. $`2.5`$. $`\frac{10 - 5}{2}`$
3. $`3.5`$. $`\frac{30 - 28 + 5}{2}`$
4. $`0.5`$. $`\frac{-12 + 20 - 7}{2}`$
5. $`6`$. $`\frac{27 - 16 + 1}{2}`$
6. $`1`$.
7. $`3`$. $`\frac{9}{3}`$
8. $`1.5`$. $`\frac{3}{4} \cdot 1 + \frac{1}{4} \cdot 3`$
9. $`2`$. Both are on the same side.
:::

## Self-check

> [!CHECK]
> - To which time does the slope of one step back really belong?
> - Which piece counts more if the steps aren't even?
> - Why is the formula at the edge a bit worse than both sides?

## Checkpoint

So far, all values were exact. But real measurements shake a little. For a value, that's harmless. For a slope, it can be a disaster. [NM52](/tracks/numerical-methods/nm52-noise-eats-slopes).

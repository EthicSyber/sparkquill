---
title: "NM57: Halve, mix, repeat"
group: "Unit 4: Slopes and areas from numbers"
summary: Romberg's table turns poor trapezoids into many good digits.
---
## What you'll learn

- how to build Romberg's table
- how to save half of the work in each line
- when the table doesn't help

## The first column

Take $`\frac{1}{x}`$ from 1 to 2 again, and work out the trapezoids with 1, 2 and 4 strips. Each time, only the new middles have to be found. The trapezoids are the mean of the old trapezoids and the old middles, as in [NM55](/tracks/numerical-methods/nm55-middle-or-edges).

| Strips | Trapezoids | Mix 1 | Mix 2 |
|---|---|---|---|
| 1 | $`0.75`$ | | |
| 2 | $`0.708333`$ | $`0.694444`$ | |
| 4 | $`0.697024`$ | $`0.693254`$ | $`0.693175`$ |

## The next columns

The trapezoids have the order 2, so half a step leaves a quarter of the error. That's Richardson's mix from [NM53](/tracks/numerical-methods/nm53-two-poor-guesses) with 4 and 3:

```math
\frac{4 \cdot 0.708333 - 0.75}{3} \approx 0.694444
```

This is Simpson's rule once more. What's left has the order 4. So in the next column, you mix with 16 and 15:

```math
\frac{16 \cdot 0.693254 - 0.694444}{15} \approx 0.693175
```

After that, it's 64 and 63, then 256 and 255. Each column wins **two** orders.

The true area is $`\ln 2 \approx 0.693147`$. With 5 heights, the plain trapezoids are off by 0.0039, and the last corner of the table is off by 0.00003. **You haven't looked at the function even once more.** All the rest is adding and dividing.

This is **Romberg's method**. Werner Romberg published it in 1955.

## When do you stop?

Add a line to the table, and look at the last corner. If it hardly changes, you're done. For the area of $`\sin x`$ from 0 to π, which is 2:

| Strips | Trapezoids | Last corner |
|---|---|---|
| 1 | $`0`$ | $`0`$ |
| 2 | $`1.570796`$ | $`2.094395`$ |
| 4 | $`1.896119`$ | $`1.998571`$ |
| 8 | $`1.974232`$ | $`2.0000055`$ |
| 16 | $`1.993570`$ | $`1.9999999946`$ |

The trapezoids crawl, and the last corner runs.

## When it doesn't help

The trick needs an error that shrinks by 4, then by 16, then by 64. That's only true for **smooth** functions. $`\sqrt{x}`$ from 0 to 1 starts straight up, and it has no slope at 0. With 16 strips, the trapezoids are off by 0.0031, and the last corner is still off by 0.0011. All that mixing was almost for nothing.

You can see this in the table itself. Compare the changes in the first column: do they shrink to a quarter? For $`\sqrt{x}`$, it's more like a third. Then stop mixing, and do something about the bad place. [NM59](/tracks/numerical-methods/nm59-work-where-its-hard) and [NM60](/tracks/numerical-methods/nm60-endless-ranges-and-walls) show you how.

> [!PITFALL]
> Always mix two neighbors in the **same** column, and count the better one more. The number at the bottom of the two gets the large weight.

> [!TIP]
> `romberg(1/x, 1, 2, 3)` ([try it](/math#romberg%281%2Fx%2C%201%2C%202%2C%203%29)) builds the table. The last number says how often you halve the step.

## Practice

Build the table for $`x^4`$ from 0 to 1. The true area is 0.2.

1. What do the trapezoids with 1 strip say?
2. And with 2 strips? Write a decimal.
3. What's the first number of mix 1? Write a fraction.
4. The trapezoids with 4 strips give $`\frac{113}{512}`$. What's the second number of mix 1? Write a fraction.
5. What's the number of mix 2?
6. How many heights did you need for the whole table?
7. How many new heights does the line with 8 strips need?
8. Two numbers in the column for mix 2 are 3.02 and 3.0002. By which number do you multiply the better one?
9. The first column is 5, 4.2 and 3.8. By which factor do the changes shrink?

:::solution Answers
1. $`0.5`$. $`\frac{0 + 1}{2}`$
2. $`0.28125`$. The mean of 0.5 and $`\frac{1}{16}`$
3. $`\frac{5}{24}`$. $`\frac{1.125 - 0.5}{3}`$
4. $`\frac{77}{384}`$. That's about 0.2005.
5. $`0.2`$. It's exactly right.
6. $`5`$. 4 strips have 5 edges.
7. $`4`$. Only the middles of the 4 strips
8. $`64`$. And then you divide by 63.
9. $`2`$. From 0.8 to 0.4. So it isn't smooth, and mixing with 4 and 3 is wrong here.
:::

## Self-check

> [!CHECK]
> - Which rule is hidden in the column for mix 1?
> - Why does each line cost only half of the work?
> - How do you see from the table that something's wrong?

## Checkpoint

All rules so far take their heights at even steps. But you learned in [NM38](/tracks/numerical-methods/nm38-crowd-the-edges) that even steps aren't always the best. What if you may choose the places freely? Then two looks can be better than three. [NM58](/tracks/numerical-methods/nm58-choose-your-places).

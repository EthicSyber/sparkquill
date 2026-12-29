---
title: "NM54: Areas from a table"
group: "Unit 4: Slopes and areas from numbers"
summary: A few measurements are enough to find out how much came together.
---
## What you'll learn

- how to find an area from a table with uneven steps
- what an area means in real life
- how to see whether the result is too large or too small

## How much water came out?

You open a tap, turn it up and close it again. A meter shows the flow in liters per minute:

| Minute | 0 | 2 | 3 | 6 | 8 |
|---|---|---|---|---|---|
| Flow | 0 | 3 | 5 | 5 | 0 |

How much water came out? If the flow is always the same, it's flow times time. That's the area of a rectangle. If it changes, it's still the area below the curve, as in [CA33](/tracks/calculus/ca33-thin-rectangles). But you don't have a curve. You only have five points.

Join them with lines, as in [NM40](/tracks/numerical-methods/nm40-dot-to-dot). Each piece is a trapezoid: **width times the mean of the two heights**.

```graph
alt: Water flow in liters per minute at the minutes 0, 2, 3, 6 and 8: 0, 3, 5, 5 and 0. The points are joined by lines, and vertical dashed lines cut the area below into four pieces.
title: Four pieces, one of them a rectangle
x: -0.6..8.9
y: -0.7..6.2
xstep: 1
ystep: 1
polygon (0, 0) (2, 3) (3, 5) (6, 5) (8, 0)
dashed segment (2, 0) (2, 3)
dashed segment (3, 0) (3, 5)
dashed segment (6, 0) (6, 5)
point (0, 0)
point (2, 3)
point (3, 5)
point (6, 5)
point (8, 0)
text (1.4, 0.9) "3"
text (2.5, 1.9) "4"
text (4.5, 2.4) "15"
text (6.7, 1.4) "5"
```

| From | Width | Mean height | Area |
|---|---|---|---|
| 0 to 2 | $`2`$ | $`1.5`$ | $`3`$ |
| 2 to 3 | $`1`$ | $`4`$ | $`4`$ |
| 3 to 6 | $`3`$ | $`5`$ | $`15`$ |
| 6 to 8 | $`2`$ | $`2.5`$ | $`5`$ |

That's 27 liters. The unit comes from the two axes: liters per minute, times minutes.

## With even steps

If all steps have the width $`h`$, every inner point belongs to two pieces, and the two ends belong to one:

```math
h \cdot \left(\frac{y_0}{2} + y_1 + y_2 + \dots + \frac{y_n}{2}\right)
```

That's the trapezoid rule from [CA50](/tracks/calculus/ca50-when-no-formula-helps). The heights 1, 4, 5 and 2 with the step 3 give $`3 \cdot (0.5 + 4 + 5 + 1) = 31.5`$.

## Too much or too little?

Between two points, the line cuts off the corner. Where the true curve bends **down**, like a hill, the line is below it, and the area is too small. Where it bends **up**, like a valley, the area is too large. Often you know how the thing behaves, and then you know on which side your error is.

## What areas tell you

| Height | Along | Area |
|---|---|---|
| Speed | Time | Distance |
| Power | Time | Energy |
| Flow | Time | Amount |
| Force | Distance | Work |
| Medicine in the blood | Time | How much the body got |

Doctors use exactly this rule for the last line. They take blood at uneven times, often at first and seldom later, and they add up trapezoids.

## Noise hardly matters

If each height is wrong by at most 0.1, the area over 8 minutes is wrong by at most 0.8. Usually, it's much less, because some errors go up and others go down. Compare this with [NM52](/tracks/numerical-methods/nm52-noise-eats-slopes): a slope makes noise larger, and an area makes it smaller.

> [!PITFALL]
> Don't take the mean of all heights and multiply it by the whole width. That's only right if the ends count half and the steps are even. Here it'd give $`\frac{13}{5} \cdot 8 = 20.8`$.

> [!TIP]
> `tablearea([0, 0], [2, 3], [3, 5], [6, 5], [8, 0])` ([try it](/math#tablearea%28%5B0%2C%200%5D%2C%20%5B2%2C%203%5D%2C%20%5B3%2C%205%5D%2C%20%5B6%2C%205%5D%2C%20%5B8%2C%200%5D%29)) adds up all the pieces.

## Practice

1. A piece goes from 2 to 5, and its heights are 4 and 6. What's its area?
2. The points are $`(0, 2)`$, $`(1, 4)`$ and $`(4, 6)`$. What's the area?
3. The heights 3, 5, 6, 4 and 2 have the step 1. What's the area?
4. And what's it with the step 0.5?
5. A bike has the speeds 0, 4 and 6 m/s after 0, 10 and 30 seconds. How far has it gone, in meters?
6. A lamp uses 60 watts for 2 hours and then falls evenly to 0 within 1 hour. How much energy is that, in watt-hours?
7. The true curve bends down everywhere. Is the area from the trapezoids too large or too small?
8. Each height is wrong by at most 0.2, and the range is 5 long. By how much can the area be wrong at most?
9. The flow is 4 at the start and 10 at the end of 3 minutes. How many liters is that, if it grows evenly?

:::solution Answers
1. $`15`$. $`3 \cdot 5`$
2. $`18`$. $`3 + 15`$
3. $`17.5`$. $`1.5 + 5 + 6 + 4 + 1`$
4. $`8.75`$. Half as wide
5. $`120`$. $`20 + 100`$
6. $`150`$. $`120 + 30`$
7. Too small. The lines run below the curve.
8. $`1`$. $`5 \cdot 0.2`$
9. $`21`$. $`3 \cdot 7`$
:::

## Self-check

> [!CHECK]
> - Why does a line between two points give a trapezoid?
> - What's the unit of an area below a curve?
> - Why does noise hurt an area so little?

## Checkpoint

A table gives you the heights at its points. But if you have a function, you can choose where to look. Is it better to look at the edges of a strip, or in its middle? [NM55](/tracks/numerical-methods/nm55-middle-or-edges).

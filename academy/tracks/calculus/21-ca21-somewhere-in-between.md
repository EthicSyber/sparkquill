---
title: "CA21: Somewhere in between"
group: "Unit 2: What derivatives are good for"
summary: At some moment you drive exactly as fast as your average. That small fact holds all of calculus together.
---
## What you'll learn

- the mean value theorem
- how to find the place it promises
- what follows from it

## The speed camera

A road is 150 km long, and the limit is 110 km/h. A car enters at 12:00 and leaves at 13:15. Nobody saw it drive too fast. Still, the ticket is right: 150 km in 1.25 hours is an average of 120 km/h. If the car had always been slower than 120, it couldn't have come that far. So **at some moment, it went exactly 120**.

## The theorem

> **A curve without breaks or corners from $`a`$ to $`b`$ has a place $`c`$ in between where its slope is the average slope.**

```math
f'(c) = \frac{f(b) - f(a)}{b - a}
```

That's the **mean value theorem**. In a picture: somewhere between the two ends, the tangent is parallel to the line from end to end. Move the point until it is:

```graph
alt: The curve y = x squared over 2 with a dashed line from (-1, 0.5) to (3, 4.5), which has the slope 1. A slider moves a point with its tangent from -1 to 3. At c = 1 the tangent is parallel to the dashed line.
title: Find the parallel tangent
x: -4..5
y: -2..6
xstep: 1
ystep: 1
slider c = 2.4 (-1..3 step 0.1)
y = x^2/2
dashed segment (-1, 0.5) (3, 4.5)
point (-1, 0.5)
point (3, 4.5)
point (c, c^2/2)
segment (c - 1.5, c^2/2 - 1.5c) (c + 1.5, c^2/2 + 1.5c)
show "slope of the tangent" = c
show "slope from end to end" = 1
```

Why must there be such a place? Slide the line from end to end upward or downward, without turning it. At the last moment before it leaves the curve, it just touches. There it's a tangent.

If both ends have the same height, the average slope is 0. Then there's a level place in between. That special case has its own name, **Rolle's theorem**.

## Find the place

*Where does $`f(x) = x^3`$ have its average slope from 0 to 2?*

```math
\frac{f(2) - f(0)}{2 - 0} = \frac{8 - 0}{2} = 4 \qquad 3c^2 = 4 \qquad c = \frac{2}{\sqrt{3}} \approx 1.15
```

The equation has a second solution, $`-\frac{2}{\sqrt{3}}`$. It isn't between 0 and 2, so it doesn't count.

## What it's good for

You rarely need the place $`c`$ itself. What matters is that there is one.

- **A slope above 0 means the curve climbs.** If the curve were lower at some later place, the average slope in between would be below 0. Then the slope would be below 0 somewhere, too.
- **A slope of 0 everywhere means a constant.** Nothing can change without a slope.
- **Two functions with the same derivative differ only by a number.** Their difference has the slope 0 everywhere. Remember this one. In the next unit, it's where the $`+ C`$ comes from.
- **A limit for the slope is a limit for the change.** If a car never goes faster than 100, it can't get further than 300 km in 3 hours.

> [!PITFALL]
> A single corner is enough to break the promise. $`f(x) = |x|`$ has the average slope $`\frac{1}{3}`$ from $`-1`$ to $`2`$, but its slope is only ever $`-1`$ or $`1`$.

> [!TIP]
> [`meanvalue(x^3, 0, 2)`](/math#meanvalue%28x%5E3%2C%200%2C%202%29) finds the place.

## Practice

Find the place $`c`$ from the theorem in problems 1 to 5.

1. $`f(x) = x^2`$ from 0 to 6
2. $`f(x) = x^3`$ from 0 to 3
3. $`f(x) = \sqrt{x}`$ from 0 to 4
4. $`f(x) = \dfrac{1}{x}`$ from 1 to 4
5. $`f(x) = \ln x`$ from 1 to $`e`$
6. A smooth curve has $`f(2) = f(9)`$. What must there be in between?
7. $`f(0) = 4`$, and the slope is never above 3. How large can $`f(5)`$ be at most?
8. You drive 45 km in half an hour. Which speed did you have at some moment for sure, in km/h?

:::solution Answers
1. $`3`$. For a parabola, it's always the middle.
2. $`\sqrt{3}`$
3. $`1`$
4. $`2`$
5. $`e - 1`$
6. A level place.
7. $`19`$, because $`4 + 3 \cdot 5 = 19`$.
8. $`90`$
:::

## Self-check

> [!CHECK]
> - What does the theorem say about a drive in a car?
> - Why aren't corners allowed?
> - What do two functions with the same derivative have in common?

## Checkpoint

Enough theory. Let's find the best of something: [CA22](/tracks/calculus/ca22-the-best-you-can-do).

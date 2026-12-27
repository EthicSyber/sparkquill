---
title: "CA33: Thin rectangles"
group: "Unit 3: Integrals"
summary: The area under a curve, squeezed between two sums.
---
## What you'll learn

- how to find an area with a curved edge
- why it doesn't matter where you measure the heights
- how to find the exact area with a limit

## An area that isn't made of triangles

Shapes with straight edges can be cut into triangles. An area under a curve can't. But you can cover it with rectangles, and rectangles are easy. In [PC52](/tracks/precalculus/pc52-area-under-a-curve) you did that for the first time. Here's the area under $`y = x^2`$ from 0 to 3, with six rectangles, each $`0.5`$ wide:

```graph
alt: The parabola y = x squared from 0 to 3 with six rectangles that are 0.5 wide. Each is as high as the curve at its right end, so a piece of each one sticks out above the curve.
title: Six rectangles, each as high as the curve at its right end
x: 0..3.5
y: -1..10
xstep: 0.5
ystep: 1
y = x^2 for 0..3.1
polygon (0, 0) (0.5, 0) (0.5, 0.25) (0, 0.25)
polygon (0.5, 0) (1, 0) (1, 1) (0.5, 1)
polygon (1, 0) (1.5, 0) (1.5, 2.25) (1, 2.25)
polygon (1.5, 0) (2, 0) (2, 4) (1.5, 4)
polygon (2, 0) (2.5, 0) (2.5, 6.25) (2, 6.25)
polygon (2.5, 0) (3, 0) (3, 9) (2.5, 9)
```

Take the height at the right end of each strip:

```math
0.5 \cdot (0.25 + 1 + 2.25 + 4 + 6.25 + 9) = 11.375
```

That's too much, because each rectangle sticks out at the top. With the heights at the **left** ends you get $`0.5 \cdot (0 + 0.25 + 1 + 2.25 + 4 + 6.25) = 6.875`$, which is too little. The true area is somewhere in between.

## Squeeze

The two sums differ by $`11.375 - 6.875 = 4.5`$. That's exactly the last rectangle, 9 high and 0.5 wide. All the others appear in both sums. So with thinner strips the gap closes:

| Strips | Left ends | Right ends | Gap |
|---|---|---|---|
| 6 | $`6.875`$ | $`11.375`$ | $`4.5`$ |
| 30 | $`8.555`$ | $`9.455`$ | $`0.9`$ |
| 300 | $`8.955`$ | $`9.045`$ | $`0.09`$ |

Both sums run toward the same number, and it looks like 9.

## Exactly

With $`n`$ strips, each is $`\frac{3}{n}`$ wide. The right end of strip number $`k`$ is $`\frac{3k}{n}`$, and the height there is $`\frac{9k^2}{n^2}`$. Add up all strips. The sum of the squares is a formula you know from [AT55](/tracks/algebra-2/at55-first-plus-last):

```math
\sum_{k=1}^{n} \frac{3}{n} \cdot \frac{9k^2}{n^2} = \frac{27}{n^3} \cdot \frac{n(n+1)(2n+1)}{6} = \frac{9(n+1)(2n+1)}{2n^2}
```

For large $`n`$, the top is about $`18n^2`$ and the bottom is $`2n^2`$. The limit is **9**. No matter whether you take the left ends, the right ends or the middles, you get the same limit, because the gap goes to 0.

A sum like this is called a **Riemann sum**. It works for everything that adds up out of small pieces, not only for areas.

> [!NOTE]
> The heights in the **middle** of each strip are usually much closer than those at the ends. Six strips give $`8.9375`$.

> [!TIP]
> [`rectangles(x^2, 0, 3, 6)`](/math#rectangles%28x%5E2%2C%200%2C%203%2C%206%29) adds up the rectangles. With [`rectangles(x^2, 0, 3, n)`](/math#rectangles%28x%5E2%2C%200%2C%203%2C%20n%29) you get the formula for any number of strips. Write `left`, `middle` or `right` at the end to choose the heights.

## Practice

1. $`y = x`$ from 0 to 4, four strips, right ends. What's the sum?
2. The same with left ends?
3. What's the true area in problem 1? It's a triangle.
4. $`y = x^2`$ from 0 to 2, four strips, right ends. What's the sum?
5. How wide is each strip if you cut 2 to 10 into 40 strips?
6. A curve climbs from 0 to 5. Do the right ends give too much or too little?
7. A curve climbs from the height 2 to the height 10, and the strips are $`0.01`$ wide. How far are the left sum and the right sum apart?
8. With $`n`$ strips, a sum is $`\dfrac{4(n + 1)}{n}`$. What's the area?

:::solution Answers
1. $`10`$, because $`1 + 2 + 3 + 4 = 10`$.
2. $`6`$, because $`0 + 1 + 2 + 3 = 6`$.
3. $`8`$
4. $`3.75`$, because $`0.5 \cdot (0.25 + 1 + 2.25 + 4) = 3.75`$.
5. $`0.2`$
6. Too much.
7. $`0.08`$, because $`(10 - 2) \cdot 0.01 = 0.08`$.
8. $`4`$
:::

## Self-check

> [!CHECK]
> - Why are the left sum and the right sum on different sides of the area?
> - What happens to the gap when the strips get thinner?
> - What is a Riemann sum?

## Checkpoint

This limit needs a shorter way to write it: [CA34](/tracks/calculus/ca34-the-long-s).

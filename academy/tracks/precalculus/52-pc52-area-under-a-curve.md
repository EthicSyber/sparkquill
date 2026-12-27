---
title: "PC52: Area under a curve"
group: "Unit 4: Limits and rates of change"
summary: Cover it with rectangles, take more and more of them, and let the limit do the rest.
---
## What you'll learn

- how to trap an area between two sums
- how to find it exactly with a limit
- why the area under a speed is a distance

## An area without corners

*How large is the area under $`y = x^2`$ from 0 to 1?* No formula from geometry fits. But you can cover it with rectangles. Cut the stretch into 5 strips, and let each rectangle be as high as the curve at its **right** end:

```graph
alt: The parabola y = x² from 0 to 1, with five rectangles of the width 0.2. Each one is as high as the curve at its right end, so a small piece of each sticks out above the curve.
title: Five rectangles, a bit too much
x: 0..1.1
y: -0.12..1.1
xstep: 0.2
ystep: 0.2
y = x^2 for 0..1.05
polygon (0, 0) (0.2, 0) (0.2, 0.04) (0, 0.04)
polygon (0.2, 0) (0.4, 0) (0.4, 0.16) (0.2, 0.16)
polygon (0.4, 0) (0.6, 0) (0.6, 0.36) (0.4, 0.36)
polygon (0.6, 0) (0.8, 0) (0.8, 0.64) (0.6, 0.64)
polygon (0.8, 0) (1, 0) (1, 1) (0.8, 1)
```

```math
0.2 \cdot (0.04 + 0.16 + 0.36 + 0.64 + 1) = 0.44
```

That's too much. With the heights at the **left** ends, you get $`0.2 \cdot (0 + 0.04 + 0.16 + 0.36 + 0.64) = 0.24`$, and that's too little. So the area is somewhere between 0.24 and 0.44.

## More and more

Take more strips, and the two sums close in on each other:

| Strips | Left | Right |
|---|---|---|
| 5 | 0.24 | 0.44 |
| 10 | 0.285 | 0.385 |
| 100 | 0.32835 | 0.33835 |
| 1000 | 0.3328335 | 0.3338335 |

It looks like $`\frac{1}{3}`$. Now prove it.

## n rectangles

Each strip is $`\frac{1}{n}`$ wide. The right end of number $`k`$ is $`\frac{k}{n}`$, and the height there is $`\frac{k^2}{n^2}`$. Add them all up:

```math
\sum_{k=1}^{n} \frac{1}{n} \cdot \frac{k^2}{n^2} = \frac{1}{n^3} \sum_{k=1}^{n} k^2
```

You know the sum of the squares ([AT55](/tracks/algebra-2/at55-first-plus-last)): it's $`\frac{n(n + 1)(2n + 1)}{6}`$. So all the rectangles together have the area

```math
\frac{n(n + 1)(2n + 1)}{6n^3} = \frac{2n^2 + 3n + 1}{6n^2}
```

Far out, that goes to $`\frac{2}{6} = \frac{1}{3}`$. The left sums go there, too, so the area is squeezed:

> **The area under $`y = x^2`$ from 0 to 1 is exactly $`\frac{1}{3}`$.** An area under a curve is the limit of the sums of its rectangles.

Archimedes found this more than 2200 years ago, with triangles in place of rectangles.

> [!TIP]
> [`rectangles(x^2, 0, 1, 5)`](/math#rectangles%28x%5E2%2C%200%2C%201%2C%205%29) adds up 5 rectangles. Write `n` in place of the 5, and you get the formula and the limit. With `left` or `middle` at the end, the heights are taken there.

## Speed and distance

You drive at 20 meters per second for 10 seconds. That's 200 meters, and on a graph of the speed, it's the area of a rectangle: 10 wide, 20 high.

If the speed changes, cut the time into short pieces. In each one, the speed is nearly constant, so the distance is nearly a rectangle. Make the pieces shorter and shorter, and:

> **The area under the speed is the distance.**

*A stone falls with the speed $`v(t) = 10t`$. How far does it get in 3 seconds?* The area is a triangle: $`\frac{1}{2} \cdot 3 \cdot 30 = 45`$ meters. And $`5t^2`$ at 3 is 45, too.

Look at what just happened. In [PC49](/tracks/precalculus/pc49-how-fast-right-now), you went from the distance $`5t^2`$ to the speed $`10t`$ with a slope. Now you went from the speed back to the distance with an area. **Slopes and areas undo each other.** That's the great discovery at the heart of calculus.

## Practice

1. How wide is each strip if you cut the stretch from 2 to 8 into 12 of them?
2. $`y = x^2`$ from 0 to 3, three rectangles, heights at the right ends. What's their area?
3. The same with the heights at the left ends?
4. $`y = 2x`$ from 0 to 4, four rectangles, heights at the right ends. What's their area?
5. What's the exact area in problem 4?
6. The sum of $`n`$ rectangles is $`\frac{8n^2 + 6n + 1}{3n^2}`$. What's the exact area?
7. A car's speed is $`v(t) = 4t`$ meters per second. How far does it get in the first 5 seconds?
8. The area under $`y = x^2`$ from 0 to 1 is $`\frac{1}{3}`$. What's the area under $`y = 6x^2`$ there?

:::solution Answers
1. $`0.5`$
2. $`14`$
3. $`5`$
4. $`20`$
5. $`16`$, a triangle.
6. $`\dfrac{8}{3}`$
7. $`50`$ meters
8. $`2`$, because everything is 6 times as high.
:::

## Self-check

> [!CHECK]
> - Why is the right sum too much here, and the left sum too little?
> - What does the limit do to the number of rectangles?
> - What's the area under a speed?

## Checkpoint

That was the last new idea. One look back, and then you're ready: [PC53](/tracks/precalculus/pc53-the-whole-of-precalculus).

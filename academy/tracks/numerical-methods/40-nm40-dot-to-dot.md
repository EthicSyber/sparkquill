---
title: "NM40: Dot to dot"
group: "Unit 3: Curves through points"
summary: Many short lines are humble, but they never swing.
---
## What you'll learn

- how to put a curve together from short lines
- how fast it gets better with more points
- how a program finds the right piece

## Back to the simplest curve

Children know it: connect the dots. Take a straight line from each point to the next one. The result is a function in pieces, as in [AT4](/tracks/algebra-2/at04-in-pieces):

```graph
alt: The hill y = 1/(1 + 25 x squared), dashed, and eleven points on it at even places from -1 to 1, joined by straight lines. The lines stay close to the curve everywhere. Only near the top, a gap can be seen.
title: Short lines don't swing
x: -1.1..1.1
y: -0.2..1.2
xstep: 0.5
ystep: 0.5
dashed curve (t, 1/(1 + 25t^2)) for t in -1..1
segment (-1, 0.0385) (-0.8, 0.0588)
segment (-0.8, 0.0588) (-0.6, 0.1)
segment (-0.6, 0.1) (-0.4, 0.2)
segment (-0.4, 0.2) (-0.2, 0.5)
segment (-0.2, 0.5) (0, 1)
segment (0, 1) (0.2, 0.5)
segment (0.2, 0.5) (0.4, 0.2)
segment (0.4, 0.2) (0.6, 0.1)
segment (0.6, 0.1) (0.8, 0.0588)
segment (0.8, 0.0588) (1, 0.0385)
point (-1, 0.0385)
point (-0.8, 0.0588)
point (-0.6, 0.1)
point (-0.4, 0.2)
point (-0.2, 0.5)
point (0, 1)
point (0.2, 0.5)
point (0.4, 0.2)
point (0.6, 0.1)
point (0.8, 0.0588)
point (1, 0.0385)
```

That's Runge's hill from [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble) with the same 11 points that made the polynomial go wild. The largest error was 1.92. Now it's 0.067. Each line only cares about its own two points. What happens far away doesn't touch it, so there's nothing that could swing up.

## Twice the points, a quarter of the error

You know the limit for each piece from [NM36](/tracks/numerical-methods/nm36-how-far-off-in-between). With the step $`h`$, the error is at most $`\frac{h^2}{8} \cdot M`$. Here it is for the sine from 0 to 3:

| Step | Largest error | Limit |
|---|---|---|
| 1 | $`0.1221`$ | $`0.125`$ |
| 0.5 | $`0.0306`$ | $`0.03125`$ |
| 0.25 | $`0.00779`$ | $`0.00781`$ |
| 0.125 | $`0.00195`$ | $`0.00195`$ |

Halve the step, and the error is a quarter. In the words of [NM14](/tracks/numerical-methods/nm14-fewer-steps): the order is 2. There's no bad luck and no wild edge. More points **always** help.

The price: for one more digit, you need about 3 times as many points. For three more digits, it's 32 times as many.

## Find your piece

A program that knows 1,000 points gets the place 7.35. Which two points are its neighbors? Don't go through the list from the start. The places are in order, so look at the middle one: is it before or after 7.35? Then throw half of the list away. That's bisection from [NM17](/tracks/numerical-methods/nm17-cut-it-in-half), and 10 looks are enough for 1,000 points.

In Python, the module `bisect` does it:

```python
from bisect import bisect_right

def dots(xs, ys, x):
    k = min(max(bisect_right(xs, x), 1), len(xs) - 1)
    part = (x - xs[k - 1]) / (xs[k] - xs[k - 1])
    return ys[k - 1] + part * (ys[k] - ys[k - 1])
```

The `min` and the `max` make sure that there's a point on both sides.

## What's missing

The curve has corners. A car on this road would have to stop at each point and turn on the spot. For a table of numbers, nobody minds. For the outline of a letter, the path of a camera or a slope at the points, you want something smoother.

> [!TIP]
> `howclose(1/(1 + 25x^2), -1, 1, 11)` ([try it](/math#howclose%281%2F%281%20%2B%2025x%5E2%29%2C%20-1%2C%201%2C%2011%29)) shows how the broken line does against the others.

## Practice

Take the points $`(0, 1)`$, $`(2, 5)`$, $`(3, 2)`$ and $`(6, 8)`$, joined by lines.

1. How many pieces are there?
2. What's the value at 1?
3. What's the value at 2.5?
4. What's the value at 5?
5. What's the slope of the last piece?
6. With the step 0.1, the largest error is 0.04. About how large is it with the step 0.05?
7. You want an error that's 100 times smaller. How many times as many pieces do you need?
8. You have 500 points in order. How many looks at a middle point do you need at most to find the piece?
9. $`f(x) = x^2`$, and the step is 1. What's the largest error of the broken line?

:::solution Answers
1. $`3`$. One less than the number of points
2. $`3`$. Halfway from 1 to 5
3. $`3.5`$. Halfway from 5 to 2
4. $`6`$. $`\frac{2}{3}`$ of the way from 2 to 8
5. $`2`$. $`\frac{8 - 2}{6 - 3}`$
6. $`0.01`$. A quarter
7. $`10`$. $`10^2 = 100`$
8. $`9`$. $`2^9 = 512`$
9. $`0.25`$. $`\frac{1}{8} \cdot 2`$, because the second derivative is 2.
:::

## Self-check

> [!CHECK]
> - Why can't a broken line swing up at the edges?
> - What happens to the error if you halve the step?
> - What's wrong with the corners?

## Checkpoint

Short pieces are the right idea. Now they have to become round, so that they meet without corners. For that, each piece has to know more than its two points. It has to know the slope there, too. [NM41](/tracks/numerical-methods/nm41-slopes-count-too).

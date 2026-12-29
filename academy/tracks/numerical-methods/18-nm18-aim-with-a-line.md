---
title: "NM18: Aim with a line"
group: "Unit 2: Solving equations step by step"
summary: Don't cut in the middle. Cut where a straight line would meet the axis.
---
## What you'll learn

- how to use the size of the values, not only their signs
- how to find the place where a line meets the axis
- why a clever method can be slower than a simple one

## A better place to cut

Suppose $`f(0) = -1`$ and $`f(1) = 100`$. Would you look for the zero in the middle? It's probably close to 0, because there, the function is nearly 0 already.

So draw a straight line from one end of the curve to the other, and cut where that line meets the axis:

```graph
alt: The curve y = x cubed plus x minus 1 from 0 to 1, with a straight line from its left end (0, -1) to its right end (1, 1). The line meets the axis at 0.5. A second line from (0.5, -0.375) to (1, 1) meets it at 0.636.
title: A line shows where to cut
x: -0.2..1.2
y: -1.3..1.3
xstep: 0.5
ystep: 0.5
y = x^3 + x - 1 for x in 0..1
segment (0, -1) (1, 1)
dashed line (0.5, -0.375) (1, 1)
point (0, -1)
point (1, 1)
point (0.5, 0)
point (0.6364, 0)
```

This is called **false position**. The line isn't the curve, so the place is false. But it's a good guess.

## Where does the line meet the axis?

The line goes from $`(a, f(a))`$ to $`(b, f(b))`$. It meets the axis at

```math
c = \frac{a \cdot f(b) - b \cdot f(a)}{f(b) - f(a)}
```

You can remember it like this: each end is weighted with the value at the **other** end. If $`f(a)`$ is small, then $`a`$ gets the large weight, and $`c`$ is close to $`a`$.

Try it with $`f(x) = x^3 + x - 1`$ from 0 to 1. The first cut is at

```math
\frac{0 \cdot 1 - 1 \cdot (-1)}{1 - (-1)} = \frac{1}{2}
```

$`f(0.5) = -0.375`$ is negative, so the zero is between 0.5 and 1. The next cut is at

```math
\frac{0.5 \cdot 1 - 1 \cdot (-0.375)}{1 - (-0.375)} = \frac{0.875}{1.375} \approx 0.6364
```

After five steps, you're at 0.68169, and the zero is at 0.68233. Bisection with five cuts only knows that it's between 0.65625 and 0.6875.

## When it's slow

Now take $`f(x) = x^{10} - 1`$ from 0 to 1.3. The zero is 1. But the curve is flat for a long time, and then it shoots up. The line starts at a height of only $`-1`$ and has to climb to nearly 13. So it meets the axis far on the left, again and again:

| Step | False position | Bisection |
|---|---|---|
| 1 | $`0.094`$ | $`0.65`$ |
| 2 | $`0.182`$ | $`0.975`$ |
| 3 | $`0.263`$ | $`1.138`$ |
| 4 | $`0.338`$ | $`1.056`$ |
| 5 | $`0.408`$ | $`1.016`$ |

The right end never moves. It stays at 1.3, and the left one crawls. Here, the simple method wins.

> **A method that's clever for most functions can be terrible for some. A safe one is never brilliant, but it's never terrible.**

> [!PITFALL]
> With false position, the bracket often doesn't get short. One end gets stuck. So don't use its length to decide when to stop.

> [!TIP]
> `falseposition(x^3 + x - 1, 0, 1, 5)` ([try it](/math#falseposition%28x%5E3%20%2B%20x%20-%201%2C%200%2C%201%2C%205%29)) shows each line and where it meets the axis.

## Practice

1. $`f(0) = -2`$ and $`f(1) = 2`$. Where does the line meet the axis?
2. $`f(0) = -1`$ and $`f(1) = 3`$. Where does the line meet the axis?
3. $`f(2) = -1`$ and $`f(4) = 4`$. Where does it meet the axis?
4. $`f(x) = x^2 - 2`$ on the bracket from 1 to 2. What's the first cut? Give a fraction.
5. What's $`f`$ there? Give a fraction.
6. Which end moves, the left or the right one?
7. $`f`$ is a straight line. How many steps does false position need?
8. $`f(a)`$ is tiny, and $`f(b)`$ is huge. Is the cut close to $`a`$ or close to $`b`$?
9. Which method has a bracket whose length you know in advance: bisection or false position?

:::solution Answers
1. $`0.5`$. Both ends are equally far from the axis.
2. $`0.25`$. $`\frac{0 \cdot 3 - 1 \cdot (-1)}{3 - (-1)} = \frac{1}{4}`$
3. $`2.4`$. $`\frac{2 \cdot 4 - 4 \cdot (-1)}{4 - (-1)} = \frac{12}{5}`$
4. $`\frac{4}{3}`$. $`\frac{1 \cdot 2 - 2 \cdot (-1)}{2 - (-1)} = \frac{4}{3}`$
5. $`-\frac{2}{9}`$. $`\frac{16}{9} - 2`$
6. The left one. The value is negative, as at 1.
7. $`1`$. Then the line is the function itself.
8. Close to $`a`$. The value there is nearly 0 already.
9. Bisection. Its bracket gets half as long each time.
:::

## Self-check

> [!CHECK]
> - Where does false position cut a bracket?
> - Why can one end get stuck?
> - What's good about both methods?

## Checkpoint

You keep a bracket, and the zero can't escape. If you're willing to give up that safety, you can get much, much faster. [NM19](/tracks/numerical-methods/nm19-twice-as-many-digits).

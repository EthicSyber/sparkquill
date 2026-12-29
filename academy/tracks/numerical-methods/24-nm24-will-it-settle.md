---
title: "NM24: Will it settle?"
group: "Unit 2: Solving equations step by step"
summary: The slope decides whether going round and round leads to the goal or away from it.
---
## What you'll learn

- when a fixed-point iteration settles
- how fast it is
- how to rewrite an equation that runs away

## What happens to a small error

Suppose the fixed point is $`p`$, and you're off by a small $`e`$. Put $`p + e`$ into $`g`$. Close to $`p`$, the curve is almost a line with the slope $`g'(p)`$, so

```math
g(p + e) \approx p + g'(p) \cdot e
```

The error has been multiplied by the slope. After the next step, it's multiplied by the slope again, and so on.

> **If the slope at the fixed point is between $`-1`$ and 1, the steps settle. If it's outside, they run away.**

Move the slope and look at the path:

```graph
alt: The line y = x, and a dashed line that crosses it at 0.5. A slider moves the slope m of the dashed line from -1.5 to 1.5. A path starts at 0.9 and goes to the curve and to the line in turn. If m is between -1 and 1, it ends near the crossing at 0.5.
title: Change the slope at the crossing
x: -0.5..1.5
y: -0.5..1.5
xstep: 0.5
ystep: 0.5
slider m = 0.6 (-1.5..1.5 step 0.1)
y = x for x in -0.5..1.5
dashed line (0, 0.5 - 0.5m) (1, 0.5 + 0.5m)
segment (0.9, 0.9) (0.9, 0.5 + 0.4m)
segment (0.9, 0.5 + 0.4m) (0.5 + 0.4m, 0.5 + 0.4m)
segment (0.5 + 0.4m, 0.5 + 0.4m) (0.5 + 0.4m, 0.5 + 0.4m^2)
segment (0.5 + 0.4m, 0.5 + 0.4m^2) (0.5 + 0.4m^2, 0.5 + 0.4m^2)
segment (0.5 + 0.4m^2, 0.5 + 0.4m^2) (0.5 + 0.4m^2, 0.5 + 0.4m^3)
segment (0.5 + 0.4m^2, 0.5 + 0.4m^3) (0.5 + 0.4m^3, 0.5 + 0.4m^3)
point (0.9, 0.9)
show "slope" = m
show "error after 3 steps" = 0.4m^3
```

- From 0 to 1, you walk down a staircase, always from the same side.
- From $`-1`$ to 0, you wind around the point like a web.
- Outside of that, each step takes you farther away.

For the cosine, the slope at 0.739 is $`-\sin(0.739) \approx -0.674`$. So about 67% of the error is left after each step. That's why it takes about 6 presses for each new digit. For $`x^2`$, the slope at 1 is 2, and nothing holds it there.

## Write it another way

Here's an equation: $`x^3 + x = 1`$. The solution is 0.6823. There are many ways to get $`x`$ alone on the left side:

| Rule | Slope at 0.6823 | From 0.7 |
|---|---|---|
| $`x = 1 - x^3`$ | $`-1.40`$ | runs away |
| $`x = \sqrt[3]{1 - x}`$ | $`-0.72`$ | settles slowly |
| $`x = \frac{1}{1 + x^2}`$ | $`-0.64`$ | settles a bit faster |

It's the same equation and the same solution. Only the way there differs.

> **If one rule runs away, write the equation in another way.** Its inverse function has the reciprocal slope: 2 becomes $`\frac{1}{2}`$.

## Take only half a step

There's another trick. The rule $`x = 1 - x^3`$ runs away because it jumps too far, from one side to the other. So go only half of the way, to the mean of the old and the new number:

```math
x = \frac{x + (1 - x^3)}{2}
```

The slope is now the mean of 1 and $`-1.40`$, and that's $`-0.20`$. From 0.7, you get 0.6785, 0.6831, 0.6822, 0.6824. A rule that ran away has become the fastest of them all. This is called **damping**.

What would be the best slope? That's 0. Then the error isn't just made smaller, it's squared. A rule with the slope 0 at the solution is exactly what Newton's method builds.

> [!PITFALL]
> The slope only speaks for the neighborhood of the fixed point. If you start far away, the steps may land somewhere else.

> [!TIP]
> `settles(cos(x), 0.739)` ([try it](/math#settles%28cos%28x%29%2C%200.739%29)) works out the slope and says what it means. Try `settles(1 - x^3, 0.6823)` ([try it](/math#settles%281%20-%20x%5E3%2C%200.6823%29)), too.

## Practice

Does it settle at the given fixed point?

1. $`g(x) = \frac{x}{3} + 2`$ at 3
2. $`g(x) = 4 - x`$ at 2
3. $`g(x) = x^2 - 2`$ at 2
4. $`g(x) = \sqrt{x + 2}`$ at 2

And now:

5. The slope is $`\frac{1}{2}`$, and the error is 0.08. How large is it after 3 steps?
6. The slope is $`-0.1`$. After how many steps do you have 5 more digits?
7. A rule has the slope 4 at its fixed point. What's the slope of the inverse function there?
8. A rule has the slope $`-1.6`$. You go only half of the way each time. What's the slope of the new rule?
9. What's the slope of $`g(x) = \frac{1}{2} (x + \frac{9}{x})`$ at 3?

:::solution Answers
1. Yes. The slope is $`\frac{1}{3}`$.
2. No. The slope is $`-1`$. From 2.1, you go to 1.9, back to 2.1, and so on.
3. No. The slope is $`2 \cdot 2 = 4`$.
4. Yes. The slope is $`\frac{1}{2 \sqrt{4}} = \frac{1}{4}`$.
5. $`0.01`$. $`0.08 \cdot 0.5^3`$
6. $`5`$. Each step leaves a tenth of the error.
7. $`\frac{1}{4}`$. It's the reciprocal.
8. $`-0.3`$. $`\frac{1 - 1.6}{2}`$
9. $`0`$. $`\frac{1}{2} (1 - \frac{9}{9})`$. That's Newton's method, so it squares the error.
:::

## Self-check

> [!CHECK]
> - What does the slope do to a small error?
> - What can you do if a rule runs away?
> - Why is a slope of 0 the best one?

## Checkpoint

If each step leaves the same part of the error, the steps follow a pattern. And if you know the pattern, why walk to the end? You could jump there. [NM25](/tracks/numerical-methods/nm25-jump-ahead).

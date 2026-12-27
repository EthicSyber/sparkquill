---
title: "AT27: Above or below zero"
group: "Unit 3: Polynomials, fractions and roots"
summary: A polynomial can only change its sign at a zero. So a few test numbers solve any inequality.
---
## What you'll learn

- how to solve $`x^2 - 2x - 8 < 0`$ and longer inequalities
- what a double zero changes

## Zeros are the only borders

A polynomial has no jumps. To get from above 0 to below 0, its graph has to cross the x-axis. So **between two neighboring zeros, the sign stays the same**, and one test number tells you which one it is.

*Solve $`x^2 - 2x - 8 < 0`$.*

1. **Find the zeros.** $`x^2 - 2x - 8 = (x + 2)(x - 4)`$, so they're -2 and 4.
2. **Test one number in each part.**

| Part | Test number | Value | Sign |
|---|---|---|---|
| $`x < -2`$ | -3 | 7 | + |
| $`-2 < x < 4`$ | 0 | -8 | − |
| $`x > 4`$ | 5 | 7 | + |

3. **Read off the answer.** Below 0 is only the part in the middle: $`-2 < x < 4`$.

```graph
alt: The parabola y = x^2 - 2x - 8. It lies below the x-axis between -2 and 4, and above it on both sides.
title: y = x^2 - 2x - 8
x: -5..7
y: -10..10
xstep: 1
ystep: 2
y = x^2 - 2x - 8
point (-2, 0)
point (4, 0)
```

> [!TIP]
> 0 is the easiest test number. For the other parts, look only at the signs of the factors. For $`x = 5`$, both $`x + 2`$ and $`x - 4`$ are positive, so the product is.

## First bring everything to one side

*Solve $`x^3 > x^2 + 6x`$.* You need a 0 on one side:

```math
x^3 - x^2 - 6x = x(x - 3)(x + 2)
```

The zeros are -2, 0 and 3. That makes four parts, and the signs are −, +, −, +. The answer is $`-2 < x < 0 \text{ or } x > 3`$.

> [!PITFALL]
> Don't divide by $`x`$. You don't know whether it's positive, so you don't know whether the sign turns around. And from $`x^2 < 9`$ doesn't follow only $`x < 3`$. The answer is $`-3 < x < 3`$.

## At a double zero, nothing changes

*Solve $`(x - 1)^2 (x + 3) \ge 0`$.* The zeros are -3 and 1. At -3 the sign changes, but at 1 it doesn't ([AT23](/tracks/algebra-2/at23-touch-or-cross)). So the signs are −, +, +, and the answer is $`x \ge -3`$.

With $`>`$ instead of $`\ge`$, the zeros themselves don't belong to it. Then you have to leave out 1 as well: $`-3 < x < 1 \text{ or } x > 1`$.

> [!NOTE]
> Some inequalities have the answer "every number" or "none". $`x^2 + 1`$ has no real zero. So its sign never changes, and it's positive everywhere.

## Practice

1. Solve $`x^2 - 5x + 4 < 0`$.
2. Solve $`x^2 \ge 16`$.
3. Solve $`x^2 + 1 > 0`$.
4. Solve $`x^2 - 6x + 9 \le 0`$.
5. Solve $`x(x - 2)(x + 5) > 0`$.
6. Solve $`x^2 < 5x`$.
7. Solve $`x^3 < 4x`$.
8. Solve $`(x - 2)^2 (x + 1) \ge 0`$.
9. Solve $`-x^2 + 2x + 3 > 0`$.
10. Solve $`x^4 > 1`$.

:::solution Answers
1. $`1 < x < 4`$
2. $`x \le -4 \text{ or } x \ge 4`$
3. Every number solves it.
4. $`x = 3`$. It's $`(x - 3)^2`$, which is never below 0.
5. $`-5 < x < 0 \text{ or } x > 2`$
6. $`0 < x < 5`$
7. $`x < -2 \text{ or } 0 < x < 2`$
8. $`x \ge -1`$
9. $`-1 < x < 3`$
10. $`x < -1 \text{ or } x > 1`$
:::

## Self-check

> [!CHECK]
> - Why is one test number for each part enough?
> - Why do you bring everything to one side first?
> - What's different at a double zero?

## Checkpoint

That's what there is to know about polynomials here. Now put them above and below a fraction line: [AT28](/tracks/algebra-2/at28-a-common-denominator).

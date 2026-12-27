---
title: "CA5: One over the other"
group: "Unit 1: Derivatives"
summary: A fraction has its own rule, and it follows from the one for products.
---
## What you'll learn

- the quotient rule
- where it comes from
- when you don't need it

## From products to fractions

Let $`q = \frac{u}{v}`$. Then $`u = q \cdot v`$, and that's a product. So

```math
u' = q' \cdot v + q \cdot v'
```

Solve for $`q'`$, and put in $`\frac{u}{v}`$ for $`q`$:

```math
q' = \frac{u' - \frac{u}{v} \cdot v'}{v}
```

Multiply above and below by $`v`$. That's the **quotient rule**:

```math
\left(\frac{u}{v}\right)' = \frac{u' \cdot v - u \cdot v'}{v^2}
```

> **Above, it looks like the product rule with a minus. The change of the top comes first. Below, square the bottom.**

The minus makes sense: when the bottom grows, the fraction gets smaller.

## Use it

*What's the derivative of $`\frac{x^2}{x + 1}`$?* With $`u = x^2`$ and $`v = x + 1`$:

```math
\begin{aligned}
\frac{d}{dx} \frac{x^2}{x + 1} &= \frac{2x(x + 1) - x^2 \cdot 1}{(x + 1)^2} \\
&= \frac{x^2 + 2x}{(x + 1)^2}
\end{aligned}
```

Leave the bottom as a square. Nobody wants it multiplied out.

## When there's an easier way

- **Only a number below?** $`\frac{x^3}{5}`$ is $`\frac{1}{5}x^3`$, and that's the power rule.
- **Only one term below?** $`\frac{x^2 + 3}{x}`$ is $`x + \frac{3}{x}`$ ([CA3](/tracks/calculus/ca03-any-exponent-will-do)).
- **Something to cancel?** $`\frac{x^2 - 1}{x + 1}`$ is $`x - 1`$, and its slope is 1 everywhere except at $`-1`$.

## Per piece

A workshop makes $`x`$ chairs for $`C(x)`$ dollars. One chair costs $`\frac{C(x)}{x}`$ on average. With 100 chairs, the costs are $5000, and one more chair adds $30. *Does the average go up or down?*

```math
\frac{30 \cdot 100 - 5000 \cdot 1}{100^2} = -0.2
```

It goes down by 20 cents for the next chair, because the next one costs less than the average.

> [!PITFALL]
> In a product, the order doesn't matter. Here it does: $`u' \cdot v`$ comes first. Swap the two, and your answer has the wrong sign.

## Practice

Find the derivative in problems 1 to 5.

1. $`\dfrac{x}{x + 1}`$
2. $`\dfrac{2x + 1}{x - 3}`$
3. $`\dfrac{1}{x^2 + 1}`$
4. $`\dfrac{x^2 - 9}{x + 3}`$, for $`x \neq -3`$
5. $`\dfrac{x^2}{x - 1}`$
6. $`u = 6`$, $`u' = 1`$, $`v = 2`$ and $`v' = 3`$ at some place. What's $`\left(\dfrac{u}{v}\right)'`$ there?
7. How steep is $`y = \dfrac{x}{x^2 + 1}`$ at $`x = 0`$?
8. Where is $`y = \dfrac{x}{x^2 + 1}`$ level? Give all places.

:::solution Answers
1. $`\dfrac{1}{(x + 1)^2}`$
2. $`-\dfrac{7}{(x - 3)^2}`$
3. $`-\dfrac{2x}{(x^2 + 1)^2}`$
4. $`1`$. Cancel first, and $`x - 3`$ is left.
5. $`\dfrac{x^2 - 2x}{(x - 1)^2}`$
6. $`-4`$, because $`\frac{1 \cdot 2 - 6 \cdot 3}{4} = -4`$.
7. $`1`$
8. $`x = -1`$ or $`x = 1`$
:::

## Self-check

> [!CHECK]
> - Which part comes first above?
> - Why is there a minus?
> - When is the quotient rule more work than you need?

## Checkpoint

Powers are done. Next come the functions that go up and down: [CA6](/tracks/calculus/ca06-the-slope-of-a-wave).

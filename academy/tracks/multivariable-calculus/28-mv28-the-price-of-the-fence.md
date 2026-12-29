---
title: "MV28: The price of the fence"
group: "Unit 2: Peaks and valleys"
summary: What λ tells you: how much more you'd get if the rule were a little looser.
---
## What you'll learn

- what the multiplier $`\lambda`$ means
- how to use it for a quick estimate
- why people in business call it a price

## One meter more

You have 10 m of material for two sides of a rectangle, so $`x + y = 10`$. The largest area is $`xy = 25`$, at $`x = y = 5`$. From $`\nabla f = \lambda \nabla g`$:

```math
y = \lambda \cdot 1 \quad\Rightarrow\quad \lambda = 5
```

What's this 5? Suppose somebody sells you one more meter. With $`x + y = 11`$, the best area is $`5.5 \cdot 5.5 = 30.25`$. That's $`5.25`$ more, so **about 5**. That's no accident.

> **$`\lambda`$ tells you how fast the best value grows when the number $`c`$ in the rule $`g = c`$ grows.**

Check it with the formula. For any $`c`$, the best area is $`\frac{c^2}{4}`$. Its derivative is $`\frac{c}{2}`$, and at $`c = 10`$ that's 5.

```graph
alt: The best value c²/4 as a curve over the length c. At c = 10 it's 25, and the tangent there has the slope 5, which is the multiplier.
x: 0..16
y: 0..60
y = x^2/4 for 0..16
dashed line (10, 25) (12, 35)
point (10, 25) "25"
text (13, 32) "slope 5"
```

## Why it's true

At the best point, $`\nabla f = \lambda \nabla g`$. Take a small step in any direction. The change of $`f`$ is the dot product of the step with $`\nabla f`$ ([MV11](/tracks/multivariable-calculus/mv11-any-direction-you-like)), and the change of $`g`$ is the one with $`\nabla g`$. So

```math
\text{change of } f = \lambda \cdot \text{change of } g
```

for **every** small step. If the rule lets $`g`$ grow by 1, then $`f`$ grows by about $`\lambda`$.

## A price tag

A small workshop makes tables from wood and hours of work. Wood costs 2 € per piece, an hour costs 5 €, and there are 40 € to spend. The number of tables depends on the product $`f = xy`$ of pieces and hours.

```math
2x + 5y = 40 \qquad y = 2\lambda \qquad x = 5\lambda
```

Put the last two into the first one: $`10\lambda + 10\lambda = 40`$, so $`\lambda = 2`$, $`x = 10`$ and $`y = 4`$. The best value is 40.

And $`\lambda = 2`$ says: **the next euro is worth about 2 more units.** If somebody lends you money for more than that, say no. If it costs less, say yes. In economics, $`\lambda`$ is called a **shadow price**: a price that's on no price tag, but tells you what a little more of something is worth to you.

> [!NOTE]
> If the best place is **inside** the region, the fence doesn't bother you. Moving it a little changes nothing, so its price is 0. Computers that solve large planning problems use exactly this: for every rule, either you're at the fence, or its price is 0.

> [!PITFALL]
> $`\lambda`$ is a slope, so it's only good for small changes. With 10 € more, the estimate says $`40 + 20 = 60`$, but the real value is $`62.5`$.

> [!TIP]
> `lagrange(x*y, 2x + 5y = 40)` ([try it](/math#lagrange%28x%2Ay%2C%202x%20%2B%205y%20%3D%2040%29)) has the multiplier in its table.

## Practice

The largest value of $`xy`$ with $`x + y = 20`$:

1. How large is $`\lambda`$?
2. How large is the best value?
3. What does $`\lambda`$ predict for $`x + y = 21`$?
4. What's the exact value there?

The workshop from the lesson gets 1 € more, so there are 41 €:

5. What does $`\lambda`$ predict for the best value?
6. The exact formula is $`\frac{c^2}{40}`$. What does it give for 41?

Other questions:

7. $`f = x + 2y`$ on the circle $`x^2 + y^2 = 5`$. How large is $`\lambda`$ at $`(1, 2)`$?
8. The best place is inside the region, not on the edge. What's the price of the fence?
9. The best value is 300, and $`\lambda = 4`$. What do you expect if $`c`$ falls by 2?

:::solution Answers
1. $`10`$. $`x = y = 10`$, and $`\lambda = y`$
2. $`100`$
3. $`110`$. $`100 + 10`$
4. $`110.25`$. $`10.5^2`$
5. $`42`$. $`40 + 2`$
6. $`42.025`$. $`\frac{1681}{40}`$
7. $`\frac{1}{2}`$. $`1 = \lambda \cdot 2x`$ with $`x = 1`$
8. $`0`$. Moving it changes nothing.
9. $`292`$. $`300 - 2 \cdot 4`$
:::

## Self-check

> [!CHECK]
> - What does $`\lambda = 5`$ mean in your own words?
> - Why is it only an estimate for large changes?
> - When is the price of a rule 0?

## Checkpoint

One rule, one price. What if there are two rules at the same time? [MV29](/tracks/multivariable-calculus/mv29-two-rules-at-once).

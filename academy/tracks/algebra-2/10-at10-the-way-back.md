---
title: "AT10: The way back"
group: "Unit 1: Functions"
summary: An inverse function takes every result back to where it came from. Undo the steps in reverse order.
---
## What you'll learn

- what an inverse function is
- how to find its rule
- why its graph is a mirror image

## Undo it

You put on a sock and then a shoe. To undo it, you take off the shoe **first**. Functions work the same way. "Double it and add 3" is undone by "subtract 3 and halve it".

> **The inverse of $`f`$ is the function that leads every result back.** It's written $`f^{-1}`$. If $`f(4) = 11`$, then $`f^{-1}(11) = 4`$.

> [!PITFALL]
> The -1 isn't an exponent here. $`f^{-1}(x)`$ is the way back, and **not** $`\frac{1}{f(x)}`$.

## Find the rule

*Let $`f(x) = 2x + 3`$. What's the inverse?* The function turns $`x`$ into $`y`$. You want to get from $`y`$ back to $`x`$. So solve for $`x`$:

```math
\begin{aligned}
y &= 2x + 3 && \text{subtract 3} \\
y - 3 &= 2x && \text{divide by 2} \\
x &= \frac{y - 3}{2}
\end{aligned}
```

What goes into the inverse gets the usual name, $`x`$:

```math
f^{-1}(x) = \frac{x - 3}{2}
```

That's the whole recipe: write $`y = f(x)`$, **solve for $`x`$**, then rename $`y`$ to $`x`$.

It works for fractions, too. *Let $`g(x) = \dfrac{x + 1}{x - 2}`$.* Multiply by the bottom, then bring everything with $`x`$ to one side and factor it out, as in [AL9](/tracks/algebra/al09-solve-a-formula):

```math
\begin{aligned}
y(x - 2) &= x + 1 && \text{multiply out} \\
xy - 2y &= x + 1 && \text{collect the terms with } x \\
xy - x &= 2y + 1 && \text{factor out } x \\
x(y - 1) &= 2y + 1 && \text{divide by } y - 1 \\
x &= \frac{2y + 1}{y - 1}
\end{aligned}
```

So $`g^{-1}(x) = \dfrac{2x + 1}{x - 1}`$.

## The test

If you go there and back, you're where you started. That has to be true for **every** number:

> $`f^{-1}(f(x)) = x`$ and $`f(f^{-1}(x)) = x`$

For the first example:

```math
f(f^{-1}(x)) = 2 \cdot \frac{x - 3}{2} + 3 = x - 3 + 3 = x
```

> [!TIP]
> For a quick check, take one number. $`f(5) = 13`$, and $`f^{-1}(13) = \frac{13 - 3}{2} = 5`$. Fine.

## The mirror

If $`(4, 11)`$ lies on the graph of $`f`$, then $`(11, 4)`$ lies on the graph of $`f^{-1}`$. The two numbers change places, for every point. And that's a reflection over the line $`y = x`$:

```graph
alt: The line y = 2x + 3 and its inverse y = (x - 3)/2, with the dashed line y = x between them. A slider moves a point on the first one, and its mirror image moves on the second one.
title: A function and its inverse
size: equal
x: -6..8
y: -5..8
xstep: 1
ystep: 1
slider a = 1 (-3..2 step 0.5)
y = 2x + 3
y = (x - 3)/2
dashed line (0, 0) (1, 1)
point (a, 2a + 3)
point (2a + 3, a)
dashed segment (a, 2a + 3) (2a + 3, a)
```

In and out change places. So **the domain of $`f^{-1}`$ is the range of $`f`$**, and the other way around.

## Practice

1. What's the inverse of $`f(x) = x + 8`$?
2. What's the inverse of $`f(x) = 4x`$?
3. What's the inverse of $`f(x) = 5x - 2`$?
4. What's the inverse of $`f(x) = 7 - x`$?
5. What's the inverse of $`f(x) = \frac{x}{3} + 1`$?
6. What's the inverse of $`f(x) = x^3 - 4`$?
7. What's the inverse of $`f(x) = \frac{2}{x - 5}`$?
8. Let $`f(x) = 3x - 10`$. What is $`f^{-1}(8)`$?
9. $`f`$ has an inverse, and $`f(-2) = 9`$. What is $`f^{-1}(9)`$?
10. Undo "subtract 1, then multiply by 6, then add 2". What's the rule, if $`x`$ goes in?

:::solution Answers
1. $`f^{-1}(x) = x - 8`$
2. $`f^{-1}(x) = \frac{x}{4}`$
3. $`f^{-1}(x) = \frac{x + 2}{5}`$. First add 2, then divide.
4. $`f^{-1}(x) = 7 - x`$. It undoes itself.
5. $`f^{-1}(x) = 3x - 3`$, from $`3(x - 1)`$.
6. $`f^{-1}(x) = \sqrt[3]{x + 4}`$
7. $`f^{-1}(x) = \frac{2}{x} + 5`$, from $`x - 5 = \frac{2}{y}`$.
8. $`6`$. You don't need the rule: solve $`3x - 10 = 8`$.
9. $`-2`$, straight back.
10. $`\frac{x - 2}{6} + 1`$. Subtract 2, divide by 6, add 1.
:::

## Self-check

> [!CHECK]
> - In which order do you undo several steps?
> - What's the difference between $`f^{-1}(x)`$ and $`\frac{1}{f(x)}`$?
> - Why is the graph of the inverse a mirror image?

## Checkpoint

Does every function have a way back? Think of $`x^2`$, and of 9: [AT11](/tracks/algebra-2/at11-no-way-back).

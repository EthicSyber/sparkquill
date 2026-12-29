---
title: "RA50: The rules, with proof"
group: "Unit 4: Derivatives and integrals"
summary: The product rule, the quotient rule, the chain rule and the slope of an inverse, each from the definition.
---
## What you'll learn

- proofs of the rules that you've used since calculus
- the hole in the usual proof of the chain rule, and how to close it
- the slope of an inverse function

## The product rule

> [!NOTE]
> If $`f`$ and $`g`$ are differentiable at $`a`$, then so is $`f \cdot g`$, and $`(f \cdot g)' = f'g + fg'`$ at $`a`$.

> **Why?** Put in a term and take it out again:
>
> ```math
> \frac{f(x)g(x) - f(a)g(a)}{x - a} = \frac{f(x) - f(a)}{x - a} \cdot g(x) + f(a) \cdot \frac{g(x) - g(a)}{x - a}
> ```
>
> Now let $`x \to a`$. The first quotient goes to $`f'(a)`$, the last one to $`g'(a)`$. And $`g(x) \to g(a)`$, because $`g`$ is continuous at $`a`$ ([RA49](/tracks/real-analysis/ra49-smooth-means-no-gaps)). ∎

Do you see where continuity comes in? In calculus, that step was silent.

For sums, it's even easier. And for $`\frac{1}{g}`$ with $`g(a) \ne 0`$:

```math
\frac{1}{x - a} \cdot (\frac{1}{g(x)} - \frac{1}{g(a)}) = -\frac{g(x) - g(a)}{x - a} \cdot \frac{1}{g(x)g(a)}
```

This goes to $`-\frac{g'(a)}{g(a)^2}`$. Together with the product rule, you get the quotient rule from [CA5](/tracks/calculus/ca05-one-over-the-other).

**Powers.** $`x' = 1`$. If $`(x^n)' = nx^{n - 1}`$, then the product rule gives $`(x \cdot x^n)' = x^n + x \cdot nx^{n - 1} = (n + 1)x^n`$. By induction ([DM13](/tracks/discrete-math/dm13-dominoes)), the power rule holds for all $`n`$.

## The chain rule

It's tempting to write

```math
\frac{f(g(x)) - f(g(a))}{x - a} = \frac{f(g(x)) - f(g(a))}{g(x) - g(a)} \cdot \frac{g(x) - g(a)}{x - a}
```

But $`g(x)`$ can be $`g(a)`$ for many $`x`$ close to $`a`$, and then you divide by 0. $`x^2\sin(\frac{1}{x})`$ does that at 0. So the short proof has a hole. Here's how to close it.

> [!NOTE]
> **The chain rule.** If $`g`$ is differentiable at $`a`$, and $`f`$ at $`b = g(a)`$, then $`f(g(x))`$ has the derivative $`f'(b) \cdot g'(a)`$ at $`a`$.

> **Why?** Make a function $`q`$ that never divides by 0: let $`q(y) = \frac{f(y) - f(b)}{y - b}`$ for $`y \ne b`$, and $`q(b) = f'(b)`$. This closes the hole of the quotient, so $`q`$ is continuous at $`b`$. And for **every** $`y`$, also for $`y = b`$:
>
> ```math
> f(y) - f(b) = q(y) \cdot (y - b)
> ```
>
> Put $`y = g(x)`$ and divide by $`x - a`$:
>
> ```math
> \frac{f(g(x)) - f(g(a))}{x - a} = q(g(x)) \cdot \frac{g(x) - g(a)}{x - a}
> ```
>
> For $`x \to a`$, $`g(x) \to b`$, so $`q(g(x)) \to q(b) = f'(b)`$. The other factor goes to $`g'(a)`$. ∎

## The way back

> [!NOTE]
> **Inverses.** Let $`f`$ be continuous and strictly rising on an interval, with $`f'(a) \ne 0`$. Then the inverse has the derivative $`\frac{1}{f'(a)}`$ at $`b = f(a)`$.

> **Why?** Let $`y \to b`$ with $`y \ne b`$, and let $`x = f^{-1}(y)`$. The inverse is continuous ([RA46](/tracks/real-analysis/ra46-the-way-back-has-no-gap)), so $`x \to a`$. And $`x \ne a`$. So
>
> ```math
> \frac{f^{-1}(y) - f^{-1}(b)}{y - b} = \frac{x - a}{f(x) - f(a)}
> ```
>
> is one over the quotient of $`f`$, and goes to $`\frac{1}{f'(a)}`$. ∎

For $`x^3`$ at 2, the slope is 12. So $`\sqrt[3]{x}`$ has the slope $`\frac{1}{12}`$ at 8. At 0, $`x^3`$ has the slope 0, and there the root is upright.

> [!PITFALL]
> The rules only go one way. $`x \cdot |x|`$ has a slope at 0, though $`|x|`$ has none. So "one factor has no slope" doesn't mean that the product has none.

> [!TIP]
> `diff(sin(x^2), x)` ([try it](/math#diff%28sin%28x%5E2%29%2C%20x%29)) shows which rules are used.

## Practice

$`f(2) = 3`$, $`f'(2) = 5`$, $`g(2) = 4`$, $`g'(2) = -1`$. What's the derivative at 2?

1. $`f + g`$
2. $`f \cdot g`$
3. $`\frac{1}{g}`$
4. $`\frac{f}{g}`$
5. $`f^2`$

And now:

6. $`f(1) = 2`$, $`f'(1) = 3`$ and $`g'(2) = 5`$. What's the derivative of $`g(f(x))`$ at 1?
7. $`f(x) = x^3 + x`$ is strictly rising. What's $`f^{-1}(2)`$?
8. What's the slope of $`f^{-1}`$ at 2, for the $`f`$ from exercise 7?
9. What's the slope of $`\sqrt{x}`$ at 49?

:::solution Answers
1. $`4`$. $`5 - 1`$
2. $`17`$. $`5 \cdot 4 + 3 \cdot (-1)`$
3. $`\frac{1}{16}`$. $`-\frac{-1}{16}`$
4. $`\frac{23}{16}`$. $`\frac{5 \cdot 4 - 3 \cdot (-1)}{16}`$
5. $`30`$. $`2 \cdot 3 \cdot 5`$
6. $`15`$. $`g'(f(1)) \cdot f'(1) = 5 \cdot 3`$
7. $`1`$. $`1 + 1 = 2`$
8. $`\frac{1}{4}`$. $`f'(1) = 3 + 1 = 4`$
9. $`\frac{1}{14}`$. The slope of $`x^2`$ at 7 is 14.
:::

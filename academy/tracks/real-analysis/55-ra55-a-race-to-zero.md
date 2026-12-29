---
title: "RA55: A race to zero"
group: "Unit 4: Derivatives and integrals"
summary: Two functions go to 0. The one with the smaller slope wins, and that's L'Hôpital's rule.
---
## What you'll learn

- a mean value theorem for two functions
- a proof of L'Hôpital's rule
- when the rule says nothing, and when it lies

## Two functions at once

Walk along a curve in the plane, at $`(g(t), f(t))`$. Somewhere, your direction is parallel to the line from start to end.

> [!NOTE]
> **Cauchy's mean value theorem.** Let $`f`$ and $`g`$ be continuous on $`[a, b]`$ and differentiable on $`(a, b)`$. Then there's a $`c`$ in $`(a, b)`$ with

```math
f'(c) \cdot (g(b) - g(a)) = g'(c) \cdot (f(b) - f(a))
```

> **Why?** Look at $`h(x) = f(x)(g(b) - g(a)) - g(x)(f(b) - f(a))`$. At $`a`$, it's $`f(a)g(b) - g(a)f(b)`$. At $`b`$, it's $`-f(b)g(a) + g(b)f(a)`$. That's the same. By Rolle ([RA52](/tracks/real-analysis/ra52-level-somewhere)), $`h'(c) = 0`$ for some $`c`$. That's the claim. ∎

If $`g'`$ is never 0, you can write it as $`\frac{f'(c)}{g'(c)} = \frac{f(b) - f(a)}{g(b) - g(a)}`$. For $`g(x) = x`$, it's the old theorem.

Could you just use the old theorem twice? No: that gives you **two different** places, one for $`f`$ and one for $`g`$. Here, one $`c`$ works for both.

## The rule

> [!NOTE]
> **L'Hôpital.** Let $`f(x) \to 0`$ and $`g(x) \to 0`$ for $`x \to a`$. Let both be differentiable near $`a`$, with $`g'(x) \ne 0`$ there. If $`\frac{f'(x)}{g'(x)} \to L`$, then $`\frac{f(x)}{g(x)} \to L`$.

> **Why?** Set $`f(a) = g(a) = 0`$. This makes both continuous at $`a`$, and doesn't change the limit. Let $`x`$ be near $`a`$. By Cauchy's theorem on the interval between $`a`$ and $`x`$, there's a $`c`$ between them with
>
> ```math
> \frac{f(x)}{g(x)} = \frac{f(x) - f(a)}{g(x) - g(a)} = \frac{f'(c)}{g'(c)}
> ```
>
> ($`g(x)`$ isn't 0, because by Rolle, $`g'`$ would be 0 somewhere in between.) If $`x \to a`$, then $`c`$ is squeezed to $`a`$, too. So the right side goes to $`L`$. ∎

The rule also holds if both grow without end, and for $`x \to \infty`$. The proof is a bit longer, and the idea is the same.

**An example.** For $`\frac{1 - \cos(x)}{x^2}`$ at 0, both parts go to 0. The slopes give $`\frac{\sin(x)}{2x}`$, and that goes to $`\frac{1}{2}`$.

## When it doesn't help

Read the rule again. It says: **if** the quotient of the slopes has a limit. Otherwise, it says nothing.

$`\frac{x + \sin(x)}{x}`$ for $`x \to \infty`$: both parts grow without end. The slopes give $`\frac{1 + \cos(x)}{1}`$, and that swings forever. Does the first quotient have no limit? It has one: it's $`1 + \frac{\sin(x)}{x}`$, and goes to 1.

And one condition is forgotten again and again:

> [!PITFALL]
> Check $`\frac{0}{0}`$ (or both without end) **first**. For $`\frac{x + 1}{x + 2}`$ at 0, the slopes give $`\frac{1}{1} = 1`$. But the limit is $`\frac{1}{2}`$. The rule doesn't hold here, because the bottom goes to 2.

> [!TIP]
> `cauchymean(x^3, x^2, 0, 2)` ([try it](/math#cauchymean%28x%5E3%2C%20x%5E2%2C%200%2C%202%29)) finds the common place, and `lhopital((1 - cos(x))/x^2, x, 0)` ([try it](/math#lhopital%28%281%20-%20cos%28x%29%29%2Fx%5E2%2C%20x%2C%200%29)) uses the rule step by step.

## Practice

What's the limit?

1. $`\frac{\sin(5x)}{x}`$ at 0
2. $`\frac{e^x - 1}{2x}`$ at 0
3. $`\frac{x^5 - 1}{x^2 - 1}`$ at 1
4. $`\frac{\ln(x)}{x - 1}`$ at 1
5. $`\frac{x - \sin(x)}{x^3}`$ at 0
6. $`\frac{\cos(x)}{x + 4}`$ at 0
7. $`\frac{2x + \cos(x)}{x}`$ for $`x \to \infty`$

And now:

8. For $`x^3`$ and $`x^2`$ on $`[0, 2]`$: at which $`c`$ do the slopes have the same ratio as the changes?
9. And for $`x^2`$ and $`x`$ on $`[1, 5]`$?

:::solution Answers
1. $`5`$. $`\frac{5\cos(5x)}{1}`$
2. $`\frac{1}{2}`$. $`\frac{e^x}{2}`$
3. $`\frac{5}{2}`$. $`\frac{5x^4}{2x}`$
4. $`1`$. $`\frac{1}{x}`$
5. $`\frac{1}{6}`$. The rule three times: $`\frac{\cos(x)}{6}`$ at the end.
6. $`\frac{1}{4}`$. No rule needed: the bottom goes to 4.
7. $`2`$. It's $`2 + \frac{\cos(x)}{x}`$. The rule says nothing here.
8. $`\frac{4}{3}`$. $`\frac{3c^2}{2c} = \frac{8}{4}`$
9. $`3`$. With $`x`$ as the second function, it's the mean value theorem.
:::

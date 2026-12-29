---
title: "RA71: How far a power series reaches"
group: "Unit 5: Sequences of functions"
summary: A power series converges in a symmetric interval, and inside of it, nothing bad can happen.
---
## What you'll learn

- why a power series always has a radius
- how to find it with roots or quotients
- why it's uniform as soon as you stay away from the edge

## One good place helps many

A **power series** is $`\sum_{n = 0}^{\infty} a_n x^n`$. The numbers $`a_n`$ are fixed, and $`x`$ is free. In [CA67](/tracks/calculus/ca67-polynomials-without-an-end), you used that there's a radius. Here's why.

> [!NOTE]
> If $`\sum a_n c^n`$ converges for some $`c \ne 0`$, then $`\sum a_n x^n`$ converges absolutely for all $`x`$ with $`|x| < |c|`$. And on each interval $`[-r, r]`$ with $`r < |c|`$, it converges uniformly.

> **Why?** The terms $`a_n c^n`$ go to 0 ([RA18](/tracks/real-analysis/ra18-small-isnt-enough)), so they're bounded: $`|a_n c^n| \le M`$ for all $`n`$. Now let $`|x| \le r < |c|`$. Then
>
> ```math
> |a_n x^n| = |a_n c^n| \cdot \left|\frac{x}{c}\right|^n \le M \cdot q^n \qquad \text{with } q = \frac{r}{|c|} < 1
> ```
>
> The right side has no $`x`$ in it, and it's a geometric series that converges. That's a roof ([RA70](/tracks/real-analysis/ra70-a-roof-of-numbers)). ∎

```graph
alt: A number line with 0 in the middle. Between -R and R, the series converges. Further out, it diverges. At the two edges, anything can happen.
title: The good places of a power series, here for R = 3
number line: -5..5
mark -3 < x < 3
```

So the set of good places can't have holes. It's an interval around 0, up to its edge.

> [!NOTE]
> Every power series has a **radius** $`R`$, a number from 0 on or $`\infty`$. For $`|x| < R`$, it converges absolutely, and for $`|x| > R`$, it diverges. At $`x = R`$ and $`x = -R`$, anything can happen.

> **Why?** Let $`R`$ be the supremum of all $`|c|`$ where it converges. Below $`R`$, there's a good $`c`$ further out, so the last theorem helps. Above $`R`$, there's none. ∎

## Find it

Use the root test from [RA22](/tracks/real-analysis/ra22-the-largest-limit). Let $`L`$ be the largest limit point of $`\sqrt[n]{|a_n|}`$. The root of the whole term goes along with $`L \cdot |x|`$, and that's below 1 exactly for $`|x| < \frac{1}{L}`$.

```math
R = \frac{1}{L}
```

For $`L = 0`$, it's $`R = \infty`$. If the roots aren't bounded, it's $`R = 0`$. This is the formula of Cauchy and Hadamard. If the quotients have a limit, they do the job, too: $`R = \lim \left|\frac{a_n}{a_{n + 1}}\right|`$.

| Series | $`R`$ | At the edge |
|---|---|---|
| $`\sum x^n`$ | 1 | diverges at 1 and at $`-1`$ |
| $`\sum \frac{x^n}{n}`$ | 1 | converges only at $`-1`$ |
| $`\sum \frac{x^n}{n^2}`$ | 1 | converges at both |
| $`\sum \frac{x^n}{n!}`$ | $`\infty`$ | there's no edge |
| $`\sum n!\,x^n`$ | 0 | converges only at 0 |
| $`\sum 5^n x^n`$ | $`\frac{1}{5}`$ | diverges at both |

The first three have the same radius: factors like $`n`$ or $`n^2`$ don't matter under the root, because $`\sqrt[n]{n} \to 1`$.

## Series with holes

What about $`\sum \frac{x^{2n}}{4^n}`$? Half of all $`a_n`$ are 0, so quotients of neighbors don't exist. The root test doesn't mind: $`\sqrt[2n]{\frac{1}{4^n}} = \frac{1}{2}`$, so $`R = 2`$. Or use the ratio test on the whole terms: $`\frac{x^2}{4} < 1`$ means $`|x| < 2`$.

## Away from the edge

Inside, you have uniform convergence on each $`[-r, r]`$ with $`r < R`$, but not always on the whole $`(-R, R)`$. That's enough for everything that happens at a place: for each $`x`$ inside, there's an $`r`$ between $`|x|`$ and $`R`$. So every power series is **continuous** at each place inside its radius.

> [!PITFALL]
> $`R`$ says nothing about the edge. Put $`x = R`$ and $`x = -R`$ into the series, and look at each one by itself.

> [!TIP]
> `interval(x^n/n, n, x)` ([try it](/math#interval%28x%5En%2Fn%2C%20n%2C%20x%29)) finds all $`x`$ for which a series converges, edges included.

## Practice

What's the radius?

1. $`\sum \frac{x^n}{3^n}`$
2. $`\sum n^5 x^n`$
3. $`\sum 2^n x^n`$
4. $`\sum \frac{x^{2n}}{9^n}`$
5. $`\sum (3 + (-1)^n)^n x^n`$

And now:

6. A power series converges at $`x = 5`$. Does it converge at $`x = -4`$?
7. A power series converges at $`x = 5`$. Does it have to converge at $`x = -5`$?
8. A power series converges at $`x = 3`$ and diverges at $`x = -3`$. What's its radius?
9. $`\sum a_n x^n`$ has the radius 6. What's the radius of $`\sum a_n (2x)^n`$?

:::solution Answers
1. $`3`$. $`\sqrt[n]{\frac{1}{3^n}} = \frac{1}{3}`$
2. $`1`$. $`\sqrt[n]{n^5} \to 1`$
3. $`\frac{1}{2}`$.
4. $`3`$. $`\frac{x^2}{9} < 1`$
5. $`\frac{1}{4}`$. The roots are 2, 4, 2, 4 and so on, and the largest limit point counts.
6. Yes. $`4 < 5`$, and that's inside.
7. No. For example, $`\sum \frac{(-x)^n}{n \cdot 5^n}`$ does it at 5 and not at $`-5`$.
8. $`3`$. It's at least 3 and at most 3.
9. $`3`$. $`|2x| < 6`$
:::

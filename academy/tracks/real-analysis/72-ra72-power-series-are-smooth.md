---
title: "RA72: Power series are smooth"
group: "Unit 5: Sequences of functions"
summary: Inside its radius, you can treat a power series like a polynomial, for slopes and for areas. At the edge, Abel helps.
---
## What you'll learn

- why you may differentiate a power series term by term, as often as you like
- why a function has only one power series
- how to reach the edge with Abel's theorem

## Slopes, term by term

If a power series were a polynomial, its derivative would be $`\sum n a_n x^{n - 1}`$. Is that true?

> [!NOTE]
> Let $`f(x) = \sum_{n = 0}^{\infty} a_n x^n`$ have the radius $`R > 0`$. Then $`f`$ is differentiable for $`|x| < R`$, and

```math
f'(x) = \sum_{n = 1}^{\infty} n a_n x^{n - 1}
```

> The new series has the same radius $`R`$.

> **Why?** First the radius. A factor $`x`$ doesn't change where a series converges, so look at $`\sum n a_n x^n`$. The roots are $`\sqrt[n]{n} \cdot \sqrt[n]{|a_n|}`$, and $`\sqrt[n]{n} \to 1`$. So the largest limit point is the same.
>
> Now take a place $`x`$ inside, and an $`r`$ between $`|x|`$ and $`R`$. On $`[-r, r]`$, the series of the **slopes** converges uniformly ([RA71](/tracks/real-analysis/ra71-how-far-a-power-series-reaches)). The series itself converges at 0. That's exactly what [RA69](/tracks/real-analysis/ra69-limits-and-slopes) needs. So the sum has the derivative that you expect. ∎

And the derivative is a power series with the same radius. So use the theorem again, and again. **Every power series has derivatives of every order inside its radius.**

## Only one series

Take the derivative $`n`$ times, and put in 0. All terms but one are gone:

```math
f^{(n)}(0) = n! \cdot a_n, \qquad \text{so} \qquad a_n = \frac{f^{(n)}(0)}{n!}
```

> [!NOTE]
> If a function is the sum of a power series around 0, then it's its own Taylor series. Two power series with the same sum have the same factors.

That's why "compare the factors" is allowed. If $`\sum a_n x^n = \sum b_n x^n`$ close to 0, then $`a_n = b_n`$ for all $`n`$.

## New sums for free

Start with $`\sum_{n = 0}^{\infty} x^n = \frac{1}{1 - x}`$. Take the derivative, and then multiply by $`x`$:

```math
\sum_{n = 1}^{\infty} n x^{n - 1} = \frac{1}{(1 - x)^2}, \qquad \sum_{n = 1}^{\infty} n x^n = \frac{x}{(1 - x)^2}
```

For $`x = \frac{1}{2}`$: $`\frac{1}{2} + \frac{2}{4} + \frac{3}{8} + \frac{4}{16} + \dots = 2`$.

Now the other direction. Put $`-x`$ into the geometric series, and integrate from 0. Uniform convergence allows it:

```math
\ln(1 + x) = x - \frac{x^2}{2} + \frac{x^3}{3} - \frac{x^4}{4} + \dots \qquad \text{for } |x| < 1
```

With $`-x^2`$ in place of $`x`$, the area of $`\frac{1}{1 + x^2}`$ gives

```math
\arctan(x) = x - \frac{x^3}{3} + \frac{x^5}{5} - \frac{x^7}{7} + \dots \qquad \text{for } |x| < 1
```

## The last step to the edge

At $`x = 1`$, both series still converge ([RA23](/tracks/real-analysis/ra23-back-and-forth)). Is the sum $`\ln(2)`$, and $`\frac{\pi}{4}`$? The theorems stop just before the edge.

> [!NOTE]
> **Abel's theorem.** If $`\sum a_n`$ converges to $`s`$, then $`f(x) = \sum a_n x^n`$ goes to $`s`$ for $`x \to 1`$ from the left.

> **Why?** Let $`s_n = a_0 + \dots + a_n`$. For $`|x| < 1`$, multiply $`\sum s_n x^n`$ by $`1 - x`$. Nearly everything cancels, and what's left is $`f(x) = (1 - x)\sum s_n x^n`$. And $`s = (1 - x) \sum s\,x^n`$, by the geometric series. So
>
> ```math
> f(x) - s = (1 - x) \sum_{n = 0}^{\infty} (s_n - s) x^n
> ```
>
> Let $`\varepsilon > 0`$. From some $`N`$ on, $`|s_n - s| < \varepsilon`$. These terms give at most $`(1 - x) \cdot \varepsilon \cdot \frac{1}{1 - x} = \varepsilon`$ together. The first $`N`$ terms give at most $`(1 - x) \cdot C`$ with some number $`C`$. For $`x`$ close to 1, that's below $`\varepsilon`$, too. ∎

So the old promises are kept:

```math
1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \dots = \ln(2), \qquad 1 - \frac{1}{3} + \frac{1}{5} - \frac{1}{7} + \dots = \frac{\pi}{4}
```

> [!PITFALL]
> Abel's theorem doesn't work backward. $`\sum (-1)^n x^n = \frac{1}{1 + x}`$ goes to $`\frac{1}{2}`$ for $`x \to 1`$, but $`1 - 1 + 1 - 1 + \dots`$ doesn't converge.

> [!TIP]
> `powerseries(ln(1 + x), 0)` ([try it](/math#powerseries%28ln%281%20%2B%20x%29%2C%200%29)) writes a function as a power series. `sum(n/2^n, n, 1, inf)` ([try it](/math#sum%28n%2F2%5En%2C%20n%2C%201%2C%20inf%29)) checks the sum from above.

## Practice

What's the sum?

1. $`\sum_{n = 1}^{\infty} \frac{n}{3^n}`$
2. $`\sum_{n = 1}^{\infty} \frac{n}{2^{n - 1}}`$
3. $`\sum_{n = 1}^{\infty} \frac{1}{n \cdot 2^n}`$

What's the factor of this power?

4. $`f(x) = \sum \frac{x^n}{n!}`$, and you want the factor of $`x^2`$ in $`f'`$
5. $`f(x) = \sum_{n = 0}^{\infty} x^n`$, and you want the factor of $`x^3`$ in $`f'`$
6. $`\arctan(x)`$, and you want the factor of $`x^9`$

And now:

7. $`f(x) = \sum \frac{x^n}{n^2}`$ has the radius 1. What's the radius of the series for $`f''`$?
8. $`f(x) = 2 + 5x + 7x^2 + 3x^3 + \dots`$ What's $`f''(0)`$?
9. $`1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \dots`$ is a value of the series for $`\ln(1 + x)`$. At which $`x`$?

:::solution Answers
1. $`\frac{3}{4}`$. $`\frac{x}{(1 - x)^2}`$ with $`x = \frac{1}{3}`$
2. $`4`$. $`\frac{1}{(1 - x)^2}`$ with $`x = \frac{1}{2}`$
3. $`\ln(2)`$. $`-\ln(1 - x)`$ with $`x = \frac{1}{2}`$
4. $`\frac{1}{2}`$. The series is its own derivative.
5. $`4`$. $`4x^3`$ comes from $`x^4`$.
6. $`\frac{1}{9}`$.
7. $`1`$. Derivatives keep the radius.
8. $`14`$. $`2! \cdot 7`$
9. $`1`$. That's the edge, and you need Abel.
:::

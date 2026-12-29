---
title: "RA73: The exponential from nothing"
group: "Unit 5: Sequences of functions"
summary: One power series, and all the laws of powers follow. This is where e to the x really comes from.
---
## What you'll learn

- a definition of $`e^x`$ that doesn't borrow anything
- how one equation, $`f' = f`$, contains everything
- why it's faster than every power

## Start with a series

What's $`e^{\sqrt{2}}`$? In school, you type it into a calculator. In [RA63](/tracks/real-analysis/ra63-a-logarithm-from-an-area), it was the inverse of an area. Now it's born a second time, from a series, and this way also works for waves in the next lesson.

```math
E(x) = \sum_{n = 0}^{\infty} \frac{x^n}{n!} = 1 + x + \frac{x^2}{2} + \frac{x^3}{6} + \frac{x^4}{24} + \dots
```

Forget that you know it. What can you prove?

**It exists for every $`x`$.** The quotient of two neighbors is $`\frac{|x|}{n + 1} \to 0`$. So the radius is $`\infty`$.

**It's its own derivative.** Take the derivative term by term ([RA72](/tracks/real-analysis/ra72-power-series-are-smooth)). $`\frac{n x^{n - 1}}{n!} = \frac{x^{n - 1}}{(n - 1)!}`$, so each term becomes the one before it:

```math
E'(x) = E(x), \qquad E(0) = 1
```

```graph
alt: The curve of e to the x, and the partial sums 1 + x, 1 + x + x^2/2 and 1 + x + x^2/2 + x^3/6. Each one follows the curve a bit further.
title: Each partial sum follows the curve a bit further
x: -3..2
y: -2..7
xstep: 1
ystep: 1
y = e^x
y = 1 + x
y = 1 + x + x^2/2
y = 1 + x + x^2/2 + x^3/6
```

## Powers turn into sums

> [!NOTE]
> For all $`x`$ and $`y`$: $`E(x + y) = E(x) \cdot E(y)`$.

> **Why?** Fix a number $`c`$, and look at $`g(x) = E(x) \cdot E(c - x)`$. By the product rule and the chain rule,
>
> ```math
> g'(x) = E(x)E(c - x) - E(x)E(c - x) = 0
> ```
>
> So $`g`$ is constant ([RA54](/tracks/real-analysis/ra54-what-a-slope-tells)), and $`g(0) = E(c)`$. So $`E(x) \cdot E(c - x) = E(c)`$ for all $`x`$. Now put in $`c = x + y`$. ∎

(You can also multiply the two series along the diagonals. That's [RA26](/tracks/real-analysis/ra26-multiply-two-sums).) From this one rule, a lot follows:

- $`E(x) \cdot E(-x) = E(0) = 1`$. So $`E(x)`$ is **never 0**, and $`E(-x) = \frac{1}{E(x)}`$.
- $`E(x) = E(\frac{x}{2})^2`$, so it's always **above 0**.
- The slope is $`E(x)`$, so it's strictly **rising**.
- For $`x > 0`$, it's above $`1 + x`$, so it grows without end. And $`E(-x)`$ goes to 0. So its values are exactly all positive numbers.

## Why it's called e to the x

Call $`E(1)`$ simply $`e`$. In [RA21](/tracks/real-analysis/ra21-each-one-a-share), you showed that it's the number from [RA13](/tracks/real-analysis/ra13-a-number-called-e). Then $`E(2) = E(1 + 1) = e^2`$, and $`E(n) = e^n`$. And $`E(\frac{1}{2})^2 = E(1) = e`$, so $`E(\frac{1}{2}) = \sqrt{e}`$. In the same way, for all fractions:

```math
E\left(\frac{p}{q}\right) = \sqrt[q]{e^p}
```

So at the fractions, $`E`$ is the old power. For all other numbers, there's no old power, and $`E(x)`$ is the **only** continuous way to fill the gaps: two continuous functions that agree at all fractions are the same ([RA36](/tracks/real-analysis/ra36-sequences-decide)). So write $`e^x`$.

$`E`$ is continuous and strictly rising, so it has an inverse. The slope of the inverse at $`y = E(x)`$ is $`\frac{1}{E(x)} = \frac{1}{y}`$ ([RA50](/tracks/real-analysis/ra50-the-rules-with-proof)), and it's 0 at 1. That's the area under $`\frac{1}{t}`$ from [RA63](/tracks/real-analysis/ra63-a-logarithm-from-an-area). Both roads meet: the inverse is $`\ln`$.

## The only one

> [!NOTE]
> If $`f'(x) = f(x)`$ for all $`x`$, then $`f(x) = f(0) \cdot e^x`$.

> **Why?** The derivative of $`f(x) \cdot e^{-x}`$ is $`f(x)e^{-x} - f(x)e^{-x} = 0`$. So it's constant, and at 0, it's $`f(0)`$. ∎

## Faster than any power

For $`x > 0`$, all terms of the series are positive. So $`e^x`$ is larger than any single one of them, for example than $`\frac{x^{k + 1}}{(k + 1)!}`$. Divide by $`x^k`$:

```math
\frac{e^x}{x^k} > \frac{x}{(k + 1)!} \to \infty
```

So $`e^x`$ beats every power, however large $`k`$ is. No L'Hôpital needed.

> [!PITFALL]
> $`e^x`$ isn't "$`e`$ times itself, $`x`$ times" unless $`x`$ is a whole number. For other numbers, it's **defined** by the series.

> [!TIP]
> `seriessolve([1], [1], 5)` ([try it](/math#seriessolve%28%5B1%5D%2C%20%5B1%5D%2C%205%29)) finds the series only from $`y' = y`$ and $`y(0) = 1`$. `picard(y, 0, 1, 4)` ([try it](/math#picard%28y%2C%200%2C%201%2C%204%29)) builds it in rounds, and that's the method of [RA78](/tracks/real-analysis/ra78-every-start-has-a-future).

## Practice

Only use $`E(x + y) = E(x)E(y)`$ and $`E' = E`$.

1. $`E(a) = 3`$ and $`E(b) = 5`$. What's $`E(a + b)`$?
2. $`E(a) = 3`$. What's $`E(-a)`$?
3. $`E(a) = 3`$. What's $`E(3a)`$?
4. $`E(a) = 49`$. What's $`E(\frac{a}{2})`$?
5. $`E(a) = 3`$. What's the slope of $`E`$ at $`a`$?

And now:

6. $`f' = f`$ and $`f(0) = 7`$. What's $`f(\ln(2))`$?
7. What's the factor of $`x^4`$ in the series?
8. $`f' = 3f`$ and $`f(0) = 2`$. What's the factor of $`x^2`$ in the series of $`f`$?
9. What does $`\frac{x^{100}}{e^x}`$ go to for $`x \to \infty`$?

:::solution Answers
1. $`15`$. $`3 \cdot 5`$
2. $`\frac{1}{3}`$.
3. $`27`$. $`3 \cdot 3 \cdot 3`$
4. $`7`$. It's never below 0, so it's not $`-7`$.
5. $`3`$. It's its own slope.
6. $`14`$. $`7 \cdot e^{\ln(2)}`$
7. $`\frac{1}{24}`$. $`\frac{1}{4!}`$
8. $`9`$. $`2e^{3x}`$, and $`2 \cdot \frac{3^2}{2!} = 9`$
9. $`0`$. It takes long, but the exponential wins.
:::

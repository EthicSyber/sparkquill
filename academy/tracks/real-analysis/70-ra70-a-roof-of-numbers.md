---
title: "RA70: A roof of numbers"
group: "Unit 5: Sequences of functions"
summary: To add up endlessly many functions, put a number on top of each one. If the numbers add up, everything is allowed.
---
## What you'll learn

- the M-test, the most useful test for sums of functions
- how to add, integrate and differentiate an endless sum term by term
- how many terms are enough at all places at once

## Endless sums of functions

A series $`\sum u_n(x)`$ of functions is a sequence, too: the sequence of its partial sums $`s_N(x) = u_1(x) + \dots + u_N(x)`$. So all of the last lessons apply. Is the convergence uniform? Then the sum is continuous, and you may integrate it term by term.

But you rarely have a formula for the partial sums. You need a test that only looks at the terms.

> [!NOTE]
> **The M-test of Weierstrass.** Let $`|u_n(x)| \le M_n`$ for all $`x`$ in $`D`$, and let $`\sum M_n`$ converge. Then $`\sum u_n(x)`$ converges uniformly on $`D`$, and also absolutely at each place.

Each $`M_n`$ is a **number**, a roof over the whole graph of $`u_n`$. One series of numbers takes care of endlessly many series.

> **Why?** At each place, $`\sum |u_n(x)|`$ converges, because it's below $`\sum M_n`$ ([RA19](/tracks/real-analysis/ra19-compare-with-a-friend)). Call the sum of the $`u_n(x)`$ simply $`s(x)`$. Now cut after $`N`$ terms:
>
> ```math
> |s(x) - s_N(x)| \le \sum_{n = N + 1}^{\infty} |u_n(x)| \le \sum_{n = N + 1}^{\infty} M_n
> ```
>
> The right side is the rest of a series of numbers that converges. So it goes to 0, and it doesn't know $`x`$. ∎

## Try it

**$`\sum \frac{\sin(nx)}{n^2}`$ on the whole line.** A sine never has a size above 1, so $`M_n = \frac{1}{n^2}`$. That converges. So this sum is a continuous function.

```graph
alt: The curve of sin(x) + sin(2x)/4 + sin(3x)/9 and so on up to 12 terms. It climbs steeply at 0, reaches about 1 near x = 1, and falls slowly to 0 at pi.
title: A sum of waves, each one under its roof
x: -3.2..3.2
y: -1.2..1.2
xstep: 1
ystep: 1
y = sin(x)/1 + sin(2x)/4 + sin(3x)/9 + sin(4x)/16 + sin(5x)/25 + sin(6x)/36 + sin(7x)/49 + sin(8x)/64 + sin(9x)/81 + sin(10x)/100 + sin(11x)/121 + sin(12x)/144
```

**$`\sum \frac{x^n}{n^2}`$ on $`[-1, 1]`$.** $`M_n = \frac{1}{n^2}`$ again. Uniform.

**$`\sum x^n`$ on $`[-\frac{1}{2}, \frac{1}{2}]`$.** $`M_n = \frac{1}{2^n}`$. Uniform. On all of $`(-1, 1)`$, the smallest roof is $`M_n = 1`$, and that doesn't converge. The test is silent, and in fact it isn't uniform there: the sum $`\frac{1}{1 - x}`$ isn't bounded, but every partial sum is.

**$`\sum \frac{(-1)^n}{n + x^2}`$.** The smallest roof is $`\frac{1}{n}`$, which doesn't add up. But by [RA23](/tracks/real-analysis/ra23-back-and-forth), the rest is smaller than the next term, so at most $`\frac{1}{N + 1}`$ at every place. It's uniform after all. The M-test can miss a series that lives from its signs.

## What you get for it

With a roof on $`[a, b]`$ and continuous terms:

- The sum is **continuous**.
- You may **integrate** term by term: $`\int \sum u_n = \sum \int u_n`$.

And for slopes, the roof has to be over the **slopes** ([RA69](/tracks/real-analysis/ra69-limits-and-slopes)): if $`|u_n'(x)| \le M_n`$ with $`\sum M_n`$ convergent, and the $`u_n'`$ are continuous, and the series converges at one place, then you may take the derivative term by term.

For $`\sum \frac{\sin(nx)}{n^3}`$, the slopes are $`\frac{\cos(nx)}{n^2}`$. The roof $`\frac{1}{n^2}`$ holds. So the sum has the derivative $`\sum \frac{\cos(nx)}{n^2}`$. For $`\sum \frac{\sin(nx)}{n^2}`$, the slopes are $`\frac{\cos(nx)}{n}`$, the roof doesn't add up, and that's no accident: at 0, this curve is upright.

## How many terms?

The proof tells you: for all places at once, the rest is at most the rest of the roofs. For $`\frac{1}{n^2}`$, a telescope helps:

```math
\sum_{n = N + 1}^{\infty} \frac{1}{n^2} < \sum_{n = N + 1}^{\infty} \frac{1}{(n - 1)n} = \frac{1}{N}
```

So with 100 terms, the drawing of $`\sum \frac{\sin(nx)}{n^2}`$ is less than $`\frac{1}{100}`$ off, everywhere.

> [!PITFALL]
> The roof has to be a number **without** $`x`$ in it. $`|x^n| \le |x|^n`$ is true, but it isn't a roof.

> [!TIP]
> `mtest(x^n/n^2, -1, 1)` ([try it](/math#mtest%28x%5En%2Fn%5E2%2C%20-1%2C%201%29)) looks for a roof, and asks whether the roofs add up.

## Practice

What's the lowest roof $`M_n`$ for $`n = 5`$?

1. $`\frac{\sin(nx)}{n^2}`$ on the whole line
2. $`x^n`$ on $`[0, \frac{1}{2}]`$
3. $`\frac{1}{n^2 + x^2}`$ on the whole line
4. $`\frac{x^n}{n!}`$ on $`[-2, 2]`$

Does the M-test show that the series converges uniformly?

5. $`\sum \frac{\cos(nx)}{2^n}`$ on the whole line
6. $`\sum \frac{x^n}{n}`$ on $`[0, 1]`$
7. $`\sum \frac{x^n}{n!}`$ on $`[-100, 100]`$

And now:

8. How many terms of $`\sum \frac{\sin(nx)}{n^2}`$ are enough for sure to be less than $`\frac{1}{20}`$ off?
9. What's $`\int_0^1 \left(\sum_{n = 0}^{\infty} \frac{x^n}{3^n}\right) dx`$, without its sum sign, as $`\int_0^1 \frac{1}{1 - \frac{x}{3}}\,dx`$?

:::solution Answers
1. $`\frac{1}{25}`$.
2. $`\frac{1}{32}`$. At the right end.
3. $`\frac{1}{25}`$. At $`x = 0`$.
4. $`\frac{4}{15}`$. $`\frac{2^5}{5!} = \frac{32}{120}`$
5. Yes. The roofs $`\frac{1}{2^n}`$ add up to 1.
6. No. The roofs $`\frac{1}{n}`$ don't add up. At $`x = 1`$, the series doesn't even converge.
7. Yes. $`\sum \frac{100^n}{n!}`$ converges by the ratio test.
8. $`20`$. The rest is below $`\frac{1}{N}`$.
9. $`3\ln(\frac{3}{2})`$. The roof is $`\frac{1}{3^n}`$, so you may also integrate term by term, and you get a series for it.
:::

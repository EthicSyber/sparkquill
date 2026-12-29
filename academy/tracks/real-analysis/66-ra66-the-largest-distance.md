---
title: "RA66: The largest distance"
group: "Unit 5: Sequences of functions"
summary: Measure how far apart two functions are with one number. Then uniform convergence is an ordinary limit.
---
## What you'll learn

- the distance of two functions
- how to test for uniform convergence with calculus
- a bump that slides away, and never gets lower

## One number for two functions

> [!NOTE]
> The **size** of a bounded function $`f`$ on $`D`$ is the supremum of all its values without their signs:

```math
\|f\| = \sup_{x \in D} |f(x)|
```

The **distance** of two functions is $`\|f - g\|`$: how far apart they are at the worst place. This size is called the supremum norm. If $`D`$ is closed and bounded and $`f`$ is continuous, the supremum is reached ([RA43](/tracks/real-analysis/ra43-highest-and-lowest)), so it's simply the largest size.

*How far is $`x^2`$ from $`x`$ on $`[0, 1]`$?* Look at $`x^2 - x`$. Its slope $`2x - 1`$ is 0 at $`\frac{1}{2}`$, and there, the value is $`-\frac{1}{4}`$. At the ends, it's 0. So the distance is $`\frac{1}{4}`$.

```graph
alt: The line y = x and the curve y = x^2 from 0 to 1. The longest upright line between them is at 1/2, from 1/4 to 1/2.
title: The distance is 1/4
x: 0..1.1
y: 0..1.1
xstep: 0.5
ystep: 0.5
y = x for 0..1
y = x^2 for 0..1
segment (0.5, 0.25) (0.5, 0.5) "1/4"
```

This distance follows the rules that you expect. In particular, detours don't help:

```math
\|f + g\| \le \|f\| + \|g\|
```

> **Why?** At each place, $`|f(x) + g(x)| \le |f(x)| + |g(x)| \le \|f\| + \|g\|`$ ([RA5](/tracks/real-analysis/ra05-the-detour)). So the right side is an upper bound of all the sizes on the left, and the supremum is the **smallest** upper bound. ∎

## Uniform is an ordinary limit

> [!NOTE]
> $`f_n \to f`$ uniformly on $`D`$ exactly if $`\|f_n - f\| \to 0`$.

> **Why?** If $`|f_n(x) - f(x)| < \varepsilon`$ for all $`x`$, then the supremum is at most $`\varepsilon`$. And if the supremum is below $`\varepsilon`$, so is the distance at each place. ∎

So the question about endlessly many places has turned into one sequence of numbers. For each $`n`$, find the worst place, and that's a job for calculus.

## Three exercises, three answers

**$`f_n(x) = \frac{x}{1 + nx^2}`$ on $`[0, \infty)`$.** The limit is 0 at each place. The slope is 0 where $`1 + nx^2 = 2nx^2`$, so at $`x = \frac{1}{\sqrt{n}}`$. The value there is $`\frac{1}{2\sqrt{n}}`$, and it goes to 0. **Uniform.**

**$`f_n(x) = \frac{nx}{1 + n^2 x^2}`$ on $`[0, 1]`$.** Again, the limit is 0 at each place. The highest point is at $`x = \frac{1}{n}`$, and the value there is $`\frac{1}{2}`$, for every $`n`$. **Not uniform.**

```graph
alt: Three curves with a bump of the height 1/2. For n = 2, the bump is at 1/2, for n = 6 at 1/6, and for n = 20 at 1/20.
title: The bump slides, but it never gets lower
x: 0..1
y: 0..0.7
xstep: 0.5
ystep: 0.5
y = 2x/(1 + 4x^2)
y = 6x/(1 + 36x^2)
y = 20x/(1 + 400x^2)
point (0.5, 0.5) "n = 2"
point (0.1667, 0.5) "n = 6"
```

The bump slides to the left and gets thinner, but it never gets lower. Every fixed place sees it pass by once, and then it's quiet there. But somewhere, there's always a bump.

**$`f_n(x) = nx(1 - x)^n`$ on $`[0, 1]`$.** The limit is 0. The highest point is at $`\frac{1}{n + 1}`$, and the value there is

```math
\left(\frac{n}{n + 1}\right)^{n + 1} \to \frac{1}{e}
```

**Not uniform**, though the first few functions look harmless.

> [!PITFALL]
> The worst place moves with $`n`$. Don't put in one fixed place, and don't look for the limit of the worst places. Work out the value **at** the worst place, and let $`n`$ go to infinity last.

> [!TIP]
> `supnorm(x^2, x, 0, 1)` ([try it](/math#supnorm%28x%5E2%2C%20x%2C%200%2C%201%29)) finds the distance of two functions. `distances(n*x/(1 + n^2*x^2), 0, 0, 1)` ([try it](/math#distances%28n%2Ax%2F%281%20%2B%20n%5E2%2Ax%5E2%29%2C%200%2C%200%2C%201%29)) shows the distances from the limit for $`n = 1, 2, 4, 8, 16, 32`$.

## Practice

What's the size on $`[0, 1]`$, or the distance?

1. $`x^2 - 3`$
2. $`x`$ and $`x^3 + 1`$, the distance at $`x = 0`$
3. $`4x(1 - x)`$
4. $`x`$ and $`\frac{x}{3}`$

What's the distance of $`f_n`$ from its limit 0, for $`n = 4`$?

5. $`\frac{x}{1 + nx^2}`$ on $`[0, 1]`$
6. $`x^n`$ on $`[0, \frac{1}{2}]`$
7. $`\frac{\sin(nx)}{n}`$ on $`[0, \pi]`$

And now:

8. $`\|f\| = 3`$ and $`\|g\| = 5`$. How large can $`\|f + g\|`$ be at most?
9. $`\|f_n - f\| = \frac{n}{n + 7}`$. Does $`f_n`$ converge uniformly to $`f`$?

:::solution Answers
1. $`3`$. At 0, the value is $`-3`$.
2. $`1`$.
3. $`1`$. In the middle.
4. $`\frac{2}{3}`$. At $`x = 1`$.
5. $`\frac{1}{4}`$. At $`x = \frac{1}{2}`$.
6. $`\frac{1}{16}`$. At the right end.
7. $`\frac{1}{4}`$.
8. $`8`$.
9. No. The distances go to 1.
:::

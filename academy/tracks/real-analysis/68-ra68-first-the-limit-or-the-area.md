---
title: "RA68: First the limit or the area"
group: "Unit 5: Sequences of functions"
summary: Uniform convergence lets you swap the limit and the integral. A bump that gets thinner and higher shows what goes wrong without it.
---
## What you'll learn

- when the area under the limit is the limit of the areas
- how an area can disappear in the limit
- why the interval has to be bounded

## The area that vanishes

Take $`f_n(x) = 2nx(1 - x^2)^n`$ on $`[0, 1]`$. For each $`x`$, the limit is 0: at 0 and 1 that's clear, and in between, a power beats the factor $`n`$. So the area under the limit is 0.

And the areas under the $`f_n`$? Substitute $`u = 1 - x^2`$:

```math
\int_0^1 2nx(1 - x^2)^n\,dx = n \int_0^1 u^n\,du = \frac{n}{n + 1} \to 1
```

```graph
alt: Three bumps from 0 to 1: for n = 2, a low and wide one, for n = 8, a higher and thinner one, and for n = 30, a high and thin one close to 0.
title: Thinner and higher: the area stays close to 1
x: 0..1
y: 0..5
xstep: 0.5
ystep: 1
y = 4x*(1 - x^2)^2
y = 16x*(1 - x^2)^8
y = 60x*(1 - x^2)^30
```

The limit of the areas is 1. The area of the limit is 0. The bump gets thinner, but also higher, and it carries its area along until it's gone at 0.

## With uniform convergence, nothing gets lost

> [!NOTE]
> Let $`f_n`$ be integrable on $`[a, b]`$, and let them converge **uniformly** to $`f`$. Then $`f`$ is integrable, and

```math
\lim_{n \to \infty} \int_a^b f_n(x)\,dx = \int_a^b f(x)\,dx
```

> **Why?** First, does $`f`$ have an area at all? Let $`\varepsilon > 0`$, and take an $`n`$ with $`|f_n - f| < \varepsilon`$ everywhere. In each piece of a partition, the highest value of $`f`$ is at most $`\varepsilon`$ above the one of $`f_n`$, and the lowest at most $`\varepsilon`$ below. So
>
> ```math
> U(f) - L(f) \le U(f_n) - L(f_n) + 2\varepsilon(b - a)
> ```
>
> $`f_n`$ is integrable, so with a good partition, the first part is below $`\varepsilon`$. All together, that's as small as you like. Riemann's test ([RA58](/tracks/real-analysis/ra58-when-both-agree)) says yes.
>
> Now the limit. Put a bound on the difference ([RA60](/tracks/real-analysis/ra60-cut-add-and-compare)):
>
> ```math
> \left|\int_a^b f_n\,dx - \int_a^b f\,dx\right| \le \int_a^b |f_n - f|\,dx \le (b - a) \cdot \|f_n - f\|
> ```
>
> The right side goes to 0. ∎

The last line is useful by itself. It tells you **how far off** the area is at most: the width times the largest distance.

## Enough, but not needed

$`x^n`$ on $`[0, 1]`$ doesn't converge uniformly. Its areas are $`\frac{1}{n + 1}`$, they go to 0, and that's also the area of the limit. So the swap can work without uniform convergence.

There's a stronger theorem by Arzelà: on $`[a, b]`$, it's enough that the $`f_n`$ converge point by point to an integrable $`f`$, and that **one** bound $`M`$ is good for all of them, $`|f_n(x)| \le M`$. Its proof is much harder. In the example above, that's what fails: the bumps get higher than any $`M`$.

## Mind the width

On an endless interval, even uniform isn't enough. Let $`f_n`$ be $`\frac{1}{n}`$ on $`[0, n]`$, and 0 after that. The distance from 0 is $`\frac{1}{n}`$, so it converges uniformly to 0. But each area is $`n \cdot \frac{1}{n} = 1`$. The rectangle gets flatter and longer, and its area escapes to infinity. In the proof, $`b - a`$ has to be a number.

> [!PITFALL]
> Before you write "the integral of the limit is the limit of the integrals", say why. "It converges uniformly on a bounded interval" is a good reason. "It converges" isn't.

> [!TIP]
> `limitareas(2n*x*(1 - x^2)^n, 0, 0, 1)` ([try it](/math#limitareas%282n%2Ax%2A%281%20-%20x%5E2%29%5En%2C%200%2C%200%2C%201%29)) compares the areas with the area of the limit.

## Practice

What's the limit of the integrals over $`[0, 1]`$?

1. $`f_n(x) = x + \frac{1}{n}`$
2. $`f_n(x) = x^n`$
3. $`f_n(x) = nx^{n - 1}`$
4. $`f_n(x) = \frac{\sin(nx)}{n}`$

For which of them is it also the integral of the limit?

5. For $`nx^{n - 1}`$? (The limit is 0 for $`x < 1`$.)
6. For $`x + \frac{1}{n}`$?

And now:

7. $`\|f_n - f\| = \frac{1}{100}`$ on $`[0, 5]`$. How far off is the integral at most?
8. $`f_n`$ is $`n`$ on $`[0, \frac{1}{n}]`$, and 0 elsewhere. What's its integral over $`[0, 1]`$?
9. $`f_n`$ is $`\frac{1}{n^2}`$ on $`[0, n]`$, and 0 after that. What do the areas go to?

:::solution Answers
1. $`\frac{1}{2}`$. The convergence is uniform.
2. $`0`$. $`\frac{1}{n + 1}`$
3. $`1`$. Every integral is 1.
4. $`0`$. The size of each function is at most $`\frac{1}{n}`$.
5. No. The integral of the limit is 0.
6. Yes.
7. $`\frac{1}{20}`$. $`5 \cdot \frac{1}{100}`$
8. $`1`$. For every $`n`$, though the limit is 0 for $`x > 0`$.
9. $`0`$. $`n \cdot \frac{1}{n^2} = \frac{1}{n}`$
:::

---
title: "CA63: Larger or smaller"
group: "Unit 5: Series"
summary: Compare a series with one you know.
---
## What you'll learn

- how to compare two series term by term
- a version that works even when "larger" is hard to show
- how to see the answer at a glance

## Smaller than something finite

*Does $`\sum_{k=1}^{\infty} \frac{1}{2^k + 1}`$ converge?* No formula folds it up. But each term is a bit smaller than $`\frac{1}{2^k}`$, and those add up to 1. So these add up to less than 1. The sums climb and can't get past 1, so they settle.

It works in the other direction, too. Each $`\frac{1}{\sqrt{k} - 0.5}`$ is larger than $`\frac{1}{\sqrt{k}}`$, and those sums grow past every number. So these do as well.

> **Comparison test, for positive terms: smaller than a series that converges means it converges. Larger than one that diverges means it diverges.**

The other two cases say **nothing**. Smaller than infinite can be anything. You use the p-series and the geometric series to compare with, because you know all about those.

## Look at the strongest part

*Does $`\sum_{k=1}^{\infty} \frac{2k + 1}{k^3 + 4}`$ converge?* Far out, only the highest powers count. The term behaves like $`\frac{2k}{k^3} = \frac{2}{k^2}`$. But is it larger or smaller? You don't need to know. Divide, and look at the limit:

```math
\lim_{k \to \infty} \frac{2k + 1}{k^3 + 4} : \frac{1}{k^2} = \lim_{k \to \infty} \frac{2k^3 + k^2}{k^3 + 4} = 2
```

Far out, one term is practically twice the other. Then both sums do the same:

> **Limit comparison: if $`\frac{a_k}{b_k}`$ goes to a number larger than 0, both series converge, or both diverge.**

So this one converges. After a while you'll see it at a glance:

| Term | Behaves like | So it |
|---|---|---|
| $`\frac{k + 5}{k^2 + 1}`$ | $`\frac{1}{k}`$ | diverges |
| $`\frac{\sqrt{k}}{k^2 + 3}`$ | $`\frac{1}{k^{3/2}}`$ | converges |
| $`\frac{1}{3^k - k}`$ | $`\frac{1}{3^k}`$ | converges |
| $`\sin\left(\frac{1}{k}\right)`$ | $`\frac{1}{k}`$ | diverges |

The last line uses $`\frac{\sin x}{x} \to 1`$ for small $`x`$ ([PC48](/tracks/precalculus/pc48-squeezed)).

## Logarithms are slow

A logarithm grows more slowly than any power of $`k`$, even $`k^{0.01}`$. So it only matters when everything else sits right on the border. $`\frac{\ln k}{k^2}`$ is smaller than $`\frac{1}{k^{1.5}}`$ far out, so it converges.

```graph
alt: Two curves from x = 1 to 16: the root of x climbs to 4, the logarithm below it only to 2.8. The gap between them grows.
title: Even a root leaves the logarithm behind
x: -1..17
y: -0.6..4.6
xstep: 4
ystep: 1
y = sqrt(x) for 0..17
dashed curve (t, ln(t)) for t in 0.6..17
text (9, 3.45) "√x"
text (12.4, 2.05) "ln x"
```

> [!PITFALL]
> $`\frac{1}{k^2 - 5}`$ is **larger** than $`\frac{1}{k^2}`$, so a plain comparison says nothing. Take the limit: the quotient goes to 1, so it converges, like $`\frac{1}{k^2}`$.

> [!TIP]
> [`converges((2n+1)/(n^3+4))`](/math#converges%28%282n%2B1%29%2F%28n%5E3%2B4%29%29) says which p-series the terms behave like.

## Practice

Write "converges" or "diverges".

1. $`\sum_{k=1}^{\infty} \dfrac{1}{k^2 + 3}`$
2. $`\sum_{k=1}^{\infty} \dfrac{1}{2\sqrt{k} - 1}`$
3. $`\sum_{k=1}^{\infty} \dfrac{k + 2}{k^3 + 1}`$
4. $`\sum_{k=1}^{\infty} \dfrac{k^2}{k^3 + 5}`$
5. $`\sum_{k=1}^{\infty} \dfrac{1}{3^k + k}`$
6. $`\sum_{k=1}^{\infty} \sin\left(\dfrac{1}{k^2}\right)`$
7. $`\sum_{k=2}^{\infty} \dfrac{1}{\ln k}`$
8. $`\sum_{k=1}^{\infty} \dfrac{\ln k}{k^3}`$
9. $`\sum_{k=1}^{\infty} \dfrac{2^k + 1}{3^k + 1}`$

:::solution Answers
1. It converges. The terms are smaller than $`\frac{1}{k^2}`$.
2. It diverges. The terms are larger than $`\frac{1}{2\sqrt{k}}`$.
3. It converges, like $`\frac{1}{k^2}`$.
4. It diverges, like $`\frac{1}{k}`$.
5. It converges. The terms are smaller than $`\frac{1}{3^k}`$.
6. It converges, like $`\frac{1}{k^2}`$.
7. It diverges. The terms are larger than $`\frac{1}{k}`$.
8. It converges. Far out, the terms are smaller than $`\frac{1}{k^2}`$.
9. It converges, like $`\left(\frac{2}{3}\right)^k`$.
:::

## Self-check

> [!CHECK]
> - Which two comparisons tell you something, and which two don't?
> - What do you look at to find a series to compare with?
> - When does a logarithm matter?

## Checkpoint

So far, all the terms were positive. With minus signs in between, a series can do more: [CA64](/tracks/calculus/ca64-plus-minus-plus).

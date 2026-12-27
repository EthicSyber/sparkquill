---
title: "CA66: Which test?"
group: "Unit 5: Series"
summary: Look at the term. It tells you which test to use.
---
## What you'll learn

- an order that saves you from trying everything
- what each test needs
- how to give a reason in one sentence

## Look first

There are seven tests, but you rarely need more than a look. Go through these questions in order:

1. **Do the terms go to 0?** If not, you're done: it diverges.
2. **Is it a geometric series or a p-series?** Then you know the answer.
3. **Do the signs take turns?** If the sizes fall to 0, it converges. Then ask about the sizes alone.
4. **Is there a factorial or a power with $`k`$ in the exponent?** Use the ratio test. If all of it has the exponent $`k`$, use the root test.
5. **Is it a fraction with powers and roots of $`k`$?** Keep the strongest parts and compare with a p-series.
6. **Could you integrate it?** Then use the integral test.

| Test | What it needs | What it says |
|---|---|---|
| Terms to 0 | nothing | only "diverges" |
| Geometric | the same factor each time | everything, and the value |
| p-series | $`\frac{1}{k^p}`$ | converges for $`p > 1`$ |
| Alternating | signs that take turns, sizes that fall to 0 | only "converges" |
| Ratio and root | nothing | nothing if the limit is 1 |
| Comparison | positive terms, and a series you know | the same as the other series |
| Integral | positive, falling, and an antiderivative | the same as the area |

## Three examples

*$`\sum_{k=1}^{\infty} \frac{k + 1}{\sqrt{k^5 + 2}}`$* Only powers and roots. The strongest parts give $`\frac{k}{k^{5/2}} = \frac{1}{k^{3/2}}`$. It converges.

*$`\sum_{k=1}^{\infty} \frac{(-1)^k \cdot 3^k}{k^2 \cdot 2^k}`$* The signs take turns, but do the terms go to 0? The power $`\left(\frac{3}{2}\right)^k`$ beats $`k^2`$, so they grow. It diverges. Question 1 comes before question 3 for a reason.

*$`\sum_{k=1}^{\infty} \frac{k!}{(k + 2)!}`$* There are factorials, but simplify first:

```math
\frac{k!}{(k + 2)!} = \frac{1}{(k + 1)(k + 2)}
```

It behaves like $`\frac{1}{k^2}`$, so it converges. It even telescopes, and the value is $`\frac{1}{2}`$. The ratio test would have given 1, and nothing.

> [!PITFALL]
> Name the test **and** check what it needs. "By comparison with $`\frac{1}{k}`$" isn't a reason yet. Say which one is larger, or what the quotient goes to.

> [!TIP]
> Try your own series: [`converges((n+1)/sqrt(n^5+2))`](/math#converges%28%28n%2B1%29%2Fsqrt%28n%5E5%2B2%29%29) gives the reason, too. Get new ones on every run in [Endless series](/decks/generate:series).

## Practice

Write "converges" or "diverges".

1. $`\sum_{k=1}^{\infty} \dfrac{k}{3k - 1}`$
2. $`\sum_{k=1}^{\infty} \dfrac{5}{4^k}`$
3. $`\sum_{k=1}^{\infty} \dfrac{1}{k^{0.9}}`$
4. $`\sum_{k=1}^{\infty} \dfrac{(-1)^k}{2k + 1}`$
5. $`\sum_{k=1}^{\infty} \dfrac{k^2}{k^4 + 1}`$
6. $`\sum_{k=1}^{\infty} \dfrac{10^k}{k!}`$
7. $`\sum_{k=1}^{\infty} \dfrac{1}{k + \sqrt{k}}`$
8. $`\sum_{k=1}^{\infty} k e^{-k}`$
9. $`\sum_{k=2}^{\infty} \dfrac{\ln k}{\sqrt{k}}`$
10. $`\sum_{k=1}^{\infty} \left(1 - \cos\left(\dfrac{1}{k}\right)\right)`$

:::solution Answers
1. It diverges, because the terms go to $`\frac{1}{3}`$.
2. It converges. It's geometric with the factor $`\frac{1}{4}`$.
3. It diverges. It's a p-series with $`p = 0.9`$.
4. It converges. The signs take turns, and the sizes fall to 0.
5. It converges, like $`\frac{1}{k^2}`$.
6. It converges. The quotient goes to 0.
7. It diverges, like $`\frac{1}{k}`$.
8. It converges. The quotient goes to $`\frac{1}{e}`$.
9. It diverges. The terms are larger than $`\frac{1}{\sqrt{k}}`$ from 3 on.
10. It converges, like $`\frac{1}{2k^2}`$.
:::

## Self-check

> [!CHECK]
> - What do you always check first?
> - Which tests can only give one of the two answers?
> - Which test goes with a factorial?

## Checkpoint

Now put an $`x`$ into the terms, and a series turns into a function: [CA67](/tracks/calculus/ca67-polynomials-without-an-end).

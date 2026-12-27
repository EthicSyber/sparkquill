---
title: "CA65: The next one over this one"
group: "Unit 5: Series"
summary: Divide each term by the one before. The quotient decides.
---
## What you'll learn

- the ratio test, for factorials and powers
- the root test, for a whole term with the exponent $`k`$
- when both of them say nothing

## Nearly geometric

A geometric series multiplies by the same factor each time. If the factor is smaller than 1 in size, the series converges. In most other series the factor changes from term to term. But what if it **goes to** a number?

*Does $`\sum_{k=1}^{\infty} \frac{k^2}{2^k}`$ converge?* Divide the next term by this one:

```math
\frac{(k + 1)^2}{2^{k + 1}} : \frac{k^2}{2^k} = \frac{1}{2} \cdot \left(\frac{k + 1}{k}\right)^2 \to \frac{1}{2}
```

At the start, the square makes the terms grow. But far out, each term is about half the one before. So the series behaves like a geometric one with the factor $`\frac{1}{2}`$, and it converges.

```graph
alt: The terms k squared over 2 to the k as bars for k from 1 to 12. They rise to a peak of 1.125 at k = 3 and then shrink, by about half at each step.
title: The power of 2 always wins in the end
x: -0.8..13
y: -0.15..1.4
xstep: 2
ystep: 0.5
polygon (0.6, 0) (1.4, 0) (1.4, 0.5000) (0.6, 0.5000)
polygon (1.6, 0) (2.4, 0) (2.4, 1.0000) (1.6, 1.0000)
polygon (2.6, 0) (3.4, 0) (3.4, 1.1250) (2.6, 1.1250)
polygon (3.6, 0) (4.4, 0) (4.4, 1.0000) (3.6, 1.0000)
polygon (4.6, 0) (5.4, 0) (5.4, 0.7812) (4.6, 0.7812)
polygon (5.6, 0) (6.4, 0) (6.4, 0.5625) (5.6, 0.5625)
polygon (6.6, 0) (7.4, 0) (7.4, 0.3828) (6.6, 0.3828)
polygon (7.6, 0) (8.4, 0) (8.4, 0.2500) (7.6, 0.2500)
polygon (8.6, 0) (9.4, 0) (9.4, 0.1582) (8.6, 0.1582)
polygon (9.6, 0) (10.4, 0) (10.4, 0.0977) (9.6, 0.0977)
polygon (10.6, 0) (11.4, 0) (11.4, 0.0591) (10.6, 0.0591)
polygon (11.6, 0) (12.4, 0) (12.4, 0.0352) (11.6, 0.0352)
```

> **Ratio test: let $`L`$ be the limit of $`\left|\frac{a_{k+1}}{a_k}\right|`$. If $`L < 1`$, the series converges absolutely. If $`L > 1`$, it diverges. If $`L = 1`$, the test says nothing.**

## Made for factorials

In a quotient of factorials, nearly everything cancels, because $`(k + 1)! = (k + 1) \cdot k!`$. *What about $`\sum_{k=1}^{\infty} \frac{100^k}{k!}`$?*

```math
\frac{100^{k + 1}}{(k + 1)!} : \frac{100^k}{k!} = \frac{100}{k + 1} \to 0
```

It converges. The terms get enormous first, up to $`k = 100`$. After that, the factorial wins.

And who wins between $`k!`$ and $`k^k`$? For $`\sum_{k=1}^{\infty} \frac{k!}{k^k}`$ the quotient is

```math
\frac{(k + 1)!}{(k + 1)^{k + 1}} \cdot \frac{k^k}{k!} = \left(\frac{k}{k + 1}\right)^k \to \frac{1}{e}
```

That's less than 1, so it converges, and $`k^k`$ wins. So here's the order, from slow to fast:

```math
\ln k \quad \sqrt{k} \quad k^{100} \quad 1.01^k \quad 100^k \quad k! \quad k^k
```

Each one leaves everything to its left far behind.

## Take the root

If the whole term has the exponent $`k`$, take the $`k`$th root instead. The limits mean the same:

```math
\sum_{k=1}^{\infty} \left(\frac{k}{2k + 1}\right)^k: \qquad \sqrt[k]{a_k} = \frac{k}{2k + 1} \to \frac{1}{2}
```

This is the **root test**, and this series converges. It helps to know that $`\sqrt[k]{k} \to 1`$, so powers of $`k`$ don't matter here either.

> [!PITFALL]
> For p-series, the quotient always goes to 1: $`\left(\frac{k}{k + 1}\right)^p \to 1`$. That's true for $`\frac{1}{k}`$, which diverges, and for $`\frac{1}{k^2}`$, which converges. So don't use the ratio test when there are only powers of $`k`$. Compare instead.

> [!TIP]
> [`converges(n!/n^n)`](/math#converges%28n%21%2Fn%5En%29) shows the quotient and its limit.

## Practice

In problems 1 to 8, write "converges" or "diverges".

1. $`\sum_{k=1}^{\infty} \dfrac{3^k}{k!}`$
2. $`\sum_{k=1}^{\infty} \dfrac{k^5}{4^k}`$
3. $`\sum_{k=1}^{\infty} \dfrac{k!}{10^k}`$
4. $`\sum_{k=1}^{\infty} \dfrac{(k!)^2}{(2k)!}`$
5. $`\sum_{k=1}^{\infty} \dfrac{2^k}{k^2}`$
6. $`\sum_{k=1}^{\infty} \left(\dfrac{2k + 1}{3k}\right)^k`$
7. $`\sum_{k=1}^{\infty} \dfrac{k^k}{k!}`$
8. $`\sum_{k=2}^{\infty} \left(1 - \dfrac{1}{k}\right)^{k^2}`$
9. What does the ratio test say about $`\sum_{k=1}^{\infty} \dfrac{1}{k^5}`$?

:::solution Answers
1. It converges. The quotient goes to 0.
2. It converges. The quotient goes to $`\frac{1}{4}`$.
3. It diverges. The quotient grows without end.
4. It converges. The quotient goes to $`\frac{1}{4}`$.
5. It diverges. The quotient goes to 2.
6. It converges. The root goes to $`\frac{2}{3}`$.
7. It diverges. The quotient goes to $`e`$.
8. It converges. The root goes to $`\frac{1}{e}`$.
9. Nothing, because the quotient goes to 1. It's a p-series, and it converges.
:::

## Self-check

> [!CHECK]
> - What does the quotient of two terms tell you?
> - When is the root better than the quotient?
> - Why does the ratio test fail for p-series?

## Checkpoint

Now you have a whole box of tests. Which one do you take out first? [CA66](/tracks/calculus/ca66-which-test).

---
title: "CA64: Plus, minus, plus"
group: "Unit 5: Series"
summary: When the signs take turns, shrinking terms are enough.
---
## What you'll learn

- a very simple test for series with alternating signs
- how close you are when you stop
- why the order of the terms can matter

## Back and forth

The harmonic series diverges. Now give it alternating signs:

```math
1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \frac{1}{5} - \dots
```

You go forward by 1, back by $`\frac{1}{2}`$, forward by $`\frac{1}{3}`$. Every step is shorter than the one before, so you never get back to where you were two steps ago. The sums swing in on one place:

```graph
alt: The partial sums of the alternating harmonic series, joined by a zigzag line: 1, then 0.5, then 0.83, then 0.58. They swing above and below a dashed line at about 0.69, and the swings get smaller.
title: Each swing is smaller than the last
x: -0.8..12.8
y: -0.12..1.25
xstep: 2
ystep: 0.5
dashed segment (0, ln(2)) (12.8, ln(2))
segment (1.0000, 1.0000) (2.0000, 0.5000)
segment (2.0000, 0.5000) (3.0000, 0.8333)
segment (3.0000, 0.8333) (4.0000, 0.5833)
segment (4.0000, 0.5833) (5.0000, 0.7833)
segment (5.0000, 0.7833) (6.0000, 0.6167)
segment (6.0000, 0.6167) (7.0000, 0.7595)
segment (7.0000, 0.7595) (8.0000, 0.6345)
segment (8.0000, 0.6345) (9.0000, 0.7456)
segment (9.0000, 0.7456) (10.0000, 0.6456)
segment (10.0000, 0.6456) (11.0000, 0.7365)
segment (11.0000, 0.7365) (12.0000, 0.6532)
point (1, 1.0000)
point (2, 0.5000)
point (3, 0.8333)
point (4, 0.5833)
point (5, 0.7833)
point (6, 0.6167)
point (7, 0.7595)
point (8, 0.6345)
point (9, 0.7456)
point (10, 0.6456)
point (11, 0.7365)
point (12, 0.6532)
```

The place is $`\ln 2 \approx 0.6931`$. In [CA68](/tracks/calculus/ca68-one-series-many-more) you'll see why.

> **Alternating series test: if the signs take turns, and the sizes of the terms fall and go to 0, the series converges.**

## How far off?

The value always lies **between** two partial sums in a row. So when you stop, the error is smaller than the next step you would have taken:

> **The error is smaller than the first term you left out.**

Add up the first four terms of $`1 - \frac{1}{4} + \frac{1}{9} - \frac{1}{16} + \dots`$, and you get $`0.7986`$. The next one is $`\frac{1}{25} = 0.04`$, so the value is between $`0.7986`$ and $`0.8386`$. (It's $`\frac{\pi^2}{12} \approx 0.8225`$.) No other series tells you so easily how good you are.

## With or without its signs

Take the signs away and look again:

- $`\sum_{k=1}^{\infty} \frac{(-1)^k}{k^2}`$ still converges without them. It **converges absolutely**.
- $`\sum_{k=1}^{\infty} \frac{(-1)^k}{k}`$ doesn't. It needs its signs, so it **converges conditionally**.

If a series converges absolutely, it converges, whatever its signs are. That's useful when the signs follow no pattern: $`\frac{\sin k}{k^2}`$ has a size of at most $`\frac{1}{k^2}`$, so the series converges.

## Don't change the order

In a finite sum, the order doesn't matter. Here it does! Take the series for $`\ln 2`$, and always let **two** negative terms follow a positive one:

```math
1 - \frac{1}{2} - \frac{1}{4} + \frac{1}{3} - \frac{1}{6} - \frac{1}{8} + \frac{1}{5} - \dots = \frac{\ln 2}{2}
```

The same numbers, and half the sum. In 1854, Bernhard Riemann proved something even stranger: if a series converges only conditionally, you can reach **any number you like** by changing the order. With absolute convergence, that can't happen.

> [!PITFALL]
> The terms still have to go to 0. $`\sum_{k=1}^{\infty} (-1)^k \frac{k}{k + 1}`$ has alternating signs, and it diverges.

> [!TIP]
> [`converges((-1)^n/sqrt(n))`](/math#converges%28%28-1%29%5En%2Fsqrt%28n%29%29) also says whether the series converges absolutely.

## Practice

In problems 1 to 7, write "absolutely", "conditionally" or "diverges".

1. $`\sum_{k=1}^{\infty} \dfrac{(-1)^k}{\sqrt{k}}`$
2. $`\sum_{k=1}^{\infty} \dfrac{(-1)^k}{k^3}`$
3. $`\sum_{k=1}^{\infty} \dfrac{(-1)^k k}{2k + 1}`$
4. $`\sum_{k=1}^{\infty} \dfrac{\cos k}{k^2}`$
5. $`\sum_{k=2}^{\infty} \dfrac{(-1)^k}{\ln k}`$
6. $`\sum_{k=1}^{\infty} \left(-\dfrac{2}{3}\right)^k`$
7. $`\sum_{k=1}^{\infty} \dfrac{(-1)^k k}{k^2 + 1}`$
8. You stop $`1 - \dfrac{1}{3} + \dfrac{1}{5} - \dfrac{1}{7} + \dots`$ after 50 terms. The error is smaller than which number?
9. How many terms of $`1 - \dfrac{1}{4} + \dfrac{1}{9} - \dfrac{1}{16} + \dots`$ do you need, so that the error is surely smaller than $`0.01`$?

:::solution Answers
1. Conditionally, because $`\frac{1}{\sqrt{k}}`$ diverges.
2. Absolutely
3. It diverges, because the terms don't go to 0.
4. Absolutely, because the sizes are at most $`\frac{1}{k^2}`$.
5. Conditionally
6. Absolutely, because it's geometric.
7. Conditionally, because without signs it behaves like $`\frac{1}{k}`$.
8. $`\dfrac{1}{101}`$
9. $`9`$ terms, because the tenth is $`\frac{1}{100}`$.
:::

## Self-check

> [!CHECK]
> - What do the terms have to do in the alternating series test?
> - How do you know how good a partial sum is?
> - What's the difference between absolutely and conditionally?

## Checkpoint

One more test, and it's the strongest of all: [CA65](/tracks/calculus/ca65-the-next-one-over-this-one).

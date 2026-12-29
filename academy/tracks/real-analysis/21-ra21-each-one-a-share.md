---
title: "RA21: Each one a share"
group: "Unit 2: Infinite sums"
summary: If each term is at most a fixed share of the one before, a geometric series is the ceiling.
---
## What you'll learn

- why the ratio test works
- a bound for the rest, not only a yes or no
- when the test has no opinion

## A chain of shares

You know the ratio test from [CA65](/tracks/calculus/ca65-the-next-one-over-this-one). Now comes the reason.

> [!NOTE]
> **Ratio test.** Let $`\left|\frac{a_{n + 1}}{a_n}\right| \to L`$.
>
> - If $`L < 1`$, the series converges, even without its signs.
> - If $`L > 1`$, it diverges.
> - If $`L = 1`$, the test doesn't know.

> **Why?** Let $`L < 1`$. Choose a number $`q`$ between $`L`$ and 1. From some place $`N`$ on, each term is at most $`q`$ times the one before, in size. So
>
> ```math
> |a_{N + 1}| \le q|a_N|, \quad |a_{N + 2}| \le q^2|a_N|, \quad |a_{N + 3}| \le q^3|a_N|
> ```
>
> and so on. That's a geometric series with $`q < 1`$. Comparison ([RA19](/tracks/real-analysis/ra19-compare-with-a-friend)) does the rest.
>
> If $`L > 1`$, the terms get larger in size from some place on. So they don't go to 0. ∎

Look at the choice of $`q`$. Why not take $`L`$ itself? Because the quotient can be a little above $`L`$ forever. There has to be some room between $`L`$ and 1, and $`q`$ sits in it.

## Two examples

$`\sum \frac{n^{10}}{2^n}`$: the quotient is $`\frac{1}{2}\left(\frac{n + 1}{n}\right)^{10} \to \frac{1}{2}`$. It converges.

$`\sum \frac{x^n}{n!}`$ for a fixed number $`x`$: the quotient is $`\frac{|x|}{n + 1} \to 0`$. It converges for **every** $`x`$. In unit 5, that's how the function $`e^x`$ is born.

## How much is still missing?

The proof gives you more than "yes". If each quotient after the place $`N`$ is at most $`q < 1`$, then

```math
|a_{N + 1}| + |a_{N + 2}| + \dots \le |a_{N + 1}| \cdot \frac{1}{1 - q}
```

For $`\sum \frac{n}{2^n}`$ after 10 terms: $`a_{11} = \frac{11}{2048}`$, and the quotients from there on are at most $`\frac{1}{2} \cdot \frac{12}{11} = \frac{6}{11}`$. So the rest is at most $`\frac{11}{2048} \cdot \frac{11}{5}`$, about 0.0118.

## Exactly 1

For $`\frac{1}{n}`$, the quotient is $`\frac{n}{n + 1} \to 1`$. For $`\frac{1}{n^2}`$, it goes to 1, too. One series diverges, the other one converges. So with $`L = 1`$, everything is possible. All powers of $`n`$ have $`L = 1`$: the ratio test can't see them. It only sees things that grow or shrink like $`q^n`$, or faster.

> [!PITFALL]
> It's not enough that every quotient is **below** 1. For $`\frac{1}{n}`$, each one is: $`\frac{n}{n + 1} < 1`$. But they come as close to 1 as you like, so no single $`q < 1`$ fits.

> [!TIP]
> `restafter(1/3^n, 4)` ([try it](/math#restafter%281%2F3%5En%2C%204%29)) tells you exactly what a geometric series still adds after 4 terms.

## Practice

What's $`L`$, and what does the test say?

1. $`\sum \frac{3^n}{n!}`$
2. $`\sum \frac{4^n}{n^5}`$
3. $`\sum \frac{n^2 + 1}{n^3}`$
4. $`\sum \frac{n!}{10^n}`$
5. $`\sum \frac{(-2)^n}{3^n + 1}`$
6. $`\sum \frac{(n!)^2}{(2n)!}`$

And now:

7. $`a_5 = 0.02`$, and from there on, each term is at most half the one before. How large can $`a_5 + a_6 + a_7 + \dots`$ be?
8. For which $`x > 0`$ does $`\sum n x^n`$ converge?
9. $`\frac{a_{n + 1}}{a_n} = \frac{n}{n + 1}`$ for all $`n`$, so it's always below 1. Must the series converge?

:::solution Answers
1. $`L = 0`$. It converges.
2. $`L = 4`$. It diverges.
3. $`L = 1`$. The test doesn't know. (It diverges, compare with $`\frac{1}{n}`$.)
4. $`L = \infty`$. It diverges.
5. $`L = \frac{2}{3}`$. It converges.
6. $`L = \frac{1}{4}`$. It converges. The quotient is $`\frac{(n + 1)^2}{(2n + 1)(2n + 2)}`$.
7. $`0.04`$. That's $`0.02 \cdot \frac{1}{1 - 1/2}`$.
8. For $`x < 1`$. The quotient goes to $`x`$, and at $`x = 1`$, the terms don't go to 0.
9. No. The harmonic series has exactly these quotients.
:::

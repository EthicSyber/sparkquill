---
title: "RA24: Without the signs"
group: "Unit 2: Infinite sums"
summary: Some series converge because their terms are small, others only because their signs cancel.
---
## What you'll learn

- what absolute convergence means
- why it's stronger than convergence
- how to split a series into its positive and its negative part

## Two kinds of convergence

$`\sum \frac{(-1)^n}{n^2}`$ and $`\sum \frac{(-1)^n}{n}`$ both converge. But take away the signs. $`\sum \frac{1}{n^2}`$ still converges, and $`\sum \frac{1}{n}`$ doesn't. The first series is safe by itself. The second one needs its minus signs.

> [!NOTE]
> $`\sum a_n`$ converges **absolutely** if $`\sum |a_n|`$ converges. If $`\sum a_n`$ converges, but $`\sum |a_n|`$ doesn't, it converges **conditionally**.

The names would be odd if this weren't true:

> [!NOTE]
> A series that converges absolutely converges.

> **Why?** Use Cauchy's test from [RA16](/tracks/real-analysis/ra16-add-forever). By the triangle inequality ([RA5](/tracks/real-analysis/ra05-the-detour)), each block obeys
>
> ```math
> |a_{N + 1} + \dots + a_M| \le |a_{N + 1}| + \dots + |a_M|
> ```
>
> The right side is a block of $`\sum |a_n|`$, and it's below $`\varepsilon`$ from some place on. So the left side is, too. ∎

That's a strong tool: for $`\sum \frac{\sin(n)}{n^2}`$, the signs jump around without any order. Nothing in the last lesson fits. But $`\left|\frac{\sin(n)}{n^2}\right| \le \frac{1}{n^2}`$, and that's it.

## Two piles

Sort the terms into two piles: the positive ones, and the sizes of the negative ones. For $`a_n = \frac{(-1)^{n + 1}}{n}`$, the piles are $`1, \frac{1}{3}, \frac{1}{5}, \dots`$ and $`\frac{1}{2}, \frac{1}{4}, \frac{1}{6}, \dots`$. Let $`P`$ and $`M`$ be their sums, or $`\infty`$ if they pass every number.

| | $`P`$ | $`M`$ |
|---|---|---|
| converges absolutely | a number | a number |
| converges conditionally | $`\infty`$ | $`\infty`$ |
| diverges | anything else, or both $`\infty`$ | |

> **Why the second row?** If both were numbers, $`\sum |a_n| = P + M`$ would be a number, too. If only $`P`$ were $`\infty`$, the partial sums would pass every number, because the negative pile can take away at most $`M`$. ∎

So a conditional sum is $`\infty - \infty`$ in disguise. It has a value only because the terms come in a certain order. What if they came in another one? That's the next lesson, and it's a strange one.

> [!PITFALL]
> The ratio test and the root test only see absolute convergence. For $`\sum \frac{(-1)^n}{n}`$, both give $`L = 1`$. Don't forget to look at the signs yourself.

> [!TIP]
> `converges((-1)^n/n)` ([try it](/math#converges%28%28-1%29%5En%2Fn%29)) tells you which kind it is.

## Practice

Absolutely, conditionally, or not at all?

1. $`\sum \frac{(-1)^n}{n^3}`$
2. $`\sum \frac{(-1)^n}{\sqrt{n}}`$
3. $`\sum \frac{\cos(n)}{2^n}`$
4. $`\sum (-1)^n \frac{n + 1}{n}`$
5. $`\sum \frac{(-1)^n n}{n^2 + 1}`$
6. $`\sum \left(-\frac{3}{4}\right)^n`$

True or false?

7. If $`\sum a_n`$ converges and all $`a_n \ge 0`$, it converges absolutely.
8. If $`\sum a_n`$ converges, then $`\sum a_n^2`$ converges.
9. The positive terms of a series add up to 7, the negative ones to $`-4`$. Then the series converges absolutely.

:::solution Answers
1. Absolutely.
2. Conditionally. $`\sum \frac{1}{\sqrt{n}}`$ diverges.
3. Absolutely. The sizes are at most $`\frac{1}{2^n}`$.
4. Not at all. The sizes go to 1.
5. Conditionally. The sizes behave like $`\frac{1}{n}`$, and they fall to 0.
6. Absolutely.
7. True. Taking the signs away changes nothing.
8. False. $`a_n = \frac{(-1)^n}{\sqrt{n}}`$ is an example. (With absolute convergence, it's true.)
9. True. $`\sum |a_n| = 7 + 4 = 11`$.
:::

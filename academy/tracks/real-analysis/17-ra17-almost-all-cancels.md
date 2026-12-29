---
title: "RA17: Almost all cancels"
group: "Unit 2: Infinite sums"
summary: If each term is a difference of neighbors, the whole sum folds up.
---
## What you'll learn

- how to fold up a sum like a telescope
- how to find the difference inside a fraction
- a sum that you'll compare others with

## A sum that eats itself

What's this sum?

```math
\frac{1}{1 \cdot 2} + \frac{1}{2 \cdot 3} + \frac{1}{3 \cdot 4} + \frac{1}{4 \cdot 5} + \dots
```

Take one term apart: $`\frac{1}{n(n + 1)} = \frac{1}{n} - \frac{1}{n + 1}`$. Now look at the partial sum:

```math
s_N = \left(1 - \frac{1}{2}\right) + \left(\frac{1}{2} - \frac{1}{3}\right) + \dots + \left(\frac{1}{N} - \frac{1}{N + 1}\right) = 1 - \frac{1}{N + 1}
```

Everything between the first number and the last one cancels. $`s_N \to 1`$, so the sum is 1.

> [!NOTE]
> **Telescopes.** If $`a_n = b_n - b_{n + 1}`$, then $`s_N = b_1 - b_{N + 1}`$. So the series converges exactly if $`b_n`$ has a limit $`b`$, and then its sum is $`b_1 - b`$.

## Every series is a telescope

Read it backwards: with $`b_n = -s_{n - 1}`$, each series has this form. That doesn't help you to find a sum. But it says the same as [RA16](/tracks/real-analysis/ra16-add-forever): sequences and series are two ways to look at one thing. A telescope is only useful if you find a $`b_n`$ that's **simple**.

## When they are further apart

For $`\frac{1}{n(n + 2)}`$, you get $`\frac{1}{2}\left(\frac{1}{n} - \frac{1}{n + 2}\right)`$. Now each number cancels with one that comes two places later. So two numbers stay at the start:

```math
\sum_{n=1}^{\infty} \frac{1}{n(n + 2)} = \frac{1}{2}\left(1 + \frac{1}{2}\right) = \frac{3}{4}
```

You can also look for the difference directly. For three factors:

```math
\frac{2}{n(n + 1)(n + 2)} = \frac{1}{n(n + 1)} - \frac{1}{(n + 1)(n + 2)}
```

Here $`b_n = \frac{1}{n(n + 1)}`$, so the sum is $`b_1 = \frac{1}{2}`$.

## A first look at the squares

Nobody finds a telescope for $`\sum \frac{1}{n^2}`$. But compare it with one: for $`n \ge 2`$,

```math
\frac{1}{n^2} < \frac{1}{(n - 1)n}
```

So the partial sums of $`\frac{1}{n^2}`$ stay below $`1 + 1 = 2`$. They rise, and they have a ceiling. By [RA11](/tracks/real-analysis/ra11-up-but-never-over), they have a limit. So $`\sum \frac{1}{n^2}`$ converges, and its sum is at most 2. (It's $`\frac{\pi^2}{6}`$, about 1.645. That needs other tools.)

> [!PITFALL]
> Look at the last number, too. $`\sum (\sqrt{n + 1} - \sqrt{n})`$ is a telescope, but $`s_N = \sqrt{N + 1} - 1`$ has no limit. So it diverges, though its terms go to 0.

> [!TIP]
> `telescope(1/(n(n + 2)))` ([try it](/math#telescope%281%2F%28n%28n%20%2B%202%29%29%29)) finds $`b_n`$ for fractions of polynomials, and tells you if there's none.

## Practice

Find the sum.

1. $`\sum_{n=1}^{\infty} \left(\frac{1}{n^2} - \frac{1}{(n + 1)^2}\right)`$
2. $`\sum_{n=3}^{\infty} \frac{1}{n(n + 1)}`$
3. $`\sum_{n=1}^{\infty} \frac{1}{n(n + 3)}`$
4. $`\sum_{n=1}^{\infty} \frac{1}{(2n - 1)(2n + 1)}`$

Does it converge?

5. $`\sum_{n=1}^{\infty} \ln\left(\frac{n + 1}{n}\right)`$
6. $`\sum_{n=1}^{\infty} (2^{1/n} - 2^{1/(n + 1)})`$

And now:

7. $`a_n = b_n - b_{n + 1}`$, $`b_1 = 8`$ and $`b_n \to 3`$. What's $`\sum a_n`$?
8. $`\frac{2n + 1}{n^2 (n + 1)^2}`$ is $`b_n - b_{n + 1}`$ for a simple $`b_n`$. Which one?
9. What does the sum in number 1 have as its partial sum $`s_3`$?

:::solution Answers
1. $`1`$. It's $`b_1`$ with $`b_n = \frac{1}{n^2}`$.
2. $`\frac{1}{3}`$. The first number that stays is $`\frac{1}{3}`$.
3. $`\frac{1}{3}\left(1 + \frac{1}{2} + \frac{1}{3}\right) = \frac{11}{18}`$.
4. $`\frac{1}{2}`$. The term is $`\frac{1}{2}\left(\frac{1}{2n - 1} - \frac{1}{2n + 1}\right)`$.
5. No. It's $`\ln(n + 1) - \ln(n)`$, so $`s_N = \ln(N + 1)`$.
6. Yes. $`b_n = 2^{1/n} \to 1`$, and the sum is $`2 - 1 = 1`$.
7. $`5`$.
8. $`b_n = \frac{1}{n^2}`$. The difference has $`(n + 1)^2 - n^2 = 2n + 1`$ above the line.
9. $`1 - \frac{1}{16} = \frac{15}{16}`$.
:::

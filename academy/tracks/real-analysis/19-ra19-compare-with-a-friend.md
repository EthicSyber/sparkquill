---
title: "RA19: Compare with a friend"
group: "Unit 2: Infinite sums"
summary: If a series stays below one that converges, it converges, too.
---
## What you'll learn

- the comparison test, with a proof in three lines
- how to choose the series that you compare with
- the version with a limit, which saves work

## Sums that only grow

If no term is negative, the partial sums can only rise. So [RA11](/tracks/real-analysis/ra11-up-but-never-over) leaves two cases: either there's a ceiling, and the series converges, or there's none, and it passes every number. For such series, you only need to look for a **ceiling**.

> [!NOTE]
> **Comparison.** Let $`0 \le a_n \le b_n`$ from some place on.
>
> - If $`\sum b_n`$ converges, then $`\sum a_n`$ converges.
> - If $`\sum a_n`$ diverges, then $`\sum b_n`$ diverges.

> **Why?** The first terms don't matter, so let it be true for all $`n`$. Each partial sum of $`a_n`$ is at most the one of $`b_n`$, and that's at most $`\sum b_n`$. So there's a ceiling. The second line is the first one, read backwards. ∎

## Two friends for life

You already know two families:

- $`\sum q^n`$ converges exactly for $`-1 < q < 1`$.
- $`\sum \frac{1}{n^p}`$ converges for $`p \ge 2`$, because $`\frac{1}{n^p} \le \frac{1}{n^2}`$, and it diverges for $`p \le 1`$, because $`\frac{1}{n^p} \ge \frac{1}{n}`$. For $`p`$ between 1 and 2, wait for the next lesson.

*Does $`\sum \frac{1}{2^n + n}`$ converge?* The term is below $`\frac{1}{2^n}`$. Yes.

*Does $`\sum \frac{1}{\sqrt{n}}`$ converge?* The term is at least $`\frac{1}{n}`$. No.

*Does $`\sum \frac{\ln(n)}{n}`$ converge?* From $`n = 3`$ on, $`\ln(n) > 1`$, so the term is above $`\frac{1}{n}`$. No.

> [!PITFALL]
> Below a series that diverges, or above one that converges, you learn nothing. $`\frac{1}{n^2} < \frac{1}{n}`$ says nothing about $`\frac{1}{n^2}`$.

## Nearly the same is enough

What about $`\sum \frac{1}{n^2 - 5}`$, from $`n = 3`$ on? The term is **above** $`\frac{1}{n^2}`$, just a bit, and that's the useless side. But a bit can't matter. Here's the test for that:

> [!NOTE]
> **Comparison with a limit.** Let $`a_n, b_n > 0`$, and $`\frac{a_n}{b_n} \to L`$ with $`0 < L < \infty`$. Then either both series converge, or both diverge.

> **Why?** From some place on, the quotient is between $`\frac{L}{2}`$ and $`2L`$. So $`\frac{L}{2} \cdot b_n \le a_n \le 2L \cdot b_n`$. If $`\sum b_n`$ converges, so does $`\sum 2L \cdot b_n`$, and with it $`\sum a_n`$. If $`\sum b_n`$ diverges, so does $`\sum \frac{L}{2} \cdot b_n`$, and with it $`\sum a_n`$. ∎

So look at what counts far out. $`\frac{3n + 7}{n^3 - n + 1}`$ behaves like $`\frac{3n}{n^3} = \frac{3}{n^2}`$. The quotient of the two goes to 1, so the series converges.

## The number e, faster than before

$`n! = 2 \cdot 3 \cdots n \ge 2^{n - 1}`$, so $`\frac{1}{n!} \le \frac{1}{2^{n - 1}}`$, and $`\sum \frac{1}{n!}`$ converges. You know its sum from [CA70](/tracks/calculus/ca70-everything-from-one-point): it's $`e`$. And the rest after $`N`$ terms is tiny:

```math
\frac{1}{(N + 1)!} + \frac{1}{(N + 2)!} + \dots < \frac{1}{(N + 1)!}\left(1 + \frac{1}{2} + \frac{1}{4} + \dots\right) = \frac{2}{(N + 1)!}
```

With $`N = 10`$, that's below 0.0000001. The sequences from [RA13](/tracks/real-analysis/ra13-a-number-called-e) need millions of steps for that.

> [!TIP]
> `limit((3n + 7)/(n^3 - n + 1) * n^2, n, inf)` ([try it](/math#limit%28%283n%20%2B%207%29%2F%28n%5E3%20-%20n%20%2B%201%29%20%2A%20n%5E2%2C%20n%2C%20inf%29)) checks the quotient. If it's a positive number, both series do the same.

## Practice

Does it converge? Which series do you compare with?

1. $`\sum \frac{1}{n^2 + 3}`$
2. $`\sum \frac{1}{\sqrt{n} + 1}`$
3. $`\sum \frac{n}{n^3 + 1}`$
4. $`\sum \frac{5}{3^n + 1}`$
5. $`\sum \frac{n + 1}{n^2}`$
6. $`\sum \frac{2 + \sin(n)}{n^2}`$

What do you learn about $`\sum a_n`$?

7. $`0 \le a_n \le \frac{1}{n}`$
8. $`\frac{a_n}{1/n^2} \to 0`$, with $`a_n > 0`$
9. $`a_n = \frac{1}{n}`$ if $`n`$ is a power of 2, and 0 otherwise. Does $`\sum a_n`$ converge?

:::solution Answers
1. Yes. The term is below $`\frac{1}{n^2}`$.
2. No. It behaves like $`\frac{1}{\sqrt{n}}`$.
3. Yes. It behaves like $`\frac{1}{n^2}`$.
4. Yes. The term is below $`\frac{5}{3^n}`$.
5. No. The term is above $`\frac{1}{n}`$.
6. Yes. The term is at most $`\frac{3}{n^2}`$.
7. Nothing. It could be $`\frac{1}{n}`$ or $`\frac{1}{n^2}`$.
8. It converges. From some place on, the quotient is below 1, so $`a_n < \frac{1}{n^2}`$.
9. Yes. What's left is $`1 + \frac{1}{2} + \frac{1}{4} + \dots = 2`$.
:::

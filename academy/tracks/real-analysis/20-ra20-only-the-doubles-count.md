---
title: "RA20: Only the doubles count"
group: "Unit 2: Infinite sums"
summary: For falling terms, it's enough to look at the places 1, 2, 4, 8, 16 and so on.
---
## What you'll learn

- Cauchy's condensation test
- for which $`p`$ the series $`\sum \frac{1}{n^p}`$ converges, with proof
- series right at the border

## Oresme's trick for everybody

In [RA18](/tracks/real-analysis/ra18-small-isnt-enough), blocks of double length showed that the harmonic series diverges. That works for every series with **falling** terms that aren't negative. The block from $`2^k`$ to $`2^{k + 1} - 1`$ has $`2^k`$ terms, and all of them are between its first term and the first term of the next block:

```math
2^k \cdot a_{2^{k + 1}} \le a_{2^k} + \dots + a_{2^{k + 1} - 1} \le 2^k \cdot a_{2^k}
```

> [!NOTE]
> **Condensation.** Let $`a_1 \ge a_2 \ge a_3 \ge \dots \ge 0`$. Then $`\sum a_n`$ converges exactly if $`\sum 2^k a_{2^k}`$ converges.

> **Why?** The right side says: a sum over blocks of $`a_n`$ is at most the same number of terms of $`\sum 2^k a_{2^k}`$. So if the second series converges, the first one has a ceiling. The left side is $`\frac{1}{2} \cdot 2^{k + 1} a_{2^{k + 1}}`$, half a term of the second series. So if the first series converges, the second one has a ceiling, too. ∎

From a million terms, 20 are left. And they decide.

## All powers at once

For $`a_n = \frac{1}{n^p}`$ with $`p > 0`$, the new term is

```math
2^k \cdot \frac{1}{(2^k)^p} = (2^{1 - p})^k
```

That's a geometric series with $`q = 2^{1 - p}`$. It converges exactly if $`q < 1`$, so if $`p > 1`$.

> [!NOTE]
> $`\sum \frac{1}{n^p}`$ converges exactly if $`p > 1`$.

So $`\sum \frac{1}{n^{1.001}}`$ converges, though its terms look nearly like those of the harmonic series.

## At the border

Is there something between $`\frac{1}{n}`$ and all these powers? Yes: $`\sum_{n=2}^{\infty} \frac{1}{n \ln(n)}`$. The terms are smaller than $`\frac{1}{n}`$, but larger than $`\frac{1}{n^p}`$ far out, for each $`p > 1`$. Comparison gives nothing. Condensation does:

```math
2^k \cdot \frac{1}{2^k \ln(2^k)} = \frac{1}{k \ln(2)}
```

That's the harmonic series again, with a factor. So it diverges. With a square, you get $`\frac{1}{k^2 \ln(2)^2}`$, and $`\sum \frac{1}{n \ln(n)^2}`$ converges.

There's no last series at the border. $`\sum \frac{1}{n \ln(n) \ln(\ln(n))}`$ diverges, too, even slower. However slowly a series diverges, there's one that does it more slowly.

> [!PITFALL]
> The terms have to fall. Take $`a_n = 1`$ if $`n`$ is a power of 3, and 0 otherwise. The series diverges, but no power of 2 (other than 1) is a power of 3, so condensation sees almost nothing.

> [!TIP]
> `condense(1/(n*ln(n)^2))` ([try it](/math#condense%281%2F%28n%2Aln%28n%29%5E2%29%29)) writes down the new term, and says what happens.

## Practice

What does $`2^k a_{2^k}`$ look like, and does the series converge?

1. $`a_n = \frac{1}{n^3}`$
2. $`a_n = \frac{1}{n^{1/2}}`$
3. $`a_n = \frac{\ln(n)}{n^2}`$
4. $`a_n = \frac{1}{n \ln(n)^3}`$

Does it converge?

5. $`\sum \frac{1}{n^{1.5}}`$
6. $`\sum \frac{1}{n^{0.99}}`$
7. $`\sum \frac{\sqrt{n}}{n^2 + 1}`$
8. For which $`p`$ does $`\sum \frac{1}{n^{2p}}`$ converge?
9. How many terms $`2^k a_{2^k}`$ do you need to look at for the first million terms $`a_n`$?

:::solution Answers
1. $`\frac{2^k}{8^k} = \frac{1}{4^k}`$. It converges.
2. $`2^{k/2}`$. That grows, so it diverges.
3. $`\frac{k \ln(2)}{2^k}`$. It converges.
4. $`\frac{1}{k^3 \ln(2)^3}`$. It converges.
5. Yes, $`1.5 > 1`$.
6. No, $`0.99 < 1`$.
7. Yes. It behaves like $`\frac{1}{n^{1.5}}`$.
8. For $`p > \frac{1}{2}`$. You need $`2p > 1`$.
9. $`20`$. $`2^{19}`$ is below a million, and the count starts at $`k = 0`$.
:::

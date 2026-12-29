---
title: "RA8: Only one limit"
group: "Unit 1: Numbers and limits"
summary: A sequence can't go to two places at once, and if it goes anywhere, it can't get out of hand.
---
## What you'll learn

- why a sequence has at most one limit
- why a sequence with a limit is bounded
- what you can say if the limit isn't 0

## Not two

> [!NOTE]
> A sequence has at most one limit.

> **Why?** Suppose that $`a_n \to L`$ and $`a_n \to M`$, and $`L \ne M`$. Choose $`\varepsilon = \frac{|L - M|}{2}`$. Far enough out, a term $`a_n`$ is closer than $`\varepsilon`$ to both. Then the detour through $`a_n`$ gives $`|L - M| \le |L - a_n| + |a_n - M| < 2\varepsilon = |L - M|`$. A number can't be smaller than itself. ∎

Draw it: two bands around $`L`$ and $`M`$ that don't touch. Nobody can stay in both. Only now is it fair to say **the** limit.

## Never out of hand

> [!NOTE]
> A sequence that converges is bounded: there's a number $`B`$ with $`|a_n| \le B`$ for all $`n`$.

> **Why?** Choose $`\varepsilon = 1`$. From some place $`N`$ on, all terms are closer to $`L`$ than 1. So $`|a_n| < |L| + 1`$ for them. Before $`N`$, there are only finitely many terms, and one of them is the largest. Take $`B`$ as the largest of all these numbers. ∎

This proof has a pattern worth keeping: **a tail that's under control, and finitely many others**. Finitely many numbers always have a largest one. Infinitely many don't have to.

Turn it around, and you have a quick test: a sequence that isn't bounded has no limit. So $`n`$, $`2^n`$ and $`(-1)^n \sqrt{n}`$ diverge.

## Away from zero

If the limit isn't 0, the terms can't come near 0 any more:

> [!NOTE]
> If $`a_n \to L`$ and $`L \ne 0`$, then from some place on, $`|a_n| > \frac{|L|}{2}`$.

> **Why?** Choose $`\varepsilon = \frac{|L|}{2}`$. From some place on, $`|a_n| \ge |L| - |a_n - L| > |L| - \frac{|L|}{2}`$, by the other triangle inequality from [RA5](/tracks/real-analysis/ra05-the-detour). ∎

You'll need this when you divide by $`a_n`$.

## Limits keep "at most"

> [!NOTE]
> If $`a_n \le b_n`$ for all $`n`$, and both have a limit, then $`\lim a_n \le \lim b_n`$.

> **Why?** Suppose that $`\lim a_n = A`$ is above $`\lim b_n = B`$. Take $`\varepsilon = \frac{A - B}{2}`$. Far out, $`a_n`$ is above the middle of $`A`$ and $`B`$, and $`b_n`$ is below it. So $`a_n > b_n`$, and that's not allowed. ∎

> [!PITFALL]
> "Smaller" can turn into "equal" in the limit. $`0 < \frac{1}{n}`$ for all $`n`$, but the limit is 0, not something above it. And bounded doesn't mean convergent: $`(-1)^n`$ is bounded and has no limit.

> [!TIP]
> `clusters((-1)^n*n/(n + 1))` ([try it](/math#clusters%28%28-1%29%5En%2An%2F%28n%20%2B%201%29%29)) shows a bounded sequence that keeps going back to two different numbers.

## Practice

Is it bounded?

1. $`a_n = (-1)^n`$
2. $`a_n = \frac{n^2}{n + 1}`$
3. $`a_n = \frac{100n}{n + 1}`$

And now:

4. $`a_n \to 7`$. What's the only limit that $`a_n`$ can have?
5. $`a_n \to 10`$. The proof says that from some place on, $`|a_n|`$ is above which number?
6. $`1, 5, 2, 8`$, and then only terms between 3 and 4. What's the smallest $`B`$ with $`|a_n| \le B`$ for all $`n`$?
7. Is every bounded sequence convergent?
8. $`a_n < 3`$ for all $`n`$, and $`a_n \to L`$. What's the largest number that $`L`$ can be?
9. Two bands around 4 and 10 shouldn't touch. What's the largest $`\varepsilon`$ for both, if the ends don't count?

:::solution Answers
1. Yes. $`|a_n| = 1`$.
2. No. It's about as large as $`n`$.
3. Yes. It's always below 100.
4. $`7`$. There's at most one.
5. $`5`$. Half of the limit.
6. $`8`$. The largest of the first terms.
7. No. $`(-1)^n`$ is bounded.
8. $`3`$. As in $`3 - \frac{1}{n}`$.
9. $`3`$. Half of the distance 6.
:::

## Self-check

> [!CHECK]
> - Why can't a sequence have two limits?
> - Why are finitely many terms never a problem?
> - What can happen to "smaller" in a limit?

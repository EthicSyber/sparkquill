---
title: "RA1: Nothing above"
group: "Unit 1: Numbers and limits"
summary: Some sets have no largest number, but still an exact upper edge. That edge is called the supremum.
---
## What you'll learn

- what an upper bound is
- what the supremum of a set is, and how it differs from a maximum
- how to prove that a number is the supremum

## Bounds

> [!NOTE]
> A number $`b`$ is an **upper bound** of a set $`A`$ if no member of $`A`$ is above $`b`$. A set with an upper bound is **bounded above**.

The set of all $`x`$ with $`x < 3`$ has the upper bounds 100, 7 and 3. It doesn't have the upper bound 2.9, because 2.95 is a member, and it's above that.

If you have one upper bound, then all larger numbers are upper bounds, too. So only the smallest one is interesting.

> [!NOTE]
> The **supremum** $`\sup A`$ is the smallest upper bound of $`A`$. The **infimum** $`\inf A`$ is the largest lower bound.

So $`\sup A = 3`$ for all $`x < 3`$. Is 3 the largest member? No, 3 isn't a member at all, and this set has no largest member. A largest member is called a **maximum**, a smallest member a **minimum**.

| Set | Supremum | Maximum |
|---|---|---|
| all $`x`$ with $`0 \le x \le 3`$ | 3 | 3 |
| all $`x`$ with $`0 \le x < 3`$ | 3 | none |
| $`1, \frac{1}{2}, \frac{1}{3}`$ and so on | 1 | 1 |
| $`\frac{1}{2}, \frac{2}{3}, \frac{3}{4}`$ and so on | 1 | none |
| 1, 2, 3 and so on | none | none |

If there's a maximum, it's the supremum. The other way round, it doesn't have to be.

## How to prove it

A supremum $`s`$ has to do two things. It must be an upper bound, and nothing smaller may be one. The second part is easier to use in other words. Take a little away from $`s`$, and some member is above what's left:

> [!NOTE]
> $`s = \sup A`$ means: no member is above $`s`$, and for each $`\varepsilon > 0`$, there's a member above $`s - \varepsilon`$.

The Greek letter $`\varepsilon`$ is epsilon. In analysis, it always stands for a small distance that somebody else chooses. You have to have an answer for every choice.

**An example.** The set has all numbers $`\frac{n}{n + 1}`$ with $`n = 1, 2, 3, \dots`$ Show that the supremum is 1.

> **Why?** First, $`\frac{n}{n + 1} < 1`$, because the top is smaller than the bottom. So 1 is an upper bound. Now somebody chooses an $`\varepsilon > 0`$. The gap to 1 is $`1 - \frac{n}{n + 1} = \frac{1}{n + 1}`$. Take an $`n`$ that's larger than $`\frac{1}{\varepsilon}`$. Then the gap is below $`\varepsilon`$, so this member is above $`1 - \varepsilon`$. ∎

> [!PITFALL]
> The supremum doesn't have to be in the set. If a problem asks for the maximum, first check that the supremum is a member.

> [!TIP]
> `supremum(n/(n + 1))` ([try it](/math#supremum%28n%2F%28n%20%2B%201%29%29)) works for sequences, and `infimum(x^2 < 2)` ([try it](/math#infimum%28x%5E2%20%3C%202%29)) for inequalities. Both say whether the number belongs to the set.

## Practice

What's the supremum?

1. All $`x`$ with $`x^2 < 9`$
2. All numbers $`\frac{1}{n}`$ with $`n = 1, 2, 3, \dots`$
3. All numbers $`5 - \frac{2}{n}`$ with $`n = 1, 2, 3, \dots`$

What's the infimum?

4. All $`x`$ with $`x^2 < 9`$
5. All numbers $`5 - \frac{2}{n}`$ with $`n = 1, 2, 3, \dots`$
6. All numbers $`n + \frac{4}{n}`$ with $`n = 1, 2, 3, \dots`$

And now:

7. Does the set in problem 3 have a maximum?
8. Does the set in problem 5 have a minimum?
9. $`\sup A = 4`$. What's the supremum if you double every member of $`A`$?

:::solution Answers
1. $`3`$. These are the numbers from $`-3`$ to 3, without the ends.
2. $`1`$. It's the first one, so it's the maximum, too.
3. $`5`$. You take away less and less.
4. $`-3`$. The lower end of the same numbers.
5. $`3`$. The first one: $`5 - 2`$.
6. $`4`$. $`n = 2`$ gives $`2 + 2`$. The neighbors 1 and 3 give 5 and $`\frac{13}{3}`$.
7. No. $`\frac{2}{n}`$ is never 0.
8. Yes. It's 3, for $`n = 1`$.
9. $`8`$. $`2a \le 2 \cdot 4`$, and nothing smaller is enough.
:::

## Self-check

> [!CHECK]
> - What's the difference between a maximum and a supremum?
> - What does $`\varepsilon`$ stand for in a proof?
> - Which two things does a proof for a supremum need?
